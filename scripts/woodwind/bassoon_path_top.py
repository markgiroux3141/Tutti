"""The path's transfer above 4 kHz, base against Grothe's measured wall loss (B-194).

B-155's closed-loop ff runs (``reports/woodwind/bassoon/passive/closed/``,
``fizz_<note>_ff*_<variant>_harm.npz``: the harmonics' amplitudes at the mouthpiece and radiated
abeam) were scored only to 4 kHz. Here per
band the radiated and the mouthpiece re their < 500 Hz, and their difference (the path's tilt).

    uv run python scripts/woodwind/bassoon_path_top.py
"""

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
CLOSED = ROOT / "reports/woodwind/bassoon/passive/closed"
BANDS = ((1000, 1400), (1400, 2000), (2000, 4000), (4000, 8000), (8000, 10000))
NOTES = ("A#1", "B1", "E2", "D3", "F3")
VARIANTS = ("chimneysFalse", "wallgrothe")
KEYS = ("mouthpiece", "radiated", "path")


def band(fk: np.ndarray, a: np.ndarray, lo: float, hi: float) -> float:
    s = (fk >= lo) & (fk < hi)
    return float(10 * np.log10(np.mean(a[s] ** 2))) if s.any() else float("nan")


def main() -> None:
    out = []
    names = [f"{lo / 1e3:g}-{hi / 1e3:g}k" for lo, hi in BANDS]
    print("dB re < 500 Hz: mouthpiece | radiated | radiated - mouthpiece;", " ".join(names))
    for note in NOTES:
        for v in VARIANTS:
            p = next(CLOSED.glob(f"fizz_{note}_ff*_{v}_harm.npz"), None)
            if p is None:
                continue
            d = np.load(p)
            fk = d["fk"]
            row = {"note": note, "variant": v, "file": p.name}
            for key in ("mouthpiece", "radiated"):
                ref = band(fk, d[key], 0, 500)
                row[key] = {
                    n: band(fk, d[key], lo, hi) - ref
                    for n, (lo, hi) in zip(names, BANDS, strict=True)
                }
            row["path"] = {n: row["radiated"][n] - row["mouthpiece"][n] for n in names}
            out.append(row)
            cols = [" ".join(f"{row[k][n]:+6.1f}" for n in names) for k in KEYS]
            print(f"{note:4} {v:14}", " | ".join(cols))
    path = CLOSED / "path_top.json"
    path.write_text(json.dumps({"rows": out}, indent=1), encoding="utf-8", newline="\n")
    print(path)


if __name__ == "__main__":
    main()
