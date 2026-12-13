"""The deep reed's time loop in Rust (2026-12-11, LEDGER B-215): the bassoon's shell reed with the
lip's pad, on the bassoon's tube, ~50 x the Python loops.

The references stay, unchanged (their bytes key the cached reed builds and the fits):

- the reed's step: ``shell_reed.ShellReed._step_once`` and its dense form with the lip's pad,
  ``scripts/woodwind/bassoon_lip_follow.TissueReed`` (the "dense reed" below);
- the tube: ``bassoon_reed.simulate`` with the reed's update replaced by the shell's step
  (``scripts/woodwind/bassoon_shell_play._patched``).

This module builds the tube's model with ``bassoon_reed.simulate``'s own expressions (every
module constant read at call time), packs a dense reed's matrices, runs
``tutti_engines.bassoon_shell_run`` (``crates/tutti-woodwind/src/shell.rs``) and radiates the
holes' and the bell's flows as the reference does. ``tests/woodwind/test_shell_rust.py`` checks the
reed's step and the whole loop against the references. They agree to round-off per step, not bit
for bit: the references' products go through BLAS, and the Rust step runs on the stepped modes
only (the massless ones carry no velocity).

Not in the Rust loop (use the Python reference): the lips' bodies and the film (``ShellReed.
lip_body``, ``film_rows``), the wall's shunt loss (``WallLoss`` thermal / shunt), a forced area,
a driven flow, a reed track.

A dense reed, as ``arrays`` reads it: ``reed`` (the ShellReed: its reduced arrays and state),
``h`` and ``sub`` (the reed's step and its steps per tube step), ``g1``, ``g2``, ``g3`` (the step's
gains on q, v and the acceleration), ``fp_k``, ``tg_k``, ``lam0_k``, ``kp``, ``kinv``, ``_dyn``
(the stepped modes), ``uni`` and ``uni_on`` (the lips pushing only), ``logging``, ``pad_b``,
``pad_w``, ``pad_area``, ``log`` and ``_n_step``. With ``live_arrays`` and ``live_state`` it is a
reed whose lip moves while it plays (``scripts/woodwind/bassoon_lip_live.LiveReed``: the lip's
press and the pad's place per tube step; ``shell.rs``'s ``Live``).
"""

from __future__ import annotations

import json
import math

import numpy as np

from tutti.core import engines
from tutti.woodwind import bassoon_reed as br
from tutti.woodwind import double_reed as dr
from tutti.woodwind.reed_rust import _radiate

LOG_KEYS = ("f_lip", "letgo", "pad_v2", "pad_w", "mode_p", "mode_t", "area")


def _f(x) -> np.ndarray:
    return np.ascontiguousarray(np.asarray(x, dtype=float)).ravel()


def _lips(name: str, lips: list[tuple], on: bool) -> dict:
    """Lips stacked for the engine: (b, c0, kw[, on]) each."""
    out = {
        f"{name}_n": _f([lip[1].size for lip in lips]),
        f"{name}_b": _f(np.concatenate([lip[0].ravel() for lip in lips])) if lips else _f([]),
        f"{name}_c0": _f(np.concatenate([lip[1] for lip in lips])) if lips else _f([]),
        f"{name}_kw": _f(np.concatenate([lip[2] for lip in lips])) if lips else _f([]),
    }
    if on:
        out[f"{name}_on"] = _f(np.concatenate([lip[3] for lip in lips])) if lips else _f([])
    return out


def arrays(t, log_every: int = 0) -> dict:
    """A dense reed's matrices and state for the engine (``shell.rs``'s ``ShellModel`` and
    ``ShellState``). ``log_every``: what the lip saw every that many tube steps (0: no log)."""
    r = t.reed
    if r.n_body or r.film_rows:
        raise NotImplementedError("the lips' bodies and the film: the Python reference only")
    dyn = np.flatnonzero(t._dyn)
    qs = ~t._dyn
    for g in (t.g1, t.g2, t.g3):
        if qs.any() and np.any(g[:, qs] != 0.0):
            raise ValueError("the massless modes' gains aren't zero: not the dense reed's step")
    d = {
        "nr": float(r.nr), "nc": float(r.c_vert.size), "nt": float(r._nt),
        "sub": float(t.sub), "h": float(t.h), "near": float(r._near),
        "dyn_idx": _f(dyn),
        "gcat": _f(np.hstack([t.g1[:, dyn], t.g2[:, dyn], t.g3[:, dyn]])),
        "fp_k": _f(t.fp_k), "tg_k": _f(t.tg_k),
        "lam0_k": _f(t.lam0_k) if r._has_lam0 else _f([]),
        "out": _f(r._out), "kp": _f(t.kp),
        "rest_c": _f(r._rest_c), "kappa": _f(r.kappa), "c_contact": _f(r.c_contact),
        "tip_rest": _f(r.tip_rest), "tip_w": _f(r.tip_w),
        "side_leak": _f([] if r.side_leak is None else r.side_leak),
        "q": _f(r.q), "v": _f(r.v[dyn]), "acc": _f(r.acc[dyn]), "active": _f(r.active),
        "vol": float(r.vol), "steps": float(r.steps), "n_step": float(t._n_step),
        "lip_lost": float(r.lip_lost), "log_every": float(log_every),
    }  # fmt: skip
    d |= _lips("margin", list(r.lip_b), on=False)
    d |= _lips("uni", list(t.uni) if t.uni_on else [], on=True)
    if t.uni_on:
        d["uni_kinv"] = _f(t.kinv)
    if log_every:
        b, crest, kw, on = t.uni[0]
        if not t.uni_on:  # the glued patch: only its points at rest count
            keep = on > 0
            b, crest, kw, on = b[keep], crest[keep], kw[keep], on[keep]
        d |= _lips("log", [(b, crest, kw, on)], on=True)
        pb = t.pad_b[:, :, dyn]  # (sides, points, stepped modes)
        d["pad_p2"] = _f(np.einsum("sgi,g,sgj->ij", pb, t.pad_w, pb))
        d["pad_wq"] = _f((t.pad_w @ t.pad_b[0]) / t.pad_area)
        d["c_d"] = _f(r.c[dyn])
    if hasattr(t, "live_arrays"):  # the lip at run time (bassoon_lip_live.LiveReed)
        for k, v in t.live_arrays().items():
            d[k] = float(v) if np.ndim(v) == 0 else _f(v)
    return d


def load_state(t, state: dict) -> None:
    """The engine's final state back on the dense reed and its ShellReed, as the reference's
    step leaves them; the log's rows appended."""
    r = t.reed
    dyn = np.flatnonzero(t._dyn)
    r.q = np.asarray(state["q"], float)
    r.v = np.zeros(r.nr)
    r.acc = np.zeros(r.nr)
    r.v[dyn] = state["v"]
    r.acc[dyn] = state["acc"]
    r.active = np.asarray(state["active"], bool)
    r.vol = float(state["vol"])
    r.steps = int(state["steps"])
    r.lip_lost = float(state["lip_lost"])
    r.tip_w_now = np.asarray(state["tip_gap"], float)
    t._n_step = int(state["n_step"])
    t._lu_key, t._lu = None, None
    # the contacts' work in this run: reed steps with contact, solves, active vertices summed
    # over the solves, factorizations
    t.contact_stats = [int(v) for v in state["contact_stats"]]
    for k in LOG_KEYS:
        t.log[k].extend(state[f"log_{k}"].tolist())


def steps(t, dp_pa, tongue=None, log_every: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """The reed alone under ``dp_pa`` per tube step, from its current state (left as the
    reference's ``step`` would leave it): (area m^2, pumped flow m^3/s)."""
    engines.check_build()
    import tutti_engines

    dp = _f(dp_pa)
    tg = np.zeros(dp.size) if tongue is None else _f(tongue)
    area, swept, state = tutti_engines.shell_reed_run(arrays(t, log_every), dp, tg)
    load_state(t, state)
    if hasattr(t, "live_state"):
        t.live_state(state, dp.size)
    return area, swept


def _tube(bore, ctl, reed, chimneys: bool, wall, probe_x_m: float | None) -> dict:
    """``bassoon_reed.simulate``'s grid and constants as ``shell.rs``'s ``Bassoon``."""
    B = br
    RHO, C = B.RHO, B.C
    dt = 1.0 / B.FS_SIM
    dx = C * dt / B.COURANT
    n_cells = int(bore.length_m / dx)
    extra = bore.length_m - n_cells * dx
    nn = n_cells + 1
    x_node = np.arange(nn) * dx
    r_node = bore.radius(x_node)
    r_half = bore.radius(x_node[:-1] + dx / 2)
    s_node = math.pi * r_node**2
    s_half = math.pi * r_half**2
    vol = s_node * dx
    vol[0] /= 2
    vol[-1] /= 2
    vol[0] += reed.volume_m3
    nh = len(bore.hole_x_m)
    b = np.asarray(bore.hole_b_m, float)
    t = np.asarray(bore.hole_t_m, float)
    hole_s = math.pi * b * b
    pos = np.asarray(bore.hole_x_m, float) / dx
    j = np.floor(pos).astype(int)
    a = pos - j
    if np.any(j < 1) or np.any(j + 1 > n_cells - 1):
        raise ValueError(f"holes must sit inside the bore: {bore.hole_x_m}")
    w_hole = np.zeros((nn, nh))
    w_hole[j, np.arange(nh)] += 1 - a
    w_hole[j + 1, np.arange(nh)] += a
    ah = np.maximum(
        np.asarray(ctl.hole_area_m2, float).reshape(-1, nh) if nh else np.ones((1, 0)), 1e-14
    )
    shut = np.zeros(nh, bool)
    mov = np.zeros(nh, bool)
    if chimneys and nh:
        f_chim = C / (4 * (t + B.HOLE_INNER_CORR * b))
        closes = np.any(ah <= B.CLOSED_AREA_M2, axis=0)
        varies = np.any(ah != ah[:1], axis=0)
        mov = varies & closes & (f_chim < B.CHIMNEY_MAX_HZ)
        shut = (ah[0] <= B.CLOSED_AREA_M2) & ~varies & (f_chim < B.CHIMNEY_MAX_HZ)
    vol += w_hole @ (hole_s * t * np.where(shut | mov, 1 - B.CHIMNEY_BRANCH, 1.0))
    ib = np.flatnonzero(shut)
    t_e = t[ib] + B.HOLE_INNER_CORR * b[ib]
    c_br = B.CHIMNEY_BRANCH * hole_s[ib] * t[ib] / (RHO * C * C)
    w0_br = math.pi * C / (2 * t_e)
    m_br = 1 / (w0_br**2 * c_br)
    r_br = 2 * B.WALL_ALPHA * np.sqrt(w0_br / (2 * math.pi)) / b[ib] * C * m_br
    kp = dt * RHO * C * C / vol
    w_inj = kp[:, None] * w_hole
    l_in = RHO * (t + B.HOLE_INNER_CORR * b) / hole_s
    nk = len(B.LOSS_CORNERS_HZ)
    visc = bool(dr.HOLE_VISCOUS) and nh > 0
    if visc:
        r0_h, rk_h = dr.hole_loss_terms(l_in, b)
        r_visc = r0_h + rk_h.sum(axis=0)
        km_h = [1 - math.exp(-2 * math.pi * fk * dt) for fk in B.LOSS_CORNERS_HZ]
    else:
        r_visc, rk_h, km_h = np.zeros(0), np.zeros((nk, 0)), []
    im = np.flatnonzero(mov)
    if im.size:
        m_a, c_m, r_m, m_b = B.chimney_cells(b[im], t[im])
    else:
        m_a = c_m = r_m = m_b = np.zeros(0)
    z_half = RHO * C / s_half
    scale = B.LOSS_REF_RADIUS_M / r_half
    if wall is None:
        alpha0, alpha_k = B.loss_terms()
    else:
        if wall.thermal or wall.shunt_np_m > 0:
            raise NotImplementedError("the wall's shunt loss: the Python reference only")
        alpha0, alpha_k, _, _ = wall.terms()
    a0 = B.COURANT * alpha0 * dx * scale
    c0 = (1 - a0) / (1 + a0)
    c1 = B.COURANT / (z_half * (1 + a0))
    km = [1 - math.exp(-2 * math.pi * fk * dt) for fk in B.LOSS_CORNERS_HZ]
    c2 = 2 * B.COURANT * dx * alpha_k[:, None] * scale[None, :] / (1 + a0)[None, :]
    r_end = float(r_node[-1])
    s_end = math.pi * r_end**2
    l_bell = RHO * (0.61 * r_end + extra) / s_end
    r_bell = RHO * C / s_end
    beta = dt / (2 * l_bell)
    kpn = kp[-1]
    den_n = 1 + kpn * beta / 2 + kpn / r_bell
    slit_k = reed.slit_k if reed.slit_l_m > 0 else 0.0
    leak_a = reed.leak_scale * B.GROTHE_QRES_SLOPE
    if leak_a > 0 and slit_k > 0:
        raise NotImplementedError("the residual flow and the slit together")
    probe = None
    if probe_x_m is not None:
        jp = min(int(probe_x_m / dx), nn - 2)
        probe = [jp, probe_x_m / dx - jp]
    tube = {
        "dt": dt, "nn": nn, "nh": nh, "nk": nk, "kp": kp.tolist(), "c0": c0.tolist(),
        "c1": c1.tolist(), "c2": c2.ravel().tolist(), "km": km,
        "hole_j": [int(v) for v in j],
        "hole_w0": [float(w_hole[jj, h]) for h, jj in enumerate(j)],
        "hole_w1": [float(w_hole[jj + 1, h]) for h, jj in enumerate(j)],
        "hole_inj0": [float(w_inj[jj, h]) for h, jj in enumerate(j)],
        "hole_inj1": [float(w_inj[jj + 1, h]) for h, jj in enumerate(j)],
        "l_in": l_in.tolist(), "hole_b": b.tolist(),
        "rho_outer": RHO * B.HOLE_OUTER_CORR, "loss_rho": B.HOLE_LOSS * RHO,
        "rho_c": RHO * C, "radiation": True, "viscous": visc,
        "r_visc": np.atleast_1d(r_visc).tolist(), "rk_h": np.asarray(rk_h).ravel().tolist(),
        "km_h": km_h, "kpn": float(kpn), "beta": beta, "den_n": float(den_n), "r_bell": r_bell,
    }  # fmt: skip
    return {
        "tube": tube,
        "br_hole": [int(v) for v in ib], "br_m": m_br.tolist(), "br_c": c_br.tolist(),
        "br_r": r_br.tolist(),
        "mv_hole": [int(v) for v in im], "mv_ma": np.atleast_1d(m_a).tolist(),
        "mv_c": np.atleast_1d(c_m).tolist(), "mv_r": np.atleast_1d(r_m).tolist(),
        "mv_mb": np.atleast_1d(m_b).tolist(),
        "mv_open_m2": (B.MOVING_OPEN_SHARE * hole_s[im]).tolist(),
        "mv_dv_m3": (B.CHIMNEY_BRANCH * hole_s[im] * t[im]).tolist(),
        "vol": vol.tolist() if im.size else [], "kp_num": dt * RHO * C * C,
        "rho": RHO, "cf": reed.flow_coef, "inv_sc2": reed.inv_sc2,
        "recovery_floor": dr.RECOVERY_FLOOR, "smooth": reed.smooth_s, "s0": reed.s0_m2,
        "slit_k": slit_k, "slit_share": reed.slit_share, "leak_a": leak_a,
        "leak_b": reed.leak_scale * B.GROTHE_QRES_0, "leak_ramp_pa": B.LEAK_RAMP_PA,
        "probe": probe,
    }  # fmt: skip


def simulate(
    bore,
    ctl,
    reed,
    t,
    chimneys: bool = False,
    wall=None,
    probe_x_m: float | None = None,
    sources: bool = False,
    log_every: int = 0,
) -> dict[str, np.ndarray]:
    """``bassoon_reed.simulate``'s outputs with the dense reed ``t`` in place of the one-number
    reed's motion (``reed``, a BassoonReed, gives the flow law, the rest area ``s0_m2`` and the
    first node's lump), in Rust. ``t`` runs from its current state and is left as the reference's
    loop would leave it (its state, ``lip_lost``, the log)."""
    engines.check_build()
    import tutti_engines

    model = _tube(bore, ctl, reed, chimneys, wall, probe_x_m)
    n = ctl.mouth_pa.size
    nh = model["tube"]["nh"]
    area = _f(ctl.hole_area_m2)
    holes, bell, mp, s, q, probe, state = tutti_engines.bassoon_shell_run(
        json.dumps(model),
        arrays(t, log_every),
        _f(np.broadcast_to(np.asarray(ctl.mouth_pa, float), (n,))),
        _f(np.broadcast_to(np.asarray(ctl.tongue, float), (n,))),
        area,
    )
    load_state(t, state)
    if hasattr(t, "live_state"):
        t.live_state(state, n)
    holes = holes.reshape(n, nh)
    out = {"radiated": _radiate(bore, holes, bell, br), "mouthpiece": mp, "reed": s, "flow": q}
    if probe_x_m is not None:
        out["probe"] = probe
    if sources:
        out["hole_flows"] = holes
        out["bell_flow"] = bell
    return out
