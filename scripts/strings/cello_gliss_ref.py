"""The Philharmonia cellist's notated glissando (``arco-glissando``, one phrase; CELLO_PLAN.md "The
notated glissando"): YIN at 10 ms (``violin_glide_flare.yin``), the held notes (runs within 0.3
semitones of their median for 0.15 s or more) and each move between two held notes: its interval
(semitones), its time (from leaving the first note by 0.3 semitones to arriving within 0.3 of the
next), and whether it is a glide (the pitch passes through the interval's middle, voiced) or a
jump (no voiced frame in the middle third).

    PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_gliss_ref.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from tutti.strings.violin import philharmonia as ph  # noqa: E402

OUT = Path("reports/strings/cello/articulations/gliss")
HOLD_TOL = 0.3
HOLD_MIN_S = 0.15


def held_notes(t: np.ndarray, m: np.ndarray) -> list[dict]:
    """Runs of frames within ``HOLD_TOL`` semitones of their running median, ``HOLD_MIN_S`` long."""
    out, i, n = [], 0, t.size
    while i < n:
        if not np.isfinite(m[i]):
            i += 1
            continue
        j = i
        while (
            j + 1 < n
            and np.isfinite(m[j + 1])
            and abs(m[j + 1] - np.median(m[i : j + 1])) < HOLD_TOL
        ):
            j += 1
        if t[j] - t[i] >= HOLD_MIN_S:
            out.append(
                {"t0": float(t[i]), "t1": float(t[j]), "pitch": float(np.median(m[i : j + 1]))}
            )
        i = j + 1
    return out


def moves(t: np.ndarray, m: np.ndarray, notes: list[dict]) -> list[dict]:
    rows = []
    for a, b in zip(notes, notes[1:], strict=False):
        iv = b["pitch"] - a["pitch"]
        if abs(iv) < 0.7:
            continue
        sel = (t > a["t1"]) & (t < b["t0"])
        mid = sel & np.isfinite(m)
        lo, hi = sorted((a["pitch"], b["pitch"]))
        third = mid & (m > lo + abs(iv) / 3) & (m < hi - abs(iv) / 3)
        rows.append(
            {
                "t": round(a["t1"], 2),
                "from": round(a["pitch"], 2),
                "interval": round(iv, 2),
                "time_s": round(b["t0"] - a["t1"], 3),
                "glide": bool(third.any()),
                "voiced_share": round(float(mid.sum() / max(sel.sum(), 1)), 2),
                "held_before_s": round(a["t1"] - a["t0"], 2),
            }
        )
    return rows


def main() -> None:
    import violin_glide_flare as gf

    s = next(iter(ph.samples("arco-glissando", instrument="cello")))
    x, fs = ph.load(s)
    t, f = gf.yin(x, fs, fmin=55.0, fmax=900.0, hop_s=0.01, win_s=0.05)
    m = 69 + 12 * np.log2(np.where(np.isfinite(f), f, np.nan) / 440.0)
    notes = held_notes(t, m)
    rows = moves(t, m, notes)
    for r in rows:
        print(r)
    gl = [r for r in rows if r["glide"]]
    summary = {
        "moves": len(rows),
        "glides": len(gl),
        "glide_time_s": None if not gl else round(float(np.median([r["time_s"] for r in gl])), 3),
        "glide_time_per_semitone_s": None
        if not gl
        else round(float(np.median([r["time_s"] / abs(r["interval"]) for r in gl])), 4),
        "jump_time_s": None
        if len(gl) == len(rows)
        else round(float(np.median([r["time_s"] for r in rows if not r["glide"]])), 3),
        "held_s": round(float(np.median([n["t1"] - n["t0"] for n in notes])), 2),
    }
    print(summary)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "reference.json").write_text(
        json.dumps({"file": s.path.name, "summary": summary, "moves": rows}, indent=1) + "\n",
        encoding="utf-8",
        newline="\n",
    )


if __name__ == "__main__":
    main()
