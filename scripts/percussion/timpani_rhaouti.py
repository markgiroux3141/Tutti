"""A second drum through the same code: Rhaouti, Chaigne & Joly 1999 (JASA 105(6) 3545), their
25" Premier at D3 with their own inputs (Table I: a = 0.31 m, sigma = 0.262 kg/m^2, T = 3325 N/m,
a half-ellipsoid kettle H = 0.5 m), against their 12 measured modes (Table III)
(docs/percussion/TIMPANI_PLAN.md, TI3's independent check).

    uv run python scripts/percussion/timpani_rhaouti.py [--h-min 0.005]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from tutti.percussion import membrane as mb
from tutti.percussion import timpani as tp

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "percussion" / "timpani" / "ladder"

# Rhaouti et al. 1999 Table III: measured / their simulated (Hz)
TABLE3 = {
    "01": (136, 139),
    "11": (147, 147),
    "21": (221, 221),
    "02": (248, 245),
    "31": (288, 288),
    "12": (315, 315),
    "41": (357, 355),
    "22": (395, 395),
    "03": (403, 408),
    "51": (424, 419),
    "61": (480, 483),
    "71": (552, 544),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--h-min", type=float, default=0.005)
    ap.add_argument("--tension", type=float, default=3325.0, help="their Table I: 3325 N/m")
    a = ap.parse_args()
    # Table I; the film's modulus and Poisson ratio are the replica's (DuPont); the thickness
    # 0.19 mm gives their sigma with Mylar's 1390 kg/m^3 (0.264; theirs 0.262 by weighing)
    head = mb.Head(0.31, a.tension, 0.262 / 0.19e-3, 0.19e-3, 3.7e9, 0.38, "pinned")
    # half-ellipsoid (their Eq. 28); the vent: provisional, the replica's 2.6 cm (their paper
    # names none; it moves only the (0,n) modes a little)
    ket = tp.Kettle(radius_m=0.31, height_m=0.5, n=2.0, vent_radius_m=0.013)
    num = tp.Numerics(h_min_m=a.h_min, h_max_m=0.04)
    mesh, nh = tp.build_mesh(head.radius_m, ket, num)
    print(f"mesh {mesh.n} nodes")
    rho, c = 1.21, 344.0  # their Table I
    found = {}
    for m in range(8):
        o = tp.Order(mesh, nh, head, m, rho, c)
        for mo in o.band(30.0 if m else 60.0, 600.0):
            if mo.head_share < 0.05:
                continue
            key = f"{m}{mo.label.split(',')[1].rstrip(')')}"
            if key not in found or found[key]["head_share"] < mo.head_share:
                found[key] = {"hz": mo.hz, "t60_radiation_s": mo.t60_s, "head_share": mo.head_share}
    print(f"{'mode':>5} {'ours':>8} {'their sim':>9} {'measured':>9} {'cents':>7}")
    errs = []
    for key, (meas, sim) in TABLE3.items():
        if key not in found:
            print(f"{key:>5} {'-':>8} {sim:>9} {meas:>9}")
            continue
        ours = found[key]["hz"]
        cents = 1200 * np.log2(ours / meas)
        errs.append(cents)
        print(f"{key:>5} {ours:8.1f} {sim:>9} {meas:>9} {cents:+7.1f}")
    errs = np.array(errs)
    theirs = np.array([1200 * np.log2(s / m_) for m_, s in TABLE3.values()])
    summary = {
        "modes": found,
        "cents_vs_measured": {
            "rms": float(np.sqrt(np.mean(errs**2))),
            "max_abs": float(np.abs(errs).max()),
        },
        "their_model_cents": {
            "rms": float(np.sqrt(np.mean(theirs**2))),
            "max_abs": float(np.abs(theirs).max()),
        },
    }
    ours_c, their_c = summary["cents_vs_measured"], summary["their_model_cents"]
    print(
        f"ours: rms {ours_c['rms']:.1f} c, worst {ours_c['max_abs']:.1f} c;"
        f" their FEM: rms {their_c['rms']:.1f} c, worst {their_c['max_abs']:.1f} c"
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    (OUT / f"rhaouti_T{a.tension:.0f}.json").write_text(
        json.dumps(summary, indent=1), encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()
