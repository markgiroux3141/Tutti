"""Which stopped notes need the lean? Schelleng's least bow force grows in proportion to the
string's loss per period. Per stopped note (each string, 1-25 semitones up) the predicted loss per
period (string + bridge + stop, ``cello_ring.predicted``; the mean over the first 4 harmonics, the
slip's corner carried by them) on the adopted stop over the same on sessions 1-8's (k 2.6e5, r 30):
the force ratio a cellist would need to keep the old margin. -> stdout,
reports/.../ring/lean_law.json

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe
        scripts/strings/cello_lean_law.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parents[2]
OLD = {"k_n_m": 2.6e5, "r_n_s_m": 30.0}
NEW = {"k_n_m": 5.0e4, "r_n_s_m": 100.0}
N = 4


def per_period(rows: list[dict], f0: float) -> float:
    tot = np.array([r["total_db_s"] for r in rows[:N]])
    return float(tot.mean() / f0)  # dB per period


def main() -> None:
    import cello_ring as cr

    from tutti.strings.violin import cello as ce

    out = {}
    names = ("C", "G", "D", "A")
    for s in range(4):
        row = []
        for off in range(1, 26):
            f0 = ce.OPEN_HZ[s] * 2 ** (off / 12)
            new = per_period(cr.predicted(s, f0, [], NEW), f0)
            old = per_period(cr.predicted(s, f0, [], OLD), f0)
            row.append({"offset": off, "hz": round(f0, 1), "ratio": round(new / old, 3)})
        out[names[s]] = row
        print(names[s], " ".join(f"{r['offset']}:{r['ratio']:.2f}" for r in row))
    p = ROOT / "reports" / "strings" / "cello" / "ring" / "lean_law.json"
    p.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
