"""The overbite (the user's embouchure video + Grothe 2012), statics on the seam reed at a note's pp
rest slit. The rig: one lip on the lower blade at 10.75 mm. The player: the lower lip at 10.75 mm
(primary), the upper lip on the upper blade at 10.75 + ob mm carrying ``share`` of the lower's
force; both scaled until the rest slit equals the rig's. Per variant: the lips' forces, the closing
under the mouth's pressure (area / rest vs dp, 10 % pressure), and the flow characteristic's shape
(q = A sqrt(2 dp / rho): the pressure of its peak, and its curvature near the operating point).
Results: reports/woodwind/bassoon/overbite/ (~4 min a variant).

    uv run python scripts/woodwind/bassoon_overbite_statics.py E2 0,4 0.25,0.5,1.0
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
obs = [float(v) for v in sys.argv[2].split(",")] if len(sys.argv) > 2 else [-4, 0, 4, 8, 12]
shares = [float(v) for v in sys.argv[3].split(",")] if len(sys.argv) > 3 else [0.25, 0.5, 1.0]
var, k_lip = hl._var("seam")
pair, _ = sp.rig_reed(seam.GRID, k_lip, var)
s = pair.sym
f_lip = b3.lip_force_n(b3.midi(note), "pp", "paired")
fp = s.pressure_load()
print(
    f"{note}: rig pp lip {f_lip:.2f} N; blade x {s.pts[:, 0].min() * 1e3:.1f}-"
    f"{s.pts[:, 0].max() * 1e3:.1f} mm"
)


def closing(lips, label):
    st = pair.solve(np.zeros(s.ndof), lips)
    a0, h0 = st["slit_area_m2"], st["h_m"]
    rows = [(0.0, a0)]
    for dp in np.arange(250.0, 12001.0, 250.0):
        st = pair.solve(dp * fp, lips, st)
        rows.append((dp, st["slit_area_m2"]))
        if st["slit_area_m2"] < 0.02 * a0:
            break
    dp_, a_ = np.array(rows).T
    k10 = int(np.argmax(a_ < 0.1 * a0)) if (a_ < 0.1 * a0).any() else len(a_) - 1
    q = a_ * np.sqrt(2 * dp_ / 1.2)
    kq = int(np.argmax(q))
    # the area's law: fit A / A0 = (1 - dp / pc)^gamma over 0.1-0.9 of rest (Grothe's gamma)
    m = (a_ > 0.1 * a0) & (a_ < 0.9 * a0)
    gam = np.nan
    if m.sum() >= 3:
        pc = dp_[k10]
        best = None
        for pcx in np.linspace(0.8 * pc, 2.0 * pc, 121):
            x = np.log(np.clip(1 - dp_[m] / pcx, 1e-9, None))
            g = np.sum(x * np.log(a_[m] / a0)) / np.sum(x * x)
            err = np.sum((g * x - np.log(a_[m] / a0)) ** 2)
            if best is None or err < best[0]:
                best = (err, g, pcx)
        gam = best[1]
    pts = " ".join(f"{dp_[i] / 1e3:.1f}:{a_[i] / a0:.2f}" for i in range(0, len(a_), 4))
    print(
        f"  {label} | h {h0 * 1e3:.3f} mm A {a0 * 1e6:.2f} mm2 | lips "
        + "/".join(f"{f:.2f}" for f in st["lip_n"])
        + f" N | 10 % at {dp_[k10] / 1e3:.2f} kPa, q peak at {dp_[kq] / 1e3:.2f} kPa, "
        + f"gamma {gam:.2f} | "
        + pts,
        flush=True,
    )
    return h0


z = sp.set_force(pair, sp.Lip(sp.X_LIP_M, sp.rs.LIP_R_M, k_lip), f_lip)
h_rig = closing([(sp.Lip(sp.X_LIP_M, sp.rs.LIP_R_M, k_lip), z)], "rig          ")

for ob in obs:
    for share in shares:
        x_up = sp.X_LIP_M + ob * 1e-3

        def h_of(scale, share=share, x_up=x_up):
            lips = sp.overbite_lips(
                pair, scale * f_lip, scale * share * f_lip, sp.X_LIP_M, x_up, k_lip
            )
            st = pair.solve(np.zeros(s.ndof), lips)
            return st["h_m"], lips

        # the total force giving the rig's rest slit (h falls as the lips press): secant on scale
        sa, sb = 0.6, 1.0
        try:
            ha, _ = h_of(sa)
            hb, lips = h_of(sb)
            for _ in range(20):
                if abs(hb - h_rig) < 2e-6 or hb == ha:
                    break
                sc = sb + (h_rig - hb) * (sb - sa) / (hb - ha)
                sc = min(max(sc, 0.1), 6.0)
                sa, ha = sb, hb
                sb = sc
                hb, lips = h_of(sb)
            closing(lips, f"ob {ob:+5.1f} sh {share:4.2f}")
        except RuntimeError as e:
            print(f"  ob {ob:+5.1f} sh {share:4.2f} | failed: {e}", flush=True)
