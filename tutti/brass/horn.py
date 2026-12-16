"""A horn (the orchestral "French" horn), its B flat side: the bore, the valves, the chart
(docs/brass/HORN_PLAN.md).

The physics is the trumpet's (``brass.py``'s network of tubes, ``lips.py``'s lips, the bell's
radiation by boundary elements), with the horn's bell and the hand in it (``horn_bell.py``).
The instrument:

- **The bore, mouthpiece to bell rim** (``PROFILE``): the measured open B flat tubing of a
  Paxman model 40 B flat / F alto horn with its mouthpiece (Benoit & Chick, "Computer simulation
  of the acoustic impedance of modern orchestral horns", ParCo 2005, NIC Series 33, 2006,
  Fig. 1: the tubing by pulse reflectometry, the mouthpiece and the bell by mechanical
  measurement; digitized from the figure's vector paths and cleaned by
  ``scripts/brass/horn_bore.py`` into config/brass/horn_bore.json). 2.735 m, a 12.1 mm
  cylinder, a 309 mm bell. The same paper has that horn's measured input impedance without and
  with a player's hand: the bore's and the hand's check (``scripts/brass/horn_impedance.py``).
  Two things the figure cannot say: the mouthpiece (``MOUTHPIECE``: a measured horn
  mouthpiece's bore) and the tuning slide's place (``SLIDE_MEASURED_M``, fitted to that
  impedance).
  A double horn's B flat side is where a modern player plays from about written G#4 up, and
  much of the rest; the F side is this tube with ~1 m more cylinder through the thumb valve
  (``F_LOOPS_M``, ``Geometry.f_loops_m``; HORN_PLAN.md "The F side").
- **The valves** (provisional, model knowledge: the profile is the open tubing and says nothing
  of them): three valves in the cylinder, each a 30 mm windway with a loop at the bore's
  radius, its length tuned as a maker cuts its slide (``tune``): the resonances with that
  valve alone a whole tone (1), a semitone (2), a minor third (3) under the open horn's.
  A horn's valves are rotary; here they are ``brass.py``'s pistons (the same two paths, another
  law for the ports while the valve turns: TROMBONE_HORN_PLAN.md S2, open).
- **The chart**: the standard B flat horn fingerings, a valve combination and a partial each.

Keys are concert pitch (MIDI). Horn parts are written in F, a fifth above the sound: written
C4 (60) sounds F3 (53). Range on this side: concert E2-F5 (written B2-C6).
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

from tutti.brass import brass
from tutti.brass.brass import Horn, Profile, Valve, hz

ROOT = Path(__file__).resolve().parents[2]
SOURCE = (
    "Benoit & Chick, ParCo 2005 (NIC Series 33, 2006), Fig. 1: a Paxman 40's open B flat "
    "tubing (data/datasheets/benoit_chick_2006_fig1_paxman40_bflat_bore.csv)"
)
_BORE = json.loads((ROOT / "config" / "brass" / "horn_bore.json").read_text(encoding="utf-8"))
PROFILE = tuple(zip(_BORE["x_m"], _BORE["r_m"], strict=True))  # (x m from the rim, radius m)
BORE_R_M = 6.04e-3  # the cylinder (the profile's 0.51-0.65 m; a horn's 12.1 mm bore)

# The valves (provisional, see the module docstring): windways' positions on the main bore, in
# the cylinder after the main tuning slide.
VALVE_SPANS_M = ((0.80, 0.83), (0.86, 0.89), (0.92, 0.95))
# Each valve's loop, as a maker cuts its slide (design: optimized,
# scripts/brass/horn_impedance.py valves -> reports/brass/horn/impedance/valves.json): the first
# and the second alone put resonances 3-8 a whole tone and a semitone under the open horn's
# (within 1 c in the mean); the third is set with the second down (2-3 a major third under,
# players' practice: alone, 2-3 was 10-20 c sharp). The combinations as on any valved brass:
# 1-2 +4..13 c, 1-3 +9..22, 1-2-3 +32..42 (a double horn plays those on its F side).
LOOP_GUESS_M = (0.3896, 0.2061, 0.6051)
INTERVALS = (2, 1, 3)  # semitones each valve alone lowers the horn
SLIDE_AT_M = 0.60  # the main tuning slide, in the cylinder before the valves (provisional)
# The F side of a double horn (HORN_PLAN.md "The F side"). Provisional, model knowledge: the
# measured Paxman 40's other side is an F alto, and a full double's F tubing is in no figure
# here. The thumb valve sends the air through about a metre more of cylinder, and each valve
# then has a longer slide. Here: a fourth valve whose loop is the F extension (``THUMB``), and
# three more whose loops are what each valve's F slide has over its B flat slide (5, 6, 7:
# down with valves 1, 2, 3 on the F side, ``f_side``). In a uniform cylinder a loop's place
# does not change the tube, so this is a full double's separate F slides; a compensating
# double is built just so. The windways' places, in the cylinder around the three valves:
F_SPANS_M = ((0.70, 0.73), (0.98, 1.01), (1.04, 1.07), (1.10, 1.13))
# The loops, as a maker cuts the slides (design: optimized, scripts/brass/horn_impedance.py
# fside -> reports/brass/horn/impedance/fside.json): the thumb's puts the open F side's
# resonances 4, 8 and 12 on the open B flat side's 3, 6 and 9 (the notes the two sides share:
# a player tunes one side to the other on them); each valve's extra loop puts the F side's
# resonances with that valve a whole tone, a semitone (and 2-3 a major third) under the open
# F side's, as ``LOOP_GUESS_M`` on the B flat side.
F_LOOPS_M = (0.9987, 0.1468, 0.0894, 0.2192)
THUMB = 4

NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
_COMBOS = ((), (2,), (1,), (1, 2), (2, 3), (1, 3), (1, 2, 3))  # 0..6 semitones down
WRITTEN_SHIFT = 7  # written = concert + 7 (horn in F)
N_VALVES = 3


def midi_of(name: str) -> int:
    n = NAMES.index(name[:-1])
    return 12 * (int(name[-1]) + 1) + n


def name_of(midi: int) -> str:
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"


def _chart() -> dict[int, tuple[tuple[int, ...], int]]:
    """Concert MIDI -> (valves, partial) on the B flat side: each partial's open note (concert)
    and the semitones down from it the valves reach. The 7th and 11th partials are not used
    (a third of a tone flat, a quarter tone sharp of the scale)."""
    open_notes = {2: "A#2", 3: "F3", 4: "A#3", 5: "D4", 6: "F4", 8: "A#4", 9: "C5", 10: "D5",
                  12: "F5"}  # fmt: skip
    down = {2: 6, 3: 6, 4: 4, 5: 3, 6: 2, 8: 4, 9: 1, 10: 1, 12: 2}
    out: dict[int, tuple[tuple[int, ...], int]] = {}
    for n, top in open_notes.items():
        t = midi_of(top)
        for s in range(down[n] + 1):
            out.setdefault(t - s, (_COMBOS[s], n))
    return out


CHART = _chart()  # keyed by concert MIDI
NOTES = tuple(sorted(CHART))
LOWEST, HIGHEST = NOTES[0], NOTES[-1]
OPEN_NOTES = tuple(m for m in NOTES if not CHART[m][0])
# The notes under the B flat side's lowest (E2, its second resonance with all three valves):
# the F side's second resonance with its valves, B1 to E flat 2 (written F sharp 2 to B flat 2).
F_LOW_NOTES = tuple(range(LOWEST - 5, LOWEST))


def written(name: str) -> int:
    """Written note name (horn in F) -> concert MIDI."""
    return midi_of(name) - WRITTEN_SHIFT


@dataclass(frozen=True)
class Mouthpiece:
    """A horn mouthpiece as a funnel: the cup from the rim's inner radius straight down to the
    throat, the throat's own bore over ``throat_m``, a conical backbore over ``back_m`` to
    ``exit_r_m`` (None: to the tubing's ``JOIN_R_M``; smaller: the shank's end, a step up to
    the leadpipe)."""

    cup_m: float
    throat_r_m: float
    back_m: float = 0.035  # provisional: model knowledge (a 65 mm mouthpiece less its cup)
    rim_r_m: float = 9.11e-3  # the figure's mouthpiece at its rim (18.2 mm across)
    throat_m: float = 0.0
    exit_r_m: float | None = None

    def points(self) -> tuple[tuple[float, float], ...]:
        s = np.linspace(0.0, 1.0, 9)
        r = self.throat_r_m + (self.rim_r_m - self.throat_r_m) * (1.0 - s)
        pts = [(float(a * self.cup_m), float(b)) for a, b in zip(s, r, strict=True)]
        x = self.cup_m
        if self.throat_m > 0:
            x += self.throat_m
            pts.append((x, self.throat_r_m))
        x += self.back_m
        if self.exit_r_m is None or self.exit_r_m >= JOIN_R_M:
            return (*pts, (x, JOIN_R_M))
        return (*pts, (x, self.exit_r_m), (x + 5e-4, JOIN_R_M))

    def cup_cm3(self) -> float:
        a, b = self.rim_r_m, self.throat_r_m
        return math.pi * self.cup_m / 3 * (a * a + a * b + b * b) * 1e6


@dataclass(frozen=True)
class MeasuredMouthpiece:
    """A mouthpiece by its measured bore: (mm from the rim, diameter mm), ending in a step up
    to the tubing (the shank's end in the leadpipe)."""

    table_mm: tuple[tuple[float, float], ...]
    name: str = ""

    def points(self) -> tuple[tuple[float, float], ...]:
        pts = [(x * 1e-3, 0.5e-3 * d) for x, d in self.table_mm]
        return (*pts, (pts[-1][0] + 5e-4, JOIN_R_M))

    @property
    def cup_m(self) -> float:
        """The cup's depth: to the narrowest point."""
        return 1e-3 * min(self.table_mm, key=lambda q: q[1])[0]

    def cup_cm3(self) -> float:
        v = 0.0
        for (x0, d0), (x1, d1) in zip(self.table_mm, self.table_mm[1:], strict=False):
            if x1 * 1e-3 > self.cup_m + 1e-9:
                break
            v += math.pi * (x1 - x0) / 12 * (d0 * d0 + d0 * d1 + d1 * d1)
        return v * 1e-3


# A horn mouthpiece's measured bore: Hermann Ebner's (B. Emmerich, "Der Einfluss des
# Mundstueckes auf die Intonation beim Wiener F Horn", Diplomarbeit, mdw Wien 1999, p. 32, as
# reproduced in Wachter 2008, Abb. 52): a funnel 30 mm deep, a 4.65-4.73 mm throat 20 mm long,
# a backbore opening to 6.3 mm, 67.4 mm in all.
EBNER = MeasuredMouthpiece(
    (
        (0.0, 17.5), (5.0, 14.77), (10.0, 12.77), (15.0, 10.3), (20.0, 8.4), (25.0, 6.23),
        (30.0, 5.2), (30.5, 4.75), (31.5, 4.65), (35.9, 4.7), (45.9, 4.73), (50.9, 4.73),
        (55.9, 5.04), (60.9, 5.5), (65.9, 5.8), (67.38, 6.3),
    ),
    "H. Ebner (Emmerich 1999)",
)  # fmt: skip

# Where the figure's mouthpiece (mechanical measurement) meets the tubing (reflectometry).
JOIN_X_M, JOIN_R_M = 0.0562, 4.39e-3
# The replica's two fitted values (HORN_PLAN.md "The bore against its measured impedance"):
# the published bore's resonances are 55-100 c above the same horn's measured ones (the paper's
# own prediction from it: 19-74 c above), as a tube some 3.5 % too short. What the figure
# cannot say is fitted to the measured bare impedance (the frequencies and heights of
# resonances 2-10, scripts/brass/horn_impedance.py fit):
# - the mouthpiece: the figure draws it with ten points at 1 mm a pixel (a 1.35 cm^3 bowl with a
#   5.7 mm throat, no horn mouthpiece); here a measured horn mouthpiece, ``EBNER``, as
#   tabulated (nothing of it fitted). A funnel with its depth fitted (``Mouthpiece(0.032,
#   2.25e-3)``, the first try) left the 9th and 10th resonances 13-15 c sharp and every
#   resonance with a hand in the bell 20 c sharper still from 600 Hz up: a real mouthpiece's
#   long throat is what it lacked;
# - the tube's length: more cylinder at the main tuning slide (the slide's place when the
#   impedance was measured is not given).
# With them the nine resonances are 5 c rms from the measured ones (the published bore: +68 c,
# 14 about that); their heights are 1-3 dB over the measured ones (open).
MOUTHPIECE = EBNER
SLIDE_MEASURED_M = 0.037  # design: optimized: the slide's pull, 74 mm of tube
# The slide as a player sets it: the pull that puts the notes on resonances 4, 6 and 8 in
# tune with the normal hand in the bell, played at mf at the middle of each note's band of
# lip tensions (design: optimized, scripts/brass/horn_notes.py slide; the measured horn,
# at room temperature, plays 8 c flat). The air is 20 C here; a player's warm horn is
# sharper and its slide further out.
SLIDE_PLAYED_M = 0.0305


@dataclass(frozen=True)
class Geometry:
    loops_m: tuple[float, float, float] = LOOP_GUESS_M
    # the main tuning slide pulled out (adds 2x to the cylinder); ``SLIDE_MEASURED_M`` is the
    # horn as its impedance was measured
    slide_m: float = SLIDE_MEASURED_M
    # None: the figure's own
    mouthpiece: Mouthpiece | MeasuredMouthpiece | None = MOUTHPIECE
    # The F side's four loops (``F_LOOPS_M``: the thumb's extension, each valve's extra
    # length); None: the B flat side alone, three valves (the horn every result before the
    # F side was made on: a valve left up still changes the tube by a part in 1e4).
    f_loops_m: tuple[float, float, float, float] | None = None

    @property
    def n_valves(self) -> int:
        return N_VALVES if self.f_loops_m is None else N_VALVES + len(F_SPANS_M)

    def points(self) -> tuple[tuple[float, float], ...]:
        """The main bore before the slide's shift: (x m from the rim plane, radius m)."""
        if self.mouthpiece is None:
            return PROFILE
        mp = self.mouthpiece.points()
        d = mp[-1][0] - JOIN_X_M
        return (*mp, *((x + d, r) for x, r in PROFILE if x > JOIN_X_M + 1e-6))

    def horn(self, valved: bool = True) -> Horn:
        ext = 2 * self.slide_m  # a U slide: pulling it out by s adds 2 s of tube
        pts = self.points()
        d = pts[-1][0] - PROFILE[-1][0]  # the mouthpiece's extra length: places move with it

        def shift(x: float) -> float:
            return x + d + ext if x > SLIDE_AT_M else x + d

        main = Profile(
            tuple(x + ext if x > SLIDE_AT_M + d else x for x, _ in pts), tuple(r for _, r in pts)
        )
        if not valved:
            return Horn(main, ())
        spans, loops = VALVE_SPANS_M, tuple(self.loops_m)
        if self.f_loops_m is not None:
            spans, loops = spans + F_SPANS_M, loops + tuple(self.f_loops_m)
        valves = tuple(
            Valve(
                f"valve {k + 1}",
                shift(a),
                shift(b),
                Profile((0.0, loops[k]), (BORE_R_M, BORE_R_M)),
                BORE_R_M,
            )
            for k, (a, b) in enumerate(spans)
        )
        return Horn(main, valves)

    def profile(self) -> tuple:
        """The main bore's points as the bell's body needs them (the slide's shift included)."""
        h = self.horn(valved=False).main
        return tuple(zip(h.x_m, h.r_m, strict=True))


def valves_of(concert_midi: int) -> np.ndarray | None:
    entry = CHART.get(concert_midi)
    if entry is None:
        return None
    v = np.zeros(N_VALVES)
    for k in entry[0]:
        v[k - 1] = 1.0
    return v


def harmonic_hz(partial: int, valves: tuple[int, ...] = ()) -> float:
    """The nominal frequency of a partial of the B flat tube with ``valves`` down (equal
    temperament, A4 = 440: the open tube is B flat 1's series)."""
    down = _COMBOS.index(tuple(valves))
    return partial * hz(midi_of("A#1")) * 2 ** (-down / 12)


def with_loops(geo: Geometry, loops) -> Geometry:
    return replace(geo, loops_m=tuple(float(x) for x in loops))


def f_side(valves: tuple[int, ...] = ()) -> tuple[int, ...]:
    """A fingering on the F side: the valves named (1-3), the thumb's loop and each of those
    valves' extra F loop."""
    keys = tuple(k for k in valves if k < THUMB)
    return tuple(sorted({*keys, THUMB, *(k + THUMB for k in keys)}))


F_COMBOS = tuple(f_side(c) for c in _COMBOS)  # the F side's seven, 0..6 semitones down


def keys_of(valves) -> str:
    """A fingering as a player says it: the valves pressed, "0" for none, "F" before them on
    the F side."""
    keys = "".join(str(k) for k in sorted(valves) if k < THUMB) or "0"
    return ("F" if THUMB in valves else "") + keys


def valve_vector(valves, n: int = N_VALVES) -> np.ndarray:
    """The valves down (numbers from 1) as the engine's 0 / 1 row of ``n`` valves."""
    v = np.zeros(n)
    for k in valves:
        v[k - 1] = 1.0
    return v


def cents(f: float, ref: float) -> float:
    return 1200 * math.log2(f / ref)


__all__ = [
    "BORE_R_M", "CHART", "EBNER", "F_COMBOS", "F_LOOPS_M", "F_LOW_NOTES", "F_SPANS_M",
    "Geometry", "HIGHEST",
    "INTERVALS", "LOOP_GUESS_M", "LOWEST", "THUMB", "f_side", "keys_of", "valve_vector",
    "MOUTHPIECE", "MeasuredMouthpiece", "Mouthpiece", "NAMES", "NOTES", "N_VALVES", "OPEN_NOTES",
    "PROFILE", "SLIDE_MEASURED_M", "SLIDE_PLAYED_M", "SOURCE", "WRITTEN_SHIFT", "brass", "cents",
    "harmonic_hz", "midi_of", "name_of", "valves_of", "with_loops", "written",
]  # fmt: skip
