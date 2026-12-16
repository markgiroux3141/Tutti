"""The horn's bore from the measured profile of a Paxman 40's B flat tubing
(docs/brass/HORN_PLAN.md,
HN0): Benoit & Chick 2006, Fig. 1 (data/datasheets/benoit_chick_2006_fig1_paxman40_bflat_bore.csv:
the mouthpiece and the bell by mechanical measurement, the tubing between by pulse reflectometry).

The figure's curve is a plot at 0.97 mm x 0.11 mm a pixel, so the digitized points are a
staircase. Cleaned here into the profile ``tutti/brass/horn.py`` holds (``PROFILE``):

- the mouthpiece (mechanical, to 48 mm): one radius per distance (the rim's face is the first);
- the tubing (reflectometry, 54-2520 mm): a running median over 5 points (one pixel of jitter),
  then the fewest knots that keep the line within ``TOL_TUBE_M`` of it;
- the bell (mechanical, from 2540 mm): the fewest knots within ``TOL_BELL_M`` (measured across
  the line: the flare is steep).

    uv run python scripts/brass/horn_bore.py          # print the profile's figures
    uv run python scripts/brass/horn_bore.py --write  # -> config/brass/horn_bore.json
    uv run python scripts/brass/horn_bore.py --check  # compare with the file
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

CSV = ROOT / "data" / "datasheets" / "benoit_chick_2006_fig1_paxman40_bflat_bore.csv"
OUT = ROOT / "config" / "brass" / "horn_bore.json"
TOL_TUBE_M = 0.12e-3  # one step of the plot in radius (its flicker between two pixel rows)
TOL_BELL_M = 0.25e-3
MOUTHPIECE_TO_M = 0.050  # the mechanical mouthpiece is kept to here, the reflectometry after
BELL_FROM_M = 2.530  # the mechanical bell from here


def read() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    src, x, r = [], [], []
    with CSV.open(encoding="utf-8") as fh:
        for row in csv.DictReader(line for line in fh if not line.startswith("#")):
            src.append(row["source"] == "mechanical")
            x.append(float(row["x_mm"]) * 1e-3)
            r.append(float(row["radius_mm"]) * 1e-3)
    return np.array(src), np.array(x), np.array(r)


def knots(x: np.ndarray, r: np.ndarray, tol: float) -> list[int]:
    """Douglas-Peucker: the fewest points whose polyline stays within ``tol`` of every point
    (the distance measured across the line)."""
    keep = [0, len(x) - 1]
    stack = [(0, len(x) - 1)]
    while stack:
        a, b = stack.pop()
        if b <= a + 1:
            continue
        dx, dr = x[b] - x[a], r[b] - r[a]
        d = np.abs(dr * (x[a + 1 : b] - x[a]) - dx * (r[a + 1 : b] - r[a])) / math.hypot(dx, dr)
        k = int(np.argmax(d))
        if d[k] > tol:
            keep.append(a + 1 + k)
            stack += [(a, a + 1 + k), (a + 1 + k, b)]
    return sorted(set(keep))


def profile() -> list[tuple[float, float]]:
    mech, x, r = read()
    # the mouthpiece: one radius per distance (the largest at the rim, the mean elsewhere)
    mx, mr = x[mech & (x <= MOUTHPIECE_TO_M)], r[mech & (x <= MOUTHPIECE_TO_M)]
    mouth = []
    for xv in sorted(set(mx.tolist())):
        rv = mr[mx == xv]
        mouth.append((xv, float(rv.max() if xv == 0 else rv.mean())))
    # the tubing
    tx, tr = x[~mech], r[~mech]
    o = np.argsort(tx, kind="stable")
    tx, tr = tx[o], tr[o]
    sel = (tx > MOUTHPIECE_TO_M) & (tx < BELL_FROM_M)
    tx, tr = tx[sel], tr[sel]
    pad = np.r_[tr[:2], tr, tr[-2:]]
    med = np.array([np.median(pad[i : i + 5]) for i in range(tr.size)])
    kt = knots(tx, med, TOL_TUBE_M)
    tube = [(float(tx[i]), float(med[i])) for i in kt]
    # the bell
    bx, br = x[mech & (x >= BELL_FROM_M)], r[mech & (x >= BELL_FROM_M)]
    o = np.lexsort((br, bx))
    bx, br = bx[o], br[o]
    kb = knots(bx, br, TOL_BELL_M)
    flare = [(float(bx[i]), float(br[i])) for i in kb]
    out = mouth + tube + flare
    # strictly increasing distances (a repeated one: the later point 0.1 mm on)
    fixed = [out[0]]
    for xv, rv in out[1:]:
        fixed.append((max(xv, fixed[-1][0] + 1e-4), rv))
    return [(round(a, 5), round(b, 6)) for a, b in fixed]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    prof = profile()
    txt = json.dumps(
        {
            "about": "a Paxman 40's open B flat tubing, mouthpiece to bell rim (Benoit & Chick "
            "2006, Fig. 1), cleaned by scripts/brass/horn_bore.py",
            "source": "data/datasheets/benoit_chick_2006_fig1_paxman40_bflat_bore.csv",
            "x_m": [p[0] for p in prof],
            "r_m": [p[1] for p in prof],
        },
        indent=1,
    )
    if a.check:
        same = OUT.exists() and OUT.read_text(encoding="utf-8") == txt
        print(OUT.name, "is current" if same else "IS STALE")
        raise SystemExit(0 if same else 1)
    x = np.array([p[0] for p in prof])
    r = np.array([p[1] for p in prof])
    print(f"{len(prof)} points, {x[-1] * 1e3:.1f} mm long, rim {r[-1] * 1e3:.1f} mm")
    k = int(np.argmin(r[x < 0.05]))
    cup = float(np.trapezoid(math.pi * r[: k + 1] ** 2, x[: k + 1]))
    print(f"throat {r[k] * 2e3:.2f} mm across at {x[k] * 1e3:.1f} mm; cup {cup * 1e6:.2f} cm^3")
    cyl = (x > 0.45) & (x < 1.25)
    print(f"cylinder (0.45-1.25 m): radius {r[cyl].min() * 1e3:.2f}-{r[cyl].max() * 1e3:.2f} mm")
    if a.write:
        OUT.write_text(txt, encoding="utf-8", newline="\n")
        print(f"-> {OUT}")


if __name__ == "__main__":
    main()
