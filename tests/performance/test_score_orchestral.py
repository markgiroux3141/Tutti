"""The LilyPond reader's orchestral features (docs/orchestration/SCORE_DIGITIZING.md): chords,
tuplets, grace notes, dynamics and text, transposing parts, written-out repeats, bar checks."""

from __future__ import annotations

from fractions import Fraction

from tutti.performance.score import lilypond_movements, read_lilypond

F = Fraction


def test_a_transposing_part_sounds_where_it_should():
    # a Bb clarinet's written D5 sounds C5; an F cor anglais's written G4 sounds C4
    cl = read_lilypond(r"\time 3/8 \transposition bes d''4. |", "cl")
    ca = read_lilypond(r"\time 3/8 \transposition f g'4. |", "ca")
    (n,) = cl.unfold()
    assert (n.midi, n.written) == (72, 74)
    assert ca.unfold()[0].midi == 60
    assert cl.transposition == -2 and ca.transposition == -7


def test_a_quintuplet_and_a_grace_take_their_time():
    mv = read_lilypond(
        r"\time 3/8 g'8( \tuplet 5/4 { f'32 g' f' g' f' } e'8) | \grace { d'16 } c'4. |"
    )
    notes = mv.unfold()
    assert [n.midi for n in notes[:7]] == [67, 65, 67, 65, 67, 65, 64]
    assert all(n.beats == F(1, 10) for n in notes[1:6])  # five 32nds in the time of four
    assert notes[6].onset == F(1)  # the bar's last eighth
    grace, c = notes[7], notes[8]
    assert grace.beats == 0 and c.onset == F(3, 2) and c.beats == F(3, 2)
    assert not mv.bar_errors


def test_chords_ties_and_the_unfolded_repeat():
    mv = read_lilypond(
        r"\time 3/8 \repeat unfold 2 { r16 <g d'>16-.( <g d'>8.-. <g d'>16-.) | }"
        r" <g, d>4. ~ | <g, d>4. |"
    )
    notes = mv.unfold()
    assert len(notes) == 7  # 3 + 3 chords, then one tied chord
    assert notes[0].chord == (62, 55) and "staccato" in notes[0].marks
    assert notes[-1].chord == (50, 43) and notes[-1].beats == F(3)


def test_dynamics_hairpins_and_text_land_on_their_notes():
    mv = read_lilypond(r"""\time 3/8 r8 c''8\pp\< d''8\! | e''8)_"dim." f''4->\mf |""")
    c, d, e, f = mv.unfold()
    assert [n.midi for n in (c, d, e, f)] == [72, 74, 76, 77]
    assert {"dyn:pp", "hairpin:<"} <= c.marks
    assert "hairpin:end" in d.marks
    assert "text:dim." in e.marks  # a mark after the slur's close
    assert {"accent", "dyn:mf"} <= f.marks


def test_string_marks_and_an_artificial_harmonic():
    # the Tchaikovsky finale's figures: down bows, a glissando, an open string, a flat-trill, and
    # <b e'\harmonic> (B4 stopped, E5 touched: sounds B6)
    mv = read_lilypond(
        r"\time 2/4 <b' b''>8 \downbow <a' a''>8 \downbow \glissando e''8 \open"
        r" a''8 \trill \trillflat | <b' e''\harmonic>4 d''4 \upbow |"
    )
    bb, aa, e, a, harm, d = mv.unfold()
    assert "downbow" in bb.marks and {"downbow", "glissando"} <= aa.marks
    assert "open" in e.marks and {"trill", "trillflat"} <= a.marks
    assert harm.chord == (76, 71) and {"harmonic", "touch:76"} <= harm.marks
    assert "upbow" in d.marks and not mv.bar_errors


def test_a_wrong_bar_is_reported_and_parts_are_read_by_name():
    mv = read_lilypond(r"\time 3/8 c'4. | d'4 | e'4. |")
    assert mv.bar_errors  # the second bar is a quarter short
    parts = lilypond_movements("vnI = { \\time 3/8 g'4. | }\nva = { \\time 3/8 d4. | }\n")
    assert list(parts) == ["vnI", "va"] and parts["va"].unfold()[0].midi == 50
