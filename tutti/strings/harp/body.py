"""The harp's body: the soundboard, the soundbox's air and the box's whole-body modes (HP2).

docs/strings/HARP_PLAN.md, "The body: built from its construction". One undamped structural-acoustic
system, solved once, then condensed to modes seen at the 47 string attachments:

**The soundboard** is a tapered orthotropic Kirchhoff plate with the rib on its centre line and
two harmonic bars as line stiffeners. Its ends are clamped; its long edges are pinned to the
shell with a rotational spring (``Free.edge_rotation_n_rad``, fitted to T1 / A0). Le Carrou 2007
calls the board "quasi-clamped"; fully clamped, this one sits at 268 Hz in vacuo, too stiff for
the measured T1.
It is solved by Rayleigh-Ritz on the trapezoid mapped to a square: x along the board from its bass
end, u = y / b(x) across (b the half-width), basis

    f_mn(x, y) = (1 - xi^2)^2 P_m(xi) (1 - u^2) P_n(u),   xi = 2 x / L - 1

(Legendre polynomials times the edges' weight; (1 - u^2)^2 across when clamped). A global basis
rather than C1 plate elements: the board is smooth, so a few hundred functions converge
(``test_ritz_converges``).
The plate is spruce with its grain ACROSS the board plus a veneer with its grain along (Bell); the
rib carries what the board's measured equivalent beam (Le Carrou 2009: E J, rho A) leaves after the
plate and the bars.

**The air** is the box as a one-dimensional horn (Webster's equation in finite volumes): cells
along the box, each a compliance V_k / (rho c^2); the air between neighbours an inertance
rho dx / S; each hole an inertance rho L' / A. The board's motion changes each cell's volume, which
is the coupling. Everything is a mass or a spring, so the whole system is K phi = w^2 M phi,
symmetric:

    potential  = sum_k rho c^2 / (2 V_k) (X_{k-1/2} - X_{k+1/2} - H_k - B_k a)^2  +  board strain
    kinetic    = board  +  sum rho dx / (2 S) X'^2  +  sum rho L' / (2 A) H'^2

(a the board's Ritz coefficients, B_k a its outward volume over cell k, X the volume moved
between cells, H out through the holes.)

**The strings' axial springs**: each string pulls on the board at an angle theta, so the board's
normal motion stretches it, and its longitudinal stiffness EA / L loads the board with
EA sin^2(theta) / L at its attachment (Woodhouse 2023, Eq. 11, quasi-static: below each string's
first longitudinal mode), losing the string's eta_E (his Sec. 2.1). Le Carrou measured with the
strings on, so they belong in the replica (``Setup.strings_axial``).

**The whole-body modes** 1-3 and 5 (the box on the neck and the pillar, and its pitching about
the centre line; Le Carrou 2007 calls them global motions, no volume change) are put in as
measured, with shapes along the board read from Le Carrou 2007's Fig. 4 (``config``); their
masses are fitted to their peaks in Fig. 3.

**Damping** per mode: the materials' loss factors weighted by where each mode keeps its strain
energy, the radiation of the board's strips and the holes as line sources with their mutual
radiation (rho w / (8 pi c) sum V_i V_j sinc(k d_ij)), the holes' viscous loss, and an
``extra_loss`` (the mounting, the shell, the paper-damped strings of the measurement) fitted to T1.
Modal (real modes, proportional per mode); the complex modes of the coupling are HP3's.

**Above the Ritz model's reach**, statistical modes, drawn per unit (one harp) as the violin's are:
their spacing, mass at each string and volume from the Ritz model's top band.

Outputs: each mode's frequency, damping, mass-normalised shape at the strings and named points,
its slope across the board at the strings (the rib's turn, which the strings' sideways
polarization drives through the eyelet's lever, HP3), and its net outward volume (for the
provisional sound: a monopole, HP4 does the radiation).
"""

from __future__ import annotations

import math
import zlib
from dataclasses import dataclass, field, replace
from functools import cache

import numpy as np
from numpy.polynomial import legendre as leg
from scipy import linalg

from tutti.strings.harp import shell as hsh
from tutti.strings.harp import strings as hs

RHO_AIR = 1.2
C_AIR = 343.0
NU_AIR = 1.5e-5
N_SRC = 14  # the board's radiating strips
MIC_M = (0.6, 0.0, 1.0)  # the provisional sound's microphone: 1 m in front of the board, 0.6 m up
# HP4's radiating patches on the board (radiation.py): one row per air cell along (1.9 cm, a
# seventh of a wavelength at the Ritz reach, 2.5 kHz), equal shares of the width across
N_PATCH_ALONG = 70
N_PATCH_ACROSS = 10


# --- the free values ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Free:
    """The free values (docs/strings/HARP_PLAN.md "The free values"), scales on the replica."""

    thickness_scale: float = 1.0
    taper_ratio: float = 10.0 / 3.0  # bass / treble thickness
    cross_grain_scale: float = 1.0  # the plate's modulus along the harp (the wood's R direction)
    rib_stiffness_scale: float = 1.0
    loss_scale: float = 1.0  # the materials' loss factors
    holes_area_scale: float = 1.0
    end_correction: float = 1.7  # the holes' total end correction over their equivalent radius
    extra_loss: float = 0.0  # a loss factor added to the structure's strain energy
    edge_rotation_n_rad: float = (
        math.inf
    )  # the long edges' rotational stiffness per length (inf: clamped)
    box_compliance_scale: float = (
        1.0  # the cavity's compliance over its air's (> 1: the shell yields)
    )
    whole_body_mass_kg: tuple[float, ...] = (30.0, 15.0, 30.0, 10.0)
    joint_n_rad: float = 2.0e4  # the board's edge to the shell's rim, per metre (with the shell)

    @property
    def pinned(self) -> bool:
        return not math.isinf(self.edge_rotation_n_rad)

    @staticmethod
    def from_config() -> Free:
        f = dict(hs.load()["body"]["free"])
        f.pop("source", None)
        f["whole_body_mass_kg"] = tuple(f["whole_body_mass_kg"])
        f["edge_rotation_n_rad"] = float(f["edge_rotation_n_rad"])  # JSON keeps 'inf' as a string
        return Free(**f)


@dataclass(frozen=True)
class Setup:
    """Changes to the instrument for the measured comparisons (Le Carrou 2007 Table II)."""

    masses: tuple[tuple[float, float, float], ...] = ()  # (x_m, y_m, kg) on the board
    holes_closed: bool = False
    chimney_m: float = 0.0  # a chimney this tall on hole 5 (the bottom one)
    strings_axial: bool = True  # the strings' longitudinal stiffness on the board (Woodhouse 2023)


TABLE_II_MASSES = ((0.40, 0.06, 0.2), (0.40, -0.06, 0.2))
"""Table II's 200 g each side of the centre line 'on the maximum displacement area' of T1 and A0
(Le Carrou 2007 p. 565; where exactly is not given: provisional, the T1 hump's middle)."""


# --- the geometry ------------------------------------------------------------------------------


@dataclass(frozen=True)
class Geometry:
    length_m: float
    w0: float  # width at the bass end
    w1: float
    h0: float  # plate thickness at the bass end
    h1: float
    veneer_m: float

    def half_width(self, x: np.ndarray) -> np.ndarray:
        return 0.5 * (self.w0 + (self.w1 - self.w0) * x / self.length_m)

    @property
    def db_dx(self) -> float:
        return 0.5 * (self.w1 - self.w0) / self.length_m

    def thickness(self, x: np.ndarray) -> np.ndarray:
        return self.h0 + (self.h1 - self.h0) * x / self.length_m


def geometry(free: Free) -> Geometry:
    b = hs.load()["body"]["board"]
    h_mean = 0.5 * (b["thickness_bass_m"] + b["thickness_treble_m"]) * free.thickness_scale
    r = free.taper_ratio
    return Geometry(
        length_m=b["length_m"],
        w0=b["width_bass_m"],
        w1=b["width_treble_m"],
        h0=2.0 * h_mean * r / (1.0 + r),
        h1=2.0 * h_mean / (1.0 + r),
        veneer_m=b["veneer_m"],
    )


# --- the Ritz basis ----------------------------------------------------------------------------


def _clamped_legendre(
    order: int, t: np.ndarray, pinned: bool = False
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """g_m = W(t) P_m(t) and its first two derivatives, m = 0 .. order-1: (order, len(t)).
    W = (1 - t^2)^2 (clamped ends), or (1 - t^2) (pinned: the slope free, for an elastic edge)."""
    if pinned:
        w, w1, w2 = 1 - t * t, -2 * t, -2 * np.ones_like(t)
    else:
        w = (1 - t * t) ** 2
        w1 = -4 * t * (1 - t * t)
        w2 = 12 * t * t - 4
    g, g1, g2 = (np.empty((order, t.size)) for _ in range(3))
    for m in range(order):
        c = np.zeros(m + 1)
        c[m] = 1.0
        p = leg.legval(t, c)
        p1 = leg.legval(t, leg.legder(c)) if m >= 1 else np.zeros_like(t)
        p2 = leg.legval(t, leg.legder(c, 2)) if m >= 2 else np.zeros_like(t)
        # normalise so the clamped functions have comparable size (sqrt((2m+1)/2) Legendre)
        s = math.sqrt((2 * m + 1) / 2)
        g[m] = s * w * p
        g1[m] = s * (w1 * p + w * p1)
        g2[m] = s * (w2 * p + 2 * w1 * p1 + w * p2)
    return g, g1, g2


@dataclass(frozen=True)
class Basis:
    """The plate's basis functions and their physical derivatives at points (x, y)."""

    f: np.ndarray  # (n_basis, n_points)
    fx: np.ndarray
    fy: np.ndarray
    fxx: np.ndarray
    fyy: np.ndarray
    fxy: np.ndarray


def basis_at(
    geo: Geometry, nx: int, ny: int, x: np.ndarray, y: np.ndarray, pinned_edges: bool = False
) -> Basis:
    """The nx * ny functions at the points (x_i, y_i), derivatives by the chain rule through
    xi = 2 x / L - 1 and u = y / b(x). The ends are clamped; the long edges clamped, or pinned
    (for an elastic edge: ``System``'s rotational spring)."""
    x = np.asarray(x, dtype=float).ravel()
    y = np.asarray(y, dtype=float).ravel()
    big_l = geo.length_m
    b = geo.half_width(x)
    bp = geo.db_dx
    xi = 2 * x / big_l - 1
    u = y / b
    gx, gx1, gx2 = _clamped_legendre(nx, xi)
    gy, gy1, gy2 = _clamped_legendre(ny, u, pinned_edges)
    p, p1, p2 = gx, gx1 * (2 / big_l), gx2 * (4 / big_l**2)
    q, q1, q2 = gy, gy1, gy2
    ux = -u * bp / b
    uxx = 2 * u * bp * bp / (b * b)

    # f = P(x) Q(u): every product (m, n) at every point
    def outer(a: np.ndarray, c: np.ndarray) -> np.ndarray:
        return (a[:, None, :] * c[None, :, :]).reshape(nx * ny, x.size)

    f = outer(p, q)
    fx = outer(p1, q) + outer(p, q1 * ux)
    fxx = outer(p2, q) + 2 * outer(p1, q1 * ux) + outer(p, q2 * ux * ux + q1 * uxx)
    fy = outer(p, q1 / b)
    fyy = outer(p, q2 / (b * b))
    fxy = outer(p1, q1 / b) + outer(p, q2 * ux / b - q1 * bp / (b * b))
    return Basis(f, fx, fy, fxx, fyy, fxy)


# --- the assembled system ----------------------------------------------------------------------


@dataclass(frozen=True)
class System:
    """K and M of the board + air, the pieces of the strain energy for the losses, and what the
    outputs need (the board's coefficients' slice, the volume and the basis at the points)."""

    k: np.ndarray
    m: np.ndarray
    k_parts: dict  # name -> (stiffness matrix, loss factor) of each structural part
    n_board: int
    volume_row: np.ndarray  # net outward volume per unit of each DOF (board + holes)
    src_rows: np.ndarray  # (n_src, ndof): each radiating source's outward volume per DOF
    src_pos: np.ndarray  # (n_src, 3): where it is (x along the board, y across, z out of the front)
    hole_rows: list  # each hole's DOF index
    hole_resist: (
        list  # each hole's viscous resistance factor (rho Pi L' / A^2), times sqrt(w nu / 2)
    )
    geo: Geometry
    nx: int
    ny: int
    pinned: bool = False  # the board's basis: its long edges free to turn
    n_shell: int = 0  # the shell's reduced coordinates, after the board's
    k_full: dict = field(default_factory=dict)  # name -> (matrix, loss factor, slice of the dofs)
    shell_panel: np.ndarray | None = None  # (n_back_panels, ndof): the shell's volume per BEM panel


# --- the shell ---------------------------------------------------------------------------------


def shell_box(geo: Geometry, n_cells: int) -> hsh.Box:
    """The shell's box: the air model's (the half-ellipse's depth ratio from the air's volume, by
    the midpoint rule on its cells, as ``radiation.box``)."""
    cfg = hs.load()["body"]
    edges = np.linspace(0.0, geo.length_m, n_cells + 1)
    xc = 0.5 * (edges[:-1] + edges[1:])
    w_c = 2 * geo.half_width(xc)
    ratio = cfg["box"]["air_volume_m3"] / np.sum(math.pi * w_c**2 / 4 * np.diff(edges))
    return hsh.Box(geo.length_m, geo.w0, geo.w1, float(ratio), n_cells, SHELL_AROUND)


SHELL_AROUND = 18  # the shell's panels round the back: radiation.N_AROUND (the BEM's)


def shell_params() -> hsh.Params:
    s = hs.load()["body"]["shell"]
    mat = hsh.Material(
        e_pa=s["e_along_pa"],
        nu=s["poisson"],
        density_kg_m3=s["density_kg_m3"],
        e_around_pa=s["e_around_pa"],
        g_pa=s["g_pa"],
    )
    return hsh.Params(
        thickness_m=s["thickness_m"],
        material=mat,
        loss=s["loss"],
        hoops_at=tuple(s["hoops_at"]),
        hoop_width_m=s["hoop_width_m"],
        hoop_depth_m=s["hoop_depth_m"],
    )


def shell_reduced(geo: Geometry, n_cells: int, holes_area_scale: float = 1.0) -> hsh.Reduced:
    holes = hs.load()["body"]["holes"]
    sa = math.sqrt(holes_area_scale)
    key = (
        ("along", tuple(holes["along"])),
        ("major_m", tuple(v * sa for v in holes["major_m"])),
        ("minor_m", tuple(v * sa for v in holes["minor_m"])),
    )
    return hsh.reduced(shell_box(geo, n_cells), shell_params(), key)


def _joint(geo: Geometry, nx: int, ny: int, sr: hsh.Reduced) -> tuple[np.ndarray, np.ndarray]:
    """The joint's rows: per Gauss point on each rim, the board's edge rotation about the rim's
    tangent per Ritz coefficient (omega_board = (w_y, -w_x), so omega . t = w_y t_x - w_x t_y),
    and the shell's (its rim edge's unknown). Returns (L_board (nb, P), L_shell (P, n_q)) and,
    as weights, folded in: each row is scaled by sqrt(its length weight)."""
    g, w = leg.leggauss(2)
    lb, ls = [], []
    x0, x1 = sr.rim_x[:-1], sr.rim_x[1:]
    seg = (x1 - x0) * math.sqrt(1 + geo.db_dx**2)
    for side, sgn in ((0, 1.0), (1, -1.0)):
        t = sr.rim_tangent[side]
        for gi, wi in zip(g, w, strict=True):
            xg = 0.5 * (x0 + x1) + 0.5 * (x1 - x0) * gi
            bs = basis_at(geo, nx, ny, xg, sgn * geo.half_width(xg), pinned_edges=True)
            sq = np.sqrt(0.5 * wi * seg)
            lb.append((bs.fy * t[:, 0] - bs.fx * t[:, 1]) * sq[None, :])
            ls.append(sr.rim_rotation[side] * sq[:, None])
    return np.hstack(lb), np.vstack(ls)


def _quadrature(geo: Geometry, n_cells: int, nq_cell: int, nq_u: int):
    """Composite Gauss in x (n_cells cells, which are also the air's), Gauss in u."""
    gx, wx = leg.leggauss(nq_cell)
    edges = np.linspace(0.0, geo.length_m, n_cells + 1)
    h = np.diff(edges)
    xq = (edges[:-1, None] + 0.5 * h[:, None] * (gx[None, :] + 1)).ravel()
    wxq = (0.5 * h[:, None] * wx[None, :]).ravel()
    cell = np.repeat(np.arange(n_cells), nq_cell)
    gu, wu = leg.leggauss(nq_u)
    return edges, xq, wxq, cell, gu, wu


def _plate_d(geo: Geometry, x: np.ndarray, free: Free):
    """The plate + veneer's bending stiffnesses per unit width at x: D11 (along the board), D22
    (across), D12, D66, and the loss factor of each from its layers' shares."""
    w = hs.load()["body"]["wood"]
    el, er = w["e_grain_pa"], w["e_cross_pa"] * free.cross_grain_scale
    hl, hr = w["loss_grain"] * free.loss_scale, w["loss_cross"] * free.loss_scale
    h = geo.thickness(x)
    t = geo.veneer_m
    nu = w["poisson_grain_cross"]
    nu_rl = nu * er / el
    den = 1.0 - nu * nu_rl

    def layered(e_plate: float, e_veneer: float):
        zn = (e_veneer * t * (0.5 * h + 0.5 * t)) / (e_plate * h + e_veneer * t)
        dp = e_plate * (h**3 / 12 + h * zn**2)
        dv = e_veneer * (t**3 / 12 + t * (0.5 * h + 0.5 * t - zn) ** 2)
        return dp / den, dv / den

    # along the board: the plate's cross direction (R), the veneer's grain (L)
    d11p, d11v = layered(er, el)
    d22p, d22v = layered(el, er)
    d11, d22 = d11p + d11v, d22p + d22v
    eta11 = (d11p * hr + d11v * hl) / d11
    eta22 = (d22p * hl + d22v * hr) / d22
    d12 = nu_rl * el * h**3 / 12 / den
    d66 = w["g_shear_pa"] * (h + t) ** 3 / 12
    mass = w["density_kg_m3"] * (h + t)
    return d11, d22, d12, d66, eta11, eta22, hr, mass


def _bars(geo: Geometry, x: np.ndarray):
    """The two harmonic bars' E I (about the plate's mid-plane: eccentric) and mass per length at x
    (zero beyond their length)."""
    cfg = hs.load()["body"]
    hb = cfg["harmonic_bars"]
    w = cfg["wood"]
    s = np.clip(x / hb["length_m"], 0.0, 1.0)
    on = x <= hb["length_m"]
    ht = hb["height_bass_m"] + (hb["height_treble_m"] - hb["height_bass_m"]) * s
    wd = hb["width_bass_m"] + (hb["width_treble_m"] - hb["width_bass_m"]) * s
    area = ht * wd
    e = 0.5 * geo.thickness(x) + 0.5 * ht
    ei = w["e_grain_pa"] * (wd * ht**3 / 12 + area * e * e)
    mass = w["density_kg_m3"] * area
    return np.where(on, ei, 0.0), np.where(on, mass, 0.0)


def _rib(geo: Geometry, free: Free, xq: np.ndarray, wxq: np.ndarray):
    """The rib's E I, mass, torsional stiffness and rotary inertia per length at the points xq:
    the board's measured equivalent beam (Le Carrou: its means) less the plate's and the bars'
    own, distributed along the board by the straining bar's taper (Bell Fig. 2.4(d): E I as
    width x depth^3, mass as width x depth)."""
    cfg = hs.load()["body"]
    r = cfg["rib"]
    big_l = geo.length_m
    pd = _plate_d(geo, xq, free)
    d11, mass_a = pd[0], pd[7]
    width = 2 * geo.half_width(xq)
    plate_ei = np.sum(wxq * d11 * width) / big_l
    plate_m = np.sum(wxq * mass_a * width) / big_l
    bar_ei, bar_m = _bars(geo, xq)
    bars_ei = 2 * np.sum(wxq * bar_ei) / big_l
    bars_m = 2 * np.sum(wxq * bar_m) / big_l
    ei_total = r["equivalent_e_pa"] * r["equivalent_second_moment_m4"]
    m_total = r["equivalent_density_kg_m3"] * r["equivalent_section_m2"]
    ei = (ei_total - plate_ei - bars_ei) * free.rib_stiffness_scale
    m = m_total - plate_m - bars_m
    if ei <= 0 or m <= 0:
        raise ValueError(f"the rib's share is not positive: E I {ei:.0f}, m {m:.3f}")
    pr = r["profile"]
    s = xq / big_l
    dep = np.interp(s, pr["s"], pr["depth"])
    wid = np.interp(s, pr["s"], pr["width"])
    shape_i = wid * dep**3
    shape_m = wid * dep
    shape_i /= np.sum(wxq * shape_i) / big_l
    shape_m /= np.sum(wxq * shape_m) / big_l
    return (
        ei * shape_i,
        m * shape_m,
        r["torsion_gj_n_m2"] * shape_i,
        r["rotary_inertia_kg_m"] * shape_m,
    )


@cache
def string_axial_stiffness() -> tuple[np.ndarray, np.ndarray]:
    """Each string's longitudinal stiffness on the board's normal, EA sin^2(theta) / L (N/m), and
    its loss factor eta_E (Woodhouse 2023 Sec. 2.1: the longitudinal modes lose eta_E). A wound
    string's EA is its core's (the wrap carries no load: the config's assumption for E I too)."""
    ks, eta = [], []
    for st in hs.load()["strings"]:
        h = hs.string(st["label"])
        d = h.core_diameter_m or h.diameter_m
        ea = h.youngs_modulus_pa * math.pi * d * d / 4
        ks.append(ea * math.sin(math.radians(h.angle_deg)) ** 2 / h.length_m)
        eta.append(h.eta_e)
    return np.array(ks), np.array(eta)


def eyelet_lever_m() -> np.ndarray:
    """How far each string's eyelet (the board's top face) sits above the axis the board turns
    about across the rib: half the board's thickness (Kirchhoff kinematics: a section turns about
    its mid-plane, so a point at height z moves sideways by z times the turn). Provisional: model
    knowledge; the eyelet's own height above the face is ignored."""
    geo = geometry(Free.from_config())
    return 0.5 * geo.thickness(_string_points())


def board_patches(
    geo: Geometry,
    nx: int,
    ny: int,
    pinned: bool,
    n_along: int = N_PATCH_ALONG,
    n_across: int = N_PATCH_ACROSS,
) -> np.ndarray:
    """The board cut into patches on the mapped grid (x along, u = y / b(x) across, equal steps of
    each): each patch's outward volume per unit of each Ritz coefficient, (n_basis, n_patch), by
    3 x 3 Gauss in (x, u) with dA = b(x) dx du. Patch k is (i along, j across),
    k = i n_across + j."""
    g, w = leg.leggauss(3)
    xe = np.linspace(0.0, geo.length_m, n_along + 1)
    ue = np.linspace(-1.0, 1.0, n_across + 1)
    hx, hu = np.diff(xe)[:, None], np.diff(ue)[:, None]
    xg = xe[:-1, None] + 0.5 * hx * (g[None, :] + 1)  # (n_along, 3)
    ug = ue[:-1, None] + 0.5 * hu * (g[None, :] + 1)  # (n_across, 3)
    wx = 0.5 * hx * w[None, :]
    wu = 0.5 * hu * w[None, :]
    # every point (i, j, a, c): x = xg[i, a], u = ug[j, c]
    xx = np.broadcast_to(xg[:, None, :, None], (n_along, n_across, 3, 3))
    uu = np.broadcast_to(ug[None, :, None, :], (n_along, n_across, 3, 3))
    ww = wx[:, None, :, None] * wu[None, :, None, :] * geo.half_width(xx)
    bs = basis_at(geo, nx, ny, xx.ravel(), (uu * geo.half_width(xx)).ravel(), pinned)
    f = bs.f.reshape(nx * ny, n_along * n_across, 9)
    return np.einsum("bkq,kq->bk", f, ww.reshape(n_along * n_across, 9))


@cache
def system(
    free: Free,
    setup: Setup = Setup(),
    nx: int = 24,
    ny: int = 9,
    n_cells: int = 70,
    shell: bool = False,
) -> System:
    """Assemble K and M (board + air + holes) for these free values and this setup: HP2's rigid
    walls, the board's long edges on a rotational spring to ground. ``shell=True``: the shell's
    walls (shell.py), the board's edges joined to its rim (``Free.joint_n_rad``)."""
    cfg = hs.load()["body"]
    geo = geometry(free)
    big_l = geo.length_m
    edges, xq, wxq, cell, gu, wu = _quadrature(geo, n_cells, 4, 2 * ny + 8)
    nu = gu.size
    xx = np.repeat(xq, nu)
    bq = geo.half_width(xq)
    yy = (gu[None, :] * bq[:, None]).ravel()
    wq = (wxq[:, None] * wu[None, :] * bq[:, None]).ravel()  # dx dy = dx (b du)
    pin = free.pinned or shell
    bs = basis_at(geo, nx, ny, xx, yy, pin)
    nb = nx * ny
    d11, d22, d12, d66, eta11, eta22, eta_shear, mass_a = (
        np.repeat(v, nu) if np.ndim(v) else v for v in _plate_d(geo, xq, free)
    )

    def quad(a: np.ndarray, c: np.ndarray, wgt: np.ndarray) -> np.ndarray:
        return (a * wgt) @ c.T

    k11 = quad(bs.fxx, bs.fxx, wq * d11)
    k22 = quad(bs.fyy, bs.fyy, wq * d22)
    k12 = quad(bs.fxx, bs.fyy, wq * d12)
    k12 = k12 + k12.T
    k66 = quad(bs.fxy, bs.fxy, wq * 4 * d66)
    m_plate = quad(bs.f, bs.f, wq * mass_a)
    # the loss-weighted copies (each term's own loss factor at each point)
    k11_eta = quad(bs.fxx, bs.fxx, wq * d11 * eta11)
    k22_eta = quad(bs.fyy, bs.fyy, wq * d22 * eta22)
    # the rib on the centre line
    ei_rib, m_rib, gj_rib, rot_rib = _rib(geo, free, xq, wxq)
    r = cfg["rib"]
    rb = basis_at(geo, nx, ny, xq, np.zeros_like(xq), pin)
    k_rib = quad(rb.fxx, rb.fxx, wxq * ei_rib) + quad(rb.fxy, rb.fxy, wxq * gj_rib)
    m_rib_mat = quad(rb.f, rb.f, wxq * m_rib) + quad(rb.fy, rb.fy, wxq * rot_rib)
    # the harmonic bars at +- 'across' of the half-width
    hb = cfg["harmonic_bars"]
    bar_ei, bar_m = _bars(geo, xq)
    k_bar = np.zeros((nb, nb))
    m_bar = np.zeros((nb, nb))
    for side in (-1.0, 1.0):
        bb = basis_at(geo, nx, ny, xq, side * hb["across"] * bq, pin)
        k_bar += quad(bb.fxx, bb.fxx, wxq * bar_ei)
        m_bar += quad(bb.f, bb.f, wxq * bar_m)
    m_board = m_plate + m_rib_mat + m_bar
    for x0, y0, kg in setup.masses:
        pb = basis_at(geo, nx, ny, np.array([x0]), np.array([y0]), pin)
        m_board += kg * np.outer(pb.f[:, 0], pb.f[:, 0])
    k_edge = np.zeros((nb, nb))
    if pin and not shell:  # the long edges' rotational spring: k_theta along each edge, ~ w_y^2
        ds = wxq * math.sqrt(1 + geo.db_dx**2)
        for side in (-1.0, 1.0):
            eb = basis_at(geo, nx, ny, xq, side * bq, pin)
            k_edge += quad(eb.fy, eb.fy, ds * free.edge_rotation_n_rad)
    k_str = np.zeros((nb, nb))
    k_str_eta = np.zeros((nb, nb))
    if setup.strings_axial:
        ks, eta = string_axial_stiffness()
        sb = basis_at(geo, nx, ny, _string_points(), np.zeros(ks.size), pin).f
        k_str = (sb * ks[None, :]) @ sb.T
        k_str_eta = (sb * (ks * eta)[None, :]) @ sb.T
    k_board = k11 + k22 + k12 + k66 + k_rib + k_bar + k_edge + k_str
    loss = hs.load()["body"]["wood"]
    k_parts = {
        "plate_along": (k11, None, k11_eta),
        "plate_across": (k22, None, k22_eta),
        "plate_coupling": (k12, loss["loss_cross"] * free.loss_scale, None),
        "plate_twist": (k66, eta_shear, None),
        "rib": (k_rib, r["loss"] * free.loss_scale, None),
        "bars": (k_bar, loss["loss_grain"] * free.loss_scale, None),
        "edges": (k_edge, loss["loss_cross"] * free.loss_scale, None),
        "strings_axial": (k_str, None, k_str_eta),
    }
    # the board's outward volume over each air cell
    vol_board = np.zeros((n_cells, nb))
    fw = bs.f * wq
    cell_pt = np.repeat(cell, nu)
    for k in range(n_cells):
        vol_board[k] = fw[:, cell_pt == k].sum(axis=1)
    # the air: cells along the box, flows between them, the holes
    box = cfg["box"]
    holes = cfg["holes"]
    xc = 0.5 * (edges[:-1] + edges[1:])
    dx = np.diff(edges)
    w_c = 2 * geo.half_width(xc)
    # a half-ellipse section, width w and depth ratio * w: S = pi ratio w^2 / 4, scaled to the
    # volume
    ratio = box["air_volume_m3"] / np.sum(math.pi * w_c**2 / 4 * dx)
    area = math.pi * ratio * w_c**2 / 4
    v_cell = area * dx
    xf = edges[1:-1]
    area_f = math.pi * ratio * (2 * geo.half_width(xf)) ** 2 / 4
    dx_f = np.diff(xc)
    n_flow = n_cells - 1
    n_holes = 0 if setup.holes_closed else len(holes["major_m"])
    sr = shell_reduced(geo, n_cells, free.holes_area_scale) if shell else None
    ns = sr.omega.size if sr is not None else 0
    na0 = nb + ns  # the air's first dof
    ndof = na0 + n_flow + n_holes
    g = np.zeros((n_cells, ndof))
    g[:, :nb] = -vol_board
    if sr is not None:
        g[
            :, nb:na0
        ] = -sr.cell_volume  # the shell's outward motion grows the cavity, as the board's
    for j in range(n_flow):
        g[j, na0 + j] = -1.0  # out of cell j
        g[j + 1, na0 + j] = 1.0  # into cell j + 1
    m = np.zeros((ndof, ndof))
    m[:nb, :nb] = m_board
    m[nb:na0, nb:na0] = np.eye(ns)
    m[na0 : na0 + n_flow, na0 : na0 + n_flow] = np.diag(RHO_AIR * dx_f / area_f)
    hole_rows, hole_resist = [], []
    volume_row = np.zeros(ndof)
    volume_row[:nb] = vol_board.sum(axis=0)
    if sr is not None:
        volume_row[nb:na0] = sr.cell_volume.sum(axis=0)
    for i in range(n_holes):
        a_h = math.pi * holes["major_m"][i] * holes["minor_m"][i] / 4 * free.holes_area_scale
        a_eq = math.sqrt(a_h / math.pi)
        l_eff = holes["wall_m"] + free.end_correction * a_eq
        if i == n_holes - 1:
            l_eff += setup.chimney_m
        k_cell = min(int(holes["along"][i] * n_cells), n_cells - 1)
        row = na0 + n_flow + i
        g[k_cell, row] = -1.0
        m[row, row] = RHO_AIR * l_eff / a_h
        volume_row[row] = 1.0
        # perimeter of the ellipse (Ramanujan), scaled with the area's sqrt
        sa = math.sqrt(free.holes_area_scale)
        a2, b2 = 0.5 * holes["major_m"][i] * sa, 0.5 * holes["minor_m"][i] * sa
        hh = ((a2 - b2) / (a2 + b2)) ** 2
        perim = math.pi * (a2 + b2) * (1 + 3 * hh / (10 + math.sqrt(4 - 3 * hh)))
        hole_rows.append(row)
        hole_resist.append(RHO_AIR * perim * l_eff / a_h**2)
    k = g.T @ np.diag(RHO_AIR * C_AIR**2 / (v_cell * free.box_compliance_scale)) @ g
    k[:nb, :nb] += k_board
    k_full = {}
    shell_panel = None
    if sr is not None:
        k_sh = np.diag(sr.omega**2)
        k[nb:na0, nb:na0] += k_sh
        k_full["shell"] = (k_sh, sr.loss, slice(nb, na0))
        # the joint: k_j / 2 sum (omega_board . t - omega_shell . t)^2 along both rims
        lb, ls = _joint(geo, nx, ny, sr)
        jm = np.zeros((na0, na0))
        jm[:nb, :nb] = lb @ lb.T
        jm[nb:, nb:] = ls.T @ ls
        jm[:nb, nb:] = -lb @ ls
        jm[nb:, :nb] = jm[:nb, nb:].T
        jm *= free.joint_n_rad
        k[:na0, :na0] += jm
        k_full["joint"] = (jm, loss["loss_cross"] * free.loss_scale, slice(0, na0))
        shell_panel = np.zeros((sr.panel_volume.shape[0], ndof))
        shell_panel[:, nb:na0] = sr.panel_volume
    # the radiating sources: the board in N_SRC strips along it (on its face), each hole on the
    # back (the box's depth behind the board), the shell in N_SRC strips (on the back's middle)
    groups = np.array_split(np.arange(n_cells), N_SRC)
    rows, pos = [], []
    for grp in groups:
        row = np.zeros(ndof)
        row[:nb] = vol_board[grp].sum(axis=0)
        rows.append(row)
        pos.append([xc[grp].mean(), 0.0, 0.0])
    depth = ratio * w_c  # the half-ellipse section's depth
    for i, row_i in enumerate(hole_rows):
        row = np.zeros(ndof)
        row[row_i] = 1.0
        xh = holes["along"][i] * big_l
        rows.append(row)
        pos.append([xh, 0.0, -float(np.interp(xh, xc, depth))])
    if sr is not None:  # only with the shell: the rigid box's sources stay HP2's
        for grp in groups:
            row = np.zeros(ndof)
            row[nb:na0] = sr.cell_volume[grp].sum(axis=0)
            rows.append(row)
            pos.append([xc[grp].mean(), 0.0, -float(depth[grp].mean())])
    return System(
        k=k,
        m=m,
        k_parts=k_parts,
        n_board=nb,
        volume_row=volume_row,
        src_rows=np.array(rows),
        src_pos=np.array(pos),
        hole_rows=hole_rows,
        hole_resist=hole_resist,
        geo=geo,
        nx=nx,
        ny=ny,
        pinned=pin,
        n_shell=ns,
        k_full=k_full,
        shell_panel=shell_panel,
    )


# --- the modes ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class BodyModes:
    """The body's modes: frequency, damping ratio, mass-normalised shape at the strings and the
    named points, net outward volume per unit modal coordinate, and where each came from."""

    f_hz: np.ndarray
    zeta: np.ndarray
    phi_strings: np.ndarray  # (n_modes, 47), board-normal displacement per unit modal coordinate
    phi_points: dict  # name -> (n_modes,)
    src_volume: np.ndarray  # (n_modes, n_src): outward volume of each radiating source
    src_pos: np.ndarray  # (n_src, 3)
    kind: np.ndarray  # 'board' (Ritz, with the air), 'whole' (measured whole-body), 'stat'
    detail: dict = field(default_factory=dict)  # per-mode diagnostics (Ritz modes only)
    slope_strings: np.ndarray | None = None  # (n_modes, 47): dw/dy at the attachments (rad/m)
    # HP4's sources (radiation.py), (n_modes, n_patch + 5 + 14 + n_back + 14): the board's patches
    # (Ritz modes), the holes (Ritz and statistical modes), HP2's strips (statistical modes only,
    # whose volumes are drawn per strip), the shell's back panels (Ritz modes) and its strips
    # (statistical modes). The whole-body modes move no volume.
    rad_volume: np.ndarray | None = None

    @property
    def volume_m3(self) -> np.ndarray:
        """The net outward volume per unit modal coordinate."""
        return self.src_volume.sum(axis=1)

    @property
    def omega(self) -> np.ndarray:
        return 2 * math.pi * self.f_hz

    def _shape(self, at: int | str) -> np.ndarray:
        return self.phi_points[at] if isinstance(at, str) else self.phi_strings[:, at]

    def _den(self, f_hz: np.ndarray) -> np.ndarray:
        w = 2j * math.pi * np.asarray(f_hz, dtype=float)[:, None]
        wm = self.omega[None, :]
        return wm * wm + w * w + 2 * self.zeta[None, :] * wm * w  # (s^2 + 2 z w s + w^2)

    def admittance(
        self, f_hz: np.ndarray, at: int | str, drive: int | str | None = None
    ) -> np.ndarray:
        """Velocity at ``at`` per unit force at ``drive`` (default: the same point), m/s/N.
        Strings by index (0 = string 00 ... 46 = string 45), points by name ('p23', 'p34')."""
        a = self._shape(at)
        d = a if drive is None else self._shape(drive)
        s = 2j * math.pi * np.asarray(f_hz, dtype=float)
        return s * ((a * d)[None, :] / self._den(f_hz)).sum(axis=1)

    def port_admittance(self, f_hz: float, ports: np.ndarray) -> np.ndarray:
        """The (P, P) admittance between ports at one frequency: velocity along port i per unit
        force along port j. ``ports`` (P, n_modes): each port's displacement per unit modal
        coordinate (a string's normal share, or its eyelet's sideways share)."""
        s = 2j * math.pi * float(f_hz)
        den = self._den(np.array([f_hz]))[0]
        return s * (ports / den[None, :]) @ ports.T

    def pressure_ports(
        self, f_hz: np.ndarray, ports: np.ndarray, forces: np.ndarray, mic_m=MIC_M
    ) -> np.ndarray:
        """``pressure`` for several ports at once: ``forces`` (P, len(f)) the force spectrum at
        each port, ``ports`` (P, n_modes) as in ``port_admittance``."""
        f = np.asarray(f_hz, dtype=float)
        s = 2j * math.pi * f
        r = np.linalg.norm(self.src_pos - np.asarray(mic_m)[None, :], axis=1)
        prop = np.exp(-s[:, None] * r[None, :] / C_AIR) / r[None, :]  # (freqs, n_src)
        coef = prop @ self.src_volume.T  # (freqs, modes)
        modal_force = forces.T @ ports  # (freqs, modes)
        out = (coef * modal_force / self._den(f)).sum(axis=1)
        return RHO_AIR / (4 * math.pi) * s * s * out

    def pressure(self, f_hz: np.ndarray, drive: int | str, mic_m=MIC_M) -> np.ndarray:
        """The provisional sound, Pa per N at ``drive``: the sources (the board's strips, the
        holes) as monopoles, p = rho / (4 pi) sum Q_i' e^{-jk r_i} / r_i at the microphone.
        Right at low frequency (Le Carrou 2010: omnidirectional below ~220 Hz); a board strip's
        cross-width cancellation and the directivity above are HP4's."""
        d = self._shape(drive)
        f = np.asarray(f_hz, dtype=float)
        s = 2j * math.pi * f
        r = np.linalg.norm(self.src_pos - np.asarray(mic_m)[None, :], axis=1)
        prop = np.exp(-s[:, None] * r[None, :] / C_AIR) / r[None, :]  # (freqs, n_src)
        coef = prop @ (self.src_volume * d[:, None]).T  # (freqs, modes)
        out = (coef / self._den(f)).sum(axis=1)
        return RHO_AIR / (4 * math.pi) * s * s * out


def _string_points() -> np.ndarray:
    return np.array([s["position_m"] for s in hs.load()["strings"]])


def _whole_body_shape(name: str, x: np.ndarray, y: np.ndarray, geo: Geometry) -> np.ndarray:
    """The whole-body modes' board-normal shapes (max 1): 'rigid' a rotation about the base,
    'pinned_free_n' the n-th flexible mode of a beam pinned at the base, free at the top
    (beta L = 3.9266, 7.0686), uniform across; 'torsion' the box twisting about its axis, the
    board turning about its centre line (y / b) by sin(pi x / L) (Le Carrou 2007 Fig. 4, mode 5:
    its nodal line is the centre line)."""
    big_l = geo.length_m
    s = x / big_l
    if name == "rigid":
        return s
    if name == "torsion":
        return y / geo.half_width(x) * np.sin(math.pi * s)
    bl = {"pinned_free_1": 3.9266, "pinned_free_2": 7.0686}[name]
    z = bl * s
    phi = np.sin(z) / math.sin(bl) + np.sinh(z) / math.sinh(bl)
    grid = np.linspace(0, 1, 401) * bl
    norm = np.max(np.abs(np.sin(grid) / math.sin(bl) + np.sinh(grid) / math.sinh(bl)))
    return phi / norm


def _damping(
    sys_: System, phi: np.ndarray, omega: np.ndarray, free: Free
) -> tuple[np.ndarray, dict]:
    """The damping ratio of each mode, and its parts."""
    nb = sys_.n_board
    a = phi[:nb]
    u_total = 0.5 * np.einsum("im,ij,jm->m", phi, sys_.k, phi)
    eta_num = np.zeros(phi.shape[1])
    u_struct = np.zeros(phi.shape[1])
    for name, (kmat, eta, keta) in sys_.k_parts.items():
        u = 0.5 * np.einsum("im,ij,jm->m", a, kmat, a)
        if name != "strings_axial":  # the extra loss is the wood's and the mounting's
            u_struct += u
        if keta is not None:
            eta_num += 0.5 * np.einsum("im,ij,jm->m", a, keta, a)
        else:
            eta_num += eta * u
    u_shell = np.zeros(phi.shape[1])
    for kmat, eta, sl in sys_.k_full.values():  # the shell and its joint to the board
        u = 0.5 * np.einsum("im,ij,jm->m", phi[sl], kmat, phi[sl])
        u_struct += u
        u_shell += u
        eta_num += eta * u
    zeta_mat = 0.5 * eta_num / u_total
    zeta_extra = 0.5 * free.extra_loss * u_struct / u_total
    # radiation: the sources' mutual radiation resistance, rho w^2 / (4 pi c) sinc(k d_ij) (free
    # field), so a mode whose sources cancel (a dipole between holes, a board mode's strips)
    # radiates less than its parts but more than its net volume alone
    vs = sys_.src_rows @ phi  # (n_src, modes)
    dist = np.linalg.norm(sys_.src_pos[:, None, :] - sys_.src_pos[None, :, :], axis=2)
    zeta_rad = np.empty_like(omega)
    for i, w in enumerate(omega):
        sinc = np.sinc(w * dist / C_AIR / math.pi)  # sin(kd) / kd
        zeta_rad[i] = RHO_AIR * w * float(vs[:, i] @ sinc @ vs[:, i]) / (8 * math.pi * C_AIR)
    zeta_visc = np.zeros_like(omega)
    for row, rf in zip(sys_.hole_rows, sys_.hole_resist, strict=True):
        r = rf * np.sqrt(omega * NU_AIR / 2)
        zeta_visc += r * phi[row] ** 2 / (2 * omega)
    parts = {
        "material": zeta_mat,
        "extra": zeta_extra,
        "radiation": zeta_rad,
        "holes_viscous": zeta_visc,
        "strain_share_structure": u_struct / u_total,
        "strain_share_shell": u_shell / u_total,
    }
    return zeta_mat + zeta_extra + zeta_rad + zeta_visc, parts


@dataclass(frozen=True)
class Options:
    """How the modes are made (not the instrument: ``Free`` and ``Setup`` are)."""

    nx: int = 24
    ny: int = 9
    n_cells: int = 70
    reach_hz: float = 2500.0  # the Ritz modes kept; statistical ones above
    stat_to_hz: float = 12_000.0
    whole_body: bool = True
    # the shell (shell.py): off by default. Built and measured 2026-12-05, it barely moves at
    # T1 / A0 and changes the middle strings' partials ~1 dB (reports/strings/harp/shell/README.md)
    shell: bool = False


@cache
def modes(
    free: Free | None = None, setup: Setup = Setup(), unit: int = 0, opt: Options = Options()
) -> BodyModes:
    """The body's modes for these free values (the config's by default) and this harp (``unit``)."""
    free = free or Free.from_config()
    cfg = hs.load()["body"]
    sys_ = system(free, setup, opt.nx, opt.ny, opt.n_cells, opt.shell)
    w2, phi = linalg.eigh(sys_.k, sys_.m)
    w2 = np.maximum(w2, 0.0)
    keep = (w2 > (2 * math.pi * 5.0) ** 2) & (w2 < (2 * math.pi * opt.reach_hz) ** 2)
    w2, phi = w2[keep], phi[:, keep]
    omega = np.sqrt(w2)
    zeta, parts = _damping(sys_, phi, omega, free)
    geo = sys_.geo
    xs = _string_points()
    pts = cfg["points"]
    names = ["p23", "p34"]
    px = np.array([pts[n][0] for n in names])
    py = np.array([pts[n][1] for n in names])
    allx = np.concatenate([xs, px])
    ally = np.concatenate([np.zeros_like(xs), py])
    bp = basis_at(geo, sys_.nx, sys_.ny, allx, ally, sys_.pinned)
    fb = bp.f  # (nb, points)
    shape = phi[: sys_.n_board].T @ fb  # (modes, points)
    slope = (
        phi[: sys_.n_board].T @ bp.fy[:, : xs.size]
    )  # (modes, strings): dw/dy on the centre line
    vol = (sys_.src_rows @ phi).T  # (modes, n_src): board strips, holes, (shell strips)
    hole_vol = np.array([phi[r] for r in sys_.hole_rows]).T if sys_.hole_rows else None
    n_patch = N_PATCH_ALONG * N_PATCH_ACROSS
    n_h = len(sys_.hole_rows)
    with_shell = sys_.shell_panel is not None
    n_back = N_PATCH_ALONG * SHELL_AROUND
    patch = phi[: sys_.n_board].T @ board_patches(geo, sys_.nx, sys_.ny, sys_.pinned)
    z_s = np.zeros((omega.size, N_SRC))
    rad = [np.hstack([patch, vol[:, N_SRC : N_SRC + n_h], z_s])]
    if with_shell:  # the shell's back panels, then its strips (statistical modes only)
        rad[0] = np.hstack([rad[0], (sys_.shell_panel @ phi).T, z_s])
    f = omega / (2 * math.pi)
    kinds = ["board"] * f.size
    detail = {
        "zeta_parts": parts,
        "hole_volume": hole_vol,
        "board_volume": sys_.volume_row[: sys_.n_board] @ phi[: sys_.n_board],
        # each mode's kinetic energy share in the holes' air (mass-normalised: of 1)
        "hole_kinetic": sum(
            (sys_.m[r, r] * phi[r] ** 2 for r in sys_.hole_rows), np.zeros(phi.shape[1])
        ),
        # the shell's share (its reduced coordinates are mass-normalised: M = I)
        "shell_kinetic": (phi[sys_.n_board : sys_.n_board + sys_.n_shell] ** 2).sum(axis=0),
    }
    f_list, z_list = [f], [zeta]
    s_list, v_list = [shape], [vol]
    d_list = [slope]
    if opt.whole_body:
        wb = cfg["whole_body_modes"]
        for fh, zt, nm, mass in zip(
            wb["f_hz"], wb["damping"], wb["shapes"], free.whole_body_mass_kg, strict=True
        ):
            sh = _whole_body_shape(nm, allx, ally, geo) / math.sqrt(mass)
            # across the centre line only the torsion turns: (y / b) sin(pi s) -> sin(pi s) / b
            dsh = (
                np.sin(math.pi * xs / geo.length_m) / geo.half_width(xs)
                if nm == "torsion"
                else np.zeros(xs.size)
            ) / math.sqrt(mass)
            d_list.append(dsh[None, :])
            f_list.append(np.array([fh]))
            z_list.append(np.array([zt]))
            s_list.append(sh[None, :])
            v_list.append(np.zeros((1, vol.shape[1])))
            rad.append(np.zeros((1, rad[0].shape[1])))
            kinds.append("whole")
    stat = _statistical(f, zeta, shape, vol, allx, opt, unit)
    if stat is not None:
        fs_, zs_, ss_, vs_ = stat
        d_list.append(_statistical_slope(f, slope, xs, fs_, opt, unit))
        f_list.append(fs_)
        z_list.append(zs_)
        s_list.append(ss_)
        v_list.append(vs_)
        parts = [np.zeros((fs_.size, n_patch)), vs_[:, N_SRC : N_SRC + n_h], vs_[:, :N_SRC]]
        if with_shell:
            parts += [np.zeros((fs_.size, n_back)), vs_[:, N_SRC + n_h :]]
        rad.append(np.hstack(parts))
        kinds += ["stat"] * fs_.size
    f_all = np.concatenate(f_list)
    z_all = np.concatenate(z_list)
    s_all = np.concatenate(s_list, axis=0)
    v_all = np.concatenate(v_list, axis=0)
    d_all = np.concatenate(d_list, axis=0)
    n_s = xs.size
    order = np.argsort(f_all, kind="stable")
    return BodyModes(
        f_hz=f_all[order],
        zeta=z_all[order],
        phi_strings=s_all[order, :n_s],
        phi_points={n: s_all[order, n_s + i] for i, n in enumerate(names)},
        src_volume=v_all[order],
        src_pos=sys_.src_pos,
        kind=np.array(kinds)[order],
        detail=detail,
        slope_strings=d_all[order],
        rad_volume=np.concatenate(rad, axis=0)[order],
    )


def _statistical(f, zeta, shape, vol, allx, opt: Options, unit: int):
    """Statistical modes from the Ritz model's reach up: spacing, damping, the mean square shape
    at each point and the rms volume of its top octave, each mode's shape along the board a sine
    of the local bending wavenumber (the rib's, k ~ sqrt(w)) with a random phase."""
    top = (f > opt.reach_hz / 2) & (f <= opt.reach_hz)
    if opt.stat_to_hz <= opt.reach_hz or top.sum() < 4:
        return None
    g = np.random.default_rng([unit, zlib.crc32(b"harp body")])
    spacing = (opt.reach_hz / 2) / top.sum()
    ms = np.mean(shape[top] ** 2, axis=0)  # the mean square shape per point
    v_rms = np.sqrt(np.mean(vol[top] ** 2, axis=0))  # per source
    z_mean = float(np.exp(np.mean(np.log(zeta[top]))))
    # the wavenumber along the board at the reach from the Ritz modes' zero crossings would be
    # better; here the rib beam's dispersion scaled to it: k(f) = k_reach sqrt(f / f_reach)
    k_reach = _wavenumber_at_reach(f[top], shape[top], allx)
    fr, zr, sr, vr = [], [], [], []
    fc = opt.reach_hz
    while True:
        fc += spacing * g.rayleigh(math.sqrt(2 / math.pi))
        if fc > opt.stat_to_hz:
            break
        k = k_reach * math.sqrt(fc / opt.reach_hz)
        ph = g.uniform(0, 2 * math.pi)
        sr.append(np.sqrt(2 * ms) * np.sin(k * allx + ph))  # mean square ms over the phases
        fr.append(fc)
        zr.append(z_mean * math.exp(0.2 * g.standard_normal()))
        vr.append(v_rms * g.standard_normal(v_rms.size))
    if not fr:
        return None
    return np.array(fr), np.array(zr), np.array(sr), np.array(vr)


def _statistical_slope(
    f: np.ndarray, slope: np.ndarray, xs: np.ndarray, f_stat: np.ndarray, opt: Options, unit: int
) -> np.ndarray:
    """The statistical modes' slope across the board at the strings: the Ritz top band's mean
    square at each string, a sine along the board with its own random phase. Its own random
    stream, so the shapes and volumes drawn by ``_statistical`` stay as they were."""
    top = (f > opt.reach_hz / 2) & (f <= opt.reach_hz)
    g = np.random.default_rng([unit, zlib.crc32(b"harp body slope")])
    ms = np.mean(slope[top] ** 2, axis=0)
    k_reach = _wavenumber_at_reach(f[top], slope[top], xs)
    out = np.empty((f_stat.size, xs.size))
    for i, fc in enumerate(f_stat):
        k = k_reach * math.sqrt(fc / opt.reach_hz)
        out[i] = np.sqrt(2 * ms) * np.sin(k * xs + g.uniform(0, 2 * math.pi))
    return out


def _wavenumber_at_reach(f: np.ndarray, shape: np.ndarray, allx: np.ndarray) -> float:
    """The mean wavenumber along the strings' line of the Ritz modes in the top band: pi times
    the sign changes per metre along the attachments."""
    n_s = _string_points().size
    x = allx[:n_s]
    order = np.argsort(x)
    sh = shape[:, :n_s][:, order]
    span = x.max() - x.min()
    changes = np.mean(np.sum(np.abs(np.diff(np.sign(sh), axis=1)) > 0, axis=1))
    return max(math.pi * (changes + 1) / span, 1.0)


# --- the body driven ---------------------------------------------------------------------------


def string_index(label: str | int) -> int:
    return hs.string(label).index


def body_sigma(s: hs.HarpString, m: hs.Modes, b: BodyModes) -> np.ndarray:
    """The decay rate (1/s) each string mode loses into the body at its attachment: the string's
    end force T k + EI k^3 per unit modal displacement, projected on the board's normal by the
    string's angle (cos theta: the in-plane polarization's force is perpendicular to the
    string), into Re Y there:  sigma = Re(Y) g^2 cos^2(theta) / (2 M w^2)."""
    y = b.admittance(m.f_hz, s.index)
    g = m.bridge_force_gain() * math.cos(math.radians(s.angle_deg))
    return np.maximum(y.real, 0.0) * g * g / (2 * m.modal_mass_kg * m.omega**2)


def drive(
    b: BodyModes,
    force: np.ndarray,
    at: int | str,
    fs: float,
    out: str = "pressure",
    tail_s: float = 0.0,
) -> np.ndarray:
    """The body's response to a force history at ``at`` (exact for the linear body: the
    frequency response times the force's spectrum, zero-padded so the body's ring fits).
    ``out``: 'pressure' (Pa at 1 m, the monopole) or 'velocity' (m/s at the same point)."""
    n = force.size + int(tail_s * fs)
    nfft = 1 << int(math.ceil(math.log2(n + int(4.0 * fs))))
    spec = np.fft.rfft(force, nfft)
    fr = np.fft.rfftfreq(nfft, 1 / fs)
    h = np.zeros(fr.size, dtype=complex)
    step = 8192
    for lo in range(0, fr.size, step):
        ff = fr[lo : lo + step]
        h[lo : lo + step] = b.pressure(ff, at) if out == "pressure" else b.admittance(ff, at)
    y = np.fft.irfft(spec * h, nfft)
    return y[:n]


_PLUCK = hs.Pluck()


def pluck_on_body(
    s: hs.HarpString,
    p: hs.Pluck = _PLUCK,
    b: BodyModes | None = None,
    seconds: float = 4.0,
    fs: float = 48_000.0,
    out: str = "pressure",
) -> tuple[np.ndarray, hs.Release]:
    """The string plucked on the body (HP2: one way): its modes lose the body's share at its
    attachment, its board force (normal component) drives the body. The coupling both ways
    (Udwadia-Kalaba, the strings' sympathy) is HP3."""
    b = b or modes()
    m = s.modes(min(hs.F_MAX_HZ, 0.45 * fs))
    m2 = replace(m, sigma=m.sigma + body_sigma(s, m, b))
    force, rel = hs.pluck(s, p, seconds=seconds, fs=fs, modes=m2)
    f_normal = force * math.cos(math.radians(s.angle_deg))
    y = drive(b, f_normal, s.index, fs, out)
    return y[: force.size], rel


def knock(
    b: BodyModes,
    at: int | str,
    force_n: float = 20.0,
    contact_s: float = 0.5e-3,
    seconds: float = 2.0,
    fs: float = 48_000.0,
    out: str = "pressure",
) -> np.ndarray:
    """A knuckle's knock on the board at ``at``: a half-sine force ``contact_s`` long (the contact
    time is provisional: model knowledge, bone under thin skin on a hard board, well under a
    millisecond; at 0.3-1.5 ms the knock's spectrum stays dominated by the body's T1 / A0 region
    either way (reports/strings/harp/hp2/README.md). The force only sets the level, which the
    listening matches)."""
    n = int(round(seconds * fs))
    t = np.arange(n) / fs
    f = np.where(t < contact_s, force_n * np.sin(math.pi * t / contact_s), 0.0)
    return drive(b, f, at, fs, out)[:n]
