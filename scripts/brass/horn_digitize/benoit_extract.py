# ruff: noqa
"""Benoit & Chick 2006 (ParCo 2005, NIC 33, 423-430) Fig. 1: the vector paths to (x mm, radius mm).

The figure's axes are mislabelled in the paper ("Frequency (Hz)" / "Impedance (MOhm)"): the caption
says bore profile, so x is the axial distance and y the radius, both read here as mm (2750 long,
155 at the rim: a B flat horn's length and a 310 mm bell).
usage: benoit_extract.py <page json> <out csv>"""

import json
import sys

d = json.load(open(sys.argv[1], encoding="utf-8"))
dr = d["drawings"]

# axes: ticks read from the page (benoit_axes.py)
X0, X2500 = 118.706, 459.53
Y0, Y160 = 290.89, 98.434
sx = 2500.0 / (X2500 - X0)
sy = 160.0 / (Y0 - Y160)


def to_mm(x, y):
    return (x - X0) * sx, (Y0 - y) * sy


rows = []
# the solid path: drawing 2, a staircase; keep each horizontal tread's middle
g = dr[2]
treads = {}
for it in g["items"]:
    if it[0] != "l":
        continue
    x0, y0, x1, y1 = it[1:]
    if abs(y0 - y1) < 1e-6 and abs(x1 - x0) > 1e-6:
        xm, r = to_mm(0.5 * (x0 + x1), y0)
        rows.append(("reflectometry", xm, r, abs(x1 - x0) * sx))
# the dotted path: single-item drawings with a stroke colour, not the axes
axes_ids = set(range(177, 202)) | {210}
for g in dr:
    if g["i"] in axes_ids or g["i"] == 2 or not g["color"] or g["n"] != 1:
        continue
    it = g["items"][0]
    if it[0] != "l":
        continue
    x0, y0, x1, y1 = it[1:]
    xm, r = to_mm(0.5 * (x0 + x1), 0.5 * (y0 + y1))
    rows.append(("mechanical", xm, r, 0.0))
rows.sort(key=lambda r: (r[1], r[0]))
with open(sys.argv[2], "w", encoding="utf-8", newline="\n") as f:
    f.write(
        "# Digitized from the vector paths of Fig. 1, Benoit & Chick, 'Computer Simulation of the Acoustic\n"
        "# Impedance of Modern Orchestral Horns', ParCo 2005, NIC Series 33, pp. 423-430 (2006):\n"
        "# 'Measurement of the internal bore profile of the open B flat tubing of a Paxman model 40\n"
        "# B flat / f-alto horn' (mouthpiece included). The figure's axis labels are wrong in the paper\n"
        "# (Frequency / Impedance); read here as axial distance and RADIUS in mm (assumption: 2750 mm long,\n"
        "# 155 mm at the rim). Resolution of the plot: 0.97 mm in x, 0.11 mm in radius.\n"
        "# source: solid line = pulse reflectometry, dotted = mechanical (mouthpiece and bell)\n"
        "source,x_mm,radius_mm,tread_mm\n"
    )
    for s, x, r, w in rows:
        f.write(f"{s},{x:.1f},{r:.2f},{w:.1f}\n")
print("x scale mm/pt", sx, "y scale mm/pt", sy, "quantum x mm", 0.132 * sx, "quantum r mm", 0.132 * sy)
mech = [r for r in rows if r[0] == "mechanical"]
refl = [r for r in rows if r[0] == "reflectometry"]
print("reflectometry", len(refl), "x", refl[0][1], "to", refl[-1][1])
print("mechanical", len(mech))
for r in mech:
    print(f"  mech x {r[1]:8.1f}  r {r[2]:7.2f}")
print("reflectometry resampled every 50 mm (median radius in +-10 mm):")
import statistics

x = 50
while x <= 2560:
    near = [r[2] for r in refl if abs(r[1] - x) <= 10]
    if near:
        print(f"  x {x:5d}  r {statistics.median(near):6.2f}  d {2 * statistics.median(near):6.2f}")
    x += 50
