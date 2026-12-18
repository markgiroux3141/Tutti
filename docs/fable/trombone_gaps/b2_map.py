"""Gap B, check 2: where over the breath and the lips do the soft D5, E5 and F5 sound cleanly?

Each note from silence on the steepened bore with the player's own start (PLAIN at vel 0.25:
the breath built behind the tongue, the scoop as the player bounds it), its breath and its
lips set by hand: the breath ``BREATHS`` x the mf law, the lips ``RAISES`` cents of tension over
a reference ratio (the note's vel-0.25 row before the window, path_nl_floor.json). Read over
0.18-0.54 s: the period (as the window's), the strongest line near the note and the line at
half of it (a period-doubled note reads an octave down by its period while its strongest line is
still the note), ``lip_soft.measure``'s level, pitch and steadiness.

A cell is clean when the period is within 30 c and the half-frequency line is at least 30 dB
under the note's.

    .venv/Scripts/python.exe docs/fable/trombone_gaps/b2_map.py [--workers 4] [--notes D5,E5,F5]
"""

from __future__ import annotations

import argparse
import json
import math
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from common import (
    FS_SIM,
    LAND_C,
    ROOT,
    LineNote,
    acf_cents,
    controls,
    hz,
    lab,
    lines_db,
    run,
    save,
    tb,
)

from tutti.brass import lip_soft as ls

BREATHS = (0.3, 0.36, 0.42, 0.5, 0.6, 0.7, 0.8)
RAISES = (-50.0, -25.0, 0.0, 25.0, 50.0, 75.0, 100.0)
T_ON, NOTE_S, VEL = 0.15, 0.6, 0.25
LW_DB = 10 * math.log10(4 * math.pi * 1.524**2)
SUB_DB = -30.0


def ref_ratio(name: str) -> float:
    path = json.loads(
        (ROOT / "reports/brass/trombone/dynamics/path_nl_floor.json").read_text("utf-8")
    )
    return float(next(q for q in path[name]["path"] if float(q["vel"]) == VEL)["ratio"])


def take(args) -> dict:
    name, b, c, variant = args
    m = tb.midi_of(name)
    ln = [LineNote(m, T_ON, NOTE_S, False, VEL)]
    if variant == "no_scoop":
        ln[0].own = (("onset_cents", 0.0),)
    ctl, ext, emb = controls(ln)
    # the start's shape kept, its sizes set: the breath's plateau and the lips' settled tension
    i = int((T_ON + 0.3) * FS_SIM)
    ctl.mouth_pa = ctl.mouth_pa * (
        b * lab.breath_mf_pa(m) / float(np.median(ctl.mouth_pa[i - 4800 : i]))
    )
    scoop = ctl.lip_hz / ctl.lip_hz[i]  # the scoop and its settling, re the settled lips
    k = int((T_ON - 0.05) * FS_SIM)
    scoop[:k] = scoop[k]
    scoop = np.minimum(scoop, 1.0) if variant != "lips_still" else np.ones_like(scoop)
    f_lip = ref_ratio(name) * 2 ** (c / 1200) * hz(m)
    ctl.lip_hz = scoop * f_lip
    out = run(ctl, ext, emb)
    x = out["mouthpiece"]
    t0, t1 = T_ON + 0.18, T_ON + 0.54
    r = lab.measure(out, m, t0, T_ON + NOTE_S - 0.02, bands=False)
    ln_db = lines_db(x, hz(m), t0, t1, ks=(0.5, 1.0))
    cents = acf_cents(x, hz(m), t0, t1)
    sub = ln_db["0.5"][1] - ln_db["1.0"][1]
    return {
        "note": name, "breath_x": b, "raise_c": c, "variant": variant, "cents": cents,
        "line_hz": ln_db["1.0"][0], "line_c": round(1200 * math.log2(ln_db["1.0"][0] / hz(m)), 1),
        "sub_db": round(sub, 1), "lw": None if r.get("rad_db") is None else
        round(r["rad_db"] + LW_DB, 1), "speaks": bool(r.get("speaks")),
        "steady": bool(ls.steady(r)) if r.get("speaks") else False, "alt_db": r.get("alt_db"),
        "meas_cents": r.get("cents"),
        "clean": cents is not None and abs(cents) <= LAND_C and sub <= SUB_DB,
    }  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--notes", default="D5,E5,F5")
    ap.add_argument("--variant", default="player")
    ap.add_argument("--breaths", default="")
    ap.add_argument("--raises", default="")
    a = ap.parse_args()
    breaths = tuple(float(v) for v in a.breaths.split(",")) if a.breaths else BREATHS
    raises = tuple(float(v) for v in a.raises.split(",")) if a.raises else RAISES
    lab.ready(lab.GEO, "power")
    notes = a.notes.split(",")
    tag = "" if a.variant == "player" else f"_{a.variant}"
    f = ROOT / "docs/fable/trombone_gaps" / f"b2_map{tag}.json"
    old = {}
    if f.exists():
        old = {
            (q["note"], q["breath_x"], q["raise_c"]): q for q in json.loads(f.read_text("utf-8"))
        }
    jobs = [(n, b, c, a.variant) for n in notes for b in breaths for c in raises
            if (n, b, c) not in old]  # fmt: skip
    print(f"{len(jobs)} takes", flush=True)
    with ProcessPoolExecutor(a.workers) as ex:
        new = list(ex.map(take, jobs, chunksize=1))
    old.update({(q["note"], q["breath_x"], q["raise_c"]): q for q in new})
    save(f"b2_map{tag}", list(old.values()))
    rows = list(old.values())
    breaths = sorted({q["breath_x"] for q in rows})
    raises = sorted({q["raise_c"] for q in rows})
    for n in notes:
        print(f"{n}: reference ratio {ref_ratio(n):.4f}; per cell: period c / half-line dB re the"
              " note / sound power dB   (* clean)")  # fmt: skip
        print("  breath x   " + "".join(f"{c:+18.0f} c" for c in raises))
        for b in breaths:
            cells = []
            for c in raises:
                r = old.get((n, b, c))
                if r is None:
                    cells.append(" " * 17)
                    continue
                cs = "    -" if r["cents"] is None else f"{r['cents']:+5.0f}"
                lw = "  -  " if r["lw"] is None else f"{r['lw']:5.1f}"
                cells.append(f"{cs}/{r['sub_db']:+4.0f}/{lw}{'*' if r['clean'] else ' '}")
            print(f"  {b:8.2f}   " + "  ".join(cells))


if __name__ == "__main__":
    main()
