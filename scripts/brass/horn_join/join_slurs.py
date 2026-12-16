"""Slurs in and across the low register through the player with nothing random: does each
slurred note land (a b a: the first tongued, up, down), on the one-width fit and the adopted.

    python join_slurs.py [narrow adopted] -> reports/brass/horn/lowlip/join_slurs.json
"""

# ruff: noqa: I001 (join_lib puts scripts/brass on the path: it is imported first)
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import join_lib as jl
import numpy as np

import horn_phrases as ph  # noqa: E402
from tutti.brass import horn  # noqa: E402
from tutti.brass import horn_player as hp  # noqa: E402
from tutti.brass.horn_player import LineNote  # noqa: E402

PAIRS = [
    ("B1", "F#2"), ("C2", "G2"), ("D2", "A2"), ("E2", "A2"), ("E2", "B2"), ("F2", "A#2"),
    ("F2", "C3"), ("F2", "F3"), ("G2", "C3"), ("G2", "D3"), ("A2", "D3"), ("A2", "E3"),
    ("A#2", "C3"), ("A#2", "F3"), ("A#2", "A#3"), ("B2", "C3"), ("B2", "E3"), ("C3", "D#3"),
    ("C3", "E3"), ("C3", "F3"), ("C3", "G3"), ("D3", "G3"), ("D#3", "E3"), ("D#3", "A#3"),
]  # fmt: skip
VELS = {"p": 0.2, "mf": 0.5, "f": 0.75}
OUT = jl.ROOT / "reports" / "brass" / "horn" / "lowlip" / "join_slurs.json"


def _job(args):
    which, a, b, dyn = args
    jl.use(which)
    ma, mb = horn.midi_of(a), horn.midi_of(b)
    line = [LineNote(m, 0.1 + 0.6 * k, 0.6, k > 0, VELS[dyn]) for k, m in enumerate((ma, mb, ma))]
    sim = hp.play(line, "normal", hp.PLAIN, 1)
    y = np.asarray(sim["mouthpiece"])
    played = hp.tp.timed(line, hp.PLAIN, 1)
    rows = [ph.landing(y, n.midi, n.onset_s, n.onset_s + n.dur_s) for n in played[1:]]
    with hp.playing("normal") as f:
        parts = [f.partial(ma), f.partial(mb)]
        valves = [f.row(ma)["valves"], f.row(mb)["valves"]]
    return {"fit": which, "a": a, "b": b, "dyn": dyn, "partials": parts, "valves": valves,
            "up": {k: rows[0][k] for k in ("lands_s", "cents")},
            "down": {k: rows[1][k] for k in ("lands_s", "cents")}}  # fmt: skip


def main() -> None:
    fits = sys.argv[1:] or ["narrow", "adopted"]
    jl.lab.ready(hp.geo_of("normal"), hp.rad_of("normal"), workers=4)
    jobs = [(w, a, b, d) for w in fits for a, b in PAIRS for d in VELS]
    with ProcessPoolExecutor(14) as ex:
        got = list(ex.map(_job, jobs, chunksize=1))
    try:
        old = [r for r in json.loads(OUT.read_text(encoding="utf-8")) if r["fit"] not in fits]
    except FileNotFoundError:
        old = []
    OUT.write_text(json.dumps(old + got, indent=1, default=float), encoding="utf-8",
                   newline="\n")  # fmt: skip
    for w in fits:
        mine = [r for r in got if r["fit"] == w]
        for way in ("up", "down"):
            ok = [r for r in mine if r[way]["lands_s"] is not None]
            miss = [f"{r['a']}-{r['b']}/{r['dyn']} ({r[way]['cents']})" for r in mine
                    if r[way]["lands_s"] is None]  # fmt: skip
            med = 1e3 * float(np.median([r[way]["lands_s"] for r in ok])) if ok else float("nan")
            print(f"{w:8s} {way:4s}: {len(ok)} of {len(mine)} land, median {med:.0f} ms; "
                  f"misses {miss}", flush=True)  # fmt: skip
        for r in mine:
            print(
                f"  {r['a']:>3s}-{r['b']:<3s} {r['dyn']:2s} partials {r['partials']} "
                f"up {r['up']} down {r['down']}"
            )


if __name__ == "__main__":
    main()
