"""HP3's listening set: the strings joined to the body (docs/strings/HARP_PLAN.md, HP3).

Writes reports/strings/harp/hp3/listen/ (git-ignored renders; the manifest is tracked), each at
-28 LUFS (HP1's level; the set's rule: one level per comparison, said per file):

- ``lecarrou_by_ear``: Le Carrou 2009's experiment, with his harp's measured tunings of strings
  31, 38, 42: string 31 plucked and left (configuration 1), plucked and stopped at 2 s (3: what
  rings on is strings 38 and 42), plucked and stopped with 24, 35, 38, 42 (4: silence). ONE gain
  for the whole file, so what rings on after the stop is at its true level;
- ``chord_coupled_vs_alone``: a rolled open-string chord (Cb major in the flat tuning: strings
  38, 31, 29, 27, 24), on the coupled harp, then each string alone on the body (no sympathy);
  each half at -28 LUFS;
- ``axial_on_off``: string 30, then string 37 (wound), with the axial force (phantom partials)
  and without; each part at -28 LUFS;
- ``s30_hp2_vs_hp3``: string 30 as HP2 played it (one way, in-plane only) and on the coupled
  harp (both polarizations, sympathy, the axial force); each at -28 LUFS.

The sound is still HP2's provisional monopoles at 1 m (HP4 is the radiation).

    uv run python scripts/strings/harp_coupled_listen.py
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

from tutti.core.common import FS, REPO
from tutti.strings.harp import body as hb
from tutti.strings.harp import coupled as hc
from tutti.strings.harp import strings as hs

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_lecarrou_2009 as lc  # noqa: E402
import harp_string_listen as h1  # noqa: E402  (HP1's loudness and writer)

OUT = REPO / "reports" / "strings" / "harp" / "hp3" / "listen"
h1.OUT = OUT
GAP_S = 0.5
CHORD = ("38", "31", "29", "27", "24")  # Cb2, Cb3, Eb3, Gb3, Cb4 (flat tuning)
ROLL_S = 0.06


def gap() -> np.ndarray:
    return np.zeros(int(GAP_S * FS))


def db(x: float) -> float:
    return round(20 * math.log10(max(x, 1e-30)), 1)


def rms(x: np.ndarray, a_s: float, b_s: float) -> float:
    return float(np.sqrt(np.mean(x[int(a_s * FS) : int(b_s * FS)] ** 2)))


def lecarrou_by_ear() -> dict:
    parts, steps = [], []
    for key in ("1", "3", "4"):
        _, _, stopped = lc.CONFIGS[key]
        events: list = [hc.PluckAt(0.0, "31")]
        if stopped:
            events.append(hc.DampAt(lc.STOP_S, frozenset(stopped)))
        perf = hc.perform(events, 6.0, tuning=lc.tuning())
        y = hc.sound(perf)
        parts.append(y)
        steps.append(
            {
                "configuration": key,
                "what": lc.CONFIGS[key][0],
                "after_stop_db_re_before": db(rms(y, 3.0, 4.0) / rms(y, 1.5, 1.9)),
            }
        )
    x = np.concatenate([p for y in parts for p in (y, gap())])
    return h1.write(
        "lecarrou_by_ear",
        h1.matched(x),
        {
            "note": "Le Carrou 2009: string 31 plucked; (1) left, (3) stopped at 2 s, "
            "(4) stopped with 24, 35, 38, 42. One gain for the file: listen to what rings on "
            "after the stop in (3), and its absence in (4)",
            "tuning_cents": dict(lc.tuning().cents),
            "steps": steps,
        },
    )


def chord(coupled: bool) -> np.ndarray:
    events = [hc.PluckAt(k * ROLL_S, lab) for k, lab in enumerate(CHORD)]
    if coupled:
        return hc.sound(hc.perform(events, 6.0))
    y = np.zeros(int(6.0 * FS))
    for e in events:
        y += hc.sound(hc.perform([e], 6.0, only=frozenset({e.label})))
    return y


def chord_file() -> dict:
    a, b = chord(True), chord(False)
    x = np.concatenate([h1.matched(a), gap(), h1.matched(b)])
    return h1.write(
        "chord_coupled_vs_alone",
        x,
        {
            "note": "a rolled Cb major chord, strings "
            + ", ".join(CHORD)
            + " (60 ms apart): on the coupled harp, then "
            "each string alone on the body (no sympathy); each at -28 LUFS",
            "tail_4_6_s_db_re_0_1_s": {
                "coupled": db(rms(a, 4, 6) / rms(a, 0, 1)),
                "alone": db(rms(b, 4, 6) / rms(b, 0, 1)),
            },
            "centroid_hz": {
                "coupled": round(h1.centroid_hz(a), 1),
                "alone": round(h1.centroid_hz(b), 1),
            },
        },
    )


def axial_file() -> dict:
    parts, steps = [], []
    for lab in ("30", "37"):
        perf = hc.perform([hc.PluckAt(0.0, lab)], 3.0)
        on, off = hc.sound(perf, axial=True), hc.sound(perf, axial=False)
        i = hs.string(lab).index
        steps.append(
            {
                "string": lab,
                "axial_rms_db_re_transverse": db(
                    float(
                        np.sqrt(np.mean(perf.axial[i] ** 2))
                        / np.sqrt(np.mean(perf.forces[2 * i] ** 2))
                    )
                ),
            }
        )
        parts += [h1.matched(on), gap(), h1.matched(off), gap()]
    return h1.write(
        "axial_on_off",
        np.concatenate(parts),
        {
            "note": "string 30 with the axial force, without; then string 37 (wound) with, "
            "without; each at -28 LUFS",
            "steps": steps,
        },
    )


def s30_file() -> dict:
    s = hc.HARP_TUNING.string("30")  # the same (scattered) string on both
    one_way, _ = hb.pluck_on_body(s, hs.Pluck(), hb.modes(), seconds=4.0)
    both = hc.sound(hc.perform([hc.PluckAt(0.0, "30")], 4.0))
    x = np.concatenate([h1.matched(one_way), gap(), h1.matched(both)])
    return h1.write(
        "s30_hp2_vs_hp3",
        x,
        {
            "note": "string 30: HP2 (one way, in-plane only) then HP3 (coupled: both "
            "polarizations, sympathy, axial); "
            "each at -28 LUFS",
            "centroid_hz": {
                "hp2": round(h1.centroid_hz(one_way), 1),
                "hp3": round(h1.centroid_hz(both), 1),
            },
            "t60_s_partials_1_6": {
                "hp2": [h1.partial_t60_s(one_way, float(s.mode_hz(n))) for n in range(1, 7)],
                "hp3": [h1.partial_t60_s(both, float(s.mode_hz(n))) for n in range(1, 7)],
            },
        },
    )


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    print("chord strings:", [(lab, hs.string(lab).frequency_hz) for lab in CHORD])
    items = [lecarrou_by_ear(), chord_file(), axial_file(), s30_file()]
    (OUT / "manifest.json").write_text(
        json.dumps(items, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    for it in items:
        print(it["file"], f"{it['seconds']:.1f} s", it.get("lowered_db", ""))


if __name__ == "__main__":
    main()
