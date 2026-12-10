"""How even the viola is from note to note (docs/strings/VIOLA_PLAN.md VA4 / VA5): each held note's level
(rms dB) re its string's median, per string and dynamic, the model (``viola_tone.py``'s cache, the
radiation as rendered) beside the references recorded at a fixed gain (both Iowas, TinySOL; the
Philharmonia's files are normalized). The model's notes are offsets 0 2 4 7 9 12 on each string; the
references' the same pitches on the same strings where they hold them.

    .venv/Scripts/python.exe scripts/strings/viola_evenness.py
-> reports/strings/viola/tone/evenness.json
"""

from __future__ import annotations

import glob
import json
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

REFS = ("iowa96", "iowa12", "tinysol")
OFFSETS = (0, 2, 4, 7, 9, 12)
OPEN = (48, 55, 62, 69)
OUT = ROOT / "reports" / "strings" / "viola" / "tone" / "evenness.json"


def model() -> dict:
    p = max(glob.glob(str(ROOT / "cache/strings/viola/tone_notes_*.json")), key=os.path.getmtime)
    d = json.loads(Path(p).read_text(encoding="utf-8"))
    out = {}
    for r in d.values():
        out.setdefault(r["dyn"], {})[(r["string"], r["midi"])] = 20 * np.log10(r["rms_pa"] / 2e-5)
    return out


def ref(name: str) -> dict:
    from tutti.strings.viola import reference as vr

    out = {}
    for dyn in ("pp", "mf", "ff"):
        held = vr.held_notes(name, dyn)
        out[dyn] = {k: 10 * np.log10(np.mean(x * x) + 1e-30) for k, x in held.items()}
    return out


def main() -> None:
    tables = {"model": model(), **{r: ref(r) for r in REFS}}
    res = {}
    for dyn in ("pp", "mf", "ff"):
        res[dyn] = {}
        print(
            dyn, " per string: the notes' level re the string's median, dB (offsets 0 2 4 7 9 12)"
        )
        for s, o in enumerate(OPEN):
            for name, t in tables.items():
                lv = [t[dyn].get((s, o + k)) for k in OFFSETS]
                have = [v for v in lv if v is not None]
                if len(have) < 3:
                    continue
                med = float(np.median(have))
                rel = [None if v is None else round(v - med, 1) for v in lv]
                spread = float(np.std(have))
                res[dyn].setdefault("CGDA"[s], {})[name] = {
                    "rel_db": rel,
                    "sd_db": round(spread, 1),
                }
                cells = " ".join("   --" if v is None else f"{v:+5.1f}" for v in rel)
                print(f"  {'CGDA'[s]} {name:8s} {cells}   sd {spread:4.1f}")
    OUT.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
