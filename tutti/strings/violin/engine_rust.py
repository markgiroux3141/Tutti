"""``engine.simulate``'s loop in Rust (``tutti_engines.bowed_run``, crates/tutti-strings/src/
engine.rs): the same setup as the reference (the grids' operators on the state's layout, the body's
exact step, the contacts, the thermal kernel and law), the same outputs. Agrees with the Python
reference to rounding (``tests/strings/test_bowed_rust.py``): numpy's short dot products go
through BLAS, whose summation order the port can't follow.

The engine is chosen per instrument (the user's call, one at a time): the cello's
``cello.ENGINE`` is "rust"; the violin keeps the reference.
"""

from __future__ import annotations

import hashlib
import json
import math

import numpy as np
from scipy import sparse

from tutti.core import engines
from tutti.strings.violin import engine as en
from tutti.strings.violin import fd
from tutti.strings.violin import thermal as th


def _csr(m: sparse.csr_matrix) -> dict:
    return {"indptr": m.indptr.tolist(), "indices": m.indices.tolist(), "data": m.data.tolist()}


def _block(gs: list[fd.Grid]) -> dict:
    """The grids' operators on the stacked state's layout, as ``simulate`` builds them (each
    block [w, u_1..u_{N-1}], the bridge rows empty)."""
    off = np.concatenate([[0], np.cumsum([g.n for g in gs])])
    idx = np.concatenate([np.arange(off[s] + 1, off[s + 1]) for s in range(len(gs))])
    sel = sparse.csr_matrix(
        (np.ones(idx.size), (idx, np.arange(idx.size))), shape=(off[-1], idx.size)
    )
    a1 = (sel @ sparse.block_diag([g.a1 for g in gs])).tocsr()
    a0 = (sel @ sparse.block_diag([g.a0 for g in gs])).tocsr()
    a1.sort_indices()
    a0.sort_indices()
    return {
        "off": [int(v) for v in off],
        "a1": _csr(a1),
        "a0": _csr(a0),
        "geo": [{"n": int(g.n), "h": float(g.h)} for g in gs],
        "b": [float(g.b) for g in gs],
    }


_BODY_STEPS: dict[bytes, tuple] = {}


def _discretize(body: en.Body, k: float) -> tuple:
    """``engine._discretize``, kept for the bodies last used (its eig is ~0.5 s for the cello's
    766 modes, a note's loop ~1 s): keyed on the body's bytes and the step."""
    h = hashlib.sha1(np.float64(k).tobytes())
    for a in (body.a, body.b, body.cw, body.cp):
        a = np.ascontiguousarray(a)
        h.update(str((a.dtype, a.shape)).encode())
        h.update(a.tobytes())
    key = h.digest()
    if key not in _BODY_STEPS:
        if len(_BODY_STEPS) >= 4:
            _BODY_STEPS.pop(next(iter(_BODY_STEPS)))
        _BODY_STEPS[key] = en._discretize(body, k)
    return _BODY_STEPS[key]


def _flat(x, n: int, cols: int, dtype=float) -> np.ndarray:
    if x is None:
        return np.zeros(0, dtype=dtype)
    a = np.asarray(x, dtype=dtype).reshape(n, cols)
    return np.ascontiguousarray(a).ravel()


def simulate(
    grids: list[fd.Grid],
    body: en.Body,
    friction: en.Friction,
    finger,
    bow_width_m: float,
    ctl: en.Controls,
    probes: tuple[int, ...] = (),
    torsion: list[fd.Grid] | None = None,
    bow_model: en.BowModel | None = None,
    pluck: en.Pluck | None = None,
    vertical: float | None = None,
    stick: en.Stick | None = None,
    bounce: en.Bounce | None = None,
    hand: en.Hand | None = None,
) -> dict[str, np.ndarray]:
    """``engine.simulate`` in Rust: the same arguments, the same outputs."""
    engines.check_build()
    import tutti_engines

    k = 1.0 / en.FS_SIM
    n = ctl.bow_v_m_s.size
    nh = len(grids)
    vert = vertical is not None
    gs = list(grids) + list(grids) if vert else list(grids)
    if torsion is not None and vert:
        raise ValueError("torsion with the second polarization: not in the reference either")
    lam, beta, cw, cp = _discretize(body, k)
    fingers = list(finger) if isinstance(finger, (list, tuple)) else [finger] * nh
    bm = bow_model
    bow = None
    if bm is not None:
        thermal = None
        if bm.thermal is not None:
            th_e, th_w = bm.thermal.step(k)
            thermal = {
                "e": th_e.tolist(),
                "w": th_w.tolist(),
                "k_per": float(bm.thermal.k_per_m_s or th.kelvin_per_m_s()),
                "law": th.law_params(bm.thermal_law, friction.mu_s, friction.mu_d, friction.v0_m_s),
            }
        hw = bm.hair_waves
        bow = {
            "width": float(bm.width_m),
            "max_points": int(bm.max_points),
            "hair_k": None if math.isinf(bm.hair_k_n_m) else float(bm.hair_k_n_m),
            "thermal": thermal,
            "rosin_slip_v": float(bm.rosin_slip_v_m_s),
            "rosin_slip_exp": float(bm.rosin_slip_exp),
            "rosin_slip_cap": float(bm.rosin_slip_cap),
            "hair_waves": None
            if hw is None
            else {
                "z": float(hw.z_kg_s),
                "delays": [int(d) for d in hw.delays],
                "loss_a": float(hw.loss_a),
            },
            # None: inf (the heat gone off the string)
            "flight_cool": None if math.isinf(bm.flight_cool) else float(bm.flight_cool),
        }
    st = None
    if stick is not None and stick.gain_per_n != 0.0:
        from scipy import signal

        ba = [signal.iirpeak(f, stick.q, fs=en.FS_SIM) for f in stick.modes_hz]
        st = {
            "b": [list(map(float, b)) for b, _a in ba],
            "a": [list(map(float, a)) for _b, a in ba],
            "gain": float(stick.gain_per_n),
        }
    bn = None
    if bounce is not None:
        if not vert:
            raise ValueError("the bow's bounce needs the vertical polarization")
        d = 0.0 if math.isinf(bounce.q) else math.sqrt(bounce.k_n_m * bounce.mass_kg) / bounce.q
        bn = {
            "mass": float(bounce.mass_kg),
            "k": float(bounce.k_n_m),
            "r": float(bounce.r_n_s_m),
            "a": k * d / (2 * bounce.mass_kg),
            "width": float(bow_width_m if bm is None else bm.width_m),
            "tension": [float(g.tension_n) for g in grids],
            "length": [float(g.length_m) for g in grids],
        }
    plucking = ctl.pluck_string is not None
    if plucking and pluck is None:
        raise ValueError("plucking controls need a Pluck")
    npk = ctl.pluck_string.shape[1] if plucking else 0
    nf = ctl.finger_x_m.shape[1]
    nr = 0 if ctl.rosin is None else ctl.rosin.shape[1]
    model = {
        "k": k,
        "nh": nh,
        "vertical": None if vertical is None else float(vertical),
        "strings": _block(gs),
        "torsion": None if torsion is None else _block(list(torsion)),
        "t_h": [float(g.tension_n / g.h) for g in gs],
        "body": {
            "lam_re": lam.real.tolist(),
            "lam_im": lam.imag.tolist(),
            "beta_re": beta.real.tolist(),
            "beta_im": beta.imag.tolist(),
            "cw_re": cw.real.tolist(),
            "cw_im": cw.imag.tolist(),
            "cp_re": cp.real.tolist(),
            "cp_im": cp.imag.tolist(),
            "dp": float(body.dp),
            "y0": float(np.real(cw @ beta)),
        },
        "friction": {"mu_s": friction.mu_s, "mu_d": friction.mu_d, "v0": friction.v0_m_s},
        "fingers": [
            {
                "k": f.k_n_m,
                "r": f.r_n_s_m,
                "width": f.width_m,
                "clamp_from": f.clamp_from,
                "pulp_r": f.pulp_r_n_s_m,
                "pulp_offset": f.pulp_offset_m,
                "pulp_width": f.pulp_width_m,
            }
            for f in fingers
        ],
        "bow_width": float(bow_width_m),
        "bow": bow,
        "pluck": None
        if not plucking
        else {
            "k": pluck.k_n_m,
            "r": pluck.r_n_s_m,
            "width": pluck.width_m,
            "slip_n": max(int(round(pluck.slip_s * en.FS_SIM)), 1),
            "snap_n": max(int(round(pluck.snap * max(int(round(pluck.slip_s * en.FS_SIM)), 1))), 1),
            "cos_a": math.cos(pluck.angle_rad),
            "sin_a": math.sin(pluck.angle_rad),
        },
        "stick": st,
        "bounce": bn,
        "hand": None
        if hand is None
        else {"mass": float(hand.mass_kg), "k": float(hand.k_n_m), "r": float(hand.r_n_s_m)},
        "probes": [int(p) for p in probes],
        "scales": [(int(i), int(s), float(f)) for i, s, f in (ctl.state_scale or ())],
        "nf": nf,
        "nr": nr,
        "npk": npk,
    }
    out = tutti_engines.bowed_run(
        json.dumps(model),
        _flat(ctl.bow_v_m_s, n, 1),
        _flat(ctl.bow_force_n, n, nh),
        _flat(ctl.bow_x_m, n, 1),
        _flat(ctl.finger_string, n, nf, np.int64),
        _flat(ctl.finger_x_m, n, nf),
        _flat(ctl.finger_press, n, nf),
        _flat(ctl.noise, n, 1),
        _flat(ctl.rosin, n, nr),
        _flat(ctl.bow_contact, n, 1),
        _flat(ctl.pluck_string, n, npk, np.int64),
        _flat(ctl.pluck_x_m, n, npk),
        _flat(ctl.pluck_y_m, n, npk),
        _flat(ctl.pluck_press, n, npk),
        _flat(ctl.pluck_release_n, n, npk),
    )
    rad, bridge, slip, bow_n, probe, temp, hair, stick_o, pk, rel, normal = out
    res = {
        "radiated": rad,
        "bridge_n": bridge,
        "slip": slip.reshape(n, nh),
        "bow_n": bow_n.reshape(n, nh),
        "probe": probe.reshape(n, len(probes)),
    }
    if bm is not None and bm.thermal is not None:
        res["temperature_k"] = temp.reshape(n, nh)
    if bm is not None and bm.hair_waves is not None:
        res["hair_v_m_s"] = hair.reshape(n, nh)
    if st is not None:
        res["stick"] = stick_o
    if plucking:
        res["pluck_n"] = pk.reshape(n, npk)
        res["pluck_release"] = rel.reshape(-1, 2).astype(int)
    if bn is not None:
        res["normal_n"] = normal.reshape(n, nh)
    return res
