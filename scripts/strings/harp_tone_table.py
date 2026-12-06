"""Step 0 of the tone pass (docs/strings/HARP_TONE_HANDOFF.md): the adopted model against TU
Berlin (anechoic, microphone 2), RWC and VCSL, per register and dynamic, from the reference atlas
(``harp_reference_atlas.py``: every note through the same analyser) and ``harp_timbre.py``'s
``timbre.json``.

Per register, the median over its notes of:
- the 0.8-3 kHz share and the centroid at the onset (0-50 ms) and at 0.2-0.5 s, even-odd, the
  roll-off (``timbre.json``);
- partials 2 and 3 against partial 1, at the onset and at 0.5-1 s (dB);
- partial 1's late decay: its level from the 1-2 s slice to the 2-4 s slice (1/s, amplitude);
- the inharmonicity B read back, the model's over the reference's, per string (median ratio);
- the glide (cents, partials 1-6's early over late);
- the onset level of the strongest partial against TU Berlin (dB; both Pa at 2.1 m on the
  board's normal: the only calibrated pair).

Out: reports/strings/harp/tone3/step0.json (tone/ and tone2/ hold the passes before) and a table
on stdout.

    python scripts/strings/harp_tone_table.py     (~5 s)
"""

from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_reference_reverse as rv  # noqa: E402

from tutti.core.common import REPO  # noqa: E402

OUT = REPO / "reports" / "strings" / "harp" / "tone3"
TIMBRE = REPO / "reports" / "strings" / "harp" / "timbre" / "timbre.json"
SETS = {
    "f": (
        ("TU", "tub_front", "ff"),
        ("RWC", "rwc", "F"),
        ("VCSL", "vcsl", "f"),
        ("model", "model", "f"),
    ),
    "p": (
        ("TU", "tub_front", "pp"),
        ("RWC", "rwc", "P"),
        ("VCSL", "vcsl", "mf"),
        ("model", "model", "p"),
    ),
}
TIMBRE_NAME = {
    "TU": "TU Berlin (anechoic)",
    "RWC": "RWC (room)",
    "VCSL": "VCSL (room)",
    "model": "model",
}


def per_note(note: dict) -> dict:
    by = {p["n"]: p for p in note["partials"]}
    out = {"B": note.get("b"), "glide": note.get("glide_cents")}
    ons = [p["onset_db"] for p in note["partials"] if p["onset_db"] is not None]
    out["top"] = max(ons) if ons else None
    p1 = by.get(1)
    for n in (2, 3):
        pn = by.get(n)
        if p1 and pn and p1["onset_db"] is not None and pn["onset_db"] is not None:
            out[f"p{n}-p1 onset"] = pn["onset_db"] - p1["onset_db"]
        if p1 and pn:
            a, b = p1["slices_db"][3], pn["slices_db"][3]
            if a is not None and b is not None and math.isfinite(a) and math.isfinite(b):
                out[f"p{n}-p1 0.5-1s"] = b - a
    if p1:
        s = p1["slices_db"]
        if len(s) > 5 and all(v is not None and math.isfinite(v) for v in (s[4], s[5])):
            # slice centres 1.5 s and 3 s; dB -> amplitude decay rate
            out["p1 late /s"] = (s[4] - s[5]) / (20 * math.log10(math.e)) / 1.5
    return out


def main() -> None:
    timbre = json.loads(TIMBRE.read_text(encoding="utf-8"))
    res = {}
    for dyn, sets in SETS.items():
        notes = {
            name: {e["string"]: per_note(e["note"]) for e in rv.load(src) if e["dyn"] == d}
            for name, src, d in sets
        }
        for reg, lo, hi in rv.REGISTERS:
            labs = rv.LABELS[lo:hi]
            row = {}
            for name, *_ in sets:
                t = timbre[dyn][TIMBRE_NAME[name]].get(reg, {})
                r = {
                    "mid% onset": 100 * t["split_low_mid_high"]["0-50 ms"][1]
                    if "0-50 ms" in t.get("split_low_mid_high", {})
                    else None,
                    "centroid onset": t.get("centroid_hz", {}).get("0-50 ms"),
                    "centroid 0.2-0.5 s": t.get("centroid_hz", {}).get("0.2-0.5 s"),
                    "even-odd": t.get("even_minus_odd_db"),
                    "roll-off": t.get("roll_off_db_per_octave"),
                }
                vals = defaultdict(list)
                for lab in labs:
                    m = notes[name].get(lab)
                    if not m:
                        continue
                    for k, v in m.items():
                        if v is not None and k not in ("top", "B"):
                            vals[k].append(v)
                    if name != "model" and m.get("B") and notes["model"].get(lab, {}).get("B"):
                        vals["B model/ref"].append(notes["model"][lab]["B"] / m["B"])
                    if name == "TU" and m.get("top") is not None:
                        mt = notes["model"].get(lab, {}).get("top")
                        if mt is not None:
                            vals["model - TU level dB"].append(mt - m["top"])
                for k, v in vals.items():
                    r[k] = float(np.median(v)) if len(v) >= 2 else None
                row[name] = {k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()}
            res[f"{reg} {dyn}"] = row
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "step0.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    keys = (
        "mid% onset",
        "centroid onset",
        "centroid 0.2-0.5 s",
        "even-odd",
        "roll-off",
        "p2-p1 onset",
        "p3-p1 onset",
        "p2-p1 0.5-1s",
        "p1 late /s",
        "glide",
        "B model/ref",
        "model - TU level dB",
    )
    for k in keys:
        print(f"\n### {k}\n| register dyn | TU | RWC | VCSL | model |\n|---|---|---|---|---|")
        for rd, row in res.items():
            cells = []
            for name in ("TU", "RWC", "VCSL", "model"):
                v = row.get(name, {}).get(k)
                cells.append("-" if v is None else f"{v:.3g}")
            print(f"| {rd} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
