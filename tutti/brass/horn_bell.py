"""The horn's bell and the hand in it (docs/brass/HORN_PLAN.md, HN1 and HN6).

The trumpet's method (``bell.py``, ``radiation.py``: the 1D horn cut inside the flare, everything
past the cut solved in three dimensions around a body of revolution, the solution joined to the
loop as a passive load and an output filter), with what the horn adds:

- **The hand** (``Hand``): the player's right hand lies in the bell's throat, where the bore is
  5 to 12 cm across. It takes a share of the section away over its length, so less of the wave
  gets out and more comes back: the bell's cutoff rises (resonances the bare bell doesn't hold,
  from ~500 Hz up, appear), every resonance falls a little, the sound darkens; closed all the
  way it is the stopped horn. Here the hand is its **axisymmetric equivalent**: the area it
  blocks along the bell's axis, taken off the bell's section as a rigid ring on the inner wall
  (the passage left on the axis). Below the throat's first cross mode (1.84 c / 2 pi r: 1.7 kHz
  at 60 mm across, where the resonances that tune the horn all lie) the wave is plane across
  the section and only the area along the axis matters, whichever side the hand lies on; above
  it the real hand's one-sided passage radiates differently (the listening point's top: HN6,
  open). ``plug`` is the other arrangement (the same area as a body on the axis, the passage a
  ring at the wall): the two bracket the real one-sided hand, and their difference is the
  equivalent's error bar (``scripts/brass/horn_hand.py``).
- **A large bell** (155 mm at the rim against the trumpet's 61): the panels follow the
  wavelength (``BANDS``: a mesh per frequency band, a tenth of the band's shortest wave), the
  ring integrals take more points as k r grows (``bor._PHI``, set per band in the workers), and
  the solution stops at ``TOP_HZ`` (12 kHz; the output rolls off over the last 1.5 kHz; above
  it the load is the plane wave's rho c / S, as the trumpet's above 24 kHz).
- **The wall** is 2 mm in the mesh (a horn's bell is ~0.4 mm brass with a wired bead of ~4 mm
  at the rim; design: thin walls cost panels and change nothing below the top band).

This module is the boundary-element part alone (the body, the hand, the meshes, ``responses``):
its syntax tree keys the solutions' cache (15 minutes a bell at full band), so the joining to
the playing loop lives in ``horn_radiation.py``.
"""

from __future__ import annotations

import ast
import hashlib
import json
import math
from dataclasses import asdict
from pathlib import Path

import numpy as np

from tutti.acoustics import bor
from tutti.brass import bell
from tutti.brass.brass import C
from tutti.brass.horn_hand import Hand

CACHE = Path(__file__).resolve().parents[2] / "cache" / "brass" / "horn_bell"

WALL_M = 2.0e-3  # design: see the module docstring
TAIL_M = 0.15  # the bore modelled behind the cut (as bell.TAIL_M)
TOP_HZ = (10_500.0, 12_000.0)  # the output rolls off to zero over this span; the BEM's top
# (top frequency Hz, panel m): each band's mesh, a tenth of its shortest wavelength, 6 mm at
# most (the throat at the cut is 40 mm across)
BANDS = ((5_700.0, 6.0e-3), (8_500.0, 4.0e-3), (TOP_HZ[1], 2.9e-3))


# --- the body and its meshes --------------------------------------------------------------


def horn_body(profile, cut_r_m: float = 20e-3, **kw) -> bell.Body:
    """The bell of a bore ``profile`` ((x m, r m) points, the mouth last) cut where its radius
    is ``cut_r_m`` on the last rise to the mouth (``bell.trumpet_body`` for any profile)."""
    x = np.array([p[0] for p in profile])
    r = np.array([p[1] for p in profile])
    # to 0.1 um: a longer tube upstream must not move the bell's cache key by a rounding bit
    z = np.round(x - x[-1], 7)
    r = np.round(r, 7)
    keep = z > -1.6
    z, r = z[keep], r[keep]
    k = len(z) - 1
    while k > 0 and r[k - 1] <= r[k]:
        k -= 1
    if not r[k] < cut_r_m < r[-1]:
        raise ValueError("the cut's radius isn't on the bell's last rise")
    z_cut = float(np.interp(cut_r_m, r[k:], z[k:]))
    kw = {"wall_m": WALL_M, "tail_m": TAIL_M, "rim_panel_m": 0.6e-3, "tail_panel_m": 8e-3, **kw}
    return bell.Body(tuple(z.tolist()), tuple(r.tolist()), z_cut, **kw)


def _offset(inner: np.ndarray, wall: float) -> np.ndarray:
    """A polyline (r, z) offset by ``wall`` to its right (into the brass), mitred."""
    d = np.diff(inner, axis=0)
    d /= np.hypot(d[:, 0], d[:, 1])[:, None]
    nrm = np.c_[d[:, 1], -d[:, 0]]
    vn = np.vstack([nrm[:1], nrm[:-1] + nrm[1:], nrm[-1:]])
    vn /= np.hypot(vn[:, 0], vn[:, 1])[:, None]
    cosh = np.r_[1.0, np.einsum("ij,ij->i", vn[1:-1], nrm[1:]), 1.0]
    return inner + wall * vn / cosh[:, None]


def mesh(body: bell.Body, hand: Hand | None = None) -> bor.Mesh:
    """``bell.mesh`` with the hand: the outer wall is the bare bell's, the inner wall the
    bell's less the hand's area (a ring), or with ``hand.plug`` the bare bell's and the hand a
    second closed body on the axis. The cut tagged ``bell.VIB``."""
    zc = body.z_cut_m
    rc = float(body.radius(zc))
    zs = np.r_[zc, [z for z in body.z_m if z > zc]]
    bare = np.c_[body.radius(zs), zs]  # (r, z), the cut to the mouth
    outer = _offset(bare, body.wall_m)
    ring = hand is not None and not hand.plug
    if ring:
        # the inner wall resampled finely where the hand lies, the bare knots kept elsewhere
        z_hand = np.arange(-hand.tip_m - 1e-9, 0.0, 0.5 * body.panel_m)
        zi = np.unique(np.r_[zs, z_hand[z_hand > zc]])
        # a knot of the bell's within 0.2 mm of the hand's grid: one point (the ends kept)
        zi = zi[np.r_[True, np.diff(zi) > 2e-4]]
        zi[-1] = zs[-1]
        rb = body.radius(zi)
        ri = np.sqrt(np.maximum(rb * rb - hand.blocked_m2(zi, rb) / math.pi, 0.0))
        inner = np.c_[ri, zi]
    else:
        inner = bare
    z_tail = zc - body.tail_m
    zb = np.array(body.z_m)
    keep = (zb < zc) & (zb > z_tail)
    zt = np.r_[zc, zb[keep][::-1], z_tail]
    back = np.c_[body.radius(zt) + body.wall_m, zt]
    back[0] = outer[0]

    def wall_size(p):  # finer toward the rim and in the narrow throat
        dist = np.hypot(p[0] - bare[-1, 0], p[1] - bare[-1, 1])
        return min(body.panel_m, body.rim_panel_m + 0.25 * dist, 1e-3 + 0.2 * max(p[0], 5e-3))

    segs: list[tuple[np.ndarray, int]] = []
    n_cut = max(4, int(math.ceil(rc / min(body.panel_m, 4e-3))))
    segs.append((np.c_[np.linspace(0.0, rc, n_cut + 1), np.full(n_cut + 1, zc)], bell.VIB))
    segs.append((bell._resample(inner, wall_size), 0))
    c = 0.5 * (bare[-1] + outer[-1])
    rad = 0.5 * body.wall_m
    a0 = math.atan2(bare[-1, 1] - c[1], bare[-1, 0] - c[0])
    n_rim = max(6, int(math.ceil(math.pi * rad / body.rim_panel_m)))
    ang = a0 + np.linspace(0.0, math.pi, n_rim + 1)
    rim = c[None, :] + rad * np.c_[np.cos(ang), np.sin(ang)]
    if rim[n_rim // 2, 1] < c[1]:
        ang = a0 - np.linspace(0.0, math.pi, n_rim + 1)
        rim = c[None, :] + rad * np.c_[np.cos(ang), np.sin(ang)]
    rim[0], rim[-1] = inner[-1], outer[-1]
    segs.append((rim, 0))
    segs.append((bell._resample(outer[::-1], wall_size), 0))

    def tail_size(p):
        return min(body.tail_panel_m, body.panel_m + 0.05 * (zc - p[1]))

    segs.append((bell._resample(back, tail_size), 0))
    segs.append((bell._graded(back[-1], (0.0, z_tail), body.panel_m, body.tail_panel_m), 0))
    # CHIEF points: inside the plug behind the cut ...
    zi_c = np.linspace(zc - 0.01, z_tail + 0.01, 8)
    interior = [np.c_[body.radius(zi_c) * np.array([0.3, 0.6, 0.45, 0.2, 0.55, 0.35, 0.5, 0.25]),
                      zi_c]]  # fmt: skip
    if ring:
        # ... and inside the hand's ring (between the inner wall and the bare bell)
        zh = np.linspace(-hand.tip_m + 0.01, -0.02, 14)
        rb = body.radius(zh)
        ri = np.sqrt(np.maximum(rb * rb - hand.blocked_m2(zh, rb) / math.pi, 0.0))
        thick = rb - ri
        sel = thick > 4e-3
        frac = np.tile([0.35, 0.6, 0.45, 0.7, 0.5], 3)[: zh.size]
        interior.append(np.c_[(ri + frac * thick)[sel], zh[sel]])
    if hand is not None and hand.plug:
        # the hand as a body on the axis: its radius from its area, from the fingertips out
        zp = np.arange(-hand.tip_m, 0.0, 0.5 * body.panel_m)
        rp = np.sqrt(hand.blocked_m2(zp, body.radius(zp)) / math.pi)
        zp, rp = zp[rp > 1e-4], rp[rp > 1e-4]
        # the generating curve from the front pole (toward +z) round to the rear pole, the body
        # on its right: the front pole is the end nearer the mouth
        curve = np.vstack([[0.0, zp[-1] + 1e-3], np.c_[rp[::-1], zp[::-1]], [0.0, zp[0] - 1e-3]])
        segs.append((bell._resample(curve, lambda p: body.panel_m), 0))
        zh = np.linspace(zp[0] + 0.01, zp[-1] - 0.01, 10)
        rh = np.interp(zh, zp, rp) * np.tile([0.3, 0.55, 0.4, 0.2, 0.5], 2)
        interior.append(np.c_[rh, zh])
    p0, p1, tag = [], [], []
    for pts, t in segs:
        p0.append(pts[:-1])
        p1.append(pts[1:])
        tag += [t] * (len(pts) - 1)
    p0, p1 = np.vstack(p0), np.vstack(p1)
    ok = np.hypot(*(p1 - p0).T) > 1e-9
    return bor.Mesh(p0[ok], p1[ok], np.array(tag)[ok], rc, np.vstack(interior),
                    uniform=(bell.VIB,))  # fmt: skip


# --- the bell's responses, a mesh per band -------------------------------------------------


def code_key() -> str:
    """This module's and bell.py's syntax trees (docstrings and comments don't move the cache)."""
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
    return hashlib.sha256((ast.dump(tree) + bell.code_key()).encode()).hexdigest()


def hand_key(body: bell.Body, hand: Hand | None):
    """What of a hand the solution depends on: where it lies, ring or plug, and the area it
    blocks along the bell (to 0.01 mm^2 on a 0.5 mm grid). Keyed on that, not on the hand's
    parameters or its model's code: two descriptions of one shape share a solution."""
    if hand is None:
        return None
    z = np.arange(body.z_cut_m, 0.0, 0.5e-3)
    area = hand.blocked_m2(z, body.radius(z))
    return {"tip_m": round(hand.tip_m, 6), "plug": bool(hand.plug),
            "area_e8": np.round(area * 1e8).astype(int).tolist()}  # fmt: skip


def _phi_for(f_top: float, r_max: float) -> int:
    """Ring-integral points for a band: 8 per cycle of e^{-jkR} round the largest ring."""
    cycles = 2 * f_top * r_max / C
    return int(max(48, 16 * math.ceil(8 * cycles / 16)))


def _chunk(args) -> dict:
    from dataclasses import replace

    body, hand, panel, phi, fs, axis_m, theta_deg = args
    old = bor._PHI, bor._PHI_W
    try:
        bor._PHI = phi
        w = np.full(phi + 1, np.pi / phi)
        w[[0, -1]] *= 0.5
        bor._PHI_W = w * 2.0
        m = mesh(replace(body, panel_m=panel), hand)
        op = bell.operator(m)
        s_cut = math.pi * m.diaphragm_radius_m**2
        vn = np.where(m.tag == bell.VIB, 1.0 / s_cut, 0.0)
        wts = m.face_weights(bell.VIB)
        z_obs = np.asarray(axis_m, float)
        th = np.radians(np.asarray(theta_deg, float))
        z, ax, far = [], [], []
        for f in fs:
            p = bell.solve(op, float(f), vn)
            z.append(wts @ p)
            ax.append(bell.field_axis(m, float(f), p, vn, z_obs))
            far.append(bell.field_far(m, float(f), p, vn, th))
    finally:
        bor._PHI, bor._PHI_W = old
    return {"z": np.array(z), "axis": np.array(ax), "far": np.array(far), "n": m.n}


def responses(
    body: bell.Body,
    hand: Hand | None,
    f_hz: np.ndarray,
    axis_m: tuple[float, ...] = (1.0, 1.524),
    theta_deg: tuple[float, ...] = tuple(range(0, 181, 5)),
    workers: int = 4,
) -> dict:
    """``bell.responses`` for the horn's bell with ``hand``: per frequency, for a unit flow
    through the cut, ``z`` (Pa s / m^3), ``axis`` (Pa at ``axis_m`` ahead of the mouth) and
    ``far`` (Pa m at ``theta_deg`` from the bell's axis). Cached by the body, the hand's blocked
    area (``hand_key``), the grid and this module's code."""
    f_hz = np.asarray(f_hz, float)
    tag = json.dumps([asdict(body), hand_key(body, hand), axis_m, theta_deg, BANDS],
                     sort_keys=True)  # fmt: skip
    key = hashlib.sha256(code_key().encode() + tag.encode() + f_hz.tobytes()).hexdigest()[:16]
    path = CACHE / f"horn_bell_{key}.npz"
    if path.exists():
        d = np.load(path)
        return {k: d[k] for k in d.files}
    r_max = max(body.r_m) + body.wall_m
    jobs, order = [], []
    lo = 0.0
    for top, panel in BANDS:
        idx = np.flatnonzero((f_hz > lo) & (f_hz <= top))
        lo = top
        if not idx.size:
            continue
        phi = _phi_for(top, r_max)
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
    }
    for c, p in zip(order, parts, strict=True):
        for k in out:
            out[k][c] = p[k]
    out["f_hz"] = f_hz
    out["axis_m"] = np.array(axis_m)
    out["theta_deg"] = np.array(theta_deg, float)
    out["cut_area_m2"] = np.array(math.pi * float(body.radius(body.z_cut_m)) ** 2)
    out["panels"] = np.array(sorted({int(p["n"]) for p in parts}))
    CACHE.mkdir(parents=True, exist_ok=True)
    np.savez(path, **out)
    return out
