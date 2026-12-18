"""The horn's embouchure inside a take: the lips' width and mass per sample
(docs/brass/HORN_PLAN.md "The low register's embouchure").

``lips.simulate`` plays a take with one ``Lip``. The horn's low register is played with a
wider, lighter embouchure than the rest (``horn_lab.embouchure_of``), so a line that crosses
between the two needs the lips' width (``Lip.width_m``) and mass law (``Lip.mu_hz``) as
tracks. ``simulate`` is ``lips.simulate`` with the two given per sample: the Rust engines'
``brass_run`` with its ``embouchure`` (the default), or ``_run_python``, the reference.

``lips.py`` is the trumpet's and is not edited (its fits key on its bytes), so the reference
is ``lips._run_python`` copied with the two values read per step. It must stay level with it:
``tests/brass/test_horn_embouchure.py`` holds the copy against ``lips._run_python`` with
constant tracks (bit for bit) and the Rust loop against the copy with moving ones.

The width only scales what the lips pass: the Bernoulli flow (width x opening) and the flow
the lips' own motion sweeps (width x depth x the lips' velocity). A width that changes sweeps
no flow of its own here (a slur's change of 7.5 mm over 30 ms or more is 100 times slower than
the opening's motion).
"""

from __future__ import annotations

import math

import numpy as np
from scipy import signal

from tutti.brass import brass, lips, steepen
from tutti.brass.brass import FS_SIM, LOSS_CORNERS_HZ, RHO, C
from tutti.woodwind.air import AIR_VISCOSITY


def simulate(
    horn: brass.Horn,
    ctl: brass.Controls,
    lip: lips.Lip,
    width_m: np.ndarray,
    mu_hz: np.ndarray,
    net: brass.Network | None = None,
    engine: str | None = None,
    nl: float = 0.0,
    radiation=None,
) -> dict[str, np.ndarray]:
    """``lips.simulate`` with the lips' width (m) and mass law (kg/m^2 x Hz, ``Lip.mu_hz``)
    per sample in place of ``lip``'s own two values. The same outputs."""
    engine = engine or lips.ENGINE
    if engine not in ("rust", "python"):
        raise ValueError(f"engine {engine!r}: 'rust' or 'python'")
    n = ctl.mouth_pa.size
    width = np.ascontiguousarray(np.broadcast_to(np.asarray(width_m, dtype=float), (n,)))
    mass = np.ascontiguousarray(np.broadcast_to(np.asarray(mu_hz, dtype=float), (n,)))
    if not (np.all(np.isfinite(width)) and np.all(width > 0.0) and np.all(np.isfinite(mass))):
        raise ValueError("the embouchure's tracks: a width over 0 and a finite mass law")
    prep = None
    if radiation is not None:
        from tutti.brass import radiation as rad_mod

        prep = rad_mod.prepare(horn, radiation)
        horn, net = prep.horn, prep.net
    net = net or brass.build(horn)
    s = lips.setup(horn, ctl, net)
    s["nl"] = float(nl)
    if prep is not None:
        s["load"] = prep.discrete
    if engine == "rust":
        out = _run_rust(net, ctl, lip, s, width, mass)
    else:
        out = _run_python(net, ctl, lip, s, width, mass)
    out_bell = out["bell"]
    if prep is not None:
        out["radiated"] = prep.radiate(out_bell)
        return out
    radiated = RHO / (4 * math.pi) * np.gradient(out_bell, s["dt"])
    if brass.BELL_AXIS_GAIN:
        wc = C / s["r_end"]
        b, a = signal.bilinear([2 / wc, 1], [1 / wc, 1], FS_SIM)
        radiated = signal.lfilter(b, a, radiated)
    out["radiated"] = radiated
    return out


def _run_rust(net: brass.Network, ctl: brass.Controls, lip: lips.Lip, s: dict,
              width: np.ndarray, mass: np.ndarray) -> dict:  # fmt: skip
    from tutti.core import engines

    engines.check_build()
    import tutti_engines

    per = np.concatenate([ctl.mouth_pa, ctl.tongue, ctl.lip_hz]).astype(float)
    pm = np.ascontiguousarray(s["port_mass"], dtype=float).ravel()
    pk = np.ascontiguousarray(s["port_k"], dtype=float).ravel()
    sh = np.ascontiguousarray(s["shut"], dtype=np.uint8).ravel()
    emb = np.concatenate([width, mass]).astype(float)
    bell, mp, hh, x, u, sx = tutti_engines.brass_run(
        lips.model_json(net, lip, s), per, pm, pk, sh, emb
    )
    return {"bell": bell, "mouthpiece": mp, "lips": hh, "h": x, "flow": u, "swing": sx}


def _run_python(net: brass.Network, ctl: brass.Controls, lip: lips.Lip, s: dict,
                width: np.ndarray, mass: np.ndarray) -> dict:  # fmt: skip
    """``lips._run_python`` with the lips' width and mass law read per step (the lines marked
    "the embouchure"); everything else as there, in its order."""
    dt = s["dt"]
    nn = net.n_nodes
    nc = net.left.size
    left, right = net.left, net.right
    kp, c0, c1, c2, km, pc = s["kp"], s["c0"], s["c1"], s["c2"], s["km"], s["pc"]
    port_mass, port_k, shut = s["port_mass"], s["port_k"], s["shut"]
    r_bell, beta, kpn, den_n = s["r_bell"], s["beta"], s["kpn"], s["den_n"]
    e = net.end_node
    mu = lip.mu
    g0 = math.sqrt(2 / RHO)
    kp0 = float(kp[0])
    exp2 = lip.area_exp == 2.0
    ex1 = lip.area_exp - 1.0
    hs = lip.smooth_m
    two = lip.swing_len_m > 0.0
    qx = lip.q_swing if lip.q_swing > 0.0 else lip.q
    g_open = lip.swing_open if two else 0.0
    x = x_prev = lip.x_rest_m
    unsteady = lip.chan_inert_m > 0.0 or lip.chan_viscous > 0.0
    inert = RHO * lip.chan_inert_m / dt
    visc = lip.chan_viscous * 12 * AIR_VISCOSITY * lip.thick_m
    v_jet = 0.0
    timed = lip.contact_timed != 0.0
    ap_last = None
    nl = s.get("nl", 0.0)
    steep = steepen.Steepener(s["nl_layout"], nl, dt) if nl != 0.0 else None
    load = s.get("load")
    if load is not None:  # the bell's fitted admittance (radiation.Load.discrete)
        ld_m, ld_n, ld_cm, ld_g = load["m"], load["n"], load["cm"], load["g"]
        xl = np.zeros(ld_n.size)

    n_t = ctl.mouth_pa.size
    p = np.zeros(nn)
    q = np.zeros(nc)
    m = np.zeros((len(LOSS_CORNERS_HZ), nc))
    u_bell = 0.0
    h = h_prev = None
    out_bell = np.zeros(n_t)
    out_mp = np.zeros(n_t)
    out_h = np.zeros(n_t)
    out_x = np.zeros(n_t)
    out_u = np.zeros(n_t)
    out_s = np.zeros(n_t)
    pm_arr, tg_arr, fl_arr = ctl.mouth_pa, ctl.tongue, ctl.lip_hz
    wd_arr, mh_arr = width.tolist(), mass.tolist()
    bincount = np.bincount
    for i in range(n_t):
        fl = fl_arr[i]
        w = 2 * math.pi * fl
        # the embouchure: the lips' width and mass law at this step
        wd = wd_arr[i]
        mu_hz = mh_arr[i]
        gflow = wd * g0
        sw = wd * lip.swept_m / dt
        swx = wd * lip.swing_sweep_m / dt
        hrest = min(lip.k_m_hz / max(fl, 1.0), lip.h_max_m)
        if lip.h_offset_m != 0.0:
            hrest = hrest + lip.h_offset_m
        if h is None:
            h = h_prev = hrest
        dp = p[right] - p[left]
        dq = q - m
        m += km * dq
        q_new = c0 * q - c1 * dp - (c2 * dq).sum(axis=0)
        qp = q[pc]
        pm_i = port_mass[i]
        qn = (pm_i * qp - dt * dp[pc]) / (pm_i + dt * port_k[i] * np.abs(qp))
        qn[shut[i]] = 0.0
        q_new[pc] = qn
        if steep is not None:  # the waves' steepening (p at step i, q_new at i + 1/2)
            steep.apply(p, q_new)
        q = q_new
        p0 = p[0]
        pm = pm_arr[i] * (1.0 - tg_arr[i])
        if mu_hz > 0.0:  # the embouchure
            mu = mu_hz / max(fl, 1.0)
        # The aperture at step i: the opening, and what the swing opens (swing_open).
        ap = h if g_open == 0.0 else h + g_open * (x - lip.x_rest_m)
        if timed:
            # the share of the step the lips touch, and the overlap's mean over the step
            dv = abs(ap - ap_last) if ap_last is not None else 0.0
            if dv > 0.0:
                c_on = min(max(0.5 - ap / dv, 0.0), 1.0)
            else:
                c_on = 1.0 if ap < 0.0 else 0.0
            ap_on = ap if c_on >= 1.0 else -0.5 * dv * c_on * c_on
            ap_last = ap
        if two:
            # The swing (along the flow): the mouth-minus-cup pressure on the lip's face.
            wx = w * lip.swing_ratio
            gx = 0.5 * (wx / qx) * dt
            fx = (pm - p0) / mu - wx * wx * (x - lip.x_rest_m)
            if timed:
                if g_open != 0.0 and lip.contact_k > 0.0 and c_on > 0.0:
                    fx -= g_open * lip.contact_k * w * w * ap_on
                    gx += (
                        c_on * 0.5 * g_open * g_open
                        * (w * math.sqrt(lip.contact_k) / lip.contact_q) * dt
                    )  # fmt: skip
            elif g_open != 0.0 and lip.contact_k > 0.0 and ap < 0.0:
                # the contact through the same geometry (its damping on each coordinate's own
                # velocity: the cross terms are left out)
                fx -= g_open * lip.contact_k * w * w * ap
                gx += 0.5 * g_open * g_open * (w * math.sqrt(lip.contact_k) / lip.contact_q) * dt
            x_new = (2 * x - (1 - gx) * x_prev + dt * dt * fx) / (1 + gx)
            # The opening (two lips): that pressure's lever as the tip swings past the joint,
            # and the channel's pressure on the lips' facing sides.
            if timed:
                pch = p0 * (1.0 - c_on * (1.0 - lip.chan_closed))
            else:
                pch = p0 if ap > 0.0 else lip.chan_closed * p0
            force = 2 * ((pm - p0) * x * lip.lever + lip.thick_m * pch) / (lip.swing_len_m * mu)
            force -= w * w * (h - hrest)
            x_prev, x = x, x_new
        else:
            force = (pm - p0) / mu - w * w * (h - hrest)
        hg = 0.5 * (w / lip.q) * dt
        if timed:
            if lip.q_closed > 0.0:
                hg += c_on * (0.5 * (w / lip.q_closed) * dt - hg)
        elif lip.q_closed > 0.0 and ap < 0.0:
            hg = 0.5 * (w / lip.q_closed) * dt
        if lip.stiff_m > 0.0:
            xs = (h - hrest) / lip.stiff_m
            force -= w * w * (h - hrest) * xs * xs
        if timed:
            if lip.contact_k > 0.0 and c_on > 0.0:
                force -= lip.contact_k * w * w * ap_on
                hg += c_on * 0.5 * (w * math.sqrt(lip.contact_k) / lip.contact_q) * dt
        elif lip.contact_k > 0.0 and ap < 0.0:
            force -= lip.contact_k * w * w * ap
            hg += 0.5 * (w * math.sqrt(lip.contact_k) / lip.contact_q) * dt
        h_new = (2 * h - (1 - hg) * h_prev + dt * dt * force) / (1 + hg)
        h_prev, h = h, h_new
        # ... and at step i + 1, for the flow
        ap = h if g_open == 0.0 else h + g_open * (x - lip.x_rest_m)
        pn0 = p[e]
        div = bincount(right, q, nn) - bincount(left, q, nn)
        p += kp * div
        if load is None:
            pn1 = (p[e] - kpn * (u_bell + beta * pn0 / 2)) / den_n
            u_bell_new = u_bell + beta * (pn0 + pn1)
            out_bell[i] = 0.5 * (u_bell + u_bell_new) + pn1 / r_bell
            u_bell = u_bell_new
        else:  # U^{n+1/2} = u0 + g p^{n+1}, solved with the node; then the load's states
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
            # a v|v| + b v = c for the jet's velocity (a = rho / 2), implicit
            if hh > 1e-9:
                sa = wd * hh  # the embouchure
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
    return {
        "bell": out_bell,
        "mouthpiece": out_mp,
        "lips": out_h,
        "h": out_x,
        "flow": out_u,
        "swing": out_s,
    }


__all__ = ["simulate"]
