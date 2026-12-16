"""The horn's player (tutti/brass/horn_player.py) and the lossy leak's wall
(tutti/brass/horn_leak.py; docs/brass/HORN_PLAN.md). No note is simulated and no bell solved."""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
import pytest

from tutti.brass import brass, horn_leak
from tutti.brass import horn_player as hp
from tutti.brass import trumpet_player as tp
from tutti.brass.brass import FS_SIM, hz
from tutti.brass.trumpet_player import LineNote


def _lip_ramps(line, habits, seed=1):
    """The ramps ``trumpet_player.controls`` writes on the lips' track, per call."""
    made = []

    class Rec(tp._Track):
        def __init__(self, n, value):
            super().__init__(n, value)
            self.calls = []
            made.append(self)

        def ramp(self, t_s, dur_s, target, shape="cos"):
            self.calls.append((t_s, dur_s))
            super().ramp(t_s, dur_s, target, shape)

    chart = brass.Chart(3, lambda m: (np.zeros(3), 1.1 * hz(m)), "test")
    old = tp._Track
    tp._Track = Rec
    try:
        tp.controls(line, chart, tp.seconds_of(line), habits, seed)
    finally:
        tp._Track = old
    return made[5].calls  # three pistons, the breath, the tongue, the lips


def _line():
    n = LineNote
    return [
        n(58, 0.10, 0.40), n(62, 0.50, 0.40, True), n(65, 0.90, 0.40, True), n(62, 1.30, 0.38),
        n(58, 1.70, 0.20, art="stacc"), n(60, 2.10, 0.40), n(62, 2.50, 0.40, art="ten"),
        n(65, 2.90, 0.40, art="leg"), n(62, 3.30, 0.40, art="acc"), n(58, 3.70, 0.50, True),
        n(65, 4.60, 0.40), n(63, 5.00, 0.08, True), n(65, 5.08, 0.08, True, art="tr"),
        n(60, 5.16, 0.60, True),
    ]  # fmt: skip


@pytest.mark.parametrize("habits", [
    hp.PLAIN, hp.Habits(), replace(hp.PLAIN, legato_ease=0.4, slur_lip_start_s=0.004),
    replace(hp.PLAIN, tongue_depth=0.8, legato_lead_s=0.01),
])  # fmt: skip
def test_the_glides_are_the_trumpet_players_lip_ramps(habits):
    """``glides`` rebuilds which notes the player's lips glide into; held here against the
    ramps the player itself writes (a tongued note's lips are set in 0.3 ms)."""
    line = tp.timed(_line(), habits, 1)
    hs = tp._note_habits(habits, line, 1)
    calls = _lip_ramps(_line(), habits)
    got = hp.glides(line, habits, hs)
    assert len(got) == len(line)
    k = 0
    for g in got:
        t, dur = calls[k]
        if g is None:
            assert dur == pytest.approx(3e-4)
            k += 2  # set under the note, then settled
            continue
        assert (t, dur) == pytest.approx(g[:2])
        k += 2 if g[2] == "slur" else 1  # a slur's lips then settle
        if g[2] == "slur":
            assert calls[k - 1] == pytest.approx((t + dur, habits.slur_settle_s))
    assert k == len(calls)
    assert sum(g is not None for g in got) >= 5


@pytest.fixture
def first_lip():
    """The horn's first lips (the trumpet's), which the slurs' rules were set with; the horn's
    own lips, the default, play practised slurs in their place."""
    old = hp.lab.LIP_NAME
    hp.lab.use_lip("trumpet")
    try:
        if not hp.lab.config_path().exists():
            pytest.skip("config/brass/horn.json is not written yet")
        yield
    finally:
        hp.lab.use_lip(old)


def test_the_lips_arrive_on_a_slur_up_where_the_note_has_room(first_lip):
    h = hp.PLAIN
    f3, a4, c5, d4, f4, e4 = 53, 70, 72, 62, 65, 64
    n = LineNote
    with hp.playing("normal") as f:
        # the 9th partial's note from the 8th: past what the partial below holds
        assert 30.0 < hp.reach_cents(h, f, f.partial(a4), n(c5, 0.0, 0.5)) <= 80.0
        # the flat 5th resonance's note, played near its slot's top: under it
        assert h.slur_reach_min_cents <= hp.reach_cents(h, f, f.partial(f3), n(d4, 0.0, 0.5)) < 0
        # by the valves alone, with room: at the note's own tension
        assert hp.reach_cents(h, f, f.partial(e4), n(f4, 0.0, 0.5)) == 0.0
    line = [n(f3, 0.1, 0.5), n(d4, 0.6, 0.5, True), n(f3, 1.1, 0.5, True), n(a4, 1.9, 0.5),
            n(c5, 2.4, 0.5, True)]  # fmt: skip
    own = hp.controls(line, "normal", habits=h)
    plain = hp.controls(line, "normal", habits=replace(h, slur_reach=False,
                                                       slur_overshoot_cents=0.0))  # fmt: skip
    cents = 1200 * np.log2(own.lip_hz / plain.lip_hz)
    t = np.arange(cents.size) / FS_SIM
    assert cents[(t > 0.6) & (t < 0.75)].min() < -10.0  # into D4: from under
    assert cents[(t > 2.4) & (t < 2.55)].max() > 30.0  # into C5: past it
    assert np.all(cents[(t < 0.59) | ((t > 0.8) & (t < 2.39)) | (t > 2.6)] == 0.0)


def test_the_lips_go_under_on_a_slur_down_across_partials_only(first_lip):
    h = hp.PLAIN
    assert hp.under_cents(h, 3) == h.slur_under_cents  # the partial below is a fifth away
    assert hp.under_cents(h, 12) == pytest.approx(0.5 * 1200 * math.log2(12 / 11))
    assert hp.under_cents(h, None) == h.slur_under_cents
    f3, a3, d4, f4, e4 = 53, 58, 62, 65, 64
    n = LineNote
    line = [n(f4, 0.1, 0.5), n(d4, 0.6, 0.5, True), n(a3, 1.1, 0.5, True),
            n(f3, 1.6, 0.5, True), n(f4, 2.4, 0.5), n(e4, 2.9, 0.5, True)]  # fmt: skip
    with_under = hp.controls(line, "normal", habits=h)
    without = hp.controls(line, "normal", habits=replace(h, slur_under_cents=0.0))
    cents = 1200 * np.log2(with_under.lip_hz / without.lip_hz)
    t = np.arange(cents.size) / FS_SIM
    for t0 in (0.6, 1.1, 1.6):  # down to another partial: under, then back
        sel = (t > t0) & (t < t0 + 0.2)
        assert cents[sel].min() == pytest.approx(-h.slur_under_cents, abs=1.0)
        assert abs(cents[np.searchsorted(t, t0 + 0.2)]) < 1e-9
    # up, and down a semitone on the same partial (the second valve): the lips as they were
    assert np.all(cents[(t < 0.59) | (t > 2.0)] == 0.0)
    assert np.array_equal(with_under.mouth_pa, without.mouth_pa)


def test_the_lips_random_part_stays_in_the_slot_and_off_a_slur_until_it_lands(first_lip):
    f3, d4, f4 = 53, 62, 65
    n = LineNote
    line = [n(f4, 0.1, 0.6), n(d4, 0.7, 0.6, True), n(f3, 1.3, 0.6, True), n(d4, 2.1, 0.6)]
    for seed in (1, 2, 3):
        h = replace(hp.Habits(), drift=0.0)  # the timing as written
        ctl = hp.controls(line, "normal", habits=h, seed=seed)
        lips_still = replace(h, lip_scatter_cents=1e-9, lip_wander_cents=0.0)
        still = hp.controls(line, "normal", habits=lips_still, seed=seed)
        free = hp.controls(line, "normal", habits=replace(h, lips_in_slot=False), seed=seed)
        off = 1200 * np.log2(ctl.lip_hz / still.lip_hz)
        t = np.arange(off.size) / FS_SIM
        assert np.abs(1200 * np.log2(free.lip_hz / still.lip_hz)).max() > 5.0  # there are draws
        with hp.playing("normal") as f:
            room = f.room(d4, f.over(d4, 0.5))
        # D4 has little room: the random part never takes the lips to its slot's top
        for t0 in (0.75, 2.12):
            assert (
                off[(t > t0) & (t < t0 + 0.5)].max() <= max(room - h.lip_draw_room_cents, 0) + 1e-6
            )
        # ... and a slurred note is at its own tension until it has landed
        for t0 in (0.7, 1.3):
            sel = (t > t0 + h.slur_s) & (t < t0 + h.slur_s + h.slur_draw_hold_s)
            assert np.abs(off[sel]).max() < 1e-6
    plain = hp.controls(line, "normal", habits=hp.PLAIN)
    assert np.array_equal(
        plain.lip_hz,
        hp.controls(line, "normal", habits=replace(hp.PLAIN, lips_in_slot=False)).lip_hz,
    )


@pytest.fixture
def horn_lip():
    """The horn's own lips for a test (their config and practised slurs), then the default."""
    old = hp.lab.LIP_NAME
    hp.lab.use_lip("horn")
    try:
        if not hp.lab.config_path().exists() or not hp.slurs_path().exists():
            pytest.skip("the horn's lip's config or practised slurs are not written yet")
        yield
    finally:
        hp.lab.use_lip(old)


def test_the_horns_lip_plays_practised_slurs_and_its_random_part_has_a_floor(horn_lip):
    """With the horn's own lips: a slur between practised partials arrives where the table
    says (and dips the breath by its ease), and the random part stays over the bottom of a
    note's slot (a tongued C5 at p lies 20-40 c of tension over the partial below)."""
    f4, a4, c5 = 65, 70, 72
    n = LineNote
    p = hp.DYNAMICS["p"]
    with hp.playing("normal") as f:
        got = hp.practised("normal", f.partial(f4), f.partial(a4), True, 0.5)
        own = float(f.lip_follow(a4, f.over(a4, 0.5))) * f.row(a4)["ratio"]
        floor = f.floor(c5, f.over(c5, p))
    assert got is not None and 0.0 <= got[0] <= 0.6
    assert math.isfinite(floor) and floor < 60.0
    # the slur F4 to B flat 4 (both open on the double horn, where D4 is fingered): the lips
    # arrive at the table's place, then settle on the note
    line = [n(f4, 0.1, 0.5), n(a4, 0.6, 0.5, True)]
    ctl = hp.controls(line, "normal", habits=hp.PLAIN)
    rules = hp.controls(line, "normal", habits=replace(hp.PLAIN, slur_practised=False))
    t = np.arange(ctl.lip_hz.size) / FS_SIM
    sel = (t > 0.6) & (t < 0.8)
    want = 1200 * math.log2(got[1] / own)
    # (the lips follow the breath, so through the dip they sit under the table's place: 25 c
    # of the 60 at this slur's ease of 0.6)
    assert 0.5 * want < (1200 * np.log2(ctl.lip_hz[sel] / (own * hz(a4)))).max() <= want + 2.0
    assert not np.array_equal(ctl.lip_hz, rules.lip_hz)
    assert ctl.mouth_pa[sel].min() < rules.mouth_pa[sel].min()  # the deeper dip of the breath
    # tongued soft notes: the draws never take the lips under the slot's floor
    line = [n(a4, 0.1, 0.8, vel=p), n(c5, 1.0, 0.8, vel=p), n(a4, 1.9, 0.8, vel=p)]
    low = np.inf
    for seed in range(1, 9):
        h = replace(hp.Habits(), drift=0.0)
        ctl = hp.controls(line, "normal", habits=h, seed=seed)
        lips_still = replace(h, lip_scatter_cents=1e-9, lip_wander_cents=0.0)
        still = hp.controls(line, "normal", habits=lips_still, seed=seed)
        free = hp.controls(line, "normal", habits=replace(h, lips_in_slot=False), seed=seed)
        t = np.arange(ctl.lip_hz.size) / FS_SIM
        sel = (t > 1.05) & (t < 1.75)
        off = 1200 * np.log2(ctl.lip_hz[sel] / still.lip_hz[sel])
        # (the floor is read at the breath as played, which wanders about the written p's)
        assert off.min() >= -max(floor - h.lip_draw_room_cents, 0.0) - 1.0
        low = min(low, float((1200 * np.log2(free.lip_hz[sel] / still.lip_hz[sel])).min()))
    assert low < -max(floor - 10.0, 0.0) - 5.0  # without the floor a draw goes under it


def test_the_trumpets_lip_on_the_horn_has_no_floor(first_lip):
    with hp.playing("normal") as f:
        assert f.floor(72, 1.0) == math.inf
    assert hp.practised("normal", 5, 6, True, 0.5) is None


def test_the_default_lips_are_the_horns_own():
    assert hp.lab.LIP_DEFAULT == "horn" and hp.lab.lip_tag("horn") == "_horn"
    assert hp.lab.lip_tag("trumpet") == ""  # the first lips' files have no lip in their names


def test_the_horns_dynamics_are_read_for_the_trumpets_player():
    if not hp.lab.config_path().exists():
        pytest.skip(f"{hp.lab.config_path().name} is not written yet")
    lab = tp.lab
    with hp.playing("normal") as f:
        assert tp.lab is f and f.follows()
        m = 65
        pp, mf, ff = (f.breath_pa(m, v) for v in (0.0, 0.5, 1.0))
        assert pp < mf < ff <= brass.BREATH_MAX_PA
        assert f.breath_floor_pa(m) <= pp
        assert f.level_dba(m, 0.0) < f.level_dba(m, 0.5) < f.level_dba(m, 1.0)
        # past ff the breath is bounded; a swell asks more than the note's level
        assert f.breath_pa(m, 1.0, 12.0) == f.breath_pa(m, 1.0, 30.0)
        assert f.breath_pa(m, 0.5, 3.0) > mf
        over = mf / (brass.BREATH_K_PA_HZ * hz(m))
        assert float(f.lip_follow(m, over)) == pytest.approx(1.0, abs=0.02)
        assert 0.0 < f.lip_slope(m, over) < 2.0
        valves, f_lip = f.chart().note(m)
        n_valves = 7 if hp.lab.geo_for("normal").f_loops_m else 3  # the double horn's
        assert valves.shape == (n_valves,) and 0.9 < f_lip / hz(m) < 1.4
        with pytest.raises(KeyError):
            f.row(20)
    assert tp.lab is lab


def test_the_leaks_wall_has_the_boundary_layers_admittance():
    y1, y4 = horn_leak.wall_admittance(1000.0), horn_leak.wall_admittance(4000.0)
    assert y1.real == pytest.approx(y1.imag) and y1.real > 0  # 45 degrees: a diffusion's
    assert abs(y4) == pytest.approx(2 * abs(y1), rel=1e-9)  # as the root of the frequency
    d_v = math.sqrt(2 * horn_leak.MU / (brass.RHO * 2 * math.pi * 1000.0))
    assert d_v == pytest.approx(0.069e-3, rel=0.03)  # air's viscous layer at 1 kHz
    # a slit of two such walls h apart loses k (d_v + (g - 1) d_t) / (2 h) nepers a metre
    gap = 1e-3
    alpha = brass.RHO * brass.C * y1.real * 2 / gap / 2
    d_t = d_v / math.sqrt(horn_leak.PRANDTL)
    k = 2 * math.pi * 1000.0 / brass.C
    assert alpha == pytest.approx(k * (d_v + 0.4 * d_t) / (2 * gap), rel=1e-9)


def test_the_double_horn_is_only_where_a_lip_asks_for_it(horn_lip, monkeypatch):
    from tutti.brass import horn

    assert hp.lab.geo_for("normal").f_loops_m == horn.F_LOOPS_M
    assert hp.lab.geo_for("out").f_loops_m is None
    assert hp.lab.notes_for("normal") == horn.F_LOW_NOTES + horn.NOTES
    assert hp.lab.notes_for("stopped") == horn.NOTES
    assert [horn.name_of(m) for m in horn.F_LOW_NOTES] == ["B1", "C2", "C#2", "D2", "D#2"]
    assert hp.lab.geo_for("stopped").f_loops_m == horn.F_LOOPS_M
    assert hp.lab.geo_for("stopped").slide_m == hp.lab.SLIDE_M["horn"]
    # a chart's B flat fingering on the double horn: the F side's valves up
    v = hp.lab.valves_for(horn.midi_of("F3"), None, 7)
    assert v.size == 7 and not v[3:].any()
    v = hp.lab.valves_for(62, {62: horn.f_side((1,))}, 7)
    assert list(v) == [1, 0, 0, 1, 1, 0, 0]
    monkeypatch.setattr(hp.lab, "LIP_NAME", "trumpet")
    assert hp.lab.geo_for("stopped").f_loops_m is None  # the first lip's stopped horn stays


def _tone(f_hz: float, levels_db: dict[int, float], seconds: float = 0.8) -> dict:
    """A held stretch as ``lab.measure`` reads it: harmonics of a pitch at set levels."""
    t = np.arange(int(seconds * FS_SIM)) / FS_SIM
    x = sum(10 ** (db / 20) * np.sin(2 * math.pi * k * f_hz * t) for k, db in levels_db.items())
    x = 2000.0 * x
    return {"mouthpiece": x, "radiated": 0.01 * x, "h": np.full(t.size, 1e-3),
            "swing": np.full(t.size, 1e-3)}  # fmt: skip


def test_a_note_under_e2_is_read_on_its_own_pitch():
    from tutti.brass import horn
    from tutti.brass import lip_soft as ls

    lab = hp.lab
    d2 = horn.midi_of("D2")
    f = hz(d2) * 2 ** (-12 / 1200)  # 12 c flat
    # the second harmonic stronger than the fundamental: still the note, 12 c flat
    out = _tone(f, {1: -8.0, 2: 0.0, 3: -6.0})
    assert ls.measure(out, d2, 0.1, bands=False)["cents"] == pytest.approx(1188.0, abs=2.0)
    r = lab.measure(out, d2, 0.1, bands=False)
    assert r["cents"] == pytest.approx(-12.0, abs=2.0)
    assert r["f1_db"] == pytest.approx(-8.0, abs=0.5)
    # the octave above with no more than a trace at the note: read where it sounds
    out = _tone(f, {1: -30.0, 2: 0.0, 4: -6.0})
    assert lab.measure(out, d2, 0.1, bands=False)["cents"] == pytest.approx(1188.0, abs=2.0)
    # the fifth above (the fingering's third resonance)
    out = _tone(1.5 * f, {1: 0.0, 2: -6.0})
    assert lab.measure(out, d2, 0.1, bands=False)["cents"] == pytest.approx(690.0, abs=3.0)
    # from E2 up it is lip_soft's measure itself
    e2 = horn.LOWEST
    out = _tone(hz(e2), {1: 0.0, 2: -3.0})
    assert lab.measure(out, e2, 0.1, bands=False) == ls.measure(out, e2, 0.1, bands=False)


def test_a_slur_between_fingerings_is_judged_on_the_new_tube(horn_lip):
    """On the double horn B flat 3 (open, the 4th resonance) to C4 (1-3, the 6th) is a whole
    tone: the lips come from that tube's 5th, and the practised 4-6 slur is not played."""
    n = LineNote
    a3, c4, d4, f3, f4, b4 = (n(m, 0.1, 0.5) for m in (58, 60, 62, 53, 65, 70))
    with hp.playing("normal") as f:
        if not f.row(60)["valves"] or f.partial(60) != 6:
            pytest.skip("the normal hand's chart has no fingered C4 on a 6th resonance")
        h = hp.PLAIN
        assert hp.slur_from(f, a3, c4, h) == (5, False)
        assert hp.slur_from(f, a3, c4, replace(h, slur_by_tube=False)) == (4, True)
        assert hp.slur_from(f, c4, d4, h) == (6, True)  # the same number: the valves alone
        assert hp.slur_from(f, f4, b4, h) == (6, True)  # one tube: the practised lip slur
        assert hp.slur_from(f, d4, f3, h)[1] is False  # down between tubes: by the rules
    line = [n(58, 0.1, 0.5, vel=0.5), n(60, 0.6, 0.5, True, 0.5)]
    new = hp.controls(line, "normal", habits=hp.PLAIN)
    old = hp.controls(line, "normal", habits=replace(hp.PLAIN, slur_by_tube=False))
    t = np.arange(new.lip_hz.size) / FS_SIM
    sel = (t > 0.6) & (t < 0.8)
    with hp.playing("normal") as f:
        over = f.over(60, 0.5)
        own = float(f.lip_follow(60, over)) * f.row(60)["ratio"] * hz(60)
        room = f.room(60, over)
    assert (1200 * np.log2(new.lip_hz[sel] / own)).max() < room
    assert (1200 * np.log2(old.lip_hz[sel] / own)).max() > room  # the leap's arrival: past it


def test_a_slur_by_the_valves_goes_under_and_the_table_fits_its_leap(horn_lip):
    """F sharp 3 (2-3, the 4th resonance) to F3 (open, the 3rd): the open horn has F3's own
    partial where F sharp 3 was, and the lips still go under the note. F2 (1-3, the 2nd) to F3
    is an octave: the practised row for the open horn's 2nd to 3rd, a fifth, is not played."""
    n = LineNote
    f2, fs3, f3 = (n(m, 0.1, 0.5, vel=0.5) for m in (41, 54, 53))
    with hp.playing("normal") as f:
        if (f.partial(54), f.partial(53), f.partial(41)) != (4, 3, 2) or not f.row(41)["valves"]:
            pytest.skip("the normal hand's chart is another than the rules were set on")
        h = hp.PLAIN
        assert hp.slur_from(f, fs3, f3, h) == (4, False)
        assert hp.slur_from(f, fs3, f3, replace(h, slur_down_under=False)) == (3, False)
        assert hp.slur_from(f, f2, f3, h) == (2, False)
        assert hp.slur_from(f, f2, f3, replace(h, slur_table_near_cents=math.inf)) == (2, True)
        own = float(f.lip_follow(53, f.over(53, 0.5))) * f.row(53)["ratio"] * hz(53)
    line = [n(54, 0.1, 0.5, vel=0.5), n(53, 0.6, 0.5, True, 0.5)]
    new = hp.controls(line, "normal", habits=hp.PLAIN)
    old = hp.controls(line, "normal", habits=replace(hp.PLAIN, slur_down_under=False))
    t = np.arange(new.lip_hz.size) / FS_SIM
    sel = (t > 0.6) & (t < 0.8)
    under = hp.under_cents(hp.PLAIN, 3)
    assert (1200 * np.log2(new.lip_hz[sel] / own)).min() == pytest.approx(-under, abs=2.0)
    assert (1200 * np.log2(old.lip_hz[sel] / own)).min() > -5.0


def test_the_random_part_stays_over_the_floor_at_the_breath_as_played(horn_lip):
    """A tongued B flat 4 at p: the bound at the slot's bottom is read at the breath as played
    and counts how far under the note's tension the lips already are."""
    m, vel = 70, hp.DYNAMICS["p"]
    note = LineNote(m, 0.1, 0.8, False, vel)
    n = int(1.0 * FS_SIM)
    with hp.playing("normal") as f:
        row = f.row(m)
        over = 0.94 * f.over(m, vel)  # the level drawn half a dB down
        pa = np.full(n, over * brass.BREATH_K_PA_HZ * hz(m))
        own = float(f.lip_follow(m, over)) * row["ratio"] * hz(m)
        floor = f.floor(m, over)
        still = np.full(n, own * 2 ** (-30 / 1200))  # the lips 30 c under, as at a tongued start
        lips = still * 2 ** (-400 / 1200)  # a draw far under (whatever share of it is taken)
        h = hp.Habits()
        gl = [None]
        got = hp.in_slot(lips, still, [note], h, f, gl, pa)
        written = hp.in_slot(lips, still, [note], h, f, gl)
    c = 1200 * np.log2(got[-1] / own)
    assert floor > h.lip_draw_room_cents + 30.0
    assert c == pytest.approx(-(floor - h.lip_draw_room_cents), abs=0.5)
    assert 1200 * np.log2(written[-1] / own) < c - 25.0  # the bound before: 30 c further down
