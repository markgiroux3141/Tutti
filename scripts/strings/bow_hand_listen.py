"""The bow's inertia on the cello, for the ear (docs/strings/BOWING_RANGE_PLAN.md "The bow's
inertia and bounce").

The bass plays with ``engine.Hand`` since 2026-12-10 (the bow and what of the hand moves with it
as a mass the friction works against, held to the planned stroke by the hand's spring; by ear,
BASS_TONE_FABLE.md round 10). The cello, viola and violin bow at a prescribed speed. Here the
cello's start phrases with a hand: the bass's hand scaled by the bow's mass (the cello's bow 80 g
against the German bass bow's 140 g: 0.34 kg, the spring 300 N/m, critically damped; design).

    uv run python scripts/strings/bow_hand_listen.py

-> reports/strings/bowing/listen/hand/cello_<phrase>_{today,hand}.wav, each at -20 LUFS, and the
per-note screen (``bow_listen.note_measures``).
"""

from __future__ import annotations

import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bow_listen as bl  # noqa: E402
import bow_study as bs  # noqa: E402

OUT = bs.OUT / "listen" / "hand"
HAND = (0.34, 300.0)  # kg, N/m


def _take(job: tuple):
    phrase, label = job
    from tutti.strings.violin import engine as en

    m = bs.module("cello")
    name, pitches, length, gap, vel = next(p for p in bl.START_PHRASES["cello"] if p[0] == phrase)
    notes, end = bl.line(pitches, length, gap, vel)
    ctl = m.perform(bl.events_of(notes), end + 0.6, seed=1, natural=True, vibrato=False)
    saved = getattr(m, "HAND", None)
    if label == "hand":
        m.HAND = en.Hand(HAND[0], HAND[1], 2 * math.sqrt(HAND[1] * HAND[0]))
    try:
        out = m.simulate(ctl)
    finally:
        if saved is None and hasattr(m, "HAND"):
            del m.HAND
    rows = bl.note_measures(out, ctl, notes)
    fname = f"cello_{phrase}_{label}.wav"
    bl.write(OUT / fname, out["radiated"])
    return fname, rows


def main() -> None:
    jobs = [(p, lab) for p in ("long_mf", "short_mf", "long_p") for lab in ("today", "hand")]
    with ProcessPoolExecutor(6) as ex:
        for fname, rows in ex.map(_take, jobs):
            bl.table(fname, rows)


if __name__ == "__main__":
    sys.exit(main())
