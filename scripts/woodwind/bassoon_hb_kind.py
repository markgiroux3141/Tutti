"""The onset's kind against where the lip's resonance sits: a two-rate shelf (rho 0.5) with its
corner at m x f1 and quality Q, per note. Prints the order margin, |D| and phase of D at 2 f1, and
pm(a) / pm_hopf - 1 (%) along the branch to a / pm A_MAX (direct > 0). A sixth argument replaces the
shelf by any bassoon_hb response (d600, qs, file:<npz>):

    uv run python scripts/woodwind/bassoon_hb_kind.py NOTE MULT Q [RHO] [A_MAX] [SPEC]
    uv run python scripts/woodwind/bassoon_hb_kind.py C3 1 1 0.5 1.2 d600   # ~2-4 min"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bassoon_hb as hb  # noqa: E402

note, mult, q = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
rho = float(sys.argv[4]) if len(sys.argv) > 4 else 0.5
amax = float(sys.argv[5]) if len(sys.argv) > 5 else 0.4
file = sys.argv[6] if len(sys.argv) > 6 else None
tb = hb.tube(note)
law = hb.law_of("grothe", tb.reed)
spec = f"s{rho}m{mult * tb.f1:.0f}q{q}"
spec = file or spec
d = hb.response(spec)
th = [t for t in hb.mode_thresholds(tb, law, d, 6) if np.isfinite(t[2]) and t[1] > 20]
own = [t for t in th if abs(t[0] - tb.f1) < 0.1 * tb.f1]
margin = min(t[2] for t in th if t is not own[0]) / own[0][2] - 1 if own else float("nan")
d2 = complex(d(2 * tb.f1))
rows = [r for r in hb.branch(tb, law, d, a_max_rel=amax, n_pts=24) if not r.get("failed")]
pm = np.array([r["pm_pa"] for r in rows])
a = np.array([r["a_pa"] for r in rows]) / pm[0]
pts = " ".join(f"{a[i]:.2f}:{100 * (pm[i] / pm[0] - 1):+.1f}" for i in range(len(a)) if a[i] > 0.04)
last = a[-1] if len(a) else 0.0
print(f"{note} {spec} margin {margin:+.2f} | D(2f1) {abs(d2):.2f} "
      f"{np.degrees(np.angle(d2)):+4.0f}deg | {pts} | last a {last:.2f}", flush=True)  # fmt: skip
