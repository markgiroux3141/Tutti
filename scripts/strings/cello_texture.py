"""The cello's texture against Iowa's (docs/strings/CELLO_PLAN.md "Smoothness"): is it smooth?

The slip counter (one slip a period = Helmholtz) passed notes the ear heard as scratchy, so the
sound itself is measured:

- ``notes``: the tone set's held notes (``cello_tone.py render``'s cache, the natural player) and
  Iowa's same notes: the share of energy between the harmonics (60 Hz-6 kHz; the pitch by a harmonic
  comb near the note's; the mask +-max(4 % f0, 1.2 % k f0, 1.5 bins)), and the share above 2 kHz.
  Iowa's: median 0.23 / 0.08 / 0.35 % at pp / mf / ff, all under ~1 %;
- ``wavs``: WAVs as heard (the phrases): per 40 ms frame the normalized autocorrelation at its
  best period (60-700 Hz), frames within 30 dB of the loudest; the share of frames under 0.95
  (Iowa's held notes ~5 %).

    uv run python scripts/strings/cello_texture.py notes
    uv run python scripts/strings/cello_texture.py wavs reports/strings/cello/listen
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))


def comb_f0(f: np.ndarray, p: np.ndarray, f0: float) -> float:
    """The pitch within 60 cents of ``f0`` whose harmonics (to 3 kHz) hold the most power."""
    df = f[1] - f[0]

    def energy(g: float) -> float:
        ks = np.arange(1, int(3000 / g) + 1)
        return float(p[np.clip(np.round(ks * g / df).astype(int), 0, f.size - 1)].sum())

    return max((f0 * 2 ** (c / 1200) for c in np.arange(-60, 60.5, 2)), key=energy)


def texture(f: np.ndarray, p: np.ndarray, f0: float) -> tuple[float, float]:
    """(the share between the harmonics, the share above 2 kHz in dB) of a power spectrum."""
    f0 = comb_f0(f, p, f0)
    df = f[1] - f[0]
    band = (f > 60) & (f < 6000)
    k = np.maximum(np.round(f / f0), 1)
    width = np.maximum(np.maximum(0.04 * f0, 0.012 * k * f0), 1.5 * df)
    harm = np.abs(f - k * f0) < width
    off = float(p[band & ~harm].sum() / p[band].sum())
    wide = (f > 60) & (f < 16000)
    hi = float(10 * np.log10(p[(f > 2000) & (f < 16000)].sum() / p[wide].sum()))
    return off, hi


def notes() -> None:
    import cello_tone as ct

    from tutti.strings.violin import cello_reference as cr
    from tutti.strings.violin import engine as en

    model = json.loads((ct.CACHE / f"tone_notes_{ct._key()}.json").read_text(encoding="utf-8"))
    for dyn in ("pp", "mf", "ff"):
        rows = []
        for (s, m), x in sorted(cr.held_notes(dyn).items()):
            key = f"{dyn}:{s}:{m}"
            if key not in model:
                continue
            f0 = 440 * 2 ** ((m - 69) / 12)
            fi, pi = signal.welch(x, 44100.0, nperseg=min(ct.NPER, x.size))
            pm = np.asarray(model[key]["radiated_psd"], dtype=float)
            fm = np.fft.rfftfreq(ct.NPER, 1 / en.FS_SIM)[: pm.size]
            rows.append((s, texture(fi, pi, f0), texture(fm, pm, f0)))
        io = np.array([r[1] for r in rows])
        mo = np.array([r[2] for r in rows])
        print(
            f"{dyn} ({len(rows)} notes): between the harmonics, median [p90] Iowa "
            f"{100 * np.median(io[:, 0]):.2f} [{100 * np.percentile(io[:, 0], 90):.2f}] %, model "
            f"{100 * np.median(mo[:, 0]):.2f} [{100 * np.percentile(mo[:, 0], 90):.2f}] %; "
            "above 2 kHz "
            f"Iowa {np.median(io[:, 1]):.1f} dB, model {np.median(mo[:, 1]):.1f} dB"
        )
        for s in range(4):
            sel = [r for r in rows if r[0] == s]
            if sel:
                print(
                    f"   {'CGDA'[s]}: Iowa {100 * np.median([r[1][0] for r in sel]):.2f} %, model "
                    f"{100 * np.median([r[2][0] for r in sel]):.2f} %"
                )


def periodicity(x: np.ndarray, fs: float) -> np.ndarray:
    """Per 40 ms frame (within 30 dB of the loudest) the best normalized autocorrelation over
    periods of 60-700 Hz."""
    step = max(1, int(fs // 16000))
    x, fs = x[::step], fs / step
    n, lo, hi = int(0.04 * fs), int(fs / 700), int(fs / 60)
    starts = range(0, x.size - n - hi, n)
    rms = np.array([np.sqrt(np.mean(x[i : i + n] ** 2)) for i in starts])
    out = []
    for i, e in zip(starts, rms, strict=True):
        if e < rms.max() * 10 ** (-30 / 20):
            continue
        a = x[i : i + n]
        out.append(
            max(
                float(
                    a
                    @ x[i + lag : i + lag + n]
                    / np.sqrt(
                        (a @ a) * (x[i + lag : i + lag + n] @ x[i + lag : i + lag + n]) + 1e-30
                    )
                )
                for lag in range(lo, hi)
            )
        )
    return np.array(out)


def wavs(paths: list[str]) -> None:
    from tutti.strings.violin import cello_reference as cr

    for dyn in ("pp", "mf", "ff"):
        held = cr.held_notes(dyn)
        r = periodicity(np.concatenate([x[:44100] for x in held.values()]), 44100.0)
        print(
            f"Iowa {dyn} held ({len(held)}): median {np.median(r):.3f}, "
            f"under 0.95 {100 * np.mean(r < 0.95):.1f} %"
        )
    for arg in paths:
        p = Path(arg)
        for f in sorted(p.glob("*.wav")) if p.is_dir() else [p]:
            if f.name.endswith("_plate.wav"):
                continue
            x, fs = sf.read(f)
            r = periodicity(x.mean(axis=1) if x.ndim > 1 else x, fs)
            print(
                f"{f.name}: median {np.median(r):.3f}, p10 {np.percentile(r, 10):.3f}, "
                f"under 0.95 {100 * np.mean(r < 0.95):.1f} %"
            )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("notes", "wavs"))
    ap.add_argument("paths", nargs="*")
    a = ap.parse_args()
    notes() if a.what == "notes" else wavs(a.paths)


if __name__ == "__main__":
    main()
