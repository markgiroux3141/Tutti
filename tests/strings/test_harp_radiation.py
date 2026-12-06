"""HP4: the harp's radiation (tutti/strings/harp/radiation.py, tutti/acoustics/bem3d.py).

The measured checks (Le Carrou 2010's Fig. 2 and 3, TU Berlin's directivity) are in
scripts/strings/harp_radiation_check.py, which needs the BEM over the whole band (minutes, cached);
these tests check the machinery at single frequencies (~1 min)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from tutti.acoustics import bem3d
from tutti.strings.harp import body as hb
from tutti.strings.harp import radiation as hr


def test_bem_matches_the_rigid_sphere():
    """The 3-D BEM against the rigid sphere's exact series, a point source 1 m from a 0.2 m
    sphere, including ka = pi (an interior Dirichlet frequency: CHIEF's job)."""
    a = 0.2
    mesh = bem3d.sphere_mesh(a, 16, 32)  # 3.9 cm panels; 12 x 24 is 2.2 % off at ka = pi
    chief = np.random.default_rng(1).uniform(-0.6, 0.6, (12, 3)) * a
    op = bem3d.operator(mesh, chief)
    xc = mesh.centroid
    cos_t = xc[:, 2] / np.linalg.norm(xc, axis=1)
    for ka in (0.5, 1.0, math.pi):
        k = ka / a
        p = bem3d.surface_green(op, np.array([[0.0, 0.0, 1.0]]), k)[:, 0]
        ref = bem3d.sphere_green(a, 1.0, k, cos_t)
        assert np.max(np.abs(p - ref)) / np.max(np.abs(ref)) < 0.02, ka


def test_the_box_mesh_is_closed_and_holds_the_air():
    m = hr.mesh()
    a, n, c = m.area, m.normal, m.centroid
    assert np.linalg.norm((a[:, None] * n).sum(axis=0)) / a.sum() < 1e-10
    volume = (a * np.einsum("ij,ij->i", c, n)).sum() / 3
    assert volume == pytest.approx(hb.hs.load()["body"]["box"]["air_volume_m3"], rel=0.01)
    assert np.all(m.tag[: hr.N_SRC_PATCH] == 0)  # the board's panels are the patches


def test_the_patches_add_up_to_hp2s_strips():
    b = hb.modes()
    board = b.kind == "board"
    pv = b.rad_volume[board][:, : hr.N_SRC_PATCH].reshape(
        board.sum(), hb.N_PATCH_ALONG, hb.N_PATCH_ACROSS
    )
    groups = np.array_split(np.arange(hb.N_PATCH_ALONG), hb.N_SRC)
    strips = np.stack([pv[:, g, :].sum(axis=(1, 2)) for g in groups], axis=1)
    ref = b.src_volume[board][:, : hb.N_SRC]
    assert np.max(np.abs(strips - ref)) < 1e-4 * np.max(np.abs(ref))
    # the patches see what the strips can't: the modes' volume across the width
    across = pv.sum(axis=1)  # (modes, n_across)
    odd = np.abs(across - across[:, ::-1]).sum(axis=1) / np.abs(across).sum(axis=1)
    assert np.max(odd) > 0.5  # some modes are antisymmetric across the board


def test_the_grid_interpolation_is_exact_enough():
    """T_m interpolated on the 10 Hz grid (the delay to the box's middle taken out) against the
    free field computed at the frequency itself."""
    b = hb.modes()
    rad = hr.radiation("free", f_top_hz=5000.0)
    f = np.array([123.4, 777.7, 2345.6, 4321.0])
    t_grid = rad.transfer_modes(b)
    got = rad.at(t_grid, f)
    place = hr.Placement.from_config()
    g = hr.free_green(place.to_board(rad.mic_world), f)[:, :, 0] @ hr.source_weights().T
    want = g @ b.rad_volume.T
    err = np.abs(got - want) / np.max(np.abs(want), axis=1, keepdims=True)
    assert np.max(err) < 0.01


def test_free_field_patches_agree_with_hp2_below_the_lobes():
    """At 100 Hz the patches (and the holes on the back's surface) radiate as HP2's strips did."""
    b = hb.modes()
    place = hr.Placement.from_config()
    mic = hr.listening_mic()
    f = np.array([100.0, 150.0])
    drive = b.phi_strings[:, hb.string_index("30")]
    rad = hr.radiation("free", mic, f_top_hz=200.0)
    p_new = hr.pressure_at(b, rad, f, drive)
    mic_b = place.to_board(mic)[0]
    p_old = b.pressure(f, hb.string_index("30"), mic_m=mic_b)
    assert np.all(np.abs(20 * np.log10(np.abs(p_new / p_old))) < 0.5)


@pytest.fixture(scope="module")
def box_op():
    return hr.mesh(), bem3d.operator(hr.mesh(), hr.chief_points())


def test_the_box_is_omnidirectional_low_and_shadows_high(box_op):
    """At 150 Hz (T1 / A0) S2's drive is heard nearly alike all round the ring (Le Carrou 2010:
    non-directional below ~220 Hz; his Fig. 3 rings at 134-166 Hz are round to about +-1.5 dB,
    read by eye; the box puts the front 2.5 dB up at 150 Hz, free field 1 dB). At 1.5 kHz a panel
    in the board's middle is heard about doubled in front (the box as a baffle) and in its
    shadow behind."""
    mesh, op = box_op
    place = hr.Placement.from_config()
    az = np.arange(0, 360, 45.0)
    mics = np.array([hr.mic(2.35, 1.4, a) for a in az])
    mb = place.to_board(mics)
    b = hb.modes()
    drive = 0.5 * (
        b.phi_strings[:, hb.string_index("30")] + b.phi_strings[:, hb.string_index("31")]
    )
    w = hr.source_weights()
    f = 150.0
    g = bem3d.surface_green(op, mb, 2 * math.pi * f / hb.C_AIR)  # (panels, mics)
    s = 2j * math.pi * f
    v = (drive / b._den(np.array([f]))[0]) @ b.rad_volume  # (n_src,)
    p = hb.RHO_AIR * s * s * (v @ (w @ g))
    lv = 20 * np.log10(np.abs(p))
    assert lv.max() - lv.min() < 3.0
    f = 1500.0
    g = bem3d.surface_green(op, mb, 2 * math.pi * f / hb.C_AIR)
    gf = hr.free_green(mb, np.array([f]))[0]
    k = (hb.N_PATCH_ALONG // 2) * hb.N_PATCH_ACROSS + hb.N_PATCH_ACROSS // 2  # mid-board
    ratio = np.abs(g[k] / gf[k])
    assert 1.4 < ratio[0] < 2.6  # in front (azimuth 0)
    # behind (azimuth 180): a partial shadow, diffraction fills it in at ka ~ 3.6 (0.69 here)
    assert ratio[4] < 0.8
    assert ratio[0] / ratio[4] > 2.0
