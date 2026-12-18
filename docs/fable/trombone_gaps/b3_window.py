"""Gap B, check 3: the window, through the player, of a soft top row put beside the doubling band.

A candidate row (a note at vel 0.25: a breath x the mf law and the lips' ratio) is set in the
player's table in memory (``trombone_player.follow().rows``: the row's breath, its lips against
the mf row's, its level taken as its target's so the player asks for exactly this breath; its
floor and room set to ``BOUND_C`` so the player's scoop is bounded as on a placed row). Then the
window's own joins (``trombone_dynamics.join_take``: from silence, tongued after the neighbour a
partial below, slurred from it, tongued after the neighbour a partial above) at raises of the
arriving lips, read as the window reads them (the period within 30 c over 0.18-0.54 s) and with
the half-frequency line (a period-doubled note).

Nothing is written outside this folder; the stored path is not touched.

    .venv/Scripts/python.exe docs/fable/trombone_gaps/b3_window.py [--workers 4] [--only D5a,F5a]
"""

from __future__ import annotations

import argparse
import copy
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from common import FS_SIM, HERE, LAND_C, ROOT, P, hz, lab, lines_db, load, save, tb

sys.path.insert(0, str(ROOT / "scripts" / "brass"))
import trombone_dynamics as td  # noqa: E402

from tutti.brass import brass  # noqa: E402

VEL = 0.25
RAISES = (-37.5, -25.0, -12.5, 0.0, 12.5, 25.0, 37.5)
JOINS = ("silence", "below_t", "above_t", "below_s")
BOUND_C = 25.0
SUB_DB = -30.0
# name: (note, the breath x the mf law, cents of tension over the row before the window
# (path_nl_floor.json)); read off b2_map.log's clean cells on either side of the doubling band
BELOW = "D5a"
CANDIDATES = {
    "D5a": ("D5", 0.50, 12.5),
    "D5b": ("D5", 0.36, -12.5),
    "E5a": ("E5", 0.50, 12.5),
    "E5b": ("E5", 0.36, 37.5),
    "F5a": ("F5", 0.36, -37.5),
    "F5b": ("F5", 0.50, -25.0),
    # from the finer map (b2_map.py --breaths ...): D5 just over the band and under it
    "D5c": ("D5", 0.45, -25.0),
    "D5d": ("D5", 0.33, -50.0),
}


_STOCK: dict = {}


def ref_ratio(name: str) -> float:
    import json

    from common import ROOT

    path = json.loads(
        (ROOT / "reports/brass/trombone/dynamics/path_nl_floor.json").read_text("utf-8")
    )
    return float(next(q for q in path[name]["path"] if float(q["vel"]) == VEL)["ratio"])


def patch(name: str, breath_x: float, cents: float, fresh: bool = True) -> None:
    """The note's vel-0.25 row of the player's table moved to the candidate (this process).
    ``fresh``: from the stored table (a neighbour may be another candidate's note)."""
    m = tb.midi_of(name)
    rows = P.follow().rows
    if not _STOCK:
        _STOCK.update(copy.deepcopy(rows))
    if fresh:
        rows.clear()
        rows.update(copy.deepcopy(_STOCK))
    row = rows[m]
    i = row["vels"].index(VEL)
    row["over"][i] = breath_x * lab.breath_mf_pa(m) / (brass.BREATH_K_PA_HZ * hz(m))
    row["lip"][i] = ref_ratio(name) * 2 ** (cents / 1200) / row["ratio"]
    row["lw"][i] = row["target_lw"][i]
    for key in ("floor", "room"):
        if key in row:
            row[key][i] = BOUND_C
    if i > 0 and row["over"][i - 1] >= row["over"][i]:  # F5: pp is the same row
        row["over"][i - 1] = 0.97 * row["over"][i]
        row["lip"][i - 1] = row["lip"][i]
        row["lw"][i - 1] = row["lw"][i] - 1.0


def take(args) -> dict:
    cand, join, c = args
    name, b, cents = CANDIDATES[cand]
    patch(name, b, cents)
    if name != "D5":  # E5's and F5's neighbour below is D5: its soft row as its candidate
        patch(*CANDIDATES[BELOW], fresh=False)
    m = tb.midi_of(name)
    out, t1 = td.join_take(m, VEL, join, c)
    if out is None:
        return {"cand": cand, "join": join, "raise_c": c, "cents": None, "none": True}
    x = np.asarray(out["mouthpiece"], float)
    got = td._acf_cents(x[int((t1 + 0.18) * FS_SIM) : int((t1 + 0.54) * FS_SIM)], m)
    ln = lines_db(x, hz(m), t1 + 0.18, t1 + 0.54, ks=(0.5, 1.0))
    r = lab.measure(out, m, t1 + 0.18, t1 + td.WINDOW_NOTE_S - 0.02, bands=False)
    return {
        "cand": cand, "join": join, "raise_c": c, "cents": got,
        "sub_db": round(ln["0.5"][1] - ln["1.0"][1], 1),
        "lw": None if r.get("rad_db") is None else round(r["rad_db"] + td.LW_DB, 1),
        "meas_cents": r.get("cents"),
    }  # fmt: skip


def show(rows: list[dict], cands: list[str]) -> None:
    for cand in cands:
        name, b, cents = CANDIDATES[cand]
        mine = [q for q in rows if q["cand"] == cand]
        if not mine:
            continue
        print(f"{cand}: {name} at {b:.2f} x the mf breath, lips {cents:+.1f} c re the row"
              f" (ratio {ref_ratio(name) * 2 ** (cents / 1200):.4f})")  # fmt: skip
        print("  raise c   " + "".join(f"{c:+9.1f}" for c in RAISES))
        lands = {c: True for c in RAISES}
        for j in JOINS:
            cells = []
            for c in RAISES:
                q = next((q for q in mine if q["join"] == j and q["raise_c"] == c), None)
                if q is None or q.get("none"):
                    cells.append("        ·")
                    continue
                ok = q["cents"] is not None and abs(q["cents"]) <= LAND_C
                dbl = ok and q["sub_db"] > SUB_DB
                if j in td.WINDOW_BOUNDS and not ok:
                    lands[c] = False
                cs = "    -" if q["cents"] is None else f"{q['cents']:+6.0f}"
                cells.append(f"  {cs}{'d' if dbl else ' '}")
            print(f"  {j:9s} " + "".join(cells))
        sil = [q for q in mine if q["join"] == "silence" and q["lw"] is not None
               and q["cents"] is not None and abs(q["cents"]) <= LAND_C]  # fmt: skip
        run, best = [], []
        for c in RAISES:
            run = run + [c] if lands[c] else []
            best = run if len(run) > len(best) else best
        if best:
            k0, k1 = RAISES.index(best[0]), RAISES.index(best[-1])
            lo = best[0] if k0 == 0 else 0.5 * (best[0] + RAISES[k0 - 1])
            hi = best[-1] if k1 == len(RAISES) - 1 else 0.5 * (best[-1] + RAISES[k1 + 1])
            lw = [q["lw"] for q in sil if lo <= q["raise_c"] <= hi]
            print(f"  window {lo:+.1f}..{hi:+.1f} c ({hi - lo:.1f} wide"
                  f"{', open at the ladder end' if k0 == 0 or k1 == len(RAISES) - 1 else ''});"
                  f" sound power from silence {min(lw):.1f}-{max(lw):.1f} dB"
                  " (the row's target"
                  f" {P.follow().rows[tb.midi_of(name)]['target_lw'][1]:.1f})")  # fmt: skip
        else:
            print("  no window")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--only", default="")
    ap.add_argument("--show", action="store_true")
    a = ap.parse_args()
    cands = a.only.split(",") if a.only else list(CANDIDATES)
    f = HERE / "b3_window.json"
    old = {(q["cand"], q["join"], q["raise_c"]): q for q in load("b3_window")} if f.exists() else {}
    if not a.show:
        lab.ready(lab.GEO, "power")
        jobs = [(k, j, c) for k in cands for j in JOINS for c in RAISES
                if not (j.startswith("above")
                        and td.neighbour(tb.midi_of(CANDIDATES[k][0]), "above")
                        is None)]  # fmt: skip
        print(f"{len(jobs)} takes on {a.workers} workers", flush=True)
        with ProcessPoolExecutor(a.workers) as ex:
            for q in ex.map(take, jobs, chunksize=1):
                old[(q["cand"], q["join"], q["raise_c"])] = q
        save("b3_window", list(old.values()))
    show(list(old.values()), cands)


if __name__ == "__main__":
    main()
