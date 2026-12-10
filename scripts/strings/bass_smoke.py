"""The bass's first checks: its strings, the grids' cost, one open string bowed at mf per string
(time to render, Helmholtz, pitch). A development probe (docs/strings/BASS_PLAN.md "First build").

    uv run python scripts/strings/bass_smoke.py [--seconds 2.0]
"""

from __future__ import annotations

import argparse
import time

import numpy as np


def main() -> None:
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=float, default=2.0)
    ap.add_argument("--vel", type=float, default=0.5)
    a = ap.parse_args()
    print("rho_l g/m", [round(r * 1e3, 2) for r in db.rho_l()])
    print("T N", [round(t, 1) for t in db.tensions_n()])
    print("Z0 kg/s", [round(z, 2) for z in db.impedances()])
    print("EI", [f"{e:.2e}" for e in db.ei_n_m2()])
    gs = db.grids()
    print("nodes", [g.n for g in gs], "total", sum(g.n for g in gs))
    for i in range(4):
        print("T60 f1 / 1k", round(db.t60_s(i, db.tensions_n()[i], db.OPEN_HZ[i]), 2),
              round(db.t60_s(i, db.tensions_n()[i], 1000.0), 2))  # fmt: skip
    print("dynamics", db.DYNAMICS_POINTS, "force re cello", round(db.FORCE_RE_CELLO, 2))
    print("attack", [round(x, 2) for x in db.ATTACK_STRING])
    fs = en.FS_SIM
    for s in range(4):
        m = db.OPEN_MIDI[s]
        ev = [Event(0.05, m, True, a.vel), Event(a.seconds - 0.3, m, False)]
        ctl, plan = db.perform_plan(ev, a.seconds, seed=1, natural=False, vibrato=False, only_string=s)
        t0 = time.perf_counter()
        out = db.simulate(ctl)
        dt = time.perf_counter() - t0
        seg = slice(int(0.6 * fs), int((a.seconds - 0.4) * fs))
        vb = float(np.median(np.abs(ctl.bow_v_m_s[seg])))
        dv = out["slip"][seg, s] * np.sign(ctl.bow_v_m_s[seg])
        st = db.slip_starts(dv, vb)
        f = fs / float(np.median(np.diff(st))) if st.size > 2 else float("nan")
        print(
            "EADG"[s], f"{dt:.1f} s ({dt / a.seconds:.1f} x real)",
            db.classify_motion(dv, db.OPEN_HZ[s], vb),
            f"{1200 * np.log2(f / db.OPEN_HZ[s]):+.1f} c",
            f"F {np.median(ctl.bow_force_n[seg, s]):.2f} N v {vb:.2f} x {np.median(ctl.bow_x_m[seg]) * 1e3:.0f} mm",
            f"rms {np.sqrt(np.mean(out['radiated'][seg] ** 2)):.3f} Pa",
        )  # fmt: skip


if __name__ == "__main__":
    main()
