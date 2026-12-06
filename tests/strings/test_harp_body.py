"""HP2 of docs/strings/HARP_PLAN.md: the harp's body against what is measured.

Targeted tests (CLAUDE.md): a body solves in ~0.2 s; nothing here renders for long. The checks
that do not hold yet are marked xfail with their numbers (reports/strings/harp/hp2/README.md).
"""

from __future__ import annotations

import math
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
import scipy.linalg

from tutti.core.common import REPO
from tutti.strings.harp import body as hb
from tutti.strings.harp import strings as hs

sys.path.insert(0, str(REPO / "scripts" / "strings"))
import harp_body_fit as fit  # noqa: E402

LOW = hb.Options(whole_body=False, stat_to_hz=0.0)


_SETUP = hb.Setup()


def _low(setup: hb.Setup = _SETUP) -> hb.BodyModes:
    return hb.modes(hb.Free.from_config(), setup, 0, LOW)


def test_ritz_converges():
    """The default basis (24 x 9) against a larger one (30 x 11): every mode below 2 kHz within
    1 % (the comparison by index: the spectra are the same length that far)."""
    free = hb.Free.from_config()
    a = hb.modes(free, hb.Setup(), 0, hb.Options(whole_body=False, stat_to_hz=0.0))
    b = hb.modes(free, hb.Setup(), 0, hb.Options(nx=30, ny=11, whole_body=False, stat_to_hz=0.0))
    fa, fb = a.f_hz[a.f_hz < 2000.0], b.f_hz[: np.sum(a.f_hz < 2000.0)]
    assert np.max(np.abs(fa / fb - 1)) < 0.01


def test_t1_a0_within_5_percent_and_damping_within_2x():
    """Le Carrou 2007 Fig. 4: T1 152.2 Hz / 2.3 %, A0 168.5 Hz / 1.4 %, A0 above T1."""
    b = _low()
    i, j = fit.pair(b)
    assert abs(b.f_hz[i] / 152.2 - 1) < 0.05
    assert abs(b.f_hz[j] / 168.5 - 1) < 0.05
    assert b.f_hz[j] > b.f_hz[i]
    for k, z in ((i, 0.023), (j, 0.014)):
        assert 0.5 < b.zeta[k] / z < 2.0


def test_t1_and_a0_phase_of_the_holes_as_measured():
    """Le Carrou 2007 Sec. III C / IV: the lower the hole, the faster its air (hole 1, the top, too
    weak to count: he drops it); holes 2-5 in phase with each other in both modes; with the board,
    in phase for T1 and out of phase for A0. His "in phase" is in the room (below 160 Hz, where a
    board pushed out draws air in, he finds all in phase), so in outward volumes T1 has the board
    and the holes opposite, A0 the same.

    Hole 2 is weaker here than measured: under 1 % of hole 5 (he counts it), so its phase is
    not checked; holes 3-5 are. Holes 1 and 2 are both under 0.3 % of hole 5, so their order is
    not checked either (the depth pass's slimmer wound cores swapped them in one mode: 0.28 %
    against 0.26 % of hole 5)."""
    b = _low()
    i, j = fit.pair(b)
    hv, bv = b.detail["hole_volume"], b.detail["board_volume"]
    for k in (i, j):
        assert np.all(np.diff(np.abs(hv[k, 1:])) > 0)
        assert abs(hv[k, 0]) < 0.1 * abs(hv[k, -1])  # "far smaller"
        assert np.all(np.sign(hv[k, 2:]) == np.sign(hv[k, -1]))
    assert np.sign(bv[i] * hv[i, -1]) < 0
    assert np.sign(bv[j] * hv[j, -1]) > 0


def test_the_strings_axial_springs_stiffen_the_board():
    """Woodhouse 2023 Eq. 11: each string's longitudinal stiffness EA sin^2(theta) / L loads the
    board at its attachment (496 kN/m in all; 627 before the depth pass fitted the wound strings'
    cores to the measured inharmonicity, x 0.836 in diameter). With the fitted edges, taking them
    away lowers T1 by 1-3 % (they carry that share of the board's stiffness)."""
    on = _low()
    off = _low(hb.Setup(strings_axial=False))
    i_on, i_off = fit.pair(on)[0], fit.pair(off)[0]
    drop = 1 - off.f_hz[i_off] / on.f_hz[i_on]
    assert 0.01 < drop < 0.05
    ks, _ = hb.string_axial_stiffness()
    assert 4e5 < ks.sum() < 8e5


def test_whole_body_modes_as_measured_and_the_pitch_mode_off_the_strings():
    """Modes 1-3 and 5 are put in as measured; mode 5's nodal line is the centre line, so the
    strings (on it) do not drive it while point 23 (off it) does."""
    b = hb.modes()
    whole = b.kind == "whole"
    np.testing.assert_allclose(sorted(b.f_hz[whole]), [54.8, 80.9, 123.4, 161.9])
    pitch = np.nonzero(whole & np.isclose(b.f_hz, 161.9))[0][0]
    assert np.max(np.abs(b.phi_strings[pitch])) < 1e-12
    assert abs(b.phi_points["p23"][pitch]) > 0.1


def test_mobility_at_23_within_6_db():
    """Le Carrou 2007 Fig. 3 (digitized): the cross-transfer 34 -> 23, 30-181 Hz, rms within
    6 dB."""
    f, db = fit.mobility_23()
    band = f <= 181.0
    ours = fit.model_db(hb.modes(), f[band])
    assert math.sqrt(np.mean((ours - db[band]) ** 2)) < 6.0


def test_table_ii_a0_shifts():
    """Le Carrou 2007 Table II, A0's peak: -3.5 Hz with 2 x 200 g on the board, -3 Hz with a 2 cm
    chimney on hole 5. Each within 2 Hz."""
    b = _low()
    _, j = fit.pair(b)
    bm = _low(hb.Setup(masses=hb.TABLE_II_MASSES))
    bc = _low(hb.Setup(chimney_m=0.02))
    assert abs((bm.f_hz[fit.pair(bm)[1]] - b.f_hz[j]) - (-3.5)) < 2.0
    assert abs((bc.f_hz[fit.pair(bc)[1]] - b.f_hz[j]) - (-3.0)) < 2.0


@pytest.mark.xfail(
    strict=True,
    reason="T1's modal mass is about half the real one: -7.3 Hz with the masses (measured -5), "
    "+16.0 Hz with the holes closed (measured +2.5). HP2 README, 'What does not hold'. Not the "
    "shell: modelled (shell.py), it barely moves at T1 and the shifts stay -7.5 / +15.8 Hz "
    "(reports/strings/harp/shell/README.md).",
)
def test_table_ii_t1_shifts():
    b = _low()
    i, _ = fit.pair(b)
    bm = _low(hb.Setup(masses=hb.TABLE_II_MASSES))
    bcl = _low(hb.Setup(holes_closed=True))
    assert abs((bm.f_hz[fit.pair(bm)[0]] - b.f_hz[i]) - (-5.0)) < 2.0
    assert abs((bcl.f_hz[fit.pair(bcl)[0]] - b.f_hz[i]) - 2.5) < 2.0


@pytest.mark.xfail(
    strict=True,
    reason="Bell Fig. 7.22 rises +20 dB per decade along strings 33 -> "
    "10 (a spring's slope); the board is mass-like there. HP2 README, 'What does not hold'.",
)
def test_bell_admittance_shape():
    shape = fit.bell_shape(hb.modes())
    assert shape["correlation"] > 0.5


def test_passive_and_reciprocal():
    """Every driving point dissipates (Re Y >= 0) and the transfer is reciprocal."""
    b = hb.modes()
    f = np.geomspace(30.0, 8000.0, 400)
    for k in (0, 16, 31, 46):
        assert np.all(b.admittance(f, k).real >= -1e-12)
    np.testing.assert_allclose(b.admittance(f, "p23", "p34"), b.admittance(f, "p34", "p23"))


def _air_alone_hz(free: hb.Free) -> tuple[float, float]:
    """The box's air with the board held still (its DOFs dropped), the lowest mode with the holes
    open; and the lumped Helmholtz formula on the same holes and volume."""
    s = hb.system(free)
    nb = s.n_board
    w2 = scipy.linalg.eigh(s.k[nb:, nb:], s.m[nb:, nb:], eigvals_only=True)
    # (the zero modes: air in at one hole and out at another, compressing nothing; modes() drops
    # them below 5 Hz as well)
    f_air = math.sqrt(w2[w2 > (2 * math.pi * 1.0) ** 2][0]) / (2 * math.pi)
    body = hs.load()["body"]
    holes = body["holes"]
    vol = body["box"]["air_volume_m3"] * free.box_compliance_scale
    a_over_l = 0.0
    for ma, mi in zip(holes["major_m"], holes["minor_m"], strict=True):
        a = math.pi * ma * mi / 4 * free.holes_area_scale
        a_over_l += a / (holes["wall_m"] + free.end_correction * math.sqrt(a / math.pi))
    return f_air, hb.C_AIR / (2 * math.pi) * math.sqrt(a_over_l / vol)


def test_air_is_a_helmholtz_in_the_lumped_limit_and_a_horn_at_a0():
    """With tiny holes the 1-D air becomes the lumped Helmholtz resonator, the gap closing as
    (f / f_tube)^2 (f_tube = c / 2L = 129 Hz, the box's first closed-closed mode): measured
    -0.84 % at 0.1 % of the area (22 Hz), -0.10 % at 0.01 % (8 Hz). At the real holes it is not a
    lump: the air between the cells and the holes adds inertance, and the board-held air mode is
    ~26 % below the lump (162 vs 218 Hz). That is why the air is a horn here."""
    base = hb.Free.from_config()
    gaps = []
    for scale in (1e-3, 1e-4):
        f_air, f_lump = _air_alone_hz(replace(base, holes_area_scale=scale))
        gaps.append(f_air / f_lump - 1)
    assert abs(gaps[0]) < 0.015 and abs(gaps[1]) < 0.002
    f_air, f_lump = _air_alone_hz(base)
    assert 0.6 < f_air / f_lump < 0.9


def test_string_decays_faster_on_the_body_and_is_linear():
    s = hs.string("30")
    b = hb.modes()
    m = s.modes()
    extra = hb.body_sigma(s, m, b)
    assert np.all(extra >= 0) and extra[0] > 0
    # linear in the finger's (force, speed) together: the release is q ~ force, q' ~ speed
    y1, _ = hb.pluck_on_body(s, hs.Pluck(force_n=2.0, speed_m_s=1.0), b, seconds=0.5)
    y2, _ = hb.pluck_on_body(s, hs.Pluck(force_n=4.0, speed_m_s=2.0), b, seconds=0.5)
    np.testing.assert_allclose(y2, 2 * y1, rtol=1e-9, atol=1e-12 * np.max(np.abs(y2)))


def test_soundbox_length_settled():
    """HP2 settles the box length (1.33 m, the thesis; JASA 2007's 1180 mm is a vertical height):
    the board must hold the top string's attachment."""
    body = hs.load()["body"]
    assert body["board"]["length_m"] == body["box"]["length_m"] == 1.33
    assert max(s["position_m"] for s in hs.load()["strings"]) < body["board"]["length_m"]


def test_free_values_carry_sources():
    free = hs.load()["body"]["free"]
    for k in (f.name for f in hb.Free.__dataclass_fields__.values()):
        assert k in free["source"], k
    fitted = (
        "edge_rotation_n_rad",
        "end_correction",
        "extra_loss",
        "box_compliance_scale",
        "whole_body_mass_kg",
    )
    for k in fitted:
        assert free["source"][k].startswith("design: optimized"), k


def test_ladder_values_solve():
    """The listening ladders' ends solve (the rib's share stays positive)."""
    base = hb.Free.from_config()
    for field, v in (
        ("thickness_scale", 0.7),
        ("thickness_scale", 1.4),
        ("taper_ratio", 2.0),
        ("taper_ratio", 5.0),
        ("holes_area_scale", 0.5),
        ("holes_area_scale", 1.5),
    ):
        b = hb.modes(replace(base, **{field: v}), hb.Setup(), 0, LOW)
        assert b.f_hz.size > 10


def test_script_paths_exist():
    for p in (
        "data/datasheets/lecarrou_2007_fig3_mobility23.csv",
        "data/datasheets/bell_1988_fig7_22.csv",
    ):
        assert (REPO / p).is_file()
    assert Path(fit.__file__).is_file()
