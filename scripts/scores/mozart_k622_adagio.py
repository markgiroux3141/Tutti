r"""Mozart, Clarinet Concerto in A, K. 622, II. Adagio, bars 1-24, as a score the session reads
(``data/scores/mozart/k622/adagio_1-24.ly``) with its playing (``adagio_1-24.edits.ly``).

    uv run python scripts/scores/mozart_k622_adagio.py

- **The strings** are converted from the Mutopia Project's edition of the orchestral parts
  (``data/scores/mozart/k622/mutopia/``, piece 1635, M. Leménager 2009 from Breitkopf's Mozart
  edition, CC0; data/scores/README.md) by ``ly_relative.py``'s reader: its Dutch note names made
  English first, the movement's 3/4 and the tempo given here (the edition's are its own macros).
  Violin I, violin II, viola, cello, double bass (written pitch, ``\transposition c``).
- **The flutes, bassoons and horns are left out**: they rest in bars 1-8 and 17-24 and play only
  in the tutti (bars 9-16), where they double the violins' theme (the horns) and hold the
  harmony (flutes, bassoons). The strings carry the tutti's theme and bass without them.
- **The end**: bar 24's downbeat (the solo's cadence on the tonic); the rest of the bar, the
  second violins' and violas' run into the next tutti, is left out.
- **The clarinet** is not in the edition: its bars are typed here from the solo part
  (worldofclarinet.com's "Solo Clarinet in A with articulation", cache/woodwind/sources/, read
  at 300 dpi, 2026-12-16), written for clarinet in A, as
  ``scripts/woodwind/clarinet_mozart_k622.py`` types bars 1-8.
- **The pitch**: the Bb clarinet plays the part as written (the user's call, 2026-11-30): it
  sounds a semitone above the A clarinet, so the strings are put a semitone up with it (D major ->
  Eb major). The score is at sounding pitch (the bass's written).
- **The tempo** (not printed; Mutopia's MIDI has quarter = 50, as the K. 622 script's Adagio):
  quarter = 50, easing into the two half cadences before the tutti and the solo (bars 7-8, 16)
  and into the passage's last cadence (bars 23-24): design, as the K. 622 script eases bars 7-8.
- **The clarinet's breath** (``.edits.ly``, the playing, not the score): each bar's level from
  its start to its end, the phrase arcs of ``clarinet_mozart_k622.py``'s ``II_b1-8`` (rising
  through a long note, falling into the phrase's end; performance practice, design) and the same
  arcs on the answering phrase, bars 17-24 (design). The strings play as printed.
"""

from __future__ import annotations

import re
import sys
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "scores"))

import ly_relative as lr  # noqa: E402

DIR = ROOT / "data" / "scores" / "mozart" / "k622"
SRC = DIR / "mutopia" / "Mvt2"
OUT = DIR / "adagio_1-24.ly"
EDITS = DIR / "adagio_1-24.edits.ly"
BARS = 24
BAR_Q = Fraction(3)  # 3/4
UP = 1  # the strings: a semitone up, with the Bb clarinet playing the A part as written
A_TO_BB = -2  # written for clarinet in A -> sounding on the Bb (its major second)

# part -> (the edition's file, the instrument, the reader's clef, written-pitch transposition)
STRINGS = {
    "vn1": ("V1-2.ily", "violin", "treble", ""),
    "vn2": ("V2-2.ily", "violin", "treble", ""),
    "va": ("A-2.ily", "viola", "alto", ""),
    "vc": ("Vc-2.ily", "cello", "bass", ""),
    "cb": ("Cb-2.ily", "bass", "bass", " \\transposition c"),
}
# quarter = per bar (design: the module's docstring); bars not named keep the last
TEMPO = {1: 50, 7: 48, 8: 47, 9: 50, 16: 48, 17: 50, 23: 47, 24: 44}

# The clarinet as written for clarinet in A (the solo part, read at 300 dpi), absolute pitches.
CLARINET_A = r"""
  c''4\p( f''4. a''8) | a''8( g'') f''4 r | c''4.( f''8 a'' c''') | c'''8( bflat'') a''4 r |
  g''4. c'''8( a'' c''') | g''4. c'''8( d'' a'') | c''2 \grace e''32 d''8.( c''16) | c''4 r r |
  R2.*8 |
  a''4.\p( g''8 f'' e'') | d''4 r r | bflat''4.( a''8 g'' f'') | e''4 r r |
  c'''4.( bflat''8 a'' g'') | f''8( bflat'') bflat''4.( a''8) |
  a''16( g'' bflat'' g'') f''4 \grace a''32 g''8.( f''16) | f''4 r r |
"""
# The clarinet's breath: the velocity at each bar's start and end (the clarinet player's scale:
# p 0.12, mf 0.25). Bars 1-8: clarinet_mozart_k622.py's PASSAGES["II_b1-8"].arc; bars 17-24 the
# same arcs on the answer (design).
ARC = {
    1: (0.12, 0.17), 2: (0.16, 0.11), 3: (0.12, 0.19), 4: (0.18, 0.11),
    5: (0.14, 0.20), 6: (0.19, 0.16), 7: (0.16, 0.11), 8: (0.10, 0.09),
}  # fmt: skip
ARC |= {b + 16: v for b, v in ARC.items()}

DUTCH = re.compile(r"(?<![\\\w#'])([a-g])(isis|eses|ses|is|es|s)(?![a-zA-Z])")


def english(text: str) -> str:
    """The edition's Dutch note names in English (``fis`` -> ``fsharp``, ``bes`` -> ``bflat``,
    ``es`` / ``as`` -> ``eflat`` / ``aflat``)."""

    def sub(m: re.Match) -> str:
        letter, acc = m.group(1), m.group(2)
        if acc in ("s", "ses") and letter not in "ae":
            return m.group(0)
        word = {"is": "sharp", "isis": "sharpsharp", "es": "flat", "eses": "flatflat",
                "s": "flat", "ses": "flatflat"}[acc]  # fmt: skip
        return letter + word

    return DUTCH.sub(sub, text)


def transpose(p, semis: int):
    """A pitch (step number, alteration, cautionary) moved by ``semis`` (+1: a letter up; -2: a
    letter down), spelled from the letter."""
    n, _alt, caut = p
    target = lr.midi_of(p) + semis
    n2 = n + (1 if semis > 0 else -1)
    natural = 48 + 12 * (n2 // 7) + lr.SEMI[n2 % 7]
    return (n2, target - natural, caut)


def read(text: str, var: str) -> tuple[list[lr.Ev], set]:
    evs, p = lr.parse_music(f"{var} = " + text, var)
    out: list[lr.Ev] = []
    for e in evs:  # whole-bar rests one bar each, so the passage can end at any bar
        if e.kind == "mrest" and e.mult > 1:
            for k in range(int(e.mult)):
                out.append(replace(e, mult=Fraction(1), time=e.time + k * e.dur))
        else:
            out.append(e)
    return out, p.unknown


def cut(evs: list[lr.Ev], semis: int) -> list[lr.Ev]:
    """The passage's bars, moved by ``semis``; its last bar's downbeat kept and the rest of the
    bar rests (bar 24's run in the second violins and violas leads into the tutti at bar 25, which
    is not played: the passage ends on the tonic chord)."""
    end, last_bar = BARS * BAR_Q, (BARS - 1) * BAR_Q
    keep = [e for e in evs if e.time <= last_bar]
    last = keep[-1]
    assert last.time == last_bar, "no event on the last bar's downbeat"
    if "~" in last.posts or "(" in last.posts:
        raise ValueError("the passage ends inside a tie or a slur")
    t = last.time + last.length
    for value, digits in ((Fraction(1, 2), "8"), (Fraction(1), "4")):
        while t < end and (end - t) % 1 == value % 1 and end - t >= value:
            keep.append(lr.Ev("rest", dur=value, dur_str=digits, time=t))
            t += value
    assert t == end, f"the last bar ends at {t}, not {end}"
    return [replace(e, pitches=[transpose(p, semis) for p in e.pitches]) for e in keep]


def timeline() -> list:
    tl: list = [(Fraction(0), "time", (3, 4))]
    for bar, q in TEMPO.items():
        words = "Adagio" if bar == 1 else ""
        tl.append(((bar - 1) * BAR_Q, "tempo", (words, ("4", str(q)), False)))
    return tl


def edits() -> str:
    lines = [
        "% Mozart, K. 622, II, bars 1-24: how adagio_1-24.ly is played. Generated by",
        "% scripts/scores/mozart_k622_adagio.py (the arcs' sources are there): "
        "never edited by hand.",
        "",
        "\\edits cl {",
    ]
    for bar, (a, b) in sorted(ARC.items()):
        lines.append(f"  {bar}@0 level={a:g}")
        lines.append(f"  {bar}@23/8 level={b:g}")
    lines.append("}")
    return "\n".join(lines) + "\n"


def main() -> None:
    tl = timeline()
    blocks = [
        "% Mozart, Clarinet Concerto in A, K. 622, II. Adagio, bars 1-24: "
        "the solo clarinet and the",
        "% strings (the flutes, bassoons and horns of the tutti, bars 9-16, left out). "
        "Generated by",
        "% scripts/scores/mozart_k622_adagio.py (the sources, the transposition and the tempo are",
        "% there): never edited by hand. Sounding pitch, a semitone above Mozart's "
        "(the Bb clarinet",
        "% plays the A part as written); the double bass at written pitch (\\transposition c).",
        "",
        "\\tutti {",
        '  format = "tutti-score 1.0"',
        '  title = "Mozart: Clarinet Concerto, K. 622, II. Adagio, bars 1-24"',
        "  part cl clarinet solo",
        *(f"  part {p} {inst} solo" for p, (_f, inst, _c, _t) in STRINGS.items()),
        "}",
        "",
    ]
    problems: list[str] = []
    cl, unknown = read("{" + CLARINET_A + "}", "cl")
    body, pr = lr.serialize(cut(cl, A_TO_BB), tl, "cl")
    problems += pr
    blocks.append(f"cl = {{\n  \\clef treble\n{body}\n}}\n")
    for part, (fname, _inst, clef, trans) in STRINGS.items():
        text = (SRC / fname).read_text(encoding="utf-8-sig")
        text = english(text[text.index("\\relative") :])
        evs, unk = read(text, part)
        unknown |= unk
        body, pr = lr.serialize(cut(evs, UP), tl, part)
        problems += pr
        blocks.append(f"{part} = {{\n  \\clef {clef}{trans}\n{body}\n}}\n")
    OUT.write_text("\n".join(blocks), encoding="utf-8", newline="\n")
    EDITS.write_text(edits(), encoding="utf-8", newline="\n")
    print(f"-> {OUT}\n-> {EDITS}")
    print("commands passed over:", sorted(unknown))
    for x in problems:
        print("PROBLEM", x)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
