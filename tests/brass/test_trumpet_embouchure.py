"""The trumpet's low register's embouchure (tutti/brass/trumpet_lab.py ``embouchure_of``;
docs/brass/TRUMPET_PLAN.md "The low register's embouchure"): up to F4 the wide, light lips,
from B flat 4 the lip's own, steps between; the player reports where the lips move into each
note, and a line is played on each note's own lips (``trumpet_player.simulate``)."""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from tutti.brass import brass, lips
from tutti.brass import trumpet_lab as lab
from tutti.brass import trumpet_player as tp
from tutti.brass import trumpet_tension as tension
from tutti.brass.brass import FS_SIM, hz

CHART = brass.Chart(3, lambda m: (np.zeros(3), 0.9 * hz(m)), "test")


def test_the_low_registers_embouchure_goes_with_the_note():
    own = (lab.LIP.width_m, lab.LIP.mu_hz)
    for m in range(lab.EMBOUCHURE_OWN_FROM, 83):
        assert lab.embouchure_of(m) == own
        assert lab.lip_for(m) is lab.LIP
    low = (lab.EMBOUCHURE_LOW[0], lab.EMBOUCHURE_LOW[1] * lab.LIP.mu_hz)
    for m in range(52, lab.EMBOUCHURE_LOW_TOP + 1):
        assert lab.embouchure_of(m) == low
        assert lab.lip_for(m) == replace(lab.LIP, width_m=low[0], mu_hz=low[1])
    # between them the width narrows and the mass grows, a step a semitone
    steps = [lab.embouchure_of(m) for m in range(lab.EMBOUCHURE_LOW_TOP, 71)]
    assert all(a[0] > b[0] and a[1] < b[1] for a, b in zip(steps, steps[1:], strict=False))


def line():
    return [
        tp.LineNote(65, 0.2, 0.3),  # F4: the wide lips
        tp.LineNote(72, 0.55, 0.3, slurred=True),  # C5, slurred: the lips' own, with the glide
        tp.LineNote(60, 1.2, 0.3),  # C4 after a rest: set before its breath
        *tp.trill(tp.LineNote(67, 1.6, 0.6), 2),  # G4 trilled to A4: G4's embouchure throughout
    ]


def test_the_moves_are_reported_and_the_controls_unchanged():
    moves: list = []
    a = tp.controls(line(), CHART, 2.4, tp.EXACT, 1, moves=moves)
    b = tp.controls(line(), CHART, 2.4, tp.EXACT, 1)
    for k in ("mouth_pa", "tongue", "lip_hz", "valves"):
        assert np.array_equal(getattr(a, k), getattr(b, k)), k
    trill = [m for m, _t0, _t1 in moves[3:]]
    assert [m for m, _t0, _t1 in moves[:3]] == [65, 72, 60]
    assert len(trill) > 3 and set(trill) == {67}  # the trill keeps G4's
    for _m, t0, t1 in moves:
        assert t1 > t0
    # the slur's move is the lips' glide; a note after a rest is set before its breath
    assert moves[1][0] == 72 and moves[1][1] > 0.5
    assert abs(moves[2][2] - moves[2][1] - tp.EMBOUCHURE_SET_S) < 1e-12
    assert moves[2][2] < 1.2


def test_a_line_crossing_the_join_has_the_embouchure_as_tracks():
    moves: list = []
    ctl = tp.controls(line(), CHART, 2.4, tp.EXACT, 1, moves=moves)
    w, mu = tp.embouchure(moves, ctl.lip_hz.size)
    t = np.arange(ctl.lip_hz.size) / FS_SIM

    def at(s: float) -> tuple[float, float]:
        i = int(s * FS_SIM)
        return float(w[i]), float(mu[i])

    assert at(0.3) == lab.embouchure_of(65)
    assert at(0.8) == lab.embouchure_of(72)
    assert at(1.3) == lab.embouchure_of(60)
    assert at(2.0) == lab.embouchure_of(67)  # inside the trill: G4's
    # the change into C5 happens inside the slur's glide
    _m, t0, t1 = moves[1]
    inside = (t > t0) & (t < t1)
    assert np.all((w[inside] < lab.EMBOUCHURE_LOW[0]) & (w[inside] > lab.LIP.width_m))


def test_one_embouchure_is_one_lip_and_the_top_plays_as_before():
    above = [tp.LineNote(72, 0.05, 0.15), tp.LineNote(74, 0.22, 0.12, slurred=True)]
    moves: list = []
    ctl = tp.controls(above, tension.chart(), 0.4, tp.EXACT, 1, moves=moves)
    assert tp.embouchure(moves, ctl.lip_hz.size) == (lab.LIP.width_m, lab.LIP.mu_hz)
    horn, net = lab.net_for()
    a = tp.simulate(horn, ctl, moves, net, nl=1.0)
    b = lips.simulate(horn, ctl, lab.LIP, net, nl=1.0)
    assert np.array_equal(a["mouthpiece"], b["mouthpiece"])
    low = [tp.LineNote(55, 0.05, 0.3)]
    moves = []
    ctl = tp.controls(low, tension.chart(), 0.4, tp.EXACT, 1, moves=moves)
    a = tp.simulate(horn, ctl, moves, net, nl=1.0)
    b = lips.simulate(horn, ctl, lab.lip_for(55), net, nl=1.0)
    assert np.array_equal(a["mouthpiece"], b["mouthpiece"])
    assert np.max(np.abs(a["mouthpiece"])) > 100.0  # it played
    # a study's lip variant keeps the note's width and mass law (trumpet_second.py)
    variant = replace(lab.LIP, contact_timed=0.0)
    a = tp.simulate(horn, ctl, moves, net, nl=1.0, lip=variant)
    b = lips.simulate(horn, ctl, replace(lab.lip_for(55), contact_timed=0.0), net, nl=1.0)
    assert np.array_equal(a["mouthpiece"], b["mouthpiece"])


def test_the_config_is_fitted_on_each_notes_embouchure():
    own = (lab.LIP.width_m, lab.LIP.mu_hz)
    for m, row in lab.config()["table"].items():
        emb = lab.embouchure_of(int(m))
        if emb == own:
            assert "embouchure" not in row, m
        else:
            assert tuple(row["embouchure"]) == emb, m
