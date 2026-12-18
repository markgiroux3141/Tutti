"""The brass engine with a configurable lip (docs/brass/TRUMPET_PLAN.md, TP1): ``lips.simulate``'s
Python loop is ``brass.simulate`` bit for bit at ``Lip()``, and the Rust engines' ``brass_run`` agrees
with it, with every option on."""

from __future__ import annotations

import numpy as np
import pytest

from tutti.brass import brass, lips
from tutti.brass import trumpet as tr

GEO = tr.Geometry(loops_m=(0.2175, 0.1177, 0.3256), lip_mu=7.33, slide_m=-0.0128)


def _controls(seconds: float = 0.12):
    # A tongued note, then valve 1 pressed mid-note (half-valved ports included).
    ev = [brass.Event(0.005, 58, True, 0.6), brass.Event(0.06, 56, True, 0.6)]
    return tr.perform(GEO, ev, seconds, seed=3)


def _horn():
    horn = GEO.horn()
    return horn, brass.build(horn)


def test_python_loop_is_brass_simulate():
    horn, net = _horn()
    ctl = _controls()
    a = brass.simulate(horn, ctl, net, lip_mu=GEO.lip_mu)
    b = lips.simulate(horn, ctl, lips.Lip(mu=GEO.lip_mu), net, engine="python")
    for k in ("radiated", "mouthpiece", "lips"):
        assert np.array_equal(a[k], b[k]), k


OPTIONS = [
    lips.Lip(mu=7.33),
    lips.Lip(
        mu=7.33,
        h_offset_m=-2e-4,
        area_exp=1.5,
        contact_k=4.0,
        contact_q=2.0,
        swept_m=3e-3,
        stiff_m=5e-4,
    ),
    lips.Lip(mu=5.0, area_exp=1.0, smooth_m=0.0, q=5.0),
]


@pytest.mark.parametrize("lip", OPTIONS)
def test_rust_agrees_with_python(lip):
    pytest.importorskip("tutti_engines")
    horn, net = _horn()
    ctl = _controls()
    a = lips.simulate(horn, ctl, lip, net, engine="python")
    b = lips.simulate(horn, ctl, lip, net, engine="rust")
    for k in ("radiated", "mouthpiece", "lips", "h", "flow"):
        scale = max(float(np.max(np.abs(a[k]))), 1e-30)
        err = float(np.max(np.abs(a[k] - b[k]))) / scale
        assert err < 1e-9, (k, err)
    assert np.max(np.abs(a["mouthpiece"])) > 100.0  # it played


# The two-dimensional lip (docs/fable/TRUMPET_LIP_FABLE.md): Adachi & Sato's values, then
# every new option away from its default.
TWO_D = [
    lips.Lip(
        mu_hz=678.0,
        q=3.0,
        width_m=7e-3,
        k_m_hz=0.0,
        h_offset_m=2e-4,
        smooth_m=0.0,
        area_exp=1.0,
        swing_len_m=4e-3,
        thick_m=2e-3,
        x_rest_m=1e-3,
        q_closed=0.5,
        contact_k=6.0,
        contact_q=1e9,
    ),
    lips.Lip(
        mu_hz=900.0,
        q=3.0,
        width_m=10e-3,
        k_m_hz=0.0,
        h_offset_m=-1e-4,
        smooth_m=1e-4,
        area_exp=1.5,
        swing_len_m=4e-3,
        thick_m=2e-3,
        x_rest_m=1e-3,
        swing_ratio=0.8,
        q_swing=2.0,
        contact_k=100.0,
        contact_q=3.0,
        chan_closed=0.0,
        swing_sweep_m=4e-3,
        stiff_m=2e-3,
    ),
]


@pytest.mark.parametrize("lip", TWO_D)
def test_two_dimensional_lip_agrees(lip):
    pytest.importorskip("tutti_engines")
    horn, net = _horn()
    ctl = _controls()
    a = lips.simulate(horn, ctl, lip, net, engine="python")
    b = lips.simulate(horn, ctl, lip, net, engine="rust")
    for k in ("radiated", "mouthpiece", "lips", "h", "flow", "swing"):
        scale = max(float(np.max(np.abs(a[k]))), 1e-30)
        err = float(np.max(np.abs(a[k] - b[k]))) / scale
        assert err < 1e-9, (k, err)
    assert np.max(np.abs(a["mouthpiece"])) > 100.0
    assert np.ptp(a["swing"]) > 1e-4  # the swing moved


def test_stability_analysis_finds_the_time_domain_threshold():
    """The loop gain's threshold (lip_analysis) against the engine's, on written C4."""
    pytest.importorskip("tutti_engines")
    from tutti.brass import lip_analysis as la
    from tutti.brass import trumpet_lab as lab

    lip = TWO_D[0]
    m = lab.written("C4")
    f0 = brass.hz(m)
    horn, net = lab.net_for()
    valves, _ = lab.note(lab.GEO, m)
    freqs = np.arange(0.6 * f0, 1.5 * f0, 0.5)
    z, _ = la.horn_response(horn, valves, freqs, net)
    pth, f = la.threshold(lip, f0, z, freqs)
    assert 4.0 < pth / f0 < 8.0  # Fletcher & Tarnopolsky's K, Pa/Hz
    assert abs(1200 * np.log2(f / f0)) < 150
    # the analysis' horn is brass.py's bell: the engine's on the same horn
    below = lab.blow(lip, m, 1.0, 0.7 * pth, seconds=0.5, rad=None)
    above = lab.blow(lip, m, 1.0, 1.4 * pth, seconds=0.5, rad=None)
    assert below.cup_rms_pa < 0.02 * 0.7 * pth
    assert above.cup_rms_pa > 0.2 * 1.4 * pth


def test_the_trumpets_lip_is_fables_prototype():
    import importlib.util
    from pathlib import Path

    from tutti.brass import trumpet_lab

    path = Path(__file__).resolve().parents[2] / "scripts" / "brass" / "trumpet_lip2d_study.py"
    spec = importlib.util.spec_from_file_location("lip2d", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    from dataclasses import replace

    # Fable's prototype with the smooth closure (2026-12-03), kept as the record
    assert trumpet_lab.LIP_2D == replace(mod.OPTIONS["fable_w10"], area_exp=1.5, smooth_m=1e-4)
    # the trumpet's lip since 2026-12-03: Fable's door lip (docs/fable/TRUMPET_SOFT_LIP_FABLE.md
    # section 3.2), as the prototype was defined on the two-dimensional lip
    door = replace(trumpet_lab.LIP_2D, area_exp=2.0, smooth_m=1.5e-3, x_rest_m=0.0, lever=0.5,
                   q=4.0, q_swing=1.7, swing_ratio=0.75 / 1.1, swing_open=0.8, h_offset_m=0.0,
                   contact_k=10.0, contact_q=1.0)  # fmt: skip
    assert trumpet_lab.LIP_DOOR == door
    # since 2026-12-04 the trumpet's: the wider, freer door (Fable's section 5.6)
    assert trumpet_lab.LIP_WIDE == replace(door, smooth_m=0.75e-3, swing_open=1.0)
    assert trumpet_lab.LIP == replace(trumpet_lab.LIP_WIDE, contact_timed=1.0)


def test_nonlinear_propagation_rust_agrees_and_stays_finite():
    """TP3: the bore's steepening (lips.simulate's ``nl``, steepen.py) in both engines, on the
    trumpet's lip with a valve change, loud enough for the Burgers step to take substeps."""
    pytest.importorskip("tutti_engines")
    from tutti.brass import trumpet_lab

    horn, net = _horn()
    ev = [brass.Event(0.005, 58, True, 1.0), brass.Event(0.06, 56, True, 1.0)]
    ctl = tr.perform(GEO, ev, 0.12, seed=3)
    a = lips.simulate(horn, ctl, trumpet_lab.LIP_2D, net, engine="python", nl=1.0)
    b = lips.simulate(horn, ctl, trumpet_lab.LIP_2D, net, engine="rust", nl=1.0)
    lin = lips.simulate(horn, ctl, trumpet_lab.LIP_2D, net, engine="rust")
    for k in ("radiated", "mouthpiece", "h", "flow"):
        assert np.all(np.isfinite(a[k])), k
        scale = max(float(np.max(np.abs(a[k]))), 1e-30)
        err = float(np.max(np.abs(a[k] - b[k]))) / scale
        assert err < 1e-9, (k, err)
    assert np.max(np.abs(a["radiated"] - lin["radiated"])) > 0  # it did something


@pytest.mark.parametrize(
    "extra",
    [{"chan_inert_m": 2e-3}, {"chan_viscous": 1.0}, {"chan_inert_m": 2e-3, "chan_viscous": 1.0}],
)
def test_the_lip_channels_air_agrees_and_acts(extra):
    """The lip channel's unsteady flow (inertia, viscosity): Rust within 1e-9 of Python, and it
    changes the sound (off, both engines are the quasi-static jet, tested above)."""
    pytest.importorskip("tutti_engines")
    from dataclasses import replace

    from tutti.brass import trumpet_lab

    horn, net = _horn()
    ctl = _controls()
    lip = replace(trumpet_lab.LIP_2D, **extra)
    a = lips.simulate(horn, ctl, lip, net, engine="python")
    b = lips.simulate(horn, ctl, lip, net, engine="rust")
    for k in ("radiated", "mouthpiece", "lips", "h", "flow", "swing"):
        scale = max(float(np.max(np.abs(a[k]))), 1e-30)
        err = float(np.max(np.abs(a[k] - b[k]))) / scale
        assert err < 1e-9, (k, err)
    off = lips.simulate(horn, ctl, trumpet_lab.LIP_2D, net, engine="rust")
    assert np.max(np.abs(a["mouthpiece"])) > 100.0
    assert np.max(np.abs(off["flow"] - b["flow"])) > 1e-3 * np.max(np.abs(off["flow"]))


# The swing opening the aperture and the lever's share (docs/fable/TRUMPET_SOFT_LIP_FABLE.md):
# the door lip, and each new option on the trumpet's lip alone.
def _door_cases():
    from dataclasses import replace

    from tutti.brass import lip_soft, trumpet_lab

    return [
        lip_soft.DOOR,
        replace(lip_soft.DOOR, h_offset_m=-2e-4, lever=1.0, swing_open=1.3, contact_k=100.0),
        replace(trumpet_lab.LIP_2D, swing_open=0.5),
        replace(trumpet_lab.LIP_2D, lever=0.3),
    ]


@pytest.mark.parametrize("case", range(4))
def test_the_swing_opening_the_aperture_agrees_and_acts(case):
    """Rust within 1e-9 of Python with ``swing_open`` and ``lever`` (off: the trumpet's lip bit
    for bit, tested above), the lips colliding, and each changes the sound."""
    pytest.importorskip("tutti_engines")
    from tutti.brass import trumpet_lab

    lip = _door_cases()[case]
    horn, net = _horn()
    ctl = _controls()
    if lip.swing_ratio < 1.0:  # the door's tension: the opening's resonance over the note
        ctl.lip_hz = ctl.lip_hz * 1.25
    a = lips.simulate(horn, ctl, lip, net, engine="python")
    b = lips.simulate(horn, ctl, lip, net, engine="rust")
    for k in ("radiated", "mouthpiece", "lips", "h", "flow", "swing"):
        scale = max(float(np.max(np.abs(a[k]))), 1e-30)
        err = float(np.max(np.abs(a[k] - b[k]))) / scale
        assert err < 1e-9, (k, err)
    assert np.max(np.abs(a["mouthpiece"])) > 100.0  # it played
    assert np.min(a["h"]) < 0.0  # the lips met
    off = lips.simulate(horn, ctl, trumpet_lab.LIP_2D, net, engine="rust")
    assert np.max(np.abs(off["flow"] - b["flow"])) > 1e-3 * np.max(np.abs(off["flow"]))


# The contact's switches timed inside the step (``Lip.contact_timed``; docs/brass/TRUMPET_PLAN.md
# "The noise between the harmonics"): the trumpet's lip, the door, and a lip with every
# switch the contact has (the closed Q, the closed channel's share).
def _timed_cases():
    from dataclasses import replace

    from tutti.brass import lip_soft, trumpet_lab

    return [
        replace(trumpet_lab.LIP, contact_timed=1.0),
        replace(lip_soft.DOOR, contact_timed=1.0, q_closed=1.5, chan_closed=0.4),
        replace(trumpet_lab.LIP_2D, contact_timed=1.0, q_closed=2.0, chan_closed=0.25),
    ]


@pytest.mark.parametrize("case", range(3))
def test_the_timed_contact_agrees_and_acts(case):
    """Rust within 1e-9 of Python with ``contact_timed`` (off: every lip above bit for bit),
    the lips colliding, and it changes the sound."""
    pytest.importorskip("tutti_engines")
    from dataclasses import replace

    lip = _timed_cases()[case]
    horn, net = _horn()
    ctl = _controls()
    if lip.swing_ratio < 1.0:  # the door's tension: the opening's resonance over the note
        ctl.lip_hz = ctl.lip_hz * 1.25
    a = lips.simulate(horn, ctl, lip, net, engine="python")
    b = lips.simulate(horn, ctl, lip, net, engine="rust")
    for k in ("radiated", "mouthpiece", "lips", "h", "flow", "swing"):
        scale = max(float(np.max(np.abs(a[k]))), 1e-30)
        err = float(np.max(np.abs(a[k] - b[k]))) / scale
        assert err < 1e-9, (k, err)
    assert np.max(np.abs(a["mouthpiece"])) > 100.0  # it played
    assert np.min(a["h"]) < 0.0  # the lips met
    off = lips.simulate(horn, ctl, replace(lip, contact_timed=0.0), net, engine="rust")
    assert np.max(np.abs(off["flow"] - b["flow"])) > 1e-6 * np.max(np.abs(off["flow"]))


def test_the_timed_contact_takes_the_noise_from_between_the_harmonics():
    """Concert F5 at ff on the linear bore, nothing random: switched on whole samples, the
    contact leaves a noise floor between the cup's harmonics (about -32 dB re the harmonics);
    timed inside the step it is 10 dB lower or more (about -50), at the same pitch and level."""
    pytest.importorskip("tutti_engines")
    from dataclasses import replace

    from tutti.brass import lip_soft, trumpet_lab
    from tutti.brass.brass import FS_SIM, hz

    def between(cup, f0):
        x = cup - cup.mean()
        p = np.abs(np.fft.rfft(x * np.hanning(x.size))) ** 2
        f = np.fft.rfftfreq(x.size, 1 / FS_SIM)
        r = f / f0
        on = (np.abs(r - np.round(r)) < 0.08) & (r > 0.5)
        sel = (f > 20.0) & (f < 16000.0)
        return 10 * np.log10(p[sel & ~on].sum() / p[sel & on].sum())

    m, over, ratio = 77, 2.89, 1.131  # the player's ff cell (config/brass/trumpet.json)
    rows = []
    for timed in (0.0, 1.0):
        lip = replace(trumpet_lab.LIP, contact_timed=timed)
        r = lip_soft.held(lip, m, ratio, over, seconds=1.2, keep=True, bands=False)
        cup = r["out"]["mouthpiece"][int(0.5 * FS_SIM) :]
        f0 = lip_soft.line_hz(cup, FS_SIM, 0.8 * hz(m), 1.25 * hz(m))
        rows.append((between(cup, f0), r["cents"], r["cup_db"]))
    (n0, c0, l0), (n1, c1, l1) = rows
    assert n1 < n0 - 10.0, rows
    assert abs(c1 - c0) < 5.0 and abs(l1 - l0) < 0.3, rows


def test_the_door_lip_holds_its_pitch_where_the_trumpets_beats():
    """The soft-lip study's two findings on concert G4 (linear bore): the trumpet's lip, firmed
    to play softly in tune, beats between two regimes (its cycles spread by decibels); the door
    lip at one tension is steady at a soft and an mf breath, the two within 10 c."""
    pytest.importorskip("tutti_engines")
    from tutti.brass import lip_soft, trumpet_lab

    beat = lip_soft.held(trumpet_lab.LIP_2D, 67, 1.05, 1.7, seconds=1.5, geo=trumpet_lab.GEO_2D)
    assert beat["speaks"] and beat["cyc_sd_db"] > 1.0
    soft = lip_soft.held(lip_soft.DOOR, 67, 1.075, 1.4, seconds=1.5)
    mf = lip_soft.held(lip_soft.DOOR, 67, 1.075, 2.5, seconds=1.5)
    for r in (soft, mf):
        assert lip_soft.steady(r, tune_c=20.0), r
    assert abs(soft["cents"] - mf["cents"]) < 10.0
    assert soft["rad_db"] < mf["rad_db"] - 6.0  # and it is a dynamic


def test_the_loop_gain_names_the_two_regimes():
    """``lip_soft.modes`` on concert G4: the trumpet's lip at a firm tension and an mf breath has
    two growing modes (the horn's and one between its peaks); the door lip one, within 35 c of
    the note, at a soft and an mf breath alike (at its table's tension)."""
    from tutti.brass import lip_soft, trumpet_lab

    f0 = brass.hz(67)
    z = lip_soft.impedance(67, geo=trumpet_lab.GEO_2D)
    now, _ = lip_soft.modes(trumpet_lab.LIP_2D, 1.0875 * f0, 2.5 * 7 * f0, z)
    grow = [m for m in now if m.gain > 1.0]
    assert len(grow) == 2
    assert max(abs(lip_soft.cents(m.f_hz, 67)) for m in grow) > 150
    z = lip_soft.impedance(67)  # the door's horn (its slide)
    for over in (1.2, 2.5):
        door, _ = lip_soft.modes(lip_soft.DOOR, 1.075 * f0, over * 7 * f0, z)
        grow = [m for m in door if m.gain > 1.0]
        assert len(grow) == 1 and abs(lip_soft.cents(grow[0].f_hz, 67)) < 35
