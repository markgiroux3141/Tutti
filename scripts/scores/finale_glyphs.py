"""Read a Finale-engraved PDF's music glyphs: every notehead, accidental, rest, clef and text on
its staff and bar, the heads' pitch from their place on the staff (docs/orchestration/
SCORE_DIGITIZING.md: a vector score needs no notehead finder; the eye still reads rhythm).

Finale exports its music font (Maestro) as text: each symbol a glyph at an exact position, in the
font's private-use codes (0xF000 + the Mac code). The staff lines and barlines are drawings. So:

1. the staves: horizontal drawn lines, grouped in fives (``staves``);
2. the barlines: vertical drawn lines crossing a staff (``barlines``);
3. each glyph to the staff whose middle is nearest its origin (a notehead's origin is its
   centre on the staff's step), its step counted in half spaces up from the bottom line, its
   bar from the barlines; heads are named by the staff's clef (the first clef glyph on it,
   ``--clefs`` to override), without the key signature or accidentals (listed beside them).

    python scripts/scores/finale_glyphs.py SCORE.pdf --page 2 [--staff 13] [--first-bar 9]

The codes read (Maestro; checked on Fazzi's Thaïs, 2026-12-16): heads 0xCF (filled), 0xFA
(half), 0x77 (whole); 0x23 sharp, 0x62 flat, 0x6E natural; clefs 0x26 treble, 0x3F bass,
0x42 alto; rests 0xB7 (a bar's), 0xCE (quarter), 0xE4 (eighth); 0x2E a dot. Other glyphs are
listed by code.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass

import fitz  # pymupdf

HEADS = {0xCF: "q", 0xFA: "h", 0x77: "w"}
ACC = {0x23: "#", 0x62: "b", 0x6E: "n"}
CLEFS = {0x26: "treble", 0x3F: "bass", 0x42: "alto"}
RESTS = {0xB7: "R", 0xCE: "r4", 0xE4: "r8"}
# the bottom line's step as a diatonic number (C4 = 28): treble E4, bass G2, alto F3
BOTTOM = {"treble": 30, "bass": 18, "alto": 24}
LETTERS = "CDEFGAB"


@dataclass
class Glyph:
    code: int
    x: float
    y: float
    font: str
    text: str


def glyphs(page) -> list[Glyph]:
    out = []
    for b in page.get_text("rawdict")["blocks"]:
        for line in b.get("lines", []):
            for s in line["spans"]:
                for c in s["chars"]:
                    o = c["origin"]
                    code = ord(c["c"])
                    if code >= 0xF000:
                        code -= 0xF000
                    out.append(Glyph(code, o[0], o[1], s["font"], c["c"]))
    return out


def staves(page, min_w: float = 100.0) -> list[list[float]]:
    """Each staff's five line heights (top first)."""
    ys = []
    for d in page.get_drawings():
        for it in d["items"]:
            if it[0] == "l":
                p, q = it[1], it[2]
                if abs(p.y - q.y) < 0.3 and abs(q.x - p.x) > min_w:
                    ys.append(round((p.y + q.y) / 2, 2))
    ys = sorted(set(ys))
    out, run = [], []
    for y in ys:
        if run and y - run[-1] > 4.0:
            if len(run) >= 5:
                out.append(run[:5])
            run = []
        if not run or y - run[-1] > 0.5:
            run.append(y)
    if len(run) >= 5:
        out.append(run[:5])
    return out


def barlines(page, staff: list[float]) -> list[float]:
    """The x of vertical lines that cross this staff top to bottom."""
    xs = []
    top, bot = staff[0], staff[-1]
    for d in page.get_drawings():
        for it in d["items"]:
            if it[0] == "l":
                p, q = it[1], it[2]
                y0, y1 = min(p.y, q.y), max(p.y, q.y)
                if abs(p.x - q.x) < 0.3 and y0 <= top + 0.3 and y1 >= bot - 0.3:
                    xs.append(round(p.x, 1))
            elif it[0] == "re":
                r = it[1]
                if r.width < 2.0 and r.y0 <= top + 0.3 and r.y1 >= bot - 0.3:
                    xs.append(round((r.x0 + r.x1) / 2, 1))
    xs = sorted(set(xs))
    merged = []
    for x in xs:
        if not merged or x - merged[-1] > 2.0:
            merged.append(x)
    return merged


def name(step: int, clef: str) -> str:
    d = BOTTOM[clef] + step
    return f"{LETTERS[d % 7]}{d // 7}"


def read(pdf: str, page_no: int, clefs: dict | None = None) -> list[dict]:
    doc = fitz.open(pdf)
    page = doc[page_no - 1]
    st = staves(page)
    gl = glyphs(page)
    rows = []
    for k, s in enumerate(st, 1):
        mid = (s[0] + s[-1]) / 2
        half = (s[-1] - s[0]) / 8  # a step
        mine = [
            g
            for g in gl
            if min(range(len(st)), key=lambda j: abs((st[j][0] + st[j][-1]) / 2 - g.y)) == k - 1
        ]
        clef = (clefs or {}).get(k)
        if clef is None:
            cg = [g for g in mine if g.code in CLEFS and g.font.endswith("0C0t00")]
            clef = CLEFS[min(cg, key=lambda g: g.x).code] if cg else "treble"
        rows.append(
            {"staff": k, "lines": s, "mid": mid, "half": half, "clef": clef, "glyphs": mine}
        )
    # a barline crosses several staves at one x (a stem crossing a whole staff doesn't); of a
    # system's bracket and its first barline (within 3 pt) the later is the bar's start
    raw = [barlines(page, s) for s in st]
    for k, r in enumerate(rows):
        shared = [x for x in raw[k] if sum(any(abs(x - y) < 0.6 for y in o) for o in raw) >= 3]
        r["bars"] = [
            x for i, x in enumerate(shared) if not (i + 1 < len(shared) and shared[i + 1] - x < 3.0)
        ]
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--page", type=int, required=True)
    ap.add_argument("--staff", type=str, default="")
    ap.add_argument("--first-bar", type=int, default=1)
    ap.add_argument("--clefs", type=str, default="", help="staff:clef,... e.g. 14:bass")
    a = ap.parse_args()
    clefs = {int(k): v for k, v in (x.split(":") for x in a.clefs.split(",") if x)}
    want = {int(x) for x in a.staff.split(",") if x}
    out = sys.stdout
    for r in read(a.pdf, a.page, clefs):
        if want and r["staff"] not in want:
            continue
        s, bars = r["lines"], r["bars"]
        out.write(f"staff {r['staff']} y {s[0]:.1f}-{s[-1]:.1f} clef {r['clef']} barlines {bars}\n")
        for g in sorted(r["glyphs"], key=lambda g: (g.x, -g.y)):
            step = round((s[-1] - g.y) / r["half"], 1)
            bar = a.first_bar + sum(1 for x in bars[1:] if x < g.x - 0.5)
            if g.code in HEADS and g.font.endswith("0C0t00"):
                what = f"{HEADS[g.code]} {name(round(step), r['clef'])} ({step:+})"
            elif g.code in ACC and g.font.endswith("0C0t00"):
                what = f"{ACC[g.code]} at step {step:+}"
            elif g.code in RESTS and g.font.endswith("0C0t00"):
                what = RESTS[g.code]
            elif g.code in CLEFS and g.font.endswith("0C0t00"):
                what = f"clef {CLEFS[g.code]}"
            elif g.font.endswith("0C0t00"):
                what = f"glyph 0x{g.code:02X} at step {step:+}"
            else:
                what = f"text {g.text!r} ({g.font[-8:]}) at step {step:+}"
            out.write(f"  bar {bar:3d} x {g.x:6.1f}  {what}\n")


if __name__ == "__main__":
    main()
