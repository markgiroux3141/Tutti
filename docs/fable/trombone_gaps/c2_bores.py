"""Gap C, check 3: which bore is nearest the measured 88H instrument over the playing register?

Each bore through the transfer-matrix model with the wall's dispersion, loaded at its bell's cut
by the cached boundary-element solution, against Braden's measurement (Fig. 8.3 / 8.4): the
equivalent fundamental pitch re resonance 4 (the offsets, their rms over 3-10 and over 2-10) and
the peaks' heights.

- today's bore (``trombone.GEO``), as it is and with the provisional bowl mouthpiece of
  ``trombone.bowl_mm`` at 8-12 cm^3 in today's front length (the leadpipe today's);
- the 88H's drawing (``trombone.GEO_88H``), as it is and with Smyth & Scott's measured slide bow
  (17.7 cm at r 7.4 mm, another trombone's) in place of Table 5.1's plain cylinder there.

    .venv/Scripts/python.exe docs/fable/trombone_gaps/c2_bores.py
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass

import numpy as np
from c1_where import F, loaded
from common import ROOT, save, tb

sys.path.insert(0, str(ROOT / "scripts" / "brass"))
import trombone_bore as bore  # noqa: E402

FP = np.arange(200.0, 1500.0, 0.5)


@dataclass(frozen=True)
class TodayCup(tb.Geometry):
    """Today's bore with the bowl mouthpiece at a cup volume, the front's length kept."""

    cup: float = 11.0

    def mouthpiece_mm(self):
        return tb.h88_mouthpiece_mm(self.cup)

    def front(self):
        pts = [(x * 1e-3, r * 1e-3) for x, r in self.mouthpiece_mm()]
        pts.append((tb.MOUTHPIECE_MM[-1][0] * 1e-3 + tb.LEADPIPE_M, tb.INNER_R_M))
        return pts


@dataclass(frozen=True)
class H88Bow(tb.Braden88H):
    """The 88H's drawing with a wider slide bow (Smyth & Scott's crook radius)."""

    bow_r_m: float = tb.CROOK_R_M

    def slide_points(self, ext_m: float):
        s = tb.STEP_M
        a = 0.5 * (tb.H88_SLIDE_M - tb.H88_CROOK_M)
        r = tb.H88_SLIDE_R_M
        return [(0.0, r), (a, r), (a + s, self.bow_r_m), (a + tb.H88_CROOK_M - s, self.bow_r_m),
                (a + tb.H88_CROOK_M, r), (2 * a + tb.H88_CROOK_M, r)]  # fmt: skip


def pop(mp) -> float:
    pts = [(x * 1e-3, r * 1e-3) for x, r in mp]
    return float(FP[int(np.argmax(np.abs(bore.tmm(pts, FP, bore.lr_end(pts[-1][1])))))])


def main() -> None:
    cases = {"today": tb.GEO}
    for cup in (8.0, 9.0, 10.0, 11.0, 12.0):
        cases[f"today, cup {cup:g}"] = TodayCup(cup=cup)
    cases["88H drawing"] = tb.GEO_88H
    cases["88H, bow r 7.4 mm"] = H88Bow()
    cases["88H, bow r 7.2 mm"] = H88Bow(bow_r_m=7.2e-3)
    rows = []
    print(f"{'bore':22s} cup  pop | off re 4:   2    3    5    6    7    8    9   10 | rms 3-10"
          " 2-10 | dB over, 2-5 and 6-10")  # fmt: skip
    for name, geo in cases.items():
        pts, load = loaded(geo)
        a = bore.against_braden(bore.tmm(pts, F, load), F)["rows"]
        off = {q["n"]: q["efp_re4_off"] for q in a}
        db = {q["n"]: q["db_over"] for q in a}
        hi = math.sqrt(np.mean([off[n] ** 2 for n in range(3, 11)]))
        al = math.sqrt(np.mean([off[n] ** 2 for n in range(2, 11)]))
        mp = geo.mouthpiece_mm() if hasattr(geo, "mouthpiece_mm") else tb.MOUTHPIECE_MM
        row = {"name": name, "cup_cm3": round(tb.cup_of(mp), 2), "pop_hz": pop(mp), "off": off,
               "db_over": db, "rms_3_10": hi, "rms_2_10": al}  # fmt: skip
        rows.append(row)
        offs = " ".join(f"{off[n]:+4.0f}" for n in (2, 3, 5, 6, 7, 8, 9, 10))
        print(f"{name:22s} {row['cup_cm3']:4.1f} {row['pop_hz']:4.0f} |           {offs} |"
              f" {hi:5.1f} {al:5.1f} | "
              + " ".join(f"{db[n]:+.1f}" for n in range(2, 6)) + " | "
              + " ".join(f"{db[n]:+.1f}" for n in range(6, 11)))  # fmt: skip
    save("c2_bores", rows)


if __name__ == "__main__":
    main()
