"""Maestre 2013's rig against the CNSM violins (docs/strings/VIOLA_PLAN.md VA2): Maestre's violin
(measured with his viola, the same hammer, laser and stand) beside the three CNSM violins' mean
bridge admittances (Pauget Ballesteros et al. 2026), in third-octave bands of |Y|. His cello sat
+5-8 dB over Wofford's above 2 kHz (``viola_maestre_check.py``); if his violin sits as far over
CNSM's, the offset is his rig's (the laser at the bridge's corner) and the viola's high band takes
the same correction.

    .venv/Scripts/python.exe scripts/strings/viola_maestre_rig.py

-> a table per band (Maestre's violin, each CNSM violin, their spread) and
reports/strings/viola/body/maestre_rig.json.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tutti.strings.viola import reference as vref  # noqa: E402
from tutti.strings.violin import cnsm  # noqa: E402

OUT = ROOT / "reports" / "strings" / "viola" / "body"
DATA = ROOT / "data" / "datasheets"


def maestre(name: str) -> tuple[np.ndarray, np.ndarray]:
    d = np.genfromtxt(DATA / f"maestre_2013_{name}_measured.csv", delimiter=",", names=True)
    return d["hz"], d["hh_m_s_per_n"]


def bands(lo: float = 100.0, hi: float = 10_000.0) -> np.ndarray:
    n = np.arange(np.ceil(10 * np.log10(lo)), np.floor(10 * np.log10(hi)) + 1)
    return 10 ** (n / 10)


def band_db(f: np.ndarray, mag: np.ndarray, centres: np.ndarray) -> np.ndarray:
    """Each third octave's rms |Y| in dB re 1 m/s/N (on a log-spaced grid: per-point weights by
    the grid's own df)."""
    out = []
    df = np.gradient(f)
    for c in centres:
        m = (f >= c * 2 ** (-1 / 6)) & (f < c * 2 ** (1 / 6))
        out.append(
            10 * np.log10(np.sum(mag[m] ** 2 * df[m]) / np.sum(df[m])) if m.any() else np.nan
        )
    return np.array(out)


def main() -> None:
    if not cnsm.available():  # a worktree reaches the main checkout's samples
        cnsm.ZIP = vref.SAMPLES / "violin-zenodo" / "dataset.zip"
        cnsm._zip.cache_clear()
    c = bands()
    fm, ym = maestre("violin")
    m_db = band_db(fm, ym, c)
    rows = {}
    for v in cnsm.VIOLINS:
        f, y, _ = cnsm.mean_admittance(v)
        rows[v] = band_db(f, np.abs(y), c)
    cn = np.array(list(rows.values()))
    cn_mean = 10 * np.log10(np.mean(10 ** (cn / 10), axis=0))
    d = m_db - cn_mean
    print(f"{'band':>6s} {'Maestre':>8s} " + " ".join(f"{v:>9s}" for v in rows) + "   M-CNSM")
    for i, ci in enumerate(c):
        print(f"{ci:6.0f} {m_db[i]:8.1f} " + " ".join(f"{rows[v][i]:9.1f}" for v in rows)
              + f"   {d[i]:+5.1f}")  # fmt: skip
    lo = (c >= 250) & (c <= 1600)
    hi = (c >= 2000) & (c <= 6300)
    summary = {
        "median_250_1600_db": float(np.median(d[lo])),
        "median_2000_6300_db": float(np.median(d[hi])),
        "cnsm_spread_2000_6300_db": float(np.median(cn.max(axis=0)[hi] - cn.min(axis=0)[hi])),
    }
    print(summary)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "maestre_rig.json").write_text(
        json.dumps({"bands_hz": c.tolist(), "maestre_violin_db": m_db.tolist(),
                    "cnsm_db": {k: v.tolist() for k, v in rows.items()}, **summary}, indent=1)
        + "\n", encoding="utf-8", newline="\n")  # fmt: skip


if __name__ == "__main__":
    main()
