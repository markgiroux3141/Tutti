"""The VCSL "Timpani 2" strokes measured (docs/percussion/TIMPANI_PLAN.md, TI0 / TI4): each file's
principal by the (m,1) family's sieve, its partials' levels and T60s, the principal's glide, the
attack's top (tutti/percussion/analysis.py, the same measures as our strokes).

    python scripts/percussion/timpani_vcsl.py

Writes reports/percussion/timpani/vcsl/vcsl.json: per drum (the six files of a drum / tuning
pair share one principal: the median of theirs) and per file.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import soundfile as sf

from tutti.percussion import analysis as an

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "real instrument samples" / "VCSL timpani 2"
OUT = ROOT / "reports" / "percussion" / "timpani" / "vcsl"


def main():
    files = sorted(SRC.glob("*.wav"))
    per = {}
    for f in files:
        m = re.match(r"(Timpani\w+?)_hit_v(\d)_rr(\d)", f.stem)
        x, fs = sf.read(f)
        if x.ndim > 1:
            x = x.mean(axis=1)
        per[f.name] = {
            "drum": m.group(1),
            "v": int(m.group(2)),
            "rr": int(m.group(3)),
            "f_sieve": an.principal(x, fs),
            "fs": fs,
        }
    drums = {}
    for _name, r in per.items():
        drums.setdefault(r["drum"], []).append(r["f_sieve"])
    drum_f = {d: float(np.median(v)) for d, v in drums.items()}
    for f in files:
        r = per[f.name]
        x, fs = sf.read(f)
        if x.ndim > 1:
            x = x.mean(axis=1)
        r.update(an.describe(x, fs, drum_f[r["drum"]]))
        r["peak"] = float(np.abs(x).max())
    for d, f0 in sorted(drum_f.items(), key=lambda kv: kv[1]):
        note = 12 * np.log2(f0 / 440.0) + 69
        names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
        nn = int(round(note))
        print(
            f"{d:12s} {f0:7.1f} Hz  {names[nn % 12]}{nn // 12 - 1} {100 * (note - nn):+4.0f} c"
            f"  spread {np.ptp(drums[d]):.1f} Hz"
        )
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "vcsl.json").write_text(
        json.dumps({"drums": drum_f, "files": per}, indent=1), encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()
