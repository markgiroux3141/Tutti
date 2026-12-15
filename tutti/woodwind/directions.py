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

**In a room a wind is two sources** (SO2b, the user's option B, 2026-12-15; ``room_channels``):
one expansion about the bore's middle can't beam (every source a monopole) and turns the bell's
0.33 m from the middle into lobes that aren't there (SECOND_ORDER_PLAN.md "SO2's outcome"). So
the holes are one source about their mean place (``holes_source``: W the order-0 projection
``order0``, X ``axial``, the order-2 part ``order2``) and the bell another at its mouth through
its own pattern from the trumpet's BEM (``bell_source``: orders 0-2 about the mouth as FIRs on
its monopole's signal, normalized to the monopole's power). The room puts in the two places.
``abeam`` stays the listening take's sound (``clarinet.simulate``'s "radiated"); ``channels``
(one source about the middle) stays as SO2's reference and the check's comparison.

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


def _flows(holes: np.ndarray, bell: np.ndarray, src: dict | None = None) -> list[np.ndarray]:
    """The points' flows: every hole then the bell, or the points ``src["index"]`` names (0 to
    nh - 1 the holes, nh the bell), in that order."""
    every = [holes[:, k] for k in range(holes.shape[1])] + [np.asarray(bell, float)]
    if src is None or src.get("index") is None:
        return every
    return [every[i] for i in src["index"]]


def abeam(src: dict, holes: np.ndarray, bell: np.ndarray) -> np.ndarray:
    """``reed_rust._radiate`` from ``sources``' numbers: the same samples."""
    n = bell.size
    dt = src["dt"]
    t_s = np.arange(n) * dt
    radiated = np.zeros(n)
    for fk, d, g in zip(_flows(holes, bell, src), src["delay_s"], src["gain"], strict=True):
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
    for fk, tau in zip(_flows(holes, bell, src), src["tau_s"], strict=True):
        if tau == 0.0:
            continue
        hi_v, hi_c = _at(fk, t0 + tau, dt)
        lo_v, lo_c = _at(fk, t0 - tau, dt)
        out += (1.5 / (tau * tau)) * (tau * (hi_v + lo_v) - (hi_c - lo_c))
    return out * src["scale"]


def _value(q: np.ndarray, x: np.ndarray, dt: float) -> np.ndarray:
    """``_at``'s flow without its integral: linear between samples, nought before the first,
    held after the last."""
    n = q.size
    u = x / dt
    j = np.floor(u)
    a = u - j
    ji = j.astype(np.int64)
    inside = (ji >= 0) & (ji < n - 1)
    jc = np.clip(ji, 0, n - 2)
    q0, q1 = q[jc], q[jc + 1]
    return np.where(inside, q0 + a * (q1 - q0), np.where(ji < 0, 0.0, q[-1]))


ORDER0_MIN_TAU_DT = 1.0  # a window under two samples wide is a source at the middle (``order0``)


def order0(src: dict, holes: np.ndarray, bell: np.ndarray) -> np.ndarray:
    """The sources' mean over the sphere, Pa at 1 m: the convention's order-0 projection
    (docs/rooms/SECOND_ORDER_PLAN.md: the mean of the pattern), per source
    (1 / 2) int_{-1}^{1} q_k'(t + tau_k mu) dmu = (q_k(t + T) - q_k(t - T)) / (2 T), T = |tau_k|
    (j0(omega T) q_k' for a sinusoid): the flow at the window's ends, exact for the flow linear
    between samples, no derivative and no running sum. A window under two samples wide
    (T < ``ORDER0_MIN_TAU_DT`` dt) is a source at the middle, its gradient delayed as ``abeam``
    delays it: there the linear flow's slope sits up to half a sample off the window (a phase
    error of omega dt / 2, 0.016 rad at 500 Hz). Aligned with W (t = time - 1 m / c), no 1 / r.

    This, not ``abeam``, is a room source's W (SO2b): ``abeam`` is the sum heard 1 m abeam, a
    near field (a hole 0.25 m along the bore is 90 us late there, half a period at ~5 kHz), and a
    room source is a far-field pattern about its centre, the room putting in the distances."""
    n = bell.size
    dt = src["dt"]
    t0 = np.arange(n) * dt - src["align_s"]
    out = np.zeros(n)
    if n < 2:
        return out
    t_s = np.arange(n) * dt
    for fk, tau in zip(_flows(holes, bell, src), src["tau_s"], strict=True):
        big_t = abs(tau)
        if big_t < ORDER0_MIN_TAU_DT * dt:
            out += np.interp(t_s - src["align_s"], t_s, np.gradient(fk, dt), left=0.0)
            continue
        hi = _value(fk, t0 + big_t, dt)
        lo = _value(fk, t0 - big_t, dt)
        out += (hi - lo) / (2.0 * big_t)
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
    for fk, tau in zip(_flows(holes, bell, src), src["tau_s"], strict=True):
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


# --- two room sources: the bell with its own pattern, the holes (SO2b) ----------------------
#
# docs/rooms/SECOND_ORDER_PLAN.md "SO2b" (option B, the user's call 2026-12-15): a monopole bell
# can't beam, and the bell's and the holes' places cut to one expansion about the bore's middle
# make lobes that aren't there. So a wind is two room sources, each at order 2 about its own
# middle: the bell at its mouth through its own BEM pattern, the holes about their mean place by
# the kernels above. The room puts their delays in by its geometry.

BELL_WALL_M = 4e-3  # provisional: model knowledge, a wooden clarinet bell's wall
BELL_CUT_R_M = 9e-3  # provisional: where the BEM takes over, a plane wave there (the clarinet's
# bore 7.5 mm, its flare from ~0.53 m: clarinet_directivity.py's estimate cut the same)
BELL_SPAN_M = 0.30  # the bore given the BEM, back from the mouth (the cut and the tail in it)
BELL_DF_HZ = 250.0  # the BEM's grid (the pattern's impulse response is ~0.3 ms: no aliasing)
BELL_TOP_HZ = (21_000.0, 24_000.0)  # the BEM's band (the trumpet's, radiation.TOP_HZ); the
# pattern rolls off to nothing over this span (the take is heard at 48 kHz)
BELL_RINGS = 48  # Gauss-Legendre rings in mu = cos(theta): the projections exact for the BEM's
BELL_ENERGY = 1e-7  # the filters keep their taps until the rest's energy is under this share


def bell_body(bore, cut_r_m: float = BELL_CUT_R_M, wall_m: float = BELL_WALL_M):
    """The bell as ``tutti.brass.bell`` solves it: the bore's last ``BELL_SPAN_M`` as a body of
    revolution, the mouth at z = 0, cut where the flare's radius is ``cut_r_m``."""
    from tutti.brass import bell as bl

    x = np.linspace(bore.length_m - BELL_SPAN_M, bore.length_m, 121)
    r = bore.radius(x)
    z = x - bore.length_m
    flare = r > float(r[0]) + 1e-4  # past the straight bore
    zc = float(np.interp(cut_r_m, r[flare], z[flare]))
    return bl.Body(tuple(z.tolist()), tuple(r.tolist()), zc, wall_m=wall_m)


def bell_grid() -> tuple[np.ndarray, np.ndarray]:
    """The BEM's frequencies (Hz) and rings (mu ascending, Gauss-Legendre)."""
    f = np.arange(1, int(BELL_TOP_HZ[1] / BELL_DF_HZ) + 1) * BELL_DF_HZ
    mu, _w = np.polynomial.legendre.leggauss(BELL_RINGS)
    return f, mu


def bell_bem(body, workers: int = 2) -> dict:
    """The bell's far field per unit flow through its cut on ``bell_grid`` (cached by
    ``tutti.brass.bell``: minutes once)."""
    from tutti.brass import bell as bl

    f, mu = bell_grid()
    theta = tuple(float(v) for v in np.degrees(np.arccos(mu)))
    return bl.responses(body, f, theta_deg=theta, workers=workers)


def bell_projection(r: dict) -> tuple[np.ndarray, np.ndarray]:
    """The bell's pattern on orders 0-2 about its mouth, per frequency: (f, d (3, nf)) with the
    pattern toward mu = cos(angle from the bell's axis) d0 + d1 mu + d2 P2(mu).

    The pattern D(mu) = far / a0 x |a0| / rms (a0 the far field's mean over the sphere, rms its
    power's root): the mean power one and the order-0 part's phase nought, so it only
    redistributes the monopole's sound (``clarinet_directivity.bell_pattern``'s normalization,
    the estimate the user chose on): the bell's flow keeps today's radiated power, sent more
    forward where the bell beams. d_l = (2 l + 1) / 2 int P_l D dmu by the rings' quadrature."""
    f = np.asarray(r["f_hz"], float)
    mu = np.cos(np.radians(np.asarray(r["theta_deg"], float)))
    order = np.argsort(mu)
    mu, far = mu[order], np.asarray(r["far"])[:, order]
    gl_mu, w = np.polynomial.legendre.leggauss(mu.size)
    if not np.allclose(mu, gl_mu, atol=1e-12):
        raise ValueError("the BEM's angles are not the Gauss-Legendre rings (bell_grid)")
    a0 = 0.5 * far @ w
    pw = 0.5 * (np.abs(far) ** 2) @ w
    d = far / a0[:, None] * (np.abs(a0) / np.sqrt(pw))[:, None]
    p = np.stack([np.ones_like(mu), mu, 1.5 * mu * mu - 0.5])
    proj = np.stack([(2 * l + 1) / 2 * (d * (w * p[l])[None, :]).sum(axis=1) for l in range(3)])  # noqa: E741
    return f, proj


def bell_filters(proj_f: np.ndarray, proj: np.ndarray, dt: float, align_s: float) -> dict:
    """The bell's three channels as FIRs on its monopole's signal s = rho / (4 pi) q_b'
    (``abeam``'s, numpy's gradient): y_l[i] = sum_j h_l[j] s[i - k - j], j = -m .. m (s nought
    before the first sample). Their response is d_l(f) e^{-j omega align}: the pattern heard at
    1 m (W's alignment), the whole samples ``k`` in the index and the fraction in the taps.

    d_l on the BEM's grid, d(0) = (1, 0, 0) (a monopole at low frequencies), rolled off over
    ``BELL_TOP_HZ`` (the trumpet's ``radiation.fir``), to the FFT of 1 / ``BELL_DF_HZ`` s; the
    impulse responses centred and cut where the rest holds under ``BELL_ENERGY`` of the
    energy (all three cut alike)."""
    n_fft = int(round(1.0 / (BELL_DF_HZ * dt)))
    f_fft = np.fft.rfftfreq(n_fft, dt)
    if not np.allclose(f_fft[1 : proj_f.size + 1], proj_f):
        raise ValueError("the BEM's grid is not the FFT's (BELL_DF_HZ, dt)")
    k = int(round(align_s / dt))
    frac = align_s - k * dt
    taper = np.where(
        proj_f <= BELL_TOP_HZ[0],
        1.0,
        0.5 * (1 + np.cos(np.pi * (proj_f - BELL_TOP_HZ[0]) / (BELL_TOP_HZ[1] - BELL_TOP_HZ[0]))),
    )
    hs = []
    for l in range(3):  # noqa: E741
        full = np.zeros(f_fft.size, complex)
        full[0] = 1.0 if l == 0 else 0.0
        full[1 : proj_f.size + 1] = proj[l] * taper
        full *= np.exp(-2j * np.pi * f_fft * frac)
        hs.append(np.roll(np.fft.irfft(full, n_fft), n_fft // 2))  # tap j at index j + n_fft/2
    hs = np.stack(hs)
    e = (hs**2).sum(axis=0)
    c = n_fft // 2
    m = 0
    while m < c - 1 and e[c - m - 1 : c + m + 2].sum() < (1 - BELL_ENERGY) * e.sum():
        m += 1
    if m >= k:
        raise ValueError("the bell's filters reach past W's alignment")
    taps = hs[:, c - m : c + m + 1]
    return {
        "k": k,
        "m": m,
        "w": taps[0].tolist(),
        "x": taps[1].tolist(),
        "c": taps[2].tolist(),
        "kept_energy": float(e[c - m : c + m + 1].sum() / e.sum()),
    }


def bell_channels(bf: dict, scale: float, dt: float, bell: np.ndarray) -> np.ndarray:
    """The bell's nine channels about its mouth (9, n), x along the bore toward the bell: W, X
    and the order-2 part c by ``bell_filters``' taps on rho / (4 pi) q_b'; R = -c / 2,
    U = (sqrt(3) / 2) c, the rest nought (the pattern symmetric about the bore)."""
    n = bell.size
    s = np.gradient(np.asarray(bell, float), dt) * scale
    k, m = bf["k"], bf["m"]
    sp = np.concatenate([np.zeros(k + m), s])  # s[i - k - j] at sp[i + m - j]
    out = []
    for name in ("w", "x", "c"):
        acc = np.zeros(n)
        for jj, hj in enumerate(bf[name]):  # j = jj - m
            acc += hj * sp[2 * m - jj : 2 * m - jj + n]
        out.append(acc)
    w, x, c = out
    z = np.zeros(n)
    return np.stack([w, x, z, z, z, z, ORDER2_R * c, z, ORDER2_U * c])


def holes_source(bore, A) -> dict:
    """The holes as one room source about their mean place (``sources``' numbers re-centred,
    the bell left out by ``index``): ``centre_m`` from the bore's middle; ``delay_s`` and
    ``gain`` are 1 m abeam of that centre (``abeam`` about it, for reading: the room source's W
    is ``order0``)."""
    if A.LISTENER_M <= 0:
        raise ValueError("the sources need a listener abeam (LISTENER_M > 0)")
    mid = bore.length_m / 2
    xs = [float(x) - mid for x in bore.hole_x_m]
    centre = float(np.mean(xs))
    out = {"x_m": [], "delay_s": [], "gain": [], "tau_s": []}
    for xk in xs:
        r = math.hypot(A.LISTENER_M, xk - centre)
        out["x_m"].append(xk - centre)
        out["delay_s"].append(r / A.C)
        out["gain"].append(A.LISTENER_M / r)
        out["tau_s"].append((xk - centre) / A.C)
    out["scale"] = A.RHO / (4 * math.pi)
    out["dt"] = 1.0 / A.FS_SIM
    out["align_s"] = A.LISTENER_M / A.C
    out["index"] = list(range(len(xs)))
    out["centre_m"] = centre
    return out


def bell_source(bore, A, body=None, workers: int = 2) -> dict:
    """The bell as one room source at its mouth: ``centre_m`` from the bore's middle and its
    filters (``bell_filters`` on ``bell_projection`` of ``bell_bem``)."""
    r = bell_bem(body if body is not None else bell_body(bore), workers=workers)
    f, proj = bell_projection(r)
    dt = 1.0 / A.FS_SIM
    return {
        "centre_m": bore.length_m / 2,
        "scale": A.RHO / (4 * math.pi),
        "dt": dt,
        **bell_filters(f, proj, dt, A.LISTENER_M / A.C),
    }


ROOM_SOURCES = ("holes", "bell")  # a wind's room sources, in the channels' order


def room_channels(rooms: dict, holes: np.ndarray, bell: np.ndarray) -> np.ndarray:
    """A wind's two room sources (2, 9, n), the holes' then the bell's, each its nine channels
    about its own centre (``rooms["holes"]["centre_m"]``, ``rooms["bell"]["centre_m"]`` along the
    bore from its middle), Pa at 1 m, aligned as W: the holes by ``order0``, ``axial`` and
    ``order2``, the bell by ``bell_channels``."""
    h = rooms["holes"]
    w = order0(h, holes, bell)
    x = axial(h, holes, bell)
    c = order2(h, holes, bell)
    z = np.zeros_like(w)
    hs = np.stack([w, x, z, z, z, z, ORDER2_R * c, z, ORDER2_U * c])
    b = rooms["bell"]
    return np.stack([hs, bell_channels(b, b["scale"], b["dt"], bell)])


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
