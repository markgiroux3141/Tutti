"""Gap A, check 4: the four joins the rule still loses in a draw, each with one thing changed.

``a3_rules.py --rule R2b --seeds 3`` (the rule: the lips 300 c past the note going up, 150 c
under going down, no dwell, the air eased 0.8; the lips' draw kept 30 c inside the slot) lands
76 / 76 / 74 / 74 of the 76 joins. The four misses are two joins, each slurred and
soft-tongued: F4 to G4 at mf in seed 2 (a partial over) and A4 to G4 at p in seed 3 (stays on
A4). Here those four takes are played again with one size of the rule or one random part
changed (``a3_rules.take``, so the same code; the variants are rule sets held in this file):

- ``up200`` / ``up250``: the reach up 200 or 250 c for 300;
- ``down200`` / ``down250``: the reach down 200 or 250 c for 150;
- ``no_lips`` / ``no_level`` / ``no_slide`` / ``no_onset``: that random part off;
- ``room50``: the lips' draw kept 50 c inside the slot;
- ``R2``: the rule without the 30 c bound (the player's 10 c).

Every size is design: found by playing. -> a4_left.json
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor

import a3_rules
from common import lab, save

BASE = a3_rules.rule_file()["R2b"]
LEFT = (("F4", "G4", "s", "mf", 2), ("F4", "G4", "leg", "mf", 2),
        ("A4", "G4", "s", "p", 3), ("A4", "G4", "leg", "p", 3))  # fmt: skip


def _with(**habits) -> dict:
    return {**BASE, "habits": {**BASE["habits"], **habits}}


def _reach(way: str, cents: float) -> dict:
    out = dict(BASE)
    for k in (way, "leg_" + way):
        out[k] = [cents, *BASE[k][1:]]
    return out


VARIANTS: dict[str, dict] = {
    "up200": _reach("up", 200.0),
    "up250": _reach("up", 250.0),
    "down200": _reach("down", 200.0),
    "down250": _reach("down", 250.0),
    "no_lips": _with(lip_scatter_cents=0.0, lip_wander_cents=0.0, pitch_slow_cents=0.0),
    "no_level": _with(level_drift_db=0.0, level_slow_db=0.0),
    "no_slide": _with(slide_err_m=0.0),
    "no_onset": _with(onset_drift=0.0),
    "room50": _with(lip_draw_room_cents=50.0),
}
# in every process (the workers import this module): the variants beside a3_rules' own
a3_rules.RULES.update({"a4_" + k: v for k, v in VARIANTS.items()})
NAMES = ("R2b", "R2", *("a4_" + k for k in VARIANTS))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    jobs = [(n, *j) for j in LEFT for n in NAMES]
    print(f"{len(jobs)} takes on {a.workers} workers", flush=True)
    lab.ready(lab.GEO, "power")
    with ProcessPoolExecutor(a.workers) as ex:
        rows = list(ex.map(a3_rules.take, jobs, chunksize=1))
    save("a4_left", rows)
    print(f"{'':24s}" + "".join(f"{n.removeprefix('a4_'):>9s}" for n in NAMES))
    for j in LEFT:
        got = {r["rule"]: r for r in rows
               if (r["from"], r["to"], r["how"], r["dyn"], r["seed"]) == j}  # fmt: skip
        print(f"{j[0]:>3s} -> {j[1]:<3s} {j[2]:3s} {j[3]:2s} seed {j[4]}"
              + "".join("        -" if got[n]["cents"] is None else f"{got[n]['cents']:+9.0f}"
                        for n in NAMES))  # fmt: skip


if __name__ == "__main__":
    main()
