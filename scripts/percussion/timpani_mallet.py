"""The felt mallet's contact against Rhaouti 1999 Fig. 11 (docs/percussion/TIMPANI_PLAN.md, TI4):
their 25" Premier at D3 (Table I; the tension fitted to (1,1) = 147 Hz as theirs, the viscoelastic
eta 0.6e-6), struck 10 cm from the rim at 1.4 m/s by their mallet (28 g effective, K 1.6e8,
alpha 2.54). Fig. 11 measured: a single pulse peaking at ~655 m/s^2, ~7 ms long (their model:
~575 m/s^2, ~8.3 ms; read off the figure for this work).

    python scripts/percussion/timpani_mallet.py

Writes reports/percussion/timpani/mallet/rhaouti.json (and a plot, git-ignored).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from tutti.percussion import membrane as mb
from tutti.percussion import stroke as st
from tutti.percussion import timpani as tp

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "percussion" / "timpani" / "mallet"
FIG11 = {
    "peak_m_s2": 655.0,
    "contact_ms": 7.0,
    "their_model_peak": 575.0,
    "their_model_contact_ms": 8.3,
}


def main():
    cfg = tp.config()
    head = mb.Head(0.31, 3193.0, 0.262 / 0.19e-3, 0.19e-3, 3.7e9, 0.38, "pinned")
    ket = tp.Kettle(radius_m=0.31, height_m=0.5, n=2.0, vent_radius_m=0.013)
    num = tp.Numerics(h_min_m=0.005, h_max_m=0.04)
    mesh, nh = tp.mesh_cached(0.31, ket, num)
    head, _ = tp.tune(mesh, nh, head, 147.0, 1.21, 344.0, eta_s=0.6e-6)
    md = st.build_cached(
        cfg,
        head,
        ket,
        num,
        eta_s=0.6e-6,
        r0_m=0.21,
        listener=st.Listener(rho_m=3.0),
        rho=1.21,
        c=344.0,
    )
    print(md.info)
    res = {"tension_n_m": head.tension_n_m, "fig11": FIG11, "ours": {}}
    for v in (1.0, 1.4, 2.0):
        s = st.strike(md, v, seconds=0.3, oversample=8)
        acc = s.mallet_acc
        res["ours"][f"{v:g}"] = {
            "peak_m_s2": float(acc.max()),
            "contact_ms": 1e3 * s.contact_s,
            "peak_force_n": s.peak_force_n,
            "t_peak_ms": 1e3 * float(s.t_force[np.argmax(acc)]),
        }
        r = res["ours"][f"{v:g}"]
        print(
            f"v {v} m/s: peak {r['peak_m_s2']:.0f} m/s^2 at {r['t_peak_ms']:.2f} ms,"
            f" contact {r['contact_ms']:.2f} ms, F {r['peak_force_n']:.1f} N"
        )
        if v == 1.4:
            res["acc_curve"] = {"t_ms": (1e3 * s.t_force[::4]).tolist(), "a": acc[::4].tolist()}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "rhaouti.json").write_text(json.dumps(res), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
