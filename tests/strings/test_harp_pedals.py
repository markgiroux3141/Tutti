"""The harp's pedal changes in the Python reference (`coupled.PedalAt`, `coupled.disc_map`,
`player.plan(pedals=)`): the disc's grip on a ringing string and the player's timing."""

from __future__ import annotations

import numpy as np
import pytest

from tutti.strings.harp import coupled as hc
from tutti.strings.harp import player as hp

NATURALS = hc.HARP_TUNING.with_pedals({k: hc.NATURAL for k in hc.PEDAL_LETTERS})


def _f() -> str:
    return next(x for x in hc.labels() if hc.letter(x) == "F" and 60 <= NATURALS.midi(x) < 72)


def test_with_pedal_moves_one_letter():
    t = NATURALS.with_pedal("F", hc.SHARP)
    for x in hc.labels():
        want = NATURALS.midi(x) + (1 if hc.letter(x) == "F" else 0)
        assert t.midi(x) == want
    assert t.with_pedal("F", hc.NATURAL) == NATURALS
    assert NATURALS.with_pedal("F", hc.FLAT).midi(_f()) == NATURALS.midi(_f()) - 1
    with pytest.raises(ValueError):
        NATURALS.with_pedal("H", hc.FLAT)


def test_disc_map():
    lab = _f()
    m1 = hc._string_modes(NATURALS, lab)
    m2 = hc._string_modes(NATURALS.with_pedal("F", hc.SHARP), lab)
    assert np.abs(hc.disc_map(m1, m1) - np.eye(m1.n.size)).max() < 1e-12
    # shortened: the shape held at the disc's point (0 there), the first mode mostly kept
    p = hc.disc_map(m1, m2)
    q = np.zeros(m1.n.size)
    q[0] = 1.0
    q2 = p @ q
    assert abs(m2.shape(m2.string.length_m * (1 - 1e-9)) @ q2) < 1e-3
    assert 0.85 < q2[0] < 0.95
    # lengthened: the old shape out to its end, at rest beyond it (a projection: no gain)
    x = np.linspace(0.0, m2.string.length_m, 400)
    q3 = hc.disc_map(m2, m1) @ q2
    y_old = q2 @ m2.shape(x)
    y_new = q3 @ m1.shape(x)
    assert np.max(np.abs(y_new - y_old)) < 0.05 * np.max(np.abs(y_old))


def test_plan_times_a_change_between_the_letter_s_notes():
    notes = [hp.Note(0.0, 65, "RH"), hp.Note(0.3, 66, "RH")]
    p = hp.plan(notes, NATURALS, hp.EXACT, pedals=(hc.PedalAt(0.3, "F", hc.SHARP),))
    (fing0, fing1) = [e for e in p.events if isinstance(e, hc.FingerAt)]
    (ped,) = [e for e in p.events if isinstance(e, hc.PedalAt)]
    assert fing0.label == fing1.label  # the same string, a semitone up
    assert ped.t_s <= fing1.t_s - hp.PEDAL_CLEAR_S + 1e-12
    assert p.pedals[0]["written_s"] == 0.3
    # a letter at two notches inside one finger's window (two F strings): refused
    notes = [hp.Note(0.0, 65, "RH"), hp.Note(0.01, 78, "RH")]
    with pytest.raises(ValueError, match="no time"):
        hp.plan(notes, NATURALS, hp.EXACT, pedals=(hc.PedalAt(0.01, "F", hc.SHARP),))
