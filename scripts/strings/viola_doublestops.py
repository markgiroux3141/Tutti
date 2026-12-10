"""The viola's double stops (docs/strings/VIOLA_PLAN.md VA7 group 2): the cello's
``cello_doublestops.py held`` on the violist (``viola.perform_plan``, ``viola.simulate``).

No recording in the reference sets has double stops (the Philharmonia violist has none), so as on
the violin and the cello the check is physics and practice: each pair held at mf and each of its
notes alone on the same string in the same position, every voice's motion by the classifier on its
own string's slip, its sounding pitch (the string's slip spectrum's peak) and the interval against
the pure one (``player.JUST_CENTS``), its level in the sound (its fundamental band) and its force
against the note alone, and its settling time from its own arrival. The pairs: the cello's an
octave and a fifth up (the open fifths, sixths and thirds in the neck positions, an octave), and
three around F4 (the cello's wolf pairs kept as shapes; the viola has no wolf eliminator).

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe
        scripts/strings/viola_doublestops.py held [--set NAME=VALUE ...] [--vel 0.5] [--seed 1]
        [--name NAME]

-> reports/strings/viola/articulations/doublestops/<name>.json (+ each pair's wav at the fixed
   playback level)
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "strings" / "viola" / "articulations" / "doublestops"
sys.path.insert(0, str(ROOT / "scripts" / "strings"))
LEAD_S = 0.3
HOLD_S = 1.5
PAIRS = [
    ("C3", "G3"),  # the open fifths
    ("G3", "D4"),
    ("D4", "A4"),
    ("E3", "C4"),  # sixths
    ("B3", "G4"),
    ("F4", "D5"),
    ("C4", "E4"),  # thirds
    ("G4", "B4"),
    ("D4", "D5"),  # an octave
    ("A3", "F4"),  # F4 in a sixth (below), a third and a fifth (above)
    ("F4", "A4"),
    ("Bb3", "F4"),
]


def _run(job: dict) -> dict:
    import importlib

    from scipy import signal
    from violin_multislip import settle_time, voice_onset

    from tutti.strings.viola import viola as ce
    from tutti.strings.violin import engine as en
    from tutti.strings.violin import player, score
    from tutti.woodwind.air import Event

    importlib.reload(player)
    saved = dict(ce.PROFILE)
    for kv in job["settings"]:
        k, v = kv.split("=")
        ce.PROFILE[k] = float(v)
    try:
        ms = tuple(sorted(score.midi(n) for n in job["notes"]))
        t0, t1 = LEAD_S, LEAD_S + HOLD_S
        events = []
        for m in ms:
            events += [Event(t0, m, True, job["vel"]), Event(t1, m, False)]
        events.sort(key=lambda e: (e.t_s, e.on))
        kw: dict = {"chords": [(t0, t1, ms)]} if len(ms) > 1 else {}
        if job.get("string") is not None:  # a note alone: its chord's string and position
            kw.update(only_string=job["string"], position=job["position"])
        ctl, plan = ce.perform_plan(events, t1 + 0.4, seed=job["seed"], **kw)
        with ce.playing():
            places = player.chord_places(ms, 1) if len(ms) > 1 else [plan.notes[0][2]]
        out = ce.simulate(ctl)
        fs = en.FS_SIM
        a, b = int((t0 + 0.3) * fs), int((t1 - 0.05) * fs)
        vb = float(np.median(np.abs(ctl.bow_v_m_s[a:b])))
        sgn = np.sign(ctl.bow_v_m_s[a:b])
        x = out["radiated"]
        res: dict = {"notes": job["notes"], "voices": []}
        for m, p in zip(ms, places, strict=True):
            f_nom = 440 * 2 ** ((m - 69) / 12)
            seg = out["slip"][a:b, p.string]
            nfft = 1 << 20
            sp = np.abs(np.fft.rfft((seg - seg.mean()) * np.hanning(seg.size), nfft))
            f = np.fft.rfftfreq(nfft, 1 / fs)
            w = (f > f_nom * 0.97) & (f < f_nom * 1.03)
            f0 = float(f[w][np.argmax(sp[w])])
            sos = signal.butter(4, [0.97 * f0, 1.03 * f0], "bandpass", fs=fs, output="sos")
            lvl = 10 * np.log10(np.mean(signal.sosfiltfilt(sos, x)[a:b] ** 2) + 1e-30)
            # the string's own fundamental (its slip velocity in the band), to tell its motion's
            # level from its radiation's
            own = 10 * np.log10(np.mean(signal.sosfiltfilt(sos, seg) ** 2) + 1e-30)
            i_on = voice_onset(ctl.bow_force_n[:, p.string], int(t0 * fs), a, b)
            i_hi = int(t1 * fs)
            sgn_all = np.sign(ctl.bow_v_m_s[i_on:i_hi] + 1e-12)
            res["voices"].append(
                {
                    "midi": m,
                    "string": "CGDA"[p.string],
                    "finger": p.finger,
                    "f0_hz": round(f0, 3),
                    "motion": ce.classify_motion(out["slip"][a:b, p.string] * sgn, f0, vb, fs),
                    "level_db": round(float(lvl), 2),
                    "string_db": round(float(own), 2),
                    "force_n": round(float(np.median(ctl.bow_force_n[a:b, p.string])), 4),
                    "settle_s": settle_time(
                        out["slip"][i_on:i_hi, p.string] * sgn_all,
                        f0,
                        ctl.bow_v_m_s[i_on:i_hi],
                        fs,
                    ),
                }
            )
        if len(ms) > 1:
            v = res["voices"]
            iv = ms[-1] - ms[0]
            res["interval_cents"] = round(1200 * float(np.log2(v[-1]["f0_hz"] / v[0]["f0_hz"])), 2)
            res["just_cents"] = round(100 * iv + player.JUST_CENTS[iv % 12], 2)
            res["places"] = [(q.string, q.finger, q.offset, q.position) for q in places]
        res["_wav"] = ce.to_wav(x, 48_000).astype(np.float32)
        return res
    finally:
        ce.PROFILE.clear()
        ce.PROFILE.update(saved)


def held(args) -> None:
    import soundfile as sf

    from tutti.strings.viola import viola as ce
    from tutti.strings.violin import playback as pb
    from tutti.strings.violin import player, score

    out = OUT
    out.mkdir(parents=True, exist_ok=True)
    base = {"settings": args.set, "seed": args.seed, "vel": args.vel}
    jobs = []
    for lo, hi in PAIRS:
        with ce.playing():
            ps = player.chord_places((score.midi(lo), score.midi(hi)), 1)
        jobs.append({**base, "notes": (lo, hi)})
        for n, p in zip((lo, hi), ps, strict=True):
            jobs.append({**base, "notes": (n,), "string": p.string, "position": p.position})
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    with ProcessPoolExecutor(args.workers) as ex:
        rows = list(ex.map(_run, jobs))
    name = args.name or "held"
    (out / name).mkdir(exist_ok=True)
    for r in rows:
        wav = r.pop("_wav")
        if len(r["notes"]) > 1:
            fn = "_".join(n.replace("#", "s") for n in r["notes"]) + ".wav"
            sf.write(out / name / fn, wav / pb.FULL_SCALE_PA, 48_000, subtype="FLOAT")
    summary = []
    for k in range(len(PAIRS)):
        d, s1, s2 = rows[3 * k], rows[3 * k + 1], rows[3 * k + 2]
        row = {
            "pair": "/".join(d["notes"]),
            "motions": [v["motion"] for v in d["voices"]],
            "alone": [s1["voices"][0]["motion"], s2["voices"][0]["motion"]],
            "fingers": [(v["string"], v["finger"]) for v in d["voices"]],
            "interval_cents": d["interval_cents"],
            "just_cents": d["just_cents"],
            "level_re_alone_db": [
                round(d["voices"][0]["level_db"] - s1["voices"][0]["level_db"], 2),
                round(d["voices"][1]["level_db"] - s2["voices"][0]["level_db"], 2),
            ],
            "string_re_alone_db": [
                round(d["voices"][0]["string_db"] - s1["voices"][0]["string_db"], 2),
                round(d["voices"][1]["string_db"] - s2["voices"][0]["string_db"], 2),
            ],
            "force_n": [v["force_n"] for v in d["voices"]],
            "force_re_alone": [
                round(d["voices"][0]["force_n"] / max(s1["voices"][0]["force_n"], 1e-9), 3),
                round(d["voices"][1]["force_n"] / max(s2["voices"][0]["force_n"], 1e-9), 3),
            ],
            "settle_s": [v["settle_s"] for v in d["voices"]],
            "settle_alone_s": [s1["voices"][0]["settle_s"], s2["voices"][0]["settle_s"]],
        }
        summary.append(row)
        print(
            f"{row['pair']:8s} {row['fingers']} {row['motions']} (alone {row['alone']}) "
            f"interval {row['interval_cents']} (pure {row['just_cents']}) "
            f"level re alone {row['level_re_alone_db']} (string {row['string_re_alone_db']}) "
            f"force {row['force_n']} "
            f"x {row['force_re_alone']} settle {row['settle_s']} (alone {row['settle_alone_s']})"
        )
    hm = float(np.mean([m == "helmholtz" for r in summary for m in r["motions"]]))
    ha = float(np.mean([m == "helmholtz" for r in summary for m in r["alone"]]))
    print("Helmholtz share of the voices:", round(hm, 3), "(the notes alone:", round(ha, 3), ")")
    (out / f"{name}.json").write_text(
        json.dumps(
            {
                "set": args.set,
                "helmholtz_voices": hm,
                "helmholtz_alone": ha,
                "summary": summary,
                "rows": rows,
            },  # fmt: skip
            indent=1,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("held",))
    ap.add_argument("--set", nargs="*", default=[])
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--vel", type=float, default=0.5)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--name", default=None)
    args = ap.parse_args()
    held(args)


if __name__ == "__main__":
    main()
