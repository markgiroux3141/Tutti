"""The open E's start (docs/strings/BASS_PLAN.md "The open E"): bowed from rest it slips twice a
period at pp and ff. Swept: its attack acceleration's factor (``PROFILE["ATTACK_STRING"]``), the
bow's distance from the bridge (x the map's) and the force (x the map's), at pp / mf / ff, three
seeds; the motion over 0.8-2.0 s and the held pitch. A development probe.

    OPENBLAS_NUM_THREADS=1 uv run python scripts/strings/bass_open_e_probe.py
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import numpy as np


def _one(args):
    vel, att, xs, k, seed, t2, w = args
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    fs = en.FS_SIM
    db.PROFILE["ATTACK_STRING"] = (att, *db.ATTACK_STRING[1:])
    db.STRING_T60_F2_S = (t2, *db.STRING_T60_F2_S[1:])
    db.RIBBON_WIDTH_M = w  # the hair's contact: narrow = tilted, wide = flat
    ev = [Event(0.05, 28, True, vel), Event(2.2, 28, False)]
    ctl, _ = db.perform_plan(ev, 2.4, seed=seed, natural=True, vibrato=False, only_string=0)
    ctl.bow_force_n = ctl.bow_force_n * k
    ctl.bow_x_m = ctl.bow_x_m * xs
    out = db.simulate(ctl)
    seg = slice(int(0.8 * fs), int(2.0 * fs))
    vb = float(np.median(np.abs(ctl.bow_v_m_s[seg])))
    dv = out["slip"][seg, 0] * np.sign(ctl.bow_v_m_s[seg])
    st = db.slip_starts(dv, vb)
    c = 1200 * np.log2(fs / np.median(np.diff(st)) / db.OPEN_HZ[0]) if st.size > 3 else np.nan
    return (vel, t2, w, xs, k), db.classify_motion(dv, db.OPEN_HZ[0], vb)[:4], round(float(c))


def main() -> None:
    import sys

    t2s = [float(v) for v in sys.argv[1].split(",")] if len(sys.argv) > 1 else [0.31]
    ws = [float(v) for v in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0.012]
    grid = [(v, 0.6, xs, k, sd, t2, w) for v in (0.2, 0.5, 0.8) for xs in (1.0,) for k in (1.0,)
            for sd in (1, 2, 3) for t2 in t2s for w in ws]
    res = {}
    with ProcessPoolExecutor(14) as ex:
        for key, mo, c in ex.map(_one, grid):
            res.setdefault(key, []).append((mo, c))
    for key, v in sorted(res.items()):
        ok = sum(m == "helm" for m, _ in v)
        print(key, ok, [m for m, _ in v], [c for _, c in v])


if __name__ == "__main__":
    main()
