"""The damped lip's pull (docs/woodwind/double_reed/LEDGER.md B-209): the played pitch minus the
tube's passive peak, per note, on main's tube and on the tuned one at the same lip and breath.
The maker's loop (bassoon_tune.fit_tube) converges only if this pull stays put when the tube
changes; with the bare deep reed it moved +-40 c from tube to tube (tuning/README.md T2).

Reads reports/woodwind/bassoon/lip_follow/onset.json (bassoon_lip_follow.py onset), plays nothing.

    uv run python scripts/woodwind/bassoon_lip_pull.py                # the table and the spread
    uv run python scripts/woodwind/bassoon_lip_pull.py --like pad3-11_c1.4e5_Fx --save
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import bassoon_b3 as b3  # noqa: E402
import bassoon_tune as bt  # noqa: E402

from tutti.woodwind import bassoon_reed as br  # noqa: E402
from tutti.woodwind import bassoon_tuned as btd  # noqa: E402

OUT = ROOT / "reports/woodwind/bassoon/lip_follow"
PUMPS = ROOT / "reports/woodwind/bassoon/tuning/pumps.json"
MAX_CENTS = 150.0  # a whole note further than this from its nominal is another state
LOW_RANGE = ["A#1", "B1", "C2", "C#2", "D2", "D#2", "E2", "F2", "F#2", "G2", "G#2", "A2", "A#2",
             "B2", "C3", "C#3", "D3", "D#3", "E3", "F3"]  # fmt: skip


def peaks_for(notes: list[str], tube: str) -> dict[str, dict]:
    """Each note's passive peak table at the reed's tip on a tube as the onset runs play it: main's
    (open-ended chimneys off, Grothe's Veq) or the tuned one (its spec, its Veq, chimneys on)."""
    pumps = json.loads(PUMPS.read_text(encoding="utf-8"))
    spec = btd.load()["spec"] if tube == "tuned" else None
    body = bt.body_from_spec(spec)
    veq = body.veq_m3 if tube == "tuned" else br.GROTHE_VEQ_M3
    vols = bt.reed_volumes(notes, pumps, body, veq)
    z = bt.impedance(body, notes, spec, vols, tube == "tuned", bt.FIT_FREQS)
    return {n: bt.peak_table(z[i], b3.hz(b3.midi(n)), bt.FIT_FREQS) for i, n in enumerate(notes)}


def whole_rows(data: dict, note: str, tube: str, like: list[str]) -> dict[tuple, dict]:
    """{(variant, breath Pa): row} of a note's whole notes on a tube."""
    pre = f"{note}:" if tube == "main" else f"{note}@{tube}:"
    out = {}
    for key, rows in data.items():
        if not key.startswith(pre) or not all(p in key[len(pre) :] for p in like):
            continue
        for r in rows:
            if r.get("whole") and r.get("cents") is not None and abs(r["cents"]) <= MAX_CENTS:
                out[(key[len(pre) :], round(r["pm_pa"]))] = r
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--like", nargs="+", default=["pad3-11_c1.4e5_Fx"])
    ap.add_argument("--notes", nargs="+", default=None)
    ap.add_argument("--save", action="store_true", help="write lip_follow/pull.json")
    a = ap.parse_args()
    data = json.loads((OUT / "onset.json").read_text(encoding="utf-8"))
    notes = a.notes or LOW_RANGE
    pk = {t: peaks_for(notes, t) for t in ("main", "tuned")}
    print("the pull: played minus the tube's passive peak (cents), the same lip and breath on both")
    print("note variant                   kPa | main: peak played pull | tuned: peak played pull "
          "| pull's change")  # fmt: skip
    table, diffs, pulls = [], [], {"main": [], "tuned": []}
    for n in notes:
        rows = {t: whole_rows(data, n, t, a.like) for t in ("main", "tuned")}
        for t in ("main", "tuned"):
            for r in rows[t].values():
                pulls[t].append(r["cents"] - pk[t][n]["cents_re_nom"])
        for key in sorted(set(rows["main"]) & set(rows["tuned"])):
            c = {t: rows[t][key]["cents"] for t in rows}
            p = {t: pk[t][n]["cents_re_nom"] for t in rows}
            pull = {t: c[t] - p[t] for t in rows}
            d = pull["tuned"] - pull["main"]
            diffs.append(d)
            table.append({"note": n, "variant": key[0], "pm_pa": key[1], "peak_c": p,
                          "played_c": c, "pull_c": pull, "change_c": d})  # fmt: skip
            print(f"{n:4} {key[0]:25} {key[1] / 1e3:3.1f} | {p['main']:+6.0f} {c['main']:+6.0f} "
                  f"{pull['main']:+5.0f} | {p['tuned']:+6.0f} {c['tuned']:+6.0f} "
                  f"{pull['tuned']:+5.0f} | {d:+5.0f}")  # fmt: skip
    if diffs:
        d = np.array(diffs)
        print(f"\n{d.size} pairs: the pull's change from tube to tube: mean {d.mean():+.1f} c, "
              f"std {d.std():.1f} c, median |.| {np.median(np.abs(d)):.1f} c, "
              f"max |.| {np.abs(d).max():.0f} c")  # fmt: skip
    for t, v in pulls.items():
        if v:
            v = np.array(v)
            print(f"{t}: {v.size} whole notes, pull mean {v.mean():+.1f} c, std {v.std():.1f} c")
    if a.save:
        text = json.dumps({"like": a.like, "pairs": table,
                           "peaks": {t: {n: {"cents_re_nom": pk[t][n]["cents_re_nom"],
                                             "peak_hz": pk[t][n]["peak_hz"],
                                             "mode": pk[t][n]["mode"]} for n in notes}
                                     for t in pk}}, indent=1)  # fmt: skip
        with open(OUT / "pull.json", "w", encoding="utf-8", newline="\n") as f:
            f.write(text + "\n")
        print("wrote", OUT / "pull.json")


if __name__ == "__main__":
    main()
