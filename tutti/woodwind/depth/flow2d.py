"""Resolved flow through the double reed's slit: 2D compressible Navier-Stokes (the reed-deep
spike, docs/woodwind/REED_MOUTH_DEEP_PLAN.md D0-D1). The Python reference of
``crates/tutti-deep``'s kernel.

The scheme (one structured block, cell-centred finite volumes):

- conserved (rho, rho u, rho v, E) of an ideal gas (air: gamma 1.4, R 287.05 J/kg/K), viscosity
  constant (MU, air at 20 C), heat conduction at Prandtl 0.71;
- inviscid fluxes: HLLC (Toro, Spruce & Speares 1994; Einfeldt's wave speeds) on MUSCL states of the
  primitives (van Leer's limiter, index space); first order at wall and symmetry faces, which then
  pass no mass exactly;
- viscous fluxes: face gradients = the mean of the cells' Green-Gauss gradients, corrected along
  the line joining the cells' centres (the jump between them), so a wall face sees
  (u_wall - u_cell) over the centre's distance;
- time: SSP-RK2 (Heun). Moving grids (ALE): each face's swept area over the step enters both stages,
  which keeps a uniform flow uniform to round-off on any motion (the geometric conservation law);
- boundaries by two ghost layers: WALL (no-slip, moving with the grid, adiabatic), SYM (slip: the
  slit's mid-plane), INLET (total pressure and temperature, flow normal to the boundary, the static
  pressure from the cell inside), OUTLET (static pressure; the rest from inside).

The grid is affine in one scalar, the gap h: vertices = P0 + h Q (``Mesh``). Geometries that move
(the blades closing) are built so: the blade's wall points move linearly with h and each grid line
keeps its distribution between the wall and a fixed far point. The Rust kernel takes P0, Q and h(t).

Units SI; pressures absolute inside, gauge (re P_ATM) at the interfaces that say so.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

GAMMA = 1.4
R_GAS = 287.05  # J/kg/K, dry air (any table)
CP = GAMMA * R_GAS / (GAMMA - 1)
MU = 1.81e-5  # Pa s, air at 20 C (any table; the engine's MU_AIR)
PR = 0.71  # air's Prandtl number (any table)
K_TH = MU * CP / PR
P_ATM = 101325.0
T_ATM = 293.15  # 20 C: rho 1.204 kg/m^3, the engine's RHO 1.2
NG = 2  # ghost layers

WALL, SYM, INLET, OUTLET = 0, 1, 2, 3


@dataclass
class Mesh:
    """Vertices (ni+1, nj+1) = (x0 + h qx, y0 + h qy); i along the wall (xi), j away from it (eta,
    j = 0 the wall side, 'south'). Boundary types per face: south / north (ni,),
    west / east (nj,)."""

    x0: np.ndarray
    y0: np.ndarray
    qx: np.ndarray
    qy: np.ndarray
    south: np.ndarray
    north: np.ndarray
    west: np.ndarray
    east: np.ndarray
    info: dict = field(default_factory=dict)

    @property
    def ni(self) -> int:
        return self.x0.shape[0] - 1

    @property
    def nj(self) -> int:
        return self.x0.shape[1] - 1

    def vertices(self, h: float) -> tuple[np.ndarray, np.ndarray]:
        return self.x0 + h * self.qx, self.y0 + h * self.qy


# --- geometry of one grid ------------------------------------------------------------------------


@dataclass
class Geom:
    xc: np.ndarray  # (ni, nj) centres
    yc: np.ndarray
    area: np.ndarray
    six: np.ndarray  # (ni+1, nj) i-faces' normals x length, pointing +i
    siy: np.ndarray
    sjx: np.ndarray  # (ni, nj+1) j-faces', pointing +j
    sjy: np.ndarray
    xcp: np.ndarray  # (ni+4, nj+4) centres with the ghosts mirrored across their faces
    ycp: np.ndarray


def geometry(xv: np.ndarray, yv: np.ndarray) -> Geom:
    ni, nj = xv.shape[0] - 1, xv.shape[1] - 1
    xa, ya = xv[:-1, :-1], yv[:-1, :-1]
    xb, yb = xv[1:, :-1], yv[1:, :-1]
    xc_, yc_ = xv[1:, 1:], yv[1:, 1:]
    xd, yd = xv[:-1, 1:], yv[:-1, 1:]
    area = 0.5 * ((xc_ - xa) * (yd - yb) - (xd - xb) * (yc_ - ya))
    xc = 0.25 * (xa + xb + xc_ + xd)
    yc = 0.25 * (ya + yb + yc_ + yd)
    dxi = xv[:, 1:] - xv[:, :-1]
    dyi = yv[:, 1:] - yv[:, :-1]
    six, siy = dyi, -dxi
    dxj = xv[1:, :] - xv[:-1, :]
    dyj = yv[1:, :] - yv[:-1, :]
    sjx, sjy = -dyj, dxj
    xcp = np.zeros((ni + 2 * NG, nj + 2 * NG))
    ycp = np.zeros_like(xcp)
    xcp[NG:-NG, NG:-NG] = xc
    ycp[NG:-NG, NG:-NG] = yc

    def mirror(px, py, fx0, fy0, fx1, fy1):
        ex, ey = fx1 - fx0, fy1 - fy0
        ll = ex * ex + ey * ey
        s = ((px - fx0) * ex + (py - fy0) * ey) / ll
        qx, qy = fx0 + s * ex, fy0 + s * ey
        return 2 * qx - px, 2 * qy - py

    for k in (1, 2):
        # west (i = 0 face line), east (i = ni)
        gx, gy = mirror(xc[k - 1, :], yc[k - 1, :], xv[0, :-1], yv[0, :-1], xv[0, 1:], yv[0, 1:])
        xcp[NG - k, NG:-NG], ycp[NG - k, NG:-NG] = gx, gy
        gx, gy = mirror(xc[-k, :], yc[-k, :], xv[-1, :-1], yv[-1, :-1], xv[-1, 1:], yv[-1, 1:])
        xcp[NG + ni - 1 + k, NG:-NG], ycp[NG + ni - 1 + k, NG:-NG] = gx, gy
        gx, gy = mirror(xc[:, k - 1], yc[:, k - 1], xv[:-1, 0], yv[:-1, 0], xv[1:, 0], yv[1:, 0])
        xcp[NG:-NG, NG - k], ycp[NG:-NG, NG - k] = gx, gy
        gx, gy = mirror(xc[:, -k], yc[:, -k], xv[:-1, -1], yv[:-1, -1], xv[1:, -1], yv[1:, -1])
        xcp[NG:-NG, NG + nj - 1 + k], ycp[NG:-NG, NG + nj - 1 + k] = gx, gy
    return Geom(xc, yc, area, six, siy, sjx, sjy, xcp, ycp)


def swept(xo, yo, xn, yn) -> tuple[np.ndarray, np.ndarray]:
    """Areas swept by the i-faces (ni+1, nj) and j-faces (ni, nj+1) from old to new vertices,
    positive along each face's normal (+i / +j)."""

    def quad(ax, ay, bx, by, cx, cy, dx, dy):  # shoelace a, b, c, d
        return 0.5 * ((cx - ax) * (dy - by) - (dx - bx) * (cy - ay))

    # i-face from v(i, j) to v(i, j+1): swept = area(old_a, new_a, new_b, old_b)
    wi = quad(
        xo[:, :-1], yo[:, :-1], xn[:, :-1], yn[:, :-1], xn[:, 1:], yn[:, 1:], xo[:, 1:], yo[:, 1:]
    )
    # j-face from v(i, j) to v(i+1, j), normal +j = left of a -> b:
    # swept = area(old_a, old_b, new_b, new_a)
    wj = quad(
        xo[:-1, :], yo[:-1, :], xo[1:, :], yo[1:, :], xn[1:, :], yn[1:, :], xn[:-1, :], yn[:-1, :]
    )
    return wi, wj


# --- states --------------------------------------------------------------------------------------


def to_prim(u: np.ndarray) -> np.ndarray:
    rho = u[0]
    vx = u[1] / rho
    vy = u[2] / rho
    p = (GAMMA - 1) * (u[3] - 0.5 * rho * (vx * vx + vy * vy))
    return np.stack([rho, vx, vy, p])


def to_cons(w: np.ndarray) -> np.ndarray:
    rho, vx, vy, p = w
    return np.stack([rho, rho * vx, rho * vy, p / (GAMMA - 1) + 0.5 * rho * (vx * vx + vy * vy)])


def uniform(mesh: Mesh, p: float = P_ATM, t: float = T_ATM, vx: float = 0.0, vy: float = 0.0):
    ni, nj = mesh.ni, mesh.nj
    w = np.empty((4, ni, nj))
    w[0] = p / (R_GAS * t)
    w[1] = vx
    w[2] = vy
    w[3] = p
    return to_cons(w)


@dataclass
class Drive:
    """Boundary values at one instant: the inlet's total pressure and temperature, the outlet's
    static pressure (absolute)."""

    p0: float
    t0: float
    p_out: float


# --- ghosts --------------------------------------------------------------------------------------


def _side_normals(g: Geom):
    """Unit outward normals and face lengths per side: west, east (nj,), south, north (ni,)."""
    out = {}
    for name, sx, sy, sgn in (
        ("west", g.six[0], g.siy[0], -1.0),
        ("east", g.six[-1], g.siy[-1], 1.0),
        ("south", g.sjx[:, 0], g.sjy[:, 0], -1.0),
        ("north", g.sjx[:, -1], g.sjy[:, -1], 1.0),
    ):
        ln = np.sqrt(sx * sx + sy * sy)
        out[name] = (sgn * sx / ln, sgn * sy / ln)
    return out


SIDES = ("west", "east", "south", "north")


def _interior(u: np.ndarray, side: str) -> np.ndarray:
    """The primitives of the cells along one side (4, faces)."""
    w = {"west": u[:, 0, :], "east": u[:, -1, :], "south": u[:, :, 0], "north": u[:, :, -1]}[side]
    return to_prim(w)


def _char_boundary(w1, nx, ny, jin):
    """The boundary's pressure and normal velocity from the outgoing wave of the cell inside
    (p + rho c u_n, u_n along the outward normal) and the incoming wave ``jin`` (p - rho c u_n)."""
    ri, ui, vi, pi = w1
    zi = ri * np.sqrt(GAMMA * pi / ri)
    uni = ui * nx + vi * ny
    jout = pi + zi * uni
    return 0.5 * (jout + jin), (jout - jin) / (2 * zi), uni


def _bc_error(types, pb, unb, drive: Drive):
    """The relaxed boundaries' miss: an outlet's static pressure, an inlet's total pressure."""
    tb = drive.t0 - unb * unb / (2 * CP)
    m2 = unb * unb / (GAMMA * R_GAS * tb)
    p0b = pb * (1 + 0.5 * (GAMMA - 1) * m2) ** (GAMMA / (GAMMA - 1))
    return np.where(
        types == INLET, p0b - drive.p0, np.where(types == OUTLET, pb - drive.p_out, 0.0)
    )


def fill_ghosts(
    wp: np.ndarray, mesh: Mesh, g: Geom, drive: Drive, wall_v: dict, jin: dict | None = None
) -> None:
    """Sets the two ghost layers of the padded primitives ``wp`` (4, ni+4, nj+4) in place.
    ``wall_v[side]`` = (vx, vy) per face of that side (the grid's velocity there). ``jin``: per
    side the incoming waves of the relaxed (non-reflecting) inlets / outlets, NaN where a face's
    boundary is hard; None: every boundary hard."""
    ni, nj = mesh.ni, mesh.nj
    nrm = _side_normals(g)
    sides = {
        "west": (
            mesh.west,
            lambda k: (NG - k, slice(NG, NG + nj)),
            lambda k: (NG + k - 1, slice(NG, NG + nj)),
        ),
        "east": (
            mesh.east,
            lambda k: (NG + ni - 1 + k, slice(NG, NG + nj)),
            lambda k: (NG + ni - k, slice(NG, NG + nj)),
        ),
        "south": (
            mesh.south,
            lambda k: (slice(NG, NG + ni), NG - k),
            lambda k: (slice(NG, NG + ni), NG + k - 1),
        ),
        "north": (
            mesh.north,
            lambda k: (slice(NG, NG + ni), NG + nj - 1 + k),
            lambda k: (slice(NG, NG + ni), NG + nj - k),
        ),
    }
    for name, (types, gidx, iidx) in sides.items():
        nx, ny = nrm[name]
        wvx, wvy = wall_v[name]
        # the boundary state for inlets: from the first interior cell's pressure
        ri, ui, vi, pi = (wp[c][iidx(1)] for c in range(4))
        pb = np.minimum(pi, drive.p0 * (1 - 1e-12))
        tb = drive.t0 * (pb / drive.p0) ** ((GAMMA - 1) / GAMMA)
        rb = pb / (R_GAS * tb)
        vb = np.sqrt(np.maximum(2 * CP * (drive.t0 - tb), 0.0))
        for k in (1, 2):
            r, u, v, p = (wp[c][iidx(k)] for c in range(4))
            un = u * nx + v * ny
            wall = types == WALL
            sym = types == SYM
            inl = types == INLET
            outl = types == OUTLET
            gr = np.where(inl, rb, np.where(outl, ri, r))
            gu = np.where(
                wall, 2 * wvx - u, np.where(sym, u - 2 * un * nx, np.where(inl, -vb * nx, ui))
            )
            gv = np.where(
                wall, 2 * wvy - v, np.where(sym, v - 2 * un * ny, np.where(inl, -vb * ny, vi))
            )
            gp = np.where(inl, pb, np.where(outl, drive.p_out, p))
            if jin is not None:
                jj = jin[name]
                soft = np.isfinite(jj)
                if soft.any():
                    w1 = np.stack([ri, ui, vi, pi])
                    pc, unc, uni = _char_boundary(w1, nx, ny, np.where(soft, jj, pi))
                    tc = drive.t0 - unc * unc / (2 * CP)
                    rc = np.where(inl, pc / (R_GAS * tc), ri)
                    uc = np.where(inl, unc * nx, ui + (unc - uni) * nx)
                    vc = np.where(inl, unc * ny, vi + (unc - uni) * ny)
                    gr = np.where(soft, rc, gr)
                    gu = np.where(soft, uc, gu)
                    gv = np.where(soft, vc, gv)
                    gp = np.where(soft, pc, gp)
            ix = gidx(k)
            wp[0][ix], wp[1][ix], wp[2][ix], wp[3][ix] = gr, gu, gv, gp


# --- fluxes --------------------------------------------------------------------------------------


def vanleer(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    ab = a * b
    return np.where(ab > 0, 2 * ab / np.where(ab > 0, a + b, 1.0), 0.0)


def hllc(wl, wr, sx, sy, sg):
    """HLLC flux through faces of normal x length (sx, sy) moving at sg (normal speed), times the
    face's length, minus sg U (ALE). wl, wr: primitives (4, ...)."""
    ln = np.sqrt(sx * sx + sy * sy)
    nx, ny = sx / ln, sy / ln
    rl, ul, vl, pl = wl
    rr, ur, vr, pr = wr
    unl = ul * nx + vl * ny
    unr = ur * nx + vr * ny
    cl = np.sqrt(GAMMA * pl / rl)
    cr = np.sqrt(GAMMA * pr / rr)
    el = pl / (GAMMA - 1) + 0.5 * rl * (ul * ul + vl * vl)
    er = pr / (GAMMA - 1) + 0.5 * rr * (ur * ur + vr * vr)
    s_l = np.minimum(unl - cl, unr - cr)
    s_r = np.maximum(unl + cl, unr + cr)
    ml = rl * (s_l - unl)
    mr = rr * (s_r - unr)
    s_s = (pr - pl + ml * unl - mr * unr) / (ml - mr)

    def flux(r, u, v, p, e, un):
        return np.stack([r * un, r * u * un + p * nx, r * v * un + p * ny, (e + p) * un])

    def cons(r, u, v, e):
        return np.stack([r, r * u, r * v, e])

    def star(r, u, v, p, e, un, s_k):
        f = r * (s_k - un) / (s_k - s_s)
        return np.stack(
            [
                f,
                f * (u + (s_s - un) * nx),
                f * (v + (s_s - un) * ny),
                f * (e / r + (s_s - un) * (s_s + p / (r * (s_k - un)))),
            ]
        )

    fl = flux(rl, ul, vl, pl, el, unl)
    fr = flux(rr, ur, vr, pr, er, unr)
    cl_ = cons(rl, ul, vl, el)
    cr_ = cons(rr, ur, vr, er)
    sl_ = star(rl, ul, vl, pl, el, unl, s_l)
    sr_ = star(rr, ur, vr, pr, er, unr, s_r)
    f_l = fl - sg * cl_
    f_sl = fl + s_l * (sl_ - cl_) - sg * sl_
    f_sr = fr + s_r * (sr_ - cr_) - sg * sr_
    f_r = fr - sg * cr_
    out = np.where(sg <= s_l, f_l, np.where(sg <= s_s, f_sl, np.where(sg <= s_r, f_sr, f_r)))
    return out * ln


def _muscl_i(wp):
    """States at the i-faces (ni+1, nj): left from padded cell f+1, right from f+2."""
    d = wp[:, 1:, :] - wp[:, :-1, :]
    s = vanleer(d[:, :-1, :], d[:, 1:, :])  # slopes of padded cells 1 .. ni+2
    nj = wp.shape[2] - 2 * NG
    js = slice(NG, NG + nj)
    wl = wp[:, 1:-2, js] + 0.5 * s[:, 0:-1, js]
    wr = wp[:, 2:-1, js] - 0.5 * s[:, 1:, js]
    return wl, wr


def _muscl_j(wp):
    d = wp[:, :, 1:] - wp[:, :, :-1]
    s = vanleer(d[:, :, :-1], d[:, :, 1:])
    ni = wp.shape[1] - 2 * NG
    is_ = slice(NG, NG + ni)
    wl = wp[:, is_, 1:-2] + 0.5 * s[:, is_, 0:-1]
    wr = wp[:, is_, 2:-1] - 0.5 * s[:, is_, 1:]
    return wl, wr


def _first_order_at(wl, wr, wp, mesh: Mesh):
    """Wall and symmetry faces: the first-order states (mirrored cells), so no mass crosses."""
    ni, nj = mesh.ni, mesh.nj
    wl_i, wr_i, wl_j, wr_j = wl[0], wr[0], wl[1], wr[1]
    for side, types in (("west", mesh.west), ("east", mesh.east)):
        m = (types == WALL) | (types == SYM)
        if not m.any():
            continue
        f = 0 if side == "west" else ni
        cl = wp[:, NG + f - 1, NG : NG + nj]
        cr = wp[:, NG + f, NG : NG + nj]
        wl_i[:, f, m] = cl[:, m]
        wr_i[:, f, m] = cr[:, m]
    for side, types in (("south", mesh.south), ("north", mesh.north)):
        m = (types == WALL) | (types == SYM)
        if not m.any():
            continue
        f = 0 if side == "south" else nj
        cl = wp[:, NG : NG + ni, NG + f - 1]
        cr = wp[:, NG : NG + ni, NG + f]
        wl_j[:, m, f] = cl[:, m]
        wr_j[:, m, f] = cr[:, m]


def _cell_grads(phi_p: np.ndarray, g: Geom) -> tuple[np.ndarray, np.ndarray]:
    """Green-Gauss gradients of a padded cell field, on the interior cells, with the ghost ring
    (layer 1) copied from the cells beside it."""
    ni, nj = g.area.shape
    js = slice(NG, NG + nj)
    is_ = slice(NG, NG + ni)
    fi = 0.5 * (phi_p[NG - 1 : NG + ni, js] + phi_p[NG : NG + ni + 1, js])  # (ni+1, nj)
    fj = 0.5 * (phi_p[is_, NG - 1 : NG + nj] + phi_p[is_, NG : NG + nj + 1])  # (ni, nj+1)
    gx = (
        fi[1:] * g.six[1:]
        - fi[:-1] * g.six[:-1]
        + fj[:, 1:] * g.sjx[:, 1:]
        - fj[:, :-1] * g.sjx[:, :-1]
    ) / g.area
    gy = (
        fi[1:] * g.siy[1:]
        - fi[:-1] * g.siy[:-1]
        + fj[:, 1:] * g.sjy[:, 1:]
        - fj[:, :-1] * g.sjy[:, :-1]
    ) / g.area
    gxp = np.zeros_like(phi_p)
    gyp = np.zeros_like(phi_p)
    for a, b in ((gxp, gx), (gyp, gy)):
        a[is_, js] = b
        a[NG - 1, js] = b[0]
        a[NG + ni, js] = b[-1]
        a[is_, NG - 1] = b[:, 0]
        a[is_, NG + nj] = b[:, -1]
    return gxp, gyp


def _face_grad(phi_p, gxp, gyp, g: Geom, axis: int):
    """Face gradients on the i-faces (axis 0) or j-faces (axis 1)."""
    ni, nj = g.area.shape
    if axis == 0:
        sl_l = (slice(NG - 1, NG + ni), slice(NG, NG + nj))
        sl_r = (slice(NG, NG + ni + 1), slice(NG, NG + nj))
    else:
        sl_l = (slice(NG, NG + ni), slice(NG - 1, NG + nj))
        sl_r = (slice(NG, NG + ni), slice(NG, NG + nj + 1))
    dx = g.xcp[sl_r] - g.xcp[sl_l]
    dy = g.ycp[sl_r] - g.ycp[sl_l]
    dd = np.sqrt(dx * dx + dy * dy)
    ex, ey = dx / dd, dy / dd
    ax = 0.5 * (gxp[sl_l] + gxp[sl_r])
    ay = 0.5 * (gyp[sl_l] + gyp[sl_r])
    corr = (phi_p[sl_r] - phi_p[sl_l]) / dd - (ax * ex + ay * ey)
    return ax + corr * ex, ay + corr * ey, sl_l, sl_r


def _viscous(wp, g: Geom, axis: int):
    """Viscous fluxes (4, faces) x the face's normal-length, through the i- or j-faces."""
    u, v, t = wp[1], wp[2], wp[3] / (R_GAS * wp[0])
    gu = _cell_grads(u, g)
    gv = _cell_grads(v, g)
    gt = _cell_grads(t, g)
    ux, uy, sl_l, sl_r = _face_grad(u, *gu, g, axis)
    vx, vy, _, _ = _face_grad(v, *gv, g, axis)
    tx, ty, _, _ = _face_grad(t, *gt, g, axis)
    uf = 0.5 * (u[sl_l] + u[sl_r])
    vf = 0.5 * (v[sl_l] + v[sl_r])
    sx, sy = (g.six, g.siy) if axis == 0 else (g.sjx, g.sjy)
    div = ux + vy
    txx = MU * (2 * ux - (2.0 / 3.0) * div)
    tyy = MU * (2 * vy - (2.0 / 3.0) * div)
    txy = MU * (uy + vx)
    fx = txx * sx + txy * sy
    fy = txy * sx + tyy * sy
    fe = uf * fx + vf * fy + K_TH * (tx * sx + ty * sy)
    return np.stack([np.zeros_like(fx), fx, fy, fe])


def residual(u: np.ndarray, mesh: Mesh, g: Geom, drive: Drive, wall_v: dict, sgi, sgj, jin=None):
    """sum over a cell's faces of (inviscid - viscous) flux, outward: dU/dt A = -residual. sgi, sgj:
    the faces' normal speeds (swept area / dt / length). Also returns the i-faces' fluxes."""
    ni, nj = mesh.ni, mesh.nj
    wp = np.zeros((4, ni + 2 * NG, nj + 2 * NG))
    wp[:, NG : NG + ni, NG : NG + nj] = to_prim(u)
    # corners (never read by a flux): keep them physical
    wp[0] = np.where(wp[0] == 0, 1.0, wp[0])
    wp[3] = np.where(wp[3] == 0, P_ATM, wp[3])
    fill_ghosts(wp, mesh, g, drive, wall_v, jin)
    wli, wri = _muscl_i(wp)
    wlj, wrj = _muscl_j(wp)
    _first_order_at((wli, wlj), (wri, wrj), wp, mesh)
    # positivity: back to first order where a reconstructed density or pressure isn't positive
    for wl, wr, axis in ((wli, wri, 0), (wlj, wrj, 1)):
        bad = (wl[0] <= 0) | (wl[3] <= 0) | (wr[0] <= 0) | (wr[3] <= 0)
        if bad.any():
            if axis == 0:
                cl = wp[:, NG - 1 : NG + ni, NG : NG + nj]
                cr = wp[:, NG : NG + ni + 1, NG : NG + nj]
            else:
                cl = wp[:, NG : NG + ni, NG - 1 : NG + nj]
                cr = wp[:, NG : NG + ni, NG : NG + nj + 1]
            wl[:, bad] = cl[:, bad]
            wr[:, bad] = cr[:, bad]
    fi = hllc(wli, wri, g.six, g.siy, sgi) - _viscous(wp, g, 0)
    fj = hllc(wlj, wrj, g.sjx, g.sjy, sgj) - _viscous(wp, g, 1)
    res = fi[:, 1:, :] - fi[:, :-1, :] + fj[:, :, 1:] - fj[:, :, :-1]
    return res, fi


def stable_dt(u: np.ndarray, g: Geom, cfl: float) -> float:
    w = to_prim(u)
    c = np.sqrt(GAMMA * w[3] / w[0])
    sxi = 0.5 * (g.six[1:] + g.six[:-1])
    syi = 0.5 * (g.siy[1:] + g.siy[:-1])
    sxj = 0.5 * (g.sjx[:, 1:] + g.sjx[:, :-1])
    syj = 0.5 * (g.sjy[:, 1:] + g.sjy[:, :-1])
    li = np.abs(w[1] * sxi + w[2] * syi) + c * np.sqrt(sxi * sxi + syi * syi)
    lj = np.abs(w[1] * sxj + w[2] * syj) + c * np.sqrt(sxj * sxj + syj * syj)
    nu = max(4.0 / 3.0, GAMMA / PR) * MU / w[0]
    lv = 2 * nu * (sxi * sxi + syi * syi + sxj * sxj + syj * syj) / g.area
    return float(cfl * np.min(g.area / (li + lj + lv)))


# --- the run -------------------------------------------------------------------------------------


@dataclass
class Schedule:
    """Piecewise-linear in time: the gap h (m), the inlet's total pressure (Pa abs), its total
    temperature (K), the outlet's static pressure (Pa abs)."""

    t: np.ndarray
    h: np.ndarray
    p0: np.ndarray
    t0: np.ndarray
    p_out: np.ndarray

    def at(self, tt: float) -> tuple[float, Drive]:
        f = lambda a: float(np.interp(tt, self.t, a))  # noqa: E731
        return f(self.h), Drive(f(self.p0), f(self.t0), f(self.p_out))

    @staticmethod
    def steady(h: float, p0: float, p_out: float, t0: float = T_ATM) -> Schedule:
        o = np.ones(2)
        return Schedule(np.array([0.0, 1.0]), h * o, p0 * o, t0 * o, p_out * o)


def _wall_velocities(mesh: Mesh, xo, yo, xn, yn, dt) -> dict:
    vx = (xn - xo) / dt
    vy = (yn - yo) / dt
    return {
        "west": (0.5 * (vx[0, :-1] + vx[0, 1:]), 0.5 * (vy[0, :-1] + vy[0, 1:])),
        "east": (0.5 * (vx[-1, :-1] + vx[-1, 1:]), 0.5 * (vy[-1, :-1] + vy[-1, 1:])),
        "south": (0.5 * (vx[:-1, 0] + vx[1:, 0]), 0.5 * (vy[:-1, 0] + vy[1:, 0])),
        "north": (0.5 * (vx[:-1, -1] + vx[1:, -1]), 0.5 * (vy[:-1, -1] + vy[1:, -1])),
    }


def _types(mesh: Mesh, side: str) -> np.ndarray:
    return {"west": mesh.west, "east": mesh.east, "south": mesh.south, "north": mesh.north}[side]


def init_jin(
    u: np.ndarray, mesh: Mesh, h: float, drive: Drive, relax: tuple[float, float], fresh: bool
) -> dict | None:
    """The relaxed boundaries' incoming waves from the state (a fresh start: the inlets' at the
    total pressure, as a step of the reservoir's pressure). None when both rates are 0."""
    if relax[0] <= 0 and relax[1] <= 0:
        return None
    g = geometry(*mesh.vertices(h))
    nrm = _side_normals(g)
    out = {}
    for side in SIDES:
        ty = _types(mesh, side)
        nx, ny = nrm[side]
        w1 = _interior(u, side)
        _pb, _unb, uni = _char_boundary(w1, nx, ny, w1[3])
        zi = w1[0] * np.sqrt(GAMMA * w1[3] / w1[0])
        j = w1[3] - zi * uni
        if fresh:
            j = np.where(ty == INLET, 2 * drive.p0 - w1[3], j)
        soft = ((ty == INLET) & (relax[0] > 0)) | ((ty == OUTLET) & (relax[1] > 0))
        out[side] = np.where(soft, j, np.nan)
    return out


def relax_jin(
    jin: dict,
    u: np.ndarray,
    mesh: Mesh,
    g: Geom,
    drive: Drive,
    dt: float,
    relax: tuple[float, float],
) -> dict:
    """One step of the incoming waves: d jin / dt = -K (miss), K = relax[0] at inlets, [1] at
    outlets."""
    nrm = _side_normals(g)
    out = {}
    for side in SIDES:
        ty = _types(mesh, side)
        nx, ny = nrm[side]
        jj = jin[side]
        w1 = _interior(u, side)
        pb, unb, _uni = _char_boundary(w1, nx, ny, np.where(np.isfinite(jj), jj, w1[3]))
        err = _bc_error(ty, pb, unb, drive)
        kk = np.where(ty == INLET, relax[0], relax[1])
        out[side] = jj - dt * kk * err
    return out


def step(
    u: np.ndarray,
    mesh: Mesh,
    t: float,
    dt: float,
    sched: Schedule,
    jin=None,
    relax: tuple[float, float] = (0.0, 0.0),
):
    """One SSP-RK2 step from t to t + dt with the grid at h(t) -> h(t + dt). Returns (u_new, the
    i-faces' mass fluxes (ni+1, nj) of the step's second stage, kg/s per m of depth, and h_new)."""
    h_o, _ = sched.at(t)
    h_n, drive = sched.at(t + 0.5 * dt)
    h_n = sched.at(t + dt)[0]
    xo, yo = mesh.vertices(h_o)
    xn, yn = mesh.vertices(h_n)
    xm, ym = 0.5 * (xo + xn), 0.5 * (yo + yn)
    gm = geometry(xm, ym)
    a_o = geometry(xo, yo).area if h_o != h_n else gm.area
    a_n = geometry(xn, yn).area if h_o != h_n else gm.area
    wi, wj = swept(xo, yo, xn, yn)
    li = np.sqrt(gm.six**2 + gm.siy**2)
    lj = np.sqrt(gm.sjx**2 + gm.sjy**2)
    sgi = wi / dt / li
    sgj = wj / dt / lj
    wv = _wall_velocities(mesh, xo, yo, xn, yn, dt)
    if jin is not None:
        jin = relax_jin(jin, u, mesh, gm, drive, dt, relax)
    r0, _ = residual(u, mesh, gm, drive, wv, sgi, sgj, jin)
    u1 = (a_o * u - dt * r0) / a_n
    r1, fi = residual(u1, mesh, gm, drive, wv, sgi, sgj, jin)
    u2 = 0.5 * (a_o * u + a_n * u1 - dt * r1) / a_n
    return u2, 0.5 * fi[0], h_n, jin


def run(
    mesh: Mesh,
    sched: Schedule,
    t_end: float,
    cfl: float = 0.5,
    u: np.ndarray | None = None,
    probe_i: list[int] | None = None,
    every: int = 1,
    dt_fixed: float | None = None,
    max_steps: int | None = None,
    relax: tuple[float, float] = (0.0, 0.0),
) -> dict:
    """``relax`` = (K_inlet, K_outlet) 1/s: the inlets' / outlets' incoming waves relaxed toward
    their targets at that rate (non-reflecting above it; Poinsot & Lele 1992's LODI, Rudy &
    Strikwerda 1980); 0: hard. Steps to t_end; records every ``every`` steps the time, h, the
    drive and the mass flux (kg/s per m) through each i-face line in ``probe_i`` (summed over j;
    the stage-averaged flux is the step's: (fi_stage0 + fi_stage1) / 2, here the second stage's
    half plus the first's)."""
    fresh = u is None
    h0, d0 = sched.at(0.0)
    if u is None:
        u = uniform(mesh, p=d0.p_out)
    jin = init_jin(u, mesh, h0, d0, relax, fresh)
    probe_i = probe_i or [mesh.ni]
    t = 0.0
    rec = {"t": [], "h": [], "mdot": [], "p0": [], "p_out": []}
    n = 0
    while t < t_end - 1e-15 and (max_steps is None or n < max_steps):
        h, _d = sched.at(t)
        if dt_fixed is None:
            g = geometry(*mesh.vertices(h))
            dt = stable_dt(u, g, cfl)
        else:
            dt = dt_fixed
        dt = min(dt, t_end - t)
        u_new, half_f1, _hn, jin = step(u, mesh, t, dt, sched, jin, relax)
        n += 1
        if n % every == 0:
            # the step's mass flux through the probes: both stages' (recompute stage 0's cheaply is
            # not needed for the record: use the second stage's flux, x2 as the stage weight)
            rec["t"].append(t + dt)
            rec["h"].append(sched.at(t + dt)[0])
            rec["mdot"].append([float(2 * half_f1[i].sum()) for i in probe_i])
            dd = sched.at(t + dt)[1]
            rec["p0"].append(dd.p0)
            rec["p_out"].append(dd.p_out)
        u = u_new
        t += dt
        if not np.all(np.isfinite(u)):
            raise FloatingPointError(f"flow2d: non-finite state at t = {t:.3g} s, step {n}")
    return {k: np.asarray(v) for k, v in rec.items()} | {"u": u, "steps": n, "t_end": t}


# --- meshes --------------------------------------------------------------------------------------


def _stretch(n: int, beta: float) -> np.ndarray:
    """n+1 points 0..1 clustered toward 0 (beta > 0; 0 uniform)."""
    s = np.linspace(0.0, 1.0, n + 1)
    if beta <= 1e-9:
        return s
    return 1 + np.tanh(beta * (s - 1)) / math.tanh(beta)


def _geom_spacing(n: int, length: float, first: float) -> np.ndarray:
    """n+1 points over [0, length] growing geometrically from a first spacing (or uniform)."""
    if first * n >= length:
        return np.linspace(0, length, n + 1)
    lo, hi = 1.0, 2.0
    while first * (hi**n - 1) / (hi - 1) < length:
        hi *= 2
    for _ in range(200):
        r = 0.5 * (lo + hi)
        if first * (r**n - 1) / (r - 1) > length:
            hi = r
        else:
            lo = r
    r = 0.5 * (lo + hi)
    d = first * r ** np.arange(n)
    x = np.concatenate([[0.0], np.cumsum(d)])
    return x * (length / x[-1])


def _lines(wx, wy, fx, fy, nj: int, beta_of_len) -> tuple[np.ndarray, np.ndarray]:
    """Grid lines from wall points to far points: (ni+1, nj+1) vertices."""
    ln = np.hypot(fx - wx, fy - wy)
    xs = np.empty((wx.size, nj + 1))
    ys = np.empty_like(xs)
    for i in range(wx.size):
        s = _stretch(nj, beta_of_len(ln[i]))
        xs[i] = wx[i] + s * (fx[i] - wx[i])
        ys[i] = wy[i] + s * (fy[i] - wy[i])
    return xs, ys


def channel_mesh(h: float, length: float, ni: int, nj: int) -> Mesh:
    """A straight half channel: wall at y = -h/2 (south), the mid-plane y = 0 (north, SYM), inlet
    west, outlet east. Affine in h (Q moves the wall)."""
    x = np.linspace(0.0, length, ni + 1)
    s = np.linspace(0.0, 1.0, nj + 1)
    x0 = np.repeat(x[:, None], nj + 1, axis=1)
    # y = -(h/2)(1 - s): y0 = 0, qy = -(1 - s)/2
    qy = np.repeat((-(1 - s) / 2)[None, :], ni + 1, axis=0)
    mesh = Mesh(
        x0=x0,
        y0=np.zeros_like(x0),
        qx=np.zeros_like(x0),
        qy=qy,
        south=np.full(ni, WALL),
        north=np.full(ni, SYM),
        west=np.full(nj, INLET),
        east=np.full(nj, OUTLET),
        info={"kind": "channel", "length": length, "h": h},
    )
    return mesh


@dataclass
class ReedTip:
    """The tip of one blade in the slit's mid-plane (the lower blade; the mid-plane y = 0 is the
    symmetry line). x = 0 the tip's front, x > 0 into the reed. The gap between the blades
    g(x) = h + alpha (x - r - lp)+ beyond a parallel stretch lp from the nose, with alpha itself
    moving linearly with h from alpha_shut (h = 0) to alpha_open (h = h_open): the blade's tip
    region turning as it closes (``oboe_blade.Beam``). Blade thickness from the scrape table;
    the nose a semicircle of the tip's thickness. The lips seal the outer face at x_lip."""

    t_tip: float = 0.10e-3
    lp: float = 0.0
    alpha_shut: float = 0.06
    alpha_open: float = 0.05
    h_open: float = 0.5e-3
    x_lip: float = 3.0e-3
    l_ch: float = 4.0e-3
    y_mouth: float = 2.0e-3
    scrape_mm: tuple = ((0.0, 0.10), (2.0, 0.12), (4.0, 0.33), (7.0, 0.38))

    def thickness(self, x):
        d = np.asarray(self.scrape_mm)
        return 1e-3 * np.interp(1e3 * np.asarray(x), d[:, 0], d[:, 1])


def reed_mesh(
    tip: ReedTip,
    n_out: int = 24,
    n_nose_lo: int = 16,
    n_nose_hi: int = 24,
    n_ch: int = 160,
    nj: int = 48,
    h_ref: float = 50e-6,
    beta_far: float = 3.0,
    first_ch: float | None = None,
) -> Mesh:
    """The C-grid around the lower blade's tip, affine in the gap h. Wall (south, WALL): the outer
    face from the lip (x_lip) to the nose, the nose (a semicircle from its bottom over its front to
    its top), the inner face to the channel's end (l_ch). Far (north): the mouth's boundary below
    the outer face and a quarter circle in front (INLET), then the mid-plane (SYM) in front of the
    tip and along the channel. West (the lip's face): WALL; east (the channel's end): OUTLET."""
    r = 0.5 * tip.t_tip

    def alpha(h):
        return tip.alpha_shut + (tip.alpha_open - tip.alpha_shut) * h / tip.h_open

    def wall(h):
        """Wall points (x, y) at gap h; the nose centre at (r, -h/2 - r)."""
        a = alpha(h)
        yc = -0.5 * h - r
        # outer face: x from x_lip down to r (excluding r), clustered toward the nose
        xo = r + (tip.x_lip - r) * (
            1 - _geom_spacing(n_out, 1.0, 0.25 * math.pi * r / n_nose_lo / (tip.x_lip - r))
        )
        xo = xo[:-1]

        def gap(x):
            xx = np.maximum(np.asarray(x) - r - tip.lp, 0.0)
            return h + a * xx

        yo = -0.5 * gap(xo) - tip.thickness(xo)
        # nose: angle from 270 deg (bottom) through 180 (front) to 90 (top)
        th_lo = np.linspace(1.5 * math.pi, math.pi, n_nose_lo + 1)[:-1]
        th_hi = np.linspace(math.pi, 0.5 * math.pi, n_nose_hi + 1)[:-1]
        th = np.concatenate([th_lo, th_hi])
        xn = r + r * np.cos(th)
        yn = yc + r * np.sin(th)
        # the nose's bottom joins the outer face at the scrape's thickness 2r: blend the outer face
        # onto it near x = r (the table gives 0.10 mm at the tip)
        first = first_ch if first_ch is not None else 0.5 * math.pi * r / n_nose_hi
        xi = r + _geom_spacing(n_ch, tip.l_ch - r, first)
        yi = -0.5 * gap(xi)
        return np.concatenate([xo, xn, xi]), np.concatenate([yo, yn, yi])

    wx0, wy0 = wall(0.0)
    wx1, wy1 = wall(1.0)  # affine in h: Q = wall(1) - wall(0) exactly (alpha linear in h)
    # far points
    ym = tip.y_mouth
    yc_ref = -0.5 * h_ref - r
    xo = wx0[:n_out]
    fxo, fyo = xo.copy(), np.full(n_out, -ym)
    th_lo = np.linspace(1.5 * math.pi, math.pi, n_nose_lo + 1)[:-1]
    fxl, fyl = r + ym * np.cos(th_lo), ym * np.sin(th_lo)
    th_hi = np.linspace(math.pi, 0.5 * math.pi, n_nose_hi + 1)[:-1]
    phi = th_hi - 0.5 * math.pi  # 90 deg at the front .. 0 at the top
    pmax = math.atan(ym / abs(yc_ref))
    dfront = abs(yc_ref) * np.tan(phi * pmax / (0.5 * math.pi))
    fxh, fyh = r - dfront, np.zeros(n_nose_hi)
    xi = wx0[n_out + n_nose_lo + n_nose_hi :]
    fxi, fyi = xi.copy(), np.zeros(xi.size)
    fx = np.concatenate([fxo, fxl, fxh, fxi])
    fy = np.concatenate([fyo, fyl, fyh, fyi])

    def beta_of_len(ln):  # uniform across short lines (the gap), clustered on long ones
        lo, hi = 100e-6, 1e-3
        return beta_far * min(max(math.log(ln / lo) / math.log(hi / lo), 0.0), 1.0)

    # each line's distribution fixed at h_ref (affine motion keeps it)
    wxr, wyr = wx0 + h_ref * (wx1 - wx0), wy0 + h_ref * (wy1 - wy0)
    lnr = np.hypot(fx - wxr, fy - wyr)
    nl = wx0.size
    sdist = np.array([_stretch(nj, beta_of_len(lnr[i])) for i in range(nl)])
    x0 = wx0[:, None] + sdist * (fx - wx0)[:, None]
    y0 = wy0[:, None] + sdist * (fy - wy0)[:, None]
    qx = (wx1 - wx0)[:, None] * (1 - sdist)
    qy = (wy1 - wy0)[:, None] * (1 - sdist)
    ni = nl - 1
    north = np.full(ni, SYM)
    north[: n_out + n_nose_lo] = INLET
    mesh = Mesh(
        x0=x0,
        y0=y0,
        qx=qx,
        qy=qy,
        south=np.full(ni, WALL),
        north=north,
        west=np.full(nj, WALL),
        east=np.full(nj, OUTLET),
        info={"kind": "reed", "i_throat": n_out + n_nose_lo + n_nose_hi, "tip": tip.__dict__ | {}},
    )
    return mesh


def plate_mesh(
    h: float,
    t_plate: float,
    r_edge: float,
    half_len: float,
    height: float,
    n_face: int = 40,
    n_edge: int = 32,
    nj: int = 64,
    beta_far: float = 2.5,
) -> Mesh:
    """A 2D slot of width h in a plate of thickness t_plate (the lower half: the plate spans
    y in [-height, -h/2], x in [0, t_plate], its edge rounded r_edge): the sharp slit's discharge
    coefficient. Wall (south): up the upstream face, round the edge, down the downstream face.
    North: the inlet x = -half_len, the mid-plane y = 0, the outlet x = t_plate + half_len.
    West / east: the plena's floors (SYM). Static in h (Q = 0)."""
    r = r_edge
    y_top = -0.5 * h
    # upstream face from y = -height up to the edge's start, clustered toward the edge
    span = y_top - r + height
    first = 0.5 * math.pi * r / n_edge
    yu = y_top - r - span * _geom_spacing(n_face, 1.0, first / span)[::-1]
    yu = yu[:-1]
    xu = np.zeros_like(yu)
    # edge: a quarter (centre (r, y_top - r)) from 180 to 90 deg, the flat top, a quarter (centre
    # (t - r, y_top - r)) from 90 to 0 deg
    nq = n_edge // 2
    th1 = np.linspace(math.pi, 0.5 * math.pi, nq + 1)[:-1]
    n_flat = max(2, int(round((t_plate - 2 * r) / (0.5 * math.pi * r / nq + 1e-30))))
    n_flat = min(n_flat, 16)
    xf = np.linspace(r, t_plate - r, n_flat + 1)[:-1]
    th2 = np.linspace(0.5 * math.pi, 0.0, nq + 1)
    xe = np.concatenate([r + r * np.cos(th1), xf, (t_plate - r) + r * np.cos(th2)])
    ye = np.concatenate(
        [(y_top - r) + r * np.sin(th1), np.full(n_flat, y_top), (y_top - r) + r * np.sin(th2)]
    )
    half = nq + n_flat // 2
    yd = yu[::-1]
    xd = np.full(yd.size, t_plate)
    wx = np.concatenate([xu, xe, xd])
    wy = np.concatenate([yu, ye, yd])
    nu, ne = xu.size, xe.size
    # far: inlet x = -half_len (y matched), the mid-plane (fanned), the outlet
    fyu = -height + (yu + height) * height / (y_top - r + height)
    fxu = np.full(nu, -half_len)
    # the mid-plane from -half_len to t_plate + half_len, the edge's points fanned onto it
    phi = np.linspace(-1.0, 1.0, ne)
    fxe = 0.5 * t_plate + np.sign(phi) * (half_len + 0.5 * t_plate) * np.abs(phi) ** 3
    fye = np.zeros(ne)
    fyd = fyu[::-1]
    fxd = np.full(nu, t_plate + half_len)
    fx = np.concatenate([fxu, fxe, fxd])
    fy = np.concatenate([fyu, fye, fyd])

    def beta_of_len(ln):
        lo, hi = 2 * h, 20 * h
        return beta_far * min(max(math.log(ln / lo) / math.log(hi / lo), 0.0), 1.0)

    x0, y0 = _lines(wx, wy, fx, fy, nj, beta_of_len)
    ni = wx.size - 1
    north = np.full(ni, SYM)
    north[:nu] = INLET
    north[nu + ne - 1 :] = OUTLET
    mesh = Mesh(
        x0=x0,
        y0=y0,
        qx=np.zeros_like(x0),
        qy=np.zeros_like(x0),
        south=np.full(ni, WALL),
        north=north,
        west=np.full(nj, SYM),
        east=np.full(nj, SYM),
        info={"kind": "plate", "h": h, "i_slot": nu + half, "n_inlet": nu, "n_edge": ne},
    )
    return mesh


def check_mesh(mesh: Mesh, hs) -> float:
    """The smallest cell area over the gaps ``hs`` (negative: the grid folds)."""
    return min(float(geometry(*mesh.vertices(h)).area.min()) for h in hs)


# --- flows ---------------------------------------------------------------------------------------


def ideal_mdot_per_area(p0: float, t0: float, p: float) -> float:
    """Isentropic mass flux (kg/s/m^2) from rest at (p0, t0) to the static p (subsonic)."""
    rho0 = p0 / (R_GAS * t0)
    pr = p / p0
    return rho0 * math.sqrt(2 * CP * t0 * (1 - pr ** ((GAMMA - 1) / GAMMA))) * pr ** (1 / GAMMA)


def bernoulli_mdot_per_area(p0: float, t0: float, p: float) -> float:
    """Incompressible Bernoulli's mass flux at the upstream density: rho0 sqrt(2 dp / rho0)."""
    rho0 = p0 / (R_GAS * t0)
    return math.sqrt(2 * rho0 * max(p0 - p, 0.0))


# --- the Rust kernel (crates/tutti-deep) ---------------------------------------------------------


def _mesh_json(mesh: Mesh) -> str:
    import json

    return json.dumps(
        {
            "ni": mesh.ni,
            "nj": mesh.nj,
            "x0": mesh.x0.ravel().tolist(),
            "y0": mesh.y0.ravel().tolist(),
            "qx": mesh.qx.ravel().tolist(),
            "qy": mesh.qy.ravel().tolist(),
            "south": [int(x) for x in mesh.south],
            "north": [int(x) for x in mesh.north],
            "west": [int(x) for x in mesh.west],
            "east": [int(x) for x in mesh.east],
        }
    )


def run_rust(
    mesh: Mesh,
    sched: Schedule,
    t_end: float,
    cfl: float = 0.5,
    u: np.ndarray | None = None,
    probe_i: list[int] | None = None,
    every: int = 1,
    dt_fixed: float | None = None,
    max_steps: int | None = None,
    check: bool = True,
    relax: tuple[float, float] = (0.0, 0.0),
) -> dict:
    """``run`` in Rust (``tutti_engines.deep_flow2d_run``, the GIL released): the same records."""
    import json

    import tutti_engines

    from tutti.core.engines import check_build

    if check:
        check_build()
    probe_i = probe_i or [mesh.ni]
    sj = json.dumps(
        {k: [float(x) for x in getattr(sched, k)] for k in ("t", "h", "p0", "t0", "p_out")}
    )
    cj = json.dumps(
        {
            "t_end": t_end,
            "cfl": cfl,
            "dt_fixed": dt_fixed,
            "max_steps": max_steps,
            "probe_i": [int(i) for i in probe_i],
            "every": int(every),
            "relax_in": float(relax[0]),
            "relax_out": float(relax[1]),
        }
    )
    u0 = np.zeros(0) if u is None else np.ascontiguousarray(u, dtype=float).ravel()
    t, h, md, p0, po, uu, steps, te, err = tutti_engines.deep_flow2d_run(
        _mesh_json(mesh), sj, cj, u0
    )
    if err:
        raise FloatingPointError(err)
    return {
        "t": t,
        "h": h,
        "mdot": md.reshape(-1, len(probe_i)),
        "p0": p0,
        "p_out": po,
        "u": uu.reshape(4, mesh.ni, mesh.nj),
        "steps": steps,
        "t_end": te,
    }
