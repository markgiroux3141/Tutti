# ruff: noqa
"""Benoit & Chick 2006 Figs. 3 and 4: split the curves by drawing order, list peaks.
usage: benoit_imp.py <page json> <outdir>"""

import json
import math
import sys

d = json.load(open(sys.argv[1], encoding="utf-8"))
dr = d["drawings"]

# axis lines / ticks
for g in dr:
    for it in g["items"]:
        if it[0] != "l":
            continue
        x0, y0, x1, y1 = it[1:]
        if g["n"] <= 2 and (abs(x0 - x1) < 1e-3 and abs(y0 - y1) > 3.5 and max(y0, y1) > 280 and (max(y0, y1) < 300 or max(y0, y1) > 630)):
            print("vtick", g["i"], round(x0, 3), round(y0, 2), round(y1, 2))
        if g["n"] <= 2 and abs(y0 - y1) < 1e-3 and 5.5 < abs(x0 - x1) < 7 and min(x0, x1) < 125:
            print("htick", g["i"], round(y0, 3), round(x0, 2), round(x1, 2))

# runs: consecutive drawings whose x keeps increasing
runs = []
cur = None
for g in dr:
    segs = [it[1:] for it in g["items"] if it[0] == "l"]
    if not segs or not g["color"]:
        continue
    xmin = min(min(s[0], s[2]) for s in segs)
    xmax = max(max(s[0], s[2]) for s in segs)
    ymin = min(min(s[1], s[3]) for s in segs)
    if xmax - xmin > 300 and g["n"] > 500:
        runs.append({"first": g["i"], "last": g["i"], "segs": segs, "kind": "solid", "x": [xmin, xmax], "y": ymin})
        cur = None
        continue
    if xmin < 118 or xmax > 485:
        cur = None
        continue
    if cur is None or xmin < cur["x"][1] - 30:
        cur = {"first": g["i"], "last": g["i"], "segs": [], "kind": "broken", "x": [xmin, xmax], "y": ymin}
        runs.append(cur)
    cur["segs"] += segs
    cur["last"] = g["i"]
    cur["x"][1] = max(cur["x"][1], xmax)
    cur["y"] = min(cur["y"], ymin)
for r in runs:
    if len(r["segs"]) > 100:
        print("run", r["first"], r["last"], r["kind"], len(r["segs"]), [round(v, 1) for v in r["x"]], "top y", round(r["y"], 1))
json.dump([r for r in runs if len(r["segs"]) > 100], open(sys.argv[2] + "/benoit_runs.json", "w", encoding="utf-8"))
