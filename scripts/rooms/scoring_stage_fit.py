"""The scoring stage's walls, solved from a published reverberation time.

The room (config/rooms/scoring_stage.yaml) is Abbey Road Studio One's box: 28.2 x 16.1 x
12.2 m with a mid-frequency reverberation time of about 2.2 s, "rising slightly at the lower
frequencies and remaining fairly constant at high frequencies" ("Acoustics of Recording
Studios", Acoustics Today, April 2013, web: https://acousticstoday.org/issues/2013AT/Apr2013/
files/basic-html/page12.html and page13.html; the article's volume is 6,172 m^3, the box's
5,539 m^3: the real room is not a plain box).

What its surfaces are made of is not published per band, so one material is solved: with a
wood floor and a plaster ceiling (tutti.rooms.air.MATERIALS), the walls' absorption per octave
band that puts Eyring's reverberation time with air (Shoebox.rt60_s) on `TARGET_S`. The
target's 500 Hz - 2 kHz is the published figure; its ends are a reading of the article's words
(provisional). The result is `tutti.rooms.materials.TABULATED["scoring_stage_wall"]`
(design: fitted); this script prints it and the room's reverberation time with it.

    uv run python scripts/rooms/scoring_stage_fit.py
"""

from __future__ import annotations

import numpy as np

from tutti.rooms import presets
from tutti.rooms.air import BANDS_HZ, MATERIALS, SPEED_OF_SOUND_M_S, air_absorption_db_per_m
from tutti.rooms.scene import room_from

DIMS_M = (28.2, 16.1, 12.2)
FLOOR, CEILING = "wood_floor", "plaster"
# seconds per octave band 125 Hz .. 8 kHz. 500 Hz - 2 kHz: the published 2.2 s. 125 / 250 Hz:
# provisional: "rising slightly" read as + 15 % / + 7 %. 4 kHz: provisional: "fairly constant"
# read as the air's own share of the fall (surfaces as at 2 kHz). 8 kHz: the walls as at 4 kHz
# (the air alone holds the room under ~1.2 s there).
TARGET_S = (2.53, 2.35, 2.2, 2.2, 2.2, None, None)
# 63 Hz, for the nine bands (tutti.rooms.field; `materials.WIDE`): provisional: "rising
# slightly" read as + 25 %, the floor and the ceiling as at 125 Hz.
TARGET_63_S = 2.75


def wall(target_s: float, f_hz: float, rest_alpha: float) -> float:
    """The walls' absorption that puts Eyring's time on the target at one band, the floor's
    and the ceiling's absorption summing to `rest_alpha`."""
    lx, ly, lz = DIMS_M
    s_floor, s_walls = lx * ly, 2 * (lx + ly) * lz
    s, v = 2 * s_floor + s_walls, lx * ly * lz
    m = float(air_absorption_db_per_m(np.array([f_hz]))[0]) / (10 * np.log10(np.e))
    loss = 24 * np.log(10) * v / (SPEED_OF_SOUND_M_S * target_s) - 4 * m * v
    mean = 1 - np.exp(-loss / s)
    return (mean * s - s_floor * rest_alpha) / s_walls


def walls() -> np.ndarray:
    out = []
    for b, t in enumerate(TARGET_S):
        if t is None:
            out.append(out[-1])
            continue
        out.append(wall(t, float(BANDS_HZ[b]), MATERIALS[FLOOR][b] + MATERIALS[CEILING][b]))
    return np.array(out)


def main() -> None:
    from tutti.rooms import field

    a = walls()
    print("bands, Hz:        ", *(f"{f:>6.0f}" for f in BANDS_HZ))
    print("walls, solved:    ", *(f"{x:>6.3f}" for x in a))
    room = room_from(presets.room("scoring_stage"))
    print("the preset's RT, s:", *(f"{t:>6.2f}" for t in room.rt60_s()))
    print("the target, s:    ", *(f"{'' if t is None else t:>6}" for t in TARGET_S))
    a63 = wall(TARGET_63_S, 63.0, MATERIALS[FLOOR][0] + MATERIALS[CEILING][0])
    print(f"walls at 63 Hz, solved for {TARGET_63_S} s: {a63:.3f}")
    # what the room does with walls that scatter (the traced field), against Eyring's
    src = np.array([9.0, 8.05, 1.1])
    for bands in (BANDS_HZ, field.WIDE_BANDS_HZ):
        print("bands, Hz:        ", *(f"{f:>6.0f}" for f in bands))
        print("Eyring, s:        ", *(f"{t:>6.2f}" for t in field.eyring_s(room, bands)))
        rt = field.rt60_s(room, src, bands_hz=bands, scatter=True, n_rays=100_000)
        print("traced, s:        ", *(f"{t:>6.2f}" for t in rt))


if __name__ == "__main__":
    main()
