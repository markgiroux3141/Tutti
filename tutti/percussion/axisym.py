"""The air around an axisymmetric body, per azimuthal order, by finite elements
(docs/percussion/TIMPANI_PLAN.md, "The method", TI2-TI3).

**The problem.** Pressure p(r, z) cos(m phi) e^{j w t} (the timpani's convention: e^{+j w t};
outgoing waves e^{-j k rho}) in the (r, z) half plane, r >= 0, inside a sphere of radius R about
(0, z_c). Helmholtz's weak form, the azimuthal factor dropped (as ``membrane``'s):

    int [ p_r q_r + p_z q_z + (m / r)^2 p q - k^2 p q ] r dr dz = oint (dp/dn) q r ds,

n out of the air. Linear triangles, the r-weighted integrals by a degree-5 rule (the 1 / r term
is never evaluated on the axis); for m >= 1 the pressure vanishes on the axis (regularity).

**Thin walls.** A membrane or a kettle's wall is a polyline the mesh's edges follow, with the air
on both sides as separate unknowns: each wall node is split into one node per side (``split``),
except where the wall ends in the air (a crack's tip: the rim of an open head, the vent's edge).

**The sphere.** Outside it the field is outgoing: p = sum_l c_l h_l(k rho) / h_l(k R) Y_l(theta),
Y_l the orthonormal associated Legendre function (int Y_l Y_l' sin theta dtheta = delta), h_l the
spherical Hankel function of the second kind. So dp/drho = sum_l gamma_l c_l Y_l with
gamma_l = k h_l'(k R) / h_l(k R), exactly (the Dirichlet-to-Neumann map, per order: no reflection
at any l kept). With b_l = oint N Y_l r ds over the sphere's edges, c_l = b_l . p / R^2 and the
boundary term is p^T G q with G = sum_l gamma_l b_l b_l^T / R^2 (dense on the sphere's nodes).

**The far field** from the same coefficients: rho e^{j k rho} p -> sum_l c_l j^{l+1} Y_l(theta)
/ (k h_l(k R)).

**The mesh** (``mesh``): Persson & Strang's DistMesh (SIAM Review 46, 2004: points pushed by bars
toward a size function, re-triangulated by Delaunay), with every wall's points fixed at the size
function's local spacing so the walls are edges; checked after the fact (``Mesh.check_walls``).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy import sparse
from scipy.spatial import Delaunay
from scipy.special import sph_harm_y, spherical_jn, spherical_yn

from tutti.core.common import rng

# --- geometry helpers ---------------------------------------------------------------------------


def seg_distance(pts: np.ndarray, a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """(N,) distance from points to the nearest of the segments a[i] -> b[i]."""
    if len(a) == 0:
        return np.full(len(pts), np.inf)
    d = b - a  # (S, 2)
    ll = np.maximum((d**2).sum(axis=1), 1e-300)
    out = np.full(len(pts), np.inf)
    for s0 in range(0, len(a), 256):  # chunked: N x 256 at a time
        aa, dd, l2 = a[s0 : s0 + 256], d[s0 : s0 + 256], ll[s0 : s0 + 256]
        rel = pts[:, None, :] - aa[None, :, :]
        t = np.clip((rel * dd[None]).sum(axis=2) / l2[None], 0.0, 1.0)
        q = aa[None] + t[..., None] * dd[None]
        out = np.minimum(out, np.sqrt(((pts[:, None, :] - q) ** 2).sum(axis=2)).min(axis=1))
    return out


def resample(poly: np.ndarray, h_of, h_floor: float) -> np.ndarray:
    """Points along a polyline spaced by the size function h_of(points) (>= h_floor), the ends
    kept."""
    poly = np.asarray(poly, dtype=float)
    seg = np.hypot(*(np.diff(poly, axis=0)).T)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    fine = np.linspace(0.0, s[-1], max(200, int(s[-1] / (0.1 * h_floor))))
    fp = np.stack([np.interp(fine, s, poly[:, 0]), np.interp(fine, s, poly[:, 1])], axis=1)
    hs = np.maximum(h_of(fp), h_floor)
    # arc length in units of the local spacing
    u = np.concatenate([[0.0], np.cumsum(np.diff(fine) / (0.5 * (hs[1:] + hs[:-1])))])
    n = max(1, int(round(u[-1])))
    ut = np.linspace(0.0, u[-1], n + 1)
    st = np.interp(ut, u, fine)
    return np.stack([np.interp(st, s, poly[:, 0]), np.interp(st, s, poly[:, 1])], axis=1)


# --- the mesh -----------------------------------------------------------------------------------


@dataclass
class Wall:
    """A thin rigid or moving wall inside the air: a polyline with air on both sides.
    `tips` marks which of its two ends lie in the air (a crack tip: the node is not split)."""

    name: str
    points: np.ndarray  # (n, 2) r, z: the polyline after resampling
    tips: tuple[bool, bool] = (False, False)


@dataclass
class Mesh:
    p: np.ndarray  # (N, 2) node coordinates (split nodes repeat their coordinates)
    t: np.ndarray  # (T, 3) triangles, node indices
    region: np.ndarray  # (T,) the region label of each triangle
    walls: dict[str, tuple[np.ndarray, np.ndarray]] = field(default_factory=dict)
    # name -> (side A node indices, side B node indices), along the wall's polyline
    center_z: float = 0.0
    radius: float = 1.0

    @property
    def n(self) -> int:
        return len(self.p)

    def boundary_edges(self) -> np.ndarray:
        """(E, 2) edges used by one triangle only."""
        e = np.sort(np.concatenate([self.t[:, [0, 1]], self.t[:, [1, 2]], self.t[:, [2, 0]]]), 1)
        u, c = np.unique(e, axis=0, return_counts=True)
        return u[c == 1]

    def sphere_edges(self, tol: float = 1e-9) -> np.ndarray:
        e = self.boundary_edges()
        rho = np.hypot(self.p[:, 0], self.p[:, 1] - self.center_z)
        on = np.abs(rho - self.radius) < tol * max(1.0, self.radius) + 1e-9
        return e[on[e[:, 0]] & on[e[:, 1]]]


def _hex_points(bbox, h0):
    (x0, y0), (x1, y1) = bbox
    ys = np.arange(y0, y1 + h0, h0 * np.sqrt(3) / 2)
    xs = np.arange(x0, x1 + h0, h0)
    X, Y = np.meshgrid(xs, ys)
    X[1::2] += h0 / 2
    return np.stack([X.ravel(), Y.ravel()], axis=1)


def distmesh(
    sdf,
    hfun,
    h0: float,
    bbox,
    pfix: np.ndarray,
    seed: int = 0,
    max_iter: int = 400,
    dptol: float = 1e-3,
) -> tuple[np.ndarray, np.ndarray]:
    """Persson & Strang's DistMesh in 2-D (SIAM Review 46(2), 2004, Fig. 2's algorithm):
    returns (points, triangles). sdf < 0 inside; hfun the relative size; pfix fixed points."""
    geps = 1e-3 * h0
    deps = np.sqrt(np.finfo(float).eps) * h0
    ttol, fscale, dt = 0.1, 1.2, 0.2
    g = rng(seed, "timpani-distmesh")
    p = _hex_points(bbox, h0)
    p = p[sdf(p) < geps]
    r0 = 1.0 / hfun(p) ** 2
    p = p[g.random(len(p)) < r0 / r0.max()]
    if len(pfix):
        # drop the free points too close to a fixed one (closer than half its spacing)
        from scipy.spatial import cKDTree

        tree = cKDTree(pfix)
        dist, _ = tree.query(p)
        p = p[dist > 0.5 * hfun(p) * h0]
        p = np.vstack([pfix, p])
    nfix = len(pfix)
    pold = np.full_like(p, np.inf)
    t = None
    for _ in range(max_iter):
        if np.max(np.hypot(*(p - pold).T)) / h0 > ttol:
            pold = p.copy()
            t = Delaunay(p).simplices
            pmid = p[t].mean(axis=1)
            t = t[sdf(pmid) < -geps]
            bars = np.unique(
                np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1), axis=0
            )
        barvec = p[bars[:, 0]] - p[bars[:, 1]]
        L = np.hypot(*barvec.T)
        hbars = hfun(0.5 * (p[bars[:, 0]] + p[bars[:, 1]]))
        L0 = hbars * fscale * np.sqrt((L**2).sum() / (hbars**2).sum())
        F = np.maximum(L0 - L, 0.0)
        Fvec = (F / L)[:, None] * barvec
        Ftot = np.zeros_like(p)
        np.add.at(Ftot, bars[:, 0], Fvec)
        np.add.at(Ftot, bars[:, 1], -Fvec)
        Ftot[:nfix] = 0.0
        p = p + dt * Ftot
        d = sdf(p)
        ix = d > 0
        if ix.any():
            dgx = (sdf(p[ix] + [deps, 0]) - d[ix]) / deps
            dgy = (sdf(p[ix] + [0, deps]) - d[ix]) / deps
            p[ix] -= np.stack([d[ix] * dgx, d[ix] * dgy], axis=1)
        move = np.hypot(*(dt * Ftot[d < -geps]).T)
        if move.size == 0 or move.max() / h0 < dptol:
            break
    p[p[:, 0] < 1e-6 * h0, 0] = 0.0  # the axis' nodes exactly on it (m >= 1 pins them there)
    t = Delaunay(p).simplices
    t = t[sdf(p[t].mean(axis=1)) < -geps]
    # drop degenerate triangles (three points on one wall)
    a = _areas(p, t)
    t = t[np.abs(a) > 1e-12 * h0**2]
    return p, t


def _areas(p, t):
    v1 = p[t[:, 1]] - p[t[:, 0]]
    v2 = p[t[:, 2]] - p[t[:, 0]]
    return 0.5 * (v1[:, 0] * v2[:, 1] - v1[:, 1] * v2[:, 0])


def _index_of(p: np.ndarray, q: np.ndarray, tol: float) -> np.ndarray:
    from scipy.spatial import cKDTree

    d, i = cKDTree(p).query(q)
    if np.any(d > tol):
        raise RuntimeError(f"wall point not in the mesh (off by {d.max():.3g} m)")
    return i


def split(
    p: np.ndarray, t: np.ndarray, walls: list[Wall], side_of, region_of, h_min: float
) -> Mesh:
    """Split each wall's nodes into one node per side. side_of(name, centroids) -> bool array
    (True: side B) classifies the triangles touching a wall; region_of(centroids) labels them."""
    t = t.copy()
    # orient counter-clockwise
    neg = _areas(p, t) < 0
    t[neg] = t[neg][:, [0, 2, 1]]
    cent = p[t].mean(axis=1)
    region = region_of(cent)
    pts = [p]
    n = len(p)
    out_walls = {}
    for w in walls:
        idx = _index_of(p, w.points, 1e-6 * h_min)
        # check the wall's segments are mesh edges
        edges = {
            tuple(sorted(e)) for e in np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
        }
        missing = [
            k for k in range(len(idx) - 1) if tuple(sorted((idx[k], idx[k + 1]))) not in edges
        ]
        if missing:
            raise RuntimeError(f"wall {w.name}: {len(missing)} segments are not mesh edges")
        inner = np.ones(len(idx), dtype=bool)
        if w.tips[0]:
            inner[0] = False
        if w.tips[1]:
            inner[-1] = False
        on_b = side_of(w.name, cent)
        new = np.arange(n, n + inner.sum())
        mapping = dict(zip(idx[inner].tolist(), new.tolist(), strict=True))
        pts.append(p[idx[inner]])
        n += inner.sum()
        # triangles on side B that use a split node take the copy
        tb = np.nonzero(on_b)[0]
        for j in tb:
            for c in range(3):
                v = t[j, c]
                if v in mapping:
                    t[j, c] = mapping[v]
        b_nodes = idx.copy()
        b_nodes[inner] = new
        out_walls[w.name] = (idx, b_nodes)
    return Mesh(np.vstack(pts), t, region, out_walls)


# --- finite elements ----------------------------------------------------------------------------

# Dunavant's degree-5 rule on the reference triangle (7 points; weights sum to 1).
_D5_A = np.array(
    [
        [1 / 3, 1 / 3, 1 / 3],
        [0.059715871789770, 0.470142064105115, 0.470142064105115],
        [0.470142064105115, 0.059715871789770, 0.470142064105115],
        [0.470142064105115, 0.470142064105115, 0.059715871789770],
        [0.797426985353087, 0.101286507323456, 0.101286507323456],
        [0.101286507323456, 0.797426985353087, 0.101286507323456],
        [0.101286507323456, 0.101286507323456, 0.797426985353087],
    ]
)
_D5_W = np.array([0.225] + [0.132394152788506] * 3 + [0.125939180544827] * 3)


@dataclass
class Matrices:
    K: sparse.csr_matrix  # int grad.grad r + int (m/r)^2 r   (no k^2)
    M: sparse.csr_matrix  # int p q r
    free: np.ndarray  # the unknowns kept (m >= 1: off the axis)


def assemble(mesh: Mesh, m: int) -> Matrices:
    p, t = mesh.p, mesh.t
    x = p[t]  # (T, 3, 2)
    A = _areas(p, t)
    # gradients of the linear shape functions
    r1, r2, r3 = x[:, 0], x[:, 1], x[:, 2]
    b = np.stack([r2[:, 1] - r3[:, 1], r3[:, 1] - r1[:, 1], r1[:, 1] - r2[:, 1]], 1) / (
        2 * A[:, None]
    )
    c = np.stack([r3[:, 0] - r2[:, 0], r1[:, 0] - r3[:, 0], r2[:, 0] - r1[:, 0]], 1) / (
        2 * A[:, None]
    )
    rq = _D5_A @ x[:, :, 0].T  # (7, T): r at the quadrature points
    r_mean = (_D5_W[:, None] * rq).sum(0)  # int r dA / A (exact for linear r)
    ke = (b[:, :, None] * b[:, None, :] + c[:, :, None] * c[:, None, :]) * (A * r_mean)[
        :, None, None
    ]
    NN = _D5_A[:, :, None] * _D5_A[:, None, :]  # (7, 3, 3)
    me = np.einsum("q,qT,qij->Tij", _D5_W, rq, NN) * A[:, None, None]
    if m:
        ke = ke + m**2 * np.einsum("q,qT,qij->Tij", _D5_W, 1.0 / rq, NN) * A[:, None, None]
    rows = np.repeat(t, 3, axis=1).ravel()
    cols = np.tile(t, (1, 3)).ravel()
    n = mesh.n
    K = sparse.csr_matrix((ke.ravel(), (rows, cols)), shape=(n, n))
    M = sparse.csr_matrix((me.ravel(), (rows, cols)), shape=(n, n))
    free = np.arange(n) if m == 0 else np.nonzero(p[:, 0] > 1e-12)[0]
    return Matrices(K, M, free)


# --- the sphere ---------------------------------------------------------------------------------


def legendre_y(l_max: int, m: int, theta: np.ndarray) -> np.ndarray:
    """(l_max - m + 1, len(theta)) orthonormal Y_l(theta) for l = m..l_max:
    int Y_l Y_l' sin theta dtheta = delta (sqrt(2 pi) Y_lm(theta, 0))."""
    ls = np.arange(m, l_max + 1)
    y = sph_harm_y(ls[:, None], m, theta[None, :], 0.0)
    return np.sqrt(2 * np.pi) * y.real


def hankel2(deg, x, derivative: bool = False):
    """The spherical Hankel function of the second kind (outgoing for e^{+j w t})."""
    jn = spherical_jn(deg, x, derivative=derivative)
    return jn - 1j * spherical_yn(deg, x, derivative=derivative)


@dataclass
class Sphere:
    """The sphere's projections b_l over its edges, per order m."""

    nodes: np.ndarray  # (nb,) the mesh's sphere nodes
    b: np.ndarray  # (L, nb)
    ls: np.ndarray  # (L,)
    radius: float

    def gamma(self, k: complex) -> np.ndarray:
        kr = k * self.radius
        return k * hankel2(self.ls, kr, True) / hankel2(self.ls, kr)

    def G(self, k: complex) -> np.ndarray:
        """(nb, nb) the boundary term's matrix."""
        g = self.gamma(k)
        return (self.b.T * g) @ self.b / self.radius**2

    def far(self, p_nodes: np.ndarray, k: complex, theta: np.ndarray, m: int) -> np.ndarray:
        """rho e^{j k rho} p(theta) for the sphere-node pressures p_nodes."""
        c = self.b @ p_nodes / self.radius**2
        y = legendre_y(int(self.ls[-1]), m, theta)
        coef = c * (1j) ** (self.ls + 1) / (k * hankel2(self.ls, k * self.radius))
        return coef @ y

    def at(
        self, p_nodes: np.ndarray, k: complex, rho: float, theta: np.ndarray, m: int
    ) -> np.ndarray:
        """p(rho, theta) outside the sphere, exactly (the outgoing expansion, no far-field
        approximation)."""
        c = self.b @ p_nodes / self.radius**2
        y = legendre_y(int(self.ls[-1]), m, np.atleast_1d(theta))
        coef = c * hankel2(self.ls, k * rho) / hankel2(self.ls, k * self.radius)
        return coef @ y


def sphere(mesh: Mesh, m: int, l_max: int, order: int = 6) -> Sphere:
    e = mesh.sphere_edges()
    nodes = np.unique(e)
    pos = {v: i for i, v in enumerate(nodes)}
    xg, wg = np.polynomial.legendre.leggauss(order)
    s = 0.5 * (xg + 1)
    ls = np.arange(m, l_max + 1)
    b = np.zeros((len(ls), len(nodes)))
    p0, p1 = mesh.p[e[:, 0]], mesh.p[e[:, 1]]
    L = np.hypot(*(p1 - p0).T)
    for si, wi in zip(s, wg, strict=True):
        q = p0 + si * (p1 - p0)  # (E, 2)
        th = np.arctan2(q[:, 0], q[:, 1] - mesh.center_z)  # theta from +z
        y = legendre_y(l_max, m, th)  # (L, E)
        w = 0.5 * wi * L * q[:, 0]  # r ds
        for col, shape in ((0, 1 - si), (1, si)):
            np.add.at(b.T, np.array([pos[v] for v in e[:, col]]), (y * (w * shape)).T)
    return Sphere(nodes, b, ls, mesh.radius)


# --- a wall's coupling to a function along it ---------------------------------------------------


def wall_projection(mesh: Mesh, nodes: np.ndarray, fun, order: int = 8) -> np.ndarray:
    """(K, n) int f_k N_i r ds along the wall through `nodes` (in order); fun(points) -> (K, P)."""
    xg, wg = np.polynomial.legendre.leggauss(order)
    s = 0.5 * (xg + 1)
    p0, p1 = mesh.p[nodes[:-1]], mesh.p[nodes[1:]]
    L = np.hypot(*(p1 - p0).T)
    out = None
    for si, wi in zip(s, wg, strict=True):
        q = p0 + si * (p1 - p0)
        f = fun(q)  # (K, S)
        if out is None:
            out = np.zeros((f.shape[0], mesh.n))
        w = 0.5 * wi * L * q[:, 0]
        np.add.at(out.T, nodes[:-1], (f * (w * (1 - si))).T)
        np.add.at(out.T, nodes[1:], (f * (w * si)).T)
    return out
