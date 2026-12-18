"""Check 1e: the slurs between neighbouring partials at the top, at pp / p / mp on the linear
bore, as the player plays them (slurred, and soft-tongued: the mark "leg"), with the arriving
note's lips 0-75 c higher in its slot from the join on.

    .venv/Scripts/python.exe docs/fable/trombone_ends/e1e_slurs.py
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import numpy as np
from common import FS_SIM, LineNote, V, controls, pitch_cents, run, save, tb

PAIRS = [("D4", "F4"), ("E4", "G4"), ("G4", "A4"), ("A4", "G4"), ("G4", "F4"), ("F4", "G4")]
HOWS = ("s", "leg")
DYNS = ("pp", "p", "mp")
RAISE = (0.0, 25.0, 50.0, 75.0)


def job(args) -> dict:
    a, b, how, dyn, cents = args
    v = V[dyn]
    ln = [
        LineNote(tb.midi_of(a), 0.15, 0.6, False, v),
        LineNote(tb.midi_of(b), 0.75, 0.6, how == "s", v, art="leg" if how == "leg" else ""),
    ]
    ctl, ext, emb = controls(ln)
    if cents:
        i = int((0.75 - 0.045) * FS_SIM)
        ramp = np.clip((np.arange(ctl.lip_hz.size) - i) / (0.01 * FS_SIM), 0.0, 1.0)
        ctl.lip_hz = ctl.lip_hz * 2 ** (cents * ramp / 1200)
    out = run(ctl, ext, emb, nl=0.0)
    return {"from": a, "to": b, "how": how, "dyn": dyn, "raise_c": cents,
            "first": pitch_cents(out, ln[0].midi, 0.33, 0.66),
            "cents": pitch_cents(out, ln[1].midi, 0.75 + 0.18, 0.75 + 0.54)}  # fmt: skip


def main() -> None:
    jobs = [(a, b, h, d, c) for a, b in PAIRS for h in HOWS for d in DYNS for c in RAISE]
    with ProcessPoolExecutor(4) as ex:
        rows = list(ex.map(job, jobs, chunksize=2))
    save("e1e_slurs", rows)
    for a, b in PAIRS:
        for h in HOWS:
            for d in DYNS:
                got = [
                    r["cents"]
                    for r in rows
                    if (r["from"], r["to"], r["how"], r["dyn"]) == (a, b, h, d)
                ]
                print(
                    f"{a:>3s} -> {b:<3s} {h:3s} {d:2s}  lips +0/25/50/75 c:",
                    "  ".join(f"{'-' if g is None else format(g, '+.0f'):>6s}" for g in got),
                )
    for c in RAISE:
        for h in HOWS:
            ok = sum(1 for r in rows if r["raise_c"] == c and r["how"] == h
                     and r["cents"] is not None and abs(r["cents"]) <= 30)  # fmt: skip
            print(f"lips +{c:.0f} c, {h}: {ok} of {len(PAIRS) * len(DYNS)} land")


if __name__ == "__main__":
    main()
