"""Digitize Ishibashi & Idogawa 1985 ("Vibration of the reed and the sound pressure at the bocal
entrance in the bassoon", J. Acoust. Soc. Jpn 41(11), 752-758, in Japanese; English captions), the
bassoon reed's measured motion (docs/woodwind/BASSOON_REED_CORNERS_HANDOFF.md step 1):

- **Fig. 8, G2 (98 Hz) loud and soft**: the reed's opening at 2 mm from the tip (an optical
  detector, < 5 us delay, flat 10 Hz-20 kHz, p. 754) and the bocal-entrance pressure corrected for
  the probe microphone's response, artificially blown (Schreiber bassoon, silicone-rubber lips,
  1.6-6.5 kPa). Each trace normalized, max 1 and min 0 (p. 755). **Up is the reed closing**
  (Fig. 7's caption: "Tops of traces of reed vibration ... correspond to smaller reed aperture").
  At the trace's top the reed is fully shut, at its bottom about at its rest opening (p. 755, 3.3
  (2)).
  Loud / soft differ by 3-5 dB at the bocal entrance; the rest openings were 1.1-1.2 mm (loud) and
  0.8 mm (soft) (p. 755).
- **Fig. 12, C2 (65.4 Hz) and E2 (82.4 Hz)**: the power spectra (relative dB) of the reed's
  opening and of the bocal-entrance pressure, 0-4.9 kHz. The text (p. 757) reads E2's opening
  spectrum as a repeated triangular pulse's sinc^4 envelope (Fig. 13), C2's not.

-> ``data/datasheets/ishibashi_1985_fig8_fig12.csv`` (figure, panel, kind, x, y):
- Fig. 8 'rise' / 'fall': the closing pulse's flanks read row by row (the time where the strokes
  cross each level; x ms from the panel's 0, y the normalized trace). The reed and pressure strokes
  coincide on the flanks within the paper's +-0.1 ms (p. 755, 3.3 (1)); the point is the centre of
  their union. 'upper' / 'lower': the two strokes' centres column by column between the pulses
  (the reed is 'upper' there, per the figure's leader lines), where the leader lines don't reach.
- Fig. 12 'envelope': the curve's top edge column by column, + half the stroke (x Hz, y dB re the
  curve's maximum).

The scans are raster (321 dpi page images), read from the PDF's embedded image. Calibration: x from
the tick labels' centres (0 / 5 / 10 / 15 ms; 0-4 kHz), fitted linearly; Fig. 12's y from its tick
marks (10 dB each, "10 dB" drawn on each panel); Fig. 8's y from the strokes' extremes (the
normalization). ``--overlay`` writes the points over each panel for checking by eye
(reports/woodwind/bassoon/corners/digitize/, git-ignored).

    uv run --extra digitize python scripts/woodwind/digitize_ishibashi_1985.py [--overlay]
"""

from __future__ import annotations

import csv
import hashlib
import io
import sys
from pathlib import Path

import numpy as np
import pymupdf
from PIL import Image, ImageDraw
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
PDF = (
    ROOT / "cache/woodwind/sources/bassoon/physics/"
    "ishibashi_idogawa_1985_reed_vibration_bocal_pressure_bassoon_jasj_ja.pdf"
)
OUT = ROOT / "data/datasheets/ishibashi_1985_fig8_fig12.csv"
OVERLAY = ROOT / "reports/woodwind/bassoon/corners/digitize"
SHA256 = "25204608103ec1a5b7593c8156b8b76e3e0d3b29cc38c072dbba5ad324f3bf1a"
DARK = 140  # grey level below which a pixel is ink

# Panels in the page image's pixels: the frame's inner box (x0, y0, x1, y1), found from the frame
# lines (rows / columns with > 300 dark pixels); the tick labels' row band below it.
FIG8_PAGE = 4  # p. 756
FIG8 = {
    "G2_loud": {"box": (221, 358, 705, 698), "labels": (706, 775), "ticks": (0, 5, 10, 15)},
    "G2_soft": {"box": (736, 358, 1220, 698), "labels": (706, 775), "ticks": (0, 5, 10, 15)},
}
FIG12_PAGE = 5  # p. 757
FIG12 = {
    "C2_opening": {"box": (1484, 293, 1963, 625), "labels": (632, 680)},
    "C2_pressure": {"box": (2004, 293, 2482, 625), "labels": (632, 680)},
    "E2_opening": {"box": (1491, 695, 1969, 1027), "labels": (1035, 1085)},
    "E2_pressure": {"box": (2010, 695, 2488, 1027), "labels": (1035, 1085)},
}
FIG12_TICKS_KHZ = (0, 1, 2, 3, 4)


def page_image(doc: pymupdf.Document, page: int) -> np.ndarray:
    x = doc.extract_image(doc[page].get_images()[0][0])
    return np.asarray(Image.open(io.BytesIO(x["image"])).convert("L"))


def label_centres(dark: np.ndarray, rows: tuple[int, int], x0: int, x1: int) -> list[float]:
    """The tick labels under a panel, left to right: digits closer than 4 px make one label."""
    lab, _ = ndimage.label(dark[rows[0] : rows[1], x0 - 30 : x1 + 30])
    comps = sorted(
        (s[1].start + x0 - 30, s[1].stop + x0 - 30)
        for s in ndimage.find_objects(lab)
        if s[0].stop - s[0].start > 15
    )
    groups: list[list[int]] = []
    for a, b in comps:
        if groups and a - groups[-1][1] <= 4:
            groups[-1][1] = max(groups[-1][1], b)
        else:
            groups.append([a, b])
    return [(a + b - 1) / 2 for a, b in groups]


def x_scale(centres: list[float], values: tuple) -> tuple[float, float, float]:
    """px = a + b value, fitted to the first len(values) labels; and the worst residual (px)."""
    c = np.array(centres[: len(values)])
    b, a = np.polyfit(np.array(values, float), c, 1)
    return a, b, float(np.max(np.abs(a + b * np.array(values) - c)))


def runs(row: np.ndarray) -> list[tuple[int, int]]:
    """The dark runs in a boolean row, (start, stop)."""
    d = np.diff(np.concatenate(([0], row.astype(np.int8), [0])))
    return list(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1), strict=True))


def fig8_panel(dark: np.ndarray, spec: dict) -> dict:
    x0, y0, x1, y1 = spec["box"]
    a, b, res = x_scale(label_centres(dark, spec["labels"], x0, x1), spec["ticks"])
    ink = dark[y0:y1, x0:x1].copy()
    ink[:, :3] = ink[:, -3:] = False  # the frame's anti-aliased edge
    ink[:3, :] = ink[-3:, :] = False
    h, w = ink.shape
    # the stroke's half width: the median vertical run of a single stroke between the pulses
    vr = []
    for c in range(w):
        vr += [e - s for s, e in runs(ink[:, c]) if e - s < 15]
    hs = 0.5 * float(np.median(vr))
    tops = [np.flatnonzero(ink[:, c])[0] for c in range(w) if ink[:, c].any()]
    bots = [np.flatnonzero(ink[:, c])[-1] for c in range(w) if ink[:, c].any()]
    top_ref = min(tops) + hs  # the strokes' centre at the trace's max (1) and min (0)
    bot_ref = max(bots) - hs

    def v(r: float) -> float:
        return (bot_ref - r) / (bot_ref - top_ref)

    def ms(cx: float) -> float:
        return (x0 + cx - a) / b

    # the pulses: columns with ink within 12 px of the top
    near = ink[:12].any(axis=0)
    peaks = [(s + e - 1) / 2 for s, e in runs(near)]
    flank = {"rise": [], "fall": []}
    for pc in peaks:
        ipc = int(round(pc))
        for r in range(int(top_ref + 6), int(bot_ref)):
            row = ink[r]
            if row[ipc]:
                continue  # the flanks merge at the top
            for kind, step in (("rise", -1), ("fall", 1)):
                c = ipc
                lim = int(3.0 * b)  # 3 ms
                while 0 < c < w - 1 and not row[c] and abs(c - ipc) < lim:
                    c += step
                if not row[c]:
                    continue
                # the strokes on this flank: dark runs (gaps <= 2 px merged) within 0.8 ms
                # outward of the first ink met; the inner and outer stroke's centres (one
                # merged run of two strokes: its edges + / - the half stroke)
                seg = (
                    row[c : c + step * int(0.8 * b) : step]
                    if step > 0
                    else row[c::-1][: int(0.8 * b)]
                )
                rs = []
                for s_, e_ in runs(seg):
                    if rs and s_ - rs[-1][1] <= 2:
                        rs[-1] = (rs[-1][0], e_)
                    else:
                        rs.append((s_, e_))
                if rs[0][1] - rs[0][0] > 28:  # a flat stretch, not a flank
                    continue
                inner = 0.5 * (rs[0][0] + rs[0][1] - 1)
                outer = 0.5 * (rs[1][0] + rs[1][1] - 1) if len(rs) > 1 else inner
                if len(rs) == 1 and rs[0][1] - rs[0][0] > 3.2 * hs:
                    inner, outer = rs[0][0] + hs - 0.5, rs[0][1] - hs - 0.5
                if len(rs) > 1 and rs[1][1] - rs[0][0] > 28:
                    outer = inner  # the next run is the other stroke's plateau, not a flank
                for tag, off in (("inner", inner), ("outer", outer)):
                    flank[kind].append((ms(c + step * off), v(r), int(round(pc)), tag))
    # the two strokes between the pulses, column by column (the two runs' centres; columns with
    # more runs, where a label's circle or leader line crosses, are left out)
    upper, lower = [], []
    for c in range(w):
        rr = [(s, e) for s, e in runs(ink[:, c]) if e - s < 15]
        if len(rr) == 2 and v(rr[0][0]) < 0.6:  # a label's circle or leader adds runs
            upper.append((ms(c), v(0.5 * (rr[0][0] + rr[0][1] - 1))))
            lower.append((ms(c), v(0.5 * (rr[-1][0] + rr[-1][1] - 1))))
    return {
        "flank": flank,
        "upper": upper,
        "lower": lower,
        "peaks_ms": [ms(p) for p in peaks],
        "px_per_ms": b,
        "label_residual_px": res,
        "half_stroke_px": hs,
        "ref": (top_ref, bot_ref),  # rows in the panel's inner box
        "x_zero": a,
    }


def fig12_panel(dark: np.ndarray, spec: dict) -> dict:
    x0, y0, x1, y1 = spec["box"]
    a, b, res = x_scale(label_centres(dark, spec["labels"], x0, x1), FIG12_TICKS_KHZ)
    # the tick marks on the left frame: rows where the ink runs ~5 px in from the frame; the
    # spacing is the median gap between neighbours 40-60 px apart (the curve, near the frame at
    # the top, and the "10 dB" arrow make stray rows)
    tick_rows = [r for r in range(y0 + 6, y1 - 6) if dark[r, x0 : x0 + 5].sum() >= 4
                 and not dark[r, x0 + 12]]  # fmt: skip
    groups = runs(np.isin(np.arange(y0, y1), tick_rows))
    ticks = [y0 + 0.5 * (s + e - 1) for s, e in groups]
    gaps = [g for g in np.diff(ticks) if 40 <= g <= 60]
    px10 = float(np.median(gaps))
    # the curve's ink: components of 60 px or more (dust specks in the scan are smaller); the
    # frame's inner box starts below its line, so a curve touching the top keeps its top edge
    ink = dark[y0:y1, x0:x1].copy()
    lab, _ = ndimage.label(ink, structure=np.ones((3, 3)))
    size = np.bincount(lab.ravel())
    size[0] = 0
    ink = size[lab] >= 60
    hs = 2.5  # the curve's stroke ~5 px
    env = []
    for c in range(14, ink.shape[1] - 4):
        col = np.flatnonzero(ink[:, c])
        if col.size:
            env.append((c, col[0] + hs))
    top = min(r for _c, r in env)
    # the curve starts at the maximum's level: drop the columns before it first comes within
    # 15 dB of the top (the "10 dB" arrow's ink, left of E2's pressure curve)
    first = next(i for i, (_c, r) in enumerate(env) if r - top < 1.5 * px10)
    env = env[first:]
    pts = [((x0 + c - a) / b * 1e3, -10 * (r - top) / px10) for c, r in env]
    return {"envelope": pts, "px_per_10db": px10, "ticks": ticks, "px_per_khz": b,
            "label_residual_px": res, "x_zero": a, "top_row": top}  # fmt: skip


def main(overlay: bool) -> None:
    raw = PDF.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA256:
        sys.exit(f"{PDF.name}: unexpected bytes")
    doc = pymupdf.open(stream=raw)
    rows = []
    img8 = page_image(doc, FIG8_PAGE)
    for name, spec in FIG8.items():
        p = fig8_panel(img8 < DARK, spec)
        print(
            f"Fig. 8 {name}: {p['px_per_ms']:.2f} px/ms "
            f"(labels +-{p['label_residual_px']:.1f} px), "
            f"pulses at {', '.join(f'{t:.2f}' for t in p['peaks_ms'])} ms, "
            f"{len(p['flank']['rise'])} / {len(p['flank']['fall'])} flank rows"
        )
        for kind in ("rise", "fall"):
            for t, val, pc, tag in p["flank"][kind]:
                rows.append(("8", name, f"{kind}_{tag}_{pc}", round(t, 4), round(val, 4)))
        for kind in ("upper", "lower"):
            for t, val in p[kind]:
                rows.append(("8", name, kind, round(t, 4), round(val, 4)))
        if overlay:
            _overlay8(img8, spec, p, name)
    img12 = page_image(doc, FIG12_PAGE)
    for name, spec in FIG12.items():
        p = fig12_panel(img12 < DARK, spec)
        print(
            f"Fig. 12 {name}: {p['px_per_khz']:.2f} px/kHz (labels +-{p['label_residual_px']:.1f} "
            f"px), {p['px_per_10db']:.2f} px / 10 dB ({len(p['ticks'])} ticks), "
            f"{len(p['envelope'])} columns, span {min(v for _f, v in p['envelope']):.1f} dB"
        )
        for fz, db in p["envelope"]:
            rows.append(("12", name, "envelope", round(fz, 1), round(db, 2)))
        if overlay:
            _overlay12(img12, spec, p, name)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        wr = csv.writer(fh, lineterminator="\n")
        wr.writerow(("figure", "panel", "kind", "x", "y"))
        wr.writerows(rows)
    print(f"-> {OUT.relative_to(ROOT)} ({len(rows)} rows)")


def _overlay8(img: np.ndarray, spec: dict, p: dict, name: str) -> None:
    x0, y0, x1, y1 = spec["box"]
    im = Image.fromarray(img[y0 - 20 : y1 + 20, x0 - 20 : x1 + 20]).convert("RGB")
    dr = ImageDraw.Draw(im)
    top, bot = p["ref"]
    colours = {("rise", "inner"): (255, 0, 0), ("rise", "outer"): (255, 0, 255),
               ("fall", "inner"): (0, 0, 255), ("fall", "outer"): (0, 200, 255)}  # fmt: skip
    pts = [(t, val, colours[(kind, tag)]) for kind in ("rise", "fall")
           for t, val, _pc, tag in p["flank"][kind]]  # fmt: skip
    pts += [(t, val, (0, 160, 0)) for t, val in p["upper"]]
    pts += [(t, val, (255, 140, 0)) for t, val in p["lower"]]
    for t, val, col in pts:
        dr.point((p["x_zero"] + t * p["px_per_ms"] - x0 + 20, bot - val * (bot - top) + 20),
                 fill=col)  # fmt: skip
    OVERLAY.mkdir(parents=True, exist_ok=True)
    im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(OVERLAY / f"fig8_{name}.png")


def _overlay12(img: np.ndarray, spec: dict, p: dict, name: str) -> None:
    x0, y0, x1, y1 = spec["box"]
    im = Image.fromarray(img[y0 - 20 : y1 + 20, x0 - 20 : x1 + 20]).convert("RGB")
    dr = ImageDraw.Draw(im)
    for fz, db in p["envelope"]:
        cx = p["x_zero"] + fz / 1e3 * p["px_per_khz"] - x0 + 20
        cy = p["top_row"] - db / 10 * p["px_per_10db"] + 20
        dr.point((cx, cy), fill=(255, 0, 0))
    OVERLAY.mkdir(parents=True, exist_ok=True)
    im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(OVERLAY / f"fig12_{name}.png")


if __name__ == "__main__":
    main("--overlay" in sys.argv)
