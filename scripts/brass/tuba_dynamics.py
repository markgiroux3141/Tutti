"""The tuba's dynamics, note by note: the lips following the breath, the level set by sound power
(TUBA_PLAN.md "T5"; ``scripts/brass/horn_dynamics.py``'s method, whose path functions are used
as they are; the level's targets of docs/fable/TUBA_TOP_FABLE.md).

    grid    each note on its fingering (config/brass/tuba_chart.json) x the lips' tensions x the
            breaths, on the linear bore; the chart's trials (tuba_chart.py play) give five of the
            breaths, the rest are played here
    path    per note the tension against the breath (in tune, steady, a margin from the slot's
            edges, no leaps), then those cells and their neighbours on the steepened bore: the
            sound power, the pitch, steady
    report  per note the path's reach against the players' pp, mf and ff sound power
    write   config/brass/tuba_play.json: per note the keys, the tension at mf, the level for a
            velocity and the lips' path (breath, tension, level, the pitch's slope, the room)
    check   every note held at five velocities through the config on the steepened bore:
            pitch, steady, the level against its target, the 1.5-4 kHz band against TinySOL's

    .venv/Scripts/python.exe scripts/brass/tuba_dynamics.py grid path write check

**The levels** (``targets``): the players' sound power by note (``fable_tuba_lip.lw_db``: pp and
ff lines through TU Berlin's calibrated tubist's nine notes, Weinzierl et al. 2017; mf 13 dB
under ff, TinySOL's and Iowa's median steps), velocity pp 0, mf 0.5, ff 1, even in dB between
(the horn's rule), each held inside what the note's path reaches. Nothing is fitted to
Weinzierl et al. 2018's averages (``tutti.rooms.levels.WEINZIERL_2018["tuba"]``): they are
reported beside.

-> reports/brass/tuba2/t5/<step>.json, config/brass/tuba_play.json
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "brass"))

import fable_tuba_lip as fl  # noqa: E402
import horn_dynamics as hd  # noqa: E402
import tuba_chart as tc  # noqa: E402
import tuba_comp  # noqa: E402

from tutti.brass import lip_soft as ls  # noqa: E402
from tutti.brass import tuba  # noqa: E402
from tutti.brass import tuba_horn as th  # noqa: E402
from tutti.brass import tuba_lab as lab  # noqa: E402
from tutti.brass.brass import BREATH_K_PA_HZ, BREATH_MAX_PA, hz  # noqa: E402
from tutti.rooms.levels import WEINZIERL_2018  # noqa: E402

OUT = ROOT / "reports" / "brass" / "tuba2" / "t5"
CONFIG = ROOT / "config" / "brass" / "tuba_play.json"
# The low register's lip by the note (TUBA_PLAN.md "T8"): the lip's mass x this per note
# (``tuba_horn.mass_track``), from ``scripts/brass/tuba_low.py mass``; a note not named is 1.
MASS = ROOT / "config" / "brass" / "tuba_mass.json"


def mass_x(m: int) -> float:
    if not MASS.exists():
        return 1.0
    return float(json.loads(MASS.read_text(encoding="utf-8"))["notes"].get(str(m), 1.0))


def merged(name: str, key: str, new: dict) -> dict:
    """A step's notes written over the stored file's (a refit of some notes keeps the rest)."""
    try:
        old = load(name)[key]
    except FileNotFoundError:
        old = {}
    return dict(sorted({**old, **new}.items(), key=lambda kv: int(kv[0])))


# The breaths x ``tuba_lab.breath_mf_pa`` (a unit of pressure only): the write-up's grid,
# 2 ** 0.5 apart, from under a tubist's pp to past his ff on every note.
XS = (0.07, 0.1, 0.14, 0.2, 0.28, 0.4, 0.56, 0.8, 1.13, 1.6, 2.26)
RYS = tc.RYS
LW_DB = fl.POWER_DB  # sound power = the level at the "power" point + 14.65 dB
SECONDS = tc.SECONDS
STEEP_S = 1.6  # a cell on the steepened bore (read over its last half)
VELS = (0.0, 0.5, 1.0)
DYNS = ("pp", "mf", "ff")
CHECK_VELS = (0.0, 0.25, 0.5, 0.75, 1.0)
TUNE_C = hd.TUNE_C


def save(name: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(obj, indent=1, default=float), encoding="utf-8",
                                      newline="\n")  # fmt: skip


def load(name: str):
    return json.loads((OUT / f"{name}.json").read_text(encoding="utf-8"))


def chart() -> dict:
    return json.loads(tc.CHART.read_text(encoding="utf-8"))


def keys_of(m: int) -> tuple[int, ...]:
    return tuple(chart()["notes"][str(m)]["keys"])


def breath_of(m: int, x: float) -> float:
    return min(x * lab.breath_mf_pa(m), BREATH_MAX_PA)


def over_of(m: int, x: float) -> float:
    """The breath in the player's unit (x 7 Pa/Hz x f)."""
    return round(breath_of(m, x) / (BREATH_K_PA_HZ * hz(m)), 4)


def _cell(args):
    slide_m, m, keys, ry, x, nl, mx = args
    t, _horn, rad = tc.played(slide_m)
    r = th.held(m, ry, breath_of(m, x), t, seconds=STEEP_S if nl else SECONDS, nl=nl,
                radiation=rad, keys=keys, bands=False, mass_x=mx)  # fmt: skip
    keep = {k: r.get(k) for k in ("speaks", "cents", "comb_c", "cyc_sd_db", "alt_db", "rad_db",
                                  "closed")}  # fmt: skip
    keep["steady"] = bool(r.get("speaks")) and bool(ls.steady(r))
    keep["lw"] = None if r.get("rad_db") is None else round(r["rad_db"] + LW_DB, 2)
    return m, ry, x, keep


def step_grid(notes, workers: int) -> None:
    """The grid from the chart's trials, the missing breaths played (every breath for a note
    with its own lip's mass: the trials are played on the lip of T5)."""
    ch = chart()
    slide_m = float(ch["slide_m"])
    trials = json.loads(tc.played_file().read_text(encoding="utf-8"))
    res: dict = {}
    jobs = []
    for m in notes:
        key = tc.key_of(keys_of(m))
        ent = trials["notes"][str(m)][key]
        by = res.setdefault(str(m), {})
        for ry in RYS:
            row = by.setdefault(str(ry), {})
            got = ent["cells"].get(str(ry)) if mass_x(m) == 1.0 else None
            for x in XS:
                if got is not None and x in tc.XS:
                    c = dict(got[tc.XS.index(x)])
                    c["lw"] = None if c.get("rad_db") is None else round(c["rad_db"] + LW_DB, 2)
                    row[str(x)] = c
                else:
                    jobs.append((slide_m, m, keys_of(m), ry, x, 0.0, mass_x(m)))
    print(f"{len(jobs)} cells on the linear bore", flush=True)
    with ProcessPoolExecutor(workers) as ex:
        for m, ry, x, r in ex.map(_cell, jobs, chunksize=4):
            res[str(m)][str(ry)][str(x)] = r
    save("grid", {"xs": XS, "rys": RYS, "slide_m": slide_m,
                  "notes": merged("grid", "notes", res)})  # fmt: skip


def show_grid(m: int, by: dict) -> None:
    hd.XS, hd.RYS = XS, RYS
    print(f"{tuba.name_of(m)} {tc.key_of(keys_of(m))}", end=" ")
    hd.show_grid(m, by)


# The path's breaths run on the steepened bore: those whose linear level lies within this of
# the players' pp to ff, and one more past each end (a steepened cell costs 13-20 x a linear
# one; design).
MARGIN_DB = 6.0


def needed(m: int, path: list[dict], by: dict) -> list[dict]:
    """The grid path's rows whose linear level (at the row's tension, the nearest grid cell)
    lies within ``MARGIN_DB`` of the players' pp to ff, and one past each end."""

    def lw(p: dict) -> float | None:
        ry = min(RYS, key=lambda r: abs(r - p["ratio"]))
        return by[str(ry)][str(p["x"])].get("lw")

    lo, hi = fl.lw_db(m, "pp") - MARGIN_DB, fl.lw_db(m, "ff") + MARGIN_DB
    inside = [k for k, p in enumerate(path) if (v := lw(p)) is not None and lo <= v <= hi]
    if not inside:
        return path
    return path[max(inside[0] - 1, 0) : inside[-1] + 2]


def step_path(notes, workers: int, rounds: int = 1, guard: float = 0.025,
              refine: bool = True) -> None:  # fmt: skip
    """``horn_dynamics.step_path`` on the tuba: the grid's path, its cells on the steepened bore,
    the secant, the slots' edges (``guard``, ``refine``)."""
    hd.XS, hd.RYS = XS, RYS
    g = load("grid")
    grid, slide_m = g["notes"], float(g["slide_m"])
    try:
        cells = load("cells")
    except FileNotFoundError:
        cells = {}
    # the lip's mass each note's cells were played with (a note whose mass moved starts again)
    try:
        played_mass = load("cells_mass")
    except FileNotFoundError:
        played_mass = {}
    for m in notes:
        if float(played_mass.get(str(m), 1.0)) != mass_x(m):
            cells = {k: c for k, c in cells.items() if int(k.split("|")[0]) != m}
            played_mass[str(m)] = mass_x(m)
    save("cells_mass", played_mass)
    tc.played(slide_m)

    def run(want) -> None:
        jobs = sorted({(slide_m, m, keys_of(m), round(ry, 5), x, 1.0, mass_x(m))
                       for m, ry, x in want if f"{m}|{ry:.5f}|{x}" not in cells})  # fmt: skip
        if not jobs:
            return
        print(f"  {len(jobs)} cells on the steepened bore", flush=True)
        with ProcessPoolExecutor(workers) as ex:
            for m, ry, x, r in ex.map(_cell, jobs, chunksize=1):
                cells[f"{m}|{ry:.5f}|{x}"] = {
                    "cents": r.get("cents") or 0.0, "lw": r.get("lw"),
                    "steady": bool(r["steady"]) and r.get("cents") is not None}  # fmt: skip
        save("cells", cells)

    paths = {m: needed(m, [p for p in hd.pick_path(grid[str(m)]) if p is not None],
                       grid[str(m)]) for m in notes}  # fmt: skip
    run([(m, p["ratio"] + d, p["x"]) for m, path in paths.items() for p in path
         for d in (-0.0125, 0.0, 0.0125)])  # fmt: skip
    for _ in range(rounds):
        want = []
        for m, path in paths.items():
            for p in path:
                cs = hd.cells_of(cells, m, p["x"])
                z = hd.zero_of(cs)
                if z is not None and abs(z[1]["cents"]) > hd.CLOSE_C:
                    nxt = hd.secant(cs)
                    if nxt is not None:
                        want.append((m, nxt, p["x"]))
        if not want:
            break
        run(want)
    back = hd.EDGE_BACK if refine else 0.0
    for k in range(hd.GUARD_PASSES if guard > 0.0 else 0):
        want = []
        for m, path in paths.items():
            for p in path:
                cs = hd.cells_of(cells, m, p["x"])
                z = hd.zero_of(cs)
                if z is None:
                    if k == 0:
                        want += [(m, round(p["ratio"] + d, 5), p["x"]) for d in hd.HOLE_STEPS]
                    continue
                row = hd.guarded(cs, z, guard, back)
                at = {round(z[0], 5), round(row[0], 5)}
                want += [(m, ry, p["x"]) for r in at for ry in hd.guard_wants(cs, r, guard)]
                if refine:
                    want += [(m, ry, p["x"]) for ry in hd.refine_wants(cs, row[0], row[1], guard)]
        want = sorted(set(want))
        if not want:
            break
        run(want)
    res = {}
    for m, path in paths.items():
        rows = []
        for p in path:
            cs = hd.cells_of(cells, m, p["x"])
            z = hd.zero_of(cs)
            row = {"x": p["x"], "over": over_of(m, p["x"]), "grid_ratio": p["ratio"],
                   "steady": z is not None,
                   "cells": [[ry, c["cents"], c["lw"], c["steady"]] for ry, c in cs]}  # fmt: skip
            if z is not None:
                ratio, cents, lw = hd.guarded(cs, z, guard, back)
                row.update({"ratio": round(ratio, 5), "cents": round(cents, 1),
                            "lw": round(lw, 2), "pitch_ratio": round(z[0], 5)})  # fmt: skip
            else:
                row["ratio"] = p["ratio"]
            rows.append(row)
        res[str(m)] = rows
    save("path", {"xs": XS, "slide_m": slide_m, "guard": guard, "refine": bool(refine),
                  "notes": merged("path", "notes", res)})  # fmt: skip
    step_report(notes)


def curve(rows: list[dict], m: int) -> list[dict]:
    """The stretch of a note's path a player uses (``horn_dynamics.curve``'s rule): steady, in
    tune, its level rising with the breath, the run that holds the players' mf level, else the
    run nearest it."""
    ok = [bool(r.get("steady")) and abs(r["cents"]) <= TUNE_C for r in rows]
    runs, k = [], 0
    while k < len(rows):
        if not ok[k]:
            k += 1
            continue
        j = k
        while j + 1 < len(rows) and ok[j + 1] and rows[j + 1]["lw"] > rows[j]["lw"] + 0.1:
            j += 1
        runs.append((k, j))
        k = j + 1
    if not runs:
        return []
    mf = fl.lw_db(m, "mf")

    def far(run) -> tuple[float, int]:
        lo, hi = rows[run[0]]["lw"], rows[run[1]]["lw"]
        return (0.0 if lo <= mf <= hi else min(abs(lo - mf), abs(hi - mf))), run[0] - run[1]

    a, b = min(runs, key=far)
    return rows[a : b + 1]


def targets(rows: list[dict], m: int) -> list[float]:
    """The sound power at pp, mf, ff: the players' (``fable_tuba_lip.lw_db``) held inside the
    path's reach."""
    lo, hi = rows[0]["lw"], rows[-1]["lw"]
    return [round(min(max(fl.lw_db(m, d), lo), hi), 2) for d in DYNS]


def at_level(rows: list[dict], lw: float, key: str) -> float:
    """A path's ``key`` at a level (over the log of the breath for "over")."""
    levels = [r["lw"] for r in rows]
    vals = [r[key] for r in rows]
    if key == "over":
        return float(np.exp(np.interp(lw, levels, np.log(vals))))
    return float(np.interp(lw, levels, vals))


def step_report(notes) -> None:
    path = load("path")["notes"]
    w = WEINZIERL_2018["tuba"]
    print("note | the path's reach, sound power dB (breath x unit) | the players' pp mf ff | "
          "as played | the tension's move (cents re mf's) | pitch worst")  # fmt: skip
    got = {d: [] for d in DYNS}
    short = []
    for m in notes:
        rows = curve(path.get(str(m), []), m)
        if not rows:
            print(f"  {tuba.name_of(m):4s}: no steady in-tune breath")
            short.append(tuba.name_of(m))
            continue
        t = targets(rows, m)
        want = [fl.lw_db(m, d) for d in DYNS]
        miss = [round(a - b, 1) for a, b in zip(t, want, strict=True)]
        for d, v in zip(DYNS, t, strict=True):
            got[d].append(v)
        if any(abs(x) > 0.5 for x in miss):
            short.append(f"{tuba.name_of(m)} {miss}")
        mf_r = at_level(rows, t[1], "ratio")
        mv = [1200 * math.log2(r["ratio"] / mf_r) for r in rows]
        print(f"  {tuba.name_of(m):4s} {rows[0]['lw']:5.1f} ({rows[0]['x']:.2f}x) .. "
              f"{rows[-1]['lw']:5.1f} ({rows[-1]['x']:.2f}x) | {want[0]:5.1f} {want[1]:5.1f} "
              f"{want[2]:5.1f} | {t[0]:5.1f} {t[1]:5.1f} {t[2]:5.1f} | {mv[0]:+5.0f} .. "
              f"{mv[-1]:+5.0f} | {max(abs(r['cents']) for r in rows):4.1f} c",
              flush=True)  # fmt: skip
    if got["pp"]:
        print(f"as played: pp mean {np.mean(got['pp']):.1f} dB (softest {min(got['pp']):.1f}), "
              f"mf {np.mean(got['mf']):.1f}, ff mean {np.mean(got['ff']):.1f} (loudest "
              f"{max(got['ff']):.1f}); Weinzierl 2018's tubas: loudest {w[0]:.0f}, "
              f"softest {w[1]:.0f} (no means in their table)")  # fmt: skip
    print(f"short of the players' levels (dB, pp mf ff): {short}")


def step_write() -> None:
    d = load("path")
    grid = load("grid")["notes"]
    ch = chart()["notes"]
    notes = {}
    for m_s, rows in d["notes"].items():
        m = int(m_s)
        rows = curve(rows, m)
        if not rows:
            continue
        t = targets(rows, m)
        tab = at_level(rows, t[1], "ratio")
        slopes = np.array([hd.slope_of(r) for r in rows])
        good = np.isfinite(slopes) & (slopes > 0.02)
        slopes[~good] = np.median(slopes[good]) if good.any() else 0.3
        notes[m_s] = {
            "name": tuba.name_of(m),
            "keys": list(ch[m_s]["keys"]),
            "partial": ch[m_s]["partial"],
            "ratio": round(tab, 5),
            "vels": list(VELS),
            "target_lw": t,
            "over": [r["over"] for r in rows],
            "lip": [round(r["ratio"] / tab, 5) for r in rows],
            "lw": [r["lw"] for r in rows],
            "cents": [r["cents"] for r in rows],
            "slope": [round(float(x), 3) for x in slopes],
            "room": [hd.room_of(grid[m_s], r, bool(d.get("refine"))) for r in rows],
            "floor": [hd.floor_of(grid[m_s], r, bool(d.get("refine"))) for r in rows],
        }
        if mass_x(m) != 1.0:
            notes[m_s]["mass_x"] = mass_x(m)
    cfg = {
        "about": "The tuba as played (docs/brass/TUBA_PLAN.md 'T5'): the lip of tutti/brass/"
                 "tuba_horn.py, the compensating tube (config/brass/tuba_comp.json), the "
                 "fingerings by playing (config/brass/tuba_chart.json), per note the lips' "
                 "path over the breath (scripts/brass/tuba_dynamics.py), the levels by sound "
                 "power (dB re 1 pW) at velocity 0 / 0.5 / 1 = pp / mf / ff.",
        "slide_m": d["slide_m"], "comp_loops_m": list(tuba_comp.frozen_comp()),
        "notes": notes,
    }  # fmt: skip
    CONFIG.write_text(json.dumps(cfg, indent=1, default=float), encoding="utf-8", newline="\n")
    print(f"-> {CONFIG} ({len(notes)} notes)")


def breath_for(row: dict, m: int, vel: float) -> tuple[float, float]:
    """(mouth pressure Pa, the lips' tension) at a velocity from a config row."""
    lw = float(np.interp(vel, row["vels"], row["target_lw"]))
    over = float(np.exp(np.interp(lw, row["lw"], np.log(row["over"]))))
    lip = float(np.interp(math.log(over), np.log(row["over"]), row["lip"]))
    return over * BREATH_K_PA_HZ * hz(m), lip * row["ratio"]


def _check(args):
    slide_m, m, keys, ratio, pa, vel, mx = args
    t, _horn, rad = tc.played(slide_m)
    r = th.held(m, ratio, pa, t, seconds=2.5, nl=1.0, radiation=rad, keys=keys, mass_x=mx)
    keep = {k: r.get(k) for k in ("speaks", "cents", "comb_c", "cyc_sd_db", "alt_db", "rad_db",
                                  "closed", "bands_db", "rad_h_db", "h1_under_db")}  # fmt: skip
    keep["steady"] = bool(r.get("speaks")) and bool(ls.steady(r))
    keep["lw"] = None if r.get("rad_db") is None else round(r["rad_db"] + LW_DB, 2)
    keep["mouth_pa"] = round(pa, 1)
    return m, vel, keep


def step_check(workers: int, notes=None) -> None:
    """Every note (or ``notes``, the rest kept from the stored check) held at five velocities."""
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    slide_m = float(cfg["slide_m"])
    tc.played(slide_m)
    jobs = []
    for m_s, row in cfg["notes"].items():
        m = int(m_s)
        if notes is not None and m not in notes:
            continue
        for v in CHECK_VELS:
            pa, ratio = breath_for(row, m, v)
            jobs.append((slide_m, m, tuple(row["keys"]), ratio, pa, v,
                         float(row.get("mass_x", 1.0))))  # fmt: skip
    print(f"{len(jobs)} held notes on the steepened bore", flush=True)
    out: dict = {}
    with ProcessPoolExecutor(workers) as ex:
        for m, v, r in ex.map(_check, jobs, chunksize=1):
            row = cfg["notes"][str(m)]
            r["target_lw"] = round(float(np.interp(v, row["vels"], row["target_lw"])), 2)
            out.setdefault(str(m), {})[str(v)] = r
    if notes is not None:
        out = merged("check", "notes", out)
    summ = {}
    for v in CHECK_VELS:
        rs = [(int(m), d[str(v)]) for m, d in out.items()]
        sp = [(m, r) for m, r in rs if r.get("speaks")]
        c = np.array([r["cents"] for _m, r in sp])
        miss = np.array([r["lw"] - r["target_lw"] for _m, r in sp])
        summ[str(v)] = {
            "notes": len(rs), "speak": len(sp), "steady": sum(r["steady"] for _m, r in sp),
            "cents_mean": round(float(c.mean()), 1),
            "cents_rms": round(float(np.sqrt(np.mean(c**2))), 1),
            "within_10": int(np.sum(np.abs(c) <= 10)),
            "level_miss_db_rms": round(float(np.sqrt(np.mean(miss**2))), 2),
            "unsteady": [tuba.name_of(m) for m, r in sp if not r["steady"]],
            "over_10c": [f"{tuba.name_of(m)} {r['cents']:+.0f}" for m, r in sp
                         if abs(r["cents"]) > 10],
            "silent": [tuba.name_of(m) for m, r in rs if not r.get("speaks")],
        }  # fmt: skip
        print(v, summ[str(v)], flush=True)
    save("check", {"vels": CHECK_VELS, "summary": summ,
                   "notes": dict(sorted(out.items(), key=lambda kv: int(kv[0])))})  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("steps", nargs="+", choices=("grid", "show", "path", "report", "write",
                                                 "check"))  # fmt: skip
    ap.add_argument("--notes", nargs="*")
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--rounds", type=int, default=1)
    a = ap.parse_args()
    ch = chart()["notes"]
    notes = (tuple(tuba.midi_of(n) for n in a.notes) if a.notes
             else tuple(sorted(int(m) for m in ch)))  # fmt: skip
    for step in a.steps:
        print(f"== {step}", flush=True)
        if step == "grid":
            step_grid(notes, a.workers)
        elif step == "show":
            grid = load("grid")["notes"]
            for m in notes:
                show_grid(m, grid[str(m)])
        elif step == "path":
            step_path(notes, a.workers, a.rounds)
        elif step == "report":
            step_report(notes)
        elif step == "write":
            step_write()
        else:
            step_check(a.workers, notes if a.notes else None)


if __name__ == "__main__":
    main()
