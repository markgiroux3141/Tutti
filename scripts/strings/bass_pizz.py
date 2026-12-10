"""The bass's pizzicato against both Iowa basses (docs/strings/BASS_PLAN.md "Pizzicato"): per
string the open note and stopped notes 2, 5 and 7 semitones up, plucked at a dynamic, measured as
``reference.pluck_measure`` measures Iowa's (T20 from the peak, each harmonic's T60, the first 100
ms's spectral centroid in harmonics, the peak level). Prints the model over Iowa per note and the
medians.

    OPENBLAS_NUM_THREADS=1 uv run python scripts/strings/bass_pizz.py [--dyn mf]
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "strings" / "bass" / "pizz"
VEL = {"pp": 0.2, "mf": 0.5, "ff": 0.8}
OFFSETS = (0, 2, 5, 7)
SECONDS = 4.0


def _one(args):
    s, off, dyn = args
    from scipy import signal

    from tutti.strings.bass import bass as db
    from tutti.strings.violin import reference as vref
    from tutti.woodwind.air import Event

    m = db.OPEN_MIDI[s] + off
    ev = [Event(0.05, m, True, VEL[dyn]), Event(SECONDS - 0.1, m, False)]
    ctl, _ = db.perform_plan(ev, SECONDS, seed=3, natural=True, vibrato=False, only_string=s,
                             pizz=[(0.0, SECONDS)])  # fmt: skip
    out = db.simulate(ctl)
    x = signal.resample_poly(out["radiated"], 44100, 96000)
    p = vref.pluck_measure(x, 44100.0, db.OPEN_HZ[s] * 2 ** (off / 12))
    return (s, m), p


def main() -> None:
    from tutti.strings.bass import bass as db
    from tutti.strings.bass import reference as br
    from tutti.strings.violin import reference as vref

    ap = argparse.ArgumentParser()
    ap.add_argument("--dyn", default="mf")
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    jobs = [(s, o, a.dyn) for s in range(4) for o in OFFSETS]
    with ProcessPoolExecutor(12) as ex:
        model = dict(ex.map(_one, jobs))
    refs = {r: br.pizz_notes(r, a.dyn) for r in ("iowa01", "iowa12")}
    rows, ratio_t20, d_cent = [], [], []
    for (s, m), p in model.items():
        row = {"string": "EADG"[s], "midi": m, "model_t20": round(p.t20_s, 2),
               "model_centroid": round(p.early_centroid_h, 2)}  # fmt: skip
        for r, got in refs.items():
            x = got.get((s, m))
            if x is None:
                continue
            q = vref.pluck_measure(x, 44100.0, db.OPEN_HZ[s] * 2 ** ((m - db.OPEN_MIDI[s]) / 12))
            row[f"{r}_t20"] = round(q.t20_s, 2)
            row[f"{r}_centroid"] = round(q.early_centroid_h, 2)
            if np.isfinite(q.t20_s) and np.isfinite(p.t20_s):
                ratio_t20.append((m == db.OPEN_MIDI[s], p.t20_s / q.t20_s))
            d_cent.append(p.early_centroid_h - q.early_centroid_h)
        rows.append(row)
        print(row)
    op = [r for o, r in ratio_t20 if o]
    st = [r for o, r in ratio_t20 if not o]
    summ = {"dyn": a.dyn, "t20_model_over_iowa_open": round(float(np.median(op)), 2) if op else None,
            "t20_model_over_iowa_stopped": round(float(np.median(st)), 2) if st else None,
            "centroid_model_minus_iowa_h": round(float(np.median(d_cent)), 2) if d_cent else None}  # fmt: skip
    print(summ)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"pizz_{a.dyn}{a.tag}.json").write_text(json.dumps({"summary": summ, "notes": rows}, indent=1) + "\n",
                                                  encoding="utf-8", newline="\n")  # fmt: skip


if __name__ == "__main__":
    main()
