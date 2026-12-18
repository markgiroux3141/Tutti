"""Check 1c: the player's failing joins at p and mf with the arriving note's lips held higher in
its slot for the whole note (the path's tension x 2^(c / 1200) from the join on), all else as
the player plays it, on the steepened bore (six takes at a time).

    .venv/Scripts/python.exe docs/fable/trombone_ends/e1c_slot.py
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import numpy as np
from common import FS_SIM, LineNote, V, controls, pitch_cents, run, save, tb

# (first note, second note, how the second is joined: "t" tongued, "s" slurred, "leg" soft tongue)
PAIRS = [("F4", "G4", "t"), ("G4", "A#4", "t"), ("E4", "G4", "s"), ("D4", "F4", "s"),
         ("G4", "A4", "s"), ("A4", "G4", "s"), ("E4", "G4", "leg"), ("D4", "F4", "leg"),
         ("G4", "A4", "leg")]  # fmt: skip
RAISE = (0.0, 25.0, 50.0, 75.0, 100.0)


def play(a: str, b: str, how: str, dyn: str, cents: float) -> dict:
    v = V[dyn]
    ln = [
        LineNote(tb.midi_of(a), 0.15, 0.6, False, v),
        LineNote(tb.midi_of(b), 0.75, 0.6, how == "s", v, art="leg" if how == "leg" else ""),
    ]
    ctl, ext, emb = controls(ln)
    if cents:
        i = int((0.75 - 0.045) * FS_SIM)  # inside the stop / at the slur's start
        ramp = np.clip((np.arange(ctl.lip_hz.size) - i) / (0.01 * FS_SIM), 0.0, 1.0)
        ctl.lip_hz = ctl.lip_hz * 2 ** (cents * ramp / 1200)
    out = run(ctl, ext, emb)
    return {"from": a, "to": b, "how": how, "dyn": dyn, "raise_c": cents,
            "first": pitch_cents(out, ln[0].midi, 0.33, 0.66),
            "cents": pitch_cents(out, ln[1].midi, 0.75 + 0.18, 0.75 + 0.54)}  # fmt: skip


def job(args) -> dict:
    return play(*args)


def main() -> None:
    jobs = [(a, b, how, dyn, c) for a, b, how in PAIRS for dyn in ("p", "mf") for c in RAISE]
    with ProcessPoolExecutor(6) as ex:
        rows = list(ex.map(job, jobs))
    save("e1c_slot", rows)
    for a, b, how in PAIRS:
        for dyn in ("p", "mf"):
            got = [
                r["cents"]
                for r in rows
                if (r["from"], r["to"], r["how"], r["dyn"]) == (a, b, how, dyn)
            ]
            print(f"{a:>3s} -> {b:<3s} {how:3s} {dyn:2s}  lips +0/25/50/75/100 c:", got)
    for c in RAISE:
        ok = sum(
            1
            for r in rows
            if r["raise_c"] == c and r["cents"] is not None and abs(r["cents"]) <= 30
        )
        print(f"lips +{c:.0f} c: {ok} of {len(PAIRS) * 2} land")


if __name__ == "__main__":
    main()
