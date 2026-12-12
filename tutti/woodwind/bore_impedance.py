"""The input impedance of any bore with holes, on the double-reed engine's own grid (2026-12-06).

``oboe_design.input_impedance`` made general: the same discretization as ``double_reed.simulate``
(the nodes' volumes with the reed's lump and the closed chimneys, the cells' masses and wall losses,
each open hole a mass into its radiation with the chimney's viscous loss, the bell's load), linear
(the holes' jet loss left out), solved in the frequency domain for many fingerings at once by
eliminating the tridiagonal system from the bell up. It takes the holes' open areas directly, so any
instrument's keywork can feed it (the bassoon's first: docs/woodwind/BASSOON_PLAN.md B1).
``tests/woodwind/test_bore_impedance.py`` checks that it gives the oboe's
``oboe_design.input_impedance`` exactly; it lives in its own file so that the oboe's caches (keyed
on ``air.py``, ``double_reed.py`` and ``oboe.py``) stay valid.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from tutti.woodwind import double_reed as dr
from tutti.woodwind.air import FS_SIM, LOSS_CORNERS_HZ, LOSS_REF_RADIUS_M, RHO, Bore, C, loss_terms

# The boundary layer's thermal loss re its viscous loss, (gamma - 1) / sqrt(Pr) (Grothe thesis
# Eq. 2.38, Kirchhoff's first-order loss; Benade's air at 300 K, his Eq. 2.39: gamma 1.4017,
# Pr 0.8410): 0.438, so the thermal share of the wall loss is 0.305.
THERMAL_RATIO = (1.4017 - 1) / math.sqrt(0.8410)
THERMAL_SHARE = THERMAL_RATIO / (1 + THERMAL_RATIO)


@dataclass(frozen=True)
class WallLoss:
    """The bore's wall loss. The engine's own (``air.loss_terms``, all of it in the cells' series
    resistance) is ``WallLoss()``. ``thermal``: the boundary layer's thermal share (THERMAL_SHARE)
    as a shunt conductance at the nodes, where it acts on the pressure. For a travelling wave
    alpha = R' / (2 Zc) + G' Zc / 2, so a share alpha_t of the attenuation is G' = 2 alpha_t / Zc.
    In a cone this damps the narrow, pressure-dominated input more than the series form does (a
    2.6-20.2 mm x 2.56 m cone's first peak: Q 33 series-only, 27 split, 24.7 by a fine plane-wave
    transmission line). ``scale`` multiplies the boundary-layer loss (rough walls: Grothe thesis
    p. 34, "increased effective boundary layer thicknesses"). ``shunt_np_m`` adds a
    frequency-independent shunt attenuation (Np/m at air.LOSS_REF_RADIUS_M, as 1 / r: per wall
    area), the losses beyond the boundary layer that damp the low resonances most (leaks, porous
    wood, joints: Grothe thesis Sec. 2.3)."""

    scale: float = 1.0
    thermal: bool = False
    shunt_np_m: float = 0.0

    def terms(self) -> tuple[float, np.ndarray, float, np.ndarray]:
        """(series alpha_0, series alpha_k, shunt alpha_0, shunt alpha_k), Np/m at the reference
        radius, in ``air.loss_terms``'s form (alpha_k on the corners' high-passes)."""
        a0, ak = loss_terms()
        sh = THERMAL_SHARE if self.thermal else 0.0
        k = self.scale
        return k * (1 - sh) * a0, k * (1 - sh) * ak, k * sh * a0 + self.shunt_np_m, k * sh * ak


def node_shunts(
    wall: WallLoss, r_node: np.ndarray, s_node: np.ndarray, dx: float
) -> tuple[np.ndarray, np.ndarray]:
    """Each node's shunt conductance (m^3 / (s Pa)): the frequency-independent part (nodes) and
    the corners' high-pass parts (corners x nodes), G' = 2 alpha / Zc over the node's own length
    (half a cell at the ends)."""
    _, _, s0, sk = wall.terms()
    seg = np.full(r_node.size, dx)
    seg[0] = seg[-1] = dx / 2
    base = 2 * (LOSS_REF_RADIUS_M / r_node) * s_node * seg / (RHO * C)
    return s0 * base, sk[:, None] * base[None, :]


def input_impedance(
    bore: Bore,
    hole_area_m2: np.ndarray,
    freqs_hz: np.ndarray,
    reed_volume_m3: float = 0.0,
    hole_viscous: float | None = None,
    wall: WallLoss | None = None,
    chimneys: bool = False,
) -> np.ndarray:
    """The input impedance at x = 0 (Pa s / m^3; fingerings x freqs). ``hole_area_m2``: each
    fingering's open area per hole (fingerings x holes; 0 = shut, its chimney a volume on the bore).
    ``hole_viscous``: the open holes' chimney loss factor (None: ``double_reed.HOLE_VISCOUS``).
    ``wall``: the wall loss (None: the engine's, ``WallLoss()``). ``reed_volume_m3``: a volume at
    the first node, one for all or one per fingering. ``chimneys``: the shut holes'
    chimneys resonate as ``bassoon_reed.simulate(chimneys=True)`` has them (CHIMNEY_BRANCH of the
    volume a series mass-volume branch at pi c / (2 t_e), the rest on the bore; the same
    weights)."""
    area = np.atleast_2d(np.asarray(hole_area_m2, float))
    dt = 1.0 / FS_SIM
    dx = C * dt / dr.COURANT
    n_cells = int(bore.length_m / dx)
    extra = bore.length_m - n_cells * dx
    nn = n_cells + 1
    x_node = np.arange(nn) * dx
    r_node = bore.radius(x_node)
    r_half = bore.radius(x_node[:-1] + dx / 2)
    s_node, s_half = math.pi * r_node**2, math.pi * r_half**2
    vol = s_node * dx
    vol[0] /= 2
    vol[-1] /= 2
    reed_each = np.ndim(reed_volume_m3) > 0  # one reed volume per fingering
    if not reed_each:
        vol[0] += reed_volume_m3
    b = np.asarray(bore.hole_b_m, float)
    t = np.asarray(bore.hole_t_m, float)
    hole_s = math.pi * b * b
    pos = np.asarray(bore.hole_x_m, float) / dx
    j = np.floor(pos).astype(int)
    a = pos - j
    np.add.at(vol, j, (1 - a) * hole_s * t)
    np.add.at(vol, j + 1, a * hole_s * t)
    w = 2 * math.pi * np.asarray(freqs_hz, float)[None, :]
    mass = RHO * dx / s_half
    scale = LOSS_REF_RADIUS_M / r_half
    if wall is None:
        alpha0, alpha_k = loss_terms()
    else:
        alpha0, alpha_k, _, _ = wall.terms()
    hp = sum(
        ak * (1j * w) / (1j * w + 2 * math.pi * fk)
        for ak, fk in zip(alpha_k, LOSS_CORNERS_HZ, strict=True)
    )
    z_cell = 1j * w * mass[:, None] + 2 * C * (scale * mass)[:, None] * (alpha0 + hp)
    y_cell = 1 / z_cell
    diag = 1j * w * (vol / (RHO * C * C))[:, None] + 0j
    if wall is not None:
        g0, gk = node_shunts(wall, r_node, s_node, dx)
        diag += g0[:, None] + sum(
            gk[k][:, None] * (1j * w) / (1j * w + 2 * math.pi * fk)
            for k, fk in enumerate(LOSS_CORNERS_HZ)
        )
    diag[:-1] += y_cell
    diag[1:] += y_cell
    r_end = float(r_node[-1])
    s_end = math.pi * r_end**2
    l_bell = RHO * (0.61 * r_end + extra) / s_end
    diag[-1] += 1 / (RHO * C / s_end) + 1 / (1j * w[0] * l_bell)
    off = -y_cell
    nfing = area.shape[0]
    d = np.broadcast_to(diag, (nfing,) + diag.shape).copy()
    o = np.broadcast_to(off, (nfing,) + off.shape).copy()
    if reed_each:
        rv = np.broadcast_to(np.asarray(reed_volume_m3, float), (nfing,))
        d[:, 0] += 1j * w[0][None, :] * (rv / (RHO * C * C))[:, None]
    l_in = RHO * (t + dr.HOLE_INNER_CORR * b) / hole_s
    visc = dr.HOLE_VISCOUS if hole_viscous is None else hole_viscous
    if visc:
        r0_h, rk_h = dr.hole_loss_terms(l_in, b, visc)
        jw = 1j * w
        r_h = r0_h[:, None, None] + sum(
            rk_h[k][:, None, None] * jw / (jw + 2 * math.pi * fk)
            for k, fk in enumerate(dr.LOSS_CORNERS_HZ)
        )
    for h in range(b.size):
        open_ = area[:, h] > 1e-12
        if not open_.any():
            continue
        ah = area[open_, h][:, None]
        l_out = RHO * dr.HOLE_OUTER_CORR * b[h] / ah
        z_out = 1 / (ah / (RHO * C) + 1 / (1j * w * l_out))
        z_in = 1j * w * l_in[h] + (r_h[h] if visc else 0.0)
        y_h = 1 / (z_in + z_out)
        jj, aa = j[h], a[h]
        d[open_, jj] += (1 - aa) ** 2 * y_h
        d[open_, jj + 1] += aa * aa * y_h
        o[open_, jj] += (1 - aa) * aa * y_h
    if chimneys:
        from tutti.woodwind import bassoon_reed as br

        f_chim = C / (4 * (t + dr.HOLE_INNER_CORR * b))
        for h in range(b.size):
            shut = area[:, h] <= br.CLOSED_AREA_M2
            if not shut.any() or f_chim[h] >= br.CHIMNEY_MAX_HZ:
                continue
            v_h = hole_s[h] * t[h]
            c_br = br.CHIMNEY_BRANCH * v_h / (RHO * C * C)
            w0 = math.pi * C / (2 * (t[h] + dr.HOLE_INNER_CORR * b[h]))
            m_br = 1 / (w0**2 * c_br)
            r_br = 2 * br.WALL_ALPHA * math.sqrt(w0 / (2 * math.pi)) / b[h] * C * m_br
            y_br = 1 / (1j * w[0] * m_br + r_br + 1 / (1j * w[0] * c_br))
            y_v = -1j * w[0] * c_br  # the branch's share of the volume leaves the bore
            jj, aa = j[h], a[h]
            d[shut, jj] += (1 - aa) * y_v + (1 - aa) ** 2 * y_br
            d[shut, jj + 1] += aa * y_v + aa * aa * y_br
            o[shut, jj] += (1 - aa) * aa * y_br
    eff = d[:, -1]
    for k in range(nn - 2, -1, -1):
        eff = d[:, k] - o[:, k] ** 2 / eff
    return 1 / eff


def peaks(z: np.ndarray, freqs_hz: np.ndarray, floor: float = 0.0) -> list[tuple[float, float]]:
    """One fingering's resonances: (Hz, |Z|) of each local maximum of |Z| (refined by a parabola in
    log |Z| over log f) at least ``floor`` x the largest (``oboe_design.peaks``'s rule)."""
    m = np.abs(z)
    k = np.flatnonzero((m[1:-1] > m[:-2]) & (m[1:-1] >= m[2:])) + 1
    k = k[m[k] >= floor * m.max()]
    lm, lf = np.log(m), np.log(freqs_hz)
    den = lm[k - 1] - 2 * lm[k] + lm[k + 1]
    off = 0.5 * (lm[k - 1] - lm[k + 1]) / np.where(den != 0, den, 1.0)
    off = np.clip(off, -1, 1)
    f = np.exp(np.interp(k + off, np.arange(lf.size), lf))
    height = np.exp(lm[k] - 0.25 * (lm[k - 1] - lm[k + 1]) * off)
    return list(zip(f.tolist(), height.tolist(), strict=True))
