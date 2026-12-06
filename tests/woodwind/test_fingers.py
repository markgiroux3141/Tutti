"""The covers' soft landing (tutti/woodwind/fingers.py): the hole areas' corners rounded, held
fingerings untouched, and the clarinet's closings without a click."""

from __future__ import annotations

import numpy as np
from scipy import signal

from tutti.woodwind import air, fingers
from tutti.woodwind import clarinet as cl

FS = air.FS_SIM


def test_a_held_fingering_is_untouched_bit_for_bit():
    area = np.tile(np.array([0.0, 2e-5, 5e-5]), (1000, 1))
    assert np.array_equal(fingers.soft_landing(area), area)
    assert np.array_equal(fingers.soft_landing(area[:, :1] * 0 + 3e-5), area[:, :1] * 0 + 3e-5)


def test_a_closing_seals_smoothly_without_overshoot():
    n, a0 = 4000, 5e-5
    raw = np.full(n, a0)
    i0, ramp = 1000, int(1e-3 * FS)  # today's closing: the area falls in about 1 ms
    raw[i0 : i0 + ramp] = np.linspace(a0, 0.0, ramp)
    raw[i0 + ramp :] = 0.0
    out = fingers.soft_landing(raw[:, None])[:, 0]
    assert np.all(out >= 0.0) and np.all(out <= a0)
    assert np.all(np.diff(out) <= 1e-18)  # monotone: no overshoot, no bounce
    # sealed within 7 tau of the ramp's end (critically damped: 8 e^-7 < 1 %)
    assert out[i0 + ramp + int(7 * fingers.SEAL_S * FS)] < 0.01 * a0
    # the corner rounded: the steepest change of slope is several times smaller
    assert np.abs(np.diff(out, 2)).max() < 0.2 * np.abs(np.diff(raw, 2)).max()


def test_zero_seal_time_returns_the_input():
    area = np.linspace(5e-5, 0.0, 100)[:, None]
    assert np.array_equal(fingers.soft_landing(area, 0.0), area)


def _clicks(x: np.ndarray, after_s: float = 0.25) -> list[float]:
    """6-16 kHz events >= 15 dB over the local median (2 ms windows, 1 ms hop)."""
    sos = signal.butter(6, [6000, 16000], btype="band", fs=FS, output="sos")
    y = signal.sosfiltfilt(sos, x)
    win, hop = int(0.002 * FS), int(0.001 * FS)
    n = (len(y) - win) // hop
    e = np.array([np.mean(y[i * hop : i * hop + win] ** 2) for i in range(n)])
    db = 10 * np.log10(e + 1e-30)
    exc = db - signal.medfilt(db, 101)
    exc[: int(after_s * 1000)] = -99
    pk, _ = signal.find_peaks(exc, height=15, distance=20)
    return list(pk / 1000)


SLUR_S = 0.28


def _slur(notes: list[int], vel: float) -> tuple[list, float]:
    ev = air.legato_phrase([(m, SLUR_S) for m in notes], start_s=0.1, vel=vel)
    return ev, 0.1 + SLUR_S * len(notes) + 0.3


def test_the_clarinets_closings_dont_click():
    """A chalumeau slur up and down: before the soft landing every closing (the way down)
    clicked +17 to +25 dB; the openings never did."""
    ev, secs = _slur([55, 57, 59, 60, 62, 64, 62, 60, 59, 57, 55], 0.6)
    geo = cl.tune(verbose=False)
    ctl = cl.perform(ev, secs, seed=1)
    assert _clicks(cl.simulate(geo, ctl)["radiated"]) == []
    raw = cl.perform(ev, secs, seed=1)
    raw.hole_area_m2 = air.hole_area(raw.hole_h_m, np.asarray(cl.HOLE_B))  # the hard landing
    assert len(_clicks(cl.simulate(geo, raw)["radiated"])) >= 3
