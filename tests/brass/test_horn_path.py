"""The horn's dynamics path: the margin a row keeps to its slot's edges, and the finer look
for an edge (scripts/brass/horn_dynamics.py; docs/brass/HORN_PLAN.md "The stopped line").
No note is simulated: the cells are written out here."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "brass"))

import horn_chart as hc  # noqa: E402
import horn_dynamics as hd  # noqa: E402

GUARD = 0.025


def cells(*rows):
    """(tension, cents, steady) rows as the path's cells."""
    return [(ry, {"cents": c, "lw": 90.0, "steady": ok}) for ry, c, ok in rows]


# a note whose slot ends flat: the last steady cell 20 c under the note, the next partial over it
FLAT = cells((1.1125, -44.0, True), (1.1375, -35.0, True), (1.15, -31.0, True),
             (1.1625, -26.0, True), (1.1875, 193.0, False))  # fmt: skip


def test_the_paths_two_costs_keep_their_names():
    # the path's cost per cent of tension moved, and how far off another partial sounds: one
    # name for both once made the first 200 x itself
    assert hd.JUMP_C == 0.5 and hd.OTHER_C == 100.0


def test_a_row_flat_at_its_slots_top_keeps_the_margin_under_a_jump():
    z = hd.zero_of(FLAT)
    assert z[0] == 1.1625  # nearest pitch: the last steady cell
    ratio, cents, _lw = hd.guarded(FLAT, z, GUARD)
    # under an edge past which the note is another partial's the full margin is worth 20 c:
    # more than the 9 c of pitch it costs here
    assert ratio == pytest.approx(1.1375) and cents == pytest.approx(-35.0)


def test_the_edge_is_looked_for_between_the_last_steady_cell_and_the_first_that_fails():
    row = hd.guarded(FLAT, hd.zero_of(FLAT), GUARD, hd.EDGE_BACK)
    assert hd.refine_wants(FLAT, row[0], row[1], GUARD) == [1.175]
    found = sorted([*FLAT, *cells((1.175, -22.0, True))], key=lambda t: t[0])
    row = hd.guarded(found, hd.zero_of(found), GUARD, hd.EDGE_BACK)
    assert hd.refine_wants(found, row[0], row[1], GUARD) == [1.18125]
    fine = sorted([*found, *cells((1.18125, 192.0, False))], key=lambda t: t[0])
    row = hd.guarded(fine, hd.zero_of(fine), GUARD, hd.EDGE_BACK)
    assert hd.refine_wants(fine, row[0], row[1], GUARD) == []  # known to EDGE_RES
    # the edge counts EDGE_BACK inside the first failing cell, and the row a margin under it
    run, lo_bad, hi_bad = hd.run_of(fine, row[0])
    assert hd.edges_of(run, lo_bad, hi_bad, hd.EDGE_BACK)[1] == pytest.approx(1.16875)
    assert row[0] == pytest.approx(1.14375, abs=3e-4)  # read on a mesh of tensions
    # a row in tune asks for nothing
    assert hd.refine_wants(fine, row[0], -3.0, GUARD) == []


def test_without_the_set_back_the_edges_are_the_runs_own_cells():
    run, lo_bad, hi_bad = hd.run_of(FLAT, 1.15)
    assert hd.edges_of(run, lo_bad, hi_bad, 0.0) == (1.1125, 1.1625)
    assert lo_bad is None and hi_bad == 1.1875


def test_a_fingerings_place_is_where_the_path_would_play_it():
    rys = hc.RYS
    # steady and rising 4 c a step up to 1.2, the next partial from 1.225: in tune at the top
    grid = {
        f"{ry}|{x}": {"cents": 400.0 * (ry - 1.2) / 2.5 if ry <= 1.2 else 220.0,
                      "rad_db": 90.0, "steady": ry <= 1.2}
        for ry in rys for x in hc.XS
    }  # fmt: skip
    # the note is in tune only on the slot's last steady tension: the place is a margin inside
    assert hc.place_cents(grid, 1.0) == pytest.approx(-4.0, abs=0.5)
    assert hc.place_c(grid, 1.0) == pytest.approx(4.0, abs=0.5)
    none = {k: {**v, "steady": False} for k, v in grid.items()}
    assert hc.place_cents(none, 1.0) is None


def _trial(offset_c: float, steady_to: float = 1.2, xs=None) -> dict:
    """A fingering's trial cells: steady up to ``steady_to``, 4 c a step, ``offset_c`` at 1.2."""
    return {
        f"{ry}|{x}": {"cents": offset_c + 400.0 * (ry - 1.2) / 2.5, "rad_db": 90.0,
                      "steady": ry <= steady_to}
        for ry in hc.RYS for x in (xs or hc.XS)
    }  # fmt: skip


def test_the_loud_breaths_on_the_steepened_bore_choose_among_the_best_fingerings():
    # two fingerings in tune on the linear trials, the first by its fewer keys
    one = {"valves": [1], "cents": 30.0, "cells": _trial(4.0)}
    two = {"valves": [1, 2], "cents": 40.0, "cells": _trial(4.0)}
    far = {"valves": [2, 3], "cents": 90.0, "cells": _trial(44.0)}
    assert [e["valves"] for _s, e in hc.ranked([far, two, one])] == [[1], [1, 2], [2, 3]]
    # loud, on the steepened bore, the first has no steady tension: the second is taken
    one["loud"] = _trial(4.0, steady_to=0.0, xs=hc.LOUD_XS)
    two["loud"] = _trial(4.0, xs=hc.LOUD_XS)
    assert hc.loud_n(one) == 0 and hc.loud_n(two) == len(hc.LOUD_XS)
    assert [e["valves"] for _s, e in hc.ranked([far, two, one])] == [[1, 2], [1], [2, 3]]
    # the linear order stays known, and a fingering not tried loud is not preferred
    assert [e["valves"] for _s, e in hc.ranked([far, two, one], loud=False)][0] == [1]
    # an F side fingering counts its keys (the thumb), not its extra loops
    assert hc.n_keys([1, 2, 4, 5, 6]) == 3 and hc.key_of([1, 2, 4, 5, 6]) == "F12"
