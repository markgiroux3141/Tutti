"""The trombone's bell by boundary elements, and the bore's resonances with it
(docs/brass/TROMBONE_PLAN.md "The bell").

    uv run python scripts/brass/trombone_bell.py solve [--workers 4]   # the BEM, the load's fit
    uv run python scripts/brass/trombone_bell.py peaks [--tuning 0]    # resonances with the bell

The bell is ``horn_bell``'s body of revolution (the horn's mesh and bands, no hand) on Hélie et
al.'s measured trombone bell, cut where the radius is 20 mm (the steepening's top). It does not
move with the slide: one solution for every position.

-> reports/brass/trombone/bell/ (solve.json, peaks_*.json)
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tutti.brass import trombone as tb  # noqa: E402
from tutti.brass import trombone_lab as lab  # noqa: E402
from tutti.brass import trombone_slide as ts  # noqa: E402
from tutti.brass.brass import hz  # noqa: E402

OUT = ROOT / "reports" / "brass" / "trombone" / "bell"


def save(name: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(obj, indent=1, default=float), encoding="utf-8",
                                      newline="\n")  # fmt: skip


def solve(workers: int) -> None:
    t0 = time.time()
    rad = lab.rad_for(lab.GEO)
    body = rad.body_obj()
    prep = ts.prepare(lab.GEO, rad, workers)
    res = {
        "cut_z_m": round(body.z_cut_m, 4),
        "cut_r_m": rad.cut_r_m,
        "nodes": int(prep.sn.net.n_nodes),
        "m_rest": prep.sn.m_rest,
        "load_report": prep.report,
        "seconds": round(time.time() - t0, 1),
    }
    print(res)
    save("solve", res)


def step_peaks(tuning_m: float) -> None:
    from scripts.brass.trombone_bore import peaks

    geo = tb.Geometry(tuning_m=tuning_m)
    rad = lab.rad_for(geo)
    prep = ts.prepare(geo, rad)
    f = np.arange(20.0, 1400.0, 0.25)
    rows = []
    for ext in (0.0, 0.2, 0.4, 0.55):
        z = ts.impedance(prep.sn, ext, f, lambda ff: ts.end_admittance(prep, ff, rad))
        pk = peaks(z, f)
        rows.append({"ext_m": ext, "hz": [round(p[0], 2) for p in pk[:16]],
                     "db": [round(p[1], 1) for p in pk[:16]]})  # fmt: skip
    base = hz(tb.FUNDAMENTAL_MIDI)
    first = rows[0]
    print(
        "first position, cents vs B flat's series:",
        [round(tb.cents(v, (n + 1) * base), 1) for n, v in enumerate(first["hz"]) if n > 0],
    )
    print("heights dB re 1 MOhm:", first["db"])
    save(f"peaks_t{tuning_m:+.3f}", {"tuning_m": tuning_m, "rows": rows})


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("step", choices=("solve", "peaks"))
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--tuning", type=float, default=0.0)
    a = ap.parse_args()
    if a.step == "solve":
        solve(a.workers)
    else:
        step_peaks(a.tuning)


if __name__ == "__main__":
    main()
