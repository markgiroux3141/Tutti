"""Session 7's listening set (docs/strings/CELLO_PLAN.md "The cellist's bowing"): the phrases of
``cello_listen.takes()`` on the cello's defaults (the cellist's bowing, adopted from
docs/fable/HANDOFF_CELLO_BOWING_ADOPT.md), each raw and through the fixed third-octave curve the
approved take was heard through (``fable_cello_source.py``'s ``v0_eq.json``: a preview of the
radiation's refit, option B). -20 LUFS, 48 kHz, dry, seed 7. The takes come from
``fable_cello_onsets.py v0 --take <take> --conds defaults --wav defaults --seeds 7``.

    PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_bowing_listen.py

-> reports/strings/cello/bowing/<take>_{1_raw,2_curve}.wav
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
CACHE = ROOT / "cache" / "strings" / "cello" / "fable"
OUT = ROOT / "reports" / "strings" / "cello" / "bowing"
TAKES = {
    "bach": "bach_v0_defaults",
    "scale_c": "scale_c_v0_defaults",
    "legato_tenor": "legato_tenor_v0_defaults",
    "open_strings": "open_strings_v0_defaults",
    "swell_g2": "dynamics_g2_v0_defaults",
}


def main() -> None:
    import cello_tone as ct
    import fable_cello_listen as li

    li.OUT = OUT
    OUT.mkdir(parents=True, exist_ok=True)
    fc = ct.BANDS_HZ
    use = (fc > 60) & (fc < 9000)
    c = json.loads((CACHE / "v0_eq.json").read_text(encoding="utf-8"))
    for name, take in TAKES.items():
        x = np.load(CACHE / f"{take}.npy").astype(float)
        li.write(f"{name}_1_raw", x)
        li.write(f"{name}_2_curve", li.eq(x, np.asarray(c["hz"])[use], np.asarray(c["db"])[use]))
        print(name)


if __name__ == "__main__":
    main()
