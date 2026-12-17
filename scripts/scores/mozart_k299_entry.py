"""Mozart's K. 299, the harp's entry (Allegro, bars 58-63 and the downbeat of 64) as a score for
the composer's session: data/scores/mozart/k299/entry.ly (docs/strings/HARP_RUST_PLAN.md HR5).

The notes are `scripts/strings/harp_mozart_k299.py`'s (the Mutopia edition's MIDI of the harp
part, both hands), each onset's pitches one chord, held to the next onset; the tempo is that
script's (120, provisional) and the dynamic its mf (the edition prints none at bar 58). Every
note is a natural (C major: the session's pedals all natural).

    uv run python scripts/scores/mozart_k299_entry.py
"""

from __future__ import annotations

import sys
from fractions import Fraction

from tutti.core.common import REPO

sys.path.insert(0, str(REPO / "scripts" / "strings"))
import harp_mozart_k299 as k  # noqa: E402

OUT = REPO / "data" / "scores" / "mozart" / "k299" / "entry.ly"
NAMES = {0: "c", 2: "d", 4: "e", 5: "f", 7: "g", 9: "a", 11: "b"}
DUR = {
    Fraction(1, 16): "64",
    Fraction(1, 8): "32",
    Fraction(3, 16): "32.",
    Fraction(1, 4): "16",
    Fraction(1, 2): "8",
    Fraction(3, 4): "8.",
    Fraction(1): "4",
    Fraction(3, 2): "4.",
    Fraction(2): "2",
}


def pitch(midi: int) -> str:
    """LilyPond's absolute pitch (c' is MIDI 60)."""
    name = NAMES[midi % 12]  # a KeyError: not a natural
    octave = midi // 12 - 4
    return name + ("'" * octave if octave > 0 else "," * -octave)


def main() -> None:
    spec = k.PASSAGES["entry"]
    ns = k.notes(spec, spec["bars"])
    at: dict[Fraction, list[int]] = {}
    for beat, p, _ in ns:
        at.setdefault(Fraction(beat).limit_denominator(16), []).append(p)
    onsets = sorted(at)
    out, bar_left, bar = [], Fraction(4), []
    for i, t in enumerate(onsets):
        d = onsets[i + 1] - t if i + 1 < len(onsets) else Fraction(1)
        if d > bar_left:
            raise SystemExit(f"beat {t}: {d} crosses the barline")
        ps = sorted(set(at[t]))
        word = pitch(ps[0]) if len(ps) == 1 else "<" + " ".join(pitch(p) for p in ps) + ">"
        word += DUR[d] + ("\\mf" if i == 0 else "")
        bar.append(word)
        bar_left -= d
        if bar_left == 0 or i + 1 == len(onsets):
            out.append("  " + " ".join(bar) + " |")
            bar, bar_left = [], Fraction(4)
    text = "\n".join(
        [
            "% Mozart, Concerto for Flute and Harp in C, K. 299, I. Allegro, the harp's",
            "% entry: bars 58-63 and the downbeat of 64, both hands as one part (each onset's",
            "% notes a chord, held to the next). From the Mutopia Project's edition (Breitkopf &",
            "% Haertel's complete works, public domain) by its MIDI",
            "% (scripts/strings/harp_mozart_k299.py); written by",
            "% scripts/scores/mozart_k299_entry.py. Tempo 120 and mf: provisional (that script's).",
            "\\tutti {",
            '  format = "tutti-score 1.0"',
            '  title = "K. 299, I, the harp\'s entry (bars 58-64)"',
            "  part hp harp solo",
            "}",
            "",
            "hp = {",
            "  \\time 4/4 \\tempo 4 = 120",
            *out,
            "}",
            "",
        ]
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(f"{OUT.relative_to(REPO)}: {len(onsets)} onsets, {len(ns)} notes, {len(out)} bars")


if __name__ == "__main__":
    main()
