"""Digitize Bell's Fig. 2.10 (the Salvi "Orchestra"'s measured string tensions).

The figure is a scatter of '+' markers, one per string, on a page printed rotated by 90 degrees:
tension runs along the page's horizontal (500 N at the left, falling to the right), string number
up the page (00 at the bottom, 44 at the top). The markers are found by correlating the page
image with a plus-shaped kernel, the axes calibrated from the printed tick labels (read by eye on
the 110 dpi render: string 32 at y = 447.5 px, 20.35 px per string; 100 N at x = 548 px,
0.80 px per newton).

Strings whose marker the correlation misses (faint ink) are interpolated from their neighbours
and flagged ``interpolated`` in the CSV. The calibration is by eye: the tolerance is about
+-15 N, and the sum comes out ~4-5 % above Bell's printed 9350 N, so use the values as a
shape and an order of magnitude (the file's provenance sidecar says so).

    uv run --extra digitize python scripts/strings/harp_digitize_bell_tension.py PDF OUT.csv
"""

from __future__ import annotations

import argparse
import io
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

PAGE = 68  # 1-based PDF page of Fig. 2.10
DPI = 110
Y32_PX, PX_PER_STRING = 447.5, 20.35
X100_PX, PX_PER_N = 548.0, 0.80
THRESHOLD = 1450.0
N_STRINGS = 46  # 00, 0, 1 ... 44 (the Salvi's)


def render(pdf: Path) -> np.ndarray:
    import pymupdf

    pix = pymupdf.open(pdf)[PAGE - 1].get_pixmap(dpi=DPI)
    img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("L")
    return 255.0 - np.asarray(img, dtype=float)


def markers(ink: np.ndarray) -> dict[int, float]:
    """String number (-1 is the string called 00) -> tension (N), for the markers found."""
    k = np.zeros((11, 11))
    k[5, :] = 1
    k[:, 5] = 1
    k -= k.mean()
    r = ndimage.correlate(ink, k)
    peaks = (r == ndimage.maximum_filter(r, size=15)) & (r > THRESHOLD)
    out: dict[int, float] = {}
    best: dict[int, float] = {}
    for y, x in zip(*np.nonzero(peaks), strict=True):
        # the plot's area; the nylon / gut and gut / metal dashed lines also correlate, but
        # sit between two markers' rows and are dropped by the row check below
        if not (262 < x < 615 and 190 < y < 1130):
            continue
        s = 32.0 - (y - Y32_PX) / PX_PER_STRING
        n = round(s)
        if abs(s - n) > 0.3:
            continue
        if r[y, x] > best.get(n, 0.0):  # the strongest peak in the string's row
            best[n] = r[y, x]
            out[n] = 100.0 + (X100_PX - x) / PX_PER_N
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("pdf", type=Path)
    ap.add_argument("out", type=Path)
    a = ap.parse_args()
    found = markers(render(a.pdf))
    # the bottom marker (the string called 00) sits below the plot's crop at 1110 px: not
    # found; every string between two found ones is interpolated
    keys = sorted(found)
    rows = []
    for n in range(-1, 45):
        if n in found:
            rows.append((n, found[n], "marker"))
        elif keys[0] < n < keys[-1]:
            t = float(np.interp(n, keys, [found[j] for j in keys]))
            rows.append((n, t, "interpolated"))
        else:
            rows.append((n, found[keys[0]], "assumed_equal_to_neighbour"))
    with a.out.open("w", encoding="utf-8", newline="\n") as f:
        f.write("string_no,tension_n,how\n")
        for n, t, how in rows:
            f.write(f"{'00' if n < 0 else n},{5 * round(t / 5):.0f},{how}\n")
    total = sum(5 * round(t / 5) for _, t, _ in rows)
    print(f"{sum(h == 'marker' for _, _, h in rows)} markers of {N_STRINGS}; total {total} N")


if __name__ == "__main__":
    sys.exit(main())
