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

The two blades' motion splits into the symmetric part (the blades mirror each other: the slit
opens and closes; the rails stay on the mid-plane) and the antisymmetric part (``anti``: both
blades move the same way, the assembly bends; Grothe 2014 Fig. 4.19 (a)'s shift). In the latter
the rails' w is free; ``rails_tie``: the blades' edges don't slip on each other (u = v = 0 at the
rails, an odd in-plane field on a tied seam), else they slip freely. The contact acts on the
symmetric part alone (the gap is twice its rest half plus the symmetric w).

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
    # > 0: the rise linear from a_tip_m at this slope (Grothe 2014 p. 62's reed: the channel's
    # height linear from the tip to the first wire) in place of Ewell's aperture profile
    rise_slope: float = 0.0
    # The seam (> 0): how the side edges meet. Over a band of width seam_m inside each rail the
    # inner face rises from the rail at the small slope seam_slope (the blades' edges meeting
    # nearly flat, a V that a small rotation closes), the parabola inside it reaching the centre's
    # rise; 0: the parabola to the rail (its V of slope 2 a / b).
    seam_m: float = 0.0
    seam_slope: float = 0.0
    # the band's profile: z = seam_slope seam_m (d / seam_m)^seam_power at d from the rail (1: a
    # straight V; 2: tangent to the mid-plane at the rail, the contact spreading continuously)
    seam_power: float = 1.0
    # the thickness field read at -y (the other blade of a twisted pair: Ewell's columns read from
    # each blade's own outside, so the two blades are thick on opposite sides; ``unequal_pair``)
    mirror: bool = False

    @cached_property
    def ewell(self) -> dict:
        return ewell_fields(self.reeds)

    def half_width(self, x: np.ndarray) -> np.ndarray:
        return 0.5 * (self.tip_w_m + (self.wire_w_m - self.tip_w_m) * np.asarray(x) / self.length_m)

    def rise(self, x: np.ndarray) -> np.ndarray:
        """a(x), the inner face's height above the mid-plane on the centre line."""
        if self.rise_slope > 0:
            return self.a_tip_m + self.rise_slope * np.asarray(x, float)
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
        y = -np.asarray(y, float) if self.mirror else y
        eta = np.clip(np.atleast_1d(np.asarray(y, float)) / self.half_width(x), -1, 1)
        cols = np.array([np.interp(x, e["x_m"], e["thick_m"][:, c]) for c in range(5)])
        out = np.array([np.interp(eta[i], EWELL_COL_ETA, cols[:, i]) for i in range(x.size)])
        return out * self.thick_scale

    def z_inner(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        b = self.half_width(x)
        if self.seam_m <= 0:
            return self.rise(x) * (1 - (np.asarray(y) / b) ** 2)
        a = self.rise(x)
        e = self.seam_m
        ay = np.abs(np.asarray(y, float))
        z_e = self.seam_slope * e  # the band's inner edge
        inner = z_e + (a - z_e) * (1 - (ay / (b - e)) ** 2)
        band = z_e * (np.maximum(b - ay, 0.0) / e) ** self.seam_power
        return np.where(ay <= b - e, inner, band)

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


@dataclasses.dataclass(frozen=True)
class Lip:
    """A lip on one blade: a cylinder across the blade (its axis along y at ``x_l_m`` from the
    tip, radius ``radius_m``) over a Winkler cushion of modulus ``k_pa_m`` (pressure per
    compression). ``side`` +1: the lower blade (w_L = w_sym + w_anti), -1: the upper one."""

    x_l_m: float
    radius_m: float
    k_pa_m: float
    side: int = 1


@dataclasses.dataclass
class Shell:
    """The blade meshed and assembled. ``nx`` x ``ny`` vertices (ny odd: a centre line)."""

    blade: Blade
    nx: int = 53
    ny: int = 29
    rails_hold: bool = False
    flat: bool = False  # the rest shape flat (a plate; tests)
    fixed_edges: tuple[str, ...] = ("wire", "rails")
    anti: bool = False  # the antisymmetric part (both blades moving together)
    rails_tie: bool = True  # anti: the seams don't slip
    seam_rows: int = 2  # with a seam: the grid's intervals across each seam band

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
        if bl.seam_m > 0:
            # rows at fixed distances from each rail across the band, the rest even inside it
            nb = self.seam_rows
            ni = self.ny - 1 - 2 * nb
            if ni < 2 or ni % 2:
                raise ValueError("ny - 1 - 2 seam_rows must be even and >= 2")
            b = bl.half_width(X[:, 0])[:, None]
            e = bl.seam_m
            inner = np.linspace(-1, 1, ni + 1)[None, :] * (b - e)
            d = np.linspace(e, 0, nb + 1)[None, 1:]  # distances from the rail, toward it
            Y = np.hstack([-(b - d[:, ::-1]), inner, b - d])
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
        rows, cols, kv, mv, kb = [], [], [], [], []
        self._elem = []
        gp_dof, gp_b, gp_g, gp_c = [], [], [], []  # the membrane's Gauss points (nonlinear)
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
            kb.append(K.ravel().copy())
            loc = np.concatenate([tri, self.nv + te])
            dof = np.concatenate([loc, self.n1 + loc, 2 * self.n1 + loc])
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
                gp_dof.append(dof)
                gp_b.append(B)
                Gf = np.zeros((2, 18))
                Gf[:, :6] = G
                gp_g.append(Gf)
                gp_c.append(wg * area * tg)
            for Lg, wg in zip(*_G6, strict=True):
                x, y = Lg @ p
                tg = float(bl.thickness(x, y)[0])
                Nw, _ = wbasis(x, y)
                N6, _ = self._t6(Lg, dL)
                m = wg * area * bl.rho * tg
                M[:6, :6] += m * np.outer(Nw, Nw)
                M[6:12, 6:12] += m * np.outer(N6, N6)
                M[12:18, 12:18] += m * np.outer(N6, N6)
            rr, cc = np.meshgrid(dof, dof, indexing="ij")
            rows.append(rr.ravel())
            cols.append(cc.ravel())
            kv.append(K.ravel())
            mv.append(M.ravel())
            self._elem.append((loc, wbasis, area, p))
        r, c = np.concatenate(rows), np.concatenate(cols)
        self.K = sp.csr_matrix((np.concatenate(kv), (r, c)), shape=(self.ndof, self.ndof))
        self.M = sp.csr_matrix((np.concatenate(mv), (r, c)), shape=(self.ndof, self.ndof))
        self.K_bend = sp.csr_matrix((np.concatenate(kb), (r, c)), shape=(self.ndof, self.ndof))
        self._gp_dof = np.array(gp_dof)
        self._gp_b = np.array(gp_b)
        self._gp_g = np.array(gp_g)
        self._gp_c = np.array(gp_c)
        self._q = Q
        self._gp_rc = (
            np.repeat(self._gp_dof, 18, axis=1).ravel(),
            np.tile(self._gp_dof, (1, 18)).ravel(),
        )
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
        if "rails" in self.fixed_edges and self.anti:
            if self.rails_tie:
                for off in (n1, 2 * n1):
                    fixed[off + np.flatnonzero(on_rail_v)] = True
                    fixed[off + nv + np.flatnonzero(on_rail_e)] = True
        elif "rails" in self.fixed_edges:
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

    def load_area(self, f: np.ndarray) -> float:
        """The area a pressure load built by ``pressure_load`` acts over (its weight's integral):
        Morley's vertex functions sum to one, so the vertex entries of a unit load sum to -area."""
        return -float(f[: self.nv].sum())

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

    @cached_property
    def tip_row(self) -> np.ndarray:
        """The tip's vertices, rail to rail."""
        tip = np.flatnonzero(self.vx_i == 0)
        return tip[np.argsort(self.pts[tip, 1])]

    def tip_gap(self, d: np.ndarray) -> np.ndarray:
        """The slit's height across the tip (both blades), at ``tip_row``."""
        t = self.tip_row
        return 2 * np.maximum(self.rest_gap_half[t] + d[t], 0.0)

    def slit_area(self, d: np.ndarray) -> float:
        """The slit's area at the tip (the gaps across it, trapezoid)."""
        return float(np.trapezoid(self.tip_gap(d), self.pts[self.tip_row, 1]))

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

    # ---------------------------------------------------------- the lip
    @cached_property
    def _w_gp(self) -> dict:
        """The 6-point Gauss data of w over the blade: shape values, their w dofs, weights, places
        and the outer face's rest height there."""
        idx, nv, wt, xs, ys = [], [], [], [], []
        for loc, wbasis, area, p in self._elem:
            for Lg, wg in zip(*_G6, strict=True):
                x, y = Lg @ p
                nw, _ = wbasis(x, y)
                idx.append(loc)
                nv.append(nw)
                wt.append(wg * area)
                xs.append(x)
                ys.append(y)
        x, y = np.array(xs), np.array(ys)
        bl = self.blade
        z_out = (
            np.zeros(x.size) if self.flat else bl.z_inner(x, y) + bl.thickness(x, y)
        )  # the outer face (+ away from the mid-plane)
        return {"idx": np.array(idx), "n": np.array(nv), "wt": np.array(wt), "x": x, "y": y,
                "z_out": z_out}  # fmt: skip

    def lip_terms(self, lip: Lip, z_lip: float, d: np.ndarray):
        """A lip pressed on the blade's outer face: (load vector, its tangent, force N, contact
        area m^2). The lip's surface is a cylinder across the blade (axis along y at x_l), its
        lowest line at height ``z_lip`` (the blade's outward frame); its pressure is k_f times
        its compression where it touches (a Winkler cushion), pushing the blade toward the
        mid-plane. d: the blade's w (dofs; the motion it feels)."""
        g = self._w_gp
        w = np.einsum("gi,gi->g", g["n"], d[g["idx"]])
        surf = z_lip + (g["x"] - lip.x_l_m) ** 2 / (2 * lip.radius_m)
        c = g["z_out"] + w - surf
        on = c > 0
        p = lip.k_pa_m * np.where(on, c, 0.0)
        f = np.zeros(self.ndof)
        np.add.at(f, g["idx"], -(g["wt"] * p)[:, None] * g["n"])
        kw = (lip.k_pa_m * g["wt"] * on)[:, None, None] * g["n"][:, :, None] * g["n"][:, None, :]
        rr = np.repeat(g["idx"], 6, axis=1).ravel()
        cc = np.tile(g["idx"], (1, 6)).ravel()
        kt = sp.csr_matrix((kw.ravel(), (rr, cc)), shape=(self.ndof, self.ndof))
        return f, kt, float(np.sum(g["wt"] * p)), float(np.sum(g["wt"] * on))

    def lip_touch(self, lip: Lip) -> float:
        """The lip's height where it first touches the blade at rest."""
        g = self._w_gp
        return float(np.max(g["z_out"] - (g["x"] - lip.x_l_m) ** 2 / (2 * lip.radius_m)))

    # ------------------------------------------------- large deflection
    # The shallow shell's von Karman (Marguerre) strains: eps = B_L d + 1/2 A(th) th, th = grad w,
    # A(th) = [[w_x, 0], [0, w_y], [w_y, w_x]] (eps_x = u_x + z0_x w_x + w_x^2 / 2, ...), at the
    # linear membrane's Gauss points; the bending stays linear (curvatures w_xx, w_yy, 2 w_xy).
    # At d = 0 the tangent is K.
    def _membrane(self, d: np.ndarray):
        dl = d[self._gp_dof]  # (g, 18)
        th = np.einsum("gij,gj->gi", self._gp_g, dl)  # (g, 2)
        A = np.zeros((th.shape[0], 3, 2))
        A[:, 0, 0] = th[:, 0]
        A[:, 1, 1] = th[:, 1]
        A[:, 2, 0] = th[:, 1]
        A[:, 2, 1] = th[:, 0]
        eps = np.einsum("gij,gj->gi", self._gp_b, dl) + 0.5 * np.einsum("gij,gj->gi", A, th)
        nres = self._gp_c[:, None] * (eps @ self._q)  # (g, 3): t Q eps (Q symmetric)
        return A, eps, nres

    def energy(self, d: np.ndarray) -> float:
        """The strain energy (J) at d, large deflection."""
        _, eps, nres = self._membrane(d)
        return 0.5 * float(np.sum(eps * nres)) + 0.5 * float(d @ (self.K_bend @ d))

    def internal(self, d: np.ndarray, tangent: bool = True):
        """The internal force (the energy's gradient) and its tangent stiffness at d."""
        A, _, nres = self._membrane(d)
        bd = self._gp_b + np.einsum("gik,gkj->gij", A, self._gp_g)  # (g, 3, 18)
        fe = np.einsum("gij,gi->gj", bd, nres)
        f = np.zeros(self.ndof)
        np.add.at(f, self._gp_dof, fe)
        f += self.K_bend @ d
        if not tangent:
            return f, None
        qb = np.einsum("ij,gjk->gik", self._q, bd)
        ke = self._gp_c[:, None, None] * np.einsum("gij,gik->gjk", bd, qb)
        nm = np.empty((nres.shape[0], 2, 2))
        nm[:, 0, 0], nm[:, 1, 1] = nres[:, 0], nres[:, 1]
        nm[:, 0, 1] = nm[:, 1, 0] = nres[:, 2]
        ke += np.einsum("gij,gik,gkl->gjl", self._gp_g, nm, self._gp_g)
        kt = sp.csr_matrix((ke.ravel(), self._gp_rc), shape=(self.ndof, self.ndof))
        return f, kt + self.K_bend

    def static_nl(
        self,
        f: np.ndarray,
        d0: np.ndarray | None = None,
        active: np.ndarray | None = None,
        contact: bool = True,
        tol: float = 1e-9,
        max_newton: int = 40,
        max_sets: int = 60,
    ) -> tuple[np.ndarray, np.ndarray]:
        """internal(d) = f with large deflection, the blades kept off the mid-plane (the active set
        of ``static_contact``) when ``contact``; Newton from d0 (step the load from the last
        solution). Returns d and the active set."""
        floor = -self.rest_gap_half
        freev = np.zeros(self.nv, bool)
        freev[self.free[self.free < self.nv]] = True
        act = np.zeros(self.nv, bool) if active is None else active.copy()
        act &= freev
        d = np.zeros(self.ndof) if d0 is None else d0.copy()
        scale = max(float(np.linalg.norm(f)), 1e-30)
        for _ in range(max_sets):
            held = np.flatnonzero(act)
            keep = np.setdiff1d(self.free, held)
            d[held] = floor[held]
            for _ in range(max_newton):
                fi, kt = self.internal(d)
                r = (fi - f)[keep]
                if np.linalg.norm(r) < tol * scale:
                    break
                d[keep] -= spla.spsolve(kt[keep][:, keep].tocsc(), r)
            else:
                raise RuntimeError("Newton did not converge")
            if not contact:
                return d, act
            react = (self.internal(d, tangent=False)[0] - f)[: self.nv]
            new = act.copy()
            new[act & (react < 0)] = False
            new[freev & ~act & (d[: self.nv] < floor - 1e-12)] = True
            if np.array_equal(new, act):
                return d, act
            act = new
        raise RuntimeError("the contact did not settle")

    def modes(self, k: int = 12) -> tuple[np.ndarray, np.ndarray]:
        """The lowest k modes: frequencies (Hz) and mass-normalised shapes (ndof x k)."""
        v0 = np.ones(self.Kr.shape[0])  # ARPACK's start fixed (its default is random)
        vals, vecs = spla.eigsh(self.Kr, k=k, M=self.Mr, sigma=0.0, which="LM", v0=v0)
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


@dataclasses.dataclass
class Pair:
    """Both blades: the symmetric part (``sym``: the slit; contact on the mid-plane) and the
    antisymmetric part (``anti``: the assembly's bending; linear), the same mesh. Coupled by the
    lips, each on one blade: a lip's load f on the lower blade is f / 2 in each part (on the upper
    blade, -f / 2 in the antisymmetric one), and it feels w_sym + side w_anti. Both parts linear
    (the large-deflection terms change the lip's curves by ~1 %, reports/woodwind/bassoon/
    deep_reed/README.md).

    Unequal blades (``unequal_pair``: the lower blade L, the upper U, the same mesh): in Pair's
    half energy the parts carry (K_L + K_U) / 2 each and couple through ``k_sa`` = (K_L - K_U) / 2
    (the masses alike, ``m_sa``); None: equal blades, uncoupled."""

    sym: Shell
    anti: Shell
    k_sa: sp.spmatrix | None = None
    m_sa: sp.spmatrix | None = None

    def solve(
        self,
        f_sym: np.ndarray,
        lips: list[tuple[Lip, float]],
        state: dict | None = None,
        tol: float = 1e-10,
        max_newton: int = 80,
        max_sets: int = 60,
        large: bool = False,
    ) -> dict:
        """The static state under a pressure load on both blades (``f_sym``, from
        ``pressure_load``) and lips held at heights z (``(lip, z)``: the lip's lowest line in its
        blade's outward frame). Semi-smooth Newton (the lips' contact) inside the active set of
        the blades' contact. ``state``: a previous result to start from (step the load).

        ``large``: each blade's own large-deflection (von Karman) energy, ``Shell.internal`` at
        its own dofs (the lower blade d_s + d_a, the upper d_s - d_a; the same mesh, so the sym
        shell's Gauss data serve both): the sym residual is the blades' mean internal force, the
        anti residual half their difference. Linear (default) it is K d in each part."""
        s, a = self.sym, self.anti
        n = s.ndof
        ds = np.zeros(n) if state is None else state["ds"].copy()
        da = np.zeros(n) if state is None else state["da"].copy()
        floor = -s.rest_gap_half
        freev = np.zeros(s.nv, bool)
        freev[s.free[s.free < s.nv]] = True
        act = np.zeros(s.nv, bool) if state is None else state["act"].copy()
        act &= freev

        if large and self.k_sa is not None:
            raise ValueError("large deflection with unequal blades: not built")

        def terms(ds, da):
            if large:
                g_l, t_l = s.internal(ds + da)
                g_u, t_u = s.internal(ds - da)
                rs = 0.5 * (g_l + g_u) - f_sym
                ra = 0.5 * (g_l - g_u)
                kss = kaa = 0.5 * (t_l + t_u)
                ksa = 0.5 * (t_l - t_u)
            elif self.k_sa is not None:
                rs = s.K @ ds + self.k_sa @ da - f_sym
                ra = a.K @ da + self.k_sa @ ds
                kss, kaa, ksa = s.K, a.K, self.k_sa
            else:
                rs = s.K @ ds - f_sym
                ra = a.K @ da
                kss, kaa, ksa = s.K, a.K, sp.csr_matrix((n, n))
            forces, areas = [], []
            for lip, z in lips:
                if lip.side < 0 and self.k_sa is not None:
                    # the lips feel the sym shell's outer face, the lower blade's
                    raise ValueError("a lip on the upper blade of unequal blades: not built")
                fl, kl, force, area = s.lip_terms(lip, z, ds + lip.side * da)
                rs = rs - 0.5 * fl
                ra = ra - 0.5 * lip.side * fl
                kss = kss + 0.5 * kl
                kaa = kaa + 0.5 * kl
                ksa = ksa + 0.5 * lip.side * kl
                forces.append(force)
                areas.append(area)
            return rs, ra, (kss, kaa, ksa), forces, areas

        for _ in range(max_sets):
            held = np.flatnonzero(act)
            keep = np.concatenate([np.setdiff1d(s.free, held), n + a.free])
            ds[held] = floor[held]
            for _ in range(max_newton):
                rs, ra, (kss, kaa, ksa), forces, _ = terms(ds, da)
                r = np.concatenate([rs, ra])[keep]
                scale = float(np.linalg.norm(f_sym)) + sum(forces) + 1e-3
                rn = float(np.linalg.norm(r))
                if rn < tol * scale:
                    break
                jac = sp.bmat([[kss, ksa], [ksa, kaa]]).tocsr()[keep][:, keep].tocsc()
                step = spla.spsolve(jac, -r)
                x = np.concatenate([ds, da])
                for _ in range(12):  # backtracking on the residual (the lips' kinks)
                    xt = x.copy()
                    xt[keep] += step
                    rs_t, ra_t = terms(xt[:n], xt[n:])[:2]
                    if np.linalg.norm(np.concatenate([rs_t, ra_t])[keep]) < rn or step.max() == 0:
                        break
                    step = 0.5 * step
                ds, da = xt[:n], xt[n:]
            else:
                raise RuntimeError("the lips' Newton did not converge")
            rs, _, _, forces, areas = terms(ds, da)
            react = rs[: s.nv]
            new = act.copy()
            new[act & (react < 0)] = False
            new[freev & ~act & (ds[: s.nv] < floor - 1e-12)] = True
            if np.array_equal(new, act):
                tc = s.tip_centre
                return {
                    "ds": ds,
                    "da": da,
                    "act": act,
                    "lip_n": forces,
                    "lip_area_m2": areas,
                    "h_m": 2 * (float(s.rest_gap_half[tc]) + float(ds[tc])),
                    "shift_m": float(da[tc]),
                    "slit_area_m2": s.slit_area(ds),
                }
            act = new
        raise RuntimeError("the contact did not settle")


def unequal_pair(lower: Blade, upper: Blade, nx: int, ny: int, **anti_kw) -> Pair:
    """Two different blades on the same mesh (a twisted pair: ``upper`` and the same blade with
    ``mirror``). Both parts carry the blades' mean stiffness and mass and couple through half their
    difference (Pair's docstring); the slit's contact, the pressure load, the area and the swept
    volume stay the sym part's (they see w_L + w_U only). The lips feel the lower blade's outer
    face. ``anti_kw``: the anti shell's boundary (``rails_tie``)."""
    sym = Shell(lower, nx, ny)
    anti = Shell(lower, nx, ny, anti=True, **anti_kw)
    up = Shell(upper, nx, ny)
    if not (np.array_equal(sym.pts, up.pts) and np.array_equal(sym.tris, up.tris)):
        raise ValueError("the blades' meshes differ")
    k_l, m_l, b_l = sym.K, sym.M, sym.K_bend
    for sh in (sym, anti):
        sh.K = 0.5 * (k_l + up.K)
        sh.M = 0.5 * (m_l + up.M)
        sh.K_bend = 0.5 * (b_l + up.K_bend)
        sh._constraints()
    return Pair(sym, anti, k_sa=0.5 * (k_l - up.K), m_sa=0.5 * (m_l - up.M))
