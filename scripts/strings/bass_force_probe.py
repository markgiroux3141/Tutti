"""The force the bass's strings need (docs/strings/BASS_PLAN.md "The bow"): each open string, and a
stopped note a fifth up, bowed from rest at a dynamic with the player's force times a factor, three
seeds; prints the motion over the held part and the held pitch. A development probe.

    OPENBLAS_NUM_THREADS=1 uv run python scripts/strings/bass_force_probe.py [--vel 0.5]
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor

import numpy as np

FACTORS = (1.0, 1.5, 2.0, 3.0)


def _one(args):
    s, off, k, vel, seed = args
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    fs = en.FS_SIM
    m = db.OPEN_MIDI[s] + off
    ev = [Event(0.05, m, True, vel), Event(2.2, m, False)]
    ctl, _ = db.perform_plan(ev, 2.4, seed=seed, natural=True, vibrato=False, only_string=s)
    ctl.bow_force_n = ctl.bow_force_n * k
    out = db.simulate(ctl)
    seg = slice(int(0.8 * fs), int(2.0 * fs))
    vb = float(np.median(np.abs(ctl.bow_v_m_s[seg])))
    dv = out["slip"][seg, s] * np.sign(ctl.bow_v_m_s[seg])
    f0 = db.OPEN_HZ[s] * 2 ** (off / 12)
    mo = db.classify_motion(dv, f0, vb)
    st = db.slip_starts(dv, vb)
    c = 1200 * np.log2(fs / np.median(np.diff(st)) / f0) if st.size > 3 else np.nan
    return (s, off, k), mo, c, float(np.median(ctl.bow_force_n[seg, s]))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vel", type=float, default=0.5)
    ap.add_argument("--strings", default="0,1")
    ap.add_argument("--factors", default=",".join(map(str, FACTORS)))
    a = ap.parse_args()
    ss = [int(x) for x in a.strings.split(",")]
    ks = [float(x) for x in a.factors.split(",")]
    jobs = [(s, off, k, a.vel, seed) for s in ss for off in (0, 7) for k in ks for seed in (1, 2, 3)]
    res = {}
    with ProcessPoolExecutor(14) as ex:
        for key, mo, c, f in ex.map(_one, jobs):
            res.setdefault(key, []).append((mo, c, f))
    for (s, off, k), v in sorted(res.items()):
        print("EADG"[s], f"+{off}", f"x{k}", f"{v[0][2]:.1f} N", [m[:4] for m, _, _ in v],
              [round(c) for _, c, _ in v])  # fmt: skip


if __name__ == "__main__":
    main()
