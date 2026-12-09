"""The bassoon's tube against the measured Heckel (docs/woodwind/BASSOON_PLAN.md B1): the
provisional bore and holes (``tutti/woodwind/bassoon.py``) on the double-reed engine's grid
(``bore_impedance``), each first-register fingering's impedance peaks against Petersen et al. 2021's
measured ones (``data/datasheets/ petersen_2021_fig2_peaks.csv``), at the bocal's input with no reed
(as measured).

    uv run python scripts/woodwind/bassoon_passive.py table     # every fingering, model vs measured
    uv run python scripts/woodwind/bassoon_passive.py identify  # which hole each key opens
    uv run python scripts/woodwind/bassoon_passive.py fig7      # Bb1 / Bb2 / F3 with Fig. 7's holes
"""

from __future__ import annotations

import csv
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

from tutti.woodwind import bassoon as bn
from tutti.woodwind import bore_impedance as bi

ROOT = Path(__file__).resolve().parents[2]
FREQS = np.geomspace(40.0, 1200.0, 2400)
BAND1_HZ = 480.0  # Petersen's first band (the harmonic peaks): the fit's and the check's range


def measured() -> dict[str, list[float]]:
    out = defaultdict(list)
    with open(ROOT / "data/datasheets/petersen_2021_fig2_peaks.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            out[row["fingering"]].append(float(row["f_hz"]))
    return dict(out)


def model_peaks(open_sets: list[set[int]], geo: bn.Body | None = None) -> list[list[float]]:
    geo = geo or bn.Body()
    bore = geo.bore(reed=False)
    area = np.zeros((len(open_sets), len(geo.hole_x_m)))
    for i, s in enumerate(open_sets):
        for h in s:
            area[i, h] = math.pi * geo.hole_b_m[h] ** 2
    z = bi.input_impedance(bore, area, FREQS)
    return [[f for f, _ in bi.peaks(row, FREQS, floor=0.02)] for row in z]


def score(
    model: list[float], meas: list[float], fmax: float = BAND1_HZ
) -> tuple[float, list[float]]:
    """rms cents of each measured peak under fmax to the nearest model peak."""
    c = []
    for f in meas:
        if f > fmax:
            continue
        near = min(model, key=lambda m: abs(math.log2(m / f)))
        c.append(1200 * math.log2(near / f))
    return (float(np.sqrt(np.mean(np.square(c)))) if c else float("nan")), c


def table() -> None:
    meas = measured()
    names = [n for n in bn.FIRST_REGISTER if n in meas]
    sets = [bn.open_holes(n) for n in names]
    mp = model_peaks(sets)
    head = f"{'note':5} {'meas f1':>8} {'model f1':>8} {'f1 c':>6} {'rms c':>6}"
    print(f"{head}  first peaks: measured / model")
    tot = []
    for n, m in zip(names, mp, strict=True):
        rms, _ = score(m, meas[n])
        tot.append(rms)
        f1m, f1 = meas[n][0], m[0]
        a = " ".join(f"{v:.0f}" for v in meas[n][:5])
        b = " ".join(f"{v:.0f}" for v in m[:5])
        print(f"{n:5} {f1m:8.1f} {f1:8.1f} {1200 * math.log2(f1 / f1m):6.0f} {rms:6.0f}  {a} / {b}")
    print(f"mean rms {np.mean(tot):.0f} c")


def fig7() -> None:
    """Petersen's three fingerings with the open holes Fig. 7 shows (no key map involved): the bore
    and the holes' sizes alone against the measured peaks."""
    meas = measured()
    states = defaultdict(set)
    with open(ROOT / "data/datasheets/petersen_2021_fig7_holes.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            for col, name in (("bb1", "A#1"), ("bb2", "A#2"), ("f3", "F3")):
                if row[col] == "open":
                    states[name].add(bn.hole_index(float(row["x_m"]) * 1e3))
    names = ["A#1", "A#2", "F3"]
    for n, m in zip(names, model_peaks([states[n] for n in names]), strict=True):
        rms, c = score(m, meas[n])
        print(f"{n:4} rms {rms:4.0f} c; peak by peak (c): {' '.join(f'{v:+.0f}' for v in c)}")
        print(f"     measured {' '.join(f'{v:.0f}' for v in meas[n] if v < BAND1_HZ)}")
        print(f"     model    {' '.join(f'{v:.0f}' for v in m if v < BAND1_HZ)}")


# The chromatic chain: (note, parent note, candidate hole groups to add, x mm). The parent's chosen
# open set plus one candidate; the best-scoring candidate is kept for the children.
CHAIN = (
    ("B1", "A#1", ((2279.3,),)),
    ("C2", "B1", ((2130.6,),)),
    ("C#2", "C2", ((1999.5,), (1743.3,))),
    ("D2", "C2", ((1847.2,),)),
    ("D#2", "D2", ((1743.3,), (1999.5,))),
    ("E2", "D2", ((1629.5,),)),
    ("F2", "E2", ((1505.4,),)),
    ("F#2", "F2", ((1387.5,), (1391.9,), (1416.2,), (1426.0,), (1416.2, 1426.0), (1321.0,))),
    ("G2", "F2", ((1321.0,), (1416.2,), (1426.0,), (1416.2, 1426.0), (1387.5,), (1391.9,))),
    ("G#2", "G2", ((1252.1,), (1273.0,), (1238.4,), (1121.0,))),
    ("A2", "G2", ((1238.4,), (1121.0,), (1238.4, 1121.0), (1252.1,), (1273.0,))),
    ("A#2", "A2", ((971.0,), (879.0,))),
    ("B2", "A2", ((904.8,), (879.0,))),
    ("C3", "B2", ((832.0,), (831.0,))),
    ("C#3", "C3", ((732.0,), (781.5,), (831.0,), (879.0,))),
    ("D3", "C3", ((668.2,),)),
    ("D#3", "C3", ((633.0,),)),
    ("E3", "D#3", ((668.2,),)),
    ("F3", "E3", ((552.0,), (544.0,))),
)


def identify() -> None:
    """The chain from Bb1 (all shut): each step adds one hole (group) to its parent's open set; the
    steps whose hole Fig. 7 doesn't pin try every candidate, scored against the measured peaks (rms
    c under 480 Hz)."""
    meas = measured()
    chosen: dict[str, set[int]] = {"A#1": set()}
    for note, parent, cands in CHAIN:
        base = chosen[parent]
        sets = [base | {bn.hole_index(x) for x in grp} for grp in cands]
        rows = sorted(
            ((score(m, meas[note])[0], k) for k, m in enumerate(model_peaks(sets))),
            key=lambda r: r[0],
        )
        chosen[note] = sets[rows[0][1]]
        f1 = model_peaks([chosen[note]])[0][0]
        best = "; ".join(f"{'+'.join(f'{x:.0f}' for x in cands[k])} {r:.0f} c" for r, k in rows[:4])
        print(f"{note:4} f1 {f1:6.1f} (meas {meas[note][0]:6.1f}): {best}")


if __name__ == "__main__":
    {"table": table, "identify": identify, "fig7": fig7}[
        sys.argv[1] if len(sys.argv) > 1 else "table"
    ]()
