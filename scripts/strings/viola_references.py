"""The viola's references, counted (docs/strings/VIOLA_PLAN.md "References"): for each reference
and dynamic, the held notes the reader cut at the right pitch, per string, and the plucks; URMP's
distinct violist takes. A check that ``tutti.strings.viola.reference`` reads every set before
anything is measured against it.

    OPENBLAS_NUM_THREADS=1 .venv/Scripts/python.exe scripts/strings/viola_references.py

-> prints a table; the readers' cuts are cached in cache/strings/viola/refs/.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tutti.strings.viola import reference as ref  # noqa: E402


def _name(midi: int) -> str:
    return ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"][midi % 12] + str(
        midi // 12 - 1
    )


def main() -> None:
    print("held notes cut at pitch (per string C G D A; -1 = string not given)")
    for r in ref.REFS:
        dyns = ("pp", "p", "mf", "f", "ff") if r == "phil" else ref.DYNAMICS
        for d in dyns:
            got = ref.held_notes(r, d)
            if not got:
                print(f"  {r:8s} {d:3s} none")
                continue
            by = {}
            for s, m in got:
                by.setdefault(s, []).append(m)
            parts = []
            for s, ms in sorted(by.items()):
                label = ref.STRINGS[s] if s >= 0 else "?"
                parts.append(f"{label}: {len(ms)} ({_name(min(ms))}-{_name(max(ms))})")
            print(f"  {r:8s} {d:3s} {len(got):3d}  " + ", ".join(parts))
    print("plucks")
    for r in ("iowa96", "iowa12"):
        for d in ref.DYNAMICS:
            got = ref.pizz_notes(r, d)
            open_ = sorted(m for s, m in got if m in (48, 55, 62, 69))
            print(f"  {r:8s} {d:3s} {len(got):3d}  open strings: {[_name(m) for m in open_]}")
    print("URMP violist takes")
    for wav, notes in ref.urmp_stems():
        n = len(notes.read_text(encoding="utf-8").splitlines()) if notes.exists() else 0
        print(f"  {wav.parent.name}/{wav.name}: {n} notes")


if __name__ == "__main__":
    main()
