"""The pluck's tone candidates on whole notes (reports/strings/harp/timbre/README.md): the plucking
position and the fingertip's rounded end, rendered (the coupled harp with the loud window, the
listening microphone) on strings 10 / 17 / 25 at p and f, and read as ``harp_timbre.py`` reads
the references: the even partials against their odd neighbours, the onset's roll-off, the
0.8-3 kHz share and the centroid over the first slices, against the same strings' TU Berlin,
RWC and VCSL notes.

Candidates (``CANDIDATES``): the model as it is; the position at 0.47 of L (the references'
upper / upper-middle / middle: 0.40-0.48, ``spectra.json`` "beta"); with the fingertip's end at
3 and 5 mm (``Pad.tip_radius_m``; the release pass's range 0-6 mm).

Renders: cache/harp/tone/<candidate>/{label}_{dyn}.npy (resumable). Out:
reports/strings/harp/timbre/candidates.json.

    python scripts/strings/harp_tone_candidates.py     (~20 s a note)
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")

import dataclasses  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

from tutti.core.common import REPO  # noqa: E402
from tutti.strings.harp import analysis as an  # noqa: E402
from tutti.strings.harp import coupled as hc  # noqa: E402
from tutti.strings.harp import finger as hf  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_reference_atlas as at  # noqa: E402
import harp_reference_render as rr  # noqa: E402
import harp_reference_reverse as rv  # noqa: E402
import harp_timbre as tb  # noqa: E402

CACHE = REPO / "cache" / "harp" / "tone"
OUT = REPO / "reports" / "strings" / "harp" / "timbre" / "candidates.json"
FS = 48_000.0
STRINGS = ("10", "17", "25")
CANDIDATES = {
    "model": (None, 1.0),
    "pos0.47": (0.47, 1.0),
    "pos0.47_tip3": (0.47, 3.0),
    "pos0.47_tip5": (0.47, 5.0),
}
REAL = {
    "f": (("tub_front", "ff"), ("rwc", "F"), ("vcsl", "f")),
    "p": (("tub_front", "pp"), ("rwc", "P"), ("vcsl", "mf")),
}


def render(label: str, dyn: str, position: float | None, tip_mm: float) -> np.ndarray:
    g = dataclasses.replace(hf.DYNAMICS[dyn], position=position)
    pad = hf.Pad(tip_radius_m=tip_mm * 1e-3)
    sec = min(rr.seconds_for(label), 3.0)
    perf = hc.perform([hc.FingerAt(rr.PRE_S, label, g, pad)], sec + rr.PRE_S)
    return hc.sound(perf).astype(np.float32)


def tone(note: dict) -> dict:
    out = {
        "even_odd_db": tb.even_odd(note),
        "roll_off_db_oct": tb.roll_off(note),
        "beta": note.get("beta"),
    }
    for k, sl in enumerate(tb.SLICES[:3]):
        r = tb.note_shares(note, k)
        if r is not None:
            out[f"mid_share {sl}"] = round(100 * r[3][1], 1)
            out[f"centroid {sl}"] = round(r[2])
    return {k: (round(v, 2) if isinstance(v, float) else v) for k, v in out.items()}


def main() -> None:
    res = {}
    for label in STRINGS:
        s = next(e for e in at.STRINGS if e["label"] == label)
        for dyn in ("p", "f"):
            row = {}
            for name, (pos, tip) in CANDIDATES.items():
                p = CACHE / name / f"{label}_{dyn}.npy"
                p.parent.mkdir(parents=True, exist_ok=True)
                if not p.is_file():
                    np.save(p, render(label, dyn, pos, tip))
                note = an.analyse(np.load(p).astype(float), FS, s["f_hz"]).to_dict()
                row[name] = tone(at.trim(note))
            for src, d in REAL[dyn]:
                for e in rv.load(src):
                    if e["dyn"] == d and e["string"] == label:
                        row[f"{src} {d}"] = tone(e["note"])
            res[f"{label} {dyn}"] = row
            print(f"\nstring {label} ({s['name']}) {dyn}")
            for k, v in row.items():
                print(
                    f"   {k:14s} e-o {v['even_odd_db']}  roll {v['roll_off_db_oct']}  "
                    f"beta {v['beta']}  mid% {v.get('mid_share 0-50 ms')} "
                    f"{v.get('mid_share 50-200 ms')}  cen {v.get('centroid 0-50 ms')} "
                    f"{v.get('centroid 50-200 ms')}"
                )
    OUT.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
