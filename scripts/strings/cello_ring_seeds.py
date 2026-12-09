"""The phrases' notes over seeds on the default stop and another (docs/strings/CELLO_PLAN.md "The
ring"): per take and stop, the notes in Helmholtz motion, those on the octave (|cents| > 600), and
the median held pitch of the stopped and the open notes (``fable_cello_onsets.one``, the defaults).

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_ring_seeds.py
        [--takes bach_1007 scale_c] [--seeds 7 8 9 10 11] [--finger k_n_m=2.6e5 r_n_s_m=30]

``--finger``: the other stop (default: sessions 1-8's, k 2.6e5 N/m, r 30 kg/s).
"""

from __future__ import annotations

import argparse
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
OPEN = (36, 43, 50, 57)
OLD = ["k_n_m=2.6e5", "r_n_s_m=30"]


def one(job: tuple) -> tuple:
    take, label, finger, seed = job
    import fable_cello_onsets as fo

    from tutti.strings.violin import cello as ce

    ce.set_finger(**finger)  # every job names its stop: a pool's worker keeps the last one
    notes = fo.one("defaults", seed, take=take)["notes"]
    return take, label, seed, notes


def main() -> None:
    from tutti.strings.violin import cello as ce

    ap = argparse.ArgumentParser()
    ap.add_argument("--takes", nargs="*", default=["bach_1007", "scale_c"])
    ap.add_argument("--seeds", nargs="*", type=int, default=[7, 8, 9, 10, 11])
    ap.add_argument("--finger", nargs="*", default=OLD)
    a = ap.parse_args()
    stops = {
        "default": {"k_n_m": ce.FINGER.k_n_m, "r_n_s_m": ce.FINGER.r_n_s_m},
        "other": {k: float(v) for k, v in (kv.split("=") for kv in a.finger)},
    }
    jobs = [(t, lab, f, sd) for t in a.takes for lab, f in stops.items() for sd in a.seeds]
    with ProcessPoolExecutor(10) as ex:
        res = list(ex.map(one, jobs))
    for t in a.takes:
        for lab in stops:
            rs = [n for tk, st, _sd, ns in res if tk == t and st == lab for n in ns]
            stopped = [
                n for n in rs if n["midi"] not in OPEN or n["string"] != OPEN.index(n["midi"])
            ]
            opened = [n for n in rs if n not in stopped]

            def summ(ns):
                h = sum(n["motion"] == "helmholtz" for n in ns)
                octv = sum(n["cents"] is not None and abs(n["cents"]) > 600 for n in ns)
                c = [n["cents"] for n in ns if n["cents"] is not None and abs(n["cents"]) < 100]
                return f"helmholtz {h}/{len(ns)}, octave {octv}, cents {np.median(c):+.1f}"

            print(f"{t:12s} {lab:8s} stopped: {summ(stopped)} | open: {summ(opened)}")


if __name__ == "__main__":
    main()
