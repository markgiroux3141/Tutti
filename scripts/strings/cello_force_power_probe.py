"""The per-string force's power on Z0 by dynamic (session 7, docs/strings/CELLO_PLAN.md "The
cellist's bowing"): the cellist's bowing (W18's lean, Z0 ** 0.25, the map x 1.3) was heard at mf;
at pp and ff it starves the low strings (the tone set: pp C / G 0.2 N, 13 of 18 out of
Helmholtz; ff C 2.0 N, 5 of 10). Schelleng's minimum goes as Z0 ** 2, his maximum as Z0: soft
playing near the minimum wants the lean, loud near the maximum wants Z0. This probes a power per
dynamic, (pp, mf, f) at the map's three forces, log-interpolated on the bow's A-referred force
(mf kept at the approved 0.25), on the tone set's pp and ff notes (Iowa's held notes; the same
seeds and window as ``cello_tone.py``). Set at runtime in the workers; nothing is written to the
module.

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe \
        scripts/strings/cello_force_power_probe.py [--conds now a b c] [--workers 12]

-> cache/strings/cello/force_power_probe.json; prints per condition, dynamic and string the
notes out of Helmholtz, the median force and the level re mf (Iowa's pp 12.1 dB under mf).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "cache" / "strings" / "cello" / "force_power_probe.json"
# cond -> the power on Z0 at the map's pp, mf and f forces (ff takes f's: beyond it, held)
CONDS = {
    "now": (0.25, 0.25, 0.25),
    "a": (1.25, 0.25, 0.85),  # sessions 1-6's soft and loud ends, the cellist's lean at mf
    "b": (1.0, 0.25, 0.6),
    "c": (1.25, 0.25, 0.25),  # pp only
    "d": (1.25, 0.25, 0.6),
}


def _patch(powers: tuple[float, float, float]) -> None:
    from tutti.strings.violin import cello as ce

    def force_by_dynamic(ctl) -> None:
        zr = np.asarray(ce.force_scale())
        f_a = (ctl.bow_force_n / zr[None, :]).sum(axis=1)
        pts = [ce.DYNAMICS_POINTS[i][2] for i in range(3)]
        lf = np.log(np.maximum(f_a, 1e-9))
        lp = np.log(pts)
        pw = np.interp(lf, lp, powers)  # held beyond the ends
        ctl.bow_force_n = ctl.bow_force_n * zr[None, :] ** (pw[:, None] - 1.0)

    ce._force_by_dynamic = force_by_dynamic


def _one(job: tuple[str, str, int, int]) -> dict:
    cond, dyn, s, midi = job
    import cello_tone as ct

    _patch(CONDS[cond])
    r = ct._render_one((dyn, s, midi))
    return {k: r[k] for k in ("dyn", "string", "midi", "motion", "force_n", "rms_pa")} | {
        "cond": cond
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--conds", nargs="+", default=list(CONDS))
    ap.add_argument("--dyns", nargs="+", default=["pp", "mf", "ff"])
    ap.add_argument("--workers", type=int, default=int(os.environ.get("CELLO_WORKERS", "12")))
    a = ap.parse_args()
    import cello_tone as ct

    notes = ct.iowa_notes()
    have = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    jobs = [
        (c, d, s, m)
        for c in a.conds
        for d in a.dyns
        for s, m in notes[d]
        if f"{c}:{d}:{s}:{m}" not in have
    ]
    print(f"{len(jobs)} to render", flush=True)
    if jobs:
        with ProcessPoolExecutor(a.workers) as ex:
            for r in ex.map(_one, jobs):
                have[f"{r['cond']}:{r['dyn']}:{r['string']}:{r['midi']}"] = r
        OUT.write_text(json.dumps(have), encoding="utf-8", newline="\n")
    for c in a.conds:
        rows = [r for r in have.values() if r["cond"] == c]
        mf = {(r["string"], r["midi"]): r["rms_pa"] for r in rows if r["dyn"] == "mf"}
        line = [f"{c:4s} {CONDS[c]}"]
        for d in a.dyns:
            rs = [r for r in rows if r["dyn"] == d]
            bad = sum(r["motion"] != "helmholtz" for r in rs)
            per = []
            for s in range(4):
                q = [r for r in rs if r["string"] == s]
                if q:
                    nb = sum(r["motion"] != "helmholtz" for r in q)
                    fn = float(np.median([r["force_n"] for r in q]))
                    per.append(f"{'CGDA'[s]} {nb}/{len(q)} {fn:.2f}N")
            step = [
                20 * math.log10(r["rms_pa"] / mf[(r["string"], r["midi"])])
                for r in rs
                if (r["string"], r["midi"]) in mf
            ]
            lvl = f" re mf {np.median(step):+.1f} dB" if step and d != "mf" else ""
            line.append(f"  {d}: {bad}/{len(rs)} out [{', '.join(per)}]{lvl}")
        print("\n".join(line), flush=True)


if __name__ == "__main__":
    main()
