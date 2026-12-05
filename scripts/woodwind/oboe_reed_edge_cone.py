"""Does the loop accept a slow closing edge on A#3's plain cone, in and out of the harmonicity
window?

Probes only (``oboe_reed_edge``'s hooked reference on ``oboe_source.note_cone``): the A#3 cell on
the main oboe's fitted cone, truncation x ``x0_x`` (1.0: f2/f1 ~2.00, the designed oboe's A#3;
1.2: ~2.013, E1's window), held at a gamma for 1 s; each hook ramped in at 0.25-0.45 s, once the
note sounds.

    uv run python scripts/woodwind/oboe_reed_edge_cone.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "woodwind"))

import oboe_reed_edge as e  # noqa: E402

from tutti.woodwind import double_reed as dr  # noqa: E402
from tutti.woodwind import oboe as ob  # noqa: E402
from tutti.woodwind import oboe_design as od  # noqa: E402

FS = e.FS
SECONDS = 1.0
RAMP = (0.25, 0.45)
X0S = (1.0, 1.2)
GAMMAS = (0.25, 0.3, 0.37, 0.45)
VARIANTS = ("today", "lp:0.1", "lp:0.2", "lp:0.3", "dm:4", "dm:8", "ks:2+dm:2")


def job(args) -> dict:
    from oboe_source import cell, note_cone

    from tutti.woodwind.depth import double as dd

    x0x, gamma, variant = args
    geo = od.main_oboe()
    m = ob.midi_of("A#3")
    r = cell(geo, m)
    bore, _info = note_cone(geo, m, r, x0_x=x0x)
    pk, _f, _z = dd.peaks(bore, r.volume_m3)
    n = int(SECONDS * FS)
    t = np.arange(n) / FS
    mouth = gamma * r.p_m_pa * np.clip(t / 0.01, 0, 1)
    ctl = dr.ReedControls(mouth, np.zeros(n), np.zeros((n, 0)))
    hooks, fac = e.parse_variant(variant)
    u = np.clip((t - RAMP[0]) / (RAMP[1] - RAMP[0]), 0, 1)
    ctl.damping_s = np.full(n, r.damping_s) * fac.get("dm", 1.0) ** u
    ctl.k_s_pa_m2 = np.full(n, r.k_s) * fac.get("ks", 1.0) ** u
    ctl.p_m_pa = np.full(n, r.p_m_pa)
    ctl.reed_hz = np.full(n, r.f_hz)
    if hooks:
        hooks["RAMP_T"] = RAMP
    reed = dr.Reed(p_m_pa=r.p_m_pa, volume_m3=r.volume_m3, f_hz=r.f_hz, damping_s=r.damping_s)
    with dd.engine_double(r):
        out = e.edge_simulate(bore, ctl, reed, hooks)
    s0 = r.p_m_pa / r.k_s / fac.get("ks", 1.0)
    row = {"x0_x": x0x, "f2_f1": round(pk[1][0] / pk[0][0], 4), "gamma": gamma, "variant": variant}
    return row | e.score(out, s0, "A#3", 0.65)


def main() -> None:
    from multiprocessing import get_context

    jobs = [(x, g, v) for x in X0S for g in GAMMAS for v in VARIANTS]
    rows = []
    with get_context("spawn").Pool(12, initializer=e._init_worker) as pool:
        for row in pool.imap(job, jobs):
            rows.append(row)
            keys = ("cents", "level_db", "top", "flow_top", "fall_ms", "steepest_fall", "shut")
            cells = " ".join(f"{k.split('_')[0][:5]} {row.get(k)}" for k in keys)
            head = f"x0 {row['x0_x']} f2/f1 {row['f2_f1']} gamma {row['gamma']:.2f}"
            print(f"{head} {row['variant']:10s} {cells if row['speaks'] else 'SILENT'}", flush=True)
    out = e.OUT / "cone.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rows, indent=1), "utf-8")


if __name__ == "__main__":
    main()
