"""The score format's LilyPond importer (docs/orchestration/SCORE_FORMAT.md, crates/tutti-score):
in its compat mode the crate reads every score we have exactly as ``tutti.performance.score``
does, note for note; the native mode's differences (LilyPond's own reading of a mark after a
rest) are listed, not hidden. The crate is reached through its command line
(``tutti.score``), built on first use."""

from __future__ import annotations

from fractions import Fraction
from pathlib import Path

import pytest

from tutti import score as ts
from tutti.performance.score import lilypond_movements

REPO = Path(__file__).resolve().parents[2]
# our scores (a "mutopia" folder holds an edition's own sources, LilyPond's full language, read
# only through scripts/scores/ly_relative.py's conversion)
SCORES = sorted(p for p in (REPO / "data" / "scores").rglob("*.ly") if "mutopia" not in p.parts)
# the flute's Mutopia Partita (the woodwind sources' cache, not in git: skipped when absent)
FLUTE = REPO / "cache/woodwind/sources/flute/scores/mutopia_1528/bwv1013.ly"

# tests/performance/test_score_orchestral.py's snippets, as parts
SNIPPETS = {
    "cl": r"\time 3/8 \transposition bes d''4. |",
    "ca": r"\time 3/8 \transposition f g'4. |",
    "quint": r"\time 3/8 g'8( \tuplet 5/4 { f'32 g' f' g' f' } e'8) | \grace { d'16 } c'4. |",
    "rep": r"\time 3/8 \repeat unfold 2 { r16 <g d'>16-.( <g d'>8.-. <g d'>16-.) | }"
    r" <g, d>4. ~ | <g, d>4. |",
    "dyn": r"""\time 3/8 r8 c''8\pp\< d''8\! | e''8)_"dim." f''4->\mf |""",
    "strings": r"\time 2/4 <b' b''>8 \downbow <a' a''>8 \downbow \glissando e''8 \open"
    r" a''8 \trill \trillflat | <b' e''\harmonic>4 d''4 \upbow |",
    "wrong": r"\time 3/8 c'4. | d'4 | e'4. |",
}


def py_note(n) -> dict:
    return {
        "midi": n.midi,
        "onset": n.onset,
        "beats": n.beats,
        "bar": n.bar,
        "beat": n.beat,
        "slurred": n.slurred,
        "marks": set(n.marks),
        "index": n.index,
        "block": n.block,
        "rep": n.rep,
        "rest_before": n.rest_before,
        "chord": tuple(n.chord),
        "written": n.written,
    }


def rs_note(n: dict) -> dict:
    return {
        "midi": n["midi"],
        "onset": Fraction(n["onset"]),
        "beats": Fraction(n["beats"]),
        "bar": n["bar"],
        "beat": Fraction(n["beat"]),
        "slurred": n["slurred"],
        "marks": set(n["marks"]),
        "index": n["index"],
        "block": n["block"],
        "rep": n["rep"],
        "rest_before": Fraction(n["rest_before"]),
        "chord": tuple(n["chord"]),
        "written": n["written"],
    }


def py_tempo(t):
    if t is None:
        return None
    unit, bpm, text = t
    return (None if unit is None else Fraction(unit), bpm, text)


def rs_tempo(t):
    if t is None:
        return None
    unit, bpm, text = t
    return (None if unit is None else Fraction(unit), bpm, text)


def compare(path: Path) -> int:
    """Every part of a file, compat against the Python reader; returns the notes compared."""
    py = lilypond_movements(path.read_text(encoding="utf-8"))
    assert ts.parts(path) == list(py), path
    total = 0
    for name, mv in py.items():
        rs = ts.unfold(path, name, compat=True)
        where = f"{path.name}:{name}"
        assert tuple(rs["time_sig"]) == mv.time_sig, where
        assert Fraction(rs["partial"]) == mv.partial, where
        assert rs["transposition"] == mv.transposition, where
        assert rs["clef"] == mv.clef, where
        assert rs_tempo(rs["tempo"]) == py_tempo(mv.tempo), where
        assert rs["bar_errors"] == mv.bar_errors, where
        a = [py_note(n) for n in mv.unfold()]
        b = [rs_note(n) for n in rs["notes"]]
        assert len(a) == len(b), f"{where}: {len(a)} notes, the crate {len(b)}"
        for x, y in zip(a, b, strict=True):
            assert x == y, f"{where}: note {x['index']}\n python {x}\n crate  {y}"
        total += len(a)
    return total


@pytest.mark.parametrize("path", SCORES, ids=lambda p: p.name)
def test_the_repertoire_reads_as_the_python_reader(path):
    assert compare(path) > 0


def test_the_flute_partita_reads_as_the_python_reader():
    if not FLUTE.exists():
        pytest.skip("the flute's Mutopia source isn't in this checkout's cache")
    assert compare(FLUTE) > 0


def test_the_reader_s_own_tests_read_alike(tmp_path):
    path = tmp_path / "snippets.ly"
    path.write_text(
        "".join(f"{k} = {{ {v} }}\n" for k, v in SNIPPETS.items()), encoding="utf-8", newline="\n"
    )
    assert compare(path) > 0


@pytest.mark.parametrize("path", SCORES, ids=lambda p: p.name)
def test_the_native_reading_moves_only_marks(path):
    """LilyPond's reading (a mark after a rest stays on the rest and carries to the next note)
    against the old reader's: the same notes at the same times; the marks that moved are listed
    (docs/orchestration/SCORE_FORMAT.md "Built")."""
    for name in ts.parts(path):
        old = ts.unfold(path, name, compat=True)["notes"]
        new = ts.unfold(path, name)["notes"]
        assert [(n["midi"], n["onset"], n["beats"]) for n in old] == [
            (n["midi"], n["onset"], n["beats"]) for n in new
        ]
        moved = [
            (o["address"], sorted(set(o["marks"]) ^ set(n["marks"])))
            for o, n in zip(old, new, strict=True)
            if set(o["marks"]) != set(n["marks"])
        ]
        if moved:
            print(f"{path.name}:{name} marks moved by the native reading: {moved}")


def test_the_formatter_is_a_fixed_point_on_the_repertoire(tmp_path):
    for path in SCORES:
        once = ts.format_text(path)
        p = tmp_path / path.name
        p.write_text(once, encoding="utf-8", newline="\n")
        assert ts.format_text(p) == once, path.name
        # and the canonical text reads the same music
        for name in ts.parts(path):
            a = ts.unfold(path, name, compat=True)["notes"]
            b = ts.unfold(p, name, compat=True)["notes"]
            assert [rs_note(n) for n in a] == [rs_note(n) for n in b], (path.name, name)
