"""The BE994's compensating loops, cut as a maker cuts them (tutti/brass/tuba_horn.py; TUBA_PLAN.md
"T6").

    .venv/Scripts/python.exe scripts/brass/tuba_comp.py cut      # the three loops
    .venv/Scripts/python.exe scripts/brass/tuba_comp.py show     # every combination, both tubes

``cut``: each compensating loop's length (secant, ``tuba.tune``'s rule carried over) such that the
input impedance's 4th resonance with valve 4 and that valve down lies 5 + its interval semitones
under the open horn's (4 + 1 seven, 4 + 2 six, 4 + 3 eight), with the solved bell as the end
(``tuba_bore.z_in``). The plain loops were cut on the same resonance (``tuba.tune``,
config/brass/tuba_bore_bem.json). ``show``: resonances 2-6 of every combination of the four
keys, against equal temperament from the open horn's, on the plain and the compensating tube
(the four keys' own combinations without valve 4 are the same on both, but for the three
loops' ports left up).

-> reports/brass/tuba2/t6/comp.json (``cut`` also prints the lengths to freeze in
config/brass/tuba_comp.json)
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tutti.brass import tuba_bore as tb  # noqa: E402
from tutti.brass import tuba_horn as th  # noqa: E402

OUT = ROOT / "reports" / "brass" / "tuba2" / "t6"
CONFIG = ROOT / "config" / "brass" / "tuba_comp.json"
F = np.arange(15.0, 260.0, 0.5)
TUNE_RES = 4  # the resonance the loops are cut on (tuba.TUNE_PARTIAL)
SEMIS = {1: 2, 2: 1, 3: 3, 4: 5}  # each key alone (tuba.INTERVALS)


def tube_of(comp) -> th.Tube:
    t = tb.frozen()
    return th.Tube(t.bore, t.loops_m, None if comp is None else tuple(comp), 0.0)


def res_hz(tube: th.Tube, keys) -> np.ndarray:
    return tb.resonances(tube.horn(), th.keys_down(keys, tube), F)


def res_near(tube: th.Tube, keys, near_hz: float) -> float:
    r = res_hz(tube, keys)
    return float(r[np.argmin(np.abs(np.log(r / near_hz)))])


def cut() -> list[float]:
    open_r = res_hz(tube_of((0.1, 0.05, 0.15)), ())  # the comp tube with every loop up
    f4 = float(open_r[TUNE_RES - 1])  # resonances from the pedal's: index 0 is resonance 1
    loops4 = tb.frozen().loops_m
    # first guess: the loop k's length grown by the fourth's share of the open tube (~5.6 m)
    comp = [loops4[k] * (2 ** (5 / 12) - 1) for k in range(3)]
    for k in range(3):
        keys = (k + 1, 4)
        target = f4 * 2 ** (-(5 + SEMIS[k + 1]) / 12)

        def err(length: float, k=k, keys=keys, target=target) -> float:
            c = list(comp)
            c[k] = length
            return 1200 * math.log2(res_near(tube_of(c), keys, target) / target)

        xa, xb = comp[k], comp[k] * 1.1
        fa = err(xa)
        for _ in range(14):
            fb = err(xb)
            print(f"  comp {k + 1}: {xb * 1000:7.1f} mm  {fb:+6.2f} c", flush=True)
            if abs(fb) < 0.2 or fb == fa:
                break
            step = max(-0.3 * xb, min(0.3 * xb, -fb * (xb - xa) / (fb - fa)))
            xa, xb, fa = xb, xb + step, fb
        comp[k] = xb
    print("the compensating loops (m):", [round(x, 5) for x in comp])
    CONFIG.write_text(json.dumps({
        "about": "The BE994's three compensating loops (tutti/brass/tuba_horn.py, "
                 "scripts/brass/tuba_comp.py cut): each cut so that valve 4 with that valve puts "
                 "the input impedance's 4th resonance 5 + its interval semitones under the open "
                 "horn's, the solved bell as the end (design: optimized, as a maker cuts the "
                 "slides, the plain loops' rule; on the refitted tube, config/brass/"
                 "tuba_bore_bem.json, at slide 0).",
        "comp_loops_m": comp, "open_4th_hz": f4}, indent=1),
        encoding="utf-8", newline="\n")  # fmt: skip
    print(f"-> {CONFIG}")
    return comp


def frozen_comp() -> tuple[float, ...]:
    return tuple(json.loads(CONFIG.read_text(encoding="utf-8"))["comp_loops_m"])


def show() -> None:
    comp = frozen_comp()
    tubes = {"plain": tube_of(None), "comp": tube_of(comp)}
    open_r = {n: res_hz(t, ())[:7] for n, t in tubes.items()}
    rows = []
    for n in range(0, 5):
        for keys in itertools.combinations((1, 2, 3, 4), n):
            semis = sum(SEMIS[k] for k in keys)
            row = {"keys": "".join(map(str, keys)) or "0", "semis": semis}
            for name, t in tubes.items():
                r = res_hz(t, keys)
                cents = []
                for j in range(1, 6):  # resonances 2-6
                    target = open_r[name][j] * 2 ** (-semis / 12)
                    near = float(r[np.argmin(np.abs(np.log(r / target)))])
                    cents.append(round(1200 * math.log2(near / target), 1))
                row[name] = cents
            rows.append(row)
            print(f"  {row['keys']:5s} -{semis:2d}: plain {row['plain']}  comp {row['comp']}",
                  flush=True)  # fmt: skip
    OUT.mkdir(parents=True, exist_ok=True)
    out = {"comp_loops_m": comp, "resonances": "2-6, cents re equal temperament from the open "
           "horn's own", "open_hz": {k: [round(float(x), 2) for x in v] for k, v in open_r.items()},
           "rows": rows}  # fmt: skip
    (OUT / "comp.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
    print(f"-> {OUT / 'comp.json'}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("cmd", choices=("cut", "show"))
    a = ap.parse_args()
    if a.cmd == "cut":
        cut()
    else:
        show()


if __name__ == "__main__":
    main()
