"""The medium and the measured surfaces the room engine shares: the speed of sound, the
octave bands, the tabulated absorption coefficients and the air's own absorption
(VST Experiments' varimu/separation/room.py, the part the rooms use).
"""

from __future__ import annotations

import numpy as np

SPEED_OF_SOUND_M_S = 343.2  # dry air at 20 C
BANDS_HZ = np.array([125.0, 250.0, 500.0, 1000.0, 2000.0, 4000.0, 8000.0])

ABSORPTION_SOURCE = (
    "provisional: model knowledge (typical random-incidence absorption coefficients, "
    "as tabulated in Everest and Pohlmann, Master Handbook of Acoustics; 8 kHz = 4 kHz's)"
)
# Absorption coefficients alpha per octave band (125 Hz-8 kHz).
MATERIALS: dict[str, tuple[float, ...]] = {
    "gypsum_on_studs": (0.29, 0.10, 0.05, 0.04, 0.07, 0.09, 0.09),
    "wood_floor": (0.15, 0.11, 0.10, 0.07, 0.06, 0.07, 0.07),
    "plaster": (0.013, 0.015, 0.02, 0.03, 0.04, 0.05, 0.05),
    "carpet_on_pad": (0.08, 0.24, 0.57, 0.69, 0.71, 0.73, 0.73),
    "heavy_drapes": (0.14, 0.35, 0.55, 0.72, 0.70, 0.65, 0.65),
    "acoustic_tile": (0.50, 0.70, 0.60, 0.70, 0.70, 0.50, 0.50),
    # A furnished room's walls: gypsum with shelves, a sofa, curtains over part of it.
    "furnished_wall": (0.25, 0.20, 0.20, 0.25, 0.30, 0.30, 0.30),
}
FURNISHED_SOURCE = (
    "provisional: model knowledge (gypsum walls with furniture and some curtains, averaged)"
)


def air_absorption_db_per_m(
    f_hz: np.ndarray, temp_c: float = 20.0, rh_percent: float = 50.0
) -> np.ndarray:
    """Pure-tone atmospheric attenuation at sea level (ISO 9613-1:1993, equations 1-5)."""
    f = np.asarray(f_hz, float)
    t, t0, t01 = temp_c + 273.15, 293.15, 273.16
    psat_rel = 10 ** (-6.8346 * (t01 / t) ** 1.261 + 4.6151)
    h = rh_percent * psat_rel
    fr_o = 24 + 4.04e4 * h * (0.02 + h) / (0.391 + h)
    fr_n = (t / t0) ** -0.5 * (9 + 280 * h * np.exp(-4.170 * ((t / t0) ** (-1 / 3) - 1)))
    return (
        8.686
        * f**2
        * (
            1.84e-11 * (t / t0) ** 0.5
            + (t / t0) ** -2.5
            * (
                0.01275 * np.exp(-2239.1 / t) / (fr_o + f**2 / fr_o)
                + 0.1068 * np.exp(-3352.0 / t) / (fr_n + f**2 / fr_n)
            )
        )
    )
