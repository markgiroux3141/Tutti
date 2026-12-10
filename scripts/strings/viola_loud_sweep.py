"""The loud bow's place in the window (docs/strings/VIOLA_PLAN.md VA5): the tone set's ff notes held
7-60 c flat (Iowa's violists' open strings go 1-5 c sharp from pp to ff), the map's f / ff force 2-4
x the cello's re Schelleng's maximum (the violin's forces carried by Z, the window's top goes as
Z^2). Swept: the f / ff points' force and bow distance; per note the held pitch, the level and
brightness against the same note at mf (``viola_tone.py``'s cache), beside the references' mf -> ff
steps (``viola_dyn_steps.py``).

    OPENBLAS_NUM_THREADS=1 .venv/Scripts/python.exe scripts/strings/viola_loud_sweep.py [--workers
    3]
        [--grid "0.5,1.0 0.7,1.0 0.5,0.7 0.7,0.7"] [--vel ff]
-> reports/strings/viola/tone/loud_sweep.json
"""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "scripts" / "strings"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

OUT = ROOT / "reports" / "strings" / "viola" / "tone" / "loud_sweep.json"
NOTES = ((0, 48), (1, 57), (2, 66), (2, 69), (3, 69), (3, 78))


def _job(args):
    force_k, x_k, dyn, s, m = args
    import viola_tone as vt

    from tutti.strings.viola import viola as va

    # the loud points (vel 0.7, 0.9) patched over the module's own map on every job (pool workers
    # keep module state: patch from the original)
    base = va.__dict__.setdefault("_dyn_unpatched", va.DYNAMICS_POINTS)
    pts = tuple(
        (v, sp, f * force_k, x * x_k) if i >= 2 else (v, sp, f, x)
        for i, (v, sp, f, x) in enumerate(base)
    )
    va.DYNAMICS_POINTS = pts
    va.PROFILE["DYNAMICS_POINTS"] = pts
    r = vt._render_one((dyn, s, m))
    pr = np.asarray(r["radiated_psd"])
    from tutti.strings.violin import engine as en

    f = np.linspace(0, en.FS_SIM / 2, pr.size)
    band = (f >= 100) & (f <= 8000)
    return {"force_k": force_k, "x_k": x_k, "dyn": dyn, "string": s, "midi": m, "motion": r["motion"],
            "held_cents": r["held_cents"], "force_n": r["force_n"], "x_m": r["x_m"],
            "level_db": float(20 * np.log10(r["rms_pa"] / 2e-5)),
            "centroid_hz": float(np.sum(f[band] * pr[band]) / np.sum(pr[band])),
            "hi_share_db": float(10 * np.log10(np.sum(pr[(f > 1500) & (f <= 8000)]) / np.sum(pr[band])))}  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--grid", default="0.5,1.0 0.7,1.0 0.5,0.7 0.7,0.7")
    ap.add_argument("--vel", default="ff")
    a = ap.parse_args()
    grid = [tuple(float(v) for v in g.split(",")) for g in a.grid.split()]
    jobs = [(fk, xk, a.vel, s, m) for fk, xk in grid for s, m in NOTES]
    have = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    with ProcessPoolExecutor(a.workers) as ex:
        for r in ex.map(_job, jobs):
            have[f"{r['force_k']}:{r['x_k']}:{r['dyn']}:{r['string']}:{r['midi']}"] = r
            print(f"F x{r['force_k']} x x{r['x_k']} {r['dyn']} {'CGDA'[r['string']]}{r['midi']}: {r['motion'][:5]} "
                  f"{r['held_cents']:+6.1f} c  F {r['force_n']:.2f}  {r['level_db']:.1f} dB  "
                  f"{r['centroid_hz']:.0f} Hz  {r['hi_share_db']:+.1f}", flush=True)  # fmt: skip
    OUT.write_text(json.dumps(have, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
