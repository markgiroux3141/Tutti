"""Check: a mouthpiece held to the two measured numbers of a tenor trombone mouthpiece, on our bore
and on the measured Conn 88H's slide and back.

The measured numbers (a Denis Wick 7AL: Campbell, Gilbert & Myers 2021 as given in Woodhouse,
Euphonics 11.5.2, web: https://euphonics.org/11-5-2-modelling-a-brass-mouthpiece/): a cup of
12 cm^3, a Helmholtz resonance of 535 Hz alone. The shape between them is a sketch (provisional:
model knowledge): a bowl from our 25.4 mm rim to a throat, a 3 mm throat, then our own backbore's
length (63 mm) to our own exit radius (5.05 mm), so the leadpipe after it is ours unchanged. The
bowl's depth is solved for the volume and the throat's radius for the popping frequency.

Then, with each mouthpiece: the peaks' heights against the measured 88H's (Braden 2006,
Fig. 8.3, measured with a Denis Wick 5AL) and the equivalent fundamental pitch re peak 4 against
his Fig. 8.4, on our bore and on the 88H's slide (Table 5.1) with its measured back (Fig. 9.5).

    .venv/Scripts/python.exe docs/fable/trombone_ends/e5c_cup12.py
"""

from __future__ import annotations

import math
import sys

import numpy as np
from common import ROOT, save, tb
from e3_res2 import braden_measured_back, braden_template, join
from e5_mouthpiece import cup_cm3, measured
from scipy.optimize import brentq

sys.path.insert(0, str(ROOT / "scripts" / "brass"))
import trombone_bore as bore  # noqa: E402

F = np.arange(30.0, 700.0, 0.25)
FP = np.arange(200.0, 1500.0, 0.5)
EXIT_MM = tb.MOUTHPIECE_MM[-1][1]
BACKBORE_MM = 63.0
# Braden 2006 Fig. 8.4, the measured 88H, re its peak 4 (data/datasheets/braden_2006_trombones.json)
MEAS_EFP = {2: -64.0, 3: -3.8, 5: 34.3, 6: 18.3, 7: 15.2, 8: 23.8, 9: 27.2}


def bowl(
    depth_mm: float, throat_mm: float, exit_mm: float = EXIT_MM, total_mm: float | None = None
):
    shape = ((0.0, 12.7), (0.15, 12.6), (0.36, 12.0), (0.57, 10.6), (0.75, 8.4), (0.89, 5.5))
    pts = [(s * depth_mm, r) for s, r in shape if r > throat_mm + 0.3]
    pts.append((0.97 * depth_mm, throat_mm + 0.3))
    pts.append((depth_mm, throat_mm))
    pts.append((depth_mm + 3.0, throat_mm))
    pts.append((depth_mm + 3.0 + BACKBORE_MM if total_mm is None else total_mm, exit_mm))
    return pts


def pop_hz(mp) -> float:
    pts = [(x * 1e-3, r * 1e-3) for x, r in mp]
    z = np.abs(bore.tmm(pts, FP, bore.lr_end(pts[-1][1])))
    return float(FP[int(np.argmax(z))])


def sized(vol: float, throat_mm: float, exit_mm: float, total_mm: float):
    """The bowl's depth solved for the cup's volume; the rest as given."""
    d = brentq(lambda d: cup_cm3(bowl(d, throat_mm, exit_mm, total_mm)) - vol, 8.0, 70.0)
    return bowl(d, throat_mm, exit_mm, total_mm), d


def front(mp):
    pts = [(x * 1e-3, r * 1e-3) for x, r in mp]
    pts.append((pts[-1][0] + tb.LEADPIPE_M, tb.INNER_R_M))
    return pts


def read(pts, meas):
    z = bore.tmm(pts, F, bore.lr_end(pts[-1][1]))
    pk = bore.peaks(z, F)
    over = [round(pk[n][1] - 20 * math.log10(meas[n][1] / 1e6), 1) for n in range(1, 10)]
    efp = {n: 1200 * math.log2(pk[n - 1][0] / (n * 58.3)) for n in range(2, 10)}
    rel = {n: round(efp[n] - efp[4], 1) for n in efp if n != 4}
    return {"peaks_hz": [round(p[0], 2) for p in pk[:10]], "db_over_88h": over, "efp_re_peak4": rel}


def main() -> None:
    meas = measured()
    g = tb.GEO
    t = braden_template()
    mb = braden_measured_back()
    mps = {"ours (5.65 cm3)": list(tb.MOUTHPIECE_MM)}
    # (cup cm^3, throat radius mm, exit radius mm, length mm): the throat 3.65 mm is the Denis
    # Wick 5AL's 7.30 mm (web: guitarcenter.com's listing), 3.33 the Bach 6 1/2 AL's 6.63 mm
    # (web: thomann.co.uk's listing); the exit 5.5 mm and the 83 mm are provisional: model
    # knowledge (a large shank's end); 12 cm^3 the 7AL's measured cup, 10 and 14 around it.
    sizes = ((12.0, 3.65), (10.0, 3.65), (14.0, 3.65), (12.0, 3.33), (12.0, 4.5))
    for vol, th in sizes:
        ex, total = 5.5, 83.0
        mp, depth = sized(vol, th, ex, total)
        mps[f"bowl {vol:g} cm3, throat r {th} mm, exit r {ex} mm (depth {depth:.1f} mm)"] = mp
    print("measured 88H, EFP re peak 4:", MEAS_EFP)
    rows = []
    for name, mp in mps.items():
        a = read(join(front(mp), g.slide_points(0.0), g.back()), meas)
        b = read(join(front(mp), t["slide"], mb), meas)
        print(f"\n{name}: cup {cup_cm3(mp):.2f} cm3, pops at {pop_hz(mp):.0f} Hz")
        for tag, r in (("our bore", a), ("88H slide + back", b)):
            d = r["db_over_88h"]
            print(
                f"  {tag:17s} dB over the 88H's peaks 2-10 {d} (2-5 {np.mean(d[:4]):+.1f}, 7-10"
                f" {np.mean(d[5:]):+.1f}); EFP re peak 4 {r['efp_re_peak4']};"
                f" peak 2 {r['peaks_hz'][1]} Hz"
            )
        rows.append({"name": name, "points_mm": mp, "cup_cm3": round(cup_cm3(mp), 2),
                     "pop_hz": pop_hz(mp), "our_bore": a, "88h_slide_back": b})  # fmt: skip
    save("e5c_cup12", {"measured_efp_re_peak4": MEAS_EFP, "rows": rows})


if __name__ == "__main__":
    main()
