"""A cheap probe of the pluck's tone levers (reports/strings/harp/timbre/README.md): the finger's
release alone (``finger.play``, no body, no render), each partial's amplitude at the board's end
(T k + EI k^3 times the mode's amplitude, both polarizations in energy), read the way
``harp_timbre.py`` reads the notes' onsets:

- even partials 2, 4, 6, 8 against their odd neighbours (dB): the plucking position's comb;
- the roll-off over partials 1-12 (dB per octave of partial number): the release's sharpness.

Levers: the plucking position (a fraction of L from the board) and the fingertip's rounded end
(``Pad.tip_radius_m``), at p and f, on strings across the upper-middle and middle.

    python scripts/strings/harp_pluck_probe.py     (~1 min)
"""

from __future__ import annotations

import dataclasses
import json

import numpy as np

from tutti.core.common import REPO
from tutti.strings.harp import coupled as hc
from tutti.strings.harp import finger as hf

OUT = REPO / "reports" / "strings" / "harp" / "timbre" / "pluck_probe.json"
STRINGS = ("14", "17", "20", "21", "24", "27")
POSITIONS = (None, 0.42, 0.45, 0.48, 0.5)
TIPS_MM = (1.0, 2.0, 3.0, 5.0)


def partials_db(label: str, g: hf.Gesture, pad: hf.Pad) -> np.ndarray:
    m = hc._string_modes(hc.HARP_TUNING, label)
    w = hf.play(m, g, pad)
    a2 = (w.q**2 + (w.v / m.omega) ** 2).sum(axis=0)
    return 20 * np.log10(np.maximum(m.bridge_force_gain() * np.sqrt(a2), 1e-30))[:12]


def even_odd(lv: np.ndarray) -> float:
    d = [lv[n - 1] - 0.5 * (lv[n - 2] + lv[n]) for n in (2, 4, 6, 8)]
    return float(np.mean(d))


def roll_off(lv: np.ndarray) -> float:
    n = np.arange(1, lv.size + 1)
    return float(np.polyfit(np.log2(n), lv, 1)[0])


def main() -> None:
    res = {}
    for dyn in ("p", "f"):
        base = hf.DYNAMICS[dyn]
        for pos in POSITIONS:
            for tip in TIPS_MM:
                if pos is not None and tip != 1.0 and pos not in (0.45, 0.48):
                    continue
                g = dataclasses.replace(base, position=pos)
                pad = hf.Pad(tip_radius_m=tip * 1e-3)
                eo, ro = [], []
                for lab in STRINGS:
                    lv = partials_db(lab, g, pad)
                    eo.append(even_odd(lv))
                    ro.append(roll_off(lv))
                key = f"{dyn} position {pos or 'model'} tip {tip:g} mm"
                res[key] = {
                    "even_odd_db": round(float(np.median(eo)), 1),
                    "roll_off_db_oct": round(float(np.median(ro)), 1),
                    "per_string": {
                        lab: [round(a, 1), round(b, 1)]
                        for lab, a, b in zip(STRINGS, eo, ro, strict=True)
                    },
                }
                print(
                    f"{key:36s} even-odd {res[key]['even_odd_db']:+5.1f} dB, "
                    f"roll-off {res[key]['roll_off_db_oct']:+5.1f} dB/oct"
                )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    positions = {lab: round(hf.plucking_position(lab), 3) for lab in STRINGS}
    print("the model's positions (Chadefaux 2012 Fig. 7):", positions)


if __name__ == "__main__":
    main()
