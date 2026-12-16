"""The cello (docs/strings/CELLO_PLAN.md; docs/strings/BOWED_STRINGS_PLAN.md "The cello"): the
violin's engine and player with the cello's strings, body, bow and left hand, each value with its
source. ``simulate`` / ``perform`` as ``violin``'s.

The replica (BOWED_STRINGS_PLAN.md "replicate, then relax"): built from its sources as far as they
go, the gaps filled from the violin's values scaled by physics and marked so. Sources:
- **M16** Mansour, *The bowed string and its playability: theory, simulation and analysis*, PhD
  thesis, McGill 2016: Table 2.1, a D'Addario Kaplan Solutions set (KS510 4/4M) on a 690 mm
  string length: tensions, masses per length, bending stiffness, Valette's loss coefficients (Q
  of the first 30 modes over 7 sets on a granite base: the strings' own losses); sec. 3.3, the
  torsion (Q 34; the fundamental 758 Hz on the D, 300 Hz on the C; impedance 1.8 / 2.6 kg/s);
  Table 3.1, the cello bow (290 hairs at 70 N); the wolf as one mode (172 Hz, Q 40, 120 g).
- **ZW14** Zhang & Woodhouse, "Reliability of the input admittance of bowed-string instruments
  measured by the hammer method", JASA 136 (2014): a cello's wolf-causing mode 171.7-176.5 Hz
  by support, **175.1 Hz, Q 13.4 held by a player**.
- **ZWS16** Zhang, Woodhouse & Stoppani, "Motion of the cello bridge", JASA 140 (2016): A0 ~97
  Hz, the body mode 173 Hz, peaks 200, 209, 281 Hz, the bridge's first resonance ~1.2 kHz
  (1.2-1.5 kHz over three cellos).
- **I08** Inácio's thesis (2008) via Gourc et al., JSV 2022: a cello's main resonance 196 Hz,
  damping ratio 0.7 %, its other peaks ~2 %.
- **W18** Wofford, *Study of the interaction between the musician and the instrument*, PhD
  thesis, Sorbonne 2018: one professional cellist over 1297 notes: force 1.7 +- 0.7 N, speed
  0.34 +- 0.11 m/s, bow-bridge distance 70 +- 9 mm; the bow's ribbon ~610 x 10 mm, 175-200
  hairs; a vibrato width of 28 cents.
- **URMP** Li et al., IEEE Trans. Multimedia 2019: the dataset's cellists (scripts/strings/
  cello_vibrato_urmp.py: 223 notes with vibrato, 5.57 Hz, half swing 13.5 cents).
- **May26** Mayer & Pàmies-Vilà, Forum Acusticum 2026: a maple cello bridge 23.6 g.
"""

from __future__ import annotations

import json
import math
from contextlib import contextmanager
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

from tutti.strings.violin import body as bd
from tutti.strings.violin import engine as en
from tutti.strings.violin import fd, player
from tutti.strings.violin import violin as vn
from tutti.woodwind.air import Event

LENGTH_M = 0.69  # M16 Table 2.1 (W18 measured at 690 mm too)
OPEN_MIDI = (36, 43, 50, 57)  # C2 G2 D3 A3
OPEN_HZ = tuple(440.0 * 2 ** ((m - 69) / 12) for m in OPEN_MIDI)


@dataclass(frozen=True)
class StringSpec:
    name: str
    rho_l: float  # kg/m
    ei: float  # N m^2
    eta_f: float  # Valette's internal friction (M16 eq. 2.24)
    eta_b: float  # Valette's bending (visco- / thermoelastic) loss
    eta_a: float  # Valette's air loss, 1/s (taken over omega_n)
    source: str


# M16 Table 2.1 (C G D A). The tension follows from the mass, the length and the pitch (M16's own
# tensions 131.5 / 135.5 / 135.9 / 171 N agree within 0.3 %).
STRINGS = (
    StringSpec("C", 16.14e-3, 6.20e-4, 12e-5, 4.7e-2, 0.07, "M16 Table 2.1 (Kaplan Solutions C2)"),
    StringSpec("G", 7.40e-3, 1.88e-4, 20e-5, 13e-2, 0.04, "M16 Table 2.1 (Kaplan Solutions G2)"),
    StringSpec("D", 3.31e-3, 2.48e-4, 23e-5, 12.5e-2, 0.11, "M16 Table 2.1 (Kaplan Solutions D3)"),
    StringSpec("A", 1.85e-3, 3.26e-4, 22e-5, 11.4e-2, 0.12, "M16 Table 2.1 (Kaplan Solutions A3)"),
)
# The scheme's loss has two terms (``fd.losses``: a T60 at two frequencies); Valette's Q (M16 eq.
# 2.24) peaks at the 2nd-3rd mode and falls as f^-1..-2 above. Taken at the fundamental and at
# ``LOSS_F2_HZ``: between them the scheme's T60 is within ~25 % of Valette's (scripts/strings/
# cello_strings.py), above it the scheme's loss grows slower than Valette's (the C at 4 kHz: T60
# 0.13 s against 0.05 s). 2 kHz: the middle of a bowed corner's energy above the body's bands.
LOSS_F2_HZ = 2000.0


def valette_q(s: StringSpec, tension_n: float, f_hz: float) -> float:
    """M16 eq. 2.24 at a frequency (the wavenumber from the stiff string's dispersion)."""
    c2 = tension_n / s.rho_l
    kap2 = s.ei / s.rho_l
    w = 2 * math.pi * f_hz
    k2 = (-c2 + math.sqrt(c2 * c2 + 4 * kap2 * w * w)) / (2 * kap2)
    num = tension_n + s.ei * k2
    den = tension_n * (s.eta_f + s.eta_a / w) + s.ei * s.eta_b * k2
    return num / den


def t60_s(s: StringSpec, tension_n: float, f_hz: float) -> float:
    return 6.91 * valette_q(s, tension_n, f_hz) / (math.pi * f_hz)


@dataclass(frozen=True)
class TorsionSpec:
    speed_ratio: float  # torsional / transverse wave speed
    mass_frac: float  # the surface's mass per length I / r^2, over rho_l
    q: float
    source: str


# M16 sec. 3.3: the torsional fundamental over the transverse one, and the torsional impedance
# Z_T = mass_frac * speed_ratio * Z0, so mass_frac = Z_T / (speed_ratio Z0).
TORSION = (
    TorsionSpec(
        300.0 / 65.4, 2.6 / (300.0 / 65.4 * 1.46), 34.0, "M16 sec. 3.3 (C2: 300 Hz, 2.6 kg/s, Q 34)"
    ),
    TorsionSpec(
        4.9,
        0.45,
        34.0,
        "provisional: between M16's C and D (Mores 2019's steel G 5.54, Matusiak 2024's "
        "Dominant G 6.2)",
    ),
    TorsionSpec(
        758.0 / 146.8,
        1.8 / (758.0 / 146.8 * 0.67),
        34.0,
        "M16 sec. 3.3 (D3: 758 Hz, 1.8 kg/s, Q 34)",
    ),
    TorsionSpec(
        7.0,
        0.5,
        34.0,
        "provisional: a lightly wound steel core (a solid wire 10.4; I / r^2 = rho_l / 2), Q M16's",
    ),
)
# Off, like the violin's (session 5 tried it: with the "g04" law and the compliant hair the bowed
# pitch is bistable against the bow's place, which the torsion takes away on a steady bow, but with
# the natural player the tone set's G and C notes went rougher: mf G2 0.6 -> 15 %, ff B2 on the C
# 1.4 -> 20 %, the G's measured speed ratios (Mores 5.54, Matusiak 6.2) no better; CELLO_PLAN.md
# "The friction law")
TORSION_ON = False

FRICTION = vn.FRICTION  # S08's hyperbolic rosin: mu_s 0.8, mu_d 0.4 (Percival 2013's cello bounds
# 0.8-1.2 / 0.3-0.5; one rosin for both instruments)

# The bow (W18 / M16): the ribbon's 10 mm; the hair's longitudinal stiffness at the bow's middle E A
# (1 / L1 + 1 / L2) from the violin's per hair (``violin.HAIR_K_N_M``: ~160 hairs over 0.65 m) with
# W18's ~190 hairs over 0.61 m: provisional, scaled.
RIBBON_WIDTH_M = 0.010
BOW_HAIR_M = 0.61  # W18: the ribbon ~610 mm
BOW_HAIRS = 190  # W18: 175-200 (M16's bow: 290)
HAIR_K_N_M = vn.HAIR_K_N_M * (BOW_HAIRS / 160) * (0.65 / BOW_HAIR_M)
# the thermal kernel's contact (``thermal.kernel``'s disc at a force): W18's mean bow force
THERMAL_FORCE_N = 1.7
THERMAL_SPEED_M_S = 0.34  # W18's mean speed, when a run gives none
BOW = "full"
# the contact's friction against its temperature: W03's slope carried below its 0.35 floor
# (``thermal.law`` "g04", Galluzzo 2004's remedy for the overheating contact; the violin keeps
# "w03")
THERMAL_LAW = "g04"

# The stop (CELLO_PLAN.md "The ring", session 9): a Kelvin-Voigt end on the string, 10 mm wide
# (provisional: a cellist's fingertip on the thicker strings). Sessions 1-8 used the violin's finger
# (S08's violin D) with its stiffness times the strings' tension ratio: k 2.6e5 N/m, r 30 kg/s. Its
# corner k / r sat at ~1.4 kHz, so below it the absorption fell as omega^2 and the stopped notes'
# low partials rang 3-7 x too long (125-250 Hz: 4.5-12 dB/s, Iowa's 31-39, the Philharmonia
# cellist's 58-66; scripts/strings/cello_ring.py): the pizzicato "very open ... almost like a
# fretted instrument" (the user). The references' stopped-minus-open loss is about flat in dB/s over
# the partials: a stop whose corner (~80 Hz) lies under the notes, absorbing ~4 Z0 / r above it.
# Swept k 3-8e4, r 60-150 (reports/strings/cello/ring/): this one gives Iowa's stopped T20 x 0.71
# (was x 1.68), the cellist's p pizzicato +2.9 dB at 0.3 s (was +6.8), single stopped notes on
# Iowa's decay; it absorbs less than the old stop at the Helmholtz corner's frequencies (2-4 kHz).
# Heard against the old stop and adopted by the user (2026-12-08: "stop9 sounds proper"). design:
# fitted to Iowa's and the Philharmonia cellist's stopped pizzicato decays (one stop for the four
# strings: the C's stopped notes still ring x 1.3-1.6 of Iowa's, the D's and A's x 0.6-0.8).
FINGER = en.Finger(k_n_m=5.0e4, r_n_s_m=100.0, width_m=0.010)

# The plucking fingertip: the violin's (``violin.PLUCK``), a wider pad on the thicker strings
# (provisional), its slipping phase 1.6 ms (the violin's 0.8, fitted on Iowa's violin; guitarists
# ~0.5, harpists 3: Chadefaux 2012): with the place (``PIZZ_X_M``) it brings the first 100 ms's
# spectral centroid within 0.4 harmonics of Iowa's cello pizzicato (13 notes at mf; 0.8 ms at
# the violin's scaled place: +1.9 harmonics, too bright). Design: fitted, CELLO_PLAN.md CE6.
PLUCK = en.Pluck(k_n_m=vn.PLUCK.k_n_m, r_n_s_m=vn.PLUCK.r_n_s_m, width_m=0.012, slip_s=1.6e-3)

# The struck stick (col legno battuto, CELLO_PLAN.md "Col legno"; ``engine.Strike``). The stick
# bends (EI ~6 N m^2: pernambuco's E ~25 GPa along the grain, a ~8.5 mm round stick; lateral
# stiffness ~450 N/m at mid-bow), so over a contact of ~1 ms only its mass within a bending wave's
# reach (~170 m/s at 500 Hz, ~0.08 kg/m: +-0.17 m) takes part, ~15-30 g, not the pivoted bow's J /
# r^2 (~54 g at mid-bow). The contact squeezes the wood across its grain (E ~1.6 GPa): a Hertz
# contact of crossed cylinders (the stick's 4.25 mm radius, the string's ~0.6 mm, R = sqrt(R1 R2)),
# F = 4/3 E sqrt(R) d^1.5, linearized near 2 N: ~3.5e5 N/m; its damping 0.1 of critical on the
# mass. All provisional (model knowledge of the bow's wood and size); the width the grid's (the
# real patch is under a mm). Against the Philharmonia cellist's 18 battuto notes
# (scripts/strings/cello_col_legno.py) that stick is too dark: its 9 ms contact (the mass on the
# string's spring T / x + T / (L - x), the bridge 72 mm away) leaves the fundamental the strongest
# (h1 0 dB re the strongest harmonic, his -7.9; the centroid 1.8 harmonics, his 2.65). The mass
# that takes part is ~1 g (design: fitted, 20 / 8 / 3 / 1 g: centroid 1.78 / 2.0 / 2.0 / 2.67, h1
# 0 / 0 / -0.9 / -8.6 dB): the hair touching first (a segment of the ~5 g ribbon) or the stick's
# tip, not the stick's middle. The contact's stiffness doesn't matter (1e4-3.5e5 N/m the same
# within 0.1 harmonics): the string's own compliance sets the contact.
STRIKE = en.Strike(mass_kg=0.001, k_n_m=3.5e5, r_n_s_m=17.0, width_m=0.008)

# The bow striking (CELLO_PLAN.md "Col legno", the user 2026-12-08: "the stick is obviously the
# bow"; ``struck_bow``, ``engine.StruckBow``): the cello bow (Woolhouse's taper, G12's wood, ~80 g,
# held at the frog) struck with its stick at ``BATTUTO_BOW_X_M`` from the frog end onto the string,
# normal to the top: the vertical polarization, driving the body by its own vertical answer
# (``vertical_gains``). ``BATTUTO_BOW`` False: the point mass ``STRIKE`` (session 9's, superseded).
BATTUTO_BOW = True
BATTUTO_BOW_X_M = 0.35  # provisional: about the hair's middle (cello.py's spiccato point 0.30 m)

# The body's answer to a push down the bridge (CELLO_PLAN.md "The body's boom"; the user,
# 2026-12-09: "it's just a boom", estimate it and tune it by ear). A push from the side rocks the
# bridge, the feet opposed; a push down moves both feet together. Each mode's drive by it, over the
# rocking's, is g = (s / 2H)(1 + r) / (1 - r), r its treble foot's motion over the bass foot's
# (measured by Zhang & Woodhouse, not to hand). Estimated: A0 (the air with the top breathing, the
# feet together) ``VERTICAL_A0_RATIO`` times every other mode's one g; that g is solved so the top's
# static stiffness under the feet is Paupy et al. 2025's (Archives of Acoustics 50(2), Table 3, a
# cello loaded by springs to its strings' deflection: bass foot 75, treble foot 171 kN/m, in
# parallel 246; ours under the violin's c 0.2 was 3.7 MN/m). The ratio is the ear's; 3 gives his
# boom (A0's band re the strongest harmonic, median -4.0 dB, his -3.2; 1 -15.5, 4 -0.2), A0's g
# then 1.83, the rest's 0.61 (r ~0.6 and ~0.16 at s / 2H ~0.44, provisional: model knowledge of a
# cello bridge's ~75 mm feet and ~85 mm height).
VERTICAL_STIFFNESS_N_M = 75e3 + 171e3
VERTICAL_A0_RATIO = 3.0
# The bridge's bounce (its top on its legs, along its height), between the strings and the feet:
# on a violin's bridge the in-plane modes are ~3 kHz rocking and ~6 kHz bouncing (provisional:
# model knowledge), so the cello's ~2 x its rocking (BRIDGE_HZ 1.09 kHz). His battuto attacks ring
# at ~2.5 kHz (0.40 ms in his C3 and E4's 2-12 kHz band, decaying to Q ~22), which his arco,
# spiccato and pizz attacks (1.8-2.2 kHz, the body's) don't: a push down drives it, a bow across
# doesn't. 2.5 kHz, Q 20 (design: fitted to his battuto rings); the top's mass the rocking fit's.
BRIDGE_BOUNCE_HZ = 2500.0
BRIDGE_BOUNCE_Q = 20.0


def vertical_gains(modes: list[bd.Mode]) -> list[float]:
    """Each mode's drive by a vertical force at the feet over the horizontal one's (``Body.bv``)."""
    comp = [1.0 / (m.mass_kg * (2 * math.pi * m.f_hz) ** 2) for m in modes]
    ratio = [VERTICAL_A0_RATIO if m.name == "A0" else 1.0 for m in modes]
    total = sum(c * r * r for c, r in zip(comp, ratio, strict=True))
    g = math.sqrt(1.0 / (VERTICAL_STIFFNESS_N_M * total))
    return [g * r for r in ratio]


# the stick sliding while it is down: the wood's friction across the string (tratto's wood on
# metal, ``TRATTO_WOOD``) and the winding's turns along it (``struck_bow.LATERAL_RATIO`` ...). Off:
# at a player's speeds the turns give no rasp (CELLO_PLAN.md "The rasp"); kept for the wood's grain.
BATTUTO_SLIDE = False
_STRUCK: dict = {}


def struck_bow():
    """The struck bow's model for the engine (built once per setting)."""
    from tutti.strings.violin import struck_bow as sb

    key = (BATTUTO_BOW_X_M, sb.ANGLE_RAD, sb.RESTITUTION, sb.HELD_Q, sb.GRIP_K_N_M,
           BATTUTO_SLIDE, sb.LATERAL_RATIO, sb.SKEW_RAD, sb.RIDGE_DEPTH, sb.WIRE_D_M,
           sb.WOOD_E_ACROSS_PA, sb.CONTACT_SOFTNESS)  # fmt: skip
    if key not in _STRUCK:
        wood = en.Friction(TRATTO_WOOD[0], TRATTO_WOOD[1], FRICTION.v0_m_s)
        _STRUCK[key] = sb.strike_model(
            sb.cello_bow(), BATTUTO_BOW_X_M, en.FS_SIM, wood if BATTUTO_SLIDE else None
        )
    return _STRUCK[key]


# Col legno tratto (CELLO_PLAN.md "Col legno"; ``simulate(tratto=True)``): the stick drawn on
# the string with a few of the hairs, so the friction is wood's on the string (dry, no rosin:
# wood on metal 0.2-0.6 static, the kinetic a little under it; provisional: model knowledge of
# engineering friction tables, 0.4 / 0.3) mixed with the rosin's (``FRICTION``) by the hairs'
# share ``TRATTO_HAIR``, the curve's speed scale the rosin's, on the ribbon without the rosin's
# heat (the thermal law is rosin's). The share is design: fitted against the Philharmonia cellist's
# tratto phrase re his ordinary notes (scripts/strings/cello_articulations.py notes --kinds tratto,
# 8 pitches; his centroid x 0.99, h1 -0.8 dB, the floor +1.6 dB): 0 / 0.2 / 0.5 / 0.8 / 1 -> x 1.28
# / 1.47 / 1.21 / 1.04 / 1.07, h1 -20.8 / -12.1 / -10.4 / -3.9 / -5.1, the floor +1.1 / +3.3 /
# +3.9 / +4.8 / +6.2: the wood alone loses the fundamental (its narrow stick-slip window), and the rest of
# the gap at 0.8 is the heat-free ribbon's own roughness (1, rosin only, has it too).
TRATTO_WOOD = (0.4, 0.3)
TRATTO_HAIR = 0.8


def tratto_friction() -> en.Friction:
    """The friction curve of the stick with ``TRATTO_HAIR`` of the hairs."""
    h = TRATTO_HAIR
    mu_s = h * FRICTION.mu_s + (1 - h) * TRATTO_WOOD[0]
    mu_d = h * FRICTION.mu_d + (1 - h) * TRATTO_WOOD[1]
    return en.Friction(mu_s, mu_d, FRICTION.v0_m_s)


# The body seen from the bridge (``body.state_space``: modes driven through the bridge's rocking).
# The signature modes' frequencies and Qs from the measured peaks (ZW14, ZWS16, I08); since session
# 7 the masses fitted to two measured cellos' horizontal bridge mobility (Wofford 2018 Figs. 2.9 /
# 2.10, digitized from the thesis' vector paths: data/datasheets/wofford_2018_fig2_9_mobility_a.csv,
# ..._fig2_10_mobility_b.csv) by scripts/strings/cello_body_fit.py mobility: the third octaves
# 63 Hz-5 kHz 7.8 -> 2.8 dB rms from their power mean (the two cellos 3.2 dB apart in shape),
# CELLO_PLAN.md "The body and its radiation". Before: M16's illustrative wolf and a bridge from the
# violin's, which the outside opinion found 13 dB and 3-4 x off their sources.
WOLF_HZ = 175.1  # ZW14, held by a player
WOLF_Q = 13.4  # ZW14, held by a player
# the wolf mode's mass at the bridge's top: fitted with its coupled peak held at ZW14 Table II's
# -25.0 dB re 1 m/(s N) (held by a player; -25.3 reached). M16's measured cello: 0.31 kg; the 0.12
# kg used until session 7 was M16 / Mansour et al. 2017's one-mode wolf, assumed "to show the
# effect in a rather extreme form" (the peak then -11.9 dB)
WOLF_KG = 0.319


def _peak_mass(f_hz: float, q: float, peak_ratio: float) -> float:
    """The mass whose admittance peak Q / (m w) is ``peak_ratio`` of the wolf mode's."""
    y_wolf = WOLF_Q / (WOLF_KG * 2 * math.pi * WOLF_HZ)
    return q / (2 * math.pi * f_hz * peak_ratio * y_wolf)


# the bridge: the mass at its top, its rocking resonance on a rigid foot and Q, fitted to Wofford's
# mobilities (above): 8.9 g, 1.09 kHz, Q 2.1 (ZWS16's three cellos' first bridge resonance 1.2-1.5
# kHz in place; until session 7 16 g, the violin's 1.5 g times May26's 23.6 g bridge over a
# violin's 2.2 g, 1.2 kHz, Q 3: the mobility 6-7 dB under Wofford's at 1-2.5 kHz)
BRIDGE_KG = 8.86e-3
BRIDGE_HZ = 1093.0
BRIDGE_Q = 2.11


def _at_foot(name: str, f_hz: float, q: float, mass_kg: float, area_m2: float) -> bd.Mode:
    """A mode measured at the bridge's top (the sources' hammer at the bridge's corner) as the
    mode ``body.state_space`` drives through the bridge's foot: below the bridge's resonance the
    bridge moves with the top, so the top's mass is the mode's plus the bridge's. Without this
    the bridge's 16 g pulled the 175 Hz mode to 161 Hz (and the open D 23 cents flat)."""
    m = mass_kg - BRIDGE_KG
    r = math.sqrt(mass_kg / m)
    return bd.Mode(name, f_hz * r, q / r, m, area_m2)


# Areas: the statistical modes' rms the violin's (``violin.BODY``) times the cello's plate area over
# the violin's, (750 / 355 mm body lengths)^2 = 4.46 (provisional: model knowledge of the bodies'
# lengths), scaled by ``RADIATION``'s law. Since session 7 the signature modes' areas (``SIG_AREA_M2``)
# and the law are fitted to two measured cellos' radiativity (Wofford 2018 Fig. 2.8, the microphone
# 160 cm in front, horizontal force: data/datasheets/wofford_2018_fig2_8_radiativity.csv) by
# scripts/strings/cello_body_fit.py radiation: third octaves 63 Hz-5 kHz 3.0 dB rms from their power
# mean at 1 m (the law fitted to Iowa's player before: 20 dB, its high modes radiating more with
# frequency; now less above 1.2 kHz, slope 1.27). The signs are the fit's (the modes' shapes are
# not in the sources; every sign pattern was tried; starts trade the areas a little at the same
# 3.0 dB). A0's area is large because its mass at the bridge is (5.1 kg): what radiates is area /
# mass, and Wofford's A0 peak sets the mass. Left over: 99 Hz 7.5 dB over, 250 Hz 4.7 over,
# 630-800 Hz 3-6 under. Effective, bridge-referred areas at 1 m; the measurement's room is in them.
AREA_SCALE = (0.750 / 0.355) ** 2
SIG_AREA_M2 = {"A0": 2.3594, "B1-": 0.1716, "P200": 0.0735, "P209": -0.0965, "B1+": 0.126}
# The wolf mode's frequency at the foot over ``_at_foot``'s, so the coupled admittance peaks at
# WOLF_HZ (its neighbours P200 / P209 and A0 pull it ~3 % down): ``WOLF_TRIM``, found by
# ``_wolf_trim`` below.


# -- the wolf eliminator: a mass clamped on a string's afterlength (bridge to tailpiece), as
# cellists fit against the wolf. The string's tension holds it from both sides, T / a toward the
# bridge and T / b toward the tailpiece (a + b the afterlength; the mass slid to tune it), so it
# is a small resonator hung on the bridge: with the wolf mode a two-mass system, solved for its
# normal modes, each handed to the body with its effective mass at the bridge (the eliminator
# doesn't radiate: the modes keep the wolf's area). Its sleeve's rubber damps it (``q``).
AFTERLENGTH_M = LENGTH_M / 6  # provisional: model knowledge (luthiers' ~1/6 of the string)


@dataclass(frozen=True)
class Eliminator:
    mass_kg: float
    string: int  # whose afterlength (0 C .. 3 A)
    tuned_hz: float  # its own frequency where it is clamped (the place slid to)
    q: float  # its own damping (the sleeve's rubber)


def eliminator_place_m(e: Eliminator) -> float:
    """The clamp's distance from the bridge ``a`` giving ``e.tuned_hz``: T (1 / a + 1 / b) = m w^2,
    b = afterlength - a (the nearer root: a clamp near the bridge)."""
    t = STRINGS[e.string].rho_l * (2 * LENGTH_M * 440 * 2 ** ((OPEN_MIDI[e.string] - 69) / 12)) ** 2
    k = e.mass_kg * (2 * math.pi * e.tuned_hz) ** 2
    ln = AFTERLENGTH_M
    # T / a + T / (L - a) = k  ->  k a^2 - k L a + T L = 0
    disc = (k * ln) ** 2 - 4 * k * t * ln
    if disc < 0:
        raise ValueError(f"{e.tuned_hz} Hz is below the afterlength's lowest tuning")
    return (k * ln - math.sqrt(disc)) / (2 * k)


def with_eliminator(wolf: bd.Mode, e: Eliminator) -> tuple[bd.Mode, bd.Mode]:
    """The wolf mode (at the bridge's top) and the eliminator as two normal modes (proportional
    damping per mode: each mode's damping its share of the two dashpots)."""
    t = STRINGS[e.string].rho_l * (2 * LENGTH_M * 440 * 2 ** ((OPEN_MIDI[e.string] - 69) / 12)) ** 2
    a = eliminator_place_m(e)
    ka, kb = t / a, t / (AFTERLENGTH_M - a)
    w0 = 2 * math.pi * wolf.f_hz
    m1, m2 = wolf.mass_kg, e.mass_kg
    k1 = m1 * w0**2
    mm = np.diag([m1, m2])
    kk = np.array([[k1 + ka, -ka], [-ka, ka + kb]])
    wa = math.sqrt((ka + kb) / m2)
    cc = np.diag([m1 * w0 / wolf.q, m2 * wa / e.q])
    lam, vec = np.linalg.eig(np.linalg.solve(mm, kk))
    out = []
    for i in np.argsort(lam.real):
        phi = vec[:, i].real / vec[0, i].real  # the bridge's motion 1
        mu = float(phi @ mm @ phi)
        w = math.sqrt(lam[i].real)
        q = mu * w / float(phi @ cc @ phi)
        out.append(bd.Mode(f"{wolf.name}{'ab'[len(out)]}", w / (2 * math.pi), q, mu, wolf.area_m2))
    return out[0], out[1]


# The cello's: a brass 8.4 g (web: https://www.thomann.de/be/mberg_lupx_wolf_eliminator_ce_84g.htm,
# Mberg LupX CE; cellos' are sold at 3-13 g, web: https://www.swstrings.com/product/accessories/cello/WEC)
# on the G's afterlength (sold for the C or the G), slid as a cellist slides it, to where the wolf
# is least: held D#3-A3 on C / G / D at mf and f (scripts/strings/cello_wolf.py's marks), not clean
# 8 of 42 bare, 3 of 42 at 180, 185 or 190 Hz on the G or 185 on the C, F3 on the D no longer
# breaking to the octave, G3 (the upper split peak's note) clean; 185 Hz is the middle of that
# plateau, ~14 mm from the bridge (CELLO_PLAN.md CE3). Its sleeve's damping q 5: provisional,
# model knowledge (a rubber sleeve; the admittance's peak falls as q does, 15 -> 4). Off in
# session 4 (with W03's law it cleaned the wolf's own note and roughened its neighbours, and the
# user heard little difference); on again since session 5: with the "g04" law all 36 notes of the
# wolf report in Helmholtz (bare 32), F3 on the C at f 23.6 -> 2.9 % between the harmonics, the
# neighbours unchanged, and the user: "seems like it's doing something now which is good"
# (CELLO_PLAN.md "The friction law").
ELIMINATOR_FITTED = Eliminator(mass_kg=0.0084, string=1, tuned_hz=185.0, q=5.0)
ELIMINATOR: Eliminator | None = ELIMINATOR_FITTED


def _spec(wolf_trim: float, eliminator: Eliminator | None = None) -> bd.BodySpec:
    # the eliminator hangs on the bridge's top, where the sources measured the mode: the pair is
    # solved there, each of its modes then taken to the foot and trimmed as the bare mode
    top = bd.Mode("B1-", WOLF_HZ, WOLF_Q, WOLF_KG, SIG_AREA_M2["B1-"])
    pair = (top,) if eliminator is None else with_eliminator(top, eliminator)
    wolves = []
    for m in pair:
        f = _at_foot(m.name, m.f_hz, m.q, m.mass_kg, m.area_m2)
        wolves.append(bd.Mode(f.name, f.f_hz * wolf_trim, f.q * wolf_trim, f.mass_kg, f.area_m2))
    return _spec_with(tuple(wolves))


# A0's mass at the bridge's top. Until session 7 its peak a ninth of the wolf mode's (the violin's
# third put A0 within 1 Hz of the open G so strongly that the open G slipped twice per period; a
# bound from the bowing, CELLO_PLAN.md CE2). Since session 7 its peak at Wofford 2018's two cellos'
# own, -39.0 / -40.5 dB at 90-93 Hz (Figs. 2.9 / 2.10), their mean -39.75 dB (-39.9 reached; the
# old peak -32.3 dB), fitted with the rest by cello_body_fit.py mobility
A0_KG = 5.08


def _spec_with(wolf: bd.Mode | tuple[bd.Mode, ...]) -> bd.BodySpec:
    wolves = (wolf,) if isinstance(wolf, bd.Mode) else tuple(wolf)
    return bd.BodySpec(
        signature=(
            # A0, the air mode (ZWS16 ~97 Hz): Q the violin's (McLennan's 18), its mass ``A0_KG``
            _at_foot("A0", 97.0, 18.0, A0_KG, SIG_AREA_M2["A0"]),
            *wolves,
            # ZWS16's small peaks, I08's 2 % damping (Q 25), each a half of the wolf's peak
            # (provisional; the wolf's mass fitted with them), their areas fitted (``SIG_AREA_M2``)
            _at_foot("P200", 200.0, 25.0, _peak_mass(200.0, 25.0, 0.5), SIG_AREA_M2["P200"]),
            _at_foot("P209", 209.0, 25.0, _peak_mass(209.0, 25.0, 0.5), SIG_AREA_M2["P209"]),
            _at_foot("B1+", 281.0, 25.0, _peak_mass(281.0, 25.0, 0.5), SIG_AREA_M2["B1+"]),
        ),
        # the statistical modes: M16 fitted 67 modes over 90 Hz-2 kHz and 166 over 2-7 kHz (spacing
        # ~29-30 Hz); I08's ~2 % damping; a mode's mean effective mass at the bridge fitted to
        # Wofford's mobilities, 1.10 kg (until session 7 the violin's provisional 0.08 kg x 4.5)
        # (M16's fit stops at 7 kHz with its measurement; above, the violin's 12 kHz, provisional)
        stat_from_hz=320.0,
        stat_to_hz=12_000.0,
        spacing_hz=30.0,
        q_stat=25.0,
        mass_stat_kg=1.10,
        area_stat_m2=2.5e-3 * AREA_SCALE,
        bridge_mass_kg=BRIDGE_KG,
        bridge_f_hz=BRIDGE_HZ,
        bridge_q=BRIDGE_Q,
    )


# The statistical modes' draw (``body.unit_modes``: Rayleigh spacings, exponential mode shapes,
# signed Gaussian areas; one cello among many). Draw 1 left a 13-14 dB hole in the radiativity at
# 1.9-2 kHz and at 2.5 kHz (neighbours cancelling), heard as muffled (the user, 2026-12-08: "a
# little muffled like we're missing some top end"); all three recordings found the model 4-8 dB
# short there. Twelve draws, each with the radiation refitted to Philharmonia (Iowa and URMP held
# out): draw 10 best on every check (Philharmonia 2.6 / 2.3 / 1.6 dB rms at pp / mf / ff, draw 1
# 3.6 / 3.3 / 2.7; URMP 3.0, draw 1 3.8; 1.6-3.2 kHz within 2.2 dB of Philharmonia). design: chosen
# among draws (CELLO_PLAN.md "The body and its radiation").
BODY_UNIT = 10


def _wolf_peak_hz(spec: bd.BodySpec) -> float:
    f = np.linspace(150.0, 195.0, 451)
    y = np.abs(bd.admittance(bd.state_space(spec, bd.unit_modes(spec, BODY_UNIT)), f))
    return float(f[np.argmax(y)])


def _wolf_trim() -> float:
    trim = 1.0
    for _ in range(4):
        trim *= WOLF_HZ / _wolf_peak_hz(_spec(trim))
    return round(trim, 4)


WOLF_TRIM = 1.0081  # _wolf_trim() (test_cello.py checks it still lands the peak at WOLF_HZ)
BODY = _spec(WOLF_TRIM, ELIMINATOR)

# The radiation law over the provisional areas (``body.Radiation``): fitted to the Iowa MIS cello
# (CE4: scripts/strings/cello_tone.py fit -> config/strings/cello/radiation.json), or 1s (the areas
# as BODY gives them) without the file.
RADIATION_JSON = (
    Path(__file__).resolve().parents[3] / "config" / "strings" / "cello" / "radiation.json"
)


def _radiation() -> bd.Radiation:
    if not RADIATION_JSON.exists():
        return bd.Radiation(1.0, 1.0, 1.0, 1e9, 0.0, "provisional: the areas as BODY gives them")
    r = json.loads(RADIATION_JSON.read_text(encoding="utf-8"))
    return bd.Radiation(r["air"], r["plate"], r["stat"], r["knee_hz"], r["slope"], r["source"])


RADIATION = _radiation()


def body(
    unit: int | None = None, law: bd.Radiation | None = None, vertical: bool = False
) -> en.Body:
    """The cello's body: ``BODY``'s signature modes and one draw (``unit``) of its statistical
    ones, the areas scaled by ``law`` (``RADIATION``): A0 by ``air``, the other signature modes by
    ``plate``, the statistical ones by ``stat_scale``. ``vertical``: with its answer to a vertical
    force at the feet (``vertical_gains``)."""
    law = RADIATION if law is None else law
    modes = bd.unit_modes(BODY, BODY_UNIT if unit is None else unit)
    names = {m.name for m in BODY.signature}
    out = []
    for m in modes:
        if m.name == "A0":
            a = m.area_m2 * law.air
        elif m.name in names:
            a = m.area_m2 * law.plate
        else:
            a = m.area_m2 * law.stat_scale(m.f_hz)
        out.append(bd.Mode(m.name, m.f_hz, m.q, m.mass_kg, a))
    vt = None
    if vertical:
        vt = bd.Vertical(tuple(vertical_gains(out)), BRIDGE_KG, BRIDGE_BOUNCE_HZ, BRIDGE_BOUNCE_Q)
    return bd.state_space(BODY, out, vertical=vt)


def nominal_tensions_n() -> list[float]:
    """The strings' tensions on a rigid bridge (M16's)."""
    return [s.rho_l * (2 * LENGTH_M * f0) ** 2 for s, f0 in zip(STRINGS, OPEN_HZ, strict=True)]


# Tuned on the instrument (a cellist tunes the open strings by ear): the bridge's admittance at an
# open string's pitch moves its end, by T Re(Y / i w) (a compliance below a body mode lengthens the
# string, a mass above one shortens it), so each tension is set for the open string to sound in tune
# in situ. On a rigid bridge the open D sat under the 175 Hz mode and sounded 18 cents flat.
TUNE_IN_SITU = True


def _tuned(unit: int) -> tuple[float, ...]:
    key = (unit, BODY, LENGTH_M, STRINGS)
    if key in _TUNED_CACHE:
        return _TUNED_CACHE[key]
    b = body(unit)
    out = []
    for s, f0, t in zip(STRINGS, OPEN_HZ, nominal_tensions_n(), strict=True):
        w = 2 * math.pi * f0
        x_per_n = (bd.admittance(b, np.array([f0]))[0] / (1j * w)).real
        for _ in range(8):
            t = s.rho_l * (2 * (LENGTH_M + t * x_per_n) * f0) ** 2
        out.append(t)
    _TUNED_CACHE[key] = tuple(out)
    return _TUNED_CACHE[key]


_TUNED_CACHE: dict = {}


# Tuned by the bow (as a cellist tunes, bowing the open strings): bowed, an open string's Helmholtz
# period is set by its corner's round trip, whose partials meet the body's admittance each at its
# own end correction, so it sounds 8-13 cents from its free pitch on the C, G and A and +3 on the
# D. ``config/strings/cello/tuning.json`` (scripts/strings/cello_tuning.py) holds each string's
# tension factor over the in-situ tuning that puts its bowed mf open string at pitch.
TUNE_BY_BOW = True
TUNING_JSON = Path(__file__).resolve().parents[3] / "config" / "strings" / "cello" / "tuning.json"


def bow_tuning() -> tuple[float, ...]:
    if not TUNE_BY_BOW or not TUNING_JSON.exists():
        return (1.0,) * 4
    return tuple(json.loads(TUNING_JSON.read_text(encoding="utf-8"))["tension_factor"])


def tensions_n() -> list[float]:
    """The strings' tensions as tuned (``TUNE_IN_SITU``, ``TUNE_BY_BOW``) or nominal."""
    if not TUNE_IN_SITU:
        return nominal_tensions_n()
    return [t * k for t, k in zip(_tuned(BODY_UNIT), bow_tuning(), strict=True)]


def grids(fs: float = en.FS_SIM) -> list[fd.Grid]:
    out = []
    for s, f0, t in zip(STRINGS, OPEN_HZ, tensions_n(), strict=True):
        t60 = (f0, t60_s(s, t, f0), LOSS_F2_HZ, t60_s(s, t, LOSS_F2_HZ))
        out.append(fd.build(LENGTH_M, t, s.rho_l, s.ei, t60, fs))
    return out


def torsion_grids(fs: float = en.FS_SIM) -> list[fd.Grid]:
    out = []
    for s, ts, f0 in zip(STRINGS, TORSION, OPEN_HZ, strict=True):
        c = ts.speed_ratio * 2 * LENGTH_M * f0
        m = ts.mass_frac * s.rho_l
        f1 = c / (2 * LENGTH_M)
        t60 = 6.91 * ts.q / (math.pi * f1)
        out.append(fd.build(LENGTH_M, m * c * c, m, 0.0, (f1, t60, 4 * f1, t60 / 4), fs))
    return out


def impedances() -> tuple[float, ...]:
    """Each string's wave impedance sqrt(T rho_l), kg/s (M16: 1.46 / 1.00 / 0.67 / 0.56)."""
    return tuple(math.sqrt(t * s.rho_l) for t, s in zip(tensions_n(), STRINGS, strict=True))


# The per-string force: the impedance's ratio to the A's, to a power that falls with the dynamic.
# Schelleng's maximum force scales as Z0, his minimum as Z0 ** 2: soft playing sits near the
# minimum, loud near the maximum, so a player leaning on a heavy string by Z0 alone (the
# violin's ``player.STRING_FORCE`` "z0", its strings within 1.7 x of the A) falls under the
# minimum when soft. The cello's C is 2.6 x its A: on Z0 alone its open C at mf took a median
# 0.39 s from rest to Helmholtz (2 of 8 seeds never); Z0 ** 1.25 gives 0.12 s, none failing, no
# stopped mf note lost (1.5: 0.17 s). Kept to f and ff, 1.25 pushed the low strings toward the
# maximum: the held ff notes' Helmholtz share 77 -> 61 %, the wolf on the C at f spread from F3
# over D#3-F#3. So 1.25 up to mf's force, 1 from f's, log-interpolated on the bow's force
# (``_force_by_dynamic``; design: chosen inside Schelleng's 1-2, CELLO_PLAN.md CE5). Since session
# 4 0.85 from f's: the thermal bow's clean window at ff (a force sweep per string, CELLO_PLAN.md
# "Smoothness") is narrower on the C than Z0 gives (C 2.5-5 N, G 3.4-6, D 1.4-4, A 1-3.3), and
# Wofford 2018's cellist leans little on the low strings (mean C 1.8, G 1.9, D 1.7, A 1.6 N).
# Session 7 (docs/fable/CELLO_TONE_FABLE.md, "The notes' starts"): 1.25 / 0.85 were fitted to the
# time from rest to Helmholtz, a measure the user's ear overruled three times (it ranks by the
# pitch held after the start). With them the Bach's open G took 3.2 N at 15 cm/s (21 N s/m; W18's
# cellist 5.0). Now W18's small lean at mf, 0.25 (C 1.6, G 1.4, D 1.2, A 1.1 N with
# ``FORCE_SCALE``): the user heard the Bach so bowed "a million times better". Kept at pp and ff,
# it starved the low strings (the tone set: pp C / G at 0.2 N, 13 of 18 notes out of Helmholtz;
# ff C at 2.0 N, 5 of 10), Schelleng's minimum (~ Z0 ** 2) again. So a power per dynamic: pp 1,
# mf 0.25, f 0.6 (pp 4 of 42 out, from 16; ff 2 of 66, from 5; pp 11.2 dB under mf, Iowa's 12.1;
# 1.25 / 0.85 at the ends: the same counts with more force; scripts/strings/
# cello_force_power_probe.py, CELLO_PLAN.md "The cellist's bowing"). Design: inside Schelleng's
# 1-2 soft, 0.25 heard.
FORCE_Z_POWER = (1.0, 0.25, 0.6)  # at the map's pp, mf and f forces (A-referred, DYNAMICS_POINTS)


def force_scale() -> tuple[float, ...]:
    """The player's force per string relative to the A's, Z0 / Z0_A (``_force_by_dynamic``
    raises it toward ``FORCE_Z_POWER``'s pp power when soft)."""
    z = impedances()
    return tuple(zi / z[3] for zi in z)


def _force_by_dynamic(ctl: en.Controls) -> None:
    """Each string's force times (Z0 / Z0_A) ** (p - 1), p from ``FORCE_Z_POWER`` by the bow's
    force referred to the A (the strings' shares summed: a crossing doesn't read as softer),
    log-interpolated between the map's pp, mf and f forces and held beyond. mf's power holds down
    to mf's force times the stop's lowest factor (``_stop_force`` at ``BOW_KNEE_M``): a stopped
    mf note reads as softer than an open one, and would otherwise lean as a softer note."""
    zr = np.asarray(force_scale())
    f_a = (ctl.bow_force_n / zr[None, :]).sum(axis=1)
    pp, mf, f = (DYNAMICS_POINTS[i][2] for i in range(3))
    mf_lo = mf * (BOW_KNEE_M / LENGTH_M) ** STOP_FORCE_POWER
    nodes = np.log([pp, mf_lo, mf, f])
    p_pp, p_mf, p_f = FORCE_Z_POWER
    pw = np.interp(np.log(np.maximum(f_a, 1e-9)), nodes, [p_pp, p_mf, p_mf, p_f])
    ctl.bow_force_n = ctl.bow_force_n * zr[None, :] ** (pw[:, None] - 1.0)


def stop_correction_m():
    """How much nearer the bridge the cellist stops than the geometric place, per (string, offset
    in semitones): the stop's compliance lengthens the string, which a player corrects by ear (the
    violin's ``stop_correction_m`` counts only the change from its fitted finger). A Kelvin-Voigt
    end Z = r + k / (i omega) far above Z0 moves the string's end by (T / k) / (1 + (omega r /
    k)^2) at the note's fundamental: T / k while the spring dominates, less above the stop's
    corner k / r (CELLO_PLAN.md "The ring")."""
    ts = tensions_n()
    k, r = FINGER.k_n_m, FINGER.r_n_s_m

    def corr(string: int, offset: int) -> float:
        w = 2 * math.pi * OPEN_HZ[string] * 2 ** (offset / 12)
        return ts[string] / k / (1 + (w * r / k) ** 2)

    return corr


def set_finger(**kw: float) -> None:
    """Replace the stop's fields (``en.Finger``) for a study, the player's press -> damping map
    with them (``PROFILE``'s ``FINGER_FULL_R`` / ``FINGER_CLAMP_FROM``)."""
    global FINGER
    FINGER = replace(FINGER, **kw)
    PROFILE["FINGER_FULL_R"] = FINGER.r_n_s_m
    PROFILE["FINGER_CLAMP_FROM"] = FINGER.clamp_from


def bow_model(kind: str = BOW, speed_m_s: float | None = None) -> en.BowModel | None:
    """As ``violin.bow_model``, with the cello's hair and contact."""
    from tutti.strings.violin import thermal

    if kind == "point":
        return None
    if kind == "ribbon":
        return en.BowModel(width_m=RIBBON_WIDTH_M, hair_k_n_m=HAIR_K_N_M)
    if kind == "full":
        v = THERMAL_SPEED_M_S if speed_m_s is None else max(round(float(speed_m_s), 2), 0.02)
        return en.BowModel(
            width_m=RIBBON_WIDTH_M,
            hair_k_n_m=HAIR_K_N_M,
            thermal=thermal.kernel(force_n=THERMAL_FORCE_N, bow_speed_m_s=v),
            thermal_law=THERMAL_LAW,
            max_points=vn.RIBBON_POINTS,
        )
    raise ValueError(kind)


def bowing_speed(ctl: en.Controls) -> float:
    v = np.abs(ctl.bow_v_m_s)
    v = v[v > 0.02]
    return float(np.median(v)) if v.size else THERMAL_SPEED_M_S


# The engine: "rust" (crates/tutti-strings: the take built in Rust from the cello's spec as it
# stands, ``tutti.strings.spec.play``, bit for bit with "rust-direct"), "rust-direct" (Python
# builds the engine's model, ``engine_rust``; also what "rust" plays for a body draw ``unit``, a
# radiation ``law`` or anything the spec can't hold), or "python" (the reference; Rust agrees to
# rounding, tests/strings/test_bowed_rust.py). The cello's (the user's call, 2026-12-07: the body
# search's hundreds of renders; the spec's route 2026-12-10, docs/strings/STRINGS_RUST_PLAN.md SR5).
ENGINE = "rust"
# The player, as ``violin.PLAYER``: "rust" or "python" (the reference).
PLAYER = "rust"
# The stopping finger, as ``violin.FINGER_MODEL``: "pad" (the fingertip as a body and the board
# under it, ``tutti.strings.violin.pad``, docs/strings/FINGER_PLAN.md F5; the default since the
# user's ear, 2026-12-11; the steel strings' stretch is off, ``pad.STRETCH_ON``) or "press"
# (``FINGER`` alone on the player's press ramp).
FINGER_MODEL = "pad"
# The fingerboard under the stopping finger (``engine.Board``; the pad's only: the cello has no
# snap pizzicato yet): its end 0.11 m from the bridge (``PROFILE``'s TASTO_X_M: a 580 mm board on
# the 690 mm string), the strings' height over it there C 8.0, G 7.2, D 6.3, A 5.5 mm and at the
# nut 0.9 / 0.8 / 0.7 / 0.6 mm (provisional: model knowledge of a luthier's cello set-up for steel
# strings, A 5-5.5 and C 7.5-8 mm at the board's end; unmeasured); the contact the violin's (ebony
# under a string).
BOARD = en.Board(
    end_m=0.11,
    end_height_m=(8.0e-3, 7.2e-3, 6.3e-3, 5.5e-3),
    nut_height_m=(0.9e-3, 0.8e-3, 0.7e-3, 0.6e-3),
    k_n_m2=vn.BOARD.k_n_m2,
    r_n_s_m2=vn.BOARD.r_n_s_m2,
)

# The mute (docs/strings/CELLO_PLAN.md "The mute"): the violin's model (a mass on a compliant clip,
# ``body.with_mute``), fitted through this body to the Philharmonia cellist's con sordino notes re his
# ordinary ones (third-octave bands, 42 pairs; scripts/strings/cello_mute.py,
# reports/strings/cello/articulations/mute/fit.json). design: fitted (rms 1.78 dB over 630 Hz - 8 kHz;
# none 2.72, a rigid mass >= 2.92); the optimum is shallow (1.5-2 g, 2.5-2.8 kHz, Q 6-9 within 0.05 dB).
MUTE_KG = 0.002
MUTE_F_HZ = 2800.0
MUTE_Q = 6.0


def simulate(
    ctl: en.Controls,
    unit: int | None = None,
    torsion: bool | None = None,
    bow: str | None = None,
    law: bd.Radiation | None = None,
    engine: str | None = None,
    mute_kg: float = 0.0,
    tratto: bool = False,
) -> dict:
    """``mute_kg``: a mute on the bridge's top (``body.with_mute`` on MUTE_F_HZ / MUTE_Q; 0 none,
    ``MUTE_KG`` the fitted one). ``tratto``: col legno tratto (``tratto_friction`` on the
    ribbon, the whole take)."""
    engine = ENGINE if engine is None else engine
    if engine == "rust" and unit is None and law is None:
        from tutti.strings import spec

        try:
            return spec.play("cello", ctl, torsion=torsion, bow=bow, mute_kg=mute_kg, tratto=tratto)
        except spec.Unrepresentable:
            pass
    tor = TORSION_ON if torsion is None else torsion
    struck_v = bool(ctl.strikes) and BATTUTO_BOW  # the bow's push down: the vertical polarization
    extra: dict = {}
    # (the clamp plays with torsion and under the struck bow, as ``violin.simulate``)
    if FINGER_MODEL == "pad" and not tor and not struck_v:
        import sys

        from tutti.strings.violin import pad as _pad

        ctl, extra = _pad.extras(sys.modules[__name__], ctl, struck_v)
    return en.simulate(
        extra.pop("grids", None) or grids(),
        bd.with_mute(body(unit, law, struck_v), mute_kg, MUTE_F_HZ, MUTE_Q),
        tratto_friction() if tratto else FRICTION,
        (FINGER,) * 4,
        0.0,
        ctl,
        torsion=torsion_grids() if tor else None,
        bow_model=bow_model("ribbon" if tratto else BOW if bow is None else bow, bowing_speed(ctl)),
        pluck=PLUCK if ctl.pluck_string is not None else None,
        engine="rust" if engine == "rust-direct" else engine,
        strike=(struck_bow() if BATTUTO_BOW else STRIKE) if ctl.strikes else None,
        # the body's own vertical drive (c unused); the pad's: private to the finger
        vertical=extra.pop("vertical", 1.0 if struck_v else None),
        **extra,
    )


# -- the cellist: the violinist's player (``player``) with the cello's hand, bow and dynamics. The
# player keeps its values as module constants; ``playing`` sets the cello's for a call and puts
# the violin's back, so the violin renders bit for bit as before (tests/strings/test_cello.py).


def slip_starts(dv: np.ndarray, v_bow: float) -> np.ndarray:
    """The samples where slips start: ``dv`` (the relative velocity, signed along the bow) falls
    below -2 v_bow, and a slip counts again only once ``dv`` is back above -0.5 v_bow. A window
    opening mid-slip doesn't count that slip (it started before the window)."""
    starts, slipping = [], bool(dv.size) and bool(dv[0] < -0.5 * v_bow)
    below = dv < -2.0 * v_bow
    above = dv > -0.5 * v_bow
    for i in np.flatnonzero(below | above):
        if below[i] and not slipping:
            starts.append(i)
            slipping = True
        elif above[i]:
            slipping = False
    return np.asarray(starts, dtype=int)


def classify_motion(dv: np.ndarray, f0_hz: float, v_bow: float, fs: float = en.FS_SIM) -> str:
    """S08's classes (Helmholtz: one slip a period at the period's interval; multiple: more,
    regularly; raucous: irregular) with a slip's end required: a slip starts where the relative
    velocity ``dv`` (signed along the bow) falls below -2 v_bow and ends only when it is back near
    sticking (above -0.5 v_bow). The cello's thermal ribbon rounds a low string's slip into one
    broad dip with a shoulder near -2 v_bow, which a bare threshold counted twice (the first tone
    run's "multiple" at ff: Helmholtz on the waveform)."""
    period = fs / f0_hz
    st = slip_starts(dv, v_bow)
    per = st.size / (dv.size / period)
    if st.size < 3:
        return "decaying"
    iv = np.diff(st) / period
    if abs(per - 1) < 0.07 and np.mean(np.abs(iv - 1) < 0.1) > 0.9:
        return "helmholtz"
    if per > 1.07:
        return "multiple"
    return "raucous"


def finger_of(offset: int, base: int) -> int | None:
    """The cellist's finger for ``offset`` semitones with the hand at ``base`` (its first finger at
    base + 1, as ``player.finger_of``): a semitone a finger in the neck positions (1-2-3-4 span a
    minor third), the first finger's backward extension (base), the fourth's forward extension
    (base + 5: the first and second a whole tone apart). Duport 1806 via
    cache/sources/bowed_strings/cello/README.md topic 6 (the standard system; W18 ch. 2)."""
    return {0: 1, 1: 1, 2: 2, 3: 3, 4: 4, 5: 4}.get(offset - base)


# the resting fingers' places above base (``player.TETRA``): the closed hand, a semitone apart
TETRA = {1: 1, 2: 2, 3: 3, 4: 4}


# Dynamics: the violin's map (Schoonderwaldt's violinists, ``player.DYNAMICS_POINTS``) with the
# force scaled by the strings' impedance (BOWED_STRINGS_PLAN.md CE5): Schelleng's limits go as
# Z0 v / beta, so at the violinists' speeds and betas the cello's A (0.56 kg/s) takes its
# impedance over the violin's A (0.21 kg/s) times their force. Checked on W18: at mf the four
# strings' mean force (``force_scale``) is 1.8 N (W18: 1.7 +- 0.7 N); the speeds (0.18-0.40 m/s,
# W18 0.34 +- 0.11) kept. The bow's place is the cellist's, not the violinists': W18 measured
# 70 +- 9 mm from the bridge over 1297 notes, its per-note means only 66-74 mm: the cellist keeps a
# distance, where the violinists' map keeps beta, a share of the stopped length (the violin's ff
# beta, 0.06, put the cello's bow 41 mm off the open C, and stopped notes nearer still). So the
# map's fourth column is here a distance in metres (``BOW_X_M``) and ``_bow_length`` gives the
# player a unit length: mf / f on W18's mean (72 / 63 mm), pp / ff within 2 sd (88 / 58 mm,
# provisional: the spread over dynamics is not in W18; pp since session 5 at mf's 72 mm, below).
# Below ``BOW_KNEE_M`` (0.40 m, sessions 1-4's pp at beta 0.22) of speaking length the distance
# shrinks with the stop (high positions: the bow follows the shorter string, beta held under the
# player's 0.22, the fingerboard's end). Checked on the notes that slipped twice
# with the violin's betas (CELLO_PLAN.md CE5). Session 4: f and ff 15 % nearer the bridge (54 / 49
# mm; W18 18.8-102 mm over 1297 notes), as cellists play loud ("closer to the bridge, she tends to
# use more force and less bow speed", W18 9.3), with ``LOUD_FORCE``: Iowa's mf -> ff step back
# (4.4 dB, Iowa 4.7; 3.3 with the lighter force at 63 / 58 mm). Design (CELLO_PLAN.md "Smoothness").
BOW_X_M = (0.072, 0.072, 0.054, 0.049)
BOW_KNEE_M = 0.088 / player.BETA_RANGE[1]  # 0.40 m: sessions 1-4's pp distance at beta 0.22
_VIOLIN_BOW_LENGTH = player._bow_length


def _bow_length(speaking: np.ndarray, force: np.ndarray) -> np.ndarray:
    """The cellist's ``player._bow_length``: 1 (the map's distance as it is) down to a speaking
    length of ``BOW_KNEE_M``, then the stop's share of it; a new stop glides as the violin's."""
    return _VIOLIN_BOW_LENGTH(np.minimum(np.asarray(speaking) / BOW_KNEE_M, 1.0), force)


# The force on a stopped string (session 6, CELLO_PLAN.md "The stopped notes' force"): with the bow
# at a distance from the bridge, a stop raises beta (A2 on the C, 9 semitones: 0.10 -> 0.18) and
# lowers Schelleng's maximum (~ v / beta) to the stop's share of the open string's; the map's force
# then sat at the window's top, where the pitch flattened (20-40 c) and flipped with the player's
# slow wander (10 c sd within a held note; Iowa's ~1): the floor between the harmonics. Cellists
# keep "healthy margins from both the upper and lower limits" (W18 7.1.2), so the force follows
# the window: x (speaking / open length)^``STOP_FORCE_POWER``, held below ``BOW_KNEE_M`` (there
# the bow follows the stop, beta held), glided as the bow's place is. 1: on 10 stopped mf notes
# (natural player) the pitch's sd 5.2 -> 2.2 c, the floor at 0.5-2 kHz 0.35 -> 0.19 %, the level
# -0.6 dB, all Helmholtz (0.5: 3.1 c, 0.23 %); the user heard it better (texture_ab/).
STOP_FORCE_POWER = 1.0
# The stopped notes' lean (CELLO_PLAN.md "The stopped notes' lean"). The adopted stop ("The ring")
# made some stopped notes fail (C#4 sul C at pp 2 / 6 seeds in Helmholtz, the scale's G-string
# notes on the octave); the cellist leans a little more on a stopped note. x 1.3 on every stopped
# note fixed both but the user heard the scale "a bit scratchy"; the scale's best was x 1.15, the
# high C#4's x 1.3. So the lean ramps with the position: x ``STOP_LEAN_LOW`` from the first
# semitone (no step at an open / stopped change), rising to ``STOP_LEAN_HIGH`` from
# ``STOP_LEAN_FROM`` to ``STOP_LEAN_TO`` semitones up the string (the fourth position to the
# octave, where the thumb comes in). design: swept (scripts/strings/cello_stop_force.py: C#4 6 / 6,
# the scale 121 / 140 clean with 1 on the octave, the Bach 227 / 320); the user heard the A / B
# (reports/strings/cello/ring/lean/) and made it the default. The
# stop's loss ratio per note (scripts/strings/cello_lean_law.py) was tried as the lean and failed:
# it leans most on the low positions of the C and G and least on C#4, the note that needs it.
# ``STOP_FORCE_GAIN``, a number, replaces the ramp with one lean on every stopped note (studies).
STOP_LEAN_LOW = 1.15
STOP_LEAN_HIGH = 1.3
STOP_LEAN_FROM = 5.0
STOP_LEAN_TO = 12.0
STOP_FORCE_GAIN: float | None = None


def _stop_lean(speaking: np.ndarray) -> np.ndarray:
    """The lean at each sample, from the semitones above the open string."""
    semis = 12 * np.log2(LENGTH_M / np.maximum(speaking, 1e-3))
    on = np.clip(semis, 0.0, 1.0)
    if STOP_FORCE_GAIN is not None:
        return 1 + (STOP_FORCE_GAIN - 1) * on
    up = np.clip((semis - STOP_LEAN_FROM) / (STOP_LEAN_TO - STOP_LEAN_FROM), 0.0, 1.0)
    lean = STOP_LEAN_LOW + (STOP_LEAN_HIGH - STOP_LEAN_LOW) * up
    return 1 + (lean - 1) * on


def _stop_force(speaking: np.ndarray, force: np.ndarray) -> np.ndarray:
    """The factor on the map's force for the stop (``player.STOP_FORCE``)."""
    speaking = np.asarray(speaking, dtype=float)
    s = _VIOLIN_BOW_LENGTH(np.maximum(speaking, BOW_KNEE_M), force)
    return (s / LENGTH_M) ** STOP_FORCE_POWER * _stop_lean(speaking)


# The attack's acceleration per string (``player.ATTACK_STRING``). Guettler's attack diagram asks a
# force for an acceleration in proportion to Z0 / f0 (the force at the bridge's first period; Guettler
# 2002, provisional: model knowledge of its scaling): C 22.3, G 10.2, D 4.6, A 2.6 (x 1e-3 kg). The
# map's lean gives the C only x 1.3 the A's force, so the margin shrinks string by string and ran out
# on the C alone: on the body fitted to Wofford the open C started in multiple slipping (1.4-1.6 slips
# a period) for 0.35-0.41 s, the others settled in 0.05-0.08 s (the user: the open C "a bit slow to
# speak"). The cellist keeps the G's margin on the C: its acceleration x (Z0/f0)_G / (Z0/f0)_C =
# 0.46, the others 1. The open C from rest, 6 seeds (cello_open_c_probe.py; x 0.5): mf 0.48 -> 0.13 s
# to Helmholtz, f 0.47 -> 0.06 s, pitch held within 1 c; pp unchanged (0.53 -> 0.58 s, 0.71 N).
def _attack_string() -> tuple[float, ...]:
    r = [
        math.sqrt(t * s.rho_l) / f0 for s, f0, t in zip(STRINGS, OPEN_HZ, tensions_n(), strict=True)
    ]
    return tuple(min(1.0, r[1] / x) for x in r)


ATTACK_STRING = _attack_string()


# pp's bow speed: the violinists' 0.18 m/s left the cello's pp only 6 dB under its mf, where the
# Iowa cello's pp is 12.1 dB under (median over 27 notes held at both, IQR 6.9-15.1): 0.09 m/s gives
# 11.9 dB on ten notes over the four strings, all Helmholtz (design: fitted to Iowa's level step;
# below W18's 0.34 +- 0.11 m/s, a study at no stated dynamic). mf to ff kept (4.2 dB, Iowa 4.7).
PP_SPEED_M_S = 0.09
# pp's bow, session 5: at 88 mm and the violinists' force (on the impedance ratio) the slow bow sat
# at the top of the thermal bow's window (Schelleng's maximum goes as v / beta): the steady player's
# pp notes had 2.45 % of their energy between the harmonics (median of 10; Iowa's pp 0.23 %), the
# speed doubled 0.48 %, speed and force doubled 2.6 %. At W18's mean distance (72 mm, mf's) and
# force x 0.7: 0.49 %, worst 2.6 % (the sympathetic D3 on the G), the level +0.3 dB (the pp -> mf
# step kept); 62 mm at full force 0.60 % but +3.4 dB (design: a grid of distance x force x speed,
# CELLO_PLAN.md "The friction law"; the force still within W18's per-note minima, 0.9 +- 0.5 N).
PP_FORCE = 0.7


# The loud forces (f, ff): the violin's (Schoonderwaldt's f, a provisional ff) on the impedance
# ratio put the C at 6.6 N at f and 8.4 N at the tone set's ff, past the thermal bow's clean window
# (C 2.5-5 N at ff) and near Wofford 2018's one extreme over 1297 notes (9.6 N; a note's maximum
# 2.5 +- 0.9 N): the held ff notes' sound had 9 % of its energy between the harmonics (Iowa's
# 0.35 %), the scratch the user heard. x 0.65 (with the f power 0.85 and the nearer bow): 0.65 %,
# the worst tenth 33 -> 4.8 % (x 0.5 0.63 %, darker). Design: the window's middle, Wofford's
# "healthy margins from both the upper and lower limits" (W18 7.1.2; CELLO_PLAN.md "Smoothness").
LOUD_FORCE = 0.65


# The bow nearer the bridge (session 6, CELLO_PLAN.md "The bow's place"): every dynamic's distance
# x 0.6 (mf 72 -> 43 mm) and its force x 1 / 0.6, each note kept at its share of Schelleng's window
# (the maximum ~ v / beta), as a cellist nearer the bridge "tends to use more force" (W18 9.3).
# On four held mf notes (stopped on the C / G / D, the open D) the floor between the harmonics at
# 0.5-2 kHz fell (the open D 0.082 -> 0.024 %, E3 on the G 0.083 -> 0.032) and the stopped notes'
# pitch steadied (A2 on the C 5.6 -> 2.3 c sd); x 1.25 (90 mm) the worst (B3 on the D 0.53 %).
# The user by ear (bowplace_ab/): "90 is definitely the worst, 43 sounds pretty good". W18's
# cellist's per-note means were 66-74 mm, the notes 18.8-102 mm: inside a cellist's range,
# nearer than that one's habit (design: by ear and the floor). Session 7 (CELLO_TONE_FABLE.md):
# back to W18's 72 mm at mf (1.0). 43 mm was heard on held notes; in phrases, with the force x
# 1 / 0.6, it put the Bach's notes at 21 N s/m, "like a beginner struggling to get a sound out".
# At 72 mm, with ``FORCE_Z_POWER``'s lean and ``FORCE_SCALE``, the user approved the Bach
# (reports/strings/cello/fable/bach_fullspeed_6); the floor at 0.5-2 kHz the rosin's x 0.25 keeps.
BOW_PLACE = 1.0

# The map's force (after the impedance ratio, ``LOUD_FORCE``, ``PP_FORCE`` and ``BOW_PLACE``) x 1.3:
# G 1.4, D 1.2, A 1.1 N at mf, 28 cm/s (4-5 N s/m). Design: by ear, the middle of the 1.0-1.7 N the
# user picked on one string at 15-45 cm/s, 72 mm ("too slow gets scratchy, too much force gets
# scratchy", reports/strings/cello/fable/one_string/); W18's cellist's mean 1.7 +- 0.7 N
# (sec. 7.1.2). Heard at mf only; pp and ff take the same factor (session 7).
FORCE_SCALE = 1.3


def _dynamics_points() -> tuple:
    zv = math.sqrt(vn.nominal_tensions_n()[2] * vn.STRINGS[2].rho_l)
    r = impedances()[3] / zv
    pts = player.DYNAMICS_POINTS
    out = [(v, s, f * r, x) for (v, s, f, _), x in zip(pts, BOW_X_M, strict=True)]
    out[2:] = [(v, s, f * LOUD_FORCE, x) for v, s, f, x in out[2:]]
    out[0] = (out[0][0], PP_SPEED_M_S, out[0][2] * PP_FORCE, out[0][3])
    out = [(v, s, f / BOW_PLACE * FORCE_SCALE, x * BOW_PLACE) for v, s, f, x in out]
    return tuple(out), r


DYNAMICS_POINTS, FORCE_RE_VIOLIN = _dynamics_points()

VIBRATO_HZ = 5.57  # URMP's cellists (scripts/strings/cello_vibrato_urmp.py), 223 notes
VIBRATO_CENTS = 13.5  # ditto, half the swing (W18: "a width of 28 cents")

# The pizzicato's place: 13 cm from the bridge, a little above the fingerboard's end (~11 cm on a
# 0.69 m string: provisional, model knowledge), where cellists pluck; fitted with the slip on
# Iowa's centroid (8.4 cm, the violin's place scaled: +0.65 harmonics at 1.6 ms, 13 cm +0.38, 18
# cm +0.15 with the open strings' decay x 1.19). Its forces the violin's times the tension.
PIZZ_X_M = 0.13
PIZZ_FORCE = tuple(
    (v, f * float(np.mean(tensions_n())) / float(np.mean(vn.nominal_tensions_n())))
    for v, f in player.PIZZ_FORCE
)

PROFILE = {
    "OPEN_MIDI": OPEN_MIDI,
    "STRING_NAMES": "CGDA",
    "finger_of": finger_of,
    "TETRA": TETRA,
    "BOW_LENGTH_M": BOW_HAIR_M,
    "HAIR_LENGTH_M": BOW_HAIR_M,
    "DYNAMICS_POINTS": DYNAMICS_POINTS,
    # the steps past the map's ends (``player.DYNAMICS_SOFT`` / ``DYNAMICS_LOUD``,
    # docs/strings/BOWING_RANGE_PLAN.md; heard on the ladders and adopted, 2026-12-14): ppp and
    # the softest step -6.3 and -13.0 dB re pp (the bow at 108 and 158 mm on an open string),
    # fff the ff bowing with the bow x 1.4 faster, +2.1 dB (a further step, x 2, was heard as
    # too much). design: the sweeps' clean cells (scripts/strings/bow_study.py)
    "DYNAMICS_SOFT": ((0.05, 0.5, 0.2, 2.2), (0.12, 0.7, 0.35, 1.5)),
    "DYNAMICS_LOUD": ((0.95, 1.4, 1.0, 1.0),),
    "_bow_length": _bow_length,
    "STOP_FORCE": _stop_force,
    "ATTACK_STRING": ATTACK_STRING,
    # a note's attack_x (``player.ATTACK_X_RANGE``, docs/strings/GESTURES_PLAN.md): the C only
    # slower, its speaking limit on the fast side (at the violinist's acceleration the open C
    # double-slipped for 0.35-0.41 s: ``ATTACK_STRING`` above); the others free
    "ATTACK_X_RANGE": ((None, 1.0), (None, None), (None, None), (None, None)),
    # a slurred crossing: the bow slowed to half the note's speed over the tilt, back over 60 ms
    # (``player.crossing``; the violinist's 1, no measurement). The new string is caught by a bow
    # already at speed while the tilt's force still rises: an attack at full speed and low
    # force, the double-slipping side of Guettler's diagram. Over 18 slurred pairs (six
    # crossings, three seeds) the second note took a median 0.26 s to Helmholtz, 3 never; at 0.5
    # 0.06 s, none (0.6: 0.11 s, 2 never; a landing force x 2: 0.20 s, 2 never). In a passage of
    # crossings it slows the whole stroke (the Bach's 16ths 0.28 -> 0.15 m/s, -1.8 dB).
    # 0.5 was fitted to the attack's time (CELLO_PLAN.md CE5), a measure the ear overruled: every
    # note of the Bach is a crossing, so it was bowed at 15 cm/s with a force meant for 28. Session
    # 7: 1, the violinist's (the bow not slowed): the user, "fullspeed immediately sounds a million
    # times better" (CELLO_TONE_FABLE.md, "Third update").
    "CROSS_SPEED": 1.0,
    # The attack's acceleration (``player.ATTACK_ACCEL``, Schoonderwaldt's violinists' soft /
    # neutral / strong attacks at pp / mf / f) times the force's own factor at that dynamic
    # (``PP_FORCE``, ``LOUD_FORCE``): Guettler's attack diagram asks a force for an acceleration,
    # and the cello's forces (the violin's on the impedance ratio, which carries the diagram's Z0)
    # were cut at pp and f / ff in sessions 4-5. With the violinists' accelerations the strings
    # slipped twice a period (the octave the user heard in the swell) for 35 % of the first 0.3 s
    # at pp, 16-23 % at ff (6 notes x 5 seeds); force-matched 22 % and 8-13 %. On the radiated
    # sound (the odd harmonics 6 dB under the sustain's, 10 notes) it is Iowa's: pp / mf / ff
    # 13.9 / 7.8 / 3.4 % of the first 0.3 s, Iowa's 14 / 2.7 / 13.7; the swell's f / ff strokes
    # 8-12 -> 4-5 % (CELLO_PLAN.md "The attacks").
    "ATTACK_ACCEL": tuple(
        (v, a * k)
        for (v, a), k in zip(player.ATTACK_ACCEL, (PP_FORCE, 1.0, LOUD_FORCE), strict=True)
    ),
    "VIBRATO_HZ": VIBRATO_HZ,
    "VIBRATO_CENTS": VIBRATO_CENTS,
    "PIZZ_X_M": PIZZ_X_M,
    # col legno battuto: the stick strikes at the cellist's ordinary bow place (W18's 72 mm), its
    # speed fitted to his level re his ordinary mezzo-piano notes (-8.9 dB; the model -9.0)
    "BATTUTO_X_M": 0.072,
    "BATTUTO_SPEED": ((0.2, 0.126), (0.5, 0.38), (0.8, 0.76)),
    "PIZZ_FORCE": PIZZ_FORCE,
    # the bow's place wanders as Wofford 2018's cellist's: the distance from the bridge's sd
    # within a note 2.2 +- 2.3 mm over 1297 notes (W18 Table 6.2; the violinists' CNSM 1.7 mm
    # scaled by the string length, 3.6 mm, until session 5)
    "WANDER_X_M": 2.2e-3,
    # the rosin's grain (``player.ROSIN_NOISE``, the violin's 0.03 fitted to Philharmonia's
    # violinist) x 0.25: at the violin's the cello's floor between the harmonics at 0.5-2 kHz was
    # 4-10 x Iowa's, which holds the room's background too (an upper bound); x 0.25 puts the
    # open C on Iowa's (0.12 %, 0.13), the open D still over it (the wander's share). The user
    # chose it by ear (rosin_ab/, texture_ab/: "a lower rosin value sounds better ... even 25").
    "ROSIN_NOISE": 0.25 * player.ROSIN_NOISE,
    # the finger's damping map's top: the cello's finger (``player.touch_press``)
    "FINGER_FULL_R": FINGER.r_n_s_m,
    "FINGER_CLAMP_FROM": FINGER.clamp_from,
    # -- articulations (CELLO_PLAN.md "Tremolo", "Trills", "Staccato"; fitted with
    # scripts/strings/cello_articulations.py notes against the Philharmonia cellist, ``reference``).
    # The tremolo's strokes a second: the cellist's phrases, mp 11.75 (one phrase, thin), ff
    # 12.56 (12.32-12.92, 4 phrases); the violin's falls with the dynamic, his rises.
    "TREMOLO_RATE": ((0.4, 11.75), (0.9, 12.56)),
    # the tremolo's force x 0.6 the note's (the violin's x 3): against his ordinary notes at the
    # same pitches (66 pairs) his tremolo's floor +20.0 dB, h1 -2.97, centroid x 1.29, swing 6.82
    # dB; x 3 +33.6 / x 1.10 / 8.3, x 1 +23.0 / -1.38 / x 1.10 / 6.83, x 0.7 +22.1 / -3.07 /
    # x 1.14 / 6.51, **x 0.6 +21.2 / -3.05 / x 1.19 / 6.87**, x 0.5 +21.3 / -3.62 / x 1.24 / 6.29
    "TREMOLO_FORCE": 0.6,
    # the trill's notes a second: his 18 readable trills at mp, 13.98 (13.44-15.24;
    # ``philharmonia.trill_track``); 14.0 reads 13.72 on 13 of them
    "TRILL_RATE": 14.0,
    # the staccato's stop: the bow's deceleration over 0.15 s (the violin's 0.1), at the
    # violin's share 0.4: the envelope's error against his staccato (0.44 s apart, peak to the
    # next note) 3.35 -> 3.01 dB (0.35-0.5 x 0.06-0.2 swept). Its open strings still ring after
    # the stop (-15 to -20 dB at the next note, his -24 to -34): the resting bow damps too little
    "STACCATO_STOP_S": 0.15,
    # a stroke whose bow already stopped on the string (a staccato's, a martelé's) starts as an
    # attack from rest at the cello's acceleration (``player.REST_TURN_ATTACK``, the violin's study,
    # off there), not through the legato change's force dip at the violinists' 7.6 m/s^2: the
    # staccato's strokes in Helmholtz (8 notes x 6 strokes, mf) median 0.17 -> 1.0, its envelope's
    # error 3.01 -> 3.14 dB. Martelé's stay multiple at any bite (1-2.5) with or without it: a known
    # miss (no martelé of his to fit; au talon, the nearest, is heard beside it)
    "REST_TURN_ATTACK": True,
    # -- the vibrato's hand under a per-note vibrato (``player.perform(vibrato_notes=)``; the
    # violin's is Elman's): URMP's cellists (scripts/strings/cello_vibrato_rules.py; 81 long vibrated
    # notes, reports/strings/cello/vibrato/hand.json): their swing ~0.5 of the middle's for the
    # first ~0.2 s, full by ~0.35 s, narrowing over the last ~0.3 s; fitted through the same
    # windows on a note of their long notes' median 1.25 s (``hand``, rms 0.064): 0.45 held 0.25 s,
    # then grown in over 0.03 s; narrowed to 0.3 over the last 0.6 s
    "VIBRATO_ARRIVE": 0.45,
    "VIBRATO_HOLD_S": 0.25,
    "VIBRATO_GROW_S": 0.03,
    "VIBRATO_END": 0.3,
    "VIBRATO_END_S": 0.6,
    # each cycle (28 notes' middles, the 3-10 Hz band's zero crossings): period sd 4.9 % of the
    # mean, swing sd 18.4 %, the swings' lag-1 correlation 0.43 (Elman's 8 %, 17 %, 0.33)
    "VIBRATO_PERIOD_SD": 0.049,
    "VIBRATO_SWING_SD": 0.184,
    "VIBRATO_SWING_RHO": 0.43,
    # -- colour (CELLO_PLAN.md "Sul tasto, sul ponticello, flautando"; ``cello_articulations.py
    # notes`` at the Philharmonia cellist's pitches and dynamics against his, ``colour.json``).
    # Sul tasto at the fingerboard's end (a 580 mm board on the 690 mm string, ~0.11 m from the
    # bridge: provisional, model knowledge): vs ordinary notes centroid x 0.98, h1 +0.19 dB, floor
    # +5.2 dB, each within his two phrases' quartiles (x 1.05, 0.92-1.18; -0.58 dB; +2.5, -0.2-5.9);
    # the violin's 62 mm was nearer than the cello's ordinary 72 mm (x 1.00, floor -2.6); 0.09 m x 0.95
    # / +2.6, 0.13 x 0.95 / +9.4, 0.15 x 0.93 / +14.6. Flautando plays there too (the violin's
    # FLAUT_FORCE / _SPEED; no file of his): x 0.93, h1 +0.48, floor -3.3 dB, smooth.
    "TASTO_X_M": 0.11,
    # Sul ponticello 6 mm from the bridge at the note's force (the violin's 8 mm x 2): x 1.51, h1
    # -18.2 dB, floor +0.3 dB, each within his one ff phrase's quartiles (x 1.79, 1.40-2.34; -12.6,
    # -26.7 to -5.5; +2.5, -0.2-7.6); the violin's x 1.31 / -20.1 / +2.5; 7 mm x 0.7 x 1.73 / -20.1 /
    # -2.4 (the floor under his); 8-16 mm at x 1.5-2 x 1.17-1.31; the ribbon's 10 mm keeps >= 6 mm
    "PONT_X_M": 0.006,
    "PONT_FORCE": 1.0,
    # Off the string (docs/strings/CELLO_PLAN.md "Spiccato, sautille, ricochet"): the cello's bow in
    # Askenfelt & Guettler's bounce (``player.bounce_contact``). Its mass ~80 g (web:
    # https://reverb.com/news/an-explanation-of-violin-viola-and-cello-bow-weights; web:
    # https://www.soundhouse.co.jp/en/contents/staff-blog/index?post=4566: ~80 g, ~70-73 cm). Its
    # balance, inertia and hair tension have no source (Guettler's CISM lecture gives the violin
    # bow's only): provisional, the violin bow's geometry (balance 190 mm, J 0.0053 kg m^2 at 60 g:
    # radius of gyration 0.297 m) scaled by the length 0.72 / 0.745 at 80 g, and the violin's 60 N
    # per hair times W18's 190 / 160 hairs. The bounce ~11 % under the violin bow's at each point.
    "BOW_MASS_KG": 0.080,
    "BOW_BALANCE_M": 0.184,
    "BOW_J_KG_M2": 0.0066,
    "HAIR_TENSION_N": 71.0,
    # The place on the hair: the violin's rule (the bounce 2.5 Hz over the note rate, A & G's players
    # at 11 Hz, extended to slower notes) clamps at the frog for the cellist's 2.4 strokes a second,
    # contacts of ~120 ms and the attack 75 ms (his 57). Its floor at 0.26 m (swept 0.18-0.36 on 8 of
    # his pitches, reports/strings/cello/articulations/notes/spicc_hair*.json): attack 52 ms,
    # contacts 59 ms (A & G's mechanical 40-60), the envelope 6.7 dB rms (the rule's 7.4); near A &
    # G's typical point, the hair's middle (0.30 m here). design: fitted.
    "SPICC_HAIR_RANGE_M": (0.26, 0.45),
    # the notated glissando: the cellist's clear glides take 0.215 s (CELLO_PLAN.md "The notated
    # glissando"), the expressive slide's time, whatever the interval
    "GLISS_S0": player.SLIDE_S,
    "GLISS_S_PER_SEMITONE": 0.0,
}
# the violin's functions the player reads (``player.perform`` imports ``violin`` for them)
VIOLIN_PROFILE = {
    "stop_correction_m": stop_correction_m,
    "tensions_n": tensions_n,
    "force_scale": force_scale,
}


@contextmanager
def playing():
    """The cellist's hand and bow on ``player`` (and the cello's strings where the player asks
    ``violin`` for them) for the block; the violin's values back after it."""
    saved = {k: getattr(player, k) for k in PROFILE}
    saved_vn = {k: getattr(vn, k) for k in VIOLIN_PROFILE}
    try:
        for k, v in PROFILE.items():
            setattr(player, k, v)
        for k, v in VIOLIN_PROFILE.items():
            setattr(vn, k, v)
        yield
    finally:
        for k, v in saved.items():
            setattr(player, k, v)
        for k, v in saved_vn.items():
            setattr(vn, k, v)


def perform(
    events: list[Event],
    seconds: float,
    seed: int = 1,
    natural: bool = True,
    vibrato: bool = True,
    **kw,
) -> en.Controls:
    """The cello as played (``violin.perform``'s defaults: a human's variation and vibrato)."""
    ctl, _ = perform_plan(events, seconds, seed, natural, vibrato, **kw)
    return ctl


def perform_plan(events, seconds, seed=1, natural=True, vibrato=True, **kw):
    """``perform`` with the player's ``Plan`` (where each note was played). ``PLAYER`` plays it."""
    if PLAYER == "rust":
        from tutti.strings import player_spec

        out = player_spec.take(
            "cello", events, seconds, seed=seed, natural=natural, vibrato=vibrato, **kw
        )
        if out is not None:
            return out
    kw.setdefault("tensions_n", tuple(tensions_n()))
    kw.setdefault("pad_k_n_m", PLUCK.k_n_m)
    # the per-string force: the player's "z0" renormalized to the A, here from the cello's strings,
    # then leaned on by the dynamic (a caller's own ``force_scale`` is taken as it is)
    by_dynamic = "force_scale" not in kw
    kw.setdefault("force_scale", force_scale())
    with playing():
        ctl, plan = player.perform(
            events, seconds, (LENGTH_M,) * 4, seed=seed, natural=natural, vibrato=vibrato, **kw
        )
    if by_dynamic:
        _force_by_dynamic(ctl)
    return ctl, plan


def to_wav(x: np.ndarray, fs_out: int = 48_000) -> np.ndarray:
    from scipy import signal

    return signal.resample_poly(x, fs_out, en.FS_SIM)
