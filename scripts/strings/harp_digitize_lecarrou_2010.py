"""Digitize Le Carrou, Leclere & Gautier, JASA 127(5), 3203-3211 (2010), Fig. 2: the harp's
radiated pressure per unit force, |P/F|, at the microphone 1.4 m up in the strings' plane on the
board's normal (2.35 m from the turntable's axis), the shaker at S2.

The page is rendered at 300 dpi (pdftoppm). The axes are found from their ticks (100 Hz at the left
axis, 84 px per 100 Hz; 60 dB at y = 76.5 px, 10.6 px per dB). The black curve is followed column
by column; the blue circles and the dashed range boundary are skipped. An overlay PNG (the figure
with the trace in red) goes to the git-ignored cache/harp/ for checking by eye.

    uv run python scripts/strings/harp_digitize_lecarrou_2010.py [--pdf PATH]
"""

from __future__ import annotations

import argparse
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parents[2]
PDF = REPO / "cache" / "sources" / "harp" / "physics" / "lecarrou_2010_harp_radiation.pdf"
OUT = REPO / "data" / "datasheets" / "lecarrou_2010_fig2_frf.csv"
CROP = (230, 120, 1270, 820)  # Fig. 2 on page 3 at 300 dpi
X100, PX_HZ = 132.0, 0.84  # in the crop: 100 Hz at the left axis, 84 px per 100 Hz
Y60, PX_DB = 76.5, 10.6  # 60 dB, 53 px per 5 dB
DASHED = range(276, 283)  # the range boundary at ~270 Hz
TOP = 48  # below the '1' / '2' range labels


def digitize(png: Path, overlay: Path | None = None) -> list[tuple[float, float, float, float]]:
    im = Image.open(png).convert("RGB").crop(CROP)
    a = np.asarray(im).astype(int)
    dark = (a[..., 0] < 110) & (a[..., 1] < 110) & (a[..., 2] < 110)
    h = dark.shape[0]
    y_axis = h // 2 + int(np.argmax(dark[h // 2 : h - 120].sum(axis=1)))
    x_axis = int(np.argmax(dark[40:y_axis, : dark.shape[1] // 4].sum(axis=0)))
    bot = y_axis - 10  # above the x ticks (the 850 Hz notch is clipped there, ~24.5 dB)
    out, pts, prev = [], [], None
    for x in range(x_axis + 10, 888):
        if x in DASHED:
            continue
        ys = np.nonzero(dark[TOP:bot, x])[0] + TOP
        if ys.size == 0:
            continue
        runs = np.split(ys, np.nonzero(np.diff(ys) > 2)[0] + 1)
        if prev is None:
            ys = max(runs, key=len)
        else:
            p = prev
            ys = min(runs, key=lambda rn, p=p: max(rn.min() - p[1], p[0] - rn.max(), 0))
        prev = (ys.min(), ys.max())
        lv = 60 - (ys - Y60) / PX_DB
        mid = 0.5 * (lv.max() + lv.min())
        out.append((100 + (x - X100) / PX_HZ, mid, float(lv.min()), float(lv.max())))
        pts.append((x, int(round(Y60 + (60 - mid) * PX_DB))))
    if overlay is not None:
        d = ImageDraw.Draw(im)
        d.line(pts, fill=(255, 0, 0), width=1)
        im.save(overlay)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pdf", type=Path, default=PDF)
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        stem = Path(tmp) / "p"
        subprocess.run(
            ["pdftoppm", "-f", "3", "-l", "3", "-r", "300", "-png", str(a.pdf), str(stem)],
            check=True,
            capture_output=True,
        )
        png = next(Path(tmp).glob("p-*.png"))
        overlay = REPO / "cache" / "harp" / "lecarrou_2010_fig2_overlay.png"  # git-ignored
        overlay.parent.mkdir(parents=True, exist_ok=True)
        rows = digitize(png, overlay)
    lines = ["frequency_hz,level_db_re_2e-5_pa_n,column_min_db,column_max_db"]
    lines += [f"{f:.1f},{m:.2f},{lo:.2f},{hi:.2f}" for f, m, lo, hi in rows]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(rows)} points -> {OUT}")


if __name__ == "__main__":
    main()
