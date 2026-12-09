"""The new stop's two measured costs, for the ear (docs/strings/CELLO_PLAN.md "The ring"): C#4 25
semitones up the C string at pp (the tone set's note: 2.3 s, natural, no vibrato) over six seeds on
the new stop, the old one and the new one with pp's force x 1.3, beside Iowa's own C#4 sul C at pp;
and the C major scale (``cello_listen``'s ``scale_c``) over five seeds on both stops, with a list of
the notes that leave Helmholtz motion or land on the octave. -20 LUFS, dry.

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_ring_costs.py

-> reports/strings/cello/ring/costs/ (WAVs, README.md's tables from costs.json)
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "reports" / "strings" / "cello" / "ring" / "costs"
OLD = {"k_n_m": 2.6e5, "r_n_s_m": 30.0}  # sessions 1-8's stop
NEW = {"k_n_m": 5.0e4, "r_n_s_m": 100.0}  # cello.FINGER since session 9
STOPS = {"new": (NEW, 1.0), "old": (OLD, 1.0), "new_pp_x1.3": (NEW, 1.3)}
NOTE = (0, 61, 0.2)  # the C string, C#4, pp's velocity
NOTE_SEEDS = range(1061, 1067)  # cello_tone's seed for the note (1000 + midi + 100 string) on
SCALE_SEEDS = (7, 8, 9, 10, 11)


def _setup(stop: str) -> None:
    from tutti.strings.violin import cello as ce

    finger, k = STOPS[stop]
    ce.set_finger(**finger)  # every job names its stop: a pool's worker keeps the last one
    base = ce.__dict__.setdefault("_pp_points", ce.DYNAMICS_POINTS)
    v, s, f, x = base[0]
    pts = ((v, s, f * k, x), *base[1:])
    ce.DYNAMICS_POINTS = pts
    ce.PROFILE["DYNAMICS_POINTS"] = pts


def note_job(job: tuple) -> dict:
    stop, seed = job
    import fable_cello_listen as li

    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    _setup(stop)
    s, midi, vel = NOTE
    fs = en.FS_SIM
    ev = [Event(0.05, midi, True, vel), Event(2.0, midi, False)]
    ctl = ce.perform(ev, 2.3, seed=seed, natural=True, vibrato=False, only_string=s)
    out = ce.simulate(ctl)
    a, b = int(0.8 * fs), int(1.9 * fs)
    f0 = 440 * 2 ** ((midi - 69) / 12)
    vb = float(np.median(np.abs(ctl.bow_v_m_s[a:b])))
    mot = ce.classify_motion(out["slip"][a:b, s] * np.sign(ctl.bow_v_m_s[a:b]), f0, vb, fs)
    li.OUT = OUT
    name = f"Cs4_sulC_pp_{stop}_seed{seed}_{mot}"
    li.write(name, ce.to_wav(out["radiated"], 48000).astype(float))
    force = float(np.median(ctl.bow_force_n[a:b, s]))
    return {"stop": stop, "seed": seed, "motion": mot, "force_n": round(force, 3), "file": name}


def scale_job(job: tuple) -> dict:
    stop, seed = job
    import fable_cello_listen as li
    import fable_cello_onsets as fo

    _setup(stop)
    tmp = OUT / f"_scale_{stop}_{seed}.npy"
    notes = fo.one("defaults", seed, keep=tmp, take="scale_c")["notes"]
    li.OUT = OUT
    name = f"scale_c_{stop}_seed{seed}"
    li.write(name, np.load(tmp).astype(float))
    tmp.unlink()
    return {"stop": stop, "seed": seed, "file": name, "notes": notes}


def main() -> None:
    import fable_cello_listen as li
    from scipy import signal

    from tutti.strings.violin import cello_reference as cr

    OUT.mkdir(parents=True, exist_ok=True)
    jobs_n = [(st, sd) for st in STOPS for sd in NOTE_SEEDS]
    jobs_s = [(st, sd) for st in ("new", "old") for sd in SCALE_SEEDS]
    with ProcessPoolExecutor(12) as ex:
        fn = [ex.submit(note_job, j) for j in jobs_n]
        fsc = [ex.submit(scale_job, j) for j in jobs_s]
        notes = [f.result() for f in fn]
        scales = [f.result() for f in fsc]
    iowa = cr.held_notes("pp").get((NOTE[0], NOTE[1]))
    if iowa is not None:
        li.OUT = OUT
        li.write("Cs4_sulC_pp_iowa_real", signal.resample_poly(np.asarray(iowa, float), 160, 147))
    for r in notes:
        print(r)
    names = {36: "C2", 38: "D2", 40: "E2", 41: "F2", 43: "G2", 45: "A2", 47: "B2", 48: "C3",
             50: "D3", 52: "E3", 53: "F3", 55: "G3", 57: "A3", 59: "B3", 60: "C4"}  # fmt: skip
    bad = []
    for r in scales:
        for n in r["notes"]:
            octave = n["cents"] is not None and abs(n["cents"]) > 600
            if n["motion"] != "helmholtz" or octave:
                bad.append(
                    {"stop": r["stop"], "seed": r["seed"], "t_s": n["t"],
                     "note": names.get(n["midi"], n["midi"]), "string": "CGDA"[n["string"]],
                     "motion": n["motion"], "octave": octave, "cents": n["cents"]}
                )  # fmt: skip
    for b in bad:
        print(b)
    (OUT / "costs.json").write_text(
        json.dumps({"note": notes, "scale_bad": bad}, indent=1) + "\n",
        encoding="utf-8",
        newline="\n",
    )


if __name__ == "__main__":
    main()
