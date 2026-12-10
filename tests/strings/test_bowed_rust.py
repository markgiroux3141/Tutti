"""The bowed-string engine in Rust (crates/tutti-strings, ``engine_rust``) against the Python
reference (``engine.simulate``), branch by branch: the cello as played (the ribbon, thermal
friction, the rosin, stopping fingers with their pulp, torsion), the point bow with the stick's
modes, the point's thermal laws, the hair waves with spiccato's landing and tilt, the rigid and the
static ribbon, pizzicato with the second polarization. Short phrases (the loop is chaotic at the
slips: rounding grows over seconds), agreement to rounding: numpy's dot products go through BLAS,
whose order the port can't follow."""

from __future__ import annotations

import dataclasses

import numpy as np
import pytest

from tutti.strings.violin import cello as ce
from tutti.strings.violin import engine as en
from tutti.strings.violin import thermal as th
from tutti.strings.violin import violin as vn
from tutti.woodwind.air import Event

# of each output's peak: the engines part at the last bit and the slips grow it (~100x per 25 ms
# on the point bow's attack, rounding's growth, not a jump); a port's bug shows at 1e-3 and up
RTOL = 1e-6


def _agree(run) -> None:
    py, rs = run("python"), run("rust")
    assert set(py) == set(rs)
    for k, a in py.items():
        a, b = np.asarray(a), np.asarray(rs[k])
        assert a.shape == b.shape, k
        if k == "pluck_release":
            np.testing.assert_array_equal(a, b)
            continue
        peak = float(np.max(np.abs(a))) if a.size else 0.0
        assert np.max(np.abs(a - b), initial=0.0) <= RTOL * max(peak, 1e-300), k


def _two_notes(m0: int, m1: int, dur: float) -> list[Event]:
    return [Event(0.02, m0, True, 0.5), Event(dur / 2, m0, False), Event(dur / 2, m1, True, 0.7),
            Event(dur - 0.02, m1, False)]  # fmt: skip


def _violin(ctl, bow_model=None, torsion=False, **kw):
    def run(engine):
        return en.simulate(
            vn.grids(), vn.body(), vn.FRICTION, vn.fingers(), vn.BOW_WIDTH_M, ctl,
            torsion=vn.torsion_grids() if torsion else None, bow_model=bow_model, engine=engine,
            **kw,
        )  # fmt: skip

    return run


def test_the_cello_as_played_with_torsion() -> None:
    ctl = ce.perform(_two_notes(50, 66, 0.3), 0.3, seed=1)
    _agree(lambda engine: ce.simulate(ctl, torsion=True, engine=engine))


def test_the_point_bow_with_the_sticks_modes_and_probes() -> None:
    ctl = vn.perform(_two_notes(67, 76, 0.25), 0.25, seed=2)
    stick = en.Stick(vn.STICK_MODES_HZ, vn.STICK_Q, 0.05)
    _agree(_violin(ctl, None, torsion=True, stick=stick, probes=(3, 40, 400)))


@pytest.mark.parametrize("law", ["w03", "steady"])
def test_the_points_thermal_laws(law: str) -> None:
    ctl = vn.perform(_two_notes(62, 69, 0.2), 0.2, seed=3)
    bm = dataclasses.replace(vn.bow_model("thermal"), thermal_law=law)
    assert th.law_params(law, 1.0, 0.3, 0.1)["kind"] in ("softplus", "steady")
    _agree(_violin(ctl, bm))


def test_the_hair_waves_with_spiccatos_landing_and_tilt() -> None:
    ioi = 0.07
    starts = [0.03 + k * ioi for k in range(4)]
    ev = []
    for a in starts:
        ev += [Event(a, 69, True, 0.6), Event(a + ioi * 0.9, 69, False)]
    ctl = vn.perform(ev, 0.32, seed=4, articulations=[(a, a + ioi, "spiccato") for a in starts])
    # the tilt and the landing's scaling are off in the violin's defaults: on here, by hand
    n = ctl.bow_v_m_s.size
    ctl.bow_contact = np.clip(np.arange(n) % int(ioi * en.FS_SIM) / (0.01 * en.FS_SIM), 0.0, 1.0)
    ctl.state_scale = [(int((a + 0.005) * en.FS_SIM), 2, 0.5) for a in starts[1:]]
    bm = dataclasses.replace(
        vn.bow_model("full", vn.bowing_speed(ctl)), hair_waves=vn.hair_waves(), flight_cool=0.5
    )
    _agree(_violin(ctl, bm))


@pytest.mark.parametrize("kind", ["ribbon", "full_static"])
def test_the_rigid_and_static_ribbons(kind: str) -> None:
    ctl = vn.perform(_two_notes(55, 64, 0.2), 0.2, seed=5)
    _agree(_violin(ctl, vn.bow_model(kind)))


def test_pizzicato_with_the_second_polarization() -> None:
    ev = [Event(0.02, 69, True, 0.6), Event(0.25, 69, False)]
    ctl = vn.perform(ev, 0.3, seed=6, pizz=[(0.0, 1.0)])
    assert ctl.pluck_string is not None
    _agree(_violin(ctl, None, pluck=vn.PLUCK, vertical=0.3))


def test_the_cellos_pizzicato() -> None:
    ev = [Event(0.02, 48, True, 0.6), Event(0.25, 48, False)]
    ctl = ce.perform(ev, 0.3, seed=7, pizz=[(0.0, 1.0)])
    _agree(lambda engine: ce.simulate(ctl, engine=engine))


def test_the_fingertips_snap(monkeypatch: pytest.MonkeyPatch) -> None:
    """``Pluck.snap`` < 1: the string leaves the pad part-way through the slip."""
    monkeypatch.setattr(ce, "PLUCK", dataclasses.replace(ce.PLUCK, snap=0.5))
    ev = [Event(0.02, 48, True, 0.6), Event(0.25, 48, False)]
    ctl = ce.perform(ev, 0.3, seed=7, pizz=[(0.0, 1.0)])
    _agree(lambda engine: ce.simulate(ctl, engine=engine))


@pytest.mark.parametrize("kind", ["point", "full"])
def test_the_bows_inertia(kind: str) -> None:
    """``engine.Hand``: the friction pushes back on the bow (a light bow in a soft hand, so the
    string moves it), under the point bow and the ribbon; a bow too heavy to move keeps the
    plan's speed."""
    ctl = vn.perform(_two_notes(55, 64, 0.2), 0.2, seed=8)
    bm = None if kind == "point" else vn.bow_model("full", vn.bowing_speed(ctl))
    hand = en.Hand(0.06, 300.0, 5.0)
    run = _violin(ctl, bm, hand=hand)
    _agree(run)
    out = run("rust")
    v = en.hand_speed(ctl.bow_v_m_s, out["bow_n"], hand)
    on = ctl.bow_force_n.sum(axis=1) > 0.05
    assert np.max(np.abs(v[on] - ctl.bow_v_m_s[on])) > 0.01  # the string moves the bow
    assert abs(np.mean(v[on] - ctl.bow_v_m_s[on])) < 0.05  # and the hand holds it to the plan
    heavy = en.Hand(1e9, 0.0, 0.0)
    v = en.hand_speed(ctl.bow_v_m_s, _violin(ctl, bm, hand=heavy)("rust")["bow_n"], heavy)
    assert np.max(np.abs(v - ctl.bow_v_m_s)) < 1e-8


@pytest.mark.parametrize("kind", ["point", "full", "hop"])
def test_the_bows_bounce(kind: str) -> None:
    """``engine.Bounce``: the hair's force on the vertical polarization as the normal force, under
    the point bow and the ribbon (Guettler's violin bow at 0.35 m of hair, hand-held); "hop": hair
    stiff enough that the string's vertical motion throws the bow off (the contact's one-sided
    branch). The hair's own loss is on under the ribbon only: under the point bow's friction
    curve it speeds the growth of rounding past the tolerance within the phrase."""
    ctl = vn.perform(_two_notes(55, 64, 0.2), 0.2, seed=8)
    bm = None if kind == "point" else vn.bow_model("full", vn.bowing_speed(ctl))
    hop = kind == "hop"
    bounce = en.Bounce(0.0433, 1e5 if hop else 371.0, 17.0, 0.0 if bm is None else 0.05)
    run = _violin(ctl, bm, vertical=1.0 if hop else 0.3, bounce=bounce)
    _agree(run)
    nrm, force = run("rust")["normal_n"], ctl.bow_force_n
    assert np.any(nrm[force > 0] != force[force > 0])
    assert np.any(nrm[force > 0.05] == 0.0) == hop
