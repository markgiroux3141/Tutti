"""A human-played bassoon's sound power, to 16 kHz (step 1 of the top's hunt, 2026-12-10: is the
missing edge the path or the source? OPEN A1, A11).

Every human reference we score against is one front microphone (TinySOL, Iowa, RWC, Philharmonia),
while ours is scored in sound power or at one abeam point (B-153). The TU Berlin database
(Weinzierl et al. 2017, DOI 10.14279/depositonce-5861.2; Shabtai et al. 2017, JASA 141, 1246) has a
modern bassoon (Püchner, 1990s, S/N 12361; Zoltan Kovacs; 443 Hz) played single notes A#1-E5 at pp
and ff in TU Berlin's anechoic chamber, on a 32-capsule sphere (r 2.1 m), calibrated (1 = 1 Pa) and
compensated for the array's response, with each note's steady part marked. So:

1. the human sound power (the mean square over the 32 capsules, the database's own Lw method) per
   band re the note's < 500 Hz, against the front capsules (2, 4, 26: within ~40 deg of the player's
   front, near horizontal) and the spread over all 32;
2. the same bands for TinySOL and Iowa (front microphones, `bassoon_human`'s loaders);
3. ours: the deep reed's ff sound power from B-153
   (`reports/woodwind/bassoon/passive/openings.txt`).

Bands re < 500 Hz from the note's partials (within 0.1 f0 of k f0; f0 searched +-100 c), as
openings.txt's, plus 4-8 and 8-16 kHz; the partials' share of each band.

    uv run python scripts/woodwind/bassoon_sphere.py

Writes reports/woodwind/bassoon/sphere/sphere.json. The recordings are in
``real instrument samples/TU Berlin directivity database bassoon/`` (CC BY 4.0, see its README.md).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

DB = ROOT / "real instrument samples/TU Berlin directivity database bassoon"
OUT = ROOT / "reports/woodwind/bassoon/sphere"
OPENINGS = ROOT / "reports/woodwind/bassoon/passive/openings.txt"
NOTES = {"A#1": "ak1", "C2": "c2", "E2": "e2", "G2": "g2", "C3": "c3", "D3": "d3", "F3": "f3"}
BANDS = ((500, 1000), (1000, 1400), (1400, 2000), (2000, 4000), (4000, 5000), (4000, 8000),
         (8000, 16000))  # fmt: skip
NAMES = ("0.5-1k", "1-1.4k", "1.4-2k", "2-4k", "4-5k", "4-8k", "8-16k")
FRONT = (2, 4, 26)  # 1-based capsules within ~40 deg of the player's front, near horizontal
PITCH = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def f_nom(note: str, a4: float = 440.0) -> float:
    return a4 * 2 ** ((PITCH.index(note[:-1]) - 9 + 12 * (int(note[-1]) - 4)) / 12)


def find_f0(f: np.ndarray, p: np.ndarray, nominal: float) -> float:
    best, f0 = -1.0, nominal
    for c in range(-100, 101):
        g = nominal * 2 ** (c / 1200)
        idx = np.clip(np.searchsorted(f, g * np.arange(1, 11)), 0, p.size - 1)
        s = float(np.sum(np.sqrt(p[idx])))
        if s > best:
            best, f0 = s, g
    return f0


def bands(f: np.ndarray, p: np.ndarray, f0: float) -> dict:
    """Each band's partials re the partials under 500 Hz (dB), and the partials' share of the
    band's total power."""
    k = np.round(f / f0)
    harm = (k >= 1) & (np.abs(f - k * f0) <= 0.1 * f0 + 2 * (f[1] - f[0]))
    ref = float(p[harm & (f < 500)].sum())
    out = {}
    for name, (lo, hi) in zip(NAMES, BANDS, strict=True):
        b = (f >= lo) & (f < hi)
        ph, pb = float(p[b & harm].sum()), float(p[b].sum())
        out[name] = {"db": 10 * np.log10(max(ph, 1e-30) / ref), "harm": ph / max(pb, 1e-30)}
    return out


def spectrum(x: np.ndarray) -> np.ndarray:
    """Power spectra of each column (Hann)."""
    w = np.hanning(x.shape[0])[:, None]
    return np.abs(np.fft.rfft(x * w, axis=0)) ** 2


def sphere(note: str, dyn: str) -> dict | None:
    import soundfile as sf

    stem = DB / f"Bassoon_modern_et_{dyn}_{NOTES[note]}"
    if not stem.with_suffix(".wav").exists():
        return None
    marks = dict(
        re.findall(r"(\d)\s*,\s*(\d+)", stem.with_suffix(".txt").read_text(encoding="utf-8"))
    )
    a, b = int(marks["2"]), int(marks["3"])
    x, fs = sf.read(stem.with_suffix(".wav"), start=a, stop=b)
    p = spectrum(x)  # bins x 32
    f = np.fft.rfftfreq(x.shape[0], 1 / fs)
    power = p.mean(axis=1)  # the database's Lw: the mean square over the capsules
    f0 = find_f0(f, power, f_nom(note, 443.0))
    per = [bands(f, p[:, c], f0) for c in range(p.shape[1])]
    front = bands(f, p[:, [c - 1 for c in FRONT]].mean(axis=1), f0)
    spread = {
        nm: [float(np.percentile([q[nm]["db"] for q in per], s)) for s in (10, 50, 90)]
        for nm in NAMES
    }
    return {"f0_hz": f0, "steady_s": (b - a) / fs, "power": bands(f, power, f0), "front": front,
            "spread_10_50_90": spread}  # fmt: skip


def players(note: str, dyn: str) -> dict:
    """TinySOL's and Iowa's sustained note through the same bands (front microphones)."""
    import bassoon_human as bh

    out = {}
    for name, loader in (("TinySOL", bh.tinysol), ("Iowa", bh.iowa)):
        got = _cache.setdefault(name, _load(loader))
        if (note, dyn) in got:
            out[name] = got[(note, dyn)]
    return out


_cache: dict = {}


def _load(loader) -> dict:
    import bassoon_human as bh

    orig = bh.measures

    def meas(x, fs, note):
        fs = int(fs)
        p = spectrum(x[:, None])[:, 0]
        f = np.fft.rfftfreq(x.size, 1 / fs)
        return bands(f, p, find_f0(f, p, f_nom(note)))

    bh.measures = meas
    try:
        return loader()
    finally:
        bh.measures = orig


def ours_power() -> dict:
    """B-153's sound power of the deep reed at ff (re < 500 Hz), per note."""
    out, note = {}, None
    if not OPENINGS.exists():
        return out
    for line in OPENINGS.read_text(encoding="utf-8").splitlines():
        m = re.match(r"(\S+): the radiated by opening", line)
        if m:
            note = m.group(1)
        if line.startswith("sound power (re < 500 Hz)") and note:
            vals = [float(v) for v in line.split(")")[1].split()]
            out[note] = dict(zip(("0.5-1k", "1-1.4k", "1.4-2k", "2-4k", "4-5k"), vals, strict=True))
    return out


def main() -> None:
    rows = []
    ours = ours_power()
    for note in NOTES:
        for dyn in ("pp", "ff"):
            s = sphere(note, dyn)
            if s is None:
                continue
            rows.append({"note": note, "dyn": dyn, "sphere": s, "players": players(note, dyn),
                         "ours_power": ours.get(note) if dyn == "ff" else None})  # fmt: skip
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "sphere.json").write_text(json.dumps({"rows": rows}, indent=1, default=float),
                                     encoding="utf-8", newline="\n")  # fmt: skip
    show(rows)


def show(rows: list[dict]) -> None:
    print("bands re the partials < 500 Hz (dB); [partials' share of the band]")
    print(f"{'note':4} {'dyn':3} {'':26}" + "".join(f"{n:>9}" for n in NAMES))
    for r in rows:
        s = r["sphere"]
        lines = [
            ("human sound power", s["power"], True),
            ("human front (2,4,26)", s["front"], False),
        ]
        for name, b in r["players"].items():
            lines.append((f"{name} (front)", b, False))
        for tag, b, harm in lines:
            print(
                f"{r['note']:4} {r['dyn']:3} {tag:26}"
                + "".join(f"{b[n]['db']:+9.1f}" for n in NAMES)
            )
            if harm:
                print(
                    f"{'':8} {'  [partials]':26}" + "".join(f"{b[n]['harm']:9.2f}" for n in NAMES)
                )
        sp = s["spread_10_50_90"]
        print(f"{'':8} {'32 capsules 10 / 90 %':26}"
              + "".join(f"{sp[n][0]:+5.0f}/{sp[n][2]:+3.0f}" for n in NAMES))  # fmt: skip
        pw = s["power"]
        print(f"{'':8} {'power - front':26}"
              + "".join(f"{pw[n]['db'] - s['front'][n]['db']:+9.1f}" for n in NAMES))  # fmt: skip
        if r["ours_power"]:
            o = r["ours_power"]
            print(f"{'':8} {'ours (B-153) - human power':26}" + "".join(
                f"{o[n] - pw[n]['db']:+9.1f}" if n in o else f"{'':9}" for n in NAMES))  # fmt: skip
        print()


if __name__ == "__main__":
    main()
