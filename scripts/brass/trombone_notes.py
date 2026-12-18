"""The trombone's notes with the lips (TROMBONE_PLAN.md T3-T5).

    uv run python scripts/brass/trombone_notes.py first      # first position: the lips' tension
    uv run python scripts/brass/trombone_notes.py positions  # each note's slide, found by playing

``first``: the open series in first position (the slide in), each note's lip tension (the
opening's resonance over the note, ``RYS``) swept at a soft, an mf and a loud breath, the tension
picked by the horn's rule (``horn_notes.pick``: steady soft and mf, closest to pitch at mf, its
neighbours steady too). ``positions``: every note of the standard chart (``trombone_lab.CHART``)
at the extension where it plays in tune at mf, by secant steps on the played pitch from the
bore's own guess (the resonance moved by the note's interval; a player places the slide by ear),
then held soft, mf and loud there.

-> reports/brass/trombone/notes/ (first.json, positions.json)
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
from tutti.brass import trombone_slide as ts  # noqa: E402

OUT = ROOT / "reports" / "brass" / "trombone" / "notes"
RYS = tuple(round(0.95 + 0.025 * k, 3) for k in range(17))  # the horn's grid
# the pedal and the top need tighter lips than the horn's grid reaches (at 1.35 the pedal sits
# 2 semitones under its note at mf, D5 and F5 on the partial below)
RYS_HI = tuple(round(1.3 + 0.025 * k, 3) for k in range(25))
HIGH = (34, 74, 77)
BREATHS = (0.6, 1.0, 1.7)  # soft, mf, loud: x the players' mf pressure (as the horn's)
# the open series in first position: pedal B flat 1 and partials 2-10 (A flat 4, the 7th, is
# not used in first position by players; it is played here to see the bore)
FIRST = (34, 46, 53, 58, 62, 65, 68, 70, 72, 74, 77)
PARTIAL = {34: 1, 46: 2, 53: 3, 58: 4, 62: 5, 65: 6, 68: 7, 70: 8, 72: 9, 74: 10, 77: 12}


def lip_tag() -> str:
    return "" if lab.LIP_NAME == lab.LIP_DEFAULT else f"_lips_{lab.LIP_NAME}"


def save(name: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}{lip_tag()}.json").write_text(
        json.dumps(obj, indent=1, default=float), encoding="utf-8", newline="\n"
    )


def load(name: str) -> dict:
    return json.loads((OUT / f"{name}{lip_tag()}.json").read_text(encoding="utf-8"))


def pick(cells: list) -> dict:
    """The horn's rule (``horn_notes.pick``, copied: that script is the horn's)."""

    def holds(x) -> bool:
        return bool(ls.steady(x)) and abs(x["cents"]) < 60.0

    mf = [holds(r[1]) for _ry, r in cells]
    soft = [mf[k] and bool(ls.steady(r[0])) for k, (_ry, r) in enumerate(cells)]
    ok = soft if any(soft) else mf
    best = None
    for k, (ry, r) in enumerate(cells):
        if not ok[k]:
            continue
        secure = 0 < k < len(cells) - 1 and ok[k - 1] and ok[k + 1]
        soft_c = r[0].get("cents")
        soft_c = 120.0 if soft_c is None else soft_c
        cost = abs(r[1]["cents"]) + 0.5 * abs(soft_c) + (0.0 if secure else 30.0)
        if best is None or cost < best[0]:
            best = (cost, ry, r, secure)
    if best is None:
        return {"ratio": None}
    _c, ry, r, secure = best
    return {
        "ratio": ry,
        "cents": r[1]["cents"],
        "cents_soft": r[0].get("cents"),
        "cents_loud": r[2].get("cents"),
        "loud_steady": bool(ls.steady(r[2])),
        "soft_steady": any(soft),
        "secure": secure,
        "closed": r[1].get("closed"),
        "rad_db": [x.get("rad_db") for x in r],
    }


def _cell(args):
    m, ry, ext = args
    rows = []
    for b in BREATHS:
        r = lab.held(m, ry, ext, b * lab.breath_mf_pa(m), seconds=1.0, bands=False)
        rows.append({k: v for k, v in r.items() if k != "out"})
    return m, ry, rows


def step_first(workers: int) -> None:
    lab.ready(lab.GEO)
    jobs = [(m, ry, 0.0) for m in FIRST for ry in (RYS_HI if m in HIGH else RYS)]
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_cell, jobs, chunksize=2))
    out = {}
    for m in FIRST:
        cells = [(ry, r) for mm, ry, r in rows if mm == m]
        out[m] = pick(cells)
        out[m]["partial"] = PARTIAL[m]
        out[m]["cells"] = [{"ratio": ry, "rows": r} for ry, r in cells]
        v = {k: w for k, w in out[m].items() if k != "cells"}
        print(f"  {tb.name_of(m):4s}: {v}", flush=True)
    save("first", {"lip": lab.LIP_NAME, "rys": RYS, "rys_high": RYS_HI, "high": HIGH,
                   "breaths": BREATHS, "notes": out})  # fmt: skip


# --- positions ---------------------------------------------------------------------------------


def resonance_table(prep, rad) -> tuple[np.ndarray, np.ndarray]:
    """The bore's resonances 1-12 (Hz) at extensions 0 to the stop by 1 cm (the solved bell's
    load at the mouth)."""
    from scripts.brass.trombone_bore import peaks

    f = np.arange(30.0, 900.0, 0.1)
    y = ts.end_admittance(prep, f, rad)
    exts = np.round(np.arange(0.0, ts.EXT_MAX_M + 1e-9, 0.01), 3)
    rows = []
    for e in exts:
        pk = [p[0] for p in peaks(ts.impedance(prep.sn, float(e), f, lambda _f: y), f)]
        rows.append((pk + [np.nan] * 12)[:12])
    return exts, np.array(rows)


def align(res: np.ndarray) -> np.ndarray:
    """Each row's columns as resonances 1-12: past ~0.33 m the first resonance falls under the
    table's 30 Hz and every peak moves a column left (a row whose first peak is above 60 Hz is
    moved back)."""
    out = res.copy()
    for k in range(out.shape[0]):
        if out[k, 0] > 60.0:
            out[k] = np.r_[np.nan, res[k, :-1]]
    return out


def _guess(exts: np.ndarray, res: np.ndarray, m: int, partial: int) -> float:
    """The extension whose resonance ``partial`` lies the note's interval under first position's
    (first position's played offset carried along)."""
    m0 = next(k for k, v in PARTIAL.items() if v == partial)
    want = res[0, partial - 1] * 2 ** ((m - m0) / 12.0)
    col = res[:, partial - 1]  # falling with the extension
    return float(np.interp(-want, -col, exts))


def _place(args):
    """Secant steps on the played pitch at mf (to 2 c or 6 steps), then soft and loud there."""
    m, partial, ratio, e0 = args
    pa = lab.breath_mf_pa(m)

    def play(e):
        r = lab.held(m, ratio, e, pa, seconds=1.0, bands=False)
        return {k: v for k, v in r.items() if k != "out"}

    tries = []
    e = float(np.clip(e0, 0.0, ts.EXT_MAX_M))
    r = play(e)
    tries.append((e, r))
    # cents per metre near the guess: the note's frequency falls as the tube's length grows
    slope = -1200 / math.log(2) / 2.95  # ~ -587 c/m (tube ~2.95 m at mid positions)
    for _ in range(6):
        if not r.get("speaks") or r.get("cents") is None or abs(r["cents"]) > 150:
            break
        if abs(r["cents"]) <= 2.0:
            break
        e_new = float(np.clip(e - r["cents"] / slope, 0.0, ts.EXT_MAX_M))
        if e_new == e:
            break
        r_new = play(e_new)
        if r_new.get("speaks") and r_new.get("cents") is not None and abs(e_new - e) > 1e-4:
            s = (r_new["cents"] - r["cents"]) / (e_new - e)
            if s < -100:  # keep the slope physical
                slope = s
        e, r = e_new, r_new
        tries.append((e, r))
    rows = [
        {k: v for k, v in lab.held(m, ratio, e, b * pa, seconds=1.0, bands=False).items()
         if k != "out"}
        for b in BREATHS
    ]  # fmt: skip
    return m, e, [{"ext_m": round(x, 4), "cents": y.get("cents")} for x, y in tries], rows


def step_positions(workers: int) -> None:
    first = load("first")["notes"]
    prep = lab.ready(lab.GEO)
    rad = lab.rad_for(lab.GEO)
    rfile = OUT / "resonances.json"  # the bore's alone (no lip in it)
    if rfile.exists():
        d = json.loads(rfile.read_text(encoding="utf-8"))
        exts, res = np.array(d["ext_m"]), np.array(d["hz"], float)
    else:
        exts, res = resonance_table(prep, rad)
        d = {"tuning_m": lab.GEO.tuning_m, "ext_m": exts.tolist(), "hz": np.round(res, 2).tolist()}
        rfile.write_text(json.dumps(d), encoding="utf-8")
    res = align(res)
    jobs = []
    for m, (pos, partial) in sorted(lab.CHART.items()):
        if m in lab.PEDALS:
            continue
        m0 = next((k for k, v in PARTIAL.items() if v == partial), None)
        if m0 is None or first[str(m0)]["ratio"] is None:
            print(f"  {tb.name_of(m)}: no first-position tension for partial {partial}")
            continue
        ratio = first[str(m0)]["ratio"]
        e0 = _guess(exts, res, m, partial)
        jobs.append((m, partial, ratio, e0))
        print(
            f"  {tb.name_of(m):4s} position {pos} partial {partial}: guess {e0:.4f} m", flush=True
        )
    with ProcessPoolExecutor(workers) as ex:
        res = list(ex.map(_place, jobs))
    out = {}
    for (m, partial, ratio, e0), (_m, e, tries, rows) in zip(jobs, res, strict=True):
        pos = lab.CHART[m][0]
        out[m] = {
            "name": tb.name_of(m), "position": pos, "partial": partial, "ratio": ratio,
            "guess_m": round(e0, 4), "ext_m": round(e, 4), "tries": tries,
            "cents": [r.get("cents") for r in rows],
            "steady": [bool(ls.steady(r)) for r in rows],
            "rows": rows,
        }  # fmt: skip
        v = {k: w for k, w in out[m].items() if k not in ("rows", "tries")}
        print(f"  {v}", flush=True)
    save("positions", {"lip": lab.LIP_NAME, "breaths": BREATHS, "notes": out})


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("step", choices=("first", "positions"))
    ap.add_argument("--workers", type=int, default=7)
    a = ap.parse_args()
    if a.step == "first":
        step_first(a.workers)
    else:
        step_positions(a.workers)


if __name__ == "__main__":
    main()
