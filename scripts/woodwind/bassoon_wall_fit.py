"""The bassoon's wall loss fitted to Grothe's measured input impedance (docs/woodwind/
BASSOON_PP_HANDOFF.md, lead 1): thesis Fig. 2.14 (e) B♭1, all holes shut, and (g) F3, all open,
`data/datasheets/grothe_2014_fig2_14_impedance.csv`, at the bocal's tip.

The measured peaks are broader than the engine's (B♭1's first: Q 8.5 against 32), and their Q
climbs with frequency (8.5 -> 33 over the first six) where the engine's barely moves. Grothe's
own plane-wave model, with the boundary-layer loss alone, gets 11 on his bassoon. The fit:
- the boundary layer's thermal share as a shunt (``WallLoss.thermal``: a physics correction, not a
  free parameter);
- its loss x ``scale`` (rough walls);
- a frequency-independent shunt ``shunt_np_m`` (leaks, porous wood: the low peaks' extra loss).
The objective: the heights (dB) and the Q (as 20 log10 Q) of B♭1's first six peaks and F3's
first, model at the bocal's input (our x = 0, Grothe's reference plane) against the measured.

    uv run python scripts/woodwind/bassoon_wall_fit.py           # ~3 min
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy import optimize

from tutti.woodwind import bassoon as bn
from tutti.woodwind import bore_impedance as bi
from tutti.woodwind.bassoon_design import main_bassoon

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports/woodwind/bassoon/pp"
FREQS = np.linspace(30.0, 700.0, 20000)
N_BB1 = 6


def peak_q(z: np.ndarray, n: int) -> list[tuple[float, float, float]]:
    """(Hz, Q from the -3 dB points, dB re 1 Pa s / m^3) of the first n peaks of |z| on FREQS."""
    db = 20 * np.log10(np.abs(z))
    k = np.flatnonzero((db[1:-1] > db[:-2]) & (db[1:-1] >= db[2:])) + 1
    k = k[db[k] > db.max() - 40]
    out = []
    for c in k:
        top = db[c]
        lo = c
        while lo > 0 and db[lo] > top - 3:
            lo -= 1
        hi = c
        while hi < db.size - 1 and db[hi] > top - 3:
            hi += 1
        if db[lo] > top - 3 or db[hi] > top - 3 or top - min(db[lo:c].min(), db[c:hi].min()) < 3:
            continue
        out.append((float(FREQS[c]), float(FREQS[c] / (FREQS[hi] - FREQS[lo])), float(top)))
        if len(out) == n:
            break
    return out


def grothe(fing: str, curve: str = "exp") -> np.ndarray:
    """Fig. 2.14's curve on FREQS: the digitized stair's upper envelope per drawing column."""
    pts = []
    with open(ROOT / "data/datasheets/grothe_2014_fig2_14_impedance.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["fingering"] == fing and r["curve"] == curve:
                pts.append((float(r["f_hz"]), float(r["z_pa_s_m3"])))
    fz = np.array(pts)
    xs = np.unique(fz[:, 0])
    top = np.array([fz[fz[:, 0] == x, 1].max() for x in xs])
    return np.interp(FREQS, xs, top)


def setup():
    body = main_bassoon()
    area = np.zeros((2, len(body.holes)))
    for i, n in enumerate(("A#1", "F3")):
        for h in bn.open_holes(n):
            area[i, h] = math.pi * body.holes[h].b_m ** 2
    return body.bore(reed=False), area


def model(bore, area, wall: bi.WallLoss | None):
    z = bi.input_impedance(bore, area, FREQS, wall=wall)
    return peak_q(z[0], N_BB1), peak_q(z[1], 1)


def residuals(pa, pf, ga, gf) -> np.ndarray:
    r = [m[2] - g[2] for m, g in zip(pa, ga, strict=True)]
    r += [20 * math.log10(m[1] / g[1]) for m, g in zip(pa, ga, strict=True)]
    r += [pf[0][2] - gf[0][2], 20 * math.log10(pf[0][1] / gf[0][1])]
    return np.array(r)


def fmt(pk) -> str:
    return "  ".join(f"{f:.0f} Hz Q {q:.1f} {d:.1f} dB" for f, q, d in pk)


def main() -> None:
    bore, area = setup()
    ga, gf = peak_q(grothe("A#1"), N_BB1), peak_q(grothe("F3"), 1)
    na, nf = peak_q(grothe("A#1", "num"), N_BB1), peak_q(grothe("F3", "num"), 1)
    print("Grothe measured Bb1:", fmt(ga))
    print("Grothe measured F3 :", fmt(gf))
    print("Grothe computed Bb1:", fmt(na))
    print("Grothe computed F3 :", fmt(nf))
    runs = {}

    def show(name: str, wall: bi.WallLoss | None) -> None:
        pa, pf = model(bore, area, wall)
        r = residuals(pa, pf, ga, gf)
        rms = float(np.sqrt(np.mean(r**2)))
        print(f"{name}: {wall}  rms {rms:.2f}\n  Bb1: {fmt(pa)}\n  F3 : {fmt(pf)}")
        runs[name] = {
            "wall": None if wall is None else wall.__dict__,
            "rms": rms,
            "bb1": pa,
            "f3": pf,
        }

    show("engine", None)
    show("thermal", bi.WallLoss(thermal=True))

    def res(x, shunt: bool):
        w = bi.WallLoss(scale=x[0], thermal=True, shunt_np_m=x[1] if shunt else 0.0)
        return residuals(*model(bore, area, w), ga, gf)

    s1 = optimize.least_squares(res, [1.8], bounds=([0.5], [6.0]), args=(False,), diff_step=0.03)
    show("thermal x scale", bi.WallLoss(scale=float(s1.x[0]), thermal=True))
    s2 = optimize.least_squares(
        res, [1.2, 0.03], bounds=([0.5, 0.0], [6.0, 1.0]), args=(True,), diff_step=0.03
    )
    best = bi.WallLoss(scale=float(s2.x[0]), thermal=True, shunt_np_m=float(s2.x[1]))
    show("thermal x scale + shunt", best)
    OUT.mkdir(parents=True, exist_ok=True)
    doc = {
        "source": "Grothe 2014 thesis Fig. 2.14 (e, g), measured; the heights and Q of B♭1's "
        "first six peaks and F3's first",
        "grothe_measured": {"bb1": ga, "f3": gf},
        "grothe_computed": {"bb1": na, "f3": nf},
        "runs": runs,
        "fit": best.__dict__,
    }
    (OUT / "wall_fit.json").write_text(
        json.dumps(doc, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"-> {OUT / 'wall_fit.json'}")


if __name__ == "__main__":
    main()
