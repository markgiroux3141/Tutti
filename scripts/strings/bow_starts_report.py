"""Tables from ``bow_starts.py``'s runs (reports/strings/bowing/starts/).

uv run python scripts/strings/bow_starts_report.py diagram cello 0.5
uv run python scripts/strings/bow_starts_report.py screen cello
"""

# ruff: noqa: E501 (the tables' format strings)
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bow_starts as st  # noqa: E402
from bow_study_report import name  # noqa: E402


def cell(r: dict) -> str:
    """A start in four characters: the periods before one slip a period ('  . ' at most 1.5),
    m multiple slips, p prolonged periods, 'nev' never within the note, 'sil' silent."""
    if r["kind"] == "silent":
        return " sil"
    if r["kind"] == "never":
        return " nev"
    if r["kind"] == "clean":
        return "   ."
    return f"{min(r['pre_periods'], 99):3.0f}{'m' if r['kind'] == 'multiple' else 'p'}"


def diagram(inst: str, vel: str) -> None:
    rows = json.loads((st.OUT / f"diagram_{inst}_v{vel}.json").read_text(encoding="utf-8"))
    notes = sorted({(r["string"], r["midi"]) for r in rows})
    accs = sorted({r["accel"] for r in rows})
    fxs = sorted({r["force0_x"] for r in rows})
    for s, m in notes:
        for sh in sorted({r["share0"] for r in rows}, reverse=True):
            sel = {(r["accel"], r["force0_x"]): r for r in rows
                   if (r["string"], r["midi"], r["share0"]) == (s, m, sh)}  # fmt: skip
            any_ = next(iter(sel.values()))
            print(
                f"\n{inst} {name(m)} on string {s}, the note's force {any_['force_n']:.2f} N, "
                f"{any_['speed_m_s']:.2f} m/s, {1000 * any_['x_m']:.0f} mm; ribbon share at the "
                f"start {sh}. Periods before one slip a period (speak ms / early harmonic share)"
            )
            print("  accel m/s2 | force x " + "".join(f"{fx:>16}" for fx in fxs))
            for a in accs:
                line = f"  {a:10.2f} |         "
                for fx in fxs:
                    r = sel.get((a, fx))
                    if r is None:
                        line += " " * 16
                        continue
                    sp = "  -" if r["speak_ms"] is None else f"{r['speak_ms']:3.0f}"
                    eh = " - " if r["early_harm"] is None else f"{r['early_harm']:.2f}"
                    line += f"  {cell(r)} {sp}/{eh}"
                print(line)


def screen(inst: str) -> None:
    rows = json.loads((st.OUT / f"screen_{inst}.json").read_text(encoding="utf-8"))
    by = defaultdict(list)
    for r in rows:
        by[(r["vel"], r["string"])].append(r)
    for (vel, s), rs in sorted(by.items()):
        pre = [r["pre_ms"] for r in rs if r["pre_ms"] is not None]
        kinds = defaultdict(int)
        for r in rs:
            kinds[r["kind"]] += 1
        sp = [r["speak_ms"] for r in rs if r["speak_ms"] is not None]
        eh = [r["early_harm"] for r in rs if r["early_harm"] is not None]
        print(
            f"{inst} vel {vel} string {s}: {dict(kinds)}; before one slip a period, median "
            f"{np.median(pre) if pre else float('nan'):.0f} ms; to -3 dB {np.median(sp):.0f} ms; "
            f"early harmonic share {np.median(eh):.2f}; accel {np.median([r['accel_m_s2'] for r in rs]):.2f} m/s2"
        )


if __name__ == "__main__":
    if sys.argv[1] == "diagram":
        diagram(sys.argv[2], sys.argv[3])
    else:
        screen(sys.argv[2])
