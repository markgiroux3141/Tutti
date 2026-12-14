"""Digitize Weinreich 1997's Fig. 4: the ratio of a violin's radiativity along the neck
("direction 2") to that out of the top plate ("direction 1"), in dB, for his four violins (DAN,
COM, MEL, LAB), 150 Hz-5 kHz on a log axis (docs/strings/VIOLIN_DIRECTIVITY_PLAN.md, DM0).

G. Weinreich, "Directional tone color", JASA 101 (4), 1997, 2338-2346 (a copy in
``cache/sources/bowed_strings/shared/``). The figure is a 1-bit scan (white ink on black, 1024 x
1422 px, page 6's second image): no vector paths, so it is read from the pixels.

- **x**: the frame spans F3-F8 (the semitone labels along the top, every 4 semitones; the ticks
  inside the frame are 1/3 octave apart); the axis is calibrated by a least-squares line on log2 f
  through the nine labelled kHz ticks below the frame (0.2, 0.3, 0.4, 0.5, 1, 2, 3, 4, 5 kHz),
  found as the vertical ink runs under the frame.
- **y**: each violin's own 0 dB line (a long horizontal line), 10 dB a division; the divisions
  are the zero lines' spacing over 5 (they are 5 divisions apart: 281.3 px, 56.3 px per 10 dB).
- **the curve**: per pixel column the ink's vertical run that continues the previous column's
  (a line's consecutive columns touch), within +-25 dB of the violin's zero line (+-40 dB where a
  spike leaves its lane); the zero line's own two rows are bridged. A column gives a run
  [lo, hi] in dB: on a steep stretch the curve passes through every value between, so the
  statistics weigh each column's run uniformly (``column_samples``).

    PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/digitize_weinreich_1997.py [--png]

needs ``uv sync --extra digitize`` (pymupdf).

-> data/datasheets/weinreich_1997_fig4.csv (hz, then lo / hi in dB per violin; empty where the
   column has no trace) and, with --png, weinreich_1997_fig4_trace.png (the traced runs drawn in
   colour over the scan, for checking by eye); weinreich_1997_fig4.provenance.yaml is kept by hand
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
PDF = (
    ROOT
    / "cache"
    / "sources"
    / "bowed_strings"
    / "shared"
    / "weinreich_1997_directional_tone_color_jasa.pdf"
)
OUT = ROOT / "data" / "datasheets"
VIOLINS = ("DAN", "COM", "MEL", "LAB")
PAGE, IMAGE = 6, 1  # page 6's images: Fig. 5 first, Fig. 4 second
KHZ_TICKS = (200.0, 300.0, 400.0, 500.0, 1000.0, 2000.0, 3000.0, 4000.0, 5000.0)
X_FROM, X_TO = (
    140,
    921,
)  # inside the frame's left tick marks and the curves' ends (~185 Hz to 4.95 kHz)
LANE_DB, SPIKE_DB = 25.0, 40.0


def scan() -> np.ndarray:
    """The figure as a boolean ink mask (rows, columns)."""
    import pymupdf

    doc = pymupdf.open(PDF)
    xref = doc[PAGE - 1].get_images()[IMAGE][0]
    pix = pymupdf.Pixmap(doc, xref)
    a = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, 0]
    return a > 128  # white ink on a black ground


def _runs(col: np.ndarray, gap: int = 3) -> list[tuple[int, int]]:
    """The ink runs (first, last row) in a column, gaps of up to ``gap`` rows closed."""
    ys = np.nonzero(col)[0]
    if ys.size == 0:
        return []
    out = []
    start = prev = int(ys[0])
    for y in ys[1:]:
        y = int(y)
        if y - prev > gap + 1:
            out.append((start, prev))
            start = y
        prev = y
    out.append((start, prev))
    return out


def frame(ink: np.ndarray) -> dict:
    """The axes: the frame's bottom row, the four zero lines, px per 10 dB, x = a + b log2 f."""
    rows = ink.sum(axis=1)
    long_rows = [i for i, r in enumerate(rows) if r > 0.75 * ink.shape[1]]
    # group adjacent rows: the top frame, four zero lines, the bottom frame
    groups: list[list[int]] = []
    for r in long_rows:
        if groups and r - groups[-1][-1] <= 2:
            groups[-1].append(r)
        else:
            groups.append([r])
    if len(groups) != 6:
        raise RuntimeError(f"expected the frame and four zero lines, found {len(groups)} lines")
    centers = [float(np.mean(g)) for g in groups]
    zeros = centers[1:5]
    bottom = max(groups[-1])
    px_10db = float(np.mean(np.diff(zeros))) / 5.0
    # the kHz ticks: ink runs straight down from the frame, 12-17 px long, in clusters
    below = ink[bottom + 13 : bottom + 17]
    xs = np.nonzero(below.all(axis=0))[0]
    clusters: list[list[int]] = []
    for x in xs:
        if clusters and x - clusters[-1][-1] <= 2:
            clusters[-1].append(int(x))
        else:
            clusters.append([int(x)])
    # the wide run at ~1.05 kHz is LAB's spike through the frame, not a tick (5 px wide)
    ticks = [float(np.mean(c)) for c in clusters if len(c) <= 3]
    if len(ticks) != len(KHZ_TICKS):
        raise RuntimeError(f"expected {len(KHZ_TICKS)} kHz ticks, found {len(ticks)}: {ticks}")
    b, a = np.polyfit(np.log2(KHZ_TICKS), ticks, 1)
    resid = np.array(ticks) - (a + b * np.log2(KHZ_TICKS))
    # the third-octave ticks drawn across each zero line: 15 equal steps across the frame
    cols = ink.sum(axis=0)
    edges = [x for x in range(ink.shape[1]) if cols[x] > 0.75 * ink.shape[0]]
    left, right = float(np.mean(edges[: len(edges) // 2])), float(np.mean(edges[len(edges) // 2 :]))
    grid = [left + k * (right - left) / 15 for k in range(1, 15)]
    return {
        "zeros": zeros,
        "zero_rows": [g for g in groups[1:5]],
        "top": max(groups[0]),
        "grid_cols": grid,
        "bottom": bottom,
        "px_10db": px_10db,
        "a": float(a),
        "b": float(b),
        "tick_resid_px": float(np.abs(resid).max()),
    }


def trace(ink: np.ndarray, fr: dict) -> dict[str, np.ndarray]:
    """Per violin, (columns, 2): each column's run [lo, hi] in dB (NaN where none)."""
    ink = ink.copy()
    # the frame's own rows are not the curve (a spike reaching the frame stops there)
    ink[: fr["top"] + 3] = False
    ink[fr["bottom"] - 2 :] = False
    lane = LANE_DB / 10 * fr["px_10db"]
    spike = SPIKE_DB / 10 * fr["px_10db"]
    out = {}
    cols = np.arange(X_FROM, X_TO + 1)
    for name, z, zr in zip(VIOLINS, fr["zeros"], fr["zero_rows"], strict=True):
        res = np.full((cols.size, 2), np.nan)
        prev = None
        for j, x in enumerate(cols):
            col = ink[:, x].copy()
            lo_r = int(max(0, z - spike))
            hi_r = int(min(ink.shape[0] - 1, z + spike))
            window = np.zeros_like(col)
            window[lo_r : hi_r + 1] = col[lo_r : hi_r + 1]
            # the zero line itself: ink only if the curve is at it (ink just above or below)
            for r in zr:
                window[r] = False
            near = window[int(min(zr)) - 3 : int(max(zr)) + 4].any()
            if near:
                for r in zr:
                    window[r] = True
            runs = _runs(window)
            if not runs:
                prev = None
                continue
            if prev is None:
                # a fresh start: the run nearest the zero line, inside the lane
                cand = [r for r in runs if abs((r[0] + r[1]) / 2 - z) <= lane]
                if not cand:
                    continue
                run = min(cand, key=lambda r: abs((r[0] + r[1]) / 2 - z))
            else:
                # the run touching the previous column's, else the nearest to it
                touch = [r for r in runs if r[0] <= prev[1] + 2 and r[1] >= prev[0] - 2]
                if touch:
                    run = (min(r[0] for r in touch), max(r[1] for r in touch))
                else:
                    run = min(runs, key=lambda r: min(abs(r[0] - prev[1]), abs(r[1] - prev[0])))
            # a run that wandered into the neighbour's lane (both ends past +-lane) is not ours
            if min(abs(run[0] - z), abs(run[1] - z)) > lane and not (run[0] <= z <= run[1]):
                if prev is None or not (run[0] <= prev[1] + 2 and run[1] >= prev[0] - 2):
                    prev = None
                    continue
            prev = run
            # rows grow downward: dB = (z - row) / px_10db * 10
            res[j] = [(z - run[1]) / fr["px_10db"] * 10, (z - run[0]) / fr["px_10db"] * 10]
        # the tick marks across the zero line: their columns bridged from the neighbours' runs
        for g in fr["grid_cols"]:
            near = np.nonzero(np.abs(cols - g) <= 2.0)[0]
            if near.size == 0:
                continue
            a_, b_ = near[0] - 1, near[-1] + 1
            if a_ < 0 or b_ >= cols.size or np.isnan(res[a_, 0]) or np.isnan(res[b_, 0]):
                res[near] = np.nan
                continue
            for k in near:
                t = (k - a_) / (b_ - a_)
                res[k] = (1 - t) * res[a_] + t * res[b_]
        out[name] = res
    return out


def column_hz(fr: dict) -> np.ndarray:
    cols = np.arange(X_FROM, X_TO + 1)
    return 2 ** ((cols - fr["a"]) / fr["b"])


def column_samples(lo: np.ndarray, hi: np.ndarray, per: int = 9) -> np.ndarray:
    """Each column's run as ``per`` evenly spaced values: (columns, per) in dB."""
    t = np.linspace(0.0, 1.0, per)
    return lo[:, None] + (hi - lo)[:, None] * t[None, :]


def load() -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """The digitized figure: (hz per column, {violin: (columns, 2) lo / hi dB})."""
    d = np.genfromtxt(OUT / "weinreich_1997_fig4.csv", delimiter=",", names=True)
    hz = d["hz"]
    return hz, {v: np.stack([d[f"{v}_lo_db"], d[f"{v}_hi_db"]], axis=1) for v in VIOLINS}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--png", action="store_true", help="also write the traced overlay")
    args = ap.parse_args()
    ink = scan()
    fr = frame(ink)
    print(
        f"zero lines {[round(z, 1) for z in fr['zeros']]}, {fr['px_10db']:.2f} px / 10 dB, "
        f"x = {fr['a']:.2f} + {fr['b']:.3f} log2 f (ticks within {fr['tick_resid_px']:.2f} px)"
    )
    tr = trace(ink, fr)
    hz = column_hz(fr)
    OUT.mkdir(parents=True, exist_ok=True)
    head = ["hz"] + [f"{v}_{k}_db" for v in VIOLINS for k in ("lo", "hi")]
    lines = [",".join(head)]
    for j, f in enumerate(hz):
        vals = [f"{f:.2f}"]
        for v in VIOLINS:
            lo, hi = tr[v][j]
            vals += ["" if math.isnan(lo) else f"{lo:.2f}", "" if math.isnan(hi) else f"{hi:.2f}"]
        lines.append(",".join(vals))
    (OUT / "weinreich_1997_fig4.csv").write_text(
        "\n".join(lines) + "\n", encoding="utf-8", newline="\n"
    )
    for v in VIOLINS:
        miss = int(np.isnan(tr[v][:, 0]).sum())
        print(f"{v}: {tr[v].shape[0] - miss} columns traced, {miss} empty")
    if args.png:
        import pymupdf

        rgb = np.stack([ink * 90] * 3, axis=-1).astype(np.uint8)
        colours = {
            "DAN": (255, 60, 60),
            "COM": (60, 255, 60),
            "MEL": (80, 160, 255),
            "LAB": (255, 200, 0),
        }
        for v, z in zip(VIOLINS, fr["zeros"], strict=True):
            for j, x in enumerate(range(X_FROM, X_TO + 1)):
                lo, hi = tr[v][j]
                if math.isnan(lo):
                    continue
                r0 = int(round(z - hi / 10 * fr["px_10db"]))
                r1 = int(round(z - lo / 10 * fr["px_10db"]))
                rgb[r0 : r1 + 1, x] = colours[v]
        pix = pymupdf.Pixmap(pymupdf.csRGB, rgb.shape[1], rgb.shape[0], rgb.tobytes(), False)
        pix.save(OUT / "weinreich_1997_fig4_trace.png")
        print("->", OUT / "weinreich_1997_fig4_trace.png")


if __name__ == "__main__":
    main()
