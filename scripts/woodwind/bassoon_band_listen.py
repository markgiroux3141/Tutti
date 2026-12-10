"""Is the top the problem range? Listening files that isolate frequency bands (the user,
2026-12-10: "I just want to make sure when we're diagnosing this 'top end issues', it's in the band
that matters. can you maybe try to isolate this top end range so I can listen to it").

Reads the soft seal's listening files (bassoon_soft_seal.py listen: per note bare pp, ff, d150_f0.3
pp, ff, TinySOL pp, ff, each at -20 LUFS, 0.6 s of silence between) and writes, per note:

  <note>_bands.wav       band by band (BANDS), ours against the player: bare ff, TinySOL ff,
                         seal pp, TinySOL pp. Each band keeps its clip's -20 LUFS gain, so a band
                         plays as loud as it sits inside its note.
  <note>_below2k.wav     the same four clips with everything above 2 kHz removed (each at -20 LUFS).
  <note>_topswap.wav     ours as it is, ours with its bands above 1.4 kHz set to TinySOL's share of
                         the note (the same dynamic), TinySOL; ff then pp (each at -20 LUFS).

The bands are FFT masks with raised-cosine edges 1/6 octave wide (they sum to the clip). A band's
share is its power re the clip's, harmonic and noise alike.

    uv run python scripts/woodwind/bassoon_band_listen.py --notes C2 E2 G2

Writes reports/woodwind/bassoon/soft_seal/listen/bands/ (WAVs, README.txt with each band's share).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

SRC = ROOT / "reports/woodwind/bassoon/soft_seal/listen"
OUT = SRC / "bands"
ORDER = ("bare pp", "bare ff", "seal pp", "seal ff", "TinySOL pp", "TinySOL ff")
BANDS = ((0, 500), (500, 1000), (1000, 2000), (2000, 4000), (4000, 8000), (8000, 24000))
SWAP = ((1400, 2000), (2000, 4000), (4000, 8000), (8000, 24000))
GAP_S = 0.6


def split(y: np.ndarray, fs: int) -> list[np.ndarray]:
    """The clips between runs of >= 0.3 s of exact zeros."""
    z = y == 0
    clips, i, n = [], 0, y.size
    min_gap = int(0.3 * fs)
    while i < n:
        while i < n and z[i]:
            i += 1
        j = i
        while j < n:
            if z[j]:
                k = j
                while k < n and z[k]:
                    k += 1
                if k - j >= min_gap:
                    break
                j = k
            else:
                j += 1
        if j > i:
            clips.append(y[i:j])
        i = j
    return clips


def mask(f: np.ndarray, lo: float, hi: float) -> np.ndarray:
    """1 inside [lo, hi), raised-cosine edges 1/6 octave wide centred on each edge."""
    w = 2 ** (1 / 12)

    def step(edge):  # 0 below, 1 above
        if edge <= 0:
            return np.ones_like(f)
        a, b = edge / w, edge * w
        t = np.clip((np.log(np.maximum(f, 1e-9)) - np.log(a)) / (np.log(b) - np.log(a)), 0, 1)
        return 0.5 - 0.5 * np.cos(np.pi * t)

    return step(lo) - (step(hi) if hi < f.max() else 0.0)


def band(x: np.ndarray, fs: int, lo: float, hi: float) -> np.ndarray:
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(x.size, 1 / fs)
    return np.fft.irfft(X * mask(f, lo, hi), x.size)


def share_db(x: np.ndarray, fs: int, lo: float, hi: float) -> float:
    return 10 * np.log10(np.sum(band(x, fs, lo, hi) ** 2) / np.sum(x**2) + 1e-30)


def topswap(ours: np.ndarray, ref: np.ndarray, fs: int) -> np.ndarray:
    """Ours with each SWAP band scaled to the reference's share of its note."""
    X = np.fft.rfft(ours)
    f = np.fft.rfftfreq(ours.size, 1 / fs)
    g = np.ones_like(f)
    for lo, hi in SWAP:
        k = 10 ** ((share_db(ref, fs, lo, hi) - share_db(ours, fs, lo, hi)) / 20)
        g += (k - 1) * mask(f, lo, hi)
    return np.fft.irfft(X * g, ours.size)


def main() -> None:
    import soundfile as sf

    from tutti.core.common import loudness_gain

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--notes", nargs="+", default=["C2", "E2", "G2"])
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    gap = None
    lines = [
        "Is the top the problem range? (scripts/woodwind/bassoon_band_listen.py)",
        "seal = d150_f0.3 (the soft seal). -20 LUFS per clip unless noted.",
        "",
        "<note>_bands.wav: for each band, low to high: bare ff, TinySOL ff, seal pp, TinySOL pp, "
        "each band at its clip's -20 LUFS gain (as loud as it sits inside the note). Bands (Hz): "
        + ", ".join(f"{lo}-{hi}" for lo, hi in BANDS),
        "<note>_below2k.wav: bare ff, TinySOL ff, seal pp, TinySOL pp, everything above 2 kHz "
        "removed.",
        "<note>_topswap.wav: ff: bare as rendered, bare with its top (> 1.4 kHz) set to TinySOL's "
        "share, TinySOL ff; then pp: the same with the seal's pp.",
        "",
        "Each band's share of its note (dB re the clip's power):",
        "note clip        | " + " ".join(f"{f'{lo}-{hi}':>10}" for lo, hi in BANDS),
    ]
    for note in a.notes:
        y, fs = sf.read(SRC / f"{note}_matched.wav")
        gap = np.zeros(int(GAP_S * fs))
        clips = split(np.asarray(y, float), fs)
        if len(clips) != len(ORDER):
            lines.append(f"{note}: found {len(clips)} clips, expected {len(ORDER)}; skipped")
            continue
        c = dict(zip(ORDER, clips, strict=True))
        for k in ORDER:
            sh = [share_db(c[k], fs, lo, hi) for lo, hi in BANDS]
            lines.append(f"{note:4} {k:11} | " + " ".join(f"{v:10.1f}" for v in sh))
        quartet = ("bare ff", "TinySOL ff", "seal pp", "TinySOL pp")
        seq = []
        for lo, hi in BANDS:
            for k in quartet:
                seq.append(band(c[k], fs, lo, hi))  # each clip is already at -20 LUFS
            seq.append(np.zeros(int(0.6 * fs)))
        below = []
        for k in quartet:
            x = band(c[k], fs, 0, 2000)
            below.append(x * loudness_gain(x))
        swap = []
        for ours, ref in (("bare ff", "TinySOL ff"), ("seal pp", "TinySOL pp")):
            t = topswap(c[ours], c[ref], fs)
            swap += [c[ours], t * loudness_gain(t), c[ref]]
        for name, seq_ in (("bands", seq), ("below2k", below), ("topswap", swap)):
            out = np.concatenate([q for x in seq_ for q in (x, gap)])
            peak = np.max(np.abs(out))
            if peak > 0.99:  # keep the file's relative levels, avoid clipping
                out = out * 0.99 / peak
            sf.write(OUT / f"{note}_{name}.wav", out.astype(np.float32), fs)
        lines.append("")
    (OUT / "README.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
