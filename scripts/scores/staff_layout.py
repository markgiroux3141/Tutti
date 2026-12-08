"""Find a printed score page's staves, systems and barlines, and crop staff x bar ranges.

Step 2 of digitizing a printed score (docs/orchestration/SCORE_DIGITIZING.md). Reading a full
orchestral page whole misses accidentals and dots; reading one staff over a few bars, zoomed,
doesn't. This finds the layout so those crops can be asked for by number:

    # the layout: an annotated page (staves numbered, bars numbered) and a JSON beside it
    python scripts/scores/staff_layout.py PAGE.png --first-bar 7 --out OUT/
    # crops: staff 3 (1-based, down the page), bars 9-12, zoomed 2x; or a whole system's bars
    python scripts/scores/staff_layout.py PAGE.png --first-bar 7 --out OUT/ --staff 3 --bars 9-12
    python scripts/scores/staff_layout.py PAGE.png --first-bar 7 --out OUT/ --system 2 --bars 15-18

PAGE.png comes from pdf_pages.py (200 dpi works for a 1890s engraved full score). Bars are
numbered along the page from --first-bar; a system's bar count is the barlines it finds, so
check the annotated page before trusting the numbers (a double bar or a scan's broken line
can add or drop one). Needs numpy and pillow only.

How it works: staff lines are rows dark over most of a staff's width (five evenly spaced make a
staff); two staves are one system when a vertical line joins them at their left end; barlines
are columns dark over the full height of most staves in a system at once (a stem is dark in
one staff only).
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


@dataclass
class Staff:
    lines: list[float]  # the five lines' y, top to bottom (px)
    x0: int  # left end of the lines
    x1: int  # right end

    @property
    def top(self) -> float:
        return self.lines[0]

    @property
    def bottom(self) -> float:
        return self.lines[-1]

    @property
    def space(self) -> float:
        return (self.bottom - self.top) / 4


@dataclass
class System:
    staves: list[int]  # indices into the page's staves
    barlines: list[int]  # x of each barline, the system's left edge first
    first_bar: int = 0  # the bar number of its first bar

    @property
    def n_bars(self) -> int:
        return len(self.barlines) - 1


@dataclass
class Layout:
    width: int
    height: int
    staves: list[Staff] = field(default_factory=list)
    systems: list[System] = field(default_factory=list)

    def system_of(self, staff: int) -> System:
        return next(s for s in self.systems if staff in s.staves)

    def bar_span(self, sys: System, a: int, b: int) -> tuple[int, int]:
        """x from bar a's left barline to bar b's right barline (bar numbers)."""
        i, j = a - sys.first_bar, b - sys.first_bar
        if not (0 <= i <= j < sys.n_bars):
            raise ValueError(
                f"bars {a}-{b} not in this system (bars {sys.first_bar}-"
                f"{sys.first_bar + sys.n_bars - 1})"
            )
        return sys.barlines[i], sys.barlines[j + 1]


def _runs(mask: np.ndarray) -> list[tuple[int, int]]:
    """(start, stop) of the True runs of a 1-D mask."""
    d = np.diff(np.concatenate([[0], mask.astype(np.int8), [0]]))
    return list(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1), strict=True))


def _longest(mask: np.ndarray, gap: int = 3) -> int:
    """The longest run of a 1-D mask, gaps up to ``gap`` px closed (a scan's breaks)."""
    closed = np.convolve(mask.astype(float), np.ones(2 * gap + 1), "same") > 0
    runs = _runs(closed)
    return max((b - a for a, b in runs), default=0)


def find_staves(ink: np.ndarray, min_frac: float = 0.35) -> list[Staff]:
    """Five-line staves. A staff line is one stroke across the whole staff; a beam row can be
    as dark overall (16ths in every bar) but breaks between groups and at barlines. So: rows
    dark over ``min_frac`` of the width, kept when their longest unbroken stroke is most of the
    longest on the page, each placed at its darkest row (a beam touching a line widens the run),
    then grouped in fives with even spacing."""
    thick = ink.copy()  # a skewed line spreads over two rows: thicken by a pixel each way
    thick[1:] |= ink[:-1]
    thick[:-1] |= ink[1:]
    dark = np.flatnonzero(thick.mean(axis=1) > min_frac)
    if len(dark) == 0:
        return []
    # each dark row's longest unbroken stroke (6 px of scan breaks bridged)
    stroke = np.zeros(ink.shape[0])
    for r in dark:
        stroke[r] = _longest(thick[r], 6)
    longest = stroke.max()
    lines = []
    for a, b in _runs(stroke >= 0.6 * longest):  # a line's rows (two lines never touch)
        lines.append((a + b - 1) / 2)
    staves: list[Staff] = []
    i = 0
    while i + 4 < len(lines):
        ys = lines[i : i + 5]
        gaps = np.diff(ys)
        if gaps.min() > 3 and gaps.max() < 1.3 * gaps.min():
            band = ink[int(ys[0]) - 1 : int(ys[4]) + 2]
            cols = np.flatnonzero(band.mean(axis=0) > 0.6)
            if len(cols):
                staves.append(Staff([float(y) for y in ys], int(cols.min()), int(cols.max())))
                i += 5
                continue
        i += 1
    return staves


def _full_columns(ink: np.ndarray, s: Staff) -> np.ndarray:
    """Centres of the columns dark through the staff's full height (barlines, some stems)."""
    band = ink[int(s.top) : int(s.bottom) + 1]
    xs = np.array([(a + b - 1) / 2 for a, b in _runs(band.mean(axis=0) > 0.92)])
    return xs[(xs > s.x0 + 3 * s.space) & (xs < s.x1 - s.space)]


def _staff_dark(ink: np.ndarray, s: Staff) -> np.ndarray:
    return ink[int(s.top) : int(s.bottom) + 1].mean(axis=0) > 0.92


def _gap_dark(ink: np.ndarray, upper: Staff, lower: Staff) -> np.ndarray:
    """Columns dark across the gap between two staves: a barline drawn through an instrument
    group (stems and notes never cross a gap)."""
    y0, y1 = int(upper.bottom) + 2, int(lower.top) - 1
    if y1 <= y0:
        return np.zeros(ink.shape[1], bool)
    g = ink[y0:y1].mean(axis=0) > 0.85
    return np.convolve(g, np.ones(3), "same") > 0  # a slightly slanted line


def _joined(ink: np.ndarray, upper: Staff, lower: Staff) -> bool:
    """One system: barlines drawn through the gap between them (one instrument group), or else
    most of their inner barline candidates line up (two systems' can meet by chance, but not
    most of them)."""
    both = _staff_dark(ink, upper) & _staff_dark(ink, lower)
    lo, hi = max(upper.x0, lower.x0) + int(3 * upper.space), min(upper.x1, lower.x1)
    through = both & _gap_dark(ink, upper, lower)
    if len(_runs(through[lo:hi])) >= 2:
        return True
    a, b = _full_columns(ink, upper), _full_columns(ink, lower)
    if len(a) == 0 or len(b) == 0:
        return False
    hits = sum(bool((np.abs(b - x) <= 3).any()) for x in a)
    return hits >= max(2, 0.8 * min(len(a), len(b)))


def find_barlines(ink: np.ndarray, staves: list[Staff], idx: list[int]) -> list[int]:
    """Columns dark through the full height of at least 3/4 of the system's staves; where the
    system draws barlines through its groups' gaps, those columns must cross a gap too (aligned
    stems, e.g. violas and cellos in the same rhythm, don't)."""

    def widen(m: np.ndarray) -> np.ndarray:  # a scan's skew moves a barline a few px per staff
        return np.convolve(m, np.ones(7), "same") > 0

    votes = sum(widen(_staff_dark(ink, staves[k])).astype(int) for k in idx)
    gaps = np.zeros(ink.shape[1], int)
    for k0, k1 in zip(idx, idx[1:], strict=False):
        gaps += widen(_gap_dark(ink, staves[k0], staves[k1]))
    need = max(1, int(np.ceil(0.75 * len(idx))))
    cand = votes >= need
    if (cand & (gaps > 0)).sum() > 0 and len(_runs(cand & (gaps > 0))) >= 2:
        cand &= gaps > 0
    xs = [int((a + b - 1) / 2) for a, b in _runs(cand)]
    left = min(staves[k].x0 for k in idx)
    right = max(staves[k].x1 for k in idx)
    # the system's left edge is its first barline; merge double bars; keep inside the staves
    near = 4 * staves[idx[0]].space
    out = [left]
    for x in xs:
        if x - out[-1] > near:
            out.append(x)
        elif len(out) > 1:
            out[-1] = x  # a double bar: its right line
    if right - out[-1] > near:
        out.append(right)
    return out


WORK_WIDTH = 1460  # px: the thresholds are tuned for a page this wide (a 200-dpi octavo score)


def layout(img: Image.Image, first_bar: int = 1) -> Layout:
    """The layout found on a copy WORK_WIDTH wide, in the page's own pixels."""
    f = img.width / WORK_WIDTH
    work = img.convert("L").resize((WORK_WIDTH, round(img.height / f)), Image.LANCZOS)
    lay = _layout(work, first_bar)
    lay.width, lay.height = img.width, img.height
    for s in lay.staves:
        s.lines = [y * f for y in s.lines]
        s.x0, s.x1 = round(s.x0 * f), round(s.x1 * f)
    for sys in lay.systems:
        sys.barlines = [round(x * f) for x in sys.barlines]
    return lay


def _layout(img: Image.Image, first_bar: int) -> Layout:
    g = np.asarray(img, dtype=np.float32)
    ink = g < 140
    lay = Layout(g.shape[1], g.shape[0], find_staves(ink))
    groups: list[list[int]] = []
    for k in range(len(lay.staves)):
        if groups and _joined(ink, lay.staves[k - 1], lay.staves[k]):
            groups[-1].append(k)
        else:
            groups.append([k])
    bar = first_bar
    for idx in groups:
        sys = System(idx, find_barlines(ink, lay.staves, idx), bar)
        lay.systems.append(sys)
        bar += sys.n_bars
    return lay


def annotate(img: Image.Image, lay: Layout) -> Image.Image:
    out = img.convert("RGB")
    d = ImageDraw.Draw(out)
    for k, s in enumerate(lay.staves):
        d.text((max(0, s.x0 - 40), s.top + s.space), f"{k + 1}", fill=(220, 0, 0))
        d.line([(s.x0, s.top), (s.x0, s.bottom)], fill=(220, 0, 0), width=3)
    for j, sys in enumerate(lay.systems):
        top = lay.staves[sys.staves[0]].top
        bot = lay.staves[sys.staves[-1]].bottom
        for i, x in enumerate(sys.barlines):
            d.line([(x, top - 10), (x, bot + 10)], fill=(0, 120, 255), width=2)
            if i < sys.n_bars:
                d.text((x + 4, top - 24), f"{sys.first_bar + i}", fill=(0, 120, 255))
        d.text((5, top - 24), f"S{j + 1}", fill=(0, 160, 0))
    return out


def crop(
    img: Image.Image, lay: Layout, staves: list[int], a: int, b: int, zoom: float = 2.0
) -> Image.Image:
    """Staves (0-based, one system) over bars a-b, with room for ledger lines and marks."""
    sys = lay.system_of(staves[0])
    x0, x1 = lay.bar_span(sys, a, b)
    top = lay.staves[staves[0]]
    bot = lay.staves[staves[-1]]
    pad = 5 * top.space
    box = (
        max(0, x0 - int(top.space)),
        max(0, int(top.top - pad)),
        min(lay.width, x1 + int(top.space)),
        min(lay.height, int(bot.bottom + pad)),
    )
    c = img.crop(box)
    return c.resize((int(c.width * zoom), int(c.height * zoom)), Image.LANCZOS)


def parse_range(s: str) -> tuple[int, int]:
    a, _, b = s.partition("-")
    return int(a), int(b or a)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("page", type=Path)
    ap.add_argument("--first-bar", type=int, default=1, help="the page's first bar number")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--staff", help="staff or staves to crop, 1-based down the page: 3 or 3-5")
    ap.add_argument("--system", type=int, help="crop a whole system (1-based)")
    ap.add_argument("--bars", help="bar range to crop, e.g. 9-12")
    ap.add_argument("--zoom", type=float, default=2.0)
    a = ap.parse_args()

    img = Image.open(a.page)
    lay = layout(img, a.first_bar)
    a.out.mkdir(parents=True, exist_ok=True)
    stem = a.page.stem
    if not (a.staff or a.system):
        annotate(img, lay).save(a.out / f"{stem}_layout.png")
        (a.out / f"{stem}_layout.json").write_text(
            json.dumps(asdict(lay), indent=1), encoding="utf-8", newline="\n"
        )
        for j, sys in enumerate(lay.systems):
            last = sys.first_bar + sys.n_bars - 1
            st = [k + 1 for k in sys.staves]
            print(f"S{j + 1}: staves {st[0]}-{st[-1]} ({len(st)}), bars {sys.first_bar}-{last}")
        print(f"-> {a.out / f'{stem}_layout.png'}")
        return
    if not a.bars:
        ap.error("--staff / --system need --bars")
    bars = parse_range(a.bars)
    if a.system:
        idx = lay.systems[a.system - 1].staves
        tag = f"S{a.system}"
    else:
        s0, s1 = parse_range(a.staff)
        idx = list(range(s0 - 1, s1))
        tag = f"st{s0}" + (f"-{s1}" if s1 != s0 else "")
    p = a.out / f"{stem}_{tag}_b{bars[0]}-{bars[1]}.png"
    crop(img, lay, idx, *bars, zoom=a.zoom).save(p)
    print(f"-> {p}")


if __name__ == "__main__":
    main()
