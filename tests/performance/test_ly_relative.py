r"""The converter from Mutopia's relative / English LilyPond to the reader's subset
(``scripts/scores/ly_relative.py``): LilyPond's relative-octave rules, the merged voices, and that
its output reads back with every bar check on a barline."""

from __future__ import annotations

import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "scores"))

import ly_relative as lr  # noqa: E402

from tutti.performance.score import read_lilypond  # noqa: E402


def music(body: str) -> list:
    evs, _ = lr.parse_music(f"theSolo = \\relative d' {{ {body} }}", "theSolo")
    return evs


def pitches(evs) -> list[list[int]]:
    return [[lr.midi_of(p) for p in e.pitches] for e in evs if e.kind == "note"]


def test_each_note_within_a_fourth_of_the_last_and_english_names():
    # from D4: a is three steps down (A3), b-flat one up (Bb3), c-sharp one up then an octave
    # (C#5), f double-sharp three up then an octave down (F##4 = G4), e one down then two up (E6)
    evs = music("a8 bflat csharp' fsharpsharp, e''")
    assert pitches(evs) == [[57], [58], [73], [67], [88]]


def test_a_chord_counts_from_its_own_notes_and_leaves_its_first_as_the_reference():
    # after D5: < d, a' fsharp' > is D4, A4 (three down from D4, an octave up), F#5; then b counts
    # from the chord's D4: B3
    evs = music("d'4 < d, a' fsharp' >4 b4")
    assert pitches(evs) == [[74], [62, 69, 78], [59]]


def test_two_voices_merge_into_double_stops_and_the_last_voice_sets_the_reference():
    # mvmt1/solo.ily line 46: the second voice's chord joins the first voice's first note, and
    # the next chord counts from the second voice (Mutopia's MIDI: D4-B4-G5)
    evs = music(
        r"csharp'4 << { \tuplet 3/2 { fsharp8( e fsharp) } } \\ { < d,! c' >8 r } >> < d b' g' >8"
    )
    ps = pitches(evs)
    assert sorted(ps[1]) == [62, 72, 78]  # D4 C5 + the melody's F#5
    assert ps[-1] == [62, 71, 79]


def test_an_appoggiatura_without_braces_a_markup_dynamic_and_an_open_string():
    evs = music(r"\appoggiatura a,8 d'8-0 r_\markup { \dynamic p \italic dolce }")  # A2, D4
    grace, f, rest = evs
    assert grace.grace and grace.length == 0 and f.time == 0
    assert "\\open" in f.posts and "\\p" in rest.posts and '^"dolce"' in rest.posts


def test_the_editions_zero_is_an_open_string_or_a_harmonic():
    # an A4 "0" is the open A; the finale's E7 "0" is the E string's natural harmonic
    a, e = music("a'8-0 e'''-0")  # from D4: A4, then E7
    assert "\\open" in a.posts and "\\flageolet" in e.posts


def test_the_output_reads_back_bar_for_bar():
    evs = music(r"R1*2 r8 a8\p( bflat4~ bflat8)[ a( csharp e]) | \tuplet 3/2 { g8[ a csharp] } e2.")
    tl = [(Fraction(0), "time", (4, 4)), (Fraction(8), "tempo", ("Moderato assai.", None, False))]
    text, problems = lr.serialize(evs, tl, "vn")
    assert not problems
    mv = read_lilypond(text, "vn")
    assert not mv.bar_errors
    notes = mv.unfold()
    assert notes[0].bar == 3 and notes[0].midi == 57 and "dyn:p" in notes[0].marks
    assert "tempo::Moderato assai." in notes[0].marks  # from the rest before it
    assert notes[1].beats == Fraction(3, 2)  # the tied B-flat: a quarter and an eighth
