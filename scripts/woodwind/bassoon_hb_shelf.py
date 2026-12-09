"""Which two-rate reed responses D = rho + (1 - rho) L(f; f_l, Q) make the note's own resonance the
first to go unstable (its threshold the lowest, by a margin), on every note; and |D| at 1.2 kHz (the
mids' cost).

    uv run python scripts/woodwind/bassoon_hb_shelf.py   # ~30 s; reports/woodwind/bassoon/hb/
"""

import sys
from pathlib import Path  # noqa: E402

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bassoon_hb as hb  # noqa: E402

notes = ["A#1", "C2", "E2", "G2", "A#2", "C3", "D3", "F3"]
tubes = {n: hb.tube(n) for n in notes}
laws = {n: hb.law_of("grothe", tubes[n].reed) for n in notes}
specs = ["qs"] + [
    f"s{rho}m{f}q{q}"
    for rho in (0.2, 0.33, 0.5, 0.7)
    for f in (100, 150, 250, 400)
    for q in (0.5, 1.0, 2.0)
]
rows = []
for spec in specs:
    d = None if spec == "qs" else hb.response(spec)
    margins = []
    for n in notes:
        th = hb.mode_thresholds(tubes[n], laws[n], d, n_modes=6)
        th = [t for t in th if np.isfinite(t[2]) and t[1] > 20]
        own = [t for t in th if abs(t[0] - tubes[n].f1) < 0.1 * tubes[n].f1]
        if not own:
            margins.append(np.nan)
            continue
        others = [t[2] for t in th if t is not own[0]]
        margins.append(min(others) / own[0][2] - 1 if others else 1.0)
    m = np.array(margins)
    d12 = 1.0 if d is None else abs(complex(d(1200.0)))
    rows.append((spec, int(np.sum(m > 0.02)), float(np.nanmin(m)), d12, m))
rows.sort(key=lambda r: (-r[1], -r[3]))
for spec, k, mn, d12, m in rows[:30]:
    print(
        f"{spec:16s} first on {k}/{len(notes)}  worst margin {mn:+.3f}  |D(1.2k)| {d12:.2f}  "
        + " ".join(f"{v:+.2f}" for v in m)
    )
