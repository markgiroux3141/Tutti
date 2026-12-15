"""Players in a room: seats, pairs and seated sources (tutti/rooms/ensemble.py)."""

import numpy as np

from tutti.rooms import ensemble as en
from tutti.rooms import levels
from tutti.rooms import scene as sc
from tutti.strings import directivity_kinds as dk


def test_a_seat_on_an_arc_faces_the_middle():
    middle = np.array([9.0, 8.05])
    seat = en.arc(middle, 1.5, 246.0, 1.1)
    place = np.array(seat.place_m)
    assert np.isclose(np.hypot(*(place[:2] - middle)), 1.5) and place[2] == 1.1
    a = np.radians(seat.faces_deg)
    to_middle = (middle - place[:2]) / 1.5
    assert np.allclose([np.cos(a), np.sin(a)], to_middle)


def test_a_pair_s_left_microphone_is_on_the_left_of_where_it_looks():
    # looking along -x, the left hand is toward -y
    left, right = en.pair("ortf", [10.8, 8.05, 2.4], 180.0, 0.17, 55.0, "cardioid", 30.0)
    assert (left.name, right.name) == ("ortf_L", "ortf_R")
    assert np.allclose(left.position_m, [10.8, 8.05 - 0.085, 2.4])
    assert np.allclose(right.position_m, [10.8, 8.05 + 0.085, 2.4])
    assert (left.azimuth_deg, right.azimuth_deg) == (235.0, 125.0)
    assert left.elevation_deg == right.elevation_deg == -30.0
    assert (left.pan, right.pan) == (-1.0, 1.0)
    # looking along +y, the left hand is toward -x
    left, _ = en.pair("far", [5.0, 2.0, 3.0], 90.0, 2.0, 0.0, "omni")
    assert np.allclose(left.position_m, [4.0, 2.0, 3.0])


def test_the_recording_s_room_and_pair_are_the_ones_chosen_by_ear():
    # the big room's field, all four switches; two omnis 1 m apart, 3.5 m away and 3 m up
    f = en.FIELD
    assert (f.exact_orders, f.scatter, f.directions, f.wide) == (2, True, True, True)
    at = [9.0 + en.PAIR_FROM_M, 8.05, en.PAIR_UP_M]
    left, right = en.pair("mid", at, 180.0, en.PAIR_APART_M, 0.0, "omni")
    assert np.allclose(right.position_m - left.position_m, [0.0, 1.0, 0.0])
    assert np.allclose(0.5 * (left.position_m + right.position_m), [12.5, 8.05, 3.0])
    assert left.pattern == right.pattern == "omni"


def test_seated_sources_carry_the_player_s_level_and_turn():
    take = np.random.default_rng(0).standard_normal((4, 64))
    parts = {"vc": ("cello", 4)}
    seats = {"vc": en.arc([9.0, 8.05], 1.5, 114.0, 0.6)}
    g = levels.gain("cello")
    (alike,) = en.sources({"vc": take}, parts, seats, alike=True)
    assert np.allclose(alike.signal, g * (take[0] + take[3]))
    (src,) = en.sources({"vc": take}, parts, seats)
    frame = sc.facing(seats["vc"].faces_deg, dk.kind("cello").hold())
    assert np.allclose(src.signal, sc.seated(g * take, frame))
    (turned,) = en.sources({"vc": take}, parts, seats, turned={"vc": 180.0})
    # the same sound every way (W) whichever way the player faces; the dipoles turn
    assert np.allclose(turned.signal[0], src.signal[0])
    assert not np.allclose(turned.signal[1:], src.signal[1:])


def test_the_cores_to_play_on_are_what_is_asked_or_what_is_free(monkeypatch):
    monkeypatch.setenv("TUTTI_JOBS", "3")
    assert en.free_cores() == 3
    monkeypatch.setenv("TUTTI_JOBS", "0")
    assert en.free_cores() == 1
    monkeypatch.delenv("TUTTI_JOBS")
    import os

    assert 1 <= en.free_cores() <= (os.cpu_count() or 1)
