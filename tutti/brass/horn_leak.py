"""The bell's solution with a hand whose leak loses sound (docs/brass/HORN_PLAN.md "The stopped
horn's tone").

``horn_bell.py`` solves the bell with rigid, lossless walls. That is right for the bare bell
and the normal hand (the passage is centimetres wide). It is wrong for the stopped horn: there
the sound leaves through a leak of a few tens of mm^2, and in ``horn_bell``'s mesh that leak is
a smooth round hole along the axis, whose resonances pass sound 25-30 dB better than between
them (at 2.8, 6.6 and 9 kHz for the first stopped hand). A real hand's leak is gaps about a
millimetre wide between the fingers, the palm and the brass, where the air's viscosity and heat
conduction at the walls take a large share of every pass.

Here the walls of the sealed stretch carry the boundary layers' admittance (Cremer's; Morse &
Ingard 1968, sec. 6.4: for a wave along a rigid wall, (1 + j) / 2 * k * (d_v + (gamma - 1) d_t)
/ (rho c), d_v and d_t the viscous and thermal layers' thicknesses), **scaled by the gaps'
wall per unit of passage against the hole's**: a slit of width ``gap_m`` has 2 / gap of wall per
unit of area, the mesh's hole of radius a has 2 / a, so the hole's wall is given a / gap times
the admittance and the wave loses per metre what it would in the gaps. The gap's width is
``Hand.gap_m`` (provisional, model knowledge: no measurement of a stopping hand's gaps found).

The boundary-layer form holds while the layers (0.07 mm at 1 kHz) are thin against the gap.

Its own module so that ``horn_bell.py``'s syntax tree, which keys every lossless bell, does not
move.
"""

from __future__ import annotations

import ast
import hashlib
import json
import math
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

from tutti.acoustics import bor
from tutti.brass import bell
from tutti.brass import horn_bell as hb
from tutti.brass.brass import RHO, C
from tutti.brass.horn_hand import Hand

MU = 1.81e-5  # air's viscosity at 20 C, Pa s
PRANDTL = 0.71
GAMMA = 1.40
SEALED = 1.5  # a panel is the leak's wall where the passage is under this x the hand's leak


def wall_admittance(f_hz: float) -> complex:
    """The boundary layers' admittance of a rigid wall for a wave along it (m / (Pa s))."""
    w = 2 * math.pi * f_hz
    d_v = math.sqrt(2 * MU / (RHO * w))
    d_t = d_v / math.sqrt(PRANDTL)
    return 0.5 * (1 + 1j) * (w / C) * (d_v + (GAMMA - 1) * d_t) / (RHO * C)


def leak_factor(m: bor.Mesh, body: bell.Body, hand: Hand) -> np.ndarray:
    """Per panel, how many times the boundary layers' admittance it carries: the hole's radius
    over the gap's width on the sealed stretch's wall, 0 elsewhere."""
    r, z = m.mid[:, 0], m.mid[:, 1]
    out = np.zeros(m.n)
    if hand.gap_m <= 0:
        return out
    inside = (z > body.z_cut_m + 1e-6) & (z < -1e-6) & (m.tag == 0)
    rb = body.radius(np.clip(z, body.z_cut_m, 0.0))
    on_hand = inside & (r < rb - 0.5e-3)
    share = (r / np.maximum(rb, 1e-9)) ** 2
    sealed = on_hand & (share <= SEALED * hand.leak)
    out[sealed] = r[sealed] / hand.gap_m
    return out


def solve(op: bell.Operator, f_hz: float, vn: np.ndarray, y: np.ndarray) -> np.ndarray:
    """``bell.solve`` with walls of admittance ``y`` (N,): the air's velocity out of a wall is
    -y p, so the surface's normal velocity is ``vn - y p``."""
    k = 2 * np.pi * f_hz / C
    n = op.mesh.n
    dd = np.einsum("ijq,jq->ij", bor._dynamic(op.R, op.dRdn, k), op.wt)
    ds = np.einsum("ijq,jq->ij", bell._dynamic_single(op.R, k), op.wt)
    a = -(op.d0 + dd)
    a[np.arange(n), np.arange(n)] += 1.0 + op.d0[:n].sum(axis=1)
    s = 1j * 2 * np.pi * f_hz * RHO * (op.s0 + ds)
    return np.linalg.lstsq(a + s * y[None, :], s @ vn, rcond=None)[0]


def code_key() -> str:
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if (
            isinstance(body, list)
            and body
            and isinstance(body[0], ast.Expr)
            and isinstance(body[0].value, ast.Constant)
            and isinstance(body[0].value.value, str)
        ):
            node.body = body[1:] or [ast.Pass()]
    return hashlib.sha256((ast.dump(tree) + hb.code_key()).encode()).hexdigest()


def _chunk(args) -> dict:
    body, hand, panel, phi, fs, axis_m, theta_deg = args
    old = bor._PHI, bor._PHI_W
    try:
        bor._PHI = phi
        w = np.full(phi + 1, np.pi / phi)
        w[[0, -1]] *= 0.5
        bor._PHI_W = w * 2.0
        m = hb.mesh(replace(body, panel_m=panel), hand)
        op = bell.operator(m)
        fac = leak_factor(m, body, hand)
        s_cut = math.pi * m.diaphragm_radius_m**2
        vn = np.where(m.tag == bell.VIB, 1.0 / s_cut, 0.0)
        wts = m.face_weights(bell.VIB)
        z_obs = np.asarray(axis_m, float)
        th = np.radians(np.asarray(theta_deg, float))
        area = 2 * np.pi * m.mid[:, 0] * m.length
        z, ax, far, lost = [], [], [], []
        for f in fs:
            y = fac * wall_admittance(float(f))
            p = solve(op, float(f), vn, y)
            vt = vn - y * p
            z.append(wts @ p)
            ax.append(bell.field_axis(m, float(f), p, vt, z_obs))
            far.append(bell.field_far(m, float(f), p, vt, th))
            lost.append(0.5 * float(np.sum(y.real * np.abs(p) ** 2 * area)))
    finally:
        bor._PHI, bor._PHI_W = old
    return {"z": np.array(z), "axis": np.array(ax), "far": np.array(far),
            "lost_w": np.array(lost), "n": m.n, "walls": int(np.count_nonzero(fac))}  # fmt: skip


def responses(
    body: bell.Body,
    hand: Hand,
    f_hz: np.ndarray,
    axis_m: tuple[float, ...] = (1.0, 1.524),
    theta_deg: tuple[float, ...] = tuple(range(0, 181, 5)),
    workers: int = 4,
) -> dict:
    """``horn_bell.responses`` with the leak's losses; ``lost_w`` is the power the leak's
    walls take per unit of flow through the cut (W per (m^3/s)^2, peak amplitudes)."""
    f_hz = np.asarray(f_hz, float)
    tag = json.dumps(
        [asdict(body), hb.hand_key(body, hand), hand.leak, hand.gap_m, axis_m, theta_deg, hb.BANDS],
        sort_keys=True,
    )
    key = hashlib.sha256(code_key().encode() + tag.encode() + f_hz.tobytes()).hexdigest()[:16]
    path = hb.CACHE / f"horn_leak_{key}.npz"
    if path.exists():
        d = np.load(path)
        return {k: d[k] for k in d.files}
    r_max = max(body.r_m) + body.wall_m
    jobs, order = [], []
    lo = 0.0
    for top, panel in hb.BANDS:
        idx = np.flatnonzero((f_hz > lo) & (f_hz <= top))
        lo = top
        if not idx.size:
            continue
        phi = hb._phi_for(top, r_max)
        for c in np.array_split(idx, max(1, min(idx.size, workers * 3))):
            if c.size:
                jobs.append((body, hand, panel, phi, f_hz[c], axis_m, theta_deg))
                order.append(c)
    if workers > 1:
        from concurrent.futures import ProcessPoolExecutor

        with ProcessPoolExecutor(workers) as ex:
            parts = list(ex.map(_chunk, jobs))
    else:
        parts = [_chunk(j) for j in jobs]
    out = {
        "z": np.zeros(f_hz.size, complex),
        "axis": np.zeros((f_hz.size, len(axis_m)), complex),
        "far": np.zeros((f_hz.size, len(theta_deg)), complex),
        "lost_w": np.zeros(f_hz.size),
    }
    for c, p in zip(order, parts, strict=True):
        for k in out:
            out[k][c] = p[k]
    out["f_hz"] = f_hz
    out["axis_m"] = np.array(axis_m)
    out["theta_deg"] = np.array(theta_deg, float)
    out["cut_area_m2"] = np.array(math.pi * float(body.radius(body.z_cut_m)) ** 2)
    out["panels"] = np.array(sorted({int(p["n"]) for p in parts}))
    out["leak_walls"] = np.array(sorted({int(p["walls"]) for p in parts}))
    hb.CACHE.mkdir(parents=True, exist_ok=True)
    np.savez(path, **out)
    return out
