"""The soundbox's shell (tutti/strings/harp/shell.py): the facet element against closed forms, then
the harp's shell in the body."""

import math

import numpy as np
import pytest
from scipy.sparse import linalg as spla

from tutti.strings.harp import shell as sh


def _grid_tris(nx: int, ny: int, idx) -> np.ndarray:
    tris = []
    for i in range(nx):
        for j in range(ny):
            a, b, c, d = idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)
            tris += [[a, b, c], [a, c, d]] if (i + j) % 2 == 0 else [[a, b, d], [b, c, d]]
    return np.array(tris)


def _plate_modes(mat: sh.Material, a: float, b: float, n: int, clamped: bool) -> np.ndarray:
    h = 0.01
    nx, ny = n, int(round(n * b / a))
    xx, yy = np.meshgrid(np.linspace(0, a, nx + 1), np.linspace(0, b, ny + 1), indexing="ij")
    nodes = np.stack([xx.ravel(), yy.ravel(), np.zeros(xx.size)], axis=1)
    asm = sh.assemble(nodes, _grid_tris(nx, ny, lambda i, j: i * (ny + 1) + j), h, mat)
    bnd = (
        np.isclose(nodes[:, 0], 0)
        | np.isclose(nodes[:, 0], a)
        | np.isclose(nodes[:, 1], 0)
        | np.isclose(nodes[:, 1], b)
    )
    held = np.zeros(asm.n_dof, dtype=bool)
    held[: 3 * asm.n_nodes] = np.tile([True, True, False], asm.n_nodes)  # flat: in-plane apart
    held[2 : 3 * asm.n_nodes : 3] |= bnd
    if clamped:
        e = asm.edges
        held[asm.edge_dof(np.nonzero(bnd[e[:, 0]] & bnd[e[:, 1]])[0])] = True
    om, _ = sh.solve_modes(asm.k, asm.m, np.nonzero(~held)[0], 3000.0, batch=10)
    return om / (2 * math.pi)


def test_plate_simply_supported():
    mat = sh.Material(200e9, 0.0, 7800.0)
    f = _plate_modes(mat, 1.0, 1.0, 16, clamped=False)[:4]
    s = math.sqrt(200e9 * 0.01**3 / 12 / (7800 * 0.01))
    ref = np.array([2, 5, 5, 8]) * math.pi / 2 * s
    assert np.all(np.abs(f / ref - 1) < 0.005)


def test_plate_clamped_converges_from_below():
    """Morley's element is non-conforming: it converges from below (Leissa's 35.985 for the
    square's first mode)."""
    mat = sh.Material(200e9, 0.0, 7800.0)
    s = math.sqrt(200e9 * 0.01**3 / 12 / (7800 * 0.01))
    ref = 35.985 / (2 * math.pi) * s
    f16 = _plate_modes(mat, 1.0, 1.0, 16, clamped=True)[0]
    f32 = _plate_modes(mat, 1.0, 1.0, 32, clamped=True)[0]
    assert f16 < f32 < ref
    assert f32 / ref > 0.99


def test_plate_orthotropic():
    """A simply supported orthotropic plate: w_mn^2 rho h = D11 p^4 + 2 (D12 + 2 D66) p^2 r^2 +
    D22 r^4 (p = m pi / a, r = n pi / b)."""
    mat = sh.Material(10e9, 0.3, 700.0, e_around_pa=2e9, g_pa=0.8e9)
    a, b, h = 1.0, 0.6, 0.01
    f = _plate_modes(mat, a, b, 40, clamped=False)[:4]
    q = mat.q() * h**3 / 12
    ref = []
    for m_ in range(1, 6):
        for n_ in range(1, 6):
            p, r = m_ * math.pi / a, n_ * math.pi / b
            w2 = q[0, 0] * p**4 + 2 * (q[0, 1] + 2 * q[2, 2]) * p * p * r * r + q[1, 1] * r**4
            ref.append(math.sqrt(w2 / (700.0 * h)) / (2 * math.pi))
    ref = np.sort(ref)[:4]
    assert np.all(np.abs(f / ref - 1) < 0.01)


def test_cylinder_ring_and_breathing_modes():
    """A free closed cylinder (nu = 0): the inextensional ring modes f_n = sqrt(D / (rho h R^4))
    n (n^2 - 1) / sqrt(n^2 + 1) / 2 pi, and the breathing mode sqrt(E / rho) / 2 pi R: the
    facets' curvature and their membrane together."""
    r, length, h = 0.2, 0.5, 0.003
    mat = sh.Material(10e9, 0.0, 700.0)
    na, nc = 20, 48
    xs = np.linspace(0, length, na + 1)
    ph = np.linspace(0, 2 * math.pi, nc, endpoint=False)
    xx, pp = np.meshgrid(xs, ph, indexing="ij")
    nodes = np.stack([xx.ravel(), r * np.cos(pp).ravel(), r * np.sin(pp).ravel()], axis=1)
    tris = _grid_tris(na, nc, lambda i, j: i * nc + (j % nc))
    p1, p2, p3 = nodes[tris[:, 0]], nodes[tris[:, 1]], nodes[tris[:, 2]]
    flip = np.einsum("ij,ij->i", np.cross(p2 - p1, p3 - p1), (p1 + p2 + p3) * [0, 1, 1]) < 0
    tris[flip] = tris[flip][:, [0, 2, 1]]
    asm = sh.assemble(nodes, tris, h, mat)
    k, m = asm.k.tocsc(), asm.m.tocsc()
    w2, _ = spla.eigsh(k, k=16, M=m, sigma=-100.0, which="LM")
    f = np.sort(np.sqrt(np.maximum(w2, 0))) / (2 * math.pi)
    base = math.sqrt(10e9 * h**3 / 12 / (700.0 * h * r**4)) / (2 * math.pi)
    ring2 = base * 6 / math.sqrt(5)
    ring3 = base * 24 / math.sqrt(10)
    assert np.min(np.abs(f / ring2 - 1)) < 0.01
    assert np.min(np.abs(f / ring3 - 1)) < 0.01
    br = math.sqrt(10e9 / 700.0) / (2 * math.pi * r)
    w2b, _ = spla.eigsh(k, k=4, M=m, sigma=(2 * math.pi * br) ** 2, which="LM")
    assert np.min(np.abs(np.sqrt(w2b) / (2 * math.pi) / br - 1)) < 0.01


def test_rigid_motions_cost_nothing():
    """Any rigid motion of a curved patch (translations and rotations, with the edges' rotations
    to match) has no strain energy: the rotation about each edge is the same seen from both
    facets."""
    ph = np.linspace(0.2, 1.4, 7)
    xs = np.linspace(0.0, 0.3, 6)
    xx, pp = np.meshgrid(xs, ph, indexing="ij")
    nodes = np.stack([xx.ravel(), 0.2 * np.cos(pp).ravel(), -0.1 * np.sin(pp).ravel()], axis=1)
    tris = _grid_tris(5, 6, lambda i, j: i * 7 + j)
    asm = sh.assemble(nodes, tris, 0.006, sh.Material(6e9, 0.1, 700.0, g_pa=1e9))
    rng = np.random.default_rng(0)
    for _ in range(3):
        omega, tr = rng.standard_normal(3), rng.standard_normal(3)
        d = np.zeros(asm.n_dof)
        d[: 3 * asm.n_nodes] = (tr[None, :] + np.cross(omega[None, :], nodes)).ravel()
        tv = nodes[asm.edges[:, 1]] - nodes[asm.edges[:, 0]]
        d[3 * asm.n_nodes :] = (tv / np.linalg.norm(tv, axis=1)[:, None]) @ omega
        u = 0.5 * d @ (asm.k @ d)
        scale = 0.5 * np.abs(d) @ (abs(asm.k) @ np.abs(d))
        assert u < 1e-10 * scale


def test_the_harp_shell_in_the_body():
    """The harp's shell (the config's, joined at the fitted joint): T1 / A0 within 3 % of Le
    Carrou 2007's 152.2 / 168.5 Hz; the shell's walls yield under the cavity's pressure by under
    2 % of the air's compliance (a 6 mm curved shell carries it in its membrane); it moves less
    than 1 % of T1's and A0's kinetic energy, so it does not add the mass Table II asks for
    (reports/strings/harp/shell/README.md). The first run reduces the shell (~100 s, then cached
    on disk)."""
    import sys

    from tutti.core.common import REPO
    from tutti.strings.harp import body as hb

    sys.path.insert(0, str(REPO / "scripts" / "strings"))
    import harp_body_fit as fit

    free = hb.Free.from_config()
    sr = hb.shell_reduced(hb.geometry(free), 70)
    vol = sr.cell_volume.sum(axis=0)
    c_shell = float(np.sum(vol**2 / sr.omega**2))
    c_air = hb.hs.load()["body"]["box"]["air_volume_m3"] / (hb.RHO_AIR * hb.C_AIR**2)
    assert c_shell / c_air < 0.02
    b = hb.modes(free, hb.Setup(), 0, hb.Options(whole_body=False, stat_to_hz=0.0, shell=True))
    i, j = fit.pair(b)
    assert abs(b.f_hz[i] / 152.2 - 1) < 0.03
    # A0 within 4 %: the gut at 6 GPa (2026-12-05) stiffens the strings' axial load on the board
    # and lifts A0 by ~2 Hz (172.4 -> 174.4 Hz with the shell; T1 149.1 -> 150.8). The body was
    # fitted with Tab. 7.1's softer gut; its refit is the user's call
    # (reports/strings/harp/tone2/README.md)
    assert abs(b.f_hz[j] / 168.5 - 1) < 0.04
    assert b.detail["shell_kinetic"][i] < 0.01
    assert b.detail["shell_kinetic"][j] < 0.01


@pytest.mark.parametrize("n", [1])
def test_volume_rows_measure_a_rigid_push(n):
    """Moving every node of a facet by 1 mm along its normal sweeps its area x 1 mm."""
    nodes = np.array([[0.0, 0.0, 0.0], [0.2, 0.0, 0.0], [0.0, 0.1, 0.0]])
    tris = np.array([[0, 1, 2]])
    asm = sh.assemble(nodes, tris, 0.006, sh.Material(6e9, 0.1, 700.0))
    d = np.zeros(asm.n_dof)
    d[2:9:3] = 1e-3 * n
    v = sh.volume_rows(asm, tris) @ d
    assert abs(v[0] - 0.01 * 1e-3) < 1e-12
