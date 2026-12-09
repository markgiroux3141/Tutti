"""The partials' phases (docs/fable/CELLO_TONE_FABLE.md "The buzz"): are the model's upper partials
lined up in phase where a real cello's are not? No renders.

``coherence``: a note's partials n f0 have phases phi_n. Their second difference
phi_(n+1) - 2 phi_n + phi_(n-1) doesn't depend on where the frame starts or on a small error in
f0. For a pulse-like wave (a sawtooth through a smooth filter) it is near 0 for every n; for
partials that passed a body whose response turns the phase by more than a little between
neighbouring partials it is spread over the circle. R = |mean exp(i second difference)| over the
partials of a band and the frames: 1 lined up, 0 scattered.

``scramble``: an all-pass test filter (every level kept, the phases turned at random on the
scale of ``tau_s``: the phase of a decaying noise burst's spectrum; seeded). design: a test of
what the phases alone do to the ear's roughness, not a model of anything.

    PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/fable_cello_phase.py [--audio]

-> stdout; with --audio reports/strings/cello/fable/<note>_8_model_scrambled.wav and
<note>_9_model_as_iowa_scrambled.wav (after fable_cello_listen.py)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
CACHE = ROOT / "cache" / "strings" / "cello" / "fable"
OUT = ROOT / "reports" / "strings" / "cello" / "fable"
BANDS = ((500, 1000), (1000, 2000), (2000, 4000), (4000, 8000))
NOTES9 = ((0, 36), (0, 45), (1, 43), (1, 52), (2, 50), (2, 57), (2, 59), (3, 57), (3, 64))
TAU_S = 0.010


def partials(x: np.ndarray, fs: float, f0: float, periods: int = 12) -> tuple[np.ndarray, float]:
    """Complex amplitudes [frame, n] of the partials n f0 to 8 kHz, f0 refined per frame."""
    n = int(round(periods * fs / f0))
    w = np.hanning(n)
    t = np.arange(n) / fs
    nmax = int(min(8000.0, 0.45 * fs) / f0)
    rows = []
    for a in range(0, x.size - n, n // 2):
        seg = x[a : a + n] * w

        def amps(g: float, seg: np.ndarray = seg) -> np.ndarray:
            k = np.arange(1, nmax + 1)[:, None]
            return np.exp(-2j * np.pi * k * g * t[None, :]) @ seg

        g = max(
            (f0 * 2 ** (c / 1200) for c in np.arange(-30, 31, 2)),
            key=lambda g: float(np.sum(np.abs(amps(g)[:20]) ** 2)),
        )
        rows.append(amps(g))
        f0 = g
    return np.array(rows), f0


def coherence(x: np.ndarray, fs: float, f0: float) -> dict:
    import fable_cello_ear as ear

    x = ear.steady(np.asarray(x, dtype=float), fs)
    c, f0 = partials(x - x.mean(), fs, f0)
    ph = np.angle(c)
    d2 = ph[:, 2:] - 2 * ph[:, 1:-1] + ph[:, :-2]
    fn = np.arange(2, c.shape[1]) * f0  # the middle partial of each triple
    amp = np.abs(c)
    # triples whose three partials stand clear of the floor (20 dB under the band's strongest)
    out = {}
    for lo, hi in BANDS:
        sel = (fn >= lo) & (fn < hi)
        if sel.sum() < 3:
            continue
        a3 = np.minimum(np.minimum(amp[:, :-2], amp[:, 1:-1]), amp[:, 2:])[:, sel]
        ok = a3 > 0.1 * amp[:, 1:-1][:, sel].max()
        if ok.sum() < 6:
            continue
        out[f"R_{lo}"] = round(float(np.abs(np.mean(np.exp(1j * d2[:, sel][ok])))), 2)
    return out


def scramble(x: np.ndarray, fs: float, seed: int = 7, tau_s: float = TAU_S) -> np.ndarray:
    from tutti.core import common

    g = common.rng(seed, "fable cello phase scramble")
    n = int(2 ** np.ceil(np.log2(x.size + fs)))
    m = int(8 * tau_s * fs)
    h = g.standard_normal(m) * np.exp(-np.arange(m) / (tau_s * fs))
    spec = np.fft.rfft(h, n)
    return np.fft.irfft(np.fft.rfft(x, n) * spec / np.maximum(np.abs(spec), 1e-12), n)[: x.size]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--audio", action="store_true")
    a = ap.parse_args()
    import fable_cello_ear as ear

    from tutti.strings.violin import cello_reference as cr

    held = cr.held_notes("mf")
    keys = [f"R_{lo}" for lo, _ in BANDS] + ["rough_db"]
    print("note   who        " + "  ".join(f"{k:>8s}" for k in keys))
    table = {}
    for s, m in NOTES9:
        f0 = 440 * 2 ** ((m - 69) / 12)
        key = f"{'CGDA'[s]}{m}"
        x0 = np.load(CACHE / f"v0_{key}.npy").astype(float)
        who = {
            "iowa": (held[(s, m)], 44100.0),
            "model": (x0, 48000.0),
            "scrambled": (scramble(x0, 48000.0), 48000.0),
        }
        for name, (x, fs) in who.items():
            r = coherence(x, fs, f0)
            xs = ear.steady(np.asarray(x, dtype=float), fs)
            r["rough_db"] = round(ear.rough_db(xs - xs.mean(), fs), 1)
            table.setdefault(name, []).append([r.get(k, np.nan) for k in keys])
            print(
                f"{key:6s} {name:10s} " + "  ".join(f"{r.get(k, float('nan')):8.2f}" for k in keys)
            )
    for name, rows in table.items():
        print(
            f"median {name:10s} "
            + "  ".join(f"{v:8.2f}" for v in np.nanmedian(np.array(rows), axis=0))
        )
    if a.audio:
        import fable_cello_listen as li

        for note in li.NOTES:
            for src, dst in (
                ("2_model", "8_model_scrambled"),
                ("4_model_as_iowa", "9_model_as_iowa_scrambled"),
            ):
                x, fs = sf.read(OUT / f"{note}_{src}.wav")
                # the burst's tail rings past the note's faded end: the middle is kept
                y = scramble(np.pad(x, (int(0.1 * fs),) * 2, mode="reflect"), float(fs))
                li.write(f"{note}_{dst}", y[int(0.1 * fs) : int(0.1 * fs) + x.size])
                print(f"{note}_{dst}")
        _ = signal  # (scipy is used by the imported helpers)


if __name__ == "__main__":
    main()
