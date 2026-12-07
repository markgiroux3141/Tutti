"""The real cello to compare with (docs/strings/CELLO_PLAN.md, "Tone"): the University of Iowa MIS
cello (web: https://theremin.music.uiowa.edu/MIScello.html), anechoic, a Neumann KM 84 at 5 feet,
16 bit / 44.1 kHz mono, arco and pizz at pp / mf / ff, each string's notes chromatically in its own
files (``Cello.arco.<dyn>.sul<S>.<from><to>.aiff``; a file may hold one note), concert pitch.
Downloaded 2026-12-06 (the URL list in cache/sources/bowed_strings/cello/data/) to the untracked
``real instrument samples/Iowa MIS cello/`` and ``.../Iowa MIS cello pizz/``.

As ``tutti.strings.violin.reference`` (its note finder, tone and pluck measures), for the cello.
"""

from __future__ import annotations

import re

import numpy as np

from tutti.core import reference as wr
from tutti.strings.violin import reference as vref

SAMPLES = wr.SAMPLES
if not (SAMPLES / "Iowa MIS cello").exists():  # a worktree reaches the main checkout's samples
    SAMPLES = SAMPLES.parents[1] / "Tutti Physics Based Instruments" / "real instrument samples"
ROOT = SAMPLES / "Iowa MIS cello"
PREFIX = "Cello.arco"
PIZZ_ROOT = SAMPLES / "Iowa MIS cello pizz"
PIZZ_PREFIX = "Cello.pizz"
STRINGS = ("C", "G", "D", "A")
DYNAMICS = ("pp", "mf", "ff")


def files(dyn: str, root=ROOT, prefix=PREFIX) -> dict[str, range]:
    """'sulC.C2A2' -> the MIDI notes in it, for one dynamic."""
    out = {}
    for p in sorted(root.glob(f"{prefix}.{dyn}.sul*.aiff")):
        key = p.name[len(prefix) + len(dyn) + 2 : -len(".aiff")]
        parts = re.findall(r"[A-G][b#]?\d", key.split(".", 1)[1])
        out[key] = range(vref.midi_of(parts[0]), vref.midi_of(parts[-1]) + 1)
    return out


def string_set(dyn: str) -> wr.Set:
    return wr.Set(ROOT, PREFIX, files(dyn))


def held_notes(dyn: str, verify_cents: float = 50.0) -> dict[tuple[int, int], np.ndarray]:
    """(string index, midi) -> the middle half of the held note (44.1 kHz), for the notes the note
    finder cuts at the right pitch (``tone``'s f0 within ``verify_cents``)."""
    kind = string_set(dyn)
    out = {}
    for key in kind.octaves:
        s = STRINGS.index(key.split(".")[0][3:])
        for m, seg in wr.notes(dyn, key, kind).items():
            if seg.size < int(0.3 * 44100):
                continue
            t = wr.tone(seg, 44100.0, wr.hz(m))
            if abs(1200 * np.log2(t.f0_hz / wr.hz(m))) < verify_cents:
                out[(s, m)] = seg
    return out


def pizz_notes(dyn: str) -> dict[tuple[int, int], np.ndarray]:
    """(string index, midi) -> one pluck from its onset, as ``reference.pizz_notes``."""
    saved = vref.PIZZ_ROOT, vref.PIZZ_PREFIX
    try:
        vref.PIZZ_ROOT, vref.PIZZ_PREFIX = PIZZ_ROOT, PIZZ_PREFIX
        got = vref.pizz_notes(dyn)
    finally:
        vref.PIZZ_ROOT, vref.PIZZ_PREFIX = saved
    return {(STRINGS.index(s), m): x for (s, m), x in got.items()}
