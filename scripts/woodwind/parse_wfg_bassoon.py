"""The WFG Heckel-system bassoon chart as a table (docs/woodwind/BASSOON_PLAN.md B4): every note's
basic fingering B♭1-B♭4 (wfg_basn_bas_1-3) and, above, the first fingering the alternate chart
lists for B4-D5 (wfg_basn_alt_3: the basic chart stops at B♭4). The fingerings in WFG's text
notation (wfg_basn_fing: LH | RH; thumb keys before the digits, little-finger keys after; 1 2 3 a
finger down, - up, ¼ ½ ¾ a hole partly covered, 0 the ring down with the hole open), with the
row's description.

    uv run python scripts/woodwind/parse_wfg_bassoon.py   # -> data/datasheets/wfg_bassoon_chart.csv
"""

from __future__ import annotations

import csv
import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "cache/woodwind/sources/bassoon/instrument/wfg"
OUT = ROOT / "data/datasheets/wfg_bassoon_chart.csv"
PAGES = ("wfg_basn_bas_1.html", "wfg_basn_bas_2.html", "wfg_basn_bas_3.html")
TOP = ("B4", "C5", "C#5", "D5")  # from the alternate chart (the basic chart ends at B♭4)
NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")


def midi(note: str) -> int:
    return 12 * (int(note[-1]) + 1) + NAMES.index(note[:-1])


def canonical(name: str) -> str:
    """'Gb3' -> 'F#3', 'Cb4' -> 'B3', 'E#4' -> 'F4' (the repo's sharps)."""
    m = 12 * (int(name[-1]) + 1) + "C D EF G A B".index(name[0]) + {"#": 1, "b": -1}.get(name[1], 0)
    return f"{NAMES[m % 12]}{m // 12 - 1}"


def rows(page: str) -> list[tuple[str, str, str]]:
    """(note, fingering, description) per row, the note from the staff image's alt text ('F#3/Gb3'),
    carried down a rowspan."""
    s = (SRC / page).read_text(encoding="latin-1")
    out, note = [], None
    for tr in re.split(r"<tr[^>]*>", s, flags=re.I)[1:]:
        alt = re.search(r'alt="([A-G][#b]?\d)(?:/[A-G][#b]?\d)?"', tr)
        if alt:
            note = canonical(alt.group(1))
        cells = [
            re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", c))).strip()
            for c in re.findall(r"<td[^>]*>(.*?)</td>", tr, flags=re.I | re.S)
        ]
        fing = [c for c in cells if "|" in c]
        if note and fing:
            desc = cells[cells.index(fing[0]) + 2] if len(cells) > cells.index(fing[0]) + 2 else ""
            out.append((note, fing[0], desc))
    return out


def main() -> None:
    table: dict[str, tuple[str, str, str]] = {}
    for page in PAGES:
        for note, fing, desc in rows(page):
            if note not in table and desc.startswith("Basic"):
                table[note] = (fing, desc, page)
    for note, fing, desc in rows("wfg_basn_alt_3.html"):
        if note in TOP and note not in table:
            desc = desc or "the alternate chart's first fingering"
            table[note] = (fing, desc, "wfg_basn_alt_3.html")
    with OUT.open("w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["note", "midi", "fingering", "description", "page"])
        for note in sorted(table, key=midi):
            w.writerow([note, midi(note), *table[note]])
    print(f"{len(table)} notes -> {OUT.relative_to(ROOT)}")
    for note in sorted(table, key=midi):
        print(f"  {note:4s} {table[note][0]}")


ALT_OUT = ROOT / "data/datasheets/wfg_bassoon_alternates.csv"
ALT_PAGES = ("wfg_basn_alt_1.html", "wfg_basn_alt_2.html", "wfg_basn_alt_3.html")


def alternates() -> None:
    """Every fingering WFG lists per note (the basic pages' and the alternate pages' rows, in page
    order) -> data/datasheets/wfg_bassoon_alternates.csv: the tuning's per-note choice
    (docs/woodwind/BASSOON_TUNING_HANDOFF.md T3: players pick alternates for intonation)."""
    seen: set[tuple[str, str]] = set()
    out = []
    for page in PAGES + ALT_PAGES:
        for k, (note, fing, desc) in enumerate(rows(page)):
            if (note, fing) in seen:
                continue
            seen.add((note, fing))
            out.append((midi(note), note, fing, desc, page, k))
    out.sort(key=lambda r: (r[0], r[4], r[5]))
    with ALT_OUT.open("w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["note", "midi", "fingering", "description", "page"])
        for m, note, fing, desc, page, _k in out:
            w.writerow([note, m, fing, desc, page])
    print(f"{len(out)} fingerings -> {ALT_OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    import sys

    alternates() if sys.argv[1:2] == ["alternates"] else main()
