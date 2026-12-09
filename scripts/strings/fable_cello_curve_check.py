"""Is the fixed curve the cello's, or Iowa's? (docs/fable/CELLO_TONE_FABLE.md "The curve against a
second cello".) The third-octave curve fitted to Iowa's 53 mf notes (fable_cello_source.py,
``<variant>_eq.json``) is applied to the model's cached notes (fable_cello_probe's nine) and each
note's third-octave balance is compared with the Philharmonia's same note (another cello, another
room and microphone), which the fit never saw. No renders.

    PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/fable_cello_curve_check.py --phil DIR

``DIR``: the Philharmonia's cello notes as WAVs, <note>_<forte|mezzo-piano>.wav (decoded from
cache/sources/bowed_strings/cello's zip; arco-normal, the 1 s takes).
The distance: the rms over the third-octave bands 200 Hz-8 kHz that hold a harmonic of the level
differences, each note's mean removed (as fable_cello_source's per-note figure).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
CACHE = ROOT / "cache" / "strings" / "cello" / "fable"
# the Philharmonia's note -> the model's cached notes (string, midi) and Iowa's
NOTES = {"C2": [(0, 36)], "A2": [(0, 45)], "G2": [(1, 43)], "E3": [(1, 52)], "D3": [(2, 50)],
         "A3": [(2, 57), (3, 57)], "B3": [(2, 59)], "E4": [(3, 64)]}  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phil", required=True)
    ap.add_argument("--variants", nargs="+", default=["v0", "v2"])
    a = ap.parse_args()
    import cello_tone as ct
    import fable_cello_ear as ear
    import fable_cello_listen as li
    import fable_cello_source as so

    from tutti.strings.violin import cello_reference as cr

    fc = ct.BANDS_HZ
    use = (fc > 60) & (fc < 9000)
    held = cr.held_notes("mf")

    def bands(x: np.ndarray, fs: float) -> np.ndarray:
        x = ear.steady(np.asarray(x, dtype=float), fs)
        f, p = signal.welch(x - x.mean(), fs, nperseg=min(1 << 13, x.size))
        return ct._bands(f, p)

    def dist(b1: np.ndarray, b2: np.ndarray, sel: np.ndarray) -> float:
        return float(np.std(10 * np.log10(b1[sel] / b2[sel])))

    rows = {
        v: {"model_phil": [], "curve_phil": [], "model_iowa": [], "curve_iowa": []}
        for v in a.variants
    }
    real = []
    for note, places in NOTES.items():
        for s, m in places:
            f0 = 440 * 2 ** ((m - 69) / 12)
            sel = so._valid(fc, f0) & (fc >= 200) & (fc < 8000)
            bi = bands(held[(s, m)], 44100.0)
            phil = []
            for dyn in ("forte", "mezzo-piano"):
                p = Path(a.phil) / f"{note}_{dyn}.wav"
                if p.exists():
                    x, fs = sf.read(p)
                    phil.append(bands(x if x.ndim == 1 else x.mean(axis=1), float(fs)))
            real += [dist(bp, bi, sel) for bp in phil]
            for v in a.variants:
                c = json.loads((CACHE / f"{v}_eq.json").read_text(encoding="utf-8"))
                x = np.load(CACHE / f"{v}_{'CGDA'[s]}{m}.npy").astype(float)
                xc = li.eq(x, np.asarray(c["hz"])[use], np.asarray(c["db"])[use])
                bm, bc = bands(x, 48000.0), bands(xc, 48000.0)
                rows[v]["model_iowa"].append(dist(bm, bi, sel))
                rows[v]["curve_iowa"].append(dist(bc, bi, sel))
                rows[v]["model_phil"] += [dist(bm, bp, sel) for bp in phil]
                rows[v]["curve_phil"] += [dist(bc, bp, sel) for bp in phil]
    print(
        f"the Philharmonia's cello against Iowa's, {len(real)} pairs: "
        f"median {np.median(real):.1f} dB, range {min(real):.1f}-{max(real):.1f}"
    )
    for v in a.variants:
        shown = {}
        for k, x in rows[v].items():
            shown[k] = f"median {np.median(x):.1f}"
            if k.startswith("model"):
                curve = rows[v][k.replace("model", "curve")]
                better = sum(c < m for c, m in zip(curve, x, strict=True))
                shown[k] += f" (n {len(x)}; better on {better})"
        print(v, shown)


if __name__ == "__main__":
    main()
