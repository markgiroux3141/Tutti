"""Check 1g: the listening set's two misses (F4 slurred from D4 at p, the tongued G4 after F4
at p) and two more joins, on the steepened bore, with the arriving note's lips 0 / 25 / 50 c
higher from the join on. (e1c_slot.py is the full version, one take after another.)

    .venv/Scripts/python.exe docs/fable/trombone_ends/e1g_steep.py
"""

from __future__ import annotations

import time
from concurrent.futures import ProcessPoolExecutor

from common import save
from e1c_slot import play

CASES = [("F4", "G4", "t", "p"), ("D4", "F4", "s", "p"), ("E4", "G4", "s", "p"),
         ("G4", "A#4", "t", "p"), ("F4", "G4", "t", "mf"), ("G4", "A4", "s", "p")]  # fmt: skip
RAISE = (0.0, 25.0, 50.0)


def job(args):
    return play(*args)


def main() -> None:
    t0 = time.time()
    jobs = [(a, b, how, dyn, c) for a, b, how, dyn in CASES for c in RAISE]
    with ProcessPoolExecutor(6) as ex:
        rows = list(ex.map(job, jobs))
    save("e1g_steep", rows)
    for a, b, how, dyn in CASES:
        got = [
            r["cents"] for r in rows if (r["from"], r["to"], r["how"], r["dyn"]) == (a, b, how, dyn)
        ]
        print(f"{a:>3s} -> {b:<3s} {how:3s} {dyn:2s}  lips +0/25/50 c:", got)
    print(f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
