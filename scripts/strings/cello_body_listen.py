"""The body and its radiation, session 7's second half (docs/strings/CELLO_PLAN.md "The body and its
radiation"): the raw default for the ear, no curve.

    3_approved      the earlier reference the user approved: session 7's bowing through the fixed
                    curve (reports/strings/cello/bowing/<take>_2_curve.wav), kept as the record
    4_draw10_raw    the default (heard 2026-12-08: "sounds amazing"): the body fitted to Wofford
                    2018's two measured cellos, the radiation fitted to the Philharmonia cello
                    (Iowa, URMP held out), the C's gentler attack, the statistical modes' draw 10

The superseded raws (1_before, the Iowa-fitted radiation; 2_after, draw 1) are deleted.
-20 LUFS, 48 kHz, dry, seed 7. The takes come from ``fable_cello_onsets.py v0 --take <take>
--conds defaults --wav defaults --seeds 7 --redo``.

    PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_body_listen.py
-> reports/strings/cello/body/listen/<take>_{3_approved,4_draw10_raw}.wav
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
CACHE = ROOT / "cache" / "strings" / "cello" / "fable"
BOWING = ROOT / "reports" / "strings" / "cello" / "bowing"
OUT = ROOT / "reports" / "strings" / "cello" / "body" / "listen"
TAKES = {
    "bach": "bach_v0_defaults",
    "scale_c": "scale_c_v0_defaults",
    "legato_tenor": "legato_tenor_v0_defaults",
    "open_strings": "open_strings_v0_defaults",
    "swell_g2": "dynamics_g2_v0_defaults",
}


def main() -> None:
    import fable_cello_listen as li

    li.OUT = OUT
    OUT.mkdir(parents=True, exist_ok=True)
    for name, take in TAKES.items():
        shutil.copyfile(BOWING / f"{name}_2_curve.wav", OUT / f"{name}_3_approved.wav")
        li.write(f"{name}_4_draw10_raw", np.load(CACHE / f"{take}.npy").astype(float))
        print(name)


if __name__ == "__main__":
    main()
