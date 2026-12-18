"""Measured trombones from Braden's thesis, read from the PDF's vector figures
(TROMBONE_PLAN.md "The measured trombone").

    uv run python scripts/brass/trombone_braden.py extract  # -> data/datasheets/braden_2006_*.json
    uv run python scripts/brass/trombone_braden.py show

Source: A. C. P. Braden, "Bore optimisation and impedance modelling of brass musical
instruments", PhD thesis, University of Edinburgh, 2006 (the PDF the user fetched:
cache/brass/sources/trombone/Braden_Alistair__PhDThesis_UniversityOfEdinburgh_2006.pdf). The
figures are vector drawings, so their points are the plotted data (no digitizing by eye):

- Fig. 7.3: EFP of "a typical large-bore tenor trombone", resonances 2-14 (F = 58.3 Hz).
- Fig. 7.6: EFP of three Rath trombones (R10 jazz tenor, R4 large-bore orchestral tenor,
  R9 bass; a) each with its mouthpiece, b) the R4 with L6.5 / L5 / B1.5), normalised to peak 4.
- Fig. 8.3: the input impedance of the author's Conn 88H (large-bore tenor), measured with
  BIAS (black) and calculated from its measured bore with 11 modes (red), 0-1 kHz.
- Fig. 8.4: the 88H's EFP (F = 58.3 Hz): measured (black, peaks 2-12), spherical-wave theory
  (blue), 11 modes (red).
- Fig. 9.5: the 88H's measured bore ("Target", dashed) in two parts: 160-230 cm and the bell
  220-272 cm from the mouthpiece's rim.
- Table 5.1 (text): the template approximating the measured 88H, mouthpiece to bell.
EFP(f_i) = 1200 log2(f_i / (i F)), cents.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PDF = (ROOT / "cache/brass/sources/trombone"
       / "Braden_Alistair__PhDThesis_UniversityOfEdinburgh_2006.pdf")  # fmt: skip
OUT = ROOT / "data" / "datasheets" / "braden_2006_trombones.json"

# Table 5.1, as printed (cm; JUMP = a step in radius; BESS: r = b (-x)^-gamma)
TABLE_5_1 = [
    ("LIST", 26.145, (1.286, 0.664), None, "Mouthpiece & lead-pipe"),
    ("JUMP", 0.0, (0.664, 0.695), None, ""),
    ("CYLR", 139.439, (0.695, 0.695), None, "Main slide"),
    ("JUMP", 0.0, (0.695, 0.725), None, ""),
    ("CYLR", 26.910, (0.725, 0.725), None, "Neck-pipe"),
    ("JUMP", 0.0, (0.725, 0.755), None, ""),
    ("CONE", 21.990, (0.755, 0.990), None, "Tuning-slide"),
    ("CYLR", 6.732, (0.990, 0.990), None, "Sleeve"),
    ("JUMP", 0.0, (0.990, 1.053), None, ""),
    ("CONE", 5.336, (1.053, 1.105), None, "Bell"),
    ("BESS", 15.042, (1.105, 1.507), 1.260, ""),
    ("BESS", 15.042, (1.507, 2.228), 0.894, ""),
    ("BESS", 9.685, (2.228, 4.118), 0.494, ""),
    ("BESS", 5.593, (4.118, 10.860), 1.110, ""),
]


def _lines(page, color=None, dashed=None, min_pts=6):
    """Every polyline on a page: (color, dashed, [(x, y), ...]) joined end to end."""
    out = []
    for d in page.get_drawings():
        segs = [it for it in d["items"] if it[0] == "l"]
        if len(segs) * 2 < min_pts:
            continue
        pts = [(segs[0][1].x, segs[0][1].y)] + [(s[2].x, s[2].y) for s in segs]
        is_dashed = bool(d.get("dashes") and d["dashes"].strip("[] 0"))
        if color is not None and tuple(round(c, 2) for c in d.get("color") or ()) != color:
            continue
        if dashed is not None and is_dashed != dashed:
            continue
        out.append((d.get("color"), is_dashed, pts))
    return out


def _axis(p0: float, v0: float, p1: float, v1: float):
    return lambda p: v0 + (p - p0) * (v1 - v0) / (p1 - p0)


def extract() -> dict:
    import pymupdf

    doc = pymupdf.open(PDF)
    res: dict = {"source": "Braden 2006 PhD thesis (Edinburgh), vector figures; see the script"}

    # Fig. 8.4 (page 115): x cents (0 at 330.0, 80 at 446.9), y peaks (2 at 626.1, 14 at 432.7)
    pg = doc[114]
    cx = _axis(330.0, 0.0, 446.9, 80.0)
    efp = {}
    for col, name in (((0.0, 0.0, 0.0), "measured"), ((0.0, 0.0, 1.0), "spherical"),
                      ((1.0, 0.0, 0.0), "modes11")):  # fmt: skip
        ln = [pts for _c, _d, pts in _lines(pg, col) if pts[0][1] > 400]
        pts = ln[0]
        efp[name] = {str(round(2 + (626.1 - y) / ((626.1 - 432.7) / 12))): round(cx(x), 1)
                     for x, y in pts}  # fmt: skip
    res["fig8_4_88h_efp_F58.3"] = efp

    # Fig. 8.3 (page 115): x Hz (0 at 127.4, 1000 at 531.4), y kOhm (0 at 292.8, 5e4 at 106.1)
    fx, fy = _axis(127.4, 0.0, 531.4, 1000.0), _axis(292.8, 0.0, 106.1, 5e4)
    curves = {}
    for col, name in (((0.0, 0.0, 0.0), "measured"), ((1.0, 0.0, 0.0), "modes11")):
        segs = [pts for _c, _d, pts in _lines(pg, col) if pts[0][1] < 300]
        pts = sorted({(round(fx(x), 2), round(fy(y), 1)) for s in segs for x, y in s})
        curves[name] = pts
    res["fig8_3_88h_impedance_hz_kohm"] = curves

    # Fig. 9.5 (page 132): the measured bore (dashed), cm
    pg = doc[131]
    mx, my = _axis(135.9, 160.0, 532.6, 230.0), _axis(333.0, 0.65, 141.9, 1.15)
    bx, by = _axis(170.0, 220.0, 512.1, 270.0), _axis(572.9, 1.0, 385.1, 11.0)
    target = []
    for _c, _d, pts in _lines(pg, (0.0, 0.0, 0.0), dashed=True):
        if pts[0][1] < 340:
            target.append(("middle", [(round(mx(x), 2), round(my(y), 4)) for x, y in pts]))
        else:
            target.append(("bell", [(round(bx(x), 2), round(by(y), 4)) for x, y in pts]))
    res["fig9_5_88h_bore_target_cm"] = dict(target)

    # Fig. 7.6 (page 110) and 7.3 (page 105): EFP plots
    pg = doc[109]
    sa = _axis(224.8, 0.0, 310.6, 60.0)
    sb = _axis(444.8, 0.0, 530.5, 60.0)
    names_a = {(0.0, 0.0, 1.0): "R10", (1.0, 0.0, 0.0): "R4", (0.0, 0.0, 0.0): "R9"}
    names_b = {(0.0, 0.0, 1.0): "R4_L6.5", (1.0, 0.0, 0.0): "R4_L5", (0.0, 0.0, 0.0): "R4_B1.5"}
    rath = {}
    for col, _d, pts in _lines(pg):
        col = tuple(round(c, 2) for c in col)
        left = pts[0][0] < 330
        name = (names_a if left else names_b)[col]
        f = sa if left else sb
        rath[name] = {str(round(2 + (258.1 - y) / 15.73)): round(f(x), 1) for x, y in pts}
    res["fig7_6_rath_efp_re_peak4"] = rath
    pg = doc[104]
    s73 = _axis(336.7, 0.0, 422.4, 60.0)
    pts = _lines(pg)[0][2]
    res["fig7_3_typical_large_bore_efp_F58.3"] = {
        str(round(2 + (549.8 - y) / 15.73)): round(s73(x), 1) for x, y in pts
    }
    res["table5_1_cm"] = TABLE_5_1
    return res


def show(d: dict) -> None:
    for k in ("fig7_3_typical_large_bore_efp_F58.3",):
        print(k, d[k])
    for k, v in d["fig8_4_88h_efp_F58.3"].items():
        print("88H", k, v)
    for k, v in d["fig7_6_rath_efp_re_peak4"].items():
        print(k, v)
    for k, v in d["fig9_5_88h_bore_target_cm"].items():
        print(k, len(v), v[:6], v[-3:])
    m = d["fig8_3_88h_impedance_hz_kohm"]["measured"]
    print("impedance measured pts", len(m), m[:3], m[-3:])


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("extract", "show"))
    a = ap.parse_args(argv)
    if a.step == "extract":
        d = extract()
        OUT.write_text(json.dumps(d, indent=1), encoding="utf-8", newline="\n")
    d = json.loads(OUT.read_text(encoding="utf-8"))
    show(d)


if __name__ == "__main__":
    sys.exit(main())
