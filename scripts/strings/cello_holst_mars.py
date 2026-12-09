"""Holst, The Planets, "Mars, the Bringer of War" (1914-16; public domain): the cellos' opening,
the col legno ostinato on G in 5/4 (the user, 2026-12-09: "the cello part from the beginning of
Mars").

Written from memory, not from the score (provisional: the ostinato as it is known; the bar count,
the dynamics and the crescendo are not checked against Holst's part). Each bar on the open G (G2):
an eighth-note triplet, two quarters, two eighths, a quarter. Allegro at ``BPM`` (provisional:
Holst's Allegro, played ~150-170). ``BARS`` bars from pp (velocity 0.2) growing to mf (0.5) by the
last.

Col legno battuto as the cello strikes it (``cello.BATTUTO_BOW``: the bow, its touch and the body's
boom chosen by ear 2026-12-09). The Python reference only: ~45 s of compute a second of sound.

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_holst_mars.py

-> reports/strings/cello/repertoire/mars/cello_mars_opening.wav (-20 LUFS, seed 7)
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "reports" / "strings" / "cello" / "repertoire" / "mars"
BPM = 160.0
BARS = 12
G2 = 43
# a bar's onsets and lengths in beats: the triplet, two quarters, two eighths, a quarter
BAR = ((0.0, 1 / 3), (1 / 3, 1 / 3), (2 / 3, 1 / 3), (1.0, 1.0), (2.0, 1.0), (3.0, 0.5),
       (3.5, 0.5), (4.0, 1.0))  # fmt: skip
VEL_FROM, VEL_TO = 0.2, 0.5


def events() -> tuple[list, float]:
    from tutti.woodwind.air import Event

    beat = 60.0 / BPM
    ev = []
    for b in range(BARS):
        vel = VEL_FROM + (VEL_TO - VEL_FROM) * b / max(BARS - 1, 1)
        for on, ln in BAR:
            t = 0.3 + (5 * b + on) * beat
            ev += [Event(t, G2, True, vel), Event(t + 0.9 * ln * beat, G2, False)]
    return ev, 0.3 + 5 * BARS * beat + 1.5


def main() -> None:
    import fable_cello_listen as li

    from tutti.strings.violin import cello as ce

    ev, dur = events()
    ctl = ce.perform(ev, dur, seed=7, battuto=[(0.0, dur + 1.0)])
    x = ce.to_wav(np.asarray(ce.simulate(ctl)["radiated"], float), 48000)
    OUT.mkdir(parents=True, exist_ok=True)
    li.OUT = OUT
    li.write("cello_mars_opening", x)
    print(OUT / "cello_mars_opening.wav")


if __name__ == "__main__":
    main()
