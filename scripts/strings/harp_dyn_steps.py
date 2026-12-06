"""The p -> mf -> f level steps per register: the model (an atlas file, and optionally an older one
to compare) against RWC's P / M / F, from each note's strongest partial at the onset (dB),
medians over the register's strings. RWC is uncalibrated, but its steps within one string's set
hold (reports/strings/harp/tone2/README.md, "The dynamics").

    python scripts/strings/harp_dyn_steps.py [OLD_ATLAS_JSON]

Reads reports/strings/harp/reference/atlas/model.json; out:
reports/strings/harp/tone2/probes/dyn_steps.json and a markdown table on stdout.
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_reference_reverse as rv  # noqa: E402

from tutti.core.common import REPO  # noqa: E402

ATLAS = REPO / "reports" / "strings" / "harp" / "reference" / "atlas" / "model.json"
OUT = REPO / "reports" / "strings" / "harp" / "tone2" / "probes" / "dyn_steps.json"
REG = {
    "top 00-6": range(-1, 7),
    "upper 7-13": range(7, 14),
    "upper-middle 14-20": range(14, 21),
    "middle 21-27": range(21, 28),
    "low middle 28-33": range(28, 34),
    "wound 34-45": range(34, 46),
}


def top(note: dict) -> float | None:
    v = [p["onset_db"] for p in note["partials"] if p["onset_db"] is not None]
    return max(v) if v else None


def levels(entries: list, dmap: dict) -> dict:
    lv = defaultdict(dict)  # string -> dyn -> dB
    for e in entries:
        d = dmap.get(e["dyn"])
        if d is None:
            continue
        t = top(e["note"])
        if t is not None:
            lv[str(e["string"])][d] = t
    return lv


def steps(lv: dict) -> dict:
    out = {}
    for reg, rng in REG.items():
        a, b = [], []
        for s, dd in lv.items():
            i = -1 if s == "00" else int(s)
            if i not in rng:
                continue
            if "p" in dd and "mf" in dd:
                a.append(dd["mf"] - dd["p"])
            if "p" in dd and "f" in dd:
                b.append(dd["f"] - dd["p"])
        out[reg] = {
            "mf - p dB": round(float(np.median(a)), 1) if a else None,
            "f - p dB": round(float(np.median(b)), 1) if b else None,
        }
    return out


def main() -> None:
    ident = {"p": "p", "mf": "mf", "f": "f"}
    res = {
        "rwc": steps(levels(rv.load("rwc"), {"P": "p", "M": "mf", "F": "f"})),
        "model": steps(levels(json.loads(ATLAS.read_text(encoding="utf-8"))["notes"], ident)),
    }
    if len(sys.argv) > 1:
        old = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["notes"]
        res["model before"] = steps(levels(old, ident))
    cols = [k for k in ("rwc", "model before", "model") if k in res]
    print("| register | " + " | ".join(f"{c}: mf-p / f-p" for c in cols) + " |")
    print("|---" * (len(cols) + 1) + "|")
    for reg in REG:
        cells = [f"{res[c][reg]['mf - p dB']} / {res[c][reg]['f - p dB']}" for c in cols]
        print(f"| {reg} | " + " | ".join(cells) + " |")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
