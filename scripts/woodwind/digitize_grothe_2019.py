"""Grothe & Amengual Garí 2019 (Acta Acustica 105(6) 899-903), Fig. 3: the measured reed-to-room
transfer of a bassoon, read from the PDF's vector paths (no raster: the curves are exact).

Fig. 3 (p. 902): for Bb1 (all tone holes closed, f0 = 58 Hz, left) and F3 (all finger holes
open, f0 = 175 Hz, right), three spectra in dB on a log frequency axis 0.04-1.4 kHz:
  - top, h_s,r: the room pressure over the mouthpiece pressure (the reed-to-room transfer);
  - middle, h_r: the room pressure over the excitation (the acoustic transfer impedance, scaled);
  - bottom, h_s^-1: the excitation over the mouthpiece pressure (the input admittance, scaled).
Red: an anechoic chamber (5.8 x 4.8 x 4 m^3); black: a normal reflecting room; h_s^-1 is one blue
curve (measured at the source, the room has no say). The receiver's distance isn't stated.

Calibration: the frequency from the tick labels 0.05 / 0.2 / 0.5 / 1 kHz (their centres fitted on
log10 f), the level from the axes' tick labels (-100 .. -40 dB top and middle, 0 .. 60 dB bottom).
Points on a panel's clip edge (the curve leaves the axes) are dropped.

    uv run --extra digitize python scripts/woodwind/digitize_grothe_2019.py [--overlay]

Writes data/datasheets/grothe_2019_fig3.csv (note, quantity, room, f_hz, db).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
PDF = ROOT / (
    "cache/woodwind/sources/bassoon/physics/grothe_amengual_2019_reed_to_room_transfer_functions_acta.pdf"
)
SHA256 = "35ab0f35be1003fbbd33b7c09d89733dc8d53094c8f38ae3595095f0476ac1d5"
OUT = ROOT / "data/datasheets/grothe_2019_fig3.csv"
PAGE = 4  # p. 902
RED, BLACK, BLUE = (0.85, 0.18, 0.12), (0.11, 0.06, 0.0), (0.15, 0.19, 0.5)
ROWS = ("hsr", "hr", "hs_inv")  # top to bottom
COLS = ("Bb1", "F3")  # left to right


def _col(c) -> tuple | None:
    return tuple(round(v, 2) for v in c) if c else None


def _num(s: str) -> float | None:
    try:
        return float(s.replace("−", "-"))
    except ValueError:
        return None


def panels(page) -> list[tuple[str, str, tuple[float, float, float, float]]]:
    """The six axes' rectangles (the clip rectangles, ~192 x 48 pt), named by row and column."""
    rects = sorted(
        {
            tuple(round(v, 1) for v in dr["rect"])
            for dr in page.get_drawings()
            if dr.get("color") is None
            and dr["items"][0][0] == "re"
            and 40 < dr["rect"].height < 60
            and 150 < dr["rect"].width < 250
        },
        key=lambda r: (r[1], r[0]),
    )
    if len(rects) != 6:
        raise RuntimeError(f"expected 6 axes, found {rects}")
    tops = sorted({r[1] for r in rects})
    lefts = sorted({r[0] for r in rects})
    return [(ROWS[tops.index(r[1])], COLS[lefts.index(r[0])], r) for r in rects]


def _ticks(page, ax, vertical: bool) -> list[float]:
    """The axes' tick marks: short solid black lines on the bottom (vertical) or left edge."""
    x0, y0, x1, y1 = ax
    out = set()
    for dr in page.get_drawings():
        r = dr["rect"]
        if (
            _col(dr.get("color")) != BLACK
            or len(dr["items"]) != 1
            or dr.get("dashes") not in (None, "[] 0")
        ):
            continue
        if vertical and r.width < 0.1 and 1 < r.height < 3 and abs(r.y1 - y1) < 0.2:
            out.add(round(r.x0, 2))
        if not vertical and r.height < 0.1 and 1 < r.width < 3 and abs(r.x0 - x0) < 0.2:
            out.add(round(r.y0, 2))
    return sorted(out)


def calibration(page, axes) -> dict:
    """Per column: log10 f = a + b x; per row: dB = c + d y. The tick marks, each read by its
    nearest label (labels only name the ticks; their centres sit up to ~1 pt off)."""
    spans = [
        (sp["text"].strip(), sp["bbox"])
        for blk in page.get_text("dict")["blocks"]
        for ln in blk.get("lines", [])
        for sp in ln["spans"]
    ]
    cal: dict = {}
    for row, col, ax in axes:
        x0, y0, x1, y1 = ax
        if row == "hs_inv":  # the frequency labels sit under the bottom row
            labels = [
                ((b[0] + b[2]) / 2, v)
                for t, b in spans
                if (v := _num(t)) in (0.05, 0.2, 0.5, 1.0)
                and x0 - 15 < b[0] < x1
                and y1 < b[1] < y1 + 8
            ]
            pts = []
            for xt in _ticks(page, ax, vertical=True):
                xl, v = min(labels, key=lambda lv, xt=xt: abs(lv[0] - xt))
                if abs(xl - xt) < 3:
                    pts.append((xt, math.log10(v)))
            if len(pts) != 4:
                raise RuntimeError(f"{col}: frequency ticks {pts}")
            xs, ls = np.array(pts).T
            b_, a_ = np.polyfit(xs, ls, 1)
            res = ls - (a_ + b_ * xs)
            cal[col] = (a_, b_, float(np.max(np.abs(res))))
        if col == "Bb1":
            labels = [
                ((b[1] + b[3]) / 2, v)
                for t, b in spans
                if (v := _num(t)) is not None
                and x0 - 13 < b[2] < x0
                and y0 - 4 < (b[1] + b[3]) / 2 < y1 + 4
            ]
            pts = []
            for yt in _ticks(page, ax, vertical=False):
                yl, v = min(labels, key=lambda lv, yt=yt: abs(lv[0] - yt))
                if abs(yl - yt) < 3:
                    pts.append((yt, v))
            if len(pts) < 3:
                raise RuntimeError(f"{row}: level ticks {pts}")
            ys, vs = np.array(pts).T
            d_, c_ = np.polyfit(ys, vs, 1)
            res = vs - (c_ + d_ * ys)
            cal[row] = (c_, d_, float(np.max(np.abs(res))))
    return cal


def partials_hz(page, axes, cal) -> dict[str, float]:
    """f0 from the dotted harmonic lines (a check on the frequency axis): their frequencies fitted
    as k f0."""
    out = {}
    for row, col, ax in axes:
        if row != "hs_inv":
            continue
        a_, b_, _ = cal[col]
        xs = sorted(
            {
                round(dr["rect"].x0, 2)
                for dr in page.get_drawings()
                if _col(dr.get("color")) == BLACK
                and dr.get("dashes") not in (None, "[] 0")
                and dr["rect"].width < 0.1
                and ax[0] < dr["rect"].x0 < ax[2]
                and abs(dr["rect"].y0 - ax[1]) < 0.2
            }
        )
        f = 1000 * 10 ** (a_ + b_ * np.array(xs))
        k = np.round(f / f[0])
        out[col] = float(np.sum(k * f) / np.sum(k * k))
    return out


def curves(page, axes, cal) -> list[tuple[str, str, str, float, float]]:
    out = []
    for dr in page.get_drawings():
        c = _col(dr.get("color"))
        if c not in (RED, BLACK, BLUE) or len(dr["items"]) < 10:
            continue
        r = dr["rect"]
        hit = [
            (row, col, ax)
            for row, col, ax in axes
            if ax[0] - 1 <= r.x0 and r.x1 <= ax[2] + 1 and ax[1] - 1 <= r.y0 and r.y1 <= ax[3] + 1
        ]
        if len(hit) != 1:
            continue
        row, col, (x0, y0, x1, y1) = hit[0]
        room = {RED: "anechoic", BLACK: "room", BLUE: "both"}[c]
        a_, b_, _ = cal[col]
        c_, d_, _ = cal[row]
        for it in dr["items"]:
            if it[0] != "l":
                continue
            for pt in (it[1], it[2]):
                if y0 + 0.15 < pt.y < y1 - 0.15:
                    out.append((col, row, room, 1000 * 10 ** (a_ + b_ * pt.x), c_ + d_ * pt.y))
    # one point per (curve, x): the blue curve is drawn twice, segments share their ends
    seen, uniq = set(), []
    for rec in sorted(out, key=lambda t: (t[0], t[1], t[2], t[3])):
        key = (rec[0], rec[1], rec[2], round(rec[3], 3), round(rec[4], 3))
        if key not in seen:
            seen.add(key)
            uniq.append(rec)
    return uniq


def load() -> dict[tuple[str, str, str], tuple[np.ndarray, np.ndarray]]:
    """{(note, quantity, room): (f_hz, db)} from the CSV, sorted by frequency."""
    acc: dict = {}
    with OUT.open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            acc.setdefault((r["note"], r["quantity"], r["room"]), []).append(
                (float(r["f_hz"]), float(r["db"]))
            )
    return {k: tuple(np.array(v).T) for k, v in acc.items()}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--overlay", action="store_true", help="plot the digitized curves")
    args = ap.parse_args()
    import pymupdf

    if hashlib.sha256(PDF.read_bytes()).hexdigest() != SHA256:
        raise SystemExit(f"{PDF.name}: not the expected scan")
    page = pymupdf.open(PDF)[PAGE]
    axes = panels(page)
    cal = calibration(page, axes)
    for k, (_, b_, res) in cal.items():
        unit = "pt per decade, residual (decades)" if k in COLS else "dB per pt, residual (dB)"
        print(f"{k:7}: {1 / b_ if k in COLS else b_:8.3f} {unit} {res:.4f}")
    for _, col, (x0, _, x1, _) in axes[:2]:
        a_, b_, _ = cal[col]
        print(f"{col}: axes {1000 * 10 ** (a_ + b_ * x0):.1f}-{1000 * 10 ** (a_ + b_ * x1):.0f} Hz")
    for col, f0 in partials_hz(page, axes, cal).items():
        print(f"{col}: the dotted partials fit k x {f0:.2f} Hz")
    rows = curves(page, axes, cal)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="\n") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["note", "quantity", "room", "f_hz", "db"])
        for note, q, room, f, db in rows:
            w.writerow([note, q, room, f"{f:.2f}", f"{db:.2f}"])
    print(f"{OUT.relative_to(ROOT)}: {len(rows)} points")
    if args.overlay:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        data = load()
        fig, axs = plt.subplots(3, 2, figsize=(11, 8), sharex="col")
        for (note, q, room), (f, db) in data.items():
            ax = axs[ROWS.index(q), COLS.index(note)]
            ax.semilogx(f, db, {"anechoic": "r", "room": "k", "both": "b"}[room], lw=0.7)
            ax.set_title(f"{note} {q}", fontsize=8)
        out = ROOT / "reports/woodwind/bassoon/corners/digitize/grothe_2019_fig3.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out, dpi=110)
        print(out.relative_to(ROOT))


if __name__ == "__main__":
    main()
