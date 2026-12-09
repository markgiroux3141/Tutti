"""The bassoon (docs/woodwind/BASSOON_PLAN.md): a German (Heckel-system) bassoon on the double-reed
engine.

B1, the passive tube (2026-12-06): the provisional bore through Petersen et al. 2021's measured
radii (a Heckel, Wiesbaden; ``data/datasheets/petersen_2021_table2.csv``), the 32 tone holes at the
places Petersen's Fig. 7 shows (``petersen_2021_fig7_holes.csv``), Table II's ten holes at their
measured radius and chimney and the rest provisional, and Grothe's measured reed channel (Selmer
270M) in front of the bocal for playing. Positions are from the bocal's input (Petersen's x = 0);
``Body.bore(reed=True)`` shifts them by the reed channel's length.

The key-to-hole map is inferred from the measured impedances (``scripts/woodwind/bassoon_passive.py
identify``): ``KEYS`` names the hole each key moves; ``CHART`` is the first register's fingerings
(WFG's Heckel chart).

Every value carries its source; ``provisional`` values are model knowledge to be replaced by the
design fit (decision 1: a provisional bore, then a fit to Petersen's measured impedances).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from tutti.woodwind.air import Bore

# The bore's radius (m) from the bocal's input. Sources:
# - x 0 .. 0.328: Grothe 2014 thesis (a straight bocal, r 2.1 -> 4.4 mm over 328 mm); Petersen's
#   Heckel bocal is not published (provisional: Grothe's bocal stands in);
# - x 0.548 .. 1.426: Petersen 2021 Table II (the bore under ten holes; the two close pairs at
#   544 / 552 and 831 / 832 mm averaged: 6.1 / 6.7 -> 6.4, 8.0 / 8.3 -> 8.15);
# - x 2.484: the bell's end, r 20 mm (Petersen p. 404: "approximately 4 to 40 mm over 2.5 m";
#   Fig. 7's last marker at 2.484 m read as the bell's end); linear from 1.426 m (provisional: no
#   profile of the long joint or bell is published, 7.0 mm/m is Grothe's 1/70 diameter gradient's
#   order).
PROFILE_X_M = (0.0, 0.328, 0.548, 0.633, 0.732, 0.8315, 0.879, 0.971, 1.121, 1.426, 2.484)
PROFILE_R_M = (0.0021, 0.0044, 0.0064, 0.0069, 0.0078, 0.00815, 0.0085, 0.0090, 0.0107, 0.0126,
               0.0200)  # fmt: skip
LENGTH_M = 2.484

# Grothe 2014 Fig. 4.4 (Selmer 270M synthetic reed): the reed's channel, stations from the tip (mm)
# with the opening's width and height; tip and first wire a parabolic lens (2/3 w h), from the
# second wire elliptic (pi/4 w h). The bocal's tip sits ~9 mm inside the reed's tube (provisional:
# model knowledge, 8-10 mm).
REED_STATIONS_MM = ((0.0, 14.4, 1.6, "lens"), (26.5, 7.2, 4.4, "lens"), (34.0, 5.6, 4.6, "ellipse"),
                    (55.0, 5.3, 5.3, "ellipse"))  # fmt: skip
BOCAL_INSERT_M = 0.009


def _reed_radius(x_mm: float) -> float:
    """The reed channel's equivalent radius (m) at x_mm from the tip: its area linear in w and h
    between stations, the shape factor switching at the second wire."""
    st = REED_STATIONS_MM
    for (x0, w0, h0, s0), (x1, w1, h1, _s1) in zip(st, st[1:], strict=False):
        if x_mm <= x1:
            a = (x_mm - x0) / (x1 - x0)
            w, h = w0 + a * (w1 - w0), h0 + a * (h1 - h0)
            k = 2 / 3 if s0 == "lens" else math.pi / 4
            return math.sqrt(k * w * h / math.pi) * 1e-3
    return math.sqrt(math.pi / 4 * st[-1][1] * st[-1][2] / math.pi) * 1e-3


def reed_front(px: list[float], pr: list[float]) -> tuple[list[float], list[float], float]:
    """A profile from the bocal's input (or any tube's narrow end) with Grothe's reed channel put in
    front: the new profile and the shift (the channel's length past the bocal's tip)."""
    shift = REED_STATIONS_MM[-1][0] * 1e-3 - BOCAL_INSERT_M
    xs = [s[0] for s in REED_STATIONS_MM if s[0] * 1e-3 < shift] + [shift * 1e3 - 1e-3]
    return (
        [x * 1e-3 for x in xs] + [x + shift for x in px],
        [_reed_radius(x) for x in xs] + list(pr),
        shift,
    )


@dataclass(frozen=True)
class Hole:
    x_m: float  # from the bocal's input (Petersen Fig. 7)
    b_m: float  # radius
    t_m: float  # chimney (oblique holes: the mean height)
    source: str


_P = "Petersen 2021 Table II"
_F7 = "x: Petersen 2021 Fig. 7"
_PV = "provisional: model knowledge"
# x from Fig. 7 (digitized; Table II's ten within 1.5 mm, their x kept at Table II's). b and t:
# Table II where measured; else provisional from the Graz list's diameters (Kniely & Rosenberger
# 2011: wing 1.5-7 mm, boot 2.6-14.6 mm, long joint 13-17.7 mm, bell 14.8 mm; the order isn't
# stated) and the wing / boot chimneys (Petersen's 22-31 mm, the Wolf patent's 14-37 mm), long-joint
# and bell walls ~6-9 mm.
HOLES: tuple[Hole, ...] = (
    Hole(0.3005, 0.0005, 0.002, f"{_F7}; {_PV} (the whisper pip, a pin hole in the bocal)"),
    Hole(0.3541, 0.0010, 0.015, f"{_F7}; {_PV} (a flick vent, Graz's smallest 1.5-2 mm)"),
    Hole(0.3919, 0.0010, 0.015, f"{_F7}; {_PV} (a flick vent)"),
    Hole(0.4488, 0.0010, 0.015, f"{_F7}; {_PV} (a flick vent)"),
    Hole(0.5271, 0.0015, 0.020, f"{_F7}; {_PV} (a wing key)"),
    Hole(0.544, 0.0024, 0.0278, _P),
    Hole(0.552, 0.0035, 0.0308, _P),
    Hole(0.633, 0.0027, 0.0310, _P),
    Hole(0.6682, 0.0030, 0.0300, f"{_F7}; {_PV} (a wing finger hole like Table II's)"),
    Hole(0.732, 0.0025, 0.0223, _P),
    Hole(0.7815, 0.0025, 0.0220, f"{_F7}; {_PV} (a key hole like Table II's 732)"),
    Hole(0.831, 0.0031, 0.0268, _P),
    Hole(0.832, 0.0021, 0.0218, _P),
    Hole(0.879, 0.0035, 0.0258, _P),
    Hole(0.9048, 0.0030, 0.0240, f"{_F7}; {_PV} (a boot finger hole like Table II's)"),
    Hole(0.971, 0.0036, 0.0297, _P),
    Hole(1.121, 0.0014, 0.0247, _P),
    Hole(1.2384, 0.0035, 0.020, f"{_F7}; {_PV} (a boot hole)"),
    Hole(1.2521, 0.0035, 0.015, f"{_F7}; {_PV} (a boot key hole)"),
    Hole(1.2730, 0.0035, 0.015, f"{_F7}; {_PV} (a boot key hole)"),
    Hole(1.3210, 0.0060, 0.012, f"{_F7}; {_PV} (a large boot key hole)"),
    Hole(1.3875, 0.0040, 0.012, f"{_F7}; {_PV} (a boot key hole)"),
    Hole(1.3919, 0.0030, 0.012, f"{_F7}; {_PV} (a boot key hole)"),
    Hole(1.4162, 0.0040, 0.012, f"{_F7}; {_PV} (a boot key hole)"),
    Hole(1.426, 0.0074, 0.0268, _P),
    Hole(1.5054, 0.0070, 0.010, f"{_F7}; {_PV} (a large hole, Graz's boot 14.6 mm)"),
    Hole(1.6295, 0.0075, 0.008, f"{_F7}; {_PV} (a long-joint hole, Graz 13-17.7 mm)"),
    Hole(1.7433, 0.0065, 0.008, f"{_F7}; {_PV} (a long-joint hole)"),
    Hole(1.8472, 0.0070, 0.008, f"{_F7}; {_PV} (a long-joint hole)"),
    Hole(1.9995, 0.0070, 0.007, f"{_F7}; {_PV} (a long-joint hole)"),
    Hole(2.1306, 0.0085, 0.007, f"{_F7}; {_PV} (a long-joint hole)"),
    Hole(2.2793, 0.0074, 0.006, f"{_F7}; {_PV} (the bell's hole, Graz 14.8 mm)"),
)


def hole_index(x_mm: float) -> int:
    """The hole nearest x_mm (from the bocal's input)."""
    return min(range(len(HOLES)), key=lambda i: abs(HOLES[i].x_m * 1e3 - x_mm))


@dataclass
class Body:
    """The tube: bore profile and holes, each scalable by the design fit later."""

    profile_x_m: tuple[float, ...] = PROFILE_X_M
    profile_r_m: tuple[float, ...] = PROFILE_R_M
    length_m: float = LENGTH_M
    holes: tuple[Hole, ...] = field(default=HOLES)

    @property
    def hole_x_m(self) -> tuple[float, ...]:
        return tuple(h.x_m for h in self.holes)

    @property
    def hole_b_m(self) -> tuple[float, ...]:
        return tuple(h.b_m for h in self.holes)

    def reed_channel_m3(self) -> float:
        """The reed channel's volume as ``bore(reed=True)`` has it, from the tip to the bocal's."""
        bore = self.bore(reed=True)
        shift = bore.hole_x_m[0] - self.holes[0].x_m
        xs = np.linspace(0.0, shift, 400)
        return float(np.trapezoid(math.pi * bore.radius(xs) ** 2, xs))

    def bore(self, reed: bool = True) -> Bore:
        """The air column. reed=False: from the bocal's input, as Petersen measured (no reed); True:
        Grothe's reed channel in front, everything shifted by its length past the bocal's tip."""
        px, pr = list(self.profile_x_m), list(self.profile_r_m)
        shift = 0.0
        if reed:
            px, pr, shift = reed_front(px, pr)
        return Bore(
            length_m=self.length_m + shift,
            profile_x_m=tuple(px),
            profile_r_m=tuple(pr),
            hole_x_m=tuple(h.x_m + shift for h in self.holes),
            hole_b_m=tuple(h.b_m for h in self.holes),
            hole_t_m=tuple(h.t_m for h in self.holes),
        )


# The keys, each to the hole(s) it moves (x in mm from the bocal's input) and its standing: 'O'
# open-standing (pressing shuts it), 'C' closed-standing (pressing opens it), 'F' a finger over the
# hole. Inferred from the measured impedances (bassoon_passive.py identify); entries marked "?" are
# not yet identified.
KEYS: dict[str, tuple[str, tuple[float, ...]]] = {
    "Bb": ("O", (2279.3,)),  # LH thumb, low Bb: the bell's hole
    "B": ("O", (2130.6,)),  # LH thumb
    "C": ("O", (1847.2,)),  # LH thumb
    "D": ("O", (1629.5,)),  # LH thumb
    "Cs": ("C", (1999.5,)),  # LH pinky, low C# (identify: 25 c vs 165 c for 1743)
    "Eb": ("C", (1743.3,)),  # LH pinky, Eb (identify: 33 c vs 91 c for 2000)
    "E": ("O", (1505.4,)),  # RH thumb
    "F": ("O", (1321.0,)),  # RH pinky (identify: G2 28 c, the next 87 c)
    # RH thumb F#: 1388 or 1392 (shut in every Fig. 7 panel; identify 25 / 23 c): provisional
    "Fs": ("C", (1387.5,)),
    # RH pinky G#: 1252 or 1273 (shut in every Fig. 7 panel; identify 54 / 63 c): provisional
    "Gs": ("C", (1252.1,)),
    "R3": ("F", (1238.4, 1121.0)),  # both open in Fig. 7's Bb2 and F3, shut in G2 (identify)
    "R2": ("F", (904.8,)),
    "R1": ("F", (832.0,)),
    # RH thumb Bb: 971 (Petersen p. 406: open in Bb2 only); 1416 / 1426 too, as Fig. 7 shows them
    # open in Bb2 and shut in Bb1 and F3, and the Bb key is the only one pressed in Bb2 but in
    # neither (a linkage, inferred)
    "Bbt": ("C", (971.0, 1416.2, 1426.0)),
    "Ct": ("C", (781.5,)),  # LH thumb C#, ?
    "L3": ("F", (668.2,)),
    "L2": ("F", (633.0,)),
    "L1": ("F", (552.0,)),
    "W": ("O", (300.5,)),  # LH thumb whisper key: the pip
    # LH thumb's flick keys (WFG: the D, B, A flick keys top to bottom of the upper thumb row; the
    # IDRS picture's D, C, A keys): Fig. 7's three small wing holes, shut in all three panels. The
    # vent for the highest note nearest the reed (provisional: model knowledge; checked on the
    # second register's impedance, scripts/woodwind/bassoon_range.py)
    "d": ("C", (354.1,)),
    "b": ("C", (391.9,)),
    "a": ("C", (448.8,)),
}

# WFG's Heckel chart, the first register (Petersen's names; LH | RH; digits fingers down, '-' up; a
# key's name pressed). The whisper pip is held shut throughout (Petersen's Bb1 has it shut without
# W: a lock).
CHART: dict[str, str] = {
    "A#1": "Bb B C D 123|E 123F",
    "B1": "B C D 123|E 123F",
    "C2": "C D 123|E 123F",
    "C#2": "C D Cs 123|E 123F",
    "D2": "D 123|E 123F",
    "D#2": "D Eb 123|E 123F",
    "E2": "W 123|E 123F",
    "F2": "W 123|123F",
    "F#2": "W 123|Fs 123F",
    "G2": "W 123|123",
    "G#2": "W 123|123Gs",
    "A2": "W 123|12-",
    "A#2": "W 123|Bbt 12-",
    "B2": "W 123|1--",
    "C3": "W 123|---",
    "C#3": "D Ct W 123|---",
    "D3": "W 12-|---",
    "D#3": "W 1-3|---",
    "E3": "W 1--|---",
    "F3": "W ---|---",
}
FIRST_REGISTER = tuple(CHART)

# Above the first register (data/datasheets/wfg_bassoon_chart.csv: WFG's basic chart to Bb4, its
# alternate chart's first fingering B4-D5), in the names above: WFG's thumb F# / Bb / C# are Fs /
# Bbt / Ct, its little-finger G# / C# are Gs / Cs. A fraction is a finger hole partly covered
# (WFG: '¼' cover a small part, '½' half, '¾' most): the hole open by 1 - that (provisional: an
# area share at the same chimney). The whisper key is released from A3 (no lock up here).
CHART_UPPER: dict[str, str] = {
    "F#3": "W ¼23|Fs 123F",
    "G3": "W ½23Eb|123",
    "G#3": "W ¾23|123Gs",
    "A3": "123|12-",
    "A#3": "123|Bbt 12-",
    "B3": "123|1--",
    "C4": "123|---",
    "C#4": "D Ct 123|---",
    "D4": "12-|---",
    "D#4": "12-|123",
    "E4": "1-3Eb|123",
    "F4": "1-3Eb|12-",
    "F#4": "-23Eb|Bbt 12-",
    "G4": "W ½23Eb|1--F",
    "G#4": "W ¾23Eb|--3",
    "A4": "a Ct 123Eb|--3",
    "A#4": "a Ct 123Eb|12-F",
    "B4": "b 12-Eb|Bbt 12-F",
    "C5": "b 1--Eb|Bbt 12-F",
    "C#5": "d b 1-3Eb|1-3",
    "D5": "d -½3Eb|Bbt --3F",
}
FULL_RANGE = FIRST_REGISTER + tuple(CHART_UPPER)
_COVER = {"1": 1.0, "2": 1.0, "3": 1.0, "-": 0.0, "¼": 0.25, "½": 0.5, "¾": 0.75}


def fingering(note: str) -> str:
    return CHART[note] if note in CHART else CHART_UPPER[note]


def _pressed(fingering: str) -> tuple[set[str], dict[str, float]]:
    """The keys pressed, and each finger's cover (1 down, 0 up, a fraction partly covered)."""
    left, right = fingering.split("|")
    out: set[str] = set()
    cover: dict[str, float] = {}
    for side, fingers in ((left, ("L1", "L2", "L3")), (right, ("R1", "R2", "R3"))):
        for tok in side.split():
            digits = tok[:3] if tok[:1] in _COVER else ""
            for i, ch in enumerate(digits):
                cover[fingers[i]] = _COVER[ch]
                if ch != "-":
                    out.add(fingers[i])
            rest = tok[len(digits) :]
            if rest:
                out.add(rest)
    return out, cover


def hole_fractions(
    note: str, keys: dict[str, tuple[str, tuple[float, ...]]] | None = None
) -> dict[int, float]:
    """Each open hole of ``note``'s chart fingering (indices into HOLES) and how open it is (1, or
    a half-holed finger's share); every hole no key moves stays shut. The first register holds the
    whisper pip shut (Petersen's Bb1 has it shut without W: a lock)."""
    keys = keys or KEYS
    pressed, cover = _pressed(fingering(note))
    if note in CHART:
        pressed |= {"W"}
    out: dict[int, float] = {}
    for name, (standing, xs) in keys.items():
        down = name in pressed
        if standing == "F":
            share = 1.0 - cover.get(name, 0.0)
        else:
            share = 1.0 if (standing == "C" and down) or (standing == "O" and not down) else 0.0
        if share > 0:
            for x in xs:
                out[hole_index(x)] = share
    return out


def open_holes(note: str, keys: dict[str, tuple[str, tuple[float, ...]]] | None = None) -> set[int]:
    """The holes open (at all) in ``note``'s chart fingering (indices into HOLES)."""
    return set(hole_fractions(note, keys))
