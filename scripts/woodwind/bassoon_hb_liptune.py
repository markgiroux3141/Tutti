"""Per note, which lip body (mass, compliance, damping; Gazengel 2007's ranges) puts the shell's
response in the shape that starts the note first and graded: the order margin, and D at 2 f1 (the
lag that the pure-delay check says makes the branch direct). Two relaxed lips at 7 mm from the tip.
The shell is built once; the bodies change only the small-signal response (area_response)."""

import itertools
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bassoon_b3 as b3  # noqa: E402
import bassoon_hb as hb  # noqa: E402
import bassoon_human_loop as hl  # noqa: E402
import bassoon_reed_seam as seam  # noqa: E402
import bassoon_shell_play as sp  # noqa: E402

from tutti.woodwind import bassoon_reed as br  # noqa: E402
from tutti.woodwind.depth.shell_reed import ShellReed  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "reports/woodwind/bassoon/hb"
X_MM = float(sys.argv[1]) if len(sys.argv) > 1 else 7.0
var, k_lip = hl._var("seam")
pair, _ = sp.rig_reed(seam.GRID, k_lip, var)
f_lip = b3.lip_force_n(b3.midi("E2"), "pp", "paired")
lip1 = sp.Lip(sp.X_LIP_M, sp.rs.LIP_R_M, k_lip)
z1 = sp.set_force(pair, lip1, f_lip)
h_rest = pair.solve(np.zeros(pair.sym.ndof), [(lip1, z1)])["h_m"]
lips = sp.pl.lips_at_h(pair, h_rest, True, k_lip, X_MM * 1e-3)
k0 = 1e6 / 300.0
sr = ShellReed(pair, lips, 1 / 96000, eta=1 / br.GROTHE_QR, lip_body=(6.3e-3, k0, 3.0))
ku_cushion = sr._ku - 0.5 * k0
fgrid = np.concatenate([[0.0], np.geomspace(10, 6000, 400)])

NOTES = ["A#1", "E2", "G2", "A2", "C3", "D3", "E3", "F3"]
tubes = {n: hb.tube(n) for n in NOTES}
law = {n: hb.law_of("grothe", tubes[n].reed) for n in NOTES}


def score(d_tab):
    def d(f):
        f = np.asarray(f, float)
        return np.interp(f, fgrid, d_tab.real) + 1j * np.interp(f, fgrid, d_tab.imag)

    res = {}
    for n in NOTES:
        tb = tubes[n]
        th = [t for t in hb.mode_thresholds(tb, law[n], d, 6) if np.isfinite(t[2]) and t[1] > 20]
        own = [t for t in th if abs(t[0] - tb.f1) < 0.1 * tb.f1]
        others = [t[2] for t in th if not own or t is not own[0]]
        margin = min(others) / own[0][2] - 1 if own and others else float("nan")
        d2 = complex(d(2 * tb.f1))
        res[n] = (margin, abs(d2), np.degrees(np.angle(d2)), own[0][2] if own else float("nan"))
    return res


rows = []
for m_g, comp, c in itertools.product(
    (2.0, 4.0, 6.3), (11, 25, 55, 120, 300), (1, 2, 3, 5.8, 13, 29)
):
    sr._mu, sr._cu, sr._ku = 0.5 * m_g * 1e-3, 0.5 * c, ku_cushion + 0.5 * 1e6 / comp
    r = sr.area_response(fgrid)
    d_tab = r / r[0]
    res = score(d_tab)
    f_res = np.sqrt(1e6 / comp / (m_g * 1e-3)) / (2 * np.pi)
    d12 = abs(np.interp(1200, fgrid, np.abs(d_tab)))
    rows.append({"m_g": m_g, "comp_um_n": comp, "c": c, "f_lip": f_res, "d1200": d12,
                 "notes": {n: list(v) for n, v in res.items()}})  # fmt: skip
    line = " ".join(f"{n}:{v[0]:+.2f}/{v[2]:+.0f}" for n, v in res.items())
    print(f"m{m_g} C{comp} c{c} f{f_res:.0f} |D1.2k| {d12:.2f} | {line}", flush=True)

import json  # noqa: E402

(OUT / f"lip_tune_x{X_MM:g}.json").write_text(json.dumps(rows), encoding="utf-8")
