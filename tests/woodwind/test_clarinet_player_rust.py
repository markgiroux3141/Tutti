"""The clarinet's player in Rust (docs/woodwind/WINDS_RUST_PLAN.md WR3): ``tutti_engines.
winds_controls`` (crates/tutti-woodwind/src/player/) on the frozen player
(config/woodwind/clarinet/player.json) against ``clarinet_player.controls``, to the bit, on lines
that cover every mark, each kind of crossing, breath starts and tapers, a note's own sizes, PLAIN
and UNPRACTISED, several seeds; then the whole take, the Rust controls on the Rust engine against
the Python controls on ``clarinet.simulate``."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

pytest.importorskip("tutti_engines")

import tutti_engines  # noqa: E402

from tutti.woodwind import clarinet as cl  # noqa: E402
from tutti.woodwind import clarinet_player as cp  # noqa: E402
from tutti.woodwind import player_spec, spec  # noqa: E402


def w(name: str) -> int:
    return cl.midi_of(name) - cl.WRITTEN_SHIFT


def marks_line() -> list[cp.Note]:
    """Every mark once, tongued between (the attack inside ``clarinet.perform``), a taper last."""
    return [
        cp.Note(w("C4"), 0.30, 0.30),
        cp.Note(w("D4"), 0.60, 0.30, art="ten"),
        cp.Note(w("E4"), 0.90, 0.30, art="leg"),
        cp.Note(w("F4"), 1.20, 0.30, art="nonleg"),
        cp.Note(w("G4"), 1.50, 0.30, art="stacc"),
        cp.Note(w("A4"), 1.80, 0.30, art="stmo"),
        cp.Note(w("C5"), 2.10, 0.40, art="acc"),
        cp.Note(w("D5"), 2.50, 0.40, art="sfz"),
        cp.Note(w("E5"), 2.90, 0.50, vel=0.6, art="fp"),
        cp.Note(w("F4"), 3.40, 0.50, art="flz"),
        cp.Note(w("G4"), 3.90, 0.80, vel=0.4, art="tr"),
        cp.Note(w("A4"), 4.70, 0.60, vel=0.12, art="tr1 taper"),
    ]


def joins_line() -> list[cp.Note]:
    """Slurs up and down across the break, a leap down of 20 semitones (the tongue's brush), up
    and down between the clarion's vents, a trill between them, breath starts (one with a
    hairpin as its shape) and a taper."""
    return [
        cp.Note(w("G4"), 0.05, 0.25),
        cp.Note(w("C5"), 0.30, 0.25, slurred=True),
        cp.Note(w("E4"), 0.55, 0.25, slurred=True, vel=0.12),
        cp.Note(w("C6"), 0.85, 0.30, vel=0.4),
        cp.Note(w("E4"), 1.15, 0.30, slurred=True),
        cp.Note(w("B4"), 1.45, 0.30, slurred=True),
        cp.Note(w("A5"), 1.75, 0.30, slurred=True),
        cp.Note(w("C5"), 2.05, 0.30, slurred=True),
        cp.Note(w("F5"), 2.45, 0.70, art="tr"),
        cp.Note(
            w("D4"), 3.40, 0.80, vel=0.12, art="breath", shape=((0, 0.12), (0.5, 0.5), (1, 0.2))
        ),
        cp.Note(w("F4"), 4.40, 0.60, art="breath taper"),
    ]


def own_line() -> list[cp.Note]:
    """A note's own sizes: its length, its attack (the player's own attacks), its trill's rate,
    a clarion attack; a same-pitch slur (one key)."""
    return [
        cp.Note(w("E4"), 0.20, 0.40, own=(("length", 0.5),)),
        cp.Note(w("G4"), 0.60, 0.40, own=(("attack_over", 0.3), ("attack_fall_s", 0.04))),
        cp.Note(w("D5"), 1.00, 0.40, own=(("clarion_attack_over", 0.1),)),
        cp.Note(w("D5"), 1.40, 0.30, slurred=True, art="nonleg"),
        cp.Note(w("A4"), 1.80, 0.90, art="tr", own=(("trill_hz", 7.0),)),
        cp.Note(w("C4"), 2.80, 0.20, art="stacc", own=(("stacc", 0.4),)),
    ]


LINES = {"marks": marks_line, "joins": joins_line, "own": own_line}


def check(line, habits, seed: int) -> cp.Performance:
    ref = cp.controls(line, habits, seed)
    mouth, tongue, area, seconds, lip = player_spec.controls(
        "clarinet", line, habits, seed, lip=True
    )
    assert seconds == ref.seconds
    assert np.array_equal(mouth, ref.ctl.mouth_pa)
    assert np.array_equal(tongue, ref.ctl.tongue)
    assert np.array_equal(area, ref.ctl.hole_area_m2)
    assert (lip is None) == (ref.ctl.lip_pa is None)
    if lip is not None:
        assert np.array_equal(lip, ref.ctl.lip_pa)
    return ref


def test_the_frozen_player_is_fresh():
    assert not player_spec.stale("clarinet")


@pytest.mark.parametrize("name", list(LINES))
@pytest.mark.parametrize("seed", [1, 2, 7])
def test_the_line_is_clarinet_player_controls_to_the_bit(name, seed):
    check(LINES[name](), cp.PLAIN, seed)


@pytest.mark.parametrize("name", list(LINES))
@pytest.mark.parametrize("seed", [1, 5])
def test_the_lip_to_the_bit(name, seed):
    """``Habits.lip`` (the frozen practised lip, ``clarinet_player.lipped``): tongued and breath
    starts, slurs inside a register and across the break, shapes, a forte-piano, trills; a
    note's own share."""
    if not cp.LIP.exists():
        pytest.skip("the lip is not measured yet")
    ref = check(LINES[name](), cp.PLAIN, seed)
    assert ref.ctl.lip_pa is not None
    line = LINES[name]()
    line[1] = replace(line[1], own=(("lip", 0.5),))
    check(line, cp.PLAIN, seed)


def lip_soft_line() -> list[cp.Note]:
    """Under pp (the soft end's stretch): held clarion notes with a lipped settle, a slur across
    the break at pp, a hairpin down to pp, a short tongued note at pp."""
    return [
        cp.Note(w("C6"), 0.10, 1.00, vel=0.0),
        cp.Note(w("A5"), 1.10, 0.80, slurred=True, vel=0.0),
        cp.Note(w("E4"), 1.90, 0.80, slurred=True, vel=0.0),
        cp.Note(w("D5"), 2.70, 0.30, vel=0.0),
        cp.Note(w("B4"), 3.10, 1.20, vel=0.25, shape=((0, 0.25), (1, 0.0))),
        cp.Note(w("G5"), 4.40, 1.00, vel=0.0, art="breath"),
    ]


@pytest.mark.parametrize("seed", [1, 3])
def test_the_lip_under_pp_to_the_bit(seed):
    """The lipped settle (``lip_settle_table``): the breath's share and the lip by level."""
    if not cp.LIP.exists():
        pytest.skip("the lip is not measured yet")
    ref = check(lip_soft_line(), cp.PLAIN, seed)
    assert np.min(ref.ctl.mouth_pa[ref.ctl.mouth_pa > 0]) >= 0.0
    check(lip_soft_line(), replace(cp.PLAIN, lip=0.0), seed)  # the embouchure alone


@pytest.mark.parametrize("name", ["joins", "marks"])
def test_unpractised_to_the_bit(name):
    check(LINES[name](), cp.UNPRACTISED, 3)


def test_the_players_own_sizes_to_the_bit():
    """Habits with the attack's sizes set (the player's own attacks on every tongued note) and
    the crossing's sizes moved."""
    h = replace(
        cp.PLAIN,
        attack_over=0.25,
        clarion_attack_over=0.1,
        attack_hold_s=0.02,
        break_rule_s=0.03,
        vent_hand_s=0.01,
        leap_dab_semitones=5,
        break_tight=False,
    )
    check(joins_line(), h, 4)
    check(marks_line(), h, 4)


@pytest.mark.parametrize("name", list(LINES))
def test_the_evening_to_the_bit(name):
    """``Habits.even`` (the frozen evening's table): every velocity of the line evened, a
    shape's, a forte-piano's piano and an accent's base; a note's own degree."""
    if not cp.EVENING.exists():
        pytest.skip("the evening is not measured yet")
    line = LINES[name]()
    line[1] = replace(line[1], own=line[1].own + (("even", 0.5),))
    ref = check(line, replace(cp.PLAIN, even=1.0), 5)
    assert any(
        n.vel != m.vel for n, m in zip(ref.line, cp.written_out(line, cp.PLAIN), strict=True)
    )


def soft_line() -> list[cp.Note]:
    """The soft end's cases: long pp notes settled (tongued, after a rest and back to back),
    a short one kept at the law's pp, a slurred pp line across the break (arrivals at the
    settled breath), a swell from pp (a shape under 0), a forte-piano falling under pp, a
    breath start at pp and a taper, a p note (softer, not settled), a note's own depth."""
    return [
        cp.Note(w("E3"), 0.10, 0.80, vel=0.0),
        cp.Note(w("G3"), 0.95, 0.60, vel=0.0),
        cp.Note(w("C4"), 1.60, 0.20, vel=0.0),
        cp.Note(w("G4"), 1.85, 0.50, vel=0.0),
        cp.Note(w("C5"), 2.35, 0.50, slurred=True, vel=0.0),
        cp.Note(w("E5"), 2.85, 0.40, slurred=True, vel=0.05),
        cp.Note(w("A4"), 3.25, 0.40, slurred=True, vel=0.0),
        cp.Note(w("D4"), 3.80, 1.20, vel=0.0, shape=((0, 0.0), (0.5, 0.6), (1, 0.0))),
        cp.Note(w("F5"), 5.10, 0.80, vel=0.6, art="fp", own=(("fp_piano", 0.02),)),
        cp.Note(w("C4"), 6.10, 0.90, vel=0.0, art="breath taper"),
        cp.Note(w("G5"), 7.20, 0.70, vel=0.12),
        cp.Note(w("E4"), 8.00, 0.80, vel=0.0, own=(("soft_db", 3.0),)),
    ]


@pytest.mark.parametrize("seed", [1, 6])
def test_the_soft_end_to_the_bit(seed):
    """``Habits.soft_db`` (the frozen settle table): the soft end stretched, notes under the law's
    pp started at pp's breath and settled; evened and not."""
    if not cp.SETTLE.exists():
        pytest.skip("the soft end is not measured yet")
    ref = check(soft_line(), replace(cp.PLAIN, soft_db=8.0), seed)
    assert any(n.vel < 0 for n in ref.line)
    check(soft_line(), replace(cp.UNEVEN, soft_db=6.0, settle_s=0.3), seed)


def test_a_line_with_nothing_to_play_differently():
    """No marks, no crossing: the player is ``clarinet.perform`` (the Python test's case)."""
    line = [cp.Note(w(n), 0.3 + 0.3 * k, 0.3) for k, n in enumerate(["G4", "C5", "E5", "B4"])]
    line[2] = replace(line[2], slurred=True)
    check(line, cp.PLAIN, 3)


def test_an_unknown_mark_is_refused():
    with pytest.raises(ValueError, match="unknown mark"):
        player_spec.controls("clarinet", [cp.Note(w("C4"), 0.1, 0.3, art="bend")])


def test_a_lead_the_table_lacks_is_played_on_demand():
    """A breath start at a dynamic the table hasn't: the Rust player plays the note on the frozen
    instrument and measures it as ``breath_lead`` does; without the instrument it is refused."""
    line = [cp.Note(w("D4"), 0.40, 0.6, vel=0.17, art="breath")]
    key = f"{player_spec.lead_tag()}|0.250|{w('D4')}|0.17"
    import json

    assert key not in json.loads(player_spec.frozen_text("clarinet"))["player"]["leads"]
    with pytest.raises(ValueError, match="not frozen"):
        player_spec.controls("clarinet", line, leads=False)
    check(line, cp.PLAIN, 1)


def test_the_filters_are_scipys():
    from scipy import ndimage

    g = np.random.default_rng(5)
    x = np.abs(g.standard_normal(3000))
    for size in (1, 2, 7, 192, 401):
        m, u = tutti_engines.numpy_filters(x, size)
        assert np.array_equal(m, ndimage.maximum_filter1d(x, size)), size
        assert np.array_equal(u, ndimage.uniform_filter1d(x, size)), size


def test_the_take_end_to_end():
    """The Rust controls on the Rust engine = the Python controls on ``clarinet.simulate``."""
    line = joins_line()
    ref = cp.controls(line, seed=3)
    want = cl.simulate(cl.tune(verbose=False), ref.ctl)
    mouth, tongue, area, _s, lip = player_spec.controls("clarinet", line, seed=3, lip=True)
    assert lip is not None  # the practised lip, the rule since 2026-12-16
    got = spec.simulate("clarinet", cl.Controls(mouth, tongue, area, lip_pa=lip))
    for k in ("radiated", "mouthpiece", "reed"):
        assert np.array_equal(got[k], want[k]), k
    assert np.max(np.abs(got["radiated"])) > 0.01
