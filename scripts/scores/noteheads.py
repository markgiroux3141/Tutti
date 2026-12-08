"""Find the filled noteheads on a staff over a bar range and name their staff positions.

Step 3 of digitizing a printed score (docs/orchestration/SCORE_DIGITIZING.md): the eye reads
rhythms, accidentals and marks well and line-counting badly, so this does the counting. It
removes everything thinner than about half a staff space (staff lines, stems, slurs, ledger
lines, thin text) by a morphological opening, keeps the blobs the size of a notehead, and gives
each one its step on the staff (0 = the bottom line, 1 = the space above it, -2 = the first
ledger line below) and, with a clef, its letter name before key signature and accidentals.

    python scripts/scores/noteheads.py PAGE.png --first-bar 1 --staff 6 --bars 5-6 --clef treble \
        --out OUT/

Prints the heads bar by bar, left to right (x as a fraction of the bar), and writes the crop
with each head labelled for checking by eye. Stacked heads (a chord) are split by height.
Hollow heads (half and whole notes) are found as rings when big enough; beams are dropped by
shape; a missed or extra head is possible, so read the labelled crop beside the list.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import staff_layout as sl  # noqa: E402

LETTERS = "CDEFGAB"
# the bottom line's letter index (in LETTERS) and octave, per clef
CLEFS = {"treble": (2, 4), "bass": (4, 2), "alto": (3, 3), "tenor": (1, 3), "perc": (2, 4)}


def step_name(step: int, clef: str) -> str:
    i0, o0 = CLEFS[clef]
    k = i0 + step
    return f"{LETTERS[k % 7]}{o0 + k // 7}"


OVAL_MIN = 0.88  # a filled head covers nearly all of the oval inscribed in its box


def oval_fill(mask: np.ndarray) -> float:
    """The share of the oval inscribed in the blob's box that is ink: about 0.95 for a filled
    notehead (a solid tilted oval), lower for scraps of italic letters (p, f), slurs' thick
    middles and flags that survive the opening."""
    h, w = mask.shape
    yy, xx = np.mgrid[0:h, 0:w]
    inside = ((yy + 0.5 - h / 2) / (h / 2)) ** 2 + ((xx + 0.5 - w / 2) / (w / 2)) ** 2 <= 0.8
    return float(mask[inside].mean()) if inside.any() else 0.0


def heads(img: Image.Image, lay: sl.Layout, staff: int, a: int, b: int):
    """[(bar, x fraction in the bar, step, (cx, cy) px)] for staff (0-based) over bars a-b."""
    s = lay.staves[staff]
    sys = lay.system_of(staff)
    x0, x1 = lay.bar_span(sys, a, b)
    sp = s.space
    # up to halfway to the neighbouring staves of the system (their notes aren't this staff's)
    k = sys.staves.index(staff)
    up = lay.staves[sys.staves[k - 1]].bottom if k > 0 else s.top - 12 * sp
    down = lay.staves[sys.staves[k + 1]].top if k + 1 < len(sys.staves) else s.bottom + 12 * sp
    y0 = int(max((up + s.top) / 2, s.top - 6 * sp))
    y1 = int(min((s.bottom + down) / 2, s.bottom + 6 * sp))
    g = np.asarray(img.convert("L").crop((x0, y0, x1, y1)), dtype=np.float32)
    ink = g < 150
    k = max(2, round(0.42 * sp))
    solid = ndimage.binary_opening(ink, structure=np.ones((k, k)))
    lab, n = ndimage.label(solid)
    found = []
    for i, sl_ in enumerate(ndimage.find_objects(lab), 1):
        h = sl_[0].stop - sl_[0].start
        w = sl_[1].stop - sl_[1].start
        area = (lab[sl_] == i).sum()
        if not (0.8 * sp <= w <= 2.0 * sp) or h < 0.55 * sp or area < 0.45 * sp * sp:
            continue
        fill = area / (w * h)
        if fill < 0.5 or (fill > 0.9 and h < 1.0 * sp):
            continue  # a ring or scrap; or a solid rectangle (a whole or half rest)
        if h <= 1.35 * sp and oval_fill(lab[sl_] == i) < OVAL_MIN:
            continue  # not a solid oval: a piece of a letter, a slur's thick middle, a flag
        cx = (sl_[1].start + sl_[1].stop) / 2 + x0
        n_heads = max(1, round(h / (0.95 * sp))) if h > 1.35 * sp else 1
        tops = sl_[0].start + y0
        for j in range(n_heads):
            cy = tops + (j + 0.5) * h / n_heads
            raw = (s.bottom - cy) / (sp / 2)
            found.append((cx, cy, round(raw), raw))
    out = []
    for cx, cy, step, raw in sorted(found):
        for bar in range(a, b + 1):
            bx0, bx1 = lay.bar_span(sys, bar, bar)
            if bx0 <= cx < bx1:
                out.append((bar, (cx - bx0) / (bx1 - bx0), step, (cx, cy), raw))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("page", type=Path)
    ap.add_argument("--first-bar", type=int, default=1)
    ap.add_argument("--staff", type=int, help="1-based, down the page")
    ap.add_argument("--bars", help="default: the staff's (or system's) bars")
    ap.add_argument("--clef", choices=sorted(CLEFS))
    ap.add_argument(
        "--system",
        type=int,
        help="list every staff of this system (1-based); with --clefs, one clef per staff, "
        "comma-separated (e.g. treble,treble,alto,bass)",
    )
    ap.add_argument("--clefs", help="with --system")
    ap.add_argument("--out", type=Path, help="write the labelled crop here")
    ap.add_argument("--zoom", type=float, default=1.0)
    a = ap.parse_args()

    img = Image.open(a.page)
    lay = sl.layout(img, a.first_bar)
    if a.system:
        sys_ = lay.systems[a.system - 1]
        clefs = a.clefs.split(",") if a.clefs else [None] * len(sys_.staves)
        if len(clefs) != len(sys_.staves):
            ap.error(f"system {a.system} has {len(sys_.staves)} staves, {len(clefs)} clefs given")
        b0, b1 = (
            sl.parse_range(a.bars) if a.bars else (sys_.first_bar, sys_.first_bar + sys_.n_bars - 1)
        )
        for k, clef in zip(sys_.staves, clefs, strict=True):
            hs = heads(img, lay, k, b0, b1)
            print(f"-- staff {k + 1} ({clef or 'steps'})")
            for bar in range(b0, b1 + 1):
                row = [
                    f"{x:.2f}:" + (step_name(st, clef) if clef else str(st)) + f"({raw:+.1f})"
                    for b, x, st, _, raw in hs
                    if b == bar
                ]
                print(f"  bar {bar}: " + ("  ".join(row) if row else "-"))
        return
    if not a.staff:
        ap.error("--staff or --system")
    sys_ = lay.system_of(a.staff - 1)
    b0, b1 = (
        sl.parse_range(a.bars) if a.bars else (sys_.first_bar, sys_.first_bar + sys_.n_bars - 1)
    )
    hs = heads(img, lay, a.staff - 1, b0, b1)
    for bar in range(b0, b1 + 1):
        row = [
            f"{x:.2f}:{st}" + (f"={step_name(st, a.clef)}" if a.clef else "") + f"({raw:+.1f})"
            for b, x, st, _, raw in hs
            if b == bar
        ]
        print(f"bar {bar}: " + ("  ".join(row) if row else "-"))
    if a.out:
        c = sl.crop(img, lay, [a.staff - 1], b0, b1, zoom=1.0).convert("RGB")
        s = lay.staves[a.staff - 1]
        x0, _ = lay.bar_span(lay.system_of(a.staff - 1), b0, b1)
        ox, oy = max(0, x0 - int(s.space)), max(0, int(s.top - 5 * s.space))
        d = ImageDraw.Draw(c)
        for _, _, st, (cx, cy), _ in hs:
            label = step_name(st, a.clef) if a.clef else str(st)
            d.ellipse([cx - ox - 4, cy - oy - 4, cx - ox + 4, cy - oy + 4], outline=(255, 0, 0))
            d.text((cx - ox - 8, cy - oy + s.space), label, fill=(255, 0, 0))
        if a.zoom != 1:
            c = c.resize((int(c.width * a.zoom), int(c.height * a.zoom)), Image.LANCZOS)
        a.out.mkdir(parents=True, exist_ok=True)
        p = a.out / f"{a.page.stem}_heads_st{a.staff}_b{b0}-{b1}.png"
        c.save(p)
        print(f"-> {p}")


if __name__ == "__main__":
    main()
