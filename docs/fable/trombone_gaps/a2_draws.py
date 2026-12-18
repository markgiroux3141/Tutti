"""Gap A, check 2: which part of the player's random draws takes a join out at p?

The joins of reports/brass/trombone/player/joins_today.json that land with nothing random and
miss in a draw (their seeds), played again on the placed fit, steepened bore, with the random
parts switched on one at a time over the player with nothing random:

- ``plain``: nothing random (``trombone_player.PLAIN``); ``full``: the player (``Habits()``);
- ``base``: the drift's degree on (0.5) with every drawn amount at 0 (must be ``plain``);
- ``level``: the level's draw and slow wander; ``attack``: the tongued start's strength;
- ``onset``: the onsets' timing; ``gestures``: the drawn gestures of ``trumpet_player.DRIFT``
  (the tongue's release and stop, the scoop, the note's length, the eases);
- ``lips``: the lips' scatter, wander and the pitch's slow wander (bounded by the slot);
- ``breath``: the breath's wander; ``slide``: the slide's placement; ``swell``: a long note's.

Then every part but one (``no_<part>``), for the parts that take a join out alone.

    .venv/Scripts/python.exe docs/fable/trombone_gaps/a2_draws.py [--workers 4]
"""

from __future__ import annotations

import argparse
import json
import math
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

from common import FS_SIM, LAND_C, ROOT, LineNote, P, V, acf_cents, controls, hz, lab, run, save, tb

from tutti.brass import trumpet_player as tp

T0, NOTE_S = 0.15, 0.6
D = P.Habits()
ZERO_SD = tuple((name, 0.0) for name in tp.DRIFT)
PARTS = {
    "level": {"level_drift_db": D.level_drift_db, "level_slow_db": D.level_slow_db},
    "attack": {"attack_drift_db": D.attack_drift_db},
    "onset": {"onset_drift": D.onset_drift},
    "gestures": {"drift_sd": ()},
    "lips": {"lip_scatter_cents": D.lip_scatter_cents, "lip_wander_cents": D.lip_wander_cents,
             "pitch_slow_cents": D.pitch_slow_cents},
    "breath": {"breath_wander": D.breath_wander},
    "slide": {"slide_err_m": D.slide_err_m},
    "swell": {"swell_db": D.swell_db},
}  # fmt: skip
OFF = {"level_drift_db": 0.0, "level_slow_db": 0.0, "attack_drift_db": 0.0, "onset_drift": 0.0,
       "drift_sd": ZERO_SD, "lip_scatter_cents": 0.0, "lip_wander_cents": 0.0,
       "pitch_slow_cents": 0.0, "breath_wander": 0.0, "slide_err_m": 0.0,
       "swell_db": 0.0}  # fmt: skip


def habits(variant: str) -> P.Habits:
    if variant == "plain":
        return P.PLAIN
    if variant == "full":
        return D
    base = replace(D, **OFF)
    if variant == "base":
        return base
    if variant.startswith("no_"):
        return replace(D, **{k: OFF[k] for k in PARTS[variant[3:]]})
    if variant == "lips_half":  # the lips' three random sizes at half
        return replace(D, **{k: 0.5 * v for k, v in PARTS["lips"].items()})
    if variant.startswith("room"):  # the lips' draw keeps this many cents of the floor and room
        return replace(D, lip_draw_room_cents=float(variant[4:]))
    if "+" in variant:  # two parts alone
        a, b = variant.split("+")
        return replace(base, **PARTS[a], **PARTS[b])
    return replace(base, **PARTS[variant])


def missed() -> list[tuple]:
    """(from, to, how, dyn, seed) of the stored joins that land plain and miss in that draw."""
    rows = json.loads((ROOT / "reports/brass/trombone/player/joins_today.json").read_text("utf-8"))[
        "rows"
    ]
    plain = {(r["from"], r["to"], r["how"], r["dyn"]): r["lands"] for r in rows if r["seed"] == 0}
    return [(r["from"], r["to"], r["how"], r["dyn"], r["seed"]) for r in rows
            if r["seed"] and not r["lands"]
            and plain[(r["from"], r["to"], r["how"], r["dyn"])]]  # fmt: skip


def take(args) -> dict:
    a, b, how, dyn, seed, variant = args
    ma, mb = tb.midi_of(a), tb.midi_of(b)
    h = habits(variant)
    ln = [LineNote(ma, T0, NOTE_S, False, V[dyn]),
          LineNote(mb, T0 + NOTE_S, NOTE_S, how == "s", V[dyn],
                   art="leg" if how == "leg" else "")]  # fmt: skip
    ctl, ext, emb = controls(ln, h, seed)
    with P.playing():
        played = tp.timed(P.legato_line(ln, h), h, seed)
        hs = tp._note_habits(h, played, seed)
    out = run(ctl, ext, emb)
    x = out["mouthpiece"]
    t1 = played[1].onset_s
    c1 = acf_cents(x, hz(mb), T0 + NOTE_S + 0.18, T0 + NOTE_S + 0.54)
    i = int((t1 + 0.3) * FS_SIM)
    return {"from": a, "to": b, "how": how, "dyn": dyn, "seed": seed, "variant": variant,
            "cents": c1, "lands": c1 is not None and abs(c1) <= LAND_C,
            "onset_s": round(t1, 4), "breath_pa": round(float(ctl.mouth_pa[i]), 1),
            "lip_c": round(1200 * math.log2(float(ctl.lip_hz[i]) / hz(mb)), 1),
            "ext_mm": round(1e3 * float(ext[i]), 2),
            "note_habits": {k: getattr(hs[1], k) for k in ("tongue_release_s", "onset_cents",
                            "stop_s", "stop_share", "slur_ease", "leg_ease", "settle_s")},
            "first_share": hs[0].sounding_share}  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--without", action="store_true", help="the no_<part> variants instead")
    ap.add_argument("--variants", default="", help="these variants instead (-> a2_draws_more)")
    a = ap.parse_args()
    cases = missed()
    variants = ["plain", "full", "base", *PARTS]
    if a.without:
        variants = [f"no_{p}" for p in PARTS]
    if a.variants:
        variants = a.variants.split(",")
    jobs = [(*c, v) for c in cases for v in variants]
    print(f"{len(cases)} joins x {len(variants)} variants = {len(jobs)} takes", flush=True)
    lab.ready(lab.GEO, "power")
    with ProcessPoolExecutor(a.workers) as ex:
        rows = list(ex.map(take, jobs, chunksize=1))
    for c in cases:
        print(f"{c[0]} -> {c[1]} {c[2]} {c[3]} seed {c[4]}")
        for r in rows:
            if (r["from"], r["to"], r["how"], r["dyn"], r["seed"]) == c:
                cs = "-" if r["cents"] is None else f"{r['cents']:+7.1f}"
                print(f"   {r['variant']:12s} {cs} c  breath {r['breath_pa']:7.1f} Pa  lips"
                      f" {r['lip_c']:+6.1f} c  slide {r['ext_mm']:6.2f} mm  onset"
                      f" {r['onset_s']:.4f}  scoop {r['note_habits']['onset_cents']:+.1f}"
                      f"  stop {1e3 * r['note_habits']['stop_s']:.1f} ms")  # fmt: skip
    save("a2_draws_more" if a.variants else "a2_draws_without" if a.without else "a2_draws", rows)


if __name__ == "__main__":
    main()
