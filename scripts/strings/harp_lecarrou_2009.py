"""Le Carrou, Gautier & Badeau 2009 (Acta Acust. 95, 744-753), Tables I-II, replayed on HP3's
coupled harp: string 31 plucked, strings stopped "a few seconds" later, the components of its
first partial at the accelerometer (point A, between strings 30 and 31) from 4 s on.

The measured harp's tunings are put in, as Le Carrou put them in his model ("the tension ... fixed
in such a way that the eigenfrequencies of uncoupled strings correspond to those of the real
instrument"): string 31 at 123.49 Hz (its strong component in configuration (1)), string 38's
second partial at 123.08 Hz and string 42's third at 123.34 Hz (the sympathetic modes 31-38 and
31-42, Table II (1)); the rest of the harp at the config's tuning. So the frequencies are checked
only for the coupling's shifts; the test is which components are present when, and their decays.

    uv run python scripts/strings/harp_lecarrou_2009.py
"""

from __future__ import annotations

import json
import math

import numpy as np

from tutti.strings.harp import coupled as hc
from tutti.strings.harp import strings as hs

STOP_S = 2.0  # "a few seconds after the plucking" (Le Carrou p. 7): provisional, 2 s
FROM_S = 4.0  # ESPRIT on "the final part, between 4 s and 8 s"
OTHERS = ("24", "35", "38", "42")

CONFIGS = {
    "1": ("all strings free", None, ()),
    "2": ("all strings damped except 31 (paper)", "all_but_31", ()),
    "3": ("string 31 stopped", None, ("31",)),
    "4": ("strings 24, 31, 35, 38, 42 stopped", None, ("24", "31", "35", "38", "42")),
    "5": ("strings 31 and 24 stopped", None, ("31", "24")),
    "6": ("strings 31 and 35 stopped", None, ("31", "35")),
    "7": ("strings 31 and 38 stopped", None, ("31", "38")),
    "8": ("strings 31 and 42 stopped", None, ("31", "42")),
}

MEASURED = {  # Table II: (Hz, damping factor 1/s), strongest first
    "1": [(123.49, 0.68), (123.34, 0.15), (123.08, 0.26), (123.78, 0.15)],
    "2": [(123.54, 0.57), (123.71, 0.54)],
    "3": [(123.35, 0.11), (123.09, 0.21)],
    "4": [],
    "5": [(123.34, 0.11), (123.08, 0.22)],
    "6": [(123.34, 0.11), (123.08, 0.21)],
    "7": [(123.30, 0.10)],
    "8": [(123.09, 0.22)],
}
NAMES = {123.49: "31 (in-plane)", 123.78: "31 (sideways)", 123.34: "31-42", 123.08: "31-38"}


def tuning() -> hc.Tuning:
    return hc.Tuning(
        (
            ("31", hc.cents_for_partial("31", 1, 123.49)),
            ("38", hc.cents_for_partial("38", 2, 123.08)),
            ("42", hc.cents_for_partial("42", 3, 123.34)),
        )
    )


def point_a(c: hc.Coupled) -> np.ndarray:
    """The accelerometer between strings 30 and 31 on the board (Le Carrou Fig. 1)."""
    i30, i31 = hs.string("30").index, hs.string("31").index
    return 0.5 * (c.body.phi_strings[:, i30] + c.body.phi_strings[:, i31])


def run(key: str, only: frozenset | None = None) -> list[dict]:
    """The components of the first partial (122.5-124.5 Hz) at point A from 4 s on, strongest
    first, with their amplitudes in dB re configuration (1)'s strongest (filled by ``table``)."""
    _, paper, stopped = CONFIGS[key]
    events: list = [hc.PluckAt(0.0, "31")]
    if paper:
        events.append(hc.DampAt(0.0, frozenset(hc.labels()) - {"31"}))
    if stopped:
        events.append(hc.DampAt(STOP_S, frozenset(stopped)))
    # the paper is on from the start: the pluck goes onto the damped harp
    events.sort(key=lambda e: (e.t_s, isinstance(e, hc.PluckAt)))
    perf = hc.perform(events, FROM_S + 0.01, tuning=tuning(), only=only, render=False)
    c = perf.segments[-1][2]
    comps = hc.components(perf, point_a(c), FROM_S)
    return [x for x in comps if 122.5 < x["f_hz"] < 124.5]


def table(only: frozenset | None = None, floor_db: float = -40.0) -> dict:
    """Every configuration's components above ``floor_db`` re configuration (1)'s strongest at 4 s
    (Le Carrou's SNR: his weakest listed component is ~30-40 dB down in his Fig. 3)."""
    runs = {k: run(k, only) for k in CONFIGS}
    ref = max(x["amp"] for x in runs["1"])
    out = {}
    for k, comps in runs.items():
        rows = []
        for x in comps:
            db = 20 * math.log10(x["amp"] / ref)
            if db >= floor_db:
                rows.append(
                    {
                        "f_hz": round(x["f_hz"], 3),
                        "decay_per_s": round(x["decay_per_s"], 3),
                        "db": round(db, 1),
                    }
                )
        out[k] = {"what": CONFIGS[k][0], "model": rows, "measured": MEASURED[k]}
    return out


def main() -> None:
    print("tuning (cents from the config's):", [(k, round(v, 2)) for k, v in tuning().cents])
    print(json.dumps(table(), indent=1))


if __name__ == "__main__":
    main()
