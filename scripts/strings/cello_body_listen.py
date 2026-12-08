"""The body and its radiation, session 7's second half (docs/strings/CELLO_PLAN.md "The body and its
radiation, session 7"): raw before / after for the ear, no curve.

    1_before_raw    session 7's bowing commit (2cc3f03): the body from the sources' peaks, the
                    radiation fitted to Iowa (reports/strings/cello/bowing/<take>_1_raw.wav)
    2_after_raw     84716fc: the body fitted to Wofford 2018's two measured cellos, the radiation's
                    top and A0 fitted to the Philharmonia cello (Iowa, URMP held out), the C's
                    gentler attack; the statistical modes' draw 1 (heard: "a little muffled")
    3_approved      the reference the user approved: the before take through the fixed curve
                    (reports/strings/cello/bowing/<take>_2_curve.wav)
    4_draw10_raw    now: as 2 on the statistical modes' draw 10 (no hole at 2 kHz), retuned, the
                    radiation refitted

-20 LUFS, 48 kHz, dry, seed 7. The takes come from ``fable_cello_onsets.py v0 --take <take>
--conds defaults --wav defaults --seeds 7 --redo``; 2 is kept as written when it was current.

    PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_body_listen.py
-> reports/strings/cello/body/listen/<take>_{1_before_raw,3_approved,4_draw10_raw}.wav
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
        shutil.copyfile(BOWING / f"{name}_1_raw.wav", OUT / f"{name}_1_before_raw.wav")
        shutil.copyfile(BOWING / f"{name}_2_curve.wav", OUT / f"{name}_3_approved.wav")
        li.write(f"{name}_4_draw10_raw", np.load(CACHE / f"{take}.npy").astype(float))
        print(name)


if __name__ == "__main__":
    main()
