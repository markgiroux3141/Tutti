"""Check for problem 3: which part of the bore sets resonance 2.

Our bore and Braden's measured Conn 88H (his Table 5.1 template and Fig. 9.5's measured back
section, data/datasheets/braden_2006_trombones.json) through one transfer-matrix model
(scripts/brass/trombone_bore.py ``tmm``: lossy cones, Keefe's wall loss with its dispersion,
the mouth as L || R), and splices of the two: each of our parts replaced by the 88H's in turn.

    .venv/Scripts/python.exe docs/fable/trombone_ends/e3_res2.py
"""

from __future__ import annotations

import json
import math
import sys

import numpy as np
from common import HERE, ROOT, save, tb

sys.path.insert(0, str(ROOT / "scripts" / "brass"))
import trombone_bore as bore  # noqa: E402

F = np.arange(30.0, 700.0, 0.25)
F0 = 58.3  # Braden's F for the equivalent fundamental pitch


def bessel(x0: float, x1: float, r0: float, r1: float, gamma: float, n: int = 24):
    """A Bessel-horn piece r = b (d - x)^-gamma through its two ends (Braden's BESS element:
    the flare parameter and the end radii), as points."""
    # r0 = b (d - x0)^-g, r1 = b (d - x1)^-g  ->  (d - x0) / (d - x1) = (r1 / r0)^(1 / g)
    q = (r1 / r0) ** (1.0 / gamma)
    d = (q * x1 - x0) / (q - 1.0)
    b = r0 * (d - x0) ** gamma
    xs = np.linspace(x0, x1, n + 1)
    return [(float(x), float(b * (d - x) ** -gamma)) for x in xs]


def braden_template() -> dict[str, list[tuple[float, float]]]:
    """Table 5.1's 88H as parts (x from each part's own start, m): front (the mouthpiece and
    leadpipe as one list element: its two radii and length only), slide, back."""
    d = json.loads(
        (ROOT / "data/datasheets/braden_2006_trombones.json").read_text(encoding="utf-8")
    )
    rows = d["table5_1_cm"]
    parts = {"front": [], "slide": [], "back": []}
    which = {"Mouthpiece & lead-pipe": "front", "Main slide": "slide", "Neck-pipe": "back"}
    cur, x = "front", 0.0
    for kind, ln_cm, (r0, r1), gamma, label in rows:
        if label in which:
            if which[label] != cur:
                cur, x = which[label], 0.0
        ln, r0, r1 = ln_cm * 1e-2, r0 * 1e-2, r1 * 1e-2
        pts = parts[cur]
        if kind == "JUMP":
            pts += [(x, r0), (x + 1e-4, r1)]
            x += 1e-4
        elif kind == "BESS":
            pts += bessel(x, x + ln, r0, r1, gamma)
            x += ln
        else:  # LIST, CYLR, CONE
            pts += [(x, r0), (x + ln, r1)]
            x += ln
    return parts


def braden_measured_back() -> list[tuple[float, float]]:
    """Fig. 9.5's measured 88H from the slide's end (165.23 cm from the rim) to the bell's
    mouth: the middle part to 221.13 cm, then the bell's own points."""
    d = json.loads(
        (ROOT / "data/datasheets/braden_2006_trombones.json").read_text(encoding="utf-8")
    )
    fig = d["fig9_5_88h_bore_target_cm"]
    mid = [(x, r) for x, r in fig["middle"] if 165.2 <= x <= 221.13]
    bell = [(x, r) for x, r in fig["bell"] if x >= 221.14]
    pts = mid + bell
    x0 = pts[0][0]
    out, last = [], -1.0
    for x, r in pts:
        xm = (x - x0) * 1e-2
        if xm <= last:
            xm = last + 1e-4
        out.append((xm, r * 1e-2))
        last = xm
    return out


def ours() -> dict[str, list[tuple[float, float]]]:
    g = tb.GEO
    return {"front": g.front(), "slide": g.slide_points(0.0), "back": g.back()}


def join(*parts) -> list[tuple[float, float]]:
    out, x = [], 0.0
    for p in parts:
        x0 = p[0][0]
        for xx, r in p:
            xn = x + (xx - x0)
            if out and xn <= out[-1][0]:
                xn = out[-1][0] + 1e-4
            out.append((xn, r))
        x = out[-1][0]
    return out


def efp(points) -> dict:
    z = bore.tmm(points, F, bore.lr_end(points[-1][1]))
    pk = bore.peaks(z, F)
    row = {"length_m": round(points[-1][0], 4)}
    for n, (f, db) in enumerate(pk[:10], start=1):
        row[n] = (round(f, 2), round(1200 * math.log2(f / (n * F0)), 1), round(db, 1))
    return row


def show(name: str, row: dict) -> None:
    e = {n: row[n][1] for n in range(2, 10) if n in row}
    rel = {n: round(v - e[4], 1) for n, v in e.items()}
    print(
        f"{name:34s} L {row['length_m']:.3f}  EFP re peak 4:",
        rel,
        " peak 2 Hz",
        row[2][0],
        " heights dB",
        [row[n][2] for n in range(2, 10) if n in row],
    )


def main() -> None:
    o = ours()
    t = braden_template()
    mb = braden_measured_back()
    cases = {
        "ours": join(o["front"], o["slide"], o["back"]),
        "88H template (Table 5.1)": join(t["front"], t["slide"], t["back"]),
        "88H template, measured back": join(t["front"], t["slide"], mb),
        "ours, 88H measured back": join(o["front"], o["slide"], mb),
        "ours, 88H template back": join(o["front"], o["slide"], t["back"]),
        "ours, 88H template front": join(t["front"], o["slide"], o["back"]),
        "ours, 88H template slide": join(o["front"], t["slide"], o["back"]),
        "88H template, our back": join(t["front"], t["slide"], o["back"]),
        "88H template, our front": join(o["front"], t["slide"], t["back"]),
    }
    res = {}
    for name, pts in cases.items():
        res[name] = efp(pts)
        show(name, res[name])
    # our back in pieces: the 88H's neckpipe + tuning slide with our bell, and ours with its bell
    cut_o = tb.GOOSENECK_M + tb.TUNING_M  # our bell's start in back()
    ob_stem = [p for p in o["back"] if p[0] <= cut_o + 1e-9]
    ob_bell = [p for p in o["back"] if p[0] >= cut_o - 1e-9]
    cut_b = (221.13 - 165.23) * 1e-2
    mb_stem = [p for p in mb if p[0] <= cut_b + 1e-9]
    mb_bell = [p for p in mb if p[0] >= cut_b - 1e-9]
    for name, pts in {
        "ours, 88H stem + our bell": join(o["front"], o["slide"], mb_stem, ob_bell),
        "ours, our stem + 88H bell": join(o["front"], o["slide"], ob_stem, mb_bell),
    }.items():
        res[name] = efp(pts)
        show(name, res[name])
    d = json.loads(
        (ROOT / "data/datasheets/braden_2006_trombones.json").read_text(encoding="utf-8")
    )
    m = {int(k): v for k, v in d["fig8_4_88h_efp_F58.3"]["measured"].items()}
    print("88H measured (Fig. 8.4) re peak 4:", {n: round(m[n] - m[4], 1) for n in range(2, 10)})
    res["88H measured EFP (Fig. 8.4)"] = m
    res["parts"] = {
        "our stem": ob_stem,
        "our bell": ob_bell,
        "88H stem": mb_stem,
        "88H bell": mb_bell,
    }
    save("e3_res2", res)
    _ = HERE


if __name__ == "__main__":
    main()
