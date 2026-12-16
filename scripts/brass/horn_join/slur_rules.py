"""The slur rules as built (horn_player.Habits.slur_down_under, slur_table_near_cents), no
patch: 34 pairs a b a at 0.6 s, the slurred descents and the pairs of hang_scan.py at 0.5 s,
slurred and tongued, at p, mf, f, the even player, the adopted fit.

    python slur_rules.py -> reports/brass/horn/lowlip/slur_rules.json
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
PAIRS = [
    ("B1", "F#2"), ("C2", "G2"), ("D2", "A2"), ("E2", "A2"), ("E2", "B2"), ("F2", "A#2"),
    ("F2", "C3"), ("F2", "F3"), ("G2", "C3"), ("G2", "D3"), ("A2", "D3"), ("A2", "E3"),
    ("A#2", "C3"), ("A#2", "F3"), ("A#2", "A#3"), ("B2", "C3"), ("B2", "E3"), ("C3", "D#3"),
    ("C3", "E3"), ("C3", "F3"), ("C3", "G3"), ("D3", "G3"), ("D#3", "E3"), ("D#3", "A#3"),
    ("E3", "A3"), ("F3", "C4"), ("G3", "D4"), ("A3", "E4"), ("C4", "G4"), ("D4", "A4"),
    ("F#3", "B3"), ("G#3", "C#4"), ("B3", "F#4"), ("E4", "B4"),
]  # fmt: skip
LINES = [("F#3", "F3"), ("G3", "F3"), ("G3", "F#3", "F3", "E3", "D#3", "D3", "C#3", "C3"),
         ("A3", "G3", "F3", "D#3", "D3", "C3"), ("E3", "D#3"), ("C4", "A#3"), ("D4", "C4"),
         ("A#3", "A3"), ("F4", "D#4"), ("F2", "F3"), ("D#3", "A#3"), ("C3", "G3"),
         ("A#2", "F3"), ("D3", "A3"), ("F2", "C3")]  # fmt: skip


def job(args):
    names, dyn, slurred, step = args
    import horn_phrases as ph

    from tutti.brass import horn
    from tutti.brass import horn_player as hp
    from tutti.brass.horn_player import LineNote

    line = [LineNote(horn.midi_of(n), 0.1 + step * k, step, slurred and k > 0, VELS[dyn])
            for k, n in enumerate(names)]  # fmt: skip
    sim = hp.play(line, "normal", hp.PLAIN, 1)
    y = np.asarray(sim["mouthpiece"])
    played = hp.tp.timed(line, hp.PLAIN, 1)
    rows = [ph.landing(y, x.midi, x.onset_s, x.onset_s + x.dur_s) for x in played[1:]]
    return {
        "notes": list(names),
        "dyn": dyn,
        "slurred": slurred,
        "step_s": step,
        "lands_s": [r["lands_s"] for r in rows],
        "cents": [r["cents"] for r in rows],
    }


if __name__ == "__main__":
    from tutti.brass import horn_player as hp

    hp.lab.ready(hp.geo_of("normal"), hp.rad_of("normal"), workers=4)
    jobs = [((a, b, a), d, True, 0.6) for a, b in PAIRS for d in VELS]
    jobs += [(n, d, s, 0.5) for s in (True, False) for n in LINES for d in VELS]
    with ProcessPoolExecutor(14) as ex:
        got = list(ex.map(job, jobs, chunksize=1))
    (ROOT / "reports/brass/horn/lowlip/slur_rules.json").write_text(
        json.dumps(got, indent=1, default=float), encoding="utf-8", newline="\n"
    )
    for name, mine in (("pairs a b a, slurred", [r for r in got if r["step_s"] == 0.6]),
                       ("lines, slurred", [r for r in got if r["step_s"] == 0.5 and r["slurred"]]),
                       ("lines, tongued", [r for r in got if r["step_s"] == 0.5
                                           and not r["slurred"]])):  # fmt: skip
        n = sum(len(r["cents"]) for r in mine)
        ok = sum(1 for r in mine for c in r["cents"] if c is not None and abs(c) < 40)
        land = sum(1 for r in mine for t in r["lands_s"] if t is not None)
        print(f"== {name}: {ok} of {n} notes within 40 c, {land} counted as landed")
        for r in mine:
            bad = any(c is None or abs(c) >= 40 for c in r["cents"])
            print(
                f"   {'-'.join(r['notes']):34s} {r['dyn']:2s} "
                f"{[None if c is None else round(c) for c in r['cents']]} {r['lands_s']}"
                f"{'  <--' if bad else ''}"
            )
