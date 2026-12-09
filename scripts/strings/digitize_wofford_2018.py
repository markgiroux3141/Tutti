"""Digitize Wofford 2018's measured cello transfer functions (thesis, Sorbonne, sec. 2.2): Fig. 2.8,
the radiativity (Pa/N, the microphone 160 cm in front) of cellos A and B for a horizontal and a
vertical force at the bridge; Figs. 2.9 / 2.10, the bridge mobility (m/s/N) of A and B, 2 x 2.

The figures are vector graphics: each curve is one path (~31 000 line segments) drawn into each of
the figure's three panels, clipped. The first panel's path is read whole and mapped with the first
panel's axes: x from the semitone labels above it (a least-squares line on log2 f; 12.44 pt per
semitone), y from the decade ticks (a line on log10). No pixels, no reading by eye. Points outside
the drawn panels (below 63 Hz or above 5.1 kHz, the last panel's end) are dropped: they are in
the file but the figure doesn't show them.

    PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/digitize_wofford_2018.py [--png]

needs ``uv sync --extra digitize`` (pymupdf).

-> data/datasheets/wofford_2018_fig2_8_radiativity.csv, ..._fig2_9_mobility_a.csv,
   ..._fig2_10_mobility_b.csv (columns: hz and one per curve, on a 1/48-octave grid, the path's
   points averaged in each grid cell in log amplitude); their .provenance.yaml are kept by hand
"""

from __future__ import annotations

import argparse
import math
import re
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
PDF = (
    ROOT.parent
    / "Tutti Physics Based Instruments"
    / "cache"
    / "sources"
    / "bowed_strings"
    / "cello"
    / "wofford_2018_musician_instrument_playability_cello_thesis.pdf"
)
OUT = ROOT / "data" / "datasheets"
C2_HZ = 440.0 * 2 ** ((36 - 69) / 12)
F_LO, F_HI = 63.0, 5100.0
GRID = 2 ** (np.arange(math.log2(F_LO) * 48, math.log2(F_HI) * 48 + 1) / 48)
COLOURS = {  # Mathematica's default palette, as the paths carry it
    "blue": (0.368, 0.507, 0.71),
    "yellow": (0.881, 0.611, 0.142),
    "green": (0.56, 0.692, 0.195),
    "red": (0.923, 0.386, 0.209),
}
FIGURES = {
    "fig2_8_radiativity": (
        25,
        "Pa/N",
        {
            "yellow": "a_horizontal",
            "red": "a_vertical",
            "blue": "b_horizontal",
            "green": "b_vertical",
        },
    ),
    "fig2_9_mobility_a": (
        26,
        "m/s/N",
        {"blue": "hh", "yellow": "hv", "green": "vh", "red": "vv"},
    ),
    "fig2_10_mobility_b": (
        27,
        "m/s/N",
        {"blue": "hh", "yellow": "hv", "green": "vh", "red": "vv"},
    ),
}


def _axes(page) -> tuple[np.ndarray, np.ndarray, float]:
    """(x line: x = a + b log2 f, y line: y = c + d log10 v, the first panel's bottom y)."""
    xs, fs_, ys, vs = [], [], [], []
    spans = [
        s for b in page.get_text("dict")["blocks"] for ln in b.get("lines", []) for s in ln["spans"]
    ]
    # the first panel's frequency labels: the top row (smallest y) of integers
    nums = [s for s in spans if re.fullmatch(r"\d+", s["text"].strip())]
    top = min(s["bbox"][1] for s in nums if int(s["text"]) >= 60)
    row = sorted((s for s in nums if abs(s["bbox"][1] - top) < 1.0), key=lambda s: s["bbox"][0])
    for k, s in enumerate(row):
        xs.append(0.5 * (s["bbox"][0] + s["bbox"][2]))
        fs_.append(math.log2(C2_HZ) + k / 12)  # the labels are the semitones from C2
        assert abs(C2_HZ * 2 ** (k / 12) - int(s["text"])) < 1.0, (k, s["text"])
    # the decade ticks left of the first panel, above the second panel's labels (10^-4 is set as
    # a superscript, not matched; the plain ones carry the fit)
    below = min(s["bbox"][1] for s in nums if int(s["text"]) >= 60 and s["bbox"][1] > top + 20)
    ticks = [
        s
        for s in spans
        if re.fullmatch(r"(1|0\.\d+)", s["text"].strip())
        and top < s["bbox"][1] < below
        and s["bbox"][2] < row[0]["bbox"][0]
    ]
    for s in ticks:
        ys.append(0.5 * (s["bbox"][1] + s["bbox"][3]))
        vs.append(math.log10(float(s["text"])))
    bx = np.polyfit(fs_, xs, 1)
    by = np.polyfit(vs, ys, 1)
    rx = np.max(np.abs(np.polyval(bx, fs_) - xs))
    ry = np.max(np.abs(np.polyval(by, vs) - ys))
    # the labels sit on the lines to 1.1 pt (0.09 semitone: their widths differ), the ticks to 0.01
    assert rx < 1.5 and ry < 0.6, (rx, ry)
    return bx, by, max(ys)


def _curve(page, rgb: tuple[float, float, float], bx, by) -> tuple[np.ndarray, np.ndarray]:
    paths = [
        d
        for d in page.get_drawings()
        if d.get("color")
        and len(d["items"]) > 1000
        and all(abs(a - b) < 0.002 for a, b in zip(d["color"], rgb, strict=True))
    ]
    first = min(paths, key=lambda d: d["rect"].y0)  # the first panel's copy
    pts = [it[1] for it in first["items"] if it[0] == "l"] + [first["items"][-1][2]]
    x = np.array([p.x for p in pts])
    y = np.array([p.y for p in pts])
    f = 2 ** ((x - bx[1]) / bx[0])
    v = 10 ** ((y - by[1]) / by[0])
    return f, v


def _on_grid(f: np.ndarray, v: np.ndarray) -> np.ndarray:
    edges = np.sqrt(GRID[:-1] * GRID[1:])
    idx = np.searchsorted(edges, f)
    out = np.full(GRID.size, np.nan)
    lv = np.log10(v)
    for i in range(GRID.size):
        m = idx == i
        if m.any():
            out[i] = 10 ** lv[m].mean()
    return out


def main() -> None:
    import pymupdf

    ap = argparse.ArgumentParser()
    ap.add_argument("--png", action="store_true")
    a = ap.parse_args()
    doc = pymupdf.open(PDF)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (pno, unit, curves) in FIGURES.items():
        page = doc[pno - 1]
        bx, by, _bottom = _axes(page)
        cols = {}
        for colour, label in curves.items():
            f, v = _curve(page, COLOURS[colour], bx, by)
            assert np.all(np.diff(f) >= -1e-9), "the path runs up in frequency"
            cols[label] = _on_grid(f, v)
        path = OUT / f"wofford_2018_{name}.csv"
        lines = ["hz," + ",".join(f"{k}_{unit.replace('/', '_per_')}" for k in cols)]
        for i, hz in enumerate(GRID):
            lines.append(f"{hz:.2f}," + ",".join(f"{cols[k][i]:.5g}" for k in cols))
        path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        print(name, "x: %.3f pt/semitone" % (bx[0] / 12), "y: %.2f pt/decade" % -by[0], path.name)
        if a.png:
            import matplotlib

            matplotlib.use("Agg")
            import matplotlib.pyplot as plt

            fig, ax = plt.subplots(figsize=(9, 4))
            for colour, label in curves.items():
                ax.loglog(GRID, cols[label], color=COLOURS[colour], lw=0.8, label=label)
            ax.set_xlabel("Hz")
            ax.set_ylabel(unit)
            ax.set_title(f"Wofford 2018 {name}, digitized from the PDF's vector paths")
            ax.legend()
            ax.grid(True, which="both", lw=0.3)
            fig.tight_layout()
            fig.savefig(path.with_suffix(".png"), dpi=110)


if __name__ == "__main__":
    main()
