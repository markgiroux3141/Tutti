"""Check 1f: the slur down A4 -> G4 (and A#4 -> A4... same position pairs) with the arriving
note's lips 50 c higher in its slot from the join on, and a dip under that place at the join
(the horn player's gesture, which today's floor bounds at about 5 c): the lips ``dip`` c under
the raised place for 20 ms, back over 30 ms. Linear bore.

    .venv/Scripts/python.exe docs/fable/trombone_ends/e1f_down.py
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import numpy as np
from common import FS_SIM, LineNote, V, controls, pitch_cents, run, save, tb

PAIRS = [("A4", "G4"), ("A#4", "G#4"), ("G4", "E4")]
DYNS = ("pp", "p", "mp")
RAISE = (25.0, 50.0)
DIPS = (0.0, 25.0, 50.0, 75.0, 100.0)


def job(args) -> dict:
    a, b, dyn, cents, dip = args
    v = V[dyn]
    ln = [LineNote(tb.midi_of(a), 0.15, 0.6, False, v), LineNote(tb.midi_of(b), 0.75, 0.6, True, v)]
    ctl, ext, emb = controls(ln)
    n = ctl.lip_hz.size
    t = np.arange(n) / FS_SIM
    # where the player's own lips cross to the new note (the middle of its glide)
    lo, hi = ctl.lip_hz[int(0.6 * FS_SIM)], ctl.lip_hz[int(0.9 * FS_SIM)]
    k = int(0.6 * FS_SIM) + int(
        np.argmin(np.abs(ctl.lip_hz[int(0.6 * FS_SIM) : int(0.9 * FS_SIM)] - 0.5 * (lo + hi)))
    )
    tj = k / FS_SIM
    up = np.interp(t, [tj - 0.01, tj], [0.0, cents])
    down = np.interp(t, [tj - 0.005, tj, tj + 0.02, tj + 0.05], [0.0, dip, dip, 0.0])
    ctl.lip_hz = ctl.lip_hz * 2 ** ((up - down) / 1200)
    out = run(ctl, ext, emb, nl=0.0)
    return {"from": a, "to": b, "dyn": dyn, "raise_c": cents, "dip_c": dip, "join_s": round(tj, 3),
            "cents": pitch_cents(out, ln[1].midi, tj + 0.2, tj + 0.5)}  # fmt: skip


def main() -> None:
    jobs = [(a, b, d, c, dip) for a, b in PAIRS for d in DYNS for c in RAISE for dip in DIPS]
    with ProcessPoolExecutor(4) as ex:
        rows = list(ex.map(job, jobs, chunksize=2))
    save("e1f_down", rows)
    for a, b in PAIRS:
        for d in DYNS:
            for c in RAISE:
                got = [
                    r["cents"]
                    for r in rows
                    if (r["from"], r["to"], r["dyn"], r["raise_c"]) == (a, b, d, c)
                ]
                print(
                    f"{a:>3s} -> {b:<3s} {d:2s} lips +{c:.0f} c, dip 0/25/50/75/100 c:",
                    "  ".join(f"{'-' if g is None else format(g, '+.0f'):>6s}" for g in got),
                )


if __name__ == "__main__":
    main()
