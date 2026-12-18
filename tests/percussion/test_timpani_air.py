"""The timpani's air and head against exact solutions (docs/percussion/TIMPANI_PLAN.md, TI1-TI2):
a vibrating sphere's surface pressure and far field (the finite elements and the sphere's
outgoing condition), and the stiff membrane's modes (orthonormal, the ideal limit)."""

from __future__ import annotations

import numpy as np
import pytest
from scipy import sparse
from scipy.sparse.linalg import spsolve

from tutti.percussion import axisym as ax
from tutti.percussion import membrane as mb

RHO, C = 1.2, 343.0


def _shell_mesh(b: float, R: float, h_min: float, h_max: float):
    def sdf(q):
        rho = np.hypot(q[:, 0], q[:, 1])
        return np.maximum.reduce([-q[:, 0], rho - R, b - rho])

    def hfun(q):
        rho = np.hypot(q[:, 0], q[:, 1])
        return np.minimum(h_min + 0.3 * (rho - b), h_max) / h_min

    th = np.linspace(0, np.pi, int(np.pi * b / h_min) + 1)
    inner = np.stack([b * np.sin(th), b * np.cos(th)], 1)
    th2 = np.linspace(0, np.pi, int(np.pi * R / h_max) + 1)
    outer = np.stack([R * np.sin(th2), R * np.cos(th2)], 1)
    p, t = ax.distmesh(sdf, hfun, h_min, ((0, -R), (R, R)), np.vstack([inner, outer]))
    mesh = ax.split(p, t, [], lambda n, c: None, lambda c: np.zeros(len(c), int), h_min)
    mesh.radius = R
    return mesh


@pytest.mark.parametrize("m,deg,f", [(0, 0, 400.0), (1, 1, 400.0), (2, 2, 700.0), (0, 2, 700.0)])
def test_vibrating_sphere(m, deg, f):
    b, R = 0.1, 0.35
    # errors fall ~2.5-3 x per halving: 4.7 / 2.1 / 0.7 % (l = 2 at 700 Hz) at 12 / 6 / 3 mm
    mesh = _shell_mesh(b, R, 0.004, 0.015)
    k = 2 * np.pi * f / C
    mat = ax.assemble(mesh, m)
    sph = ax.sphere(mesh, m, l_max=int(1.5 * k * R) + 15)
    # the inner sphere's edges: velocity v = Y_l(theta) outward
    e = mesh.boundary_edges()
    rho = np.hypot(*mesh.p.T)
    e_in = e[(np.abs(rho[e[:, 0]] - b) < 1e-9) & (np.abs(rho[e[:, 1]] - b) < 1e-9)]

    def vel(q):
        return ax.legendre_y(deg, m, np.arctan2(q[:, 0], q[:, 1]))[-1:]

    f_vec = np.zeros(mesh.n, complex)
    xg, wg = np.polynomial.legendre.leggauss(6)
    for si, wi in zip(0.5 * (xg + 1), wg, strict=True):
        p0, p1 = mesh.p[e_in[:, 0]], mesh.p[e_in[:, 1]]
        q = p0 + si * (p1 - p0)
        w = 0.5 * wi * np.hypot(*(p1 - p0).T) * q[:, 0] * vel(q)[0]
        np.add.at(f_vec, e_in[:, 0], w * (1 - si))
        np.add.at(f_vec, e_in[:, 1], w * si)
    f_vec *= 1j * (2 * np.pi * f) * RHO
    A = (mat.K - k**2 * mat.M).astype(complex).tolil()
    G = sph.G(k)
    A[np.ix_(sph.nodes, sph.nodes)] = A[np.ix_(sph.nodes, sph.nodes)] - G
    fr = mat.free
    p = np.zeros(mesh.n, complex)
    p[fr] = spsolve(sparse.csr_matrix(A)[fr][:, fr], f_vec[fr])
    # exact: p(b) = -j rho c h_l(kb) / h_l'(kb) Y_l
    nodes_in = np.unique(e_in)
    nodes_in = nodes_in[mesh.p[nodes_in, 0] > 1e-9] if m else nodes_in
    th = np.arctan2(mesh.p[nodes_in, 0], mesh.p[nodes_in, 1])
    y = ax.legendre_y(deg, m, th)[-1]
    exact = -1j * RHO * C * ax.hankel2(deg, k * b) / ax.hankel2(deg, k * b, True) * y
    err = np.abs(p[nodes_in] - exact).max() / np.abs(exact).max()
    assert err < 0.02, err
    # the far field
    thf = np.linspace(0.05, np.pi - 0.05, 40)
    far = sph.far(p[sph.nodes], k, thf, m)
    A_l = -1j * RHO * C / ax.hankel2(deg, k * b, True)
    exact_far = A_l * (1j) ** (deg + 1) / k * ax.legendre_y(deg, m, thf)[-1]
    err_far = np.abs(far - exact_far).max() / np.abs(exact_far).max()
    assert err_far < 0.02, err_far


def test_coupled_vacuum_limit_and_kettle():
    """With almost no air the coupled modes are the head's own; on kettle B at A2 the replica
    lands within 2 % of Fleischer's measured (1,1) and (0,1) (1/08 Tab. VIII)."""
    import dataclasses

    from tutti.percussion import timpani as tp

    cfg = tp.config()
    h = tp.head(cfg, "A2")
    num = tp.Numerics(h_min_m=0.01, h_max_m=0.06)
    mesh, nh = tp.build_mesh(h.radius_m, None, num)
    o = tp.Order(mesh, nh, h, 1, 1e-6, 343.0)
    mo = o.refine(complex(2 * np.pi * h.ideal_hz(1, 1)))
    assert abs(mo.hz / o.modes.hz[0] - 1) < 1e-5
    ket = tp.kettle(cfg, "B")
    # 6 mm at the walls: (0,1) is 120.6 Hz on a 10 mm mesh, 119.6 converged
    mesh, nh = tp.build_mesh(h.radius_m, ket, tp.Numerics(h_min_m=0.006, h_max_m=0.05))
    got = {}
    for m, f0 in ((0, 118.0), (1, 110.0)):
        o = tp.Order(mesh, nh, dataclasses.replace(h), m, 1.204, 343.2)
        got[m] = o.refine(complex(2 * np.pi * f0)).hz
    assert abs(got[0] / 118.0 - 1) < 0.02, got
    assert abs(got[1] / 110.0 - 1) < 0.02, got


def test_membrane_modes():
    head = mb.Head(0.365, 2668.0, 1390.0, 0.2e-3, 3.7e9, 0.38)
    for m in (0, 1, 3):
        md = mb.modes(head, m, 1500.0)
        r, w = mb.quadrature(head)
        s = md.shape(r)
        G = head.sigma * (s * w) @ s.T
        assert np.abs(G - np.eye(len(G))).max() < 1e-10
        ideal = np.array([head.ideal_hz(m, n + 1) for n in range(len(md.hz))])
        rel = md.hz / ideal - 1
        # pinned: the shift is bending's D alpha^2 / (2 T) at the ideal root, to first order
        alpha = 2 * np.pi * ideal / head.wave_speed
        pred = head.bending * alpha**2 / (2 * head.tension_n_m)
        assert np.allclose(rel, pred, rtol=0.05, atol=2e-5), (rel, pred)
    # Fleischer 1/08 6.2: bending raises the (6,1) mode by under half a per mille at A2
    md = mb.modes(head, 6, 600.0)
    assert 0 < md.hz[0] / head.ideal_hz(6, 1) - 1 < 5e-4
    # no bending: the Bessel zeros
    flat = mb.Head(0.365, 2668.0, 1390.0, 0.2e-3, 0.0, 0.38)
    md = mb.modes(flat, 2, 800.0)
    ideal = np.array([flat.ideal_hz(2, n + 1) for n in range(len(md.hz))])
    assert np.allclose(md.hz, ideal, rtol=1e-12)
