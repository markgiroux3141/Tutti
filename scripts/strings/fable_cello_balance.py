"""Each note's spectral balance: the model against Iowa, and two real cellos against each other
(docs/fable/CELLO_TONE_FABLE.md "The ear and the measure").

A note's balance is its octave bands' shares of its 60 Hz-16 kHz energy (fable_cello_ear's
``lev_<band>``). Printed per note: Iowa's mf (and its pp / ff, the real cello's own range over
dynamics), the Philharmonia cello's forte / mezzo-piano (another cello, player, room and
microphone; mp3s decoded to WAV in a folder given by --phil, named <note>_<dynamic>.wav), and
the probe variants' renders (cache/strings/cello/fable/<variant>_<S><midi>.npy). Then the rms
difference from Iowa's mf over the bands 60 Hz-8 kHz.

    PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/fable_cello_balance.py \
        [--phil DIR] [--variants v0 v2]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
CACHE = ROOT / "cache" / "strings" / "cello" / "fable"
NOTES = {"C2": (0, 36), "A2": (0, 45), "G2": (1, 43), "E3": (1, 52), "D3": (2, 50), "A3": (2, 57),
         "B3": (2, 59), "A3a": (3, 57), "E4": (3, 64)}  # fmt: skip
LOS = (60, 200, 500, 1000, 2000, 4000)


def main() -> None:
    import fable_cello_ear as ear

    from tutti.strings.violin import cello_reference as cr

    ap = argparse.ArgumentParser()
    ap.add_argument("--phil", default="")
    ap.add_argument("--variants", nargs="*", default=["v0"])
    a = ap.parse_args()
    held = {d: cr.held_notes(d) for d in ("pp", "mf", "ff")}
    diffs: dict[str, list] = {}
    print(
        f"{'note':5s}{'source':18s}"
        + "".join(f"{lo:>8d}" for lo in (*LOS, 8000))
        + "   rms re Iowa mf"
    )
    for name, (s, m) in NOTES.items():
        f0 = 440 * 2 ** ((m - 69) / 12)
        rows = []
        for d in ("mf", "pp", "ff"):
            if (s, m) in held[d]:
                rows.append((f"Iowa {d}", ear.measure(held[d][(s, m)], 44100.0, f0)))
        if a.phil:
            for d in ("forte", "mezzo-piano"):
                p = Path(a.phil) / f"{name[:2]}_{d}.wav"
                if p.exists():
                    x, fs = sf.read(p)
                    rows.append((f"Philharmonia {d[:6]}", ear.measure(x, fs, f0)))
        for v in a.variants:
            p = CACHE / f"{v}_{'CGDA'[s]}{m}.npy"
            if p.exists():
                rows.append((f"model {v}", ear.measure(np.load(p), 48000.0, f0)))
        ref = rows[0][1]
        for label, r in rows:
            lev = [r.get(f"lev_{lo}", np.nan) for lo in (*LOS, 8000)]
            d = np.array([r.get(f"lev_{lo}", np.nan) - ref.get(f"lev_{lo}", np.nan) for lo in LOS])
            d = d[np.isfinite(d)]
            rms = float(np.sqrt(np.mean(d**2)))
            hi = (
                r.get("lev_2000", np.nan) - ref.get("lev_2000", np.nan),
                r.get("lev_4000", np.nan) - ref.get("lev_4000", np.nan),
            )
            if label != "Iowa mf":
                diffs.setdefault(label, []).append((rms, *hi))
            print(f"{name:5s}{label:18s}" + "".join(f"{v:8.1f}" for v in lev) + f"   {rms:5.1f}")
        print()
    print("over the notes: median rms re Iowa mf; median difference at 2-4 kHz, 4-8 kHz")
    for label, v in diffs.items():
        v = np.array(v)
        print(
            f"  {label:18s} n {len(v)}: {np.median(v[:, 0]):5.1f} dB; "
            f"{np.median(v[:, 1]):+5.1f}, {np.median(v[:, 2]):+5.1f} dB"
        )


if __name__ == "__main__":
    main()
