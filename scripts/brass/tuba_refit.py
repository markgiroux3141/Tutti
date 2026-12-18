"""The tuba's bore refitted on the solved bell (docs/brass/TUBA_PLAN.md "T2: the bore refitted on
the solved bell"; ``tutti/brass/tuba_bore.py``).

    uv run python scripts/brass/tuba_refit.py start    # the start reproduces the first fit
    uv run python scripts/brass/tuba_refit.py fit      # evolution, then Nelder-Mead
    uv run python scripts/brass/tuba_refit.py tune     # the loops cut, then frozen
    uv run python scripts/brass/tuba_refit.py check    # the frozen tube against the measured

``start``: the first fit's bore written in the new family (its branch's radii at the new knots,
the bell its own last 0.75 m) against the first fit itself: the profile's largest radius
difference, both bodies' keys (one bell solution for both), and both errors with the solved bell.
``fit``: ``tuba.fit_bore``'s method (a seeded differential evolution in ``BOUNDS`` from the
start, then a bounded Nelder-Mead) on ``tuba_bore.error``. ``tune``: ``tuba.tune``'s rule (each
loop alone puts the 4th resonance its interval lower) with the solved bell, then the config.

-> reports/brass/tuba2/t2/refit_*.json, config/brass/tuba_bore_bem.json
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "brass"))

from tutti.brass import tuba  # noqa: E402
from tutti.brass import tuba_bore as tb  # noqa: E402
from tutti.brass import tuba_lab as lab  # noqa: E402

OUT = ROOT / "reports" / "brass" / "tuba2" / "t2"
SEED = 20261216
# The search box: the branch before the bell, its radius at tuba_bore.KNOT_Y, the leadpipe's and
# the valve section's lengths (m). Design: the first fit's box (tuba.BORE_BOUNDS) carried to the
# shorter branch, its radii capped under the bell's 62 mm start, the leadpipe's floor lowered
# to 0.25 m (the first fit's polish left the box at 0.36 m) and the valve section's raised to
# 0.52 m (the fourth valve's windway ends 0.50 m in; the first fit's 0.526 m inside).
BOUNDS = (
    (2.6, 4.4),
    (0.0095, 0.025),
    (0.012, 0.045),
    (0.015, 0.060),
    (0.020, 0.062),
    (0.25, 1.3),
    (0.52, 1.6),
)
_BELL: tuple | None = None


def bell() -> tuple:
    global _BELL
    if _BELL is None:
        _BELL = tb.first_bell()
    return _BELL


def bore_of(x) -> tb.Bore:
    return tb.Bore(float(x[0]), tuple(float(v) for v in x[1:5]), float(x[5]), float(x[6]), bell())


def x_of(b: tb.Bore) -> np.ndarray:
    return np.array([b.branch_m, *b.knots_r_m, b.leadpipe_m, b.valve_section_m])


def _inset() -> tuple[np.ndarray, np.ndarray]:
    """The box shrunk by 1e-6 of each side: scipy's scaling reads a start on an edge as out."""
    lo, hi = np.array(BOUNDS).T
    return lo + 1e-6 * (hi - lo), hi - 1e-6 * (hi - lo)


def err(x) -> float:
    return tb.error(bore_of(x))


def start_bore() -> tb.Bore:
    """The first fit in the new family: the branch before the bell, its radius at the new
    knots read off the first fit's branch."""
    old = lab.BRANCH
    pre = old.length_m - tb.BELL_M
    y_old = np.array(tb.KNOT_Y) * pre / old.length_m
    knots = tuple(float(v) for v in tuba.branch_radius(old, y_old))
    return tb.Bore(pre, knots, old.leadpipe_m, old.valve_section_m, bell())


def save(name: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(obj, indent=1), encoding="utf-8", newline="\n")
    print(f"-> {OUT / name}", flush=True)


def report(b: tb.Bore) -> dict:
    c = tb.resonance_cents(b)
    return {
        "branch_m": b.branch_m,
        "knots_r_m": list(b.knots_r_m),
        "leadpipe_m": b.leadpipe_m,
        "valve_section_m": b.valve_section_m,
        "length_m": round(b.profile().length_m, 4),
        "cents": [round(float(v), 2) for v in c],
        "rms_c": round(float(np.sqrt(np.nanmean(c**2))), 2),
        "valve_spread_c": round(tb.valve_spread_cents(b), 2),
        "valve_shifts_c": np.round(tb.valve_shifts(b), 1).tolist(),
        "error": round(tb.error(b), 3),
    }


def step_start() -> None:
    b = start_bore()
    old_h = lab.tube().horn().main
    new = b.profile()
    xo, ro = np.array(old_h.x_m), np.array(old_h.r_m)
    xn, rn = np.array(new.x_m), np.array(new.r_m)
    grid = np.linspace(0.0, xo[-1], 20001)
    dr = np.abs(np.interp(grid, xo, ro) - np.interp(grid, xn, rn))
    k_old = tb.rad_of(lab.tube().horn()).body_obj().key()
    k_new = tb.rad_of(tb.horn_of(b, tuba.loop_guess())).body_obj().key()
    t0 = time.perf_counter()
    rep = report(b)
    out = {
        "length_old_m": round(float(xo[-1]), 6),
        "length_new_m": round(float(xn[-1]), 6),
        "max_dr_mm": round(float(dr.max() * 1e3), 4),
        "at_x_m": round(float(grid[int(np.argmax(dr))]), 3),
        "body_keys": [k_old, k_new],
        "one_bell": k_old == k_new,
        "start": rep,
        "first_minutes": round((time.perf_counter() - t0) / 60, 2),
    }
    t0 = time.perf_counter()
    report(b)
    out["seconds_an_evaluation"] = round(time.perf_counter() - t0, 2)
    print(json.dumps(out, indent=1))
    save("refit_start.json", out)


def step_fit(workers: int, maxiter: int) -> None:
    from concurrent.futures import ProcessPoolExecutor

    from scipy.optimize import differential_evolution, minimize

    b0 = start_bore()
    tb.error(b0)  # the bell's solution in the cache before the pool reads it
    x0 = x_of(b0)
    t0 = time.perf_counter()
    with ProcessPoolExecutor(workers) as ex:
        res = differential_evolution(
            err, BOUNDS, x0=np.clip(x0, *_inset()),
            popsize=10, maxiter=maxiter, tol=1e-4, seed=SEED, polish=False,
            updating="deferred", workers=ex.map, disp=True,
        )  # fmt: skip
    print(f"evolution: {res.fun:.2f} after {res.nfev} evaluations", flush=True)
    res2 = minimize(err, res.x, method="Nelder-Mead", bounds=BOUNDS,
                    options={"xatol": 1e-5, "fatol": 0.01, "maxfev": 300})  # fmt: skip
    x = res2.x if res2.fun < res.fun else res.x
    b = bore_of(x)
    out = {
        "start": report(b0),
        "fit": report(b),
        "evolution": round(float(res.fun), 3),
        "polish": round(float(res2.fun), 3),
        "evaluations": int(res.nfev + res2.nfev),
        "minutes": round((time.perf_counter() - t0) / 60, 1),
        "bounds": BOUNDS,
        "seed": SEED,
    }
    print(json.dumps(out["fit"], indent=1))
    save("refit_fit.json", out)


TUNE_PARTIAL = tuba.TUNE_PARTIAL


def resonance_near(tube: tb.Tube, valves: np.ndarray, near_hz: float) -> float:
    f = np.arange(0.85 * near_hz, 1.15 * near_hz, 0.1)
    r = tb.resonances(tube.horn(), valves, f)
    return float(r[np.argmin(np.abs(r - near_hz))])


def tune(bore: tb.Bore) -> tuple[tb.Tube, dict]:
    """``tuba.tune`` with the solved bell: each loop alone puts the 4th resonance INTERVALS
    lower than the open horn's (secant on its length)."""
    loops = list(lab.LOOPS_M)
    tube = tb.Tube(bore, tuple(loops))
    f4 = resonance_near(tube, np.zeros(tuba.N_VALVES), tb.MEASURED_HZ[TUNE_PARTIAL - 1])
    for k in range(tuba.N_VALVES):
        target = f4 * 2 ** (-tuba.INTERVALS[k] / 12)
        v = np.zeros(tuba.N_VALVES)
        v[k] = 1.0

        def miss(length: float, k=k, target=target, v=v) -> float:
            t = tb.Tube(bore, tuple(loops[:k] + [length] + loops[k + 1 :]))
            return 1200 * math.log2(resonance_near(t, v, target) / target)

        xa, xb = loops[k], loops[k] * 1.03
        fa = miss(xa)
        for _ in range(12):
            fb = miss(xb)
            print(f"  valve {k + 1} loop {xb * 1000:.1f} mm: {fb:+.2f} c", flush=True)
            if abs(fb) < 0.2 or fb == fa:
                break
            step = max(-0.3 * xb, min(0.3 * xb, -fb * (xb - xa) / (fb - fa)))
            xa, xb, fa = xb, xb + step, fb
        loops[k] = xb
    return tb.Tube(bore, tuple(loops)), {"open_4th_hz": f4}


def step_tune() -> None:
    d = json.loads((OUT / "refit_fit.json").read_text(encoding="utf-8"))["fit"]
    bore = tb.Bore(d["branch_m"], tuple(d["knots_r_m"]), d["leadpipe_m"], d["valve_section_m"],
                   bell())  # fmt: skip
    tube, info = tune(bore)
    doc = {
        "about": (
            "The B flat tuba's tube refitted with the bell by boundary elements as its end "
            "(docs/brass/TUBA_PLAN.md 'T2'; tutti/brass/tuba_bore.py, scripts/brass/tuba_refit.py, "
            "2026-12-16): the first fit's family before the bell (config/brass/tuba_bore.json), "
            "its last 0.75 m held as solved (tuba_radiation, cut at r = 80 mm), fitted to the "
            "BE994's measured resonances (Matteoli et al. 2022, Fig. 3a) and the valves' spread; "
            "the four plain valves' loops cut on the 4th resonance (tuba.tune's rule)."
        ),
        "bore": {
            "branch_m": bore.branch_m,
            "knots_r_m": list(bore.knots_r_m),
            "leadpipe_m": bore.leadpipe_m,
            "valve_section_m": bore.valve_section_m,
            "bell": [list(p) for p in bore.bell],
        },
        "loops_m": list(tube.loops_m),
        "fit": d,
        **info,
    }
    tb.CONFIG.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"-> {tb.CONFIG}")


def step_check() -> None:
    import tuba_bell as tbl
    import tuba_mouthpiece as tm

    tube = tb.frozen()
    meas = tm.measured()
    z = np.abs(tb.z_in(tube.horn(), np.zeros(tuba.N_VALVES), tbl.F))
    out = {"open": {**tbl.row(meas, z), "above_300": tbl.above_300(z)},
           "measured_above_300": tbl.above_300(tbl._measured_on_f())[:5]}  # fmt: skip
    f4 = resonance_near(tube, np.zeros(tuba.N_VALVES), tb.MEASURED_HZ[TUNE_PARTIAL - 1])
    loops = []
    for k in range(tuba.N_VALVES):
        v = np.zeros(tuba.N_VALVES)
        v[k] = 1.0
        target = f4 * 2 ** (-tuba.INTERVALS[k] / 12)
        loops.append(round(1200 * math.log2(resonance_near(tube, v, target) / target), 2))
    out["loop_miss_c"] = loops
    print(json.dumps(out, indent=1))
    save("refit_check.json", out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("cmd", choices=("start", "fit", "tune", "check"))
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--maxiter", type=int, default=50)
    a = ap.parse_args()
    if a.cmd == "start":
        step_start()
    elif a.cmd == "fit":
        step_fit(a.workers, a.maxiter)
    elif a.cmd == "tune":
        step_tune()
    else:
        step_check()


if __name__ == "__main__":
    main()
