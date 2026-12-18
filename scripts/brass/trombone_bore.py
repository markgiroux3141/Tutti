"""The trombone's bore and its slide, checked (docs/brass/TROMBONE_PLAN.md "The bore", "The slide").

    uv run python scripts/brass/trombone_bore.py peaks [--tuning 0.0]   # resonances, 1st position
    uv run python scripts/brass/trombone_bore.py stretch                 # the stretch vs a TMM
    uv run python scripts/brass/trombone_bore.py positions               # a semitone's extension
    uv run python scripts/brass/trombone_bore.py braden [--geo 88h] [--bem] [--workers 4]

``stretch`` is the slide's static check (TROMBONE_HORN_PLAN.md TB1): at a continuum of
extensions (not only the tables' 1 cm grid) the network's impedance peaks against an exact
transfer-matrix model of the bore at that extension (lossy cones, Keefe's wall losses), both
ended by the same load (brass.py's bell, L || R at the mouth): the peaks' cents, their heights,
and the ripple as the extension crosses the tables' points.

``braden``: a bore against Braden's measured Conn 88H (Braden 2006, Fig. 8.3's impedance and
Fig. 8.4's equivalent fundamental pitch, BIAS; data/datasheets/braden_2006_trombones.json), in
first position: the transfer-matrix model with the wall's dispersion to the mouth (L || R, as
docs/fable/trombone_ends/e3_res2.py), and with ``--bem`` to the bell's cut loaded by the bell's
boundary-element solution there, and the engine's network (no dispersion) on the same load.
``--geo``: "today" (``trombone.GEO``) or "88h" (``trombone.GEO_88H``, TROMBONE_PLAN.md "The 88H").

-> reports/brass/trombone/bore/ (peaks.json, stretch.json, positions.json, braden_<geo>.json)
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from scipy import signal

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tutti.brass import trombone as tb  # noqa: E402
from tutti.brass import trombone_slide as ts  # noqa: E402
from tutti.brass.brass import RHO, C, hz  # noqa: E402

OUT = ROOT / "reports" / "brass" / "trombone" / "bore"
F = np.arange(20.0, 1400.0, 0.25)


def save(name: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(obj, indent=1, default=float), encoding="utf-8",
                                      newline="\n")  # fmt: skip


def peaks(z: np.ndarray, f: np.ndarray = F) -> list[tuple[float, float]]:
    """The impedance's peaks: (Hz, dB re 1 MOhm), parabolic on the log magnitude."""
    lv = 20 * np.log10(np.abs(z) / 1e6)
    k, _ = signal.find_peaks(lv, prominence=1.0, distance=int(15 / (f[1] - f[0])))
    out = []
    for i in k:
        if 0 < i < f.size - 1:
            a, b, c = lv[i - 1], lv[i], lv[i + 1]
            d = 0.5 * (a - c) / (a - 2 * b + c)
            out.append((float(f[i] + d * (f[1] - f[0])), float(b - 0.25 * (a - c) * d)))
    return out


# --- an exact transfer-matrix model (the check) ------------------------------------------------

# the wall's loss without its dispersion (the boundary layer's added mass slows the wave by
# ~1.6e-3 / (r sqrt f): 37 c at 117 Hz in the slide; the net's loss filter has the loss only)
NO_DISPERSION = False


def _keefe(f: float, r: float):
    """A cylinder's characteristic impedance and complex wavenumber with wall losses (Keefe,
    JASA 75, 1984: the large-radius expansion, air at the engine's rho and c)."""
    w = 2 * math.pi * f
    eta = 1.846e-5  # air's viscosity, Pa s
    rv = r * math.sqrt(RHO * w / eta)
    zc = RHO * C / (math.pi * r * r) * (1 + 0.369 / rv - 1j * (0.369 / rv + 1.149 / rv**2))
    k = w / C * (1 + 1.045 / rv + 1.080 / rv**2 + 0.750 / rv**3) - 1j * w / C * (
        1.045 / rv + 1.080 / rv**2
    )
    if NO_DISPERSION:  # the loss alone: the phase speed c, the impedance real
        zc = RHO * C / (math.pi * r * r) + 0j
        k = w / C - 1j * w / C * (1.045 / rv + 1.080 / rv**2)
    return zc, k


def tmm(points, f_hz: np.ndarray, z_end) -> np.ndarray:
    """The input impedance of a bore of conical segments (``points`` (x, r)), each segment's
    lossy cone matrix (spherical waves; the loss of a cylinder at the segment's mean radius),
    the end loaded by ``z_end(f)``."""
    pts = [(x, r) for x, r in points]
    out = np.zeros(f_hz.size, complex)
    ze = np.asarray(z_end(f_hz), complex)
    for n, f in enumerate(f_hz):
        z = ze[n]
        for (x0, r0), (x1, r1) in zip(pts[-2::-1], pts[:0:-1], strict=True):
            ln = x1 - x0
            if ln <= 0:
                continue
            zc0, k = _keefe(f, 0.5 * (r0 + r1))
            # the loss's factor on the characteristic impedance (Keefe's at the mean radius)
            loss = zc0 / (RHO * C / (math.pi * (0.5 * (r0 + r1)) ** 2))
            ckl, skl = np.cos(k * ln), np.sin(k * ln)
            if abs(r1 - r0) < 1e-9:  # a cylinder
                a, b, c, d = ckl, 1j * zc0 * skl, 1j * skl / zc0, ckl
            else:  # a cone: signed distances from the apex to each end
                x_a = r0 * ln / (r1 - r0)
                x_b = x_a + ln
                rc = RHO * C * loss / (math.pi * r0 * r1)
                a = x_b / x_a * ckl - skl / (k * x_a)
                d = x_a / x_b * ckl + skl / (k * x_b)
                b = 1j * rc * skl
                # from a d - b c = 1 (the cone's reciprocity)
                c = (
                    1j
                    / rc
                    * (skl * (1 + 1 / (k * k * x_a * x_b)) - ckl * (1 / (k * x_a) - 1 / (k * x_b)))
                )
            z = (a * z + b) / (c * z + d)
        out[n] = z
    return out


def lr_end(r_m: float):
    """brass.py's bell at a mouth of radius r: L || R (L the end correction 0.61 r)."""
    s = math.pi * r_m * r_m
    l_b = RHO * 0.61 * r_m / s
    r_b = RHO * C / s
    return lambda f: 1.0 / (1.0 / r_b + 1.0 / (1j * 2 * np.pi * np.asarray(f) * l_b))


# --- the steps ---------------------------------------------------------------------------------


def step_peaks(tuning_m: float) -> None:
    geo = tb.Geometry(tuning_m=tuning_m)
    sn = ts.build(geo, cut_z_m=0.0)
    z = ts.impedance(sn, 0.0, F, ts.mouth_admittance(sn))
    pk = peaks(z)
    base = hz(tb.FUNDAMENTAL_MIDI)
    rows = []
    for n, (f, db) in enumerate(pk, start=1):
        c = round(tb.cents(f, n * base), 1) if n > 1 else None
        rows.append({"n": n, "hz": round(f, 2), "db": round(db, 1), "cents_vs_nominal": c})
    xa, xb = geo.stretch_span(0.0)
    h = geo.horn(0.0).main
    # Myers's C: the share of the length before the bell's expansion begins (the tuning slide)
    x_exp = geo.stretch_span(0.0)[1] + tb.GOOSENECK_M
    res = {
        "tuning_m": tuning_m,
        "length_m": round(h.length_m, 4),
        "slide_m": round(xb - xa, 4),
        "cup_cm3": round(tb.cup_cm3(), 2),
        "myers_c": round(x_exp / h.length_m, 3),
        "nodes": int(sn.net.n_nodes),
        "slide_cells": int(sn.cells.size),
        "peaks": rows,
    }
    for r in rows:
        print(r)
    print({k: v for k, v in res.items() if k != "peaks"})
    save(f"peaks_t{tuning_m:+.3f}", res)


def step_stretch(exts=None) -> None:
    geo = tb.Geometry()
    sn = ts.build(geo, cut_z_m=0.0)
    y = ts.mouth_admittance(sn)
    # the TMM's load: the same L || R at the mouth, with the bore past the last node in it
    if exts is None:
        exts = np.round(
            np.r_[np.arange(0.0, 0.601, 0.05), 0.105, 0.2525, 0.3333, 0.4475, 0.5999], 4
        )
    f = np.arange(40.0, 1000.0, 0.1)
    rows = []
    for e in sorted({float(v) for v in exts}):
        z_net = ts.impedance(sn, e, f, y)
        pts = geo.points(e)
        r_mouth = pts[-1][1]
        z_tmm = tmm(pts, f, lr_end(r_mouth))
        pn, pt = peaks(z_net, f), peaks(z_tmm, f)
        n = min(len(pn), len(pt), 10)
        dc = [round(tb.cents(pn[k][0], pt[k][0]), 2) for k in range(n)]
        dh = [round(pn[k][1] - pt[k][1], 2) for k in range(n)]
        rows.append({"ext_m": e, "cents": dc, "height_db": dh,
                     "net_hz": [round(p[0], 2) for p in pn[:n]]})  # fmt: skip
        print(f"ext {e:.4f}: cents {dc}  height {dh}", flush=True)
    save("stretch_no_dispersion" if NO_DISPERSION else "stretch", {"rows": rows})


def step_positions(tuning_m: float) -> None:
    """The extension that lowers resonances 2-8 by 1-6 semitones in the mean (where a player's
    positions lie, before the lips: they place the slide by ear)."""
    geo = tb.Geometry(tuning_m=tuning_m)
    sn = ts.build(geo, cut_z_m=0.0)
    y = ts.mouth_admittance(sn)
    f = np.arange(40.0, 700.0, 0.1)

    def res(e):
        return [p[0] for p in peaks(ts.impedance(sn, e, f, y), f)[1:8]]

    r0 = np.array(res(0.0))
    out = []
    lo = 0.0
    for k in range(1, 7):
        target = 100.0 * k
        a, b = lo, 0.6
        for _ in range(24):
            mid = 0.5 * (a + b)
            dc = float(np.mean([tb.cents(r0[j], v) for j, v in enumerate(res(mid))]))
            if dc < target:
                a = mid
            else:
                b = mid
        e = 0.5 * (a + b)
        each = [round(tb.cents(r0[j], v), 1) for j, v in enumerate(res(e))]
        out.append({"position": k + 1, "ext_m": round(e, 4), "cents_down_by_resonance": each})
        print(out[-1], flush=True)
        lo = e
    save(f"positions_t{tuning_m:+.3f}", {"tuning_m": tuning_m, "positions": out})


# Braden 2006 Fig. 8.4: the 88H's measured equivalent fundamental pitch (F = 58.3 Hz), cents
BRADEN_F_HZ = 58.3


def braden_measured() -> tuple[dict[int, float], list[tuple[float, float]]]:
    """(Fig. 8.4's measured EFP by resonance, Fig. 8.3's measured peaks (Hz, Pa s / m^3))
    (docs/fable/trombone_ends/e5_mouthpiece.py's reading of Fig. 8.3)."""
    d = json.loads(
        (ROOT / "data/datasheets/braden_2006_trombones.json").read_text(encoding="utf-8")
    )
    efp = {int(k): float(v) for k, v in d["fig8_4_88h_efp_F58.3"]["measured"].items()}
    a = np.array(d["fig8_3_88h_impedance_hz_kohm"]["measured"])
    a = a[np.argsort(a[:, 0])]
    f = np.arange(20, 900, 0.25)
    z = np.interp(f, a[:, 0], a[:, 1]) * 1e3  # kOhm -> Pa s / m^3
    k, _ = signal.find_peaks(z, prominence=0.05 * z.max(), distance=80)
    return efp, [(float(f[i]), float(z[i])) for i in k]


def against_braden(z: np.ndarray, f: np.ndarray) -> dict:
    """A bore's peaks 1-10 against the 88H's: EFP re peak 4 (cents; and absolute), the height
    over the measured peak's (dB)."""
    efp_m, pk_m = braden_measured()
    pk = peaks(z, f)[:10]
    efp = {n: 1200 * math.log2(pk[n - 1][0] / (n * BRADEN_F_HZ)) for n in range(1, len(pk) + 1)}
    rows = []
    for n in range(2, min(len(pk), 10) + 1):
        hm = 20 * math.log10(pk_m[n - 1][1] / 1e6) if n - 1 < len(pk_m) else math.nan
        rows.append({
            "n": n, "hz": round(pk[n - 1][0], 2), "efp": round(efp[n], 1),
            "efp_re4": round(efp[n] - efp[4], 1),
            "meas_efp_re4": round(efp_m[n] - efp_m[4], 1) if n in efp_m else None,
            "efp_re4_off": round((efp[n] - efp[4]) - (efp_m[n] - efp_m[4]), 1)
            if n in efp_m else None,
            "db_over": round(pk[n - 1][1] - hm, 1),
        })  # fmt: skip
    return {"rows": rows}


def step_braden(which: str, bem: bool, workers: int) -> None:
    from tutti.brass import trombone_lab as lab

    geo = tb.GEO_88H if which == "88h" else tb.GEO
    pts = list(geo.points(0.0))
    f = np.arange(30.0, 700.0, 0.25)
    res: dict = {"geo": which, "length_m": round(pts[-1][0], 4), "slide_m": geo.slide_m(0.0)}
    if which == "88h":
        mp = geo.mouthpiece_mm()
        mpts = [(x * 1e-3, r * 1e-3) for x, r in mp]
        fp = np.arange(200.0, 1500.0, 0.5)
        zp = np.abs(tmm(mpts, fp, lr_end(mpts[-1][1])))
        res["cup_cm3"] = round(tb.cup_of(mp), 2)
        res["pop_hz"] = float(fp[int(np.argmax(zp))])
    else:
        res["cup_cm3"] = round(tb.cup_cm3(), 2)
    cases = {"tmm_mouth": tmm(pts, f, lr_end(pts[-1][1]))}
    if bem:
        from scipy.interpolate import CubicSpline

        from tutti.brass import horn_radiation as hr

        rad = lab.rad_for(geo, "power")
        r = hr.bem(rad, workers)
        # the cut where the bell's radius is the BEM's (``rad.cut_r_m``), on the bore's last rise
        xs = np.array([p[0] for p in pts])
        rs = np.array([p[1] for p in pts])
        k = int(np.flatnonzero(rs < rad.cut_r_m)[-1])
        x_cut = float(np.interp(rad.cut_r_m, rs[k : k + 2], xs[k : k + 2]))
        cut = [p for p in pts if p[0] < x_cut] + [(x_cut, rad.cut_r_m)]
        zr = CubicSpline(r["f_hz"], r["z"].real)
        zi = CubicSpline(r["f_hz"], r["z"].imag)
        cases["tmm_bem"] = tmm(cut, f, lambda ff: zr(ff) + 1j * zi(ff))
        prep = ts.prepare(geo, rad, workers)
        cases["net_bem"] = ts.impedance(
            prep.sn, 0.0, f, lambda ff: ts.end_admittance(prep, ff, rad)
        )
        res["cut_x_m"] = round(x_cut, 4)
    for name, z in cases.items():
        res[name] = against_braden(z, f)
        rows = res[name]["rows"]
        print(
            f"{which} {name}: EFP re 4 (ours / measured):",
            " ".join(f"{q['n']}:{q['efp_re4']:+.0f}/{q['meas_efp_re4']:+.0f}" for q in rows),
        )
        print(f"{' ' * len(which)} {name}: dB over the 88H's peaks:",
              " ".join(f"{q['n']}:{q['db_over']:+.1f}" for q in rows))  # fmt: skip
    print({k: v for k, v in res.items() if not isinstance(v, dict)})
    save(f"braden_{which}", res)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("step", choices=("peaks", "stretch", "positions", "braden"))
    ap.add_argument("--geo", default="today", choices=("today", "88h"))
    ap.add_argument("--bem", action="store_true", help="braden: with the bell's BEM load")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument(
        "--no-dispersion", action="store_true", help="the TMM's loss without its dispersion"
    )
    ap.add_argument("--tuning", type=float, default=0.0)
    a = ap.parse_args()
    if a.step == "peaks":
        step_peaks(a.tuning)
    elif a.step == "stretch":
        global NO_DISPERSION
        NO_DISPERSION = a.no_dispersion
        step_stretch([0.0, 0.2, 0.4, 0.6] if a.no_dispersion else None)
    elif a.step == "braden":
        step_braden(a.geo, a.bem, a.workers)
    else:
        step_positions(a.tuning)


if __name__ == "__main__":
    main()
