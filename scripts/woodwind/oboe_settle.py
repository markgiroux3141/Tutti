"""The oboe's settled embouchure (docs/fable/HANDOFF_OBOE_SETTLE_ADOPT.md): candidate configs, held
notes, the phrases that decide whether it survives, the per-note search and the checks. Results in
``reports/woodwind/oboe/settle/`` (README.md there).

    uv run python scripts/woodwind/oboe_settle.py config --name recipe [--states FILE.json]
        [--start 0.0] [--dur 0.05] [--slur straight|attack]
    uv run python scripts/woodwind/oboe_settle.py held --config recipe [--notes A#3 ...]
        [--vels 0.667] [--seeds 1 2 3] [--breaths 1.0] [--out NAME.json]
    uv run python scripts/woodwind/oboe_settle.py phrases --config main recipe [--dyns mp mf f]
        [--seeds 1 2] [--out NAME.json]      # the slur / re-attack gate; NAME under OUT
    uv run python scripts/woodwind/oboe_settle.py search [--notes E4 ...]   # ~95 min, 14 cores
    uv run python scripts/woodwind/oboe_settle.py checks --config searched_mix3 [--verbose]
    uv run python scripts/woodwind/oboe_settle.py listen --config searched_mix3 [--notes ...]
    uv run python scripts/woodwind/oboe_settle.py k314 --dirs mozart_k314_main1205 \
        mozart_k314_settle

A candidate config is ``config/woodwind/oboe.json`` with a ``settle`` block
(``oboe_design.main_oboe_from``); it plays anywhere through ``$VARIMU_OBOE``.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "woodwind"))

from tutti.woodwind import air  # noqa: E402
from tutti.woodwind import oboe as ob  # noqa: E402
from tutti.woodwind import oboe_design as od  # noqa: E402

OUT = ROOT / "reports" / "woodwind" / "oboe" / "settle"
FS = air.FS_SIM
MF = 2 / 3
NL = chr(10)

# The darkness study's states (oboe_darkness.SETTLED, the last per note: the ones
# ``oboe_emitter.py early`` moved with the tongue and the user approved by ear on 2026-12-04):
# (k_s x, p_M x, damping x, reed Hz x) on the note's mf cell. design: searched (oboe_darkness.py
# frontier, a coarse grid), not measured.
RECIPE = {
    "A#3": (3.0, 0.8, 2.0, 1.0),
    "C4": (2.2, 1.3, 1.0, 1.0),
    "D4": (1.5, 1.0, 4.0, 1.25),
    "E4": (1.5, 1.0, 4.0, 1.0),
    "G4": (1.5, 0.8, 4.0, 1.25),
    "A4": (1.5, 1.0, 4.0, 1.25),
    "C5": (1.5, 1.0, 4.0, 1.25),
    "E5": (1.5, 1.0, 2.0, 1.0),
}
RECIPE_SOURCE = (
    "design: searched (scripts/woodwind/oboe_darkness.py frontier: oboe_darkness.SETTLED's last "
    "state per note), moved with the tongue (oboe_emitter.py early), approved by ear 2026-12-04"
)


def config_path(name: str) -> Path:
    p = Path(name)
    return p if p.suffix == ".json" else OUT / f"{name}_config.json"


def write_config(
    name: str,
    states: dict,
    source: str,
    start_s: float = 0.0,
    dur_s: float = 0.05,
    slur: str = "straight",
    slur_s: float = 0.0,
) -> Path:
    """The main config with a ``settle`` block: ``states`` note -> (ks, pm, damp, fr)."""
    d = json.loads(od.MAIN_CONFIG.read_text(encoding="utf-8"))
    d["name"] = f"{d['name']}+settle:{name}"
    d["candidate"] = f"the settled embouchure, {name} (scripts/woodwind/oboe_settle.py)"
    d["settle"] = {
        "notes": {n: [float(v) for v in x] for n, x in states.items()},
        "factors": "k_s x, p_M x, damping x, reed Hz x on the note's mf cell",
        "start_s": start_s,
        "dur_s": dur_s,
        "slur": slur,
        "slur_s": slur_s,
        "source": source,
        "times_source": "design: chosen (the move from the tongue's release over 50 ms: "
        "oboe_emitter.py early, 20 ms too abrupt, 0.20-0.45 s janky by ear)",
    }
    path = config_path(name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(d, indent=1) + NL, encoding="utf-8", newline=NL)
    return path


_GEO: dict = {}


def geo_of(name: str):
    if name not in _GEO:
        if name == "main":
            _GEO[name] = od.main_oboe_from(json.loads(od.MAIN_CONFIG.read_text(encoding="utf-8")))
        else:
            d = json.loads(config_path(name).read_text(encoding="utf-8"))
            _GEO[name] = od.main_oboe_from(d)
    return _GEO[name]


def held_run(geo, m: int, vel: float = MF, seed: int = 1, breath_x: float = 1.0,
             seconds: float = 2.1):  # fmt: skip
    """A note tongued at 0.05 s and held to 2.0 s, the player's own controls (the settle in
    them), the breath x ``breath_x``."""
    ev = [air.Event(0.05, m, True, vel), air.Event(seconds - 0.1, m, False)]
    ctl = od.perform(geo, ev, seconds, seed=seed,
                     breath=lambda mm, v: geo.breath_at(mm, v) * breath_x)  # fmt: skip
    for k, v in (("reed_hz", geo.embouchure_at(m, vel)), ("p_m_pa", geo.lip_pressure_at(m, vel)),
                 ("damping_s", geo.damping_at(m, vel)), ("smooth_s", geo.smoothing_at(m, vel)),
                 ("k_s_pa_m2", geo.stiffness_at(m))):  # fmt: skip
        if getattr(ctl, k) is None:
            setattr(ctl, k, np.full(ctl.mouth_pa.size, v))
    return od.simulate(geo, ctl), ctl


def body(out, ctl, m: int) -> dict:
    """The held second (0.9-1.9 s) by ``oboe_darkness._body``, plus the describer's words over
    the whole note and the audit's faults on its body."""
    from oboe_darkness import _body

    from tutti.woodwind import audit
    from tutti.woodwind import describe as ds

    row = _body(out, ctl, m)
    if row["speaks"]:
        d = ds.describe(out["radiated"], FS, m, 0.0, 1.95)
        row["words"] = sorted({s["word"] for s in d["segments"]})
        row["faults"] = audit.faults(audit.audit(out["radiated"], FS, [(m, 0.05, 2.0)])[0])
    return row


def _held_job(args) -> dict:
    name, note, vel, seed, bx = args
    m = ob.midi_of(note)
    out, ctl = held_run(geo_of(name), m, vel, seed, bx)
    return {
        "config": name,
        "note": note,
        "vel": round(vel, 3),
        "seed": seed,
        "breath_x": bx,
    } | body(out, ctl, m)


def held(a) -> None:
    jobs = [(c, n, v, s, b) for c in a.config for n in a.notes for v in a.vels for s in a.seeds
            for b in a.breaths]  # fmt: skip
    with Pool(min(a.workers, len(jobs))) as pool:
        rows = pool.map(_held_job, jobs)
    for r in rows:
        print(
            f"{r['config']:10s} {r['note']:4s} v{r['vel']:.2f} s{r['seed']} b{r['breath_x']:.2f} "
            + (
                f"level {r['level_db']} top {r['top_db']} {r['cents']:+.1f} c sd {r['cents_sd']} "
                f"periodic {r['periodic']} shut {r['shut']} {r['words']} {r['faults']}"
                if r["speaks"]
                else "SILENT"
            )
        )
    if a.out:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / a.out).write_text(json.dumps(rows, indent=1), encoding="utf-8", newline=NL)


# Invented phrases for the handoff's step 2 (slurs and re-attacks before any search). A note:
# (name, seconds, "s" slurred into the next / "t" tongued), as reed_phrases' groups; a tongued 0.3 s
# note sounds 0.255 s, so the next attack comes 45 ms after it (the case that broke A#3 before).
SETTLED8 = ("A#3", "C4", "D4", "E4", "G4", "A4", "C5", "E5")
PHRASES = {
    "slur_up": [[(n, 0.5, "s") for n in SETTLED8] + [("E5", 0.5, "t")]],
    "slur_down": [[(n, 0.5, "s") for n in reversed(SETTLED8)] + [("A#3", 0.8, "t")]],
    # settled and unsettled neighbours alternating (the recipe has no B3, C#4, D#4, F4)
    "slur_mixed": [
        [
            (n, 0.4, "s")
            for n in ("B3", "C4", "C#4", "D4", "D#4", "E4", "F4", "E4", "D4", "C4", "B3")
        ]
        + [("A#3", 0.8, "t")]
    ],  # fmt: skip
    "retongue": [[(n, 0.3, "t")] * 3 for n in SETTLED8],
    # a quick figure: 16ths at quarter = 100, tongued then slurred (no 250 ms to spare)
    "fast": [
        [(n, 0.15, "t") for n in ("C4", "D4", "E4", "G4", "A4", "G4", "E4", "D4")]
        + [(n, 0.15, "s") for n in ("C4", "D4", "E4", "G4", "A4", "G4", "E4", "D4")]
        + [("C4", 0.6, "t")]
    ],  # fmt: skip
}
PHRASE_VELS = {"mp": 1 / 3, "mf": MF, "f": 0.85}
_BAD_WORDS = ("squeak", "octave", "double", "twelfth", "warble", "in_between", "off_pitch")


def _phrase_job(args) -> list[dict]:
    """One phrase on one config: each note's audit faults and body words (as
    ``oboe_option1._phrase_take`` reads the bench), its pitch and its 4-16 kHz top."""
    from reed_phrases import schedule

    from tutti.woodwind import audit
    from tutti.woodwind import describe as ds

    name, phrase, dyn, seed, wav = args
    geo = geo_of(name)
    ev, notes, _sw, seconds = schedule("oboe", PHRASES[phrase], PHRASE_VELS[dyn])
    ctl = od.perform(geo, ev, seconds, seed=seed)
    x = od.simulate(geo, ctl)["radiated"]
    if wav:
        from clarinet_depth import write_wav

        write_wav(OUT / "phrases" / f"{phrase}_{dyn}_{name}.wav", x)
    audits = [audit.audit(x, FS, [(m, t0, t1)])[0] for m, t0, t1, _k in notes]
    rows, prev_end = [], -1.0
    for (m, t0, t1, kind), au in zip(notes, audits, strict=True):
        same = [b["cents_median"] for (mm, *_), b in zip(notes, audits, strict=True)
                if mm == m and b.get("cents_median") is not None]  # fmt: skip
        tuning = float(np.median(same)) if len(same) >= 2 else None
        fresh = t0 - prev_end > 0.05
        d = ds.describe(x, FS, m, max(0.0, t0 - 0.1) if fresh else t0, t1, tuning_c=tuning)
        words = [w["word"] for w in d["segments"] if w["dur_s"] >= 0.1 or w["word"] == "squeak"]
        faults = audit.faults(au)
        rows.append({"config": name, "phrase": phrase, "dyn": dyn, "seed": seed,
                     "note": ob.name_of(m), "t0_s": round(t0, 3), "kind": kind,
                     "cents": au.get("cents_median"), "faults": faults, "words": words,
                     "bad": bool(faults) or any(w in _BAD_WORDS for w in words)})  # fmt: skip
        prev_end = t1
    return rows


def phrases(a) -> None:
    jobs = [(c, p, d, s, a.wav and s == a.seeds[0]) for c in a.config for p in a.phrases
            for d in a.dyns for s in a.seeds]  # fmt: skip
    with Pool(min(a.workers, len(jobs))) as pool:
        rows = [r for rs in pool.map(_phrase_job, jobs) for r in rs]
    print(f"{'':12s}" + "".join(f"{p:>14s}" for p in a.phrases) + "         all")
    for c in a.config:
        cells, tot, nb = [], 0, 0
        for p in a.phrases:
            rs = [r for r in rows if r["config"] == c and r["phrase"] == p]
            b = sum(r["bad"] for r in rs)
            cells.append(f"{b:>6d} of {len(rs):<4d}")
            tot, nb = tot + len(rs), nb + b
        print(f"{c:12s}" + "".join(f"{x:>14s}" for x in cells) + f"  {nb:4d} of {tot}")
    for r in rows:
        if r["bad"]:
            print(f"   {r['config']:12s} {r['phrase']:10s} {r['dyn']:2s} s{r['seed']} "
                  f"{r['note']:4s} t {r['t0_s']:5.2f} {r['faults']} {r['words']}")  # fmt: skip
    if a.out:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / a.out).write_text(json.dumps(rows, indent=1), encoding="utf-8", newline=NL)


# --- the search, per note (the handoff's step 3) ------------------------------------------------

# The grid around the recipe (ks 1.2-2.2, pm 0.7-1.3, damp 1-6, fr 0.8-1.4 in the handoff), ks out
# to 3.0 for the low notes' recipe (A#3 3.0, C4 2.2). Each point is played as it will be: tongued
# on the note's cell, settled from the tongue's release over 50 ms (``Oboe.settle``).
GRID = {
    "ks": (1.2, 1.4, 1.7, 2.0, 2.5, 3.0),
    "pm": (0.8, 0.9, 1.0, 1.15, 1.3),
    "damp": (1.0, 1.5, 2.0, 3.0, 4.0, 6.0),
    "fr": (0.85, 1.0, 1.15, 1.3),
}
AXES = ("ks", "pm", "damp", "fr")
# The breath a settled cell must hold at: mp's (Ob1's mp / mf = 0.925, where the settle plays in
# full) less 5 %, then the mf breath; stage 2: seeds 2-3 and the mf breath +-5 %.
B_LOW = 0.88
STAGE2 = ((1.0, 2), (1.0, 3), (0.95, 1), (1.05, 1))
CENTS_TOL = 10.0  # within 10 c of the note, or no further off than today's cell
STEP_MEDIAN_DB = 2.9  # where Iowa's mf - ff step is under 1 dB (the handoff)
LEVEL_WIN_DB = 1.5  # a state's level within this of today's less the step
SWING_TARGET = 1.1  # x p_M (the handoff's tie-break)
BAD_HELD = {"squeak", "octave", "twelfth", "warble", "double"}  # the describer's faults


def body_fast(out, ctl, m: int) -> dict:
    """``oboe_darkness._body`` read on the held second only (0.86-1.94 s)."""
    from types import SimpleNamespace

    from oboe_darkness import frames

    i0, i1 = int(0.86 * FS), int(1.94 * FS)
    o = {k: out[k][i0:i1] for k in ("radiated", "mouthpiece", "reed", "flow")}
    c = SimpleNamespace(**{k: np.asarray(getattr(ctl, k), dtype=float)[i0:i1]
                           for k in ("p_m_pa", "k_s_pa_m2", "smooth_s", "mouth_pa")})  # fmt: skip
    fr = frames(o, c, m)
    if not fr or any(f.get("silent") for f in fr):
        return {"speaks": False}
    g = {k: np.array([f[k] for f in fr]) for k in ("level_db", "top_db", "cents", "periodic",
                                                    "shut", "swing", "b2_3k_db")}  # fmt: skip
    return {"speaks": True, "level_db": round(float(g["level_db"].mean()), 2),
            "level_sd_db": round(float(g["level_db"].std()), 2),
            "top_db": round(float(g["top_db"].mean()), 1),
            "b2_3k_db": round(float(g["b2_3k_db"].mean()), 1),
            "cents": round(float(g["cents"].mean()), 1),
            "cents_sd": round(float(g["cents"].std()), 2),
            "periodic": round(float(g["periodic"].min()), 2),
            "shut": round(float(g["shut"].mean()), 3),
            "swing": round(float(g["swing"].mean()), 2)}  # fmt: skip


def steady(r: dict, today_cents: float) -> bool:
    return (r.get("speaks", False) and r["periodic"] > 1.3 and r["level_sd_db"] < 0.5
            and r["cents_sd"] < 4
            and abs(r["cents"]) <= max(CENTS_TOL, abs(today_cents)))  # fmt: skip


def _search_job(args) -> dict:
    from dataclasses import replace

    note, x, bx, seed, words = args
    m = ob.midi_of(note)
    geo = geo_of("main")
    if x != (1.0, 1.0, 1.0, 1.0):
        geo = replace(geo, settle=((m, *x),))
    out, ctl = held_run(geo, m, MF, seed, bx)
    row = {"note": note, "x": list(x), "breath_x": bx, "seed": seed} | body_fast(out, ctl, m)
    if words and row["speaks"]:
        from tutti.woodwind import audit
        from tutti.woodwind import describe as ds

        d = ds.describe(out["radiated"], FS, m, 0.0, 1.95)
        row["words"] = sorted({s["word"] for s in d["segments"]})
        row["faults"] = audit.faults(audit.audit(out["radiated"], FS, [(m, 0.05, 2.0)])[0])
    return row


def _run_jobs(jobs, path: Path, workers: int, label: str) -> list[dict]:
    """Runs ``jobs`` (skipping those already in ``path``), saving every 200 rows."""
    import time

    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    key = lambda r: (r["note"], tuple(r["x"]), r["breath_x"], r["seed"])  # noqa: E731
    done = {key(r) for r in old}
    todo = [j for j in jobs if (j[0], tuple(j[1]), j[2], j[3]) not in done]
    print(f"{label}: {len(todo)} runs ({len(jobs) - len(todo)} cached)", flush=True)
    rows, t0 = list(old), time.time()
    if todo:
        with Pool(workers, initializer=_init_worker) as pool:
            for k, r in enumerate(pool.imap_unordered(_search_job, todo, chunksize=4), 1):
                rows.append(r)
                if k % 200 == 0 or k == len(todo):
                    path.write_text(json.dumps(rows), encoding="utf-8", newline=NL)
                    el = time.time() - t0
                    left = el / k * (len(todo) - k) / 60
                    print(f"  {k}/{len(todo)}  {el / 60:.1f} min, ~{left:.0f}"
                          f" min left", flush=True)  # fmt: skip
    return rows


def _init_worker():
    import os

    os.environ["OPENBLAS_NUM_THREADS"] = "1"


def iowa_steps(notes) -> dict:
    """Iowa's mf - ff level step per note (dB, the middle half's rms; same chain, so the
    difference holds), or None where Iowa lacks the note."""
    from tutti.core import reference as rf

    out = {}
    for note in notes:
        m = ob.midi_of(note)
        octave = next((k for k, v in rf.OBOE.octaves.items() if m in v), None)
        lv = {}
        for dyn in ("mf", "ff"):
            seg = rf.notes(dyn, octave, rf.OBOE).get(m) if octave else None
            if seg is not None:
                lv[dyn] = 10 * math.log10(float(np.mean(np.asarray(seg, float) ** 2)) + 1e-30)
        out[note] = round(lv["ff"] - lv["mf"], 2) if len(lv) == 2 else None
    return out


def neighbours(x: tuple) -> list[tuple]:
    res = []
    for k, ax in enumerate(AXES):
        vals = GRID[ax]
        i = vals.index(x[k])
        for j in (i - 1, i + 1):
            if 0 <= j < len(vals):
                y = list(x)
                y[k] = vals[j]
                res.append(tuple(y))
    return res


def search(a) -> None:
    import itertools

    OUT.mkdir(parents=True, exist_ok=True)
    notes = a.notes or [ob.name_of(m) for m, *_ in sorted(geo_of("main").slots)]
    grid = list(itertools.product(*(GRID[ax] for ax in AXES)))
    one = (1.0, 1.0, 1.0, 1.0)
    p1, p2 = OUT / "search_stage1.json", OUT / "search_stage2.json"
    # today's cell (the reference of the level step), three seeds and the breaths
    base = [(n, one, b, s, True) for n in notes for b, s in ((1.0, 1), *STAGE2, (B_LOW, 1))]
    rows = _run_jobs(base, p2, a.workers, "today")
    today = {n: next(r for r in rows if r["note"] == n and tuple(r["x"]) == one
                     and r["breath_x"] == 1.0 and r["seed"] == 1) for n in notes}  # fmt: skip
    # stage 1a: every point at the low breath; 1b: the survivors at the mf breath
    s1 = _run_jobs([(n, x, B_LOW, 1, False) for n in notes for x in grid], p1, a.workers, "1a")
    at = {(r["note"], tuple(r["x"]), r["breath_x"]): r for r in s1}
    tc = {n: today[n].get("cents", 0.0) if today[n]["speaks"] else 0.0 for n in notes}
    jobs = [(n, x, 1.0, 1, False) for n in notes for x in grid
            if steady(at[(n, x, B_LOW)], tc[n])]  # fmt: skip
    s1 = _run_jobs(jobs, p1, a.workers, "1b")
    at = {(r["note"], tuple(r["x"]), r["breath_x"]): r for r in s1}

    def pass1(n, x):
        return all(steady(at.get((n, x, b), {}), tc[n]) for b in (B_LOW, 1.0))

    cand = {n: [x for x in grid if pass1(n, x) and all(pass1(n, y) for y in neighbours(x))]
            for n in notes}  # fmt: skip
    jobs = [(n, x, b, s, True) for n in notes for x in cand[n] for b, s in STAGE2]
    rows = _run_jobs(jobs, p2, a.workers, "2")
    at2 = {(r["note"], tuple(r["x"]), r["breath_x"], r["seed"]): r for r in rows}
    steps = iowa_steps(notes)
    chosen, chosen_dark, report = {}, {}, {}
    for n in notes:
        step = steps[n] if steps[n] is not None and steps[n] >= 1.0 else STEP_MEDIAN_DB
        ok = []
        for x in cand[n]:
            rs = [at2.get((n, x, b, s), {}) for b, s in STAGE2]
            if all(steady(r, tc[n]) and not r.get("faults")
                   and not (BAD_HELD & set(r.get("words", []))) for r in rs):  # fmt: skip
                ok.append(x)
        lv0 = today[n].get("level_db")
        rep = {"step_db": step, "iowa_step_db": steps[n], "grid": len(grid),
               "pass1": sum(pass1(n, x) for x in grid), "with_neighbours": len(cand[n]),
               "robust": len(ok), "today": today[n]}  # fmt: skip
        if ok and lv0 is not None:
            dl = {x: at[(n, x, 1.0)]["level_db"] - lv0 + step for x in ok}
            sw = {x: abs(at[(n, x, 1.0)]["swing"] - SWING_TARGET) for x in ok}
            inwin = [x for x in ok if abs(dl[x]) <= LEVEL_WIN_DB]
            best = min(inwin or ok, key=lambda x: (0 if inwin else abs(dl[x]), sw[x]))
            # beside the rule: the darkest robust state in the level window (tone is the
            # handoff's check, not its rule; both go to the ear)
            dark = min(inwin or ok, key=lambda x: (0 if inwin else abs(dl[x]),
                                                   at[(n, x, 1.0)]["top_db"]))  # fmt: skip
            chosen_dark[n] = list(dark)
            rep |= {"darkest": list(dark), "darkest_state": at[(n, dark, 1.0)]}
            chosen[n] = list(best)
            rep |= {"chosen": list(best), "in_window": bool(inwin), "state": at[(n, best, 1.0)],
                    "level_step_db": round(at[(n, best, 1.0)]["level_db"] - lv0, 2)}  # fmt: skip
        report[n] = rep
        print(f"{n:4s} step {step:4.1f} | pass {rep['pass1']:3d} nb {rep['with_neighbours']:3d} "
              f"robust {rep['robust']:3d} | " + (
                  f"{rep['chosen']} dlevel {rep['level_step_db']:+.1f} top "
                  f"{rep['state']['top_db']} (today {today[n].get('top_db')}) "
                  f"{rep['state']['cents']:+.0f} c swing {rep['state']['swing']}"
                  + ("" if rep["in_window"] else " (outside the level window)")
                  if n in chosen else "no robust state: stays on today's cell"))  # fmt: skip
    (OUT / "search.json").write_text(json.dumps(report, indent=1), encoding="utf-8", newline=NL)
    states = {"states": chosen,
              "source": "design: searched (scripts/woodwind/oboe_settle.py search: the tongued "
              "note settled over 50 ms, steady and in tune on 3 seeds, the breath 0.88-1.05 x mf, "
              "its grid neighbours too; the level nearest Iowa's mf - ff step under today's cell, "
              "then the swing nearest 1.1 p_M)"}  # fmt: skip
    (OUT / "search_states.json").write_text(
        json.dumps(states, indent=1), encoding="utf-8", newline=NL
    )
    dark = {
        "states": chosen_dark,
        "source": states["source"].replace(
            "then the swing nearest 1.1 p_M", "then the darkest (4-16 kHz top)"
        ),
    }
    (OUT / "search_states_dark.json").write_text(
        json.dumps(dark, indent=1), encoding="utf-8", newline=NL
    )


# --- the checks against the players (the handoff's step 5) and the listening files ------------


def top_of_recording(x: np.ndarray, fs: float, m: int) -> float | None:
    """The 4-16 kHz share of the harmonics (dB), per 64 ms frame on its own f0 (as
    ``oboe_darkness.frames``' top_db), averaged over the frames."""
    from oboe_source import measured_f0, phasors

    f_note = air.hz(m)
    nh = int(16_000 // f_note)
    n = int(0.064 * fs)
    tops = []
    for a in range(0, x.size - n, n // 2):
        seg = x[a : a + n]
        if np.sqrt(np.mean(seg**2)) < 0.1 * np.sqrt(np.mean(x**2)):
            continue
        f0 = measured_f0(seg, fs, f_note)
        if not np.isfinite(f0) or abs(1200 * math.log2(f0 / f_note)) > 100:
            continue
        fk = f0 * np.arange(1, nh + 1)
        hr = np.abs(phasors(seg, fs, f0, nh)) ** 2
        tops.append(10 * math.log10(hr[fk >= 4000].sum() / hr.sum()))
    return round(float(np.mean(tops)), 1) if tops else None


def players(notes) -> dict:
    """Iowa's (the middle half) and Philharmonia's (the 1.5 s notes' middle) mf / ff per note:
    the top and the level (dB re its own mf). Cached in ``players.json``."""
    from oboe_emitter import phil_whole

    from tutti.core import reference as rf

    path = OUT / "players.json"
    res = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for note in notes:
        if note in res:
            continue
        m = ob.midi_of(note)
        octave = next((k for k, v in rf.OBOE.octaves.items() if m in v), None)
        row = {}
        for dyn, pdyn in (("mf", "mezzo-forte"), ("ff", "fortissimo")):
            seg = rf.notes(dyn, octave, rf.OBOE).get(m) if octave else None
            if seg is not None:
                seg = np.asarray(seg, float)
                row[f"iowa_{dyn}_top"] = top_of_recording(seg, 44100.0, m)
                row[f"iowa_{dyn}_db"] = round(10 * math.log10(float(np.mean(seg**2))), 2)
            p = phil_whole(note, "15", pdyn)
            if p is not None:
                y, fs = p
                q = y[y.size // 4 : 3 * y.size // 4]
                row[f"phil_{dyn}_top"] = top_of_recording(q, fs, m)
                row[f"phil_{dyn}_db"] = round(10 * math.log10(float(np.mean(q**2))), 2)
        res[note] = row
    OUT.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(res, indent=1), encoding="utf-8", newline=NL)
    return res


def _check_job(args) -> dict:
    name, note, vel = args
    m = ob.midi_of(note)
    out, ctl = held_run(geo_of(name), m, vel)
    return {"config": name, "note": note, "vel": vel} | body_fast(out, ctl, m)


def checks(a) -> None:
    """Each note's settled mf and its ff (vel 1) beside today's and the players': the top inside
    the Iowa-Philharmonia mf band, the rise of the top and the level from mf to ff."""
    notes = a.notes or [ob.name_of(m) for m, *_ in sorted(geo_of("main").slots)]
    pl = players(notes)
    jobs = [(c, n, v) for c in ["main", *a.config] for n in notes for v in (MF, 1.0)]
    with Pool(min(a.workers, len(jobs)), initializer=_init_worker) as pool:
        rows = pool.map(_check_job, jobs)
    at = {(r["config"], r["note"], r["vel"]): r for r in rows}
    summary = {}
    for c in ["main", *a.config]:
        inband, n_band, rises, steps, prise, pstep, lines = 0, 0, [], [], [], [], []
        for n in notes:
            mf, ff, p = at[(c, n, MF)], at[(c, n, 1.0)], pl.get(n, {})
            band = [p.get(k) for k in ("iowa_mf_top", "phil_mf_top") if p.get(k) is not None]
            ok = None
            if mf["speaks"] and band:
                lo, hi = min(band), max(band)
                ok = lo <= mf["top_db"] <= hi
                n_band += 1
                inband += ok
            if mf["speaks"] and ff["speaks"]:
                rises.append(ff["top_db"] - mf["top_db"])
                steps.append(ff["level_db"] - mf["level_db"])
            if p.get("iowa_mf_top") is not None and p.get("iowa_ff_top") is not None:
                prise.append(p["iowa_ff_top"] - p["iowa_mf_top"])
                pstep.append(p["iowa_ff_db"] - p["iowa_mf_db"])
            lines.append(
                f"  {n:4s} mf top {mf.get('top_db')} ({mf.get('cents', 0):+.0f} c) ff top "
                f"{ff.get('top_db')} | Iowa mf {p.get('iowa_mf_top')} ff {p.get('iowa_ff_top')} "
                f"Phil mf {p.get('phil_mf_top')} ff {p.get('phil_ff_top')}"
                + ("" if ok is None else ("  in band" if ok else ""))
            )
        summary[c] = {
            "in_band": f"{inband} of {n_band}",
            "rise_top_median_db": round(float(np.median(rises)), 1) if rises else None,
            "rise_level_median_db": round(float(np.median(steps)), 1) if steps else None,
            "iowa_rise_top_median_db": round(float(np.median(prise)), 1) if prise else None,
            "iowa_rise_level_median_db": round(float(np.median(pstep)), 1) if pstep else None,
        }
        print(f"== {c}: {summary[c]}")
        if a.verbose:
            print(NL.join(lines))
    (OUT / f"checks_{'_'.join(a.config)}.json").write_text(
        json.dumps({"summary": summary, "rows": rows, "players": pl}, indent=1),
        encoding="utf-8",
        newline=NL,
    )


LISTEN_SCALE = [[(n, 0.4, "t") for n in ("A#3", "C4", "D4", "E4", "F4", "G4", "A4", "A#4", "C5",
                                         "D5", "E5")] + [("F5", 0.8, "t")]]  # fmt: skip
LISTEN_SLURRED = [[(n, 0.35, "s") for n in ("C4", "D4", "E4", "F4", "G4", "A4", "G4", "F4", "E4",
                                            "D4", "C4")] + [("A#3", 1.0, "t")]]  # fmt: skip


def listen(a) -> None:
    """-20 LUFS files: held notes at mf and ff per config beside Iowa and Philharmonia, a tongued
    scale and a slurred phrase at mf, in ``listen/``."""
    from clarinet_depth import write_wav
    from oboe_blade import write_references
    from reed_phrases import schedule

    lst = OUT / "listen"
    for k, c in enumerate(["main", *a.config]):
        geo = geo_of(c)
        tag = f"{'abcdefg'[k]}_{c}"
        for note in a.notes:
            m = ob.midi_of(note)
            for dyn, vel in (("mf", MF), ("ff", 1.0)):
                out, _ctl = held_run(geo, m, vel)
                write_wav(lst / f"{note.replace('#', 's')}_{dyn}_{tag}.wav",
                          out["radiated"][int(0.05 * FS) :])  # fmt: skip
        for name, groups in (("scale_tongued", LISTEN_SCALE), ("phrase_slurred", LISTEN_SLURRED)):
            ev, _notes, _sw, seconds = schedule("oboe", groups, MF)
            out = od.simulate(geo, od.perform(geo, ev, seconds, seed=1))
            write_wav(lst / f"{name}_mf_{tag}.wav", out["radiated"])
        print(f"  wrote {tag}", flush=True)
    write_references(lst, a.notes, dyns=("mf", "ff"))


def _k314_take(args) -> dict:
    """One K. 314 take's dry render (``oboe_mozart_k314.py --dir``): each note's audit faults and
    body words, read as the phrases are (``_phrase_job``)."""
    import soundfile as sf

    from tutti.woodwind import audit
    from tutti.woodwind import describe as ds

    folder, take = args
    passage = take.split("_")[1][1:]
    where = ROOT / "reports" / "woodwind" / folder
    perf = "performance.json" if passage == "39-47" else f"performance_{passage}.json"
    notes = json.loads((where / perf).read_text(encoding="utf-8"))["notes"]
    x, fs = sf.read(where / f"{take}.wav")
    rows, prev_end = [], -1.0
    for n in notes:
        m, t0 = ob.midi_of(n["note"]), n["t_s"]
        t1 = t0 + n["dur_s"]
        au = audit.audit(x, fs, [(m, t0, t1)])[0]
        fresh = t0 - prev_end > 0.05
        d = ds.describe(x, fs, m, max(0.0, t0 - 0.1) if fresh else t0, t1)
        words = [w["word"] for w in d["segments"] if w["dur_s"] >= 0.1 or w["word"] == "squeak"]
        faults = audit.faults(au) if n["dur_s"] >= 0.15 else []
        bad = bool(faults) or any(w in _BAD_WORDS for w in words)
        rows.append({"note": n["note"], "t_s": t0, "dur_s": n["dur_s"], "faults": faults,
                     "words": words, "bad": bad})  # fmt: skip
        prev_end = t1
    return {"folder": folder, "take": take, "notes": rows}


K314_TAKES = ("k314_b32-47", "k314_b32-47_take2", "k314_b39-47", "k314_b39-47_take2",
              "k314_b82-90", "k314_b82-90_take2")  # fmt: skip


def k314(a) -> None:
    """The audit per take of K. 314's renders in each folder (the main oboe's: mozart_k314)."""
    jobs = [(f, t) for f in a.dirs for t in K314_TAKES]
    with Pool(min(a.workers, len(jobs))) as pool:
        res = pool.map(_k314_take, jobs)
    for r in res:
        bad = [n for n in r["notes"] if n["bad"]]
        print(f"{r['folder']:22s} {r['take']:20s} {len(bad):3d} of {len(r['notes'])}", flush=True)
        for n in bad:
            print(f"      {n['note']:4s} t {n['t_s']:6.2f} {n['faults']} {n['words']}")
    if a.out:
        (OUT / a.out).write_text(json.dumps(res, indent=1), encoding="utf-8", newline=NL)


def config_cmd(a) -> None:
    if a.states:
        d = json.loads(Path(a.states).read_text(encoding="utf-8"))
        states, source = d["states"], d["source"]
    else:
        states, source = RECIPE, RECIPE_SOURCE
    path = write_config(a.name, states, source, a.start, a.dur, a.slur, a.slur_s)
    print(f"wrote {path}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split(NL)[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("config")
    p.add_argument("--name", required=True)
    p.add_argument("--states", default="")
    p.add_argument("--start", type=float, default=0.0)
    p.add_argument("--dur", type=float, default=0.05)
    p.add_argument("--slur", choices=("straight", "attack"), default="straight")
    p.add_argument("--slur-s", type=float, default=0.0)
    p = sub.add_parser("held")
    p.add_argument("--config", nargs="+", default=["recipe"])
    p.add_argument("--notes", nargs="+", default=list(RECIPE))
    p.add_argument("--vels", nargs="+", type=float, default=[MF])
    p.add_argument("--seeds", nargs="+", type=int, default=[1, 2, 3])
    p.add_argument("--breaths", nargs="+", type=float, default=[1.0])
    p.add_argument("--workers", type=int, default=12)
    p.add_argument("--out", default="")
    p = sub.add_parser("phrases")
    p.add_argument("--config", nargs="+", default=["main", "recipe"])
    p.add_argument("--phrases", nargs="+", default=list(PHRASES))
    p.add_argument("--dyns", nargs="+", default=["mf"])
    p.add_argument("--seeds", nargs="+", type=int, default=[1, 2])
    p.add_argument("--wav", action="store_true")
    p.add_argument("--workers", type=int, default=12)
    p.add_argument("--out", default="")
    p = sub.add_parser("search")
    p.add_argument("--notes", nargs="*", default=None)
    p.add_argument("--workers", type=int, default=14)
    p = sub.add_parser("checks")
    p.add_argument("--config", nargs="+", required=True)
    p.add_argument("--notes", nargs="*", default=None)
    p.add_argument("--workers", type=int, default=14)
    p.add_argument("--verbose", action="store_true")
    p = sub.add_parser("listen")
    p.add_argument("--config", nargs="+", required=True)
    p.add_argument("--notes", nargs="+", default=["A#3", "C4", "D4", "E4", "G4", "A4", "C5", "E5"])
    p = sub.add_parser("k314")
    p.add_argument("--dirs", nargs="+", default=["mozart_k314"])
    p.add_argument("--workers", type=int, default=12)
    p.add_argument("--out", default="")
    a = ap.parse_args()
    cmds = {"config": config_cmd, "held": held, "phrases": phrases, "search": search,
            "checks": checks, "listen": listen, "k314": k314}  # fmt: skip
    cmds[a.cmd](a)


if __name__ == "__main__":
    _ = math
    main()
