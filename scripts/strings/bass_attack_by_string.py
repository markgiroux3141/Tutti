"""The short strokes' attack per string (BASS_PLAN.md "Group 1"; the handoff's "What will go wrong":
the E and A strings' slow start, reported per string, not tuned around). Each note of a take
(``bass_articulations.takes``: the scale E1-B2, three notes a string) measured as
``philharmonia.articulated`` measures a phrase: from the 10 ms level's local minimum before the
note's scheduled start (the onset) to 3 dB under the note's peak (``attack_s``), its peak to 10 dB
under it (``fall10_s``); the medians per string over seeds. His figures are per phrase
(``reference.json``), his phrases start on A1, B1, E2, F#2.

    OPENBLAS_NUM_THREADS=1 .venv/Scripts/python.exe scripts/strings/bass_attack_by_string.py
        [--takes staccato martele accent detache] [--seeds 1 2 3]
-> reports/strings/bass/articulations/attack_by_string.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "reports" / "strings" / "bass" / "articulations"


DB_KEYS = ("RIBBON_WIDTH_M", "RIBBON_POINTS", "HAIR_K_N_M", "HAIR_WAVES", "FRICTION", "BOW",
           "THERMAL_LAW", "ROSIN_SLIP_V_M_S", "PLUCK", "STRING_T60_F1_S", "STRING_T60_F2_S")  # fmt: skip
_DB0: dict = {}


def _job(job: tuple) -> dict:
    name, seed, settings = job
    import bass_articulations as ba
    import violin_meditation as vm

    from tutti.strings.bass import bass as db
    from tutti.strings.violin import engine as en
    from tutti.strings.violin import philharmonia as ph

    sets = dict(settings)
    # the bass module's own settings ("db.NAME"), each job from its defaults (a pool's worker
    # keeps the last job's otherwise)
    if not _DB0:
        _DB0.update({k: getattr(db, k) for k in DB_KEYS})
    for k, v in _DB0.items():
        setattr(db, k, v)
    for k in [k for k in sets if k.startswith("db.")]:
        v = sets.pop(k)
        attr = k[3:]
        if attr == "FRICTION":
            v = en.Friction(*v)
        elif attr == "PLUCK":
            v = en.Pluck(*v)
        elif attr == "HAIR_K_N_M" and v is None:
            v = math.inf
        setattr(db, attr, v)
    # one rosin stream per contact point (the first four are today's, seeded by point)
    sets["ROSIN_POINTS"] = max(4, int(db.RIBBON_POINTS))
    fx = sets.pop("force_x", None)
    bx = sets.pop("beta_x", None)
    if (
        fx is not None or bx is not None
    ):  # the map's forces / bow places scaled (baked in at import)
        fx, bx = fx or 1.0, bx or 1.0
        sets["DYNAMICS_POINTS"] = tuple(
            (v, sp, f * fx, x * bx) for v, sp, f, x in db.DYNAMICS_POINTS
        )
    if sets.pop("attack_string", False):  # Guettler's Z0 / f0 per string (``bass._attack_string``)
        sets["ATTACK_STRING"] = db.ATTACK_STRING
    ba._set_profile(db, sets)
    pc, _what, _his, opts = ba.takes()[name]
    tag = "_".join(f"{k}{v}" for k, v in settings.items()) or "defaults"
    if len(tag) > 40 or not all(c.isalnum() or c in "._-" for c in tag):  # a folder per setting
        tag = hashlib.sha1(json.dumps(settings, sort_keys=True).encode()).hexdigest()[:12]
    tmp = OUT / "attack_by_string" / f"{name}_{tag}_s{seed}"
    res = vm.play(pc, (1, 99), name, tmp, seed=seed,
                  mute_kg=db.MUTE_KG if opts.get("mute") else 0.0, instrument="bass")  # fmt: skip
    fs = en.FS_SIM
    x = res["_out"]["radiated"]
    t, lv = ph.envelope_db(x, fs, win_s=ph.ANALYSIS[ba.INST].art_s, hop_s=0.002)
    hop = t[1] - t[0]
    strings = {n["midi"]: n.get("string") for n in res["notes"]}
    motion = {n["midi"]: (n.get("motion"), n.get("settle_s")) for n in res["notes"]}
    rows = []
    for k, nt in enumerate(res["note_times"]):
        a = np.searchsorted(t, nt["t"] - 0.03)
        nxt = res["note_times"][k + 1]["t"] if k + 1 < len(res["note_times"]) else nt["end"] + 0.2
        b = np.searchsorted(t, nxt)
        if b - a < 10:
            continue
        seg = lv[a:b]
        lo = int(np.argmin(seg[: max(int(0.06 / hop), 1)]))
        pk = int(np.argmax(seg))
        if pk <= lo:
            continue
        att = lo + int(np.argmax(seg[lo:] >= seg[pk] - 3.0))
        after = seg[pk:]
        f10 = int(np.argmax(after <= seg[pk] - 10.0)) if np.any(after <= seg[pk] - 10.0) else None
        t_on = t[a + lo]
        early = x[int(t_on * fs) : int((t_on + 0.12) * fs)]
        ih = ph.interharmonic(early, fs, 440.0 * 2 ** ((nt["midi"] - 69) / 12), instrument=ba.INST)
        snr = [v for v in (ih.get("snr_db") or {}).values() if v is not None]
        f0 = 440.0 * 2 ** ((nt["midi"] - 69) / 12)
        spec = np.abs(np.fft.rfft(early * np.hanning(early.size), 8 * early.size)) ** 2
        ff = np.fft.rfftfreq(8 * early.size, 1 / fs)
        band = (ff > 0.7 * f0) & (ff < 5000.0)
        near = np.abs(ff / f0 - np.round(ff / f0)) < 0.15
        harm_share = float(spec[band & near].sum() / max(spec[band].sum(), 1e-30))
        rows.append({"midi": nt["midi"], "string": strings.get(nt["midi"]),
                     "attack_s": round((att - lo) * hop, 3),
                     "fall10_s": None if f10 is None else round(f10 * hop, 3),
                     "peak_db": round(float(seg[pk]), 1),
                     "early_snr_db": round(float(np.mean(snr)), 1) if snr else None,
                     "harm_share": round(harm_share, 3),
                     "helmholtz": motion.get(nt["midi"], (None,))[0] == "helmholtz",
                     "settle_s": motion.get(nt["midi"], (None, None))[1]})  # fmt: skip
    for f in tmp.glob("*"):
        f.unlink()
    return {"name": name, "seed": seed, "settings": settings, "notes": rows}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--takes", nargs="*", default=["staccato", "martele", "accent", "detache"])
    ap.add_argument("--seeds", type=int, nargs="*", default=[1, 2, 3])
    ap.add_argument("--workers", type=int, default=7)
    ap.add_argument("--grid", default=None, help="a JSON list of settings (PROFILE names, force_x)")
    ap.add_argument("--tag", default="sweep")
    a = ap.parse_args()
    if a.grid:
        grid_sweep(a.takes[0], json.loads(a.grid), a.seeds, a.workers, a.tag)
        return
    jobs = [(n, s, {}) for n in a.takes for s in a.seeds]
    with ProcessPoolExecutor(a.workers) as ex:
        runs = list(ex.map(_job, jobs))
    ref = json.loads((OUT / "reference.json").read_text(encoding="utf-8"))["strokes"]
    tech = {"staccato": "arco-staccato", "martele": "arco-martele", "detache": "arco-detache"}
    res = {"source": __doc__.split("\n\n")[0].replace("\n", " "), "takes": {}}
    for name in a.takes:
        notes = [r for run in runs if run["name"] == name for r in run["notes"]]
        per = {}
        for s in "EADG":
            ns = [r for r in notes if r["string"] == s]
            per[s] = {
                "notes": len(ns),
                "attack_s": round(float(np.median([r["attack_s"] for r in ns])), 3) if ns else None,
                "fall10_s": round(float(np.median([r["fall10_s"] for r in ns
                                                   if r["fall10_s"] is not None])), 3)
                if any(r["fall10_s"] is not None for r in ns) else None,
            }  # fmt: skip
        his = ref.get(tech.get(name, ""), {})
        res["takes"][name] = {"by_string": per, "his_attack_s": his.get("attack_s"),
                              "his_fall10_s": his.get("fall10_s"), "notes": notes}  # fmt: skip
        print(
            name,
            "his",
            his.get("attack_s"),
            {s: (v["attack_s"], v["fall10_s"]) for s, v in per.items()},
        )
    (OUT / "attack_by_string.json").write_text(
        json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n"
    )


def grid_sweep(name: str, grid: list[dict], seeds: list[int], workers: int, tag: str) -> None:
    """Each setting on ``seeds``: per string the median attack, peak level and early cleanliness
    (the first 120 ms's noise between the harmonics re them, ``philharmonia.interharmonic``)."""
    jobs = [(name, s, g) for g in grid for s in seeds]
    with ProcessPoolExecutor(workers) as ex:
        runs = list(ex.map(_job, jobs))
    out = []
    for g in grid:
        notes = [r for run in runs if run["settings"] == g for r in run["notes"]]
        row = {"settings": g}
        for s in "EADG":
            ns = [r for r in notes if r["string"] == s]

            def med(k, ns=ns):
                v = [r[k] for r in ns if r[k] is not None]
                return round(float(np.median(v)), 3) if v else None

            row[s] = {"attack_s": med("attack_s"), "peak_db": med("peak_db"),
                      "harm_share": med("harm_share"),
                      "helmholtz": round(float(np.mean([r["helmholtz"] for r in ns])), 2) if ns else None}  # fmt: skip
        out.append(row)
        print(json.dumps(g), " ".join(
            f"{s}: att {row[s]['attack_s']} pk {row[s]['peak_db']} harm {row[s]['harm_share']} H {row[s]['helmholtz']}"
            for s in "EADG"), flush=True)  # fmt: skip
    (OUT / "sweeps").mkdir(exist_ok=True)
    (OUT / "sweeps" / f"attack_{tag}.json").write_text(
        json.dumps({"take": name, "seeds": seeds, "rows": out, "runs": runs}, indent=1) + "\n",
        encoding="utf-8", newline="\n")  # fmt: skip


if __name__ == "__main__":
    main()
