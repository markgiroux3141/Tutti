"""The tuba's player (tutti/brass/tuba_player.py): the slur up as a release, adopted by ear on
2026-12-17 from docs/fable/TUBA_SLURS_FABLE.md, is the candidate's wrapper
(scripts/brass/fable_tuba_release.py) to the sample (``FABLE_RELEASE``, the candidate's sizes),
a line with no note up is the player before it, and the player's own release (``RELEASE``: on
tongued notes up at every dynamic, the soft ones with a narrow floor arriving above their
tension, TUBA_PLAN.md "The tongued C4") differs from it only there."""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from tutti.brass import tuba
from tutti.brass import tuba_player as tpl
from tutti.brass.brass import FS_SIM
from tutti.brass.trumpet_player import LineNote

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "brass"))


def _line(names, beat, vel, slurred=True):
    return [LineNote(tuba.midi_of(n), 0.1 + beat * k, beat - (0.0 if slurred else 0.06),
                     slurred and k > 0, vel) for k, n in enumerate(names)]  # fmt: skip


LINES = {
    "lip slurs up and down, p": _line(("D3", "F3", "D3", "A#3", "C4"), 0.6, 0.2),
    "by the valves, mf": _line(("F2", "G2", "A2", "A#2", "C3", "D3"), 0.5, 0.5),
    "tongued, p": _line(("A#2", "D3", "F3", "A#3", "C4"), 0.5, 0.2, slurred=False),
    "tongued, f": _line(("A#2", "D3", "F3"), 0.5, 0.75, slurred=False),
}


@pytest.mark.parametrize("name", list(LINES))
@pytest.mark.parametrize("player", ["even", "player"])
def test_the_candidates_release_is_its_wrapper(name, player):
    import fable_tuba_release as fr

    line = LINES[name]
    h = tpl.PLAIN if player == "even" else tpl.Habits()
    h = replace(h, release=tpl.FABLE_RELEASE)
    a = tpl.controls(line, None, h, 3)
    b = fr.controls(line, None, h, 3, rel=fr.RELEASE)
    assert np.array_equal(a.lip_hz, b.lip_hz)
    assert np.array_equal(a.mouth_pa, b.mouth_pa)
    assert np.array_equal(a.valves, b.valves)


def test_a_line_with_no_note_up_is_the_player_before():
    line = _line(("C4", "A#3", "F3", "D3", "A#2"), 0.5, 0.5)
    assert tpl.released(line, tpl.PLAIN, 1, tpl.RELEASE) == {}
    a = tpl.controls(line, None, tpl.PLAIN, 1)
    b = tpl.controls(line, None, tpl.UNRELEASED, 1)
    assert np.array_equal(a.lip_hz, b.lip_hz)
    assert np.array_equal(a.mouth_pa, b.mouth_pa)


def test_the_release_names_slurs_up_and_tongued_notes_up():
    marks = tpl.released(LINES["lip slurs up and down, p"], tpl.PLAIN, 1, tpl.RELEASE)
    assert sorted(marks) == [1, 3, 4] and {m[0] for m in marks.values()} == {"slur"}
    marks = tpl.released(LINES["tongued, p"], tpl.PLAIN, 1, tpl.RELEASE)
    assert sorted(marks) == [1, 2, 3, 4] and {m[0] for m in marks.values()} == {"tongue"}
    # loud, only where the note has room over its tension: F3, not D3 (47 c at f)
    marks = tpl.released(LINES["tongued, f"], tpl.PLAIN, 1, tpl.RELEASE)
    assert sorted(marks) == [2]
    no_gate = replace(tpl.RELEASE, tongue_room_c=0.0)
    assert sorted(tpl.released(LINES["tongued, f"], tpl.PLAIN, 1, no_gate)) == [1, 2]
    assert tpl.released(LINES["tongued, f"], tpl.PLAIN, 1, tpl.FABLE_RELEASE) == {}


def test_only_a_soft_tongued_note_with_a_narrow_floor_arrives_above():
    # C4 (the 9th partial, a floor of ~39 c at p) arrives above; A#3 (floor ~25 c at p) too;
    # D3 and F3 have the room under them and don't; nothing at f
    line = LINES["tongued, p"]
    marks = tpl.released(line, tpl.PLAIN, 1, tpl.RELEASE)
    t = np.arange(int(3.0 * FS_SIM)) / FS_SIM
    c = tpl.arrivals(line, marks, tpl.RELEASE, t)
    assert 0.0 < c.max() <= tpl.RELEASE.arrive_c
    with tpl.playing() as follow:
        for k in marks:
            n = line[k]
            wide = follow.floor(n.midi, follow.over(n.midi, n.vel)) >= tpl.RELEASE.arrive_floor_c
            seg = c[(t >= n.onset_s - 0.1) & (t < n.onset_s + n.dur_s)]
            assert (seg.max() == 0.0) == wide, tuba.name_of(n.midi)
    loud = LINES["tongued, f"]
    marks = tpl.released(loud, tpl.PLAIN, 1, tpl.RELEASE)
    assert not tpl.arrivals(loud, marks, tpl.RELEASE, t).any()
