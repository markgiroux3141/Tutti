"""The bassoon's full range, Bb1-D5 (docs/woodwind/BASSOON_PLAN.md B4; the user, 2026-12-08: "extend
the instrument to its full range so we can test those notes"). bassoon.CHART_UPPER's fingerings
(WFG's chart, data/datasheets/wfg_bassoon_chart.csv) on the fitted tube.

``passive``: each fingering's input impedance with the reed's channel in front (the playing
tube), the peak nearest the note (cents re A440), which mode it is (its rank among the peaks),
its height re the strongest peak below it, and the first register beside it as the yardstick
(the fit's tube plays its first register ~at its peaks).

    uv run python scripts/woodwind/bassoon_range.py passive        # seconds
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

from tutti.woodwind import bassoon as bn  # noqa: E402
from tutti.woodwind import bore_impedance as bi  # noqa: E402
from tutti.woodwind.bassoon_design import main_bassoon  # noqa: E402

OUT = ROOT / "reports/woodwind/bassoon/range"
FREQS = np.geomspace(40.0, 2500.0, 6000)


def impedance(notes: list[str]) -> np.ndarray:
    body = main_bassoon()
    area = np.zeros((len(notes), len(body.holes)))
    for i, n in enumerate(notes):
        for h, share in bn.hole_fractions(n).items():
            area[i, h] = share * math.pi * body.holes[h].b_m ** 2
    return bi.input_impedance(body.bore(reed=True), area, FREQS)


def passive() -> None:
    import bassoon_b3 as b3

    notes = list(bn.FULL_RANGE)
    z = impedance(notes)
    rows = {}
    print("note  f nominal   nearest peak  cents  mode  height re the strongest below (dB)")
    for n, row in zip(notes, z, strict=True):
        f0 = b3.hz(b3.midi(n))
        pk = bi.peaks(row, FREQS, floor=0.02)
        fs = np.array([f for f, _ in pk])
        hs = np.array([abs(np.interp(f, FREQS, np.abs(row))) for f in fs])
        k = int(np.argmin(np.abs(np.log2(fs / f0))))
        c = 1200 * math.log2(fs[k] / f0)
        below = hs[:k]
        rel = 20 * math.log10(hs[k] / below.max()) if below.size else 0.0
        rows[n] = {"f_hz": f0, "peak_hz": float(fs[k]), "cents": c, "mode": k + 1,
                   "re_strongest_below_db": rel, "peaks_hz": fs[:6].round(1).tolist()}  # fmt: skip
        tag = "" if n in bn.CHART else "  (upper)"
        print(f"{n:4s} {f0:7.1f} {fs[k]:9.1f} {c:+7.0f} {k + 1:4d} {rel:+8.1f}"
              f"   peaks {' '.join(f'{f:.0f}' for f in fs[:5])}{tag}")  # fmt: skip
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "passive.json").write_text(json.dumps(rows, indent=1), encoding="utf-8", newline="\n")


def flicks() -> None:
    """The A, B, D flick keys' holes: every assignment of the three to Fig. 7's five small shut wing
    holes (354, 392, 449, 527, 544 mm), scored on the notes that hold them (A4 A#4 'a', B4 C5 'b',
    C#5 D5 'd'): the target peak's height re the strongest below it (the register's pull) and its
    cents (|c| over 100 costs)."""
    import itertools

    import bassoon_b3 as b3

    cands = (354.1, 391.9, 448.8, 527.1, 544.4)
    notes = ("A4", "A#4", "B4", "C5", "C#5", "D5")
    out = []
    for xa, xb, xd in itertools.permutations(cands, 3):
        keys = dict(bn.KEYS, a=("C", (xa,)), b=("C", (xb,)), d=("C", (xd,)))
        body = main_bassoon()
        area = np.zeros((len(notes), len(body.holes)))
        for i, n in enumerate(notes):
            for h, share in bn.hole_fractions(n, keys).items():
                area[i, h] = share * math.pi * body.holes[h].b_m ** 2
        z = bi.input_impedance(body.bore(reed=True), area, FREQS)
        score, cells = 0.0, []
        for n, row in zip(notes, z, strict=True):
            f0 = b3.hz(b3.midi(n))
            fs = np.array([f for f, _ in bi.peaks(row, FREQS, floor=0.02)])
            hs = np.interp(fs, FREQS, np.abs(row))
            k = int(np.argmin(np.abs(np.log2(fs / f0))))
            c = 1200 * math.log2(fs[k] / f0)
            rel = 20 * math.log10(hs[k] / hs[:k].max()) if k else 0.0
            score += rel - max(0.0, abs(c) - 100) / 20
            cells.append(f"{n} {c:+.0f}c {rel:+.1f}")
        out.append((score, (xa, xb, xd), cells))
    out.sort(key=lambda r: -r[0])
    for score, xs, cells in out[:6]:
        print(f"a {xs[0]:.0f} b {xs[1]:.0f} d {xs[2]:.0f}: {score:+.1f} | {' | '.join(cells)}")
    now = next(r for r in out if r[1] == (448.8, 391.9, 354.1))
    print(f"today's (a 449, b 392, d 354): {now[0]:+.1f}, rank {out.index(now) + 1} / {len(out)}")


if __name__ == "__main__":
    {"passive": passive, "flicks": flicks}[sys.argv[1] if len(sys.argv) > 1 else "passive"]()
