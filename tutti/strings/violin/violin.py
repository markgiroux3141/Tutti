"""The violin (docs/strings/VIOLIN_PLAN.md, "The instrument"): strings, rosin, fingers, bridge and body
with their sources, and ``simulate`` / ``perform`` for the studies.

Sources (docs/strings/VIOLIN_PLAN.md "Sources" has the full citations):
- **D1** Desvages, *Physical modelling of the bowed string and applications to sound
  synthesis*, PhD thesis, Edinburgh 2018, "Table of physical parameters" pp. xxix-xxxi
  (from Pickering 1985 and Percival 2013): linear densities, radii, Young's moduli, the
  rule that only a wound string's core (radius r / 2) bends; the finger's damping.
- **S08** Schoonderwaldt, Guettler & Askenfelt, "An empirical investigation of bow-force
  limits in the Schelleng diagram", Acta Acustica 94, 2008: the plain steel E (0.26 mm, 0.41
  g/m), the Prim D (1.29 g/m), the hyperbolic rosin curve (mu_d 0.4, K 8 cm/s, z0 20 cm/s:
  mu_s 0.8), the strings' measured decays (Table VI), the bow's hair ribbon (10 mm).
- **G** Guettler, "Some typical properties of bowed strings" (knutsacoustics.com): the
  violin's string length 32.8 cm.
- **M** McLennan, PhD thesis, UNSW, Table 8.3: a (baroque-set-up) violin's signature modes
  measured near the bridge's bass foot.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from tutti.strings.violin import body as bd
from tutti.strings.violin import engine as en
from tutti.strings.violin import fd, player
from tutti.woodwind.air import Event

LENGTH_M = 0.328  # G
OPEN_HZ = tuple(440.0 * 2 ** ((m - 69) / 12) for m in player.OPEN_MIDI)
STEEL_E_PA = 200e9  # provisional: model knowledge (a carbon steel's modulus)


@dataclass(frozen=True)
class StringSpec:
    name: str
    rho_l: float  # kg/m
    ei: float  # N m^2
    q1: float  # the fundamental's Q, the string alone
    source: str


def _core_ei(e_pa: float, r_m: float) -> float:
    """D1's rule: a wound string bends by its core, radius r / 2."""
    return e_pa * math.pi * (r_m / 2) ** 4 / 4


STRINGS = (
    StringSpec("G", 2.79e-3, _core_ei(4.79e9, 0.425e-3), 480.0, "D1; Q: S08's D (provisional)"),
    StringSpec("D", 1.61e-3, _core_ei(4.56e9, 0.44e-3), 480.0, "D1; Q: S08 Table VI, monochord D"),
    StringSpec(
        "A", 0.72e-3, _core_ei(19.5e9, 0.30e-3), 700.0, "D1; Q: between S08's D and E (provisional)"
    ),
    # D1's E radius gives ~4800 kg/m^3, not steel: S08's measured plain E instead
    StringSpec(
        "E",
        0.41e-3,
        STEEL_E_PA * math.pi * 0.13e-3**4 / 4,
        945.0,
        "S08 (0.26 mm plain steel); Q: S08 Table VI",
    ),
)
# The high end of a string's loss: T60 at 4 kHz, D1's loss fit (violin A, M = 8, M' = 3)
# evaluated there (Q ~2700); provisional for the other strings.
T60_4K_S = 1.4


@dataclass(frozen=True)
class TorsionSpec:
    speed_ratio: float  # torsional / transverse wave speed
    mass_frac: float  # the surface's mass per length I / r^2, over rho_l
    q: float  # the torsional modes' Q (frequency-independent)
    source: str


# Torsion (VN1): no violin string's torsional figures are open. Mores (PLoS One 2019,
# Table 1: a steel-core wound cello G, Pirastro Chromcor) measured 738 / 133 m/s, a ratio of
# 5.55, and quotes Woodhouse & Loach 1999: torsional Qs "roughly an order of magnitude smaller"
# than the transverse ones; Bavu, Smith & Wolfe 2005 measured Q 17 on a bass string.
TORSION = (
    TorsionSpec(
        4.0,
        0.7,
        48.0,
        "provisional: a synthetic-core wound string, below Mores' steel "
        "core 5.55; mass mostly in the winding; Q the transverse / 10 (W&L via Mores)",
    ),
    TorsionSpec(4.0, 0.7, 48.0, "provisional: as the G"),
    TorsionSpec(4.0, 0.7, 70.0, "provisional: as the G"),
    TorsionSpec(
        7.3,
        0.5,
        95.0,
        "a solid steel wire: sqrt(G / rho) (79 GPa, 7850 kg/m^3, model knowledge) over its "
        "transverse speed; I / r^2 = rho_l / 2; Q the transverse / 10 (W&L via Mores)",
    ),
)
TORSION_ON = False

FRICTION = en.Friction(0.8, 0.4, 0.20)  # S08's hyperbolic curve
# The bow as a point (spread over the grid's two nearest spacings): the classical bowed string.
# S08's ribbon is 10 mm, but one friction force over 10 mm chatters (secondary slips, 2-3 a
# period): a real ribbon sticks and slips across its width (Pitteroff & Woodhouse), an option.
BOW_WIDTH_M = 0.0

# The bow's contact (VN4, docs/strings/VIOLIN_PLAN.md; ``engine.BowModel``): the ribbon across S08's
# 10 mm, the hair's stiffness along the bowing direction, thermal friction.
RIBBON_WIDTH_M = 0.010  # S08
# Study options for the weak-tone bow noise (session 24, docs/strings/VIOLIN_PLAN.md "The weak-tone noise,
# probed again"), off: the ribbon's contact points (``engine.BowModel.max_points``, 4 the default)
# and the second polarization's coupling c (``engine.simulate(vertical=)``, None: one polarization)
RIBBON_POINTS = 4
VERTICAL_C: float | None = None
# The ribbon's longitudinal stiffness at the bow's middle, E A (1 / L1 + 1 / L2): provisional,
# model knowledge (~160 horse hairs of ~0.18 mm, E ~5 GPa, 0.65 m of hair: E A ~2e4 N; halves
# of 0.325 m), the stick's flexibility in the bowing direction neglected.
HAIR_K_N_M = 1.25e5
BOW_MODELS = ("point", "thermal", "ribbon", "full", "full_static")
# The rosin's fluctuation growing with each contact point's sliding speed (docs/strings/VIOLIN_PLAN.md
# "The bow's noise"; ``engine.BowModel.rosin_slip_*``): 0 off (VN4's fluctuation, the same at
# any slip). The exponent: a rough contact's radiated noise grows as a power of the sliding speed,
# ~3/4 (Ben Abdelounis, Le Bot, Perret-Liaudet & Zahouani, Wear 268 (2010) 335-345, and the
# group's "Influence of sliding speed on roughness noise", ICSV26 2019: abstracts), taken on the
# amplitude; rosin isn't a dry asperity contact: provisional.
ROSIN_SLIP_V_M_S = 0.0
ROSIN_SLIP_EXP = 0.75
# The thermal kernel's bow speed when a run doesn't give one (``bow_model``): provisional, the
# middle of Schoonderwaldt's players' sustained speeds (12-30 cm/s, docs/strings/VIOLIN_PLAN.md "Soft
# playing")
THERMAL_SPEED_M_S = 0.2
# A factor on the speed the kernel's hair moves past the contact (1: the run's bowing speed; a study
# knob for the thermal law's hysteresis, docs/strings/VIOLIN_PLAN.md "The thermal law's hysteresis")
THERMAL_SPEED_SCALE = 1.0
# The hair's longitudinal waves (docs/strings/VIOLIN_PLAN.md "The hair's longitudinal modes";
# ``engine.HairWaves``): False keeps the massless spring ``HAIR_K_N_M`` (bit for bit). Its E A is
# the spring's, E A = HAIR_K_N_M / (1 / L1 + 1 / L2) at the bow's middle; the wave speed
# sqrt(E / rho), provisional, model knowledge: horse hair (keratin) E ~5 GPa, rho ~1300 kg/m^3
# (c ~1960 m/s: quarter-wave modes at 1.5, 4.5, 7.5 kHz each side at the middle); the first mode's Q
# ~20 (a keratin fibre's loss factor ~0.05: provisional), the higher ones' set by the one-pole loss.
HAIR_WAVES = False
HAIR_E_PA = 5.0e9
HAIR_RHO_KG_M3 = 1300.0
HAIR_PLACE_M = 0.325  # the contact's distance from the frog along the hair (0.65 m)
HAIR_LENGTH_M = 0.65
HAIR_WAVE_Q = 20.0


def hair_waves() -> en.HairWaves:
    """``engine.HairWaves`` from the hair's constants."""
    c = math.sqrt(HAIR_E_PA / HAIR_RHO_KG_M3)
    l1, l2 = HAIR_PLACE_M, HAIR_LENGTH_M - HAIR_PLACE_M
    ea = HAIR_K_N_M / (1 / l1 + 1 / l2)
    # the pole whose gain at the first quarter-wave mode is exp(-pi / (2 Q)) per round trip
    g = math.exp(-math.pi / (2 * HAIR_WAVE_Q))
    w = 2 * math.pi * c / (4 * l1) / en.FS_SIM
    # (1 - a)^2 = g^2 (1 - 2 a cos w + a^2): the root in [0, 1)
    qa, qb, qc = 1 - g * g, -2 + 2 * g * g * math.cos(w), 1 - g * g
    a = (-qb - math.sqrt(qb * qb - 4 * qa * qc)) / (2 * qa)

    def delay(x: float) -> int:  # the round trip less the filter's phase delay at its mode
        wx = 2 * math.pi * c / (4 * x) / en.FS_SIM
        pd = math.atan2(a * math.sin(wx), 1 - a * math.cos(wx)) / wx
        return max(int(round(2 * x / c * en.FS_SIM - pd)), 2)

    return en.HairWaves(ea / c, (delay(l1), delay(l2)), a)


def bow_model(kind: str = "point", speed_m_s: float | None = None) -> en.BowModel | None:
    """``point``: the classical point bow on the friction curve (None: the engine's old path);
    ``thermal``: a point with thermal friction; ``ribbon``: the ribbon's points with compliant
    hair on the friction curve; ``full``: the ribbon, compliant hair and thermal friction with
    the hair moving past the contact at ``speed_m_s`` (``THERMAL_SPEED_M_S`` if None; since
    "Soft playing": tutti.strings.violin.thermal); ``full_static``: VN4's, the hair's half-space
    standing still."""
    from tutti.strings.violin import thermal

    if kind == "point":
        return None
    if kind == "thermal":
        return en.BowModel(thermal=thermal.kernel())
    if kind == "ribbon":
        return en.BowModel(width_m=RIBBON_WIDTH_M, hair_k_n_m=HAIR_K_N_M)
    if kind == "full_static":
        return en.BowModel(width_m=RIBBON_WIDTH_M, hair_k_n_m=HAIR_K_N_M, thermal=thermal.kernel())
    if kind == "full":
        v = THERMAL_SPEED_M_S if speed_m_s is None else max(round(float(speed_m_s), 2), 0.02)
        if THERMAL_SPEED_SCALE != 1.0:
            v = max(round(v * THERMAL_SPEED_SCALE, 3), 0.005)
        return en.BowModel(
            width_m=RIBBON_WIDTH_M,
            hair_k_n_m=HAIR_K_N_M,
            thermal=thermal.kernel(bow_speed_m_s=v),
            rosin_slip_v_m_s=ROSIN_SLIP_V_M_S,
            rosin_slip_exp=ROSIN_SLIP_EXP,
            hair_waves=hair_waves() if HAIR_WAVES else None,
            flight_cool=FLIGHT_COOL,
            max_points=int(RIBBON_POINTS),
        )
    raise ValueError(kind)


def bowing_speed(ctl: en.Controls) -> float:
    """A run's typical bow speed: the median |speed| while the bow moves (> 2 cm/s)."""
    v = np.abs(ctl.bow_v_m_s)
    v = v[v > 0.02]
    return float(np.median(v)) if v.size else THERMAL_SPEED_M_S


# the instrument's bow (``bow_model``): since VN4 the ribbon with compliant hair and thermal
# friction (its Schelleng limits as close to S08's as the point bow's, Helmholtz from rest twice
# as often, and it holds under the rosin's hiss; docs/strings/VIOLIN_PLAN.md "VN4"); since "Soft
# playing" the hair moves past the contact (the kernel at the run's ``bowing_speed``)
BOW = "full"
# The thermal contact's heat while the bow is off the string (``BowModel.flight_cool``): 0 kept
# (sessions 4-17), 1 cooling as in contact, inf gone; a study (docs/strings/VIOLIN_PLAN.md "Spiccato's
# landing, the friction").
FLIGHT_COOL = 0.0
# The stop is one lossy termination (docs/strings/VIOLIN_PLAN.md "The finger's termination"): its
# compliance sets the loss at the fundamentals (scripts/strings/violin_finger.py reflection: 4 Z0 r /
# (r^2 + (k / omega)^2)), its damping the loss at the corner's frequencies (4 Z0 / r, ~4 %).
FINGER = en.Finger(
    # fitted to S08 Table VI (Schoonderwaldt et al., Acta Acustica 94, 2008): the D on a violin
    # plucked open (tau1 0.448 s) and stopped by a clamp adjusted to a finger's damping (0.296
    # s, x 0.661); the model x 0.655 (scripts/strings/violin_finger.py q; 2e5 gave x 0.87)
    k_n_m=1.1e5,
    r_n_s_m=30.0,  # D1's finger damping lambda (30 kg/s, "conjectured")
    width_m=0.008,  # provisional: a fingertip's contact with the string
)

# The E string's own stop (docs/strings/VIOLIN_PLAN.md "The E string's stop", "The afterlength damped"): the
# plain steel E has the smallest wave impedance (0.18 kg/s), and its stopped pizz notes decay faster
# on Iowa's violin than the model's with FINGER. Fitted (2026-12-01, session 15) to the medians over
# all of Iowa's takes (pp, mf, ff: one take per note scatters x 2-5) of F5, F#5, G#5, A#5, C6 (G5,
# A5, B5 left out: open-string coincidences), through each candidate's loss per reflection with its
# afterlength (scripts/strings/violin_finger.py stop --grid) and then rendered (violin_pizz.py notes --set
# E_K= E_R=): the fundamentals' T60 x 0.53-1.30 Iowa's medians (FINGER x 0.88-2.07), h1-h2 rms 0.36
# in ln (0.55). Provisional (the thin steel sinking into the pulp rather than pressed to the board,
# model knowledge). Its compliance lengthens the string by T / k: the player places the E's stops
# nearer the bridge by the change (``stop_correction_m``, 0.84 mm), as a player tunes by ear.
# Session 13's soft stop (FINGER_E_TRIED: fitted to one take per note) passed the harmonics into the
# undamped afterlength; damping it (the pulp behind the stop) moves nothing behind this stop.
# Not adopted (the user's call): the radiation refit with it moves the whole law (x 6.57
# (300 / f)^0.744 -> x 8.18 ^0.895; CNSM 3.38 -> 3.07 dB, the held-out Iowa 4.97 -> 5.98 dB).
# None: FINGER on the E (bit for bit as before); FINGER_E_FIT the fitted stop.
FINGER_E_TRIED = en.Finger(k_n_m=1.3e4, r_n_s_m=0.35, width_m=0.008)
FINGER_E_FIT = en.Finger(k_n_m=5.0e4, r_n_s_m=15.0, width_m=0.008)
FINGER_E: en.Finger | None = None


# The string driving the bow's modes (docs/strings/VIOLIN_PLAN.md "The stick's modes"; ``engine.Stick``):
# the pivoted bow's modes above the bounce, Askenfelt & Guettler, "The bouncing bow", CASJ 3(6)
# II, 1998, Fig. 6 (59, 157, 169 Hz; "Q-values ... of the order of 30"); the gain (the bow force's
# relative change per newton of friction at resonance) provisional, a study option. 0: off.
STICK_MODES_HZ = (59.0, 157.0, 169.0)
STICK_Q = 30.0
STICK_GAIN_PER_N = 0.0


def fingers() -> tuple:
    """The stop per string (G D A E)."""
    return (FINGER, FINGER, FINGER, FINGER if FINGER_E is None else FINGER_E)


def stop_correction_m() -> tuple[float, ...]:
    """Per string, how much nearer the bridge the player stops than the geometric place: the
    change in the stop's end correction T / k from FINGER's (0 where the string has FINGER)."""
    out = []
    for f, t in zip(fingers(), tensions_n(), strict=True):
        out.append(t / f.k_n_m - t / FINGER.k_n_m)
    return tuple(out)


# The plucking fingertip (docs/strings/VIOLIN_PLAN.md "Pizzicato"), Chadefaux, Le Carrou & Fabre's
# Kelvin-Voigt finger (JASA 133, 2013; their fitted pad parameters' units are inconsistent as
# printed, so not used): the pad's stiffness provisional (model knowledge: fingertip pulp ~1-2
# N/mm at 1-2 N of load, Serina et al., J. Biomech. 1998, to verify); its damping provisional
# (the order of Hajian & Howe's fingertip impedance, J. Biomech. Eng. 1997, a few N s/m, to
# verify); the contact's length along the string the finger's thickness (Chadefaux 2013: ~1 cm
# at rest); the slipping phase: harpists 3 ms (Chadefaux 2012, Table III), guitarists ~0.5 ms
# (quoted there). ``PLUCK_SLIP_S`` fitted to the Iowa pizzicato's early spectra (16 notes at
# mf, harmonics 2-8: 0.5 ms +4 dB, 1.5 ms -5 dB on average; scripts/strings/violin_pizz.py notes).
PLUCK_SLIP_S = 0.8e-3
PLUCK = en.Pluck(k_n_m=1.5e3, r_n_s_m=2.0, width_m=0.010, slip_s=PLUCK_SLIP_S)

BODY = bd.BodySpec(
    signature=(
        # M Table 8.3; A0's row is inconsistent as printed: its mass at the bridge is chosen so
        # its admittance peak is a third of B1-'s (provisional), its area is the f-holes' air
        bd.Mode("A0", 281.0, 18.0, 0.30, 1.2e-2),
        bd.Mode("CBR", 411.0, 29.0, 0.15, 2e-3),
        bd.Mode("B1-", 470.0, 36.0, 0.12, 1.2e-2),
        bd.Mode("B1+", 581.0, 58.0, 0.04, -1.0e-2),
        bd.Mode("M620", 620.0, 26.0, 0.20, 4e-3),
    ),
    # the statistical modes: provisional, model knowledge, to be fitted to a measured
    # admittance (the CNSM dataset, docs/strings/VIOLIN_PLAN.md "Open")
    stat_from_hz=700.0,
    stat_to_hz=12_000.0,
    spacing_hz=55.0,
    q_stat=40.0,
    mass_stat_kg=0.08,
    area_stat_m2=2.5e-3,
    bridge_mass_kg=1.5e-3,
    bridge_f_hz=3000.0,
    bridge_q=3.0,
)


def grids(fs: float = en.FS_SIM) -> list[fd.Grid]:
    out = []
    for s, f0, t in zip(STRINGS, OPEN_HZ, tensions_n(), strict=True):
        t60_1 = 6.91 * s.q1 / (math.pi * f0)
        out.append(fd.build(LENGTH_M, t, s.rho_l, s.ei, (f0, t60_1, 4000.0, T60_4K_S), fs))
    return out


def torsion_grids(fs: float = en.FS_SIM, strings=None, torsion=None) -> list[fd.Grid]:
    """Each string's surface twist as a grid: speed ``speed_ratio`` times the transverse one,
    mass per length ``mass_frac`` rho_l, constant Q."""
    strings = strings or STRINGS
    torsion = torsion or TORSION
    out = []
    for s, ts, f0 in zip(strings, torsion, OPEN_HZ, strict=True):
        c = ts.speed_ratio * 2 * LENGTH_M * f0
        m = ts.mass_frac * s.rho_l
        f1 = c / (2 * LENGTH_M)
        t60 = 6.91 * ts.q / (math.pi * f1)
        out.append(fd.build(LENGTH_M, m * c * c, m, 0.0, (f1, t60, 4 * f1, t60 / 4), fs))
    return out


def nominal_tensions_n() -> list[float]:
    """Each string's tension at its free pitch (the ideal string's T = rho_l (2 L f0)^2)."""
    return [s.rho_l * (2 * LENGTH_M * f0) ** 2 for s, f0 in zip(STRINGS, OPEN_HZ, strict=True)]


# Tuned by the bow, as a violinist tunes (2026-12-16; the viola's, the cello's and the bass's
# method): bowed, the model's open strings sounded 6-9 c under their free pitch
# (docs/strings/VIOLIN_PLAN.md "The bowed pitch"; K. 622's Adagio and the Serenade put the violins
# ~10 c under the cello, which is tuned so). ``config/strings/violin/tuning.json``
# (scripts/strings/violin_tuning.py) holds each string's tension factor over the nominal one that
# puts its bowed mf open string at pitch. Without the file: the nominal tensions, as before.
TUNE_BY_BOW = True
TUNING_JSON = Path(__file__).resolve().parents[3] / "config" / "strings" / "violin" / "tuning.json"


def bow_tuning() -> tuple[float, ...]:
    if not TUNE_BY_BOW or not TUNING_JSON.exists():
        return (1.0,) * 4
    return tuple(json.loads(TUNING_JSON.read_text(encoding="utf-8"))["tension_factor"])


def tensions_n() -> list[float]:
    """The strings' tensions as tuned (``TUNE_BY_BOW``): the grids' and the player's."""
    return [t * k for t, k in zip(nominal_tensions_n(), bow_tuning(), strict=True)]


# The body: a measured violin's (VN2: config/strings/violin/bodies/, fitted by
# scripts/strings/violin_body_fit.py to the CNSM dataset), or None for the first session's provisional
# one (McLennan's signature modes, statistical modes and a bridge above them).
BODY_VIOLIN: str | None = "Stoppani"


# A mute on the bridge's top (con sordino; ``simulate(mute_kg=)``, docs/strings/VIOLIN_PLAN.md "The mute"):
# a mass on a compliant clip (``body.with_mute``), fitted through the body's transfer function to
# the Philharmonia violinist's con sordino against his ordinary notes (14 notes, third-octave bands
# re 400-1250 Hz from 630 Hz up: 2.2 dB rms; a rigid mass fits 6.8 dB at best, 1 g: it can't let
# the top octave recover as his does). Fitted, three unknowns over 12 bands; a rubber mute's few
# grams, its clip's resonance and damping not measured.
MUTE_KG = 1.3e-3
MUTE_F_HZ = 1100.0
MUTE_Q = 2.5


# -- col legno (docs/strings/VIOLIN_PLAN.md "Col legno"; the cello's, CELLO_PLAN.md "Col legno",
# carried over and refitted to the Philharmonia violinist).
#
# Battuto: the bow itself strikes (``struck_bow.violin_bow``: G12's stick with its hair and
# fittings, Guettler's 60 g), its stick at ``BATTUTO_BOW_X_M`` from the frog end onto the string,
# normal to the top: the vertical polarization, driving the body by its own vertical answer
# (``vertical_gains``) through the bridge's bounce.
# Where on the stick (from the frog end): design, fitted to the Philharmonia violinist's battuto
# (scripts/strings/violin_col_legno.py, 4 notes at p, VIOLIN_PLAN.md "Col legno"): at the hair's
# middle (0.33 m, the cello's choice) the string is struck by most of the bow's mass and keeps
# little (the ring's centroid 1.18 harmonics, his 1.58; the boom -13 dB, his -22); 0.5 m 0.97 /
# -19.5; near the head, 0.62 m, 1.67 / -19.3, where less of the stick takes part.
BATTUTO_BOW_X_M = 0.62
# The strings' diameters at the stick's contact (G D A E): twice D1's radii in ``STRINGS`` (0.425,
# 0.44, 0.30 mm) and S08's plain E (0.26 mm across); the windings' wires (provisional: model
# knowledge, ~0.1 mm on the G and D, 0.08 on the A, the E plain) are read only by a sliding stick
# (the cello's ``BATTUTO_SLIDE``, off; not built on the violin).
STRING_D_M = (0.85e-3, 0.88e-3, 0.60e-3, 0.26e-3)
WIRE_D_M = (0.10e-3, 0.10e-3, 0.08e-3, 0.26e-3)
# The top's static stiffness under the bridge's feet: McLennan's violin No 2, the soundpost in its
# normal place, bass foot 70 kN/m, treble ~80 kN/m (loaded at the feet, strings slack, no bridge;
# web: https://newt.phys.unsw.edu.au/music/people/mclennan_soundpost.html, thesis p. 165), in
# parallel 150 kN/m. A0 (the air with the top breathing, the feet together) driven
# ``VERTICAL_A0_RATIO`` times every other mode; the modes counted as A0 those between
# ``A0_BAND_HZ`` (the fitted Stoppani's two near 271 and 278 Hz). The ratio fitted to the
# violinist's boom (A0's band re the strongest harmonic over 0-150 ms, his median -22 dB at pp and
# p): the cello's 3 (its ear's) gives -3 / -4 dB, 1 gives -20 (design: fitted; VIOLIN_PLAN.md
# "Col legno"). On the violin the stiffness solved gives g 0.65 (A0 1.94 at 3), the vertical
# admittance 0.3-0.7 x the measured horizontal one away from A0.
VERTICAL_STIFFNESS_N_M = 150e3
VERTICAL_A0_RATIO = 1.0
A0_BAND_HZ = (255.0, 300.0)
# The bridge's bounce (its top on its legs along its height): a violin bridge's in-plane modes ~3
# kHz rocking (``BODY.bridge_f_hz``) and ~6 kHz bouncing (provisional: model knowledge, the cello's
# own fitted at 2.3 x its rocking), Q the cello's fitted 20, the top's mass the rocking's.
BRIDGE_BOUNCE_HZ = 6000.0
BRIDGE_BOUNCE_Q = 20.0
_STRUCK: dict = {}


def vertical_gains(modes: list[bd.Mode]) -> list[float]:
    """Each mode's drive by a vertical force at the bridge over the horizontal one's (``Body.bv``):
    A0's ``VERTICAL_A0_RATIO`` times the rest's one g, that g solved to the top's static
    stiffness ``VERTICAL_STIFFNESS_N_M``."""
    comp = [1.0 / (m.mass_kg * (2 * math.pi * m.f_hz) ** 2) for m in modes]
    lo, hi = A0_BAND_HZ
    ratio = [VERTICAL_A0_RATIO if lo <= m.f_hz <= hi else 1.0 for m in modes]
    total = sum(c * r * r for c, r in zip(comp, ratio, strict=True))
    g = math.sqrt(1.0 / (VERTICAL_STIFFNESS_N_M * total))
    return [g * r for r in ratio]


def struck_bow():
    """The struck violin bow's model for the engine (built once per setting)."""
    from tutti.strings.violin import struck_bow as sb

    key = (BATTUTO_BOW_X_M, sb.ANGLE_RAD, sb.RESTITUTION, sb.HELD_Q, sb.GRIP_K_N_M,
           sb.WOOD_E_ACROSS_PA, sb.CONTACT_SOFTNESS, STRING_D_M)  # fmt: skip
    if key not in _STRUCK:
        _STRUCK[key] = sb.strike_model(
            sb.violin_bow(), BATTUTO_BOW_X_M, en.FS_SIM, None, STRING_D_M, WIRE_D_M
        )
    return _STRUCK[key]


# The fingerboard (snap pizzicato, VIOLIN_PLAN.md "Snap pizzicato"; ``engine.Board``): its end
# 58 mm from the bridge (270 mm from the nut on the 328 mm string, ``player.PIZZ_X_M``'s); the
# strings' height over it at its end G 5.5, D 5.0, A 4.5, E 3.5 mm and at the nut 0.6 / 0.5 / 0.4
# / 0.3 mm (provisional: model knowledge of a luthier's standard set-up, the G and E ends; the D,
# A between); the contact stiff and lightly damped (provisional: ebony under a string, a contact
# 50-200 x the string's own T / h at the grids' 1.5-4.8 mm spacing; its loss 0.015-0.04 of
# critical on a node's mass, G to E).
BOARD = en.Board(
    end_m=0.058,
    end_height_m=(5.5e-3, 5.0e-3, 4.5e-3, 3.5e-3),
    nut_height_m=(0.6e-3, 0.5e-3, 0.4e-3, 0.3e-3),
    k_n_m2=1e9,
    r_n_s_m2=50.0,
)


# Tratto: the stick drawn on the string with a few hairs, the friction wood's on the string (the
# cello's dry wood on metal, 0.4 / 0.3, provisional) mixed with the rosin's by the hairs' share,
# on the ribbon without the rosin's heat (``simulate(tratto=True)``). The share is the violinist's
# (design: fitted to his tratto notes re his ordinary ones, VIOLIN_PLAN.md "Col legno").
TRATTO_WOOD = (0.4, 0.3)
TRATTO_HAIR = 0.8


def tratto_friction() -> en.Friction:
    """The friction curve of the stick with ``TRATTO_HAIR`` of the hairs."""
    h = TRATTO_HAIR
    mu_s = h * FRICTION.mu_s + (1 - h) * TRATTO_WOOD[0]
    mu_d = h * FRICTION.mu_d + (1 - h) * TRATTO_WOOD[1]
    return en.Friction(mu_s, mu_d, FRICTION.v0_m_s)


def body(
    unit: int | None = None, violin: str | None = "default", vertical: bool = False
) -> en.Body:
    """A violin's body: ``violin`` one of the CNSM violins (Klimke, Levaggi, Stoppani), None
    the provisional one; ``unit`` draws the statistical modes (above 6 kHz for a measured
    body) and the radiating areas (None: a measured violin's draw nearest its recordings,
    scripts/strings/violin_radiation_fit.py; 1 for the provisional body). ``vertical``: with its
    answer to a vertical force at the bridge (``vertical_gains``, the bounce)."""
    if violin == "default":
        violin = BODY_VIOLIN
    if violin is None:
        modes = bd.unit_modes(BODY, 1 if unit is None else unit)
        vt = None
        if vertical:
            vt = bd.Vertical(
                tuple(vertical_gains(modes)), BODY.bridge_mass_kg, BRIDGE_BOUNCE_HZ, BRIDGE_BOUNCE_Q
            )
        return bd.state_space(BODY, modes, vertical=vt)
    from tutti.strings.violin import body_fit

    if unit is None:
        unit = body_fit.radiation_unit(violin)
    modes = body_fit.modes(body_fit.load(violin), BODY, unit)
    vt = None
    if vertical:
        vt = bd.Vertical(
            tuple(vertical_gains(modes)), BODY.bridge_mass_kg, BRIDGE_BOUNCE_HZ, BRIDGE_BOUNCE_Q
        )
    return bd.direct_state_space(modes, vertical=vt)


# The engine, as ``cello.ENGINE``: "rust" (the take built in Rust from the violin's spec as it
# stands, ``tutti.strings.spec.play``, bit for bit with "rust-direct"), "rust-direct" (Python builds
# the engine's model, ``engine_rust``; also what "rust" plays for a body draw ``unit`` or what the
# spec can't hold) or "python" (the reference; Rust agrees to rounding,
# tests/strings/test_bowed_rust.py). The user's call, 2026-12-10 (docs/strings/STRINGS_RUST_PLAN.md
# SR5); the reference before.
ENGINE = "rust"
# The player (``perform``), each instrument's own as ``ENGINE``: "rust" (``player_spec.take``, bit
# for bit with Python's, tests/strings/test_strings_rust_player.py; what it doesn't play yet, a
# study's patched player function and any change to the Python it ports play in Python) or "python"
# (the reference). The user's call, 2026-12-11 (docs/strings/STRINGS_RUST_PLAN.md SR6).
PLAYER = "rust"
# The stopping finger: "pad" (the fingertip as a body, the board under it and the strings'
# stretch: ``tutti.strings.violin.pad``, in Rust with its Python reference,
# docs/strings/FINGER_PLAN.md; the default since the user's ear, 2026-12-11: "everything sounds
# fine to me. I think we can adopt this") or "press" (``FINGER`` alone on the player's press
# ramp: the stop the pad seats the string into, the reference its fits were made on, and what a
# take with torsion plays).
FINGER_MODEL = "pad"


def simulate(
    ctl: en.Controls,
    unit: int | None = None,
    torsion: bool | None = None,
    bow: str | None = None,
    mute_kg: float = 0.0,
    tratto: bool = False,
    engine: str | None = None,
) -> dict:
    """``mute_kg``: a mute on the bridge's top (``body.with_mute`` on MUTE_F_HZ / MUTE_Q; 0
    none, ``MUTE_KG`` the fitted one). ``tratto``: col legno tratto (``tratto_friction`` on the
    ribbon, the whole take). Struck notes (``Controls.strikes``, col legno battuto): the bow
    strikes (``struck_bow``) in the vertical polarization, the body's own vertical answer; a snap
    pizzicato (``Controls.pluck_angle``) the same, over the fingerboard (``BOARD``). ``engine``:
    None ``ENGINE``."""
    engine = ENGINE if engine is None else engine
    if engine == "rust" and unit is None:
        from tutti.strings import spec

        try:
            return spec.play(
                "violin", ctl, torsion=torsion, bow=bow, mute_kg=mute_kg, tratto=tratto
            )
        except spec.Unrepresentable:
            pass
    tor = TORSION_ON if torsion is None else torsion
    snapped = ctl.pluck_angle is not None and bool(np.any(ctl.pluck_angle != 0.0))
    struck = bool(ctl.strikes) or snapped
    # the pad where the vertical polarization is the finger's own. The clamp plays with torsion
    # (not built), and in a take with struck or snapped notes: there the vertical polarization
    # drives the body, and the fingertip's landing would knock through it (unheard, and the
    # landing needs the arm's inertia first: docs/strings/FINGER_PLAN.md "Status")
    if FINGER_MODEL == "pad" and not tor and not struck:
        import sys

        from tutti.strings.violin import pad as _pad

        return _pad.simulate(
            sys.modules[__name__], ctl, unit, bow, mute_kg, tratto,
            engine="python" if engine == "python" else "rust",
        )  # fmt: skip
    if struck:
        # the body's own vertical drive (c unused), the board under the strings
        vert = {"vertical": 1.0, "board": BOARD}
    else:
        vert = {} if VERTICAL_C is None else {"vertical": VERTICAL_C}
    return en.simulate(
        grids(),
        bd.with_mute(body(unit, vertical=struck), mute_kg, MUTE_F_HZ, MUTE_Q),
        tratto_friction() if tratto else FRICTION,
        fingers(),
        BOW_WIDTH_M,
        ctl,
        torsion=torsion_grids() if tor else None,
        bow_model=bow_model("ribbon" if tratto else BOW if bow is None else bow, bowing_speed(ctl)),
        pluck=PLUCK if ctl.pluck_string is not None else None,
        stick=en.Stick(STICK_MODES_HZ, STICK_Q, STICK_GAIN_PER_N) if STICK_GAIN_PER_N else None,
        strike=struck_bow() if ctl.strikes else None,
        engine="rust" if engine == "rust-direct" else engine,
        **vert,
    )


def perform(
    events: list[Event],
    seconds: float,
    seed: int = 1,
    natural: bool = True,
    vibrato: bool = True,
    **kw,
) -> en.Controls:
    """The instrument as played: with a human's variation and vibrato by default
    (``player.perform``'s studies default to neither). ``PLAYER`` plays it."""
    if PLAYER == "rust":
        from tutti.strings import player_spec

        out = player_spec.take(
            "violin", events, seconds, seed=seed, natural=natural, vibrato=vibrato, **kw
        )
        if out is not None:
            return out[0]
    kw.setdefault("tensions_n", tuple(tensions_n()))
    kw.setdefault("pad_k_n_m", PLUCK.k_n_m)
    ctl, _ = player.perform(
        events, seconds, (LENGTH_M,) * 4, seed=seed, natural=natural, vibrato=vibrato, **kw
    )
    return ctl


def force_scale() -> tuple[float, ...]:
    """Each string's wave impedance sqrt(T rho_l) over the D's: the player's force per string
    (Schelleng's F_max and F_min scale with it at a given bow speed and beta). Since session 18 the
    player's default, renormalized to the A (``player.STRING_FORCE`` "z0"); session 5's version,
    normalized to the D (the A and E pressed lighter), lowered the Méditation's Helmholtz motion
    then (docs/strings/VIOLIN_PLAN.md, "Repertoire", "The bariolage's D-string bass")."""
    z = [math.sqrt(t * s.rho_l) for t, s in zip(tensions_n(), STRINGS, strict=True)]
    return tuple(zi / z[1] for zi in z)


def to_wav(x: np.ndarray, fs_out: int = 48_000) -> np.ndarray:
    from scipy import signal

    return signal.resample_poly(x, fs_out, en.FS_SIM)
