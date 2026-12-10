"""The viola (docs/strings/VIOLA_PLAN.md): the violin's engine and player with the viola's strings,
body, bow and hand, each value with its source; ``simulate`` / ``perform`` as ``cello``'s. Python
only (the user, 2026-12-10: ``ENGINE`` "python", the strings' Rust a later project for all four).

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
from tutti.strings.violin import violin as vn
from tutti.woodwind.air import Event

ROOT = Path(__file__).resolve().parents[3]
CONFIG = ROOT / "config" / "strings" / "viola"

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


def body(unit: int | None = None, law: bd.Radiation | None = None) -> en.Body:
    """The viola's body: the measured modes driven at the bridge's top (``body.direct_state_space``)."""
    key = (unit, law, RADIATION, tuple(sorted(MODE_SCALE.items())))
    if key not in _BODY_CACHE:
        _BODY_CACHE[key] = bd.direct_state_space(radiating_modes(unit, law))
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
# impedance (provisional; VA6 fits it to Iowa's violas)
PLUCK = en.Pluck(k_n_m=vn.PLUCK.k_n_m, r_n_s_m=vn.PLUCK.r_n_s_m, width_m=0.010, slip_s=1.1e-3)

ENGINE = "python"  # the user, 2026-12-10: no Rust for the viola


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
             law: bd.Radiation | None = None) -> dict:  # fmt: skip
    out = en.simulate(
        grids(),
        body(unit, law),
        FRICTION,
        (FINGER,) * 4,
        0.0,
        ctl,
        bow_model=bow_model(BOW if bow is None else bow, ce.bowing_speed(ctl)),
        pluck=PLUCK if ctl.pluck_string is not None else None,
        engine=ENGINE,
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
    zv = math.sqrt(vn.tensions_n()[2] * vn.STRINGS[2].rho_l)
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


def _attack_string() -> tuple[float, ...]:
    """``cello.ATTACK_STRING``: Guettler's force per acceleration ~ Z0 / f0, each string kept at
    the G's margin (the cello's second string's)."""
    r = [z / f0 for z, f0 in zip(impedances(), OPEN_HZ, strict=True)]
    return tuple(min(1.0, r[1] / x) for x in r)


ATTACK_STRING = _attack_string()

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
    (v, f * float(np.mean(tensions_n())) / float(np.mean(vn.tensions_n())))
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
    # the map's fourth column is a distance (the cellist's, scaled by the length): the player clips
    # it to ``BETA_RANGE``, on the cello (0.04, 0.22) m, which never bit there (49-72 mm); on the
    # viola's 26-39 mm it held every dynamic at ~40 mm (the f / ff bow never came nearer the
    # bridge). The cello's bounds scaled by the length too (design: the cello's, VIOLA_PLAN.md VA5)
    "BETA_RANGE": tuple(b * LENGTH_M / ce.LENGTH_M for b in player.BETA_RANGE),
    "_bow_length": _bow_length,
    "STOP_FORCE": _stop_force,
    "ATTACK_STRING": ATTACK_STRING,
    "VIBRATO_HZ": VIBRATO_HZ,
    "VIBRATO_CENTS": VIBRATO_CENTS,
    "PIZZ_X_M": PIZZ_X_M,
    "PIZZ_FORCE": PIZZ_FORCE,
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
    # colour: the violin's distances scaled by the length (provisional; VA7 fits them)
    "TASTO_X_M": player.TASTO_X_M * LENGTH_M / vn.LENGTH_M,
    "PONT_X_M": player.PONT_X_M,
    "PONT_FORCE": player.PONT_FORCE,
    "BATTUTO_X_M": BOW_X_M[1],
    "SPICC_HAIR_RANGE_M": player.SPICC_HAIR_RANGE_M,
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
