"""The bassoon's design fit (docs/woodwind/BASSOON_PLAN.md B1, decision 1): the provisional bore and
holes of ``bassoon.py`` fitted to the measured Heckel's input impedance (Petersen et al. 2021 Fig.
2, the peak frequencies of all 20 first-register fingerings,
``data/datasheets/petersen_2021_fig2_peaks.csv``).

What is free: the provisional holes' radius and chimney (each within 0.6-1.6 x its start), the
bocal's two radii and the long joint's and bell's radii (knots at 1.75 m, 2.10 m and the bell's end,
within ranges around the 4 -> 40 mm of Petersen p. 404). What is held: every position (Fig. 7),
Table II's ten holes and the bore under them (measured). The residual is each measured peak under
480 Hz (Petersen's band 1, the harmonic peaks) against the nearest model peak, in cents, weighted by
the digitizing error (+-1 Hz) and a 10 c floor; a weak prior keeps each value near its start. The
result is ``config/woodwind/bassoon.json`` (tagged ``design: optimized``).

    uv run python -m tutti.woodwind.bassoon_design fit [--warm]   # --warm: from the saved fit
"""

from __future__ import annotations

import csv
import json
import math
import sys
from collections import defaultdict
from dataclasses import replace
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

from tutti.woodwind import bassoon as bn
from tutti.woodwind import bore_impedance as bi

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config/woodwind/bassoon.json"
FREQS = np.geomspace(45.0, 560.0, 1400)
BAND1_HZ = 480.0
DIGITIZE_HZ = 1.0  # petersen_2021.provenance.yaml: +-1 Hz per peak
FLOOR_C = 10.0
PRIOR_C = 15.0  # residual of a 50 % change in a multiplier (log scale)
# Bore knots the fit moves (x m, start r m, low, high); provisional: model knowledge (a bocal 4 ->
# 8-10 mm wide, Yamaha's guide; the wing's top between the bocal and Table II's first anchor; the
# bell's end ~40 mm wide, Petersen p. 404 and Shimizu's 40 mm cone)
KNOTS = ((0.0, 0.0021, 0.0019, 0.0023), (0.328, 0.0044, 0.0038, 0.0050),
         (1.75, 0.0149, 0.0130, 0.0170), (2.10, 0.0173, 0.0145, 0.0195),
         (2.484, 0.0200, 0.0170, 0.0230), (0.45, 0.00551, 0.0046, 0.0064))  # fmt: skip
NEW_KNOTS = (1.75, 2.10, 0.45)  # knots not in bassoon.PROFILE_X_M
# Table II's open holes' chimneys may move +-30 %: Petersen gives an oblique hole's mean height,
# and the engine's hole is a straight tube (relax, within the obliqueness's plausible range)
CHIMNEY_SPAN = 0.3


def measured() -> dict[str, list[float]]:
    out = defaultdict(list)
    with open(ROOT / "data/datasheets/petersen_2021_fig2_peaks.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            out[row["fingering"]].append(float(row["f_hz"]))
    return dict(out)


def free_holes() -> list[int]:
    """The provisional holes that some first-register fingering opens (a shut hole's size barely
    shows)."""
    used = set().union(*(bn.open_holes(n) for n in bn.FIRST_REGISTER))
    return [i for i in sorted(used) if not bn.HOLES[i].source.startswith("Petersen 2021 Table II")]


def measured_open_holes() -> list[int]:
    """Table II's holes that some first-register fingering opens (their chimneys relax)."""
    used = set().union(*(bn.open_holes(n) for n in bn.FIRST_REGISTER))
    return [i for i in sorted(used) if bn.HOLES[i].source.startswith("Petersen 2021 Table II")]


def body_from(p: np.ndarray, base: bn.Body | None = None) -> bn.Body:
    base = base or bn.Body()
    fh, mh = free_holes(), measured_open_holes()
    nh, nk = len(fh), len(KNOTS)
    holes = list(base.holes)
    for k, i in enumerate(fh):
        h = holes[i]
        holes[i] = replace(h, b_m=h.b_m * math.exp(p[k]), t_m=h.t_m * math.exp(p[nh + k]))
    for k, i in enumerate(mh):
        holes[i] = replace(holes[i], t_m=holes[i].t_m * math.exp(p[2 * nh + nk + k]))
    kr = p[2 * nh : 2 * nh + nk]
    knots = {x: r * math.exp(v) for (x, r, _lo, _hi), v in zip(KNOTS, kr, strict=True)}
    xs = sorted(set(base.profile_x_m) - set(NEW_KNOTS) | set(knots))
    xs = [x for x in xs if x <= base.length_m]
    prof = {x: r for x, r in zip(base.profile_x_m, base.profile_r_m, strict=True)
            if x not in NEW_KNOTS}  # fmt: skip
    prof.update(knots)
    return replace(
        base, profile_x_m=tuple(xs), profile_r_m=tuple(prof[x] for x in xs), holes=tuple(holes)
    )


def bounds() -> tuple[np.ndarray, np.ndarray]:
    nh, nm = len(free_holes()), len(measured_open_holes())
    lo = [math.log(0.6)] * (2 * nh) + [math.log(lo / r) for _x, r, lo, _hi in KNOTS]
    hi = [math.log(1.6)] * (2 * nh) + [math.log(hi / r) for _x, r, _lo, hi in KNOTS]
    lo += [math.log(1 - CHIMNEY_SPAN)] * nm
    hi += [math.log(1 + CHIMNEY_SPAN)] * nm
    return np.array(lo), np.array(hi)


def model_peaks(body: bn.Body, names: list[str]) -> list[list[float]]:
    bore = body.bore(reed=False)
    area = np.zeros((len(names), len(body.holes)))
    for i, n in enumerate(names):
        for h in bn.open_holes(n):
            area[i, h] = math.pi * body.holes[h].b_m ** 2
    z = bi.input_impedance(bore, area, FREQS)
    return [[f for f, _ in bi.peaks(row, FREQS, floor=0.02)] for row in z]


def cents_residuals(body: bn.Body, meas: dict[str, list[float]]) -> tuple[np.ndarray, np.ndarray]:
    """Each measured band-1 peak's cents to the nearest model peak, and its weight."""
    names = [n for n in bn.FIRST_REGISTER if n in meas]
    res, wts = [], []
    for n, m in zip(names, model_peaks(body, names), strict=True):
        mm = np.asarray(m)
        for f in meas[n]:
            if f > BAND1_HZ:
                continue
            c = 1200 * np.log2(mm / f)
            res.append(c[np.argmin(np.abs(c))] if mm.size else 600.0)
            err = 1200 / math.log(2) * DIGITIZE_HZ / f
            wts.append(1.0 / math.hypot(err, FLOOR_C))
    return np.array(res), np.array(wts)


def fit(max_nfev: int = 80, start: np.ndarray | None = None) -> dict:
    """From ``start`` (padded with zeros: an earlier fit with fewer parameters), else the
    provisional body."""
    meas = measured()
    lo, hi = bounds()
    p0 = np.zeros(lo.size)
    if start is not None:
        p0[: start.size] = np.clip(start, lo[: start.size], hi[: start.size])
    rp, _ = cents_residuals(body_from(np.zeros(lo.size)), meas)

    def fun(p: np.ndarray) -> np.ndarray:
        r, w = cents_residuals(body_from(p), meas)
        return np.concatenate([r * w, p * (PRIOR_C / math.log(1.5)) / FLOOR_C])

    r0, _ = cents_residuals(body_from(p0), meas)
    print(f"provisional {np.sqrt(np.mean(rp**2)):.0f} c, start {np.sqrt(np.mean(r0**2)):.0f} c")
    sol = least_squares(fun, p0, bounds=(lo, hi), diff_step=1e-3, max_nfev=max_nfev, xtol=1e-12,
                        verbose=1)  # fmt: skip
    r1, _ = cents_residuals(body_from(sol.x), meas)
    print(
        f"rms {np.sqrt(np.mean(r0**2)):.0f} c -> {np.sqrt(np.mean(r1**2)):.0f} c "
        f"over {r1.size} peaks"
    )
    return {
        "p": sol.x.tolist(),
        "rms_c": float(np.sqrt(np.mean(r1**2))),
        "rms0_c": float(np.sqrt(np.mean(rp**2))),
    }


def save(result: dict) -> None:
    body = body_from(np.asarray(result["p"]))
    fh = free_holes()
    doc = {
        "source": "design: optimized (tutti/woodwind/bassoon_design.py fit to Petersen 2021 "
        "Fig. 2's peaks under "
        f"480 Hz, 20 fingerings; rms {result['rms0_c']:.0f} -> {result['rms_c']:.0f} c)",
        "p": result["p"],
        "profile": [[x, r] for x, r in zip(body.profile_x_m, body.profile_r_m, strict=True)],
        "holes": {
            f"{body.holes[i].x_m * 1e3:.1f}": [body.holes[i].b_m, body.holes[i].t_m] for i in fh
        },
    }
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8", newline="\n")


def main_bassoon(tuned: bool = False) -> bn.Body:
    """The fitted body (config/woodwind/bassoon.json), or the provisional one if no fit is saved.
    ``tuned``: the tuned variant instead (bassoon_tuned: config/woodwind/bassoon_tuned.json, fitted
    to played pitch on the deep reed; a switch, off by default: the replica stays the reference)."""
    if tuned:
        from tutti.woodwind import bassoon_tuned

        return bassoon_tuned.tuned_body()
    if not CONFIG.exists():
        return bn.Body()
    return body_from(np.asarray(json.loads(CONFIG.read_text(encoding="utf-8"))["p"]))


if __name__ == "__main__":
    if sys.argv[1:2] == ["fit"]:
        warm = None
        if sys.argv[2:] == ["--warm"] and CONFIG.exists():
            warm = np.asarray(json.loads(CONFIG.read_text(encoding="utf-8"))["p"])
        save(fit(start=warm))
