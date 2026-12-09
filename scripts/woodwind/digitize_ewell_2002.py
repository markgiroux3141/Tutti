"""Digitize Ewell & Williams 2002, "Measurements of North American Bassoon Reeds", The Double
Reed 23(3), 97-104 (cache/woodwind/sources/bassoon/NorthAmericanBssnReedsDR25_3.pdf; the user,
2026-12-07): eight finished cane reeds by named North American makers (#31-#46), measured by
K. Williams with a dial caliper, a dial indicator (Forrest H-22 BA) and drill bits, tested by
T. Ewell on Heckel #12859 with a Heckel C0 bocal. The PDF has a text layer; the tables are read
from it (no raster reading).

Per reed (``ewell_2002_reeds.csv``): the maker, the reed's and the blade's length, the width at
the tip and at the collar, the wires' places (from the butt, as printed), the crow's pitch,
Ewell's timbre ratings (1-5: Low = the fundamental's resonance, Middle = the mid harmonics',
High = the high overtones'; he plays on Low 4 / Middle 4 / High 2) and his comments.

Tables (``ewell_2002_tables.csv``: reed, kind, x_mm, col, value):
- 'thickness_upper' / 'thickness_lower': the blade's thickness at x_mm from the tip, col 1-5
  across the width (1 and 5 the edges, 3 the centre line; Fig. 1). **Units as printed (no unit
  given)**: they read as hundredths of a mm (0.13-0.34 at 1 mm, ~1.0 at the collar); the method
  article (Ewell & Goranson, "Double Reed Measurements Part 1: Bassoon Reeds", The Double Reed
  23/4, 2000) is not yet fetched (provisional: units inferred).
- 'aperture': at x_mm from the tip, the printed mm value (the opening's height, from the printed
  inches; outer or inner per the method article: unconfirmed).
- 'drill': the largest drill bit (diameter mm, from its printed fraction of an inch) entering
  the tube, with the printed 'length mm' (taken as its depth from the butt: unconfirmed).

From the repo's root (the PDF and data/datasheets as the two arguments):

    uv run --no-project --with pymupdf python -I scripts/woodwind/digitize_ewell_2002.py PDF DIR
"""

from __future__ import annotations

import csv
import re
import sys
from fractions import Fraction
from pathlib import Path

HEADERS = ("THE DOUBLE REED", "MEASUREMENTS OF NORTH AMERICAN BASSOON REEDS")
STATIONS = (1, 2, 3, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28)


def page_text(pdf: str) -> str:
    import pymupdf

    out = []
    for page in pymupdf.open(pdf):
        lines = page.get_text().splitlines()
        keep, skip_next = [], False
        for ln in lines:
            s = ln.strip()
            if skip_next:  # the page number after the running title
                skip_next = False
                continue
            if s in HEADERS:
                skip_next = True
                continue
            if s.startswith("Double Reed Vol."):
                continue
            keep.append(s)
        out.append(" ".join(keep))
    return " ".join(out).replace("\xad", "-")


def num(tok: str) -> float | None:
    return None if tok == "-" else float(tok)


def isnum(tok: str) -> bool:
    return tok == "-" or re.fullmatch(r"\d+(\.\d+)?", tok) is not None


def labelled_groups(tokens: list[str]) -> list[tuple[str, list[float | None]]]:
    groups: list[tuple[str, list]] = []
    for t in tokens:
        if t in ("mm", "in"):
            groups.append((t, []))
        elif groups and isnum(t):
            groups[-1][1].append(num(t))
    return groups


def parse_reed(no: int, chunk: str) -> tuple[dict, list[tuple]]:
    text = re.sub(r"\s+", " ", chunk)
    meta: dict = {"reed": no}
    m = re.match(r"REED #\d+\. (.*?)\.", text)
    meta["maker"] = m.group(1) if m else ""
    lens = re.findall(r"was [\d.]+ in \(([\d.]+) ?mm\) in length", text)
    meta["length_mm"] = float(lens[0]) if lens else None
    meta["blade_mm"] = float(lens[1]) if len(lens) > 1 else None
    tip = re.search(r"at the tip was [\d.]+ in \(([\d.]+) ?mm\)", text)
    col = re.search(r"at the collar was [\d.]+ in \(([\d.]+) ?mm\)", text)
    meta["tip_w_mm"] = float(tip.group(1)) if tip else None
    meta["collar_w_mm"] = float(col.group(1)) if col else None
    wires = re.search(r"wires? at (.*?)\. ", text)
    meta["wires_mm"] = " ".join(re.findall(r"\(([\d.]+) ?mm\)", wires.group(1))) if wires else ""
    crow = re.search(r"crowed an? ([A-G][#b]?)", text)
    meta["crow"] = crow.group(1) if crow else ""
    rate = re.search(r"Low (\d), Middle (\d), High (\d)", text)
    meta["low"], meta["middle"], meta["high"] = (int(x) for x in rate.groups()) if rate else (
        None, None, None)  # fmt: skip
    com = re.search(r"Comments by Ewell\. (.*?) Drill Bit", text)
    meta["comment"] = com.group(1).strip() if com else ""

    rows: list[tuple] = []
    # the drill bits and their lengths
    d = re.search(r"Drill Bit (.*?) length mm (.*?) Blade Aperture", text)
    if d:
        bits = d.group(1).split()
        lens_ = [num(x) for x in d.group(2).split()]
        for b, x in zip(bits, lens_, strict=True):
            if x is not None:  # '-': the bit didn't enter
                rows.append((no, "drill", x, "", round(float(Fraction(b)) * 25.4, 3)))
    # the aperture: (positions, inches, mm) triples
    a = re.search(r"Blade Aperture Measurements (.*?) Blade Thickness", text)
    if a:
        g = labelled_groups(a.group(1).split())
        for k in range(0, len(g) - 2, 3):
            pos, _inch, mm = g[k][1], g[k + 1][1], g[k + 2][1]
            for x, v in zip(pos, mm, strict=True):
                if v is not None:
                    rows.append((no, "aperture", x, "", v))
    # the thickness: rows of (x, 5 upper, x, 5 lower)
    t = re.search(r"Blade Thickness Measurements Upper Lower (.*)", text)
    if t:
        toks = t.group(1).split()
        i = 0
        while i + 12 <= len(toks) and all(isnum(x) for x in toks[i : i + 12]):
            r = [float(x) for x in toks[i : i + 12]]
            if r[0] != r[6] or r[0] not in STATIONS:
                raise ValueError(f"reed {no}: bad row {toks[i : i + 12]}")
            for c in range(5):
                rows.append((no, "thickness_upper", r[0], c + 1, r[1 + c]))
                rows.append((no, "thickness_lower", r[6], c + 1, r[7 + c]))
            i += 12
    return meta, rows


def main() -> None:
    pdf, out = sys.argv[1], Path(sys.argv[2])
    sys.stdout.reconfigure(encoding="utf-8")
    text = page_text(pdf)
    parts = re.split(r"(?=REED #\d+\. )", text)
    metas, rows = [], []
    for p in parts[1:]:
        no = int(re.match(r"REED #(\d+)", p).group(1))
        mt, rw = parse_reed(no, p)
        metas.append(mt)
        rows += rw
        n_th = sum(1 for r in rw if r[1] == "thickness_upper") // 5
        n_ap = sum(1 for r in rw if r[1] == "aperture")
        n_dr = sum(1 for r in rw if r[1] == "drill")
        print(f"#{no} {mt['maker'][:40]:40s} crow {mt['crow']:2s} L/M/H {mt['low']}/{mt['middle']}/"
              f"{mt['high']}  thickness rows {n_th}  aperture {n_ap}  drill {n_dr}")  # fmt: skip
    with open(out / "ewell_2002_reeds.csv", "w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=list(metas[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(metas)
    with open(out / "ewell_2002_tables.csv", "w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(("reed", "kind", "x_mm", "col", "value"))
        w.writerows(rows)


if __name__ == "__main__":
    main()
