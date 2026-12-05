"""The sound field around a rigid closed body in three dimensions: a boundary-element solve of
the field scattered from point sources (the harp's soundbox, docs/strings/HARP_PLAN.md HP4).

`bor.py` is the same method for bodies of revolution; this one meshes any closed surface in
quadrilateral panels. Conventions as `bor.py`'s (e^{+j w t}, G = e^{-jkR} / (4 pi R), n out of
the body):

    on the surface    p(x) / 2 = p_inc(x) + PV int_S p(y) dG(x, y)/dn_y dS_y  (rigid: dp/dn = 0)
    at points inside  0        = p_inc(z) + int_S p(y) dG(z, y)/dn_y dS_y     (CHIEF)

The CHIEF rows (Schenck 1968) remove the interior Dirichlet frequencies, where the surface
equation alone isn't unique; the stacked system [A; C] p = [b; d] is solved by least squares.
With few CHIEF rows that is one LU of the square A and a small correction: with y = A p and
E = C A^-1, the normal equations become (I + E^H E) y = b + E^H d, solved by Woodbury's identity
(an M x M system), then p = A^-1 y. It is the least-squares solution exactly, and costs a
fraction of a QR (which a busy machine's threaded BLAS makes slow).

**Discretization.** Constant pressure per panel, collocation at the panels' centroids. Each panel
is the bilinear patch through its four corners (a corner may repeat: a triangle), integrated by
Gauss-Legendre in (s, t) with the panel's mean normal. Far pairs take the centroid alone (an
error of order (d / R)^2 / 24, under 0.2 % beyond ``MID`` diameters), pairs closer than ``MID``
panel diameters 2 x 2 points, and closer than ``NEAR`` 8 x 8. The self term is zero: on a flat panel
(y - x) . n vanishes, and the static part's principal value with it (the panels are small enough
to be flat to the accuracy here, which the sphere test checks).

    dG/dn_y = -e^{-jkR} (1 + jkR) ((y - x) . n_y) / (4 pi R^3)

**Use by reciprocity.** The pressure at a microphone m from a small source of volume
acceleration a on the rigid body at x is rho a G_N(m, x), where G_N is the Green's function that
satisfies the rigid boundary. G_N is symmetric, so G_N(m, x) is the body's surface pressure at x
when a unit point source (p_inc = G(x, m)) sits at m: one solve per microphone gives every
source on the surface at once (`surface_green`).

The reference case is the rigid sphere's exact series (`sphere_green`):
tests/strings/test_harp_radiation.py.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from numpy.polynomial import legendre as leg
from scipy import linalg
from scipy.special import eval_legendre, spherical_jn, spherical_yn

NEAR = 2.0  # pairs closer than this many panel diameters (centroid to centroid) get 8 x 8 points
MID = 5.0  # ... closer than this, 2 x 2; farther, the centroid alone
Q_MID, Q_NEAR = 2, 8


@dataclass(frozen=True)
class Mesh:
    """Quadrilateral panels (N, 4, 3), corners ordered so that (P1 - P0) x (P3 - P0) points out of
    the body; ``tag`` labels each panel (the caller's meaning)."""

    corners: np.ndarray
    tag: np.ndarray

    @property
    def n(self) -> int:
        return self.corners.shape[0]

    def _diag_cross(self) -> np.ndarray:
        c = self.corners
        return np.cross(c[:, 2] - c[:, 0], c[:, 3] - c[:, 1])

    @property
    def area(self) -> np.ndarray:
        return 0.5 * np.linalg.norm(self._diag_cross(), axis=1)

    @property
    def normal(self) -> np.ndarray:
        d = self._diag_cross()
        return d / np.linalg.norm(d, axis=1)[:, None]

    @property
    def centroid(self) -> np.ndarray:
        """The bilinear patch's point at (s, t) = (1/2, 1/2)."""
        return self.corners.mean(axis=1)

    @property
    def diameter(self) -> np.ndarray:
        c = self.corners
        return np.maximum(
            np.linalg.norm(c[:, 2] - c[:, 0], axis=1), np.linalg.norm(c[:, 3] - c[:, 1], axis=1)
        )


def _gauss_panels(mesh: Mesh, q: int, idx: np.ndarray | None = None):
    """Gauss points on the bilinear panels: points (P, q*q, 3) and weights x Jacobian (P, q*q)."""
    c = mesh.corners if idx is None else mesh.corners[idx]
    g, w = leg.leggauss(q)
    s = 0.5 * (g + 1)
    ws = 0.5 * w
    ss, tt = (a.ravel() for a in np.meshgrid(s, s, indexing="ij"))
    ww = np.outer(ws, ws).ravel()
    p0, p1, p2, p3 = (c[:, i][:, None, :] for i in range(4))
    sv, tv = ss[None, :, None], tt[None, :, None]
    pts = (1 - sv) * (1 - tv) * p0 + sv * (1 - tv) * p1 + sv * tv * p2 + (1 - sv) * tv * p3
    ds = (1 - tv) * (p1 - p0) + tv * (p2 - p3)
    dt = (1 - sv) * (p3 - p0) + sv * (p2 - p1)
    jac = np.linalg.norm(np.cross(ds, dt), axis=2)
    return pts, ww[None, :] * jac


@dataclass(frozen=True)
class Operator:
    """The frequency-independent geometry of the double-layer kernel: for each collocation point
    and each panel's Gauss points the distance R and a = w J ((y - x) . n) / (4 pi R^3)."""

    mesh: Mesh
    far_r: np.ndarray  # (N, N): the centroid rule (zero a on the closer pairs and the diagonal)
    far_a: np.ndarray
    pair_i: tuple  # the closer pairs: (near, mid) row indices
    pair_j: tuple  # (near, mid) panel indices
    pair_r: tuple  # (near (P, Q_NEAR^2), mid (P', Q_MID^2))
    pair_a: tuple
    chief: np.ndarray  # (M, 3) interior points
    chief_r: np.ndarray  # (M, N, Q_MID^2)
    chief_a: np.ndarray


def _kernel_parts(x: np.ndarray, pts: np.ndarray, wj: np.ndarray, nrm: np.ndarray):
    """R and a for points x (B, 3) against Gauss points pts (P, q, 3) with weights wj (P, q) and
    normals nrm (P, 3): (B, P, q) each."""
    d = pts[None, :, :, :] - x[:, None, None, :]  # y - x
    r = np.linalg.norm(d, axis=3)
    dn = np.einsum("bpqk,pk->bpq", d, nrm)
    with np.errstate(divide="ignore", invalid="ignore"):
        a = np.where(r > 0, wj[None] * dn / (4 * math.pi * r**3), 0.0)
    return r, a


def _pairs(mesh: Mesh, xc: np.ndarray, ii: np.ndarray, jj: np.ndarray, q: int):
    """R and a for collocation points xc[ii] against panels jj with q x q points."""
    pn, wn = _gauss_panels(mesh, q, jj)
    d = pn - xc[ii][:, None, :]
    r = np.linalg.norm(d, axis=2)
    a = wn * np.einsum("pqk,pk->pq", d, mesh.normal[jj]) / (4 * math.pi * r**3)
    return r, a


def operator(mesh: Mesh, chief: np.ndarray) -> Operator:
    n = mesh.n
    xc = mesh.centroid
    nrm = mesh.normal
    d = xc[None, :, :] - xc[:, None, :]  # y_j - x_i, the centroid rule
    far_r = np.linalg.norm(d, axis=2)
    with np.errstate(divide="ignore", invalid="ignore"):
        far_a = mesh.area[None, :] * np.einsum("ijk,jk->ij", d, nrm) / (4 * math.pi * far_r**3)
    idx = np.arange(n)
    far_a[idx, idx] = 0.0  # the self term (flat panel)
    far_r[idx, idx] = 1.0
    diam = mesh.diameter[None, :]
    off = far_r > 0
    near = (far_r < NEAR * diam) & off
    mid = (far_r < MID * diam) & ~near & off
    near[idx, idx] = mid[idx, idx] = False
    ni, nj = np.nonzero(near)
    mi, mj = np.nonzero(mid)
    rn, an = _pairs(mesh, xc, ni, nj, Q_NEAR)
    rm, am = _pairs(mesh, xc, mi, mj, Q_MID)
    far_a[ni, nj] = 0.0  # replaced by the pair rows
    far_a[mi, mj] = 0.0
    pc, wc = _gauss_panels(mesh, Q_MID)
    chief = np.asarray(chief, dtype=float).reshape(-1, 3)
    cr, ca = _kernel_parts(chief, pc, wc, nrm)
    return Operator(
        mesh,
        far_r,
        far_a,
        (ni, mi),
        (nj, mj),
        (rn, rm),
        (an, am),
        chief,
        cr,
        ca,
    )


def _double_layer(op: Operator, k: float) -> np.ndarray:
    """K_ij = int_panel_j dG(x_i, y)/dn_y dS_y."""
    r = op.far_r
    kmat = -op.far_a * np.exp(-1j * k * r) * (1 + 1j * k * r)
    # far_a is zero on the closer pairs, so the centroid rule gave zero there
    for ii, jj, pr, pa in zip(op.pair_i, op.pair_j, op.pair_r, op.pair_a, strict=True):
        kmat[ii, jj] += -np.sum(pa * np.exp(-1j * k * pr) * (1 + 1j * k * pr), axis=1)
    return kmat


def green(x: np.ndarray, m: np.ndarray, k: float) -> np.ndarray:
    """The free-field Green's function e^{-jkR} / (4 pi R) between points x (P, 3) and m (M, 3):
    (P, M)."""
    r = np.linalg.norm(x[:, None, :] - m[None, :, :], axis=2)
    return np.exp(-1j * k * r) / (4 * math.pi * r)


def surface_green(op: Operator, mics: np.ndarray, k: float) -> np.ndarray:
    """G_N(x_i, m) on every panel for every microphone, (N, M): the rigid body's total pressure
    at its panels when a unit point source sits at each microphone (by reciprocity, the pressure
    at the microphone per unit rho times volume acceleration at the panel)."""
    mics = np.asarray(mics, dtype=float).reshape(-1, 3)
    n = op.mesh.n
    kmat = _double_layer(op, k)
    a_surf = 0.5 * np.eye(n) - kmat
    a_chief = -np.sum(op.chief_a * np.exp(-1j * k * op.chief_r) * (1 + 1j * k * op.chief_r), axis=2)
    b = green(op.mesh.centroid, mics, k)
    d = -green(op.chief, mics, k)
    lu = linalg.lu_factor(a_surf)
    # E = C A^-1, from A^H E^H = C^H
    e = linalg.lu_solve(lu, a_chief.conj().T, trans=2).conj().T  # (M, N)
    rhs = b + e.conj().T @ d
    m = np.eye(e.shape[0]) + e @ e.conj().T
    y = rhs - e.conj().T @ np.linalg.solve(m, e @ rhs)  # (I + E^H E)^-1 rhs, by Woodbury
    return linalg.lu_solve(lu, y)


# --- the reference: a rigid sphere ------------------------------------------------------------


def sphere_mesh(radius_m: float, n_theta: int, n_phi: int) -> Mesh:
    """A sphere in latitude-longitude quads (the polar ones are triangles), normals out."""
    th = np.linspace(0, math.pi, n_theta + 1)
    ph = np.linspace(0, 2 * math.pi, n_phi + 1)

    def pt(t, p):
        return radius_m * np.array(
            [math.sin(t) * math.cos(p), math.sin(t) * math.sin(p), math.cos(t)]
        )

    quads = []
    for i in range(n_theta):
        for j in range(n_phi):
            # (theta down, phi round): (P1 - P0) along theta, (P3 - P0) along phi -> outward
            quads.append(
                [
                    pt(th[i], ph[j]),
                    pt(th[i + 1], ph[j]),
                    pt(th[i + 1], ph[j + 1]),
                    pt(th[i], ph[j + 1]),
                ]
            )
    return Mesh(np.array(quads), np.zeros(len(quads), dtype=int))


def sphere_green(radius_m: float, source_m: float, k: float, cos_theta: np.ndarray) -> np.ndarray:
    """The exact total pressure on a rigid sphere from a unit point source (e^{-jkR} / (4 pi R))
    at ``source_m`` from its centre, at polar angles theta from the source's direction:

        p(a, theta) = -(k / (4 pi (ka)^2)) sum (2n + 1) P_n(cos theta) h_n(k r0) / h_n'(ka)

    (h_n the outgoing spherical Hankel function, j_n - j y_n for e^{+j w t}; from the source's
    expansion -jk/(4 pi) sum (2n+1) j_n(kr<) h_n(kr>) P_n and the Wronskian
    j h' - j' h = -j/x^2)."""
    ka, kr = k * radius_m, k * source_m
    n_max = int(ka + 4 * ka ** (1 / 3) + 12)
    out = np.zeros(np.shape(cos_theta), dtype=complex)
    for n in range(n_max + 1):
        hn_r = spherical_jn(n, kr) - 1j * spherical_yn(n, kr)
        dh_a = spherical_jn(n, ka, derivative=True) - 1j * spherical_yn(n, ka, derivative=True)
        out += (2 * n + 1) * eval_legendre(n, cos_theta) * hn_r / dh_a
    return -k / (4 * math.pi * ka * ka) * out
