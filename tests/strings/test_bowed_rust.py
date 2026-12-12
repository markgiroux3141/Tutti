"""The bowed-string engine in Rust (crates/tutti-strings, ``engine_rust``) against the Python
reference (``engine.simulate``), branch by branch: the cello as played (the ribbon, thermal
friction, the rosin, stopping fingers with their pulp, torsion), the point bow with the stick's
modes, the point's thermal laws, the hair waves with spiccato's landing and tilt, the rigid and the
static ribbon, pizzicato with the second polarization, the body's own vertical drive, snap
pizzicato over the fingerboard and col legno battuto (the struck bow with its hold, slide and
ridges, the lumped stick) on each instrument as it plays them. Short phrases (the loop is chaotic at
the slips: rounding grows over seconds), agreement to rounding: numpy's dot products go through
BLAS, whose order the port can't follow."""

from __future__ import annotations

import dataclasses

import numpy as np
import pytest

from tutti.strings.bass import bass as bs
from tutti.strings.viola import viola as va
from tutti.strings.violin import cello as ce
from tutti.strings.violin import engine as en
from tutti.strings.violin import pad as pd
from tutti.strings.violin import thermal as th
from tutti.strings.violin import violin as vn
from tutti.woodwind.air import Event

# of each output's peak: the engines part at the last bit and the slips grow it (~100x per 25 ms
# on the point bow's attack, rounding's growth, not a jump); a port's bug shows at 1e-3 and up
RTOL = 1e-6


def _agree(run, until=None) -> None:
    """``until``: the samples compared, from the reference's outputs (None: all)."""
    py, rs = run("python"), run("rust")
    assert set(py) == set(rs)
    n = None if until is None else until(py)
    for k, a in py.items():
        a, b = np.asarray(a), np.asarray(rs[k])
        assert a.shape == b.shape, k
        if k == "pluck_release":
            if n is not None:
                a, b = a[a[:, 0] < n], b[b[:, 0] < n]
            np.testing.assert_array_equal(a, b)
            continue
        a, b = a[:n], b[:n]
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


def _forced(monkeypatch: pytest.MonkeyPatch, simulate, ctl):
    """An instrument's own ``simulate`` (its body, board, strike, hand as it plays them) with the
    engine forced, whatever the instrument asks for (its ``ENGINE`` "rust-direct": through
    ``engine.simulate``, not the spec's route)."""
    import inspect

    orig = en.simulate
    mod = inspect.getmodule(simulate)

    def run(engine):
        monkeypatch.setattr(en, "simulate", lambda *a, **kw: orig(*a, **{**kw, "engine": engine}))
        if hasattr(mod, "ENGINE"):
            monkeypatch.setattr(mod, "ENGINE", "rust-direct")
        try:
            return simulate(ctl)
        finally:
            monkeypatch.setattr(en, "simulate", orig)

    return run


@pytest.mark.parametrize("c", [1.0, 0.3])
def test_the_bodys_own_vertical_drive(c: float) -> None:
    """``Body.bv`` / ``cv``: a pluck on the cello's body with its own answer to a vertical force,
    the bridge's two motions solved together (the coupling c unused: the pulls are T / h)."""
    ev = [Event(0.02, 48, True, 0.6), Event(0.25, 48, False)]
    ctl = ce.perform(ev, 0.3, seed=7, pizz=[(0.0, 1.0)])
    body = ce.body(vertical=True)
    assert body.bv is not None
    _agree(lambda engine: en.simulate(
        ce.grids(), body, ce.FRICTION, (ce.FINGER,) * 4, 0.0, ctl, pluck=ce.PLUCK, vertical=c,
        engine=engine,
    ))  # fmt: skip


# stopped notes (the board's rest line from the stop)
_SNAP = {"violin": (vn, 64), "viola": (va, 57), "bass": (bs, 36)}
# the slaps are chaotic: one ulp in the reference's state grows ~100x per 5 ms of slapping, as the
# engines' difference does (the violin's: 1e-9 of the peak 6 ms in, 1e-4 at 25 ms, the same in
# both), so the engines are compared to this far past the first slap
SLAP_S = 0.008


@pytest.mark.parametrize("inst", list(_SNAP))
def test_snap_pizzicato_over_the_fingerboard(inst: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """``Controls.pluck_angle`` and ``engine.Board``: the snap pulls the string up off the board
    and it slaps back (the violin and viola on their bodies' vertical answer, the bass by c)."""
    m, note = _SNAP[inst]
    ev = [Event(0.05, note, True, 0.7), Event(0.3, note, False)]
    ctl = m.perform(ev, 0.12, seed=9, snap=[(0.0, 1.0)])
    assert ctl.pluck_angle is not None and np.any(ctl.pluck_angle != 0.0)
    assert np.any(ctl.finger_press[ctl.pluck_string.max(axis=1) >= 0] > 0.5)  # stopped

    def first_slaps(py) -> int:
        hit = np.flatnonzero(py["board_n"] > 0.0)
        assert hit.size and hit[0] + SLAP_S * en.FS_SIM < py["board_n"].size  # it slapped
        return int(hit[0] + SLAP_S * en.FS_SIM)

    _agree(_forced(monkeypatch, m.simulate, ctl), until=first_slaps)


_BATTUTO = {
    "violin": (vn, 69, {}),
    "viola": (va, 60, {}),
    "cello": (ce, 50, {}),
    "cello_stick": (ce, 50, {"BATTUTO_BOW": False}),  # the lumped stick (``engine.Strike``)
    "bass": (bs, 40, {}),
    "bass_board": (bs, 40, {"BATTUTO_BOARD": True}),
}


@pytest.mark.parametrize("inst", list(_BATTUTO))
def test_col_legno_battuto(inst: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """``Controls.strikes``: each instrument's struck bow (the violin's and viola's over the
    fingerboard), the cello's lumped stick, the bass's over its board."""
    m, note, patch = _BATTUTO[inst]
    for name, value in patch.items():
        monkeypatch.setattr(bs if name == "BATTUTO_BOARD" else ce, name, value)
    ev = [Event(0.03, note, True, 0.5), Event(0.3, note, False)]
    ctl = m.perform(ev, 0.15, seed=10, battuto=[(0.0, 1.0)])
    assert ctl.strikes
    run = _forced(monkeypatch, m.simulate, ctl)
    _agree(run)
    out = run("rust")
    assert out["strike_n"].max() > 0.05
    assert ("strike_bow_m" in out) == (inst != "cello_stick")


def test_the_struck_bows_hold_slide_and_ridges(monkeypatch: pytest.MonkeyPatch) -> None:
    """``StruckBow``'s options: the stick sliding across the string with the wood's friction,
    riding the winding's turns (``cello.BATTUTO_SLIDE``), and the hand holding it down."""
    monkeypatch.setattr(ce, "BATTUTO_SLIDE", True)
    sb = ce.struck_bow()
    assert sb.friction is not None and sb.ridge_depth > 0.0 and sb.skew_rad > 0.0
    held = dataclasses.replace(sb, hold_n=0.5, hold_s=0.04)
    monkeypatch.setattr(ce, "struck_bow", lambda: held)
    ev = [Event(0.03, 50, True, 0.5), Event(0.3, 50, False)]
    ctl = ce.perform(ev, 0.15, seed=11, battuto=[(0.0, 1.0)])
    _agree(lambda engine: ce.simulate(ctl, engine=engine))


# the violin and viola as played (SR5 put both on Rust): (perform's articulation, simulate's
# options)
_PLAYED = {
    "arco": ({}, {}),
    "muted": ({}, {"mute_kg": None}),
    "pizz": ({"pizz": [(0.0, 1.0)]}, {}),
    "tratto": ({}, {"tratto": True}),
}


@pytest.mark.parametrize("take", list(_PLAYED))
@pytest.mark.parametrize("inst", ["violin", "viola"])
def test_the_violin_and_viola_as_played(inst: str, take: str) -> None:
    """``<instrument>.simulate`` on each engine (its own bow, body, mute, output stage). Tratto
    is chaotic (the wood's friction): the violin's parts within 5 ms of its first sound, as
    tests/strings/test_strings_rust_spec.py's; the viola's holds ~1e-12 through its first note,
    then the second note's slips grow it ~10x per 20 ms (1e-6 of the peak at the end; the
    Python reference against its own one-ulp twin, the bow's speed one ulp up: 5e-7, the same
    growth window by window), so compared 0.12 s past its first sound (2e-11 there)."""
    until_s = {("violin", "tratto"): 0.005, ("viola", "tratto"): 0.12}.get((inst, take))
    m, (m0, m1) = {"violin": (vn, (67, 76)), "viola": (va, (60, 67))}[inst]
    art, kw = _PLAYED[take]
    kw = {k: m.MUTE_KG if v is None else v for k, v in kw.items()}
    if art:
        ev = [Event(0.03, m0, True, 0.6), Event(0.3, m0, False)]
    else:
        ev = _two_notes(m0, m1, 0.25)
    ctl = m.perform(ev, 0.25, seed=12, **art)

    def run(engine: str) -> dict:
        return m.simulate(ctl, engine=engine, **kw)

    def until(py: dict) -> int:
        return int(np.flatnonzero(np.abs(py["radiated"]) > 0.0)[0] + until_s * en.FS_SIM)

    _agree(run, None if until_s is None else until)


# ---- the stopping finger as a body, and the strings' stretch (docs/strings/FINGER_PLAN.md)


def _pad_world(ctl, **kw):
    """``engine.simulate`` in the pad's world (``pad.world``: the grids with room, the stretch, the
    vertical polarization)."""

    def run(engine):
        w = pd.world(vn)
        return en.simulate(
            w.pop("grids"), w.pop("body"), vn.FRICTION, vn.fingers(), vn.BOW_WIDTH_M, ctl,
            engine=engine, **w, **kw,
        )  # fmt: skip

    return run


def test_the_strings_stretch() -> None:
    """``simulate(stretch=)`` alone: a hard pizzicato on the E, today's finger."""
    ev = [Event(0.02, 77, True, 0.9), Event(0.25, 77, False)]
    ctl = vn.perform(ev, 0.3, seed=6, pizz=[(0.0, 1.0)])
    run = _pad_world(ctl, pluck=vn.PLUCK)
    assert run("python")["tension_n"][:, 3].max() > 0.05
    _agree(run)


@pytest.mark.parametrize("body", [False, True])
@pytest.mark.parametrize("close_s", [0.008, 0.06])
def test_the_finger_as_a_pad(body: bool, close_s: float, monkeypatch: pytest.MonkeyPatch) -> None:
    """``engine.Pad``: a slurred landing and lift under the bow (a quick finger, and a slow one
    whose string slides under the skin before the board), the vertical polarization private and
    on the body's own answer."""
    from tutti.strings.violin import player

    monkeypatch.setattr(pd, "VERTICAL_BODY", body)
    monkeypatch.setattr(player, "FINGER_CLOSE_S", close_s)
    ev = [Event(0.02, 62, True, 0.6), Event(0.11, 62, False), Event(0.1, 64, True, 0.6),
          Event(0.2, 64, False), Event(0.19, 62, True, 0.6), Event(0.28, 62, False)]  # fmt: skip
    ev.sort(key=lambda e: (e.t_s, e.on))
    ctl = pd.forces(vn, vn.perform(ev, 0.3, seed=5, strokes=[(0.02, 0.28)]))
    run = _pad_world(ctl, bow_model=vn.bow_model("full", vn.bowing_speed(ctl)), pad=pd.pad(vn))
    py = run("python")
    fn = py["finger_n"]
    assert fn[..., 1].max() > 1.0  # the string reached the board
    assert np.any((fn[..., 0] > 0.0) & (np.abs(fn[..., 2]) >= pd.PAD_MU * fn[..., 0] * 0.999))
    _agree(run)


def test_the_pad_under_a_pizzicato(monkeypatch: pytest.MonkeyPatch) -> None:
    """A stopped note plucked on the pad, through ``violin.simulate`` (``FINGER_MODEL``): the
    reference against the spec's route (the forces read in Rust) and the direct path."""
    assert vn.FINGER_MODEL == "pad"
    ev = [Event(0.05, 66, True, 0.6), Event(0.25, 66, False)]
    ctl = vn.perform(ev, 0.3, seed=7, pizz=[(0.0, 1.0)])
    assert "finger_n" in vn.simulate(ctl, engine="python")
    _agree(lambda engine: vn.simulate(ctl, engine=engine))
    _agree(lambda engine: vn.simulate(ctl, engine="rust-direct" if engine == "rust" else engine))


def test_the_pad_under_a_snap(monkeypatch: pytest.MonkeyPatch) -> None:
    """A stopped snap pizzicato on the pad: the board's barrier beside the pad's own board (the
    finger's footprint left to it), on the body's vertical answer; compared as the snaps are."""
    assert vn.FINGER_MODEL == "pad"
    ev = [Event(0.05, 69, True, 0.7), Event(0.3, 69, False)]
    ctl = vn.perform(ev, 0.12, seed=9, snap=[(0.0, 1.0)])

    def first_slaps(py) -> int:
        hit = np.flatnonzero(py["board_n"] > 0.0)
        assert hit.size and hit[0] + SLAP_S * en.FS_SIM < py["board_n"].size  # it slapped
        return int(hit[0] + SLAP_S * en.FS_SIM)

    # (``violin.simulate`` plays the clamp under a snap: the pad's own route here)
    run = lambda engine: pd.simulate(vn, ctl, None, None, 0.0, False, engine=engine)  # noqa: E731
    assert "finger_n" in run("rust") and "finger_n" not in vn.simulate(ctl)
    _agree(run, until=first_slaps)


def test_the_extensions_clamps_beside_the_pads() -> None:
    """The bass's C extension with the pad (``pad.clamps_past``): the gate a clamp at the nut
    while a fingertip stops the same string (F#1), then a key's note behind the nut (D1), the
    fingers' forces NaN on the gate's and the keys' columns."""
    assert bs.EXTENSION and bs.FINGER_MODEL == "pad"
    ev = [Event(0.02, 30, True, 0.6), Event(0.13, 30, False), Event(0.13, 26, True, 0.6),
          Event(0.24, 26, False)]  # fmt: skip
    ev.sort(key=lambda e: (e.t_s, e.on))
    ctl = bs.perform(ev, 0.25, seed=4)
    f = pd.forces(bs, ctl).finger_force_n
    clamps = np.isnan(f).any(axis=0)
    assert clamps[-5:].sum() >= 3 and not clamps[:-5].any()  # the gate, D1's key, the touch
    assert np.nanmax(f[:, :-5]) > pd.hold_force_n(bs)  # the fingertip on F#1
    py = bs.simulate(ctl, engine="python")
    assert py["finger_n"][..., 1].max() > 1.0  # the string reached the board under the finger
    _agree(lambda engine: py if engine == "python" else bs.simulate(ctl, engine=engine))
