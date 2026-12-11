"""The violin flags dialect in the score format (docs/orchestration/SCORE_FORMAT.md,
``tutti.score.flags``): every Piece the scripts build (scripts/strings/) goes to score text and
back unchanged in what the player reads, and the two give the same schedule (key events, strokes,
spans). Building a Piece plays nothing; a builder that needs data not in the checkout is skipped
and named."""

from __future__ import annotations

import importlib
import sys
from functools import cache
from pathlib import Path

import pytest

from tutti.score import flags

REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "scripts" / "strings"
TOL = 1e-9

BUILDERS = {
    "violin_vivaldi": lambda m: {
        "trills": m.trills_piece(),
        "tremolo": m.tremolo_piece(),
        "tremolo_double": m.tremolo_double_piece(),
        "portato": m.portato_piece(),
    },
    "violin_doublestops": lambda m: {"cadence": m.cadence_piece(), "changes": m.changes_piece()},
    "violin_timbre": lambda m: {"phrase_spicc": m.phrase("spicc"), "harmonics": m.harmonics_line()},
    "violin_spiccato": lambda m: {"take": m.take_piece("spicc", 0.5)},
    "violin_portato": lambda m: {"portato": m._piece("portato")},
    "violin_bach": lambda m: {k: m.piece(v, "plain") for k, v in m.PASSAGES.items()},
    "violin_articulations_listen": lambda m: m.takes(),
    "cello_articulations": lambda m: m.takes(),
    "viola_articulations": lambda m: m.takes(),
    "bass_articulations": lambda m: m.takes(),
    "violin_meditation": lambda m: {
        "piece": m.piece(),
        "bare": m.piece(ports=False),
        "elman": m.piece(timing="elman_1919", vibrato="elman_1919"),
    },
    "violin_tchaikovsky": lambda m: {k: m.build(v) for k, v in m.PASSAGES.items()},
}


def _found(obj, name: str, out: dict) -> None:
    """Every Piece inside a builder's result (a Piece, a dict or tuple of them)."""
    from tutti.strings.violin.score import Piece

    if isinstance(obj, Piece):
        out[name] = obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _found(v, f"{name}.{k}", out)
    elif isinstance(obj, list | tuple):
        for k, v in enumerate(obj):
            _found(v, f"{name}[{k}]", out)


def pieces() -> tuple[dict, dict]:
    """(name -> Piece, script -> why it was skipped)."""
    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))
    out: dict = {}
    skipped: dict = {}
    for script, build in BUILDERS.items():
        try:
            res = build(importlib.import_module(script))
        except FileNotFoundError as e:  # a builder's sources not in this checkout: named
            skipped[script] = str(e)
            continue
        _found(res, script, out)
    return out, skipped


@cache
def built() -> tuple[dict, dict]:
    return pieces()


def names() -> list[str]:
    return sorted(built()[0])


def close(a, b) -> bool:
    if isinstance(a, float | int) and isinstance(b, float | int):
        return abs(a - b) <= TOL * max(1.0, abs(a))
    if isinstance(a, list | tuple) and isinstance(b, list | tuple):
        return len(a) == len(b) and all(close(x, y) for x, y in zip(a, b, strict=True))
    return a == b


def same_schedule(pa, pb) -> None:
    from tutti.strings.violin.score import schedule

    bars = (pa.score[0][0], pa.score[-1][0])
    sa, sb = schedule(pa, bars), schedule(pb, bars)
    ev = lambda s: [(e.t_s, e.midi, e.on, e.vel) for e in s.events]  # noqa: E731
    assert close(ev(sa), ev(sb)), "key events"
    for k in ("strokes", "beats", "tremolo", "trills", "chords", "vibrato", "slides"):
        assert close(getattr(sa, k), getattr(sb, k)), k
    for k in ("articulations", "vib_marks"):
        assert close(sorted(getattr(sa, k)), sorted(getattr(sb, k))), k
    notes = lambda s: [(n[0], n[1], n[2], n[3], n[4]) for n in s.notes]  # noqa: E731
    assert close(notes(sa), notes(sb)), "notes"


@pytest.mark.parametrize("name", names())
def test_a_piece_goes_to_the_format_and_back(name, tmp_path):
    pc = built()[0][name]
    path = tmp_path / "piece.ly"
    path.write_text(flags.to_text(pc), encoding="utf-8", newline="\n")
    back = flags.to_piece(path)
    a, b = flags.normalized(pc), flags.normalized(back)
    for k in a:
        assert a[k] == b[k], k
    same_schedule(pc, back)


def test_the_builders_that_need_data_are_named():
    # a builder whose sources aren't in the checkout is skipped, never silently
    _, skipped = built()
    assert set(skipped) <= {"violin_bach"}, skipped
