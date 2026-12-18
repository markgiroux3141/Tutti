"""The horn's bench: the instrument as it is played (the horn, the hand, the lips, the breath),
a held note and a line (docs/brass/HORN_PLAN.md).

Beside ``trumpet_lab`` (not edited: its caches are keyed on its bytes). The lips are the
trumpet's wider door lip until the horn's own fit; the breath is horn players' measured
pressure; the hand is ``horn_bell.Hand``, one state a take (a hand moving inside a note is a
later step: every state is its own boundary-element solution).
"""

from __future__ import annotations

import math
import os
from dataclasses import replace
from pathlib import Path

import numpy as np

from tutti.brass import brass, horn, lips, radiation, trumpet_lab
from tutti.brass import horn_bell as hb
from tutti.brass import horn_radiation as hr
from tutti.brass import lip_soft as ls
from tutti.brass.brass import FS_SIM, hz
from tutti.core import reference as ref

# Iowa's horn (web: https://theremin.music.uiowa.edu/MIShorn.html): anechoic, 1997, a
# microphone at 5 feet, chromatic scales at concert pitch; mf lacks C3-B3, pp C2-B3.
IOWA = ref.Set(
    ref.SAMPLES / "Iowa MIS horn",
    "Horn",
    {
        "Bb1B1": range(34, 36),
        "C2B2": range(36, 48),
        "C3B3": range(48, 60),
        "C4B4": range(60, 72),
        "C5F5": range(72, 78),
    },
)

# The lips, by name (HORN_PLAN.md "The horn's lips"). Each has its own tensions, levels and
# dynamics (config/brass/horn<tag>.json, the studies' files with the same tag), so a lip is
# chosen for a whole run: ``$TUTTI_HORN_LIP`` (the scripts' ``--lip``, set before any pool:
# the workers read it at import), else ``LIP_DEFAULT``: the horn's own lip since 2026-12-15
# (the user's ear on both: the trumpet's "a little thinner", the horn's "a little rounder and
# fuller"; adopted once its stopped line no longer went flat as it rose). A study of the
# first lip asks for it by name (``--lip trumpet``): its files have no lip in their names.
# - "trumpet": the trumpet's lip (``trumpet_lab.LIP_WIDE``, every value's source there), the horn's
#   first lip: its masses scale with the note as Adachi & Sato's, its opening is a trumpet's.
# - "horn": the horn's own lip, the trumpet's with the lip channel 3.5 mm long where the
#   trumpet's is 2 mm (``thick_m``: the lips' thickness along the flow, which carries the
#   cup's pressure onto their facing sides; Adachi & Sato 1996's trumpet value is 2 mm, no
#   horn value was found). Design: optimized (scripts/brass/horn_lips.py): the shortest of
#   2 / 2.5 / 3 / 3.5 / 4 mm with which every note of the soft upper-middle register is
#   steady at every tension in tune (the trumpet's lip alternates 1-2 dB between periods
#   there; Iowa's hornist 0.02 dB at most). With it and its own slide the lips' own
#   resonance sits 1.15 x the note at mf (the trumpet's lip: 1.13; trombonists' measured
#   inward resonance 1.18-1.49, Newton, Campbell & Gilbert 2008 as trumpet_lab quotes it).
#   It holds a sounding partial further than the trumpet's lip (to about 1.5 x the partial's
#   frequency going up, 1.3 x there), so its lip slurs are practised (horn_player.slurs).
# - "t30", "t35": the lip study's finalists on the first lip's slide (the channel 3 and
#   3.5 mm), kept so its tables reproduce.
# - "low": a low-register embouchure, a trial for the notes B1 to F2 only (HORN_PLAN.md "The
#   notes under E2", 2026-12-16; nothing plays it unless asked by name). The horn's lip with
#   the opening as wide as the mouthpiece's rim (17.5 mm, ``horn.EBNER``, for 10 mm) and half
#   the mass (the mass per area follows 1 / f, fitted on a trumpet's range: at B1 it is twice
#   the E3's). Design: optimized (a pilot on the linear bore, reports/brass/horn/notes/
#   low_lip_pilot2.json: of twelve variants the one with which B1, D2 and E2 play within 6 c
#   on a hornist's own fingerings, whose second resonance is 85-105 c under the note, at four
#   or five of five breaths, with the fundamental 4-12 dB under the strongest harmonic;
#   Iowa's hornist: 16-19 dB under). Provisional: no hornist's lip measurement was found.
# - "wide": the same lip as "low" on the horn's own low fingerings (the chart's, where the
#   second resonance is on the note), the trial for B1 to B2 (HORN_PLAN.md "The notes under
#   E2", 2026-12-16) that was heard and adopted: the horn's lips play its values on those
#   notes (``EMBOUCHURE_LOW`` below), and by name it is the trial's own fit
#   (``horn_wide.json``), kept so its heard takes reproduce. Design: optimized (the third
#   pilot, reports/brass/horn/notes/low_lip_pilot3.json: of fourteen variants of the lip's
#   dials the one that puts the radiated fundamental of B1, D2, E2 and A2 9-17 dB under the
#   strongest harmonic at mf in tune; the horn's lip 1-8 dB, two hornists 16-25 dB).
LIPS: dict[str, lips.Lip] = {
    "trumpet": trumpet_lab.LIP_WIDE,
    "horn": replace(trumpet_lab.LIP_WIDE, thick_m=3.5e-3),
    "low": replace(
        trumpet_lab.LIP_WIDE,
        thick_m=3.5e-3,
        width_m=17.5e-3,
        mu_hz=0.5 * trumpet_lab.LIP_WIDE.mu_hz,
    ),
    "wide": replace(
        trumpet_lab.LIP_WIDE,
        thick_m=3.5e-3,
        width_m=17.5e-3,
        mu_hz=0.5 * trumpet_lab.LIP_WIDE.mu_hz,
    ),
    "t30": replace(trumpet_lab.LIP_WIDE, thick_m=3.0e-3),
    "t35": replace(trumpet_lab.LIP_WIDE, thick_m=3.5e-3),
}
# The main slide a player sets for each lip (the pull that puts the notes on resonances 4, 6
# and 8 in tune at the middle of their bands of tension: horn.SLIDE_PLAYED_M's rule,
# scripts/brass/horn_notes.py table slide --lip NAME). Design: optimized.
SLIDE_M = {
    "trumpet": horn.SLIDE_PLAYED_M,
    "horn": 0.0154,
    "low": 0.0154,  # the horn's lip's slide: the same horn, another embouchure
    "wide": 0.0154,
    "t30": horn.SLIDE_PLAYED_M,
    "t35": horn.SLIDE_PLAYED_M,
}
LIP_DEFAULT = "horn"
# The hands a lip plays on the double horn (``horn.Geometry.f_loops_m``: the F side's valves in
# the tube), HORN_PLAN.md "The F side": the horn's own lips, stopped (the stopped D4 has no
# fingering in tune on the B flat side) and with the normal hand (the 5th resonance's notes;
# the user, 2026-12-15, on the stopped set: "f side sounds good, let's do this ... refitting
# now"). Every other fit was made on the B flat side's three valves and is played on them (a
# valve left up changes the tube by a part in 1e4: their stored results would not reproduce
# on the double horn).
DOUBLE: dict[str, tuple[str, ...]] = {
    "horn": ("stopped", "normal"),
    "low": ("normal",),
    "wide": ("normal",),
}
# The hands that also play the notes under E2, which only the F side has (``horn.F_LOW_NOTES``;
# HORN_PLAN.md "The notes under E2").
LOW: dict[str, tuple[str, ...]] = {
    "horn": ("normal",),
    "low": ("normal",),
    "wide": ("normal",),
}
# The low register's embouchure (HORN_PLAN.md "The low register's embouchure"; the user,
# 2026-12-16, on the low register's three-way set: "double and wide sound good, let's adopt").
# The lips' width and mass go with the note: at and under B2 the "wide" trial lip's (the
# opening as wide as the mouthpiece's rim with half the mass: its fit is played as it was
# heard), from E3 up the lip's own, and between them even steps a semitone (C3 16 mm and 0.6
# of the mass, C sharp 3 14.5 and 0.7, D3 13 and 0.8, D sharp 3 11.5 and 0.9). Design: the
# excess of low end against two hornists that the wide lip answers ends at about D sharp 3
# (160 Hz); the steps keep the level and the tone from jumping at a join (the wide B2 at mf
# is 8 dB over the narrow C3). Provisional: no hornist's lip measurement was found; a wide
# aperture for the low register is what players describe. Per lip the hands that have it:
# the horn's own lips with the normal hand (the stopped horn's fit, heard and adopted with one
# width, is not touched).
EMBOUCHURE_LOW = (17.5e-3, 0.5)  # the width, m, and the mass's share, at and under ...
EMBOUCHURE_LOW_TOP = 47  # ... B2
EMBOUCHURE_OWN_FROM = 52  # E3: from here up the lip's own
EMBOUCHURES: dict[str, tuple[str, ...]] = {"horn": ("normal",)}
LIP_NAME = os.environ.get("TUTTI_HORN_LIP") or LIP_DEFAULT
LIP = LIPS[LIP_NAME]
GEO = horn.Geometry(slide_m=SLIDE_M[LIP_NAME])  # the horn as played


def embouchure_of(midi: int, hand_name: str | None = None) -> tuple[float, float]:
    """(the lips' width, m, their mass law, ``Lip.mu_hz``) for a note with the lips in use:
    the low register's where the hand has it (``EMBOUCHURES``), else the lip's own."""
    own = (LIP.width_m, LIP.mu_hz)
    if hand_name not in EMBOUCHURES.get(LIP_NAME, ()) or midi >= EMBOUCHURE_OWN_FROM:
        return own
    wide, share = EMBOUCHURE_LOW
    if midi <= EMBOUCHURE_LOW_TOP:
        return wide, share * LIP.mu_hz
    s = (EMBOUCHURE_OWN_FROM - midi) / (EMBOUCHURE_OWN_FROM - EMBOUCHURE_LOW_TOP)
    return (round(own[0] + s * (wide - own[0]), 6),
            round(own[1] * (1.0 + s * (share - 1.0)), 4))  # fmt: skip


def lip_for(midi: int, hand_name: str | None = None) -> lips.Lip:
    """The lips a note is played with: ``LIP`` with the note's embouchure."""
    width_m, mu_hz = embouchure_of(midi, hand_name)
    if (width_m, mu_hz) == (LIP.width_m, LIP.mu_hz):
        return LIP
    return replace(LIP, width_m=width_m, mu_hz=mu_hz)


def use_lip(name: str | None) -> None:
    """The lips, and the horn with their slide, for this process and the pools it starts
    (None: the default)."""
    global GEO, LIP, LIP_NAME, RAD
    name = name or LIP_DEFAULT
    if name not in LIPS:
        raise KeyError(f"no horn lip {name!r}: {sorted(LIPS)}")
    os.environ["TUTTI_HORN_LIP"] = name
    LIP_NAME, LIP = name, LIPS[name]
    GEO = horn.Geometry(slide_m=SLIDE_M[name])
    RAD = rad_for()


def geo_for(hand_name: str | None = None, slide_m: float | None = None) -> horn.Geometry:
    """The horn a hand is played on with the lips in use: their slide (or ``slide_m``), with
    the F side where that hand plays the double horn (``DOUBLE``)."""
    double = hand_name in DOUBLE.get(LIP_NAME, ())
    return horn.Geometry(slide_m=SLIDE_M[LIP_NAME] if slide_m is None else slide_m,
                         f_loops_m=horn.F_LOOPS_M if double else None)  # fmt: skip


def notes_for(hand_name: str | None = None) -> tuple[int, ...]:
    """The notes a hand has with the lips in use: the B flat side's range, and under it the
    F side's low notes where the hand plays them (``LOW``)."""
    low = hand_name in LOW.get(LIP_NAME, ()) and hand_name in DOUBLE.get(LIP_NAME, ())
    return (horn.F_LOW_NOTES if low else ()) + horn.NOTES


def lip_tag(name: str | None = None) -> str:
    """The suffix of a lip's files: none for the first lip (its files were written before the
    lips had names)."""
    name = name or LIP_NAME
    return "" if name == "trumpet" else f"_{name}"


def config_path(name: str | None = None) -> Path:
    """A lip's dynamics (scripts/brass/horn_dynamics.py writes it, horn_player reads it)."""
    return Path(__file__).resolve().parents[2] / "config" / "brass" / f"horn{lip_tag(name)}.json"


# The normal hand (HORN_PLAN.md "The hand"): the fingertips 20 cm inside the rim, the palm
# turned 80 % across the throat over 6 cm, from 7.6 cm behind the fingertips. Design: the
# shape whose shifts of the open horn's resonances 2-10 (-15 -22 -35 -36 -31 -32 -31 -33 -35 c)
# are the mean of five measured hands' (-13 -25 -28 -36 -33 -34 -32 -34 -33: Dell 2010's cast,
# Watts 2009's glove, Benoit & Chick 2006's three players; scripts/brass/horn_impedance.py).
HAND = hb.Hand(tip_m=0.20, cup=0.8, seal_from_m=0.076, seal_m=0.060)
HAND_OUT = None  # no hand in the bell
# A heavy hand: the nearest found to the Paxman's own player's (Benoit & Chick's Fig. 4: the
# horn's resonances 2-15 with it 13 c rms from the measured ones).
HAND_HEAVY = hb.Hand(tip_m=0.1909, cup=0.903, seal_from_m=0.0659, seal_m=0.0703)
# The stopped horn: the hand as far in as the bell's model reaches, the palm sealing the
# throat over 10 cm but for a leak of 2 %. Design: each resonance falls 20-37 Hz to 0.8-2
# semitones above the open one under it (Wachter 2008's measured stopped horn: 22-40 Hz,
# Table 85; on the B flat side the stopped note is "about 3/4 tone" sharp). A leak of 1-4 %
# and a seal of 5-10 cm give the same within 20 c from the 4th resonance up.
HAND_STOPPED = hb.Hand(tip_m=0.21, cup=1.0, leak=0.02, seal_from_m=0.030, seal_m=0.100)
HANDS = {"out": HAND_OUT, "normal": HAND, "heavy": HAND_HEAVY, "stopped": HAND_STOPPED}
POINT = "power"  # horn_radiation.POINTS: the sound power as one signal


def rad_for(geo: horn.Geometry | None = None, hand: hb.Hand | None = HAND, point: str = POINT):
    """A bell's radiation (``geo``: None for ``GEO``, the horn of the lips in use)."""
    return hr.HornRadiation(point=point, profile=(geo or GEO).profile(), hand=hand)


RAD = rad_for()


def ready(geo: horn.Geometry | None = None, rad: hr.HornRadiation | None = None,
          workers: int = 4):  # fmt: skip
    """The horn and its bell's load entered in ``radiation``'s cache (``lips.simulate`` finds
    it there): (the horn, the prepared radiation)."""
    rad = rad or RAD
    h = (geo or GEO).horn()
    return h, hr.prepare(h, rad, workers)


def valves_for(concert_midi: int, fingers: dict | None = None,
               n: int = horn.N_VALVES) -> np.ndarray | None:  # fmt: skip
    """The valves for a note: ``fingers`` (concert MIDI -> the valves down, a chart of its own
    as the stopped horn's) before the horn's chart; ``n``: the horn's valves
    (``Geometry.n_valves``: 7 on the double horn)."""
    if fingers is not None and concert_midi in fingers:
        return horn.valve_vector(fingers[concert_midi], n)
    v = horn.valves_of(concert_midi)
    if v is None or n == v.size:
        return v
    return np.r_[v, np.zeros(n - v.size)]


def note(geo: horn.Geometry | None, concert_midi: int, fingers: dict | None = None):
    v = valves_for(concert_midi, fingers, (geo or GEO).n_valves)
    return None if v is None else (v, hz(concert_midi))


def impedance(valves, f_hz: np.ndarray, geo: horn.Geometry | None = None,
              rad: hr.HornRadiation | None = None) -> np.ndarray:  # fmt: skip
    """|Z| at the lips (Pa s / m^3) of the horn as played, from the bell's playing-band
    solution (``ready`` first)."""
    from scipy.interpolate import CubicSpline

    rad = rad or RAD
    h = (geo or GEO).horn()
    f_b, y, _m, hc, net = hr.end_admittance(rad, h, hr.bem(rad))
    re, im = CubicSpline(f_b, y.real), CubicSpline(f_b, y.imag)
    z, _ = radiation.horn_response(hc, np.asarray(valves, float), f_hz, net,
                                   lambda ff: re(ff) + 1j * im(ff))  # fmt: skip
    return np.abs(z)


# The breath at mf: two horn players' mouth pressures (Ebihara & Yoshikawa 2011, IPSJ SIG
# Tech. Rep. 2011-MUS-89, Table 1: F3 2.4 / 1.6 kPa, F4 3.6 / 2.9 kPa; their means 2.0 and
# 3.25 kPa, a power law between: provisional outside F3-F4).
BREATH_MF_F3_PA = 2.0e3
BREATH_EXP = math.log(3.25 / 2.0) / math.log(2.0)


def breath_mf_pa(midi: int) -> float:
    return BREATH_MF_F3_PA * (hz(midi) / hz(horn.midi_of("F3"))) ** BREATH_EXP


def controls(midi: int, ratio: float, mouth_pa: float, seconds: float,
             geo: horn.Geometry | None = None, fingers: dict | None = None):  # fmt: skip
    """One note tongued at 10 ms and held: the lips' (opening's) resonance ``ratio`` x the
    note, the breath ``mouth_pa``."""
    valves, _ = note(geo, midi, fingers)
    n = (geo or GEO).n_valves
    chart = brass.Chart(n, lambda _m: (valves, ratio * hz(midi)), "horn lab")
    ev = [brass.Event(0.01, midi, True, 0.5), brass.Event(seconds + 1.0, midi, False)]
    ctl = brass.perform(chart, ev, seconds, ideal=True)
    ctl.mouth_pa = ctl.mouth_pa / max(float(ctl.mouth_pa.max()), 1e-9) * mouth_pa
    return ctl


# ``lip_soft.line_hz`` reads a note's pitch from the strongest line from 80 Hz up (the
# trumpet's lowest note is E3). A horn note under E2 has its fundamental under 80 Hz and was
# read on its second harmonic, 1200 c over where it sounded (so B1 to E flat 2 counted as off
# pitch on every trial, 2026-12-15). For those notes the line is looked for near the note
# first (design: from a fourth under it, above the regime a fifth lower that slack lips find,
# to under the fifth over it, where its fingering's third resonance lies), and is the note's
# pitch where it is within ``PITCH_F1_DB`` of the cup's strongest line (design: a fundamental
# further down is an upper regime's subharmonic); otherwise the strongest line is, as before.
PITCH_LO_X = 0.75
PITCH_HI_X = 1.4
PITCH_F1_DB = -15.0


def low_line_hz(cup: np.ndarray, midi: int) -> tuple[float, float]:
    """(the pitch in Hz of a stretch of the cup's pressure for a note under E2, the level in dB
    of the strongest line near the note re the strongest line of all)."""
    f0 = hz(midi)
    sp = np.abs(np.fft.rfft((cup - cup.mean()) * np.hanning(cup.size)))
    fr = np.fft.rfftfreq(cup.size, 1 / FS_SIM)
    near = sp[(fr >= PITCH_LO_X * f0) & (fr <= PITCH_HI_X * f0)].max()
    every = sp[(fr >= PITCH_LO_X * f0) & (fr <= 1600.0)].max()
    rel = 20 * math.log10(max(float(near), 1e-300) / max(float(every), 1e-300))
    if rel >= PITCH_F1_DB:
        return ls.line_hz(cup, FS_SIM, lo=PITCH_LO_X * f0, hi=PITCH_HI_X * f0), rel
    return ls.line_hz(cup, FS_SIM, lo=PITCH_LO_X * f0), rel


def measure(out: dict, midi: int, t0: float, t1: float | None = None, bands: bool = True) -> dict:
    """``lip_soft.measure`` for the horn: the same but for a note under E2, whose pitch is
    ``low_line_hz``'s (E2 and over: ``lip_soft.measure`` itself)."""
    if midi >= horn.LOWEST:
        return ls.measure(out, midi, t0, t1, bands)
    a = int(t0 * FS_SIM)
    b = None if t1 is None else int(t1 * FS_SIM)
    cup, rad, h = out["mouthpiece"][a:b], out["radiated"][a:b], out["h"][a:b]
    ac = cup - cup.mean()
    rms = float(np.sqrt(np.mean(ac**2)))
    if not (np.all(np.isfinite(cup)) and rms > 50.0):
        return {"speaks": False, "cup_rms_pa": rms if np.isfinite(rms) else float("nan")}
    f, f1_db = low_line_hz(cup, midi)
    res = {
        "speaks": True,
        "f1_db": round(f1_db, 1),
        "cents": round(ls.cents(f, midi), 1),
        "closed": round(float(np.mean(h <= 0)), 4),
        "a_max_mm": round(float(h.max() * 1e3), 3),
        "a_mean_mm": round(float(h.mean() * 1e3), 3),
        "cup_db": round(20 * math.log10(rms / 20e-6), 1),
        "rad_db": round(20 * math.log10(max(float(np.std(rad)), 1e-12) / 20e-6), 1),
        "mod_db": round(ls.envelope_mod_db(rad, FS_SIM), 2),
        "swing_mm": round(float(np.max(out["swing"][a:b]) * 1e3), 2),
        **ls.steadiness(cup, rad, FS_SIM, f),
    }
    if bands:
        t = ref.tone(rad, FS_SIM, f)
        res["bands_db"] = [round(float(v), 1) for v in t.bands_db]
        res["rad_h_db"] = [round(float(v), 1) for v in t.harmonics_db[:10]]
        res["cup_h_db"] = [round(float(v), 1) for v in ref.tone(cup, FS_SIM, f).harmonics_db[:8]]
    return res


def held(
    midi: int, ratio: float, mouth_pa: float | None = None, seconds: float = 1.0, nl: float = 0.0,
    lip: lips.Lip | None = None, geo: horn.Geometry | None = None,
    rad: hr.HornRadiation | None = None,
    keep: bool = False, bands: bool = True, fingers: dict | None = None,
    hand: str | None = None,
) -> dict:  # fmt: skip
    """One note held (``measure`` over its last 60 %): whether it sounds, its pitch,
    the lips' closure, the levels, the steadiness, the tone. ``lip``: None for ``LIP``, with
    the note's embouchure where ``hand`` (a hand's name) has one (``lip_for``)."""
    rad = rad or RAD
    h, _prep = ready(geo, rad)
    pa = breath_mf_pa(midi) if mouth_pa is None else mouth_pa
    ctl = controls(midi, ratio, pa, seconds, geo, fingers)
    out = lips.simulate(h, ctl, lip or lip_for(midi, hand), None, nl=nl, radiation=rad)
    res = measure(out, midi, 0.4 * seconds, bands=bands)
    res["mouth_pa"] = round(pa, 1)
    if keep:
        res["out"] = out
    return res


def heard(sim: dict, geo: horn.Geometry | None = None,
          rad: hr.HornRadiation | None = None) -> np.ndarray:  # fmt: skip
    """A run's sound at ``rad``'s listening point (FS_SIM)."""
    return hr.heard((geo or GEO).horn(), sim, rad or RAD)


def breath_pa(midi: int, vel: float) -> float:
    """The breath for a key velocity: the players' mf at 0.5, half of it at 0, twice at 1
    (design, until the levels are fitted to players')."""
    return breath_mf_pa(midi) * 0.5 * 4.0 ** min(max(vel, 0.0), 1.0)


def line(
    notes, ratios: dict[int, float], seconds: float | None = None, nl: float = 1.0,
    lip: lips.Lip | None = None, geo: horn.Geometry | None = None,
    rad: hr.HornRadiation | None = None,
    seed: int = 1, fingers: dict | None = None, breath_x: float = 1.0,
) -> dict:  # fmt: skip
    """A line played by ``brass.perform``'s player (the valves' travel, the lips' glide at a
    slur, the tongue) with the horn's breath: ``notes`` are (concert midi, start s, length s,
    velocity); a note starting before the last ends is slurred. ``ratios``: each note's lip
    tension (the opening's resonance over the note). Returns ``lips.simulate``'s outputs."""
    rad = rad or RAD
    events = []
    for m, t, d, v in notes:
        events += [brass.Event(t, m, True, v), brass.Event(t + d, m, False)]
    if seconds is None:
        seconds = max(t + d for _m, t, d, _v in notes) + 0.6

    n_valves = (geo or GEO).n_valves

    def chart_note(m: int):
        v = valves_for(m, fingers, n_valves)
        return None if v is None or m not in ratios else (v, ratios[m] * hz(m))

    chart = brass.Chart(n_valves, chart_note, "horn")
    old = brass.breath_pa
    # the player's breath law is the module's: the horn's for this call
    brass.breath_pa = lambda m, v: breath_x * breath_pa(m, v)
    try:
        ctl = brass.perform(chart, events, seconds, seed=seed)
    finally:
        brass.breath_pa = old
    h, _prep = ready(geo, rad)
    return lips.simulate(h, ctl, lip or LIP, None, nl=nl, radiation=rad)


def iowa(dyn: str = "mf") -> dict[int, ref.Tone]:
    """Iowa's horn tones at a dynamic (concert MIDI -> tone), the notes found within 60 c of
    their place; a scale file the set lacks is skipped."""
    out = {}
    for octave in IOWA.octaves:
        if not (IOWA.root / f"{IOWA.prefix}.{dyn}.{octave}.aiff").exists():
            continue
        for m, seg in ref.notes(dyn, octave, IOWA).items():
            t = ref.tone(seg, 44100.0, hz(m))
            if abs(1200 * math.log2(t.f0_hz / hz(m))) < 60:
                out[m] = t
    return out


def with_hand(rad: hr.HornRadiation, hand: hb.Hand | None) -> hr.HornRadiation:
    return replace(rad, hand=hand)


__all__ = [
    "BREATH_EXP", "BREATH_MF_F3_PA", "FS_SIM", "GEO", "HAND", "HAND_OUT", "LIP", "LIPS",
    "DOUBLE", "LIP_DEFAULT", "LIP_NAME", "LOW", "POINT", "RAD", "SLIDE_M", "breath_mf_pa",
    "EMBOUCHURES", "config_path", "embouchure_of", "geo_for", "lip_for", "measure", "notes_for",
    "controls", "heard", "held", "impedance", "lip_tag", "note", "rad_for", "radiation", "ready",
    "use_lip", "valves_for", "with_hand",
]  # fmt: skip
