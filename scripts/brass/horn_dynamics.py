"""The horn's dynamic range, note by note: the lips following the breath
(docs/brass/HORN_PLAN.md "The dynamics"; the trumpet's method, scripts/brass/trumpet_dynamics.py).

One lip tension per note holds only near mf: softer the upper notes carry their lower octave,
louder the pitch leaves. A player moves the lips with the breath. Per hand and note this finds
the tension that keeps the note steady and in tune at each breath, and what it radiates:

    grid    every note x a tension grid x the breaths, on the linear bore (fast): pitch, steady
    path    per note the tension against the breath (in tune, steady, a margin from unsteady
            cells, no leaps), then those cells and their neighbours on the steepened bore:
            the sound power, the pitch, steady
    report  per note the range reached against measured players'
    write   config/brass/horn.json: per hand and note the valves, the tension at mf, the level
            for a velocity and the lips' path (breath, tension, level, the pitch's slope)

    uv run python scripts/brass/horn_dynamics.py STEP [STEP ...] [--hand normal] [--lip NAME]

-> reports/brass/horn/dynamics/<step>_<hand>.json, config/brass/horn.json (the first lip's; another
lip's files carry its name: ``--lip NAME`` -> ..._<hand>_<NAME>.json, config/brass/horn_<NAME>.json)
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

import horn_notes as hn  # noqa: E402

from tutti.brass import horn  # noqa: E402
from tutti.brass import horn_lab as lab  # noqa: E402
from tutti.brass import horn_radiation as hr  # noqa: E402
from tutti.brass import lip_soft as ls  # noqa: E402
from tutti.brass.brass import BREATH_K_PA_HZ, BREATH_MAX_PA, hz  # noqa: E402
from tutti.rooms.levels import WEINZIERL_2018  # noqa: E402

OUT = ROOT / "reports" / "brass" / "horn" / "dynamics"
# The breaths, x the players' mf pressure on the note (horn_lab.breath_mf_pa; a stopped horn's
# x horn_notes.BREATH_X more), and the lips' tensions (the opening's resonance over the note).
XS = (0.25, 0.32, 0.4, 0.5, 0.63, 0.8, 1.0, 1.25, 1.6, 2.0, 2.5, 3.2, 4.0)
RYS = tuple(round(0.90 + 0.025 * k, 4) for k in range(21))  # 0.90 .. 1.40
# The sound power from the level at the power's point (the sphere's rms at its distance):
# L_W = L_p + 10 log10(4 pi d^2).
LW_DB = 10 * math.log10(4 * math.pi * hr.POINTS["power"][0] ** 2)
JUMP_C = 0.5  # the path's cost per cent of tension moved between breaths, beyond FREE_C
FREE_C = 60.0  # the lips' move from one breath to the next that costs nothing
EDGE_C = 6.0  # the cost of a cell whose neighbour beyond is unsteady
GAP = 0.03  # the pitch's zero is read between steady cells at most this far apart in tension
CLOSE_C = 2.0  # a cell within this of pitch needs no refining
TUNE_C = 40.0  # a path's row counts as the note within this (the 5th resonance is 25-35 c flat)
ROOM_TUNE_C = 60.0  # a grid cell sounds the note within this (the next partial is 150 c off)
# design: a path's tension with no margin to the edge of the note's slot is worth this much
# pitch (``guarded``): the lips move inside while the pitch lost is less
GUARD_C = 10.0
# The dynamics on the velocity: pp 0, mf 0.5, ff 1, the level even in dB between (Iowa's
# hornist's mf sits halfway between his pp and ff in dB: a median 4.8 of 9.6 dB over 18 notes
# C4-F5). mf is the model's level at the players' mf pressure. The range: measured players'
# "as soft as possible" to "as loud as possible" average 85 to 112 dB of sound power, 27 dB
# (Weinzierl et al. 2018, Table I), so pp is 13.5 dB under mf and ff 13.5 dB over it, where
# the lips' path reaches (design: the halves), and no louder than their loudest note (114 dB).
VELS = (0.0, 0.5, 1.0)
HALF_RANGE_DB = 0.5 * (WEINZIERL_2018["horn"][2] - WEINZIERL_2018["horn"][3])
LOUDEST_LW_DB = WEINZIERL_2018["horn"][0]


def save(name: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}{lab.lip_tag()}.json").write_text(
        json.dumps(obj, indent=1, default=float), encoding="utf-8", newline="\n"
    )


def load(name: str):
    return json.loads((OUT / f"{name}{lab.lip_tag()}.json").read_text(encoding="utf-8"))


def breath_of(hand: str, m: int, x: float) -> float:
    return min(hn.BREATH_X.get(hand, 1.0) * x * lab.breath_mf_pa(m), BREATH_MAX_PA)


def over_of(hand: str, m: int, x: float) -> float:
    """The breath in the player's unit (x 7 Pa/Hz x f)."""
    return round(breath_of(hand, m, x) / (BREATH_K_PA_HZ * hz(m)), 4)


def _cell(args):
    hand, slide_m, m, ry, x, nl, lip = args
    if lab.LIP_NAME != lip:  # a pool started before the lips were chosen
        raise RuntimeError(f"the worker plays the lip {lab.LIP_NAME!r}, the job asks {lip!r}")
    geo = lab.geo_for(hand, slide_m)
    rad = lab.rad_for(geo, hn.HANDS[hand])
    r = lab.held(m, ry, breath_of(hand, m, x), seconds=1.0 if not nl else 1.2, nl=nl, geo=geo,
                 rad=rad, bands=False, fingers=hn.fingers_of(hand), hand=hand)  # fmt: skip
    keep = {k: r.get(k) for k in ("speaks", "cents", "cyc_sd_db", "alt_db", "rad_db")}
    keep["steady"] = bool(ls.steady(r))
    keep["lw"] = None if r.get("rad_db") is None else round(r["rad_db"] + LW_DB, 2)
    return m, ry, x, keep


def step_grid(hand: str, slide_m: float, notes, workers: int) -> None:
    geo = lab.geo_for(hand, slide_m)
    lab.ready(geo, lab.rad_for(geo, hn.HANDS[hand]), workers=4)  # the bell, once
    jobs = [(hand, slide_m, m, ry, x, 0.0, lab.LIP_NAME) for m in notes for ry in RYS
            for x in XS]  # fmt: skip
    try:
        res = load(f"grid_{hand}")["notes"]
    except FileNotFoundError:
        res = {}
    with ProcessPoolExecutor(workers) as ex:
        for m, ry, x, r in ex.map(_cell, jobs, chunksize=4):
            res.setdefault(str(m), {}).setdefault(str(ry), {})[str(x)] = r
    save(f"grid_{hand}", {"xs": XS, "rys": RYS, "slide_m": slide_m, "notes": res})
    for m in notes:
        show_grid(m, res[str(m)])


def show_grid(m: int, by: dict) -> None:
    print(f"{horn.name_of(m):4s} {m}; rows: tension, columns: breath x mf "
          + " ".join(f"{x:5.2f}" for x in XS))  # fmt: skip
    for ry in RYS:
        row = by[str(ry)]
        txt = " ".join(
            "    ." if not row[str(x)].get("speaks")
            else f"{row[str(x)]['cents']:+5.0f}" if row[str(x)]["steady"]
            else f"{row[str(x)]['cents']:+4.0f}*" if abs(row[str(x)]["cents"]) < 999 else "    *"
            for x in XS)  # fmt: skip
        print(f"  {ry:6.3f} {txt}")


def pick_path(by: dict) -> list[dict | None]:
    """Per breath the tension, on the linear grid (``trumpet_dynamics.pick_path``): the pitch's
    zero between two steady neighbours, else a steady cell with steady neighbours; chosen along
    the breaths by dynamic programming: |cents|, EDGE_C where the cell beyond is unsteady, and
    the tension's move from the breath before beyond FREE_C (JUMP_C per cent)."""
    cands: list[list[tuple[float, float]]] = []
    for x in XS:
        cs = []
        ok = [(ry, by[str(ry)][str(x)]) for ry in RYS]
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
    path: list[dict | None] = [None] * len(XS)
    if not live:
        return path
    k = int(np.argmin([c[0] for c in best[-1]]))
    for n in range(len(live) - 1, -1, -1):
        i = live[n]
        path[i] = {"x": XS[i], "ratio": round(cands[i][k][0], 5)}
        k = best[n][k][1]
    return path


def cells_run(hand: str, slide_m: float, cells: dict, want, workers: int) -> None:
    jobs = sorted({(hand, slide_m, m, round(ry, 5), x, 1.0, lab.LIP_NAME) for m, ry, x in want
                   if f"{m}|{ry:.5f}|{x}" not in cells})  # fmt: skip
    if not jobs:
        return
    print(f"  {len(jobs)} cells on the steepened bore", flush=True)
    with ProcessPoolExecutor(workers) as ex:
        for m, ry, x, r in ex.map(_cell, jobs, chunksize=2):
            # a cell that doesn't speak has no pitch: kept as unsteady so it isn't run again
            cells[f"{m}|{ry:.5f}|{x}"] = {
                "cents": r.get("cents") or 0.0, "lw": r.get("lw"),
                "steady": bool(r["steady"]) and r.get("cents") is not None}  # fmt: skip
    save(f"cells_{hand}", cells)


def cells_of(cells: dict, m: int, x: float) -> list[tuple[float, dict]]:
    out = []
    for key, c in cells.items():
        km, kr, kx = key.split("|")
        if int(km) == m and float(kx) == x:
            out.append((float(kr), c))
    return sorted(out, key=lambda t: t[0])


def zero_of(cs: list[tuple[float, dict]]) -> tuple[float, dict] | None:
    """The pitch's zero between two steady cells at most GAP apart in tension, the level read
    across; else the steady cell nearest pitch."""
    ok = [(ry, c) for ry, c in cs if c["steady"] and c["lw"] is not None]
    if not ok:
        return None
    best = min(ok, key=lambda t: abs(t[1]["cents"]))
    for (ra, a), (rb, b) in zip(ok[:-1], ok[1:], strict=True):
        if a["cents"] * b["cents"] <= 0 and a["cents"] != b["cents"] and rb - ra <= GAP:
            w = a["cents"] / (a["cents"] - b["cents"])
            return ra + w * (rb - ra), {"cents": 0.0, "lw": a["lw"] + w * (b["lw"] - a["lw"])}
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


# The edge passes at most (a guard, not physics: the passes end when no row wants a cell), and
# where a breath with no steady cell is looked at once more, in tension re the grid's (design).
GUARD_PASSES = 8
HOLE_STEPS = (-0.05, -0.0375, -0.025, 0.025, 0.0375)
# An edge counts as known within this much tension of where the margin ends (a guard, not
# physics: without it a row a hair inside its margin asked for one more cell every pass).
EDGE_TOL = 0.004
# Past an edge's cell the note is another partial's when it sounds further than this from the
# note (cents); the edge then costs GUARD_JUMP_C in place of GUARD_C (design: a held cell
# beside such an edge is steady, and the player's way into the note crossed it: F sharp 2 at
# mf 0.02 under one, the stopped A3 at mf on the last steady cell under one).
OTHER_C = 100.0
GUARD_JUMP_C = 20.0
# ``path --refine``: a row left further than REFINE_C from pitch by its margin has the edge
# it leans on looked for between the last steady cell and the first that doesn't hold the
# note, down to EDGE_RES of tension (design: a quarter of the grid's step, 11 c). The grid's
# step alone put the stopped horn's edges up to 43 c low: its B flat 3 at mf sat 12 c flat
# with steady cells 0.019 over the "last" one, D sharp 4 27 c flat with the same.
REFINE_C = 5.0
EDGE_RES = 0.00625
# A slot's edge found that finely counts as this far inside the first cell that doesn't hold
# the note (design: half the grid's step, where the grid's own last steady cell lies in the
# mean; with the edge at the finely found last steady cell a row that pays the edge's cost
# for its pitch sat 0.006 under a jump: the stopped A2 at ff sounded the next partial).
EDGE_BACK = 0.0125


def run_of(cs: list[tuple[float, dict]], ratio: float):
    """The steady cells around ``ratio`` with no unsteady cell between them (the stretch of the
    note's slot the steepened bore has shown), and the tensions of the unsteady cells known
    next under and over them (None: not run; an edge of the slot: past it the note is another
    partial's, or unsteady)."""
    good = [bool(c["steady"]) and c["lw"] is not None for _ry, c in cs]
    if not any(good):
        return [], None, None
    k0 = min((k for k in range(len(cs)) if good[k]), key=lambda k: abs(cs[k][0] - ratio))
    a = b = k0
    while a > 0 and good[a - 1]:
        a -= 1
    while b + 1 < len(cs) and good[b + 1]:
        b += 1
    return (cs[a : b + 1], cs[a - 1][0] if a > 0 else None,
            cs[b + 1][0] if b + 1 < len(cs) else None)  # fmt: skip


def guard_wants(cs: list[tuple[float, dict]], ratio: float, guard: float) -> list[float]:
    """The cells to run to know the slot's edges within ``guard`` of a tension: one over it
    where no steady cell reaches that far and no unsteady one is known nearer, one under it
    likewise."""
    run, lo_bad, hi_bad = run_of(cs, ratio)
    if not run:
        return []
    want = []
    t = EDGE_TOL
    if run[-1][0] < ratio + guard - t and (hi_bad is None or hi_bad > ratio + guard + t):
        want.append(round(ratio + guard, 5))
    if run[0][0] > ratio - guard + t and (lo_bad is None or lo_bad < ratio - guard - t):
        want.append(round(ratio - guard, 5))
    return want


def refine_wants(cs: list[tuple[float, dict]], ratio: float, cents: float,
                 guard: float) -> list[float]:  # fmt: skip
    """The cell to run where a row at ``ratio``, ``cents`` from pitch, is held off pitch by
    its margin: halfway between the slot's last steady cell on the side the pitch lies and
    the first cell known not to hold the note, while they are further apart than EDGE_RES."""
    run, lo_bad, hi_bad = run_of(cs, ratio)
    if not run or abs(cents) <= REFINE_C:
        return []
    top, bottom = run[-1][0], run[0][0]
    bot_in, top_in = edges_of(run, lo_bad, hi_bad, EDGE_BACK)
    if cents < 0 and hi_bad is not None and top_in - ratio <= guard + EDGE_TOL \
            and hi_bad - top > EDGE_RES + 1e-9:  # fmt: skip
        return [round((top + hi_bad) / 2, 5)]
    if cents > 0 and lo_bad is not None and ratio - bot_in <= guard + EDGE_TOL \
            and bottom - lo_bad > EDGE_RES + 1e-9:  # fmt: skip
        return [round((bottom + lo_bad) / 2, 5)]
    return []


def edge_cost(cs: list[tuple[float, dict]], bad: float | None) -> float:
    """What a full margin missing to the edge at the cell ``bad`` costs, cents of pitch."""
    c = next((c for ry, c in cs if ry == bad), None)
    jump = c is not None and c.get("cents") is not None and abs(c["cents"]) > OTHER_C
    return GUARD_JUMP_C if jump else GUARD_C


def edges_of(run, lo_bad: float | None, hi_bad: float | None, back: float):
    """(bottom, top) of the stretch a row may lie in: the run's steady cells, and no nearer
    than ``back`` to a cell known not to hold the note."""
    bot = run[0][0] if lo_bad is None else max(run[0][0], lo_bad + back)
    top = run[-1][0] if hi_bad is None else min(run[-1][0], hi_bad - back)
    if top < bot:  # a slot narrower than twice ``back``: its middle
        bot = top = min(max((bot + top) / 2, run[0][0]), run[-1][0])
    return bot, top


def guarded(cs: list[tuple[float, dict]], z: tuple[float, dict], guard: float,
            back: float = 0.0):  # fmt: skip
    """(tension, cents, level) of a row with a margin: the tension that costs least in
    |pitch| + ``GUARD_C`` x the share of ``guard`` missing to a known edge of the slot
    (``GUARD_JUMP_C`` at an edge past which the note is another partial's). A note in tune at
    its slot's very top moves inside it; a note flat at the top (the 5th resonance's) stays
    where it is nearest pitch. Pitch and level are read between the steady cells.
    ``back``: the edges as ``edges_of`` has them (``EDGE_BACK`` on a path whose edges were
    looked for finely; 0: the run's own last steady cells)."""
    ratio = z[0]
    run, lo_bad, hi_bad = run_of(cs, ratio)
    below, above = lo_bad is not None, hi_bad is not None
    if len(run) < 2 or not (below or above):
        return ratio, z[1]["cents"], z[1]["lw"]
    rs = np.array([ry for ry, _c in run])
    cents = np.array([float(c["cents"]) for _ry, c in run])
    lw = np.array([float(c["lw"]) for _ry, c in run])
    bot, top = edges_of(run, lo_bad, hi_bad, back)
    r = np.unique(np.concatenate([np.linspace(bot, top, 201), [min(max(ratio, bot), top)]]))
    edge = np.zeros(r.size)
    if above:
        edge = np.maximum(edge, edge_cost(cs, hi_bad) * np.clip(1 - (top - r) / guard, 0, 1))
    if below:
        edge = np.maximum(edge, edge_cost(cs, lo_bad) * np.clip(1 - (r - bot) / guard, 0, 1))
    off = np.abs(np.interp(r, rs, cents))
    cost = off + edge
    if abs(z[1]["cents"]) <= TUNE_C:  # a row that counts as the note stays one
        cost = np.where(off > TUNE_C, np.inf, cost)
    best = np.flatnonzero(cost <= cost.min() + 1e-9)
    k = int(best[np.argmin(np.abs(r[best] - ratio))])
    if abs(r[k] - ratio) < 1e-9:
        return ratio, z[1]["cents"], z[1]["lw"]
    return float(r[k]), float(np.interp(r[k], rs, cents)), float(np.interp(r[k], rs, lw))


def step_path(hand: str, notes, workers: int, xs=None, rounds: int = 1,
              guard: float = 0.0, refine: bool = False) -> None:  # fmt: skip
    """``xs``: the breaths whose cells are run on the steepened bore (default: the grid's;
    a cell there costs about 24 s, 17 x the linear bore's). ``rounds``: the secant's.
    ``guard``: the margin in tension a row keeps to a known edge of its slot where the pitch
    allows (``guarded``; 0: the tension nearest pitch, the first lips' stored path).
    ``refine``: the edges looked for more finely where the margin costs pitch
    (``refine_wants``)."""
    global XS
    g = load(f"grid_{hand}")
    grid, slide_m = g["notes"], float(g["slide_m"])
    XS = tuple(g["xs"])
    use = set(XS if not xs else xs)
    try:
        res = load(f"path_{hand}")["notes"]
    except FileNotFoundError:
        res = {}
    try:
        cells = load(f"cells_{hand}")
    except FileNotFoundError:
        cells = {}
    geo = lab.geo_for(hand, slide_m)
    lab.ready(geo, lab.rad_for(geo, hn.HANDS[hand]), workers=4)
    paths = {
        m: [p for p in pick_path(grid[str(m)]) if p is not None and p["x"] in use] for m in notes
    }
    first = [(m, p["ratio"] + d, p["x"]) for m, path in paths.items() for p in path
             for d in (-0.0125, 0.0, 0.0125)]  # fmt: skip
    cells_run(hand, slide_m, cells, first, workers)
    for _ in range(rounds):  # the secant, where the steepened bore's pitch isn't bracketed
        want = []
        for m, path in paths.items():
            for p in path:
                cs = cells_of(cells, m, p["x"])
                z = zero_of(cs)
                if z is not None and abs(z[1]["cents"]) > CLOSE_C:
                    nxt = secant(cs)
                    if nxt is not None:
                        want.append((m, nxt, p["x"]))
        if not want:
            break
        cells_run(hand, slide_m, cells, want, workers)
    # The slots' edges near the path. A cell run to find an edge can turn out steady and
    # nearer pitch, and the row moves onto it with nothing known past it (one pass left the
    # stopped horn's G sharp 3 and A3 a partial up at mf, G sharp 4 and A4 one down at p): so
    # the pass repeats until every row's own tension knows both sides.
    back = EDGE_BACK if refine else 0.0
    for k in range(GUARD_PASSES if guard > 0.0 else 0):
        want = []
        for m, path in paths.items():
            for p in path:
                cs = cells_of(cells, m, p["x"])
                z = zero_of(cs)
                if z is None:
                    if k == 0:  # no steady cell at this breath: look wider once
                        want += [(m, round(p["ratio"] + d, 5), p["x"]) for d in HOLE_STEPS]
                    continue
                row = guarded(cs, z, guard, back)
                at = {round(z[0], 5), round(row[0], 5)}
                want += [(m, ry, p["x"]) for r in at for ry in guard_wants(cs, r, guard)]
                if refine:
                    want += [(m, ry, p["x"]) for ry in refine_wants(cs, row[0], row[1], guard)]
        want = sorted(set(want))
        if not want:
            break
        cells_run(hand, slide_m, cells, want, workers)
    for m, path in paths.items():
        rows = []
        for p in path:
            cs = cells_of(cells, m, p["x"])
            z = zero_of(cs)
            row = {"x": p["x"], "over": over_of(hand, m, p["x"]), "grid_ratio": p["ratio"],
                   "steady": z is not None,
                   "cells": [[ry, c["cents"], c["lw"], c["steady"]] for ry, c in cs]}  # fmt: skip
            if z is not None:
                ratio, cents, lw = (z[0], z[1]["cents"], z[1]["lw"]) if guard <= 0.0 \
                    else guarded(cs, z, guard, back)  # fmt: skip
                row.update({"ratio": round(ratio, 5), "cents": round(cents, 1),
                            "lw": round(lw, 2), "pitch_ratio": round(z[0], 5)})  # fmt: skip
            else:
                row["ratio"] = p["ratio"]
            rows.append(row)
        res[str(m)] = rows
    by_note = dict(sorted(res.items(), key=lambda kv: int(kv[0])))
    save(f"path_{hand}", {"xs": sorted(use), "slide_m": slide_m, "guard": guard,
                          "refine": bool(refine), "notes": by_note})  # fmt: skip
    step_report(hand, notes)


def curve(rows: list[dict]) -> list[dict]:
    """The stretch of a note's path a player uses: steady, in tune, its level rising with the
    breath (a level has one breath), holding the players' mf breath, else the stretch nearest
    it (the top notes hold only from more breath than the mf law gives them)."""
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

    def far(run) -> tuple[float, int]:
        lo, hi = rows[run[0]]["x"], rows[run[1]]["x"]
        off = 0.0 if lo <= 1.0 <= hi else min(abs(math.log(lo)), abs(math.log(hi)))
        return off, run[0] - run[1]

    a, b = min(runs, key=far)
    return rows[a : b + 1]


def anchor(rows: list[dict]) -> dict:
    """The curve's row at mf: the players' mf breath, else the row nearest it."""
    return min(rows, key=lambda r: abs(math.log(r["x"])))


def targets(rows: list[dict]) -> list[float]:
    """The level (sound power, dB) at VELS: mf the path's at the players' mf pressure, pp and
    ff HALF_RANGE_DB under and over it where the path reaches, ff no louder than a player."""
    mf = anchor(rows)["lw"]
    top = min(rows[-1]["lw"], max(mf, LOUDEST_LW_DB))
    return [round(max(mf - HALF_RANGE_DB, rows[0]["lw"]), 2), round(mf, 2),
            round(min(mf + HALF_RANGE_DB, top), 2)]  # fmt: skip


def step_report(hand: str, notes) -> None:
    path = load(f"path_{hand}")["notes"]
    w = WEINZIERL_2018["horn"]
    print(f"{hand}: note | the path's reach, sound power dB (breath x mf) | mf | pp .. ff as "
          "played (range) | the tension's move (cents re mf's) | pitch worst")  # fmt: skip
    pps, ffs, mfs = [], [], []
    for m in notes:
        rows = curve(path.get(str(m), []))
        if not rows:
            print(f"  {horn.name_of(m):4s} {m}: no steady in-tune breath")
            continue
        t = targets(rows)
        pps.append(t[0])
        mfs.append(t[1])
        ffs.append(t[2])
        mf_r = anchor(rows)["ratio"]
        mv = [1200 * math.log2(r["ratio"] / mf_r) for r in rows]
        print(f"  {horn.name_of(m):4s} {m}: {rows[0]['lw']:5.1f} ({rows[0]['x']:.2f}x) .. "
              f"{rows[-1]['lw']:5.1f} ({rows[-1]['x']:.2f}x) | {t[1]:5.1f} | {t[0]:5.1f} .. "
              f"{t[2]:5.1f} ({t[2] - t[0]:4.1f}) | {mv[0]:+5.0f} .. {mv[-1]:+5.0f} | "
              f"{max(abs(r['cents']) for r in rows):4.1f} c", flush=True)  # fmt: skip
    if pps:
        print(f"as played: pp mean {np.mean(pps):.1f} dB (softest {min(pps):.1f}), mf "
              f"{np.mean(mfs):.1f}, ff mean {np.mean(ffs):.1f} (loudest {max(ffs):.1f}), range "
              f"median {np.median(np.subtract(ffs, pps)):.1f} dB; measured players "
              f"(Weinzierl 2018): pp mean {w[3]:.0f} (softest {w[1]:.0f}), ff mean {w[2]:.0f} "
              f"(loudest {w[0]:.0f}), {len(pps)} notes of {len(notes)}")  # fmt: skip


def slope_of(row: dict) -> float:
    """The pitch's move per cent of the lips' tension at the row's tension (the two steady cells
    of the steepened bore nearest it)."""
    ok = sorted(((ry, c) for ry, c, _lw, steady in row["cells"] if steady),
                key=lambda t: abs(t[0] - row["ratio"]))  # fmt: skip
    if len(ok) < 2 or ok[0][0] == ok[1][0]:
        return float("nan")
    return (ok[1][1] - ok[0][1]) / (1200 * math.log2(ok[1][0] / ok[0][0]))


def room_of(by: dict, row: dict, steep: bool = False) -> float:
    """How far (cents of the lips' tension) the row's tension lies under the top of the note's
    slot at its breath: the linear grid's highest tension that still sounds the note (within
    ROOM_TUNE_C; over it the next partial), read to the grid's step (43 c), so the true room
    is this to 43 c more. Negative: the path lies over the linear grid's top cell.
    ``steep``: the steepened bore's own highest steady cell where a cell over it is known not
    to hold the note (a path whose edges were looked for finely, ``path --refine``: its rows
    lie over the linear grid's top cell, and the bore that is played has the say)."""
    if steep:
        cs = [(c[0], {"cents": c[1], "lw": c[2], "steady": c[3]}) for c in row["cells"]]
        run, lo_bad, hi_bad = run_of(cs, row["ratio"])
        if run and hi_bad is not None:
            top = edges_of(run, lo_bad, hi_bad, EDGE_BACK)[1]
            return round(max(1200 * math.log2(top / row["ratio"]), 0.0), 1)
    ok = [ry for ry in sorted(float(k) for k in by)
          if by[str(ry)][str(row["x"])].get("speaks")
          and abs(by[str(ry)][str(row["x"])]["cents"]) <= ROOM_TUNE_C]  # fmt: skip
    if not ok:
        return 0.0
    k = int(np.argmin([abs(ry - row["ratio"]) for ry in ok]))
    while k + 1 < len(ok) and ok[k + 1] - ok[k] < 0.03:  # the run of cells holding the note
        k += 1
    return round(1200 * math.log2(ok[k] / row["ratio"]), 1)


def floor_of(by: dict, row: dict, steep: bool = False) -> float:
    """How far (cents of the lips' tension) the row's tension lies over the bottom of the
    note's slot at its breath: ``room_of`` the other way on the linear grid, and no further
    than the steepened bore's lowest steady cell where a cell under it is known not to hold
    the note."""
    ok = [ry for ry in sorted(float(k) for k in by)
          if by[str(ry)][str(row["x"])].get("speaks")
          and abs(by[str(ry)][str(row["x"])]["cents"]) <= ROOM_TUNE_C]  # fmt: skip
    if not ok:
        return 0.0
    k = int(np.argmin([abs(ry - row["ratio"]) for ry in ok]))
    while k > 0 and ok[k] - ok[k - 1] < 0.03:  # the run of cells holding the note
        k -= 1
    low = ok[k]
    cs = [(c[0], {"cents": c[1], "lw": c[2], "steady": c[3]}) for c in row["cells"]]
    run, lo_bad, hi_bad = run_of(cs, row["ratio"])
    if run and lo_bad is not None:
        low = max(low, edges_of(run, lo_bad, hi_bad, EDGE_BACK if steep else 0.0)[0])
    return round(1200 * math.log2(row["ratio"] / low), 1)


def step_write(hand: str) -> None:
    d = load(f"path_{hand}")
    grid = load(f"grid_{hand}")["notes"]
    config = lab.config_path()
    cfg = json.loads(config.read_text(encoding="utf-8")) if config.exists() else {"hands": {}}
    cfg["lip"] = lab.LIP_NAME
    fingers = hn.fingers_of(hand)
    geo = lab.geo_for(hand, d["slide_m"])
    own = {}
    if fingers is not None:  # a hand's own chart: its resonances' numbers
        ch = json.loads(hn.chart_file(hand).read_text(encoding="utf-8"))
        own = {int(m): v.get("partial") for m, v in ch["notes"].items()}
    notes = {}
    for m, rows in d["notes"].items():
        rows = curve(rows)
        if not rows:
            continue
        tab = anchor(rows)["ratio"]
        slopes = np.array([slope_of(r) for r in rows])
        good = np.isfinite(slopes) & (slopes > 0.02)
        slopes[~good] = np.median(slopes[good]) if good.any() else 0.3
        valves = lab.valves_for(int(m), fingers, geo.n_valves)
        notes[m] = {
            "valves": [int(k) + 1 for k in np.flatnonzero(valves)],
            "partial": own.get(int(m)) if fingers is not None else horn.CHART[int(m)][1],
            "ratio": tab,
            "vels": list(VELS),
            "target_lw": targets(rows),
            "over": [r["over"] for r in rows],
            "lip": [round(r["ratio"] / tab, 5) for r in rows],
            "lw": [r["lw"] for r in rows],
            "slope": [round(float(x), 3) for x in slopes],
            "room": [room_of(grid[m], r, bool(d.get("refine"))) for r in rows],
        }
        if d.get("guard"):  # a path with the edge margin: the slot's bottom too
            notes[m]["floor"] = [floor_of(grid[m], r, bool(d.get("refine"))) for r in rows]
        emb = lab.embouchure_of(int(m), hand)
        if emb != (lab.LIP.width_m, lab.LIP.mu_hz):  # the note's own embouchure: its fit's
            notes[m]["embouchure"] = list(emb)
    cfg["hands"][hand] = {"slide_m": d["slide_m"], "breath_x": hn.BREATH_X.get(hand, 1.0),
                          "notes": notes}  # fmt: skip
    if geo.f_loops_m is not None:  # the double horn: the F side's loops the fit was made on
        cfg["hands"][hand]["f_loops_m"] = list(geo.f_loops_m)
    config.write_text(json.dumps(cfg, indent=1, default=float), encoding="utf-8", newline="\n")
    print(f"-> {config} ({hand}: {len(notes)} notes)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("steps", nargs="+", choices=("grid", "show", "path", "report", "write"))
    ap.add_argument("--hand", default="normal", choices=sorted(hn.HANDS))
    ap.add_argument("--notes", nargs="*", type=int)
    ap.add_argument("--slide", type=float, help="the main slide's pull, m (the lips' own)")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--xs", nargs="*", type=float, help="path: the breaths run steepened")
    ap.add_argument("--rounds", type=int, default=1, help="path: the secant's rounds")
    ap.add_argument(
        "--guard",
        type=float,
        default=0.0,
        help="path: the margin in tension kept to a slot's edge (0: none)",
    )
    ap.add_argument(
        "--refine",
        action="store_true",
        help="path: look for a slot's edge more finely where the margin costs pitch",
    )
    ap.add_argument("--lip", choices=sorted(lab.LIPS), help="the lips (horn_lab.LIPS)")
    a = ap.parse_args()
    lab.use_lip(a.lip)  # before any pool: the workers read it at import
    if a.slide is None:
        a.slide = lab.GEO.slide_m
    notes = a.notes or list(lab.notes_for(a.hand))
    for step in a.steps:
        print(f"== {step}", flush=True)
        if step == "grid":
            step_grid(a.hand, a.slide, notes, a.workers)
        elif step == "show":
            grid = load(f"grid_{a.hand}")["notes"]
            for m in notes:
                show_grid(m, grid[str(m)])
        elif step == "path":
            step_path(a.hand, notes, a.workers, a.xs, a.rounds, a.guard, a.refine)
        elif step == "report":
            step_report(a.hand, notes)
        else:
            step_write(a.hand)


if __name__ == "__main__":
    main()
