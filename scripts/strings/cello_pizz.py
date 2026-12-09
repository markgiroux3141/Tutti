"""The cello's pizzicato against the Iowa MIS cello's (docs/strings/CELLO_PLAN.md "CE6").

Each string's open note, two first-position notes and a higher one, plucked from a key by the
player at mf (the violin's pluck, provisional on the cello: ``cello.PLUCK``, ``PIZZ_X_M``,
``PIZZ_FORCE``) and held ``HOLD_S``, measured as Iowa's (``reference.pluck_measure``: the broadband
T20 / T60, each harmonic's T60, the first 100 ms's harmonics and centroid) and compared: the decays'
ratios model / Iowa (the violin's were x 1.12 open, x 1.54 stopped), the early harmonics.

    OPENBLAS_NUM_THREADS=1 uv run python scripts/strings/cello_pizz.py [--dyn mf] [--workers 12]
        [--finger k_n_m=...] [--tag _x]

-> reports/strings/cello/pizz/notes_<dyn>.json
"""

from __future__ import annotations

import argparse
import json
import math
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "strings" / "cello" / "pizz"
DYNS = {"pp": 0.2, "mf": 0.5, "ff": 0.9}
NOTES = {0: (36, 38, 41, 45), 1: (43, 45, 48, 52), 2: (50, 52, 55, 59), 3: (57, 59, 62, 66)}
HOLD_S = 3.5
FS_IOWA = 44100.0


def _clean(d: dict) -> dict:
    out = {}
    for k, v in d.items():
        if isinstance(v, float):
            out[k] = None if not math.isfinite(v) else round(v, 4)
        elif isinstance(v, list):
            out[k] = [None if isinstance(x, float) and not math.isfinite(x) else x for x in v]
        else:
            out[k] = v
    return out


def iowa(dyn: str) -> dict:
    from tutti.strings.violin import cello_reference as cr
    from tutti.strings.violin import reference as r

    out = {}
    for (s, m), x in cr.pizz_notes(dyn).items():
        if m in NOTES[s]:
            out[f"{s}.{m}"] = _clean(asdict(r.pluck_measure(x, FS_IOWA, r.wr.hz(m))))
    return out


def play_note(args: tuple) -> tuple[str, dict]:
    s, midi, dyn, finger = args
    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en
    from tutti.strings.violin import reference as r
    from tutti.woodwind.air import Event

    if finger:
        ce.set_finger(**finger)
    t0 = 0.3
    ev = [Event(t0, midi, True, DYNS[dyn]), Event(t0 + HOLD_S, midi, False)]
    ctl = ce.perform(ev, t0 + HOLD_S + 0.3, seed=1, only_string=s, pizz=[(0.0, t0 + HOLD_S + 1.0)])
    out = ce.simulate(ctl)
    fs = en.FS_SIM
    rel = out["pluck_release"]
    i_rel = int(rel[0, 0]) if len(rel) else int(t0 * fs)
    y = out["radiated"][max(i_rel - int(0.01 * fs), 0) : int((t0 + HOLD_S) * fs)]
    x = ce.to_wav(y, int(FS_IOWA))
    d = _clean(asdict(r.pluck_measure(x, FS_IOWA, r.wr.hz(midi))))
    d["release_s"] = round(i_rel / fs - t0, 4)
    return f"{s}.{midi}", d


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dyn", default="mf", choices=tuple(DYNS))
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--finger", nargs="*", default=[], help="cello.FINGER fields, k_n_m=...")
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    finger = {k: float(v) for k, v in (kv.split("=") for kv in a.finger)}
    ref = iowa(a.dyn)
    jobs = [(s, m, a.dyn, finger) for s, ms in NOTES.items() for m in ms]
    with ProcessPoolExecutor(a.workers) as ex:
        model = dict(ex.map(play_note, jobs))
    rows = []
    for key, m in model.items():
        rr = ref.get(key)
        row = {"key": key, "open": int(key.split(".")[1]) == (36, 43, 50, 57)[int(key[0])]}
        row["model_t60_s"], row["model_t20_s"] = m["t60_s"], m["t20_s"]
        if rr is not None:
            row["iowa_t60_s"], row["iowa_t20_s"] = rr["t60_s"], rr["t20_s"]
            for q in ("t20_s", "t60_s"):
                if m[q] and rr[q]:
                    row[q + "_ratio"] = round(m[q] / rr[q], 3)
            row["h123_t60_ratio"] = [
                round(x / y, 3)
                for x, y in zip(m["harmonic_t60_s"][:3], rr["harmonic_t60_s"][:3], strict=True)
                if x and y
            ]
            row["harmonics_db_diff"] = [
                round(x - y, 1)
                for x, y in zip(
                    m["early_harmonics_db"][:8], rr["early_harmonics_db"][:8], strict=True
                )
            ]
            row["centroid_h"] = (round(m["early_centroid_h"], 2), round(rr["early_centroid_h"], 2))
        rows.append(row)

    def med(q, open_):
        v = [r[q] for r in rows if q in r and r["open"] == open_]
        return round(float(np.median(v)), 3) if v else None

    summary = {
        "t60_ratio_open": med("t60_s_ratio", True),
        "t60_ratio_stopped": med("t60_s_ratio", False),
        "t20_ratio_open": med("t20_s_ratio", True),
        "t20_ratio_stopped": med("t20_s_ratio", False),
        "matched": sum("t60_s_ratio" in r for r in rows),
        "harmonics_db_rms": round(
            float(
                np.sqrt(np.mean([v * v for r in rows for v in r.get("harmonics_db_diff", [])[1:]]))
            ),
            1,
        ),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"notes_{a.dyn}{a.tag}.json").write_text(
        json.dumps({"summary": summary, "rows": rows, "iowa": ref, "model": model}, indent=1)
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(summary, indent=1))
    for r in rows:
        print(
            r["key"],
            r.get("t60_s_ratio"),
            r.get("t20_s_ratio"),
            r.get("model_t60_s"),
            r.get("iowa_t60_s"),
            r.get("centroid_h"),
        )


if __name__ == "__main__":
    main()
