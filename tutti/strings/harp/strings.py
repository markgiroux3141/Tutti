"""One harp string: its properties, its modes and losses, and its plucked bridge force.

HP1 of docs/strings/HARP_PLAN.md. The string is modal: linear except at its contacts, so each
mode is an exact two-state oscillator and a whole harp's ~14,000 modes stay cheap. The
finite-difference string (``tutti.strings.violin.fd``, Bilbao's stiff lossy string) is the
reference that checks it (``tests/strings/test_harp_string.py``).

The string here is on a **rigid** end: it pushes on a board that does not move. Its output is
the force at the board's end, the signal the soundboard will be driven by. It is not a sound:
HP2's body is what makes one.

Model, per polarization (pinned ends, the FD reference's; the clamped end Woodhouse 2022
prefers for the axial coupling comes at HP3):

    mu u_tt = T u_xx - EI u_xxxx - (damping),  modes sin(n pi x / L)
    omega_n^2 = (T / mu) k^2 + (EI / mu) k^4,  k = n pi / L
    T is solved so the fundamental is exactly the tuned pitch (the stiffness raises it).

Losses (Woodhouse & Lynch-Aird 2019, Acta Acust. 105, 516-529, Sec. 2): the modal loss factor
eta_n = eta_air + eta_bend (+ the body's, which comes from the coupling at HP3, not here), with

    eta_air  = (rho_air / rho) (2 sqrt2 M + 1) / M^2 x (d_mm + 0.2)
    M        = (d / 4) sqrt(2 pi f / nu_air)
    eta_bend = lambda eta_E,  lambda = EI k^2 / (T + EI k^2)  (the bending share of the energy)

and the amplitude decay rate sigma_n = pi f_n eta_n (a 60 dB fall in 3 ln 10 / sigma_n).

eta_air is W&LA 2019's Eq. 11 as printed (Woodhouse 2023 Eq. 6 prints the same) and as plotted
(their Fig. 2's dashed line, read at 300 dpi: 0.50 mm at 1 kHz ~1.0e-3, at 20 kHz ~2e-4; 1.68 mm
at 1 kHz ~7e-4, each this law), with their empirical (d + 0.2) correction (d in mm, fitted on 20
strings: "slightly underestimates the damping of thick strings and overestimates that of thin
strings"). Checked on the Camac: Le Carrou 2009 Table II, string 31 with the others damped,
decays at 0.54-0.57 /s; this law gives its partial 1 0.67 /s (rigid ends, gut at 1320 kg/m3), the
classical form below a quarter of that (the user's decision, 2026-12-05,
docs/strings/HARP_STRING_DEPTH_BUILD_HANDOFF.md).

The derivation for the record: Stokes' oscillating-cylinder drag (Fletcher & Rossing's classical
form) gives (rho_air / rho) (2 sqrt2 M + 1) / (2 M^2), half the printed law, tending to
sqrt2 (rho_air / rho) / M at large M (the boundary layer's loss); the printed law and the
measurements sit at twice that.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from functools import cache

import numpy as np

from tutti.core.common import REPO

CONFIG = REPO / "config" / "strings" / "harp" / "atlantide.json"
DECAY_NEPERS = 3.0 * math.log(10.0)  # a 60 dB amplitude fall is this many nepers
F_MAX_HZ = 20_000.0  # the modes kept (Woodhouse: partials end where eta reaches ~1e-3)


@dataclass(frozen=True)
class HarpString:
    """A string as the config freezes it (SI units; ``source`` says where each value is from)."""

    label: str  # '00' (top) ... '45' (bottom)
    index: int  # 0 (string 00) ... 46 (string 45)
    material: str  # nylon / gut / wound
    frequency_hz: float  # flat tuning
    length_m: float
    diameter_m: float
    angle_deg: float
    position_m: float
    density_kg_m3: float
    youngs_modulus_pa: float
    eta_e: float
    mass_per_length_kg_m: float
    core_diameter_m: float | None
    source: dict
    eta_long_config: float | None = None

    @property
    def eta_long(self) -> float:
        """The longitudinal modes' loss factor (the axial force's, ``coupled._axial``): its own
        value for the wound strings, eta_E for gut and nylon (Woodhouse 2023 Sec. 2.1)."""
        return self.eta_e if self.eta_long_config is None else self.eta_long_config

    @property
    def mu(self) -> float:
        return self.mass_per_length_kg_m

    @property
    def ei(self) -> float:
        """Bending stiffness: the whole section for gut and nylon, the steel core for a wound
        string (the wrap's share ignored: an assumption the config states)."""
        d = self.core_diameter_m or self.diameter_m
        return self.youngs_modulus_pa * math.pi * d**4 / 64.0

    @property
    def tension_n(self) -> float:
        """The tension that makes the fundamental exactly ``frequency_hz`` with the stiffness."""
        c2 = (2.0 * self.length_m * self.frequency_hz) ** 2
        return self.mu * c2 - self.ei * (math.pi / self.length_m) ** 2

    def mode_hz(self, n: np.ndarray | int) -> np.ndarray:
        """Partial frequencies (Hz): the stiff string's, pinned at both ends."""
        k = np.asarray(n, dtype=float) * math.pi / self.length_m
        t, mu, ei = self.tension_n, self.mu, self.ei
        return np.sqrt((t * k**2 + ei * k**4) / mu) / (2.0 * math.pi)

    def inharmonicity(self) -> float:
        """B in f_n = n f_1 sqrt(1 + B n^2) (about, for the fundamental's own tension)."""
        return self.ei * (math.pi / self.length_m) ** 2 / self.tension_n

    def loss_factor(self, f_hz: np.ndarray, n: np.ndarray, air: dict) -> np.ndarray:
        """eta_n = eta_air + eta_bend (Woodhouse & Lynch-Aird 2019 Eq. 11 as printed, with their
        (d + 0.2) correction: the module's docstring)."""
        f = np.asarray(f_hz, dtype=float)
        m = (self.diameter_m / 4.0) * np.sqrt(2.0 * math.pi * f / air["kinematic_viscosity_m2_s"])
        eta_air = (
            (air["density_kg_m3"] / self.density_kg_m3)
            * (2.0 * math.sqrt(2.0) * m + 1.0)
            / (m * m)
            * (1e3 * self.diameter_m + 0.2)
        )
        k = np.asarray(n, dtype=float) * math.pi / self.length_m
        lam = self.ei * k**2 / (self.tension_n + self.ei * k**2)
        return eta_air + lam * self.eta_e

    def modes(self, f_max_hz: float = F_MAX_HZ, air: dict | None = None) -> Modes:
        """The modes below ``f_max_hz`` with their decay rates (the harp's own losses)."""
        air = air or load()["air"]
        c = math.sqrt(self.tension_n / self.mu)  # the ideal string's wave speed
        n_all = np.arange(1, int(2 * self.length_m * f_max_hz / c) + 2)
        f = self.mode_hz(n_all)
        keep = f < f_max_hz
        n, f = n_all[keep].astype(float), f[keep]
        eta = self.loss_factor(f, n, air)
        return Modes(self, n, f, math.pi * f * eta)


@dataclass(frozen=True)
class Modes:
    """A string's modes: ``n`` (1-based), ``f_hz`` and the amplitude decay rate ``sigma`` (1/s)."""

    string: HarpString
    n: np.ndarray
    f_hz: np.ndarray
    sigma: np.ndarray

    @property
    def omega(self) -> np.ndarray:
        return 2.0 * math.pi * self.f_hz

    @property
    def omega_d(self) -> np.ndarray:
        """The damped frequency (rad/s)."""
        return np.sqrt(np.maximum(self.omega**2 - self.sigma**2, 1e-12))

    @property
    def modal_mass_kg(self) -> float:
        return self.string.mu * self.string.length_m / 2.0

    def t60_s(self) -> np.ndarray:
        return DECAY_NEPERS / self.sigma

    def shape(self, x_m: float | np.ndarray) -> np.ndarray:
        """phi_n(x): (n_modes,) for a point, (n_modes, len(x)) for several."""
        x = np.atleast_1d(np.asarray(x_m, dtype=float))
        phi = np.sin(np.outer(self.n, x) * math.pi / self.string.length_m)
        return phi[:, 0] if np.ndim(x_m) == 0 else phi

    def spread_weights(self, x_m: float, width_m: float) -> np.ndarray:
        """s_n = integral of J phi_n for a unit-integral raised cosine J of ``width_m`` at x."""
        length = self.string.length_m
        half = 0.5 * width_m
        grid = np.linspace(max(x_m - half, 0.0), min(x_m + half, length), 201)
        j = 0.5 + 0.5 * np.cos(np.pi * (grid - x_m) / half)
        j /= np.trapezoid(j, grid)
        return np.trapezoid(j * self.shape(grid), grid, axis=1)

    def bridge_force_gain(self) -> np.ndarray:
        """The force on the board's end per unit modal displacement: T k + EI k^3."""
        k = self.n * math.pi / self.string.length_m
        return self.string.tension_n * k + self.string.ei * k**3


@cache
def load() -> dict:
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def string(label: str | int) -> HarpString:
    """The Atlantide's string by its harpists' number ('00', 0 ... 45)."""
    lab = label if isinstance(label, str) else str(label)
    for i, s in enumerate(load()["strings"]):
        if s["label"] == lab:
            return HarpString(
                label=lab,
                index=i,
                material=s["material"],
                frequency_hz=s["frequency_hz"],
                length_m=s["length_m"],
                diameter_m=s["diameter_m"],
                angle_deg=s["angle_deg"],
                position_m=s["position_m"],
                density_kg_m3=s["density_kg_m3"],
                youngs_modulus_pa=s["youngs_modulus_pa"],
                eta_e=s["eta_e"],
                mass_per_length_kg_m=s["mass_per_length_kg_m"],
                core_diameter_m=s.get("core_diameter_m"),
                source=s["source"],
                eta_long_config=s.get("eta_long"),
            )
    raise KeyError(label)


# --- the pluck ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class Pluck:
    """The hand's contact as a force on the string (docs/strings/HARP_PLAN.md "The hands").

    The finger pulls the string out with ``force_n`` at ``position`` (a fraction of the length
    from the board), over a contact ``width_m`` wide, still moving at ``speed_m_s`` when it starts
    to slip off (Chadefaux's sticking phase ends with the finger moving; the string moves with
    it, the quasi-static shape at that rate). The force then falls to zero in ``slip_s`` (a half
    cosine, the slipping phase of Chadefaux et al. 2012). The release's displacement follows from
    the force (the string's stiffness at the contact) and its kinetic share from the speed; both
    are checked against Chadefaux's measured ranges (``Release``). ``angle_deg`` is the pull's
    direction from the plane that drives the board (the second polarization is the sideways
    one); this rigid-end string reports the in-plane share, cos(angle) of the force, and the
    release numbers are of the whole pull.
    """

    force_n: float = 5.0
    position: float = 0.35
    width_m: float = 0.02
    slip_s: float = 3.0e-3
    angle_deg: float = 25.0
    speed_m_s: float = 2.0


@dataclass(frozen=True)
class Release:
    """The string's state when the slipping starts (the numbers Chadefaux measured: Dtr, Vtr)."""

    displacement_m: float  # the string's displacement under the contact
    speed_m_s: float  # and its velocity there
    kinetic_share: float  # kinetic / total energy of the string then
    energy_j: float


def release_state(s: HarpString, p: Pluck, m: Modes) -> tuple[np.ndarray, np.ndarray, Release]:
    """The string's modal state (displacement q, velocity v per mode, along the pull) when the
    finger has gone (the end of the slipping phase), and the release's numbers. Exact for the
    linear string: the slipping window is integrated per mode with the exponential integrator
    (the force piecewise constant over 2 us)."""
    x_p = p.position * s.length_m
    sw = m.spread_weights(x_p, p.width_m)  # s_n
    mass = m.modal_mass_kg
    w, sg = m.omega, m.sigma
    wd = m.omega_d
    # the held state: static deflection under the constant force (damping ignored in the
    # statics), moving at the finger's speed: every point at the same rate of its displacement
    q = p.force_n * sw / (mass * w**2)
    phi = m.shape(x_p)
    disp = float(np.sum(q * phi))
    v = q * (p.speed_m_s / disp)
    speed = float(np.sum(v * phi))
    ke = 0.5 * mass * float(np.sum(v * v))
    pe = 0.5 * mass * float(np.sum(w * w * q * q))
    release = Release(disp, speed, ke / (ke + pe), ke + pe)
    # exact step of q'' + 2 sg q' + w^2 q = (F s_n / mass) over h, F constant: the 2x2 transition
    h = 2.0e-6
    n_steps = max(int(round(p.slip_s / h)), 1)
    e = np.exp(-sg * h)
    c, sn = np.cos(wd * h), np.sin(wd * h)
    for i in range(n_steps):
        t_mid = (i + 0.5) * p.slip_s / n_steps
        force = 0.5 * p.force_n * (1.0 + math.cos(math.pi * t_mid / p.slip_s))
        qe = force * sw / (mass * w**2)  # the force's equilibrium
        d = q - qe
        q_new = qe + e * (d * (c + sg / wd * sn) + v / wd * sn)
        v_new = e * (v * (c - sg / wd * sn) - d * (w**2 / wd) * sn)
        q, v = q_new, v_new
    return q, v, release


def pluck(
    s: HarpString,
    p: Pluck = Pluck(),
    seconds: float = 4.0,
    fs: float = 48_000.0,
    modes: Modes | None = None,
    f_max_hz: float = F_MAX_HZ,
) -> tuple[np.ndarray, Release]:
    """The in-plane force on the board's end (N) for ``seconds`` at ``fs``, and the release.

    Exact for the linear string: ``release_state`` then the modes' closed-form free decay.
    """
    m = modes or s.modes(min(f_max_hz, 0.45 * fs))
    q, v, release = release_state(s, p, m)
    sg, wd = m.sigma, m.omega_d
    # the free decay from the release: complex amplitude a_n of q = Re(a e^{(-sg + i wd) t})
    a = q - 1j * (v + sg * q) / wd
    n_out = int(round(seconds * fs))
    t = np.arange(n_out) / fs
    gain = m.bridge_force_gain() * math.cos(math.radians(p.angle_deg))  # the in-plane share
    out = np.zeros(n_out)
    chunk = max(1, int(4_000_000 // max(len(sg), 1)))
    for lo in range(0, n_out, chunk):
        tt = t[lo : lo + chunk]
        z = np.exp(np.outer(-sg + 1j * wd, tt))  # (modes, time)
        out[lo : lo + chunk] = np.real((a * gain) @ z)
    return out, release
