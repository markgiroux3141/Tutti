"""A tenor trombonist with calibrated levels: TU Berlin's anechoic array recordings.

TU Berlin's "Database of anechoic microphone array measurements of musical instruments"
(Weinzierl, Vorlaender, Behler, Brinkmann, von Coler, Detzner, Kraemer, Lindau, Pollow, Schulz,
Shabtai 2017, doi 10.14279/depositonce-5861.2, CC BY-NC 4.0): the modern tenor trombone
(`1_Tenor_trombone_modern.zip`; the documentation's table: "Tenor trombone (Bb/F)", Vincent
Bach model 42 G, played by Daniel Ploeger, 2009-05-13, tuned to A = 443 Hz, single tones G1-F5
at pp and ff), 32 microphones on a sphere of r = 2.1 m in TU Berlin's anechoic chamber,
calibrated (1.0 = 1 Pa) and compensated for the array's response. Each note's text file gives
the onset, the steady part's start and end, and the offset (sample indices, set by hand). These
are the recordings behind Weinzierl et al. 2018's sound powers.

    .venv/Scripts/python.exe scripts/brass/trombone_tuberlin.py fetch DIR   # 12 notes x pp, ff
    .venv/Scripts/python.exe scripts/brass/trombone_tuberlin.py read DIR

``fetch`` reads the archive's directory and the wanted notes by HTTP ranges (the 2.4 GB zip is
not downloaded) into DIR, which must be outside the repository: the files are CC BY-NC, not the
project's to share. The zip holds 46 notes at each dynamic (G1-F5, every semitone); ``NOTES`` is
a spread of 12.

``read``: per note and dynamic, over the steady part (markers #2 to #3; at ff the database's
steady part is the same 27 792 samples, 0.63 s, on every note but F3's 1.05 s; at pp 1.1-2.8 s):

- the sound power level as the database's documentation computes it: each microphone's mean
  square, averaged over the 32 microphones in energy, L_W = L_p + 10 log10(S1 / 1 m^2) with the
  documentation's S1 = 54.63 m^2 (4 pi 2.1^2 = 55.42 would be 0.06 dB more);
- f0: the harmonic comb's best fundamental within +-100 c of the note's name at A = 443 Hz, then
  refined on the strongest harmonics' peaks of the main microphone (the bell's, the most rms);
  ``cents_443`` is the pitch against the name at the session's A = 443 Hz;
- the tone of the power spectrum (Welch, the 32 channels' spectra averaged, at least 16 bins
  between harmonics): harmonics 1-10 re the strongest, the 1.5-4 kHz and 4-8 kHz bands re the
  whole (20 Hz-16 kHz), and the slope over harmonics 2-8 in dB a harmonic.

-> reports/brass/trombone/tuberlin.json
"""

from __future__ import annotations

import io
import json
import math
import sys
import urllib.request
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]

URL = (
    "https://api-depositonce.tu-berlin.de/server/api/core/bitstreams/"
    "0fccebf6-2f8f-4862-87bd-c14b6678f3ab/content"
)  # 1_Tenor_trombone_modern.zip, 2 389 551 692 bytes
PREFIX = "1_Recordings/Tenor_trombone_modern/Tenor_trombone_modern_et_"
OUT = ROOT / "reports" / "brass" / "trombone"
# A spread over the range (k: a sharp): two pedal notes, then each partial's region to the top.
NOTES = ("g1", "ak1", "e2", "ak2", "d3", "f3", "ak3", "d4", "f4", "ak4", "d5", "f5")
DYNAMICS = ("pp", "ff")
A4_HZ = 443.0  # the session's tuning (the documentation's table)
S1_M2 = 54.63  # the documentation's enveloping sphere's area, eq. (5)
P0_PA = 20e-6
NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
BINS_PER_F0 = 16
BANDS_HZ = ((1500.0, 4000.0), (4000.0, 8000.0))


class Ranged(io.RawIOBase):
    """A remote file read by HTTP ranges (enough for ``zipfile``)."""

    def __init__(self, url: str):
        self.url = url
        req = urllib.request.Request(
            url, headers={"User-Agent": "Mozilla/5.0", "Range": "bytes=0-0"}
        )
        with urllib.request.urlopen(req, timeout=60) as r:
            self.size = int(r.headers["Content-Range"].split("/")[1])
        self.pos = 0

    def seekable(self) -> bool:
        return True

    def readable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.pos

    def seek(self, off: int, whence: int = 0) -> int:
        self.pos = off if whence == 0 else self.pos + off if whence == 1 else self.size + off
        return self.pos

    def read(self, n: int = -1) -> bytes:
        if n < 0:
            n = self.size - self.pos
        if n == 0 or self.pos >= self.size:
            return b""
        end = min(self.pos + n, self.size) - 1
        req = urllib.request.Request(
            self.url, headers={"User-Agent": "Mozilla/5.0", "Range": f"bytes={self.pos}-{end}"}
        )
        with urllib.request.urlopen(req, timeout=600) as r:
            data = r.read()
        self.pos += len(data)
        return data

    def readinto(self, b) -> int:
        data = self.read(len(b))
        b[: len(data)] = data
        return len(data)


def midi_of(code: str) -> int:
    """The database's note code (``ak1`` = A#1) as a MIDI number (A4 = 69)."""
    octave = int(code[-1])
    name = code[:-1].replace("k", "#").upper()
    return 12 * (octave + 1) + NAMES.index(name)


def name_of(midi: int) -> str:
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"


def nominal_hz(midi: int) -> float:
    return A4_HZ * 2 ** ((midi - 69) / 12)


def fetch(dest: Path) -> None:
    if ROOT in dest.resolve().parents:
        raise SystemExit("DIR must be outside the repository (CC BY-NC recordings)")
    dest.mkdir(parents=True, exist_ok=True)
    zf = zipfile.ZipFile(io.BufferedReader(Ranged(URL), buffer_size=1 << 20))
    names = zf.namelist()
    (dest / "members.txt").write_text("\n".join(names), encoding="utf-8", newline="\n")
    for dyn in DYNAMICS:
        for note in NOTES:
            for ext in ("wav", "txt"):
                member = f"{PREFIX}{dyn}/Tenor_trombone_modern_et_{dyn}_{note}.{ext}"
                if member not in names:
                    print(f"missing {member}")
                    continue
                target = dest / Path(member).name
                if not target.exists():
                    target.write_bytes(zf.read(member))
                    print(f"{target.name}: {target.stat().st_size / 1e6:.1f} MB", flush=True)


def pitch_hz(x: np.ndarray, fs: float, near_hz: float) -> float:
    """The fundamental within +-100 c of ``near_hz`` whose first 10 harmonics carry the most
    (a comb on the log spectrum), refined on the peaks of the harmonics within 20 dB of the
    strongest (each peak's parabola, divided by its number, weighted by its level)."""
    x = np.asarray(x, float) - np.mean(x)
    nfft = 1 << int(np.ceil(np.log2(max(x.size, 1) * 4)))
    sp = np.abs(np.fft.rfft(x * np.hanning(x.size), nfft))
    fr = np.fft.rfftfreq(nfft, 1 / fs)
    lsp = 20 * np.log10(sp + 1e-12 * sp.max())
    cands = near_hz * 2 ** (np.arange(-100, 101) / 1200)
    score = np.zeros(cands.size)
    for h in range(1, 11):
        score += np.interp(h * cands, fr, lsp)
    f0 = float(cands[np.argmax(score)])
    est, lv = [], []
    for h in range(1, 11):
        c = h * f0
        if c > fs / 2 - 100:
            break
        sel = np.where((fr > c * 0.985) & (fr < c * 1.015))[0]
        if sel.size < 3:
            continue
        i = sel[np.argmax(sp[sel])]
        a, b, g = lsp[i - 1], lsp[i], lsp[i + 1]
        d = 0.5 * (a - g) / (a - 2 * b + g) if (a - 2 * b + g) != 0 else 0.0
        est.append((fr[i] + d * (fr[1] - fr[0])) / h)
        lv.append(b)
    if not est:
        return f0
    lv = np.array(lv)
    keep = lv > lv.max() - 20
    w = 10 ** (lv[keep] / 20)
    return float(np.sum(np.array(est)[keep] * w) / np.sum(w))


def read(src: Path) -> None:
    import soundfile as sf
    from scipy import signal

    res: dict = {}
    for p in sorted(src.glob("Tenor_trombone_modern_et_*.wav")):
        dyn, code = p.stem.split("_")[-2:]
        m = midi_of(code)
        name = name_of(m)
        x, fs = sf.read(p)
        text = p.with_suffix(".txt").read_text(encoding="utf-8")
        marks = [int(v.split(",")[1]) for v in text.splitlines() if "," in v]
        a, b = marks[1], marks[2]  # the steady part, between markers #2 and #3
        seg = x[a:b] if b - a > 0.2 * fs else x[marks[0] : marks[3]]
        ms_ch = np.mean(seg**2, axis=0)  # each microphone's mean square
        lp = 10 * math.log10(float(np.mean(ms_ch)) / P0_PA**2)
        lw = lp + 10 * math.log10(S1_M2)
        main = int(np.argmax(ms_ch))
        f0 = pitch_hz(seg[:, main], fs, nominal_hz(m))
        need = int(2 ** np.ceil(np.log2(BINS_PER_F0 * fs / f0)))
        nper = min(need, 1 << int(np.log2(seg.shape[0])))
        f, pxx = signal.welch(seg, fs, nperseg=nper, window="hann", axis=0)
        pw = pxx.mean(axis=1)  # the power spectrum: the channels' mean
        df = f[1] - f[0]
        lv = []
        for h in range(1, 11):
            c = h * f0
            half = max(0.03 * c, 0.75 * df)
            w = (f > c - half) & (f < c + half)
            lv.append(pw[w].max() if np.any(w) else 1e-30)
        lv = 10 * np.log10(np.maximum(lv, 1e-30))
        rel = lv - lv.max()
        tot = pw[(f >= 20) & (f < 16000)].sum()
        bands = [
            10 * math.log10(max(pw[(f >= lo) & (f < hi)].sum() / tot, 1e-12)) for lo, hi in BANDS_HZ
        ]
        k = np.arange(2, 9)
        res.setdefault(name, {})[dyn] = {
            "file": p.name,
            "lw_db": round(lw, 1),
            "lp_2m1_db": round(lp, 1),
            "f0_hz": round(f0, 2),
            "cents_443": round(1200 * math.log2(f0 / nominal_hz(m)), 1),
            "seconds": round(seg.shape[0] / fs, 2),
            "main_mic": main + 1,
            "h_db": [round(float(v), 1) for v in rel],
            "db_per_harmonic": round(float(np.polyfit(k, rel[1:8], 1)[0]), 1),
            "b15_4k_db": round(bands[0], 1),
            "b4_8k_db": round(bands[1], 1),
        }
    for name, row in sorted(res.items(), key=lambda kv: midi_of_name(kv[0])):
        for dyn in DYNAMICS:
            if dyn in row:
                r = row[dyn]
                print(
                    f"{name:4s} {dyn}: L_W {r['lw_db']:6.1f} dB  f0 {r['f0_hz']:7.2f} Hz "
                    f"({r['cents_443']:+5.1f} c @443)  1.5-4k {r['b15_4k_db']:6.1f}  "
                    f"4-8k {r['b4_8k_db']:6.1f}  h {[round(v) for v in r['h_db']]}"
                )
    OUT.mkdir(parents=True, exist_ok=True)
    meta = {
        "source": "TU Berlin anechoic microphone array database, doi 10.14279/depositonce-5861.2, "
        "1_Tenor_trombone_modern.zip (CC BY-NC 4.0)",
        "instrument": "Tenor trombone (Bb/F), Vincent Bach model 42 G (documentation's table)",
        "player": "Daniel Ploeger, 2009-05-13",
        "tuning_a4_hz": A4_HZ,
        "lw": "32 microphones at r 2.1 m, mean square over the steady part (markers #2-#3), "
        "averaged in energy, + 10 log10(54.63 m^2)",
        "tone": "Welch power spectra averaged over the 32 channels; h_db re the strongest of 1-10; "
        "bands re 20 Hz-16 kHz",
    }
    path = OUT / "tuberlin.json"
    path.write_text(
        json.dumps({"meta": meta, "notes": res}, indent=1, ensure_ascii=False),
        encoding="utf-8",
        newline="\n",
    )
    print(f"-> {path}")


def midi_of_name(name: str) -> int:
    return 12 * (int(name[-1]) + 1) + NAMES.index(name[:-1])


if __name__ == "__main__":
    {"fetch": fetch, "read": read}[sys.argv[1]](Path(sys.argv[2]))
