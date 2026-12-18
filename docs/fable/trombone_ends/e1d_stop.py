"""Check 1d: how little it takes at p. The player's tongued joins that land a partial low
(F4 -> G4, E4 -> G4, G4 -> A#4), on the linear bore (at p it fails as the steepened one does,
e1b), with (a) the tongue closing 5-30 ms earlier, (b) the arriving note's lips 10-75 c higher in
its slot for the whole note, (c) a breath puff of 2-6 dB at the release.

    .venv/Scripts/python.exe docs/fable/trombone_ends/e1d_stop.py
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import numpy as np
from common import FS_SIM, controls, line, pitch_cents, run, save
from e1b_which import accent, stop_longer

PAIRS = [("F4", "G4"), ("E4", "G4"), ("G4", "A#4"), ("G4", "A4"), ("F4", "A4")]
DYNS = ("pp", "p", "mp")
EDITS = [("as played", None, 0.0)]
EDITS += [(f"stop +{ms} ms", ("stop", ms * 1e-3), 0.0) for ms in (5, 10, 15, 20, 30)]
EDITS += [(f"lips +{c} c", None, float(c)) for c in (10, 25, 50, 75)]
EDITS += [(f"puff +{db} dB", ("puff", db), 0.0) for db in (2, 4, 6)]


def job(args) -> dict:
    a, b, dyn, name, edit, cents = args
    ln = line([(a, 0.6, dyn, "t"), (b, 0.6, dyn, "t")])
    ctl, ext, emb = controls(ln)
    t0 = ln[-1].onset_s
    if edit and edit[0] == "stop":
        stop_longer(edit[1])(ctl, ext, t0)
    if edit and edit[0] == "puff":
        accent(edit[1], 0.03, 0.05)(ctl, ext, t0)
    if cents:
        i = int((t0 - 0.045) * FS_SIM)
        ramp = np.clip((np.arange(ctl.lip_hz.size) - i) / (0.01 * FS_SIM), 0.0, 1.0)
        ctl.lip_hz = ctl.lip_hz * 2 ** (cents * ramp / 1200)
    out = run(ctl, ext, emb, nl=0.0)
    g = ln[-1]
    return {
        "from": a,
        "to": b,
        "dyn": dyn,
        "case": name,
        "cents": pitch_cents(out, g.midi, g.onset_s + 0.3 * g.dur_s, g.onset_s + 0.9 * g.dur_s),
    }


def main() -> None:
    jobs = [(a, b, d, n, e, c) for a, b in PAIRS for d in DYNS for n, e, c in EDITS]
    with ProcessPoolExecutor(4) as ex:
        rows = list(ex.map(job, jobs, chunksize=2))
    save("e1d_stop", rows)
    names = [n for n, _, _ in EDITS]
    print(" " * 16 + "  ".join(f"{n:>11s}" for n in names))
    for a, b in PAIRS:
        for d in DYNS:
            got = {
                r["case"]: r["cents"] for r in rows if (r["from"], r["to"], r["dyn"]) == (a, b, d)
            }
            print(
                f"{a:>3s} -> {b:<3s} {d:2s}   "
                + "  ".join(
                    f"{'-' if got[n] is None else format(got[n], '+.0f'):>11s}" for n in names
                )
            )


if __name__ == "__main__":
    main()
