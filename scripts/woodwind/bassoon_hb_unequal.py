"""The shell's small-signal D(f) with the two lips pressing unequally (the upper lip's force a
share of the lower's) and offset (overbite), lower lip at 7 mm, relaxed bodies (Gazengel's small
mass / compliance, damping 3 N s/m). Prints |D| at the bands that decide the onset's order."""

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
var, k_lip = hl._var("seam")
pair, _ = sp.rig_reed(seam.GRID, k_lip, var)
f_lip = b3.lip_force_n(b3.midi("E2"), "pp", "paired")
lip1 = sp.Lip(sp.X_LIP_M, sp.rs.LIP_R_M, k_lip)
z1 = sp.set_force(pair, lip1, f_lip)
h_rest = pair.solve(np.zeros(pair.sym.ndof), [(lip1, z1)])["h_m"]
fgrid = np.concatenate([[0.0], np.geomspace(10, 6000, 500)])
body = (6.3e-3, 1e6 / 300.0, 3.0)
BANDS = (100, 150, 250, 400, 600, 1000, 1300, 2000)
x_lo = 7.0e-3
for ob in (-2.0, 0.0, 2.0, 4.0):
    for share in (0.25, 0.5, 1.0, 1.5):
        name = f"ob{ob:+.0f}s{share:.2f}"
        try:
            lips = sp.overbite_at_h(pair, h_rest, f_lip, share, x_lo, x_lo + ob * 1e-3, k_lip)
            sr = ShellReed(pair, lips, 1 / 96000, eta=1 / br.GROTHE_QR, lip_body=body)
            r = sr.area_response(fgrid)
        except Exception as e:  # noqa: BLE001
            print(name, "failed", e, flush=True)
            continue
        d = r / r[0]
        np.savez(OUT / f"shellD2_{name}.npz", freqs_hz=fgrid, d=d)
        mag = np.interp(BANDS, fgrid, np.abs(d))
        print(name, " ".join(f"{f}:{m:.2f}" for f, m in zip(BANDS, mag, strict=True)), flush=True)
