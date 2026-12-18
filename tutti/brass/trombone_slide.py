"""The trombone's slide in the playing loop (docs/brass/TROMBONE_PLAN.md "The slide").

A slide changes the tube's length while it sounds. The brass loop's grid is fixed, so here the
slide is **a stretch of its own cells**: the slide's air (``trombone.Geometry.slide_points``:
the first inner tube after the leadpipe, the outer tube past it, the crook, the outer tube, the
second inner tube) is always ``N`` cells, each ``L(e) / N`` long at the extension ``e``, and each
cell's mass, section and loss and each node's volume are the integrals of the bore as it is at
that extension. So a held note at any extension is the bore at that extension on a grid whose
slide cells are longer than the rest (``N`` is set at the closed slide, so the cells are never
shorter than the grid's and the Courant number stays under 0.9: 0.5 at the full reach). A moving
slide is the same with the coefficients following the extension per sample: tabulated on a
1 cm grid of extensions (``EXT_STEP_M``) and interpolated, the same way in the Python reference
(``_run_python``, a copy of ``lips._run_python`` with the slide's update) and in the Rust loop
(``brass_run(..., slide=)``, ``brass::SlideModel``); ``tests/brass/test_trombone_slide.py``
holds them together.

What the stretch is not: the air does not flow with the slide (the slide moves at most ~2 m/s,
under 1 % of the sound's speed), and the energy the player's arm puts in or takes out is the
work the stretched coefficients do, not modelled from the moving walls (Willemsen et al., DAFx
2021, add and remove grid points instead; their method was not copied).

``nl`` (the waves' steepening): a held note's layout is the grid's at its extension. A moving
slide's is laid out at the take's shortest extension (its substeps safe for the shortest cells)
and each node's 1 / length in the slide follows the extension per sample (``steep_slide``: the
slide's cells all have one length at an extension, ``SlideNet.lens``), as its masses do
(TROMBONE_PLAN.md "TB3": kept at the first extension a take from first position out to seventh
steepened the slide's 1.37 -> 2.47 m of air as if it were 1.37 m, 1.8 x too fast)
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

from tutti.brass import brass, lips, radiation, steepen
from tutti.brass import trombone as tb
from tutti.brass.brass import (
    COURANT,
    FS_SIM,
    LOSS_CORNERS_HZ,
    LOSS_REF_RADIUS_M,
    RHO,
    C,
    Profile,
    loss_terms,
)
from tutti.woodwind.air import AIR_VISCOSITY

EXT_MAX_M = 0.62  # the tables' reach: past seventh position (the outer tube is 0.53 m)
EXT_STEP_M = 0.01
CACHE = Path(__file__).resolve().parents[2] / "cache" / "brass" / "trombone"


@dataclass
class SlideNet:
    """The trombone's network with its slide's tables: ``net`` at extension 0, the slide's
    cells and nodes, and their masses, sections and volumes over ``ext``."""

    geo: tb.Geometry
    cut_z_m: float  # the bore's end from the bell's mouth (0: the mouth; < 0: the BEM's cut)
    net: brass.Network
    cells: np.ndarray
    nodes: np.ndarray
    ext: np.ndarray
    mass: np.ndarray  # (ext, cells)
    lens: np.ndarray  # (ext,) the slide's cells' length
    volume: np.ndarray  # (ext, nodes)
    m_rest: float  # the bore past the end node to the cut, as a mass (the load's)

    def at(self, ext_m: float) -> brass.Network:
        """The network at an extension (exactly the tables' integrals, not interpolated)."""
        m, ln, v = _slide_geometry(self.geo, self, float(ext_m))
        mass = self.net.mass.copy()
        mass[self.cells] = m
        area = RHO * self._lens0() / mass
        area[self.cells] = RHO * ln / m
        vol = self.net.volume.copy()
        vol[self.nodes] = v
        return replace(self.net, mass=mass, area=area, radius=np.sqrt(area / math.pi), volume=vol)

    def _lens0(self) -> np.ndarray:
        return self.net.area * self.net.mass / RHO


def _cell_ranges(geo: tb.Geometry, sn, ext_m: float) -> list[tuple[float, float]]:
    """The slide's cells' [a, b] on the bore at an extension."""
    xa, _ = geo.stretch_span(ext_m)
    ln = geo.slide_m(ext_m) / sn.cells.size
    return [(xa + k * ln, xa + (k + 1) * ln) for k in range(sn.cells.size)]


def _slide_geometry(geo: tb.Geometry, sn, ext_m: float):
    """The slide's cells' masses, their length and its nodes' volumes at an extension (the
    nodes at its two ends keep their outer halves, which don't move)."""
    h = geo.horn(ext_m).main
    rng_ = _cell_ranges(geo, sn, ext_m)
    mass = np.array([RHO * h.inertance_len(a, b) for a, b in rng_])
    ln = rng_[0][1] - rng_[0][0]
    vol = np.zeros(sn.nodes.size)
    for k, (a, b) in enumerate(rng_):
        vol[k] += h.volume(a, a + ln / 2)
        vol[k + 1] += h.volume(a + ln / 2, b)
    vol[0] += sn._outer[0]
    vol[-1] += sn._outer[1]
    return mass, ln, vol


def build(geo: tb.Geometry, cut_z_m: float = 0.0) -> SlideNet:
    """The network: the mouthpiece and leadpipe on the grid's spacing (rounded up to fit), the
    slide in ``N`` stretched cells, the rest on the grid's spacing to the cut (``cut_z_m``
    from the mouth; the bore past the last node as ``brass.build`` leaves it)."""
    dx = C / FS_SIM / COURANT
    h0 = geo.horn(0.0).main
    xa, xb = geo.stretch_span(0.0)
    n_f = max(int(xa / dx), 1)
    dx_f = xa / n_f
    n_s = int((xb - xa) / dx)
    x_cut = h0.length_m + cut_z_m
    l_b = x_cut - xb
    n_b = int(l_b / dx)
    extra = l_b - n_b * dx
    n_nodes = n_f + n_s + n_b + 1
    left, right, mass, lens = [], [], [], []
    volume = np.zeros(n_nodes)

    def cell(j: int, a: float, b: float) -> None:
        left.append(j)
        right.append(j + 1)
        mass.append(RHO * h0.inertance_len(a, b))
        lens.append(b - a)
        volume[j] += h0.volume(a, 0.5 * (a + b))
        volume[j + 1] += h0.volume(0.5 * (a + b), b)

    for k in range(n_f):
        cell(k, k * dx_f, (k + 1) * dx_f)
    ln_s = (xb - xa) / n_s
    for k in range(n_s):
        cell(n_f + k, xa + k * ln_s, xa + (k + 1) * ln_s)
    for k in range(n_b):
        cell(n_f + n_s + k, xb + k * dx, xb + (k + 1) * dx)
    mass_a = np.asarray(mass)
    area = RHO * np.asarray(lens) / mass_a
    r_end = float(h0.radius(np.array([x_cut]))[0])
    net = brass.Network(
        n_nodes=n_nodes,
        left=np.asarray(left),
        right=np.asarray(right),
        mass=mass_a,
        area=area,
        radius=np.sqrt(area / math.pi),
        volume=volume,
        end_node=n_nodes - 1,
        extra_m=extra,
        end_r_m=r_end,
        ports=[],
    )
    cells = np.arange(n_f, n_f + n_s)
    nodes = np.arange(n_f, n_f + n_s + 1)
    m_rest = RHO * h0.inertance_len(x_cut - extra, x_cut)
    sn = SlideNet(geo, cut_z_m, net, cells, nodes, np.zeros(0), np.zeros((0, 0)),
                  np.zeros(0), np.zeros((0, 0)), m_rest)  # fmt: skip
    # the slide's end nodes' outer halves (the leadpipe's last cell, the gooseneck's first)
    sn._outer = (h0.volume(xa - dx_f / 2, xa), h0.volume(xb, xb + dx / 2))
    ext = np.arange(0.0, EXT_MAX_M + 1e-9, EXT_STEP_M)
    tabs = [_slide_geometry(geo, sn, e) for e in ext]
    sn.ext = ext
    sn.mass = np.array([t[0] for t in tabs])
    sn.lens = np.array([t[1] for t in tabs])
    sn.volume = np.array([t[2] for t in tabs])
    return sn


# --- the loop's coefficients ------------------------------------------------------------------


def tables(sn: SlideNet) -> dict:
    """The slide's coefficients on the extension grid, as ``lips.setup`` computes them for a
    cell and a node."""
    dt = 1.0 / FS_SIM
    area = RHO * sn.lens[:, None] / sn.mass
    scale = LOSS_REF_RADIUS_M / np.sqrt(area / math.pi)
    alpha0, alpha_k = loss_terms()
    a0 = alpha0 * scale * C * dt
    c0 = (1 - a0) / (1 + a0)
    c1 = dt / (sn.mass * (1 + a0))
    c2 = 2 * alpha_k[None, :, None] * scale[:, None, :] * C * dt / (1 + a0)[:, None, :]
    kp = dt * RHO * C * C / sn.volume
    return {"c0": c0, "c1": c1, "c2": c2, "kp": kp}


def slide_json(sn: SlideNet, t: dict) -> dict:
    return {
        "cells": sn.cells.tolist(),
        "nodes": sn.nodes.tolist(),
        "ext0": float(sn.ext[0]),
        "dext": float(sn.ext[1] - sn.ext[0]),
        "nk_ext": int(sn.ext.size),
        "c0": t["c0"].ravel().tolist(),
        "c1": t["c1"].ravel().tolist(),
        "c2": t["c2"].ravel().tolist(),
        "kp": t["kp"].ravel().tolist(),
    }


def steep_slide(sn: SlideNet, lay: steepen.Layout, ext_m: float) -> tuple[np.ndarray, np.ndarray]:
    """Per entry of a steepening layout made at ``ext_m``: how many of its two cells are the
    slide's (0, 1, 2) and the other's length (m), so that its 1 / length at any extension is
    2 / (n x the slide's cell length + the other's)."""
    slide = np.zeros(int(np.max(lay.cells, initial=0)) + 1 if lay.cells.size else 0, bool)
    ours = sn.cells[sn.cells < slide.size]
    slide[ours] = True
    n = np.zeros(lay.k)
    for c, k in zip(lay.cells.tolist(), lay.ck.tolist(), strict=True):
        if slide[c]:
            n[k] += 1.0  # the entry on its right has it as its cell in
            n[k + 1] += 1.0  # ... and on its left as its cell out
    n = np.where(lay.interior & (lay.inv_len > 0.0), n, 0.0)
    ls = float(interp(sn, sn.lens, ext_m))
    total = np.where(n > 0.0, 2.0 / np.where(lay.inv_len > 0.0, lay.inv_len, 1.0), 0.0)
    return n, np.where(n > 0.0, total - n * ls, 0.0)


def interp(sn: SlideNet, tab: np.ndarray, ext_m: float) -> np.ndarray:
    """A table at an extension, as the Rust loop interpolates it."""
    k_n = sn.ext.size
    t = min(max((ext_m - float(sn.ext[0])) / float(sn.ext[1] - sn.ext[0]), 0.0), k_n - 1.0)
    k = min(int(math.floor(t)), k_n - 2)
    f = t - k
    return tab[k] + f * (tab[k + 1] - tab[k])


# --- the radiation: the bell's BEM on the trombone's cut ------------------------------------


@dataclass
class Prepared:
    """The network with its end's load and output filter (``load`` None: a bare bore to its
    mouth with brass.py's bell, L || R, and its monopole on the axis: ``bare``)."""

    sn: SlideNet
    load: radiation.Load | None
    discrete: dict | None
    fir: np.ndarray | None
    report: dict

    def radiate(self, flow: np.ndarray) -> np.ndarray:
        if self.fir is None:
            from scipy import signal

            y = RHO / (4 * math.pi) * np.gradient(flow, 1.0 / FS_SIM)
            wc = C / self.sn.net.end_r_m
            b, a = signal.bilinear([2 / wc, 1], [1 / wc, 1], FS_SIM)
            return signal.lfilter(b, a, y)
        return radiation.Prepared.radiate(self, flow)  # type: ignore[arg-type]


def bare(geo: tb.Geometry) -> Prepared:
    """The bore to its mouth with brass.py's bell (checks and tests, not the instrument)."""
    return Prepared(build(geo, 0.0), None, None, None, {})


_PREP: dict = {}


def prepare(geo: tb.Geometry, rad, workers: int = 4) -> Prepared:
    """The network cut at the bell's BEM cut, the fitted passive load at its end node and the
    output's FIR (``rad``: a ``horn_radiation.HornRadiation`` with the trombone's profile and
    no hand). The bell does not move with the slide: one solution for every position."""
    from tutti.brass import horn_radiation as hr
    from tutti.brass.horn_bell import CACHE as HB_CACHE
    from tutti.brass.horn_bell import TOP_HZ, code_key

    key = (geo, rad)
    if key in _PREP:
        return _PREP[key]
    body = rad.body_obj()
    r = hr.bem(rad, workers)
    sn = build(geo, cut_z_m=body.z_cut_m)
    if abs(sn.net.end_r_m - body.radius(body.z_cut_m)) > 1e-6:
        raise ValueError("the trombone's cut isn't the bell's")
    zc = RHO * C / float(r["cut_area_m2"])
    f_top = np.arange(TOP_HZ[1] + 250.0, FS_SIM / 2, 250.0)
    f_b = r["f_hz"]
    y_b = 1.0 / (r["z"] + 1j * 2 * np.pi * f_b * sn.m_rest)
    f = np.r_[f_b, f_top]
    y = np.r_[y_b, 1.0 / (zc + 1j * 2 * np.pi * f_top * sn.m_rest)]
    weight = np.r_[np.ones(f_b.size), np.full(f_top.size, 0.03)]
    tag = hashlib.sha256(
        code_key().encode() + Path(radiation.__file__).read_bytes() + r["z"].tobytes()
        + np.float64(sn.m_rest).tobytes()
    ).hexdigest()[:16]  # fmt: skip
    cache = HB_CACHE / f"load_{tag}.json"
    if cache.exists():
        d = json.loads(cache.read_text(encoding="utf-8"))
        load = radiation.Load(
            d["d"], d["w_l"], *(tuple(tuple(x) for x in d[k]) for k in ("real", "pairs"))
        )
        report = d["report"]
    else:
        load, report = radiation.fit_load(f, y, weight=weight, constant=False,
                                          n_pairs=hr.N_PAIRS)  # fmt: skip
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps({**load.as_json(), "report": report}), encoding="utf-8")
    out = Prepared(sn, load, load.discrete(1.0 / FS_SIM), hr.fir(rad, hr.transfer(rad, r)), report)
    _PREP[key] = out
    return out


def end_admittance(prep: Prepared, f_hz: np.ndarray, rad) -> np.ndarray:
    """The BEM's admittance at the end node (the rest mass in series), on ``f_hz`` (splined)."""
    from scipy.interpolate import CubicSpline

    from tutti.brass import horn_radiation as hr

    r = hr.bem(rad)
    y = 1.0 / (r["z"] + 1j * 2 * np.pi * r["f_hz"] * prep.sn.m_rest)
    re, im = CubicSpline(r["f_hz"], y.real), CubicSpline(r["f_hz"], y.imag)
    return re(f_hz) + 1j * im(f_hz)


def impedance(sn: SlideNet, ext_m: float, f_hz: np.ndarray, y_end) -> np.ndarray:
    """The input impedance at the cup (Pa s / m^3) at an extension, ``y_end(f)`` the end node's
    load (``radiation.horn_response`` on the network at that extension)."""
    net = sn.at(ext_m)
    z, _ = radiation.horn_response(brass.Horn(sn.geo.horn(ext_m).main, ()), np.zeros(0), f_hz,
                                   net, y_end)  # fmt: skip
    return z


def mouth_admittance(sn: SlideNet):
    """The end's load for a bore that runs to its mouth (cut 0): brass.py's bell (L || R, the
    end correction 0.61 r plus the bore past the last node; the check before the BEM)."""
    return radiation.old_end_admittance(sn.net)


# --- the loop -------------------------------------------------------------------------------


def simulate(
    prep: Prepared,
    ctl: brass.Controls,
    lip: lips.Lip,
    ext_m: np.ndarray | float,
    nl: float = 0.0,
    engine: str | None = None,
    embouchure: tuple | None = None,
) -> dict[str, np.ndarray]:
    """The trombone played: ``lips.simulate`` with the slide's extension per sample (a number:
    held there). Returns its outputs with 'radiated' at the radiation's listening point.

    ``embouchure``: (width m, mass law ``Lip.mu_hz``) per sample (or numbers) in place of
    ``lip``'s own two (the horn's ``horn_embouchure``: the pedals' lighter, wider lips inside
    a line, TROMBONE_PLAN.md "The pedals"); None: ``lip``'s own, bit for bit as before."""
    engine = engine or lips.ENGINE
    sn = prep.sn
    n = ctl.mouth_pa.size
    ext = np.full(n, float(ext_m)) if np.ndim(ext_m) == 0 else np.asarray(ext_m, float)
    if ext.size != n:
        raise ValueError("the slide's track and the controls differ in length")
    if np.any(ext < 0) or np.any(ext > sn.ext[-1]):
        raise ValueError(f"the slide's extension outside 0..{sn.ext[-1]:.2f} m")
    horn = brass.Horn(sn.geo.horn(0.0).main, ())
    net_first = sn.at(float(ext[0]))
    s = lips.setup(horn, ctl, sn.net)
    s["nl"] = float(nl)
    if prep.discrete is not None:
        s["load"] = prep.discrete
    moving = bool(np.ptp(ext) > 0.0)
    if nl != 0.0 and not moving:  # a held note: the layout at its extension
        s["nl_layout"] = lips.setup(horn, ctl, net_first)["nl_layout"]
    elif nl != 0.0:  # at the shortest extension, its slide lengths following the take
        lay = lips.setup(horn, ctl, sn.at(float(ext.min())))["nl_layout"]
        s["nl_layout"] = lay
        s["nl_slide"] = steep_slide(sn, lay, float(ext.min()))
    t = tables(sn)
    emb = None
    if embouchure is not None:
        width = np.ascontiguousarray(np.broadcast_to(np.asarray(embouchure[0], float), (n,)))
        mass = np.ascontiguousarray(np.broadcast_to(np.asarray(embouchure[1], float), (n,)))
        if not (np.all(np.isfinite(width)) and np.all(width > 0.0) and np.all(np.isfinite(mass))):
            raise ValueError("the embouchure's tracks: a width over 0 and a finite mass law")
        emb = (width, mass)
    if engine == "rust":
        out = _run_rust(sn, lip, s, t, ctl, ext, emb)
    elif engine == "python":
        out = _run_python(sn, ctl, lip, s, t, ext, emb)
    else:
        raise ValueError(f"engine {engine!r}: 'rust' or 'python'")
    out["radiated"] = prep.radiate(out["bell"])
    return out


def _run_rust(sn, lip, s, t, ctl, ext, emb=None) -> dict:
    from tutti.core import engines

    engines.check_build()
    import tutti_engines

    model = json.loads(lips.model_json(sn.net, lip, s))
    model["slide"] = slide_json(sn, t)
    if "nl_slide" in s and model.get("steep") is not None:
        model["steep"]["slide_n"] = s["nl_slide"][0].tolist()
        model["steep"]["fixed_len"] = s["nl_slide"][1].tolist()
        model["slide"]["lens"] = np.asarray(sn.lens, float).tolist()
    per = np.concatenate([ctl.mouth_pa, ctl.tongue, ctl.lip_hz]).astype(float)
    empty = np.zeros(0)
    if emb is None:
        bell, mp, hh, x, u, sx = tutti_engines.brass_run(
            json.dumps(model), per, empty, empty, np.zeros(0, np.uint8), slide=ext
        )
    else:
        bell, mp, hh, x, u, sx = tutti_engines.brass_run(
            json.dumps(model), per, empty, empty, np.zeros(0, np.uint8),
            np.concatenate(emb).astype(float), slide=ext,
        )  # fmt: skip
    return {"bell": bell, "mouthpiece": mp, "lips": hh, "h": x, "flow": u, "swing": sx}


def _run_python(sn: SlideNet, ctl: brass.Controls, lip: lips.Lip, s: dict, t: dict,
                ext_tr: np.ndarray, emb=None) -> dict:  # fmt: skip
    """``lips._run_python`` (copied, with no valves) with the slide's coefficients at each
    step's extension, set before the step's flows (as ``brass::run``); with ``emb`` the lips'
    width and mass law per step (``horn_embouchure._run_python``'s lines)."""
    net = sn.net
    dt = s["dt"]
    nn = net.n_nodes
    nc = net.left.size
    left, right = net.left, net.right
    kp = s["kp"].copy()
    c0, c1, c2 = s["c0"].copy(), s["c1"].copy(), s["c2"].copy()
    km = s["km"]
    beta = s["beta"]
    e = net.end_node
    mu = lip.mu
    gflow = lip.width_m * math.sqrt(2 / RHO)
    kp0 = float(kp[0])
    exp2 = lip.area_exp == 2.0
    ex1 = lip.area_exp - 1.0
    hs = lip.smooth_m
    sw = lip.width_m * lip.swept_m / dt
    two = lip.swing_len_m > 0.0
    swx = lip.width_m * lip.swing_sweep_m / dt
    qx = lip.q_swing if lip.q_swing > 0.0 else lip.q
    g_open = lip.swing_open if two else 0.0
    x = x_prev = lip.x_rest_m
    unsteady = lip.chan_inert_m > 0.0 or lip.chan_viscous > 0.0
    inert = RHO * lip.chan_inert_m / dt
    visc = lip.chan_viscous * 12 * AIR_VISCOSITY * lip.thick_m
    v_jet = 0.0
    nl = s.get("nl", 0.0)
    steep = None
    slide_n = fixed_len = sel = None
    if nl != 0.0:
        lay = s["nl_layout"]
        if "nl_slide" in s:  # the slide's 1 / lengths follow the extension (``steep_slide``)
            lay = replace(lay, inv_len=lay.inv_len.astype(float).copy())
            slide_n, fixed_len = s["nl_slide"]
            sel = np.flatnonzero(slide_n > 0.0)
        steep = steepen.Steepener(lay, nl, dt)
    load = s.get("load")
    kpn = s["kpn"]
    r_bell, den_n = s["r_bell"], s["den_n"]
    u_bell = 0.0
    if load is not None:
        ld_m, ld_n, ld_cm, ld_g = load["m"], load["n"], load["cm"], load["g"]
        xl = np.zeros(ld_n.size)
    cells, nodes = sn.cells, sn.nodes
    t_c0, t_c1, t_c2, t_kp = t["c0"], t["c1"], t["c2"], t["kp"]
    ext_now = float("nan")
    n_t = ctl.mouth_pa.size
    p = np.zeros(nn)
    q = np.zeros(nc)
    m = np.zeros((len(LOSS_CORNERS_HZ), nc))
    h = h_prev = None
    out_bell = np.zeros(n_t)
    out_mp = np.zeros(n_t)
    out_h = np.zeros(n_t)
    out_x = np.zeros(n_t)
    out_u = np.zeros(n_t)
    out_s = np.zeros(n_t)
    pm_arr, tg_arr, fl_arr = ctl.mouth_pa, ctl.tongue, ctl.lip_hz
    bincount = np.bincount
    g0 = math.sqrt(2 / RHO)
    wd = lip.width_m
    mu_hz = lip.mu_hz
    wd_arr = mh_arr = None
    if emb is not None:
        wd_arr, mh_arr = emb[0].tolist(), emb[1].tolist()
    for i in range(n_t):
        if wd_arr is not None:  # the embouchure at this step
            wd = wd_arr[i]
            mu_hz = mh_arr[i]
            gflow = wd * g0
            sw = wd * lip.swept_m / dt
            swx = wd * lip.swing_sweep_m / dt
        fl = fl_arr[i]
        w = 2 * math.pi * fl
        hrest = min(lip.k_m_hz / max(fl, 1.0), lip.h_max_m)
        if lip.h_offset_m != 0.0:
            hrest = hrest + lip.h_offset_m
        if h is None:
            h = h_prev = hrest
        ev = float(ext_tr[i])
        if ev != ext_now:  # the slide at this step
            ext_now = ev
            c0[cells] = interp(sn, t_c0, ev)
            c1[cells] = interp(sn, t_c1, ev)
            c2[:, cells] = interp(sn, t_c2, ev)
            kp[nodes] = interp(sn, t_kp, ev)
            if sel is not None:
                ls = float(interp(sn, sn.lens, ev))
                steep.lay.inv_len[sel] = 2.0 / (slide_n[sel] * ls + fixed_len[sel])
        dp = p[right] - p[left]
        dq = q - m
        m += km * dq
        q_new = c0 * q - c1 * dp - (c2 * dq).sum(axis=0)
        if steep is not None:
            steep.apply(p, q_new)
        q = q_new
        p0 = p[0]
        pm = pm_arr[i] * (1.0 - tg_arr[i])
        if mu_hz > 0.0:
            mu = mu_hz / max(fl, 1.0)
        ap = h if g_open == 0.0 else h + g_open * (x - lip.x_rest_m)
        if two:
            wx = w * lip.swing_ratio
            gx = 0.5 * (wx / qx) * dt
            fx = (pm - p0) / mu - wx * wx * (x - lip.x_rest_m)
            if g_open != 0.0 and lip.contact_k > 0.0 and ap < 0.0:
                fx -= g_open * lip.contact_k * w * w * ap
                gx += 0.5 * g_open * g_open * (w * math.sqrt(lip.contact_k) / lip.contact_q) * dt
            x_new = (2 * x - (1 - gx) * x_prev + dt * dt * fx) / (1 + gx)
            pch = p0 if ap > 0.0 else lip.chan_closed * p0
            force = 2 * ((pm - p0) * x * lip.lever + lip.thick_m * pch) / (lip.swing_len_m * mu)
            force -= w * w * (h - hrest)
            x_prev, x = x, x_new
        else:
            force = (pm - p0) / mu - w * w * (h - hrest)
        hg = 0.5 * (w / lip.q) * dt
        if lip.q_closed > 0.0 and ap < 0.0:
            hg = 0.5 * (w / lip.q_closed) * dt
        if lip.stiff_m > 0.0:
            xs = (h - hrest) / lip.stiff_m
            force -= w * w * (h - hrest) * xs * xs
        if lip.contact_k > 0.0 and ap < 0.0:
            force -= lip.contact_k * w * w * ap
            hg += 0.5 * (w * math.sqrt(lip.contact_k) / lip.contact_q) * dt
        h_new = (2 * h - (1 - hg) * h_prev + dt * dt * force) / (1 + hg)
        h_prev, h = h, h_new
        ap = h if g_open == 0.0 else h + g_open * (x - lip.x_rest_m)
        pn0 = p[e]
        div = bincount(right, q, nn) - bincount(left, q, nn)
        p += kp * div
        if load is None:
            pn1 = (p[e] - kpn * (u_bell + beta * pn0 / 2)) / den_n
            u_bell_new = u_bell + beta * (pn0 + pn1)
            out_bell[i] = 0.5 * (u_bell + u_bell_new) + pn1 / r_bell
            u_bell = u_bell_new
        else:
            u0 = float(ld_cm @ xl) + ld_g * pn0
            pn1 = (p[e] - kpn * u0) / (1 + kpn * ld_g)
            out_bell[i] = u0 + ld_g * pn1
            xl = ld_m @ xl + ld_n * (pn0 + pn1)
        p[e] = pn1
        base = p[0]
        if sw != 0.0:
            base = base + kp0 * sw * (h - h_prev)
        if swx != 0.0:
            base = base + kp0 * swx * (x - x_prev)
        d = pm - base
        hh = ap if ap > 0 else 0.0
        if exp2:
            if hs > 0:
                hh = hh * hh / (hh + hs)
        elif hh > 0.0:
            hh = hh * (hh / (hh + hs)) ** ex1
        if unsteady:
            if hh > 1e-9:
                sa = wd * hh
                b = kp0 * sa + inert + visc / (hh * hh)
                c = d + inert * v_jet
                v_jet = math.copysign(2 * abs(c) / (b + math.sqrt(b * b + 2 * RHO * abs(c))), c)
                u_lip = sa * v_jet
            else:
                v_jet = 0.0
                u_lip = 0.0
        elif hh > 1e-9 and d != 0.0:
            gg = gflow * hh
            u_lip = math.copysign(
                2 * abs(d) / (kp0 + math.sqrt(kp0 * kp0 + 4 * abs(d) / (gg * gg))), d
            )
        else:
            u_lip = 0.0
        p[0] = base + kp0 * u_lip
        out_mp[i] = p[0]
        out_h[i] = hh
        out_x[i] = ap
        out_u[i] = u_lip
        out_s[i] = x
    return {"bell": out_bell, "mouthpiece": out_mp, "lips": out_h, "h": out_x, "flow": out_u,
            "swing": out_s}  # fmt: skip


__all__ = [
    "EXT_MAX_M", "EXT_STEP_M", "Prepared", "SlideNet", "bare", "build", "impedance", "interp",
    "mouth_admittance", "prepare", "simulate", "tables",
]  # fmt: skip
del Profile
