"""The phrase judged on its audio, note by note, against the bassist's own recording
(docs/fable/BASS_TONE_FABLE.md "Round 3").

The user (2026-12-09) on round 2: the bassist's bowing is the best take, but "we still have weak
sounding notes that aren't sounding properly. 18/19 notes is definitely wrong", and is the top end
being killed by the curves? Round 2 judged the notes on the string's slips, which says nothing of
a note that slips once a period but late, quietly or roughly. This measures the sound itself, the
same way on his recording and on ours (``bass_phil_copy.NOTES`` are his onsets and ours):

- ``level``: the note's pitched power (its harmonic comb, h1-h20, 80 ms frames) over its last 60 %,
  dB re the file's median note;
- ``rise``: ms from the onset until the pitched power reaches half its late level (80 ms frames
  smear both recordings alike);
- ``odd``: the odd harmonics' share of the harmonic power (an octave up reads ~0);
- ``half``: the power midway between harmonics over the harmonics', dB (period doubling, a rough
  or unsettled note reads high);
- ``steady``: the frame-to-frame spread of the pitched power over the late part, dB (a note that
  keeps breaking reads high).

``bands`` prints the whole phrase's octave-band levels (dB re the file's total) for each file.

    .venv/Scripts/python.exe scripts/strings/fable_bass_ear.py notes|bands <wav> [<wav> ...]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "reports" / "strings" / "bass" / "fable"
FRAME_S, HOP_S = 0.080, 0.010
NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")


def _frames(x: np.ndarray, fs: float, t0: float, t1: float):
    n, hop = int(FRAME_S * fs), int(HOP_S * fs)
    a = max(int(t0 * fs) - n // 2, 0)
    starts = np.arange(a, min(int(t1 * fs), x.size - n) - n // 2, hop)
    w = np.hanning(n)
    nfft = 1 << int(np.ceil(np.log2(n * 4)))
    sp = np.abs(np.fft.rfft(np.stack([x[s : s + n] * w for s in starts]), nfft, axis=1)) ** 2
    return (starts + n // 2) / fs, sp, fs / nfft


def _comb(sp: np.ndarray, df: float, f0: float, hs: np.ndarray, rel: float = 0.03) -> np.ndarray:
    """Each frame's power near ``hs`` x f0 (+- rel of the harmonic's frequency, 1 bin at least)."""
    out = np.zeros((sp.shape[0], hs.size))
    for k, h in enumerate(hs):
        i = h * f0 / df
        r = max(rel * h * f0 / df, 1.0)
        out[:, k] = sp[:, int(round(i - r)) : int(round(i + r)) + 1].sum(axis=1)
    return out


def note_measures(x: np.ndarray, fs: float, notes: list, end_s: float) -> list[dict]:
    rows = []
    for k, (t0, m) in enumerate(notes):
        t1 = notes[k + 1][0] if k + 1 < len(notes) else end_s
        t, sp, df = _frames(x, fs, t0, t1)
        late = t >= t0 + 0.4 * (t1 - t0)
        hs = np.arange(1, 21)
        # the note's pitch: the comb's best fit over +- 60 cents (his phrase is ~20 c sharp)
        nominal = 440 * 2 ** ((m - 69) / 12)
        grid = nominal * 2 ** (np.linspace(-60, 60, 49) / 1200)
        mean_late = sp[late].mean(axis=0, keepdims=True)
        f0 = grid[np.argmax([_comb(mean_late, df, f, hs, 0.012).sum() for f in grid])]
        ph = _comb(sp, df, f0, hs)
        p = ph.sum(axis=1)
        half = _comb(sp, df, f0, hs[:12] + 0.5).sum(axis=1)
        lvl = float(np.median(p[late]))
        above = np.flatnonzero(p >= 0.5 * lvl)
        rise = float((t[above[0]] - t0) * 1e3) if above.size else float("nan")
        hl = ph[late].mean(axis=0)
        rows.append({
            "k": k, "name": f"{NAMES[m % 12]}{m // 12 - 1}", "dur": t1 - t0, "f0": float(f0),
            "cents": float(1200 * np.log2(f0 / nominal)),
            "level": 10 * np.log10(lvl + 1e-30), "rise": max(rise, 0.0),
            "odd": float(hl[0::2].sum() / hl.sum()),
            "half": float(10 * np.log10(half[late].mean() / p[late].mean() + 1e-30)),
            "steady": float(np.std(10 * np.log10(p[late] + 1e-30))),
        })  # fmt: skip
    med = float(np.median([r["level"] for r in rows]))
    for r in rows:
        r["level"] -= med
    return rows


def flags(row: dict, ref: dict) -> list[str]:
    """What is wrong with a note against the bassist's same note."""
    out = []
    if row["odd"] < 0.35 * ref["odd"]:
        out.append("octave")
    if row["level"] < ref["level"] - 6:
        out.append("weak")
    if row["rise"] > ref["rise"] + 80:
        out.append("late")
    if row["half"] > ref["half"] + 8 and row["half"] > -14:
        out.append("rough")
    if row["steady"] > ref["steady"] + 3:
        out.append("breaks")
    return out


def phrase(path: Path):
    import bass_phil_copy as pc
    import soundfile as sf

    x, fs = sf.read(path)
    return note_measures(np.asarray(x, float), float(fs), pc.NOTES, pc.END_S)


def show_notes(files: list[Path]) -> None:
    ref = phrase(OUT / "phrase_ref.wav")
    print("the bassist (phrase_ref):")
    print(" k note  dur   level  rise ms  odd   half dB  steady dB  cents")
    for r in ref:
        print(f"{r['k']:2} {r['name']:4} {r['dur']:.2f}  {r['level']:+5.1f}  {r['rise']:5.0f}   {r['odd']:.2f}"
              f"  {r['half']:+6.1f}   {r['steady']:5.1f}     {r['cents']:+4.0f}")  # fmt: skip
    for f in files:
        rows = phrase(f)
        bad = 0
        print(f"\n{f.name}:")
        print(
            " k note  level (his)   rise ms (his)  odd (his)    half dB (his)  steady (his)  cents"
        )
        for r, q in zip(rows, ref, strict=True):
            fl = flags(r, q)
            bad += bool(fl)
            print(f"{r['k']:2} {r['name']:4} {r['level']:+5.1f} ({q['level']:+5.1f})  {r['rise']:4.0f} ({q['rise']:4.0f})"
                  f"    {r['odd']:.2f} ({q['odd']:.2f})  {r['half']:+6.1f} ({q['half']:+6.1f})"
                  f"  {r['steady']:4.1f} ({q['steady']:4.1f})   {r['cents']:+4.0f}   {' '.join(fl)}")  # fmt: skip
        print(f"  notes with a fault: {bad} of {len(rows)}")


def show_bands(files: list[Path]) -> None:
    import soundfile as sf
    from scipy import signal

    fc = 31.5 * 2.0 ** np.arange(0, 10)
    print(f"{'octave band, dB re total':40}" + " ".join(f"{c:6.0f}" for c in fc))
    base = None
    for f in files:
        x, fs = sf.read(f)
        fr, p = signal.welch(x, fs, nperseg=1 << 14)
        b = np.array([p[(fr >= c / 2**0.5) & (fr < c * 2**0.5)].sum() for c in fc])
        d = 10 * np.log10(b / b.sum() + 1e-30)
        print(f"{f.name[:39]:40}" + " ".join(f"{v:+6.1f}" for v in d))
        if base is None:
            base = d
        else:
            print(f"{'   minus the first':40}" + " ".join(f"{v:+6.1f}" for v in d - base))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("notes", "bands"))
    ap.add_argument("files", nargs="+")
    a = ap.parse_args()
    files = [OUT / f if not Path(f).is_absolute() else Path(f) for f in a.files]
    show_notes(files) if a.what == "notes" else show_bands(files)


if __name__ == "__main__":
    main()
