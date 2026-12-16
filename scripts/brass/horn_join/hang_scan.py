"""Slurred notes that hang at the lips' own frequency (about 320 c over the note): which gesture
lands them. Through the player with nothing random, the adopted fit, the steepened bore.

A. slurs down by the valves onto a lower-numbered partial of another tube (F#3 -> F3, G3 -> F3,
   and the chromatic descent G3 .. C3): the rule as it is (the valves alone), the lips under
   the note by the rules, by the practised table.
B. slurs up across tubes out of the low register (F2 -> F3, D#3 -> A#3): the embouchure moved
   with the glide (as built), at the glide's start, after it.

    python hang_scan.py -> reports/brass/horn/lowlip/hang_scan.json
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "brass"))
VELS = {"p": 0.2, "mf": 0.5, "f": 0.75}
DOWN = [("F#3", "F3"), ("G3", "F3"), ("G3", "F#3", "F3", "E3", "D#3", "D3", "C#3", "C3"),
        ("A3", "G3", "F3", "D#3", "D3", "C3"), ("E3", "D#3"), ("C4", "A#3"), ("D4", "C4"),
        ("A#3", "A3"), ("F4", "D#4")]  # fmt: skip
UP = [("F2", "F3"), ("D#3", "A#3"), ("C3", "G3"), ("A#2", "F3"), ("D3", "A3"), ("F2", "C3")]


def job(args):
    kind, variant, names, dyn = args
    import horn_phrases as ph

    from tutti.brass import horn
    from tutti.brass import horn_player as hp
    from tutti.brass.brass import FS_SIM, hz
    from tutti.brass.horn_player import LineNote

    hp.lab.use_lip("horn")
    line = [LineNote(horn.midi_of(n), 0.1 + 0.5 * k, 0.5, k > 0, VELS[dyn])
            for k, n in enumerate(names)]  # fmt: skip
    old_from, old_emb = hp.slur_from, hp.embouchure
    if kind == "down" and variant != "now":

        def slur_from(follow, last, note, h):
            p0, p1 = follow.partial(last.midi), follow.partial(note.midi)
            got = old_from(follow, last, note, h)
            same = list(follow.row(last.midi)["valves"]) == list(follow.row(note.midi)["valves"])
            if (
                note.midi < last.midi
                and not same
                and p0 is not None
                and p1 is not None
                and p0 > p1
                and got[0] == p1
            ):
                return p0, variant == "table"
            return got

        hp.slur_from = slur_from
    if kind == "up" and variant != "glide":

        def embouchure(line, hand="normal", habits=None, seed=1, n=None):
            emb = old_emb(line, hand, habits, seed, n)
            if isinstance(emb[0], float):
                return emb
            h = habits or hp.Habits()
            played = hp.tp.timed(line, h, seed)
            gl = hp.glides(played, h, hp.tp._note_habits(h, played, seed))
            with hp.playing(hand) as follow:
                vals = [follow.embouchure(x.midi) for x in line]
            ts, ws, ms = [0.0], [vals[0][0]], [vals[0][1]]
            for k in range(1, len(played)):
                if vals[k] == vals[k - 1]:
                    continue
                t0, slur, _kind = gl[k]
                a, b = (
                    (t0, t0 + 0.005)
                    if variant == "early"
                    else (t0 + slur, t0 + slur + h.slur_settle_s)
                )
                ts += [a, b]
                ws += [vals[k - 1][0], vals[k][0]]
                ms += [vals[k - 1][1], vals[k][1]]
            t = np.arange(n) / FS_SIM
            return np.interp(t, ts, ws), np.interp(t, ts, ms)

        hp.embouchure = embouchure
    try:
        sim = hp.play(line, "normal", hp.PLAIN, 1)
    finally:
        hp.slur_from, hp.embouchure = old_from, old_emb
    y = np.asarray(sim["mouthpiece"])
    played = hp.tp.timed(line, hp.PLAIN, 1)
    rows = [ph.landing(y, x.midi, x.onset_s, x.onset_s + x.dur_s) for x in played[1:]]
    del hz
    return {
        "kind": kind,
        "variant": variant,
        "notes": list(names),
        "dyn": dyn,
        "lands_s": [r["lands_s"] for r in rows],
        "cents": [r["cents"] for r in rows],
    }


if __name__ == "__main__":
    from tutti.brass import horn_player as _hp

    _hp.lab.ready(_hp.geo_of("normal"), _hp.rad_of("normal"), workers=4)
    jobs = [("down", v, n, d) for v in ("now", "under", "table") for n in DOWN for d in VELS]
    jobs += [("up", v, n, d) for v in ("glide", "early", "late") for n in UP for d in VELS]
    with ProcessPoolExecutor(14) as ex:
        got = list(ex.map(job, jobs, chunksize=1))
    (ROOT / "reports/brass/horn/lowlip/hang_scan.json").write_text(
        json.dumps(got, indent=1, default=float), encoding="utf-8", newline="\n"
    )
    for kind in ("down", "up"):
        for v in sorted({r["variant"] for r in got if r["kind"] == kind}):
            mine = [r for r in got if r["kind"] == kind and r["variant"] == v]
            n = sum(len(r["cents"]) for r in mine)
            ok = sum(1 for r in mine for c in r["cents"] if c is not None and abs(c) < 40)
            print(f"== {kind} {v}: {ok} of {n} slurred notes within 40 c")
            for r in mine:
                print(
                    f"   {'-'.join(r['notes']):40s} {r['dyn']:2s} "
                    f"{[None if c is None else round(c) for c in r['cents']]} "
                    f"{r['lands_s']}"
                )
