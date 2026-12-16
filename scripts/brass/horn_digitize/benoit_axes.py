# ruff: noqa
"""Benoit & Chick 2006 Fig. 1: find the axes' ticks and print the paths' structure."""

import json
import sys

d = json.load(open(sys.argv[1], encoding="utf-8"))
dr = d["drawings"]
# every straight item that is exactly horizontal or vertical and longer than 2 pt
hv = []
for g in dr:
    for it in g["items"]:
        if it[0] == "l":
            x0, y0, x1, y1 = it[1:]
            if abs(x0 - x1) < 1e-3 and abs(y0 - y1) > 1.5:
                hv.append(("v", round(x0, 3), round(min(y0, y1), 3), round(max(y0, y1), 3), g["i"]))
            elif abs(y0 - y1) < 1e-3 and abs(x0 - x1) > 1.5:
                hv.append(("h", round(y0, 3), round(min(x0, x1), 3), round(max(x0, x1), 3), g["i"]))
for h in sorted(set(hv)):
    print(h)
print("---- drawing 2 first 12 and last 12 items")
g = dr[2]
for it in g["items"][:12]:
    print([round(v, 3) if not isinstance(v, str) else v for v in it])
print("...")
for it in g["items"][-12:]:
    print([round(v, 3) if not isinstance(v, str) else v for v in it])
print("---- dotted: count of 1-item drawings", sum(1 for g in dr if g["n"] == 1 and g["color"]))
