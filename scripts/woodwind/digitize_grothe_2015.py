"""Digitize Grothe 2015 ("Parameter ranges for artificial bassoon playing", Proc. Third Vienna Talk
on Music Acoustics, 64-69), the bassoon player's measured working points
(docs/woodwind/BASSOON_PLAN.md B0 / B3):

- Fig. 3 (a) the mouth pressure pm and (b) the lip force Fl that play each note Bb1-D5 in tune on
  five bassoon-bocal combinations (four German bassoons; one synthetic reed, the lip at 10.75 mm
  from the tip);
- Fig. 4 (a) the reed pressure's rms and (b) the time-averaged flow for those regimes,

-> ``data/datasheets/grothe_2015_fig3_fig4.csv`` (note, midi, bassoon, quantity, stat, value, flag).
Each bassoon and note has a mean (black marker) and the range over every in-tune (pm, Fl) pair,
softest to loudest (grey bar with grey end markers).

The figures are vector drawings in the PDF, so the markers are read from its drawing stream
(PyMuPDF, ``uv sync --extra digitize``), not from a raster: a marker's centre is exact to the PDF's
precision. x: the dotted gridlines stand at the natural notes (a semitone 5.354 pt), named by the
tick labels under them; the five bassoons sit at fixed offsets from each note (bsn1 -1.33 pt ...
bsn5 +1.33), each with its own marker shape (circle, square, cross, dot, triangle), which the script
cross-checks. y: the tick marks, named by their labels. The bsn1 and bsn5 means are also drawn as
polylines; their vertices are checked against the markers.

    uv run --extra digitize python scripts/woodwind/digitize_grothe_2015.py

Flags: ``clipped`` (a range bar runs into the panel's top: the value is at least the one given; Fig.
3(a) is cropped at 10 kPa by the author, "blowing pressures larger than 10 kPa are unrealistically
high"); ``hidden`` (drawn in the PDF but covered in print by the next figure's white background:
Fig. 3(b)'s right edge past C5).
"""

from __future__ import annotations

import csv
import hashlib
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pymupdf

ROOT = Path(__file__).resolve().parents[2]
PDF = (
    ROOT / "cache/woodwind/sources/bassoon/physics/"
    "grothe_2015_parameter_ranges_artificial_bassoon_playing_viennatalk.pdf"
)
OUT = ROOT / "data/datasheets/grothe_2015_fig3_fig4.csv"
RENDER_DPI = 600
PAGE = 3  # p. 67 of the proceedings, the PDF's 4th page
NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
SHAPES = ("circle", "square", "cross", "dot", "triangle")  # bsn1 .. bsn5 (the legends)
PANELS = {  # the axes' white background (x0, y0) -> quantity, unit scale to SI
    (53.6, 66.2): ("pm_pa", 1e3),
    (53.6, 193.6): ("lip_n", 1.0),
    (303.0, 66.3): ("pr_rms_pa", 1e3),
    (303.0, 195.4): ("flow_m3s", 1e-4),
}


def midi(name: str) -> int:
    name = name.replace("Bb", "A#").replace("Eb", "D#")
    return 12 * (int(name[-1]) + 1) + NAMES.index(name[:-1])


def note(m: int) -> str:
    return f"{NAMES[m % 12]}{m // 12 - 1}"


def grey(c) -> bool:
    return c is not None and 0.5 < c[0] < 0.95


def black(c) -> bool:
    return c is not None and c[0] < 0.2


def shape(d: dict) -> str | None:
    """A marker's shape from its path, or None if it's no marker."""
    kinds = tuple(i[0] for i in d["items"])
    r = d["rect"]
    if r.width > 4 or r.height > 4:
        return None
    if kinds == ("re",):
        return "square"
    if kinds == ("c", "c", "c", "c"):
        return "dot" if d["type"] == "f" else "circle"
    if kinds == ("l", "l", "l"):
        return "triangle"
    if kinds == ("l",) and r.width > 0.3 and r.height > 0.3:
        return "cross"  # one stroke of the 'x': two diagonal lines, merged below
    return None


def axes(dr: list[dict]) -> list[tuple[pymupdf.Rect, str, float]]:
    out = []
    for d in dr:
        r = d["rect"]
        if d["type"] == "f" and d.get("fill") == (1.0, 1.0, 1.0) and 200 < r.width < 240:
            for (x0, y0), (q, sc) in PANELS.items():
                if abs(r.x0 - x0) < 0.5 and abs(r.y0 - y0) < 0.5:
                    out.append((r, q, sc))
    if len(out) != 4:
        sys.exit(f"expected 4 panels, found {len(out)}")
    return out


def x_calibration(dr, words, ax) -> tuple[float, float]:
    """x = x0 + k (midi - 34): the dotted gridlines named by the labels under them."""
    gx = sorted(
        {
            round(d["rect"].x0, 3)
            for d in dr
            if (d.get("dashes") or "").startswith("[ .31967")
            and d["rect"].width < 0.01
            and abs(d["rect"].y0 - ax.y0) < 2.5
            and abs(d["rect"].y1 - ax.y1) < 0.5
            and ax.x0 < d["rect"].x0 < ax.x1
        }
    )
    labels = [
        (0.5 * (w[0] + w[2]), w[4])
        for w in words
        if ax.y1 < w[1] < ax.y1 + 8 and ax.x0 - 6 < w[0] < ax.x1 and w[4][:1] in "ABCDEFG"
    ]
    pts = []
    for xc, name in labels:
        g = min(gx, key=lambda v: abs(v - xc))
        if abs(g - xc) < 1.5:
            pts.append((midi(name) - 34, g))
    n, x = np.array(pts, float).T
    k, x0 = np.polyfit(n, x, 1)
    res = x - (x0 + k * n)
    print(
        f"  x: {len(pts)} named gridlines, {k:.4f} pt a semitone, residuals max "
        f"{np.abs(res).max():.4f} pt; {len(gx)} gridlines"
    )
    # every gridline must be a natural note (or the axis' first, Bb1)
    for g in gx:
        m = 34 + round((g - x0) / k)
        if ("#" in note(m) and m != 34) or abs(g - (x0 + k * (m - 34))) > 0.05:
            sys.exit(f"gridline {g} is no natural note ({note(m)})")
    return x0, k


def y_calibration(dr, words, ax) -> tuple[float, float]:
    """value = a + b y: the tick marks on the left axis, named by their labels."""
    ticks = sorted(
        {
            round(d["rect"].y0, 3)
            for d in dr
            if black(d.get("color"))
            and d["rect"].height < 0.01
            and abs(d["rect"].x0 - ax.x0) < 0.05
            and 1.0 < d["rect"].width < 4
        }
    )
    labels = []
    for w in words:
        try:
            v = float(w[4])
        except ValueError:
            continue
        if ax.x0 - 12 < w[2] < ax.x0 and ax.y0 - 6 < w[1] < ax.y1 + 2:
            labels.append((0.5 * (w[1] + w[3]), v))
    pts = []
    for yc, v in labels:
        t = min(ticks, key=lambda y: abs(y - yc))
        if abs(t - yc) < 2.5:
            pts.append((t, v))
    y, v = np.array(pts, float).T
    b, a = np.polyfit(y, v, 1)
    res = v - (a + b * y)
    print(
        f"  y: {len(pts)} named ticks {sorted(set(v.tolist()))}, residuals max "
        f"{np.abs(res).max():.2e}"
    )
    return a, b


def hidden(pt: tuple[float, float], ink: np.ndarray) -> bool:
    """No ink within 0.3 pt of the marker's centre on the page as printed (600 dpi)."""
    s = RENDER_DPI / 72
    x, y = int(round(pt[0] * s)), int(round(pt[1] * s))
    return bool(ink[y - 2 : y + 3, x - 2 : x + 3].min() > 250)


def read_panel(dr, words, ax, covers):
    x0, k = x_calibration(dr, words, ax)
    a, b = y_calibration(dr, words, ax)
    offs = k * np.array([-0.25, -0.125, 0.0, 0.125, 0.25])  # bsn1 .. bsn5

    def where(xc: float) -> tuple[int, int, float]:
        m = 34 + round((xc - x0) / k)
        off = xc - (x0 + k * (m - 34))
        j = int(np.argmin(np.abs(offs - off)))
        return m, j, off - offs[j]

    # the legend: markers left of / right of the 'bsn' words, inside the panel
    leg = [w for w in words if w[4].startswith("bsn") and ax.contains(pymupdf.Point(w[0], w[1]))]
    leg_box = None
    if leg:
        leg_box = pymupdf.Rect(
            min(w[0] for w in leg) - 25,
            min(w[1] for w in leg) - 3,
            max(w[2] for w in leg) + 1,
            max(w[3] for w in leg) + 3,
        )
    marks = defaultdict(list)  # (midi, bsn, black?) -> [y]
    cross = defaultdict(list)
    bad = 0
    for d in dr:
        s = shape(d)
        r = d["rect"]
        c = d.get("color") if d["type"] != "f" else d.get("fill")
        if s is None or not (black(c) or grey(c)):
            continue
        xc, yc = 0.5 * (r.x0 + r.x1), 0.5 * (r.y0 + r.y1)
        if not ax.contains(pymupdf.Point(xc, yc)) or (
            leg_box and leg_box.contains(pymupdf.Point(xc, yc))
        ):
            continue
        if s == "cross":
            cross[(round(xc, 2), round(yc, 2), black(c))].append(d)
            continue
        m, j, err = where(xc)
        if SHAPES[j] != s or abs(err) > 0.3:
            bad += 1
            continue
        marks[(m, j, black(c))].append((yc, hidden((xc, yc), covers)))
    for (xc, yc, blk), ds in cross.items():  # an 'x' is two strokes with one centre
        if len(ds) != 2:
            bad += 1
            continue
        m, j, err = where(xc)
        if SHAPES[j] != "cross" or abs(err) > 0.3:
            bad += 1
            continue
        marks[(m, j, blk)].append((yc, hidden((xc, yc), covers)))
    # the range bars: grey vertical lines
    bars = {}
    for d in dr:
        r = d["rect"]
        if (
            grey(d.get("color"))
            and tuple(i[0] for i in d["items"]) == ("l",)
            and r.width < 0.01
            and r.height > 0.5
            and ax.contains(pymupdf.Point(r.x0, 0.5 * (r.y0 + r.y1)))
        ):
            m, j, err = where(r.x0)
            if abs(err) < 0.2:
                bars[(m, j)] = (r.y0, r.y1)
    if bad:
        print(f"  {bad} markers off their bassoon's place or shape (skipped)")
    return marks, bars, (x0, k), (a, b)


def polylines(dr, ax, xk, ab):
    """The bsn1 (solid) and bsn5 (dashed) means' polylines: {(midi, bsn): value}."""
    x0, k = xk
    a, b = ab
    out = {}
    for d in dr:
        if len(d["items"]) < 10 or not black(d.get("color")):
            continue
        if not ax.intersects(d["rect"]):
            continue
        j = 4 if (d.get("dashes") or "[] 0").strip() not in ("[] 0", "") else 0
        pts = [d["items"][0][1]] + [it[2] for it in d["items"]]
        for p in pts:
            m = 34 + round((p.x - x0) / k)
            out[(m, j)] = a + b * p.y
    return out


def main() -> None:
    print("sha256", hashlib.sha256(PDF.read_bytes()).hexdigest())
    pg = pymupdf.open(PDF)[PAGE]
    dr = pg.get_drawings()
    words = pg.get_text("words")
    pix = pg.get_pixmap(dpi=RENDER_DPI, colorspace=pymupdf.csGRAY)
    covers = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width)
    rows = []
    for ax, qty, sc in axes(dr):
        print(qty)
        marks, bars, xk, ab = read_panel(dr, words, ax, covers)
        a, b = ab
        poly = polylines(dr, ax, xk, ab)
        dev = []
        for (m, j, blk), ys in sorted(marks.items()):
            if blk:
                if len(ys) != 1:
                    sys.exit(f"{qty} {note(m)} bsn{j + 1}: {len(ys)} means")
                y, hid = ys[0]
                v = a + b * y
                if (m, j) in poly:
                    dev.append(abs(poly[(m, j)] - v))
                rows.append((m, j, qty, "mean", v * sc, "hidden" if hid else ""))
            else:
                ys = sorted(ys)
                bar = bars.get((m, j))
                if bar is None and len(ys) in (1, 2):  # a bar too short to draw (or none)
                    bar = (ys[0][0], ys[-1][0])
                if bar is None or len(ys) not in (1, 2):
                    sys.exit(f"{qty} {note(m)} bsn{j + 1}: {len(ys)} range markers, bar {bar}")
                top, bot = bar
                # each end has its marker, unless it lies on the frame (the marker's centre on
                # the axis line): the top cropped by the author, the foot at the axis' 0
                clip = top <= ax.y0 + 0.1
                floor = bot >= ax.y1 - 0.1
                ends = {"max": top, "min": bot}
                hid = {}
                for stat, y_end in ends.items():
                    near = [h for y, h in ys if abs(y - y_end) < 0.05]
                    if not near and not (clip if stat == "max" else floor):
                        sys.exit(
                            f"{qty} {note(m)} bsn{j + 1}: no marker at the bar's {stat} "
                            f"{y_end:.2f} ({[round(y, 2) for y, _ in ys]})"
                        )
                    hid[stat] = bool(near and near[0])
                if any(abs(y - top) >= 0.05 and abs(y - bot) >= 0.05 for y, _ in ys):
                    sys.exit(f"{qty} {note(m)} bsn{j + 1}: a range marker off its bar")
                for stat in ("min", "max"):
                    flag = ";".join(
                        f
                        for f in (
                            "hidden" if hid[stat] else "",
                            "clipped" if stat == "max" and clip else "",
                        )
                        if f
                    )
                    rows.append((m, j, qty, stat, (a + b * ends[stat]) * sc, flag))
        n_mean = sum(1 for r in rows if r[2] == qty and r[3] == "mean")
        n_rng = sum(1 for r in rows if r[2] == qty and r[3] == "max")
        print(
            f"  {n_mean} means, {n_rng} ranges; polyline vertices vs markers: "
            f"{len(dev)} checked, max {max(dev) if dev else math.nan:.2e}"
        )
    rows.sort(key=lambda r: (r[2], r[0], r[1], r[3]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(("note", "midi", "bassoon", "quantity", "stat", "value", "flag"))
        for m, j, qty, stat, v, flag in rows:
            w.writerow((note(m), m, f"bsn{j + 1}", qty, stat, f"{v:.6g}", flag))
    print(f"-> {OUT} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
