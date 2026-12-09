"""The shell's small-signal response D(f) under given lip bodies, saved for bassoon_hb's 'file:'
responses (reports/woodwind/bassoon/hb/README.md section 8):

    uv run python scripts/woodwind/bassoon_hb_lipdump.py 7 6.3,300,3 4,120,3   # x_mm m_g,um/N,c

-> reports/woodwind/bassoon/hb/lipD_x7_m6.3_C300_c3.npz (freqs_hz, d = D / D(0))."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bassoon_b3 as b3  # noqa: E402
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


for spec in sys.argv[2:]:
    m_g, comp, c = (float(v) for v in spec.split(","))
    sr._mu, sr._cu, sr._ku = 0.5 * m_g * 1e-3, 0.5 * c, ku_cushion + 0.5 * 1e6 / comp
    r = sr.area_response(fgrid)
    np.savez(OUT / f"lipD_x{X_MM:g}_m{m_g:g}_C{comp:g}_c{c:g}.npz", freqs_hz=fgrid, d=r / r[0])
    print("saved", spec, flush=True)
