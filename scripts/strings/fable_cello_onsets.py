"""The notes' starts in the Bach (docs/fable/CELLO_TONE_FABLE.md "The notes' starts"): each note's
time to Helmholtz (cello_listen's measure: six slips in a row a period apart within 10 %, from the
note's start) in bars 1-4 of BWV 1007's Prelude (64 sixteenths of 0.227 s, a half bar slurred per
stroke), for the body as it is (fable_cello_probe's "v0") or corrected ("v2": the wolf at ZW14's
level, a 4.5 g bridge top, no eliminator, its radiation refitted) and for the bowing:

    now        the defaults: the rosin's grain x 0.25, the bow at 43 mm at mf (``BOW_PLACE`` 0.6)
    rosin1     the grain back at the violin's fit (x 1)
    place1     the bow back at W18's 72 mm at mf (the force with it)
    both       rosin x 1 and 72 mm (session 5's bowing, with session 6's force following the stop)
    w18        both, and W18's small lean on the low strings (force ~ Z0 ** 0.25)

Values are set on the modules in this process only. One body per process (``apply`` isn't undone).

    export OPENBLAS_NUM_THREADS=1 PYTHONPATH=.
    .venv/Scripts/python.exe scripts/strings/fable_cello_onsets.py v0 \
        [--seeds 7 8] [--wav COND ...]

-> cache/strings/cello/fable/onsets_<variant>.json; with --wav, the take's sound as
cache/strings/cello/fable/bach_<variant>_<cond>.npy (48 kHz, seed 7)
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
CACHE = ROOT / "cache" / "strings" / "cello" / "fable"
# cond -> (the rosin's grain x the violin's, the bow's place, the force's power on Z0 or None)
CONDS = {
    "now": (0.25, 0.6, None),
    "rosin1": (1.0, 0.6, None),
    "place1": (0.25, 1.0, None),
    "both": (1.0, 1.0, None),
    "w18": (1.0, 1.0, (0.25, 0.25)),
}
# probes on "both": cond -> (what, factor or value)
EXTRA = {
    "both_acc05": ("accel", 0.5),
    "both_acc2": ("accel", 2.0),
    "both_cross035": ("cross", 0.35),
    "both_cross07": ("cross", 0.7),
    "both_force15": ("force", 1.5),
    # W18's cellist: 72 mm, and her mean forces (C 1.8, G 1.9, D 1.7, A 1.6 N; W18 sec. 7.1.2):
    # the lean Z0 ** 0.25 and the map's force x 1.9 give G 2.0, D 1.7, A 1.6 N in the Bach
    "w18f": ("w18f", 1.9),
    # ... and the bow not slowed at a slurred crossing (``CROSS_SPEED`` 1, the violinist's; the
    # cello's 0.5 was fitted to the model's own catch time under the "g04" law)
    "w18f_cross1": ("w18f", 1.9, 1.0),
    "w18f_cross075": ("w18f", 1.9, 0.75),
    "w18f13_cross1": ("w18f", 1.9 * 1.3, 1.0),
    # inside the range the user picked by ear on one string (one_string/: 1.0-1.7 N at
    # 15-45 cm/s, 72 mm): the same small lean, the map's force x 1.3 (G 1.4, D 1.2, A 1.1 N) or
    # x 1.5 (G 1.6, D 1.35, A 1.25 N), the crossings' bow at 0.5 (15 cm/s) or 0.75 (22 cm/s)
    "in13": ("w18f", 1.3),
    "in15": ("w18f", 1.5),
    "in13_cross075": ("w18f", 1.3, 0.75),
    "in15_cross075": ("w18f", 1.5, 0.75),
    # ... and the bow change's acceleration (``player.CHANGE_ACCEL`` 7.6 m/s^2, the CNSM Test
    # Violinist's median, used on the cello as it is): the fourth field, m/s^2
    "in13_chg4": ("w18f", 1.3, 0.5, 4.0),
    "in13_chg2": ("w18f", 1.3, 0.5, 2.0),
    "in13_chg1": ("w18f", 1.3, 0.5, 1.0),
    "in15_chg2": ("w18f", 1.5, 0.5, 2.0),
    "in13_chg1_cross075": ("w18f", 1.3, 0.75, 1.0),
    # the bow not slowed at crossings at all (the user heard the first bar so as the best)
    "in13_cross1": ("w18f", 1.3, 1.0),
    "in13_cross1_chg2": ("w18f", 1.3, 1.0, 2.0),
    "in10_cross1": ("w18f", 1.0, 1.0),
    # the defaults (43 mm, the rosin's grain x 0.25, the default force map) with only the bow
    # not slowed at crossings
    "now_cross1": ("", 1.0, 1.0),
    # the cellist's bowing (in13_cross1) with the rosin's grain left at the default x 0.25
    "p1_in13_cross1": ("w18f", 1.3, 1.0),
    # ... and when the bow tilts to the new string (``player.CROSS_LEAD_S`` 0.11 of ``CROSS_S``
    # 0.22: the crossing centred on the note's onset, so at a bow change the new string takes the
    # bow before it has turned): the fifth field, s (0: the tilt starts at the onset)
    "in13_lead055": ("w18f", 1.3, 0.5, 7.6, 0.055),
    "in13_lead0": ("w18f", 1.3, 0.5, 7.6, 0.0),
    "in13_chg2_lead0": ("w18f", 1.3, 0.5, 2.0, 0.0),
}
ACCEPT_S = 0.05  # Guettler's acceptance for an attack (CELLO_PLAN.md, "The acceleration ...")


def one(cond: str, seed: int, keep: Path | None = None, take: str = "bach_1007") -> dict:
    import cello_listen as cl
    import cello_texture_ab as ab

    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en

    if cond == "defaults":  # the module's defaults as they are: nothing set
        what, k, cross = "", 1.0, []
    else:
        base = cond if cond in CONDS else "now" if cond.startswith("now_") else "both"
        if cond.startswith("p1_"):  # 72 mm with the rosin's grain kept at x 0.25
            base = "place1"
        rosin, place, zp = CONDS[base]
        ab.configure(ce.STOP_FORCE_POWER, rosin, place)
        ce.FORCE_Z_POWER = BASE_Z if zp is None else zp
        what, k, *cross = EXTRA.get(cond, ("", 1.0))
    if cross:
        ce.PROFILE["CROSS_SPEED"] = cross[0]
    if len(cross) > 1:  # ``cello.playing`` sets every key of the profile on the player
        ce.PROFILE["CHANGE_ACCEL"] = cross[1]
    if len(cross) > 2:
        ce.PROFILE["CROSS_LEAD_S"] = cross[2]
    if what == "accel":
        ce.PROFILE["ATTACK_ACCEL"] = tuple((v, acc * k) for v, acc in ce.PROFILE["ATTACK_ACCEL"])
    if what == "cross":
        ce.PROFILE["CROSS_SPEED"] = k
    if what == "w18f":
        ce.FORCE_Z_POWER = (0.25, 0.25)
    if what in ("force", "w18f"):
        for holder, key in ((ce.PROFILE, "DYNAMICS_POINTS"),):
            holder[key] = tuple((v, s, f * k, x) for v, s, f, x in holder[key])
        ce.DYNAMICS_POINTS = tuple((v, s, f * k, x) for v, s, f, x in ce.DYNAMICS_POINTS)
    ev, seconds, kw = cl.takes()[take]
    kw = dict(kw)
    vib = kw.pop("vibrato", True)
    ctl, plan = ce.perform_plan(ev, seconds, seed=seed, natural=True, vibrato=vib, **kw)
    out = ce.simulate(ctl)
    fs = en.FS_SIM
    times = [nt[0] for nt in plan.notes] + [seconds]
    rows = []
    for k, (t, midi, p, leg) in enumerate(plan.notes):
        t1 = min(times[k + 1], t + 1.5)
        f0 = 440 * 2 ** ((midi - 69) / 12)
        i0, i1 = int(t * fs), int(t1 * fs)
        vb0 = float(np.median(np.abs(ctl.bow_v_m_s[i0:i1])))
        st = ce.slip_starts(out["slip"][i0:i1, p.string] * np.sign(ctl.bow_v_m_s[i0:i1]), vb0)
        ok = np.abs(np.diff(st) / (fs / f0) - 1) < 0.1 if st.size > 7 else np.zeros(0, bool)
        first = next((i for i in range(ok.size - 5) if ok[i : i + 6].all()), None)
        on = st[first] / fs if first is not None else None
        # the slips per period before it settles: > 1 the bow skids (too little force for the
        # speed), < 1 it sticks (too much)
        end = (t1 - t) if on is None else on
        per = float(np.sum(st < end * fs) / max(end * f0, 1e-9)) if end > 1.5 / f0 else float("nan")
        prev = plan.notes[k - 1][2].string if k else None
        # once settled (cello_listen's window): the motion, and the pitch against the note's
        a, b = int((t + min(0.12, 0.4 * (t1 - t))) * fs), i1
        dv = out["slip"][a:b, p.string] * np.sign(ctl.bow_v_m_s[a:b])
        motion = ce.classify_motion(dv, f0, float(np.median(np.abs(ctl.bow_v_m_s[a:b]))), fs)
        sl = ce.slip_starts(dv, float(np.median(np.abs(ctl.bow_v_m_s[a:b]))))
        cents = (
            1200 * float(np.log2(fs / np.median(np.diff(sl)) / f0)) if sl.size > 4 else float("nan")
        )
        rows.append({
            "t": round(t, 3), "midi": midi, "string": p.string, "len_s": round(t1 - t, 3),
            "onset_s": None if on is None else round(float(on), 3),
            "slips_per_period_before": None if not np.isfinite(per) else round(per, 2),
            "kind": "first" if k == 0 else "same" if prev == p.string else "crossing",
            "motion": motion, "cents": None if not np.isfinite(cents) else round(cents, 1),
            "legato": bool(leg),
            "force_n": round(float(np.median(ctl.bow_force_n[i0:i1, p.string])), 2),
            "speed_m_s": round(vb0, 3),
            "x_mm": round(1e3 * float(np.median(ctl.bow_x_m[i0:i1])), 1),
        })  # fmt: skip
    if keep is not None:
        np.save(keep, ce.to_wav(out["radiated"], 48000).astype(np.float32))
    return {"cond": cond, "seed": seed, "notes": rows}


def stats(runs: list[dict]) -> dict:
    notes = [n for r in runs for n in r["notes"]]
    on = np.array([n["len_s"] if n["onset_s"] is None else n["onset_s"] for n in notes])
    ln = np.array([n["len_s"] for n in notes])
    never = np.array([n["onset_s"] is None for n in notes])
    spp = np.array(
        [
            np.nan if n["slips_per_period_before"] is None else n["slips_per_period_before"]
            for n in notes
        ]
    )
    late = on > ACCEPT_S
    turn = [n for i, n in enumerate(notes) if i % 8 == 0 and n["kind"] != "first"]
    turn_held = sum(n.get("motion") == "helmholtz" for n in turn)
    out = {
        "notes": len(notes),
        "stroke_starts_settled": f"{sum(n['onset_s'] is not None for n in turn)}/{len(turn)}",
        "stroke_starts_helmholtz_after": f"{turn_held}/{len(turn)}",
        "median_s": round(float(np.median(on)), 3),
        "p75_s": round(float(np.percentile(on, 75)), 3),
        "within_50ms_pct": round(100 * float(np.mean(~late)), 0),
        "never_pct": round(100 * float(np.mean(never)), 0),
        "unsettled_time_pct": round(100 * float(on.sum() / ln.sum()), 0),
        "late_skid_pct": round(100 * float(np.mean(late & (spp > 1.25))), 0),
        "late_stick_pct": round(100 * float(np.mean(late & (spp < 0.8))), 0),
        "helmholtz_after_pct": round(
            100 * float(np.mean([n.get("motion") == "helmholtz" for n in notes])), 0
        ),
        "cents_median": round(
            float(np.nanmedian([np.nan if n.get("cents") is None else n["cents"] for n in notes])),
            1,
        ),
        "cents_p10": round(
            float(
                np.nanpercentile(
                    [np.nan if n.get("cents") is None else n["cents"] for n in notes], 10
                )
            ),
            1,
        ),
        "force_n_by_string": [
            round(
                float(np.median([n["force_n"] for n in notes if n["string"] == s] or [np.nan])), 2
            )
            for s in range(4)
        ],
        "speed_m_s": round(float(np.median([n["speed_m_s"] for n in notes])), 3),
    }
    for s in range(4):
        v = [
            n["len_s"] if n["onset_s"] is None else n["onset_s"] for n in notes if n["string"] == s
        ]
        out[f"median_s_{'CGDA'[s]}"] = round(float(np.median(v)), 3) if v else None
    return out


def main() -> None:
    global BASE_Z
    ap = argparse.ArgumentParser()
    ap.add_argument("variant", choices=("v0", "v1", "v2"))
    ap.add_argument("--seeds", nargs="+", type=int, default=[7, 8])
    ap.add_argument(
        "--conds", nargs="+", default=list(CONDS), help=f"also {list(EXTRA)}, 'defaults'"
    )
    ap.add_argument("--wav", nargs="*", default=[])
    ap.add_argument("--redo", action="store_true", help="render again the conditions named")
    ap.add_argument("--law", default="", help="the thermal friction law (cello.THERMAL_LAW)")
    ap.add_argument("--take", default="bach_1007", help="a take of cello_listen.takes()")
    a = ap.parse_args()
    import fable_cello_probe as pr

    from tutti.strings.violin import cello as ce

    print(json.dumps(pr.apply(a.variant)))
    BASE_Z = ce.FORCE_Z_POWER
    tag = a.variant
    if a.law:
        ce.THERMAL_LAW = a.law
        tag = f"{a.variant}_{a.law}"
    stem = "bach" if a.take == "bach_1007" else a.take
    path = CACHE / (f"onsets_{tag}.json" if stem == "bach" else f"onsets_{tag}_{stem}.json")
    have = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for cond in a.conds:
        for seed in a.seeds:
            key = f"{cond}:{seed}"
            keep = (
                CACHE / f"{stem}_{tag}_{cond}.npy" if cond in a.wav and seed == a.seeds[0] else None
            )
            if key in have and (keep is None or keep.exists()) and not a.redo:
                continue
            t0 = time.time()
            have[key] = one(cond, seed, keep, a.take)
            path.write_text(json.dumps(have), encoding="utf-8", newline="\n")
            print(f"{key}: {time.time() - t0:.0f} s", flush=True)
    for cond in a.conds:
        runs = [have[f"{cond}:{s}"] for s in a.seeds if f"{cond}:{s}" in have]
        print(f"{tag} {cond:7s}", json.dumps(stats(runs)))


BASE_Z = (1.25, 0.85)

if __name__ == "__main__":
    main()
