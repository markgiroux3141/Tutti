"""The trombone's dynamics, first pass (TROMBONE_PLAN.md T7): every note at its position over a
grid of breaths and lip tensions, read as sound power and pitch.

    uv run python scripts/brass/trombone_dynamics.py grid [--workers 6]
    uv run python scripts/brass/trombone_dynamics.py summary
    uv run python scripts/brass/trombone_dynamics.py path [--nl]
    uv run python scripts/brass/trombone_dynamics.py steep [--workers 6]   # the steepened bore

``grid``: each note of the chart (E2-F5, at the extension ``trombone_notes.py positions`` found)
held 1 s at breaths ``BREATHS`` x the mf law and lip tensions ``RYS`` (the opening's resonance
over the note), on the linear bore (no steepening yet). ``summary``: per note and breath, the
tension closest to pitch among the steady ones (the lips following the breath, as the trumpet's
and the horn's), its sound power (the sphere's rms at 1.524 m + 10 log10(4 pi 1.524^2), as
horn_dynamics.LW_DB) against TU Berlin's trombonist's pp and ff (``trombone_tuberlin.py``).

``path``: per note, the level from pp to ff (velocity 0 to 1): pp and ff TU Berlin's
trombonist's sound power by note (linear in MIDI between his twelve notes), mf (0.5) the level at
the mf breath (Boutin's players' pressure, the law above it); the breath for a level and the lips'
tension for a breath by interpolation on the summary's rows (log breath). Where his ff lies past
our loudest steady row the path ends there and says by how much (``ff_short_db``).

``steep``: the same on the steepened bore (``nl`` 1, the horn's; ~30 s a note, 30 x the linear
bore's): per note and breath (``BREATHS_NL``) the lips' tension by secant steps on the pitch from
the linear summary's (``RATIO_SLOPE_C``; at most ``STEEP_TRIES`` notes, the closest steady one
kept), written as a summary (summary_nl.json) that ``path --nl`` reads (path_nl.json).

-> reports/brass/trombone/dynamics/ (grid.json, summary.json, path.json, *_nl.json)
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

from tutti.brass import lip_soft as ls  # noqa: E402
from tutti.brass import trombone as tb  # noqa: E402
from tutti.brass import trombone_lab as lab  # noqa: E402

OUT = ROOT / "reports" / "brass" / "trombone" / "dynamics"
NOTES_DIR = ROOT / "reports" / "brass" / "trombone" / "notes"
POINT = "power"
LW_DB = 10 * math.log10(4 * math.pi * 1.524**2)  # horn_dynamics.LW_DB
BREATHS = (0.3, 0.45, 0.6, 0.8, 1.0, 1.3, 1.7, 2.2, 2.8, 3.5, 4.5)
RYS = tuple(round(1.0 + 0.025 * k, 3) for k in range(17))  # 1.0 .. 1.4


def positions() -> dict:
    return json.loads((NOTES_DIR / "positions.json").read_text(encoding="utf-8"))["notes"]


def _cell(args):
    m, e, ry, b = args
    r = lab.held(m, ry, e, b * lab.breath_mf_pa(m), seconds=1.0, point=POINT, bands=False)
    keep = {k: r.get(k) for k in ("speaks", "cents", "closed", "cyc_sd_db", "alt_db", "rad_db")}
    keep["steady"] = bool(ls.steady(r)) if r.get("speaks") else False
    keep["lw"] = None if r.get("rad_db") is None else round(r["rad_db"] + LW_DB, 2)
    return m, ry, b, keep


def step_grid(workers: int, notes: list[str] | None = None) -> None:
    """``notes``: only these, merged into grid.json (the rest kept)."""
    pos = positions()
    if notes:
        pos = {m: v for m, v in pos.items() if tb.name_of(int(m)) in notes}
    lab.ready(lab.GEO, POINT)
    jobs = [(int(m), float(v["ext_m"]), ry, b) for m, v in pos.items() for ry in RYS
            for b in BREATHS]  # fmt: skip
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_cell, jobs, chunksize=4))
    out = {}
    gf = OUT / "grid.json"
    if notes and gf.exists():
        out = json.loads(gf.read_text(encoding="utf-8"))["cells"]
        for m in {str(j[0]) for j in jobs}:
            out.pop(m, None)
    for m, ry, b, keep in rows:
        out.setdefault(str(m), []).append([ry, b, keep])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "grid.json").write_text(
        json.dumps({"lip": lab.LIP_NAME, "rys": RYS, "breaths": BREATHS, "cells": out}),
        encoding="utf-8",
    )
    print(f"{len(rows)} cells")


def step_summary() -> None:
    g = json.loads((OUT / "grid.json").read_text(encoding="utf-8"))
    tub = json.loads((ROOT / "reports/brass/trombone/tuberlin.json").read_text(encoding="utf-8"))
    tub = tub["notes"]
    out = {}
    for m, cells in sorted(g["cells"].items(), key=lambda kv: int(kv[0])):
        name = tb.name_of(int(m))
        row = []
        for b in g["breaths"]:
            ok = [(ry, c) for ry, bb, c in cells if bb == b and c["steady"]
                  and c["cents"] is not None and abs(c["cents"]) < 30]  # fmt: skip
            if not ok:
                row.append({"breath_x": b, "ratio": None})
                continue
            ry, c = min(ok, key=lambda t: abs(t[1]["cents"]))
            row.append({"breath_x": b, "ratio": ry, "cents": c["cents"], "lw": c["lw"],
                        "closed": c["closed"]})  # fmt: skip
        t = tub.get(name, {})
        out[name] = {"rows": row, "tu_pp": t.get("pp", {}).get("lw_db"),
                     "tu_ff": t.get("ff", {}).get("lw_db")}  # fmt: skip
        lws = " ".join(f"{r['lw']:.0f}" if r.get("lw") else "--" for r in row)
        print(f"{name:4s} TU pp {out[name]['tu_pp']} ff {out[name]['tu_ff']} | {lws}")
    (OUT / "summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")


VELS = (0.0, 0.25, 0.5, 0.75, 1.0)
BREATHS_NL = (0.3, 0.45, 0.6, 1.0, 1.3, 1.7, 2.2, 2.8, 3.5, 4.5)
# cents per unit of the lip ratio near a note's pick (first.json: B flat 2 +8.7 c from 1.1 to
# 1.15, F4 +7 c from 1.15 to 1.2: ~150 c; design, for the secant's first step)
RATIO_SLOPE_C = 150.0
STEEP_TRIES = 6


# A period-doubled note (docs/fable/TROMBONE_GAPS_FABLE.md gap B): the right note with a line at
# half its frequency (and one at 1.5 x), which ``lip_soft.measure`` reads in tune by the line near
# the note. A cell is clean when its period (``_acf_cents``) is within DOUBLED_PERIOD_C of the note
# and its half-frequency line at least DOUBLED_HALF_DB under the note's (Fable's b2_map.py: design).
DOUBLED_PERIOD_C = 30.0
DOUBLED_HALF_DB = 30.0


def _doubling(x, m: int, t0_s: float, t1_s: float) -> dict:
    """The period (cents re the note) and the half-frequency line (dB re the note's line) of the
    mouthpiece's pressure over t0..t1 s; ``doubled`` by the bounds above."""
    from tutti.brass.brass import FS_SIM, hz

    y = np.asarray(x, float)[int(t0_s * FS_SIM) : int(t1_s * FS_SIM)]
    period = _acf_cents(y, m)
    z = (y - y.mean()) * np.hanning(y.size)
    sp = np.abs(np.fft.rfft(z))
    f = np.fft.rfftfreq(z.size, 1 / FS_SIM)

    def line(k):
        w = (f > 0.94 * k * hz(m)) & (f < 1.06 * k * hz(m))
        return 20 * math.log10(max(float(sp[w].max()), 1e-12))

    half = round(line(0.5) - line(1.0), 1)
    doubled = period is None or abs(period) > DOUBLED_PERIOD_C or half > -DOUBLED_HALF_DB
    return {"period_c": period, "half_db": half, "doubled": bool(doubled)}


def _held_cell(m: int, ry: float, e: float, pa: float) -> dict:
    """One cell of the steepened fit: held 1.2 s from silence, measured over its last 60 %."""
    r = lab.held(m, ry, e, pa, seconds=1.2, nl=1.0, point=POINT, bands=False, keep=True)
    keep = {k: r.get(k) for k in ("speaks", "cents", "closed", "rad_db")}
    keep["steady"] = bool(ls.steady(r)) if r.get("speaks") else False
    keep["lw"] = None if r.get("rad_db") is None else round(r["rad_db"] + LW_DB, 2)
    if r.get("speaks"):
        keep.update(_doubling(r["out"]["mouthpiece"], m, 0.48, 1.2))
    return keep


def _clean(c: dict) -> bool:
    """A fit's cell that is the note: steady, within 30 c, its period not doubled (a cell read
    before the test has no ``doubled``)."""
    return bool(c["steady"] and c["cents"] is not None and abs(c["cents"]) < 30
                and not c.get("doubled"))  # fmt: skip


# ``steep --scan``: the lips on a ladder around the row's tension instead of the secant (gap B: in
# the doubling band the clean cells lie on either side of the doubled ones, so a secant on the
# pitch steps into them). Cents of tension (design: Fable's b2_map.py read -100..+100 by 25).
SCAN_C = tuple(-125.0 + 12.5 * k for k in range(21))


def _scan_cell(args):
    m, e, b, ry = args
    return m, b, round(ry, 4), _held_cell(m, ry, e, b * lab.breath_mf_pa(m))


def _steep(args):
    m, e, b, ry0 = args
    pa = b * lab.breath_mf_pa(m)

    def play(ry):
        return _held_cell(m, ry, e, pa)

    tries = []
    ry, slope = ry0, RATIO_SLOPE_C
    lo, hi = None, None  # the bracket: a flat try's ratio, a sharp (or broken) try's
    for _ in range(STEEP_TRIES):
        c = play(ry)
        tries.append((ry, c))
        broken = not c["speaks"] or c["cents"] is None or abs(c["cents"]) > 150
        if not broken and abs(c["cents"]) <= 3.0 and not c.get("doubled"):
            break
        if broken or c["cents"] > 0:
            hi = ry if hi is None else min(hi, ry)
        else:
            lo = ry if lo is None else max(lo, ry)
        if broken and lo is None:
            break
        good = [(r, t) for r, t in tries if t.get("cents") is not None and abs(t["cents"]) <= 150]
        if len(good) >= 2:
            (r0, c0), (r1, c1) = good[-2], good[-1]
            if abs(r1 - r0) > 1e-6 and (c1["cents"] - c0["cents"]) / (r1 - r0) > 30:
                slope = (c1["cents"] - c0["cents"]) / (r1 - r0)
        last = good[-1]
        nxt = float(np.clip(last[0] - last[1]["cents"] / slope, 0.9, 1.9))
        # inside the bracket, or its middle (a step past it jumped a regime)
        if lo is not None and hi is not None and not (lo < nxt < hi):
            nxt = 0.5 * (lo + hi)
        ry = nxt
    return m, b, [[round(r, 4), c] for r, c in tries]


# A scanned breath's row needs this many clean lips in a row (``SCAN_C``'s 12.5 c steps: 37.5 c,
# the window's WINDOW_MIN_C with a step to spare; design).
SCAN_RUN_MIN = 3


def _row_of(b: float, tries: list, scan: bool) -> dict:
    """A breath's row of the steepened summary. The secant's: the clean try nearest the pitch.
    A scan's: the middle of the widest run of clean lips (``SCAN_RUN_MIN`` at least; nearest
    the pitch among equals), so the row is not a lone clean cell at the doubling band's edge;
    none, with ``doubled_band``, where the band leaves no such run (``step_path`` does not
    interpolate across it)."""
    if not scan:
        ok = [(r, c) for r, c in tries if _clean(c)]
        if not ok:
            return {"breath_x": b, "ratio": None}
        r, c = min(ok, key=lambda t: abs(t[1]["cents"]))
        return {"breath_x": b, "ratio": r, "cents": c["cents"], "lw": c["lw"],
                "closed": c["closed"]}  # fmt: skip
    runs, cur = [], []
    for r, c in tries:
        if _clean(c):
            cur.append((r, c))
        elif cur:
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    runs = [u for u in runs if len(u) >= SCAN_RUN_MIN]
    if not runs:
        band = any(c.get("doubled") and c["cents"] is not None and abs(c["cents"]) < 30
                   for _r, c in tries)  # fmt: skip
        return {"breath_x": b, "ratio": None, **({"doubled_band": True} if band else {})}
    best = max(runs, key=lambda u: (len(u), -min(abs(c["cents"]) for _r, c in u)))
    mid = 0.5 * (len(best) - 1)
    k = min(range(len(best)), key=lambda i: (abs(i - mid), abs(best[i][1]["cents"])))
    r, c = best[k]
    return {"breath_x": b, "ratio": r, "cents": c["cents"], "lw": c["lw"], "closed": c["closed"],
            "run_c": [round(1200 * math.log2(best[0][0] / r), 1),
                      round(1200 * math.log2(best[-1][0] / r), 1)]}  # fmt: skip


def step_repick(notes: list[str]) -> None:
    """The scanned breaths' rows of ``notes`` picked again from their stored tries (``_row_of``)."""
    f = OUT / "summary_nl.json"
    out = json.loads(f.read_text(encoding="utf-8"))
    for name in notes:
        d = out[name]
        for b, tries in d["tries"].items():
            if len(tries) != len(SCAN_C):
                continue
            d["rows"] = [r for r in d["rows"] if r["breath_x"] != float(b)]
            d["rows"].append(_row_of(float(b), tries, True))
        d["rows"].sort(key=lambda r: r["breath_x"])
        keys = ("breath_x", "ratio", "cents", "lw", "run_c", "doubled_band")
        print(name, [tuple(r.get(k) for k in keys) for r in d["rows"] if r["breath_x"] < 0.7])
    f.write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")


def step_steep(workers: int, notes: list[str] | None = None,
               breaths: tuple[float, ...] = BREATHS_NL, scan: bool = False) -> None:  # fmt: skip
    """``notes``: only these, merged into summary_nl.json (the rest kept). ``scan``: the lips on
    ``SCAN_C`` around the steepened summary's own rows (``_steep_scan``), not the secant."""
    pos = positions()
    if notes:
        pos = {m: v for m, v in pos.items() if tb.name_of(int(m)) in notes}
    summ = json.loads((OUT / "summary.json").read_text(encoding="utf-8"))
    f = OUT / "summary_nl.json"
    if scan:
        summ = json.loads(f.read_text(encoding="utf-8"))
    lab.ready(lab.GEO, POINT)
    jobs = []
    for m, v in pos.items():
        rows = [r for r in summ[tb.name_of(int(m))]["rows"] if r.get("ratio") is not None]
        if not rows:
            continue
        bs = np.log([r["breath_x"] for r in rows])
        rs = [r["ratio"] for r in rows]
        for b in breaths:
            jobs.append((int(m), float(v["ext_m"]), b, float(np.interp(np.log(b), bs, rs))))
    print(f"{len(jobs)} notes x breaths" + (f", {len(SCAN_C)} lips each" if scan else ""),
          flush=True)  # fmt: skip
    with ProcessPoolExecutor(workers) as ex:
        if scan:
            cells = [(m, e, b, ry0 * 2 ** (c / 1200)) for m, e, b, ry0 in jobs for c in SCAN_C]
            got: dict = {}
            for m, b, ry, keep in ex.map(_scan_cell, cells, chunksize=1):
                got.setdefault((m, b), []).append([ry, keep])
            res = [(m, b, got[(m, b)]) for m, _e, b, _r in jobs]
        else:
            res = list(ex.map(_steep, jobs, chunksize=1))
    out = json.loads(f.read_text(encoding="utf-8")) if notes and f.exists() else {}
    for m, b, tries in res:
        name = tb.name_of(m)
        d = out.setdefault(name, {"rows": [], "tries": {}})
        d["rows"] = [r for r in d["rows"] if r["breath_x"] != b]
        d["tries"][str(b)] = tries
        d["rows"].append(_row_of(b, tries, scan))
    tub = json.loads((ROOT / "reports/brass/trombone/tuberlin.json").read_text(encoding="utf-8"))
    for name, d in out.items():
        t = tub["notes"].get(name, {})
        d["tu_pp"], d["tu_ff"] = t.get("pp", {}).get("lw_db"), t.get("ff", {}).get("lw_db")
        d["rows"].sort(key=lambda r: r["breath_x"])
    (OUT / "summary_nl.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
    print(f"{len(jobs)} notes x breaths")


# How far under TU Berlin's trombonist's ff a note's mf is at least (design: the path rises
# from mf to ff; the four notes it touches, D5 to F5, sat 0-6 dB over his ff at the mf law).
MF_UNDER_FF_DB = 3.0


def step_path(nl: bool = False, window: bool = False, rows_only: bool = False) -> None:
    """``window``: the rows from F4 up placed in their windows read with a neighbour ringing
    (``window_place``, window_nl.json; the steepened bore's path only). On the steepened bore
    the path before the placing is written too (path_nl_rows.json, the pedals kept: the fit
    "rows" the windows are read on); ``rows_only``: only that."""
    sfx = "_nl" if nl else ""
    summ = json.loads((OUT / f"summary{sfx}.json").read_text(encoding="utf-8"))
    tub = json.loads((ROOT / "reports/brass/trombone/tuberlin.json").read_text(encoding="utf-8"))
    tub = tub["notes"]
    tm = sorted(tb.midi_of(n) for n in tub)
    pp_t = np.array([tub[tb.name_of(m)]["pp"]["lw_db"] for m in tm])
    ff_t = np.array([tub[tb.name_of(m)]["ff"]["lw_db"] for m in tm])
    out = {}
    for name, d in summ.items():
        m = tb.midi_of(name)
        rows = [r for r in d["rows"] if r.get("ratio") is not None]
        # the rows rising in level with the breath (a step down is a regime's change)
        keep = []
        for r in rows:
            if not keep or r["lw"] > keep[-1]["lw"] + 0.1:
                keep.append(r)
        mf_row = next((r for r in keep if r["breath_x"] == 1.0), None)
        if len(keep) < 2 or mf_row is None:
            out[name] = {"ok": False, "rows": len(keep)}
            print(f"{name:4s} no path ({len(keep)} rows, mf {'in' if mf_row else 'missing'})")
            continue
        lw = np.array([r["lw"] for r in keep])
        lb = np.log([r["breath_x"] for r in keep])
        ry = np.array([r["ratio"] for r in keep])
        # a doubling band between two rows (``_row_of``): a level there is played on the row
        # nearer in level, not between them (docs/fable/TROMBONE_GAPS_FABLE.md gap B)
        band = [r["breath_x"] for r in d["rows"] if r.get("doubled_band")]
        pp = float(np.interp(m, tm, pp_t))
        ff = float(np.interp(m, tm, ff_t))
        # ours at the mf breath, held MF_UNDER_FF_DB under his ff (the law's mf breath,
        # extrapolated, sounds over his ff from D5 up: the path would fall from mf to ff)
        mf = min(float(mf_row["lw"]), ff - MF_UNDER_FF_DB)
        path = []
        for v in VELS:
            target = pp + (mf - pp) * v / 0.5 if v <= 0.5 else mf + (ff - mf) * (v - 0.5) / 0.5
            t = float(np.clip(target, lw[0], lw[-1]))
            j = int(np.searchsorted(lw, t))
            snapped = None
            if 0 < j < lw.size and any(
                    math.exp(lb[j - 1]) < x < math.exp(lb[j]) for x in band):  # fmt: skip
                snapped = round(target, 1)
                t = float(lw[j - 1] if t - lw[j - 1] < lw[j] - t else lw[j])
                # the player asks a velocity for its target and reads the breath off the
                # path's levels, so a target left between the two rows would be played inside
                # the band: the target is the level the clean note plays (TU Berlin's in
                # ``target_tu``)
                target = t
            b = float(np.exp(np.interp(t, lw, lb)))
            ratio = round(float(np.interp(np.log(b), lb, ry)), 4)
            path.append({"vel": v, "target_lw": round(target, 1), "lw": round(t, 1),
                         "breath_x": round(b, 3), "ratio": ratio,
                         **({"target_tu": snapped} if snapped is not None else {})})  # fmt: skip
        out[name] = {
            "ok": True, "pp_tu": round(pp, 1), "ff_tu": round(ff, 1), "mf": round(mf, 1),
            "ff_short_db": round(max(0.0, ff - lw[-1]), 1),
            "pp_short_db": round(max(0.0, lw[0] - pp), 1), "path": path,
        }  # fmt: skip
        # each doubling band as the path's points either side of it, [breath x, level] each:
        # the player plays a level asked between them at the nearer point, its breath and lips
        # both (trombone_player.Follow; the lips follow the breath between the path's points
        # only, so a side that is not a point would be played on lips the band slants away from)
        gaps = []
        pb = [p["breath_x"] for p in path]
        for x in band:
            for k in range(len(path) - 1):
                if pb[k] < x < pb[k + 1]:
                    g = [[pb[k], path[k]["lw"]], [pb[k + 1], path[k + 1]["lw"]]]
                    if g not in gaps:
                        gaps.append(g)
        if gaps:
            out[name]["bands"] = gaps
        print(f"{name:4s} pp {pp:5.1f} mf {mf:5.1f} ff {ff:5.1f} | ours {lw[0]:5.1f}-{lw[-1]:5.1f}"
              f" | breath x {[p['breath_x'] for p in path]}")  # fmt: skip
    if (window or rows_only) and not nl:
        raise SystemExit("--window, --rows: the steepened bore's path (--nl) only")
    if nl:
        old = json.loads((OUT / "path_nl.json").read_text(encoding="utf-8"))
        for name, v in old.items():  # the pedals' rows (trombone_ends.py pedal-path) are kept
            if v.get("pedal"):
                out[name] = v
        (OUT / "path_nl_rows.json").write_text(json.dumps(out, indent=1), encoding="utf-8",
                                               newline="\n")  # fmt: skip
        if rows_only:
            return
    if window:
        w = json.loads((OUT / "window_nl.json").read_text(encoding="utf-8"))
        out = window_place(json.loads(json.dumps(out)), w)
    (OUT / f"path{sfx}.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")


# --- the top's window with a neighbour ringing (TROMBONE_PLAN.md "The top's margin") -----------
#
# docs/fable/TROMBONE_ENDS_FABLE.md problem 1: from F4 up the path's rows sit on the floor of each
# note's slot from silence (the secant tunes them to 0 c by the lips, where the pitch barely
# follows the lips); a neighbouring partial's ring then wins the start. ``window`` reads each
# path point's slot as the player meets it: the note's lips raised by ``WINDOW_RAISE_C`` over
# today's path (cents of tension, the player's own gestures kept on top), played from silence,
# after the partial below (tongued and slurred: the floor, and a slur's overshoot, the ceiling)
# and after the partial above (tongued: the ceiling), through the player with nothing random
# (``trombone_player.PLAIN``), on the steepened bore. ``path --nl --window`` places each row
# inside it (``window_place``). The grid from silence (grid.json) is kept as it is.

WINDOW_FROM = 65  # F4: the top's first note (trombone_lab.TOP_FROM_MIDI)
# The raises, cents of the lips' tension over today's path: every 12.5 c to pp-mf, every 25 c at
# f and ff (design: Fable's ladder, e1c_slot.py, at half its step where the window is narrow)
WINDOW_RAISE_C = (-25.0, 0.0, 12.5, 25.0, 37.5, 50.0, 62.5, 75.0, 100.0)
WINDOW_RAISE_LOUD_C = (-25.0, 0.0, 25.0, 50.0, 75.0)
WINDOW_LOUD_VEL = 0.75
WINDOW_JOINS = ("silence", "below_t", "below_s", "above_t")
# The joins that bound the window: the note from silence and the tongued joins (the slot with a
# neighbour ringing). The slur from below is read and kept but does not bound it: its landing is
# the slur's reach (trombone_player.practised), which was practised on the rows at the floor
# (300 c for 5-6, 6-7, 7-8, keyed by partials: G4 to G sharp 4 slurred went up a partial with
# today's lips at mf), and the practice is played again on the placed rows (trombone_play.py
# practise); the slurs are then judged (trombone_play.py joins).
WINDOW_BOUNDS = ("silence", "below_t", "above_t")
# The slur from below as a ceiling only (a raise whose slur goes a partial over the note is out
# of the window; one that falls short is the reach's): off. The placing without it puts G4 at
# mf at +53 c, over its slurred ceiling of +31 c, and E4 / F4 slurred to G4 at mf go a partial up
# (trombone_play.py joins); with it G sharp 4 at mf-ff has no window, because the slur from G4
# overshoots at every raise: the reach is keyed by partials (7-8, practised on G4 to A4), so it
# measures the reach, not the slot. docs/fable/HANDOFF_TROMBONE_GAPS.md (gap A),
# docs/fable/trombone_ends/s1_ceiling.py (the preview).
WINDOW_CEILING: tuple[str, ...] = ()
# Where a window under WINDOW_EXTEND_UNDER_C ends at the ladder's bottom, it is read further down
# (``window --extend``)
WINDOW_EXTEND_C = (-37.5, -50.0, -75.0)
WINDOW_EXTEND_UNDER_C = 50.0
WINDOW_LAND_C = 30.0  # a join lands: its note's period within this of the note (e1c_slot.py)
WINDOW_NOTE_S = 0.6  # each note of a join, the second from 0.75 s (e1c_slot.py)
# A row's place in its window: its middle, brought down toward the floor while its pitch is over
# WINDOW_SHARP_C (the user's brief: "accept up to about +10 c"; TU Berlin's trombonist's soft top
# is +14 to +34 c), never nearer the floor than WINDOW_MARGIN_MIN_C (design: one step of the
# ladder). A window narrower than WINDOW_MIN_C has no room for a margin (the brief: about 25 c).
WINDOW_SHARP_C = 10.0
WINDOW_MARGIN_MIN_C = 12.5
WINDOW_MIN_C = 25.0


def neighbour(m: int, side: str) -> int | None:
    """The chart's note on the next partial below (``side`` "below") or above the note's,
    nearest in pitch on that side."""
    k = lab.CHART[m][1]
    others = [(n, p) for n, (_pos, p) in lab.CHART.items() if p > 1 and n not in lab.PEDALS]
    if side == "below":
        ps = [p for _n, p in others if p < k]
        if not ps:
            return None
        cand = [n for n, p in others if p == max(ps) and n < m]
        return max(cand) if cand else None
    ps = [p for _n, p in others if p > k]
    if not ps:
        return None
    cand = [n for n, p in others if p == min(ps) and n > m]
    return min(cand) if cand else None


_PREP: dict = {}


def _acf_cents(x, midi: int) -> float | None:
    """The period by autocorrelation (lags of 0.45-2.5 x the note's: a partial below or above
    reads as itself), cents re the note (docs/fable/trombone_ends/common.py's)."""
    from tutti.brass.brass import FS_SIM, hz

    x = np.asarray(x, float)
    x = x - x.mean()
    if x.size < 2000 or float(np.sqrt(np.mean(x * x))) < 5.0:
        return None
    n = 1 << (2 * x.size - 1).bit_length()
    acf = np.fft.irfft(np.abs(np.fft.rfft(x, n)) ** 2, n)[: x.size]
    f = hz(midi)
    lo = int(FS_SIM / (2.5 * f))
    hi = min(int(FS_SIM / (0.45 * f)), acf.size - 2)
    k = lo + int(np.argmax(acf[lo:hi]))
    a, b, c = acf[k - 1], acf[k], acf[k + 1]
    d = 0.5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) != 0 else 0.0
    return round(1200 * math.log2(FS_SIM / (k + d) / f), 1)


def join_take(m: int, vel: float, join: str, raise_c: float, habits=None, seed: int = 1):
    """One join as the player plays it, the arriving note's lips ``raise_c`` higher from 45 ms
    before its onset (over 10 ms; a note from silence: throughout). -> (the simulation's
    outputs, the arriving note's onset s)."""
    from tutti.brass import trombone_player as tpl
    from tutti.brass import trombone_slide as ts
    from tutti.brass.brass import FS_SIM
    from tutti.brass.trumpet_player import LineNote

    h = habits or tpl.PLAIN
    t1 = 0.15 + WINDOW_NOTE_S
    if join == "silence":
        ln = [LineNote(m, 0.15, WINDOW_NOTE_S, False, vel)]
        t1 = 0.15
    else:
        other = neighbour(m, "below" if join.startswith("below") else "above")
        if other is None:
            return None, t1
        ln = [LineNote(other, 0.15, WINDOW_NOTE_S, False, vel),
              LineNote(m, t1, WINDOW_NOTE_S, join.endswith("_s"), vel)]  # fmt: skip
    ctl, ext = tpl.controls(ln, None, h, seed)
    emb = tpl.embouchure(ln, h, seed, ctl.lip_hz.size)
    if raise_c:
        i = 0 if join == "silence" else int((t1 - 0.045) * FS_SIM)
        ramp = np.clip((np.arange(ctl.lip_hz.size) - i) / (0.01 * FS_SIM), 0.0, 1.0)
        ctl.lip_hz = ctl.lip_hz * 2 ** (raise_c * ramp / 1200)
    if POINT not in _PREP:
        _PREP[POINT] = lab.ready(lab.GEO, POINT)
    out = ts.simulate(_PREP[POINT], ctl, lab.LIP, ext, nl=1.0, embouchure=emb)
    return out, t1


def _window_cell(args):
    from tutti.brass.brass import FS_SIM

    m, vel, join, c = args
    out, t1 = join_take(m, vel, join, c)
    if out is None:
        return m, vel, join, c, None
    x = np.asarray(out["mouthpiece"], float)
    got = {"cents": _acf_cents(x[int((t1 + 0.18) * FS_SIM) : int((t1 + 0.54) * FS_SIM)], m)}
    if join == "silence":
        r = lab.measure(out, m, t1 + 0.18, t1 + WINDOW_NOTE_S, bands=False)
        got["lw"] = None if r.get("rad_db") is None else round(r["rad_db"] + LW_DB, 2)
        got["steady"] = bool(ls.steady(r)) if r.get("speaks") else False
        got["lin_cents"] = r.get("cents")
    else:
        y = x[int(0.33 * FS_SIM) : int(0.66 * FS_SIM)]
        got["first"] = _acf_cents(y, neighbour(m, "below" if join[0] == "b" else "above"))
    return m, vel, join, c, got


def step_window(workers: int, notes: list[str] | None = None, extend: bool = False,
                joins: tuple[str, ...] = ()) -> None:  # fmt: skip
    """Every path point from F4 up, every join and raise (-> window_nl.json; ``notes``: only
    these, merged). ``extend``: the rows whose window (under WINDOW_EXTEND_UNDER_C) ends at the
    ladder's bottom, read at WINDOW_EXTEND_C too (merged). ``joins``: only these joins read
    again, at every raise the point has (merged; the player's gesture for them changed)."""
    path = json.loads(_path_floor().read_text(encoding="utf-8"))
    f = OUT / "window_nl.json"
    have = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    jobs = []
    for name, v in path.items():
        m = tb.midi_of(name)
        if not v.get("ok") or v.get("pedal") or m < WINDOW_FROM or (notes and name not in notes):
            continue
        for p in v["path"]:
            vel = float(p["vel"])
            raises = WINDOW_RAISE_LOUD_C if vel >= WINDOW_LOUD_VEL else WINDOW_RAISE_C
            if extend:
                d = have.get(name, {}).get(str(vel))
                if not d:
                    continue
                r = window_of(d, name, vel)
                lo_end = min(float(c) for c in d["silence"])
                if r["ok"] and (r["lo_c"] > lo_end or r["width_c"] >= WINDOW_EXTEND_UNDER_C):
                    continue
                raises = WINDOW_EXTEND_C
            if joins:
                d = have.get(name, {}).get(str(vel), {})
                raises = sorted({float(c) for c in d.get("silence", {})})
            for j in joins or WINDOW_JOINS:
                if j.startswith("above") and neighbour(m, "above") is None:
                    continue
                jobs += [(m, vel, j, c) for c in raises]
    print(f"{len(jobs)} takes on {workers} workers", flush=True)
    out = have if (notes or extend) else {}
    if notes and not extend and not joins:
        for n in notes:
            out.pop(n, None)
    done = 0
    with ProcessPoolExecutor(workers) as ex:
        for m, vel, j, c, got in ex.map(_window_cell, jobs, chunksize=1):
            done += 1
            if got is None:
                continue
            d = out.setdefault(tb.name_of(m), {}).setdefault(str(vel), {})
            d.setdefault(j, {})[str(c)] = got
            if done % 50 == 0:
                print(f"{done} of {len(jobs)}", flush=True)
    for name in out:
        m = tb.midi_of(name)
        out[name]["_neighbours"] = {"below": tb.name_of(neighbour(m, "below")) if
                                    neighbour(m, "below") else None,
                                    "above": tb.name_of(neighbour(m, "above")) if
                                    neighbour(m, "above") else None}  # fmt: skip
    f.write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
    print(f"{len(jobs)} takes -> {f}")


def r5_bound(name: str | None, vel: float | None) -> bool:
    """Whether the slur from below bounds this point's window from under: where the player
    joins it by the R5 gesture (``trombone_player.r5_join``: the note and the partial below
    among D4-A4, to mf). A raise fails only where the slur falls short (stays on the partial
    below). Fable's question 1 put it in WINDOW_BOUNDS, both edges; as a ceiling it moved G4's
    and G sharp 4's mf rows 6 and 22 c down and two of the 76 joins' draws missed (A4 -> G4
    slurred at mf, F4 -> G4 tongued at p), which land on the rows before (TROMBONE_PLAN.md T14)."""
    from tutti.brass import trombone_player as tpl

    if name is None or vel is None:
        return False
    h = tpl.Habits()
    m = tb.midi_of(name)
    below = neighbour(m, "below")
    return bool(h.joins_r5 and vel <= h.r5_vel_max and below is not None
                and all(h.r5_lo_midi <= x <= h.r5_hi_midi for x in (m, below)))  # fmt: skip


def window_of(d: dict, name: str | None = None, vel: float | None = None) -> dict:
    """A path point's window from its joins (``window_nl.json``'s ``[note][vel]``): the run of
    raises where every join lands, its edges half way to the first raise that does not (or at
    the ladder's end), and the row's place in it (``WINDOW_SHARP_C``, ``WINDOW_MARGIN_MIN_C``).
    ``name``, ``vel``: the point's, for the slur from below where it bounds (``r5_bound``)."""
    joins = [j for j in WINDOW_BOUNDS if j in d]
    ceils = [j for j in WINDOW_CEILING if j in d]
    floors = [j for j in ("below_s",) if j in d and r5_bound(name, vel)]
    raises = sorted({float(c) for j in joins for c in d[j]})
    lands = []
    for c in raises:
        ok = all(
            d[j].get(str(c)) is not None and d[j][str(c)]["cents"] is not None
            and abs(d[j][str(c)]["cents"]) <= WINDOW_LAND_C for j in joins
        ) and all(
            d[j].get(str(c)) is not None and d[j][str(c)]["cents"] is not None
            and d[j][str(c)]["cents"] <= WINDOW_LAND_C for j in ceils
        ) and all(
            d[j].get(str(c)) is not None and d[j][str(c)]["cents"] is not None
            and d[j][str(c)]["cents"] >= -WINDOW_LAND_C for j in floors
        )  # fmt: skip
        lands.append(ok)
    runs, k = [], 0
    while k < len(raises):
        if lands[k]:
            a = k
            while k + 1 < len(raises) and lands[k + 1]:
                k += 1
            runs.append((a, k))
        k += 1
    if not runs:
        return {"ok": False, "lands": dict(zip(map(str, raises), lands, strict=True))}

    def edges(r):
        a, b = r
        lo = raises[a] if a == 0 else 0.5 * (raises[a] + raises[a - 1])
        hi = raises[b] if b == len(raises) - 1 else 0.5 * (raises[b] + raises[b + 1])
        return lo, hi

    lo, hi = max((edges(r) for r in runs), key=lambda e: e[1] - e[0])
    sil = d.get("silence", {})
    cs = [(float(c), r["cents"]) for c, r in sil.items() if r and r.get("cents") is not None
          and abs(r["cents"]) <= WINDOW_LAND_C]  # fmt: skip
    cs.sort()

    def pitch(c):
        return float(np.interp(c, [a for a, _ in cs], [b for _, b in cs])) if cs else math.nan

    place = 0.5 * (lo + hi)
    if pitch(place) > WINDOW_SHARP_C:
        grid = np.arange(lo + WINDOW_MARGIN_MIN_C, place + 1e-9, 0.5)
        ok = [g for g in grid if pitch(g) <= WINDOW_SHARP_C]
        place = float(max(ok)) if ok else float(lo + WINDOW_MARGIN_MIN_C)
        place = min(place, 0.5 * (lo + hi))
    return {"ok": True, "lo_c": lo, "hi_c": hi, "width_c": hi - lo, "place_c": round(place, 1),
            "pitch_c": round(pitch(place), 1), "floor_c": round(place - lo, 1),
            "room_c": round(hi - place, 1), "runs": len(runs)}  # fmt: skip


def step_window_summary() -> None:
    w = json.loads((OUT / "window_nl.json").read_text(encoding="utf-8"))
    for name, byv in sorted(w.items(), key=lambda kv: tb.midi_of(kv[0])):
        for vel, d in sorted((k, v) for k, v in byv.items() if not k.startswith("_")):
            r = window_of(d, name, float(vel))
            lands = {j: " ".join("-" if d[j].get(c) is None or d[j][c]["cents"] is None
                                 else f"{d[j][c]['cents']:+.0f}" for c in d[j])
                     for j in WINDOW_JOINS if j in d}  # fmt: skip
            head = f"{name:4s} v{float(vel):.2f} " + (
                f"window {r['lo_c']:+6.1f}..{r['hi_c']:+6.1f} ({r['width_c']:5.1f}) place "
                f"{r['place_c']:+6.1f} pitch {r['pitch_c']:+5.1f}"
                if r["ok"]
                else "NO WINDOW"
            )
            print(head)
            for j, s in lands.items():
                print(f"      {j:8s} {s}")


def _path_floor():
    """The path the windows are read against: today's before the margin (path_nl_floor.json,
    kept as the fit "floor"), or path_nl.json where there is none yet."""
    f = OUT / "path_nl_floor.json"
    return f if f.exists() else OUT / "path_nl.json"


def window_place(path: dict, window: dict) -> dict:
    """``path`` (path_nl's) with each point from F4 up moved to its window's place: the lips'
    ratio x 2^(place / 1200), the window's edges kept as ``floor_c`` / ``room_c`` (cents of
    tension under and over the row, ``trombone_player.Follow``'s floor and room)."""
    for name, v in path.items():
        if name not in window or not v.get("ok"):
            continue
        for p in v["path"]:
            d = window[name].get(str(float(p["vel"])))
            if not d:
                continue
            r = window_of(d, name, float(p["vel"]))
            if not r["ok"] or r["width_c"] < WINDOW_MIN_C:
                # no room for a margin: the row is left where it was (docs/fable/
                # HANDOFF_TROMBONE_GAPS.md, gap B)
                p["window"] = {"narrow": True, **{k: r.get(k) for k in ("lo_c", "hi_c")}}
                continue
            p["ratio_floor"] = p["ratio"]
            p["ratio"] = round(p["ratio"] * 2 ** (r["place_c"] / 1200), 4)
            p["window"] = {k: r[k] for k in ("lo_c", "hi_c", "place_c", "pitch_c")}
            p["floor_c"], p["room_c"] = r["floor_c"], r["room_c"]
    return path


def _held_row(args):
    m, e, pa, ratio = args
    r = lab.held(m, ratio, e, pa, seconds=1.2, nl=1.0, point=POINT, bands=False)
    lw = None if r.get("rad_db") is None else round(r["rad_db"] + LW_DB, 2)
    steady = bool(ls.steady(r)) if r.get("speaks") else False
    return {"cents": r.get("cents"), "lw": lw, "steady": steady}


def step_window_check(workers: int) -> None:
    """Every row from F4 up held 1.2 s on the steepened bore from silence, at its placed lips
    and at the floor's (path_nl.json's ``ratio`` and ``ratio_floor``): pitch and level."""
    path = json.loads((OUT / "path_nl.json").read_text(encoding="utf-8"))
    pos = positions()
    lab.ready(lab.GEO, POINT)
    keys, jobs = [], []
    for name, v in path.items():
        m = tb.midi_of(name)
        if not v.get("ok") or v.get("pedal") or m < WINDOW_FROM:
            continue
        e = float(pos[str(m)]["ext_m"])
        for p in v["path"]:
            pa = p["breath_x"] * lab.breath_mf_pa(m)
            for which, ratio in (("placed", p["ratio"]), ("floor", p.get("ratio_floor"))):
                if ratio is None:
                    continue
                keys.append((name, p["vel"], which))
                jobs.append((m, e, pa, float(ratio)))
    with ProcessPoolExecutor(workers) as ex:
        res = list(ex.map(_held_row, jobs))
    out: dict = {}
    for (name, vel, which), r in zip(keys, res, strict=True):
        out.setdefault(name, {}).setdefault(str(vel), {})[which] = r
    for name, byv in out.items():
        line = []
        for vel, d in byv.items():
            pl, fl = d["placed"], d.get("floor")
            dl = (pl["lw"] - fl["lw"]) if fl and pl["lw"] is not None and fl["lw"] else None
            c = "-" if pl["cents"] is None else f"{pl['cents']:+.0f}"
            line.append(f"v{float(vel):.2f} {c} c" + ("" if dl is None else f" {dl:+.1f} dB")
                        + ("" if pl["steady"] else " UNSTEADY"))  # fmt: skip
        print(f"{name:4s} " + " | ".join(line))
    (OUT / "window_check.json").write_text(json.dumps(out, indent=1), encoding="utf-8",
                                           newline="\n")  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("step", choices=("grid", "summary", "path", "steep", "window",
                                     "window-summary", "window-check", "repick"))  # fmt: skip
    ap.add_argument("--nl", action="store_true", help="path: on the steepened bore's summary")
    ap.add_argument(
        "--window",
        action="store_true",
        help="path --nl: the top's rows placed in their windows (window_nl.json)",
    )
    ap.add_argument("--notes", default=None, help="grid, steep: only these notes (merged)")
    ap.add_argument("--extend", action="store_true", help="window: read narrow windows lower")
    ap.add_argument("--joins", default=None, help="window: only these joins again (merged)")
    ap.add_argument("--breaths", default=None, help="steep: these breaths (x the mf law)")
    ap.add_argument("--scan", action="store_true", help="steep: the lips on a ladder (SCAN_C)")
    ap.add_argument("--rows", action="store_true", help="path --nl: path_nl_rows.json only")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    if a.step == "grid":
        step_grid(a.workers, a.notes.split(",") if a.notes else None)
    elif a.step == "summary":
        step_summary()
    elif a.step == "steep":
        bs = tuple(float(x) for x in a.breaths.split(",")) if a.breaths else BREATHS_NL
        step_steep(a.workers, a.notes.split(",") if a.notes else None, bs, a.scan)
    elif a.step == "window":
        step_window(a.workers, a.notes.split(",") if a.notes else None, a.extend,
                    tuple(a.joins.split(",")) if a.joins else ())  # fmt: skip
    elif a.step == "window-summary":
        step_window_summary()
    elif a.step == "window-check":
        step_window_check(a.workers)
    elif a.step == "repick":
        step_repick(a.notes.split(","))
    else:
        step_path(a.nl, a.window, a.rows)


if __name__ == "__main__":
    main()
