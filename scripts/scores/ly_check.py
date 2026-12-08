"""Check a transcribed full score (one LilyPond-subset variable per part) before anyone listens.

Step 4 of digitizing a printed score (docs/orchestration/SCORE_DIGITIZING.md). Catches what a
transcription gets wrong most: a bar too long or short (the bar checks ``|``), parts that
don't end together, notes outside an instrument's range (a wrong clef or octave), and gives a
per-part summary to eyeball.

    python scripts/scores/ly_check.py data/scores/.../danse_arabe.ly
    python scripts/scores/ly_check.py SCORE.ly --bars 30-44      # the notes of those bars too

Part names map to instruments by prefix (``fl``, ``ob``, ``ca``, ``cl``, ``bcl``, ``fg``, ``vn``,
``va``, ``vc``, ``cb``, ...): see RANGES. Exit status 1 when any check fails.
"""

from __future__ import annotations

import argparse
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tutti.performance.score import Movement, Note, lilypond_movements  # noqa: E402

NAMES = ["c", "c#", "d", "eb", "e", "f", "f#", "g", "ab", "a", "bb", "b"]

# Sounding ranges, MIDI (lowest, highest), generous: a note outside is almost surely a misread.
# provisional: model knowledge (standard orchestration ranges, e.g. Adler, The Study of
# Orchestration, 4th ed., range charts), widened a few semitones at the top.
RANGES = {
    "picc": (74, 108),
    "fl": (59, 98),
    "ob": (58, 93),
    "ca": (52, 84),
    "bcl": (37, 79),  # bass clarinet in Bb (to low Eb2 / C2 on some instruments)
    "cl": (50, 94),
    "cbn": (22, 55),
    "fg": (34, 77),
    "hn": (34, 79),
    "tpt": (52, 84),
    "tbn": (34, 77),
    "tuba": (26, 67),
    "timp": (38, 60),
    "vn": (55, 105),
    "va": (48, 91),
    "vc": (36, 84),
    "cb": (24, 67),
}


def name(midi: int) -> str:
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"


def instrument(part: str) -> str | None:
    for k in sorted(RANGES, key=len, reverse=True):
        if part.lower().startswith(k):
            return k
    return None


def describe(n: Note, mv: Movement) -> str:
    p = "+".join(name(c) for c in n.chord) if n.chord else name(n.midi)
    marks = " ".join(sorted(m for m in n.marks))
    return f"  bar {n.bar} beat {n.beat}: {p} {n.beats}q" + (f"  [{marks}]" if marks else "")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("score", type=Path)
    ap.add_argument("--bars", help="list the notes of these bars, e.g. 30-44")
    ap.add_argument("--parts", nargs="*", help="only these parts")
    a = ap.parse_args()

    parts = lilypond_movements(a.score.read_text(encoding="utf-8"))
    if a.parts:
        parts = {k: v for k, v in parts.items() if k in a.parts}
    bad = 0
    lengths: dict[str, Fraction] = {}
    for pname, mv in parts.items():
        notes = mv.unfold()
        lengths[pname] = mv.n_bars()
        inst = instrument(pname)
        rng = ""
        if notes:
            pitches = [p for n in notes for p in (n.chord or (n.midi,))]
            lo, hi = min(pitches), max(pitches)
            rng = f"{name(lo)}-{name(hi)}"
            if inst:
                r0, r1 = RANGES[inst]
                out = [n for n in notes if any(not r0 <= p <= r1 for p in (n.chord or (n.midi,)))]
                for n in out:
                    print(f"RANGE {pname} ({inst} {name(r0)}-{name(r1)}):{describe(n, mv)}")
                bad += len(out)
        tr = f" transposed {mv.transposition:+d}" if mv.transposition else ""
        print(
            f"{pname:8s} {str(mv.n_bars()):>6s} bars  {len(notes):4d} notes  {rng:9s}"
            f" clef {mv.clef or '-'}{tr}" + ("" if inst else "  (no range known)")
        )
        for e in mv.bar_errors:
            print(f"BAR   {e}")
        bad += len(mv.bar_errors)
        if a.bars:
            b0, _, b1 = a.bars.partition("-")
            for n in notes:
                if int(b0) <= n.bar <= int(b1 or b0):
                    print(describe(n, mv))
    if len(set(lengths.values())) > 1:
        print("LENGTH parts differ:", ", ".join(f"{k}={v}" for k, v in lengths.items()))
        bad += 1
    print(f"{len(parts)} parts, {bad} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
