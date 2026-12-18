"""Step 3's check (Claude, 2026-12-17): does the 88H's provisional front move its resonance 8?

The 88H bore (trombone.Braden88H) with its mouthpiece held inside the brief's two bounds (a cup
of 10-12 cm^3, a popping frequency of 500-535 Hz: the bowl's length set for it) and two leadpipes
(Table 5.1's front of 26.145 cm; today's mouthpiece-plus-leadpipe length, 31.8 cm, as Fable's
e3_res2.py / e5c_cup12.py played it), through the transfer-matrix model with the wall's
dispersion, loaded at the bell's cut by its boundary-element solution (cached by
``trombone_bore.py braden --geo 88h --bem``). Nothing is fitted or adopted.

    .venv/Scripts/python.exe docs/fable/trombone_ends/s3_front_bounds.py
"""

from __future__ import annotations

import sys
from dataclasses import dataclass

import numpy as np
from common import ROOT, save, tb
from scipy.interpolate import CubicSpline

sys.path.insert(0, str(ROOT / "scripts" / "brass"))
import trombone_bore as bore  # noqa: E402

from tutti.brass import horn_radiation as hr  # noqa: E402
from tutti.brass import trombone_lab as lab  # noqa: E402

F = np.arange(30.0, 700.0, 0.25)
FP = np.arange(200.0, 1500.0, 0.5)


@dataclass(frozen=True)
class Front(tb.Braden88H):
    total_mm: float = tb.H88_MOUTHPIECE_LEN_MM
    front_m: float = tb.H88_FRONT_M

    def mouthpiece_mm(self):
        lo, hi = 8.0, 70.0
        for _ in range(80):
            mid = 0.5 * (lo + hi)
            v = tb.cup_of(tb.bowl_mm(mid, total_mm=self.total_mm))
            lo, hi = (mid, hi) if v < self.cup_cm3 else (lo, mid)
        return tuple(tb.bowl_mm(0.5 * (lo + hi), total_mm=self.total_mm))

    def front(self):
        pts = [(x * 1e-3, r * 1e-3) for x, r in self.mouthpiece_mm()]
        pts += [
            (self.front_m - tb.STEP_M, tb.H88_LEADPIPE_END_R_M),
            (self.front_m, tb.H88_SLIDE_R_M),
        ]
        return pts


def pop(g) -> float:
    pts = [(x * 1e-3, r * 1e-3) for x, r in g.mouthpiece_mm()]
    z = np.abs(bore.tmm(pts, FP, bore.lr_end(pts[-1][1])))
    return float(FP[int(np.argmax(z))])


def main() -> None:
    rad = lab.rad_for(tb.GEO_88H, "power")
    r = hr.bem(rad, 2)
    zr, zi = CubicSpline(r["f_hz"], r["z"].real), CubicSpline(r["f_hz"], r["z"].imag)
    rows = []
    for front_m in (tb.H88_FRONT_M, 0.088 + tb.LEADPIPE_M):
        for cup in (10.0, 11.0, 12.0):
            for total in np.arange(70.0, 92.0, 1.0):
                g = Front(cup_cm3=cup, total_mm=float(total), front_m=front_m)
                p = pop(g)
                if not 500.0 <= p <= 535.0:
                    continue
                pts = list(g.points(0.0))
                xs = np.array([q[0] for q in pts])
                rs = np.array([q[1] for q in pts])
                k = int(np.flatnonzero(rs < rad.cut_r_m)[-1])
                x_cut = float(np.interp(rad.cut_r_m, rs[k : k + 2], xs[k : k + 2]))
                cut = [q for q in pts if q[0] < x_cut] + [(x_cut, rad.cut_r_m)]
                z = bore.tmm(cut, F, lambda ff: zr(ff) + 1j * zi(ff))
                a = bore.against_braden(z, F)["rows"]
                rows.append({"front_m": front_m, "cup_cm3": cup, "total_mm": float(total),
                             "pop_hz": p, "rows": a})  # fmt: skip
                off = {q["n"]: q["efp_re4_off"] for q in a}
                db = {q["n"]: q["db_over"] for q in a}
                dbs = " ".join(f"{db[n]:+.1f}" for n in range(6, 11))
                print(
                    f"front {front_m:.3f} cup {cup:4.1f} len {total:4.0f} pop {p:5.1f} | off re 4:"
                    f" 2 {off[2]:+.0f} 3 {off[3]:+.0f} 7 {off[7]:+.0f} 8 {off[8]:+.0f}"
                    f" 10 {off[10]:+.0f} | dB 6-10 {dbs}"
                )
    save("s3_front_bounds", rows)


if __name__ == "__main__":
    main()
