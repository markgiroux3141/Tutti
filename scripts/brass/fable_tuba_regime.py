"""The regime a lip plays in, over the breath (docs/fable/TUBA_TOP_FABLE.md, sections 2-4).

Held notes of the T3 slide table at their picks (or at given tensions), a lip given as overrides
on ``tuba_notes.LIPS["tuba"]``, over a list of breaths (x ``tuba_lab.breath_mf_pa``): does it
speak, its pitch, the lips' closed share, the aperture, **the cup's peak and rms over the
breath** (the peak pinned at 1: the flow saturated), the mean flow, the level (the sound power as
one signal), the 1.5-4 kHz band and harmonics 1-10.

    .venv/Scripts/python.exe scripts/brass/fable_tuba_regime.py NAME '{"smooth_m": 0.005}' \
        --notes F3 A#3 --breaths 0.1 0.2 0.4 0.6 1 1.7 [--ratios 1.0 1.1] [--nl 1]

-> reports/brass/tuba2/fable/regime_<NAME>.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "brass"))

import tuba_notes as tn  # noqa: E402

from tutti.brass import lip_soft as ls  # noqa: E402
from tutti.brass import tuba  # noqa: E402
from tutti.brass import tuba_lab as lab  # noqa: E402
from tutti.brass.brass import FS_SIM  # noqa: E402

OUT = ROOT / "reports" / "brass" / "tuba2" / "fable"
TABLE = "tuba_slide"


def row_of(r: dict, pm: float, seconds: float) -> dict:
    """A held note's regime from ``tuba_lab.held(keep=True)``'s result."""
    if not r.get("speaks"):
        return {"speaks": False, "mouth_pa": round(pm, 1)}
    o = r["out"]
    a = int(0.5 * seconds * FS_SIM)
    cup, u = o["mouthpiece"][a:], o["flow"][a:]
    return {
        "speaks": True,
        "mouth_pa": round(pm, 1),
        "cents": r["cents"],
        "comb_c": r["comb_c"],
        "steady": bool(ls.steady(r)),
        "closed": r["closed"],
        "a_max_mm": r["a_max_mm"],
        "a_mean_mm": r["a_mean_mm"],
        "cup_peak_over_pm": round(float(cup.max() / pm), 3),
        "cup_min_over_pm": round(float(cup.min() / pm), 3),
        "cup_rms_over_pm": round(float(np.std(cup) / pm), 3),
        "flow_mean_l_s": round(float(u.mean() * 1e3), 3),
        "rad_db": r["rad_db"],
        "cup_db": r["cup_db"],
        "b15_4k_db": r["bands_db"][1],
        "b4_8k_db": r["bands_db"][2],
        "h_db": r["rad_h_db"],
        "cup_h_db": r["cup_h_db"],
    }


def _job(args):
    over, name, b, ratio, nl, seconds = args
    d = json.loads((tn.OUT / f"table_{TABLE}.json").read_text(encoding="utf-8"))
    tube, _horn, rad = tn.played(float(d["slide_m"]))
    m = tuba.midi_of(name)
    pm = b * lab.breath_mf_pa(m)
    lip = replace(tn.LIPS["tuba"], **over)
    ry = d["notes"][name]["ratio"] if ratio is None else ratio
    r = lab.held(m, ry, pm, seconds=seconds, geo=tube, lip=lip, radiation=rad, keep=True, nl=nl)
    return name, b, ry, row_of(r, pm, seconds)


def run(over: dict, notes, breaths, ratios=(None,), nl: float = 0.0, workers: int = 8,
        seconds: float = 2.0) -> list:  # fmt: skip
    d = json.loads((tn.OUT / f"table_{TABLE}.json").read_text(encoding="utf-8"))
    tn.played(float(d["slide_m"]))
    jobs = [(over, n, b, ry, nl, seconds) for n in notes for ry in ratios for b in breaths]
    with ProcessPoolExecutor(workers) as ex:
        return list(ex.map(_job, jobs))


def show(rows: list) -> None:
    last = None
    for name, b, ry, r in rows:
        if (name, ry) != last:
            print(f"\n{name}  tension {ry}")
            last = (name, ry)
        if not r["speaks"]:
            print(f"  x{b:<5} {r['mouth_pa']:7.0f} Pa  silent")
            continue
        print(f"  x{b:<5} {r['mouth_pa']:7.0f} Pa {r['cents']:+6.1f} c "
              f"{'  ' if r['steady'] else 'UN'} cl {r['closed']:.3f} a {r['a_max_mm']:5.2f} mm "
              f"cup pk {r['cup_peak_over_pm']:5.2f} rms {r['cup_rms_over_pm']:4.2f} "
              f"flow {r['flow_mean_l_s']:5.2f} l/s  L {r['rad_db']:5.1f}  "
              f"1.5-4k {r['b15_4k_db']:6.1f}  h {[round(v) for v in r['h_db'][:8]]}")  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("name")
    ap.add_argument("over", help="JSON: overrides on the 'tuba' lip")
    ap.add_argument("--notes", nargs="+", default=["C2", "A#2", "F3", "A#3"])
    ap.add_argument("--breaths", nargs="+", type=float, default=[0.1, 0.2, 0.4, 0.6, 1.0, 1.7])
    ap.add_argument("--ratios", nargs="*", type=float)
    ap.add_argument("--nl", type=float, default=0.0)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--seconds", type=float, default=2.0)
    a = ap.parse_args()
    over = json.loads(a.over)
    rows = run(over, a.notes, a.breaths, a.ratios or (None,), a.nl, a.workers, a.seconds)
    show(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"regime_{a.name}.json"
    res = {"lip": over, "nl": a.nl, "rows": [{"note": n, "breath": b, "ratio": ry, **r}
                                             for n, b, ry, r in rows]}  # fmt: skip
    path.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    print(f"-> {path}")


if __name__ == "__main__":
    main()
