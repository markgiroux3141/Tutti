"""Digitize Petersen, Colinot, Silva & H.-Turcotte 2021 (JASA 150, 398-409; a Heckel bassoon), the
bassoon's measured reference (docs/woodwind/BASSOON_PLAN.md B0):

- Fig. 2 (middle left): the measured input impedance's peak frequencies for each first-register
  fingering (Bb1-F3), -> ``data/datasheets/petersen_2021_fig2_peaks.csv`` (fingering, rank, f_hz);
- Fig. 7 (the markers right of each panel): every tone hole's distance from the bocal's input and
  whether it is closed or open in the Bb1, Bb2 and F3 fingerings ->
  ``petersen_2021_fig7_holes.csv``;
- Table II (typed from the page): ten holes' radius, chimney and the bore's radius ->
  ``petersen_2021_table2.csv``.

The figures are rasters inside the PDF; the pages are rendered at 600 dpi with pdftoppm (poppler).

    uv run python scripts/woodwind/digitize_petersen_2021.py

Fig. 2: the dots' centres by matching a disc of the markers' size against the ink (local maxima
along each row), x calibrated on the panel's seven 500 Hz gridlines (residuals printed: within +-2.3
Hz), rows on the axis ticks (F3, Bb2, F2, Bb1). One pixel is 1.48 Hz, so a peak is good to about +-1
Hz: +-30 c at 60 Hz, +-4 c at 400 Hz. Fig. 7: the Bb1 panel's red (closed) markers give each hole's
place (calibrated on the panel's frame, 0-2.5 m; Table II's ten holes come back within 1 mm); each
panel's state is the marker's colour at that place (red closed, pink open).
"""

from __future__ import annotations

import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import center_of_mass, gaussian_filter1d, label, maximum_filter
from scipy.ndimage import sum as nd_sum
from scipy.signal import fftconvolve, find_peaks

ROOT = Path(__file__).resolve().parents[2]
PDF = ROOT / "cache/woodwind/sources/bassoon/instrument/petersen_2021_bassoon_tonehole_lattice.pdf"
OUT = ROOT / "data/datasheets"
DPI = 600
NAMES = ("A#1", "B1", "C2", "C#2", "D2", "D#2", "E2", "F2", "F#2", "G2", "G#2", "A2", "A#2", "B2",
         "C3", "C#3", "D3", "D#3", "E3", "F3")  # fmt: skip
# Table II (p. 406): hole, f_res Hz, TL_max dB, x mm (from the bocal's input), a (bore radius) mm, b
# mm, h mm
TABLE2 = (
    (7, 2913, 81, 544, 6.1, 2.4, 27.8),
    (8, 2599, 89, 552, 6.7, 3.5, 30.8),
    (9, 2610, 69, 633, 6.9, 2.7, 31.0),
    (11, 3559, 69, 732, 7.8, 2.5, 22.3),
    (13, 2966, 83, 831, 8.0, 3.1, 26.8),
    (14, 3671, 63, 832, 8.3, 2.1, 21.8),
    (15, 3043, 71, 879, 8.5, 3.5, 25.8),
    (16, 2669, 101, 971, 9.0, 3.6, 29.7),
    (18, 3326, 57, 1121, 10.7, 1.4, 24.7),
    (26, 2747, 82, 1426, 12.6, 7.4, 26.8),
)


def page(n: int, tmp: Path) -> np.ndarray:
    stem = tmp / f"p{n}"
    cmd = ["pdftoppm", "-r", str(DPI), "-png", "-f", str(n), "-l", str(n), str(PDF), str(stem)]
    subprocess.run(cmd, check=True)
    png = next(tmp.glob(f"p{n}*.png"))
    return np.asarray(Image.open(png).convert("RGB")).astype(float)


def fig2(rgb: np.ndarray) -> list[tuple[str, int, float]]:
    im = rgb.mean(axis=2)
    s = DPI / 110  # the panel's box read off the page at 110 dpi
    y0, y1, x0, x1 = int(785 * s), int(910 * s), int(100 * s), int(660 * s)
    sub = im[y0:y1, x0:x1]
    dark = sub < 90
    cand = np.flatnonzero(dark.sum(0) > 0.8 * dark.shape[0])
    left, right = cand.min(), cand.max()
    hl = np.flatnonzero(dark[:, left:right].sum(1) > 0.8 * (right - left))
    top = hl.min()
    ticks = np.flatnonzero(dark[:, left + 3 : left + 25].sum(1) > 15)
    groups = np.split(ticks, np.flatnonzero(np.diff(ticks) > 3) + 1)
    tick_y = [g.mean() for g in groups if g.size and g.mean() > top + 10]
    if len(tick_y) != 4:
        sys.exit(f"Fig. 2: expected 4 axis ticks, found {len(tick_y)}")
    y_top, y_bot = tick_y[0], tick_y[-1]  # F3, Bb1
    pitch = (y_bot - y_top) / 19.0
    strip = 255.0 - sub[int(top + 4) : int(y_top - 16), left + 4 : right - 2].mean(0)
    gl, _ = find_peaks(gaussian_filter1d(strip, 1.0), prominence=3, distance=200)
    gx = gl + left + 4
    grid = 500.0 * np.arange(1, gx.size + 1)
    a, b = np.polyfit(gx, grid, 1)
    resid = np.round(a * gx + b - grid, 1).tolist()
    print(f"Fig. 2: {gx.size} gridlines, residuals {resid} Hz; rows {pitch:.2f} px apart")
    rad = 0.40 * pitch  # the markers' radius
    yy, xx = np.mgrid[-int(rad) - 2 : int(rad) + 3, -int(rad) - 2 : int(rad) + 3]
    disc = (np.hypot(yy, xx) <= rad).astype(float)
    disc -= disc.mean()
    ink = 255.0 - sub
    ink[:, : left + 3] = 0
    ink[:, right - 2 :] = 0
    ink[int(y_bot) + 1 :, :] = 0  # Bb1's dots are cut by the frame's bottom line
    score = fftconvolve(ink, disc[::-1, ::-1], mode="same")
    locmax = (score == maximum_filter(score, size=int(1.2 * rad))) & (score > 0.25 * score.max())
    ys, xs = np.nonzero(locmax)
    rows = []
    for k, name in enumerate(NAMES):
        yc = y_bot - k * pitch - (0.15 * pitch if k == 0 else 0.0)
        sel = np.abs(ys - yc) < 0.35 * pitch
        f = sorted(a * x + b for x in xs[sel] if left + 4 < x < right - 4)
        rows += [(name, r + 1, round(v, 1)) for r, v in enumerate(v for v in f if v < 3990)]
    return rows


def fig7(rgb: np.ndarray) -> list[tuple[float, str, str, str]]:
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    dark = (r < 90) & (g < 90) & (b < 90)
    red = (r > 170) & (g < 90) & (b < 90)
    x_frame = 2000 + int(np.argmax(dark[:, 2000:2450].sum(0)))
    rows = dark[:, x_frame - 1500 : x_frame].sum(1)
    lines = np.flatnonzero(rows > 1300)
    groups = np.split(lines, np.flatnonzero(np.diff(lines) > 3) + 1)
    ys = [int(gr.mean()) for gr in groups]
    if len(ys) != 6:
        sys.exit(f"Fig. 7: expected 3 panels' frames, found {len(ys)} lines")
    panels = [(ys[i], ys[i + 1]) for i in (0, 2, 4)]
    x0, x1 = x_frame + 10, x_frame + 220
    top0, bot0 = panels[0]
    sub = red[top0 - 20 : bot0 + 20, x0:x1]
    lab, n = label(sub)
    cm = center_of_mass(sub, lab, range(1, n + 1))
    sz = nd_sum(sub, lab, range(1, n + 1))
    marks = sorted((y + top0 - 20, x + x0) for (y, x), s in zip(cm, sz, strict=True) if s > 25)
    out = []
    for y, x in marks:
        st = []
        for top, _bot in panels:
            yy, xx = int(round(y - top0 + top)), int(round(x))
            px = rgb[yy - 1 : yy + 2, xx - 1 : xx + 2].reshape(-1, 3).mean(0)
            st.append("closed" if px[1] < 100 else ("open" if px[0] > 200 and px[1] > 120 else "?"))
        out.append((round(2.5 * (y - top0) / (bot0 - top0), 4), *st))
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    print("sha256", hashlib.sha256(PDF.read_bytes()).hexdigest())
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        peaks = fig2(page(4, tmp))
        holes = fig7(page(10, tmp))
    with open(OUT / "petersen_2021_fig2_peaks.csv", "w", encoding="utf-8", newline="\n") as f:
        f.write("fingering,rank,f_hz\n")
        f.writelines(f"{n},{k},{v}\n" for n, k, v in peaks)
    with open(OUT / "petersen_2021_fig7_holes.csv", "w", encoding="utf-8", newline="\n") as f:
        f.write("x_m,bb1,bb2,f3\n")
        f.writelines(f"{x},{a},{b},{c}\n" for x, a, b, c in holes)
    with open(OUT / "petersen_2021_table2.csv", "w", encoding="utf-8", newline="\n") as f:
        f.write("hole,f_res_hz,tl_max_db,x_m,bore_radius_m,hole_radius_m,chimney_m\n")
        f.writelines(
            f"{h},{fr},{tl},{x / 1e3},{a / 1e3},{b / 1e3},{c / 1e3}\n"
            for h, fr, tl, x, a, b, c in TABLE2
        )
    print(f"{len(peaks)} peaks over {len({p[0] for p in peaks})} fingerings; {len(holes)} holes")
    for x, *_ in holes:
        near = [t for t in TABLE2 if abs(t[3] / 1e3 - x) < 0.004]
        if near:
            print(f"  Table II hole {near[0][0]}: {near[0][3]} mm, Fig. 7 {x * 1e3:.1f} mm")


if __name__ == "__main__":
    main()
