"""The horn's embouchure inside a take (tutti/brass/horn_embouchure.py; docs/brass/HORN_PLAN.md
"The low register's embouchure"): its Python loop is ``lips._run_python`` with the lips' width
and mass law read per step, the Rust loop agrees with it, and without the tracks both are the
trumpet's engine bit for bit. On the trumpet's tube (no bell is solved)."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from tutti.brass import brass, horn_embouchure, lips, trumpet_lab
from tutti.brass import horn_lab as lab
from tutti.brass import horn_player as hp
from tutti.brass import trumpet as tr
from tutti.brass.brass import FS_SIM
from tutti.brass.trumpet_player import LineNote

GEO = tr.Geometry(loops_m=(0.2175, 0.1177, 0.3256), lip_mu=7.33, slide_m=-0.0128)
KEYS = ("radiated", "mouthpiece", "lips", "h", "flow", "swing")
# The horn's lip, a one-mass lip (no mass law: the track's 0 leaves ``Lip.mu``), and a lip with
# the lips' swept flows and the channel's air (every place the width enters the loop).
# And the trumpet's, whose contact is timed inside the step (``Lip.contact_timed``; its low
# register plays this loop: trumpet_player.simulate).
LIPS = [
    lab.LIPS["horn"],
    lips.Lip(mu=7.33),
    replace(lab.LIPS["horn"], swept_m=3e-3, chan_inert_m=2e-3, chan_viscous=1.0),
    trumpet_lab.LIP,
]


def _take(seconds: float = 0.12):
    ev = [brass.Event(0.005, 58, True, 0.6), brass.Event(0.06, 56, True, 0.6)]
    horn = GEO.horn()
    return horn, brass.build(horn), tr.perform(GEO, ev, seconds, seed=3)


@pytest.mark.parametrize("lip", LIPS)
def test_the_reference_is_the_trumpets_loop_at_constant_tracks(lip):
    horn, net, ctl = _take()
    a = lips.simulate(horn, ctl, lip, net, engine="python")
    b = horn_embouchure.simulate(horn, ctl, lip, lip.width_m, lip.mu_hz, net, engine="python")
    for k in KEYS:
        assert np.array_equal(a[k], b[k]), k
    assert np.max(np.abs(a["mouthpiece"])) > 100.0  # it played


@pytest.mark.parametrize("lip", LIPS)
def test_rust_at_constant_tracks_is_rust_without(lip):
    pytest.importorskip("tutti_engines")
    horn, net, ctl = _take()
    a = lips.simulate(horn, ctl, lip, net, engine="rust")
    b = horn_embouchure.simulate(horn, ctl, lip, lip.width_m, lip.mu_hz, net, engine="rust")
    for k in KEYS:
        assert np.array_equal(a[k], b[k]), k


@pytest.mark.parametrize("lip", [LIPS[0], LIPS[2], LIPS[3]])
@pytest.mark.parametrize("nl", [0.0, 1.0])
def test_rust_agrees_with_the_reference_on_moving_tracks(lip, nl):
    pytest.importorskip("tutti_engines")
    horn, net, ctl = _take()
    t = np.arange(ctl.mouth_pa.size) / FS_SIM
    width = np.interp(t, [0.03, 0.08], [17.5e-3, lip.width_m])
    mass = np.interp(t, [0.03, 0.08], [0.5 * lip.mu_hz, lip.mu_hz])
    a = horn_embouchure.simulate(horn, ctl, lip, width, mass, net, engine="python", nl=nl)
    b = horn_embouchure.simulate(horn, ctl, lip, width, mass, net, engine="rust", nl=nl)
    for k in KEYS:
        scale = max(float(np.max(np.abs(a[k]))), 1e-30)
        err = float(np.max(np.abs(a[k] - b[k]))) / scale
        assert err < 1e-9, (k, err)
    still = lips.simulate(horn, ctl, lip, net, engine="rust", nl=nl)
    assert np.max(np.abs(b["mouthpiece"] - still["mouthpiece"])) > 10.0  # the tracks act


def test_the_low_registers_embouchure_goes_with_the_note():
    old = lab.LIP_NAME
    try:
        lab.use_lip("horn")
        own = lab.LIPS["horn"]
        # at and under B2 the wide trial lip, as it was fitted and heard
        for m in (35, 40, 47):
            assert lab.lip_for(m, "normal") == lab.LIPS["wide"]
        # from E3 up the lip's own, and the hands without it (the stopped horn, no hand named)
        assert lab.lip_for(52, "normal") is own and lab.lip_for(77, "normal") is own
        assert lab.lip_for(40, "stopped") is own and lab.lip_for(40) is own
        # between: even steps a semitone
        got = [lab.embouchure_of(m, "normal") for m in (48, 49, 50, 51)]
        assert [round(1e3 * w, 3) for w, _mu in got] == [16.0, 14.5, 13.0, 11.5]
        assert [round(mu / own.mu_hz, 3) for _w, mu in got] == [0.6, 0.7, 0.8, 0.9]
        lab.use_lip("trumpet")  # the first lips have one embouchure
        assert lab.lip_for(40, "normal") is lab.LIPS["trumpet"]
    finally:
        lab.use_lip(old)


@pytest.fixture
def horn_lip():
    old = lab.LIP_NAME
    lab.use_lip("horn")
    try:
        if not lab.config_path().exists():
            pytest.skip("config/brass/horn_horn.json is not written yet")
        yield
    finally:
        lab.use_lip(old)


def test_the_players_embouchure_moves_with_the_lips_glide(horn_lip):
    """A line inside one register has one embouchure; across the join the two tracks move in
    the slur's own time, and before a tongued note's breath."""
    n = LineNote
    h = hp.PLAIN
    wide = (lab.LIPS["wide"].width_m, lab.LIPS["wide"].mu_hz)
    own = (lab.LIP.width_m, lab.LIP.mu_hz)
    with hp.playing("normal") as f:
        if "embouchure" not in f.row(46):
            pytest.skip("the config has no low register's embouchure yet")
        assert f.embouchure(46) == wide and f.embouchure(53) == own
    assert hp.embouchure([n(41, 0.1, 0.5), n(46, 0.6, 0.5, True)], "normal", h) == wide
    assert hp.embouchure([n(53, 0.1, 0.5), n(58, 0.6, 0.5, True)], "normal", h) == own
    # B flat 2 slurred to F3, then B flat 2 tongued after a rest
    line = [n(46, 0.1, 0.5), n(53, 0.6, 0.5, True), n(46, 1.6, 0.5)]
    size = int(2.4 * FS_SIM)
    width, mass = hp.embouchure(line, "normal", h, 1, size)
    t = np.arange(size) / FS_SIM
    played = hp.tp.timed(line, h, 1)
    t0, slur, kind = hp.glides(played, h, hp.tp._note_habits(h, played, 1))[1]
    assert kind == "slur"
    assert np.all(width[t <= t0] == wide[0]) and np.all(mass[t <= t0] == wide[1])
    held = (t >= t0 + slur) & (t < 1.3)
    assert np.all(width[held] == own[0]) and np.all(mass[held] == own[1])
    mid = (t > t0) & (t < t0 + slur)
    assert np.all(np.diff(width[mid]) < 0) and np.all(np.diff(mass[mid]) > 0)
    breath = played[2].onset_s - h.lead_s - h.breath_on_s
    assert np.all(width[t >= breath] == wide[0])
    assert width[int((breath - 0.5 * hp.EMBOUCHURE_SET_S) * FS_SIM)] > own[0]
