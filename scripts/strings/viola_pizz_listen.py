"""VA6's listening set: the Philharmonia violist's single plucks strung into a line (each from its
onset, ``SPACING_S`` apart) beside the model plucking the same pitches at the same spacing and
dynamic (the player's own string choice), -20 LUFS, dry, seed 7.

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe \
        scripts/strings/viola_pizz_listen.py [--set NAME=VALUE ...] [--pluck NAME=VALUE ...]
        [--label NAME] [--out listen|ab] [--no-real]

-> reports/strings/viola/articulations/pizz/<out>/{model,real}_notes_{p,ff}[_LABEL].wav
"""

from __future__ import annotations

import argparse
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
for p in (ROOT, Path(__file__).resolve().parent):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

OUT = ROOT / "reports" / "strings" / "viola" / "articulations" / "pizz"
# his plucks present at both dynamics, low to high over the four strings
NOTES = ["C3", "G3", "C4", "F4", "G4", "D5", "E5", "C6"]
SPACING_S = 0.9
DYNS = {"p": ("piano", 0.3), "ff": ("fortissimo", 0.9)}
FS = 48000


def _render(job: tuple) -> tuple[str, np.ndarray]:
    dyn, sets, pluck = job
    from viola_pizz import _setup

    _setup(sets, pluck)
    from tutti.strings.viola import viola as va
    from tutti.strings.violin import score
    from tutti.woodwind.air import Event

    t0 = 0.3
    ev = []
    for k, n in enumerate(NOTES):
        a = t0 + k * SPACING_S
        ev += [
            Event(a, score.midi(n), True, DYNS[dyn][1]),
            Event(a + SPACING_S * 0.97, score.midi(n), False),
        ]
    dur = t0 + len(NOTES) * SPACING_S + 0.6
    ctl = va.perform(ev, dur, seed=7, pizz=[(0.0, dur + 1.0)])
    out = va.simulate(ctl)
    return dyn, va.to_wav(out["radiated"], FS).astype(float)


def real(dyn: str) -> np.ndarray:
    from scipy import signal

    from tutti.strings.violin import philharmonia as ph

    name = DYNS[dyn][0]
    by_note = {s.note: s for s in ph.samples("pizz-normal", name, instrument="viola")}
    t0 = 0.3
    y = np.zeros(int((t0 + len(NOTES) * SPACING_S + 0.6) * FS))
    for k, n in enumerate(NOTES):
        x, fs = ph.load(by_note[n])
        x = x - x.mean()
        if int(fs) != FS:
            x = signal.resample_poly(x, FS, int(fs))
        h = int(0.01 * FS)
        e = np.convolve(x * x, np.ones(h) / h, "same")
        on = max(int(np.argmax(e > e.max() * 0.01)) - int(0.005 * FS), 0)
        seg = x[on : on + int(SPACING_S * FS)]
        seg = seg * np.r_[np.ones(seg.size - int(0.02 * FS)), np.linspace(1, 0, int(0.02 * FS))]
        a = int((t0 + k * SPACING_S) * FS)
        y[a : a + seg.size] += seg
    return y


def main() -> None:
    import fable_cello_listen as li

    ap = argparse.ArgumentParser()
    ap.add_argument("--set", nargs="*", default=[])
    ap.add_argument("--pluck", nargs="*", default=[])
    ap.add_argument("--label", default="")
    ap.add_argument("--out", default="listen")
    ap.add_argument("--no-real", action="store_true")
    a = ap.parse_args()
    li.OUT = OUT / a.out
    li.OUT.mkdir(parents=True, exist_ok=True)
    suffix = f"_{a.label}" if a.label else ""
    with ProcessPoolExecutor(2) as ex:
        for dyn, y in ex.map(_render, [(d, a.set, a.pluck) for d in DYNS]):
            li.write(f"model_notes_{dyn}{suffix}", y)
    if not a.no_real:
        for dyn in DYNS:
            li.write(f"real_notes_{dyn}", real(dyn))


if __name__ == "__main__":
    main()
