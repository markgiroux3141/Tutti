# ruff: noqa
"""Dell, James, Davidson & Wolfe (ISMA 2010) Figs. 4 and 5: the vector curves to (f Hz, |Z| MPa s m^-3).
usage: dell_extract.py <page json> <outdir> [ticks]"""

import json
import sys

d = json.load(open(sys.argv[1], encoding="utf-8"))
dr = d["drawings"]
show_ticks = len(sys.argv) > 3

FIGS = {"fig4_open_F": (50.0, 165.0), "fig5_open_Bb": (240.0, 352.0)}


def lines_of(g):
    for it in g["items"]:
        if it[0] == "l":
            yield it[1:]


for name, (ytop, ybot) in FIGS.items():
    ticks_v, ticks_h, curves = [], [], {}
    for g in dr:
        r = g["rect"]
        if r[1] < ytop - 2 or r[3] > ybot + 6 or r[0] < 100 or r[2] > 290:
            continue
        segs = list(lines_of(g))
        if g["n"] >= 20 and g["color"]:
            key = "hand" if g["color"][0] > 0.5 and g["color"][1] < 0.5 else "nohand"
            curves.setdefault(key, []).extend(segs)
        else:
            for x0, y0, x1, y1 in segs:
                if abs(x0 - x1) < 1e-3:
                    ticks_v.append((round(x0, 3), round(min(y0, y1), 2), round(max(y0, y1), 2)))
                elif abs(y0 - y1) < 1e-3:
                    ticks_h.append((round(y0, 3), round(min(x0, x1), 2), round(max(x0, x1), 2)))
    if show_ticks:
        print(name, "vertical lines", sorted(set(ticks_v)))
        print(name, "horizontal lines", sorted(set(ticks_h)))
        for k, s in curves.items():
            print(name, k, len(s), "segments, x", min(a[0] for a in s), "to", max(a[2] for a in s))
        continue
    cal = json.load(open(sys.argv[2] + "/dell_cal.json", encoding="utf-8"))[name]
    fx = lambda x: (x - cal["x0"]) / (cal["x1000"] - cal["x0"]) * 1000.0  # noqa: E731
    fy = lambda y: (cal["y0"] - y) / (cal["y0"] - cal["y60"]) * 60.0  # noqa: E731
    for k, s in curves.items():
        pts = {}
        for x0, y0, x1, y1 in s:
            pts[round(x0, 4)] = y0
            pts[round(x1, 4)] = y1
        xs = sorted(pts)
        f = [fx(x) for x in xs]
        z = [fy(pts[x]) for x in xs]
        with open(f"{sys.argv[2]}/dell_2010_{name}_{k}.csv", "w", encoding="utf-8", newline="\n") as o:
            o.write("f_hz,z_mpa_s_m3\n")
            for a, b in zip(f, z):
                o.write(f"{a:.2f},{b:.3f}\n")
        df = (f[-1] - f[0]) / (len(f) - 1)
        print(f"{name} {k}: {len(f)} points, {f[0]:.1f} to {f[-1]:.1f} Hz, step {df:.2f} Hz")
        # peaks: local maxima, parabolic refinement, prominence over neighbouring minima
        peaks = []
        for i in range(1, len(z) - 1):
            if z[i] >= z[i - 1] and z[i] > z[i + 1]:
                lo = min(z[max(0, i - 12) : i + 13])
                if z[i] - lo > 0.6:
                    den = z[i - 1] - 2 * z[i] + z[i + 1]
                    dx = 0.5 * (z[i - 1] - z[i + 1]) / den if den else 0.0
                    peaks.append((f[i] + dx * df, z[i] - 0.25 * (z[i - 1] - z[i + 1]) * dx))
        # keep the largest within 12 Hz
        kept = []
        for p in peaks:
            if kept and p[0] - kept[-1][0] < 12:
                if p[1] > kept[-1][1]:
                    kept[-1] = p
            else:
                kept.append(p)
        for n, (pf, pz) in enumerate(kept, 1):
            print(f"   peak {n:2d}  {pf:7.1f} Hz  {pz:5.1f} MPa s/m3")
