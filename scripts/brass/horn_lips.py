"""The horn's own lips (docs/brass/HORN_PLAN.md "The horn's lips"): which lip, inside what was
measured on players, holds the soft upper-middle register steady.

With the trumpet's lip the horn's D sharp 4 to C5 settle, at 0.5-0.63 x the players' mf breath,
into an alternation of 1-2 dB between periods (the lower octave sounding under the note). A
hornist's soft notes do not: Iowa's, C4-F5 at pp and mf, alternate by 0.02 dB at most (``iowa``).

    iowa    the alternation between periods on Iowa's hornist's held notes, by dynamic
    soft    lip variants x the register's notes x soft breaths x tensions on the linear bore
            (the steepening does nothing this soft): where is the note steady and in tune
    show    the variants' table
    grids   named lips (horn_lab.LIPS) over the whole range, from their dynamics grids
            (horn_dynamics.py grid --lip NAME): the notes with a place to play per breath, the
            soft register, the flat 5th resonance, the slide, each note's room, the level
    phase   named lips on the open partials: the lips' opening against the cup's pressure at
            the note's frequency (the measure made on horn players' lips: which way they strike)
    tone    named lips through the player against Iowa's hornist, note by note at pp, mf and
            ff: the tone by band and the low harmonics (each lip needs its dynamics written)
    legato  the Philharmonia hornist's legato and non legato phrases: how far the level dips
            at a join (the size of the breath's dip in a horn's slur)

    uv run python scripts/brass/horn_lips.py STEP [--variants NAME ...] [--workers 14]

-> reports/brass/horn/lips/<step>.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "brass"))

import horn_dynamics as hd  # noqa: E402

from tutti.brass import horn, trumpet_lab  # noqa: E402
from tutti.brass import horn_lab as lab  # noqa: E402
from tutti.brass import lip_soft as ls  # noqa: E402
from tutti.brass.brass import hz  # noqa: E402
from tutti.core import reference as ref  # noqa: E402

OUT = ROOT / "reports" / "brass" / "horn" / "lips"
BASE = trumpet_lab.LIP_WIDE
# The register and the breaths of the fault, and one note over it (x the players' mf pressure).
SOFT_NOTES = ("D#4", "F4", "G4", "A4", "A#4", "C5", "D5")
SOFT_XS = (0.4, 0.5, 0.63, 0.8)
RYS = tuple(round(0.95 + 0.025 * k, 4) for k in range(17))  # 0.95 .. 1.35
TUNE_C = 25.0  # a cell in tune

# One value at a time around the trumpet's lip (``trumpet_lab.LIP_DOOR`` / ``LIP``: every
# value's source there), each inside what was measured on players where a measurement exists:
# - q_swing, the outward resonance's Q: 1.5-2.4 on trombonists' lips (Newton, Campbell &
#   Gilbert, JASA 123, 2008, as trumpet_lab quotes it); the trumpet's 1.7. 2.7 and 3.0 lie
#   past the measured range (kept to see the trend).
# - swing_ratio, the outward resonance over the inward one: theirs 0.47-0.66 of the note; the
#   trumpet's 0.68 of a tension that is 1.0-1.25 x the note (0.68-0.85 of the note), so lower
#   ratios move toward the measured place.
# - q, the inward resonance's Q: theirs 2-5; the trumpet's 4.
# - mu_hz, the lips' mass per area x the note: Adachi & Sato 1996's trumpet lip (678); no horn
#   value was found (provisional: x 0.7 to x 1.4).
# - smooth_m, the eye-shaped opening's h_s: 1.5 mm is Bromage 2007's trombone F4 (LIP_DOOR's),
#   0.75 mm the trumpet's wider eye.
# - width_m, swing_open, lever, the contact, the swept flow, the lip's thickness: the
#   trumpet's values are provisional or fitted there; varied by design.
VARIANTS: dict[str, dict] = {
    "trumpet": {},
    "q_swing 2.0": {"q_swing": 2.0},
    "q_swing 2.2": {"q_swing": 2.2},
    "q_swing 2.4": {"q_swing": 2.4},
    "q_swing 2.7": {"q_swing": 2.7},
    "q_swing 3.0": {"q_swing": 3.0},
    "q_swing 1.5": {"q_swing": 1.5},
    "swing_ratio x0.8": {"swing_ratio": BASE.swing_ratio * 0.8},
    "swing_ratio x0.9": {"swing_ratio": BASE.swing_ratio * 0.9},
    "swing_ratio x1.1": {"swing_ratio": BASE.swing_ratio * 1.1},
    "q 3": {"q": 3.0},
    "q 5": {"q": 5.0},
    "mu x0.7": {"mu_hz": BASE.mu_hz * 0.7},
    "mu x0.85": {"mu_hz": BASE.mu_hz * 0.85},
    "mu x1.2": {"mu_hz": BASE.mu_hz * 1.2},
    "mu x1.4": {"mu_hz": BASE.mu_hz * 1.4},
    "smooth 0.375": {"smooth_m": 0.375e-3},
    "smooth 0.5": {"smooth_m": 0.5e-3},
    "smooth 1.0": {"smooth_m": 1.0e-3},
    "smooth 1.5": {"smooth_m": 1.5e-3},
    "width 8": {"width_m": 8e-3},
    "width 12": {"width_m": 12e-3},
    "swing_open 0.8": {"swing_open": 0.8},
    "swing_open 1.2": {"swing_open": 1.2},
    "lever 0.25": {"lever": 0.25},
    "lever 0.75": {"lever": 0.75},
    "contact_k 3": {"contact_k": 3.0},
    "contact_k 30": {"contact_k": 30.0},
    "contact_q 0.5": {"contact_q": 0.5},
    "contact_q 3": {"contact_q": 3.0},
    "sweep x0.5": {"swing_sweep_m": BASE.swing_sweep_m * 0.5},
    "sweep x1.5": {"swing_sweep_m": BASE.swing_sweep_m * 1.5},
    "thick 1.5": {"thick_m": 1.5e-3},
    "thick 3": {"thick_m": 3e-3},
}
# The second round (names with a comma): around the two single values that cleared the
# register in the first (the lip's thickness, the contact's Q), and each with the other.
VARIANTS.update({
    "round 2, thick 2.5": {"thick_m": 2.5e-3},
    "round 2, thick 3.5": {"thick_m": 3.5e-3},
    "round 2, thick 4": {"thick_m": 4e-3},
    "round 2, contact_q 2": {"contact_q": 2.0},
    "round 2, contact_q 5": {"contact_q": 5.0},
    "thick 2.5, contact_q 2": {"thick_m": 2.5e-3, "contact_q": 2.0},
    "thick 3, contact_q 2": {"thick_m": 3e-3, "contact_q": 2.0},
    "thick 3, q_swing 2.0": {"thick_m": 3e-3, "q_swing": 2.0},
    "thick 3, contact_k 3": {"thick_m": 3e-3, "contact_k": 3.0},
})  # fmt: skip


def lip_of(name: str):
    return replace(BASE, **VARIANTS[name])


def save(name: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(
        json.dumps(obj, indent=1, default=float), encoding="utf-8", newline="\n"
    )


def load(name: str):
    return json.loads((OUT / f"{name}.json").read_text(encoding="utf-8"))


def _cell(args):
    name, m, x, ry = args
    r = lab.held(m, ry, x * lab.breath_mf_pa(m), seconds=1.0, lip=lip_of(name), bands=False)
    keep = {k: r.get(k) for k in ("speaks", "cents", "cyc_sd_db", "alt_db", "rad_db")}
    keep["steady"] = bool(ls.steady(r))
    return name, m, x, ry, keep


def step_soft(names, workers: int) -> None:
    lab.ready(workers=4)
    try:
        res = load("soft")
    except FileNotFoundError:
        res = {}
    notes = [horn.midi_of(n) for n in SOFT_NOTES]
    with ProcessPoolExecutor(workers) as ex:
        for name in names:
            if name in res:
                continue
            jobs = [(name, m, x, ry) for m in notes for x in SOFT_XS for ry in RYS]
            by: dict = {}
            for _n, m, x, ry, r in ex.map(_cell, jobs, chunksize=4):
                by.setdefault(f"{m}|{x}", []).append([ry, r])
            res[name] = {"lip": VARIANTS[name], "cells": by}
            save("soft", res)
            print(row_of(name, res[name]), flush=True)


def summary(cells: dict) -> dict:
    """Per (note, breath): the in-tune tensions, how many are steady, whether two neighbours
    are (a place a path can lie), the least alternation among them and their level."""
    out = {}
    for key, rows in cells.items():
        tune = [(ry, r) for ry, r in rows if r.get("speaks") and abs(r["cents"]) <= TUNE_C]
        st = [ry for ry, r in tune if r["steady"]]
        pair = any(abs(b - a) < 0.03 for a, b in zip(st[:-1], st[1:], strict=True))
        out[key] = {
            "tune": len(tune), "steady": len(st), "pair": pair,
            "alt": min((r["alt_db"] for _ry, r in tune), default=float("nan")),
            "lv": float(np.mean([r["rad_db"] for _ry, r in tune])) if tune else float("nan"),
            "ry": float(np.mean([ry for ry, _r in tune])) if tune else float("nan"),
        }  # fmt: skip
    return out


def row_of(name: str, d: dict, base: dict | None = None) -> str:
    s = summary(d["cells"])
    n = len(s)
    pairs = sum(v["pair"] for v in s.values())
    some = sum(v["steady"] > 0 for v in s.values())
    share = sum(v["steady"] for v in s.values()) / max(sum(v["tune"] for v in s.values()), 1)
    alts = [v["alt"] for v in s.values() if np.isfinite(v["alt"])]
    txt = (f"{name:34s} a path {pairs:2d}/{n}, any steady {some:2d}/{n}, steady share "
           f"{100 * share:3.0f} %, least alternation worst {max(alts, default=float('nan')):4.2f} "
           f"dB, tension {np.nanmean([v['ry'] for v in s.values()]):5.3f}")  # fmt: skip
    if base is not None:
        b = summary(base["cells"])
        dl = [s[k]["lv"] - b[k]["lv"] for k in s if np.isfinite(s[k]["lv"] + b[k]["lv"])]
        txt += f", level {np.mean(dl):+4.1f} dB" if dl else ""
    return txt


def step_show(names) -> None:
    res = load("soft")
    base = res.get("trumpet")
    print(f"{len(SOFT_NOTES)} notes {SOFT_NOTES} x breaths {SOFT_XS} x mf; in tune: within "
          f"{TUNE_C:.0f} c; a path: two neighbouring tensions steady and in tune")  # fmt: skip
    for name in names:
        if name in res:
            print(row_of(name, res[name], base), flush=True)


def show_cells(name: str) -> None:
    """One variant's cells: per note and breath the in-tune tensions' alternation."""
    d = load("soft")[name]
    for key, rows in d["cells"].items():
        m, x = key.split("|")
        txt = " ".join(
            "    ." if not r.get("speaks") else
            f"{r['alt_db']:5.2f}" if abs(r["cents"]) <= TUNE_C else f"{r['cents']:+5.0f}"
            for _ry, r in rows)  # fmt: skip
        print(f"{horn.name_of(int(m)):4s} {x:>4s}: {txt}")


def place(by: dict, x: float, tune_c: float) -> bool:
    """Two neighbouring tensions steady and within ``tune_c`` at a breath."""
    ok = [bool(by[str(ry)][str(x)]["steady"]) and abs(by[str(ry)][str(x)]["cents"]) <= tune_c
          for ry in hd.RYS]  # fmt: skip
    return any(a and b for a, b in zip(ok[:-1], ok[1:], strict=True))


def step_grids(hand: str, names) -> None:
    soft = [horn.midi_of(n) for n in ("D#4", "E4", "F4", "F#4", "G4", "G#4", "A4", "A#4", "B4",
                                      "C5")]  # fmt: skip
    flat = [horn.midi_of(n) for n in ("B3", "C4", "C#4", "D4")]
    res = {}
    for name in names:
        lab.use_lip(name)
        g = hd.load(f"grid_{hand}")
        grid, xs = g["notes"], tuple(g["xs"])
        hd.XS = xs
        notes = sorted(int(m) for m in grid)
        per_x = [sum(place(grid[str(m)], x, hd.TUNE_C) for m in notes) for x in xs]
        whole = [m for m in notes if all(place(grid[str(m)], x, hd.TUNE_C) for x in xs
                                         if 0.5 <= x <= 2.0)]  # fmt: skip
        soft_n = sum(place(grid[str(m)], x, TUNE_C) for m in soft for x in (0.4, 0.5, 0.63, 0.8))
        best = {}
        for m in flat:  # the highest pitch a steady cell reaches at the mf breath
            c = [grid[str(m)][str(ry)]["1.0"]["cents"] for ry in hd.RYS
                 if grid[str(m)][str(ry)]["1.0"]["steady"]]  # fmt: skip
            best[horn.name_of(m)] = max(c) if c else None
        mids, rooms, lvs, rys = [], [], {}, []
        for m in notes:
            by = grid[str(m)]
            ok = [by[str(ry)]["1.0"]["cents"] for ry in hd.RYS
                  if by[str(ry)]["1.0"]["steady"]]  # fmt: skip
            if ok and horn.CHART[m][1] in (4, 6, 8):
                mids.append(ok[len(ok) // 2])  # the band's middle (horn_notes.slide)
            path = hd.pick_path(by)
            row = next((r for r in path if r is not None and r["x"] == 1.0), None)
            if row is None:
                continue
            rooms.append(hd.room_of(by, row))
            rys.append(row["ratio"])
            k = int(np.argmin([abs(ry - row["ratio"]) for ry in hd.RYS]))
            lvs[m] = by[str(hd.RYS[k])]["1.0"]["rad_db"]
        res[name] = {"per_x": per_x, "whole": len(whole), "soft": soft_n, "flat": best,
                     "slide_c": float(np.mean(mids)), "room": rooms, "lv": lvs,
                     "tension": float(np.median(rys)), "notes": len(notes),
                     "missing": [horn.name_of(m) for m in notes if m not in whole]}  # fmt: skip
    base = res[names[0]]
    print(f"{hand} hand, the linear bore; breaths x mf: {xs}")
    for name, r in res.items():
        dl = [r["lv"][m] - base["lv"][m] for m in r["lv"] if m in base["lv"]]
        print(f"== {name}")
        print(
            f"  notes with a place to play (two neighbouring tensions steady, within "
            f"{hd.TUNE_C:.0f} c) per breath, of {r['notes']}: {r['per_x']}"
        )
        print(
            f"  at every breath from 0.5 to 2 x mf: {r['whole']} of {r['notes']}; without: "
            f"{r['missing']}"
        )
        print(
            f"  the soft register (D#4-C5 at 0.4-0.8 x, within {TUNE_C:.0f} c): {r['soft']} of 40"
        )
        print(f"  the 5th resonance's notes, the highest steady pitch at mf: {r['flat']}")
        print(
            f"  band middles on resonances 4, 6, 8 at mf: {r['slide_c']:+.1f} c (the slide: "
            "1.17 c a mm)"
        )
        print(
            f"  room over the path at mf: median {np.median(r['room']):.0f} c, under 30 c: "
            f"{sum(v < 30 for v in r['room'])} notes; the tension at mf: median "
            f"{r['tension']:.3f}; the level at mf re {names[0]}: {np.mean(dl):+.1f} dB "
            f"({min(dl):+.1f} to {max(dl):+.1f})",
            flush=True,
        )
    lab.use_lip(None)


PHASE_OPEN = {2: "A#2", 3: "F3", 4: "A#3", 5: "D4", 6: "F4", 8: "A#4", 9: "C5", 10: "D5"}
PHASE_XS = (0.5, 1.0)


def _phase_job(args):
    from tutti.brass.brass import FS_SIM

    name, m, ry, x = args
    lab.use_lip(name)
    r = lab.held(m, ry, x * lab.breath_mf_pa(m), seconds=1.0, bands=False, keep=True)
    out = r.pop("out")
    res = {"cents": r.get("cents"), "steady": bool(ls.steady(r))}
    if r.get("speaks"):
        f0 = hz(m) * 2 ** (r["cents"] / 1200)
        a = int(0.5 * FS_SIM)
        e = np.exp(-2j * np.pi * f0 * np.arange(a, out["h"].size) / FS_SIM)
        h, cup = out["h"][a:], out["mouthpiece"][a:]
        res["phase_deg"] = float(np.degrees(np.angle(
            np.sum((h - h.mean()) * e) / np.sum((cup - cup.mean()) * e))))  # fmt: skip
    return name, m, ry, x, res


def step_phase(names, workers: int) -> None:
    """Per lip, open partial and breath, at the steady tension nearest pitch: the phase of the
    lips' opening re the cup's pressure at the note's frequency. Positive, the lips lead: a
    valve blown open (outward-striking, played above its resonance); negative, they lag: one
    the cup's pressure opens (upward-striking, played under its resonance). Yoshikawa (JASA 97,
    1995) measured the sign on horn players with a strain gauge on the lip."""
    for name in names:
        lab.use_lip(name)
        lab.ready(workers=4)
    jobs = [(n, horn.midi_of(v), ry, x) for n in names for v in PHASE_OPEN.values() for ry in RYS
            for x in PHASE_XS]  # fmt: skip
    best: dict = {}
    with ProcessPoolExecutor(workers) as ex:
        for name, m, ry, x, r in ex.map(_phase_job, jobs, chunksize=4):
            k = f"{name}|{m}|{x}"
            if (
                r["steady"]
                and abs(r["cents"]) < TUNE_C
                and (k not in best or abs(r["cents"]) < abs(best[k]["cents"]))
            ):
                best[k] = {"ratio": ry, **r}
    lab.use_lip(None)
    save("phase", best)
    for x in PHASE_XS:
        print(f"breath {x} x mf; per open partial: the opening's phase re the cup's pressure "
              "(deg; + the lips lead) at the tension in tune")  # fmt: skip
        for name in names:
            txt = []
            for part, v in PHASE_OPEN.items():
                b = best.get(f"{name}|{horn.midi_of(v)}|{x}")
                txt.append(f"{part}:    .      " if b is None else
                           f"{part}: {b['phase_deg']:+5.0f} {b['ratio']:.3f}")  # fmt: skip
            print(f"  {name:8s} " + " | ".join(txt), flush=True)


TONE_DYNS = ("pp", "mf", "ff")


def tone_row(t) -> dict:
    return {"bands": [float(v) for v in t.bands_db], "h": [float(v) for v in t.harmonics_db[:8]],
            "centroid": float(t.centroid_h)}  # fmt: skip


def _tone_job(args):
    from tutti.brass import horn_player as hp
    from tutti.brass.brass import FS_SIM

    name, m, dyn = args
    lab.use_lip(name)  # this job's lips (the player reads their tables)
    line = [hp.LineNote(m, 0.2, 1.2, False, hp.DYNAMICS[dyn])]
    sim = hp.play(line, "normal", hp.PLAIN, 1, seconds=1.7)
    r = ls.measure(sim, m, 0.6, 1.3, bands=False)
    if not r.get("speaks") or abs(r["cents"]) > 60:
        return name, m, dyn, None
    y = np.asarray(sim["radiated"])[int(0.6 * FS_SIM) : int(1.3 * FS_SIM)]
    t = ref.tone(y, FS_SIM, hz(m) * 2 ** (r["cents"] / 1200))
    return name, m, dyn, {**tone_row(t), "steady": bool(ls.steady(r))}


def step_tone(names, workers: int) -> None:
    """Per lip and dynamic: our note's band shares and harmonics less Iowa's hornist's on the
    same note (his files are scales at pp, mf and ff; our dynamics are the player's)."""
    from tutti.brass import horn_player as hp

    iowa = {d: lab.iowa(d) for d in TONE_DYNS}
    for name in names:
        lab.use_lip(name)
        lab.ready(hp.geo_of("normal"), hp.rad_of("normal"), workers=4)
    jobs = [(n, m, d) for n in names for d in TONE_DYNS for m in sorted(iowa[d])
            if horn.NOTES[0] <= m <= horn.NOTES[-1]]  # fmt: skip
    with ProcessPoolExecutor(workers) as ex:
        got = list(ex.map(_tone_job, jobs, chunksize=2))
    lab.use_lip(None)
    res: dict = {}
    for name, m, d, r in got:
        res.setdefault(name, {}).setdefault(d, {})[str(m)] = r
    theirs = {d: {str(m): tone_row(t) for m, t in tones.items()} for d, tones in iowa.items()}
    save("tone", {"bands_hz": ref.BANDS_HZ, "lips": res, "iowa": theirs})
    show_tone(names)


def show_tone(names) -> None:
    d = load("tone")
    print(f"ours less Iowa's hornist, dB: band shares {d['bands_hz']} Hz (mean over the notes; "
          "rms over notes and bands), harmonics 2-5 re the strongest (mean), the centroid's "
          "ratio (median)")  # fmt: skip
    for name in names:
        for dyn in TONE_DYNS:
            rows = [(r, d["iowa"][dyn][m]) for m, r in d["lips"][name][dyn].items()
                    if r is not None]  # fmt: skip
            if not rows:
                continue
            db = np.array([np.subtract(r["bands"], i["bands"]) for r, i in rows])
            dh = np.array([np.subtract(r["h"], i["h"]) for r, i in rows])
            cen = np.median([r["centroid"] / i["centroid"] for r, i in rows])
            print(f"  {name:8s} {dyn:2s} ({len(rows):2d} notes): bands "
                  + " ".join(f"{v:+5.1f}" for v in db.mean(axis=0))
                  + f" (rms {np.sqrt(np.mean(db**2)):4.1f}); h1-5 "
                  + " ".join(f"{v:+5.1f}" for v in dh.mean(axis=0)[:5])
                  + f"; centroid x {cen:4.2f}", flush=True)  # fmt: skip


def step_iowa() -> None:
    """Iowa's hornist's held notes: the model's steadiness measure on the recording (the
    cycles cut on the sound itself, low-passed under 1.6 x the note)."""
    out = {}
    for dyn in ("pp", "mf", "ff"):
        rows = []
        for octave in lab.IOWA.octaves:
            if not (lab.IOWA.root / f"{lab.IOWA.prefix}.{dyn}.{octave}.aiff").exists():
                continue
            for m, seg in ref.notes(dyn, octave, lab.IOWA).items():
                if not horn.NOTES[0] <= m <= horn.NOTES[-1]:
                    continue
                x = np.asarray(seg, float)
                x = x[int(0.3 * x.size) : int(0.8 * x.size)]
                f = ls.line_hz(x, 44100.0, lo=0.7 * hz(m), hi=1.4 * hz(m))
                if abs(1200 * np.log2(f / hz(m))) > 60:
                    continue
                st = ls.steadiness(x, x, 44100.0, f)
                rows.append({"note": horn.name_of(m), "midi": m, "alt_db": st["alt_db"],
                             "cyc_sd_db": st["cyc_sd_db"]})  # fmt: skip
        rows.sort(key=lambda r: r["midi"])
        out[dyn] = rows
        a = np.array([r["alt_db"] for r in rows])
        print(f"{dyn}: {a.size} notes {rows[0]['note']}-{rows[-1]['note']}, alternation "
              f"median {np.median(a):.3f} dB, max {a.max():.3f}; over "
              f"{ls.STEADY_ALT_DB} dB: {int((a > ls.STEADY_ALT_DB).sum())}")  # fmt: skip
    save("iowa", out)


PHIL = ROOT / "real instrument samples" / "Philharmonia french horn" / "french horn"


def _script(name: str):
    """A sibling script as a module (the trumpet's measures)."""
    import importlib.util

    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(f"{name}.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def step_legato() -> None:
    """The Philharmonia hornist's phrases by kind: per join between two notes the level's
    lowest point re the softer of the two (3 ms windows; ``trumpet_legato.joins_of``, the
    measure made on trumpeters: URMP's slurs dip 2.5-3 dB by it) and how long it stays 6 dB
    under. The notes are found from the sound (``trumpet_articulations.notes_of``, whose pitch
    track starts at 140 Hz: the phrases from C3 up); a low note's own ripple reads as a few dB
    in a 3 ms window, so the dips are upper bounds by that much."""
    import soundfile as sf

    tl, ar = _script("trumpet_legato"), _script("trumpet_articulations")
    out = {}
    for kind in ("legato", "nonlegato"):
        pooled = []
        for f in sorted(PHIL.glob(f"*_phrase_*_{kind}.mp3")):
            x, fs = sf.read(f)
            x = x.mean(axis=1) if x.ndim > 1 else x
            found = [r for r in ar.notes_of(x, fs) if np.isfinite(r["midi"])]
            notes = [(r["t_ms"] * 1e-3, int(round(r["midi"])),
                      (r["ioi_ms"] if np.isfinite(r["ioi_ms"]) else r["sound_ms"]) * 1e-3)
                     for r in found]  # fmt: skip
            ks = [k for k in range(1, len(notes)) if notes[k][1] != notes[k - 1][1]
                  and np.isfinite(found[k - 1]["ioi_ms"])
                  and min(notes[k][2], notes[k - 1][2]) >= 0.2]  # fmt: skip
            if ks:
                pooled += tl.joins_of(x, fs, notes, ks)
        dip = np.array([r["dip_db"] for r in pooled])
        hole = np.array([r["hole6_ms"] for r in pooled])
        out[kind] = {
            "joins": int(dip.size),
            "dip_db": [round(float(np.percentile(dip, q)), 1) for q in (25, 50, 75)],
            "hole6_ms": [round(float(np.percentile(hole, q)), 1) for q in (25, 50, 75)],
        }
        print(f"{kind}: {dip.size} joins, the dip {out[kind]['dip_db']} dB (quartiles), 6 dB "
              f"under for {out[kind]['hole6_ms']} ms")  # fmt: skip
    save("legato_ref", out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("step", choices=("iowa", "soft", "show", "cells", "grids", "phase", "tone",
                                     "legato"))  # fmt: skip
    ap.add_argument("--hand", default="normal")
    ap.add_argument("--lips", nargs="*", default=list(lab.LIPS), help="grids: the lips")
    ap.add_argument("--variants", nargs="*")
    ap.add_argument("--round", type=int, choices=(1, 2), help="1: one value at a time; 2: two")
    ap.add_argument("--workers", type=int, default=14)
    a = ap.parse_args()
    names = a.variants or [n for n in VARIANTS if a.round is None
                           or ("," in n) == (a.round == 2)]  # fmt: skip
    if a.step == "iowa":
        step_iowa()
    elif a.step == "soft":
        step_soft(names, a.workers)
    elif a.step == "show":
        step_show(names)
    elif a.step == "grids":
        step_grids(a.hand, a.lips)
    elif a.step == "tone":
        step_tone(a.lips, a.workers)
    elif a.step == "phase":
        step_phase(a.lips, a.workers)
    elif a.step == "legato":
        step_legato()
    else:
        for n in names:
            print(f"== {n}")
            show_cells(n)


if __name__ == "__main__":
    main()
