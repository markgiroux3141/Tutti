"""One held note bowed over seeds on the default stop and another (docs/strings/CELLO_PLAN.md "The
ring"): the tone set's render (``cello_tone._render_one``'s settings) per seed, the motion's class
and the level.

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_ring_probe.py
        DYN STRING MIDI [--seeds 6] [--finger k_n_m=2.6e5 r_n_s_m=30]

``--finger``: the other stop (default: sessions 1-8's, k 2.6e5 N/m, r 30 kg/s).
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor

import numpy as np

VEL = {"pp": 0.2, "mf": 0.5, "ff": 0.8}
OLD = ["k_n_m=2.6e5", "r_n_s_m=30"]


def one(job: tuple) -> tuple:
    dyn, s, midi, seed, label, finger = job
    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    ce.set_finger(**finger)  # every job names its stop: a pool's worker keeps the last one
    fs = en.FS_SIM
    ev = [Event(0.05, midi, True, VEL[dyn]), Event(2.0, midi, False)]
    ctl = ce.perform(ev, 2.3, seed=seed, natural=True, vibrato=False, only_string=s)
    out = ce.simulate(ctl)
    a, b = int(0.8 * fs), int(1.9 * fs)
    f0 = 440 * 2 ** ((midi - 69) / 12)
    vb = float(np.median(np.abs(ctl.bow_v_m_s[a:b])))
    mot = ce.classify_motion(out["slip"][a:b, s] * np.sign(ctl.bow_v_m_s[a:b]), f0, vb, fs)
    lvl = 20 * np.log10(np.sqrt(np.mean(out["radiated"][a:b] ** 2)))
    return label, seed, mot, round(float(lvl), 1)


def main() -> None:
    from tutti.strings.violin import cello as ce

    ap = argparse.ArgumentParser()
    ap.add_argument("dyn")
    ap.add_argument("string", type=int)
    ap.add_argument("midi", type=int)
    ap.add_argument("--seeds", type=int, default=6)
    ap.add_argument("--finger", nargs="*", default=OLD)
    a = ap.parse_args()
    stops = {
        "default": {"k_n_m": ce.FINGER.k_n_m, "r_n_s_m": ce.FINGER.r_n_s_m},
        "other": {k: float(v) for k, v in (kv.split("=") for kv in a.finger)},
    }
    base = 1000 + a.midi + 100 * a.string
    jobs = [
        (a.dyn, a.string, a.midi, base + k, lab, f)
        for lab, f in stops.items()
        for k in range(a.seeds)
    ]
    with ProcessPoolExecutor(12) as ex:
        for r in ex.map(one, jobs):
            print(*r)


if __name__ == "__main__":
    main()
