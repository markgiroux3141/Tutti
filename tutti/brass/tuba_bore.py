"""The tuba's bore refitted with the bell by boundary elements as its end (docs/brass/TUBA_PLAN.md
"T2: the bore refitted on the solved bell").

The first tuba's bore (``tuba.fit_bore``, frozen in config/brass/tuba_bore.json) was fitted to
the BE994's measured input impedance with ``impedance.py``'s 1D end (an L || R at the rim). With
the bell solved by boundary elements as the end (``tuba_radiation``) its 12 resonances are 20.5 c
rms from the measured, not 12.4: each falls more as the frequency rises (-0.3 c at the pedal to
-28 c at the 12th), the real bell's longer end, which the 1D fit had absorbed into the bore's
shape. The user's call (2026-12-16, on the recommendation): refit the bore before the bell, with
the bell held as solved.

The family (``Bore``):

- **held**: the mouthpiece (``tuba.py``'s, T1), the valve bore, and **the bell**: the first fit's
  last ``BELL_M`` of tube (from r = 62 mm to the 483 mm rim, as frozen in the config), which
  holds the boundary elements' cut (0.48 m in) and the tail behind it, so every candidate plays
  the one solved bell;
- **fitted**, as ``tuba.fit_bore`` fits them: the leadpipe's length (a cone from the backbore's
  exit to the valve bore), the valve section's (a cylinder at the valve bore, the four valves at
  ``tuba.VALVE_OFFSETS_M`` in it), and the expanding branch from the valve bore to the bell: its
  length and its radius at ``KNOT_Y`` (a monotone cubic in log radius, ``tuba.branch_radius``'s
  form, through the bell's first points so the slope runs on into it);
- **the objective**: ``tuba._bore_err``'s (the 12 resonances' rms cents, the pedal included,
  root-sum-squared with valves 1 and 4's spread over resonances 2-6), every impedance with the
  solved bell as the end.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator

from tutti.brass import horn_radiation as hr
from tutti.brass import radiation, tuba
from tutti.brass import tuba_radiation as tr
from tutti.brass.brass import Horn, Profile, Valve

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config" / "brass" / "tuba_bore_bem.json"

BELL_M = 0.75  # the bell held as solved: the cut 0.48 m in, its tail 0.15 m behind, a margin
KNOT_Y = (0.3, 0.55, 0.75, 0.9)  # the branch's knots before the bell (fractions of its length)
SAMPLES = 101  # the branch before the bell, sampled
F_BEM = np.arange(10.0, 600.1, 10.0)  # the bell's solution for the impedance, splined between


def first_bell() -> tuple[tuple[float, float], ...]:
    """The first fit's last ``BELL_M`` of bore as (s from the bell's start, r) points: a point
    interpolated at the start, then the profile's own points."""
    from tutti.brass import tuba_lab

    h = tuba_lab.tube().horn().main
    x, r = np.array(h.x_m), np.array(h.r_m)
    x0 = x[-1] - BELL_M
    keep = x > x0 + 1e-6
    pts = [(0.0, float(np.interp(x0, x, r)))]
    pts += [(float(a - x0), float(b)) for a, b in zip(x[keep], r[keep], strict=True)]
    return tuple(pts)


@dataclass(frozen=True)
class Bore:
    """The fitted part (see the module's docstring); ``bell`` the held part."""

    branch_m: float
    knots_r_m: tuple[float, ...]
    leadpipe_m: float
    valve_section_m: float
    bell: tuple[tuple[float, float], ...]

    @property
    def valve_section_at_m(self) -> float:
        return tuba.MOUTHPIECE_M + self.leadpipe_m

    def branch_radius(self, y: np.ndarray) -> np.ndarray:
        """The branch's radius at fractions y of its length, through the bell's first points
        (so the slope at the join is the bell's)."""
        s = np.array([p[0] for p in self.bell[1:3]])
        ky = np.r_[0.0, KNOT_Y, 1.0, 1.0 + s / self.branch_m]
        kr = np.log([tuba.BORE_R_M, *self.knots_r_m, self.bell[0][1], self.bell[1][1],
                     self.bell[2][1]])  # fmt: skip
        return np.exp(PchipInterpolator(ky, kr)(y))

    def profile(self, slide_m: float = 0.0) -> Profile:
        """The main bore from the cup's rim to the bell's (``tuba.main_profile``'s layout)."""
        xs = [0.0, 0.001, tuba.CUP_DEPTH_M, tuba.CUP_DEPTH_M + tuba.THROAT_LEN_M,
              tuba.MOUTHPIECE_M]  # fmt: skip
        rs = [tuba.CUP_R_M, tuba.CUP_R_M, tuba.THROAT_R_M, tuba.THROAT_R_M, tuba.SHANK_R_M]
        x = self.valve_section_at_m
        xs.append(x)
        rs.append(tuba.BORE_R_M)
        x += self.valve_section_m + 2 * slide_m
        y = np.linspace(0.0, 1.0, SAMPLES)
        xs += [x + float(v) * self.branch_m for v in y]
        rs += [float(v) for v in self.branch_radius(y)]
        x += self.branch_m
        xs += [x + s for s, _ in self.bell[1:]]
        rs += [r for _, r in self.bell[1:]]
        return Profile(tuple(xs), tuple(rs))

    def ok(self) -> bool:
        """The radii rise from the valve bore through the knots to the bell."""
        return bool(np.all(np.diff([tuba.BORE_R_M, *self.knots_r_m, self.bell[0][1]]) > 0))


@dataclass(frozen=True)
class Tube:
    """The instrument's tube on the refitted bore: ``tuba.Geometry``'s ``horn()`` for the bench
    (the four plain valves at ``tuba.VALVE_OFFSETS_M``, loops at the valve bore)."""

    bore: Bore
    loops_m: tuple[float, ...]
    slide_m: float = 0.0

    def horn(self) -> Horn:
        return horn_of(self.bore, self.loops_m, self.slide_m)


def horn_of(b: Bore, loops_m: tuple[float, ...], slide_m: float = 0.0) -> Horn:
    at = b.valve_section_at_m + 2 * slide_m
    valves = tuple(
        Valve(f"valve {k + 1}", at + a, at + c,
              Profile((0.0, loops_m[k]), (tuba.BORE_R_M, tuba.BORE_R_M)), tuba.BORE_R_M)
        for k, (a, c) in enumerate(tuba.VALVE_OFFSETS_M)
    )  # fmt: skip
    return Horn(b.profile(slide_m), valves)


# --- the input impedance with the solved bell as the end ------------------------------------

_R: dict = {}


def rad_of(horn: Horn) -> tr.TubaRadiation:
    return tr.TubaRadiation(profile=tuple(zip(horn.main.x_m, horn.main.r_m, strict=True)))


def bell_solution(rad: tr.TubaRadiation, workers: int = 3) -> dict:
    """The bell's solution on ``F_BEM`` (one per body: cached in the process too)."""
    key = rad.body_obj().key()
    if key not in _R:
        _R[key] = tr.bem(rad, F_BEM, workers=workers)
    return _R[key]


def z_in(horn: Horn, valves: np.ndarray, f: np.ndarray, workers: int = 3) -> np.ndarray:
    """The input impedance (Pa s / m^3) with the pistons at ``valves`` and the solved bell as
    the end (its admittance at the cut splined over ``F_BEM``), through the tuba's engine."""
    rad = rad_of(horn)
    r = bell_solution(rad, workers)
    f_b, y, _m, hc, net = hr.end_admittance(rad, horn, r)
    re, im = CubicSpline(f_b, y.real), CubicSpline(f_b, y.imag)
    with tuba.engine():
        z, _ = radiation.horn_response(hc, np.asarray(valves, float), f, net,
                                       lambda ff: re(ff) + 1j * im(ff))  # fmt: skip
    return z


def resonances(horn: Horn, valves: np.ndarray, f: np.ndarray) -> np.ndarray:
    from tutti.brass import impedance

    return impedance.resonances_hz(f, z_in(horn, valves, f))


MEASURED_HZ = np.r_[tuba.measured_pedal_hz(), tuba.measured_resonances()]


def resonance_cents(b: Bore) -> np.ndarray:
    """Each measured resonance, the pedal first, against the model's in order (cents, model re
    measured; ``tuba.resonance_cents`` with the solved bell)."""
    horn = horn_of(b, tuba.loop_guess())
    f = np.arange(20.0, MEASURED_HZ[-1] * 1.12, 1.0)
    mod = resonances(horn, np.zeros(tuba.N_VALVES), f)
    n = min(MEASURED_HZ.size, mod.size)
    out = np.full(MEASURED_HZ.size, np.nan)
    out[:n] = 1200 * np.log2(mod[:n] / MEASURED_HZ[:n])
    return out


def valve_shifts(b: Bore) -> np.ndarray:
    """``tuba.valve_shifts`` with the solved bell: valves 1 and 4's shift of resonances 2-6."""
    horn = horn_of(b, tuba.loop_guess())
    f = np.arange(15.0, 260.0, 1.0)
    r0 = resonances(horn, np.zeros(tuba.N_VALVES), f)
    rows = []
    for k in tuba.SPREAD_VALVES:
        v = np.zeros(tuba.N_VALVES)
        v[k] = 1.0
        r1 = resonances(horn, v, f)
        stop = tuba.SPREAD_RESONANCES.stop
        n = min(r0.size, r1.size, stop)
        sh = np.full(stop, np.nan)
        sh[:n] = 1200 * np.log2(r1[:n] / r0[:n])
        rows.append(sh[tuba.SPREAD_RESONANCES])
    return np.array(rows)


def valve_spread_cents(b: Bore) -> float:
    sh = valve_shifts(b)
    return float(np.sqrt(np.mean(np.nan_to_num(np.std(sh, axis=1), nan=300.0) ** 2)))


def error(b: Bore) -> float:
    """``tuba._bore_err`` with the solved bell: sqrt(mean cents^2 + spread^2); 1000 for a bore
    whose radii don't rise."""
    if not b.ok():
        return 1e3
    c = resonance_cents(b)
    return float(np.sqrt(np.mean(np.nan_to_num(c, nan=300.0) ** 2) + valve_spread_cents(b) ** 2))


# --- the frozen result -------------------------------------------------------------------------


def frozen() -> Tube:
    """The refitted tube as frozen in config/brass/tuba_bore_bem.json."""
    d = json.loads(CONFIG.read_text(encoding="utf-8"))
    b = d["bore"]
    bore = Bore(b["branch_m"], tuple(b["knots_r_m"]), b["leadpipe_m"], b["valve_section_m"],
                tuple(tuple(p) for p in b["bell"]))  # fmt: skip
    return Tube(bore, tuple(d["loops_m"]))


__all__ = ["BELL_M", "Bore", "CONFIG", "F_BEM", "KNOT_Y", "MEASURED_HZ", "Tube", "error",
           "first_bell", "frozen", "horn_of", "resonance_cents", "resonances", "rad_of",
           "valve_shifts", "valve_spread_cents", "z_in"]  # fmt: skip
