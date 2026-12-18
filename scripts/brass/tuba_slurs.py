"""The tuba's practised lip slurs (docs/brass/TUBA_PLAN.md "T7"): ``horn_phrases.py practise |
table`` on the tuba's open horn.

    practise   each lip slur between the open tuba's partials (B flat 1 to F4: the 2nd to the
               12th), up and down, at p, mf, f: every breath's ease x where the lips arrive,
               played on the linear bore (the horn's practice too); the table follows
    table      the table from the takes -> config/brass/tuba_slurs.json (``tuba_player.slurs``):
               per slur and dynamic the ease with the longest run of arrivals that land, the
               run's middle

    .venv/Scripts/python.exe scripts/brass/tuba_slurs.py STEP [--workers 12] [--nl 0]

The first slur screen with the rules alone (2026-12-17, ``tuba_phrases.py slurs``): every slur
down lands, nearly every lip slur up hangs on the lower partial (B flat 2 to D3 stayed on B flat 2
with the lips at 1.45 x its frequency, D3's own tension): the tuba's low slots are wide. So the
arrivals tried reach further than the horn's (to 480 c over the note's own tension) and the
breath's ease goes to 0.8.

-> reports/brass/tuba2/t7/slur_practice.json, config/brass/tuba_slurs.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "brass"))

import horn_phrases as ph  # noqa: E402

from tutti.brass import horn_player as hp  # noqa: E402
from tutti.brass import tuba  # noqa: E402
from tutti.brass import tuba_player as tp  # noqa: E402
from tutti.brass.trumpet_player import LineNote  # noqa: E402

OUT = ROOT / "reports" / "brass" / "tuba2" / "t7"
VELS = {"p": 0.2, "mf": 0.5, "f": 0.75}
# the open tuba's partials (the chart: every one played open on that resonance)
OPEN = {2: "A#1", 3: "F2", 4: "A#2", 5: "D3", 6: "F3", 8: "A#3", 9: "C4", 10: "D4", 12: "F4"}
PAIRS = ((2, 3), (3, 4), (4, 5), (5, 6), (6, 8), (8, 9), (9, 10), (10, 12),
         (2, 4), (3, 5), (3, 6), (4, 6), (4, 8), (5, 8), (6, 10), (8, 12))  # fmt: skip
# design: the horn's (horn_phrases.PRACTISE_*), the arrivals carried further up and the ease to
# 0.8 (above); in the order of preference at a tie
EASE = (0.3, 0.6, 0.0, 0.8)
REACH = (-80.0, -40.0, 0.0, 40.0, 80.0, 120.0, 160.0, 200.0, 240.0, 280.0, 340.0, 400.0, 480.0)
UNDER = (0.0, 50.0, 100.0, 150.0, 200.0, 300.0)
NOTE_S = 0.6
LAND_C = ph.LAND_C


def landing(y: np.ndarray, midi: int, t0: float, t1: float) -> dict:
    """``tuba_phrases.landing`` (the autocorrelation's window two of the note's periods)."""
    from tuba_phrases import landing as land

    return land(y, midi, t0, t1)


def practice_file() -> Path:
    return OUT / "slur_practice.json"


def _job(args):
    lo, hi, dyn, up, ease, value, nl = args
    a, b = tuba.midi_of(OPEN[lo]), tuba.midi_of(OPEN[hi])
    seq = (a, b) if up else (b, a)  # the first note tongued, the second slurred from it
    line = [LineNote(m, 0.1 + NOTE_S * k, NOTE_S, k > 0, VELS[dyn]) for k, m in enumerate(seq)]
    habits = replace(tp.UNRELEASED, slur_ease=ease, slur_practised=False)
    old = hp.reach_cents, hp.under_cents
    hp.reach_cents = lambda _h, _follow, _p0, _note: value
    hp.under_cents = lambda _h, _p: value
    try:
        sim = tp.play(line, habits, 1, nl=nl)
    finally:
        hp.reach_cents, hp.under_cents = old
    n = tp.tp.timed(line, habits, 1)[1]
    r = landing(np.asarray(sim["mouthpiece"]), n.midi, n.onset_s, n.onset_s + n.dur_s)
    with tuba.engine(), tp.playing() as follow:  # the note's own tension
        own = float(follow.lip_follow(n.midi, follow.over(n.midi, n.vel))) \
            * follow.row(n.midi)["ratio"]  # fmt: skip
    return {"lo": lo, "hi": hi, "dyn": dyn, "up": up, "ease": ease, "value": value, "nl": nl,
            "lands_s": r["lands_s"], "cents": r["cents"], "tension": round(own, 5)}  # fmt: skip


def step_practise(workers: int, nl: float) -> None:
    jobs = [(lo, hi, d, up, e, v, nl) for lo, hi in PAIRS for d in VELS
            for up in (True, False) for e in EASE
            for v in (REACH if up else UNDER)]  # fmt: skip
    print(f"{len(jobs)} slurs (nl {nl})", flush=True)
    with ProcessPoolExecutor(workers) as ex:
        got = list(ex.map(_job, jobs, chunksize=4))
    OUT.mkdir(parents=True, exist_ok=True)
    practice_file().write_text(json.dumps({"takes": got}, indent=0, default=float),
                               encoding="utf-8", newline="\n")  # fmt: skip
    step_table()


def pick(takes: list[dict], values) -> dict | None:
    """``horn_phrases.practice_pick`` on the tuba's eases."""
    best = None
    for rank, ease in enumerate(EASE):
        ok = [any(t["ease"] == ease and t["value"] == v and t["lands_s"] is not None
                  for t in takes) for v in values]  # fmt: skip
        k = 0
        while k < len(ok):
            if not ok[k]:
                k += 1
                continue
            j = k
            while j + 1 < len(ok) and ok[j + 1]:
                j += 1
            mid = 0.5 * (values[k + (j - k) // 2] + values[k + (j - k + 1) // 2])
            cand = (j - k + 1, -rank, mid, ease, [values[k], values[j]])
            if best is None or cand[:2] > best[:2]:
                best = cand
            k = j + 1
    if best is None:
        return None
    return {"ease": best[3], "value": best[2], "lands": best[4], "run": best[0]}


def step_table() -> None:
    takes = json.loads(practice_file().read_text(encoding="utf-8"))["takes"]
    table: dict = {"up": {}, "down": {}}
    print("per slur and dynamic the ease, the arrival (c re the note's tension; down: under it), "
          "the arrivals that land with that ease")  # fmt: skip
    for lo, hi in PAIRS:
        for up in (True, False):
            key = f"{lo}-{hi}" if up else f"{hi}-{lo}"
            row = {"vels": [], "ease": [], "ratio": [], "cents": [], "lands": []}
            txt = []
            for dyn, vel in VELS.items():
                mine = [t for t in takes
                        if (t["lo"], t["hi"], t["dyn"], t["up"]) == (lo, hi, dyn, up)]  # fmt: skip
                got = pick(mine, REACH if up else UNDER) if mine else None
                if got is None:
                    txt.append(f"{dyn}: none lands")
                    continue
                c = got["value"] if up else -got["value"]
                row["vels"].append(vel)
                row["ease"].append(got["ease"])
                row["ratio"].append(round(mine[0]["tension"] * 2 ** (c / 1200), 5))
                row["cents"].append(c)
                row["lands"].append(got["lands"])
                txt.append(f"{dyn}: ease {got['ease']:.1f} {c:+5.0f} c "
                           f"({got['lands'][0]:.0f} to {got['lands'][1]:.0f})")  # fmt: skip
            a, b = (OPEN[lo], OPEN[hi]) if up else (OPEN[hi], OPEN[lo])
            print(f"  {a:>3s} -> {b:<3s} ({key:>5s}): " + " | ".join(txt), flush=True)
            if row["vels"]:
                table["up" if up else "down"][key] = row
    d = {
        "source": "design: practised (scripts/brass/tuba_slurs.py practise: each lip slur between "
        "the open tuba's partials at p, mf, f, the ease and the arrival in the middle of the "
        "longest run that land)",
        "hands": {tp.HAND: table},
    }
    tp.SLURS.write_text(json.dumps(d, indent=1, default=float), encoding="utf-8", newline="\n")
    print(f"-> {tp.SLURS}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("step", choices=("practise", "table"))
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--nl", type=float, default=0.0, help="practise: 1 for the steepened bore")
    a = ap.parse_args()
    if a.step == "practise":
        step_practise(a.workers, a.nl)
    else:
        step_table()


if __name__ == "__main__":
    main()
