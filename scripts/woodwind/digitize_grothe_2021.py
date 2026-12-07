"""Grothe, Amengual Gari & Baskind, DAGA 2021 (Wien, 490-492), Fig. 3: the harmonic spectrum of the
room sound while a bassoonist plays Bb1 (f0 = 58 Hz), read from the PDF's vector paths (no raster).

Fig. 3 (p. 492): a stem plot, one blue stem and filled marker per partial, the level in dB SPL
(-20 .. 80) over a log frequency axis (50 Hz - 22 kHz). The text (p. 491): "the harmonic sound
spectrum as given by the averaged level of the partials resulting from short-term spectral analysis
of the measured sound", recorded in a room ("the instrument placed in a room"; its size, the
receiver's distance and the player's dynamic are not stated) together with the mouthpiece pressure.

Calibration: the decade ticks 10^2 / 10^3 / 10^4 (log10 f linear in x) and the level ticks -20 .. 80
dB named by their labels. A partial's level is its marker's centre; its stem's far end is checked
against it. The legend's sample marker is dropped.

    uv run --extra digitize python scripts/woodwind/digitize_grothe_2021.py

Writes data/datasheets/grothe_2021_fig3.csv (harmonic, f_hz, db_spl).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
PDF = ROOT / (
    "cache/woodwind/sources/bassoon/physics/grothe_amengual_baskind_2021_bassoon_transfer_functions_daga.pdf"
)
SHA256 = "4936750574a7cb6c9e4e41c8db8f9a0d76d696d28aecb712b828817abe910680"
OUT = ROOT / "data/datasheets/grothe_2021_fig3.csv"
PAGE = 2  # p. 492
BLUE = (0.0, 0.45, 0.74)
GREY = (0.15, 0.15, 0.15)  # the axes' ticks
FIG3_BOTTOM_PT = 220.0  # Fig. 4 starts below
F0_HZ = 58.0  # the caption's f0: the first ten partials are numbered by it, the rest by their fit


def _col(c) -> tuple | None:
    return tuple(round(v, 2) for v in c) if c else None


def calibration(page) -> tuple[tuple[float, float], tuple[float, float], dict]:
    """(a, b): log10 f = a + b x; (c, d): dB = c + d y; and the axes' box and residuals."""
    drs = [d for d in page.get_drawings() if d["rect"].y1 < FIG3_BOTTOM_PT]
    ticks = [d["rect"] for d in drs if _col(d.get("color")) == GREY and len(d["items"]) == 1]
    # the plot box: the long grey vertical edges and the -20 dB baseline
    vert = sorted((r for r in ticks if r.width < 0.01 and r.height > 100), key=lambda r: r.x0)
    x0, x1 = vert[0].x0, vert[-1].x0
    y0, y1 = vert[0].y0, vert[0].y1
    spans = [
        (sp["text"].strip(), sp["bbox"])
        for blk in page.get_text("dict")["blocks"]
        for ln in blk.get("lines", [])
        for sp in ln["spans"]
        if sp["bbox"][3] < FIG3_BOTTOM_PT
    ]
    # x: the long (2 pt) ticks on the bottom edge, named by the exponent printed beside "10"
    xt = sorted(
        {
            round(r.x0, 2)
            for r in ticks
            if r.width < 0.01 and 1.5 < r.height < 2.5 and abs(r.y1 - y1) < 0.1
        }
    )
    exps = sorted(
        ((b[0] + b[2]) / 2, int(t)) for t, b in spans if t in ("2", "3", "4") and b[1] > y1
    )
    if len(xt) != 3 or [e for _, e in exps] != [2, 3, 4]:
        raise RuntimeError(f"frequency ticks {xt}, exponents {exps}")
    b_, a_ = np.polyfit(xt, [2.0, 3.0, 4.0], 1)
    res_x = float(np.max(np.abs(np.array([2.0, 3.0, 4.0]) - (a_ + b_ * np.array(xt)))))
    # y: the left ticks, named by the nearest label
    yt = sorted(
        {
            round(r.y0, 2)
            for r in ticks
            if r.height < 0.01 and 1.5 < r.width < 2.5 and abs(r.x0 - x0) < 0.1
        }
    )
    labels = []
    for t, b in spans:
        try:
            v = float(t.replace("−", "-"))
        except ValueError:
            continue
        if b[2] < x0 and x0 - b[2] < 3:
            labels.append(((b[1] + b[3]) / 2, v))
    pts = [(y, min(labels, key=lambda lv, y=y: abs(lv[0] - y))[1]) for y in yt]
    ys, vs = np.array(pts).T
    d_, c_ = np.polyfit(ys, vs, 1)
    res_y = float(np.max(np.abs(vs - (c_ + d_ * ys))))
    box = {"x0": x0, "x1": x1, "y0": y0, "y1": y1, "res_decades": res_x, "res_db": res_y}
    return (float(a_), float(b_)), (float(c_), float(d_)), box


def partials(page, fx, fy, box) -> list[tuple[int, float, float, float]]:
    """(harmonic, f_hz, db_spl, stem_end_db) per marker inside the axes, not the legend's."""
    a_, b_ = fx
    c_, d_ = fy
    drs = [d for d in page.get_drawings() if d["rect"].y1 < FIG3_BOTTOM_PT]
    legend = [
        d["rect"]
        for d in drs
        if _col(d.get("color")) == GREY and len(d["items"]) == 4 and d["rect"].width > 30
    ][0]
    marks = [
        d["rect"]
        for d in drs
        if _col(d.get("fill")) == BLUE
        and d["items"][0][0] == "c"
        and not legend.contains(d["rect"])
    ]
    stems = [
        d["items"][0]
        for d in drs
        if _col(d.get("color")) == BLUE
        and d["items"][0][0] == "l"
        and not legend.contains(d["rect"])
    ]
    base_db = 0.0  # the stems rise from 0 dB
    ends = []
    for it in stems:
        p, q = it[1], it[2]
        far = p if abs((c_ + d_ * p.y) - base_db) > abs((c_ + d_ * q.y) - base_db) else q
        ends.append((far.x, c_ + d_ * far.y))
    ends_x = np.array([e[0] for e in ends])
    out = []
    for r in marks:
        xc, yc = (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2
        f = 10 ** (a_ + b_ * xc)
        db = c_ + d_ * yc
        j = int(np.argmin(np.abs(ends_x - xc)))
        out.append((f, db, ends[j][1]))
    out.sort(key=lambda t: t[0])
    f = np.array([o[0] for o in out])
    k = np.round(f[:10] / F0_HZ)
    f0 = float(np.sum(k * f[:10]) / np.sum(k * k))
    return [(round(fk / f0), fk, db, end) for fk, db, end in out]


def load() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """harmonic, f_hz, db_spl from the CSV."""
    with OUT.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return (
        np.array([int(r["harmonic"]) for r in rows]),
        np.array([float(r["f_hz"]) for r in rows]),
        np.array([float(r["db_spl"]) for r in rows]),
    )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.parse_args()
    import pymupdf

    if hashlib.sha256(PDF.read_bytes()).hexdigest() != SHA256:
        raise SystemExit(f"{PDF.name}: not the expected file")
    page = pymupdf.open(PDF)[PAGE]
    fx, fy, box = calibration(page)
    a_, b_ = fx
    print(
        f"x: {1 / b_:.2f} pt per decade, residual {box['res_decades']:.5f} decades, "
        f"axes {10 ** (a_ + b_ * box['x0']):.1f}-{10 ** (a_ + b_ * box['x1']):.0f} Hz"
    )
    print(f"y: {fy[1]:.4f} dB per pt, residual {box['res_db']:.3f} dB")
    rows = partials(page, fx, fy, box)
    h = np.array([r[0] for r in rows])
    f = np.array([r[1] for r in rows])
    f0 = float(np.sum(h * f) / np.sum(h * h))
    dev = 1200 * np.log2(f / (h * f0))
    stem = np.array([r[3] - r[2] for r in rows])
    print(
        f"{len(rows)} partials, harmonics {h.min()}-{h.max()} (repeats {len(h) - len(set(h))}), "
        f"fit k x {f0:.2f} Hz, |dev| max {np.max(np.abs(dev)):.1f} c; "
        f"marker vs stem end |max| {np.max(np.abs(stem)):.2f} dB"
    )
    if len(set(h)) != len(h):
        raise RuntimeError("two markers on one harmonic")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="\n") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["harmonic", "f_hz", "db_spl"])
        for k, fk, db, _ in rows:
            w.writerow([k, f"{fk:.2f}", f"{db:.2f}"])
    print(f"{OUT.relative_to(ROOT)}: {len(rows)} rows")


if __name__ == "__main__":
    main()
