# ruff: noqa
"""Dump a PDF page's vector drawings (summary) and text spans with positions.
usage: pdfvec.py <pdf> <page 1-based> <out.json>"""

import json
import sys

import fitz

doc = fitz.open(sys.argv[1])
page = doc[int(sys.argv[2]) - 1]
out = []
for i, d in enumerate(page.get_drawings()):
    pts = []
    for it in d["items"]:
        k = it[0]
        if k == "l":
            pts.append(["l", it[1].x, it[1].y, it[2].x, it[2].y])
        elif k == "c":
            pts.append(["c", it[1].x, it[1].y, it[2].x, it[2].y, it[3].x, it[3].y, it[4].x, it[4].y])
        elif k == "re":
            r = it[1]
            pts.append(["re", r.x0, r.y0, r.x1, r.y1])
        elif k == "qu":
            q = it[1]
            pts.append(["qu", q.ul.x, q.ul.y, q.lr.x, q.lr.y])
    out.append(
        {
            "i": i,
            "color": d.get("color"),
            "fill": d.get("fill"),
            "width": d.get("width"),
            "dashes": d.get("dashes"),
            "rect": list(d["rect"]),
            "n": len(pts),
            "items": pts,
        }
    )
spans = []
for b in page.get_text("dict")["blocks"]:
    for ln in b.get("lines", []):
        for s in ln["spans"]:
            spans.append({"text": s["text"], "bbox": list(s["bbox"]), "size": s["size"], "dir": ln.get("dir")})
json.dump({"drawings": out, "spans": spans, "page_rect": list(page.rect)}, open(sys.argv[3], "w", encoding="utf-8"))
print("drawings", len(out), "spans", len(spans), "page", list(page.rect))
big = sorted(out, key=lambda d: -d["n"])[:12]
for d in big:
    print(d["i"], "n", d["n"], "color", d["color"], "w", d["width"], "dash", d["dashes"], "rect", [round(v, 1) for v in d["rect"]])
for s in spans:
    if len(s["text"].strip()) <= 30 and s["size"] < 12.5:
        print(repr(s["text"]), [round(v, 1) for v in s["bbox"]], round(s["size"], 1))
