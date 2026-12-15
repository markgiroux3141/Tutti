"""How loud each instrument is beside the others: its sound power, set to a player's.

A room adds the instruments as they are, so their levels must be right against each other.
The instruments here were each fitted to recordings of their own (a spectrum's shape, a
dynamic's range), never to one scale across instruments: the cello's take came out 10-17 dB
over the violin's and the viola's at the same dynamic (reports/rooms/quartet/README.md).

So each instrument gets one gain, the same for every take of it: the gain that puts the sound
power of its two-octave scale at ff (data/scores/sketches/level_scales.ly, played by
scripts/rooms/strings_levels.py) on players' ff (`WEINZIERL_2018`'s `ff_av`). Its dynamics
under that point stay its own; the same scale at pp is held against the players' pp as a
check of the instrument's range, never corrected. The gains are in
config/rooms/source_levels.json.

The measures differ and that is accepted: the players' value is the mean over single notes
across the instrument's chromatic range, weighted by how often each pitch occurs in
Beethoven's symphonies; ours is the power of a two-octave scale from the lowest string. The
paper's own notes spread +-6 dB on a string instrument.

Sound power from a take's channels W, X, Y, Z (Pa at 1 m): the mean square pressure over the
sphere at 1 m is <W^2> + (<X^2> + <Y^2> + <Z^2>) / 3 (the cross terms average out over the
sphere), and L_W = L_p(1 m, the sphere's mean) + 10 log10(4 pi) = L_p + 11.0 dB.
"""

from __future__ import annotations

import json

import numpy as np

from tutti.core.common import REPO

P_REF = 20e-6
LEVELS = REPO / "config" / "rooms" / "source_levels.json"

SOURCE = (
    "Weinzierl, Lepa, Schultz, Detzner, von Coler and Behler, 'Sound power and timbre as cues "
    "for the dynamic strength of orchestral instruments', J. Acoust. Soc. Am. 144 (3), 2018, "
    "1347-1355, doi 10.1121/1.5053113, Table I (modern instruments)"
)
# Sound power level, dB re 1 pW, of single notes over each instrument's chromatic range at
# pp ("as soft as possible") and ff ("as loud as possible"), measured with 32 microphones
# on a sphere in an anechoic room (ISO 3745): (ff_max, pp_min, ff_av, pp_av). The first two
# are the loudest ff note and the softest pp note; the averages are over the notes, weighted
# by each pitch's share of the instrument's part in Beethoven's symphonies (None: the paper
# gives no average for the instrument). The strings are the ones with a gain today; the rest
# is here for the winds, the brass, the harp and the timpani when they come into the room.
WEINZIERL_2018 = {
    "violin": (95.0, 52.0, 91.0, 56.0),
    "viola": (97.0, 53.0, 93.0, 62.0),
    "cello": (97.0, 63.0, 93.0, 70.0),
    "bass": (100.0, 56.0, 96.0, 70.0),
    "flute": (105.0, 77.0, 101.0, 89.0),
    "oboe": (101.0, 80.0, 99.0, 84.0),
    "english_horn": (101.0, 79.0, None, None),
    "clarinet": (110.0, 53.0, 102.0, 69.0),
    "bass_clarinet": (102.0, 65.0, None, None),
    "bassoon": (104.0, 82.0, 101.0, 86.0),
    "contrabassoon": (98.0, 80.0, 94.0, 85.0),
    "horn": (114.0, 71.0, 112.0, 85.0),
    "trumpet": (112.0, 74.0, 107.0, 83.0),
    "trombone": (113.0, 68.0, 112.0, 82.0),
    "bass_trombone": (112.0, 72.0, None, None),
    "tuba": (122.0, 71.0, None, None),
    "harp": (91.0, 54.0, None, None),
    "timpani": (108.0, 58.0, None, None),
}
STRINGS = ("violin", "viola", "cello", "bass")
FF_LW_DB = {k: WEINZIERL_2018[k][2] for k in STRINGS}
PP_LW_DB = {k: WEINZIERL_2018[k][3] for k in STRINGS}


def sound_power_db(channels: np.ndarray) -> float:
    """L_W of channels (4, n) W, X, Y, Z, (9, n) W-Z, V, T, R, S, U or (n,) the same every way,
    Pa at 1 m, over the whole of what is given, dB re 1 pW: the mean square over the sphere,
    each channel's own times its function's (1, 1 / 3 for X-Z, 1 / 5 for V-U; the functions
    are orthogonal, docs/rooms/SECOND_ORDER_PLAN.md "The convention")."""
    ch = np.atleast_2d(np.asarray(channels, float))
    if len(ch) not in (1, 4, 9):
        raise ValueError(f"sound power: 1, 4 or 9 channels, not {len(ch)}")
    ms = np.mean(ch[0] ** 2) + (np.mean(ch[1:4] ** 2, axis=1).sum() / 3 if len(ch) > 1 else 0.0)
    if len(ch) == 9:
        ms += np.mean(ch[4:] ** 2, axis=1).sum() / 5
    return float(10 * np.log10(max(ms, 1e-30) / P_REF**2) + 10 * np.log10(4 * np.pi))


def gains_db() -> dict[str, float]:
    """Each instrument's gain (config/rooms/source_levels.json)."""
    data = json.loads(LEVELS.read_text(encoding="utf-8"))
    return {k: float(v["gain_db"]) for k, v in data["instruments"].items()}


def gain(instrument: str) -> float:
    """The factor on an instrument's takes that puts it at a player's level."""
    g = gains_db()
    if instrument not in g:
        raise ValueError(f"no level for {instrument!r} in {LEVELS.name}: one of {sorted(g)}")
    return float(10.0 ** (g[instrument] / 20.0))
