"""A circular stiff membrane held at its rim, in vacuo: its modes per azimuthal order
(docs/percussion/TIMPANI_PLAN.md, TI1).

The head's transverse displacement w(r) cos(m phi) obeys

    sigma w_tt = T lap w - D lap^2 w + (pressure below - pressure above),

sigma the area density (kg/m^2), T the tension (N/m), D = E h^3 / (12 (1 - nu^2)) the film's
bending stiffness. A mode e^{j w t} is w = J_m(alpha r) + c I_m(beta r) with

    D alpha^4 + T alpha^2 = sigma w^2,   beta^2 = alpha^2 + T / D,

and w(a) = 0 sets c = -J_m(alpha a) / I_m(beta a). The second condition at the rim:

- **pinned** (the default): no bending moment, w_rr + nu w_r / a = 0 (w_phiphi vanishes along a
  rim that does not move). The head rolls over the kettle's rounded bearing edge, free to turn.
  It raises the frequencies by ~1e-4 at A2, in line with Fleischer 1/08 6.2 (his FE model: the
  (6,1) mode raised "by less than half a per mille" by the bending stiffness);
- **clamped**: w_r(a) = 0. A boundary layer 1 / beta (~1 mm) wide at the rim shortens the head:
  +0.3 % at A2, six times Fleischer's figure. Kept as an option.

I_m is evaluated scaled (``ive``): beta a is several hundred for a timpani head. With D -> 0 the
roots go to the ideal membrane's Bessel zeros j_mn / a.

Every quadratic form drops the azimuthal factor (2 pi for m = 0, pi otherwise), as the air's
(``axisym``) does, so the two couple consistently. Modes are mass-normalized:
int sigma phi_k phi_l r dr = delta_kl.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import brentq
from scipy.special import ive, jn_zeros, jv, jvp

EDGES = ("pinned", "clamped")


@dataclass(frozen=True)
class Head:
    radius_m: float
    tension_n_m: float
    density_kg_m3: float
    thickness_m: float
    youngs_pa: float
    poisson: float
    edge: str = "pinned"

    @property
    def sigma(self) -> float:
        """Area density, kg/m^2."""
        return self.density_kg_m3 * self.thickness_m

    @property
    def bending(self) -> float:
        """D = E h^3 / (12 (1 - nu^2)), N m."""
        return self.youngs_pa * self.thickness_m**3 / (12.0 * (1.0 - self.poisson**2))

    @property
    def wave_speed(self) -> float:
        """sqrt(T / sigma), m/s: the ideal membrane's wave speed."""
        return float(np.sqrt(self.tension_n_m / self.sigma))

    def ideal_hz(self, m: int, n: int) -> float:
        """The ideal (D = 0) membrane's (m, n) frequency."""
        return float(jn_zeros(m, n)[-1] * self.wave_speed / (2 * np.pi * self.radius_m))


def _beta(head: Head, alpha):
    return np.sqrt(alpha**2 + head.tension_n_m / head.bending)


def _i_ratio(m: int, x):
    """I_m'(x) / I_m(x), from the scaled functions."""
    return 0.5 * (ive(m - 1, x) + ive(m + 1, x)) / ive(m, x)


def _freq_eq(head: Head, m: int, alpha: float) -> float:
    a = head.radius_m
    b = _beta(head, alpha)
    x, y = alpha * a, b * a
    jm, jd = jv(m, x), jvp(m, x)
    ir = _i_ratio(m, y)  # I'/I at the rim
    if head.edge == "clamped":
        return float(alpha * jd - b * ir * jm)
    # pinned: w = J(alpha r) - J(alpha a) I(beta r) / I(beta a); w_rr + nu w_r / a = 0.
    j2 = -jd / x - (1 - m**2 / x**2) * jm  # J_m''(x), from Bessel's equation
    i2 = -ir / y + (1 + m**2 / y**2)  # I_m''(y) / I_m(y)
    w_rr = alpha**2 * j2 - jm * b**2 * i2
    w_r = alpha * jd - jm * b * ir
    return float(w_rr + head.poisson * w_r / a)


def _alphas(head: Head, m: int, n_modes: int) -> np.ndarray:
    """The first n_modes roots alpha of the stiff membrane, order m."""
    if head.edge not in EDGES:
        raise ValueError(f"edge {head.edge!r} not in {EDGES}")
    a = head.radius_m
    zs = jn_zeros(m, n_modes + 1) / a
    if head.bending <= 0:
        return zs[:-1]
    # Each stiff root lies close to its ideal zero (above it clamped, at 1 / (beta a)^2 pinned):
    # bracket from a little under the zero to the midpoint to the next.
    out = []
    prev = 0.0
    for z, z_next in zip(zs[:-1], zs[1:], strict=True):
        lo = z - 0.25 * (z - prev)
        grid = np.linspace(lo, 0.5 * (z + z_next), 400)
        vals = np.array([_freq_eq(head, m, x) for x in grid])
        idx = np.nonzero(np.sign(vals[:-1]) != np.sign(vals[1:]))[0]
        # the root nearest the ideal zero
        if len(idx) == 0:
            raise RuntimeError(f"no stiff root near the ideal zero {z * a:.4f} (m={m})")
        i = idx[np.argmin(np.abs(grid[idx] - z))]
        out.append(brentq(lambda x: _freq_eq(head, m, x), grid[i], grid[i + 1], xtol=1e-14))
        prev = z
    return np.array(out)


@dataclass(frozen=True)
class Modes:
    """The head's in-vacuo modes of one azimuthal order m."""

    head: Head
    m: int
    alpha: np.ndarray  # (K,) 1/m
    coef: np.ndarray  # (K,) J_m(alpha a), the I term's weight (see `shape`)
    norm: np.ndarray  # (K,) mass normalization
    omega: np.ndarray  # (K,) rad/s

    @property
    def hz(self) -> np.ndarray:
        return self.omega / (2 * np.pi)

    def shape(self, r) -> np.ndarray:
        """(K, len(r)) mass-normalized mode shapes at radii r (0 <= r <= a)."""
        r = np.atleast_1d(np.asarray(r, dtype=float))
        a = self.head.radius_m
        al = self.alpha[:, None]
        w = jv(self.m, al * r[None, :])
        if self.head.bending > 0:
            b = _beta(self.head, self.alpha)[:, None]
            # I_m(beta r) / I_m(beta a) = ive(beta r) / ive(beta a) * exp(beta (r - a))
            ratio = ive(self.m, b * r[None, :]) / ive(self.m, b * a) * np.exp(b * (r[None, :] - a))
            w = w - self.coef[:, None] * ratio
        return w * self.norm[:, None]


def quadrature(head: Head, n_sub: int = 48, order: int = 24) -> tuple[np.ndarray, np.ndarray]:
    """Points and weights (with the r of r dr) over 0..a, refined in the rim's boundary layer."""
    a = head.radius_m
    xg, wg = np.polynomial.legendre.leggauss(order)
    r_q, w_q = [], []
    if head.bending > 0:
        layer = min(0.05 * a, 20.0 / float(np.sqrt(head.tension_n_m / head.bending)))
        pieces = ((0.0, a - layer), (a - layer, a))
    else:
        pieces = ((0.0, a),)
    for lo, hi in pieces:
        edges = np.linspace(lo, hi, n_sub + 1)
        for e0, e1 in zip(edges[:-1], edges[1:], strict=True):
            r_q.append(0.5 * (e1 - e0) * xg + 0.5 * (e1 + e0))
            w_q.append(0.5 * (e1 - e0) * wg)
    r_q = np.concatenate(r_q)
    return r_q, np.concatenate(w_q) * r_q


def modes(head: Head, m: int, f_max_hz: float, n_min: int = 1) -> Modes:
    """Every mode of order m up to f_max_hz in vacuo (at least n_min of them)."""
    c = head.wave_speed
    zs = jn_zeros(m, 400)
    n = max(n_min, int(np.searchsorted(zs * c / (2 * np.pi * head.radius_m), f_max_hz)) + 1)
    alpha = _alphas(head, m, n)
    omega = np.sqrt((head.bending * alpha**4 + head.tension_n_m * alpha**2) / head.sigma)
    keep = (omega / (2 * np.pi) <= f_max_hz) | (np.arange(n) < n_min)
    alpha, omega = alpha[keep], omega[keep]
    coef = jv(m, alpha * head.radius_m)
    raw = Modes(head, m, alpha, coef, np.ones_like(alpha), omega)
    r_q, w_q = quadrature(head)
    s = raw.shape(r_q)
    mass = head.sigma * (s**2 * w_q[None, :]).sum(axis=1)
    return Modes(head, m, alpha, coef, 1.0 / np.sqrt(mass), omega)
