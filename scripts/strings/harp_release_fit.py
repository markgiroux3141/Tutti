"""Fit the fingertip's end radius R and the p / mf / f grips (one gesture for every string) to the
real notes, from the R x grip grid (``harp_release_grid.py``'s grip_grid_*.json, real_refs.json).

    uv run python scripts/strings/harp_release_fit.py a b    (seconds)

Checks, each a term of the cost:
- brightness per dynamic on B6 / B5 / E5 (strings 3 / 10 / 14): log10(hf + 0.01) and log2 of the
  centroid against the real notes of that dynamic (p: RWC P; mf: VCSL mf, RWC M; f: VCSL f,
  RWC F; the mean of the logs);
- the level steps p -> mf and p -> f on every grid string against RWC's (dB);
- string 30 inside Chadefaux (D 0.5-8 mm, V 0.2-5 m/s, slip 1.2-6 ms): a hard gate.
"""

import itertools
import json
import math
import sys

import numpy as np

from tutti.core.common import REPO

OUT = REPO / "reports" / "strings" / "harp" / "release"
grid = {}
for tag in sys.argv[1:] or ["a", "b"]:
    grid.update(json.loads((OUT / f"grip_grid_{tag}.json").read_text(encoding="utf-8")))
real = json.loads((OUT / "real_refs.json").read_text(encoding="utf-8"))
REAL_KEYS = {"p": ["RWC P"], "mf": ["VCSL mf", "RWC M"], "f": ["VCSL f", "RWC F"]}
BRIGHT = ["3", "10", "14"]
STEP_STRINGS = ["3", "10", "14", "30"]


def lhf(x):
    return math.log10(x + 0.01)


def target(lab, dyn):
    rs = [real[f"{lab} {k}"] for k in REAL_KEYS[dyn] if f"{lab} {k}" in real]
    return (
        float(np.mean([lhf(r["hf"]) for r in rs])),
        float(np.mean([math.log2(r["cen"]) for r in rs])),
    )


def rwc_steps(lab):
    p, m, f = (real[f"{lab} RWC {d}"]["lvl"] for d in ("P", "M", "F"))
    return m - p, f - p


radii = sorted({float(k.split()[1][1:]) for k in grid})
grips = sorted({float(k.split()[2][1:]) for k in grid})


def cell(lab, r, g):
    return grid.get(f"{lab} R{r} g{g}")


rows = []
for r in radii:
    for gp, gm, gf in itertools.combinations(grips, 3):
        cost_b = cost_s = 0.0
        ok = True
        detail = {}
        for lab in sorted(set(BRIGHT + STEP_STRINGS), key=int):
            cs = {d: cell(lab, r, g) for d, g in (("p", gp), ("mf", gm), ("f", gf))}
            if any(c is None for c in cs.values()):
                ok = False
                break
            if lab in BRIGHT:
                for d, c in cs.items():
                    th, tc = target(lab, d)
                    cost_b += (lhf(c["hf"]) - th) ** 2 + (math.log2(c["cen"]) - tc) ** 2
            sm, sf = rwc_steps(lab)
            mm, mf_ = cs["mf"]["lvl"] - cs["p"]["lvl"], cs["f"]["lvl"] - cs["p"]["lvl"]
            cost_s += ((mm - sm) / 6.0) ** 2 + ((mf_ - sf) / 6.0) ** 2
            detail[lab] = (round(mm, 1), round(mf_, 1), round(sm, 1), round(sf, 1))
            if lab == "30":
                for c in cs.values():
                    if not (
                        0.5 <= c["D_mm"] <= 8 and 0.2 <= c["V"] <= 5 and 1.2 <= c["slip_ms"] <= 6
                    ):
                        ok = False
        if ok:
            rows.append((cost_b + cost_s, cost_b, cost_s, r, gp, gm, gf, detail))
rows.sort(key=lambda x: x[0])
for row in rows[:15]:
    tot, cb, cs_, r, gp, gm, gf, det = row
    print(f"cost {tot:6.2f} (bright {cb:5.2f} steps {cs_:5.2f}) R {r} g {gp}/{gm}/{gf} steps {det}")
best = rows[0]
r, gp, gm, gf = best[3:7]
print("\nbest, per string and dynamic (model | real):")
for lab in sorted(set(BRIGHT + STEP_STRINGS), key=int):
    for d, g in (("p", gp), ("mf", gm), ("f", gf)):
        c = cell(lab, r, g)
        rs = {
            k: (real[f"{lab} {k}"]["hf"], real[f"{lab} {k}"]["cen"])
            for k in REAL_KEYS[d]
            if f"{lab} {k}" in real
        }
        print(
            f"  {lab:>2} {d:2s} g {g}: hf {c['hf']:.3f} cen {c['cen']} lvl {c['lvl']} D {c['D_mm']}"
            f" V {c['V']} slip {c['slip_ms']} | real {rs}"
        )
