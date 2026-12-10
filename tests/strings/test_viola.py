"""The viola (docs/strings/VIOLA_PLAN.md): the violist's profile leaves the violin's player as it
was, the Philharmonia violist's analysis settings registered from the viola's side (the violin's and
the cello's unchanged), and the plucked string's switches (the mute, tratto's friction)."""

from __future__ import annotations

import numpy as np
import pytest

from tutti.strings.viola import viola as va
from tutti.strings.violin import philharmonia as ph
from tutti.strings.violin import player
from tutti.strings.violin import violin as vn
from tutti.woodwind.air import Event


def test_the_violists_analysis_is_registered_and_the_others_unchanged() -> None:
    a = ph.ANALYSIS["viola"]
    # sized for C3 (130.8 Hz): the +-3 % band holds >= 3 bins of the padded 0.1 s window, the level
    # windows over a period of C3
    assert (0.06 * 130.8) / (10.0 / a.pad) >= 3
    assert a.env_s >= 1 / 130.8 and a.art_s >= 1 / 130.8
    assert ph.ANALYSIS["violin"] == ph.Analysis()
    assert ph.ANALYSIS["cello"] == ph.Analysis(pad=8, env_s=0.02, art_s=0.02, harm_cycles=100.0)


def test_playing_puts_the_violinists_player_back() -> None:
    before = {k: getattr(player, k) for k in va.PROFILE}
    before_vn = {k: getattr(vn, k) for k in va.VIOLIN_PROFILE}
    with va.playing():
        assert player.OPEN_MIDI == va.OPEN_MIDI
        assert player.PIZZ_X_M == va.PIZZ_X_M
        # the violist's group-1 rates (VIOLA_PLAN.md VA7), not the violinists'
        assert player.TRILL_RATE == 12.55
        assert player.tremolo_rate(0.9) == pytest.approx(11.3)
    for k, v in before.items():
        assert getattr(player, k) is v, k
    for k, v in before_vn.items():
        assert getattr(vn, k) is v, k


def _pluck(midi: int, string: int, **sim) -> np.ndarray:
    t0, hold = 0.05, 0.15
    ev = [Event(t0, midi, True, 0.5), Event(t0 + hold, midi, False)]
    ctl = va.perform(ev, t0 + hold, seed=1, only_string=string, pizz=[(0.0, t0 + hold + 1.0)])
    return np.asarray(va.simulate(ctl, **sim)["radiated"], float)


@pytest.fixture(scope="module")
def open_a() -> np.ndarray:
    return _pluck(69, 3)


def test_no_mute_is_the_plain_take(open_a: np.ndarray) -> None:
    assert np.array_equal(_pluck(69, 3, mute_kg=0.0), open_a)


def test_the_mute_changes_the_sound(open_a: np.ndarray) -> None:
    muted = _pluck(69, 3, mute_kg=va.MUTE_KG)
    assert muted.shape == open_a.shape
    assert not np.allclose(muted, open_a)


def test_trattos_friction_lies_between_wood_and_rosin() -> None:
    f = va.tratto_friction()
    lo, hi = sorted((va.FRICTION.mu_s, va.TRATTO_WOOD[0]))
    assert lo <= f.mu_s <= hi
    lo, hi = sorted((va.FRICTION.mu_d, va.TRATTO_WOOD[1]))
    assert lo <= f.mu_d <= hi


def test_the_marks_and_the_vertical_body_are_the_violas() -> None:
    from tutti.strings.violin import vibrato_rules as vr

    # molto vibrato's ratios registered from the viola's side (the others unchanged)
    assert vr.MOLTO["viola"] == (1.32, 1.02)
    assert vr.MOLTO["violin"] == (1.62, 1.32) and vr.MOLTO["cello"] == (1.43, 1.14)
    marked = vr.apply_marks(
        [(0.0, 5.5, 14.7, 0.0, 1.0), (1.0, 5.5, 14.7, 0.0, 2.0), (2.0, 5.5, 14.7, 0.0, 3.0)],
        [(0.0, 1.0, "molto"), (1.0, 2.0, "non")],
        None,
        "viola",
    )
    assert marked[0][2] == pytest.approx(14.7 * 1.32) and marked[0][1] == pytest.approx(5.5 * 1.02)
    assert marked[1][2] == 0.0 and marked[2][2] == 14.7
    # the body's vertical answer: a gain per mode, fitted to Maestre's measured viola
    g = va.vertical_gains(va.radiating_modes())
    lo, hi = va.VERTICAL_GAIN_RANGE
    assert len(g) > 0 and all(lo <= x <= hi for x in g)


def test_a_snap_and_a_strike_sound() -> None:
    for kind in ("snap", "battuto"):
        ev = [Event(0.05, 55, True, 0.7), Event(0.2, 55, False)]
        ctl = va.perform(ev, 0.25, seed=1, **{kind: [(0.0, 1.0)]})
        x = np.asarray(va.simulate(ctl)["radiated"], float)
        assert np.all(np.isfinite(x)) and np.max(np.abs(x)) > 0, kind
