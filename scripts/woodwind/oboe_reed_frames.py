"""The oboe reed's stroboscopic frames, read from the user's hand traces (docs/woodwind/double_reed/
high speed camera oboe reed/: Fuks & Sarvat's videostroboscopy, G#4, the reed sucked from the bore's
end, no lips; traces from scripts/woodwind/reed_trace_tool.py).

Per frame, levelled on its corners (the corner line horizontal, u 0 at the left corner, 1 at the
right; heights in units of the corner-to-corner width, + up):
  - the slit's gap across the tip (between the blades' inner edges) and its open length;
  - the open area (the gap integrated over u) and its centroid (0.5 = centred);
  - the slit's centre line against the corner line (the "S": its tilt and its bend);
  - the gap's shape against a lens (the gap / its maximum, compared with the mean shape).

    uv run python scripts/woodwind/oboe_reed_frames.py

Writes reports/woodwind/oboe/reed_frames/frames.json and overlay.png (the traces on the frames).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "docs/woodwind/double_reed/high speed camera oboe reed"
OUT = ROOT / "reports/woodwind/oboe/reed_frames"
EDGES = ("upper_outer", "upper_inner", "lower_inner", "lower_outer")
COLOURS = {"upper_outer": (255, 85, 85), "upper_inner": (255, 176, 64),
           "lower_inner": (64, 208, 255), "lower_outer": (96, 128, 255)}  # fmt: skip
U = np.linspace(0.0, 1.0, 201)


def catmull_rom(pts: np.ndarray, n: int = 40) -> np.ndarray:
    """The tool's curve: Catmull-Rom through the points (as drawn, via Bezier segments)."""
    if len(pts) < 3:
        return pts
    out = []
    for i in range(len(pts) - 1):
        p0, p1 = pts[max(i - 1, 0)], pts[i]
        p2, p3 = pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        c1, c2 = p1 + (p2 - p0) / 6, p2 - (p3 - p1) / 6
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(
            (1 - t) ** 3 * p1 + 3 * (1 - t) ** 2 * t * c1 + 3 * (1 - t) * t**2 * c2 + t**3 * p2
        )
    out.append(pts[-1:])
    return np.vstack(out)


def level(pts: np.ndarray, cl: np.ndarray, cr: np.ndarray) -> np.ndarray:
    """Image px -> (u, height up) in units of the corner-to-corner width."""
    d = cr - cl
    w = float(np.hypot(*d))
    ex, ey = d / w, np.array([d[1], -d[0]]) / w  # along; up (the image's y is down)
    q = pts - cl
    return np.stack([q @ ex / w, q @ ey / w], axis=1)


def on_u(c: np.ndarray) -> np.ndarray:
    """A levelled curve as height(u) on U (nan outside its span)."""
    o = np.argsort(c[:, 0])
    u, h = c[o, 0], c[o, 1]
    return np.interp(U, u, h, left=np.nan, right=np.nan)


def frame(v: dict) -> dict:
    cl, cr = (np.array(p, float) for p in v["corners"])
    lev = {k: level(catmull_rom(np.array(v[k], float)), cl, cr) for k in EDGES if len(v.get(k, []))}
    h = {k: on_u(c) for k, c in lev.items()}
    gap = h["upper_inner"] - h["lower_inner"]
    gap_c = np.where(np.isfinite(gap), np.maximum(gap, 0.0), 0.0)
    area = float(np.trapezoid(gap_c, U))
    mid = 0.5 * (h["upper_inner"] + h["lower_inner"])
    ok = np.isfinite(mid)
    tilt = np.polyfit(U[ok], mid[ok], 1) if ok.sum() > 10 else [np.nan, np.nan]
    bend = np.polyfit(U[ok] - 0.5, mid[ok], 3) if ok.sum() > 10 else [np.nan] * 4
    thr = 0.1 * gap_c.max() if gap_c.max() > 0 else np.inf
    openu = U[gap_c > thr]
    return {
        "width_px": float(np.hypot(*(cr - cl))),
        "tilt_deg_image": float(np.degrees(np.arctan2(-(cr - cl)[1], (cr - cl)[0]))),
        "area_w2": area,
        "gap_max_w": float(gap_c.max()),
        "u_gap_max": float(U[np.argmax(gap_c)]),
        "centroid_u": float(np.trapezoid(gap_c * U, U) / area) if area > 0 else None,
        "open_from_to_u": [float(openu.min()), float(openu.max())] if openu.size else None,
        "mid_slope_deg": float(np.degrees(np.arctan(tilt[0]))),
        "mid_at_u": {
            f"{u:.2f}": float(np.interp(u, U[ok], mid[ok])) for u in (0.1, 0.25, 0.5, 0.75, 0.9)
        }
        if ok.sum() > 10
        else None,
        "mid_cubic": [float(x) for x in bend],
        "edge_thickness_w": {
            "upper": float(np.nanmedian(h["upper_outer"] - h["upper_inner"])),
            "lower": float(np.nanmedian(h["lower_inner"] - h["lower_outer"])),
        },
        "gap_u": gap.tolist(),
        "edges_u": {k: x.tolist() for k, x in h.items()},
    }


def overlay(traces: dict, path: Path) -> None:
    from PIL import Image, ImageDraw

    tiles = []
    for name, v in traces.items():
        im = Image.open(SRC / name).convert("RGB")
        d = ImageDraw.Draw(im)
        for k in EDGES:
            if len(v.get(k, [])) > 1:
                c = catmull_rom(np.array(v[k], float))
                d.line([tuple(p) for p in c], fill=COLOURS[k], width=2)
        cl, cr = v["corners"]
        d.line([tuple(cl), tuple(cr)], fill=(160, 255, 96), width=1)
        d.text((10, 10), name, fill=(255, 255, 0))
        im = im.resize((640, int(im.height * 640 / im.width)))
        tiles.append(im)
    cols = 2
    rows = (len(tiles) + cols - 1) // cols
    h = max(t.height for t in tiles)
    m = Image.new("RGB", (640 * cols, h * rows))
    for i, t in enumerate(tiles):
        m.paste(t, ((i % cols) * 640, (i // cols) * h))
    m.save(path)


def main() -> None:
    traces = json.loads((SRC / "traces.json").read_text(encoding="utf-8"))["frames"]
    OUT.mkdir(parents=True, exist_ok=True)
    rows = {k: frame(v) for k, v in traces.items()}
    overlay(traces, OUT / "overlay.png")
    print("frame | tilt deg (image) | area x1e3 w^2 | gap max x1e3 w at u | centroid u | open u | "
          "centre line re corners x1e3 w at u .10 .25 .50 .75 .90 | its slope deg | "
          "edge thick x1e3 w")  # fmt: skip
    for k, r in rows.items():
        m = r["mid_at_u"] or {}
        o = r["open_from_to_u"] or [np.nan, np.nan]
        print(f"{k:6} | {r['tilt_deg_image']:+5.2f} | {1e3 * r['area_w2']:6.2f} | "
              f"{1e3 * r['gap_max_w']:5.1f} at {r['u_gap_max']:.2f} | "
              f"{r['centroid_u'] or np.nan:.3f} | "
              f"{o[0]:.2f}-{o[1]:.2f} | " + " ".join(f"{1e3 * x:+6.1f}" for x in m.values())
              + f" | {r['mid_slope_deg']:+5.2f} | {1e3 * r['edge_thickness_w']['upper']:4.1f} "
              f"{1e3 * r['edge_thickness_w']['lower']:4.1f}")  # fmt: skip
    print("\nthe gap across the tip (x1e3 of the width), u 0.05 ... 0.95:")
    us = np.arange(0.05, 0.96, 0.05)
    print("frame  " + " ".join(f"{u:5.2f}" for u in us))
    for k, r in rows.items():
        g = np.interp(us, U, np.nan_to_num(np.array(r["gap_u"], float), nan=0.0))
        print(f"{k:6} " + " ".join(f"{1e3 * x:5.1f}" for x in g))
    doc = {"source": str(SRC.relative_to(ROOT)), "rows": rows}
    (OUT / "frames.json").write_text(json.dumps(doc, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
