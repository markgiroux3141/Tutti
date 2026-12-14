"""``engine.simulate``'s loop in Rust (``tutti_engines.bowed_run``, crates/tutti-strings/src/
engine.rs): the same setup as the reference (the grids' operators on the state's layout, the body's
exact step and its own vertical answer, the contacts, the thermal kernel and law, struck sticks, the
fingerboard), the same outputs. Agrees with the Python
reference to rounding (``tests/strings/test_bowed_rust.py``): numpy's short dot products go
through BLAS, whose summation order the port can't follow.

The engine is chosen per instrument (``<instrument>.ENGINE``): all four are "rust" since
docs/strings/STRINGS_RUST_PLAN.md's SR5 (the user's call, 2026-12-10), which plays
``tutti.strings.spec.play`` (the model built in Rust from the instrument's spec, with this module's
numpy body step: bit for bit with this path); "rust-direct" is this path, "python" the reference.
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


_BODY_VERTICAL: dict[bytes, dict] = {}


def _vertical(body: en.Body, k: float, lam, beta, cw) -> dict:
    """The body's own vertical answer in the step's eigenbasis, as ``engine.simulate`` builds it
    (``Body.bv`` / ``cv``; its eig again, as the reference's), kept for the bodies last used."""
    h = hashlib.sha1(np.float64(k).tobytes())
    for a in (body.a, body.bv, body.cv):
        a = np.ascontiguousarray(a)
        h.update(str((a.dtype, a.shape)).encode())
        h.update(a.tobytes())
    key = h.digest()
    if key not in _BODY_VERTICAL:
        if len(_BODY_VERTICAL) >= 4:
            _BODY_VERTICAL.pop(next(iter(_BODY_VERTICAL)))
        ev_, vec_ = np.linalg.eig(body.a)
        beta_v = (lam - 1) / ev_ * np.linalg.solve(vec_, body.bv)
        cwv = body.cv @ vec_
        _BODY_VERTICAL[key] = {
            "beta_re": beta_v.real.tolist(),
            "beta_im": beta_v.imag.tolist(),
            "cw_re": cwv.real.tolist(),
            "cw_im": cwv.imag.tolist(),
            "y_hh": float(np.real(cw @ beta)),
            "y_hv": float(np.real(cw @ beta_v)),
            "y_vh": float(np.real(cwv @ beta)),
            "y_vv": float(np.real(cwv @ beta_v)),
        }
    return _BODY_VERTICAL[key]


def body_model(body: en.Body, k: float, vertical: bool) -> dict:
    """The body's exact step as the model's ``body`` (numpy's eig, kept per body); ``vertical``:
    with its own answer to a vertical force where it has one."""
    lam, beta, cw, cp = _discretize(body, k)
    out = {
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
    }
    if vertical and body.bv is not None:  # the body's own vertical drive (c unused)
        out["vertical"] = _vertical(body, k, lam, beta, cw)
    return out


def striker(strike: en.Strike | en.StruckBow) -> dict:
    """A struck stick as the model's ``strike::Striker``."""
    if isinstance(strike, en.StruckBow):
        fr = strike.friction
        return {
            "kind": "bow",
            "phi": np.ascontiguousarray(strike.phi, dtype=float).ravel().tolist(),
            "gam": np.asarray(strike.gam, dtype=float).tolist(),
            "c": np.asarray(strike.c, dtype=float).tolist(),
            "x_unit": np.asarray(strike.x_unit, dtype=float).tolist(),
            "hertz_k": [float(v) for v in strike.hertz_k],
            "restitution": float(strike.restitution),
            "angle": float(strike.angle_rad),
            "gap_s": float(strike.gap_s),
            "width": float(strike.width_m),
            "friction": None if fr is None else {"mu_s": fr.mu_s, "mu_d": fr.mu_d, "v0": fr.v0_m_s},
            "lateral_ratio": float(strike.lateral_ratio),
            "skew": float(strike.skew_rad),
            "ridge_pitch": [float(v) for v in strike.ridge_pitch_m],
            "ridge_wire_r": [float(v) for v in strike.ridge_wire_r_m],
            "stick_r": float(strike.stick_r_m),
            "ridge_depth": float(strike.ridge_depth),
            "hold_n": float(strike.hold_n),
            "hold_s": float(strike.hold_s),
        }
    return {
        "kind": "stick",
        "mass": float(strike.mass_kg),
        "k": float(strike.k_n_m),
        "r": float(strike.r_n_s_m),
        "width": float(strike.width_m),
    }


def _strike(strike, ctl: en.Controls, vert: bool) -> dict | None:
    """The struck sticks and their events (``Controls.strikes``) for the model."""
    if not ctl.strikes:
        return None
    if strike is None:
        raise ValueError("struck sticks need a Strike")
    if isinstance(strike, en.StruckBow):
        if abs(math.sin(strike.angle_rad)) > 1e-12 and not vert:
            raise ValueError("a struck bow off the bowing plane needs the vertical polarization")
    # a strike before the take's start never fires (the reference's samples start at 0)
    events = [(int(i), int(s), float(x), float(v)) for i, s, x, v in ctl.strikes if int(i) >= 0]
    return {"fs": float(en.FS_SIM), "striker": striker(strike), "events": events}


def _board(board: en.Board | None, grids: list[fd.Grid], vert: bool) -> dict | None:
    if board is None:
        return None
    if not vert:
        raise ValueError("the fingerboard needs the vertical polarization")
    return {
        "end": float(board.end_m),
        "end_height": [float(v) for v in board.end_height_m],
        "nut_height": [float(v) for v in board.nut_height_m],
        "k": float(board.k_n_m2),
        "r": float(board.r_n_s_m2),
        "length": [float(g.length_m) for g in grids],
    }


def _pad(pad: en.Pad | None, grids: list[fd.Grid], ctl: en.Controls, vert: bool, tor: bool):
    if pad is None:
        return None
    if not vert:
        raise ValueError("the pad needs the vertical polarization")
    if tor:
        raise ValueError("the pad with torsion isn't built")
    if ctl.finger_force_n is None:
        raise ValueError("the pad needs Controls.finger_force_n")
    return pad_model(pad, grids)


def pad_model(pad: en.Pad, grids: list[fd.Grid] | None = None) -> dict:
    """``pad::Pad`` (``grids``: the strings' lengths where the pad has none of its own)."""
    return {
        "mass": float(pad.mass_kg),
        "hand_r": float(pad.hand_r_n_s_m),
        "pulp_b": float(pad.pulp_b_n_m),
        "pulp_m": float(pad.pulp_m_per_m),
        "pulp_tau": float(pad.pulp_tau_s),
        "shear_ratio": float(pad.shear_ratio),
        "mu": float(pad.mu),
        "seat": float(pad.seat_n),
        "end": float(pad.board.end_m),
        "end_height": [float(v) for v in pad.board.end_height_m],
        "nut_height": [float(v) for v in pad.board.nut_height_m],
        "length": [float(g.length_m) for g in grids]
        if pad.length_m is None
        else [float(v) for v in pad.length_m],
        "board_k": float(pad.board_k_n_m),
        "board_r": float(pad.board_r_n_s_m),
        "return_s": float(pad.return_s),
    }


def _flat(x, n: int, cols: int, dtype=float) -> np.ndarray:
    if x is None:
        return np.zeros(0, dtype=dtype)
    a = np.asarray(x, dtype=dtype).reshape(n, cols)
    return np.ascontiguousarray(a).ravel()


def controls(ctl: en.Controls, nh: int) -> tuple[np.ndarray, ...]:
    """The controls as ``bowed_run`` / ``strings_run`` take them (row-major, empty when off)."""
    n = ctl.bow_v_m_s.size
    nf = ctl.finger_x_m.shape[1]
    nr = 0 if ctl.rosin is None else ctl.rosin.shape[1]
    plucking = ctl.pluck_string is not None
    npk = ctl.pluck_string.shape[1] if plucking else 0
    return (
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
        _flat(ctl.pluck_angle if plucking else None, n, npk),
    )


def pad_controls(ctl: en.Controls) -> dict[str, np.ndarray]:
    """The pads' controls where ``ctl`` has them (``bowed_run`` / ``strings_run``'s ``finger_force``
    and ``finger_v``)."""
    if ctl.finger_force_n is None:
        return {}
    n, nf = ctl.finger_x_m.shape
    more = {"finger_force": _flat(ctl.finger_force_n, n, nf)}
    if ctl.finger_v_m_s is not None:
        more["finger_v"] = _flat(ctl.finger_v_m_s, n, nf)
    return more


def outputs(out: tuple, n: int, nh: int, nprobe: int, npk: int) -> dict[str, np.ndarray]:
    """``engine.simulate``'s outputs from ``bowed_run`` / ``strings_run``'s: an optional one is
    present when the run made it (a run of n > 0 samples), the plucks' when there were plucks."""
    rad, bridge, slip, bow_n, probe, temp, hair, stick_o, pk, rel, normal, last = out
    st_n, sb_m, brd_n, tension, finger = last[:5]
    channels = last[5] if len(last) > 5 else np.zeros(0)
    res = {
        "radiated": rad,
        "bridge_n": bridge,
        "slip": slip.reshape(n, nh),
        "bow_n": bow_n.reshape(n, nh),
        "probe": probe.reshape(n, nprobe),
    }
    if temp.size:
        res["temperature_k"] = temp.reshape(n, nh)
    if hair.size:
        res["hair_v_m_s"] = hair.reshape(n, nh)
    if stick_o.size:
        res["stick"] = stick_o
    if npk:
        res["pluck_n"] = pk.reshape(n, npk)
        res["pluck_release"] = rel.reshape(-1, 2).astype(int)
    if normal.size:
        res["normal_n"] = normal.reshape(n, nh)
    if st_n.size:
        res["strike_n"] = st_n
    if sb_m.size:
        res["strike_bow_m"] = sb_m
    if brd_n.size:
        res["board_n"] = brd_n
    if tension.size:
        res["tension_n"] = tension.reshape(n, nh)
    if finger.size:
        res["finger_n"] = finger.reshape(n, -1, 3)
    if channels.size:  # W X Y Z (a take with ``directions``): toward u, W + u . (X, Y, Z)
        res["channels"] = channels.reshape(-1, n)
    return res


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
    strike: en.Strike | en.StruckBow | None = None,
    board: en.Board | None = None,
    pad: en.Pad | None = None,
    stretch: tuple | None = None,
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
    p_ang = ctl.pluck_angle if plucking else None
    if p_ang is not None and not vert and np.any(np.asarray(p_ang) != 0.0):
        raise ValueError("a pluck off the bowing plane needs the vertical polarization")
    strike_m = _strike(strike, ctl, vert)
    body_m = body_model(body, k, vert)
    nf = ctl.finger_x_m.shape[1]
    nr = 0 if ctl.rosin is None else ctl.rosin.shape[1]
    model = {
        "k": k,
        "nh": nh,
        "vertical": None if vertical is None else float(vertical),
        "strings": _block(gs),
        "torsion": None if torsion is None else _block(list(torsion)),
        "t_h": [float(g.tension_n / g.h) for g in gs],
        "body": body_m,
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
        "strike": strike_m,
        "board": _board(board, list(grids), vert),
        "pad": _pad(pad, list(grids), ctl, vert, torsion is not None),
        "stretch": None
        if stretch is None
        else {
            "ea": [float(e) for e, _ in stretch],
            "cap": [float(c) for _, c in stretch],
            "length": [float(g.length_m) for g in grids],
        },
        "probes": [int(p) for p in probes],
        "scales": [(int(i), int(s), float(f)) for i, s, f in (ctl.state_scale or ())],
        "nf": nf,
        "nr": nr,
        "npk": npk,
    }
    more = pad_controls(ctl) if pad is not None else {}
    out = tutti_engines.bowed_run(json.dumps(model), *controls(ctl, nh), **more)
    return outputs(out, n, nh, len(probes), npk)
