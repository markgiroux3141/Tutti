"""A wind's sound toward every side, from the tube's own sources (docs/woodwind/WINDS_RUST_PLAN.md
WR1-WR2).

The engine gives each tone hole's outward flow and the bell's (``reeds.rs``'s outputs). Today they
are summed for one listener 1 m abeam of the bore's middle (``reed_rust._radiate``): each source a
monopole on the axis, delayed by its distance to the listener and weighted by 1 / r. A room needs
the sound toward every side, in the strings' four channels W, X, Y, Z (toward the unit vector u in
the instrument's frame the sound is W + u . (X, Y, Z); docs/strings/VIOLIN_DIRECTIVITY_PLAN.md).
The instrument's frame here: x along the bore, from the mouthpiece toward the bell.

- **W is today's sound abeam**, to the bit (``abeam``): toward every u square to the axis the
  pattern is W.
- **X is the sources' dipole along the axis** (``axial``): a source at x_k from the middle sounds
  toward u at t + tau_k mu (tau_k = x_k / c, mu = u . axis), and the least-squares fit of
  W' + u . D to that over the sphere has D = axis (3 / 2) int_{-1}^{1} mu q_k'(t + tau_k mu) dmu.
  With s = tau_k mu and an integration by parts that is
  (3 / (2 tau_k^2)) [tau_k (q_k(t + tau_k) + q_k(t - tau_k)) - int_{-tau_k}^{tau_k} q_k(t + s) ds]:
  the flow itself at the window's ends and its integral over the window, with the flow linear
  between samples (exact for it), so no derivative is taken and the window's sum is a prefix's
  difference. At low frequencies it is tau_k q_k'' (the source's lead or lag toward the axis);
  where the holes' spread is wavelengths long it falls away (3 j1(k x_k) / (k x_k)), and the
  pattern toward the axis is W's.
- **Y and Z are nought**: the sources are on one line.
- **The order-2 part** (``order2``, docs/rooms/SECOND_ORDER_PLAN.md SO2): the same projection one
  order up, c = (5 / 2) int_{-1}^{1} P2(mu) q_k'(t + tau_k mu) dmu per source, going as
  tau_k^2 q_k''' / 3 at low frequencies; into the channels R = -c / 2, U = (sqrt(3) / 2) c, and
  V, T, S nought (a pattern symmetric about the axis). Computed as fixed taps on the flow's
  samples, exact for the flow linear between them (``order2``'s doc says why not by running
  integrals, and why a window under two samples wide makes nothing).

The dipole and the order-2 part are aligned with W's mean delay (1 m / c) and carry no 1 / r
(W's weight for a listener at 1 m is a near field's; they are the far field's).

New physics (not a port): its check is TU Berlin's measured clarinet and oboe (WR2 / SO2,
``scripts/woodwind/clarinet_directivity.py``). The Rust port (``crates/tutti-woodwind/src/
radiate.rs``) follows ``abeam``, ``axial`` and ``order2`` operation for operation
(``tests/woodwind/test_winds_rust.py``).
"""

from __future__ import annotations

import math

import numpy as np


def sources(bore, A) -> dict:
    """The radiating points as ``reed_rust._radiate`` places them (``A``: the module whose
    constants the engine read, ``air`` or ``double_reed``): the holes then the bell, each its
    place from the bore's middle (m), its delay to the listener abeam (s, ``r / c``), its weight
    there (``LISTENER_M / r``) and its lead along the axis (s, ``x / c``); the common scale
    rho / (4 pi), the sample time and the dipole's alignment (``LISTENER_M / c``)."""
    if A.LISTENER_M <= 0:
        raise ValueError("the sources need a listener abeam (LISTENER_M > 0)")
    mid = bore.length_m / 2
    xs = list(bore.hole_x_m) + [bore.length_m]
    out = {"x_m": [], "delay_s": [], "gain": [], "tau_s": []}
    for xk in xs:
        r = math.hypot(A.LISTENER_M, xk - mid)
        out["x_m"].append(xk - mid)
        out["delay_s"].append(r / A.C)
        out["gain"].append(A.LISTENER_M / r)
        out["tau_s"].append((xk - mid) / A.C)
    out["scale"] = A.RHO / (4 * math.pi)
    out["dt"] = 1.0 / A.FS_SIM
    out["align_s"] = A.LISTENER_M / A.C
    return out


def _flows(holes: np.ndarray, bell: np.ndarray) -> list[np.ndarray]:
    return [holes[:, k] for k in range(holes.shape[1])] + [np.asarray(bell, float)]


def abeam(src: dict, holes: np.ndarray, bell: np.ndarray) -> np.ndarray:
    """``reed_rust._radiate`` from ``sources``' numbers: the same samples."""
    n = bell.size
    dt = src["dt"]
    t_s = np.arange(n) * dt
    radiated = np.zeros(n)
    for fk, d, g in zip(_flows(holes, bell), src["delay_s"], src["gain"], strict=True):
        dk = np.gradient(fk, dt)
        radiated += np.interp(t_s - d, t_s, dk, left=0.0) * g
    return radiated * src["scale"]


def _at(q: np.ndarray, x: np.ndarray, dt: float) -> tuple[np.ndarray, np.ndarray]:
    """The flow at times ``x`` (linear between samples, nought before the first, held after
    the last) and its integral from time 0 (the trapezoids', exact for the linear flow)."""
    n = q.size
    pre = np.zeros(n)
    pre[1:] = np.cumsum(0.5 * dt * (q[:-1] + q[1:]))
    u = x / dt
    j = np.floor(u)
    a = u - j
    ji = j.astype(np.int64)
    inside = (ji >= 0) & (ji < n - 1)
    jc = np.clip(ji, 0, n - 2)
    q0, q1 = q[jc], q[jc + 1]
    val = np.where(inside, q0 + a * (q1 - q0), np.where(ji < 0, 0.0, q[-1]))
    part = pre[jc] + dt * (a * q0 + 0.5 * a * a * (q1 - q0))
    past = pre[-1] + (x - (n - 1) * dt) * q[-1]
    cum = np.where(inside, part, np.where(ji < 0, 0.0, past))
    return val, cum


def axial(src: dict, holes: np.ndarray, bell: np.ndarray) -> np.ndarray:
    """The dipole along the axis, Pa at 1 m (the module's doc)."""
    n = bell.size
    dt = src["dt"]
    t0 = np.arange(n) * dt - src["align_s"]
    out = np.zeros(n)
    for fk, tau in zip(_flows(holes, bell), src["tau_s"], strict=True):
        if tau == 0.0:
            continue
        hi_v, hi_c = _at(fk, t0 + tau, dt)
        lo_v, lo_c = _at(fk, t0 - tau, dt)
        out += (1.5 / (tau * tau)) * (tau * (hi_v + lo_v) - (hi_c - lo_c))
    return out * src["scale"]


def order2_taps(tau: float, dt: float, align: float) -> tuple[int, list[float]]:
    """One source's order-2 kernel as taps on its flow's samples: c_i = sum_k h_k q_{i + k0 + k}
    (``order2``'s doc). With the flow linear between samples its slope on the interval from
    sample i + m to i + m + 1 is (q_{i+m+1} - q_{i+m}) / dt, and that interval lies at
    s in [b_m, b_m + dt], b_m = m dt + align, about the window's middle t = i dt - align; so

        c_i = (5 / (2 T dt)) sum_m I_m (q_{i+m+1} - q_{i+m}),  I_m = G(hi_m) - G(lo_m),

    T = |tau|, G(s) = (s^3 / T^2 - s) / 2 the kernel's integral (g = P2(s / T)), [lo_m, hi_m]
    the interval's overlap with [-T, T]. Gathered per sample, h for q_{i+k} is
    (5 / (2 T dt)) (I_{k-1} - I_k). Nothing in it depends on i: the window sits at the same
    offset from the samples for every output, so the exact integral is a fixed filter."""
    T = abs(tau)
    TT = T * T

    def big_g(s: float) -> float:
        return (s * s * s / TT - s) / 2.0

    m0 = math.floor((-T - align) / dt) - 1
    m1 = math.ceil((T - align) / dt) + 1
    ints = []
    for m in range(m0, m1 + 1):
        b = m * dt + align
        lo = max(b, -T)
        hi = min(b + dt, T)
        ints.append(big_g(hi) - big_g(lo) if hi > lo else 0.0)
    w = 2.5 / (T * dt)
    # k from m0 to m1 + 1: I_{k-1} - I_k, with I outside [m0, m1] nought
    h = [
        w * ((ints[j - 1] if j > 0 else 0.0) - (ints[j] if j < len(ints) else 0.0))
        for j in range(len(ints) + 1)
    ]
    return m0, h


ORDER2_MIN_TAU_DT = 1.0  # a window under two samples wide makes no order-2 part (``order2``)


def order2(src: dict, holes: np.ndarray, bell: np.ndarray) -> np.ndarray:
    """The sources' order-2 part along the axis, c with the pattern c P2(u . axis), Pa at 1 m.

    A source at x_k sounds toward u at t + tau_k mu (mu = u . axis, tau_k = x_k / c), so its
    pattern's order-2 projection over the sphere (docs/rooms/SECOND_ORDER_PLAN.md "The
    convention": (2 l + 1) x the mean of the function times the pattern; about an axis
    Legendre's (2 l + 1) / 2 int_{-1}^{1} P_l(mu) p(mu) dmu) is

        c_k = (5 / 2) int_{-1}^{1} P2(mu) q_k'(t + tau_k mu) dmu.

    With s = tau_k mu, T = |tau_k| (c is even in tau_k) and g(s) = P2(s / T) =
    (3 s^2 / T^2 - 1) / 2 (g(+-T) = 1, g' = 3 s / T^2), integrated by parts twice (Q1, Q2 the
    flow's first and second integrals):

        c_k = (5 / (2 T)) [ q(t + T) - q(t - T)
              - (3 / T^2) ( T (Q1(t + T) + Q1(t - T)) - (Q2(t + T) - Q2(t - T)) ) ]

    (``axial``'s form one order up). A flow quadratic in time makes nothing (P2 is orthogonal to
    1 and mu). At low frequencies, with q'(t + s) = q' + s q'' + s^2 q''' / 2 + ... and
    int_{-1}^{1} P2 mu^2 dmu = 4 / 15, c_k = tau_k^2 q_k''' / 3; for a sinusoid exactly
    -5 j2(omega tau_k) q_k' (the plane wave's expansion): it rises as (omega tau)^2 and falls
    away where the holes' spread is wavelengths long.

    **Computed as taps, not as running integrals** (``order2_taps``): the same integral, exact
    for the flow linear between samples, on the samples inside the window. Q1 and Q2 from the
    take's start grow with the breath's mean flow (Q2 as t^2), and the bracket is their
    difference over a window of 2 T: measured on the frozen clarinet's points with a
    breath-sized mean flow, the hole 0.9 mm from the middle (T = 2.7 us) came out with an error
    15 x the term itself on a 3 s take and 10^4 x on 60 s, and T = 42 us 4 x on 60 s; the taps
    have no running sum.

    **A window under two samples wide makes nothing** (|tau_k| < dt ``ORDER2_MIN_TAU_DT``): there
    the linear flow's kinks at the samples, not the flow, make the term. Measured on sinusoids
    against -5 j2: at T = 0.26 dt the kernel's error is +25 to +56 dB over the true term (which
    is itself -32 dB under the source's own monopole at 16 kHz, -92 at 500 Hz); at T = 2 dt the
    error is 15-18 dB under the true term from 2 kHz up, and at 4 dt 24-30 dB.

    Aligned with W as ``axial`` is (t = time - 1 m / c), no 1 / r; the flow nought before the
    first sample (linear from nought to it) and held after the last.

    Into the channels with the axis x: P2(x) = -R / 2 + (sqrt(3) / 2) U in the channels'
    functions, so R gets -c / 2 and U (sqrt(3) / 2) c (``channels``).
    """
    n = bell.size
    dt = src["dt"]
    out = np.zeros(n)
    if n < 2:
        return out
    for fk, tau in zip(_flows(holes, bell), src["tau_s"], strict=True):
        if abs(tau) < ORDER2_MIN_TAU_DT * dt:
            continue
        k0, h = order2_taps(tau, dt, src["align_s"])
        left = max(0, -k0)
        right = max(0, k0 + len(h) - 1)
        qp = np.concatenate([np.zeros(left), fk, np.full(right, fk[-1])])
        acc = np.zeros(n)
        for j, hk in enumerate(h):
            s = left + k0 + j
            acc += hk * qp[s : s + n]
        out += acc
    return out * src["scale"]


ORDER2_R = -0.5  # R's share of c (P2(x) = -R / 2 + (sqrt(3) / 2) U)
ORDER2_U = math.sqrt(3.0) / 2.0  # U's share of c


def channels(src: dict, holes: np.ndarray, bell: np.ndarray, order: int = 2) -> np.ndarray:
    """The channels, Pa at 1 m, the instrument's x along the bore toward the bell
    (docs/rooms/SECOND_ORDER_PLAN.md "The convention"): order 1 W, X, Y, Z (4, n); order 2
    W, X, Y, Z, V, T, R, S, U (9, n), the pattern symmetric about the axis (Y, Z, V, T, S
    nought). W is the sound abeam (``abeam``), unchanged by the order."""
    w = abeam(src, holes, bell)
    x = axial(src, holes, bell)
    z = np.zeros_like(w)
    if order == 1:
        return np.stack([w, x, z, z])
    if order != 2:
        raise ValueError(f"order {order}: 1 or 2")
    c = order2(src, holes, bell)
    return np.stack([w, x, z, z, z, z, ORDER2_R * c, z, ORDER2_U * c])
