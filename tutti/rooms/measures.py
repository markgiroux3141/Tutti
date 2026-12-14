"""A room's measures from a response, as a hall is measured (ISO 3382-1): per octave band the
reverberation time T30 and the early decay time EDT (Schroeder's backward integration, a line
fitted over -5..-35 dB and 0..-10 dB, as seconds per 60 dB), the clarity C80 (the energy before
80 ms over the energy after, dB) and the centre time. What a published figure for a real room
is compared with (`config/rooms/scoring_stage.yaml`).

The response is an omnidirectional microphone's of an omnidirectional source.
"""

from __future__ import annotations

import numpy as np

from tutti.rooms.air import BANDS_HZ


def _band(h: np.ndarray, fs: float, f_hz: float) -> np.ndarray:
    """`h` through the octave band at `f_hz` (zero phase: the decay's shape is kept)."""
    from scipy import signal

    lo, hi = f_hz / np.sqrt(2), min(f_hz * np.sqrt(2), 0.49 * fs)
    sos = signal.butter(4, [lo, hi], btype="bandpass", fs=fs, output="sos")
    return signal.sosfiltfilt(sos, h)


def _slope_s(t: np.ndarray, level_db: np.ndarray, top: float, bottom: float) -> float:
    """Seconds per 60 dB of the line through the decay between `top` and `bottom` dB."""
    sel = (level_db <= top) & (level_db >= bottom)
    if sel.sum() < 8:
        return float("nan")
    slope = np.polyfit(t[sel], level_db[sel], 1)[0]
    return float(-60.0 / slope) if slope < 0 else float("nan")


def measures(h: np.ndarray, fs: float, bands_hz=BANDS_HZ) -> dict:
    """Per band of `bands_hz`: T30, EDT (s), C80 (dB), the centre time (s); and the direct
    sound's arrival (s). The response's own end is cut where its decay meets the last tenth's
    level (a response cut short would bend the integral)."""
    h = np.asarray(h, float)
    t0 = int(np.argmax(np.abs(h) >= 0.1 * np.max(np.abs(h))))  # the direct sound
    out = {"bands_hz": list(bands_hz), "direct_s": t0 / fs, "t30_s": [], "edt_s": []}
    out.update({"c80_db": [], "centre_s": []})
    for f in bands_hz:
        e = _band(h, fs, f)[t0:] ** 2
        t = np.arange(len(e)) / fs
        sch = np.cumsum(e[::-1])[::-1]
        level = 10 * np.log10(np.maximum(sch / sch[0], 1e-30))
        out["t30_s"].append(_slope_s(t, level, -5.0, -35.0))
        out["edt_s"].append(_slope_s(t, level, 0.0, -10.0))
        k = int(0.08 * fs)
        out["c80_db"].append(float(10 * np.log10(e[:k].sum() / max(e[k:].sum(), 1e-30))))
        out["centre_s"].append(float((t * e).sum() / e.sum()))
    return out
