"""The soundbox's shell (HP2's option C, the user's choice 2026-12-05).

reports/strings/harp/release/README.md "Your calls" 1 (b); docs/strings/HARP_PLAN.md "The body".
Le Carrou, Gautier & Foltete 2007 (p. 560) describe this harp's box as "a 6-mm-thick semi-conical
shell"; his thesis (p. 18) as beech plywood ("multiplis de hetre") on inner hoops of beech plywood
reinforced with aluminium, the board glued and screwed to it. Waltham et al. 2008: "built up by
bonding hardwood veneer (e.g. beech) around a mold ... Inside the back of the soundbox are strong
U-shaped ribs". At T1 and A0 "displacements of the soundbox have the same order of magnitude as
those of the soundboard" (Le Carrou 2007 p. 563); Bell 1987 (Sec. 5.4) saw the back move in every
mode of the Salvi's box. HP2 left the shell rigid; this module adds it.

**The geometry** is the air model's box (``body.system``, ``radiation.box``): along x the board's
trapezoid, each section a half-ellipse as wide as the board, its depth a constant ratio of the
width (set by the 0.029 m^3 of air). The point (x, phi) is (x, b(x) cos phi, -d(x) sin phi):
phi = 0 is the rim at +y, pi the rim at -y. The nodes sit on ``radiation``'s grid refined
(``Mesh.refine_along`` x ``refine_around``), so every facet lies in one air cell and one of the
BEM's back panels.

**The element** is a flat triangular facet: a constant-strain membrane (CST) and Morley's
constant-curvature plate. The unknowns are the vertices' three translations and one rotation per
edge, about the edge; the facets on both sides of a fold share that rotation, so a faceted curved
shell needs no drilling stiffness (the rotation about the edge is the same vector seen from both
facets). Mass: linear consistent on the translations, and the edges' rotary inertia (tiny).

**The boundaries:**
- the rim's vertices are held by the board (its edge does not move: ``body``'s pinned edge; the
  board is stiff in its plane);
- the rim's edge rotations are free here and joined to the board's edge slope in ``body.system``
  (a rotational spring per length, the glued and screwed joint);
- the ends are clamped (Bell's top and base blocks of laminate);
- the holes are cut out (``body``'s holes, on the back's centre line, major axis along the box).

**The hoops** are bands of facets thickened by the rib's depth (a solid band: a rib as wide as
the band on the shell). Where and how big: ``config`` (provisional: unpublished for this harp).

**The reduction** (``reduced``): the shell's modes with the rim's rotation free, up to
``keep_hz``, with static shapes for moments along the rim (Legendre shapes, so the board's edge
slope is matched) and for pressure in each air cell (the cavity's load). Their span is
re-diagonalised: K = diag(w^2), M = I.
"""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import numpy as np
from numpy.polynomial import legendre as leg
from scipy import linalg, sparse
from scipy.sparse import linalg as spla

ROOT = Path(__file__).resolve().parents[3]
CACHE = ROOT / "cache" / "harp" / "shell"  # git-ignored


# --- the element --------------------------------------------------------------------------------


@dataclass(frozen=True)
class Material:
    """Orthotropic in the shell's plane: axis 1 along the global x (projected on each facet), axis
    2 across it (around the box)."""

    e_pa: float  # along
    nu: float  # nu_12
    density_kg_m3: float
    e_around_pa: float | None = None  # default: e_pa
    g_pa: float | None = None  # in-plane shear; default: isotropic, E / 2 (1 + nu)

    def q(self) -> np.ndarray:
        """The plane-stress stiffness in the material axes (engineering shear)."""
        e1 = self.e_pa
        e2 = self.e_around_pa if self.e_around_pa is not None else e1
        g = self.g_pa if self.g_pa is not None else e1 / (2 * (1 + self.nu))
        nu21 = self.nu * e2 / e1
        den = 1 - self.nu * nu21
        return np.array(
            [
                [e1 / den, self.nu * e2 / den, 0.0],
                [self.nu * e2 / den, e2 / den, 0.0],
                [0.0, 0.0, g],
            ]
        )


@dataclass(frozen=True)
class Assembled:
    """K and M over every unknown (3 per node, then 1 per edge), and the facets' geometry."""

    k: sparse.csr_matrix
    m: sparse.csr_matrix
    n_nodes: int
    edges: np.ndarray  # (n_edges, 2) node pairs, lower index first (the edge's direction)
    tri_edges: np.ndarray  # (n_tri, 3) edge ids of (1-2, 2-3, 3-1)
    area: np.ndarray
    normal: np.ndarray  # (n_tri, 3) each facet's unit normal (by its node order, counter-clockwise)
    centroid: np.ndarray

    @property
    def n_dof(self) -> int:
        return 3 * self.n_nodes + self.edges.shape[0]

    def edge_dof(self, e: np.ndarray) -> np.ndarray:
        return 3 * self.n_nodes + np.asarray(e)


def _edges(tris: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Unique edges (lower node first) and each facet's three edge ids (1-2, 2-3, 3-1)."""
    pairs = np.stack([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]], axis=1).reshape(-1, 2)
    key = np.sort(pairs, axis=1)
    uniq, inv = np.unique(key, axis=0, return_inverse=True)
    return uniq, inv.reshape(-1, 3)


def assemble(
    nodes: np.ndarray, tris: np.ndarray, thickness: np.ndarray, mat: Material
) -> Assembled:
    """The facets' stiffness and mass, assembled (vectorised over facets)."""
    nodes = np.asarray(nodes, dtype=float)
    tris = np.asarray(tris, dtype=int)
    h = np.broadcast_to(np.asarray(thickness, dtype=float), (tris.shape[0],))
    edges, tri_edges = _edges(tris)
    n_nodes = nodes.shape[0]
    p1, p2, p3 = nodes[tris[:, 0]], nodes[tris[:, 1]], nodes[tris[:, 2]]
    a, c = p2 - p1, p3 - p1
    cr = np.cross(a, c)
    two_area = np.linalg.norm(cr, axis=1)
    area = 0.5 * two_area
    z = cr / two_area[:, None]
    la = np.linalg.norm(a, axis=1)
    e1 = a / la[:, None]
    e2 = np.cross(z, e1)
    # local coordinates: node 1 at the origin, node 2 on the x axis
    x = np.stack([np.zeros_like(la), la, np.einsum("ij,ij->i", c, e1)], axis=1)
    y = np.stack([np.zeros_like(la), np.zeros_like(la), np.einsum("ij,ij->i", c, e2)], axis=1)
    nt = tris.shape[0]
    # the material's axis 1 (the global x on the facet) at angle th from the local x: engineering
    # strains to the material axes by T, stiffness in the local axes T^T Q T
    m1 = np.array([1.0, 0.0, 0.0])[None, :] - z[:, :1] * z
    m1 /= np.linalg.norm(m1, axis=1)[:, None]
    cth, sth = np.einsum("ij,ij->i", m1, e1), np.einsum("ij,ij->i", m1, e2)
    tq = np.zeros((nt, 3, 3))
    tq[:, 0] = np.stack([cth * cth, sth * sth, cth * sth], axis=1)
    tq[:, 1] = np.stack([sth * sth, cth * cth, -cth * sth], axis=1)
    tq[:, 2] = np.stack([-2 * cth * sth, 2 * cth * sth, cth * cth - sth * sth], axis=1)
    dmat = np.einsum("eki,kl,elj->eij", tq, mat.q(), tq)  # (nt, 3, 3), per unit thickness

    # membrane (CST), local dofs (u1, v1, u2, v2, u3, v3)
    b_ = np.stack([y[:, 1] - y[:, 2], y[:, 2] - y[:, 0], y[:, 0] - y[:, 1]], axis=1)
    c_ = np.stack([x[:, 2] - x[:, 1], x[:, 0] - x[:, 2], x[:, 1] - x[:, 0]], axis=1)
    bm = np.zeros((nt, 3, 6))
    bm[:, 0, 0::2] = b_
    bm[:, 1, 1::2] = c_
    bm[:, 2, 0::2] = c_
    bm[:, 2, 1::2] = b_
    bm /= two_area[:, None, None]
    dm = h[:, None, None] * dmat
    km_loc = area[:, None, None] * np.einsum("eki,ekl,elj->eij", bm, dm, bm)
    tm = np.zeros((nt, 6, 9))
    for i in range(3):
        tm[:, 2 * i, 3 * i : 3 * i + 3] = e1
        tm[:, 2 * i + 1, 3 * i : 3 * i + 3] = e2
    km = np.einsum("eki,ekl,elj->eij", tm, km_loc, tm)

    # bending (Morley), local dofs (w1, w2, w3, dw/dn at the midsides of 1-2, 2-3, 3-1)
    cmat = np.zeros((nt, 6, 6))
    for i in range(3):
        xi, yi = x[:, i], y[:, i]
        cmat[:, i] = np.stack([np.ones_like(xi), xi, yi, xi * xi, xi * yi, yi * yi], axis=1)
    for k, (i, j) in enumerate(((0, 1), (1, 2), (2, 0))):
        tx, ty = x[:, j] - x[:, i], y[:, j] - y[:, i]
        ln = np.hypot(tx, ty)
        nx_, ny_ = ty / ln, -tx / ln  # outward: right of the counter-clockwise edge
        xm, ym = 0.5 * (x[:, i] + x[:, j]), 0.5 * (y[:, i] + y[:, j])
        zero = np.zeros_like(xm)
        cmat[:, 3 + k] = np.stack(
            [zero, nx_, ny_, 2 * nx_ * xm, nx_ * ym + ny_ * xm, 2 * ny_ * ym], axis=1
        )
    cinv = np.linalg.inv(cmat)
    sel = np.zeros((3, 6))
    sel[0, 3] = 2.0  # w_xx
    sel[1, 5] = 2.0  # w_yy
    sel[2, 4] = 2.0  # 2 w_xy
    bb = np.einsum("kj,ejl->ekl", sel, cinv)
    db = (h**3 / 12)[:, None, None] * dmat
    kb_loc = area[:, None, None] * np.einsum("eki,ekl,elj->eij", bb, db, bb)
    # to the global unknowns: w_i = d_i . z; the outward slope at edge k is -(omega . t_ccw), and
    # the edge's unknown is omega . t_edge (t_edge from its lower node): slope = -sign theta
    tb = np.zeros((nt, 6, 12))
    for i in range(3):
        tb[:, i, 3 * i : 3 * i + 3] = z
    for k, (i, j) in enumerate(((0, 1), (1, 2), (2, 0))):
        sign = np.where(tris[:, i] < tris[:, j], 1.0, -1.0)
        tb[:, 3 + k, 9 + k] = -sign
    kb = np.einsum("eki,ekl,elj->eij", tb, kb_loc, tb)

    # the facet's global dofs: 9 translations, 3 edges
    dof = np.zeros((nt, 12), dtype=int)
    for i in range(3):
        dof[:, 3 * i : 3 * i + 3] = 3 * tris[:, i : i + 1] + np.arange(3)[None, :]
    dof[:, 9:] = 3 * n_nodes + tri_edges
    kel = kb.copy()
    kel[:, :9, :9] += km
    n_dof = 3 * n_nodes + edges.shape[0]
    rows = np.repeat(dof[:, :, None], 12, axis=2)
    cols = np.repeat(dof[:, None, :], 12, axis=1)
    kmat = sparse.coo_matrix((kel.ravel(), (rows.ravel(), cols.ravel())), shape=(n_dof, n_dof))
    # mass: rho h A / 12 [[2 1 1] [1 2 1] [1 1 2]] on each translation
    mloc = np.array([[2.0, 1.0, 1.0], [1.0, 2.0, 1.0], [1.0, 1.0, 2.0]]) / 12.0
    mm = (mat.density_kg_m3 * h * area)[:, None, None] * np.kron(mloc, np.eye(3))[None]
    rows = np.repeat(dof[:, :9, None], 9, axis=2)
    cols = np.repeat(dof[:, None, :9], 9, axis=1)
    # the edges' rotary inertia, rho h^3 / 12 over a third of each facet beside them (Kirchhoff
    # leaves it out; it is tiny here, and keeps M definite for the eigensolver)
    rot = np.repeat((mat.density_kg_m3 * h**3 / 12 * area / 3)[:, None], 3, axis=1)
    rows = np.concatenate([rows.ravel(), dof[:, 9:].ravel()])
    cols = np.concatenate([cols.ravel(), dof[:, 9:].ravel()])
    vals = np.concatenate([mm.ravel(), rot.ravel()])
    mmat = sparse.coo_matrix((vals, (rows, cols)), shape=(n_dof, n_dof))
    return Assembled(
        k=kmat.tocsr(),
        m=mmat.tocsr(),
        n_nodes=n_nodes,
        edges=edges,
        tri_edges=tri_edges,
        area=area,
        normal=z,
        centroid=(p1 + p2 + p3) / 3.0,
    )


def volume_rows(asm: Assembled, tris: np.ndarray) -> sparse.csr_matrix:
    """(n_tri, n_dof): each facet's swept volume along its normal per unit of each unknown
    (A / 3 times the vertices' normal displacements; the linear interpolation the mass uses)."""
    nt = tris.shape[0]
    rows = np.repeat(np.arange(nt), 9)
    cols = (3 * tris[:, :, None] + np.arange(3)[None, None, :]).reshape(nt, 9).ravel()
    vals = (asm.area[:, None, None] / 3.0 * np.repeat(asm.normal[:, None, :], 3, axis=1)).ravel()
    return sparse.csr_matrix((vals, (rows, cols)), shape=(nt, asm.n_dof))


def solve_modes(
    k: sparse.spmatrix, m: sparse.spmatrix, free: np.ndarray, top_hz: float, batch: int = 120
) -> tuple[np.ndarray, np.ndarray]:
    """The modes below ``top_hz`` over the ``free`` unknowns (shift-invert Lanczos about 0, more
    asked for until the highest found passes ``top_hz``): omega, full-size M-normalised shapes."""
    kf = k[free][:, free].tocsc()
    mf = m[free][:, free].tocsc()
    n_ask = batch
    while True:
        n_ask = min(n_ask, kf.shape[0] - 2)
        w2, v = spla.eigsh(kf, k=n_ask, M=mf, sigma=0.0, which="LM")
        order = np.argsort(w2)
        w2, v = w2[order], v[:, order]
        if w2[-1] > (2 * math.pi * top_hz) ** 2 or n_ask >= kf.shape[0] - 2:
            break
        n_ask = int(n_ask * 1.6)
    keep = w2 < (2 * math.pi * top_hz) ** 2
    full = np.zeros((k.shape[0], int(keep.sum())))
    full[free] = v[:, keep]
    return np.sqrt(np.maximum(w2[keep], 0.0)), full


def static_shapes(k: sparse.spmatrix, free: np.ndarray, loads: np.ndarray) -> np.ndarray:
    """K u = f over the ``free`` unknowns for each load column (full-size), full-size shapes."""
    kf = k[free][:, free].tocsc()
    lu = spla.splu(kf)
    out = np.zeros((k.shape[0], loads.shape[1]))
    out[free] = lu.solve(np.ascontiguousarray(loads[free]))
    return out


def rediagonalise(
    k: sparse.spmatrix, m: sparse.spmatrix, basis: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Rayleigh-Ritz on the span of ``basis``: (omega, shapes) with K diagonal, M = I. Directions
    the mass cannot see (numerically) are dropped."""
    mr = basis.T @ (m @ basis)
    kr = basis.T @ (k @ basis)
    s, u = linalg.eigh(0.5 * (mr + mr.T))
    ok = s > 1e-10 * s.max()
    t = u[:, ok] / np.sqrt(s[ok])[None, :]
    kt = t.T @ kr @ t
    w2, q = linalg.eigh(0.5 * (kt + kt.T))
    return np.sqrt(np.maximum(w2, 0.0)), basis @ (t @ q)


# --- the harp's shell ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Params:
    """The shell's construction (config ``body.shell``) and how finely it is meshed."""

    thickness_m: float
    material: Material
    loss: float
    hoops_at: tuple[float, ...]  # fractions of the box's length
    hoop_width_m: float
    hoop_depth_m: float
    refine_along: int = 2
    refine_around: int = 2
    keep_hz: float = 5000.0
    n_rim_shapes: int = 24  # Legendre moment shapes per rim (the board's nx)


@dataclass(frozen=True)
class Box:
    length_m: float
    w0: float
    w1: float
    depth_ratio: float
    n_along: int  # the air's cells = the BEM's rows
    n_around: int  # the BEM's panels round the back

    def half_width(self, x):
        return 0.5 * (self.w0 + (self.w1 - self.w0) * np.asarray(x) / self.length_m)

    def depth(self, x):
        return self.depth_ratio * 2 * self.half_width(x)


def arc_nodes(ratio: float, n: int) -> np.ndarray:
    """phi in [0, pi] at equal arc length round a half-ellipse (half-width 1/2, depth ratio):
    the section is self-similar along the box (as ``radiation._arc_nodes``)."""
    ph = np.linspace(0, math.pi, 2001)
    ds = np.hypot(0.5 * np.sin(ph), ratio * np.cos(ph))
    s = np.concatenate([[0.0], np.cumsum(0.5 * (ds[1:] + ds[:-1]) * np.diff(ph))])
    return np.interp(np.linspace(0, s[-1], n + 1), s, ph)


@dataclass(frozen=True)
class Mesh:
    nodes: np.ndarray
    tris: np.ndarray
    tri_cell: np.ndarray  # each facet's air cell (row along)
    tri_panel: np.ndarray  # each facet's BEM back panel (row * n_around + column)
    thickness: np.ndarray
    rim_edges: tuple[np.ndarray, np.ndarray]  # edge ids along the rim at +y and at -y, by x
    rim_nodes: np.ndarray
    end_nodes: np.ndarray
    end_edges: np.ndarray
    hoop: np.ndarray  # bool per facet
    asm: Assembled


def holes_cut(xc: np.ndarray, yc: np.ndarray, holes: dict, length_m: float) -> np.ndarray:
    """True where a point (x along, y across) lies in a hole (the back's centre line, its major
    axis along the box: as ``radiation.source_weights`` places them)."""
    cut = np.zeros(xc.shape, dtype=bool)
    for i in range(len(holes["major_m"])):
        xh = holes["along"][i] * length_m
        a2, b2 = 0.5 * holes["major_m"][i], 0.5 * holes["minor_m"][i]
        cut |= ((xc - xh) / a2) ** 2 + (yc / b2) ** 2 <= 1.0
    return cut


def build_mesh(bx: Box, p: Params, holes: dict) -> Mesh:
    na, nc = bx.n_along * p.refine_along, bx.n_around * p.refine_around
    xs = np.linspace(0.0, bx.length_m, na + 1)
    ph = arc_nodes(bx.depth_ratio, nc)
    xx, pp = np.meshgrid(xs, ph, indexing="ij")
    nodes = np.stack(
        [xx, bx.half_width(xx) * np.cos(pp), -bx.depth(xx) * np.sin(pp)], axis=-1
    ).reshape(-1, 3)

    def nid(i, j):
        return i * (nc + 1) + j

    tris, cell, panel = [], [], []
    for i in range(na):
        for j in range(nc):
            a, b, c, d = nid(i, j), nid(i + 1, j), nid(i + 1, j + 1), nid(i, j + 1)
            # alternate the diagonal (no bias in the mesh's stiffness)
            two = ([a, b, c], [a, c, d]) if (i + j) % 2 == 0 else ([a, b, d], [b, c, d])
            for t in two:
                tris.append(t)
                cell.append(i // p.refine_along)
                panel.append((i // p.refine_along) * bx.n_around + j // p.refine_around)
    tris = np.array(tris)
    cell = np.array(cell)
    panel = np.array(panel)
    # counter-clockwise about the outward normal (away from the box's axis)
    p1, p2, p3 = nodes[tris[:, 0]], nodes[tris[:, 1]], nodes[tris[:, 2]]
    nrm = np.cross(p2 - p1, p3 - p1)
    cen = (p1 + p2 + p3) / 3.0
    flip = np.einsum("ij,ij->i", nrm, cen * np.array([0.0, 1.0, 1.0])) < 0
    tris[flip] = tris[flip][:, [0, 2, 1]]
    # the holes cut out
    cen = nodes[tris].mean(axis=1)
    keep = ~holes_cut(cen[:, 0], cen[:, 1], holes, bx.length_m)
    tris, cell, panel, cen = tris[keep], cell[keep], panel[keep], cen[keep]
    # the hoops: bands thickened by the rib
    hoop = np.zeros(tris.shape[0], dtype=bool)
    for s in p.hoops_at:
        hoop |= np.abs(cen[:, 0] - s * bx.length_m) <= 0.5 * p.hoop_width_m
    thickness = np.where(hoop, p.thickness_m + p.hoop_depth_m, p.thickness_m)
    asm = assemble(nodes, tris, thickness, p.material)
    # renumbering is not needed: unused nodes and edges get no stiffness and are held below
    rim_nodes = np.concatenate([nid(np.arange(na + 1), 0), nid(np.arange(na + 1), nc)])
    end_nodes = np.concatenate([nid(0, np.arange(nc + 1)), nid(na, np.arange(nc + 1))])
    ed = asm.edges
    on_end = np.isin(ed[:, 0], end_nodes) & np.isin(ed[:, 1], end_nodes)
    same_end = (ed[:, 0] // (nc + 1)) == (ed[:, 1] // (nc + 1))
    end_edges = np.nonzero(on_end & same_end)[0]

    def rim(j):
        lo, hi = nid(np.arange(na), j), nid(np.arange(1, na + 1), j)
        lut = {(int(u), int(v)): k for k, (u, v) in enumerate(ed)}
        return np.array([lut[(int(u), int(v))] for u, v in zip(lo, hi, strict=True)])

    return Mesh(
        nodes=nodes,
        tris=tris,
        tri_cell=cell,
        tri_panel=panel,
        thickness=thickness,
        rim_edges=(rim(0), rim(nc)),
        rim_nodes=rim_nodes,
        end_nodes=end_nodes,
        end_edges=end_edges,
        hoop=hoop,
        asm=asm,
    )


def free_dofs(msh: Mesh) -> np.ndarray:
    """The unknowns left free: not the rim's or the ends' translations, not the ends' edge
    rotations, not anything a removed facet alone held (a node or edge in no facet)."""
    asm = msh.asm
    n = asm.n_nodes
    used_nodes = np.zeros(n, dtype=bool)
    used_nodes[msh.tris.ravel()] = True
    used_edges = np.zeros(asm.edges.shape[0], dtype=bool)
    used_edges[msh.asm.tri_edges.ravel()] = True
    held = np.zeros(asm.n_dof, dtype=bool)
    for nd in np.concatenate([msh.rim_nodes, msh.end_nodes]):
        held[3 * nd : 3 * nd + 3] = True
    held[asm.edge_dof(msh.end_edges)] = True
    held[: 3 * n] |= np.repeat(~used_nodes, 3)
    held[3 * n :] |= ~used_edges
    return np.nonzero(~held)[0]


@dataclass(frozen=True)
class Reduced:
    """The shell in its reduced coordinates q (K = diag(omega^2), M = I) and what the body needs."""

    omega: np.ndarray  # (n_q,)
    rim_rotation: tuple[np.ndarray, np.ndarray]  # each (n_rim_edges, n_q): omega . t_edge per q
    rim_x: np.ndarray  # the rim edges' end x (n_rim_edges + 1,)
    rim_tangent: tuple[np.ndarray, np.ndarray]  # (n_rim_edges, 3) unit tangents, by x
    cell_volume: np.ndarray  # (n_cells, n_q): outward volume over each air cell
    panel_volume: np.ndarray  # (n_cells * n_around, n_q): over each BEM back panel
    loss: float
    n_modes: int  # how many of the span's vectors came from the shell's modes
    detail: dict


def _rim_loads(msh: Mesh, bx: Box, p: Params) -> np.ndarray:
    """Unit moments about the rim, Legendre-shaped along it (degree 0 .. n-1), on each side."""
    asm = msh.asm
    out = []
    for side in msh.rim_edges:
        ed = asm.edges[side]
        xm = 0.5 * (msh.nodes[ed[:, 0], 0] + msh.nodes[ed[:, 1], 0])
        ln = np.linalg.norm(msh.nodes[ed[:, 1]] - msh.nodes[ed[:, 0]], axis=1)
        t = 2 * xm / bx.length_m - 1
        for d in range(p.n_rim_shapes):
            cvec = np.zeros(d + 1)
            cvec[d] = 1.0
            f = np.zeros(asm.n_dof)
            f[asm.edge_dof(side)] = leg.legval(t, cvec) * ln
            out.append(f)
    return np.array(out).T


def _pressure_loads(msh: Mesh, vrows: sparse.csr_matrix, n_cells: int) -> np.ndarray:
    """Unit pressure inside each air cell on the facets there: the load is the volume row (work
    = p dV)."""
    out = np.zeros((msh.asm.n_dof, n_cells))
    for k in range(n_cells):
        sel = np.nonzero(msh.tri_cell == k)[0]
        out[:, k] = np.asarray(vrows[sel].sum(axis=0)).ravel()
    return out


def _cache_key(bx: Box, p: Params, holes: dict) -> str:
    h = hashlib.sha256()
    h.update(Path(__file__).read_bytes())
    h.update(
        repr((bx, p, sorted((k, tuple(v)) for k, v in holes.items() if k != "source"))).encode()
    )
    return h.hexdigest()[:20]


@cache
def reduced(bx: Box, p: Params, holes_key: tuple) -> Reduced:
    """The shell reduced (cached on disk, keyed on this file's bytes and the inputs)."""
    holes = {k: list(v) for k, v in holes_key}
    path = CACHE / f"shell_{_cache_key(bx, p, holes)}.npz"
    msh = build_mesh(bx, p, holes)
    asm = msh.asm
    if path.exists():
        z = np.load(path, allow_pickle=False)
        basis_omega, basis = z["omega"], z["basis"]
        n_modes = int(z["n_modes"])
    else:
        free = free_dofs(msh)
        om, modes_ = solve_modes(asm.k, asm.m, free, p.keep_hz)
        vrows = volume_rows(asm, msh.tris)
        loads = np.hstack([_rim_loads(msh, bx, p), _pressure_loads(msh, vrows, bx.n_along)])
        stat = static_shapes(asm.k, free, loads)
        basis_omega, basis = rediagonalise(asm.k, asm.m, np.hstack([modes_, stat]))
        n_modes = om.size
        CACHE.mkdir(parents=True, exist_ok=True)
        np.savez(path, omega=basis_omega, basis=basis, n_modes=n_modes)
    vrows = volume_rows(asm, msh.tris)
    vt = vrows @ basis  # (n_tri, n_q)
    n_cells = bx.n_along
    cell_volume = np.zeros((n_cells, basis.shape[1]))
    np.add.at(cell_volume, msh.tri_cell, vt)
    panel_volume = np.zeros((n_cells * bx.n_around, basis.shape[1]))
    np.add.at(panel_volume, msh.tri_panel, vt)
    rim_rot, rim_t = [], []
    for side in msh.rim_edges:
        ed = asm.edges[side]
        tv = msh.nodes[ed[:, 1]] - msh.nodes[ed[:, 0]]
        rim_t.append(tv / np.linalg.norm(tv, axis=1)[:, None])
        rim_rot.append(basis[asm.edge_dof(side)])
    ed0 = asm.edges[msh.rim_edges[0]]
    rim_x = np.concatenate([msh.nodes[ed0[:, 0], 0], msh.nodes[ed0[-1:, 1], 0]])
    mass = float((p.material.density_kg_m3 * msh.thickness * asm.area).sum())
    return Reduced(
        omega=basis_omega,
        rim_rotation=(rim_rot[0], rim_rot[1]),
        rim_x=rim_x,
        rim_tangent=(rim_t[0], rim_t[1]),
        cell_volume=cell_volume,
        panel_volume=panel_volume,
        loss=p.loss,
        n_modes=n_modes,
        detail={"mass_kg": mass, "n_tri": msh.tris.shape[0], "n_dof": asm.n_dof},
    )
