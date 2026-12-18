"""Check: the heights of our bore's impedance peaks against the measured Conn 88H's (Braden 2006,
Fig. 8.3, BIAS, with a Denis Wick 5AL), and which mouthpiece cup brings them there.

Our mouthpiece is provisional (trombone.MOUTHPIECE_MM: a 5.65 cm^3 cup, a 7 mm throat). Here its
cup is made deeper (the points up to the throat stretched along the axis) and its throat
narrower or wider, the bore otherwise ours, through the transfer-matrix model
(scripts/brass/trombone_bore.py, Keefe's wall loss).

    .venv/Scripts/python.exe docs/fable/trombone_ends/e5_mouthpiece.py
"""

from __future__ import annotations

import json
import math
import sys

import numpy as np
from common import ROOT, save, tb
from scipy import signal

sys.path.insert(0, str(ROOT / "scripts" / "brass"))
import trombone_bore as bore  # noqa: E402

F = np.arange(30.0, 700.0, 0.25)


def measured() -> list[tuple[float, float]]:
    d = json.loads(
        (ROOT / "data/datasheets/braden_2006_trombones.json").read_text(encoding="utf-8")
    )
    a = np.array(d["fig8_3_88h_impedance_hz_kohm"]["measured"])
    a = a[np.argsort(a[:, 0])]
    f = np.arange(20, 900, 0.25)
    z = np.interp(f, a[:, 0], a[:, 1]) * 1e3  # kOhm -> Pa s / m^3
    k, _ = signal.find_peaks(z, prominence=0.05 * z.max(), distance=80)
    return [(float(f[i]), float(z[i])) for i in k]


def mouthpiece(depth_x: float, throat_mm: float):
    """trombone.MOUTHPIECE_MM with the cup ``depth_x`` times as deep and the throat's radius
    ``throat_mm`` (the backbore's points after it unchanged but for its first)."""
    t = tb.MOUTHPIECE_MM
    k_t = min(range(len(t)), key=lambda k: t[k][1])  # the throat's first point (20 mm)
    x_t = t[k_t][0]
    out = []
    for k, (x, r) in enumerate(t):
        if k <= k_t:
            rr = r if k < k_t - 1 else (throat_mm + (r - 3.5))
            out.append((x * depth_x, max(rr, throat_mm)))
        else:
            rr = throat_mm if abs(r - 3.5) < 1e-9 else r
            out.append((x_t * depth_x + (x - x_t), rr))
    return out


def cup_cm3(mp) -> float:
    k_t = min(range(len(mp)), key=lambda k: mp[k][1])
    v = 0.0
    for (x0, r0), (x1, r1) in zip(mp[:k_t], mp[1 : k_t + 1], strict=True):
        v += math.pi * (x1 - x0) / 3 * (r0 * r0 + r0 * r1 + r1 * r1)
    return v * 1e-3


def points(mp):
    g = tb.GEO
    front = [(x * 1e-3, r * 1e-3) for x, r in mp]
    front.append((front[-1][0] + tb.LEADPIPE_M, tb.INNER_R_M))
    out = list(front)
    x0 = out[-1][0]
    out += [(x0 + x, r) for x, r in g.slide_points(0.0)[1:]]
    x1 = out[-1][0]
    out += [(x1 + x, r) for x, r in g.back()[1:]]
    return out


def main() -> None:
    meas = measured()
    print(
        "88H measured peaks 2-10 (Hz, MOhm):",
        [(round(f, 1), round(z / 1e6, 1)) for f, z in meas[1:10]],
    )
    rows = []
    for depth_x in (1.0, 1.25, 1.5, 1.75, 2.0):
        for throat in (3.2, 3.5, 3.8):
            mp = mouthpiece(depth_x, throat)
            pts = points(mp)
            z = bore.tmm(pts, F, bore.lr_end(pts[-1][1]))
            pk = bore.peaks(z, F)
            d = [pk[n][1] - 20 * math.log10(meas[n][1] / 1e6) for n in range(1, 10)]
            row = {"depth_x": depth_x, "throat_mm": throat, "cup_cm3": round(cup_cm3(mp), 2),
                   "peak_mohm": [round(10 ** (pk[n][1] / 20), 1) for n in range(1, 10)],
                   "db_over_88h": [round(x, 1) for x in d],
                   "mean_db": round(float(np.mean(d)), 2),
                   "rms_db": round(float(np.sqrt(np.mean(np.square(d)))), 2),
                   "top_db": round(float(np.mean(d[5:9])), 2)}  # peaks 7-10  # fmt: skip
            rows.append(row)
            print(row)
    save("e5_mouthpiece", {"measured_88h": meas, "rows": rows})


if __name__ == "__main__":
    main()
