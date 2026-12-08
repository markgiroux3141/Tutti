"""The Bach's second note (docs/fable/CELLO_TONE_FABLE.md "The second note"): the open D reached by
a slurred crossing from the open G. The user heard it as the worst note of every take. The string
slips twice a period for the note's first third: the octave above, then the pitch drops.

The Bach's first bar (G2 D3 B3 A3 B3 D3 B3 D3 twice, a half bar slurred per stroke, sixteenths of
0.227 s, mf, seed 7), on fable_cello_probe's body ``variant``, from the bowing inside the range the
user picked by ear (72 mm, the rosin's grain x 1, the lean force map x 1.3: G 1.4, D 1.2, A 1.1 N),
one thing changed at a time. Nothing in the package is edited: the player's constants are set in
``cello.PROFILE`` at runtime (``cello.playing`` sets every key of the profile on the player).

Per condition, for the two open Ds reached from the G (notes 2 and 10): the time to Helmholtz (six
slips in a row a period apart), the time spent slipping twice a period or more (intervals under
0.75 period), the pitch once settled; and how many of the bar's 16 notes settle within 50 ms.

    export OPENBLAS_NUM_THREADS=1 PYTHONPATH=.
    .venv/Scripts/python.exe scripts/strings/fable_cello_note2.py v2 \
        [--conds NAME ...] [--wav NAME ...]

-> cache/strings/cello/fable/note2_<variant>.json;
   --wav: reports/strings/cello/fable/note2/<name>.wav
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
CACHE = ROOT / "cache" / "strings" / "cello" / "fable"
OUT = ROOT / "reports" / "strings" / "cello" / "fable" / "note2"
S16 = 60 / 66 / 4  # cello_listen's bach_1007: quarter = 66
BAR = (43, 50, 59, 57, 59, 50, 59, 50)
BASE = {"force": 1.3, "law": "g04", "rosin": 1.0, "points": 4}
# cond -> what differs from BASE; the capitals are ``player``'s constants (``cello.PROFILE``)
CONDS = {
    "base": {},
    "force08": {"force": 0.8},
    "force10": {"force": 1.0},
    "force17": {"force": 1.7},
    "force22": {"force": 2.2},
    # the bow's speed at a slurred crossing, of the note's (0.28 m/s): the cello's 0.5 is fitted
    "speed025": {"CROSS_SPEED": 0.25},
    "speed035": {"CROSS_SPEED": 0.35},
    "speed075": {"CROSS_SPEED": 0.75},
    "speed1": {"CROSS_SPEED": 1.0},
    # the force through the crossing, of the note's (1: none; "the force and speed: none" measured)
    "press06": {"CROSS_FORCE": 0.6},
    "press15": {"CROSS_FORCE": 1.5},
    "press2": {"CROSS_FORCE": 2.0},
    "press3": {"CROSS_FORCE": 3.0},
    # the tilt's time (0.22 s, the motion capture's; the lead half of it)
    "tilt006": {"CROSS_S": 0.06, "CROSS_LEAD_S": 0.03},
    "tilt012": {"CROSS_S": 0.12, "CROSS_LEAD_S": 0.06},
    "ease003": {"CROSS_EASE_S": 0.03},
    "ease012": {"CROSS_EASE_S": 0.12},
    "s08": {"law": "w03_s08"},
    "s08_force17": {"law": "w03_s08", "force": 1.7},
    "rosin025": {"rosin": 0.25},
    "point1": {"points": 1},
    # two at once
    "speed035_press2": {"CROSS_SPEED": 0.35, "CROSS_FORCE": 2.0},
    "speed025_press2": {"CROSS_SPEED": 0.25, "CROSS_FORCE": 2.0},
    "speed075_press2": {"CROSS_SPEED": 0.75, "CROSS_FORCE": 2.0},
    "speed1_press2": {"CROSS_SPEED": 1.0, "CROSS_FORCE": 2.0},
    "speed1_press3": {"CROSS_SPEED": 1.0, "CROSS_FORCE": 3.0},
    "w03": {"law": "w03"},
    # the body under the string: modes made 30 x heavier at the bridge (-30 dB of mobility), to
    # see which of them holds the landing back. "all": every mode (the bridge's rocking kept)
    "body_all": {"heavy": "all"},
    "body_signature": {"heavy": ("A0", "B1-", "P200", "P209", "B1+")},
    "body_a0": {"heavy": ("A0",)},
    "body_wolf": {"heavy": ("B1-",)},
    "body_stat": {"heavy": "stat"},
    "body_all_force10": {"heavy": "all", "force": 1.0},
    "body_all_force08": {"heavy": "all", "force": 0.8},
    "body_all_force17": {"heavy": "all", "force": 1.7},
    "body_all_speed1": {"heavy": "all", "CROSS_SPEED": 1.0},
    # the contact: the plain friction curve in place of the thermal model (``cello.BOW`` "ribbon":
    # S08's hyperbola, 0.8 -> 0.4, the ribbon kept), and the thermal law's numbers
    # (``thermal.G04_FLOOR`` 0.1, ``W03_FALL_K`` 40 K, ``cello.THERMAL_FORCE_N`` 1.7 N)
    "curve": {"bow": "ribbon"},
    "curve_force08": {"bow": "ribbon", "force": 0.8},
    "curve_force17": {"bow": "ribbon", "force": 1.7},
    "curve_speed1": {"bow": "ribbon", "CROSS_SPEED": 1.0},
    "floor02": {"floor": 0.2},
    "fall20": {"fall": 20.0},
    "fall80": {"fall": 80.0},
    "contact04": {"contact": 0.4},
    "contact6": {"contact": 6.0},
    # the strings' torsion (``cello.TORSION_ON``, off: M16's speed ratios and Q 34)
    "torsion": {"torsion": True},
    "torsion_force08": {"torsion": True, "force": 0.8},
    "torsion_force10": {"torsion": True, "force": 1.0},
    "torsion_force17": {"torsion": True, "force": 1.7},
    "torsion_speed075": {"torsion": True, "CROSS_SPEED": 0.75},
    "torsion_speed1": {"torsion": True, "CROSS_SPEED": 1.0},
    "torsion_s08": {"torsion": True, "law": "w03_s08"},
}
HEAVY = 30.0
_BODY0 = []


def one(cond: str, keep: Path | None = None) -> dict:
    import cello_listen as cl
    import cello_texture_ab as ab

    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en
    from tutti.strings.violin import thermal as th
    from tutti.strings.violin import violin as vn

    c = {**BASE, **CONDS[cond]}
    ab.configure(ce.STOP_FORCE_POWER, c["rosin"], 1.0)  # resets the profile; the bow at 72 mm
    ce.FORCE_Z_POWER = (0.25, 0.25)
    ce.THERMAL_LAW, vn.RIBBON_POINTS = c["law"], c["points"]
    if not _BODY0:
        _BODY0.append(ce.BODY)
    spec, heavy = _BODY0[0], c.get("heavy", ())
    sig = tuple(
        dataclasses.replace(m, mass_kg=m.mass_kg * HEAVY)
        if heavy == "all" or (heavy != "stat" and m.name.split("_")[0] in heavy)
        else m
        for m in spec.signature
    )
    stat = spec.mass_stat_kg * (HEAVY if heavy in ("all", "stat") else 1.0)
    ce.BODY = dataclasses.replace(spec, signature=sig, mass_stat_kg=stat)
    ce.BOW = c.get("bow", "full")
    ce.TORSION_ON = c.get("torsion", False)
    th.G04_FLOOR, th.W03_FALL_K = c.get("floor", 0.1), c.get("fall", 40.0)
    ce.THERMAL_FORCE_N = c.get("contact", 1.7)
    k = c["force"]
    ce.PROFILE["DYNAMICS_POINTS"] = tuple(
        (v, s, f * k, x) for v, s, f, x in ce.PROFILE["DYNAMICS_POINTS"]
    )
    ce.DYNAMICS_POINTS = tuple((v, s, f * k, x) for v, s, f, x in ce.DYNAMICS_POINTS)
    for key, val in c.items():
        if key.isupper():
            ce.PROFILE[key] = val
    ev, seconds = cl._seq([(m, S16) for m in BAR * 2], legato=True)
    strokes = [(0.2 + j * 8 * S16, 0.2 + (j + 1) * 8 * S16) for j in range(2)]
    ctl, plan = ce.perform_plan(ev, seconds, seed=7, natural=True, vibrato=True, strokes=strokes)
    out = ce.simulate(ctl)
    fs = en.FS_SIM
    times = [nt[0] for nt in plan.notes] + [0.2 + 16 * S16]
    rows = []
    for j, (t, midi, p, _leg) in enumerate(plan.notes):
        t1 = times[j + 1]
        f0 = 440 * 2 ** ((midi - 69) / 12)
        i0, i1 = int(t * fs), int(t1 * fs)
        sgn = np.sign(ctl.bow_v_m_s[i0:i1])
        vb = float(np.median(np.abs(ctl.bow_v_m_s[i0:i1])))
        st = ce.slip_starts(out["slip"][i0:i1, p.string] * sgn, vb)
        d = np.diff(st) / (fs / f0)
        ok = np.abs(d - 1) < 0.1 if st.size > 7 else np.zeros(0, bool)
        first = next((i for i in range(ok.size - 5) if ok[i : i + 6].all()), None)
        a = int((t + 0.5 * (t1 - t)) * fs)
        dv = out["slip"][a:i1, p.string] * np.sign(ctl.bow_v_m_s[a:i1])
        vb2 = float(np.median(np.abs(ctl.bow_v_m_s[a:i1])))
        sl = ce.slip_starts(dv, vb2)
        rows.append({
            "midi": midi, "string": p.string,
            "onset_s": None if first is None else round(float(st[first] / fs), 3),
            "multi_s": round(float(np.sum(d[d < 0.75]) / f0), 3),
            "motion": ce.classify_motion(dv, f0, vb2, fs),
            "cents": round(1200 * float(np.log2(fs / np.median(np.diff(sl)) / f0)), 1)
            if sl.size > 4
            else None,
            "force_n": round(float(np.median(ctl.bow_force_n[i0:i1, p.string])), 2),
            "force_max_n": round(float(np.max(ctl.bow_force_n[i0:i1, p.string])), 2),
            "speed_m_s": round(vb, 3),
            "speed_at_onset_m_s": round(float(np.abs(ctl.bow_v_m_s[i0])), 3),
        })  # fmt: skip
    if keep is not None:
        np.save(keep, ce.to_wav(out["radiated"], 48000).astype(np.float32))
    return {"cond": cond, "notes": rows}


def line(run: dict) -> str:
    r = run["notes"]
    two = [r[1], r[9]]
    on = ["never" if n["onset_s"] is None else f"{1e3 * n['onset_s']:.0f}" for n in two]
    fast = sum(n["onset_s"] is not None and n["onset_s"] <= 0.05 for n in r)
    helm = sum(n["motion"] == "helmholtz" for n in r)
    cents = [n["cents"] for n in r if n["cents"] is not None and abs(n["cents"]) < 200]
    return (
        f"{run['cond']:16s} D from G: Helmholtz after {on[0]:>5s} / {on[1]:>5s} ms,"
        f" twice a period {1e3 * two[0]['multi_s']:3.0f} / {1e3 * two[1]['multi_s']:3.0f} ms,"
        f" {two[0]['cents']} / {two[1]['cents']} c, {two[0]['force_n']} N (max"
        f" {two[0]['force_max_n']}) at {two[0]['speed_at_onset_m_s']} m/s"
        f" | the bar: {fast}/16 within 50 ms, {helm}/16 Helmholtz after,"
        f" {np.median(cents):+.1f} c"
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("variant", choices=("v0", "v1", "v2"))
    ap.add_argument("--conds", nargs="+", default=list(CONDS))
    ap.add_argument("--wav", nargs="*", default=[])
    ap.add_argument("--redo", action="store_true")
    a = ap.parse_args()
    import cello_tone as ct
    import fable_cello_listen as li
    import fable_cello_probe as pr

    print(json.dumps(pr.apply(a.variant)))
    path = CACHE / f"note2_{a.variant}.json"
    have = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for cond in a.conds:
        keep = CACHE / f"note2_{a.variant}_{cond}.npy" if cond in a.wav else None
        if cond in have and (keep is None or keep.exists()) and not a.redo:
            continue
        t0 = time.time()
        have[cond] = one(cond, keep)
        path.write_text(json.dumps(have), encoding="utf-8", newline="\n")
        print(f"{cond}: {time.time() - t0:.0f} s", flush=True)
    for cond in a.conds:
        print(line(have[cond]))
    if a.wav:
        OUT.mkdir(parents=True, exist_ok=True)
        li.OUT = OUT
        c = json.loads((CACHE / f"{a.variant}_eq.json").read_text(encoding="utf-8"))
        use = (ct.BANDS_HZ > 60) & (ct.BANDS_HZ < 9000)
        for cond in a.wav:
            x = np.load(CACHE / f"note2_{a.variant}_{cond}.npy")
            li.write(cond, li.eq(x, np.asarray(c["hz"])[use], np.asarray(c["db"])[use]))


if __name__ == "__main__":
    main()
