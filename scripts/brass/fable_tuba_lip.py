"""The candidate of docs/fable/TUBA_TOP_FABLE.md: the lip, its slide, and the players' sound
power a dynamic is set by.

**The lip** (``lip_for``): ``tuba_notes.LIPS["tuba"]`` (T3's swept lip) with

- a mass per area that stops falling with the note: T3's law (``mu_hz`` 0.35 x 678 / f_lip:
  4.7 kg/m^2 at F sharp 1, 0.9 at B flat 3) down to ``MU_FLOOR_KG_M2`` 3.0 kg/m^2 and no
  lighter, so T3's mass where the lips' resonance is under 79 Hz (the notes to about C sharp 2)
  and 3.0 above. Design: optimized (the three tubists' tone at their own sound power on C2,
  B flat 2, F3, B flat 3: reports/brass/tuba2/fable/regime_mu3_nl.json and regime_fable_nl.json
  against regime_tuba_nl.json and regime_mass08_nl.json; under 79 Hz a 3.0 kg/m^2 lip is blown
  open before a tubist's ff: regime_bot_mu3.json against regime_bot_t3mass.json). The published
  one-mass lip used for tubas has one mass for every note: 1 / mu = 0.11 m^2/kg, 9.1 kg/m^2
  (Velut, Vergez, Gilbert & Djahanbani, Acta Acustica 103, 2017, as tabulated in Matteoli et
  al., arXiv:2112.08751 Table 1 and used for tubas in arXiv:2207.05395 Table 2).
- a closure without a spring that loses energy: ``contact_k`` 0, ``q_closed`` 1 (the opening's Q
  while the lips touch; T3's lip: a spring 10 x the opening's, Q 1). Design: optimized (no
  period doubling where the lips begin to touch, fable_tuba_settle.py; the lips shut 6-12 % of
  the cycle, trombonists 6-10 %: Boutin, Fletcher, Smith & Wolfe, JASA 137, 2015). Players'
  lips' Q is 1-2.5 (Newton, PhD thesis, Edinburgh 2009).

Each is a value of ``lips.Lip`` the engine has: no engine change for a held note. The floor is
a lip per note here (``lips.Lip`` has ``mu`` or ``mu_hz``, not the larger of the two); a line
that crosses 79 Hz needs the mass per sample, which the Rust loop has as the horn's opt-in input
(``brass_run(..., embouchure=)``: the width and ``mu_hz`` per sample), or a floor in the loop.

**The slide** (``SLIDE_M``): this lip plays the notes from B2 up 15-25 c under T3's lip on T3's
slide (table_fable_pass1.json), so the main slide is 24.2 mm further in (15 c at 0.619 c / mm,
reports/brass/tuba2/t3/slide_tuba.json). Design: optimized (the shift at which most notes have
a tension within 10 c at the players' mf: 33 of 36 on the first pass's table).

**The level** (``lw_db``): a tubist's sound power by note at pp and ff, lines through TU Berlin's
anechoic tuba (reports/brass/tuba2/fable/tuberlin.json: nine notes F sharp 1-D4, 32 microphones,
calibrated; Weinzierl et al. 2017, doi 10.14279/depositonce-5861.2), and mf ``MF_UNDER_FF_DB``
under ff (TinySOL's tubist's mf is a median 14.3 dB under his ff, Iowa's 11.8:
reports/brass/tuba2/fable/reference.json). ``POWER_DB``: the listening point "power" is the
sphere's rms pressure at 1.524 m, so L_W = L_p + 10 log10(4 pi 1.524^2).
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "brass"))

import tuba_notes as tn  # noqa: E402

from tutti.brass import tuba  # noqa: E402
from tutti.brass.brass import hz  # noqa: E402

FABLE = ROOT / "reports" / "brass" / "tuba2" / "fable"
MU_FLOOR_KG_M2 = 3.0
T3 = tn.LIPS["tuba"]
LIP = replace(T3, mu_hz=0.0, mu=MU_FLOOR_KG_M2, contact_k=0.0, q_closed=1.0)  # above the floor
NAMES = ("tuba", "fable")
T3_SLIDE_M = -0.0063  # reports/brass/tuba2/t3/table_tuba_slide.json
SLIDE_M = -0.0305  # T3's - 0.0242: 15 c at 0.619 c / mm
POWER_DB = 10 * math.log10(4 * math.pi * 1.524**2)  # 14.65: L_W - L_p at the "power" point
MF_UNDER_FF_DB = 13.0
_LINES: dict = {}


def lip_for(f_lip_hz: float):
    """The candidate lip at a lips' resonance: T3's mass law with the floor."""
    return replace(LIP, mu=max(MU_FLOOR_KG_M2, T3.mu_hz / max(f_lip_hz, 1.0)))


def lip_of(name: str, midi: int, ratio: float):
    """A named lip for a note at a tension (the lips' resonance over the note)."""
    return T3 if name == "tuba" else lip_for(ratio * hz(midi))


def slide_of(name: str) -> float:
    return T3_SLIDE_M if name == "tuba" else SLIDE_M


def lines() -> dict:
    """The pp and the ff lines (slope dB per semitone, level at MIDI 0) through TU Berlin's
    tuba's nine notes."""
    if not _LINES:
        d = json.loads((FABLE / "tuberlin.json").read_text(encoding="utf-8"))
        for dyn in ("pp", "ff"):
            m = np.array([tuba.midi_of(n) for n in d if dyn in d[n]], float)
            lw = np.array([d[n][dyn]["lw_db"] for n in d if dyn in d[n]])
            _LINES[dyn] = tuple(float(v) for v in np.polyfit(m, lw, 1))
    return _LINES


def lw_db(midi: int, dyn: str) -> float:
    """A tubist's sound power level on a note, dB re 1 pW: pp and ff the lines, mf
    ``MF_UNDER_FF_DB`` under ff."""
    ln = lines()
    if dyn == "mf":
        return ln["ff"][0] * midi + ln["ff"][1] - MF_UNDER_FF_DB
    return ln[dyn][0] * midi + ln[dyn][1]


def lp_db(midi: int, dyn: str) -> float:
    """The same as ``tuba_lab.measure``'s ``rad_db`` at the "power" point."""
    return lw_db(midi, dyn) - POWER_DB


if __name__ == "__main__":
    print("lines (dB / semitone, dB at MIDI 0):", lines())
    for n in ("F#1", "A#1", "C2", "F2", "A#2", "D3", "F3", "A#3", "D4"):
        m = tuba.midi_of(n)
        lw = "  ".join(f"{d} {lw_db(m, d):6.1f}" for d in ("pp", "mf", "ff"))
        print(f"{n:4s} L_W {lw}   lip mass at tension 1.1: {lip_for(1.1 * hz(m)).mu:.2f} kg/m^2")
