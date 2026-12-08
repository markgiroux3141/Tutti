"""The lips' corners squeezing the reed's sides (the user's question, 2026-12-08): statics on the
seam reed under the rig's lip at a note's pp force. An inward in-plane force on each rail under the
lips (v dofs, 7.5-14 mm from the tip). Per squeeze: the rest slit (lip held where the pp force put
it, and the lip force then), and the closing under pressure: area vs dp, the closing pressure, and
where across the tip the last gap sits. Results: reports/woodwind/bassoon/overbite/README.md.

    uv run python scripts/woodwind/bassoon_side_squeeze.py E2 match large
"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bassoon_b3 as b3  # noqa: E402
import bassoon_human_loop as hl  # noqa: E402
import bassoon_reed_seam as seam  # noqa: E402
import bassoon_shell_play as sp  # noqa: E402

note = sys.argv[1] if len(sys.argv) > 1 else "E2"
var, k_lip = hl._var("seam")
pair, _ = sp.rig_reed(seam.GRID, k_lip, var)
s = pair.sym
lip = sp.Lip(sp.X_LIP_M, sp.rs.LIP_R_M, k_lip)
f_lip = b3.lip_force_n(b3.midi(note), "pp", "paired")
z = sp.set_force(pair, lip, f_lip)
fp = s.pressure_load()
rail = np.flatnonzero(
    np.isin(s.vx_j, [0, s.ny - 1]) & (s.pts[:, 0] >= 7.5e-3) & (s.pts[:, 0] <= 14e-3)
)
sign = np.where(s.vx_j[rail] == 0, 1.0, -1.0)  # inward: +y at the -b rail, -y at the +b rail
print(
    f"{note}: pp lip {f_lip:.2f} N; {rail.size // 2} rail vertices a side, x "
    f"{s.pts[rail, 0].min() * 1e3:.1f}-{s.pts[rail, 0].max() * 1e3:.1f} mm"
)
tip = s.tip_row
y_tip = s.pts[tip, 1]
match = len(sys.argv) > 2 and sys.argv[2] == "match"
LARGE = "large" in sys.argv


def solve(f, lips, st=None):
    return pair.solve(f, lips, st, large=LARGE)


h_target = solve(np.zeros(s.ndof), [(lip, z)])["h_m"]


def z_for(f_sq):
    """The lip's height giving the rest slit h_target under the squeeze (secant on z)."""
    za, zb = z, z - 0.2e-3
    ha = solve(f_sq, [(lip, za)])["h_m"] - h_target
    hb = solve(f_sq, [(lip, zb)])["h_m"] - h_target
    for _ in range(30):
        zc = zb - hb * (zb - za) / (hb - ha)
        hc = solve(f_sq, [(lip, zc)])["h_m"] - h_target
        za, ha, zb, hb = zb, hb, zc, hc
        if abs(hc) < 1e-7:
            break
    return zb


for f_side in (0.0, 0.5, 1.0, 2.0, 4.0, 8.0):
    f_sq = np.zeros(s.ndof)
    f_sq[2 * s.n1 + rail] = sign * f_side / (rail.size / 2)
    zl = z_for(f_sq) if (match and f_side > 0) else z
    st = solve(f_sq, [(lip, zl)])
    rest_h, rest_a, lip_n = st["h_m"], st["slit_area_m2"], st["lip_n"][0]
    rows = []
    for dp in np.arange(500.0, 12001.0, 500.0):
        st = solve(f_sq + dp * fp, [(lip, zl)], st)
        gap = 2 * np.maximum(s.rest_gap_half[tip] + st["ds"][tip], 0.0)
        rows.append((dp, st["slit_area_m2"], gap))
        if st["slit_area_m2"] < 0.02 * rest_a:
            break
    area = np.array([r[1] for r in rows])
    dps = np.array([r[0] for r in rows])
    # the closing pressure: where the area falls to 10 % of rest; the last gap's place there
    k = int(np.argmax(area < 0.1 * rest_a)) if (area < 0.1 * rest_a).any() else len(rows) - 1
    gap = rows[k][2]
    open_y = y_tip[gap > 0.1 * gap.max()] if gap.max() > 0 else np.array([np.nan])
    half = [f"{dps[i] / 1e3:.1f}:{area[i] / rest_a:.2f}" for i in range(0, len(rows), 3)]
    print(
        f" side {f_side:4.1f} N | rest h {rest_h * 1e3:.3f} mm, area {rest_a * 1e6:.2f} mm2, "
        f"lip {lip_n:.2f} N | 10 % at {dps[k] / 1e3:.1f} kPa, last gap y "
        f"{open_y.min() * 1e3:+.1f}..{open_y.max() * 1e3:+.1f} mm "
        f"(tip +-{y_tip.max() * 1e3:.1f}) | " + " ".join(half)
    )
