"""The double reed's blade as a shell (docs/woodwind/BASSOON_DEEP_REED_PLAN.md tier 1, D1; the spec
is docs/fable/REED_LAB_DESIGN.md sections 2.2-2.5).

One blade of a symmetric double reed, its two halves mirrored in the mid-plane z = 0 (the slit's
plane). A shallow (Marguerre) shell, linear: in-plane displacements u, v and the deflection w (+
away from the mid-plane, opening) over the blade's outline in plan, x from the tip (0) to the wire
(L), y across, |y| <= b(x). The rest shape: the inner face at z_i = a(x) (1 - (y / b)^2) (the slit a
parabola across, Grothe 2014 Eq. 4.1), the mid-surface at z0 = z_i + t / 2. The material is
orthotropic in plan (along the grain x, across y), plane stress.

- strains: eps_x = u_x + z0_x w_x, eps_y = v_y + z0_y w_y, gam = u_y + v_x + z0_x w_y + z0_y w_x;
curvatures (w_xx, w_yy, 2 w_xy); energy 1/2 int [t eps' Q eps + t^3 / 12 kap' Q kap] dA. - elements:
Morley's triangle for w (the corners' w and the edges' mid normal slopes; quadratic, constant
curvature; nonconforming, passes the patch test), the six-node triangle for u, v (its mid-edge nodes
at the same places), the coupling at 3 Gauss points, mass at 6. - the grid: a structured map of the
outline (x = xi, y = eta b(xi)), each quad split in two with alternating diagonals. - boundaries
(``Shell.fixed``): 'wire' clamped (w, slope, u, v = 0 at x = L); 'rails' w = 0 at |y| = b (the
blades' edges bear on each other on the mid-plane; rotation and in-plane slip free; ``rails_hold``:
v = 0 there too); the tip free.

Outputs are linear functionals of the dof vector: the tip's slit area (both blades), the volume the
blades sweep, w at the tip's centre. SI throughout."""

from __future__ import annotations

import csv
import dataclasses
import math
from functools import cached_property
from pathlib import Path

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

ROOT = Path(__file__).resolve().parents[3]
EWELL_TABLES = ROOT / "data/datasheets/ewell_2002_tables.csv"
EWELL_REEDS = ROOT / "data/datasheets/ewell_2002_reeds.csv"
# Ewell's five columns across the width (1, 5 the edges, 3 the centre line): their places are not
# printed (provisional: model knowledge, REED_LAB_DESIGN.md 2.2: 0, 1/2 and 1 of the half width).
EWELL_COL_ETA = (-1.0, -0.5, 0.0, 0.5, 1.0)

# Gauss rules on a triangle (area coordinates, weights summing to 1): degree 2 and degree 4
# (Dunavant 1985).
_G3 = (
    np.array([[2 / 3, 1 / 6, 1 / 6], [1 / 6, 2 / 3, 1 / 6], [1 / 6, 1 / 6, 2 / 3]]),
    np.full(3, 1 / 3),
)
_A6, _B6 = 0.445948490915965, 0.091576213509771
_G6 = (
    np.array(
        [
            [_A6, _A6, 1 - 2 * _A6],
            [_A6, 1 - 2 * _A6, _A6],
            [1 - 2 * _A6, _A6, _A6],
            [_B6, _B6, 1 - 2 * _B6],
            [_B6, 1 - 2 * _B6, _B6],
            [1 - 2 * _B6, _B6, _B6],
        ]
    ),
    np.array([0.223381589678011] * 3 + [0.109951743655322] * 3),
)
_EDGES = ((0, 1), (1, 2), (2, 0))


def ewell_fields(reeds: tuple[int, ...] | None = None) -> dict:
    """Ewell & Williams 2002, averaged over the reeds named (all eight: None) and both blades:
    'x_m' (15 stations from the tip), 'thick_m' (stations x 5 columns; printed values read as
    0.01 mm, data/datasheets/ewell_2002.provenance.yaml), 'ap_x_m', 'ap_m' (the printed aperture at
    each station, the full height), 'blade_m', 'tip_w_m', 'collar_w_m' (the reeds' means)."""
    th: dict[tuple[float, int], list[float]] = {}
    ap: dict[float, list[float]] = {}
    with EWELL_TABLES.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if reeds is not None and int(r["reed"]) not in reeds:
                continue
            x = float(r["x_mm"])
            if r["kind"].startswith("thickness"):
                th.setdefault((x, int(r["col"])), []).append(float(r["value"]) * 1e-5)
            elif r["kind"] == "aperture":
                ap.setdefault(x, []).append(float(r["value"]) * 1e-3)
    xs = sorted({k[0] for k in th})
    thick = np.array([[np.mean(th[(x, c)]) for c in range(1, 6)] for x in xs])
    axs = sorted(ap)
    out = {
        "x_m": np.array(xs) * 1e-3,
        "thick_m": thick,
        "ap_x_m": np.array(axs) * 1e-3,
        "ap_m": np.array([np.mean(ap[x]) for x in axs]),
    }
    rows = []
    with EWELL_REEDS.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if reeds is None or int(r["reed"]) in reeds:
                rows.append(r)
    for key, col in (
        ("blade_m", "blade_mm"),
        ("tip_w_m", "tip_w_mm"),
        ("collar_w_m", "collar_w_mm"),
    ):
        out[key] = float(np.mean([float(r[col]) for r in rows])) * 1e-3
    return out


@dataclasses.dataclass(frozen=True)
class Blade:
    """A blade's geometry and material. The thickness field is Ewell's (``ewell_fields``) x
    ``thick_scale``; the inner face's rise a(x) is Ewell's half aperture offset so that it is
    ``a_tip_m`` at the tip (the maker's tip opening; the tube's shape behind kept); the width runs
    linearly from ``tip_w_m`` to ``wire_w_m``."""

    length_m: float
    tip_w_m: float
    wire_w_m: float
    a_tip_m: float
    e_long_pa: float
    e_ratio: float  # E across / E along
    rho: float
    nu_lt: float = 0.3  # provisional: model knowledge (REED_LAB_DESIGN.md 2.2: 0.2-0.3)
    g_ratio: float = (
        0.0  # G / E along; 0: sqrt(E_L E_T) / (2 (1 + nu)) (provisional: model knowledge)
    )
    thick_scale: float = 1.0
    reeds: tuple[int, ...] | None = None
    thick_const_m: float = 0.0  # > 0: a uniform thickness in place of Ewell's (tests)

    @cached_property
    def ewell(self) -> dict:
        return ewell_fields(self.reeds)

    def half_width(self, x: np.ndarray) -> np.ndarray:
        return 0.5 * (self.tip_w_m + (self.wire_w_m - self.tip_w_m) * np.asarray(x) / self.length_m)

    def rise(self, x: np.ndarray) -> np.ndarray:
        """a(x), the inner face's height above the mid-plane on the centre line."""
        e = self.ewell
        half = 0.5 * e["ap_m"]
        # the tip: extrapolated linearly from the first two stations
        x0, x1 = e["ap_x_m"][:2]
        a0 = half[0] - (half[1] - half[0]) * x0 / (x1 - x0)
        xs = np.concatenate([[0.0], e["ap_x_m"]])
        hs = np.concatenate([[a0], half])
        return np.interp(np.asarray(x), xs, hs) - a0 + self.a_tip_m

    def thickness(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        x = np.atleast_1d(np.asarray(x, float))
        if self.thick_const_m > 0:
            return np.full(x.size, self.thick_const_m)
        e = self.ewell
        eta = np.clip(np.atleast_1d(np.asarray(y, float)) / self.half_width(x), -1, 1)
        cols = np.array([np.interp(x, e["x_m"], e["thick_m"][:, c]) for c in range(5)])
        out = np.array([np.interp(eta[i], EWELL_COL_ETA, cols[:, i]) for i in range(x.size)])
        return out * self.thick_scale

    def z_inner(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        b = self.half_width(x)
        return self.rise(x) * (1 - (np.asarray(y) / b) ** 2)

    def z_mid(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        return self.z_inner(x, y) + 0.5 * self.thickness(x, y)

    def q_matrix(self) -> np.ndarray:
        el = self.e_long_pa
        et = el * self.e_ratio
        nu_tl = self.nu_lt * et / el
        d = 1 - self.nu_lt * nu_tl
        g = el * self.g_ratio if self.g_ratio > 0 else math.sqrt(el * et) / (2 * (1 + self.nu_lt))
        return np.array(
            [[el / d, self.nu_lt * et / d, 0], [self.nu_lt * et / d, et / d, 0], [0, 0, g]]
        )

    def slit_area_rest(self) -> float:
        """Both blades' inner faces at the tip: the lens 8 a b / 3."""
        return 8 * float(self.rise(0.0)) * float(self.half_width(0.0)) / 3


@dataclasses.dataclass
class Shell:
    """The blade meshed and assembled. ``nx`` x ``ny`` vertices (ny odd: a centre line)."""

    blade: Blade
    nx: int = 53
    ny: int = 29
    rails_hold: bool = False
    flat: bool = False  # the rest shape flat (a plate; tests)
    fixed_edges: tuple[str, ...] = ("wire", "rails")

    def __post_init__(self):
        self._mesh()
        self._assemble()

    # ----------------------------------------------------------------- mesh
    def _mesh(self):
        bl = self.blade
        xi = np.linspace(0, bl.length_m, self.nx)
        eta = np.linspace(-1, 1, self.ny)
        X, E = np.meshgrid(xi, eta, indexing="ij")
        Y = E * bl.half_width(X)
        self.pts = np.column_stack([X.ravel(), Y.ravel()])
        self.vx_i = np.repeat(np.arange(self.nx), self.ny)  # the vertex's grid indices
        self.vx_j = np.tile(np.arange(self.ny), self.nx)
        vid = np.arange(self.nx * self.ny).reshape(self.nx, self.ny)
        tris = []
        for i in range(self.nx - 1):
            for j in range(self.ny - 1):
                a, b_, c, d = vid[i, j], vid[i + 1, j], vid[i + 1, j + 1], vid[i, j + 1]
                if (i + j) % 2 == 0:
                    tris += [(a, b_, c), (a, c, d)]
                else:
                    tris += [(a, b_, d), (b_, c, d)]
        tris = np.array(tris)
        # counter-clockwise
        p = self.pts
        cross = (p[tris[:, 1], 0] - p[tris[:, 0], 0]) * (p[tris[:, 2], 1] - p[tris[:, 0], 1]) - (
            p[tris[:, 1], 1] - p[tris[:, 0], 1]
        ) * (p[tris[:, 2], 0] - p[tris[:, 0], 0])
        tris[cross < 0] = tris[cross < 0][:, [0, 2, 1]]
        self.tris = tris
        edges: dict[tuple[int, int], int] = {}
        tri_e = np.zeros((len(tris), 3), int)
        for t, tri in enumerate(tris):
            for k, (i0, i1) in enumerate(_EDGES):
                key = (min(tri[i0], tri[i1]), max(tri[i0], tri[i1]))
                if key not in edges:
                    edges[key] = len(edges)
                tri_e[t, k] = edges[key]
        self.edges = np.array(sorted(edges, key=edges.get))
        self.tri_e = tri_e
        self.nv = len(self.pts)
        self.ne = len(self.edges)
        self.n1 = self.nv + self.ne
        self.ndof = 3 * self.n1

    # ------------------------------------------------------------ elements
    def _z0_grad(self, x: float, y: float) -> tuple[float, float]:
        if self.flat:
            return 0.0, 0.0
        h = 1e-6
        f = self.blade.z_mid
        zx = (f(x + h, y) - f(x - h, y))[0] / (2 * h) if x > h else (f(x + h, y) - f(x, y))[0] / h
        zy = (f(x, y + h) - f(x, y - h))[0] / (2 * h)
        return float(zx), float(zy)

    def _morley(self, tri: np.ndarray, te: np.ndarray):
        """C (6 x 6): monomial coefficients from the dofs; the scale and centre of the local
        coordinates."""
        p = self.pts[tri]
        c0 = p.mean(axis=0)
        e1, e2 = p[1] - p[0], p[2] - p[0]
        area = 0.5 * abs(e1[0] * e2[1] - e1[1] * e2[0])
        h = math.sqrt(area)
        q = (p - c0) / h
        A = np.zeros((6, 6))
        for i in range(3):
            x, y = q[i]
            A[i] = [1, x, y, x * x, x * y, y * y]
        for k, (i0, i1) in enumerate(_EDGES):
            ga, gb = self.edges[te[k]]
            tv = self.pts[gb] - self.pts[ga]
            n = np.array([tv[1], -tv[0]]) / np.linalg.norm(tv)
            x, y = 0.5 * (q[i0] + q[i1])
            A[3 + k] = np.array(
                [0, n[0], n[1], 2 * x * n[0], y * n[0] + x * n[1], 2 * y * n[1]]
            ) * (1 / h)
        return np.linalg.inv(A), c0, h, area

    @staticmethod
    def _t6(L: np.ndarray, dL: np.ndarray):
        """The six-node triangle's shape functions and their x, y derivatives at area coords L."""
        N = np.array(
            [
                L[0] * (2 * L[0] - 1),
                L[1] * (2 * L[1] - 1),
                L[2] * (2 * L[2] - 1),
                4 * L[0] * L[1],
                4 * L[1] * L[2],
                4 * L[2] * L[0],
            ]
        )
        dN = np.array(
            [
                (4 * L[0] - 1) * dL[0],
                (4 * L[1] - 1) * dL[1],
                (4 * L[2] - 1) * dL[2],
                4 * (L[0] * dL[1] + L[1] * dL[0]),
                4 * (L[1] * dL[2] + L[2] * dL[1]),
                4 * (L[2] * dL[0] + L[0] * dL[2]),
            ]
        )
        return N, dN  # dN: 6 x 2

    def _assemble(self):
        bl = self.blade
        Q = bl.q_matrix()
        rows, cols, kv, mv = [], [], [], []
        self._elem = []
        for t, tri in enumerate(self.tris):
            te = self.tri_e[t]
            C, c0, h, area = self._morley(tri, te)
            p = self.pts[tri]
            # area coordinate gradients
            dL = np.zeros((3, 2))
            for i in range(3):
                j, k = (i + 1) % 3, (i + 2) % 3
                dL[i] = [p[j, 1] - p[k, 1], p[k, 0] - p[j, 0]]
            dL /= 2 * area

            def wbasis(x, y, C=C, c0=c0, h=h):
                xs, ys = (x - c0[0]) / h, (y - c0[1]) / h
                N = np.array([1, xs, ys, xs * xs, xs * ys, ys * ys]) @ C
                G = np.array([[0, 1, 0, 2 * xs, ys, 0], [0, 0, 1, 0, xs, 2 * ys]]) @ C / h
                return N, G

            Bk = (
                np.array([[0, 0, 0, 2, 0, 0], [0, 0, 0, 0, 0, 2], [0, 0, 0, 0, 2, 0]]) @ C / (h * h)
            )
            tc = float(bl.thickness(c0[0], c0[1])[0])
            K = np.zeros((18, 18))
            M = np.zeros((18, 18))
            K[:6, :6] = area * Bk.T @ (tc**3 / 12 * Q) @ Bk
            for Lg, wg in zip(*_G3, strict=True):
                x, y = Lg @ p
                tg = float(bl.thickness(x, y)[0])
                _, G = wbasis(x, y)
                zx, zy = self._z0_grad(x, y)
                Z = np.array([[zx, 0], [0, zy], [zy, zx]])
                _, dN = self._t6(Lg, dL)
                B = np.zeros((3, 18))
                B[:, :6] = Z @ G
                B[0, 6:12] = dN[:, 0]
                B[2, 6:12] = dN[:, 1]
                B[1, 12:18] = dN[:, 1]
                B[2, 12:18] = dN[:, 0]
                K += wg * area * B.T @ (tg * Q) @ B
            for Lg, wg in zip(*_G6, strict=True):
                x, y = Lg @ p
                tg = float(bl.thickness(x, y)[0])
                Nw, _ = wbasis(x, y)
                N6, _ = self._t6(Lg, dL)
                m = wg * area * bl.rho * tg
                M[:6, :6] += m * np.outer(Nw, Nw)
                M[6:12, 6:12] += m * np.outer(N6, N6)
                M[12:18, 12:18] += m * np.outer(N6, N6)
            loc = np.concatenate([tri, self.nv + te])
            dof = np.concatenate([loc, self.n1 + loc, 2 * self.n1 + loc])
            rr, cc = np.meshgrid(dof, dof, indexing="ij")
            rows.append(rr.ravel())
            cols.append(cc.ravel())
            kv.append(K.ravel())
            mv.append(M.ravel())
            self._elem.append((loc, wbasis, area, p))
        r, c = np.concatenate(rows), np.concatenate(cols)
        self.K = sp.csr_matrix((np.concatenate(kv), (r, c)), shape=(self.ndof, self.ndof))
        self.M = sp.csr_matrix((np.concatenate(mv), (r, c)), shape=(self.ndof, self.ndof))
        self._constraints()

    # -------------------------------------------------------- boundaries
    def _constraints(self):
        fixed = np.zeros(self.ndof, bool)
        L = self.blade.length_m
        on_wire_v = np.isclose(self.pts[:, 0], L)
        on_rail_v = (self.vx_j == 0) | (self.vx_j == self.ny - 1)
        ea, eb = self.edges[:, 0], self.edges[:, 1]
        on_wire_e = on_wire_v[ea] & on_wire_v[eb]
        on_rail_e = on_rail_v[ea] & on_rail_v[eb] & (self.vx_j[ea] == self.vx_j[eb])
        n1, nv = self.n1, self.nv
        if "wire" in self.fixed_edges:
            fixed[np.flatnonzero(on_wire_v)] = True
            fixed[nv + np.flatnonzero(on_wire_e)] = True
            for off in (n1, 2 * n1):
                fixed[off + np.flatnonzero(on_wire_v)] = True
                fixed[off + nv + np.flatnonzero(on_wire_e)] = True
        if "rails" in self.fixed_edges:
            fixed[np.flatnonzero(on_rail_v)] = True
            if self.rails_hold:
                fixed[2 * n1 + np.flatnonzero(on_rail_v)] = True
                fixed[2 * n1 + nv + np.flatnonzero(on_rail_e)] = True
        if "wire_ss" in self.fixed_edges:  # simply supported (tests)
            fixed[np.flatnonzero(on_wire_v)] = True
        if "tip" in self.fixed_edges:  # simply supported (tests)
            on_tip = np.isclose(self.pts[:, 0], 0.0)
            fixed[np.flatnonzero(on_tip)] = True
        if self.flat:  # a flat plate's membrane is uncoupled: hold it, keep the bending
            fixed[n1:] = True
        self.free = np.flatnonzero(~fixed)
        self.Kr = self.K[self.free][:, self.free].tocsc()
        self.Mr = self.M[self.free][:, self.free].tocsc()

    # ----------------------------------------------------- functionals
    def pressure_load(self, weight=None) -> np.ndarray:
        """The load vector of a unit pressure on the outer face pushing toward the mid-plane (-w),
        times ``weight(x, y)`` (None: 1 everywhere)."""
        f = np.zeros(self.ndof)
        for loc, wbasis, area, p in self._elem:
            for Lg, wg in zip(*_G6, strict=True):
                x, y = Lg @ p
                s = 1.0 if weight is None else float(weight(x, y))
                if s == 0.0:
                    continue
                Nw, _ = wbasis(x, y)
                f[loc] -= wg * area * s * Nw
        return f

    @cached_property
    def area_functional(self) -> np.ndarray:
        """a with the tip's slit area = slit_area_rest + a . d (both blades: 2 int w dy at
        x = 0)."""
        a = np.zeros(self.ndof)
        gl, gw = np.polynomial.legendre.leggauss(3)
        tip = np.isclose(self.pts[:, 0], 0.0)
        for loc, wbasis, _area, p in self._elem:
            on = tip[loc[:3]]
            if on.sum() != 2:
                continue
            q = p[on]
            ln = np.linalg.norm(q[1] - q[0])
            for s, wt in zip(gl, gw, strict=True):
                x, y = 0.5 * (q[0] + q[1]) + 0.5 * s * (q[1] - q[0])
                Nw, _ = wbasis(x, y)
                a[loc] += 2 * 0.5 * wt * ln * Nw
        return a

    @cached_property
    def volume_functional(self) -> np.ndarray:
        """The volume both blades sweep outward (2 int w dA)."""
        v = np.zeros(self.ndof)
        for loc, wbasis, area, p in self._elem:
            for Lg, wg in zip(*_G6, strict=True):
                x, y = Lg @ p
                Nw, _ = wbasis(x, y)
                v[loc] += 2 * wg * area * Nw
        return v

    @cached_property
    def tip_centre(self) -> int:
        return int(np.flatnonzero((self.vx_i == 0) & (self.vx_j == self.ny // 2))[0])

    # ---------------------------------------------------------- solves
    def static(self, f: np.ndarray) -> np.ndarray:
        d = np.zeros(self.ndof)
        d[self.free] = spla.spsolve(self.Kr, f[self.free])
        return d

    @cached_property
    def rest_gap_half(self) -> np.ndarray:
        """Each vertex's inner face above the mid-plane at rest (w may fall to -this)."""
        return (
            self.blade.z_inner(self.pts[:, 0], self.pts[:, 1])
            if not self.flat
            else np.zeros(self.nv)
        )

    def static_contact(
        self, f: np.ndarray, active: np.ndarray | None = None, max_iter: int = 60
    ) -> tuple[np.ndarray, np.ndarray]:
        """K d = f with the blades unable to pass the mid-plane (w_i >= -z_inner_i at the free
        vertices): a primal-dual active set (the active vertices held on the mid-plane; dropped when
        their reaction pulls, added when they pass). Returns d and the active set (vertex mask)."""
        floor = -self.rest_gap_half
        freev = np.zeros(self.nv, bool)
        freev[self.free[self.free < self.nv]] = True
        act = np.zeros(self.nv, bool) if active is None else active.copy()
        act &= freev
        for _ in range(max_iter):
            fixed_dofs = np.flatnonzero(act)
            keep = np.setdiff1d(self.free, fixed_dofs, assume_unique=False)
            d = np.zeros(self.ndof)
            d[fixed_dofs] = floor[fixed_dofs]
            rhs = f[keep] - self.K[keep][:, fixed_dofs] @ d[fixed_dofs]
            d[keep] = spla.spsolve(self.K[keep][:, keep].tocsc(), rhs)
            react = (self.K @ d - f)[: self.nv]  # > 0: the mid-plane pushes the blade outward
            new = act.copy()
            new[act & (react < 0)] = False
            new[freev & ~act & (d[: self.nv] < floor - 1e-12)] = True
            if np.array_equal(new, act):
                return d, act
            act = new
        raise RuntimeError("the contact did not settle")

    def modes(self, k: int = 12) -> tuple[np.ndarray, np.ndarray]:
        """The lowest k modes: frequencies (Hz) and mass-normalised shapes (ndof x k)."""
        vals, vecs = spla.eigsh(self.Kr, k=k, M=self.Mr, sigma=0.0, which="LM")
        order = np.argsort(vals)
        vals, vecs = vals[order], vecs[:, order]
        full = np.zeros((self.ndof, k))
        full[self.free] = vecs
        return np.sqrt(np.maximum(vals, 0)) / (2 * math.pi), full

    def response(
        self, f: np.ndarray, out: np.ndarray, freqs_hz: np.ndarray, eta: float, k: int = 40
    ) -> np.ndarray:
        """out . d per unit load f against frequency, by modal superposition with a loss factor
        eta (complex stiffness), the static remainder of the modes left out added back."""
        fr, phi = self.modes(k)
        w2 = (2 * math.pi * fr) ** 2
        a = out @ phi
        b = phi.T @ f
        static_all = out @ self.static(f)
        static_modal = np.sum(a * b / w2)
        om2 = (2 * math.pi * np.asarray(freqs_hz)) ** 2
        h = np.array([np.sum(a * b / (w2 * (1 + 1j * eta) - o)) for o in om2])
        return h + (static_all - static_modal)
