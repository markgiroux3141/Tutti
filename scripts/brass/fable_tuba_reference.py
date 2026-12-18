"""The two tubists' own levels and tone over their dynamics (docs/fable/TUBA_TOP_FABLE.md,
section 1): per note the held part's rms level (dB re full scale: only differences count), the
file's peak, the 1.5-4 kHz band, harmonics 1-10, and the fall per harmonic (a line fitted to
harmonics 2-8 in dB: a steady fall per harmonic is a smooth wave's mark, a fall per octave a
clipped one's).

    .venv/Scripts/python.exe scripts/brass/fable_tuba_reference.py

-> reports/brass/tuba2/fable/reference.json
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tutti.brass import tuba  # noqa: E402
from tutti.brass import tuba_lab as lab  # noqa: E402
from tutti.brass.brass import hz  # noqa: E402

OUT = ROOT / "reports" / "brass" / "tuba2" / "fable"
DYNS = ("pp", "mf", "ff")


def read(x: np.ndarray, fs: float, midi: int) -> dict | None:
    chk = lab.pitch_check(x, fs, midi)
    if not chk["agree"] or abs(chk["yin_c"]) > 80:
        return None
    f0 = hz(midi) * 2 ** (chk["yin_c"] / 1200)
    t = lab.tone(x, fs, f0)
    h = t.harmonics_db[:10]
    k = np.arange(2, 9)
    slope = float(np.polyfit(k, h[1:8], 1)[0])
    return {
        "rms_db": round(float(20 * np.log10(np.std(x) + 1e-12)), 1),
        "b15_4k_db": round(float(t.bands_db[1]), 1),
        "b4_8k_db": round(float(t.bands_db[2]), 1),
        "h_db": [round(float(v), 1) for v in h],
        "db_per_harmonic": round(slope, 1),
    }


def main() -> None:
    res: dict = {"tinysol": {}, "iowa": {}}
    for dyn in DYNS:
        files = lab.tinysol_files(dyn)
        for m, p in sorted(files.items()):
            x, fs = sf.read(p)
            if x.ndim > 1:
                x = x.mean(axis=1)
            r = read(lab.sustain(x, fs), float(fs), m)
            if r is None:
                continue
            r["peak_db"] = round(float(20 * np.log10(np.abs(x).max())), 1)
            r["seconds"] = round(x.size / fs, 1)
            res["tinysol"].setdefault(tuba.name_of(m), {})[dyn] = r
        for m, (seg, fs) in sorted(lab.iowa(dyn).items()):
            r = read(seg, fs, m)
            if r is not None:
                r["seconds"] = round(seg.size / fs, 1)
                res["iowa"].setdefault(tuba.name_of(m), {})[dyn] = r
    for who in ("tinysol", "iowa"):
        print(f"\n{who}: rms pp / mf / ff (dB FS), 1.5-4 kHz, dB per harmonic (2-8)")
        d_mf, d_ff = [], []
        for name, row in res[who].items():
            if not all(d in row for d in DYNS):
                continue
            lv = [row[d]["rms_db"] for d in DYNS]
            d_mf.append(lv[1] - lv[0])
            d_ff.append(lv[2] - lv[1])
            print(f"  {name:4s} L {lv}  band {[row[d]['b15_4k_db'] for d in DYNS]}  "
                  f"slope {[row[d]['db_per_harmonic'] for d in DYNS]}"
                  + (f"  peak {[row[d]['peak_db'] for d in DYNS]}" if who == "tinysol" else "")
                  + f"  s {[row[d]['seconds'] for d in DYNS]}")  # fmt: skip
        res[who + "_steps_db"] = {
            "pp_to_mf_median": round(float(np.median(d_mf)), 1),
            "mf_to_ff_median": round(float(np.median(d_ff)), 1),
            "pp_to_mf_range": [round(float(min(d_mf)), 1), round(float(max(d_mf)), 1)],
            "mf_to_ff_range": [round(float(min(d_ff)), 1), round(float(max(d_ff)), 1)],
        }
        print("  steps:", res[who + "_steps_db"])
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "reference.json"
    path.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    print(f"-> {path}")


if __name__ == "__main__":
    main()
