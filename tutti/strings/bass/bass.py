"""The double bass (docs/strings/BASS_PLAN.md; docs/strings/BOWED_STRINGS_PLAN.md "The double
bass"): the violin's engine and the cello's player with the bass's strings, body, bow and left
hand, each value with its source. ``simulate`` / ``perform`` as ``cello``'s.

The replica (BOWED_STRINGS_PLAN.md "replicate, then relax"; decision 3 for the bass: in data gaps
any value may move, judged by the user's ear beside Iowa's bass). Built from its sources as far as
they go, the gaps filled from the cello's values scaled by physics and marked so. An orchestral
bass (the user, 2026-12-08): steel strings (Thomastik Spirocore), four strings in fourths, a German
bow, arco then orchestral pizzicato. Sources (cache/sources/bowed_strings/double_bass/README.md):
- **G-TSP** Guettler, "Some typical properties of bowed strings" (knutsacoustics.com): orchestra
  tuning on a 1.06 m string, each string's mass per length and tension range.
- **TI** Thomastik-Infeld's double bass catalogue: Spirocore 3885 orchestra 3/4 medium, G 30.5,
  D 31.0, A 32.0, E 33.0 kg.
- **A82** Askenfelt, "Eigenmodes and tone quality of the double bass", STL-QPSR 23(4) 1982: six
  basses' bridge admittance (driven at the bass side of the bridge, parallel to the top): A0 ~65
  Hz, T1 ~110 Hz, C1 and N near the open E and A; plate modes 150-400 Hz; bridge humps ~500-600
  and ~1500 Hz; E1's fundamental ~20 dB under its second partial.
- **B04** Brown, *Acoustical studies on the flat-backed and round-backed double bass*, diss., Wien
  2004: A0 65-67 Hz, T1 / A1 115 Hz, A2 150-158, C3 155, C4 130 Hz.
- **P17** Pantelić, PhD thesis, Belgrade 2017: a 3/4 bass's string length 1020-1060 mm, bow places
  1/26 to 1/6 of the string.
- **BSW05** Bavu, Smith & Wolfe, Acta Acustica 91 (2005): an E1 string's decay on a monochord (time
  constant 7.5 s, Q ~900) and on a bass (0.45 s, Q 57); torsional Q 17.
- **WSW10** Wollman, Smith & Wolfe, ISMA 2010: E1 strings' first torsional mode 294-465 Hz.
- **G11** Guettler, "How does rosin affect sound?", 2011: string impedances violin : viola : cello :
  bass ~ 1 : 1.6 : 4 : 10.
- **M25** Mick, "An analysis of double bass vibrato", String Research Journal 15 (2025), abstract:
  40 bassists, 5.17 Hz, 19 cents wide.
"""

from __future__ import annotations

import json
import math
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from tutti.strings.violin import body as bd
from tutti.strings.violin import cello as ce
from tutti.strings.violin import engine as en
from tutti.strings.violin import fd, player
from tutti.strings.violin import violin as vn
from tutti.woodwind.air import Event

ROOT = Path(__file__).resolve().parents[3]
CONFIG = ROOT / "config" / "strings" / "bass"

LENGTH_M = 1.06  # G-TSP's orchestra string length (P17's 3/4 basses 1.02-1.06 m)
OPEN_MIDI = (28, 33, 38, 43)  # E1 A1 D2 G2
OPEN_HZ = tuple(440.0 * 2 ** ((m - 69) / 12) for m in OPEN_MIDI)
KG_F = 9.80665


@dataclass(frozen=True)
class StringSpec:
    name: str
    tension_kg: float  # the maker's nominal tension, kgf
    diameter_m: float  # overall
    ei: float  # N m^2
    eta_f: float  # Valette's internal friction (as ``cello.StringSpec``)
    eta_b: float
    eta_a: float  # 1/s
    source: str


# The strings' bending stiffness: none published for spiral or rope cores (README topic 3). A wound
# string bends on its core: Desvages' thesis takes the core's radius as half the overall one, solid
# steel (E 200 GPa): EI = E pi (r / 2)^4 / 4. design: refitted per string to the Iowa pizzicato's
# inharmonicity (``config/strings/bass/stiffness.json``, scripts/strings/bass_strings.py).
STEEL_E_PA = 200e9
# The diameters: Spirocore Mittel .052 / .070 / .085 / .111 in (web:
# https://sites.google.com/site/thebassspa/double-bass-strings, a community table; a weak source)
SPIROCORE_IN = (0.111, 0.085, 0.070, 0.052)


def _ei_core(d_m: float) -> float:
    return STEEL_E_PA * math.pi * (d_m / 4) ** 4 / 4


# Valette's losses: no bass string measured. The cello's C (M16, a steel-cored wound string) for
# the friction and bending terms, the air term set so the open E's Q at its fundamental is BSW05's
# monochord string's ~900 (provisional; the pizzicato decays against Iowa's are the check).
_ETA_F, _ETA_B = ce.STRINGS[0].eta_f, ce.STRINGS[0].eta_b
_W_E = 2 * math.pi * 440 * 2 ** ((28 - 69) / 12)
ETA_A = (1 / 900 - _ETA_F) * _W_E

STRINGS = tuple(
    StringSpec(
        name,
        kg,
        d_in * 0.0254,
        _ei_core(d_in * 0.0254),
        _ETA_F,
        _ETA_B,
        ETA_A,
        f"TI Spirocore 3885 medium {kg} kg; EI Desvages' half-radius core on the gauge",
    )
    for name, kg, d_in in zip("EADG", (33.0, 32.0, 31.0, 30.5), SPIROCORE_IN, strict=True)
)
STIFFNESS_JSON = CONFIG / "stiffness.json"


def ei_n_m2() -> tuple[float, ...]:
    """Each string's bending stiffness: fitted to Iowa's pizzicato if the fit exists."""
    if STIFFNESS_JSON.exists():
        return tuple(json.loads(STIFFNESS_JSON.read_text(encoding="utf-8"))["ei_n_m2"])
    return tuple(s.ei for s in STRINGS)


def nominal_tensions_n() -> list[float]:
    return [s.tension_kg * KG_F for s in STRINGS]


def rho_l() -> tuple[float, ...]:
    """Mass per length from the tension, the length and the pitch (G-TSP's ranges: E 37.3-44.1, A
    20.5-23.9, D 11.0-13.1, G 6.0-7.3 g/m; these 42.4 / 23.1 / 12.6 / 6.9)."""
    return tuple(
        t / (2 * LENGTH_M * f0) ** 2 for t, f0 in zip(nominal_tensions_n(), OPEN_HZ, strict=True)
    )


# The scheme's second loss point (``fd.losses``: T60 at two frequencies; the first is Valette's at
# the open string's fundamental). Valette's bending loss (the cello C's eta_b) on the bass's stiffer
# strings gave T60 0.03-0.24 s at 3 kHz, a sawtooth's 1-3 kHz partials 15-35 dB under a real
# Helmholtz corner's, the bowed tone ~30 dB dark over 2-10 kHz against all three basses. The
# strings' own loss at 2 kHz is set instead from Iowa's open-string plucks: the 2 kHz octave band's
# T60 (median of both basses' pp / mf / ff, scripts/strings/bass_band_decay.py: E 0.31, A 0.38, D
# 0.21, G 0.54 s; 1 kHz 0.40 / 0.39 / 0.69 / 1.58 s). design: the radiated decay holds the body's
# losses too, so these are lower bounds on the strings' own (the model's plucks re-measured there).
# The first point likewise (Valette's at f0 with BSW05's monochord Q left the E's and A's 250-500 Hz
# partials ringing 3-5 x Iowa's: E at 500 Hz 3.9 s, Iowa 0.73): Iowa's 500 Hz octave band, E 0.73,
# A 1.30, D 2.32, G 4.18 s (same measure).
LOSS_F1_HZ = 500.0
# The E's 500 Hz point is 0.5 s, not Iowa's 0.73: with its 2 kHz point at 0.05 s (below) the two-point
# law needs sigma0 < 0 at 0.73 (-3.1 /s: the free E string gains energy, e^3t; the first listening
# set blew up once the bow left it). design: 0.5 s gives sigma0 +1.65 /s (T60 ~4 s at E1).
STRING_T60_F1_S = (0.50, 1.30, 2.32, 4.18)
# The E's 2 kHz point at Iowa's 0.31 s let the open E, bowed from rest, slip twice a period at pp and
# mf on every seed, force and bow place (scripts/strings/bass_open_e_probe.py); 0.18 and 0.1 s still
# at pp; 0.05 s Helmholtz at pp and mf on all seeds within 2 c (ff holds its pitch with extra slips).
# design: 0.05 s for the E, 6 x under Iowa's bound on the string's own loss: the damping the bowed E
# misses is likely at the bow (the bass's wider ribbon, its hair's compliance), not the string's
# (open: BASS_PLAN.md "The open E").
LOSS_F2_HZ = 2000.0
STRING_T60_F2_S = (0.05, 0.38, 0.21, 0.54)


def valette_q(s: StringSpec, rho: float, ei: float, tension_n: float, f_hz: float) -> float:
    c2 = tension_n / rho
    kap2 = ei / rho
    w = 2 * math.pi * f_hz
    k2 = (-c2 + math.sqrt(c2 * c2 + 4 * kap2 * w * w)) / (2 * kap2)
    return (tension_n + ei * k2) / (tension_n * (s.eta_f + s.eta_a / w) + ei * s.eta_b * k2)


def t60_s(i: int, tension_n: float, f_hz: float) -> float:
    s = STRINGS[i]
    return 6.91 * valette_q(s, rho_l()[i], ei_n_m2()[i], tension_n, f_hz) / (math.pi * f_hz)


# ---------------------------------------------------------------- the body
# The one bass measured in absolute units: **GBA08** Guettler, Buen & Askenfelt, "An in-depth
# analysis of the double bass - stage floor contact", Proc. IOA 30(3) 2008, Fig. 7 (a large
# 5-string bass standing on its endpin on a stage floor, a force hammer and an accelerometer on the
# bridge's low-string side, 20-500 Hz; its axis 10 log10, 0 dB = 1 s/kg). The peaks read off it
# (cache/sources/bowed_strings/double_bass/, read by a digitizer, +-1 dB, +-3 % in frequency): A0
# 63 Hz -21.6 dB, T1 94 Hz -17.9 dB (the highest), 119 Hz -21.8, 237 Hz -19.8; each Q from the
# half-power width (rough: a hammer FFT off a printed curve), each mode's mass at the bridge
# m = Q / (omega |Y|). The bridge itself (above 500 Hz no absolute curve): A82 Fig. 11-12's clamped
# bass bridges' first mode 620-900 Hz, in place its hump at 520-580 Hz (A82 Fig. 4).
BODY_JSON = CONFIG / "body.json"
AREA_SCALE = (1.11 / 0.355) ** 2  # the plates' area over the violin's (B04 / Pantelic: 1.10 m)
# each signature mode's radiating area per kg of its mass at the bridge: the cello's A0 (2.36 m^2 at
# 5.08 kg, fitted to Wofford's radiativity) kept, so the radiation per newton is the cello's
# (provisional; the radiation law is fitted to the three references)
AREA_PER_KG = 2.36 / 5.08

# the bridge's top: a bass bridge ~90 g (A82: his 2.65 g of magnet and accelerometer "3 % of the
# bridge"; loose). First the cello's fit scaled (its top's share 8.9 of 23.6 g: 34 g; rocking at A82's
# clamped first mode, 670 Hz; Q 2.1): its hump stood 8-13 dB over A82's Dallinger bass at 500 Hz-2
# kHz (re T1) and the fitted radiated tone +12-17 dB over all three references at 630-1000 Hz. 60 g
# rocking at A82's in-place hump (520-580 Hz) with Q 1: +0-6 dB over A82 to 1.6 kHz, GBA08's 125-500
# Hz bands within 3 dB (scripts/strings/bass_body_check.py). design: the top's mass and Q swept
BRIDGE_KG = 0.060
BRIDGE_HZ = 550.0
BRIDGE_Q = 1.0


def _mode(name: str, f_hz: float, q: float, level_db10: float, sign: float = 1.0) -> bd.Mode:
    """A GBA08 peak: its level on the 10 log10 axis -> |Y| s/kg -> the mass Q / (omega |Y|)."""
    y = 10 ** (level_db10 / 10)
    m = q / (2 * math.pi * f_hz * y)
    return bd.Mode(name, f_hz, q, m, sign * AREA_PER_KG * m)


def _sig() -> tuple[bd.Mode, ...]:
    """The signature modes (GBA08's peaks); the bending modes C1 / N (A82: near the open E and A)
    are not resolved in GBA08's floor-standing curve: left out."""
    if BODY_JSON.exists():
        d = json.loads(BODY_JSON.read_text(encoding="utf-8"))
        return tuple(bd.Mode(*m) for m in d["signature"])
    return (
        _mode("A0", 63.0, 9.0, -21.6),  # Q ~9 standing (~20 lying on foam): 3.3 kg
        _mode("T1", 94.0, 13.0, -17.9),  # 1.4 kg
        _mode("P119", 119.0, 19.0, -21.8, -1.0),  # Q 16-22: 3.8 kg; sign: provisional
        _mode("P237", 237.0, 21.0, -19.8),  # 1.3 kg
    )


def _spec() -> bd.BodySpec:
    d = json.loads(BODY_JSON.read_text(encoding="utf-8")) if BODY_JSON.exists() else {}
    return bd.BodySpec(
        signature=_sig(),
        stat_from_hz=d.get("stat_from_hz", 140.0),
        stat_to_hz=12_000.0,
        # the plates' modal density: the cello's (M16: ~30 Hz) x the plates' area over the cello's
        # (2.19), but GBA08's curve shows a peak every ~40 Hz over 150-500 Hz (overlapping at Q
        # ~21): 20 Hz (provisional). Q GBA08's plate peaks' (~21). The mean mass fitted to GBA08's
        # band peaks 125-500 Hz (scripts/strings/bass_body_check.py): 2.5 kg left the model 3.4 dB
        # (10 log) over them, 5.5 kg 2.0 dB rms over 20-500 Hz (draw 1; the cello's 1.10 kg). Above
        # 500 Hz (no absolute curve) the model falls ~6-10 dB less than A82's Dallinger bass re T1
        # (his Figs. 4 and 8 disagree by 15 dB on that bass's T1 / A0): left open
        spacing_hz=d.get("spacing_hz", 20.0),
        q_stat=d.get("q_stat", 21.0),
        mass_stat_kg=d.get("mass_stat_kg", 5.5),
        area_stat_m2=d.get("area_stat_m2", 2.5e-3 * AREA_SCALE),
        bridge_mass_kg=d.get("bridge_kg", BRIDGE_KG),
        bridge_f_hz=d.get("bridge_hz", BRIDGE_HZ),
        bridge_q=d.get("bridge_q", BRIDGE_Q),
    )


BODY = _spec()
BODY_UNIT = 1
RADIATION_JSON = CONFIG / "radiation.json"


def _radiation() -> bd.Radiation:
    if not RADIATION_JSON.exists():
        return bd.Radiation(1.0, 1.0, 1.0, 1e9, 0.0, "provisional: the areas as BODY gives them")
    r = json.loads(RADIATION_JSON.read_text(encoding="utf-8"))
    return bd.Radiation(r["air"], r["plate"], r["stat"], r["knee_hz"], r["slope"], r["source"])


RADIATION = _radiation()


# A0 cancels the walls (session 2): the cavity is nearly closed, so at low frequency the air pushed
# out of the f-holes is the walls' volume change, opposite (the Helmholtz resonator's two degrees of
# freedom: the monopole falls steeply below A0, peaks at it). With independent modes that holds when
# the modes' static volume compliances sum to zero, sum A_i / (m_i w_i^2) = 0, which sets A0's area
# from the walls' (sign included). The fitted law had found A0's size (0.097 m^2 against the 0.084
# this gives) but its sign was the walls', so the body breathed twice below A0: E1's fundamental too
# strong whenever A0 was, and the fit held A0 at x 0.06, A1-D2's fundamentals 3-11 dB under three real
# basses (scripts/strings/bass_phil_copy.py). ``law.air`` is then unused.
A0_CANCELS = False  # take B (session 2) sets it: awaiting the ear
# The signature plate modes' areas past ``law.plate`` (T1's), each its own: their areas are
# provisional (AREA_PER_KG), and one factor for all made the fit hold T1 (and with it A0) down to tame
# P237's peak (the 250 Hz band +13-16 dB on E1-G2). Fitted with the law (``bass_tone.py fit``).
SIGNATURE_REL = dict(json.loads(RADIATION_JSON.read_text(encoding="utf-8")).get("signature_rel", {})
                     if RADIATION_JSON.exists() else {})  # fmt: skip


def radiating_areas(modes: list[bd.Mode], law: bd.Radiation) -> list[float]:
    """Each mode's radiating area under ``law`` (A0's from the cancellation when ``A0_CANCELS``)."""
    names = {m.name for m in BODY.signature}
    out = []
    for m in modes:
        if m.name == "A0":
            out.append(m.area_m2 * law.air)
        elif m.name in names:
            out.append(m.area_m2 * law.plate * SIGNATURE_REL.get(m.name, 1.0))
        else:
            out.append(m.area_m2 * law.stat_scale(m.f_hz))
    if A0_CANCELS:
        i0 = next(i for i, m in enumerate(modes) if m.name == "A0")
        walls = sum(a / (m.mass_kg * (2 * math.pi * m.f_hz) ** 2)
                    for i, (m, a) in enumerate(zip(modes, out, strict=True)) if i != i0)  # fmt: skip
        m0 = modes[i0]
        out[i0] = -walls * m0.mass_kg * (2 * math.pi * m0.f_hz) ** 2
    return out


def body(unit: int | None = None, law: bd.Radiation | None = None) -> en.Body:
    """As ``cello.body``: the signature modes and one draw of the statistical ones."""
    law = RADIATION if law is None else law
    modes = bd.unit_modes(BODY, BODY_UNIT if unit is None else unit)
    areas = radiating_areas(modes, law)
    out = [bd.Mode(m.name, m.f_hz, m.q, m.mass_kg, a) for m, a in zip(modes, areas, strict=True)]
    return bd.state_space(BODY, out)


# ---------------------------------------------------------------- tuning
TUNE_IN_SITU = True
TUNE_BY_BOW = True
TUNING_JSON = CONFIG / "tuning.json"
_TUNED_CACHE: dict = {}


def _tuned(unit: int) -> tuple[float, ...]:
    """As ``cello._tuned``: each open string in tune on the bridge's admittance."""
    key = (unit, BODY, LENGTH_M, STRINGS)
    if key in _TUNED_CACHE:
        return _TUNED_CACHE[key]
    b = body(unit)
    out = []
    for rho, f0, t in zip(rho_l(), OPEN_HZ, nominal_tensions_n(), strict=True):
        w = 2 * math.pi * f0
        x_per_n = (bd.admittance(b, np.array([f0]))[0] / (1j * w)).real
        for _ in range(8):
            t = rho * (2 * (LENGTH_M + t * x_per_n) * f0) ** 2
        out.append(t)
    _TUNED_CACHE[key] = tuple(out)
    return _TUNED_CACHE[key]


def bow_tuning() -> tuple[float, ...]:
    if not TUNE_BY_BOW or not TUNING_JSON.exists():
        return (1.0,) * 4
    return tuple(json.loads(TUNING_JSON.read_text(encoding="utf-8"))["tension_factor"])


def tensions_n() -> list[float]:
    if not TUNE_IN_SITU:
        return nominal_tensions_n()
    return [t * k for t, k in zip(_tuned(BODY_UNIT), bow_tuning(), strict=True)]


def grids(fs: float = en.FS_SIM) -> list[fd.Grid]:
    out = []
    for i, (rho, ei, f0, t) in enumerate(zip(rho_l(), ei_n_m2(), OPEN_HZ, tensions_n(), strict=True)):
        t60 = (LOSS_F1_HZ, STRING_T60_F1_S[i], LOSS_F2_HZ, STRING_T60_F2_S[i])
        s0, _s1 = fd.losses(*t60, math.sqrt(t / rho), math.sqrt(ei / rho))
        if s0 < 0:  # a negative frequency-independent loss: the free string grows
            raise ValueError(f"string {'EADG'[i]}: sigma0 {s0:.2f} < 0 from T60 points {t60}")
        out.append(fd.build(LENGTH_M, t, rho, ei, t60, fs))
    return out


def impedances() -> tuple[float, ...]:
    """Each string's wave impedance sqrt(T rho_l), kg/s (G11: ~10 x the violin's)."""
    return tuple(math.sqrt(t * r) for t, r in zip(tensions_n(), rho_l(), strict=True))


# ---------------------------------------------------------------- the bow and the hand
FRICTION = ce.FRICTION
# The German bass bow: no measured bow (README topic 4). Provisional (model knowledge): ~135-145 g,
# the hair ~0.56 m long, ~1.3 x the cello's hairs. Played flat, not tilted (Guettler, "Starting
# transients": many bassists keep the hair flat), the whole ribbon on the string: 18 mm (provisional,
# no measured width). The open E from rest (scripts/strings/bass_open_e_probe.py, three seeds): a
# tilted 6 mm edge slips twice at mf / ff, 12 mm Helmholtz at pp / mf but not ff, 18 mm 2 of 3 at
# ff, 24 mm 3 of 3; no width rescues it alone (``STRING_T60_F2_S``'s note). The user asked whether
# the bow's tilt mattered (2026-12-09): it does, flat helps.
RIBBON_WIDTH_M = 0.018
BOW_HAIR_M = 0.56
BOW_HAIRS = 250
HAIR_K_N_M = vn.HAIR_K_N_M * (BOW_HAIRS / 160) * (0.65 / BOW_HAIR_M)
THERMAL_LAW = ce.THERMAL_LAW  # the cello's "g04" (the bass's softer rosin: a fit for later)
THERMAL_FORCE_N = 4.0  # the bass's mf force (the cello's W18 1.7 N on the impedance)
THERMAL_SPEED_M_S = 0.28
BOW = "full"

# The stop: the cello's finger (session 9's fitted Kelvin-Voigt end), its stiffness x the tension
# ratio (~2.3), the pad wider (provisional; the pizzicato's stopped decays are the check)
FINGER = en.Finger(k_n_m=5.0e4 * 2.3, r_n_s_m=100.0 * 2.0, width_m=0.014)
# the pluck: the cello's pad, wider on the bass's thick strings (provisional), the slip fitted later
PLUCK = en.Pluck(k_n_m=vn.PLUCK.k_n_m, r_n_s_m=vn.PLUCK.r_n_s_m, width_m=0.016, slip_s=2.4e-3)

ENGINE = "rust"


def bow_model(kind: str = BOW, speed_m_s: float | None = None) -> en.BowModel | None:
    from tutti.strings.violin import thermal

    if kind == "point":
        return None
    if kind == "ribbon":
        return en.BowModel(width_m=RIBBON_WIDTH_M, hair_k_n_m=HAIR_K_N_M)
    v = THERMAL_SPEED_M_S if speed_m_s is None else max(round(float(speed_m_s), 2), 0.02)
    return en.BowModel(
        width_m=RIBBON_WIDTH_M,
        hair_k_n_m=HAIR_K_N_M,
        thermal=thermal.kernel(force_n=THERMAL_FORCE_N, bow_speed_m_s=v),
        thermal_law=THERMAL_LAW,
        max_points=vn.RIBBON_POINTS,
    )


def simulate(ctl: en.Controls, unit: int | None = None, bow: str | None = None,
             law: bd.Radiation | None = None, engine: str | None = None) -> dict:  # fmt: skip
    return en.simulate(
        grids(),
        body(unit, law),
        FRICTION,
        (FINGER,) * 4,
        0.0,
        ctl,
        bow_model=bow_model(BOW if bow is None else bow, ce.bowing_speed(ctl)),
        pluck=PLUCK if ctl.pluck_string is not None else None,
        engine=ENGINE if engine is None else engine,
    )


slip_starts = ce.slip_starts
classify_motion = ce.classify_motion


def finger_of(offset: int, base: int) -> int | None:
    """Simandl's 1-2-4 (README topic 6): in each position the hand spans a whole tone, the first
    finger at base + 1, the second a semitone above it, the fourth (with the third) a whole tone
    above it. The half position (the first finger a semitone above the nut) is the first finger's
    step back from the position (``player.choose`` searches positions from 1, as the cello's
    backward extension), so offset 1 has a finger."""
    return {0: 1, 1: 1, 2: 2, 3: 4}.get(offset - base)


TETRA = {1: 1, 2: 2, 3: 3, 4: 3}


def place(midi: int, base: int, only: int | None = None) -> player.Place | None:
    """``player.place`` for strings in fourths: in the low positions the unison with the next open
    string (a fourth up) is played open."""
    for s in range(4) if only is None else (only,):
        d = midi - OPEN_MIDI[s]
        if d == 0 and (base <= 2 or only is not None):
            return player.Place(s, 0, 0, base)
        if d > 0:
            f = finger_of(d, base)
            if f is not None and not (d == 5 and s < 3 and base <= 2):
                return player.Place(s, f, d, base)
    return None


# Dynamics: the cello's map with its force on the impedance ratio (the bass's G over the cello's
# A), its bow at the cello's distance in shares of the string (W18's 72 mm on 0.69 m: beta 0.104 on
# the open string, inside P17's 1/26-1/6), and the cello's per-string lean.
BOW_X_M = tuple(x * LENGTH_M / ce.LENGTH_M for x in ce.BOW_X_M)
BOW_KNEE_M = ce.BOW_KNEE_M * LENGTH_M / ce.LENGTH_M
FORCE_SCALE = 1.0  # over the cello's map on the impedance ratio (design: by ear)
# The per-string lean (``cello._force_by_dynamic``: force x (Z0 / Z0_G)^(p - 1) over the impedance
# share): the cello's (pp 1, mf 0.25, f 0.6) left the open E and A slipping twice a period at mf once
# the strings had Iowa's losses (Schelleng's minimum ~ Z0^2 / R): bowed from rest, three seeds, the
# open E needs 8-12 N, the A 5.6-7.5 N, the D and G 3.2-3.4 N (they flatten 10-40 c above ~5 N)
# (scripts/strings/bass_force_probe.py). Z0^1 at every dynamic puts mf at E 8.2, A 6.0, D 4.3, G
# 3.2 N. design: inside the probe's windows
FORCE_Z_POWER = (1.0, 1.0, 1.0)
PP_SPEED_M_S = ce.PP_SPEED_M_S


# The pp lean: at vel 0.15 from rest (bass_force_probe.py --vel 0.15, three seeds) the open E and A
# slipped twice a period at the map's force (E x 1.5, A x 2 Helmholtz), the open D and G 1 of 3 (x 1.5
# all Helmholtz); at vel 0.3 every string Helmholtz at x 1-2. design: the pp point's force x 1.7 (the
# held pitch then 2-10 c flat in the probe), as the cello leans more at pp (CELLO_PLAN.md session 7).
PP_LEAN = 1.7


def _dynamics_points() -> tuple:
    r = impedances()[3] / ce.impedances()[3]
    out = [(v, s, f * r * FORCE_SCALE, x) for (v, s, f, _), x in zip(ce.DYNAMICS_POINTS, BOW_X_M, strict=True)]
    v, s, f, x = out[0]
    out[0] = (v, s, f * PP_LEAN, x)
    return tuple(out), r


DYNAMICS_POINTS, FORCE_RE_CELLO = _dynamics_points()


def force_scale() -> tuple[float, ...]:
    z = impedances()
    return tuple(zi / z[3] for zi in z)


def _force_by_dynamic(ctl: en.Controls) -> None:
    """``cello._force_by_dynamic`` on the bass's strings and map."""
    zr = np.asarray(force_scale())
    f_a = (ctl.bow_force_n / zr[None, :]).sum(axis=1)
    pp, mf, f = (DYNAMICS_POINTS[i][2] for i in range(3))
    mf_lo = mf * (BOW_KNEE_M / LENGTH_M) ** ce.STOP_FORCE_POWER
    nodes = np.log([pp, mf_lo, mf, f])
    p_pp, p_mf, p_f = FORCE_Z_POWER
    pw = np.interp(np.log(np.maximum(f_a, 1e-9)), nodes, [p_pp, p_mf, p_mf, p_f])
    ctl.bow_force_n = ctl.bow_force_n * zr[None, :] ** (pw[:, None] - 1.0)


def _bow_length(speaking: np.ndarray, force: np.ndarray) -> np.ndarray:
    return ce._VIOLIN_BOW_LENGTH(np.minimum(np.asarray(speaking) / BOW_KNEE_M, 1.0), force)


def _stop_force(speaking: np.ndarray, force: np.ndarray) -> np.ndarray:
    speaking = np.asarray(speaking, dtype=float)
    s = ce._VIOLIN_BOW_LENGTH(np.maximum(speaking, BOW_KNEE_M), force)
    semis = 12 * np.log2(LENGTH_M / np.maximum(speaking, 1e-3))
    on = np.clip(semis, 0.0, 1.0)
    up = np.clip((semis - ce.STOP_LEAN_FROM) / (ce.STOP_LEAN_TO - ce.STOP_LEAN_FROM), 0.0, 1.0)
    lean = ce.STOP_LEAN_LOW + (ce.STOP_LEAN_HIGH - ce.STOP_LEAN_LOW) * up
    return (s / LENGTH_M) ** ce.STOP_FORCE_POWER * (1 + (lean - 1) * on)


def stop_correction_m():
    ts = tensions_n()
    k, r = FINGER.k_n_m, FINGER.r_n_s_m

    def corr(string: int, offset: int) -> float:
        w = 2 * math.pi * OPEN_HZ[string] * 2 ** (offset / 12)
        return ts[string] / k / (1 + (w * r / k) ** 2)

    return corr


# The attack's acceleration per string (``cello.ATTACK_STRING``: Guettler's force per acceleration
# ~ Z0 / f0): each string kept at the D's margin (the cello keeps its second string's)
def _attack_string() -> tuple[float, ...]:
    r = [z / f0 for z, f0 in zip(impedances(), OPEN_HZ, strict=True)]
    return tuple(min(1.0, r[2] / x) for x in r)


ATTACK_STRING = _attack_string()

# M25's bassists: 5.17 Hz, 19 cents wide (taken as the whole swing: half 9.5; abstract only)
VIBRATO_HZ = 5.17
VIBRATO_CENTS = 9.5

# Orchestral pizzicato: plucked over the fingerboard's end region, nearer the middle than jazz's
# (README topic 5; Guettler's note): the cello's 13 cm on 0.69 m scaled (provisional; fitted later)
PIZZ_X_M = 0.13 * LENGTH_M / ce.LENGTH_M
PIZZ_FORCE = tuple(
    (v, f * float(np.mean(tensions_n())) / float(np.mean(vn.tensions_n())))
    for v, f in player.PIZZ_FORCE
)

PROFILE = {
    **{k: v for k, v in ce.PROFILE.items()},
    "OPEN_MIDI": OPEN_MIDI,
    "STRING_NAMES": "EADG",
    "finger_of": finger_of,
    "place": place,
    "TETRA": TETRA,
    "BOW_LENGTH_M": BOW_HAIR_M,
    "HAIR_LENGTH_M": BOW_HAIR_M,
    "DYNAMICS_POINTS": DYNAMICS_POINTS,
    "_bow_length": _bow_length,
    "STOP_FORCE": _stop_force,
    "ATTACK_STRING": ATTACK_STRING,
    "VIBRATO_HZ": VIBRATO_HZ,
    "VIBRATO_CENTS": VIBRATO_CENTS,
    "PIZZ_X_M": PIZZ_X_M,
    "PIZZ_FORCE": PIZZ_FORCE,
    "WANDER_X_M": ce.PROFILE["WANDER_X_M"] * LENGTH_M / ce.LENGTH_M,
    "FINGER_FULL_R": FINGER.r_n_s_m,
    "FINGER_CLAMP_FROM": FINGER.clamp_from,
    "BATTUTO_X_M": 0.11,
    "TASTO_X_M": 0.20,
    "PONT_X_M": 0.008,
    # the German bow (provisional, model knowledge): 140 g, its balance and inertia the cello bow's
    # scaled by the mass and (0.70 / 0.72)^2
    "BOW_MASS_KG": 0.140,
    "BOW_BALANCE_M": 0.175,
    "BOW_J_KG_M2": 0.0066 * 140 / 80 * (0.70 / 0.72) ** 2,
    "HAIR_TENSION_N": 71.0 * BOW_HAIRS / 190,
}
VIOLIN_PROFILE = {
    "stop_correction_m": stop_correction_m,
    "tensions_n": tensions_n,
    "force_scale": force_scale,
}


@contextmanager
def playing():
    """The bassist's hand and bow on ``player`` (the cello's ``playing`` for the bass)."""
    from tutti.strings.violin import fingering as fg

    saved = {k: getattr(player, k) for k in PROFILE}
    saved_vn = {k: getattr(vn, k) for k in VIOLIN_PROFILE}
    saved_fg = fg.finger_of
    try:
        for k, v in PROFILE.items():
            setattr(player, k, v)
        for k, v in VIOLIN_PROFILE.items():
            setattr(vn, k, v)
        fg.finger_of = finger_of
        yield
    finally:
        for k, v in saved.items():
            setattr(player, k, v)
        for k, v in saved_vn.items():
            setattr(vn, k, v)
        fg.finger_of = saved_fg


def perform(events: list[Event], seconds: float, seed: int = 1, natural: bool = True,
            vibrato: bool = True, **kw) -> en.Controls:  # fmt: skip
    ctl, _ = perform_plan(events, seconds, seed, natural, vibrato, **kw)
    return ctl


def perform_plan(events, seconds, seed=1, natural=True, vibrato=True, **kw):
    kw.setdefault("tensions_n", tuple(tensions_n()))
    kw.setdefault("pad_k_n_m", PLUCK.k_n_m)
    by_dynamic = "force_scale" not in kw
    kw.setdefault("force_scale", force_scale())
    with playing():
        ctl, plan = player.perform(
            events, seconds, (LENGTH_M,) * 4, seed=seed, natural=natural, vibrato=vibrato, **kw
        )
    if by_dynamic:
        _force_by_dynamic(ctl)
    return ctl, plan


to_wav = ce.to_wav
