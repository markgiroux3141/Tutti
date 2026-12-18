"""The trombone's bench: the instrument as it is played (the bore, the slide, the lips, the
breath), a held note and a line (docs/brass/TROMBONE_PLAN.md).

Beside ``horn_lab`` and ``trumpet_lab`` (not edited: their caches are keyed on their bytes). The
loop is ``trombone_slide.simulate`` (the slide's extension per sample); the bell is
``horn_bell``'s boundary elements on the trombone's measured bell, with no hand.
"""

from __future__ import annotations

import math
import os
from dataclasses import replace

import numpy as np

from tutti.brass import brass, horn_lab, lips, trumpet_lab
from tutti.brass import horn_radiation as hr
from tutti.brass import trombone as tb
from tutti.brass import trombone_slide as ts
from tutti.brass.brass import FS_SIM, hz

# The lips, by name (TROMBONE_PLAN.md "The lips"). The door lip's own values were largely
# measured on trombonists (trumpet_lab.LIP_DOOR's docstring: Newton, Campbell & Gilbert 2008's
# resonances, Bromage 2007's trombone F4 opening, Boutin et al. 2015's closed share), so the
# trumpet's and the horn's lips are where the trombone starts:
# - "trumpet": ``trumpet_lab.LIP_WIDE`` (the trumpet's wider door);
# - "horn": the horn's own (the lip channel 3.5 mm, ``horn_lab.LIPS["horn"]``);
# - "wide": the horn's low-register lip (the opening as wide as the horn's rim, 17.5 mm, half
#   the mass), which took the horn's low end to two hornists' (HORN_PLAN.md "The notes under
#   E2");
# - further lips of the trombone's own are added by its sweep (scripts/brass/trombone_lips.py).
LIPS: dict[str, lips.Lip] = {
    "trumpet": trumpet_lab.LIP_WIDE,
    "horn": horn_lab.LIPS["horn"],
    "wide": horn_lab.LIPS["wide"],
    # the opening as wide as the trombone mouthpiece's rim (25.4 mm, trombone.MOUTHPIECE_MM),
    # half the horn lip's mass, as "wide" on the horn (design: the horn's rule carried over)
    "rim": replace(horn_lab.LIPS["horn"], width_m=25e-3, mu_hz=0.5 * trumpet_lab.LIP_WIDE.mu_hz),
    # the horn's lip with the opening as wide as trombonists' (Boutin et al. 2015, JASA 137(3):
    # the aperture's width over its height 1.1-1.5 cm on B flat 2, 1.1-1.3 cm on F4, measured
    # through a side window on the cup; 13 mm the middle), the mass the horn lip's
    "trombone": replace(horn_lab.LIPS["horn"], width_m=13e-3),
    # the pedals' lips (TROMBONE_PLAN.md "The pedals"): the rim's width, a quarter of the horn
    # lip's mass (design: optimized on the pedal probe, scripts/brass/trombone_ends.py; no
    # measurement of a pedal embouchure found). With the trombone's or the rim's mass the pedal
    # plays 30-300 c flat or not at all; at half the horn lip's it speaks an octave down (the
    # lips at half the note: a 29 Hz period, the reading fooled by its strong 58 Hz line).
    "pedal": replace(
        horn_lab.LIPS["horn"], width_m=25e-3, mu_hz=0.25 * horn_lab.LIPS["horn"].mu_hz
    ),
}
LIP_DEFAULT = "trombone"
LIP_NAME = os.environ.get("TUTTI_TROMBONE_LIP") or LIP_DEFAULT
LIP = LIPS[LIP_NAME]

# The tuning slide a player sets (design: optimized on played pitch, trombone_notes.py slide).
TUNING_M = {"trumpet": 0.0, "horn": 0.0, "wide": 0.0, "rim": 0.0, "trombone": 0.0, "pedal": 0.0}
GEO = tb.Geometry(tuning_m=TUNING_M.get(LIP_NAME, 0.0))

# Listening points (distance m, degrees off the bell's axis). The trombone's bell faces the
# listener, as the trumpet's: the trumpet is heard 45 degrees off its axis (radiation.POINTS
# "off_45"; the user's ear). "power": the sound power as one signal (horn_radiation's).
POINT = "off_45"


def use_lip(name: str | None) -> None:
    """The lips (and their tuning slide) for this process and the pools it starts."""
    global GEO, LIP, LIP_NAME
    name = name or LIP_DEFAULT
    if name not in LIPS:
        raise KeyError(f"no trombone lip {name!r}: {sorted(LIPS)}")
    os.environ["TUTTI_TROMBONE_LIP"] = name
    LIP_NAME, LIP = name, LIPS[name]
    GEO = tb.Geometry(tuning_m=TUNING_M.get(name, 0.0))


def rad_for(geo: tb.Geometry | None = None, point: str | None = None) -> hr.HornRadiation:
    """The bell's radiation (no hand). The bell's body is cut from the bore's last 1.6 m, which
    the slide does not reach: one solution for every extension and tuning slide."""
    return hr.HornRadiation(point=point or POINT, profile=(geo or GEO).profile(0.0), hand=None)


def ready(geo: tb.Geometry | None = None, point: str | None = None,
          workers: int = 4) -> ts.Prepared:  # fmt: skip
    geo = geo or GEO
    return ts.prepare(geo, rad_for(geo, point), workers)


# --- the chart: each note a position and a partial ----------------------------------------------

# The standard positions of a tenor trombone without an attachment (model knowledge: the
# positions any trombone method teaches; the player's alternates later): concert MIDI ->
# (position 1-7, partial). The 7th partial's notes are played in shortened positions.
_CHART_NAMES = {
    "E1": (7, 1), "F1": (6, 1), "F#1": (5, 1), "G1": (4, 1), "G#1": (3, 1), "A1": (2, 1),
    "A#1": (1, 1),
    "E2": (7, 2), "F2": (6, 2), "F#2": (5, 2), "G2": (4, 2), "G#2": (3, 2), "A2": (2, 2),
    "A#2": (1, 2),
    "B2": (7, 3), "C3": (6, 3), "C#3": (5, 3), "D3": (4, 3), "D#3": (3, 3), "E3": (2, 3),
    "F3": (1, 3),
    "F#3": (5, 4), "G3": (4, 4), "G#3": (3, 4), "A3": (2, 4), "A#3": (1, 4),
    "B3": (4, 5), "C4": (3, 5), "C#4": (2, 5), "D4": (1, 5),
    "D#4": (3, 6), "E4": (2, 6), "F4": (1, 6),
    "F#4": (3, 7), "G4": (2, 7),
    "G#4": (3, 8), "A4": (2, 8), "A#4": (1, 8),
    "B4": (2, 9), "C5": (1, 9),
    "C#5": (2, 10), "D5": (1, 10),
    "D#5": (3, 12), "E5": (2, 12), "F5": (1, 12),
}  # fmt: skip
CHART: dict[int, tuple[int, int]] = {tb.midi_of(k): v for k, v in _CHART_NAMES.items()}
PEDALS = tuple(m for m, (_p, n) in CHART.items() if n == 1)


# The top's embouchure (TROMBONE_PLAN.md "The top"): above F4 the lips' vibrating mass falls
# faster than the note's frequency (Lip.mu_hz / f): x (f / F4)^-TOP_MASS_EXP, 0.86 at G4, 0.59 at
# C5, 0.40 at F5 (design: optimized on the top's soft floor, scripts/brass/trombone_ends.py top
# and the probe in the plan: on the trombone lip the notes over C5 spoke only from 106-111 dB,
# TU Berlin's trombonist's ff; at 0.4 x F5's softest 96 dB, his pp 94). Players' "less lip in
# the mouthpiece" up high; no measurement of a lip's vibrating mass by note was found.
TOP_FROM_MIDI = 65  # F4
TOP_MASS_EXP = 1.32


def embouchure_of(midi: int, lip: lips.Lip | None = None) -> tuple[float, float]:
    """The lips' (width m, mass law ``Lip.mu_hz``) a note is played with: a pedal the pedals'
    lips (``LIPS["pedal"]``), a note above F4 ``lip``'s with the top's lighter mass, every other
    note ``lip``'s (the default's) own."""
    if midi in PEDALS:
        lp = LIPS["pedal"]
        return lp.width_m, lp.mu_hz
    lp = lip or LIP
    if midi > TOP_FROM_MIDI:
        return lp.width_m, lp.mu_hz * (hz(midi) / hz(TOP_FROM_MIDI)) ** -TOP_MASS_EXP
    return lp.width_m, lp.mu_hz


def lip_for(midi: int, lip: lips.Lip | None = None) -> lips.Lip:
    """``lip`` (the default's) with the note's embouchure (``embouchure_of``): the same lip,
    bit for bit, for E2 to F4."""
    w, mu = embouchure_of(midi, lip)
    lp = lip or LIP
    if midi in PEDALS:
        return LIPS["pedal"]
    if (w, mu) == (lp.width_m, lp.mu_hz):
        return lp
    return replace(lp, width_m=w, mu_hz=mu)


NOTES = tuple(sorted(m for m, (_p, n) in CHART.items() if n > 1))


# --- the breath -------------------------------------------------------------------------------

# The breath at mf: trombonists' mouth pressure. Boutin, Fletcher, Smith & Wolfe (JASA 137,
# 2015): B flat 2 played mp at 1.4 kPa (a player's dc pressure, +-10 %). Over the range the
# horn's two players' law (horn_lab.BREATH_EXP, f^0.70 between F3 and F4: provisional for the
# trombone, no second trombone note's pressure was found).
BREATH_MF_BB2_PA = 1.4e3
BREATH_EXP = horn_lab.BREATH_EXP


def breath_mf_pa(midi: int) -> float:
    return BREATH_MF_BB2_PA * (hz(midi) / hz(tb.midi_of("A#2"))) ** BREATH_EXP


def controls(midi: int, ratio: float, mouth_pa: float, seconds: float) -> brass.Controls:
    """One note tongued at 10 ms and held: the lips' resonance ``ratio`` x the note, the breath
    ``mouth_pa`` (no valves: the slide is the loop's own track; ``brass.perform`` is given one
    valve that is never pressed, as it stacks its pistons, and the network has no port)."""
    chart = brass.Chart(1, lambda _m: (np.zeros(1), ratio * hz(midi)), "trombone lab")
    ev = [brass.Event(0.01, midi, True, 0.5), brass.Event(seconds + 1.0, midi, False)]
    ctl = brass.perform(chart, ev, seconds, ideal=True)
    ctl.mouth_pa = ctl.mouth_pa / max(float(ctl.mouth_pa.max()), 1e-9) * mouth_pa
    return ctl


def measure(out: dict, midi: int, t0: float, t1: float | None = None, bands: bool = True) -> dict:
    """``horn_lab.measure``: ``lip_soft.measure`` from E2 up, the near-note reading under it
    (the pedals: a fundamental under 80 Hz is otherwise read on its second harmonic)."""
    return horn_lab.measure(out, midi, t0, t1, bands)


def held(
    midi: int, ratio: float, ext_m: float, mouth_pa: float | None = None, seconds: float = 1.0,
    nl: float = 0.0, lip: lips.Lip | None = None, geo: tb.Geometry | None = None,
    point: str | None = None, keep: bool = False, bands: bool = True,
) -> dict:  # fmt: skip
    """One note held at an extension (``measure`` over its last 60 %); ``lip`` None: the
    note's own embouchure (``lip_for``)."""
    prep = ready(geo, point)
    pa = breath_mf_pa(midi) if mouth_pa is None else mouth_pa
    ctl = controls(midi, ratio, pa, seconds)
    out = ts.simulate(prep, ctl, lip or lip_for(midi), ext_m, nl=nl)
    res = measure(out, midi, 0.4 * seconds, bands=bands)
    res["mouth_pa"] = round(pa, 1)
    res["ext_m"] = round(float(ext_m), 4)
    if keep:
        res["out"] = out
    return res


def cents(f: float, ref: float) -> float:
    return 1200 * math.log2(f / ref)


__all__ = [
    "BREATH_EXP", "BREATH_MF_BB2_PA", "CHART", "FS_SIM", "TOP_FROM_MIDI", "TOP_MASS_EXP",
    "embouchure_of", "lip_for", "GEO", "LIP", "LIPS", "LIP_DEFAULT",
    "LIP_NAME", "NOTES", "PEDALS", "POINT", "TUNING_M", "breath_mf_pa", "controls", "held",
    "measure", "rad_for", "ready", "use_lip",
]  # fmt: skip
