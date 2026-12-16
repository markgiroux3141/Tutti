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

# The C extension (DB3, BASS_PLAN.md "The C extension"): the E string carried past the nut to C1
# (an orchestral bass's mechanical extension, model knowledge; the Iowa 2012 bass has one), the
# same string longer: 1.3355 m. A gate at the old nut stops it for E1 and up (closed: every E-string
# note keeps its place and pitch); for C1-D#1 the player opens it and the extension's keys stop the
# string behind it (C#1, D1, D#1) or none (C1). The gate and the keys are contacts on the string
# with its finger model (``FINGER``: a padded stop, provisional), set ``EXTENSION_LEAD_S`` before
# the note and pressed over ``EXTENSION_RAMP_S``; the string behind the closed gate is damped by a
# light touch (``EXTENSION_DAMP_PRESS``, provisional: model knowledge). On by default since the
# user heard it (2026-12-10: "it works"; docs/strings/BASS_PLAN.md "The C extension").
EXTENSION = True
EXTENSION_LOW_MIDI = 24  # C1
EXTENSION_LEAD_S = 0.03
EXTENSION_RAMP_S = 0.01
EXTENSION_DAMP_PRESS = 0.25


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
# The E's 500 Hz point is 0.5 s, not Iowa's 0.73: with its 2 kHz point at 0.05 s (below) the
# two-point law needs sigma0 < 0 at 0.73 (-3.1 /s: the free E string gains energy, e^3t; the first
# listening set blew up once the bow left it). design: 0.5 s gives sigma0 +1.65 /s (T60 ~4 s at E1).
STRING_T60_F1_S = (0.50, 1.30, 2.32, 4.18)
# The E's 2 kHz point at Iowa's 0.31 s let the open E, bowed from rest, slip twice a period at pp
# and mf on every seed, force and bow place (scripts/strings/bass_open_e_probe.py); 0.18 and 0.1 s
# still at pp; 0.05 s Helmholtz at pp and mf on all seeds within 2 c (ff holds its pitch with extra
# slips). design: 0.05 s for the E, 6 x under Iowa's bound on the string's own loss: the damping the
# bowed E misses is likely at the bow (the bass's wider ribbon, its hair's compliance), not the
# string's (open: BASS_PLAN.md "The open E").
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
# bridge"; loose). First the cello's fit scaled (its top's share 8.9 of 23.6 g: 34 g; rocking at
# A82's clamped first mode, 670 Hz; Q 2.1): its hump stood 8-13 dB over A82's Dallinger bass at 500
# Hz-2 kHz (re T1) and the fitted radiated tone +12-17 dB over all three references at 630-1000 Hz.
# 60 g rocking at A82's in-place hump (520-580 Hz) with Q 1: +0-6 dB over A82 to 1.6 kHz, GBA08's
# 125-500 Hz bands within 3 dB (scripts/strings/bass_body_check.py). design: the top's mass and Q
# swept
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
# the statistical modes' draw (``body.unit_modes``: one plausible bass of many). Draw 1 left narrow
# holes and peaks of 5-9 dB at 1.2, 1.7-1.9 and 3 kHz against three real basses; twenty draws, each
# with the radiation refitted (scripts/strings/bass_radiation_refit.py, the cello's draw 10 method):
# 9, 10, 20 best (6.7-7.0 dB on left-out notes, draw 1 7.7); 20 chosen by ear (the user, 2026-12-10)
BODY_UNIT = 20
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
# strong whenever A0 was, and the fit held A0 at x 0.06, A1-D2's fundamentals 3-11 dB under three
# real basses (scripts/strings/bass_phil_copy.py). ``law.air`` is then unused. On since the
# radiation refit (2026-12-10): GBA08 Fig. 8 (the model's own bass, hammer to sound pressure;
# digitized) falls ~30 dB from 63 to 40 Hz ("radiates poorly ... below its Helmholtz resonance"),
# Brown 2004 likewise; the three recordings' 42-60 Hz harmonics agree. Without it the refit left the
# lowest fundamentals 6-17 dB strong.
A0_CANCELS = True
# The signature plate modes' areas past ``law.plate`` (T1's), each its own: their areas are
# provisional (AREA_PER_KG), and one factor for all made the fit hold T1 (and with it A0) down to
# tame P237's peak (the 250 Hz band +13-16 dB on E1-G2). Fitted with the law (``bass_tone.py fit``).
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


# The body's answer to a push down the bridge (col legno battuto; the cello's method, CELLO_PLAN.md
# "The body's boom", ``cello.vertical_gains``): each mode's drive by a vertical force at the feet
# over the horizontal one's, A0 (the top breathing, the feet together) ``VERTICAL_A0_RATIO`` times
# the others' one g, that g solved so the top's static stiffness under the feet is
# ``VERTICAL_STIFFNESS_N_M``. No bass measured: the cello's (Paupy et al. 2025, 246 kN/m) and its
# ratio 3 (the cellist's boom by ear), provisional; the bridge's bounce along its height at twice
# its rocking (``BRIDGE_HZ``), as the cello's, Q 20. Fitted against the Philharmonia bassist's
# battuto in BASS_PLAN.md "Group 5, col legno".
VERTICAL_STIFFNESS_N_M = ce.VERTICAL_STIFFNESS_N_M
VERTICAL_A0_RATIO = ce.VERTICAL_A0_RATIO
BRIDGE_BOUNCE_HZ = 2.0 * BRIDGE_HZ
BRIDGE_BOUNCE_Q = ce.BRIDGE_BOUNCE_Q


def vertical_gains(modes: list[bd.Mode]) -> list[float]:
    """Each mode's drive by a vertical force at the feet over the horizontal one's (``Body.bv``)."""
    comp = [1.0 / (m.mass_kg * (2 * math.pi * m.f_hz) ** 2) for m in modes]
    ratio = [VERTICAL_A0_RATIO if m.name == "A0" else 1.0 for m in modes]
    total = sum(c * r * r for c, r in zip(comp, ratio, strict=True))
    g = math.sqrt(1.0 / (VERTICAL_STIFFNESS_N_M * total))
    return [g * r for r in ratio]


def body(
    unit: int | None = None, law: bd.Radiation | None = None, vertical: bool = False
) -> en.Body:
    """As ``cello.body``: the signature modes and one draw of the statistical ones; ``vertical``:
    with its answer to a push down the bridge (``vertical_gains``)."""
    law = RADIATION if law is None else law
    modes = bd.unit_modes(BODY, BODY_UNIT if unit is None else unit)
    areas = radiating_areas(modes, law)
    out = [bd.Mode(m.name, m.f_hz, m.q, m.mass_kg, a) for m, a in zip(modes, areas, strict=True)]
    vt = None
    if vertical:
        vt = bd.Vertical(tuple(vertical_gains(out)), BRIDGE_KG, BRIDGE_BOUNCE_HZ, BRIDGE_BOUNCE_Q)
    return bd.state_space(BODY, out, vertical=vt)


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
    for i, (rho, ei, _f0, t) in enumerate(
        zip(rho_l(), ei_n_m2(), OPEN_HZ, tensions_n(), strict=True)
    ):
        t60 = (LOSS_F1_HZ, STRING_T60_F1_S[i], LOSS_F2_HZ, STRING_T60_F2_S[i])
        s0, _s1 = fd.losses(*t60, math.sqrt(t / rho), math.sqrt(ei / rho))
        if s0 < 0:  # a negative frequency-independent loss: the free string grows
            raise ValueError(f"string {'EADG'[i]}: sigma0 {s0:.2f} < 0 from T60 points {t60}")
        length = extension_m() if EXTENSION and i == 0 else LENGTH_M
        out.append(fd.build(length, t, rho, ei, t60, fs))
    return out


def extension_m() -> float:
    """The E string's length with the C extension (to ``EXTENSION_LOW_MIDI``)."""
    return LENGTH_M * 2 ** ((OPEN_MIDI[0] - EXTENSION_LOW_MIDI) / 12)


def impedances() -> tuple[float, ...]:
    """Each string's wave impedance sqrt(T rho_l), kg/s (G11: ~10 x the violin's)."""
    return tuple(math.sqrt(t * r) for t, r in zip(tensions_n(), rho_l(), strict=True))


# ---------------------------------------------------------------- the bow and the hand
FRICTION = ce.FRICTION
# The German bass bow: no measured bow (README topic 4). Provisional (model knowledge): ~135-145 g,
# the hair ~0.56 m long, ~1.3 x the cello's hairs. Played flat, not tilted (Guettler, "Starting
# transients": many bassists keep the hair flat), the whole ribbon on the string: 18 mm
# (provisional, no measured width). The open E from rest (scripts/strings/bass_open_e_probe.py,
# three seeds): a tilted 6 mm edge slips twice at mf / ff, 12 mm Helmholtz at pp / mf but not ff, 18
# mm 2 of 3 at ff, 24 mm 3 of 3; no width rescues it alone (``STRING_T60_F2_S``'s note). The user
# asked whether the bow's tilt mattered (2026-12-09): it does, flat helps.
RIBBON_WIDTH_M = 0.018
BOW_HAIR_M = 0.56
BOW_HAIRS = 250
HAIR_K_N_M = vn.HAIR_K_N_M * (BOW_HAIRS / 160) * (0.65 / BOW_HAIR_M)
THERMAL_LAW = ce.THERMAL_LAW  # the cello's "g04" (the bass's softer rosin: a fit for later)
THERMAL_FORCE_N = 4.0  # the bass's mf force (the cello's W18 1.7 N on the impedance)
THERMAL_SPEED_M_S = 0.28
BOW = "full"
RIBBON_POINTS = vn.RIBBON_POINTS  # the ribbon's contact points across its width
HAIR_WAVES = True  # the hair's longitudinal waves (``hair_waves``) on the bow's contact

# The stop: the cello's finger (session 9's fitted Kelvin-Voigt end), its stiffness x the tension
# ratio (~2.3), the pad wider (provisional; the pizzicato's stopped decays are the check)
FINGER = en.Finger(k_n_m=5.0e4 * 2.3, r_n_s_m=100.0 * 2.0, width_m=0.014)
# the pluck: the cello's pad, wider on the bass's thick strings (provisional), the slip fitted later
PLUCK = en.Pluck(k_n_m=vn.PLUCK.k_n_m, r_n_s_m=vn.PLUCK.r_n_s_m, width_m=0.016, slip_s=2.4e-3)

# The engine, as ``cello.ENGINE``: "rust" (the take built in Rust from the bass's spec as it stands,
# ``tutti.strings.spec.play``), "rust-direct" (``engine_rust``) or "python" (the reference).
ENGINE = "rust"
# The player, as ``violin.PLAYER``: "rust" or "python" (the reference).
PLAYER = "rust"
# The stopping finger, as ``violin.FINGER_MODEL``: "pad" (the fingertip as a body and the board
# under it, ``tutti.strings.violin.pad``, docs/strings/FINGER_PLAN.md F5; the default since the
# user's ear, 2026-12-11; the steel strings' stretch is off, ``pad.STRETCH_ON``; the extension's
# gate and keys stay clamps beside the fingertips, ``pad.clamps_past``) or "press" (``FINGER``
# alone on the player's press ramp).
FINGER_MODEL = "pad"

# The user's bowed-tone picks (docs/fable/BASS_TONE_FABLE.md rounds 3-11; ``ode11_7``, "we should
# adopt it"), the bass's defaults since 2026-12-10 (scripts/strings/bass_picks_proof.py: the
# approved take sample for sample): - the tick: the rosin's grain made by sliding, growing as the
# sliding speed's square (the engine's law is its 0.75 power) from 1 m/s, so it sounds in the main
# slip only, a tick a period, at 4-16 kHz, 5 x the violin's grain (``PROFILE``'s ROSIN_*). design:
# fitted to the bassist's noise at 4 kHz (scripts/strings/fable_bass_depth.py "tick"; round 6), the
# band by ear
ROSIN_SLIP_V_M_S = 1.0
ROSIN_SLIP_EXP = 2.0
# - the hair's longitudinal waves (``engine.HairWaves``, the violin's option, off there), the
# contact at the hair's middle, the first quarter-wave mode's Q 2 (round 9's Q 5 "less distorted",
# then Q 2 with ``ode11_7``, round 11: "the hair absorbs more"). The hair's E and density the
# violin's (provisional there)
HAIR_WAVE_Q = 2.0
# - the bow's inertia (``engine.Hand``): the bow and what of the hand moves with it, held to the
#   planned stroke by the hand's spring, critically damped. design: by ear (round 10: "most of the
#   notes seem pretty in control"), the German bow's 140 g with the hand's share
HAND = en.Hand(0.6, 300.0, 2 * math.sqrt(300.0 * 0.6))


def hair_waves(hair_k_n_m: float = HAIR_K_N_M, q: float = HAIR_WAVE_Q) -> en.HairWaves:
    """``violin.hair_waves`` for the bass's bow (the contact at the hair's middle): E A from the
    spring ``hair_k_n_m``, the violin's hair (E 5 GPa, 1300 kg/m^3: provisional there)."""
    c = math.sqrt(vn.HAIR_E_PA / vn.HAIR_RHO_KG_M3)
    half = BOW_HAIR_M / 2
    ea = hair_k_n_m / (2 / half)
    g = math.exp(-math.pi / (2 * q))
    w = 2 * math.pi * c / (4 * half) / en.FS_SIM
    qa, qb, qc = 1 - g * g, -2 + 2 * g * g * math.cos(w), 1 - g * g
    a = (-qb - math.sqrt(qb * qb - 4 * qa * qc)) / (2 * qa)
    pd = math.atan2(a * math.sin(w), 1 - a * math.cos(w)) / w
    d = max(int(round(2 * half / c * en.FS_SIM - pd)), 2)
    return en.HairWaves(ea / c, (d, d), a)


def bow_model(kind: str = BOW, speed_m_s: float | None = None) -> en.BowModel | None:
    from tutti.strings.violin import thermal

    if kind == "point":
        return None
    tick = {"rosin_slip_v_m_s": ROSIN_SLIP_V_M_S, "rosin_slip_exp": ROSIN_SLIP_EXP}
    if kind == "ribbon":
        return en.BowModel(
            width_m=RIBBON_WIDTH_M,
            hair_k_n_m=HAIR_K_N_M,
            max_points=RIBBON_POINTS,
            hair_waves=hair_waves(HAIR_K_N_M) if HAIR_WAVES else None,
            **tick,
        )
    v = THERMAL_SPEED_M_S if speed_m_s is None else max(round(float(speed_m_s), 2), 0.02)
    return en.BowModel(
        width_m=RIBBON_WIDTH_M,
        hair_k_n_m=HAIR_K_N_M,
        thermal=thermal.kernel(force_n=THERMAL_FORCE_N, bow_speed_m_s=v),
        thermal_law=THERMAL_LAW,
        max_points=RIBBON_POINTS,
        hair_waves=hair_waves(HAIR_K_N_M) if HAIR_WAVES else None,
        **tick,
    )


# The struck bow (col legno battuto, ``struck_bow``): the German bass bow as the cello's is
# built (``struck_bow._cello_spec``: a tapered pernambuco beam, G11's taper law, G12's wood, held at
# the frog by the hand), made up to the bow's 136 g (``PROFILE["BOW_MASS_KG"]``'s makers' figures):
# the stick 0.70 m (CodaBow's German 69.6 cm overall), 7.5 mm at the head to 11 mm (provisional:
# model knowledge, a bass stick thicker than the cello's 6.3-9.4 mm), the tapered length 0.55 m,
# the head 3 g, the hair's 250 hairs of 0.56 m (``BOW_HAIRS``, ``BOW_HAIR_M``) shared between its
# ends, the fittings 10 g, the frog the rest; struck ``BATTUTO_BOW_X_M`` from the frog end (the
# hair's middle, provisional), on the strings' own diameters (``SPIROCORE_IN``; the windings 0.3 mm,
# provisional: only the sliding stick reads them, off). The tratto friction is the cello's (it fits:
# BASS_PLAN.md "Group 5"). The bass's body answers the push down by ``vertical_gains``. The mute is
# the bass's own: 25 g on a 1.3 kHz clip, Q 4,
# fitted through the bass's body to the Philharmonia bassist's con sordino notes re his ordinary
# ones (21 pairs, third octaves 250 Hz-8 kHz with a free level offset: rms 1.75 dB, unmuted 2.9;
# scripts/strings/bass_mute.py, reports/strings/bass/articulations/mute/fit.json; the grid's range
# provisional: model knowledge)
MUTE_KG = 25e-3
MUTE_F_HZ = 1300.0
MUTE_Q = 4.0
# The fingerboard (snap pizzicato, ``engine.Board``; the violin's ``BOARD`` scaled): its end ~0.2 m
# from the bridge (an orchestral bass's ~0.86 m board on the 1.06 m string), the strings' height
# over it there E 8, A 7, D 6, G 5 mm and at the nut 1.2 / 1.0 / 0.9 / 0.8 mm (provisional: model
# knowledge of an orchestral set-up, unmeasured); the contact the violin's (ebony under a string)
BOARD = en.Board(
    end_m=0.20,
    end_height_m=(8.0e-3, 7.0e-3, 6.0e-3, 5.0e-3),
    nut_height_m=(1.2e-3, 1.0e-3, 0.9e-3, 0.8e-3),
    k_n_m2=vn.BOARD.k_n_m2,
    r_n_s_m2=vn.BOARD.r_n_s_m2,
)


BATTUTO_BOW_X_M = 0.04 + BOW_HAIR_M / 2
BASS_BOW_LENGTH_M = 0.70
BASS_BOW_D_HEAD_M = 7.5e-3
BASS_BOW_D_FROG_M = 11.0e-3
BASS_BOW_TAPER_M = 0.55
_STRUCK: dict = {}


def bass_bow(hand: bool = True):
    """The German bass bow as a struck beam (``struck_bow.BowSpec``)."""
    from tutti.strings.violin import struck_bow as sb

    hair = BOW_HAIRS * math.pi * 0.1e-3**2 * 1300 * BOW_HAIR_M
    mass = PROFILE["BOW_MASS_KG"]
    length = BASS_BOW_LENGTH_M
    fittings = 0.010
    base = sb.BowSpec(
        length_m=length, d_head_m=BASS_BOW_D_HEAD_M, d_frog_m=BASS_BOW_D_FROG_M,
        taper_m=BASS_BOW_TAPER_M, taper_k_m=0.175 * length / 0.720, e_pa=22e9, rho=1200.0,
        head_kg=3.0e-3 + hair / 2, head_x_m=length, head_j=3.0e-3 * (0.014**2 + 0.026**2) / 12,
        frog_kg=0.0, frog_x_m=0.04, frog_j=0.0,
        extra=((0.0, 3 / 7 * fittings), (0.10, 4 / 7 * fittings), (0.04, hair / 2)),
        source="the cello bow's build (G11, G12) at a German bass bow's size; 136 g (makers)",
    )  # fmt: skip
    frog = mass - sb.fe(base, f_max_hz=10.0).mass_kg
    spec = sb.BowSpec(**{**base.__dict__, "frog_kg": frog,
                         "frog_j": frog * (0.070**2 + 0.035**2) / 12})  # fmt: skip
    if hand:
        spec = sb.BowSpec(**{**spec.__dict__, "grip_x_m": sb.GRIP_X_M + 0.01,
                             "grip_k_n_m": sb.GRIP_K_N_M, "grip_r_n_s_m": sb.GRIP_R_N_S_M,
                             "q": sb.HELD_Q})  # fmt: skip
    return spec


# The hand holding the stick on the string after the strike (``engine.StruckBow.hold_n`` /
# ``hold_s``; 0: off, it bounces away): the user's idea (2026-12-10), the string buzzing against
# the stick until the impacts damp it. A study (BASS_PLAN.md "Gaps heard by the user", 5).
BATTUTO_HOLD_N = 0.0
BATTUTO_HOLD_S = 0.5
# the fingerboard under a struck string too (``BOARD``; off: only snap pizzicato has it): a string
# pressed hard near the bridge reaches it
BATTUTO_BOARD = False


def struck_bow():
    """The bass bow's struck model for the engine (built once per setting)."""
    import dataclasses

    from tutti.strings.violin import struck_bow as sb

    key = (BATTUTO_BOW_X_M, BASS_BOW_D_HEAD_M, BASS_BOW_D_FROG_M, BASS_BOW_TAPER_M,
           PROFILE["BOW_MASS_KG"], sb.ANGLE_RAD, sb.RESTITUTION, sb.HELD_Q,
           sb.CONTACT_SOFTNESS, BATTUTO_HOLD_N, BATTUTO_HOLD_S)  # fmt: skip
    if key not in _STRUCK:
        d = tuple(x * 0.0254 for x in SPIROCORE_IN)
        model = sb.strike_model(
            bass_bow(), BATTUTO_BOW_X_M, en.FS_SIM, None, string_d_m=d, wire_d_m=(0.3e-3,) * 4
        )
        if BATTUTO_HOLD_N > 0.0:
            model = dataclasses.replace(model, hold_n=BATTUTO_HOLD_N, hold_s=BATTUTO_HOLD_S)
        _STRUCK[key] = model
    return _STRUCK[key]


def simulate(ctl: en.Controls, unit: int | None = None, bow: str | None = None,
             law: bd.Radiation | None = None, engine: str | None = None, mute_kg: float = 0.0,
             tratto: bool = False) -> dict:  # fmt: skip
    """``mute_kg``: a mute on the bridge's top (0 none, ``MUTE_KG`` the fitted one); ``tratto``:
    col legno tratto (``cello.tratto_friction`` on the ribbon, the whole take); struck strokes
    (``ctl.strikes``, col legno battuto) and snap pizzicato (``ctl.pluck_angle``, over ``BOARD``)
    on the vertical polarization."""
    engine = ENGINE if engine is None else engine
    if engine == "rust" and unit is None and law is None:
        from tutti.strings import spec

        try:
            return spec.play("bass", ctl, bow=bow, mute_kg=mute_kg, tratto=tratto)
        except spec.Unrepresentable:
            pass
    struck = bool(ctl.strikes)
    snapped = ctl.pluck_angle is not None and bool(np.any(ctl.pluck_angle != 0.0))
    b = body(unit, law, vertical=struck and ce.BATTUTO_BOW)
    if mute_kg:
        b = bd.with_mute(b, mute_kg, MUTE_F_HZ, MUTE_Q)
    own_v = (struck and ce.BATTUTO_BOW) or snapped  # on the body's own vertical answer
    extra: dict = {}
    if FINGER_MODEL == "pad" and not own_v:  # (struck, snapped: as ``violin.simulate``)
        import sys

        from tutti.strings.violin import pad as _pad

        ctl, extra = _pad.extras(sys.modules[__name__], ctl, own_v)
    return en.simulate(
        extra.pop("grids", None) or grids(),
        b,
        ce.tratto_friction() if tratto else FRICTION,
        (FINGER,) * 4,
        0.0,
        ctl,
        bow_model=bow_model(
            "ribbon" if tratto else BOW if bow is None else bow, ce.bowing_speed(ctl)
        ),
        pluck=PLUCK if ctl.pluck_string is not None else None,
        engine="rust" if engine == "rust-direct" else engine,
        strike=(struck_bow() if ce.BATTUTO_BOW else ce.STRIKE) if struck else None,
        vertical=extra.pop("vertical", 1.0 if own_v else None),
        board=BOARD if snapped or (struck and BATTUTO_BOARD) else None,
        hand=HAND,
        **extra,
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
    string (a fourth up) is played open. With the C extension (``EXTENSION``) C1-D#1 are the E
    string's, "open" to the player (no finger, no vibrato): the extension's keys stop them
    (``gate``)."""
    if EXTENSION and only in (None, 0) and EXTENSION_LOW_MIDI <= midi < OPEN_MIDI[0]:
        return player.Place(0, 0, midi - OPEN_MIDI[0], base)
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
# share): the cello's (pp 1, mf 0.25, f 0.6) left the open E and A slipping twice a period at mf
# once the strings had Iowa's losses (Schelleng's minimum ~ Z0^2 / R): bowed from rest, three seeds,
# the open E needs 8-12 N, the A 5.6-7.5 N, the D and G 3.2-3.4 N (they flatten 10-40 c above ~5 N)
# (scripts/strings/bass_force_probe.py). Z0^1 at every dynamic puts mf at E 8.2, A 6.0, D 4.3, G 3.2
# N. design: inside the probe's windows
FORCE_Z_POWER = (1.0, 1.0, 1.0)
PP_SPEED_M_S = ce.PP_SPEED_M_S


# The pp lean: at vel 0.15 from rest (bass_force_probe.py --vel 0.15, three seeds) the open E and A
# slipped twice a period at the map's force (E x 1.5, A x 2 Helmholtz), the open D and G 1 of 3 (x
# 1.5 all Helmholtz); at vel 0.3 every string Helmholtz at x 1-2. design: the pp point's force x 1.7
# (the held pitch then 2-10 c flat in the probe), as the cello leans more at pp (CELLO_PLAN.md
# session 7).
PP_LEAN = 1.7


def _dynamics_points() -> tuple:
    r = impedances()[3] / ce.impedances()[3]
    out = [
        (v, s, f * r * FORCE_SCALE, x)
        for (v, s, f, _), x in zip(ce.DYNAMICS_POINTS, BOW_X_M, strict=True)
    ]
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
    (v, f * float(np.mean(tensions_n())) / float(np.mean(vn.nominal_tensions_n())))
    for v, f in player.PIZZ_FORCE
)
# Snap pizzicato's pull (the pad's displacement, ``player.SNAP_PULL``): the violin's times the
# tension, as PIZZ_FORCE, so the snapped string moves about as far as the plucked one, as on the
# violin (pad and string stiffness alike on both: the string 4.2 mm at vel 0.9 against the pizz's
# 4.4). The violin's own pull moved the bass's string a quarter of its pizzicato's (-16 dB re it;
# his snaps -0.95). Provisional (scripts/strings/bass_snap.py, BASS_PLAN.md "Snap pizzicato"):
# level -5.6 dB re our pizzicato, but the board clips the vertical swing to its gap within 0.15 s
# (89-93 impacts, whatever the contact's stiffness or loss), so it falls 54 dB/s faster than the
# pizzicato where his falls 8.5 dB/s slower; open for the plucked group
SNAP_PULL = tuple(
    (v, y * float(np.mean(tensions_n())) / float(np.mean(vn.nominal_tensions_n())))
    for v, y in player.SNAP_PULL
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
    # the steps past the map's ends (``player.DYNAMICS_SOFT`` / ``DYNAMICS_LOUD``,
    # docs/strings/BOWING_RANGE_PLAN.md; heard on the ladders and adopted, 2026-12-14): ppp and
    # the softest step -7.1 and -14.9 dB re pp (the bow 170 mm from the bridge); no step above
    # ff (a faster bow gave 0.0 dB: the map runs on as it did). design: the sweeps' clean cells
    "DYNAMICS_SOFT": ((0.05, 0.35, 0.2, 1.5), (0.12, 0.7, 0.35, 1.5)),
    "DYNAMICS_LOUD": None,
    "_bow_length": _bow_length,
    "STOP_FORCE": _stop_force,
    "VIBRATO_HZ": VIBRATO_HZ,
    "VIBRATO_CENTS": VIBRATO_CENTS,
    "PIZZ_X_M": PIZZ_X_M,
    "PIZZ_FORCE": PIZZ_FORCE,
    "WANDER_X_M": ce.PROFILE["WANDER_X_M"] * LENGTH_M / ce.LENGTH_M,
    "FINGER_FULL_R": FINGER.r_n_s_m,
    "FINGER_CLAMP_FROM": FINGER.clamp_from,
    "BATTUTO_X_M": 0.11,
    # sul tasto 0.15 m from the bridge, toward the fingerboard (design: fitted to the Philharmonia
    # bassist's sul tasto against his ordinary notes, BASS_PLAN.md "Group 2, the colours", three
    # seeds): vs our ordinary notes centroid x 0.99, h1 0.0 dB, floor +2.8 dB (his x 1.05,
    # 0.92-1.22; 0.0; +2.8, -0.5-5.1); 0.20 m (over the board's end) +10.3 dB of floor, 0.23 m and
    # on the bow loses the string
    "TASTO_X_M": 0.15,
    # sul ponticello 30 mm from the bridge at the note's force (design: fitted to the Philharmonia
    # bassist's sul ponticello against his ordinary notes, BASS_PLAN.md "Group 2, the colours",
    # three seeds): vs our ordinary notes centroid x 2.56, h1 -16.5 dB, floor +7.6 dB (his x 2.72,
    # 2.29-3.12; -16.6, -19.4 to -12.2; +8.2, 5.9-10.0); the 8 mm inherited x 4.44 / -18.3 / +13.5
    "PONT_X_M": 0.030,
    # the German bow: 136 g (makers' figures: Dorfler 136.9 g with 22" of hair, web:
    # https://uptonbass.com/?p=4326; CodaBow's German 136 g, 69.6 cm, web:
    # https://www.codabow.com/collections/bass/products/infinity; Hofner AS34 132 g, 55.5 cm of
    # hair, web:
    # https://www.thomann.de/be/alfred_stingl_by_hoefner_as_34_bg_carbon_bassbogen_34.htm); its
    # balance (provisional: the makers' 8-9" are from the stick's end, ours from the hand's pivot)
    # and inertia the cello bow's scaled by the mass and (0.70 / 0.72)^2
    "BOW_MASS_KG": 0.136,
    "BOW_BALANCE_M": 0.175,
    "BOW_J_KG_M2": 0.0066 * 136 / 80 * (0.70 / 0.72) ** 2,
    # spiccato on the hair's lower part, from 0.18 m (the cello's from 0.26 m; design: fitted to the
    # Philharmonia bassist's spiccato, BASS_PLAN.md "Group 3, off the string"): the fall 0.174 ->
    # 0.138 s, the end -15.0 -> -16.5 dB (his 0.146, -17.2)
    "SPICC_HAIR_RANGE_M": (0.18, 0.45),
    # ricochet thrown at the hair's middle, 0.28 m from the frog (the cello's study's choice, its
    # hair's middle 0.30 m; BASS_PLAN.md "Group 3, off the string"): bouncing at 10.2 Hz, four
    # landings on four notes at 8 a second (0, 0.128, 0.252, 0.375 s) at 2.5-2.9 N; at the violin's
    # 0.45 m (19.7 Hz) the throw sits at its 3 N cap and lands 6 times on 4 notes. No file of his:
    # by ear.
    "RICOCHET_HAIR_M": 0.28,
    "HAIR_TENSION_N": 71.0 * BOW_HAIRS / 190,
    # the user's picks (``ROSIN_SLIP_V_M_S``'s note; BASS_TONE_FABLE.md rounds 3, 6, 7, 10, 11):
    # the tick's grain (the violin's x 5 at 4-16 kHz; the cello's x 0.25 at 50 Hz-1 kHz before)
    "ROSIN_NOISE": 5.0 * player.ROSIN_NOISE,
    "ROSIN_BAND_HZ": (4000.0, 16000.0),
    "ROSIN_POINTS": player.ROSIN_POINTS,
    # the grip (rounds 3, 7): a bow change as quick as the violinist's (the player's CNSM 7.6
    # m/s^2), no extra force at the change (round 11: "no extra force"), the bow at half speed
    # through a crossing
    "CHANGE_ACCEL": 7.6,
    "LEGATO_BITE": 1.0,
    "CROSS_SPEED": 0.5,
    # every note from rest at 4 m/s^2 whatever its dynamic (Schoonderwaldt's strong attacks 3-10),
    # the strings alike (rounds 10-11; the per-string margin ``ATTACK_STRING`` kept as a figure)
    "ATTACK_ACCEL": ((0.2, 4.0), (0.5, 4.0), (0.7, 4.0)),
    "ATTACK_STRING": None,
    # a note's attack_x (``player.ATTACK_X_RANGE``, docs/strings/GESTURES_PLAN.md): the E and A only
    # faster, their speaking limit on the slow side (at 1 m/s^2 with full force they "barely
    # sound", slow with more force the worst corner: BASS_PLAN.md rounds 8-9; ``START_STRING``
    # below starts them at x 4 and x 2 already); the D and G free
    "ATTACK_X_RANGE": ((1.0, None), (1.0, None), (None, None), (None, None)),
    # martelé (BASS_PLAN.md "Group 1, martelé"; the user, 2026-12-10, of four takes: "this one
    # works", ``4_ours_full_bite_short_ease_longer_stroke``): the violin's bite (x 2.5 the force
    # before the bow moves) eased over 30 ms, not 0.15 s (most of a 0.4 s bass note: no string
    # settled), a strong start at 10 m/s^2 (Schoonderwaldt's strong attacks 3-10), the stroke
    # stopped at 3/4 of the note (his notes fall 0.158 s, end -19.5 dB; half the note: 0.09 s, -30
    # dB). design: swept (17 settings x 3 seeds,
    # reports/strings/bass/articulations/sweeps/martele_*.json), chosen by ear. BITE_EASE_S also
    # eases the accents' bite
    "MARTELE_BITE": 2.5,
    "MARTELE_ACCEL": 10.0,
    "BITE_EASE_S": 0.03,
    "MARTELE_SHARE": 0.75,
    # the trill (notes a second): the bassist's F1 major trill, 9.2 read from the two notes' 4th
    # harmonics (``bass_articulations.trill_rate``, checked on synthetic trills), his level's
    # modulation 4.4-4.9 Hz a cycle (8.8-9.8 notes); the cello's 14 was 1.5 x his. One file: the
    # rule is "a bass trills slower", the number his (the user: "fix the trill to match his speed")
    "TRILL_RATE": 9.2,
    # the tremolo's strokes a second: his three mf phrases 10.4 (A1), 5.8 (F#2), 6.7 (B2)
    # (``philharmonia.tremolo``), the median at every dynamic (none of his at another); the
    # cellist's ~12 scratched by ear. His own tremolo and trill are as scratchy (the user,
    # 2026-12-10: "as long as we're matching his speed for both, it's fine")
    "TREMOLO_RATE": ((0.2, 6.7), (0.9, 6.7)),
    # the left hand on an open string the bow has left (``ode10_6`` "sounded the best", round 10;
    # ``player.DAMP_OPEN``)
    "DAMP_OPEN": 0.4,
    # snap pizzicato's pull off the board (velocity -> m)
    "SNAP_PULL": SNAP_PULL,
    # the snap pulled 55 deg off the bowing plane (up and sideways) and the pinch opening over 1 ms
    # (design: fitted to the Philharmonia bassist's ff snaps re his f pizzicato, BASS_PLAN.md
    # "Group 4, plucked"; scripts/strings/bass_snap.py): level -0.8 dB re pizz (his -0.95), peak
    # +2.5 (+4.7), decay -1.7 dB/s re pizz (+8.6), the first 3 ms +14.5 dB (+7). Straight up and
    # let go at once (the violin's) it chattered on the board: -5.7 dB, decay -64 dB/s, the click
    # +44 dB.
    "SNAP_ANGLE_RAD": math.radians(55.0),
    "SNAP_RELEASE_S": 0.001,
    # pizzicato tremolo 6.5 plucks a second (the Philharmonia bassist's two pizz-tremolo phrases by
    # ``philharmonia.tremolo``: f 5.97, p 6.95 Hz; the cello's 9.3), BASS_PLAN.md "Group 4, plucked"
    "PIZZ_TREMOLO_RATE": 6.5,
    # the notated glissando grows with the interval (the violinist's law, not the cellist's flat
    # 0.215 s): the Philharmonia bassist's arco-glissando phrase, 7 glides of 2.1-9.6 semitones by
    # ``cello_gliss_ref``'s YIN (reports/strings/bass/articulations/gliss/reference.json), 0.17-0.79
    # s, 0.081 + 0.079 s a semitone (r 0.91, 0.09 s rms). The slide's raised cosine measured the
    # same way (leaving by 0.3 semitones to within 0.3) is 0.735 of its length (median of 5 glides),
    # so the length is his / 0.735: 0.110 + 0.107 s a semitone. design: fitted; BASS_PLAN.md "The
    # first pass's rest"
    "GLISS_S0": 0.110,
    "GLISS_S_PER_SEMITONE": 0.107,
    # a start from rest per string (``player.START_STRING``, BASS_PLAN.md "Clean starts per
    # string"): (start force x the note's, acceleration x ATTACK_ACCEL's 4 m/s^2), eased to the
    # note's force over 0.12 s. design: swept on the staccato scale, three seeds
    # (sweeps/attack_clean.json, attack_bite.json, attack_bite2.json), each string's choice by
    # its first 120 ms's share on the harmonics against his staccato notes (E 0.69, A 0.87,
    # D 0.94, G 0.96; ours before 0.31, 0.36, 0.70, 0.97)
    "START_STRING": ((0.5, 4.0), (0.5, 2.0), (0.8, 1.0), (1.0, 1.0)),
    "START_EASE_S": 0.12,
    # no release (``player.RELEASE_S`` None): the bow stops on the string. The release was heard
    # worse (the user, 2026-12-10: "it just sounds like the string is being plucked at the end of
    # the note"); his notes fall ~118 (staccato) and ~50 (détaché) dB/s between notes against a
    # free string's 11, so his strings are damped and what lingers is likely his room
    # (BASS_PLAN.md "The release")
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
    if PLAYER == "rust":
        from tutti.strings import player_spec

        out = player_spec.take(
            "bass", events, seconds, seed=seed, natural=natural, vibrato=vibrato, **kw
        )
        if out is not None:
            return out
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
    if EXTENSION:
        gate(ctl, plan)
    return ctl, plan


def gate(ctl: en.Controls, plan) -> None:
    """The C extension's gate and keys added to ``ctl``'s finger columns from ``plan``'s E-string
    notes: the gate (offset 0) for E1 and up, the keys at offsets -1..-3 (D#1..C#1), none for C1,
    each a column of its own, set ``EXTENSION_LEAD_S`` before its note and held until the next
    E-string note asks for another; the string behind the closed gate lightly damped."""
    n = ctl.bow_v_m_s.size
    fs = en.FS_SIM
    corr = stop_correction_m()
    low = EXTENSION_LOW_MIDI - OPEN_MIDI[0]
    offs = list(range(0, low, -1))  # 0, -1, -2, -3
    xs = {o: player.stop_m(LENGTH_M, o) - corr(0, o) for o in offs}
    notes = [(t, q.offset) for t, _m, q, *_r in plan.notes if q.string == 0]
    for t, places in plan.chords:
        notes += [(t, q.offset) for q in places if q.string == 0]
    notes.sort()
    state = np.zeros(n, dtype=int)  # the offset stopped (0: the gate); ``low``: none (C1)
    for t, o in notes:
        a = max(int((t - EXTENSION_LEAD_S) * fs), 0)
        state[a:] = max(o, low) if o < 0 else 0
    ramp = max(int(EXTENSION_RAMP_S * fs), 1)
    win = np.ones(ramp) / ramp
    cols = []

    def ramped(on: np.ndarray) -> np.ndarray:  # the box filter's rounding cleaned
        return np.clip(np.round(np.convolve(on.astype(float), win)[:n], 9), 0.0, 1.0)

    for o in offs:
        cols.append((ramped(state == o), xs[o]))
    home = ramped(state == 0)
    cols.append((EXTENSION_DAMP_PRESS * home, 0.5 * (LENGTH_M + extension_m())))
    for press, x in cols:
        f_s = np.where(press > 0.0, 0, -1).astype(ctl.finger_string.dtype)
        ctl.finger_string = np.concatenate([ctl.finger_string, f_s[:, None]], axis=1)
        ctl.finger_x_m = np.concatenate([ctl.finger_x_m, np.full((n, 1), x)], axis=1)
        ctl.finger_press = np.concatenate([ctl.finger_press, press[:, None]], axis=1)


to_wav = ce.to_wav
