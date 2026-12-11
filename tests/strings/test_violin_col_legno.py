"""The violin's col legno, snap pizzicato and harmonic glissando (docs/strings/VIOLIN_PLAN.md
"Articulations, the cello's pass carried over")."""

import math

import numpy as np
import pytest

from tutti.strings.violin import body as bd
from tutti.strings.violin import engine as en
from tutti.strings.violin import score
from tutti.strings.violin import struck_bow as sb
from tutti.strings.violin import violin as vn
from tutti.woodwind.air import Event


def test_the_violin_bow_weighs_guettlers_60_g():
    md = sb.fe(sb.violin_bow())
    assert abs(md.mass_kg - 0.060) < 1e-6
    assert 40.0 < md.f_hz[md.f_hz > 5.0][0] < 70.0  # the held bow's swing on the grip


def test_the_measured_body_answers_a_vertical_push_at_mclennans_stiffness():
    """The vertical answer added to the fitted (direct) body: its static vertical compliance is
    the modes' (solved to McLennan's 150 kN/m) in series with the bridge's bounce; without it the
    body is as before."""
    b0 = vn.body()
    b1 = vn.body(vertical=True)
    assert b0.bv is None and b1.bv is not None
    n = b0.a.shape[0]
    assert np.array_equal(b1.b[:n], b0.b)
    static = float(-(b1.cv @ np.linalg.solve(b1.a, b1.bv)))  # displacement per newton at DC
    wv = 2 * math.pi * vn.BRIDGE_BOUNCE_HZ
    k_bounce = vn.BODY.bridge_mass_kg * wv * wv
    want = 1.0 / vn.VERTICAL_STIFFNESS_N_M + 1.0 / k_bounce
    assert abs(static / want - 1.0) < 0.02
    with pytest.raises(ValueError):
        bd.direct_state_space(
            [bd.Mode("m", 300.0, 20.0, 0.1, 0.0)], vertical=bd.Vertical((), 1e-3, 6e3, 20)
        )


def test_a_battuto_note_strikes_and_never_reaches_the_board():
    ev = [Event(0.05, 69, True, 0.3), Event(0.3, 69, False)]
    ctl = vn.perform(ev, 0.2, seed=7, battuto=[(0.0, 1.0)])
    out = vn.simulate(ctl)
    assert np.isfinite(out["radiated"]).all()
    assert out["strike_n"].max() > 0.1
    assert out["board_n"].max() == 0.0


def test_a_snap_slaps_the_board_after_the_pinch_opens():
    ev = [Event(0.1, 62, True, 0.7), Event(0.4, 62, False)]
    ctl = vn.perform(ev, 0.2, seed=7, snap=[(0.0, 1.0)])
    assert ctl.pluck_angle is not None and ctl.pluck_angle.max() == pytest.approx(math.pi / 2)
    out = vn.simulate(ctl)
    hit = np.flatnonzero(out["board_n"] > 0)
    assert hit.size and 0.1 < hit[0] / en.FS_SIM < 0.104  # within 4 ms of the release at 0.1 s
    assert np.isfinite(out["radiated"]).all() and np.abs(out["radiated"]).max() < 2.0
    # a pluck off the bowing plane needs the vertical polarization (in both engines)
    with pytest.raises(ValueError, match="vertical polarization"):
        en.simulate(vn.grids(), vn.body(), vn.FRICTION, vn.fingers(), 0.0, ctl, engine="rust",
                    pluck=vn.PLUCK)  # fmt: skip


def test_an_ordinary_pizzicato_has_no_angle_or_board():
    ev = [Event(0.1, 62, True, 0.7), Event(0.4, 62, False)]
    ctl = vn.perform(ev, 0.15, seed=7, pizz=[(0.0, 1.0)])
    assert ctl.pluck_angle is None
    assert "board_n" not in vn.simulate(ctl)


def test_the_board_lies_under_a_stopped_string_at_its_stop():
    x = np.array([0.058, 0.1, 0.2, 0.3])
    h_open = en.board_heights(vn.BOARD, 0, x, vn.LENGTH_M, vn.LENGTH_M)
    assert h_open[0] == pytest.approx(vn.BOARD.end_height_m[0])
    h_stop = en.board_heights(vn.BOARD, 0, x, vn.LENGTH_M, 0.2)
    assert h_stop[2] == pytest.approx(0.0, abs=1e-12)
    assert np.isnan(en.board_heights(vn.BOARD, 0, np.array([0.03]), vn.LENGTH_M, vn.LENGTH_M))[0]


def test_the_harmonic_glissandos_touch_slides_along_the_open_string():
    from tutti.strings.violin import player

    ev = [Event(0.1, 55, True, 0.5), Event(1.1, 55, False)]
    ctl, _ = player.perform(ev, 1.2, (vn.LENGTH_M,) * 4, seed=7, hgliss=[(0.1, 1.1, 55, 74)])
    k = player.HGLISS_FINGER
    fs = en.FS_SIM
    at = lambda t: float(ctl.finger_x_m[int(t * fs), k])  # noqa: E731
    assert ctl.finger_string[int(0.5 * fs), k] == 0  # on the G
    # linear from the nut (x0, the open G's place) after HGLISS_LEAD_S to D5's place at 1.1 s
    x0, x1 = vn.LENGTH_M, player.stop_m(vn.LENGTH_M, 19)
    t_go = 0.1 + player.HGLISS_LEAD_S
    want = x0 + (x1 - x0) * (1.09 - t_go) / (1.1 - t_go)
    assert at(1.09) == pytest.approx(want, rel=0.01)
    assert at(0.2) > at(0.6) > at(1.0)
    assert 0.0 < ctl.finger_press[int(0.6 * fs), k] < 1.0  # a touch, not a stop


def test_a_notated_glissando_slides_for_its_intervals_time():
    """``gliss``: the slide into the next note takes ``GLISS_S0`` + ``GLISS_S_PER_SEMITONE`` a
    semitone (the violinist's), where an expressive slide takes ``SLIDE_S``; the cello's own
    profile keeps its flat time."""
    from tutti.strings.violin import cello, player

    notes = [(0.0, 1.0, 74, 1, 0, 0, "gliss"), (1.0, 2.0, 81, 1, 2, 1, "")]
    assert score.gliss_targets(notes) == [(1.0, 7.0)]
    a = player.choose(74, 0, 2)
    b = player.choose(81, 0, 2)
    assert a.string == b.string == 2 and a.position != b.position
    ev = [Event(0.1, 74, True, 0.5), Event(1.1, 81, True, 0.5), Event(1.15, 74, False),
          Event(2.0, 81, False)]  # fmt: skip
    kw = dict(seed=7, fingering=[(0.1, 74, a), (1.1, 81, b)], slides=[1.1])
    _c, port = player.perform(ev, 2.2, (vn.LENGTH_M,) * 4, **kw)
    _c, gl = player.perform(ev, 2.2, (vn.LENGTH_M,) * 4, gliss=[(1.1, 7.0)], **kw)
    d = player.GLISS_S0 + 7 * player.GLISS_S_PER_SEMITONE
    assert d == pytest.approx(0.611)
    assert 1.1 - port.slides[1.1] == pytest.approx(player.SLIDE_LEAD * player.SLIDE_S)
    assert 1.1 - gl.slides[1.1] == pytest.approx(player.SLIDE_LEAD * d)
    assert cello.PROFILE["GLISS_S0"] == player.SLIDE_S
    assert cello.PROFILE["GLISS_S_PER_SEMITONE"] == 0.0


def test_the_scores_col_legno_snap_and_hgliss_marks():
    notes = [
        (0.0, 0.5, 69, 1, 0, 0, "clb"),
        (0.5, 1.0, 69, 1, 1, 1, "clb"),
        (1.0, 1.5, 62, 1, 2, 2, "snap"),
        (2.0, 3.0, 55, 1, 4, 3, "hgliss:D5"),
        (3.0, 3.5, 69, 1, 6, 4, "clt"),
    ]
    assert score.mark_spans(notes, "clb") == [(-0.001, 1.0)]
    assert score.mark_spans(notes, "snap") == [(0.999, 1.5)]
    assert score.hgliss_spans(notes) == [(2.0, 3.0, 55, 74)]
    assert score.muted_spans(notes, "clt") == [(3.0, math.inf)]  # no rest before it: at once
