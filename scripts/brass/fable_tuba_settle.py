"""Is a note just over its threshold unsteady, or only slow to settle? (docs/fable/
TUBA_TOP_FABLE.md, section 4.) A long held note; the cup's level every 0.25 s, the steadiness
measures over the last 40 %, and the level's slow lines (a second oscillation shows as a beat).

    .venv/Scripts/python.exe scripts/brass/fable_tuba_settle.py '{"smooth_m": 0.005}' F3 0.2 0.28 \
        [--seconds 6] [--ratio 1.125]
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


def _job(args):
    over, name, b, seconds, ratio = args
    d = json.loads((tn.OUT / "table_tuba_slide.json").read_text(encoding="utf-8"))
    tube, _horn, rad = tn.played(float(d["slide_m"]))
    m = tuba.midi_of(name)
    pm = b * lab.breath_mf_pa(m)
    lip = replace(tn.LIPS["tuba"], **over)
    ctl = lab.controls(m, ratio or d["notes"][name]["ratio"], pm, seconds)
    out = lab.simulate(tube, ctl, lip, radiation=rad)
    cup = out["mouthpiece"]
    w = int(0.25 * FS_SIM)
    env = [round(20 * np.log10(np.std(cup[k * w : (k + 1) * w]) / 20e-6 + 1e-12), 1)
           for k in range(int(seconds / 0.25))]  # fmt: skip
    r = lab.measure(out, m, 0.6 * seconds, bands=False)
    keys = ("speaks", "cents", "closed", "cyc_sd_db", "cyc_pp_db", "alt_db", "per_sd_c", "mod_db")
    return b, env, {k: r.get(k) for k in keys}, bool(ls.steady(r))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("over")
    ap.add_argument("note")
    ap.add_argument("breaths", nargs="+", type=float)
    ap.add_argument("--seconds", type=float, default=6.0)
    ap.add_argument("--ratio", type=float)
    a = ap.parse_args()
    over = json.loads(a.over)
    d = json.loads((tn.OUT / "table_tuba_slide.json").read_text(encoding="utf-8"))
    tn.played(float(d["slide_m"]))
    jobs = [(over, a.note, b, a.seconds, a.ratio) for b in a.breaths]
    with ProcessPoolExecutor(min(4, len(jobs))) as ex:
        for b, env, r, ok in ex.map(_job, jobs):
            print(f"x{b}: steady {ok} {r}\n   cup dB per 0.25 s: {env}")


if __name__ == "__main__":
    main()
