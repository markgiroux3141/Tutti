"""The horn's B flat side: the bore, the mouthpiece and the slide, the chart, the hand's area in
the bell (tutti/brass/horn.py, horn_bell.py; docs/brass/HORN_PLAN.md). No boundary-element
solution is run here."""

from __future__ import annotations

import math

import numpy as np
import pytest

from tutti.brass import horn
from tutti.brass import horn_bell as hb


def test_the_profile_is_the_measured_paxman_bore():
    xs = [p[0] for p in horn.PROFILE]
    assert xs == sorted(xs) and xs[0] == 0.0
    assert xs[-1] == pytest.approx(2.7353, abs=1e-4)  # the open B flat tubing with its mouthpiece
    assert horn.PROFILE[-1][1] == pytest.approx(0.1547, abs=1e-4)  # a 309 mm bell
    cyl = [r for x, r in horn.PROFILE if 0.51 < x < 0.65]
    assert all(abs(r - horn.BORE_R_M) < 0.5e-3 for r in cyl)


def test_the_published_geometry_is_the_figure_and_the_fitted_one_adds_tube():
    pub = horn.Geometry(slide_m=0.0, mouthpiece=None).horn(valved=False).main
    assert tuple(zip(pub.x_m, pub.r_m, strict=True)) == horn.PROFILE
    fit = horn.Geometry().horn(valved=False).main
    mp = horn.MOUTHPIECE
    assert mp is horn.EBNER  # a measured horn mouthpiece, as tabulated
    longer = mp.points()[-1][0] - horn.JOIN_X_M + 2 * horn.SLIDE_MEASURED_M
    assert fit.length_m == pytest.approx(pub.length_m + longer, abs=1e-9)
    assert fit.r_m[0] == pytest.approx(8.75e-3) and min(fit.r_m) == pytest.approx(2.325e-3)
    assert fit.r_m[-1] == pub.r_m[-1]
    # the bell past the slide is the figure's, moved whole
    assert np.allclose(np.diff(fit.x_m[-20:]), np.diff(pub.x_m[-20:]))
    assert mp.cup_m == pytest.approx(0.0315) and 2.8 < mp.cup_cm3() < 3.2
    # the first try's funnel still builds
    funnel = horn.Mouthpiece(0.032, 2.25e-3)
    assert funnel.points()[-1] == (pytest.approx(0.067), horn.JOIN_R_M)
    assert 3.0 < funnel.cup_cm3() < 4.5
    # the player's slide is pushed in from the measured horn's
    assert 0.0 < horn.SLIDE_PLAYED_M < horn.SLIDE_MEASURED_M


def test_the_valves_sit_in_the_cylinder_after_the_slide():
    h = horn.Geometry().horn()
    assert len(h.valves) == 3
    for v in h.valves:
        assert h.main.radius(np.array([v.entry_m]))[0] == pytest.approx(horn.BORE_R_M, abs=0.5e-3)
    assert [round(v.loop.length_m, 4) for v in h.valves] == list(horn.LOOP_GUESS_M)


def test_the_chart_is_the_b_flat_horns_fingering():
    def w(name: str):  # written, in F
        return horn.CHART[horn.written(name)]

    expect = {
        "C4": ((), 3), "B3": ((2,), 3), "G3": ((1, 3), 3), "F#3": ((1, 2, 3), 3),
        "F4": ((), 4), "E4": ((2,), 4), "D4": ((1, 2), 4), "A4": ((), 5), "G4": ((1,), 5),
        "C5": ((), 6), "B4": ((2,), 6), "F5": ((), 8), "D5": ((1, 2), 8), "G5": ((), 9),
        "A5": ((), 10), "C6": ((), 12), "B5": ((2,), 12),
    }  # fmt: skip
    for name, entry in expect.items():
        assert w(name) == entry, name
    assert horn.name_of(horn.LOWEST) == "E2" and horn.name_of(horn.HIGHEST) == "F5"
    assert horn.harmonic_hz(4) == pytest.approx(4 * 58.2705, rel=1e-4)
    assert horn.harmonic_hz(4, (1,)) == pytest.approx(4 * 58.2705 * 2 ** (-2 / 12), rel=1e-4)


def test_the_hand_blocks_its_section_and_never_the_whole_bell():
    body = hb.horn_body(horn.Geometry().profile())
    z = np.linspace(body.z_cut_m, 0.0, 400)
    r = np.array([body.radius(v) for v in z])
    s_bell = math.pi * r**2
    flat = hb.Hand(tip_m=0.15)
    a = flat.blocked_m2(z, r)
    assert np.all(a[z < -0.15] == 0.0)  # nothing ahead of the fingertips
    assert a[-1] == 0.0  # faded out at the rim
    assert np.all(a <= (1 - flat.leak) * s_bell + 1e-12)
    assert 8e-4 < a.max() < 27e-4  # a hand's own section
    cupped = hb.Hand(tip_m=0.15, cup=0.6).blocked_m2(z, r)
    assert np.all(cupped >= a - 1e-15) and cupped.max() > a.max()
    stopped = hb.Hand(tip_m=0.21, cup=1.0, leak=0.02, seal_from_m=0.03, seal_m=0.10)
    share = stopped.blocked_m2(z, r) / s_bell
    assert share.max() == pytest.approx(0.98, abs=1e-6)
    sealed = z[share > 0.979]  # a stretch closed but for the leak, not a point
    assert sealed.max() - sealed.min() > 0.03


def test_the_bell_is_cut_at_20_mm_inside_the_flare():
    body = hb.horn_body(horn.Geometry().profile())
    assert body.radius(body.z_cut_m) == pytest.approx(20e-3, abs=1e-6)
    assert -0.25 < body.z_cut_m < -0.19
    # a longer tube upstream leaves the bell's body, and so its cache key, alone
    longer = horn.Geometry(slide_m=0.05).profile()
    assert hb.horn_body(longer) == body


def test_the_f_side_is_four_more_valves_and_the_default_horn_has_none():
    assert horn.Geometry().n_valves == 3 and len(horn.Geometry().horn().valves) == 3
    geo = horn.Geometry(f_loops_m=horn.F_LOOPS_M)
    h = geo.horn()
    assert geo.n_valves == 7 and len(h.valves) == 7
    # the B flat side's valves are where they were, with their loops
    for a, b in zip(h.valves[:3], horn.Geometry().horn().valves, strict=True):
        assert (a.entry_m, a.exit_m, a.loop.length_m) == (b.entry_m, b.exit_m, b.loop.length_m)
    for v in h.valves[3:]:
        assert h.main.radius(np.array([v.entry_m]))[0] == pytest.approx(horn.BORE_R_M, abs=0.5e-3)
    assert [round(v.loop.length_m, 4) for v in h.valves[3:]] == list(horn.F_LOOPS_M)
    # the thumb's loop is a fourth of tube: the open horn's length x (2^(5/12) - 1), near 1 m
    assert 0.85 < horn.F_LOOPS_M[0] < 1.15
    # each valve's extra F loop is about a third of its B flat loop (the tube 4 / 3 as long)
    for extra, loop in zip(horn.F_LOOPS_M[1:], horn.LOOP_GUESS_M, strict=True):
        assert 0.2 < extra / loop < 0.5
    # the bell's body, and so its solution, is the B flat side's
    assert hb.horn_body(geo.profile()) == hb.horn_body(horn.Geometry().profile())


def test_an_f_side_fingering_is_the_thumb_with_each_valves_extra_loop():
    assert horn.f_side() == (4,)
    assert horn.f_side((1, 2)) == (1, 2, 4, 5, 6)
    assert horn.f_side((2, 3)) == (2, 3, 4, 6, 7)
    assert len(horn.F_COMBOS) == 7 and horn.F_COMBOS[0] == (4,)
    assert [horn.keys_of(c) for c in horn.F_COMBOS] == [
        "F0", "F2", "F1", "F12", "F23", "F13", "F123",
    ]  # fmt: skip
    assert horn.keys_of(()) == "0" and horn.keys_of((1, 3)) == "13"
    assert list(horn.valve_vector((1, 3))) == [1.0, 0.0, 1.0]
    assert list(horn.valve_vector(horn.f_side((2,)), 7)) == [0, 1, 0, 1, 0, 1, 0]
