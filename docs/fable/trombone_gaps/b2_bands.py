"""Gap B: b2_map.json as one line a breath (no takes): the lips' runs, cents of tension re the
note's vel-0.25 row before the window, where the note is clean (its sound power, dB), where its
period is doubled (the half-frequency line over -30 dB re the note's, or the period an octave
down), and where it is on another partial or silent.

    .venv/Scripts/python.exe docs/fable/trombone_gaps/b2_bands.py
"""

from __future__ import annotations

from common import LAND_C, load


def state(q: dict) -> str:
    c = q["cents"]
    if c is None:
        return "silent"
    if q["clean"]:
        return "clean"
    if abs(c) <= LAND_C or abs(c + 1200) <= 60:
        return "doubled"
    if c < -900:  # a partial over the note with its period doubled
        return "above"
    return "below" if c < 0 else "above"


def main() -> None:
    rows = load("b2_map")
    for note in ("D5", "E5", "F5"):
        mine = [q for q in rows if q["note"] == note]
        print(note)
        for b in sorted({q["breath_x"] for q in mine}):
            cells = sorted((q for q in mine if q["breath_x"] == b), key=lambda q: q["raise_c"])
            runs: list[list] = []
            for q in cells:
                s = state(q)
                if runs and runs[-1][0] == s:
                    runs[-1][2] = q["raise_c"]
                    runs[-1][3].append(q["lw"])
                else:
                    runs.append([s, q["raise_c"], q["raise_c"], [q["lw"]]])
            parts = []
            for s, lo, hi, lws in runs:
                span = f"{lo:+.0f}" if lo == hi else f"{lo:+.0f}..{hi:+.0f}"
                lw = [v for v in lws if v is not None]
                tag = f" ({min(lw):.1f}-{max(lw):.1f} dB)" if s == "clean" and lw else ""
                parts.append(f"{s} {span}{tag}")
            print(f"  {b:.2f}: " + "; ".join(parts))


if __name__ == "__main__":
    main()
