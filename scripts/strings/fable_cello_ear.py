"""What the ear may hear that the floor between the harmonics misses
(docs/fable/CELLO_TONE_FABLE.md "The ear and the measure"): several measures of one held note, the
same on the model's WAVs and Iowa's, run on the A / B folders the user judged by ear (rosin_ab,
texture_ab, bowplace_ab). A measure worth keeping must order the files as the user did (less rosin
smoother, 43 mm smoother than 90 mm, Iowa smoother than all of them).

    PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/fable_cello_ear.py [--json out.json]

Measures (``measure``), all on the steady part of the note:
- ``off_pct``: cello_texture's share of energy between the harmonics, 60 Hz-6 kHz, of the total;
- ``nhr_<band>``: per band, the noise in the middle of the gaps between the harmonics (the mean
  density there times the band's width) over the harmonics' energy in the same band, dB: the
  noise against the partials it sits among, not against the fundamental;
- ``lev_<band>``: the band's share of the 60 Hz-16 kHz energy, dB (the brightness, per band);
- ``flut_<band>``: the band's envelope (Hilbert), 4-25 Hz, rms over its mean, %: how unsteady the
  partials' loudness is at the rates heard as flutter;
- ``cents_sd``: the pitch's sd (60 ms frames, detrended); ``jitter_pct``: the fundamental's
  cycle-to-cycle period change, mean |dP| / P.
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
REP = ROOT / "reports" / "strings" / "cello"
BANDS = (
    (60, 200),
    (200, 500),
    (500, 1000),
    (1000, 2000),
    (2000, 4000),
    (4000, 8000),
    (8000, 14000),
)
NOTE_HZ = {
    "a2_sulC": 110.0,
    "e3_sulG": 164.81,
    "b3_sulD": 246.94,
    "open_d": 146.83,
    "open_a": 220.0,
    "open_c": 65.41,
}


def comb_f0(f: np.ndarray, p: np.ndarray, f0: float) -> float:
    df = f[1] - f[0]

    def energy(g: float) -> float:
        ks = np.arange(1, int(3000 / g) + 1)
        return float(p[np.clip(np.round(ks * g / df).astype(int), 0, f.size - 1)].sum())

    return max((f0 * 2 ** (c / 1200) for c in np.arange(-60, 60.5, 1)), key=energy)


def steady(x: np.ndarray, fs: float) -> np.ndarray:
    """The steady part: within 6 dB of the loudest 50 ms frame's level, the longest such run, less
    0.1 s at each end (the model's notes carry their attack and release; Iowa's are cut)."""
    n = int(0.05 * fs)
    rms = np.array([np.sqrt(np.mean(x[i : i + n] ** 2)) for i in range(0, x.size - n, n)])
    ok = rms > 0.5 * np.median(rms[rms > 0.3 * rms.max()])
    best, cur, start = (0, 0), 0, 0
    for i, v in enumerate(np.append(ok, False)):
        if v:
            if cur == 0:
                start = i
            cur += 1
        else:
            if cur > best[1] - best[0]:
                best = (start, start + cur)
            cur = 0
    a, b = best[0] * n + int(0.1 * fs), best[1] * n - int(0.1 * fs)
    return x[a:b] if b - a > int(0.4 * fs) else x


def pitch_track(x: np.ndarray, fs: float, f0: float) -> np.ndarray:
    """Cents re ``f0`` per 60 ms frame (10 ms hop), by the autocorrelation's peak near 1 / f0."""
    step = max(1, int(fs // 24000))
    y = signal.decimate(x, step) if step > 1 else x
    fsd = fs / step
    n, hop = int(0.06 * fsd), int(0.01 * fsd)
    lo, hi = int(fsd / (f0 * 1.06)), int(fsd / (f0 / 1.06)) + 2
    out = []
    for i in range(0, y.size - n - hi, hop):
        a = y[i : i + n]
        r = np.array([a @ y[i + lag : i + lag + n] for lag in range(lo - 1, hi + 1)])
        j = int(np.argmax(r[1:-1])) + 1
        den = r[j - 1] - 2 * r[j] + r[j + 1]
        d = 0.5 * (r[j - 1] - r[j + 1]) / den if den != 0 else 0.0
        out.append(1200 * np.log2(fsd / (lo - 1 + j + d) / f0))
    return np.array(out)


def jitter(x: np.ndarray, fs: float, f0: float) -> float:
    sos = signal.butter(2, (0.6 * f0, 1.6 * f0), "bandpass", fs=fs, output="sos")
    y = signal.sosfiltfilt(sos, x)
    i = np.flatnonzero((y[:-1] < 0) & (y[1:] >= 0))
    t = i + y[i] / (y[i] - y[i + 1])
    p = np.diff(t)
    p = p[np.abs(p / np.median(p) - 1) < 0.2]
    return float(100 * np.mean(np.abs(np.diff(p))) / np.mean(p))


def rough_db(x: np.ndarray, fs: float) -> float:
    """A roughness proxy: the power of the envelopes' beating at 30-150 Hz inside the third-octave
    bands from 500 Hz to 8 kHz, over the note's power, dB. The ear hears partials it cannot
    resolve (several in one critical band) as one tone beating at their spacing, roughest near
    70 Hz (provisional: model knowledge, Zwicker & Fastl's roughness): a low note's upper
    partials, and noise between them. A proxy, not a calibrated roughness (no loudness model)."""
    mod = signal.butter(2, (30.0, 150.0), "bandpass", fs=fs, output="sos")
    e = int(0.1 * fs)
    tot = 0.0
    for c in 1000 * 2.0 ** (np.arange(-3, 10) / 3):
        lo, hi = c / 2 ** (1 / 6), c * 2 ** (1 / 6)
        if hi >= 0.45 * fs:
            continue
        sos = signal.butter(3, (lo, hi), "bandpass", fs=fs, output="sos")
        env = np.abs(signal.hilbert(signal.sosfiltfilt(sos, x)))
        tot += float(np.mean(signal.sosfiltfilt(mod, env)[e:-e] ** 2))
    return 10 * float(np.log10(max(tot, 1e-30) / np.mean(x[e:-e] ** 2)))


def measure(x: np.ndarray, fs: float, f0_nominal: float) -> dict:
    x = steady(np.asarray(x, dtype=float), fs)
    x = x - x.mean()
    nper = int(min(1 << 15, 2 ** np.floor(np.log2(x.size))))
    f, p = signal.welch(x, fs, nperseg=nper, noverlap=nper * 3 // 4)
    df = f[1] - f[0]
    f0 = comb_f0(f, p, f0_nominal)
    k = np.maximum(np.round(f / f0), 1)
    width = np.maximum(np.maximum(0.04 * f0, 0.012 * k * f0), 1.5 * df)
    harm = np.abs(f - k * f0) < width
    band6 = (f > 60) & (f < 6000)
    out = {
        "f0_hz": round(f0, 2),
        "seconds": round(x.size / fs, 2),
        "off_pct": 100 * float(p[band6 & ~harm].sum() / p[band6].sum()),
    }
    # the gaps' middle half: farther than f0 / 4 from every harmonic
    mid = np.abs(f / f0 - np.round(f / f0)) > 0.25
    tot = p[(f > 60) & (f < 16000)].sum()
    for lo, hi in BANDS:
        b = (f >= lo) & (f < hi)
        name = f"{lo}"
        h = p[b & harm].sum()
        if (b & mid).sum() < 3 or h <= 0:
            continue
        noise = p[b & mid].mean() * b.sum()
        out[f"nhr_{name}"] = 10 * float(np.log10(noise / h))
        out[f"lev_{name}"] = 10 * float(np.log10(p[b].sum() / tot))
        if hi <= 0.45 * fs and lo >= 1.5 * f0:
            sos = signal.butter(4, (lo, hi), "bandpass", fs=fs, output="sos")
            env = np.abs(signal.hilbert(signal.sosfiltfilt(sos, x)))
            sos2 = signal.butter(2, (4.0, 25.0), "bandpass", fs=fs, output="sos")
            fl = signal.sosfiltfilt(sos2, env)
            e = int(0.1 * fs)
            out[f"flut_{name}"] = 100 * float(np.std(fl[e:-e]) / np.mean(env[e:-e]))
    out["rough_db"] = rough_db(x, fs)
    c = pitch_track(x, fs, f0)
    if c.size > 8:
        t = np.arange(c.size)
        c = c - np.polyval(np.polyfit(t, c, 1), t)
        out["cents_sd"] = float(np.std(c))
    out["jitter_pct"] = jitter(x, fs, f0)
    return out


def folder(name: str) -> dict:
    res = {}
    for w in sorted((REP / name).glob("*.wav")):
        if w.name.endswith("_plate.wav"):
            continue
        stem = w.stem
        iowa = stem.startswith("iowa_")
        note = next(
            (n for n in NOTE_HZ if (stem[5:] == n if iowa else stem.startswith(n + "_"))), None
        )
        if note is None:
            continue
        cond = "iowa" if iowa else stem[len(note) + 1 :]
        x, fs = sf.read(w)
        res.setdefault(note, {})[cond] = measure(
            x if x.ndim == 1 else x.mean(axis=1), fs, NOTE_HZ[note]
        )
    return res


def table(res: dict, keys: list[str]) -> None:
    conds = sorted({c for v in res.values() for c in v}, key=lambda c: (c != "iowa", c))
    for key in keys:
        print(f"\n{key}")
        print(f"  {'note':10s}" + "".join(f"{c:>15s}" for c in conds))
        rows = []
        for note, v in res.items():
            row = [v.get(c, {}).get(key, float("nan")) for c in conds]
            rows.append(row)
            print(f"  {note:10s}" + "".join(f"{r:15.2f}" for r in row))
        print(
            f"  {'median':10s}"
            + "".join(f"{r:15.2f}" for r in np.nanmedian(np.array(rows), axis=0))
        )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default="")
    ap.add_argument("--folders", nargs="*", default=["rosin_ab", "texture_ab", "bowplace_ab"])
    a = ap.parse_args()
    keys = ["off_pct"]
    keys += [f"nhr_{lo}" for lo, _ in BANDS] + [f"lev_{lo}" for lo, _ in BANDS]
    keys += [f"flut_{lo}" for lo, _ in BANDS[1:6]] + ["cents_sd", "jitter_pct"]
    allres = {}
    for name in a.folders:
        print(f"\n===== {name} =====")
        allres[name] = folder(name)
        table(allres[name], keys)
    if a.json:
        Path(a.json).write_text(json.dumps(allres, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
