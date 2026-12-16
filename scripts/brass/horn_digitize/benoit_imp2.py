# ruff: noqa
"""Benoit & Chick 2006 Figs. 3 and 4: runs to (f, |Z| MOhm), peaks, CSVs.
usage: benoit_imp2.py <runs json> <outdir>"""

import json
import pathlib
import statistics
import sys

runs = json.load(open(sys.argv[1], encoding="utf-8"))
out = pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
CAL = {
    "fig3": dict(x0=117.734, x1200=475.718, y1=269.794, y10=183.73),
    "fig4": dict(x0=117.774, x1200=478.266, y1=614.31, y10=528.246),
}
NAMES = {0: "fig3_alexander103_bb_run_solid", 1: "fig3_alexander103_bb_run_a", 1842: "fig3_alexander103_bb_run_b",
         4357: "fig4_paxman40_bb_run_solid", 4358: "fig4_paxman40_bb_run_a", 6854: "fig4_paxman40_bb_run_b"}
for r in runs:
    c = CAL["fig3" if r["first"] < 4300 else "fig4"]
    name = NAMES[r["first"]]
    segs = r["segs"]
    lens = [abs(s[2] - s[0]) + abs(s[3] - s[1]) for s in segs]
    # gaps between consecutive segments (drawing order)
    gaps = [((segs[i + 1][0] - segs[i][2]) ** 2 + (segs[i + 1][1] - segs[i][3]) ** 2) ** 0.5 for i in range(len(segs) - 1)]
    big = [g for g in gaps if g > 0.2]
    pts = {}
    for x0, y0, x1, y1 in segs:
        for x, y in ((x0, y0), (x1, y1)):
            pts.setdefault(round(x, 2), []).append(y)
    xs = sorted(pts)
    f = [(x - c["x0"]) / (c["x1200"] - c["x0"]) * 1200.0 for x in xs]
    # a vertical stretch at one x: keep the mean of log10
    z = [10 ** ((c["y1"] - statistics.fmean(pts[x])) / (c["y1"] - c["y10"])) for x in xs]
    zmax = [10 ** ((c["y1"] - min(pts[x])) / (c["y1"] - c["y10"])) for x in xs]
    print(f"{name}: {len(segs)} segs, median len {statistics.median(lens):.2f} pt, gaps>0.2: {len(big)}"
          f" median {statistics.median(big) if big else 0:.2f} pt; f {f[0]:.1f}..{f[-1]:.1f}")
    with open(out / f"benoit_chick_2006_{name}.csv", "w", encoding="utf-8", newline="\n") as o:
        o.write("# Digitized from the vector paths of Benoit & Chick 2006 (ParCo 2005, NIC 33, 423-430), "
                + name + "; log axis read from the ticks\nf_hz,z_mohm\n")
        for a, b in zip(f, zmax):
            o.write(f"{a:.2f},{b:.3f}\n")
    # peaks on a 3 Hz grid of maxima
    grid = {}
    for a, b in zip(f, zmax):
        k = round(a / 3.0)
        grid[k] = max(grid.get(k, 0.0), b)
    ks = sorted(grid)
    pk = []
    for i in range(2, len(ks) - 2):
        v = grid[ks[i]]
        nb = [grid[ks[j]] for j in range(max(0, i - 7), min(len(ks), i + 8))]
        if v == max(nb) and v / min(nb) > 1.12:
            pk.append((ks[i] * 3.0, v))
    print("   peaks:", ", ".join(f"{a:.0f} Hz/{b:.1f}" for a, b in pk))
