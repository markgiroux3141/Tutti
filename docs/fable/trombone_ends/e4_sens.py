"""Check 4: what the bistable start of G4 is sensitive to.

G4 (second position, the 7th partial) tongued from silence and tongued 50 ms after F4 (first
position, the 6th), the slide moving in the stop, on the linear bore, over the lips' tension
(the opening's resonance over the note, 1.0-1.5) and the breath (x the mf law), for the lips as
they are and for variants of one sourced value each. A variant changes nothing on disk.

    .venv/Scripts/python.exe docs/fable/trombone_ends/e4_sens.py [--only a,b] [--workers 6]

-> e4_sens.json: per variant, breath and tension the partial G4 lands on, from silence and after
F4, and its sound power.
"""

from __future__ import annotations

import argparse
import math
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
from common import FS_SIM, HERE, hz, lab, pitch_cents, save, tb, ts

from tutti.brass import brass

F4, G4 = tb.midi_of("F4"), tb.midi_of("G4")
EXT = {F4: 0.013, G4: 0.0704}  # reports/brass/trombone/notes/positions.json
RYS = [round(1.0 + 0.05 * k, 3) for k in range(11)]
BREATHS = [0.45, 0.7, 1.0, 1.5]
STOP_S = 0.05

# name -> (Lip fields, mass x, mouthpiece cup depth x)
VARIANTS: dict[str, tuple[dict, float, float]] = {
    "base": ({}, 1.0, 1.0),
    # the opening's area at a height on Bromage 2007's trombone F4 (Fig. 4.28(b): 3.5 mm^2 at
    # 1 mm, 5.5 at 1.25 mm) with Boutin's 13 mm width: 13 a^2 / (a + 2.5 mm) -> 3.7, 5.4
    "area_bromage": ({"smooth_m": 2.5e-3}, 1.0, 1.0),
    # the first door's eye (trumpet_lab.LIP_DOOR: 10 a^2 / (a + 1.5 mm) -> 4.0, 5.7) and its
    # swing_open 0.8
    "area_door": ({"smooth_m": 1.5e-3, "width_m": 10e-3, "swing_open": 0.8}, 1.0, 1.0),
    "area_mid": ({"smooth_m": 1.5e-3}, 1.0, 1.0),
    "mass_x1.5": ({}, 1.5, 1.0),
    "mass_x2.5": ({}, 2.5, 1.0),
    "mass_x4": ({}, 4.0, 1.0),
    "q5": ({"q": 5.0}, 1.0, 1.0),
    "q3": ({"q": 3.0}, 1.0, 1.0),
    "qswing2.4": ({"q_swing": 2.4}, 1.0, 1.0),
    "thick2.0": ({"thick_m": 2.0e-3}, 1.0, 1.0),
    "lever1": ({"lever": 1.0}, 1.0, 1.0),
    # the cup 1.5 x as deep (8.5 cm^3): the upper peaks on the measured 88H's (e5_mouthpiece.py)
    "cup8.5": ({}, 1.0, 1.5),
    "cup8.5+area_bromage": ({"smooth_m": 2.5e-3}, 1.0, 1.5),
    "area_bromage+mass_x2.5": ({"smooth_m": 2.5e-3}, 2.5, 1.0),
    "cup8.5+area_bromage+mass_x2.5": ({"smooth_m": 2.5e-3}, 2.5, 1.5),
}

_STATE: dict = {}


def _prep(depth_x: float):
    if _STATE.get("depth") != depth_x:
        if "rad" not in _STATE:
            _STATE["rad"] = lab.rad_for(lab.GEO, "power")
            _STATE["mp"] = tb.MOUTHPIECE_MM
        mp = _STATE["mp"]
        k_t = min(range(len(mp)), key=lambda k: mp[k][1])
        x_t = mp[k_t][0]
        tb.MOUTHPIECE_MM = tuple(
            (x * depth_x, r) if k <= k_t else (x_t * depth_x + (x - x_t), r)
            for k, (x, r) in enumerate(mp)
        )
        ts._PREP.clear()
        _STATE["prep"] = ts.prepare(lab.GEO, _STATE["rad"])
        _STATE["depth"] = depth_x
    return _STATE["prep"]


def _ramp(t, t0, dur, a, b):
    s = np.clip((t - t0) / dur, 0.0, 1.0)
    return a + (b - a) * s


def _min_jerk(s):
    s = np.clip(s, 0.0, 1.0)
    return s * s * s * (10 - 15 * s + 6 * s * s)


def controls(seeded: bool, ry: float, bx: float, mass_x: float, width_m: float, stop_s: float):
    """One G4, or F4 then G4 with a tongue stop of ``stop_s`` between: the breath held behind
    the tongue, the lips, the slide and the embouchure changing inside the stop."""
    t_on = 0.03
    if seeded:
        t_c = t_on + 0.5
        t_r = t_c + stop_s
    else:
        t_c = t_r = t_on
    total = t_r + 0.6
    n = int(total * FS_SIM)
    t = np.arange(n) / FS_SIM
    b2 = bx * lab.breath_mf_pa(G4)
    mu2 = lab.embouchure_of(G4)[1] * mass_x
    if seeded:
        b1 = bx * lab.breath_mf_pa(F4)
        mu1 = lab.embouchure_of(F4)[1] * mass_x
        mid = t_c + 0.5 * stop_s
        mouth = _ramp(t, 0.005, 0.02, 0.0, b1)
        mouth = np.where(t < mid - 0.005, mouth, _ramp(t, mid - 0.005, 0.01, b1, b2))
        tongue = 1.0 - _ramp(t, t_on, 0.004, 0.0, 1.0)
        tongue = np.where(t < t_c, tongue, _ramp(t, t_c, 0.004, 0.0, 1.0))
        tongue = np.where(t < t_r, tongue, 1.0 - _ramp(t, t_r, 0.004, 0.0, 1.0))
        f1, f2 = ry * hz(F4), ry * hz(G4)
        lip_hz = f1 * (f2 / f1) ** _ramp(t, mid - 0.005, 0.01, 0.0, 1.0)
        ext = EXT[F4] + (EXT[G4] - EXT[F4]) * _min_jerk((t - t_c) / stop_s)
        mu = _ramp(t, mid - 0.005, 0.01, mu1, mu2)
    else:
        mouth = _ramp(t, 0.005, 0.02, 0.0, b2)
        tongue = 1.0 - _ramp(t, t_on, 0.004, 0.0, 1.0)
        lip_hz = np.full(n, ry * hz(G4))
        ext = np.full(n, EXT[G4])
        mu = np.full(n, mu2)
    ctl = brass.Controls(mouth, tongue, lip_hz, np.zeros((n, 0)))
    return ctl, ext, (np.full(n, width_m), mu), t_r


def classify(c: float | None) -> str:
    if c is None:
        return "none"
    for name, lo, hi in (("7", -70, 70), ("6", -330, -170), ("8", 150, 280), ("5", -700, -480)):
        if lo <= c <= hi:
            return name
    return "other"


def job(args) -> dict:
    name, seeded, ry, bx, stop_s = args
    kw, mass_x, depth_x = VARIANTS[name]
    prep = _prep(depth_x)
    lip = replace(lab.LIP, **kw)
    ctl, ext, emb, t_r = controls(seeded, ry, bx, mass_x, lip.width_m, stop_s)
    out = ts.simulate(prep, ctl, lip, ext, nl=0.0, embouchure=emb)
    a, b = t_r + 0.3, t_r + 0.58
    c = pitch_cents(out, G4, a, b)
    rad = np.asarray(out["radiated"])[int(a * FS_SIM) : int(b * FS_SIM)]
    lw = 20 * math.log10(max(float(np.std(rad)), 1e-12) / 2e-5) + 14.66
    row = {"variant": name, "seeded": seeded, "ry": ry, "bx": bx, "stop_s": stop_s,
           "cents": c, "lands": classify(c), "lw": round(lw, 1)}  # fmt: skip
    if seeded:
        row["first_cents"] = pitch_cents(out, F4, 0.28, 0.5)
    return row


def summary(rows: list[dict]) -> None:
    by: dict = {}
    for r in rows:
        by.setdefault((r["variant"], r["bx"]), {}).setdefault(r["ry"], {})[r["seeded"]] = r
    print(f"{'variant':30s} {'breath':>6s}  tension 1.00 .. 1.50: from silence / after F4"
          "   (7 = G4)   slot wins  Lw of the slot")  # fmt: skip
    for (name, bx), cells in sorted(
        by.items(), key=lambda kv: (list(VARIANTS).index(kv[0][0]), kv[0][1])
    ):
        sil = "".join(_c(cells.get(ry, {}).get(False)) for ry in RYS)
        sed = "".join(_c(cells.get(ry, {}).get(True)) for ry in RYS)
        slot = [ry for ry in RYS if cells.get(ry, {}).get(False, {}).get("lands") == "7"]
        wins = [ry for ry in slot if cells[ry].get(True, {}).get("lands") == "7"]
        lws = [cells[ry][False]["lw"] for ry in slot]
        lw = f"{min(lws):.0f}-{max(lws):.0f}" if lws else "-"
        print(f"{name:30s} {bx:6.2f}  {sil} / {sed}   {len(wins)} of {len(slot)}   {lw}")


def _c(r) -> str:
    if r is None:
        return "?"
    return {"none": ".", "other": "x"}.get(r["lands"], r["lands"])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=None)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--tag", default="")
    ap.add_argument("--stops", default=None, help="tongue stops (s) for the base lip instead")
    a = ap.parse_args()
    names = a.only.split(",") if a.only else list(VARIANTS)
    if a.stops:
        jobs = [("base", True, ry, bx, float(s)) for s in a.stops.split(",")
                for bx in BREATHS for ry in (1.15, 1.2, 1.25)]  # fmt: skip
    else:
        jobs = [(nm, seeded, ry, bx, STOP_S) for nm in names for bx in BREATHS for ry in RYS
                for seeded in (False, True)]  # fmt: skip
    # one mouthpiece per worker's stretch of jobs: sort by its depth
    jobs.sort(key=lambda j: VARIANTS[j[0]][2])
    with ProcessPoolExecutor(a.workers) as ex:
        rows = list(ex.map(job, jobs, chunksize=4))
    out = HERE / f"e4_sens{a.tag}.json"
    save(out.stem, rows)
    if a.stops:
        for r in sorted(rows, key=lambda r: (r["stop_s"], r["bx"], r["ry"])):
            print(r["stop_s"], r["bx"], r["ry"], r["lands"], r["cents"])
    else:
        summary(rows)


if __name__ == "__main__":
    main()
