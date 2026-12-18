"""The trumpet's dynamic range, note by note (docs/brass/TRUMPET_PLAN.md "The dynamic range").

The table gives one lip tension per note for every dynamic, and the breath's map stops where the
note at that tension is no longer steady or in tune (``trumpet_door_fit.py level``): the pp at the
grid's softest breath (0.8 x 7 Pa/Hz x f), the ff where the pitch has drifted 40 c. A trumpeter
moves the lips with the breath. This study finds, per note, the tension that keeps it steady and
in tune at each breath, from under pp to past ff:

    grid    every note x a tension grid x the breaths, on the linear bore (fast): pitch, steady
    path    per note the tension against the breath (in tune, steady, a margin from unsteady
            cells, no jumps), then those cells and their neighbours on the steepened bore at
            Fletcher & Tarnopolsky's point: dB(A), pitch, steady
    report  the range per note against GC's (F&T's Fig. 1): the pp and ff reached, the shortfall
    write   the dynamics into config/brass/trumpet.json ("dynamics": per note the breath, the
            tension's ratio to the table's, the level and the pitch's slope against the
            tension, for the vibrato)

    uv run python scripts/brass/trumpet_dynamics.py STEP [STEP ...] [--notes M ...]

-> reports/brass/trumpet/dynamics/<step>.json
"""

from __future__ import annotations

import argparse
import importlib.util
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

from tutti.brass import lip_soft as ls  # noqa: E402
from tutti.brass import radiation  # noqa: E402
from tutti.brass import trumpet as tr  # noqa: E402
from tutti.brass import trumpet_lab as lab  # noqa: E402
from tutti.brass import trumpet_tension as tension  # noqa: E402
from tutti.brass.brass import BREATH_MAX_PA, FS_SIM, hz  # noqa: E402


def _load(name: str, path: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / "brass" / path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


OUT = ROOT / "reports" / "brass" / "trumpet" / "dynamics"
# The breaths (x 7 Pa/Hz x f): trumpet_door_fit's, with the soft end below its 0.8.
OVERS = (0.4, 0.5, 0.63, 0.8, 1.0, 1.2, 1.4, 1.7, 2.0, 2.5, 3.2, 4.0, 5.0, 6.3, 8.0)
RYS = tuple(round(0.90 + 0.025 * k, 4) for k in range(21))  # 0.90 .. 1.40
FT_POINT = radiation.Radiation(point="ft_1m")
IN_TUNE_C = 10.0  # a cell counts as in tune within this (the pieces' spread is 7-10 c)
JUMP_C = 0.5  # the path's cost per cent of tension moved between breaths, beyond FREE_C
FREE_C = 60.0  # the lips' move from one breath to the next that costs nothing
EDGE_C = 6.0  # the cost of a cell whose neighbour beyond is unsteady
GAP = 0.03  # the pitch's zero is read between steady cells at most this far apart in tension
CLOSE_C = 2.0  # a cell within this of pitch needs no refining


def save(name: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(
        json.dumps(obj, indent=1, default=float), encoding="utf-8", newline="\n"
    )


def load(name: str):
    return json.loads((OUT / f"{name}.json").read_text(encoding="utf-8"))


def _cell(args):
    m, ry, over, nl, point = args
    pa = min(over * 7.0 * hz(m), BREATH_MAX_PA)
    o = pa / (7.0 * hz(m))
    if not point:
        r = ls.held(lab.lip_for(m), m, ry, o, seconds=1.0, nl=nl, bands=False)
        r["steady"] = ls.steady(r)
        return m, ry, over, r
    r = ls.held(lab.lip_for(m), m, ry, o, seconds=1.2, nl=nl, rad=FT_POINT, keep=True, bands=False)
    out = r.pop("out")
    x = out["radiated"][int(0.5 * FS_SIM) :]
    df = _load("df", "trumpet_door_fit.py")
    r["dba"] = round(df.a_weighted_db(x, FS_SIM), 2) if np.all(np.isfinite(x)) else None
    r["steady"] = ls.steady(r)
    r["over"] = round(o, 4)
    return m, ry, over, r


def step_grid(notes, workers: int) -> None:
    jobs = [(m, ry, o, 0.0, False) for m in notes for ry in RYS for o in OVERS]
    try:
        res = load("grid")["notes"]
    except FileNotFoundError:
        res = {}
    with ProcessPoolExecutor(workers) as ex:
        for m, ry, o, r in ex.map(_cell, jobs, chunksize=8):
            keep = {k: r.get(k) for k in ("speaks", "cents", "cyc_sd_db", "alt_db", "rad_db",
                                          "steady")}  # fmt: skip
            res.setdefault(str(m), {}).setdefault(str(ry), {})[str(o)] = keep
    save("grid", {"overs": OVERS, "rys": RYS, "notes": res})
    for m in notes:
        show_grid(m, res[str(m)])


def show_grid(m: int, by: dict) -> None:
    tab = tension.table()[m]["ratio"]
    print(f"{tr.name_of(m + 2):4s} {m} (table {tab}); rows: tension ratio, columns: breath "
          + " ".join(f"{o:5.2f}" for o in OVERS))  # fmt: skip
    for ry in RYS:
        row = by[str(ry)]
        txt = " ".join(
            "    ." if not row[str(o)].get("speaks")
            else f"{row[str(o)]['cents']:+5.0f}" if row[str(o)]["steady"]
            else f"{row[str(o)]['cents']:+4.0f}*" if abs(row[str(o)]["cents"]) < 999 else "    *"
            for o in OVERS)  # fmt: skip
        print(f"  {ry:6.3f}{'<' if abs(ry - tab) < 0.0126 else ' '} {txt}")


def pick_path(m: int, by: dict) -> list[dict | None]:
    """Per breath the tension, on the linear grid: the pitch's zero between two steady
    neighbours on the tension's grid, else a steady cell with steady neighbours; chosen along the
    breaths by dynamic programming: |cents|, EDGE_C where the cell beyond is unsteady (a margin
    from the regime above or below), and the tension's move from the breath before beyond
    FREE_C (JUMP_C per cent: the lips move with the breath, but not in leaps)."""
    cands: list[list[tuple[float, float]]] = []  # per over: (ratio, cost)
    for o in OVERS:
        cs = []
        ok = [(ry, by[str(ry)][str(o)]) for ry in RYS]

        flags = [bool(c["steady"]) for _ry, c in ok]

        def steady(k: int, flags=flags) -> bool:
            return 0 <= k < len(flags) and flags[k]

        for k in range(len(ok) - 1):
            (ra, a), (rb, b) = ok[k], ok[k + 1]
            if steady(k) and steady(k + 1) and a["cents"] * b["cents"] <= 0 \
                    and a["cents"] != b["cents"]:  # fmt: skip
                w = a["cents"] / (a["cents"] - b["cents"])
                edge = EDGE_C * ((not steady(k - 1)) + (not steady(k + 2)))
                cs.append((ra + w * (rb - ra), edge))
        for k, (ry, c) in enumerate(ok):
            if steady(k) and steady(k - 1) and steady(k + 1):
                cs.append((ry, abs(float(c["cents"]))))
        if not cs:
            cs = [(ry, abs(float(c["cents"])) + 2 * EDGE_C) for ry, c in ok if c["steady"]]
        cands.append(cs)
    best: list[list[tuple[float, int]]] = []
    live = [i for i, cs in enumerate(cands) if cs]
    for n, i in enumerate(live):
        row = []
        for ry, base in cands[i]:
            if n == 0:
                row.append((base, -1))
                continue
            j = live[n - 1]
            costs = [best[n - 1][k][0]
                     + JUMP_C * max(0.0, abs(1200 * math.log2(ry / cands[j][k][0])) - FREE_C)
                     for k in range(len(cands[j]))]  # fmt: skip
            kk = int(np.argmin(costs))
            row.append((base + costs[kk], kk))
        best.append(row)
    path: list[dict | None] = [None] * len(OVERS)
    if not live:
        return path
    k = int(np.argmin([c[0] for c in best[-1]]))
    for n in range(len(live) - 1, -1, -1):
        i = live[n]
        path[i] = {"over": OVERS[i], "ratio": round(cands[i][k][0], 5)}
        k = best[n][k][1]
    return path


def eff_over(m: int, over: float) -> float:
    """The breath as it is blown (the player's ceiling, BREATH_MAX_PA)."""
    return round(min(over * 7.0 * hz(m), BREATH_MAX_PA) / (7.0 * hz(m)), 4)


def cells_load() -> dict:
    """The steepened bore's cells so far: "note|ratio|breath" -> cents, dB(A), steady."""
    try:
        return load("cells")
    except FileNotFoundError:
        pass
    cells = {}
    try:  # the first pass kept them in its rows
        for m, rows in load("path")["notes"].items():
            for r in rows:
                for ry, cents, dba, steady in r.get("cells", []):
                    cells[f"{m}|{ry:.5f}|{r['over']:.4f}"] = {
                        "cents": cents, "dba": dba, "steady": steady}  # fmt: skip
    except FileNotFoundError:
        pass
    return cells


def cells_run(cells: dict, want: list[tuple[int, float, float]], workers: int) -> None:
    jobs = sorted({(m, round(ry, 5), o, 1.0, True) for m, ry, o in want
                   if f"{m}|{ry:.5f}|{o:.4f}" not in cells})  # fmt: skip
    if not jobs:
        return
    print(f"  {len(jobs)} cells on the steepened bore", flush=True)
    with ProcessPoolExecutor(workers) as ex:
        for m, ry, o, r in ex.map(_cell, jobs, chunksize=2):
            # a cell that doesn't speak has no pitch: kept as unsteady so it isn't run again
            cells[f"{m}|{ry:.5f}|{o:.4f}"] = {
                "cents": r.get("cents", 0.0), "dba": r.get("dba"),
                "steady": bool(r["steady"]) and "cents" in r}  # fmt: skip
    save("cells", cells)


def cells_of(cells: dict, m: int, o: float) -> list[tuple[float, dict]]:
    out = []
    for key, c in cells.items():
        km, kr, ko = key.split("|")
        if int(km) == m and abs(float(ko) - o) < 1e-6:
            out.append((float(kr), c))
    return sorted(out, key=lambda t: t[0])


def zero_of(cs: list[tuple[float, dict]]) -> tuple[float, dict] | None:
    """The pitch's zero between two steady cells at most GAP apart in tension, the level read
    across; else the steady cell nearest pitch."""
    ok = [(ry, c) for ry, c in cs if c["steady"] and c["dba"] is not None]
    if not ok:
        return None
    best = min(ok, key=lambda t: abs(t[1]["cents"]))
    for (ra, a), (rb, b) in zip(ok[:-1], ok[1:], strict=True):
        if a["cents"] * b["cents"] <= 0 and a["cents"] != b["cents"] and rb - ra <= GAP:
            w = a["cents"] / (a["cents"] - b["cents"])
            return ra + w * (rb - ra), {"cents": 0.0, "dba": a["dba"] + w * (b["dba"] - a["dba"])}
    return best


def secant(cs: list[tuple[float, dict]]) -> float | None:
    """The next tension to try where the pitch's zero isn't bracketed yet."""
    ok = sorted(((ry, c) for ry, c in cs if c["steady"]), key=lambda t: abs(t[1]["cents"]))
    if len(ok) < 2 or abs(ok[0][1]["cents"]) <= CLOSE_C:
        return None
    (ra, a), (rb, b) = ok[0], ok[1]
    if a["cents"] == b["cents"] or (a["cents"] - b["cents"]) * (ra - rb) <= 0:
        return None  # the pitch doesn't rise with the tension here
    step = -a["cents"] * (rb - ra) / (b["cents"] - a["cents"])
    return round(ra + float(np.clip(step, -0.04, 0.04)), 5)


# The soft end's search (step_path; design): a softest in-tune row more than SOFT_PP_DB over
# GC's range carried on to ppp has a breath tried under it, at most SOFT_STEPS times, not where
# a row below that didn't play is within SOFT_GAP of it, nor under SOFT_OVER_MIN x 7 Pa/Hz x f.
SOFT_PP_DB = 0.5
SOFT_STEPS = 4
SOFT_GAP = 1.06
SOFT_OVER_MIN = 0.2


def refine(cells: dict, rows_of: dict, workers: int) -> None:
    for _ in range(4):  # the secant, where the steepened bore's pitch isn't bracketed
        want = []
        for m, by in rows_of.items():
            for o in by:
                cs = cells_of(cells, m, o)
                z = zero_of(cs)
                if z is not None and abs(z[1]["cents"]) > CLOSE_C:
                    nxt = secant(cs)
                    if nxt is not None:
                        want.append((m, nxt, o))
        if not want:
            break
        cells_run(cells, want, workers)


def path_rows(m: int, by: dict, cells: dict) -> list[dict]:
    rows = []
    for o, p in sorted(by.items()):
        cs = cells_of(cells, m, o)
        z = zero_of(cs)
        row = {"over": o, "grid_ratio": p["grid_ratio"], "steady": z is not None,
               "cells": [[ry, c["cents"], c["dba"], c["steady"]] for ry, c in cs]}  # fmt: skip
        if z is not None:
            row.update({"ratio": round(z[0], 5), "cents": round(z[1]["cents"], 1),
                        "dba": round(z[1]["dba"], 2)})  # fmt: skip
        else:
            row["ratio"] = p["grid_ratio"]
        rows.append(row)
    return rows


def step_path(notes, workers: int) -> None:
    grid = load("grid")["notes"]
    try:
        res = load("path")["notes"]
    except FileNotFoundError:
        res = {}
    paths = {m: [p for p in pick_path(m, grid[str(m)]) if p is not None] for m in notes}
    for path in paths.values():
        for p in path:
            p["grid_ratio"] = p["ratio"]
    radiation.bem(FT_POINT)  # the BEM once, before the workers
    cells = cells_load()
    rows_of = {m: {eff_over(m, p["over"]): p for p in path} for m, path in paths.items()}
    cells_run(cells, [(m, p["grid_ratio"] + d, o) for m, by in rows_of.items()
                      for o, p in by.items() for d in (-0.0125, 0.0, 0.0125)], workers)  # fmt: skip
    refine(cells, rows_of, workers)
    t_soft = {}
    for m in rows_of:
        t = lab.config()["breath"][str(m)]["target_dba"]
        t_soft[m] = t[0] + lab.DYNAMICS["ppp"] * (t[-1] - t[0])
    for _ in range(SOFT_STEPS):
        # the soft end: a note whose softest in-tune row is over GC's range carried on to ppp
        # (trumpet_lab.breath_pa holds the breath at that row, so ppp would be no softer) has a
        # breath tried under it, the row found there as the others are: halfway (in log) to a
        # row below that didn't play, else a grid step down. The wide, light lips radiate
        # 10-25 dB more at 0.40 x than the one-width lips on the low notes, and C#4 at 0.40 x
        # wavers where 0.45 x is in tune.
        more = {}
        for m, by in rows_of.items():
            rows = path_rows(m, by, cells)
            kept = curve(rows)
            if not kept or kept[0]["dba"] <= t_soft[m] + SOFT_PP_DB:
                continue
            lo = kept[0]
            below = [r["over"] for r in rows if r["over"] < lo["over"]]
            if below and lo["over"] / max(below) < SOFT_GAP:
                continue  # a hole under the row: the note plays no softer in tune
            o = math.sqrt(lo["over"] * max(below)) if below else lo["over"] * OVERS[0] / OVERS[1]
            o = eff_over(m, o)
            if o in by or o < SOFT_OVER_MIN:
                continue
            more[m] = o
            by[o] = {"over": o, "grid_ratio": lo["ratio"]}
        if not more:
            break
        cells_run(cells, [(m, rows_of[m][o]["grid_ratio"] + d, o) for m, o in more.items()
                          for d in (-0.0125, 0.0, 0.0125)], workers)  # fmt: skip
        refine(cells, {m: {o: rows_of[m][o]} for m, o in more.items()}, workers)
    for m, by in rows_of.items():
        res[str(m)] = path_rows(m, by, cells)
    save("path", {"overs": OVERS, "notes": dict(sorted(res.items(), key=lambda kv: int(kv[0])))})
    step_report(notes)


def curve(rows: list[dict]) -> list[dict]:
    """The steady, in-tune stretch of a note's path around mf, its level rising with the breath
    (a level has one breath)."""
    ok = [r for r in rows if r.get("steady") and abs(r["cents"]) <= 25.0]
    keep: list[dict] = []
    for r in ok:
        if not keep or r["dba"] > keep[-1]["dba"] + 0.1:
            keep.append(r)
    return keep


def step_report(notes) -> None:
    path = load("path")["notes"]
    cfg = lab.config()
    short_pp, short_ff = [], []
    print("note: GC's pp .. ff dB(A) | reached pp .. ff (breath x) | short of pp / ff | the "
          "tension's move pp .. ff (cents re the table's) | pitch worst")  # fmt: skip
    for m in notes:
        rows = curve(path[str(m)])
        t = cfg["breath"][str(m)]["target_dba"]
        if not rows:
            print(f"  {tr.name_of(m + 2):4s} {m}: no steady cell")
            continue
        tab = tension.table()[m]["ratio"]
        lo, hi = rows[0], rows[-1]
        s_pp, s_ff = max(0.0, lo["dba"] - t[0]), max(0.0, t[-1] - hi["dba"])
        short_pp.append(s_pp)
        short_ff.append(s_ff)
        mv = [1200 * math.log2(r["ratio"] / tab) for r in rows]
        print(f"  {tr.name_of(m + 2):4s} {m}: {t[0]:5.1f} .. {t[-1]:5.1f} | {lo['dba']:5.1f} "
              f"({lo['over']:.2f}x) .. {hi['dba']:5.1f} ({hi['over']:.2f}x) | "
              f"{s_pp:4.1f} / {s_ff:4.1f} | {mv[0]:+5.0f} .. {mv[-1]:+5.0f} | "
              f"{max(abs(r['cents']) for r in rows):4.1f} c", flush=True)  # fmt: skip
    print(f"short of GC's pp: median {np.median(short_pp):.1f} dB, worst {max(short_pp):.1f}; "
          f"of his ff: median {np.median(short_ff):.1f}, worst {max(short_ff):.1f}; notes with "
          f"the whole range {sum(a < 1 and b < 1 for a, b in zip(short_pp, short_ff, strict=True))}"
          f" of {len(short_pp)}")  # fmt: skip


def slope_of(row: dict) -> float:
    """The pitch's move per cent of the lips' tension at the row's tension (the two steady cells
    of the steepened bore nearest it)."""
    ok = sorted(((ry, c) for ry, c, _dba, steady in row["cells"] if steady),
                key=lambda t: abs(t[0] - row["ratio"]))  # fmt: skip
    if len(ok) < 2 or ok[0][0] == ok[1][0]:
        return float("nan")
    return (ok[1][1] - ok[0][1]) / (1200 * math.log2(ok[1][0] / ok[0][0]))


# The lips the player's intonation draws were sized on (at mf, against URMP's pitch spread):
# the one-width fit, kept beside the config (trumpet_lab.draw_x).
DRAWS_SIZED_ON = lab.CONFIG.with_name("trumpet_narrow.json")


def slope_at_mf(cfg: dict, dyn: dict, m: str) -> float:
    """A note's pitch move per cent of the lips' tension at its mf breath, along its path."""
    row = cfg["breath"][m]
    t = float(np.interp(lab.DYNAMICS["mf"], row["vels"], row["target_dba"]))
    o = float(np.exp(np.interp(t, dyn["dba"], np.log(dyn["over"]))))
    return float(np.interp(math.log(o), np.log(dyn["over"]), dyn["slope"]))


def step_write(check: bool = False) -> None:
    path = load("path")["notes"]
    cfg = json.loads(lab.CONFIG.read_text(encoding="utf-8"))
    dyn = {}
    for m, rows in path.items():
        rows = curve(rows)
        tab = cfg["table"][m]["ratio"]
        slopes = np.array([slope_of(r) for r in rows])
        good = np.isfinite(slopes) & (slopes > 0.02)
        slopes[~good] = np.median(slopes[good])  # a row without two steady cells: the note's
        dyn[m] = {"over": [r["over"] for r in rows],
                  "lip": [round(r["ratio"] / tab, 5) for r in rows],
                  "dba": [r["dba"] for r in rows],
                  "slope": [round(float(x), 3) for x in slopes]}  # fmt: skip
    # a note off the lip's own embouchure keeps the draws' pitch spread of the lips they were
    # sized on: its slope at mf there over its slope now, never widened
    sized = json.loads(DRAWS_SIZED_ON.read_text(encoding="utf-8"))
    own = (lab.LIP.width_m, lab.LIP.mu_hz)
    for m, d in dyn.items():
        if lab.embouchure_of(int(m)) == own:
            continue
        was = slope_at_mf(sized, sized["dynamics"][m], m)
        now = slope_at_mf(cfg, d, m)
        d["draw_x"] = round(min(1.0, was / max(now, 0.05)), 3)
    if check:
        same = cfg.get("dynamics") == dyn
        print("config/brass/trumpet.json's dynamics", "are current" if same else "ARE STALE")
        raise SystemExit(0 if same else 1)
    cfg["dynamics"] = dyn
    lab.CONFIG.write_text(json.dumps(cfg, indent=1), encoding="utf-8", newline="\n")
    print(f"-> {lab.CONFIG} (dynamics: {len(dyn)} notes)")


DYNS = ("pp", "p", "mp", "mf", "f", "ff")
# The check's players: the lips following the breath with nothing random, the same as the
# player plays (its intonation draws and wanders, two seeds), and the table's one tension.
PLAYERS = {
    "follow": ({"swell_db": 0.0, "breath_wander": 0.0, "lip_wander_cents": 0.0,
                "lip_scatter_cents": 0.0}, (1,)),
    "player": ({}, (1, 2)),
    "fixed_player": ({"lips_follow_breath": False}, (1, 2)),
    "fixed": ({"swell_db": 0.0, "breath_wander": 0.0, "lip_wander_cents": 0.0,
               "lip_scatter_cents": 0.0, "lips_follow_breath": False}, (1,)),
}  # fmt: skip


def _played(args):
    who, m, dyn, seed = args
    from dataclasses import replace

    from tutti.brass import trumpet_player as tp

    over, _seeds = PLAYERS[who]
    ln = [tp.LineNote(m, 0.2, 1.2, False, lab.DYNAMICS[dyn])]
    moves: list = []
    ctl = tp.controls(ln, tension.chart(), 1.7, replace(tp.EXACT, **over), seed, moves)
    horn, net = lab.net_for()
    y = tp.simulate(horn, ctl, moves, net, nl=1.0, radiation=FT_POINT)["radiated"]
    if not np.all(np.isfinite(y)):
        return who, m, dyn, seed, None
    df = _load("df", "trumpet_door_fit.py")
    h = tension.note_health(y, FS_SIM, [(0.2, m, 1.2)])[0]
    from tutti.performance import align

    tk = align.pitch_track(y, FS_SIM, fmin=140.0, fmax=1500.0, hop_s=0.01)
    sel = (tk.t_s >= 0.6) & (tk.t_s <= 1.3) & np.isfinite(tk.midi)
    cents = float(100 * (np.median(tk.midi[sel]) - m)) if sel.any() else float("nan")
    return who, m, dyn, seed, {
        "dba": round(df.a_weighted_db(y[int(0.6 * FS_SIM) : int(1.3 * FS_SIM)], FS_SIM), 2),
        "cents": round(cents, 1), "on_pitch": h["on_pitch"], "steady": h["steady"],
        "cyc_sd_db": h["cyc_sd_db"]}  # fmt: skip


def step_check(notes, workers: int, who: list[str]) -> None:
    """Every note held at pp .. ff through the player, at F&T's point: the level against
    GC's, the pitch, whether it is the note and steady."""
    radiation.bem(FT_POINT)
    jobs = [(w, m, d, s) for w in who for m in notes for d in DYNS for s in PLAYERS[w][1]]
    with ProcessPoolExecutor(workers) as ex:
        got = list(ex.map(_played, jobs, chunksize=2))
    try:
        res = load("check")
    except FileNotFoundError:
        res = {}
    for w, m, d, s, r in got:
        res.setdefault(w, {}).setdefault(str(m), {}).setdefault(d, {})[str(s)] = r
    save("check", res)
    show_check(who)


def show_check(who: list[str]) -> None:
    res = load("check")
    cfg = lab.config()
    for w in who:
        print(f"== {w}: per dynamic, the level re GC's (median, worst), the pitch (rms, worst), "
              "notes not on pitch, notes unsteady")  # fmt: skip
        ranges, want = [], []
        for d in DYNS:
            err, cents, off, uns, n = [], [], [], [], 0
            for m, by in res[w].items():
                row = cfg["breath"][m]
                t = float(np.interp(lab.DYNAMICS[d], row["vels"], row["target_dba"]))
                for s, r in by[d].items():
                    n += 1
                    if r is None or r["on_pitch"] < tension.ON_PITCH:
                        off.append(f"{m}/s{s}")
                        continue
                    err.append(r["dba"] - t)
                    cents.append(r["cents"])
                    if not r["steady"]:
                        uns.append(f"{m}/s{s}")
            print(f"  {d:3s} level {np.median(err):+5.1f} dB (worst {max(err, key=abs):+5.1f}), "
                  f"pitch {np.sqrt(np.mean(np.square(cents))):4.1f} c rms (worst "
                  f"{max(cents, key=abs):+5.1f}); off pitch {len(off)} of {n} {off[:8]}; "
                  f"unsteady {len(uns)} {uns[:8]}")  # fmt: skip
        for m, by in res[w].items():
            a, b = by["pp"].get("1"), by["ff"].get("1")
            if a and b:
                t = cfg["breath"][m]["target_dba"]
                ranges.append(b["dba"] - a["dba"])
                want.append(t[-1] - t[0])
        gap = np.subtract(ranges, want)
        print(f"  the range pp to ff: median {np.median(ranges):.1f} dB (GC's "
              f"{np.median(want):.1f}), per note re GC's {np.median(gap):+.1f} (from "
              f"{min(gap):+.1f} to {max(gap):+.1f})")  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("steps", nargs="+",
                    choices=("grid", "path", "report", "write", "show", "check"))  # fmt: skip
    ap.add_argument("--who", nargs="*", default=list(PLAYERS), choices=list(PLAYERS))
    ap.add_argument("--notes", nargs="*", type=int)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--check", action="store_true", help="write: compare instead")
    a = ap.parse_args()
    notes = a.notes or list(tr.NOTES)
    for step in a.steps:
        print(f"== {step}", flush=True)
        if step == "grid":
            step_grid(notes, a.workers)
        elif step == "show":
            grid = load("grid")["notes"]
            for m in notes:
                show_grid(m, grid[str(m)])
        elif step == "path":
            step_path(notes, a.workers)
        elif step == "check":
            step_check(notes, a.workers, a.who)
        elif step == "report":
            step_report(notes)
        else:
            step_write(a.check)


if __name__ == "__main__":
    main()
