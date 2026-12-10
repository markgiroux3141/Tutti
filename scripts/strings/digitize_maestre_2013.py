"""Digitize Maestre, Scavone & Smith 2013 (SMAC, "Digital modeling of bridge driving-point
admittances from measurements on violin-family instruments"): Figs. 6, 7, 8, the 2 x 2 bridge
admittance of one violin, one viola and one cello measured the same way (an impact hammer, PCB
086E80, and a laser vibrometer at the bridge's corner; strings damped; 22.05 kHz), each with the
authors' passive modal fit (viola M = 22, cello M = 27; the violin's order is in Fig. 6's caption).

The figures are vector graphics. Each column of a figure is six framed panels, top to bottom:
|Yhh| (dB), arg Yhh (rad), |Yvv|, arg Yvv, |Yhv|, arg Yhv. In each panel the measurement is drawn
dashed and the model solid, every curve split into a few paths. Each panel is mapped by its own
ticks: x from the long decade ticks on its bottom edge (a least-squares line on log10 f), y from the
ticks on its left edge matched to their labels (a line). No pixels, no reading by eye.

    .venv/Scripts/python.exe scripts/strings/digitize_maestre_2013.py [--png]

needs ``uv sync --extra digitize`` (pymupdf).

-> data/datasheets/maestre_2013_<instrument>_{measured,model}.csv (columns: hz, then |Y| in m/s/N
   and arg Y in rad for hh, vv, hv, on a 1/48-octave grid 20 Hz-10 kHz, the path's points averaged
   per grid cell, |Y| in log amplitude); the .provenance.yaml beside them are kept by hand.
   "dB" in the figures is read as dB re 1 m/s/N (checked against Wofford 2018's measured cellos by
   scripts/strings/viola_maestre_check.py).
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ROOT / "cache" / "sources" / "bowed_strings"
if not SOURCES.exists():  # a worktree reaches the main checkout's sources
    SOURCES = (
        ROOT.parent / "Tutti Physics Based Instruments" / "cache" / "sources" / "bowed_strings"
    )
PDF = SOURCES / "viola" / "maestre_scavone_smith_2013_bridge_admittance_violin_family.pdf"
OUT = ROOT / "data" / "datasheets"
F_LO, F_HI = 20.0, 10000.0
GRID = 2 ** (np.arange(math.log2(F_LO) * 48, math.log2(F_HI) * 48 + 1) / 48)
ENTRIES = ("hh", "vv", "hv")
# (page, column's left x in pt): which instrument each column of six panels shows
COLUMNS = {"violin": (6, None), "viola": (7, 0), "cello": (7, 1)}
FRAME_W = 206.5  # pt, every panel's width


def _frames(page) -> list:
    """The panels' frames on a page, as rects, sorted by column then top."""
    rects = []
    for d in page.get_drawings():
        for it in d["items"]:
            if it[0] == "re" and abs(it[1].width - FRAME_W) < 1.0 and it[1].height < 100:
                rects.append(it[1])
    uniq = []
    for r in rects:
        if not any(abs(r.x0 - u.x0) < 0.5 and abs(r.y0 - u.y0) < 0.5 for u in uniq):
            uniq.append(r)
    return sorted(uniq, key=lambda r: (round(r.x0), r.y0))


def _segments(page):
    """Every straight segment of the page's small paths (ticks, frames)."""
    out = []
    for d in page.get_drawings():
        if len(d["items"]) > 20:
            continue
        for it in d["items"]:
            if it[0] == "l":
                out.append((it[1].x, it[1].y, it[2].x, it[2].y))
    return out


def _spans(page):
    return [
        s for b in page.get_text("dict")["blocks"] for ln in b.get("lines", []) for s in ln["spans"]
    ]


def _number(text: str) -> float | None:
    t = text.strip().replace("−", "-")
    return float(t) if re.fullmatch(r"-?\d+(\.\d+)?", t) else None


def _x_axis(frame, segs) -> np.ndarray:
    """x = a log10 f + b, from the long ticks (decades) on the frame's bottom edge. The decades are
    labelled 10^1 ... 10^4 under the last panel; on every panel the first long tick right of the
    frame's left edge is 10 Hz (the frames start below 10 Hz)."""
    long_ticks = sorted(
        {
            round(x0, 2)
            for x0, y0, x1, y1 in segs
            if abs(x0 - x1) < 0.01
            and abs(max(y0, y1) - frame.y1) < 0.3
            and 1.8 < abs(y1 - y0) < 2.5
            and frame.x0 + 1 < x0 < frame.x1 + 0.5
        }
    )
    assert len(long_ticks) == 4, (frame, long_ticks)
    fit = np.polyfit(np.arange(1, 5), long_ticks, 1)
    assert np.max(np.abs(np.polyval(fit, np.arange(1, 5)) - long_ticks)) < 0.05
    return fit


def _y_axis(frame, segs, spans) -> np.ndarray:
    """y = c v + d, from the ticks on the frame's left edge and the numbers left of them."""
    ticks = sorted(
        {
            round(y0, 2)
            for x0, y0, x1, y1 in segs
            if abs(y0 - y1) < 0.01
            and abs(min(x0, x1) - frame.x0) < 0.3
            and 1.5 < abs(x1 - x0) < 2.5
            and frame.y0 - 0.5 <= y0 <= frame.y1 + 0.5
        }
    )
    labels = []
    for s in spans:
        v = _number(s["text"])
        yc = 0.5 * (s["bbox"][1] + s["bbox"][3])
        if v is not None and s["bbox"][2] < frame.x0 and frame.x0 - s["bbox"][2] < 4:
            if frame.y0 - 4 <= yc <= frame.y1 + 4:
                labels.append((yc, v))
    pairs = []
    for t in ticks:
        near = [lab for lab in labels if abs(lab[0] - t) < 2.0]
        if near:
            pairs.append((t, min(near, key=lambda lab: abs(lab[0] - t))[1]))
    assert len(pairs) >= 3, (frame, ticks, labels)
    ys, vs = np.array(pairs).T
    fit = np.polyfit(vs, ys, 1)
    assert np.max(np.abs(np.polyval(fit, vs) - ys)) < 0.05, pairs
    return fit


def _curves(page, frame) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """The panel's measured (dashed) and model (solid) curves as (x, y) in pt, sorted by x."""
    got = {"measured": [], "model": []}
    for d in page.get_drawings():
        r = d["rect"]
        if len(d["items"]) < 20 or d.get("color") != (0.0, 0.0, 0.0):
            continue
        if not (frame.x0 - 1 <= r.x0 and r.x1 <= frame.x1 + 1):
            continue
        if not (frame.y0 - 1 <= r.y0 and r.y1 <= frame.y1 + 1):
            continue
        kind = (
            "measured" if d.get("dashes") and d["dashes"].strip() not in ("[] 0", "") else "model"
        )
        for it in d["items"]:
            # sample along each piece (0.05 pt steps), so long smooth stretches fill the grid
            if it[0] == "l":
                p = np.array([[it[1].x, it[1].y], [it[2].x, it[2].y]])
                n = max(2, int(np.hypot(*(p[1] - p[0])) / 0.05) + 1)
                t = np.linspace(0, 1, n)[:, None]
                got[kind].append(p[0] + t * (p[1] - p[0]))
            elif it[0] == "c":
                p = np.array([[q.x, q.y] for q in it[1:5]])
                n = max(2, int(np.hypot(*(p[3] - p[0])) / 0.05) + 1)
                t = np.linspace(0, 1, n)[:, None]
                got[kind].append(
                    (1 - t) ** 3 * p[0]
                    + 3 * (1 - t) ** 2 * t * p[1]
                    + 3 * (1 - t) * t**2 * p[2]
                    + t**3 * p[3]
                )
    out = {}
    for kind, pieces in got.items():
        a = np.concatenate(pieces)
        out[kind] = (a[:, 0], a[:, 1])
    return out


def _on_grid(f: np.ndarray, v: np.ndarray, log: bool) -> np.ndarray:
    half = 2 ** (1 / 96)
    keep = (f >= GRID[0] / half) & (f < GRID[-1] * half)
    f, v = f[keep], v[keep]
    edges = np.sqrt(GRID[:-1] * GRID[1:])
    idx = np.searchsorted(edges, f)
    out = np.full(GRID.size, np.nan)
    for i in range(GRID.size):
        m = idx == i
        if m.any():
            out[i] = 10 ** np.log10(v[m]).mean() if log else v[m].mean()
    return out


def digitize(doc) -> dict[str, dict[str, dict[str, np.ndarray]]]:
    """instrument -> measured / model -> column name -> values on GRID."""
    res = {}
    for inst, (pno, col) in COLUMNS.items():
        page = doc[pno - 1]
        frames = _frames(page)
        xs = sorted({round(fr.x0) for fr in frames})
        if col is None:
            assert len(xs) == 1 and len(frames) == 6, (inst, xs, len(frames))
            mine = frames
        else:
            mine = [fr for fr in frames if round(fr.x0) == xs[col]]
        assert len(mine) == 6, (inst, len(mine))
        segs, spans = _segments(page), _spans(page)
        cols = {"measured": {}, "model": {}}
        for k, entry in enumerate(ENTRIES):
            for j, part in enumerate(("mag", "arg")):
                frame = mine[2 * k + j]
                bx = _x_axis(frame, segs)
                by = _y_axis(frame, segs, spans)
                for kind, (x, y) in _curves(page, frame).items():
                    f = 10 ** ((x - bx[1]) / bx[0])
                    v = (y - by[1]) / by[0]
                    if part == "mag":
                        cols[kind][f"{entry}_m_s_per_n"] = _on_grid(f, 10 ** (v / 20), log=True)
                    else:
                        cols[kind][f"{entry}_rad"] = _on_grid(f, v, log=False)
        res[inst] = cols
    return res


def main() -> None:
    import pymupdf

    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--png", action="store_true")
    a = ap.parse_args()
    doc = pymupdf.open(PDF)
    OUT.mkdir(parents=True, exist_ok=True)
    for inst, kinds in digitize(doc).items():
        for kind, cols in kinds.items():
            names = [f"{e}_{p}" for e in ENTRIES for p in ("m_s_per_n", "rad")]
            path = OUT / f"maestre_2013_{inst}_{kind}.csv"
            lines = ["hz," + ",".join(names)]
            for i, hz in enumerate(GRID):
                lines.append(f"{hz:.2f}," + ",".join(f"{cols[n][i]:.5g}" for n in names))
            path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
            filled = np.isfinite(cols["hh_m_s_per_n"]).mean()
            print(inst, kind, path.name, f"hh filled {filled:.0%} of the grid")
        if a.png:
            import matplotlib

            matplotlib.use("Agg")
            import matplotlib.pyplot as plt

            fig, axs = plt.subplots(3, 1, figsize=(9, 9), sharex=True)
            for ax, e in zip(axs, ENTRIES, strict=True):
                for kind, c in (("measured", "k"), ("model", "tab:red")):
                    ax.loglog(GRID, kinds[kind][f"{e}_m_s_per_n"], color=c, lw=0.7, label=kind)
                ax.set_ylabel(f"|Y{e}| m/s/N")
                ax.grid(True, which="both", lw=0.3)
            axs[0].legend()
            axs[0].set_title(
                f"Maestre et al. 2013, the {inst}, digitized from the PDF's vector paths"
            )
            axs[-1].set_xlabel("Hz")
            fig.tight_layout()
            fig.savefig(OUT / f"maestre_2013_{inst}.png", dpi=110)


if __name__ == "__main__":
    main()
