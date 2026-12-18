"""Gap A, check 1: a slur between two partials as a gesture of three sizes, read apart.

The player's slur is a throw of the lips: past the new note by a reach (up) or under it (down),
at once back to the note (40 ms each way), with the air eased 30 % (a slur) or to the note's
softest breath (a soft tongue). Here the player's own lip gesture is switched off (a reach of 0
in ``Habits.slur_up_pairs`` / ``slur_down_pairs``, the practised table off) and written by hand
on its controls, on the placed fit, steepened bore, nothing random:

- ``reach``: cents of tension past the new note (a slur up) or under it (a slur down);
- ``dwell``: seconds the lips stay at the reach before settling (the player's: 0 up, 20 ms down);
- ``ease``: the share the air dips through the join (the player's slur 0.3, its soft tongue 0.8
  bounded by the note's softest breath; -1 here: the player's own, bound included);
- ``raise``: the arriving note's lips higher for the whole note (the window's ladder).

A join lands when the arriving note's period 0.18-0.54 s in is within 30 c (the window's
measure). Results add up in a1_gesture.json, keyed by the take.

    .venv/Scripts/python.exe docs/fable/trombone_gaps/a1_gesture.py --set up1 [--workers 4]
    .venv/Scripts/python.exe docs/fable/trombone_gaps/a1_gesture.py --show up1
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
from common import (
    FS_SIM,
    HERE,
    LAND_C,
    LineNote,
    P,
    V,
    acf_cents,
    controls,
    hz,
    lab,
    load,
    run,
    save,
    tb,
)

T0, NOTE_S = 0.15, 0.6
T1 = T0 + NOTE_S
UP = (0.0, 50.0, 100.0, 150.0, 200.0, 250.0, 300.0, 350.0)
DOWN = (0.0, 25.0, 50.0, 75.0, 100.0, 150.0, 200.0)

# name -> (joins (from, to, how), dynamics, reaches, dwells s, eases, raises c)
SETS = {
    # the slurs up that miss or have a one-point island, at p and mf
    "up1": ((("E4", "G4", "s"), ("G4", "G#4", "s")),
            ("p", "mf"), UP, (0.0, 0.04), (0.3, 0.6, 0.8), (0.0,)),
    # the slurs down, the same way
    "down1": ((("A4", "G4", "s"), ("G4", "E4", "s"), ("A#4", "G#4", "s"), ("G4", "F4", "s")),
              ("p", "mf"), (0.0, 50.0, 100.0, 150.0, 200.0), (0.02,), (0.3, 0.6), (0.0,)),
    # the soft-tongued joins: the lips' gesture against the air's dip (the player's own, and 0.8)
    "leg_down": ((("A4", "G4", "leg"), ("G4", "F4", "leg")),
                 ("p", "mf"), (0.0, 75.0, 150.0), (0.0,), (-1.0, 0.8), (0.0,)),
    "leg_up": ((("E4", "G4", "leg"), ("G4", "A4", "leg"), ("F4", "G4", "leg"), ("D4", "F4", "leg")),
               ("p", "mf"), (0.0, 150.0, 300.0), (0.0,), (-1.0, 0.8), (0.0,)),
    # the window's slur from below (the chart's neighbour a partial under F4, G4, G sharp 4,
    # A4) over raises of the placed row, with the gesture that lands every join (a3_rules.py R2)
    "ceil": ((("D4", "F4", "s"), ("F4", "G4", "s"), ("G4", "G#4", "s"), ("G4", "A4", "s")),
             ("p", "mf"), (300.0,), (0.0,), (0.8,), (-50.0, -25.0, 0.0, 25.0, 50.0, 75.0)),
    # the other slurs up of the handoff's list
    "up2": ((("D4", "F4", "s"), ("F4", "G4", "s"), ("G4", "A4", "s")),
            ("p", "mf"), (0.0, 100.0, 200.0, 300.0), (0.0,), (0.3, 0.6), (0.0,)),
}  # fmt: skip


def key(a, b, how, dyn, reach, dwell, ease, raise_c, seed=0) -> str:
    return f"{a}>{b} {how} {dyn} r{reach:g} d{dwell * 1e3:g} e{ease:g} +{raise_c:g} s{seed}"


def take(args) -> tuple[str, dict]:
    a, b, how, dyn, reach, dwell, ease, raise_c, seed = args
    ma, mb = tb.midi_of(a), tb.midi_of(b)
    fol = P.follow()
    p0, p1 = fol.partial(ma), fol.partial(mb)
    up = mb > ma
    h = P.PLAIN if seed == 0 else P.Habits()
    h = replace(h, slur_practised=False, slur_up_pairs=((p0, p1, 0.0),),
                slur_down_pairs=((p0, p1, 0.0),))  # fmt: skip
    if ease >= 0:
        h = replace(h, slur_ease=ease)
    own = (("leg_ease", ease),) if how == "leg" and ease >= 0 else ()
    ln = [LineNote(ma, T0, NOTE_S, False, V[dyn]),
          LineNote(mb, T1, NOTE_S, how == "s", V[dyn], art="leg" if how == "leg" else "",
                   own=own)]  # fmt: skip
    ctl, ext, emb = controls(ln, h, max(seed, 1))
    t = np.arange(ctl.lip_hz.size) / FS_SIM
    t0 = T1 - (h.soft_lead_s if how == "leg" else 0.0)
    slur = min(h.slur_s, h.slur_share * NOTE_S)
    sign = 1.0 if up else -1.0
    cents = np.interp(t, [t0, t0 + slur, t0 + slur + dwell, t0 + slur + dwell + h.slur_settle_s],
                      [0.0, sign * reach, sign * reach, 0.0], left=0.0, right=0.0)  # fmt: skip
    if raise_c:
        cents = cents + raise_c * np.clip((t - t0) / slur, 0.0, 1.0)
    ctl.lip_hz = ctl.lip_hz * 2 ** (cents / 1200)
    out = run(ctl, ext, emb)
    x = out["mouthpiece"]
    c1 = acf_cents(x, hz(mb), T1 + 0.18, T1 + 0.54)
    return key(*args), {
        "from": a, "to": b, "how": how, "dyn": dyn, "reach": reach, "dwell": dwell, "ease": ease,
        "raise_c": raise_c, "seed": seed, "p": [p0, p1],
        "slide_move_m": round(fol.ext_m(mb) - fol.ext_m(ma), 4),
        "first": acf_cents(x, hz(ma), T0 + 0.18, T0 + 0.51), "cents": c1,
        "early": acf_cents(x, hz(mb), T1 + 0.05, T1 + 0.17),
        "lands": c1 is not None and abs(c1) <= LAND_C,
    }  # fmt: skip


def jobs_of(name: str) -> list[tuple]:
    joins, dyns, reaches, dwells, eases, raises = SETS[name]
    return [(a, b, how, d, r, dw, e, c, 0) for a, b, how in joins for d in dyns for e in eases
            for dw in dwells for c in raises for r in reaches]  # fmt: skip


def show(name: str, got: dict) -> None:
    joins, dyns, reaches, dwells, eases, raises = SETS[name]
    for a, b, how in joins:
        for d in dyns:
            print(f"{a} -> {b} {how} {d}   (reach: {' '.join(f'{r:g}' for r in reaches)})")
            for e in eases:
                for dw in dwells:
                    for c in raises:
                        cs = []
                        for r in reaches:
                            g = got.get(key(a, b, how, d, r, dw, e, c))
                            cs.append("    ?" if g is None else "    -" if g["cents"] is None
                                      else f"{g['cents']:+5.0f}")  # fmt: skip
                        tag = f"ease {e:g} dwell {dw * 1e3:2.0f} ms" + (f" {c:+g}" if c else "")
                        print(f"   {tag:26s} {' '.join(cs)}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", default=None)
    ap.add_argument("--show", default=None)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    f = HERE / "a1_gesture.json"
    got = load("a1_gesture") if f.exists() else {}
    if a.set:
        jobs = [j for j in jobs_of(a.set) if key(*j) not in got]
        print(f"{len(jobs)} takes on {a.workers} workers", flush=True)
        lab.ready(lab.GEO, "power")
        with ProcessPoolExecutor(a.workers) as ex:
            for n, (k, r) in enumerate(ex.map(take, jobs, chunksize=1), 1):
                got[k] = r
                if n % 40 == 0:
                    print(f"{n} of {len(jobs)}", flush=True)
                    save("a1_gesture", got)
        save("a1_gesture", got)
    name = a.show or a.set
    if name:
        show(name, got)


if __name__ == "__main__":
    main()
