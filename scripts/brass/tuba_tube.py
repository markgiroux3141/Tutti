"""The tuba's tube frozen as data (docs/brass/TUBA_PLAN.md "T0: the tube as data").

The first tuba's fits (2026-11-29: the bore fitted to the BE994's measured impedance, the loops
tuned, the breath law, the slots, the slide) are cached on keys that include the bytes of
``air.py``, ``brass.py`` and ``impedance.py``, which have changed since: every key misses and
``tuba.instrument()`` would refit for 25-65 min. Their stored values are on disk. ``check``
recomputes, on today's code, what each fit was fitted to (the 12 resonances' cents, each loop's
shift of the 4th resonance) and compares it with what the fit stored; ``freeze`` writes them to
config/brass/tuba_bore.json, which the new tuba reads (``tuba_lab.tube``), so it no longer
depends on the first tuba's cache keys.

    uv run python scripts/brass/tuba_tube.py check
    uv run python scripts/brass/tuba_tube.py freeze
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tutti.brass import tuba  # noqa: E402

CACHE = ROOT / "cache" / "brass"
# The kept fit (WOODWIND_PLAN.md "The tuba": "+ the measured pedal resonance (kept)", 12.3 c on
# all 12) and the instrument built on it, as stored on 2026-11-29 23:37-23:55.
BORE = CACHE / "tuba_bore_fd8ef8189ede_0f1cf0b05c7a0311.json"
KEY = "cd93f5012f2e_0f1cf0b05c7a0311"
CONFIG = ROOT / "config" / "brass" / "tuba_bore.json"


def stored() -> dict:
    bore = json.loads(BORE.read_text(encoding="utf-8"))
    get = {n: json.loads((CACHE / f"tuba_{n}_{KEY}.json").read_text(encoding="utf-8"))
           for n in ("loops", "breath", "slots", "slide")}  # fmt: skip
    return {"bore": bore, **get}


def branch_of(d: dict) -> tuba.Branch:
    b = d["branch"]
    return tuba.Branch(b["length_m"], tuple(b["knots_r_m"]), b["leadpipe_m"], b["valve_section_m"])


def check() -> dict:
    s = stored()
    b = branch_of(s["bore"])
    cents = tuba.resonance_cents(b)
    d_cents = np.asarray(cents) - np.asarray(s["bore"]["cents"])
    geo = tuba.Geometry(branch=b, loops_m=tuple(s["loops"]["loops_m"]))
    f4 = tuba.resonance_hz(geo, np.zeros(tuba.N_VALVES), tuba.measured_resonances()[2])
    shifts = []
    for k in range(tuba.N_VALVES):
        v = np.zeros(tuba.N_VALVES)
        v[k] = 1.0
        target = f4 * 2 ** (-tuba.INTERVALS[k] / 12)
        shifts.append(round(1200 * math.log2(tuba.resonance_hz(geo, v, target) / target), 2))
    out = {
        "resonance_cents_today": [round(float(c), 2) for c in cents],
        "resonance_cents_stored": s["bore"]["cents"],
        "max_abs_change_c": round(float(np.max(np.abs(d_cents))), 3),
        "rms_today_c": round(float(np.sqrt(np.mean(cents**2))), 2),
        "open_4th_hz_today": round(f4, 3),
        "open_4th_hz_stored": round(s["loops"]["open_resonance_hz"], 3),
        "loop_error_c_today": shifts,
        "length_m": round(tuba.main_profile(b).length_m, 4),
    }
    print(json.dumps(out, indent=1))
    return out


def freeze() -> None:
    s = stored()
    c = check()
    if c["max_abs_change_c"] > 0.5 or max(abs(x) for x in c["loop_error_c_today"]) > 0.5:
        raise SystemExit("the stored fits don't reproduce on today's code: not frozen")
    doc = {
        "about": (
            "The B flat tuba's tube: the first tuba's bore fitted to the Besson BE994's measured "
            "input impedance (Matteoli et al. 2022, Fig. 3a; tuba.fit_bore, the kept fit with the "
            "pedal resonance, 2026-11-29) and its four plain valves' loops tuned on the 4th "
            "resonance (tuba.tune). Frozen 2026-12-16 by scripts/brass/tuba_tube.py from the "
            "stored fits, checked on today's code (check, below). first_tuba: the rest of the "
            "first tuba's instrument (its breath law, the lips' ratio per note, the slide), so "
            "its faults can be measured again; nothing of the new tuba uses it."
        ),
        "source_cache": {"bore": BORE.name, "rest": KEY},
        "branch": s["bore"]["branch"],
        "loops_m": s["loops"]["loops_m"],
        "check": c,
        "first_tuba": {
            "slide_m": s["slide"]["slide_m"],
            "breath_k_pa_hz": s["breath"]["k_pa_hz"],
            "breath_exp": s["breath"]["exponent"],
            "slots": {str(k): v for k, v in s["slots"]["centre"].items()},
        },
    }
    CONFIG.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"-> {CONFIG}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("cmd", choices=("check", "freeze"))
    a = ap.parse_args()
    check() if a.cmd == "check" else freeze()


if __name__ == "__main__":
    main()
