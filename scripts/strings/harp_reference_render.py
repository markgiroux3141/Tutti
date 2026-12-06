"""The model's notes for the reference analysis (docs/strings/HARP_REFERENCE_ANALYSIS_HANDOFF.md):
every string at p / mf / f, one finger pluck each, the sound at the listening microphone (Pa,
anechoic, 2.1 m in front), saved per note as float32 under cache/harp/reference/model/ (resumable:
a note already there is skipped).

    python scripts/strings/harp_reference_render.py [strings...]     (~35 s a note on an idle
    machine; 141 notes ~80 min)
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")

import sys  # noqa: E402
import time  # noqa: E402

import numpy as np  # noqa: E402

from tutti.core.common import REPO  # noqa: E402
from tutti.strings.harp import coupled as hc  # noqa: E402
from tutti.strings.harp import finger as hf  # noqa: E402

OUT = REPO / "cache" / "harp" / "reference" / "model"
PRE_S = 0.05


def seconds_for(label: str) -> float:
    """Long enough for the decay maps: 7 s in the bass (strings 30-45), 5 s in the middle, 4 s at
    the top."""
    i = int(label)
    return 7.0 if i >= 30 else (5.0 if i >= 12 else 4.0)


def path(label: str, dyn: str):
    return OUT / f"{label}_{dyn}.npy"


def render(label: str, dyn: str) -> np.ndarray:
    sec = seconds_for(label)
    perf = hc.perform([hc.FingerAt(PRE_S, label, hf.DYNAMICS[dyn])], sec + PRE_S)
    return hc.sound(perf).astype(np.float32)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    labels = sys.argv[1:] or hc.labels()
    for label in labels:
        for dyn in ("p", "mf", "f"):
            p = path(label, dyn)
            if p.is_file():
                continue
            t0 = time.time()
            y = render(label, dyn)
            np.save(p, y)
            print(
                f"{label} {dyn}: {time.time() - t0:.0f} s, peak {np.abs(y).max():.3g} Pa",
                flush=True,
            )


if __name__ == "__main__":
    main()
