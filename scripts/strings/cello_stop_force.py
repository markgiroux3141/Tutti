"""The stopped notes' lean (``cello.STOP_LEAN_*`` / ``STOP_FORCE_GAIN``, docs/strings/CELLO_PLAN.md
"The stopped notes' lean"): per mode, C#4 sul C at pp over six seeds (the tone set's render), and
the scale, the Bach and the tenor legato over five seeds (``fable_cello_onsets.one``): the notes in
Helmholtz motion, those on the octave (|cents| > 600; the scale's last note is left out, its window
reads the release), the median held pitch and force. A mode is a number (that lean on every
stopped note) or ``ramp<low>-<high>-<from>-<to>`` (``cello._stop_lean``'s ramp; ``ramp`` alone:
the defaults). The loss-ratio law (session 9, dropped) is in CELLO_PLAN.md.

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe
        scripts/strings/cello_stop_force.py [--modes 1.0 1.3 ramp ramp1.1-1.3-5-12]
"""

from __future__ import annotations

import argparse
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
TAKES = ("scale_c", "bach_1007", "legato_tenor")
SEEDS = (7, 8, 9, 10, 11)
DEFAULT_RAMP = (1.15, 1.3, 5.0, 12.0)  # cello.py's, kept here: a worker may hold another's


def set_mode(mode: str) -> None:
    """Every job sets every setting: a pool's worker keeps the last job's module state."""
    from tutti.strings.violin import cello as ce

    lo, hi, a, b = DEFAULT_RAMP
    ce.STOP_FORCE_GAIN = None
    if mode.startswith("ramp"):
        if mode != "ramp":
            lo, hi, a, b = (float(v) for v in mode[4:].split("-"))
    else:
        ce.STOP_FORCE_GAIN = float(mode)
    ce.STOP_LEAN_LOW, ce.STOP_LEAN_HIGH, ce.STOP_LEAN_FROM, ce.STOP_LEAN_TO = lo, hi, a, b


def note_job(job: tuple) -> tuple:
    mode, seed = job
    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    set_mode(mode)
    fs = en.FS_SIM
    ev = [Event(0.05, 61, True, 0.2), Event(2.0, 61, False)]
    ctl = ce.perform(ev, 2.3, seed=seed, natural=True, vibrato=False, only_string=0)
    out = ce.simulate(ctl)
    a, b = int(0.8 * fs), int(1.9 * fs)
    vb = float(np.median(np.abs(ctl.bow_v_m_s[a:b])))
    f0 = 440 * 2 ** ((61 - 69) / 12)
    return mode, ce.classify_motion(out["slip"][a:b, 0] * np.sign(ctl.bow_v_m_s[a:b]), f0, vb, fs)


def take_job(job: tuple) -> tuple:
    mode, take, seed = job
    import fable_cello_onsets as fo

    set_mode(mode)
    notes = fo.one("defaults", seed, take=take)["notes"]
    if take == "scale_c":
        notes = notes[:-1]
    return mode, take, notes


def main() -> None:
    ap = argparse.ArgumentParser()
    modes = ["1.0", "1.3", "ramp", "ramp1.1-1.3-5-12", "ramp1.15-1.3-3-10"]
    ap.add_argument("--modes", nargs="*", default=modes)
    a = ap.parse_args()
    jn = [(m, sd) for m in a.modes for sd in range(1061, 1067)]
    jt = [(m, t, sd) for m in a.modes for t in TAKES for sd in SEEDS]
    with ProcessPoolExecutor(12) as ex:
        fn = [ex.submit(note_job, j) for j in jn]
        ft = [ex.submit(take_job, j) for j in jt]
        rn = [f.result() for f in fn]
        rt = [f.result() for f in ft]
    for m in a.modes:
        ms = [x for mm, x in rn if mm == m]
        print(f"mode {m}: C#4 sul C pp helmholtz {ms.count('helmholtz')}/{len(ms)} {ms}")
        for t in TAKES:
            ns = [n for mm, tt, nn in rt if mm == m and tt == t for n in nn]
            h = sum(n["motion"] == "helmholtz" for n in ns)
            octv = sum(n["cents"] is not None and abs(n["cents"]) > 600 for n in ns)
            c = [n["cents"] for n in ns if n["cents"] is not None and abs(n["cents"]) < 100]
            f = np.median([n["force_n"] for n in ns])
            print(
                f"   {t:12s} helmholtz {h}/{len(ns)}, octave {octv}, "
                f"cents {np.median(c):+.1f}, median force {f:.2f} N"
            )


if __name__ == "__main__":
    main()
