"""Step 1's check: the top rows' windows with the slur from below as a ceiling, against the
three bounds the placing used (silence, tongued from below, tongued from above).

Reads reports/brass/trombone/dynamics/window_nl.json (read through the player with the slur
table before the margin, player/slurs_floor.json) and prints each row whose window moves; the
output is s1_ceiling.txt. Run from the repository's root:

    .venv/Scripts/python.exe docs/fable/trombone_ends/s1_ceiling.py > s1_ceiling.txt
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "brass"))
sys.path.insert(0, str(ROOT))
import trombone_dynamics as td  # noqa: E402

from tutti.brass import trombone as tb  # noqa: E402


def show(r: dict) -> str:
    if not r["ok"]:
        return "NONE"
    nar = " NARROW" if r["width_c"] < td.WINDOW_MIN_C else ""
    return (
        f"{r['lo_c']:+6.1f}..{r['hi_c']:+6.1f} ({r['width_c']:5.1f}) "
        f"place {r['place_c']:+6.1f} pitch {r['pitch_c']:+5.1f}{nar}"
    )


def main() -> None:
    f = ROOT / "reports/brass/trombone/dynamics/window_nl.json"
    w = json.loads(f.read_text(encoding="utf-8"))
    for name, byv in sorted(w.items(), key=lambda kv: tb.midi_of(kv[0])):
        for vel, d in sorted((k, v) for k, v in byv.items() if not k.startswith("_")):
            td.WINDOW_CEILING = ()
            old = show(td.window_of(d))
            td.WINDOW_CEILING = ("below_s",)
            new = show(td.window_of(d))
            if new != old:
                print(f"{name:4s} {float(vel):.2f}  three bounds  {old}")
                print(f"           slurred ceiling {new}")
    td.WINDOW_CEILING = ()


if __name__ == "__main__":
    main()
