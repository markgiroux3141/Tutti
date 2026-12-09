"""A grid for the ear (docs/fable/CELLO_TONE_FABLE.md "The grid by ear", the user's idea): one short
phrase on one string, played at a fixed bow force and bow speed, over a grid of both, for the two
friction laws. The user picks the cleanest; the same files' measures are written beside them, so
the measures can be set against the ear.

The phrase (on the D string: D E F# G, A G F# E, D): four notes on separate bows (0.4 s each: a
start from the string every time), four slurred in one bow (0.3 s each: the finger changes the
note under a moving bow), then the open string held 1 s. No vibrato, the natural player's wander
kept, seed 7. The bow 72 mm from the bridge (W18's mean 70 +- 8.8 mm). The force named is the
bow's median force on the string over the phrase, the speed its median speed: the player's own
shapes (the attack's rise, the bow changes, the force following the stop) are kept and scaled, so
the attack's acceleration scales with the speed.

The body: fable_cello_probe's "v2" (the wolf at ZW14's level, a 4.5 g bridge top, no eliminator),
each file through that body's fixed curve (fable_cello_source.py), -20 LUFS, 48 kHz, dry.

    export OPENBLAS_NUM_THREADS=1 PYTHONPATH=.
    .venv/Scripts/python.exe scripts/strings/fable_cello_grid.py [--strings 2 1]

-> reports/strings/cello/fable/one_string/<S>_<law>_v<cm/s>_f<N x 10>.wav, the ladders
   <S>_<law>_v<cm/s>_ladder.wav (the forces in rising order, 0.5 s apart), grid.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
CACHE = ROOT / "cache" / "strings" / "cello" / "fable"
OUT = ROOT / "reports" / "strings" / "cello" / "fable" / "one_string"
LAWS = {"default": "g04", "s08": "w03_s08"}
SPEEDS = (0.15, 0.28, 0.45)
FORCES = (0.6, 1.0, 1.7, 2.7, 4.0)
OPEN = (36, 43, 50, 57)
STEPS = ((0, 0.4), (2, 0.4), (4, 0.4), (5, 0.4), (7, 0.3), (5, 0.3), (4, 0.3), (2, 0.3), (0, 1.0))
FS = 48000


def render(s: int, law: str, speed: float, force: float) -> tuple[np.ndarray, dict]:
    import cello_listen as cl

    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en

    ce.THERMAL_LAW = law
    notes = [(OPEN[s] + k, d) for k, d in STEPS]
    ev, seconds = cl._seq(notes, legato=True)
    t, strokes = 0.2, []
    for k, (_m, d) in enumerate(notes):
        if k < 4 or k == 8:
            strokes.append((t, t + d))
        elif k == 4:
            strokes.append((t, t + sum(x[1] for x in notes[4:8])))
        t += d
    ctl, plan = ce.perform_plan(
        ev, seconds, seed=7, natural=True, vibrato=False, only_string=s, strokes=strokes
    )
    fs = en.FS_SIM
    a, b = int(0.2 * fs), int(t * fs)
    on = ctl.bow_force_n[a:b, s] > 0.05 * ctl.bow_force_n[a:b, s].max()
    ctl.bow_force_n = ctl.bow_force_n * (force / float(np.median(ctl.bow_force_n[a:b, s][on])))
    ctl.bow_x_m = ctl.bow_x_m * (0.072 / float(np.median(ctl.bow_x_m[a:b])))
    v = np.abs(ctl.bow_v_m_s[a:b])
    ctl.bow_v_m_s = ctl.bow_v_m_s * (speed / float(np.median(v[v > 0.02])))
    out = ce.simulate(ctl)
    times = [nt[0] for nt in plan.notes] + [t]
    rows = []
    for k, (t0, midi, p, _leg) in enumerate(plan.notes):
        t1 = times[k + 1]
        f0 = 440 * 2 ** ((midi - 69) / 12)
        i0, i1 = int(t0 * fs), int(t1 * fs)
        sgn = np.sign(ctl.bow_v_m_s[i0:i1])
        vb = float(np.median(np.abs(ctl.bow_v_m_s[i0:i1])))
        st = ce.slip_starts(out["slip"][i0:i1, p.string] * sgn, vb)
        ok = np.abs(np.diff(st) / (fs / f0) - 1) < 0.1 if st.size > 7 else np.zeros(0, bool)
        first = next((i for i in range(ok.size - 5) if ok[i : i + 6].all()), None)
        a2 = int((t0 + 0.4 * (t1 - t0)) * fs)
        dv = out["slip"][a2:i1, p.string] * np.sign(ctl.bow_v_m_s[a2:i1])
        vb2 = float(np.median(np.abs(ctl.bow_v_m_s[a2:i1])))
        sl = ce.slip_starts(dv, vb2)
        rows.append({
            "onset_s": None if first is None else round(float(st[first] / fs), 3),
            "motion": ce.classify_motion(dv, f0, vb2, fs),
            "cents": round(1200 * float(np.log2(fs / np.median(np.diff(sl)) / f0)), 1)
            if sl.size > 4 else None,
        })  # fmt: skip
    cents = [r["cents"] for r in rows if r["cents"] is not None and abs(r["cents"]) < 200]
    summary = {
        "starts_within_50ms": sum(r["onset_s"] is not None and r["onset_s"] <= 0.05 for r in rows),
        "starts_within_100ms": sum(r["onset_s"] is not None and r["onset_s"] <= 0.1 for r in rows),
        "never": sum(r["onset_s"] is None for r in rows),
        "helmholtz_after": sum(r["motion"] == "helmholtz" for r in rows),
        "notes": len(rows),
        "cents_median": round(float(np.median(cents)), 1) if cents else None,
        "cents_min": round(float(np.min(cents)), 1) if cents else None,
    }
    return ce.to_wav(out["radiated"], FS), summary


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--strings", nargs="+", type=int, default=[2, 1])
    a = ap.parse_args()
    import cello_tone as ct
    import fable_cello_listen as li
    import fable_cello_probe as pr

    from tutti.core import common

    pr.apply("v2")
    OUT.mkdir(parents=True, exist_ok=True)
    li.OUT = OUT
    c = json.loads((CACHE / "v2_eq.json").read_text(encoding="utf-8"))
    use = (ct.BANDS_HZ > 60) & (ct.BANDS_HZ < 9000)
    path = OUT / "grid.json"
    table = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for s in a.strings:
        for name, law in LAWS.items():
            for speed in SPEEDS:
                ladder = []
                for force in FORCES:
                    stem = f"{'CGDA'[s]}_{name}_v{round(100 * speed):02d}_f{round(10 * force):02d}"
                    if stem not in table or not (OUT / f"{stem}.wav").exists():
                        x, summary = render(s, law, speed, force)
                        li.write(stem, li.eq(x, np.asarray(c["hz"])[use], np.asarray(c["db"])[use]))
                        table[stem] = {
                            "string": "CGDA"[s],
                            "law": law,
                            "speed_m_s": speed,
                            "force_n": force,
                            **summary,
                        }
                        path.write_text(
                            json.dumps(table, indent=1) + "\n", encoding="utf-8", newline="\n"
                        )
                        print(stem, json.dumps(summary), flush=True)
                    y, _fs = sf.read(OUT / f"{stem}.wav")
                    ladder += [y, np.zeros(int(0.5 * FS))]
                lad = np.concatenate(ladder[:-1])
                sf.write(
                    OUT / f"{'CGDA'[s]}_{name}_v{round(100 * speed):02d}_ladder.wav",
                    lad.astype(np.float32),
                    FS,
                    subtype="FLOAT",
                )
    assert common.FS == FS


if __name__ == "__main__":
    main()
