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
