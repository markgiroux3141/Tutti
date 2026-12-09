"""Col legno battuto, the model against the Philharmonia cellist (docs/strings/CELLO_PLAN.md "Col
legno"): his 18 battuto pitches struck at mf (``player.BATTUTO_*``, ``cello.STRIKE``), each measured
as ``cello_col_legno_ref`` measures his (the envelope, the decay, the centroid, h1, the first 10 ms
above 4 kHz), and its level re our own 0.25 s ordinary note at mezzo-piano on the same pitch (his
battuto re his: the reference's per-note median). ``--strike NAME=VALUE`` sets ``cello.STRIKE``'s
fields, ``--set NAME=VALUE`` ``cello.PROFILE``'s (``BATTUTO_X_M``, ``BATTUTO_SPEED``).

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe
        scripts/strings/cello_col_legno.py [--strike mass_kg=0.02] [--tag NAME] [--wav]

-> reports/strings/cello/articulations/col_legno/<tag>.json
"""

from __future__ import annotations

import argparse
import ast
import dataclasses
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "strings" / "cello" / "articulations" / "col_legno"
KEYS = (
    "env_10ms_db",
    "env_50ms_db",
    "env_100ms_db",
    "env_200ms_db",
    "decay_db_s",
    "centroid_20_150ms_harm",
    "h1_re_max_db",
    "above_4k_0_10ms",
)


def _job(job: tuple) -> dict:
    midi, kind, strike, sets, wav = job
    import cello_col_legno_ref as ref

    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    for kv in sets:  # every job sets them: a pool's worker keeps the last one
        k, v = kv.split("=", 1)
        ce.PROFILE[k] = ast.literal_eval(v)
    ce.STRIKE = dataclasses.replace(ce.STRIKE, **strike)
    f0 = 440 * 2 ** ((midi - 69) / 12)
    if kind == "battuto":
        ev = [Event(0.1, midi, True, 0.5), Event(0.8, midi, False)]
        ctl = ce.perform(ev, 1.0, seed=7, battuto=[(0.0, 2.0)])
    else:  # his ordinary 0.25 s note at mezzo-piano
        ev = [Event(0.1, midi, True, 0.4), Event(0.35, midi, False)]
        ctl = ce.perform(ev, 1.0, seed=7)
    x = ce.to_wav(np.asarray(ce.simulate(ctl)["radiated"], float), 48000)
    r = ref.measure(x, 48000.0, f0)
    if wav and kind == "battuto":
        import fable_cello_listen as li

        li.OUT = OUT / "notes"
        li.OUT.mkdir(parents=True, exist_ok=True)
        li.write(f"model_{midi}", x)
    del en
    return {"midi": midi, "kind": kind, **r}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--strike", nargs="*", default=[])
    ap.add_argument("--set", nargs="*", default=[])
    ap.add_argument("--tag", default="defaults")
    ap.add_argument("--wav", action="store_true")
    a = ap.parse_args()
    strike = {k: float(v) for k, v in (kv.split("=") for kv in a.strike)}
    his = json.loads((OUT / "reference.json").read_text(encoding="utf-8"))
    midis = [r["midi"] for r in his["per_note"]]
    jobs = [(m, k, strike, a.set, a.wav) for m in midis for k in ("battuto", "ordinary")]
    with ProcessPoolExecutor(12) as ex:
        rows = list(ex.map(_job, jobs))
    ours = {(r["midi"], r["kind"]): r for r in rows}
    his_lvl = [
        r["battuto"]["level_0_250ms_dbfs"] - r["ordinary_mezzo-piano"]["level_0_250ms_dbfs"]
        for r in his["per_note"]
        if "ordinary_mezzo-piano" in r
    ]
    our_lvl = [
        ours[(m, "battuto")]["level_0_250ms_dbfs"] - ours[(m, "ordinary")]["level_0_250ms_dbfs"]
        for m in midis
    ]
    res = {"strike": strike, "set": a.set, "level_re_ordinary_mp_db": {}, "median": {}}
    res["level_re_ordinary_mp_db"] = {
        "his": round(float(np.median(his_lvl)), 1),
        "ours": round(float(np.median(our_lvl)), 1),
    }
    for k in KEYS:
        h = [r["battuto"][k] for r in his["per_note"] if r["battuto"].get(k) is not None]
        o = [ours[(m, "battuto")][k] for m in midis if ours[(m, "battuto")].get(k) is not None]
        res["median"][k] = {
            "his": round(float(np.median(h)), 3),
            "ours": round(float(np.median(o)), 3),
        }
    res["per_note"] = [ours[(m, "battuto")] for m in midis]
    print(json.dumps({k: res[k] for k in ("strike", "set", "level_re_ordinary_mp_db")}))
    for k, v in res["median"].items():
        print(f"  {k:24s} his {v['his']:8.3f}  ours {v['ours']:8.3f}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{a.tag}.json").write_text(
        json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()
