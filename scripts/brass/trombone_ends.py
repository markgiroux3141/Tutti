"""The trombone's ends: the pedals, the top, the soft end (TROMBONE_PLAN.md "The ends").

    uv run python scripts/brass/trombone_ends.py pedal [--notes A#1] [--lips trombone,rim] [--nl]
    uv run python scripts/brass/trombone_ends.py top [--notes D#5,F5] [--nl]
    uv run python scripts/brass/trombone_ends.py show NAME
    uv run python scripts/brass/trombone_ends.py pedal-place | pedal-grid | pedal-summary

``pedal``: a pedal (partial 1) at its position (the 2nd partial's extension, positions.json),
held 1.2 s over lip tensions ``PEDAL_RYS`` (the opening's resonance over the note) and breaths
``PEDAL_BREATHS`` x the mf law, per lip; read by ``trombone_lab.measure`` (under E2 the line near
the note). ``top``: the same for the notes over C5 at their positions, tensions ``TOP_RYS``.

-> reports/brass/trombone/ends/<step>_<lip>[_nl].json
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

OUT = ROOT / "reports" / "brass" / "trombone" / "ends"
NOTES_DIR = ROOT / "reports" / "brass" / "trombone" / "notes"
POINT = "power"
PEDAL_RYS = tuple(round(0.6 + 0.1 * k, 2) for k in range(15))  # 0.6 .. 2.0
PEDAL_BREATHS = (0.5, 0.8, 1.2, 1.8, 2.6, 3.6)
TOP_RYS = tuple(round(1.0 + 0.05 * k, 2) for k in range(17))  # 1.0 .. 1.8
TOP_BREATHS = (0.8, 1.2, 1.6, 2.2, 3.0, 4.0)


def _positions() -> dict:
    return json.loads((NOTES_DIR / "positions.json").read_text(encoding="utf-8"))["notes"]


EXT_OVERRIDE: dict[int, float] = {}  # --ext NOTE=M (a note positions.json did not place)


def ext_of(midi: int) -> float:
    if midi in EXT_OVERRIDE:
        return EXT_OVERRIDE[midi]
    pos = _positions()
    v = pos.get(str(midi), {})
    # D sharp 5's secant ran to the slide's stop (0.62 m): not a position
    if v.get("ext_m") is not None and v["ext_m"] < 0.6:
        return float(v["ext_m"])
    p, n = lab.CHART[midi]
    if n == 1:  # a pedal: the 2nd partial's position
        return float(pos[str(midi + 12)]["ext_m"])
    raise KeyError(f"{tb.name_of(midi)} has no placed position")


def tb_hz(midi: int) -> float:
    return 440.0 * 2 ** ((midi - 69) / 12)


def acf_cents(p, f_note: float, t0: float = 0.5) -> float | None:
    """The mouthpiece pressure's period by autocorrelation (lags of 0.4-2.2 x the note's
    period), in cents re the note: the pedal's reading checked (a lip at half the note's
    frequency has a strong line at the note)."""
    x = np.asarray(p, float)[int(t0 * lab.FS_SIM) :]
    x = x - x.mean()
    if x.size < 4000 or not np.any(x):
        return None
    x = x[: min(x.size, 60000)]
    n = 1 << (2 * x.size - 1).bit_length()
    acf = np.fft.irfft(np.abs(np.fft.rfft(x, n)) ** 2, n)[: x.size]
    lo = int(lab.FS_SIM / (2.5 * f_note))
    hi = min(int(lab.FS_SIM / (0.45 * f_note)), acf.size - 2)
    k = lo + int(np.argmax(acf[lo:hi]))
    a, b, c = acf[k - 1], acf[k], acf[k + 1]
    d = 0.5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) != 0 else 0.0
    return round(1200 * math.log2(lab.FS_SIM / (k + d) / f_note), 1)


def _cell(args):
    lip_name, m, e, ry, b, nl = args
    lab.use_lip(lip_name)
    r = lab.held(m, ry, e, b * lab.breath_mf_pa(m), seconds=1.2, nl=nl, point=POINT,
                 bands=False, keep=True)  # fmt: skip
    keep = {k: r.get(k) for k in ("speaks", "cents", "f0", "closed", "cyc_sd_db", "rad_db")}
    keep["steady"] = bool(ls.steady(r)) if r.get("speaks") else False
    keep["acf_cents"] = acf_cents(r["out"]["mouthpiece"], tb_hz(m))
    return lip_name, m, ry, b, keep


def run(step: str, notes: list[int], lips: list[str], nl: float, workers: int, rys=None,
        breaths=None, tag: str = "") -> None:  # fmt: skip
    rys = rys or (PEDAL_RYS if step == "pedal" else TOP_RYS)
    breaths = breaths or (PEDAL_BREATHS if step == "pedal" else TOP_BREATHS)
    lab.ready(lab.GEO, POINT)
    jobs = [(lp, m, ext_of(m), ry, b, nl) for lp in lips for m in notes for ry in rys
            for b in breaths]  # fmt: skip
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_cell, jobs, chunksize=2))
    OUT.mkdir(parents=True, exist_ok=True)
    for lp in lips:
        out = {}
        for lip_name, m, ry, b, keep in rows:
            if lip_name == lp:
                out.setdefault(tb.name_of(m), []).append([ry, b, keep])
        name = f"{step}_{lp}{'_nl' if nl else ''}{tag}.json"
        (OUT / name).write_text(json.dumps({"rys": rys, "breaths": breaths, "cells": out}),
                                encoding="utf-8", newline="\n")  # fmt: skip
        show(name)


# --- the pedals: placed by playing, then the lips' tension and mass following the breath ------

PEDAL_PLACE_RYS = (1.075, 1.1, 1.125)
PEDAL_PLACE_BREATH = 1.4  # x the mf law (the probe's middle: B flat 1 -4 to -10 c there)
PEDAL_MASSES = (0.35, 0.5, 0.7, 1.0)  # x the pedal lip's mass law
PEDAL_GRID_RYS = tuple(round(1.0 + 0.025 * k, 3) for k in range(11))  # 1.0 .. 1.25
# The grid's breaths x the mf law. From 0.1 (2026-12-17; docs/fable/TROMBONE_ENDS_FABLE.md
# problem 2, docs/fable/trombone_ends/e6_pedal_soft.py: the pedals' pp was the grid's first
# column, 0.5; at 0.15 the pedal lip plays B flat 1 at 72.8 dB, -2 c, TU Berlin's trombonist's
# pp 72.1, and G sharp 1 at 69.9 dB, mass x 0.5, tension 1.2, hence the tensions to 1.25).
PEDAL_SOFT_BREATHS = (0.1, 0.15, 0.2, 0.3)
PEDAL_GRID_BREATHS = (*PEDAL_SOFT_BREATHS, 0.5, 0.7, 1.0, 1.4, 1.8, 2.2, 2.6, 3.6)
# A soft pedal's note is held this long (e6_pedal_soft.py's 2 s: under 0.5 x the breath a pedal
# from silence takes longer to settle than the grid's 1.2 s measure leaves it)
PEDAL_SOFT_S = 2.0
PEDAL_SOFT_UNDER = 0.5
SLOPE_C_PER_M = -1200 / math.log(2) / 2.95  # trombone_notes._place's first slope


def _pedal_play(m, ry, e, b, mass=1.0, nl=0.0, seconds=1.2):
    from dataclasses import replace

    lip = replace(lab.LIPS["pedal"], mu_hz=mass * lab.LIPS["pedal"].mu_hz)
    r = lab.held(m, ry, e, b * lab.breath_mf_pa(m), seconds=seconds, nl=nl, lip=lip,
                 point=POINT, bands=False, keep=True)  # fmt: skip
    keep = {k: r.get(k) for k in ("speaks", "cents", "closed", "cyc_sd_db", "rad_db")}
    keep["steady"] = bool(ls.steady(r)) if r.get("speaks") else False
    keep["acf_cents"] = acf_cents(r["out"]["mouthpiece"], tb_hz(m))
    keep["ok"] = bool(
        keep["steady"]
        and keep["cents"] is not None
        and (keep["acf_cents"] is None or abs(keep["acf_cents"] - keep["cents"]) <= 50)
    )
    keep["lw"] = None if r.get("rad_db") is None else round(r["rad_db"] + LW_DB, 2)
    return keep


LW_DB = 10 * math.log10(4 * math.pi * 1.524**2)


def _place_pedal(args):
    """Secant steps on the slide at each of ``PEDAL_PLACE_RYS`` (to 3 c or 6 steps); the
    tension whose placed note is steady and closest to pitch."""
    m, e0 = args
    best = None
    for ry in PEDAL_PLACE_RYS:
        e, slope, tries = e0, SLOPE_C_PER_M, []
        r = _pedal_play(m, ry, e, PEDAL_PLACE_BREATH)
        tries.append((e, r))
        for _ in range(6):
            if not r["ok"] or abs(r["cents"]) <= 3.0:
                break
            e_new = float(np.clip(e - r["cents"] / slope, 0.0, 0.6))
            if abs(e_new - e) < 1e-4:
                break
            r_new = _pedal_play(m, ry, e_new, PEDAL_PLACE_BREATH)
            if r_new["ok"] and r["ok"]:
                sl = (r_new["cents"] - r["cents"]) / (e_new - e)
                if sl < -100:
                    slope = sl
            e, r = e_new, r_new
            tries.append((e, r))
        oks = [(abs(rr["cents"]), ee, rr) for ee, rr in tries if rr["ok"]]
        if oks:
            c, ee, rr = min(oks, key=lambda t: t[0])
            if best is None or c < best[0]:
                best = (c, ee, rr, ry, [(round(x, 4), y["cents"], y["ok"]) for x, y in tries])
    if best is None:
        return m, None
    c, e, r, ry, tries = best
    return m, {"ext_m": round(e, 4), "ratio": ry, "cents": r["cents"], "lw": r["lw"],
               "tries": tries}  # fmt: skip


def step_pedal_place(workers: int) -> None:
    lab.ready(lab.GEO, POINT)
    jobs = [(m, ext_of(m + 12)) for m in sorted(lab.PEDALS, reverse=True)]
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_place_pedal, jobs))
    out = {}
    for m, v in rows:
        out[str(m)] = v
        print(tb.name_of(m), v if v is None else {k: v[k] for k in ("ext_m", "ratio", "cents")},
              flush=True)  # fmt: skip
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "pedal_positions.json").write_text(
        json.dumps({"breath_x": PEDAL_PLACE_BREATH, "lip": "pedal", "notes": out}, indent=1),
        encoding="utf-8",
        newline="\n",
    )


def pedal_ext(m: int) -> float:
    d = json.loads((OUT / "pedal_positions.json").read_text(encoding="utf-8"))["notes"]
    v = d.get(str(m))
    return float(v["ext_m"]) if v else ext_of(m + 12)


def _pedal_seconds(b: float) -> float:
    return PEDAL_SOFT_S if b < PEDAL_SOFT_UNDER else 1.2


def _pedal_cell(args):
    m, e, mass, ry, b = args
    return m, mass, ry, b, _pedal_play(m, ry, e, b, mass, seconds=_pedal_seconds(b))


def step_pedal_grid(workers: int, masses=None, breaths=None, notes=None, rys=None) -> None:
    """The grid (merged into pedal_grid.json if it exists: more masses, breaths, tensions;
    ``notes``: only these pedals)."""
    masses = masses or PEDAL_MASSES
    breaths = breaths or PEDAL_GRID_BREATHS
    lab.ready(lab.GEO, POINT)
    jobs = [
        (m, pedal_ext(m), mass, ry, b)
        for m in sorted(lab.PEDALS, reverse=True)
        if not notes or m in notes
        for mass in masses
        for ry in (rys or PEDAL_GRID_RYS)
        for b in breaths
    ]
    print(f"{len(jobs)} cells", flush=True)
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_pedal_cell, jobs, chunksize=2))
    gfile = OUT / "pedal_grid.json"
    g = json.loads(gfile.read_text(encoding="utf-8")) if gfile.exists() else {"cells": {}}
    out = g["cells"]
    for m, mass, ry, b, keep in rows:
        cells = out.setdefault(tb.name_of(m), [])
        cells[:] = [c for c in cells if c[:3] != [mass, ry, b]]
        cells.append([mass, ry, b, keep])
    allm = sorted({c[0] for v in out.values() for c in v})
    allb = sorted({c[2] for v in out.values() for c in v})
    allr = sorted({c[1] for v in out.values() for c in v})
    gfile.write_text(
        json.dumps({"masses": allm, "rys": allr, "breaths": allb, "cells": out}),
        encoding="utf-8",
        newline="\n",
    )
    pedal_summary()


def pedal_summary() -> None:
    """Per note and breath: the (mass, tension) closest to pitch among the steady cells whose
    period is the note's, the lips' mass not falling as the breath grows."""
    g = json.loads((OUT / "pedal_grid.json").read_text(encoding="utf-8"))
    tub = json.loads((ROOT / "reports/brass/trombone/tuberlin.json").read_text(encoding="utf-8"))
    res = {}
    for note, cells in g["cells"].items():
        rows, last_mass = [], 0.0
        for b in g["breaths"]:
            ok = [
                (abs(k["cents"]), mass, ry, k)
                for mass, ry, bb, k in cells
                if bb == b and k["ok"] and mass >= last_mass and abs(k["cents"]) <= 30
            ]
            if not ok:
                rows.append({"breath_x": b, "mass": None})
                continue
            c, mass, ry, k = min(ok, key=lambda t: (t[0], t[1]))
            last_mass = mass
            rows.append({"breath_x": b, "mass": mass, "ratio": ry, "cents": k["cents"],
                         "lw": k["lw"]})  # fmt: skip
        t = tub["notes"].get(note, {})
        res[note] = {
            "ext_m": pedal_ext(tb.midi_of(note)),
            "rows": rows,
            "tu_pp": t.get("pp", {}).get("lw_db"),
            "tu_ff": t.get("ff", {}).get("lw_db"),
        }
        line = " ".join(f"{r['lw']:.0f}/{r['cents']:+.0f}/{r['mass']}" if r.get("mass") else "--"
                        for r in rows)  # fmt: skip
        print(f"{note:4s} TU pp {res[note]['tu_pp']} ff {res[note]['tu_ff']} | {line}")
    (OUT / "pedal_summary.json").write_text(json.dumps(res, indent=1), encoding="utf-8",
                                            newline="\n")  # fmt: skip


def _pedal_steep(args):
    """On the steepened bore: the tension by bracketed secant steps on the pitch at a row's
    breath and lip mass (``trombone_dynamics._steep``'s way, ~6 tries)."""
    m, e, b, mass, ry0 = args

    def play(ry):
        return _pedal_play(m, ry, e, b, mass, nl=1.0, seconds=_pedal_seconds(b))

    tries, ry, slope, lo, hi = [], ry0, 150.0, None, None
    for _ in range(6):
        c = play(ry)
        tries.append((ry, c))
        broken = not c["ok"] or abs(c["cents"]) > 150
        if not broken and abs(c["cents"]) <= 3.0:
            break
        if broken or c["cents"] > 0:
            hi = ry if hi is None else min(hi, ry)
        else:
            lo = ry if lo is None else max(lo, ry)
        good = [(r, t) for r, t in tries if t["ok"] and abs(t["cents"]) <= 150]
        if not good:
            ry = ry0 * (0.97 if len(tries) % 2 else 1.03)
            continue
        if len(good) >= 2:
            (r0, c0), (r1, c1) = good[-2], good[-1]
            if abs(r1 - r0) > 1e-6 and (c1["cents"] - c0["cents"]) / (r1 - r0) > 30:
                slope = (c1["cents"] - c0["cents"]) / (r1 - r0)
        last = good[-1]
        nxt = float(np.clip(last[0] - last[1]["cents"] / slope, 0.9, 1.4))
        if lo is not None and hi is not None and not (lo < nxt < hi):
            nxt = 0.5 * (lo + hi)
        ry = nxt
    return m, b, mass, [[round(r, 4), c] for r, c in tries]


def step_pedal_steep(workers: int, notes=None, breaths=None) -> None:
    """``notes``, ``breaths``: only these pedals' rows at these breaths, merged into
    pedal_summary_nl.json (its other rows kept as they are)."""
    summ = json.loads((OUT / "pedal_summary.json").read_text(encoding="utf-8"))
    lab.ready(lab.GEO, POINT)
    jobs = []
    for name, d in summ.items():
        m = tb.midi_of(name)
        if notes and m not in notes:
            continue
        for r in d["rows"]:
            if r.get("mass") is not None and (not breaths or r["breath_x"] in breaths):
                jobs.append((m, float(d["ext_m"]), r["breath_x"], r["mass"], r["ratio"]))
    print(f"{len(jobs)} rows", flush=True)
    with ProcessPoolExecutor(workers) as ex:
        res = list(ex.map(_pedal_steep, jobs))
    f = OUT / "pedal_summary_nl.json"
    out = json.loads(f.read_text(encoding="utf-8")) if (notes or breaths) and f.exists() else {}
    for m, b, mass, tries in res:
        name = tb.name_of(m)
        sd = summ[name]
        d = out.setdefault(name, {"ext_m": sd["ext_m"], "rows": [], "tries": {},
                                  "tu_pp": sd["tu_pp"], "tu_ff": sd["tu_ff"]})  # fmt: skip
        d["rows"] = [r for r in d["rows"] if r["breath_x"] != b]
        d["tries"][str(b)] = tries
        ok = [(r, c) for r, c in tries if c["ok"] and abs(c["cents"]) < 30]
        if ok:
            r, c = min(ok, key=lambda t: abs(t[1]["cents"]))
            d["rows"].append({"breath_x": b, "mass": mass, "ratio": r, "cents": c["cents"],
                              "lw": c["lw"]})  # fmt: skip
        else:
            d["rows"].append({"breath_x": b, "mass": mass, "ratio": None})
    for name, d in out.items():
        d["rows"].sort(key=lambda r: r["breath_x"])
        line = " ".join(f"{r['lw']:.0f}/{r['cents']:+.0f}" if r.get("ratio") else "--"
                        for r in d["rows"])  # fmt: skip
        print(f"{name:4s} TU pp {d['tu_pp']} ff {d['tu_ff']} | {line}")
    (OUT / "pedal_summary_nl.json").write_text(json.dumps(out, indent=1), encoding="utf-8",
                                               newline="\n")  # fmt: skip


def step_pedal_path() -> None:
    """Each pedal's path from pp to ff (``trombone_dynamics.step_path``'s levels: TU Berlin's
    trombonist's pp and ff by note, mf the row at the mf breath or the nearest under it),
    merged into dynamics/path_nl.json with the lips' mass per point (x ``LIPS["pedal"]``)."""
    sys.path.insert(0, str(ROOT / "scripts" / "brass"))
    import trombone_dynamics as td

    summ = json.loads((OUT / "pedal_summary_nl.json").read_text(encoding="utf-8"))
    tub = json.loads((ROOT / "reports/brass/trombone/tuberlin.json").read_text(encoding="utf-8"))
    tub = tub["notes"]
    tm = sorted(tb.midi_of(n) for n in tub)
    pp_t = np.array([tub[tb.name_of(m)]["pp"]["lw_db"] for m in tm])
    ff_t = np.array([tub[tb.name_of(m)]["ff"]["lw_db"] for m in tm])
    pfile = ROOT / "reports/brass/trombone/dynamics/path_nl.json"
    paths = json.loads(pfile.read_text(encoding="utf-8"))
    for name, d in summ.items():
        m = tb.midi_of(name)
        rows = [r for r in d["rows"] if r.get("ratio") is not None]
        keep = []
        for r in rows:
            if not keep or r["lw"] > keep[-1]["lw"] + 0.1:
                keep.append(r)
        if not keep:
            paths[name] = {"ok": False, "rows": 0, "pedal": True}
            print(f"{name:4s} no path")
            continue
        under = [r for r in keep if r["breath_x"] <= 1.0]
        mf_row = under[-1] if under else keep[0]
        pp = float(np.interp(m, tm, pp_t))
        ff = float(np.interp(m, tm, ff_t))
        mf = float(mf_row["lw"])
        lw = np.array([r["lw"] for r in keep])
        lb = np.log([r["breath_x"] for r in keep])
        ry = np.array([r["ratio"] for r in keep])
        ms = np.array([r["mass"] for r in keep])
        path = []
        for v in td.VELS:
            target = pp + (mf - pp) * v / 0.5 if v <= 0.5 else mf + (ff - mf) * (v - 0.5) / 0.5
            t = float(np.clip(target, lw[0], lw[-1]))
            b = float(np.exp(np.interp(t, lw, lb))) if lw.size > 1 else float(np.exp(lb[0]))
            path.append({"vel": v, "target_lw": round(target, 1), "lw": round(t, 1),
                         "breath_x": round(b, 3),
                         "ratio": round(float(np.interp(np.log(b), lb, ry)), 4),
                         "mass": round(float(np.interp(np.log(b), lb, ms)), 3)})  # fmt: skip
        paths[name] = {
            "ok": True, "pedal": True, "ext_m": d["ext_m"], "pp_tu": round(pp, 1),
            "ff_tu": round(ff, 1), "mf": round(mf, 1),
            "ff_short_db": round(max(0.0, ff - lw[-1]), 1),
            "pp_short_db": round(max(0.0, lw[0] - pp), 1), "path": path,
        }  # fmt: skip
        print(f"{name:4s} pp {pp:5.1f} mf {mf:5.1f} ff {ff:5.1f} | ours {lw[0]:5.1f}-{lw[-1]:5.1f}"
              f" | breath x {[q['breath_x'] for q in path]}"
              f" mass {[q['mass'] for q in path]}")  # fmt: skip
    pfile.write_text(json.dumps(paths, indent=1), encoding="utf-8", newline="\n")


# The pedals' soft end as the player plays it: each pedal held at pp and at vel 0.25 through
# ``trombone_player`` (nothing random, then ``PEDAL_DRAW_SEEDS`` draws of its random part), the
# period by the mouthpiece pressure's autocorrelation, the level as sound power (a start is a
# draw: docs/fable/TROMBONE_ENDS_FABLE.md problem 2; the user's brief, 2026-12-17).
PEDAL_DRAW_SEEDS = 5
PEDAL_DRAW_VELS = (0.0, 0.25)
PEDAL_DRAW_S = 2.0


def _pedal_draw(args):
    from tutti.brass import trombone_player as tpl
    from tutti.brass.trumpet_player import LineNote

    m, vel, seed = args
    h = tpl.PLAIN if seed == 0 else tpl.Habits()
    ln = [LineNote(m, 0.15, PEDAL_DRAW_S, False, vel)]
    out = tpl.play(ln, h, seed=max(seed, 1), point=POINT)
    t0, t1 = 0.15 + 0.5 * PEDAL_DRAW_S, 0.15 + 0.95 * PEDAL_DRAW_S
    r = lab.measure(out, m, t0, t1, bands=False)
    acf = acf_cents(np.asarray(out["mouthpiece"])[: int(t1 * lab.FS_SIM)], tb_hz(m), t0=t0)
    lw = None if r.get("rad_db") is None else round(r["rad_db"] + LW_DB, 1)
    return {"note": tb.name_of(m), "vel": vel, "seed": seed, "acf_cents": acf,
            "cents": r.get("cents"), "lw": lw}  # fmt: skip


def step_pedal_draws(notes: list[int], workers: int) -> None:
    lab.ready(lab.GEO, POINT)
    jobs = [
        (m, v, sd) for m in notes for v in PEDAL_DRAW_VELS for sd in range(PEDAL_DRAW_SEEDS + 1)
    ]
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_pedal_draw, jobs))
    tub = json.loads((ROOT / "reports/brass/trombone/tuberlin.json").read_text(encoding="utf-8"))
    path = json.loads((ROOT / "reports/brass/trombone/dynamics/path_nl.json").read_text(
        encoding="utf-8"))  # fmt: skip
    for m in notes:
        name = tb.name_of(m)
        tu = tub["notes"].get(name, {}).get("pp", {}).get("lw_db")
        pp = path.get(name, {}).get("pp_tu")
        for v in PEDAL_DRAW_VELS:
            rs = [r for r in rows if r["note"] == name and r["vel"] == v]
            got = [
                f"{r['lw']} dB "
                + ("-" if r["acf_cents"] is None else format(r["acf_cents"], "+.0f"))
                + " c"
                for r in rs
            ]
            print(f"{name:4s} vel {v:.2f} (TU pp {tu}, the path's pp {pp}): " + "  ".join(got))
    (OUT / "pedal_draws.json").write_text(json.dumps({"rows": rows}, indent=1), encoding="utf-8",
                                          newline="\n")  # fmt: skip


# --- placing notes by playing on their own embouchure (the top's lighter lips) -------------

PLACE_RYS = (1.2, 1.25, 1.3, 1.35, 1.4)


def _place_note(args):
    """Secant steps on the slide at each tension of ``PLACE_RYS`` at the mf breath (to 2 c or
    6 steps), the note's own lips (``trombone_lab.lip_for``); the tension whose placed note is
    steady and closest to pitch, then the note at 0.6 / 1 / 1.7 x the breath there."""
    m, e0 = args
    pa = lab.breath_mf_pa(m)

    def play(ry, e, b=1.0):
        r = lab.held(m, ry, e, b * pa, seconds=1.0, point=POINT, bands=False)
        ok = bool(r.get("speaks") and r.get("cents") is not None and ls.steady(r))
        return {"cents": r.get("cents"), "ok": ok, "rad_db": r.get("rad_db")}

    best = None
    for ry in PLACE_RYS:
        e, slope, tries = e0, SLOPE_C_PER_M, []
        r = play(ry, e)
        tries.append((e, r))
        for _ in range(6):
            if not r["ok"] or abs(r["cents"]) <= 2.0 or abs(r["cents"]) > 80:
                break
            e_new = float(np.clip(e - r["cents"] / slope, 0.0, 0.6))
            if abs(e_new - e) < 1e-4:
                break
            r_new = play(ry, e_new)
            if r_new["ok"] and r["ok"]:
                sl = (r_new["cents"] - r["cents"]) / (e_new - e)
                if sl < -100:
                    slope = sl
            e, r = e_new, r_new
            tries.append((e, r))
        oks = [(abs(rr["cents"]), ee, rr) for ee, rr in tries if rr["ok"]]
        if oks:
            c, ee, rr = min(oks, key=lambda t: t[0])
            if best is None or c < best[0] - 0.5:
                best = (c, ee, rr, ry, [(round(x, 4), y["cents"], y["ok"]) for x, y in tries])
    if best is None:
        return m, None
    c, e, r, ry, tries = best
    rows = [play(ry, e, b) for b in (0.6, 1.0, 1.7)]
    return m, {"ext_m": round(e, 4), "ratio": ry, "cents": [q["cents"] for q in rows],
               "steady": [q["ok"] for q in rows], "tries": tries}  # fmt: skip


def step_place(notes: list[int], guesses: dict[int, float], workers: int) -> None:
    """Merged into notes/positions.json (the notes before kept in positions_before_top.json)."""
    lab.ready(lab.GEO, POINT)
    jobs = [(m, guesses.get(m, ext_of(m) if m not in (75,) else 0.205)) for m in notes]
    with ProcessPoolExecutor(workers) as ex:
        res = list(ex.map(_place_note, jobs))
    f = NOTES_DIR / "positions.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    back = NOTES_DIR / "positions_before_top.json"
    if not back.exists():
        back.write_text(f.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    for m, v in res:
        pos, partial = lab.CHART[m]
        print(tb.name_of(m), v if v is None else {k: v[k] for k in ("ext_m", "ratio", "cents")},
              flush=True)  # fmt: skip
        if v is None:
            d["notes"].pop(str(m), None)
            continue
        d["notes"][str(m)] = {"name": tb.name_of(m), "position": pos, "partial": partial,
                              "ratio": v["ratio"], "guess_m": None, "ext_m": v["ext_m"],
                              "tries": v["tries"], "cents": v["cents"], "steady": v["steady"],
                              "embouchure": list(lab.embouchure_of(m))}  # fmt: skip
    d["top"] = "notes over F4 placed on the top's embouchure (trombone_ends.py place)"
    f.write_text(json.dumps(d, indent=1), encoding="utf-8", newline="\n")


def show(name: str) -> None:
    d = json.loads((OUT / name).read_text(encoding="utf-8"))
    print(f"== {name}  (cents if steady, s = speaks unsteady, . = silent)")
    for note, cells in d["cells"].items():
        print(f"-- {note}   breaths x: " + " ".join(f"{b:>6}" for b in d["breaths"]))
        for ry in d["rys"]:
            line = []
            for b in d["breaths"]:
                c = next(k for r, bb, k in cells if r == ry and bb == b)
                if not c["speaks"] or c["cents"] is None:
                    line.append("     .")
                elif c.get("acf_cents") is not None and abs(c["acf_cents"] - c["cents"]) > 50:
                    line.append(f"{'~' + format(c['acf_cents'], '+.0f'):>6}")
                elif c["steady"]:
                    line.append(f"{c['cents']:+6.0f}")
                else:
                    line.append(f"{'s' + format(c['cents'], '+.0f'):>6}")
            print(f"   ry {ry:4.2f}             " + " ".join(line))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument(
        "step",
        choices=(
            "pedal",
            "top",
            "show",
            "pedal-place",
            "pedal-grid",
            "pedal-summary",
            "pedal-steep",
            "pedal-path",
            "pedal-draws",
            "place",
        ),  # fmt: skip
    )
    ap.add_argument("name", nargs="?")
    ap.add_argument("--notes", default=None)
    ap.add_argument("--lips", default="trombone")
    ap.add_argument("--nl", action="store_true")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--rys", default=None, help="lo,hi,step")
    ap.add_argument("--breaths", default=None, help="comma list (x the mf law)")
    ap.add_argument("--tag", default="")
    ap.add_argument("--masses", default=None, help="x the pedal lip's mass law (pedal-grid)")
    ap.add_argument("--ext", default=None, help="NOTE=M,...: a note's extension (pedal, top)")
    a = ap.parse_args()
    if a.step == "show":
        show(a.name)
        return
    if a.step == "pedal-place":
        step_pedal_place(a.workers)
        return
    pnotes = [tb.midi_of(n) for n in a.notes.split(",")] if a.notes else None
    if a.step == "pedal-grid":
        ms = tuple(float(v) for v in a.masses.split(",")) if a.masses else None
        br = tuple(float(v) for v in a.breaths.split(",")) if a.breaths else None
        prys = tuple(float(v) for v in a.rys.split(",")) if a.rys else None
        step_pedal_grid(a.workers, ms, br, pnotes, prys)
        return
    if a.step == "pedal-summary":
        pedal_summary()
        return
    if a.step == "pedal-steep":
        br = tuple(float(v) for v in a.breaths.split(",")) if a.breaths else None
        step_pedal_steep(a.workers, pnotes, br)
        return
    if a.step == "pedal-path":
        step_pedal_path()
        return
    if a.step == "pedal-draws":
        step_pedal_draws(pnotes or [tb.midi_of(n) for n in ("A#1", "A1", "G#1")], a.workers)
        return
    if a.step == "place":
        for kv in (a.ext or "").split(","):
            if kv:
                k, v = kv.split("=")
                EXT_OVERRIDE[tb.midi_of(k)] = float(v)
        ns = [tb.midi_of(n) for n in a.notes.split(",")]
        step_place(ns, dict(EXT_OVERRIDE), a.workers)
        return
    for kv in (a.ext or "").split(","):
        if kv:
            k, v = kv.split("=")
            EXT_OVERRIDE[tb.midi_of(k)] = float(v)
    default = "A#1" if a.step == "pedal" else "D#5,F5"
    notes = [tb.midi_of(n) for n in (a.notes or default).split(",")]
    rys = None
    if a.rys:
        lo, hi, st = (float(v) for v in a.rys.split(","))
        rys = tuple(round(lo + st * k, 3) for k in range(int(round((hi - lo) / st)) + 1))
    br = tuple(float(v) for v in a.breaths.split(",")) if a.breaths else None
    run(a.step, notes, a.lips.split(","), 1.0 if a.nl else 0.0, a.workers, rys, br, a.tag)


if __name__ == "__main__":
    main()
