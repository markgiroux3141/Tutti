"""A microphone's entries as a table over incidence: the front and rear entries' pressure per
pascal of the free-field pressure at the capsule's centre, on a grid of frequency x distance x
angle to the capsule's axis, so a room's thousands of arrivals each find theirs by interpolation
(docs/rooms/ROOM_LOOP_PLAN.md R1).

An arrival needs only its angle to the mic's axis and its distance (a point source: proximity);
a plane wave is distance infinity, 1 / r = 0. The grid is linear in angle (2.5 deg) and in 1 / r
(the near field's terms are powers of 1 / (k r)): distances from 0.1 m out. Closer than that is
clamped to 0.1 m (`MIN_DISTANCE_M`).

The tables made here are closed forms:

- `ideal_table(pattern)`: **the clean recording's microphone**, a point with a first-order
  pattern a + (1 - a) cos theta and a flat response: the pressure part a, the pressure-gradient
  part 1 - a. The gradient of a point source's spherical wave is 1 + 1 / (j k r) times a plane
  wave's, so the gradient part carries its proximity effect (`proximity=False`: a plane wave's
  pattern at every distance). Both entries are the mic's output; a take reads the front one.
- `entry_table({"path_m": d})`: two entries d apart on the axis in free field (a point source's
  spherical wave to each, the plane wave's path delay in the limit); with no path a pressure
  capsule, one entry (rear = front).

A real capsule's table (its body's diffraction, by the body-of-revolution BEM) is made in VST
Experiments, where the microphones are fitted (`varimu/mics/bor.py`, cached in its
cache/diffraction/), and comes here as data with the microphone's chain
(docs/port/ORCHESTRA_REPO_PLAN.md OS2): not ported yet.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from tutti.rooms.air import SPEED_OF_SOUND_M_S as C_AIR

THETA_STEP_DEG = 2.5
DISTANCES_M = (0.1, 0.14, 0.2, 0.3, 0.45, 0.7, 1.0, 1.6, 2.5, 4.0, np.inf)
MIN_DISTANCE_M = DISTANCES_M[0]
N_FREQ = 240
F_MIN_HZ = 5.0

# A first-order pattern a + (1 - a) cos theta: its pressure share a (the textbook family, e.g.
# Eargle, The Microphone Book, 2nd ed., ch. 5: the supercardioid (sqrt 3 - 1) / 2, the
# hypercardioid 1 / 4)
PATTERNS = {
    "omni": 1.0,
    "wide_cardioid": 0.7,
    "cardioid": 0.5,
    "supercardioid": (3**0.5 - 1) / 2,
    "hypercardioid": 0.25,
    "figure8": 0.0,
}


@dataclass(frozen=True)
class EntryTable:
    """front / rear: (freqs, inverse distances, angles), complex, per pascal at the centre.
    `f_hz` is a log grid (DC is 1 exactly, `at` adds it); `inv_r` ascending from 0."""

    f_hz: np.ndarray
    theta_rad: np.ndarray
    inv_r: np.ndarray
    front: np.ndarray
    rear: np.ndarray
    kind: str

    def at(self, theta_rad: np.ndarray, distance_m: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """The entries for arrivals (theta, distance), (arrivals, freqs) each on
        `f_grid` (f_hz with 0 Hz first: 1 there): bilinear in angle and 1 / r."""
        th = np.clip(np.atleast_1d(theta_rad), 0.0, np.pi)
        d = np.maximum(np.atleast_1d(distance_m), MIN_DISTANCE_M)
        ir = np.where(np.isinf(d), 0.0, 1.0 / d)
        ia = np.clip(th / self.theta_rad[1], 0, len(self.theta_rad) - 1 - 1e-9)
        a0 = ia.astype(int)
        wa = ia - a0
        b0 = np.clip(np.searchsorted(self.inv_r, ir, side="right") - 1, 0, len(self.inv_r) - 2)
        wb = np.clip((ir - self.inv_r[b0]) / (self.inv_r[b0 + 1] - self.inv_r[b0]), 0, 1)
        out = []
        for t in (self.front, self.rear):
            v = (
                t[:, b0, a0] * ((1 - wa) * (1 - wb))
                + t[:, b0, a0 + 1] * (wa * (1 - wb))
                + t[:, b0 + 1, a0] * ((1 - wa) * wb)
                + t[:, b0 + 1, a0 + 1] * (wa * wb)
            ).T  # (arrivals, freqs)
            out.append(np.hstack([np.ones((len(th), 1), complex), v]))
        return out[0], out[1]

    @property
    def f_grid(self) -> np.ndarray:
        return np.r_[0.0, self.f_hz]


def _grid(fs: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    f = np.unique(np.r_[np.geomspace(F_MIN_HZ, fs / 2, N_FREQ), fs / 2])
    th = np.radians(np.arange(0.0, 180.0 + 1e-9, THETA_STEP_DEG))
    d = np.array(sorted(DISTANCES_M, reverse=True))  # inf first: 1 / r ascending
    return f, th, d


def _path_table(path_m: float, f, th, d) -> tuple[np.ndarray, np.ndarray]:
    """Two entries +-path / 2 on the axis in free field, per pascal at the centre."""
    k = 2 * np.pi * f[:, None, None] / C_AIR
    h = 0.5 * path_m
    out = []
    for z in (h, -h):
        if path_m == 0:
            out.append(np.ones((len(f), len(d), len(th)), complex))
            continue
        rows = []
        for dist in d:
            if np.isinf(dist):
                rows.append(np.exp(1j * k[:, 0, :] * z * np.cos(th)[None, :]))
            else:
                re = np.sqrt(dist**2 + z**2 - 2 * dist * z * np.cos(th))
                rows.append(dist / re[None, :] * np.exp(-1j * k[:, 0, :] * (re - dist)[None, :]))
        out.append(np.stack(rows, axis=1))
    return out[0], out[1]


def entry_table(geometry: dict, fs: float) -> EntryTable:
    """The table for a capsule's geometry in closed form (the module docstring) up to fs / 2:
    `{"path_m": d}` or `{}` (a pressure capsule)."""
    f, th, d = _grid(fs)
    inv_r = np.where(np.isinf(d), 0.0, 1.0 / d)
    if "body" in geometry or "sphere_radius_m" in geometry:
        raise ValueError(
            "a capsule on its body needs its table from VST Experiments (the BEM isn't ported)"
        )
    path_m = float(geometry.get("path_m", 0.0) or 0.0)
    front, rear = _path_table(path_m, f, th, d)
    return EntryTable(f, th, inv_r, front, rear, f"path {path_m}" if path_m else "pressure")


def ideal_table(pattern: str | float, fs: float, proximity: bool = True) -> EntryTable:
    """The clean recording's microphone (the module docstring): `pattern` one of `PATTERNS` or
    the pressure share a itself, 0 (a figure-8) to 1 (an omni)."""
    a = float(PATTERNS[pattern]) if isinstance(pattern, str) else float(pattern)
    if not 0.0 <= a <= 1.0:
        raise ValueError(f"pattern {pattern!r}: a pressure share 0..1 or one of {list(PATTERNS)}")
    f, th, d = _grid(fs)
    inv_r = np.where(np.isinf(d), 0.0, 1.0 / d)
    grad = np.ones((len(f), len(d)), complex)
    if proximity and a < 1.0:
        k = 2 * np.pi * f[:, None] / C_AIR
        grad = 1.0 + inv_r[None, :] / (1j * k)  # a point source's gradient over a plane wave's
    e = a + (1.0 - a) * grad[:, :, None] * np.cos(th)[None, None, :]
    return EntryTable(f, th, inv_r, e, e, f"ideal {a:g}{'' if proximity else ' plane'}")
