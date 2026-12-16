"""The viola (docs/strings/VIOLA_PLAN.md): the violin's engine and player with the viola's strings,
body, bow and hand, each value with its source; ``simulate`` / ``perform`` as ``cello``'s. Python
only at first (the user, 2026-12-10: ``ENGINE`` "python", the strings' Rust a later project for all
four); on Rust since that project's SR5 (the user's call, 2026-12-10, ``ENGINE``).

The replica (VIOLA_PLAN.md "Decisions" 3: the bass's rule, any gap-filling value may move by ear
beside a real viola; sourced values stay the replica). Sources:
- **P13** Percival, *Physical modelling meets machine learning*, PhD thesis, Glasgow 2013 (cache/sources/
  bowed_strings/shared/README.md (b)): two violas' mounted strings measured, Tables 3.2, 3.3, 3.5:
  length, f0, inharmonicity B, decay rates r1-r5, r10 (viola I, the complete set: II's D was an A
  tuned down).
- **TI** Thomastik-Infeld's technical catalogue, viola chapter: Dominant medium at 37 cm, C 4.9, G 4.8,
  D 5.0, A 6.0 kg (VIOLA_PLAN.md decision 1).
- **MSS13** Maestre, Scavone & Smith, SMAC 2013: one measured viola's bridge admittance
  (``body_fit``: config/strings/viola/body.json).
- **H88** Hutchins, "The acoustics of the viola", JAVS 4(2) 1988; **C13** Coffey 2013: A0 ~220-245 Hz,
  A1 / B1 "F-F# on the D string".
- The violin's (``violin``) and the cello's (``cello``) values where the viola has none, scaled by
  physics and marked so.
"""

from __future__ import annotations

import json
import math
from contextlib import contextmanager
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

from tutti.strings.viola import body_fit as vbf
from tutti.strings.violin import body as bd
from tutti.strings.violin import cello as ce
from tutti.strings.violin import engine as en
from tutti.strings.violin import fd, player
from tutti.strings.violin import philharmonia as ph
from tutti.strings.violin import vibrato_rules as vr
from tutti.strings.violin import violin as vn
from tutti.woodwind.air import Event

ROOT = Path(__file__).resolve().parents[3]
CONFIG = ROOT / "config" / "strings" / "viola"

# The Philharmonia violist's analysis settings (``philharmonia.ANALYSIS``; its file is the
# violin's and isn't edited: registered from here), sized for C3 as the cello's are for C2 (design,
# the cello's rule): the spectra padded x 4 (2.5 Hz bins under the 0.1 s window: C3's +-3 % band,
# 7.8 Hz, holds 3), the level windows 12 ms (C3's period 7.6 ms x ~1.5), harmonicity over at least
# 100 periods.
ph.ANALYSIS.setdefault("viola", ph.Analysis(pad=4, env_s=0.012, art_s=0.012, harm_cycles=100.0))
# Molto vibrato (the score's ``mvib``, ``vibrato_rules.apply_marks``; registered from here, as the
# analysis): the Philharmonia violist's 21 molto-vibrato notes (1 s, mf; YIN, the URMP measure
# ``viola_vibrato_urmp._note_vibrato``) 6.22 Hz, +-22.9 c (18 vibrated) against his 98 ordinary 1 s
# notes p-f, 6.09 Hz, +-17.4 c (76 vibrated): swing x 1.32, rate x 1.02. His 21 non-vibrato
# notes are flat (+-0.5-2 c, none with the band; VIOLA_PLAN.md VA7 group 7)
vr.MOLTO.setdefault("viola", (1.32, 1.02))

LENGTH_M = 0.370  # TI "Viola 4/4 - 37 cm"; Larsen's charts 370 mm (P13's violas 363-371 mm)
OPEN_MIDI = (48, 55, 62, 69)  # C3 G3 D4 A4
OPEN_HZ = tuple(440.0 * 2 ** ((m - 69) / 12) for m in OPEN_MIDI)
KG_F = 9.80665


@dataclass(frozen=True)
class StringSpec:
    name: str
    tension_kg: float  # TI's nominal at 37 cm
    b_inharm: float  # P13 Table 3.3, measured on the mounted string
    length_meas_m: float  # P13 Table 3.2, the string B and the decays were measured on
    r1: float  # P13 Table 3.5: the first mode's decay rate, 1/s (amplitude), median
    r10: float  # the tenth's
    source: str


# P13 viola I (C G D A) with TI's Dominant medium tensions
STRINGS = (
    StringSpec("C", 4.9, 37.79e-5, 0.365, 0.6, 11.5, "TI Dominant 139 4.9 kg; B, r: P13 viola-C-I"),
    StringSpec("G", 4.8, 14.04e-5, 0.364, 1.4, 18.2, "TI Dominant 138 4.8 kg; B, r: P13 viola-G-I"),
    StringSpec("D", 5.0, 13.41e-5, 0.363, 1.3, 17.5, "TI Dominant 137 5.0 kg; B, r: P13 viola-D-I"),
    StringSpec("A", 6.0, 5.96e-5, 0.363, 2.9, 21.6, "TI Dominant 136 6.0 kg; B, r: P13 viola-A-I"),
)
STIFFNESS_JSON = CONFIG / "stiffness.json"
LOSSES_JSON = CONFIG / "losses.json"


def nominal_tensions_n() -> list[float]:
    return [s.tension_kg * KG_F for s in STRINGS]


def rho_l() -> tuple[float, ...]:
    """Mass per length from TI's tension, the length and the pitch (Guettler's viola ranges: A
    0.56-0.92, D 0.98-1.25, G 2.20-2.81, C 4.95-6.31 g/m; these 0.56 / 1.04 / 2.24 / 5.13)."""
    return tuple(
        t / (2 * LENGTH_M * f0) ** 2 for t, f0 in zip(nominal_tensions_n(), OPEN_HZ, strict=True)
    )


def ei_percival() -> tuple[float, ...]:
    """EI = B T' L'^2 / pi^2 on the string P13 measured (L' his length, T' the tension that string
    takes at its pitch there: TI's x (L' / L)^2 at the same mass per length)."""
    out = []
    for s, t in zip(STRINGS, nominal_tensions_n(), strict=True):
        t_meas = t * (s.length_meas_m / LENGTH_M) ** 2
        out.append(s.b_inharm * t_meas * s.length_meas_m**2 / math.pi**2)
    return tuple(out)


def ei_n_m2() -> tuple[float, ...]:
    """Each string's bending stiffness: refitted to Iowa's open plucks if that fit exists
    (``STIFFNESS_JSON``, scripts/strings/viola_strings.py), else P13's."""
    if STIFFNESS_JSON.exists():
        return tuple(json.loads(STIFFNESS_JSON.read_text(encoding="utf-8"))["ei_n_m2"])
    return ei_percival()


def t60_points() -> tuple[tuple[float, float, float, float], ...]:
    """Per string (f1, T60 at f1, f2, T60 at f2) for ``fd.losses``: P13's r1 at the open
    fundamental and r10 at its tenth partial (T60 = ln 1000 / r), or the refit
    (``LOSSES_JSON``, scripts/strings/viola_strings.py) if it exists."""
    if LOSSES_JSON.exists():
        return tuple(
            tuple(p) for p in json.loads(LOSSES_JSON.read_text(encoding="utf-8"))["t60_points"]
        )
    ln = math.log(1000.0)
    return tuple(
        (f0, ln / s.r1, 10 * f0, ln / s.r10) for s, f0 in zip(STRINGS, OPEN_HZ, strict=True)
    )


# ---------------------------------------------------------------- the body
# The measured viola (MSS13; ``body_fit``): its fitted modes 180 Hz-6 kHz (the bridge in them) and a
# statistical tail per draw. The signature modes found among the fitted ones: the strongest peak in
# each band (H88 / C13: A0 3-4 semitones over the open G; A1 / B1- "F-F# on the D"; B1+ above).
SIGNATURE_BANDS_HZ = {"A0": (220.0, 290.0), "B1-": (330.0, 420.0), "B1+": (420.0, 520.0)}
# The radiating areas (the measurement has none; ``body.with_areas``' rule: each area ~ sqrt(the
# mode's mass at the bridge) from a reference): the violin's provisional ones (``violin.BODY``: A0
# 1.2e-2 m^2 at 0.30 kg, B1- 1.2e-2 at 0.12, B1+ -1.0e-2 at 0.04, the statistical rms 2.5e-3 at 0.08
# kg) times the plates' area over the violin's, (410 / 355 mm body lengths)^2 (provisional: a 16
# inch viola); scaled by ``RADIATION``'s law, fitted to the references (VA4).
AREA_SCALE = (0.410 / 0.355) ** 2
SIG_REF = {"A0": (1.2e-2, 0.30), "B1-": (1.2e-2, 0.12), "B1+": (-1.0e-2, 0.04)}
STAT_REF = (2.5e-3, 0.08)
BODY_UNIT = 1
RADIATION_JSON = CONFIG / "radiation.json"


def _radiation() -> bd.Radiation:
    if not RADIATION_JSON.exists():
        return bd.Radiation(1.0, 1.0, 1.0, 1e9, 0.0, "provisional: the areas as given")
    r = json.loads(RADIATION_JSON.read_text(encoding="utf-8"))
    return bd.Radiation(r["air"], r["plate"], r["stat"], r["knee_hz"], r["slope"], r["source"])


RADIATION = _radiation()
_BODY_CACHE: dict = {}


def _mode_scale() -> dict[str, float]:
    """Per fitted mode a factor on its drawn area (``RADIATION_JSON``'s ``mode_scale``; none: 1)."""
    if not RADIATION_JSON.exists():
        return {}
    return dict(json.loads(RADIATION_JSON.read_text(encoding="utf-8")).get("mode_scale", {}))


# The drawn areas (each ~ sqrt(the mode's mass at the bridge) x a seeded normal) put single modes far
# over every real viola: the bridge hill's sharp mode at 2184 Hz (Q 45, its draw ~2 sigma) made the open
# G's 11th harmonic the note's loudest, 38 dB over the Philharmonia violist's. So each fitted mode's
# area also carries a factor fitted to the real violas' harmonics in 1/12 octaves, held to its draw by
# a prior (``viola_tone.py fit --modes``; design: fitted, bounded)
MODE_SCALE = _mode_scale()


def _cancel_hz() -> float | None:
    """The corner of the cancellation below A0 (``RADIATION_JSON``'s ``hp_hz``; None: off)."""
    if not RADIATION_JSON.exists():
        return None
    return json.loads(RADIATION_JSON.read_text(encoding="utf-8")).get("hp_hz")


# Below the Helmholtz air mode the f-holes' flow cancels the walls' volume change (the cavity's
# pressure pushes the air out as the walls squeeze it), so a box's monopole falls an extra 12 dB an
# octave under A0 (Weinreich 1985; Bissinger's measured radiativity; provisional: model knowledge).
# The violin's law has every mode's area radiating in phase below its own resonance. The viola's C
# string and low D string sit under A0 (247 Hz): the four references put the C's low fundamentals
# 10-15 dB under the law's. A second-order (Butterworth) high-pass on the radiated pressure, its
# corner fitted with the areas (``viola_tone.py fit``), |H|^2 = 1 / (1 + (f_c / f)^4).
CANCEL_HZ = _cancel_hz()


def cancel_power(f_hz: np.ndarray, corner_hz: float | None = None) -> np.ndarray:
    """|H|^2 of the cancellation below A0 on ``f_hz`` (ones when off)."""
    c = CANCEL_HZ if corner_hz is None else corner_hz
    f = np.asarray(f_hz, dtype=float)
    if not c:
        return np.ones_like(f)
    return 1.0 / (1.0 + (c / np.maximum(f, 1e-9)) ** 4)


def signature(modes: list[bd.Mode]) -> dict[str, int]:
    """The signature modes' indices: the highest admittance peak Q / (m w) in each band."""
    out = {}
    for name, (lo, hi) in SIGNATURE_BANDS_HZ.items():
        inb = [i for i, m in enumerate(modes) if lo <= m.f_hz < hi]
        if inb:
            out[name] = max(inb, key=lambda i: modes[i].q / (modes[i].mass_kg * modes[i].f_hz))
    return out


def radiating_modes(
    unit: int | None = None, law: bd.Radiation | None = None, mode_scale: dict | None = None
) -> list[bd.Mode]:
    """The body's modes (fitted + the draw's tail) with their radiating areas under ``law`` and the
    fitted modes' factors ``mode_scale`` (default ``MODE_SCALE``)."""
    import zlib

    law = RADIATION if law is None else law
    unit = BODY_UNIT if unit is None else unit
    mode_scale = MODE_SCALE if mode_scale is None else mode_scale
    modes = vbf.modes(vbf.load(), unit)
    g = np.random.default_rng([unit, zlib.crc32(b"viola areas")])
    a_ref, m_ref = STAT_REF
    areas = [a_ref * AREA_SCALE * math.sqrt(m.mass_kg / m_ref) * g.standard_normal() for m in modes]
    sig = signature(modes)
    for name, i in sig.items():
        a, m = SIG_REF[name]
        areas[i] = a * AREA_SCALE * math.sqrt(modes[i].mass_kg / m)
    rev = {i: n for n, i in sig.items()}
    out = []
    for i, (m, a) in enumerate(zip(modes, areas, strict=True)):
        if m.name == "residual":
            a = 0.0
        elif i in rev:
            a *= law.air if rev[i] == "A0" else law.plate
        else:
            a *= law.stat_scale(m.f_hz) * mode_scale.get(m.name, 1.0)
        out.append(bd.Mode(m.name, m.f_hz, m.q, m.mass_kg, a))
    return out


def body(
    unit: int | None = None, law: bd.Radiation | None = None, vertical: bool = False
) -> en.Body:
    """The viola's body: the measured modes driven at the bridge's top
    (``body.direct_state_space``). ``vertical``: with its answer to a vertical force at the bridge
    (``vertical_gains``: Maestre's measured Yhv / Yhh per mode, and the bridge's bounce)."""
    # the draw as resolved (a study's patched BODY_UNIT is a new body)
    key = (BODY_UNIT if unit is None else unit, law, RADIATION, tuple(sorted(MODE_SCALE.items())),
           vertical, BRIDGE_KG, BRIDGE_BOUNCE_HZ, BRIDGE_BOUNCE_Q)  # fmt: skip
    if key not in _BODY_CACHE:
        modes = radiating_modes(unit, law)
        vt = None
        if vertical:
            vt = bd.Vertical(
                tuple(vertical_gains(modes)), BRIDGE_KG, BRIDGE_BOUNCE_HZ, BRIDGE_BOUNCE_Q
            )
        _BODY_CACHE[key] = bd.direct_state_space(modes, vertical=vt)
    return _BODY_CACHE[key]


# ---------------------------------------------------------------- tuning
# As the cello's: tuned on the instrument (the bridge's admittance at each open string's pitch moves
# its end), then by the bow (config/strings/viola/tuning.json, scripts/strings/viola_tuning.py).
TUNE_IN_SITU = True
TUNE_BY_BOW = True
TUNING_JSON = CONFIG / "tuning.json"
_TUNED_CACHE: dict = {}


def _tuned(unit: int) -> tuple[float, ...]:
    key = (unit, LENGTH_M, STRINGS, RADIATION)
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
    for i, (rho, ei, t, pts) in enumerate(
        zip(rho_l(), ei_n_m2(), tensions_n(), t60_points(), strict=True)
    ):
        s0, _s1 = fd.losses(*pts, math.sqrt(t / rho), math.sqrt(ei / rho))
        if s0 < 0:
            raise ValueError(f"string {'CGDA'[i]}: sigma0 {s0:.2f} < 0 from T60 points {pts}")
        out.append(fd.build(LENGTH_M, t, rho, ei, pts, fs))
    return out


def impedances() -> tuple[float, ...]:
    """Each string's wave impedance sqrt(T rho_l), kg/s (Guettler's family ratio violin : viola ~1 :
    1.6; here C 0.50, G 0.33, D 0.23, A 0.18)."""
    return tuple(math.sqrt(t * r) for t, r in zip(tensions_n(), rho_l(), strict=True))


# ---------------------------------------------------------------- the bow and the hands
FRICTION = vn.FRICTION  # S08's hyperbolic rosin, the violin's and the cello's (P13's viola bounds
# mu_s 0.70-1.00, mu_d 0.20-0.50 contain it) The bow: the violin's ribbon (S08's 10 mm) and hair
# (VIOLA_PLAN.md VA5: a viola bow's hair the violin's within a centimetre: sticks 72-75 cm against
# 74.5-75, provisional), so its stiffness the violin's; its mass 70 g (web:
# https://reverb.com/news/an-explanation-of-violin-viola-and-cello-bow-weights: 67-73 g; a 2025 Acta
# Acustica bow paper "~70 g")
RIBBON_WIDTH_M = vn.RIBBON_WIDTH_M
BOW_HAIR_M = 0.65
HAIR_K_N_M = vn.HAIR_K_N_M
# The thermal law: the cello's "g04" (Galluzzo 2004's remedy for W03's overheating contact under the
# cello's forces; the violin keeps "w03" only to stay bit for bit; provisional for the viola, whose
# forces lie between). The kernel's contact at the viola's mean mf force (``THERMAL_FORCE_N``, set
# below from the map) and speed.
THERMAL_LAW = "g04"
THERMAL_SPEED_M_S = 0.28  # the violinists' mf speed (``player.DYNAMICS_POINTS``)
BOW = "full"

# The stop: the cello's Kelvin-Voigt finger, refitted to Iowa's stopped viola plucks per partial
# (design: fitted, scripts/strings/viola_ring.py --tag k3e4_r40; the cello's k 5e4, r 100 added only
# 11-15 dB/s over the open strings' loss where Iowa adds 28-39 dB/s at 250-1000 Hz; k 3e4 N/m,
# r 40 kg/s matches the viola's lighter strings: stopped 45 / 62 / 86 / 137 dB/s at 250 / 500 / 1k /
# 2k Hz against Iowa 1996's 46 / 62 / 90 / 150, Iowa 2012's 70 / 73 / 79 / 149). The violin's pad
# width (provisional).
FINGER = en.Finger(k_n_m=3.0e4, r_n_s_m=40.0, width_m=0.008)
# the plucking fingertip: the violin's pad (``violin.PLUCK``), the slipping phase between the
# violin's 0.8 ms (fitted on Iowa's violin) and the cello's 1.6 (on Iowa's cello) by the strings'
# impedance (provisional). The snap (design: VA6, scripts/strings/viola_pizz.py): at 0.95 the
# plucks' top over 2.5 kHz sits within +-2.6 dB of the Philharmonia violist's and both Iowas' same
# notes (1.0: 1-5 dB dark; 0.93 +3..+5 over Iowa 1996); the user heard the A / B as alike
# (2026-12-10)
PLUCK = en.Pluck(
    k_n_m=vn.PLUCK.k_n_m, r_n_s_m=vn.PLUCK.r_n_s_m, width_m=0.010, slip_s=1.1e-3, snap=0.95
)

# The engine, as ``cello.ENGINE``: "rust" (the take built in Rust from the viola's spec as it
# stands, ``tutti.strings.spec.play``, its output high-pass included), "rust-direct"
# (``engine_rust``) or "python" (the reference). The user's call, 2026-12-10
# (docs/strings/STRINGS_RUST_PLAN.md SR5); "python" before.
ENGINE = "rust"
# The player, as ``violin.PLAYER``: "rust" or "python" (the reference).
PLAYER = "rust"
# The stopping finger, as ``violin.FINGER_MODEL``: "pad" (the fingertip as a body and the board
# under it, ``tutti.strings.violin.pad``, docs/strings/FINGER_PLAN.md F5; the default since the
# user's ear, 2026-12-11, with the strings' stretch) or "press" (``FINGER`` alone on the player's
# press ramp).
FINGER_MODEL = "pad"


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


# The mute (con sordino; ``simulate(mute_kg=)``, ``body.with_mute``: a mass on a compliant clip on
# the bridge's top): the violin's model, fitted through this body as the cello's
# (scripts/strings/viola_mute.py: R / (1 + Y Z) on the harmonic lines of the Philharmonia violist's
# 26 con sordino notes re his ordinary ones, third octaves 630 Hz - 8 kHz; his dip -5.6..-11.7 dB at
# 1.25-3.15 kHz, back to 0 by 6.3 kHz). design: fitted, rms 3.16 dB (none 6.33, a rigid mass >=
# 5.09, the violin's 1.3 g / 1.1 kHz / Q 2.5 worse); shallow: 3-5 g, 1.15-1.45 kHz, Q 0.7-1 within
# 0.05 dB (reports/strings/viola/articulations/mute/fit.json)
MUTE_KG = 0.004
MUTE_F_HZ = 1300.0
MUTE_Q = 1.0

# Col legno tratto (``simulate(tratto=True)``): the stick drawn with a few hairs, the cello's and
# the violin's mix of dry wood on metal with the rosin (provisional until VA7 fits the share to the
# violist's tratto file)
TRATTO_WOOD = ce.TRATTO_WOOD
TRATTO_HAIR = ce.TRATTO_HAIR


def tratto_friction() -> en.Friction:
    """The friction curve of the stick with ``TRATTO_HAIR`` of the hairs."""
    h = TRATTO_HAIR
    mu_s = h * FRICTION.mu_s + (1 - h) * TRATTO_WOOD[0]
    mu_d = h * FRICTION.mu_d + (1 - h) * TRATTO_WOOD[1]
    return en.Friction(mu_s, mu_d, FRICTION.v0_m_s)


# ---------------------------------------------------------------- the vertical polarization
# Col legno battuto (the bow strikes the string down onto it) and snap pizzicato (the string pulled
# up off the fingerboard) move the strings normal to the top: the body answers a vertical push at
# the bridge (``body.Vertical``). The violin and the cello estimated that answer (a static
# stiffness and an A0 ratio); the viola has it measured: Maestre 2013's 2 x 2 admittance
# (data/datasheets/maestre_2013_viola_measured.csv). Near a mode k, a vertical force drives it by
# g_k of a horizontal one, so Yhv ~ g_k Yhh there: each fitted mode's g is the measured Yhv / Yhh
# (real part, the median within 2 % of the mode), clipped to 0.05-1.5; the statistical modes over
# his fit's 6 kHz and the residual take the fitted modes' median over 2 kHz. Checked against his
# measured Yvv (~ sum g_k^2 Y_k): ``vertical_check``.
MAESTRE_CSV = ROOT / "data" / "datasheets" / "maestre_2013_viola_measured.csv"
VERTICAL_GAIN_RANGE = (0.05, 1.5)
# The bridge's top mass on its legs (provisional: model knowledge, a viola bridge ~2.5-3 g against
# a violin's ~2 g: the violin's 1.5 g top x 1.4) and its bounce (the cello's rule, 2.3 x the
# rocking: the viola's bridge hill 2.0-2.2 kHz in Maestre's Yhh, so ~4.8 kHz; provisional), Q the
# cello's fitted 20.
BRIDGE_KG = 2.1e-3
BRIDGE_BOUNCE_HZ = 4800.0
BRIDGE_BOUNCE_Q = 20.0


def _maestre() -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """(Hz, Yhh, Yvv, Yhv) measured, complex, m/s/N."""
    import csv

    with MAESTRE_CSV.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    f = np.array([float(r["hz"]) for r in rows])

    def y(k: str) -> np.ndarray:
        mag = np.array([float(r[f"{k}_m_s_per_n"]) for r in rows])
        return mag * np.exp(1j * np.array([float(r[f"{k}_rad"]) for r in rows]))

    return f, y("hh"), y("vv"), y("hv")


VERTICAL_FIT_HZ = (150.0, 6000.0)
_VGAIN_CACHE: dict = {}


def _mode_y(modes: list[bd.Mode], f: np.ndarray) -> np.ndarray:
    """Each mode's admittance at the bridge (modes x frequencies)."""
    w = 2 * np.pi * f
    out = np.empty((len(modes), f.size), complex)
    for i, m in enumerate(modes):
        wk = 2 * np.pi * m.f_hz
        out[i] = 1j * w / (m.mass_kg * (wk * wk - w * w + 1j * w * wk / m.q))
    return out


def _ratio_gains(modes: list[bd.Mode]) -> np.ndarray:
    """The start: each fitted mode's measured Yhv / Yhh (real part, median within 2 %)."""
    f, hh, _vv, hv = _maestre()
    lo, hi = VERTICAL_GAIN_RANGE
    g = np.full(len(modes), np.nan)
    for i, m in enumerate(modes):
        if m.name.startswith("f"):
            band = (f > m.f_hz / 1.02) & (f < m.f_hz * 1.02)
            if not band.any():
                band = np.abs(f - m.f_hz) == np.abs(f - m.f_hz).min()
            g[i] = float(np.clip(np.median((hv[band] / hh[band]).real), lo, hi))
    return g


def vertical_gains(modes: list[bd.Mode]) -> list[float]:
    """Each mode's drive by a vertical force at the bridge over a horizontal one's: fitted so the
    modes' Yhv (sum g_k Y_k) and Yvv (sum g_k^2 Y_k) match Maestre's measured ones together (log
    magnitudes over ``VERTICAL_FIT_HZ``, each fitted mode's g in ``VERTICAL_GAIN_RANGE``, from
    the measured Yhv / Yhh at the mode); the statistical modes and the residual take the fitted
    modes' median over 2 kHz."""
    key = tuple((m.name, round(m.f_hz, 3), round(m.mass_kg, 9), round(m.q, 3)) for m in modes)
    key += (VERTICAL_GAIN_RANGE, VERTICAL_FIT_HZ)
    if key in _VGAIN_CACHE:
        return list(_VGAIN_CACHE[key])
    from scipy import optimize

    f, _hh, vv, hv = _maestre()
    sel = (f >= VERTICAL_FIT_HZ[0]) & (f <= VERTICAL_FIT_HZ[1])
    f, vv, hv = f[sel], vv[sel], hv[sel]
    g0 = _ratio_gains(modes)
    fit = np.flatnonzero(np.isfinite(g0))
    rest_idx = np.flatnonzero(~np.isfinite(g0))
    y = _mode_y(modes, f)
    lo, hi = VERTICAL_GAIN_RANGE

    def full(gf: np.ndarray) -> np.ndarray:
        g = np.empty(len(modes))
        g[fit] = gf
        high = [gf[j] for j, i in enumerate(fit) if modes[i].f_hz > 2000.0]
        g[rest_idx] = float(np.median(high)) if high else 0.5
        return g

    def resid(gf: np.ndarray) -> np.ndarray:
        g = full(gf)
        yhv = g @ y
        yvv = (g * g) @ y
        return np.r_[
            20 * np.log10(np.abs(yhv) / np.abs(hv)), 20 * np.log10(np.abs(yvv) / np.abs(vv))
        ]

    sol = optimize.least_squares(resid, g0[fit], bounds=(lo, hi), x_scale=0.3)
    g = full(sol.x)
    _VGAIN_CACHE[key] = tuple(float(v) for v in g)
    return list(_VGAIN_CACHE[key])


def vertical_check(unit: int | None = None) -> dict:
    """The modes' cross and vertical admittances (the bounce left out) against Maestre's measured
    ones in third-octave bands: dB, the model's re the measurement's |Y|, for the ratio start and
    the fitted gains."""
    modes = radiating_modes(unit, None)
    f, _hh, vv, hv = _maestre()
    y = _mode_y(modes, f)
    g0 = _ratio_gains(modes)
    high = [g0[i] for i, m in enumerate(modes) if np.isfinite(g0[i]) and m.f_hz > 2000.0]
    g0 = np.where(np.isfinite(g0), g0, float(np.median(high)))
    out: dict = {}
    for lab, g in (("ratio", g0), ("fit", np.array(vertical_gains(modes)))):
        yhv, yvv = g @ y, (g * g) @ y
        rows = {}
        for c in (160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150,
                  4000, 5000):  # fmt: skip
            b = (f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))
            rows[c] = tuple(
                round(float(10 * np.log10(np.mean(abs(m_[b]) ** 2) / np.mean(abs(r_[b]) ** 2))), 1)
                for m_, r_ in ((yhv, hv), (yvv, vv))
            )
        out[lab] = rows
    return out


# The fingerboard (snap pizzicato; ``engine.Board``, the violin's ``violin.BOARD`` scaled): its end
# 65 mm from the bridge (the violin's 58 mm x 0.37 / 0.328), the strings' height over it at its end
# C 6.0, G 5.5, D 5.0, A 4.5 mm and at the nut 0.7 / 0.6 / 0.5 / 0.4 mm (provisional: model
# knowledge of a luthier's viola set-up, ~0.5 mm over the violin's at the bass); the contact the
# violin's.
BOARD = en.Board(
    end_m=0.065,
    end_height_m=(6.0e-3, 5.5e-3, 5.0e-3, 4.5e-3),
    nut_height_m=(0.7e-3, 0.6e-3, 0.5e-3, 0.4e-3),
    k_n_m2=vn.BOARD.k_n_m2,
    r_n_s_m2=vn.BOARD.r_n_s_m2,
)

# The struck bow (col legno battuto; ``struck_bow``, ``engine.StruckBow``): the violin's G12 stick,
# its diameters scaled until the bow with the violin's hair and fittings weighs a viola bow's 70 g
# (``PROFILE["BOW_MASS_KG"]``; provisional: model knowledge, viola bows 68-74 g, the stick a little
# thicker, the same length), struck at ``BATTUTO_BOW_X_M`` from the frog end (the violin's fitted
# 0.62 m until the violist's battuto fits it). The strings' diameters at the contact (provisional:
# model knowledge of Dominant viola gauges, C 1.20, G 0.98, D 0.85, A 0.70 mm; the windings 0.10 /
# 0.10 / 0.08 / 0.06 mm).
VIOLA_BOW_KG = 0.070
BATTUTO_BOW_X_M = 0.62
STRING_D_M = (1.20e-3, 0.98e-3, 0.85e-3, 0.70e-3)
WIRE_D_M = (0.10e-3, 0.10e-3, 0.08e-3, 0.06e-3)
_STRUCK: dict = {}


def viola_bow():
    """The viola bow (``struck_bow.BowSpec``): the violin's held bow, its stick's diameters x s with
    s solved so the whole bow weighs ``VIOLA_BOW_KG``."""
    from tutti.strings.violin import struck_bow as sb

    vb = sb.violin_bow()

    def spec(s: float):
        return replace(vb, d_head_m=vb.d_head_m * s, d_frog_m=vb.d_frog_m * s)

    lo, hi = 1.0, 1.5
    for _ in range(30):
        mid = 0.5 * (lo + hi)
        if sb.fe(spec(mid), f_max_hz=10.0).mass_kg < VIOLA_BOW_KG:
            lo = mid
        else:
            hi = mid
    s = 0.5 * (lo + hi)
    return replace(spec(s), source=f"the violin's G12 bow, its stick x {s:.3f} across, to 70 g")


def struck_bow():
    """The struck viola bow's model for the engine (built once per setting)."""
    from tutti.strings.violin import struck_bow as sb

    key = (BATTUTO_BOW_X_M, VIOLA_BOW_KG, sb.ANGLE_RAD, sb.RESTITUTION, sb.HELD_Q, sb.GRIP_K_N_M,
           sb.WOOD_E_ACROSS_PA, sb.CONTACT_SOFTNESS, STRING_D_M)  # fmt: skip
    if key not in _STRUCK:
        _STRUCK[key] = sb.strike_model(
            viola_bow(), BATTUTO_BOW_X_M, en.FS_SIM, None, STRING_D_M, WIRE_D_M
        )
    return _STRUCK[key]


def simulate(ctl: en.Controls, unit: int | None = None, bow: str | None = None,
             law: bd.Radiation | None = None, mute_kg: float = 0.0,
             tratto: bool = False, engine: str | None = None) -> dict:  # fmt: skip
    """``mute_kg``: a mute on the bridge's top (0 none, ``MUTE_KG`` the fitted one); ``tratto``:
    col legno tratto (``tratto_friction`` on the ribbon, the whole take). Struck notes
    (``Controls.strikes``, col legno battuto): the viola bow strikes (``struck_bow``) in the
    vertical polarization, the body's measured vertical answer; a snap pizzicato
    (``Controls.pluck_angle``) the same, over the fingerboard (``BOARD``). ``engine``: None
    ``ENGINE``."""
    engine = ENGINE if engine is None else engine
    if engine == "rust" and unit is None and law is None:
        from tutti.strings import spec

        try:
            return spec.play("viola", ctl, bow=bow, mute_kg=mute_kg, tratto=tratto)
        except spec.Unrepresentable:
            pass
    snapped = ctl.pluck_angle is not None and bool(np.any(ctl.pluck_angle != 0.0))
    struck = bool(ctl.strikes) or snapped
    vert = {"vertical": 1.0, "board": BOARD} if struck else {}
    extra: dict = {}
    if FINGER_MODEL == "pad" and not struck:  # (struck, snapped: as ``violin.simulate``)
        import sys

        from tutti.strings.violin import pad as _pad

        ctl, extra = _pad.extras(sys.modules[__name__], ctl, struck)
    vert = {**extra, **vert}  # (the pad's ``vertical`` is 1 too when struck)
    out = en.simulate(
        vert.pop("grids", None) or grids(),
        bd.with_mute(body(unit, law, vertical=struck), mute_kg, MUTE_F_HZ, MUTE_Q),
        tratto_friction() if tratto else FRICTION,
        (FINGER,) * 4,
        0.0,
        ctl,
        bow_model=bow_model(
            "ribbon" if tratto else BOW if bow is None else bow, ce.bowing_speed(ctl)
        ),
        pluck=PLUCK if ctl.pluck_string is not None else None,
        strike=struck_bow() if ctl.strikes else None,
        engine="rust" if engine == "rust-direct" else engine,
        **vert,
    )
    if CANCEL_HZ:
        from scipy import signal

        sos = signal.butter(2, CANCEL_HZ, "highpass", fs=en.FS_SIM, output="sos")
        out["radiated"] = signal.sosfilt(sos, out["radiated"])
    return out


slip_starts = ce.slip_starts
classify_motion = ce.classify_motion


# Dynamics: the violinists' map (Schoonderwaldt, ``player.DYNAMICS_POINTS``) with the force on the
# impedance ratio (the viola's A over the violin's), the cellist's bowing on top (CELLO_PLAN.md "The
# cellist's bowing": the bow at a fixed distance from the bridge, ``_force_by_dynamic``'s lean per
# string and dynamic, the stop's force and lean): the viola's C / A impedance ratio, 2.7, is the
# cello's, 2.6, so the cello's lean rules carry over (provisional). The distances: the cello's per
# dynamic in shares of the open string (W18's 72 mm on 0.69 m: beta 0.104 at mf), on 0.37 m.
BOW_X_M = tuple(x * LENGTH_M / ce.LENGTH_M for x in ce.BOW_X_M)
BOW_KNEE_M = ce.BOW_KNEE_M * LENGTH_M / ce.LENGTH_M
FORCE_Z_POWER = ce.FORCE_Z_POWER
PP_SPEED_M_S = ce.PP_SPEED_M_S
PP_FORCE = ce.PP_FORCE
LOUD_FORCE = ce.LOUD_FORCE
FORCE_SCALE = ce.FORCE_SCALE


def _dynamics_points() -> tuple:
    zv = math.sqrt(vn.nominal_tensions_n()[2] * vn.STRINGS[2].rho_l)
    r = impedances()[3] / zv
    pts = player.DYNAMICS_POINTS
    out = [(v, s, f * r, x) for (v, s, f, _), x in zip(pts, BOW_X_M, strict=True)]
    out[2:] = [(v, s, f * LOUD_FORCE, x) for v, s, f, x in out[2:]]
    out[0] = (out[0][0], PP_SPEED_M_S, out[0][2] * PP_FORCE, out[0][3])
    out = [(v, s, f * FORCE_SCALE, x) for v, s, f, x in out]
    return tuple(out), r


DYNAMICS_POINTS, FORCE_RE_VIOLIN = _dynamics_points()


def force_scale() -> tuple[float, ...]:
    z = impedances()
    return tuple(zi / z[3] for zi in z)


# the thermal kernel's contact: the four strings' mean mf force (the map's A force x force_scale)
THERMAL_FORCE_N = DYNAMICS_POINTS[1][2] * float(np.mean(force_scale()))


def _force_by_dynamic(ctl: en.Controls) -> None:
    """``cello._force_by_dynamic`` on the viola's strings and map."""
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
    """``cello._stop_force`` on the viola's length (the force follows the stop's window, the
    cellist's lean ramp on stopped notes)."""
    speaking = np.asarray(speaking, dtype=float)
    s = ce._VIOLIN_BOW_LENGTH(np.maximum(speaking, BOW_KNEE_M), force)
    semis = 12 * np.log2(LENGTH_M / np.maximum(speaking, 1e-3))
    on = np.clip(semis, 0.0, 1.0)
    up = np.clip((semis - ce.STOP_LEAN_FROM) / (ce.STOP_LEAN_TO - ce.STOP_LEAN_FROM), 0.0, 1.0)
    lean = ce.STOP_LEAN_LOW + (ce.STOP_LEAN_HIGH - ce.STOP_LEAN_LOW) * up
    return (s / LENGTH_M) ** ce.STOP_FORCE_POWER * (1 + (lean - 1) * on)


def stop_correction_m():
    """``cello.stop_correction_m`` on the viola's strings and stop."""
    ts = tensions_n()
    k, r = FINGER.k_n_m, FINGER.r_n_s_m

    def corr(string: int, offset: int) -> float:
        w = 2 * math.pi * OPEN_HZ[string] * 2 ** (offset / 12)
        return ts[string] / k / (1 + (w * r / k) ** 2)

    return corr


def set_finger(**kw: float) -> None:
    """Replace the stop's fields for a study, the player's press -> damping map with them."""
    global FINGER
    FINGER = replace(FINGER, **kw)
    PROFILE["FINGER_FULL_R"] = FINGER.r_n_s_m
    PROFILE["FINGER_CLAMP_FROM"] = FINGER.clamp_from


# The attack from rest (VIOLA_PLAN.md VA7 "The staccato's bowing";
# scripts/strings/viola_staccato.py, heard: the user chose C, 2026-12-10). The cello's slower C
# (``cello.ATTACK_STRING``, x 0.44: its C gets x 1.3 the A's force) is dropped: the viola's C
# gets x 2.73 (each string's impedance), and with the C slowed its force / acceleration was 1.6 s
# (Schoonderwaldt's violinists 0.2-0.3), its strokes starting flat. The acceleration is a strong
# attack's at mf (4.5 m/s^2; Schoonderwaldt's thesis Fig. 4.1, strong 3-10), f capped at the bow
# change's 7.6 (``player.CHANGE_ACCEL``: legato changes untouched), pp's soft 0.5 kept; the bow
# set down at x 0.7 the note's force, eased to it over ``player.BITE_EASE_S``. Against the
# Philharmonia violist's staccato (his -17.0 dB between the harmonics, -3 c at the start, 64 ms to
# speak): -13.5 / -22 c / 76 ms before, -16.7 / -9 c / 68 ms.
ATTACK_STRING = (1.0, 1.0, 1.0, 1.0)
ATTACK_ACCEL = ((0.2, 0.5), (0.5, 4.5), (0.7, 7.6))
BITE = 0.7

# Vibrato: URMP's violists (scripts/strings/viola_vibrato_urmp.py,
# reports/strings/viola/vibrato_urmp.json): 214 vibrated notes over 8 distinct takes, rate 5.49 Hz
# (IQR 5.22-5.79), half the swing 14.7 cents (IQR 12.2-17.3), C3-B3 and C4-B4 alike (MacLeod 2008's
# violists 5.5-6.1 Hz, secondary, agree). The hand's shape over a note (``VIBRATO_ARRIVE`` ...) is
# the cellists' (``cello.PROFILE``), provisional.
VIBRATO_HZ = 5.49
VIBRATO_CENTS = 14.7

# The pizzicato's place: the violin's (60 mm, over the fingerboard's end) scaled by the length
# (provisional; VA6 fits it with the slip on Iowa's plucks)
PIZZ_X_M = player.PIZZ_X_M * LENGTH_M / vn.LENGTH_M
PIZZ_FORCE = tuple(
    (v, f * float(np.mean(tensions_n())) / float(np.mean(vn.nominal_tensions_n())))
    for v, f in player.PIZZ_FORCE
)

PROFILE = {
    # the cellist's settings (``cello.PROFILE``: the bow's crossings, the articulations' fits, the
    # vibrato's hand), then the viola's own; the hand is the violinist's (``player.finger_of``,
    # ``TETRA``: a whole step a finger, VIOLA_PLAN.md VA5), so the cello's are taken back out
    **{k: v for k, v in ce.PROFILE.items() if k not in ("finger_of", "TETRA")},
    "OPEN_MIDI": OPEN_MIDI,
    "STRING_NAMES": "CGDA",
    "BOW_LENGTH_M": BOW_HAIR_M,
    "HAIR_LENGTH_M": BOW_HAIR_M,
    "DYNAMICS_POINTS": DYNAMICS_POINTS,
    # the steps past the map's ends (``player.DYNAMICS_SOFT`` / ``DYNAMICS_LOUD``,
    # docs/strings/BOWING_RANGE_PLAN.md; heard on the ladders and adopted, 2026-12-14): ppp and
    # the softest step -6.6 and -12.7 dB re pp, fff the ff bowing at 0.55 of its distance from
    # the bridge (15 mm, where the violinists' ff is), +3.1 dB (a further step, faster and
    # heavier too, was heard as too much). design: the sweeps' clean cells
    "DYNAMICS_SOFT": ((0.05, 0.35, 0.6, 1.5), (0.12, 0.7, 0.6, 1.5)),
    "DYNAMICS_LOUD": ((0.95, 1.0, 1.0, 0.55),),
    # the map's fourth column is a distance (the cellist's, scaled by the length): the player clips
    # it to ``BETA_RANGE``, on the cello (0.04, 0.22) m, which never bit there (49-72 mm); on the
    # viola's 26-39 mm it held every dynamic at ~40 mm (the f / ff bow never came nearer the
    # bridge). The cello's bounds scaled by the length too (design: the cello's, VIOLA_PLAN.md VA5)
    "BETA_RANGE": tuple(b * LENGTH_M / ce.LENGTH_M for b in player.BETA_RANGE),
    "_bow_length": _bow_length,
    "STOP_FORCE": _stop_force,
    "ATTACK_STRING": ATTACK_STRING,
    # a note's attack_x free on every string (``player.ATTACK_X_RANGE``): the cello's C limit
    # doesn't carry over (the viola's C dropped the cello's slower C above); no limit measured
    "ATTACK_X_RANGE": None,
    "ATTACK_ACCEL": ATTACK_ACCEL,
    "BITE": BITE,
    "VIBRATO_HZ": VIBRATO_HZ,
    "VIBRATO_CENTS": VIBRATO_CENTS,
    "PIZZ_X_M": PIZZ_X_M,
    "PIZZ_FORCE": PIZZ_FORCE,
    # snap pizzicato's pull off the board (VIOLA_PLAN.md VA7 group 5; viola_struck.py snap, the
    # Philharmonia violist's 11 ff snaps re his pizz at the same pitch): the violin's 4.2 / 8.4 mm
    # x 2. Re our pizz the peak +4.3 dB (his +5.2), the first 250 ms -2.8 (his +1.6),
    # the centroid x 2.2 (his x 1.41); the violin's x 1 -0.1 / -6.3 / x 2.9, x 1.5 +2.3 / -4.4 /
    # x 2.6. The board's damping x 0.2 changes nothing. ~20 N to hold 16.8 mm on the C at the pluck
    # point (a hard pinch). design: fitted to the peak. Left over (the violin's too): the ring
    # decays at ~-130 dB/s (his -63), the string rattling on the board (without it -86)
    "SNAP_PULL": ((0.5, 8.4e-3), (0.9, 16.8e-3)),
    # col legno battuto's strike speed (VIOLA_PLAN.md VA7 group 6; viola_struck.py battuto, the
    # violist's one battuto take, a C3 phrase at mf: his 20 strong strikes' first 100 ms -7.5 dB
    # re his détaché strokes'): the cello's (inherited until now, -17.1 dB) x 3, -7.2 dB on 8 notes
    # G3-G4 (the violin's x 1 -1.7). design: fitted to the level. Left over: his strikes are dark,
    # pitchless knocks (centroid 352 Hz, 2.5-10 kHz -53 dB re the strike by 4 ms), ours a
    # pitched ring (568 Hz, -10 dB); the stick's place (80 mm) and a softer touch (0.02) move it
    # little (VIOLA_PLAN.md)
    "BATTUTO_SPEED": ((0.2, 0.38), (0.5, 1.14), (0.8, 2.28)),
    # the bow place's wander: the violinists' CNSM 1.7 mm scaled by the length (provisional)
    "WANDER_X_M": player.WANDER_X_M * LENGTH_M / vn.LENGTH_M,
    # the rosin's grain: between the violin's (0.03, fitted) and the cello's (x 0.25, by ear):
    # x 0.5 (provisional; the texture against Iowa decides)
    "ROSIN_NOISE": 0.5 * player.ROSIN_NOISE,
    "FINGER_FULL_R": FINGER.r_n_s_m,
    "FINGER_CLAMP_FROM": FINGER.clamp_from,
    # off the string: the viola bow (70 g, above), its balance and inertia the violin bow's scaled
    # by the mass (provisional: no viola bow measured), the violin's hair tension (its hairs)
    "BOW_MASS_KG": 0.070,
    "BOW_BALANCE_M": player.BOW_BALANCE_M,
    "BOW_J_KG_M2": 0.0053 * 70 / 60,
    "HAIR_TENSION_N": player.HAIR_TENSION_N,
    # colour (VIOLA_PLAN.md VA7 group 3; ``viola_articulations.py notes`` on the Philharmonia
    # violist's pitches, each mark re an ordinary note there, his re his: ``colour.json``). Sul
    # tasto 55 mm from the bridge (by the board's end, ``BOARD.end_m`` 65 mm, provisional):
    # centroid x 1.00, h1 +0.06 dB, floor +4.2 dB (his x 1.03, -0.37, +3.6); the violin's scaled
    # 70 mm x 0.98 / +9.5 (rougher), 45 mm x 0.99 / +2.3. design: fitted.
    "TASTO_X_M": 0.055,
    # Sul ponticello 5 mm from the bridge at x 0.7 the note's force: centroid x 1.46 (1.26-2.22),
    # h1 -21.7 dB, floor -1.3 (his x 2.08, -16.3, +7.3); the violin's 8 mm x 2 x 1.19 / -8.3 /
    # -5.8, the cello's 6 mm x 1 x 1.48 / -23.9 / -5.8, 4 mm x 1 x 1.41 / -23.8 / -5.2. design:
    # fitted. Left over (the violin's known miss): his ponticello is noisy, ours clean, and his
    # brightness carries that noise
    "PONT_X_M": 0.005,
    "PONT_FORCE": 0.7,
    # harmonics: the bow x 1.5 farther from the bridge than the segment's beta (``notes --kinds
    # harmonic artificial`` on his pitches, mf): natural centroid x 0.85, floor -3.4 dB (his x
    # 0.85, +4.7), artificial x 0.91, -2.5 (his x 0.67, +0.2), all speaking at their pitch (8 / 8,
    # 7 / 7; his 85 / 88 % of windows); the violin's x 1 x 0.89 / -6.3, x 0.94 / -7.2. design:
    # fitted. Left over: his artificial harmonics are darker
    "HARMONIC_BETA": 1.5,
    "BATTUTO_X_M": BOW_X_M[1],
    # spiccato's place on the hair (VIOLA_PLAN.md VA7 group 4; ``viola_articulations.py notes`` on
    # the violist's 8 phrase pitches at his 0.225 s, mf): the violin's rule (the bounce 2.5 Hz over
    # the note rate) floored at 0.32 m. Contacts 55 ms (A & G's mechanical 40-60), attack 30 ms
    # (his 36), the envelope 3.16 dB rms; the violin's (0.10-) 87.5 ms / 36 / 3.27, the cello's
    # 0.26 m 66 ms / 34 / 3.71. design: fitted; 0.26 / 0.32 await the ear (``ab spiccato``).
    # Left over (the violin's known miss): the fall to -10 dB 123 ms (his 59), the open strings'
    # free ring after the bow lifts (C3 184, D4 170 ms), and the floor between the harmonics +18.5
    # dB re an ordinary note (his +5.2)
    "SPICC_HAIR_RANGE_M": (0.32, 0.45),
    # -- articulations (VIOLA_PLAN.md VA7 group 1; scripts/strings/viola_articulations.py notes
    # against the Philharmonia violist, ``reference``). The tremolo's strokes a second: his
    # phrases, mf 10.7 (10.67-10.72), ff 11.3 (11.0-11.69); the violin's map read 11.4 / 12.6. A
    # 1.5 s note's read moves in steps of ~0.67 a second (whole strokes): 10.7 reads 11.39. Its
    # force stays the cello's x 0.6 (``cello.PROFILE``, inherited; the violin's x 3): against his
    # ordinary notes his tremolo's centroid x 1.17, h1 -2.3 dB, floor +10.4, swing 8.9 dB; the
    # model's x 1.13-1.15 / -1.9..-2.6 / +6.9..+9.0 / 9.4
    "TREMOLO_RATE": ((0.5, 10.7), (0.9, 11.3)),
    # the trill's notes a second: his 38 readable trills at mf, 12.55 (12.33-13.1); reads 12.24
    # (the violin's 12.7 read 13.72: 1 s notes hold whole alternations)
    "TRILL_RATE": 12.55,
    # the notated glissando's time (VIOLA_PLAN.md VA7 group 7): the Philharmonia violist's 20
    # ``arco-glissando`` files (p), 14 clear glides (YIN, ``cello_gliss_ref``'s measure: leaving a
    # held note by 0.3 semitones to arriving within 0.3 of the next), 0.475 s median over 1-11
    # semitones, fitted 0.391 + 0.015 s a semitone (rms 0.13 s; the violin's 0.226 + 0.055, its
    # violinist's, 0.17; the cello's inherited 0.24 flat). design: fitted
    "GLISS_S0": 0.391,
    "GLISS_S_PER_SEMITONE": 0.015,
}
VIOLIN_PROFILE = {
    "stop_correction_m": stop_correction_m,
    "tensions_n": tensions_n,
    "force_scale": force_scale,
}


@contextmanager
def playing():
    """The violist's hand and bow on ``player`` (the cello's ``playing`` for the viola)."""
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


def perform(events: list[Event], seconds: float, seed: int = 1, natural: bool = True,
            vibrato: bool = True, **kw) -> en.Controls:  # fmt: skip
    ctl, _ = perform_plan(events, seconds, seed, natural, vibrato, **kw)
    return ctl


def perform_plan(events, seconds, seed=1, natural=True, vibrato=True, **kw):
    if PLAYER == "rust":
        from tutti.strings import player_spec

        out = player_spec.take(
            "viola", events, seconds, seed=seed, natural=natural, vibrato=vibrato, **kw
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
    return ctl, plan


to_wav = ce.to_wav
