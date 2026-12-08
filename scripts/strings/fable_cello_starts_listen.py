"""The Bach's note starts for the ear (docs/fable/CELLO_TONE_FABLE.md "The notes' starts"): the
takes fable_cello_onsets.py kept (``--wav``), each through its body's fixed curve
(fable_cello_source.py), so that the balance is out of the way and the starts are what differs.
-20 LUFS, 48 kHz, dry, seed 7.

    PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/fable_cello_starts_listen.py

-> reports/strings/cello/fable/bach_starts_<n>_<what>.wav
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
CACHE = ROOT / "cache" / "strings" / "cello" / "fable"
# file -> (the take's cache name, the curve's body)
TAKES = {
    "bach_starts_1_now": ("bach_v0_now", "v0"),
    "bach_starts_2_bow72": ("bach_v0_both", "v0"),
    "bach_starts_3_body_bow72": ("bach_v2_both", "v2"),
    "bach_starts_4_body_w18force": ("bach_v2_w18f", "v2"),
    "bach_starts_5_body_w18force_s08": ("bach_v2_w03_s08_w18f", "v2"),
    # inside the range the user picked on one string (1.0-1.7 N; the default law; 72 mm):
    # G 1.4, D 1.2, A 1.1 N, then the bow change's acceleration 7.6 (now) / 2 / 1 m/s^2
    "bach_range_1_force_in_range": ("bach_v2_in13", "v2"),
    "bach_range_2_gentle_change_2": ("bach_v2_in13_chg2", "v2"),
    "bach_range_3_gentle_change_1": ("bach_v2_in13_chg1", "v2"),
    # G 1.6, D 1.35, A 1.25 N, the change at 2 m/s^2
    "bach_range_4_more_force_change_2": ("bach_v2_in15_chg2", "v2"),
    # the bow not slowed at crossings (``CROSS_SPEED`` 1: 28 cm/s throughout), after the user
    # heard the first bar so as the best: bach_range_1's forces; with the change at 2 m/s^2;
    # with G 1.1, D 0.9, A 0.8 N
    "bach_fullspeed_1_in_range": ("bach_v2_in13_cross1", "v2"),
    "bach_fullspeed_2_gentle_change_2": ("bach_v2_in13_cross1_chg2", "v2"),
    "bach_fullspeed_3_less_force": ("bach_v2_in10_cross1", "v2"),
    # which part does it: the default body with fullspeed_1's bowing; the defaults with only
    # the bow not slowed
    "bach_fullspeed_4_default_body": ("bach_v0_in13_cross1", "v0"),
    "bach_fullspeed_5_defaults_only_not_slowed": ("bach_v0_now_cross1", "v0"),
    # fullspeed_4 (the user: "sounds good to me") with the rosin's grain left at the default x 0.25
    "bach_fullspeed_6_default_body_low_rosin": ("bach_v0_p1_in13_cross1", "v0"),
}
# the other phrases of cello_listen on the default body: the defaults' bowing, the cellist's
# (fullspeed_6's: the grain x 0.25), and the cellist's with the grain x 1 (fullspeed_4's)
for _take in ("open_strings", "scale_c", "legato_tenor", "dynamics_g2"):
    TAKES[f"bowing_{_take}_1_now"] = (f"{_take}_v0_now", "v0")
    TAKES[f"bowing_{_take}_2_cellist"] = (f"{_take}_v0_p1_in13_cross1", "v0")
    TAKES[f"bowing_{_take}_3_cellist_rosin1"] = (f"{_take}_v0_in13_cross1", "v0")


def main() -> None:
    import cello_tone as ct
    import fable_cello_listen as li

    fc = ct.BANDS_HZ
    use = (fc > 60) & (fc < 9000)
    for name, (take, body) in TAKES.items():
        c = json.loads((CACHE / f"{body}_eq.json").read_text(encoding="utf-8"))
        x = np.load(CACHE / f"{take}.npy").astype(float)
        li.write(name, li.eq(x, np.asarray(c["hz"])[use], np.asarray(c["db"])[use]))
        print(name)


if __name__ == "__main__":
    main()
