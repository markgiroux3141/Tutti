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

The dipole is aligned with W's mean delay (1 m / c) and carries no 1 / r (W's weight for a
listener at 1 m is a near field's; the dipole is the far field's).

New physics (not a port): its check is TU Berlin's measured clarinet and oboe (WR2). The Rust
port (``crates/tutti-woodwind/src/radiate.rs``) follows ``abeam`` and ``axial`` operation for
operation (``tests/woodwind/test_winds_rust.py``).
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


def channels(src: dict, holes: np.ndarray, bell: np.ndarray) -> np.ndarray:
    """W, X, Y, Z (4, n), Pa at 1 m, the instrument's x along the bore toward the bell."""
    w = abeam(src, holes, bell)
    x = axial(src, holes, bell)
    z = np.zeros_like(w)
    return np.stack([w, x, z, z])
