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


def test_a_wind_is_two_sources_along_its_bore_turned_together(monkeypatch):
    """SO2b: a wind's 18 channels are the holes' and the bell's nine, each at its centre along
    the bore as the player holds it, both turned with the player."""
    monkeypatch.setattr(en.levels, "gain", lambda instrument: 2.0)  # the winds' gains: WR5
    take = np.random.default_rng(1).standard_normal((18, 64))
    parts = {"cl": ("clarinet", 2)}
    seats = {"cl": en.arc([9.0, 8.05], 2.0, 200.0, 1.2)}
    kind = dk.kind("clarinet")
    places = kind.places()
    assert list(places) == ["holes", "bell"]
    # the bell is at the mouth, half the bore along; the holes' centre between it and the reed
    assert 0.3 < places["bell"] < 0.35 and -0.1 < places["holes"] < 0.0
    frame = sc.facing(seats["cl"].faces_deg, kind.hold())
    holes, bell = en.sources({"cl": take}, parts, seats)
    assert (holes.name, bell.name) == ("cl:holes", "cl:bell")
    here = np.array(seats["cl"].place_m)
    for s, along, rows in ((holes, places["holes"], take[:9]), (bell, places["bell"], take[9:])):
        assert np.allclose(s.position_m, here + along * frame[:, 0])
        assert np.allclose(s.signal, sc.seated(2.0 * rows, frame))
    # the bell's aim: down and forward from where the player faces (Mic#06, 52.6 deg below)
    aim = (bell.position_m - holes.position_m) / np.linalg.norm(bell.position_m - holes.position_m)
    a = np.radians(seats["cl"].faces_deg)
    assert aim[2] < -0.5 and aim[:2] @ [np.cos(a), np.sin(a)] > 0.5
    # turned: both places swing about the seat, the sound every way (W) stays
    h2, b2 = en.sources({"cl": take}, parts, seats, turned={"cl": 90.0})
    for s, s2 in ((holes, h2), (bell, b2)):
        assert np.isclose(np.linalg.norm(s2.position_m - here), np.linalg.norm(s.position_m - here))
        assert np.allclose(s2.signal[0], s.signal[0])
        assert not np.allclose(s2.signal[1:], s.signal[1:])
    # alike: each sends its top every way, at its own place
    ah, ab = en.sources({"cl": take}, parts, seats, alike=True)
    assert np.allclose(ah.signal, 2.0 * (take[0] + take[3] + take[6]))
    assert np.allclose(ab.signal, 2.0 * (take[9] + take[12] + take[15]))
    assert np.allclose(ab.position_m, bell.position_m)


def test_eighteen_channels_are_a_wind_s_alone(monkeypatch):
    import pytest

    monkeypatch.setattr(en.levels, "gain", lambda instrument: 1.0)
    seats = {"vc": en.arc([9.0, 8.05], 1.5, 114.0, 0.6)}
    with pytest.raises(ValueError, match="wind's two sources"):
        en.sources({"vc": np.zeros((18, 8))}, {"vc": ("cello", 1)}, seats)


def test_a_wind_s_channels_file_is_read_as_its_two_sources(tmp_path):
    import json
    import os

    import soundfile as sf

    score = tmp_path / "piece.ly"
    score.write_text("% a score\n", encoding="utf-8")
    old = score.stat().st_mtime - 10
    os.utime(score, (old, old))
    take = 0.01 * np.random.default_rng(2).standard_normal((18, 480))
    sf.write(tmp_path / "cl_wxyz.wav", take.T, en.FS, subtype="FLOAT")
    (tmp_path / "starts.json").write_text(json.dumps({"cl": 0.5}), encoding="utf-8")
    placed = en.takes(score, {"cl": ("clarinet", 2)}, tmp_path)
    assert placed["cl"].shape == (18, 480)
    assert np.allclose(placed["cl"], take, atol=1e-7)


def test_a_take_of_the_other_order_is_played_again(tmp_path, monkeypatch):
    """SO4: a kept four-channel file serves order 1 as it is; order 2 plays the part again with
    `--order 2` (and order 1 a nine-channel file with `--order 1`)."""
    import json
    import os

    import soundfile as sf

    score = tmp_path / "piece.ly"
    score.write_text("% a score\n", encoding="utf-8")
    old = score.stat().st_mtime - 10
    os.utime(score, (old, old))
    four = 0.01 * np.random.default_rng(3).standard_normal((4, 480))
    sf.write(tmp_path / "vc_wxyz.wav", four.T, en.FS, subtype="FLOAT")
    (tmp_path / "starts.json").write_text(json.dumps({"vc": 0.5}), encoding="utf-8")
    asked = []

    def run(cmd, **kw):
        asked.append(cmd)
        rows = 4 if cmd[cmd.index("--order") + 1] == "1" else 9
        wxyz = cmd[cmd.index("--channels") + 1]
        sf.write(wxyz, np.zeros((480, rows)), en.FS, subtype="FLOAT")

        class Done:
            returncode, stdout, stderr = 0, "the take starts 0.5 s into the score", ""

        return Done()

    monkeypatch.setattr(en.subprocess, "run", run)
    parts = {"vc": ("cello", 4)}
    placed = en.takes(score, parts, tmp_path, order=1, log=lambda line: None)
    assert not asked and np.allclose(placed["vc"], four, atol=1e-7)
    placed = en.takes(score, parts, tmp_path, order=2, log=lambda line: None)
    assert len(asked) == 1 and asked[0][asked[0].index("--order") + 1] == "2"
    assert placed["vc"].shape == (9, 480)
    en.takes(score, parts, tmp_path, order=2, log=lambda line: None)  # kept now
    assert len(asked) == 1
    placed = en.takes(score, parts, tmp_path, order=1, log=lambda line: None)
    assert len(asked) == 2 and placed["vc"].shape == (4, 480)
