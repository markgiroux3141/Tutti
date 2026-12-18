"""A tenor trombone in B flat: the bore, the slide, the positions (docs/brass/TROMBONE_PLAN.md).

The physics is the trumpet's and the horn's (``brass.py``'s network of tubes, ``lips.py``'s
lips, the bell's radiation by boundary elements). What the trombone adds is **the slide**: a
length of the tube that changes while it sounds. Here it is a stretch of the slide's cells
(``trombone_slide.py``): the same cells cover the slide's air whatever its extension, their
masses and volumes follow it per sample (exact for the geometry at each extension, tabulated).

The instrument:

- **The slide and the tubes after it, measured**: Smyth & Scott, "Trombone synthesis by model
  and measurement", EURASIP J. Adv. Signal Process. 2011 (a measured tenor trombone), as
  tabulated by Willemsen, Bilbao, Ducceschi & Serafin, "A physical model of the trombone using
  dynamic grids for finite-difference schemes", DAFx 2021, Table 1 (the paper on disk,
  cache/brass/sources/trombone/): the inner slide 70.8 cm (r 6.9 mm) and 71.1 cm, the outer
  slide 53 cm extended (r 7.2 mm), the crook 17.7 cm (r 7.4 mm), the gooseneck 24.1 cm
  (r 7.1 mm), the tuning slide 25.4 cm (r 7.5 to 10.7 mm: the table's radius column read so,
  the tuning slide in the bell section's taper), the bell flare 50.2 cm (r 10 to 108 mm).
  A 13.8 mm slide bore: a large-bore orchestral tenor (Conn 88H, Bach 42: 0.547").
- **The bell, measured**: Hélie, Hézard, Mignot & Matignon, "One-dimensional acoustic models of
  horns and comparison with measurements", Acta Acustica u. Acustica 99(6), 2013: a trombone's
  bell section, 0.568 m from r 10.4 to 110 mm (40 points), as OpenWInD gives it
  (``examples/frequential/Geom_trombone_Helie.txt``; web: https://gitlab.inria.fr/openwind/
  openwind; data/datasheets/helie_2013_trombone_bell_openwind.txt). In place of Smyth & Scott's
  flare, of which the table gives only the two ends (50.2 cm, 10 to 108 mm: Hélie's is the same
  bell to within its length).
- **The mouthpiece and the leadpipe**: provisional, model knowledge (no measured trombone
  mouthpiece bore was found on disk): a large-shank tenor mouthpiece of the 6 1/2 AL kind
  (25.4 mm across the rim, a bowl 20 mm deep to a 7 mm throat, a backbore opening to 10.1 mm,
  88 mm in all) and a leadpipe of 0.23 m opening from it to the slide's bore, inside the first
  inner slide tube.
- **The slide's closed position**: the outer tubes' gap past the inner tubes is taken as 0 in
  first position (the cork's few mm are in the tuning slide's fit).
- **The tuning slide's pull** (``Geometry.tuning_m``): the one length fitted, as a player sets
  it (design: optimized on played pitch).

Keys are concert pitch (MIDI); the trombone is not transposing. Range: the pedals B flat 1 down
to E1 (first to seventh position, the fundamental), E2 to F5 on partials 2 to 10, the
positions the player's.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from tutti.brass.brass import Horn, Profile, hz

ROOT = Path(__file__).resolve().parents[2]
SOURCE = (
    "Smyth & Scott, EURASIP JASP 2011 (as Willemsen et al., DAFx 2021, Table 1): the slide and "
    "the tubes; Helie et al., Acta Acust. 99(6) 2013 (OpenWInD's Geom_trombone_Helie.txt): the bell"
)


def _bell() -> tuple[tuple[float, float], ...]:
    """Hélie et al.'s bell: (x m from the bell section's start, r m)."""
    path = ROOT / "data" / "datasheets" / "helie_2013_trombone_bell_openwind.txt"
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        a, b = s.split()[:2]
        rows.append((float(a), float(b)))
    return tuple(rows)


BELL = _bell()
BELL_M = BELL[-1][0]  # 0.568 m
BELL_R_M = BELL[-1][1]  # 110 mm

# Smyth & Scott's tubes (Willemsen et al. 2021, Table 1), m
INNER_1_M, INNER_2_M = 0.708, 0.711
INNER_R_M = 6.9e-3
OUTER_R_M = 7.2e-3
OUTER_MAX_M = 0.53  # the outer slide's length: the slide's reach (seventh position and past)
CROOK_M, CROOK_R_M = 0.177, 7.4e-3
GOOSENECK_M, GOOSENECK_R_M = 0.241, 7.1e-3
TUNING_M = 0.254
TUNING_R_M = (7.5e-3, BELL[0][1])  # the table's 7.5 mm, to the measured bell's 10.4 mm
STEP_M = 1e-3  # a step in the bore as a 1 mm taper (the profile is piecewise linear)

# The mouthpiece (provisional, model knowledge: a 6 1/2 AL-like large-shank tenor mouthpiece):
# (mm from the rim, radius mm), a bowl to the throat at 20 mm, the backbore to the shank's end.
MOUTHPIECE_MM = (
    (0.0, 12.7), (2.0, 12.6), (5.0, 12.0), (8.0, 10.8), (11.0, 9.0), (14.0, 6.8),
    (17.0, 4.8), (19.0, 3.6), (20.0, 3.5), (25.0, 3.5), (45.0, 4.0), (65.0, 4.6),
    (88.0, 5.05),
)  # fmt: skip
LEADPIPE_M = 0.23  # provisional: model knowledge (a tenor's leadpipe, 9-10 in.)

NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
# The trombone in first position: B flat 1's series (partial n of B flat at n x 58.27 Hz)
FUNDAMENTAL_MIDI = 34  # B flat 1
POSITIONS = 7


def midi_of(name: str) -> int:
    n = NAMES.index(name[:-1])
    return 12 * (int(name[-1]) + 1) + n


def name_of(midi: int) -> str:
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"


def nominal_hz(partial: int, position: int) -> float:
    """The equal-tempered note of a partial in a position (1 to 7): B flat 1's partial,
    ``position - 1`` semitones down."""
    return partial * hz(FUNDAMENTAL_MIDI) * 2 ** (-(position - 1) / 12)


def cents(f: float, ref: float) -> float:
    return 1200 * math.log2(f / ref)


@dataclass(frozen=True)
class Geometry:
    """The trombone's bore at a slide extension (``horn(ext_m)``): the tuning slide's pull
    (adds 2 x it of tube at the tuning slide's middle), the slide's gap in first position."""

    tuning_m: float = 0.0
    gap_m: float = 0.0  # the outer slide's air past the inner tubes in first position

    # --- the pieces, from the rim -----------------------------------------------------------

    def front(self) -> list[tuple[float, float]]:
        """The mouthpiece and the leadpipe: (x m, r m), ending at the slide's stretch."""
        pts = [(x * 1e-3, r * 1e-3) for x, r in MOUTHPIECE_MM]
        x0, r0 = pts[-1]
        pts.append((x0 + LEADPIPE_M, INNER_R_M))
        return pts

    def slide_points(self, ext_m: float) -> list[tuple[float, float]]:
        """The slide's air at an extension, from the leadpipe's end (x 0) to the second
        inner tube's end: the rest of the first inner tube, the outer tube past it, the crook,
        the outer tube, the second inner tube."""
        e = max(float(ext_m), 0.0) + self.gap_m
        s = STEP_M
        pts = [(0.0, INNER_R_M)]
        x = INNER_1_M - LEADPIPE_M
        pts.append((x, INNER_R_M))
        if e > 2 * s:
            pts += [(x + s, OUTER_R_M), (x + e, OUTER_R_M)]
            x += e
        pts += [(x + s, CROOK_R_M), (x + CROOK_M, CROOK_R_M)]
        x += CROOK_M
        if e > 2 * s:
            pts += [(x + s, OUTER_R_M), (x + e, OUTER_R_M)]
            x += e
        pts += [(x + s, INNER_R_M), (x + INNER_2_M, INNER_R_M)]
        return pts

    def back(self) -> list[tuple[float, float]]:
        """The gooseneck, the tuning slide (with its pull) and the bell, from the slide's end."""
        s = STEP_M
        pts = [(0.0, INNER_R_M), (s, GOOSENECK_R_M), (GOOSENECK_M, GOOSENECK_R_M)]
        x = GOOSENECK_M
        a, b = TUNING_R_M
        mid = 0.5 * (a + b)
        pull = 2 * self.tuning_m
        pts += [(x + s, a), (x + TUNING_M / 2, mid)]
        x += TUNING_M / 2
        if pull > 0:
            pts.append((x + pull, mid))
            x += pull
        pts.append((x + TUNING_M / 2, b))
        x += TUNING_M / 2
        pts += [(x + bx, br) for bx, br in BELL[1:]]
        return pts

    def slide_m(self, ext_m: float) -> float:
        """The slide's air length at an extension."""
        return self.slide_points(ext_m)[-1][0]

    def points(self, ext_m: float = 0.0) -> tuple[tuple[float, float], ...]:
        """The whole bore at an extension: (x m from the rim, r m)."""
        f = self.front()
        x0 = f[-1][0]
        sl = self.slide_points(ext_m)
        out = list(f) + [(x0 + x, r) for x, r in sl[1:]]
        x1 = out[-1][0]
        out += [(x1 + x, r) for x, r in self.back()[1:]]
        if self.tuning_m < 0:  # pushed in past the table's: shorten the tuning slide's middle
            raise ValueError("tuning_m < 0: give the bore a shorter tube instead")
        return tuple(out)

    def stretch_span(self, ext_m: float = 0.0) -> tuple[float, float]:
        """The slide's air on the main bore at an extension: (start, end) m from the rim."""
        a = self.front()[-1][0]
        return a, a + self.slide_m(ext_m)

    def horn(self, ext_m: float = 0.0) -> Horn:
        pts = self.points(ext_m)
        return Horn(Profile(tuple(p[0] for p in pts), tuple(p[1] for p in pts)), ())

    def profile(self, ext_m: float = 0.0) -> tuple:
        """The bore's points as the bell's body needs them (the bell's place from the mouth
        does not move with the slide)."""
        return self.points(ext_m)

    def length_m(self, ext_m: float = 0.0) -> float:
        return self.points(ext_m)[-1][0]


GEO = Geometry()


# --- Braden's measured Conn 88H: a second bore, beside today's (TROMBONE_PLAN.md "The 88H") ----
#
# docs/fable/TROMBONE_ENDS_FABLE.md problem 3: resonance 2 is set by the slide's proportions and
# the back, and today's bore is three sources joined. The one trombone with both a measured bore
# and a measured impedance is Braden's 88H (Braden 2006, Edinburgh PhD thesis; the numbers in
# data/datasheets/braden_2006_trombones.json):
# - the slide: Table 5.1's "Main slide", 139.439 cm of r 6.95 mm (no wider crook), the leadpipe's
#   end r 6.64 mm and the front 26.145 cm from the rim (its "Mouthpiece & lead-pipe": its two
#   radii and its length only);
# - the back: Fig. 9.5's measured bore from the slide's end (165.23 cm from the rim): the
#   neckpipe, the tuning slide, the sleeve, the bell, to the mouth at 272.03 cm (r 108.5 mm).
# Provisional (model knowledge), with each value below: the mouthpiece's shape, the leadpipe's
# taper between the table's two radii, where the slide's outer tubes go and their radius.

BRADEN_PATH = ROOT / "data" / "datasheets" / "braden_2006_trombones.json"
H88_FRONT_M = 0.26145  # Table 5.1: the mouthpiece and the leadpipe, rim to the slide
H88_LEADPIPE_END_R_M = 6.64e-3  # Table 5.1: the leadpipe's end (then a step to the slide)
H88_SLIDE_M = 1.39439  # Table 5.1: the main slide in first position
H88_SLIDE_R_M = 6.95e-3  # Table 5.1: 0.695 cm (the 88H's 0.547 in. bore)
H88_SLIDE_END_CM = 165.23  # Fig. 9.5: the measured back from here
# The outer slide tubes' air past the inner tubes, as on today's bore: the radius 0.3 mm over the
# inner tube's (Smyth & Scott's 7.2 over 6.9 mm, provisional for the 88H), the two of them either
# side of the crook, which is taken as today's 17.7 cm at the slide's middle (provisional: model
# knowledge; Table 5.1 gives the slide as one cylinder).
H88_OUTER_R_M = H88_SLIDE_R_M + (OUTER_R_M - INNER_R_M)
H88_CROOK_M = CROOK_M
# The mouthpiece (provisional, model knowledge): the bowl of docs/fable/trombone_ends/e5c_cup12.py
# from today's 25.4 mm rim, held to the two measured numbers of a tenor mouthpiece, a cup of
# 10-12 cm^3 and a popping frequency of 500-535 Hz (a Denis Wick 7AL: 12 cm^3, 535 Hz alone;
# Campbell, Gilbert & Myers 2021, as given in Woodhouse, Euphonics 11.5.2, web:
# https://euphonics.org/11-5-2-modelling-a-brass-mouthpiece/): 11 cm^3 (the middle), the
# throat 7.30 mm across (a Denis Wick 5AL's, web: guitarcenter.com's listing, as Fable's search
# returned it), the exit r 5.5 mm and the length 80 mm (design: the popping frequency in the band's
# middle, ~522 Hz; scripts/brass/trombone_bore.py braden prints it).
H88_CUP_CM3 = 11.0
H88_THROAT_R_MM = 3.65
H88_EXIT_R_MM = 5.5
H88_MOUTHPIECE_LEN_MM = 80.0
# The bowl's shape as shares of its depth (e5c_cup12.py ``bowl``: radius mm)
_BOWL = ((0.0, 12.7), (0.15, 12.6), (0.36, 12.0), (0.57, 10.6), (0.75, 8.4), (0.89, 5.5))


def bowl_mm(depth_mm: float, throat_mm: float = H88_THROAT_R_MM, exit_mm: float = H88_EXIT_R_MM,
            total_mm: float = H88_MOUTHPIECE_LEN_MM) -> list[tuple[float, float]]:  # fmt: skip
    """A bowl from the rim to a 3 mm throat, then a conical backbore (e5c_cup12.py's)."""
    pts = [(s * depth_mm, r) for s, r in _BOWL if r > throat_mm + 0.3]
    pts.append((0.97 * depth_mm, throat_mm + 0.3))
    pts.append((depth_mm, throat_mm))
    pts.append((depth_mm + 3.0, throat_mm))
    pts.append((total_mm, exit_mm))
    return pts


def cup_of(t) -> float:
    """A mouthpiece's cup (``(mm, r mm)`` points) to its narrowest point, cm^3."""
    v = 0.0
    k_throat = min(range(len(t)), key=lambda k: t[k][1])
    for (x0, r0), (x1, r1) in zip(t[: k_throat + 1], t[1 : k_throat + 1], strict=False):
        v += math.pi * (x1 - x0) / 3 * (r0 * r0 + r0 * r1 + r1 * r1)
    return v * 1e-3


def h88_mouthpiece_mm(cup_cm3: float = H88_CUP_CM3) -> tuple[tuple[float, float], ...]:
    """The bowl's depth solved for the cup's volume (bisection)."""
    lo, hi = 8.0, 70.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if cup_of(bowl_mm(mid)) < cup_cm3:
            lo = mid
        else:
            hi = mid
    return tuple(bowl_mm(0.5 * (lo + hi)))


def _h88_back() -> tuple[tuple[float, float], ...]:
    """Fig. 9.5's measured 88H from the slide's end to the bell's mouth: (x m from the slide's
    end, r m) (docs/fable/trombone_ends/e3_res2.py's ``braden_measured_back``)."""
    import json

    fig = json.loads(BRADEN_PATH.read_text(encoding="utf-8"))["fig9_5_88h_bore_target_cm"]
    mid = [(x, r) for x, r in fig["middle"] if H88_SLIDE_END_CM - 0.01 <= x <= 221.13]
    bell = [(x, r) for x, r in fig["bell"] if x >= 221.14]
    pts = mid + bell
    x0 = pts[0][0]
    out, last = [], -1.0
    for x, r in pts:
        xm = (x - x0) * 1e-2
        if xm <= last:  # a step in the bore as a 1 mm taper (today's way)
            xm = last + STEP_M
        out.append((xm, r * 1e-2))
        last = xm
    return tuple(out)


@dataclass(frozen=True)
class Braden88H(Geometry):
    """Braden's measured Conn 88H (the bore above) with a provisional mouthpiece: the same
    interface as ``Geometry`` (``tuning_m`` pulls the tuning slide, the cone in Fig. 9.5's back,
    at its middle)."""

    cup_cm3: float = H88_CUP_CM3

    def mouthpiece_mm(self) -> tuple[tuple[float, float], ...]:
        return h88_mouthpiece_mm(self.cup_cm3)

    def front(self) -> list[tuple[float, float]]:
        pts = [(x * 1e-3, r * 1e-3) for x, r in self.mouthpiece_mm()]
        # the leadpipe's end, then its step to the slide's bore as a 1 mm taper (today's way)
        pts += [(H88_FRONT_M - STEP_M, H88_LEADPIPE_END_R_M), (H88_FRONT_M, H88_SLIDE_R_M)]
        return pts

    def slide_points(self, ext_m: float) -> list[tuple[float, float]]:
        e = max(float(ext_m), 0.0) + self.gap_m
        s = STEP_M
        a = 0.5 * (H88_SLIDE_M - H88_CROOK_M)  # the first inner tube, from the leadpipe
        pts = [(0.0, H88_SLIDE_R_M), (a, H88_SLIDE_R_M)]
        x = a
        if e > 2 * s:
            pts += [(x + s, H88_OUTER_R_M), (x + e, H88_OUTER_R_M)]
            x += e
        pts += [(x + s, H88_SLIDE_R_M), (x + H88_CROOK_M, H88_SLIDE_R_M)]
        x += H88_CROOK_M
        if e > 2 * s:
            pts += [(x + s, H88_OUTER_R_M), (x + e, H88_OUTER_R_M)]
            x += e
        pts += [(x + s, H88_SLIDE_R_M), (x + a, H88_SLIDE_R_M)]
        return pts

    def back(self) -> list[tuple[float, float]]:
        pts = list(_h88_back())
        pull = 2 * self.tuning_m
        if pull <= 0:
            return pts
        # the tuning slide: Fig. 9.5's cone from 192.42 cm (r 7.55 mm) to 214.52 cm (9.90 mm)
        a, b = (192.42 - H88_SLIDE_END_CM) * 1e-2, (214.52 - H88_SLIDE_END_CM) * 1e-2
        mid = 0.5 * (a + b)
        r_mid = float(np.interp(mid, [p[0] for p in pts], [p[1] for p in pts]))
        out = [p for p in pts if p[0] < mid] + [(mid, r_mid), (mid + pull, r_mid)]
        out += [(x + pull, r) for x, r in pts if x > mid]
        return out


GEO_88H = Braden88H()


def cup_cm3() -> float:
    """The mouthpiece's cup to its narrowest point."""
    t = MOUTHPIECE_MM
    v = 0.0
    k_throat = min(range(len(t)), key=lambda k: t[k][1])
    for (x0, r0), (x1, r1) in zip(t[: k_throat + 1], t[1 : k_throat + 1], strict=False):
        v += math.pi * (x1 - x0) / 3 * (r0 * r0 + r0 * r1 + r1 * r1)
    return v * 1e-3


def bell_profile_np() -> tuple[np.ndarray, np.ndarray]:
    return np.array([p[0] for p in BELL]), np.array([p[1] for p in BELL])


__all__ = [
    "BELL", "BELL_M", "BELL_R_M", "CROOK_M", "FUNDAMENTAL_MIDI", "GEO", "Geometry", "INNER_1_M",
    "INNER_2_M", "LEADPIPE_M", "MOUTHPIECE_MM", "NAMES", "OUTER_MAX_M", "POSITIONS", "SOURCE",
    "cents", "cup_cm3", "midi_of", "name_of", "nominal_hz",
]  # fmt: skip
