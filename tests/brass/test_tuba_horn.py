"""The tuba as played from T5 on (tutti/brass/tuba_horn.py): the lip's mass per sample is the
write-up's per-note lip, and the tube without compensating loops is the refitted tube."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from tutti.brass import lips, tuba
from tutti.brass import tuba_bore as tb
from tutti.brass import tuba_horn as th
from tutti.brass import tuba_lab as lab
from tutti.brass.brass import hz


def _tube(comp=None) -> th.Tube:
    t = tb.frozen()
    return th.Tube(t.bore, t.loops_m, comp, -0.0305)


def test_without_compensating_loops_the_horn_is_the_refitted_tube():
    t = _tube()
    assert t.horn() == replace(tb.frozen(), slide_m=-0.0305).horn()
    assert t.n_valves == tuba.N_VALVES


def test_compensating_loops_join_with_the_fourth_valve():
    t = _tube((0.1, 0.05, 0.15))
    assert t.n_valves == 7
    assert list(th.keys_down((1, 4), t)) == [1, 0, 0, 1, 1, 0, 0]
    assert list(th.keys_down((2, 3), t)) == [0, 1, 1, 0, 0, 0, 0]
    assert list(th.keys_down((1, 2, 3, 4), t)) == [1, 1, 1, 1, 1, 1, 1]


@pytest.mark.parametrize("name,ratio", [("C2", 1.1), ("F3", 1.125)])
def test_the_mass_per_sample_is_the_per_note_lip(name, ratio):
    """Over the floor (F3) and under it (C2): the take with the mass law per sample is the take
    with the write-up's per-note lip, to round-off."""
    m = tuba.midi_of(name)
    t = _tube()
    pa = 0.4 * lab.breath_mf_pa(m)
    ctl = th.controls(m, ratio, pa, 0.6, t)
    a = th.simulate(t, ctl)
    with tuba.engine():
        b = lips.simulate(t.horn(), ctl, th.lip_at(ratio * hz(m)), None)
    scale = float(np.max(np.abs(b["mouthpiece"])))
    assert scale > 50.0
    assert np.max(np.abs(a["mouthpiece"] - b["mouthpiece"])) < 1e-9 * scale


def test_a_compensating_loop_opens_only_with_its_valve_and_the_fourth():
    from tutti.brass import tuba_player as tpl

    t = np.linspace(0.0, 1.0, 11)
    v = np.zeros((t.size, 7))  # brass.Controls.valves: samples x valves
    v[:, 0] = t  # valve 1 going down
    v[:, 3] = np.clip(2 * t - 0.6, 0.0, 1.0)  # valve 4 later
    v[:, 4] = 1.0  # the trumpet player's own timing for the compensating loop: replaced
    v[:, 1] = 1.0 - t  # valve 2 coming up: its loop stays shut (4 is up until late)
    out = tpl.compensated(v)
    assert np.allclose(out[:, 4], np.minimum(v[:, 0], v[:, 3]))
    assert np.allclose(out[:, 5], np.minimum(v[:, 1], v[:, 3]))
    assert np.allclose(out[:, 6], 0.0)
    assert np.allclose(out[:, :4], v[:, :4])
