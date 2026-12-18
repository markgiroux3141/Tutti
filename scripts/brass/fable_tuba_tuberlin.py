"""A third tubist, with calibrated levels (docs/fable/TUBA_TOP_FABLE.md, section 1).

TU Berlin's "Database of anechoic microphone array measurements of musical instruments"
(Weinzierl, Vorlaender, Behler, Brinkmann, von Coler, Detzner, Kraemer, Lindau, Pollow, Schulz,
Shabtai 2017, doi 10.14279/depositonce-5861.2, CC BY-NC 4.0): a modern tuba (B&S 3100, Robin
Hayward), single notes at pp and ff, 32 microphones on a sphere of r = 2.1 m in an anechoic
room, calibrated (1.0 = 1 Pa). These are the recordings behind Weinzierl et al. 2018's sound
powers (the tuba's 71 / 122 dB).

    .venv/Scripts/python.exe scripts/brass/fable_tuba_tuberlin.py fetch DIR   # a few notes only
    .venv/Scripts/python.exe scripts/brass/fable_tuba_tuberlin.py read DIR

``fetch`` reads the archive's directory and the wanted notes by HTTP ranges (the 2.1 GB zip is
not downloaded) into DIR (outside the repository: the files are not the project's to share).
``read``: per note and dynamic the sound power level (the 32 channels' mean square at 2.1 m, L_W
= L_p + 10 log10(4 pi r^2)), and the tone of the power spectrum (the channels' spectra averaged):
harmonics 1-10 re the strongest, the 1.5-4 and 4-8 kHz bands re the whole.

-> reports/brass/tuba2/fable/tuberlin.json
"""

from __future__ import annotations

import io
import json
import math
import os
import sys
import urllib.request
import zipfile
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

URL = (
    "https://api-depositonce.tu-berlin.de/server/api/core/bitstreams/"
    "93a5af27-2145-4967-bf13-514d718b9287/content"
)
OUT = ROOT / "reports" / "brass" / "tuba2" / "fable"
NOTES = ("fk1", "ak1", "c2", "f2", "ak2", "d3", "f3", "ak3", "d4")  # k: a sharp
R_M = 2.1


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


def fetch(dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    zf = zipfile.ZipFile(io.BufferedReader(Ranged(URL), buffer_size=1 << 20))
    names = zf.namelist()
    (dest / "members.txt").write_text("\n".join(names), encoding="utf-8", newline="\n")
    for dyn in ("pp", "ff"):
        for note in NOTES:
            for ext in ("wav", "txt"):
                want = [n for n in names if n.endswith(f"_et_{dyn}_{note}.{ext}")]
                if not want:
                    print(f"missing {dyn} {note}.{ext}")
                    continue
                target = dest / Path(want[0]).name
                if not target.exists():
                    target.write_bytes(zf.read(want[0]))
                    print(f"{target.name}: {target.stat().st_size / 1e6:.1f} MB", flush=True)


def read(src: Path) -> None:
    import soundfile as sf
    from scipy import signal

    from tutti.brass import tuba
    from tutti.brass import tuba_lab as lab
    from tutti.brass.brass import hz

    res: dict = {}
    for p in sorted(src.glob("*.wav")):
        dyn, note = p.stem.split("_")[-2:]
        name = note.replace("k", "#").upper()
        m = tuba.midi_of(name)
        x, fs = sf.read(p)
        text = p.with_suffix(".txt").read_text(encoding="utf-8")
        marks = [int(v.split(",")[1]) for v in text.split("\n") if "," in v]
        a, b = marks[1], marks[2]  # the steady part between the onset's end and the release
        seg = x[a:b] if b - a > 0.2 * fs else x
        f0 = lab.pitch_hz(seg[:, 0], fs)
        if abs(1200 * math.log2(f0 / hz(m))) > 150:
            f0 = hz(m)
        ms = float(np.mean(seg**2))
        lw = 10 * math.log10(ms / (20e-6) ** 2) + 10 * math.log10(4 * math.pi * R_M**2)
        need = int(2 ** np.ceil(np.log2(lab.BINS_PER_F0 * fs / f0)))
        nper = min(need, 1 << int(np.log2(seg.shape[0])))
        f, pxx = signal.welch(seg, fs, nperseg=nper, window="hann", axis=0)
        pw = pxx.mean(axis=1)  # the power spectrum: the channels' mean
        df = f[1] - f[0]
        lv = []
        for h in range(1, 11):
            c = h * f0
            half = max(0.03 * c, 0.75 * df)
            w = (f > c - half) & (f < c + half)
            lv.append(pw[w].max())
        lv = 10 * np.log10(np.maximum(lv, 1e-30))
        tot = pw[(f >= 20) & (f < 16000)].sum()
        bands = [10 * math.log10(max(pw[(f >= lo) & (f < hi)].sum() / tot, 1e-12))
                 for lo, hi in lab.TONE_BANDS_HZ]  # fmt: skip
        k = np.arange(2, 9)
        res.setdefault(name, {})[dyn] = {
            "lw_db": round(lw, 1),
            "cents": round(1200 * math.log2(f0 / hz(m)), 1),
            "seconds": round(seg.shape[0] / fs, 2),
            "h_db": [round(float(v), 1) for v in lv - lv.max()],
            "db_per_harmonic": round(float(np.polyfit(k, (lv - lv.max())[1:8], 1)[0]), 1),
            "b15_4k_db": round(bands[1], 1),
            "b4_8k_db": round(bands[2], 1),
        }
    for name, row in sorted(res.items(), key=lambda kv: tuba.midi_of(kv[0])):
        for dyn in ("pp", "ff"):
            if dyn in row:
                r = row[dyn]
                print(
                    f"{name:4s} {dyn}: L_W {r['lw_db']:6.1f} dB  1.5-4k {r['b15_4k_db']:6.1f}  "
                    f"slope {r['db_per_harmonic']:5.1f}  h {[round(v) for v in r['h_db'][:8]]}"
                )
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "tuberlin.json"
    path.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    print(f"-> {path}")


if __name__ == "__main__":
    {"fetch": fetch, "read": read}[sys.argv[1]](Path(sys.argv[2]))
