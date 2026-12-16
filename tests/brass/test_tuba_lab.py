"""The tuba's bench (docs/brass/TUBA_PLAN.md "T0"): its pitch reading and tone measure on notes
whose answer is known, and the frozen tube against the BE994's resonances."""

from __future__ import annotations

import numpy as np
import pytest

from tutti.brass import tuba
from tutti.brass import tuba_lab as lab
from tutti.brass.brass import hz

FS = 96_000.0


def _note(f0: float, levels_db, seconds: float = 1.5, noise_db: float = -60.0, seed: int = 3):
    """A steady harmonic note with the given harmonic levels (dB re the strongest) and noise."""
    t = np.arange(int(seconds * FS)) / FS
    rng = np.random.default_rng(seed)
    x = sum(10 ** (lv / 20) * np.sin(2 * np.pi * (k + 1) * f0 * t + rng.uniform(0, 6.28))
            for k, lv in enumerate(levels_db))  # fmt: skip
    return x + 10 ** (noise_db / 20) * rng.standard_normal(t.size)


# A low tuba note as the players play it: the fundamental far under the strongest harmonic
# (Iowa's tubist: 13-29 dB under on F1-C2, WOODWIND_PLAN.md "The tuba").
WEAK_H1 = (-22.0, -8.0, -2.0, 0.0, -1.0, -4.0, -8.0, -12.0, -16.0, -20.0)


@pytest.mark.parametrize("name", ["F1", "A#1", "D2", "F2", "A#2"])
def test_a_note_with_a_weak_fundamental_is_read_on_its_own_pitch(name):
    m = tuba.midi_of(name)
    x = _note(hz(m), WEAK_H1)
    assert abs(1200 * np.log2(lab.pitch_hz(x, FS) / hz(m))) < 1.0
    assert lab.pitch_check(x, FS, m)["agree"]


def test_the_trumpets_reader_would_misread_it():
    """The trap the reader exists for: the strongest line from 80 Hz up is the 4th harmonic."""
    from tutti.brass import lip_soft as ls

    m = tuba.midi_of("A#1")
    x = _note(hz(m), WEAK_H1)
    assert abs(ls.cents(ls.line_hz(x, FS), m) - 2400) < 5


def test_a_note_a_fifth_up_is_not_read_as_the_note():
    """A note that sounds on the next resonance (a fifth over) reads a fifth over."""
    m = tuba.midi_of("A#1")
    x = _note(1.5 * hz(m), (0.0, -6.0, -10.0, -14.0, -18.0))
    assert abs(lab.pitch_check(x, FS, m)["yin_c"] - 702) < 5


def test_the_tone_measure_holds_a_low_fundamental():
    m = tuba.midi_of("D#1")  # 38.9 Hz: reference.tone's windows hold no bin here
    x = _note(hz(m), WEAK_H1)
    t = lab.tone(x, FS, hz(m))
    assert abs(lab.h1_under_db(t) - 22.0) < 1.0
    assert lab.strongest(t) == 4


def test_the_frozen_tube_is_the_fitted_bore():
    c = np.asarray(tuba.resonance_cents(lab.BRANCH))
    assert np.allclose(c, lab.TUBE["check"]["resonance_cents_stored"], atol=0.05)
    assert float(np.sqrt(np.mean(c**2))) < 12.5
