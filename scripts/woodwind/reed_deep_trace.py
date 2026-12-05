"""The reed-deep spike's drive: today's loop on a held note
(docs/woodwind/REED_MOUTH_DEEP_PLAN.md D1).

``oboe_reed_edge.run`` (the instrument, hooks off = ``double_reed.simulate`` to the last bit) on a
held mf note; saves the analysed stretch (0.6-1.6 s) at FS_SIM: the mouth's pressure, the staple's
top, the slit's flow area (the engine's smoothed ``se``), the flow, and the pressure difference
across the slit at the constriction, dpc = rho / 2 q^2 / se^2 (the engine's own, eq. 15), so the
constriction's pressure is p_c = p_mouth - dpc. To ``cache/woodwind/reed_deep/trace_<note>.npz``.

    uv run python scripts/woodwind/reed_deep_trace.py --notes A#3
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "woodwind"))

import oboe_reed_edge as ore  # noqa: E402

from tutti.woodwind import double_reed as dr  # noqa: E402

CACHE = ROOT / "cache" / "woodwind" / "reed_deep"


def trace(note: str, variant: str = "today", seed: int = 1) -> dict:
    out, ctl, s0 = ore.run(note, variant, seed)
    i0, i1 = int(ore.A0 * ore.FS), int(ore.A1 * ore.FS)
    se = out["reed"][i0:i1]
    q = out["flow"][i0:i1]
    with np.errstate(divide="ignore", invalid="ignore"):
        dpc = np.where(
            se > 1e-13, 0.5 * dr.RHO * q * np.abs(q) / np.maximum(se, 1e-30) ** 2, np.nan
        )
    return {
        "fs": float(ore.FS),
        "t0_s": ore.A0,
        "mouth_pa": np.asarray(ctl.mouth_pa[i0:i1], float),
        "staple_pa": out["mouthpiece"][i0:i1],
        "area_m2": se,
        "flow_m3_s": q,
        "dpc_pa": dpc,
        "radiated": out["radiated"][i0:i1],
        "s0_m2": float(s0),
        "k_s_pa_m2": float(np.median(ctl.k_s_pa_m2)),
        "p_m_pa": float(np.median(ctl.p_m_pa)),
        "smooth_s": float(np.median(ctl.smooth_s)),
        "reed_hz": float(np.median(ctl.reed_hz)),
        "damping_s": float(np.median(ctl.damping_s)),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split(chr(10))[0])
    ap.add_argument("--notes", nargs="+", default=["A#3"])
    a = ap.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    for note in a.notes:
        tr = trace(note)
        path = CACHE / f"trace_{note.replace('#', 's')}.npz"
        np.savez(path, **tr)
        meta = {k: v for k, v in tr.items() if not isinstance(v, np.ndarray)}
        print(note, json.dumps(meta), "->", path.name, flush=True)


if __name__ == "__main__":
    main()
