"""The stroke's integrator and the mallet's implicit contact (tutti/percussion/stroke.py) against
exact solutions: a linear felt on one head mode is a two-mass system whose contact has a closed
form."""

from __future__ import annotations

import numpy as np
from scipy.linalg import expm

from tutti.percussion import stroke as st


def _one_mode(omega_hz: float, g: float, m: int = 1) -> st.Modes:
    w = 2 * np.pi * omega_hz
    om = np.array([w + 0j])
    return st.Modes(
        omega=om,
        m=np.array([m]),
        win=np.array([g + 0j]),
        drive=np.array([(-g / st.pi_m(m)) / (-2 * w) + 0j]),
        listen=np.array([1.0 + 0j]),
        far=np.zeros((1, 24), complex),
        coupled=np.array([False]),
    )


def test_force_solve():
    mal = st.Mallet()
    for d, C in ((1e-3, 1e-4), (5e-3, 1e-5), (2e-4, 1e-3)):
        f = st._solve_force(d, C, mal)
        assert abs(f - mal.K * (d - C * f) ** mal.alpha) < 1e-9 * max(1.0, f)
    assert st._solve_force(-1e-3, 1e-4, st.Mallet()) == 0.0


def test_linear_felt_against_two_masses():
    """alpha = 1: mallet mass m on a spring K against head mode q (modal mass pi), W = g q.
    While in contact the system is linear: x' = A x, solved by the matrix exponential."""
    g, f_hz, K, mm, v0 = 3.0, 110.0, 2e4, 0.028, 1.4
    md = _one_mode(f_hz, g)
    s = st.strike(
        md,
        v0,
        mal=st.Mallet(mass_kg=mm, K=K, alpha=1.0),
        seconds=0.05,
        oversample=32,
        tension=False,
    )
    W2 = (2 * np.pi * f_hz) ** 2
    M = np.pi
    # state (y, q, y', q'): m y'' = K (g q - y); M (q'' + W2 q) = -g K (g q - y)
    A = np.zeros((4, 4))
    A[0, 2] = A[1, 3] = 1.0
    A[2, 0], A[2, 1] = -K / mm, K * g / mm
    A[3, 0], A[3, 1] = g * K / M, -W2 - g * g * K / M
    x0 = np.array([0.0, 0.0, -v0, 0.0])
    t = s.t_force
    on = s.force > 0
    t_on = t[on]
    F_exact = np.array([K * (g * (expm(A * ti) @ x0)[1] - (expm(A * ti) @ x0)[0]) for ti in t_on])
    sel = F_exact > 0.05 * F_exact.max()
    err = np.abs(s.force[on][sel] - F_exact[sel]) / F_exact.max()
    assert err.max() < 0.01
    assert abs(s.peak_force_n / F_exact.max() - 1) < 0.005


def test_stulov_felt_against_exact():
    """Stulov's felt, alpha = 1, on one head mode: with I = int u e^{(s - t) / tau} ds, I' = u - I /
    tau, the contact is linear in (y, q, y', q', I): F = K (u - eps I / tau), u = g q - y, until the
    force first comes back to zero (the hysteresis ends it with a finite slope)."""
    g, f_hz, K, mm, v0, eps, tau = 3.0, 110.0, 2e4, 0.028, 1.4, 0.6, 4e-4
    md = _one_mode(f_hz, g)
    s = st.strike(
        md,
        v0,
        mal=st.Mallet(mass_kg=mm, K=K, alpha=1.0, eps=eps, tau_s=tau),
        seconds=0.05,
        oversample=32,
        tension=False,
    )
    W2 = (2 * np.pi * f_hz) ** 2
    M = np.pi
    A = np.zeros((5, 5))
    A[0, 2] = A[1, 3] = 1.0
    # F = K (g q - y) - K eps I / tau
    A[2, 0], A[2, 1], A[2, 4] = -K / mm, K * g / mm, -K * eps / tau / mm
    A[3, 0], A[3, 1], A[3, 4] = g * K / M, -W2 - g * g * K / M, g * K * eps / tau / M
    A[4, 0], A[4, 1], A[4, 4] = -1.0, g, -1.0 / tau
    x0 = np.array([0.0, 0.0, -v0, 0.0, 0.0])
    t = s.t_force
    xs = np.array([expm(A * ti) @ x0 for ti in t])
    F_exact = K * (g * xs[:, 1] - xs[:, 0]) - K * eps / tau * xs[:, 4]
    end = int(np.argmax((F_exact < 0) & (t > 1e-4)))
    sel = slice(1, end - 1)
    err = np.abs(s.force[sel] - F_exact[sel]) / F_exact.max()
    assert err.max() < 0.01
    # the contact ends at the same time, on a finite slope
    on = np.nonzero(s.force > 0)[0]
    assert abs(t[on[-1]] - t[end]) < 0.02 * t[end]


def test_patch_and_zero_hysteresis_reduce():
    """eps = 0 through the hereditary solver is the elastic felt; a vanishing Hertz disc is the
    point; the disc's factor is the weighted mean of J_0 by quadrature."""
    from scipy.special import j0

    mal = st.Mallet()
    for d, C in ((1e-3, 1e-4), (5e-3, 1e-5)):
        f0 = st._solve_force(d, C, mal)
        f1, u = st._solve_force_h(d, C, mal.K, mal.alpha, 1.0, 0.0)
        assert abs(f1 - f0) < 1e-9 * f0 and abs(u - (d - C * f1)) < 1e-15
    x = np.array([0.0, 1e-4, 0.5, 3.0, 20.0])
    s = st.hertz_disc(x)
    assert abs(s[0] - 1) < 1e-15 and abs(s[1] - 1) < 1e-8
    rho = np.linspace(0, 1, 20001)
    w = np.sqrt(1 - rho**2) * rho
    for xi, si in zip(x[2:], s[2:], strict=True):
        assert abs(np.trapezoid(j0(xi * rho) * w, rho) / np.trapezoid(w, rho) - si) < 1e-5
