"""The tuba's T2 (docs/brass/TUBA_PLAN.md "T2"): the bell by boundary elements, no hand
(``tutti/brass/tuba_radiation.py`` on ``horn_bell``).

    uv run python scripts/brass/tuba_bell.py time --cut 0.08 --band 0   # one chunk, timed
    uv run python scripts/brass/tuba_bell.py cuts --cuts 0.08 0.06      # the input impedance
    uv run python scripts/brass/tuba_bell.py solve                      # the loop's grid
    uv run python scripts/brass/tuba_bell.py check                      # the fitted load

``cuts``: the open tuba's input impedance with the bell's solution as the end load (no fitted
load in between), for each cut, against the BE994's measured curve and against the 1D model the
bore was fitted on (``impedance.input_impedance``'s L || R end): the 12 resonances in cents, the
peaks' heights in dB. Two cuts that agree say the 1D bore between them is right.
``solve`` and ``check`` are on the tube the loop plays, the bore refitted on the solved bell
(``tuba_bore.frozen``): ``check`` its input impedance with the fitted rational load the loop
plays (``tuba_radiation.prepare``), against the BEM's own admittance.

-> reports/brass/tuba2/t2/
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scipy.interpolate import CubicSpline  # noqa: E402

from tutti.brass import horn_bell as hb  # noqa: E402
from tutti.brass import horn_radiation as hr  # noqa: E402
from tutti.brass import impedance, radiation, tuba  # noqa: E402
from tutti.brass import tuba_lab as lab  # noqa: E402
from tutti.brass import tuba_radiation as tr  # noqa: E402

sys.path.insert(0, str(ROOT / "scripts" / "brass"))
import tuba_mouthpiece as tm  # noqa: E402

OUT = ROOT / "reports" / "brass" / "tuba2" / "t2"
F_BEM = np.arange(10.0, 600.1, 10.0)  # the bell's solution for the impedance, splined between
F = np.arange(20.0, 520.0, 0.25)


def save(name: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(obj, indent=1), encoding="utf-8", newline="\n")
    print(f"-> {OUT / name}", flush=True)


def rad_at(cut_r_m: float) -> tr.TubaRadiation:
    return tr.TubaRadiation(profile=tuple(zip(*_main(), strict=True)), cut_r_m=cut_r_m)


def _main():
    h = lab.tube().horn().main
    return h.x_m, h.r_m


def z_bem(cut_r_m: float, workers: int, f: np.ndarray = F) -> np.ndarray:
    """|Z| of the open tuba with the BEM bell (cut at ``cut_r_m``) as its end."""
    rad = rad_at(cut_r_m)
    horn = lab.tube().horn()
    r = tr.bem(rad, F_BEM, workers=workers)
    f_b, y, _m, hc, net = hr.end_admittance(rad, horn, r)
    re, im = CubicSpline(f_b, y.real), CubicSpline(f_b, y.imag)
    with tuba.engine():
        z, _ = radiation.horn_response(hc, np.zeros(tuba.N_VALVES), f, net,
                                       lambda ff: re(ff) + 1j * im(ff))  # fmt: skip
    return np.abs(z)


def z_1d(f: np.ndarray = F) -> np.ndarray:
    with tuba.engine():
        return np.abs(impedance.input_impedance(lab.tube().horn(), np.zeros(tuba.N_VALVES), f))


def row(meas: list, z: np.ndarray) -> dict:
    c = tm.compare(meas, tm.peaks(F, z, floor=0.0))
    hi = np.array([f for f, _ in meas]) > 300.0
    return {"cents": [round(float(v), 1) for v in c["cents"]],
            "rms_c": round(float(np.sqrt(np.mean(c["cents"] ** 2))), 2),
            "rms_2_12_c": round(float(np.sqrt(np.mean(c["cents"][1:] ** 2))), 2),
            "height_db": [round(float(v), 1) for v in c["db"]],
            "height_db_above_300": round(float(np.mean(c["db"][hi])), 2),
            "height_db_under_300": round(float(np.mean(c["db"][~hi])), 2)}  # fmt: skip


def above_300(z: np.ndarray) -> list:
    """Every peak 300-500 Hz, no floor (the measured curve's past 353 Hz are under 4 MOhm)."""
    return [(round(f, 1), round(v / 1e6, 2)) for f, v in tm.peaks(F, z, floor=0.0) if f > 300]


def step_time(cut: float, band: int, nf: int) -> None:
    import psutil

    body = rad_at(cut).body_obj()
    top, panel = hb.BANDS[band]
    lo = 0.0 if band == 0 else hb.BANDS[band - 1][0]
    phi = hb._phi_for(top, max(body.r_m) + body.wall_m)
    fs = np.linspace(max(lo, 50.0) + 25.0, top, nf)
    args = (body, None, panel, phi, fs[:1], (1.0, 1.524), tuple(range(0, 181, 5)))
    t0 = time.perf_counter()
    out = hb._chunk(args)
    t1 = time.perf_counter()
    hb._chunk((*args[:4], fs, *args[5:]))
    t2 = time.perf_counter()
    per_f = (t2 - t1 - (t1 - t0)) / max(nf - 1, 1)
    res = {"cut_r_m": cut, "band": band, "panels": int(out["n"]), "phi": phi,
           "s_a_frequency": round(per_f, 2), "s_build": round(t1 - t0 - per_f, 2),
           "peak_gb": round(psutil.Process().memory_info().peak_wset / 1e9, 2)}  # fmt: skip
    print(res)
    save(f"time_cut{cut * 1e3:.0f}_band{band}.json", res)


def step_cuts(cuts: list[float], workers: int) -> None:
    meas = tm.measured()
    z1 = z_1d()
    out = {"measured_hz": [round(f, 2) for f, _ in meas],
           "measured_above_300": above_300(_measured_on_f()),
           "one_d": {**row(meas, z1), "above_300": above_300(z1)}, "bem": {}}  # fmt: skip
    print("1D:", out["one_d"])
    zs = {}
    for c in cuts:
        t0 = time.perf_counter()
        zs[c] = z_bem(c, workers)
        out["bem"][f"{c * 1e3:.0f}mm"] = {
            **row(meas, zs[c]),
            "above_300": above_300(zs[c]),
            "minutes": round((time.perf_counter() - t0) / 60, 1),
        }
        print(f"cut {c * 1e3:.0f} mm:", out["bem"][f"{c * 1e3:.0f}mm"], flush=True)
    if len(cuts) > 1:
        a, b = zs[cuts[0]], zs[cuts[1]]
        pa = tm.peaks(F, a, floor=0.0)
        pb = tm.peaks(F, b, floor=0.0)
        n = min(len(pa), len(pb), 14)
        out["between_cuts_c"] = [round(1200 * float(np.log2(pa[k][0] / pb[k][0])), 2)
                                 for k in range(n)]  # fmt: skip
        print("between the cuts (c):", out["between_cuts_c"])
    save("cuts.json", out)


def _measured_on_f() -> np.ndarray:
    d = np.loadtxt(tuba.MEASURED_Z, delimiter=",", skiprows=1)
    return np.interp(F, d[:, 0], d[:, 1])


def played() -> tuple:
    """The tube the loop plays: the bore refitted on the solved bell (``tuba_bore.frozen``),
    its horn and its radiation."""
    from tutti.brass import tuba_bore as tb

    horn = tb.frozen().horn()
    return horn, tb.rad_of(horn)


def step_solve(workers: int) -> None:
    horn, rad = played()
    t0 = time.perf_counter()
    tr.prepare(horn, rad, workers=workers)
    minutes = (time.perf_counter() - t0) / 60
    print(f"the loop's grid solved and the load fitted in {minutes:.1f} min")


def step_check(workers: int) -> None:
    """The 12 resonances with the fitted load against the BEM's own admittance and the
    measured; the load's fit report."""
    from tutti.brass import tuba_bore as tb

    horn, rad = played()
    prep = tr.prepare(horn, rad, workers=workers)
    meas = tm.measured()
    zb = np.abs(tb.z_in(horn, np.zeros(tuba.N_VALVES), F))
    with tuba.engine():
        zf, _ = radiation.horn_response(prep.horn, np.zeros(tuba.N_VALVES), F, prep.net,
                                        lambda ff: prep.load.y(2j * np.pi * ff))  # fmt: skip
    zf = np.abs(zf)
    pb, pf = tm.peaks(F, zb, floor=0.0), tm.peaks(F, zf, floor=0.0)
    n = min(len(pb), len(pf), 14)
    out = {"fitted_load": {**row(meas, zf), "above_300": above_300(zf)},
           "bem_end": {**row(meas, zb), "above_300": above_300(zb)},
           "load_vs_bem_c": [round(1200 * float(np.log2(pf[k][0] / pb[k][0])), 2)
                             for k in range(n)],
           "load_vs_bem_db": [round(20 * float(np.log10(pf[k][1] / pb[k][1])), 2)
                              for k in range(n)],
           "load_report": prep.report}  # fmt: skip
    print(json.dumps({k: v for k, v in out.items() if k != "load_report"}, indent=1))
    save("check.json", out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("cmd", choices=("time", "cuts", "solve", "check"))
    ap.add_argument("--cut", type=float, default=tr.CUT_R_M)
    ap.add_argument("--cuts", type=float, nargs="+", default=[0.08, 0.06])
    ap.add_argument("--band", type=int, default=0)
    ap.add_argument("--nf", type=int, default=3)
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    if a.cmd == "time":
        step_time(a.cut, a.band, a.nf)
    elif a.cmd == "cuts":
        step_cuts(a.cuts, a.workers)
    elif a.cmd == "solve":
        step_solve(a.workers)
    else:
        step_check(a.workers)


if __name__ == "__main__":
    main()
