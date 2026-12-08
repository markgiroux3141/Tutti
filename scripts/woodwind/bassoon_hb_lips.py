"""The shell's own small-signal response D(f) = dS/dp(f) / dS/dp(0) under lips with bodies
(mass, spring, damper: ShellReed.lip_body), fed to the resonances' thresholds (bassoon_hb: the
lumped static law, the shell's frequency dependence): on how many notes is the note's own
resonance first? Lips: the rig's one (lower blade), a player's two at the same place, and two with
an overbite (bassoon_shell_play). Bodies: Gazengel 2007's human lips, then relaxed.
Results: reports/woodwind/bassoon/hb/README.md.

    uv run python scripts/woodwind/bassoon_hb_lips.py   # ~6 min
"""

import sys
from pathlib import Path  # noqa: E402

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bassoon_b3 as b3  # noqa: E402
import bassoon_hb as hb  # noqa: E402
import bassoon_human_loop as hl  # noqa: E402
import bassoon_reed_seam as seam  # noqa: E402
import bassoon_shell_play as sp  # noqa: E402

from tutti.woodwind import bassoon_reed as br  # noqa: E402
from tutti.woodwind.depth.shell_reed import ShellReed  # noqa: E402

notes = ["A#1", "C2", "E2", "G2", "A#2", "C3", "D3", "F3"]
tubes = {n: hb.tube(n) for n in notes}
laws = {n: hb.law_of("grothe", tubes[n].reed) for n in notes}
var, k_lip = hl._var("seam")
pair, _ = sp.rig_reed(seam.GRID, k_lip, var)
f_lip = b3.lip_force_n(b3.midi("E2"), "pp", "paired")
lip1 = sp.Lip(sp.X_LIP_M, sp.rs.LIP_R_M, k_lip)
z1 = sp.set_force(pair, lip1, f_lip)
h_rest = pair.solve(np.zeros(pair.sym.ndof), [(lip1, z1)])["h_m"]
embs = {
    "rig": [(lip1, z1)],
    "two": sp.pl.lips_at_h(pair, h_rest, True, k_lip, sp.X_LIP_M),
    "ob0s50": sp.overbite_at_h(pair, h_rest, f_lip, 0.5, sp.X_LIP_M, sp.X_LIP_M, k_lip),
    "ob4s50": sp.overbite_at_h(pair, h_rest, f_lip, 0.5, sp.X_LIP_M, sp.X_LIP_M + 4e-3, k_lip),
}
# (mass kg, stiffness N/m, damping N s/m): Gazengel's human lips, then relaxed
bodies = {"none": None}
for name, (m_g, c, comp) in [
    ("hum_small", (6.3, 5.8, 300.0)),
    ("hum_med", (2.0, 13.0, 55.0)),
    ("hum_high", (2.0, 29.0, 11.0)),
]:
    bodies[name] = (m_g * 1e-3, 1e6 / comp, c)
for m_g in (6.3, 20.0):
    for c in (30.0, 100.0):
        for comp in (100.0, 300.0, 1000.0):
            bodies[f"m{m_g:g}c{c:g}k{comp:g}"] = (m_g * 1e-3, 1e6 / comp, c)
fgrid = np.concatenate([[0.0], np.geomspace(20, 3000, 300)])
for emb, lips in embs.items():
    for bname, lb in bodies.items():
        sr = ShellReed(pair, lips, 1 / 96000, eta=1 / br.GROTHE_QR, lip_body=lb)
        resp = sr.area_response(fgrid)
        dvals = resp / resp[0]

        def d(f, dv=dvals):
            f = np.asarray(f, float)
            return np.interp(f, fgrid, dv.real) + 1j * np.interp(f, fgrid, dv.imag)

        margins = []
        for n in notes:
            th = [
                t
                for t in hb.mode_thresholds(tubes[n], laws[n], d, n_modes=6)
                if np.isfinite(t[2]) and t[1] > 20
            ]
            own = [t for t in th if abs(t[0] - tubes[n].f1) < 0.1 * tubes[n].f1]
            others = [t[2] for t in th if own and t is not own[0]]
            margins.append(min(others) / own[0][2] - 1 if own and others else np.nan)
        m = np.array(margins)
        at = [abs(d(f)) for f in (100.0, 250.0, 500.0, 1200.0)]
        print(
            f"{emb:7s} {bname:18s} first {int(np.sum(m > 0.02))}/8  worst {np.nanmin(m):+.3f} | "
            + "|D| 100/250/500/1.2k "
            + " ".join(f"{v:.2f}" for v in at)
            + " | "
            + " ".join(f"{v:+.2f}" for v in m),
            flush=True,
        )
