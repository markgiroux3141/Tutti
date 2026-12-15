"""SR6: the player in Rust (``tutti.strings.player_spec.perform``, the crate's ``player``) against
Python's (``<instrument>.perform_plan``, the violin's ``violin.perform``), sample for sample: every
control, the strikes and the plan, on phrases that walk ``perform``'s branches (legato and
crossings with a swell, the articulations, chords, the plucked and struck notes, harmonics and the
harmonic glissando, trills, slides and a planned fingering, per-note vibrato, col legno tratto, the
release studies, the bass's extension; SR7's separate strokes: spiccato, ricochet, the bowed
tremolo, with their study switches and the stick's and hair's modes; what moves inside a note: the
shapes of the vibrato's depth and rate, the bow's place and pressure, the tremolo's rate) for the
four instruments; and the frozen profile against the live one (docs/strings/STRINGS_RUST_PLAN.md,
SR6-SR7)."""

from __future__ import annotations

import json
from contextlib import nullcontext

import numpy as np
import pytest

from tutti.strings import player_spec as ps
from tutti.strings.violin import player
from tutti.woodwind.air import Event

INSTRUMENTS = ps.INSTRUMENTS

FIELDS = ("bow_v_m_s", "bow_force_n", "bow_x_m", "finger_string", "finger_x_m", "finger_press",
          "noise", "rosin", "pluck_string", "pluck_x_m", "pluck_y_m", "pluck_press",
          "pluck_release_n", "pluck_angle", "bow_contact")  # fmt: skip


def _notes(seq) -> list[Event]:
    """(onset, end, midi, vel) -> key events."""
    ev = []
    for t0, t1, m, v in seq:
        ev += [Event(t0, m, True, v), Event(t1, m, False, v)]
    return ev


def _open(name: str) -> tuple[int, ...]:
    return tuple(ps.build(name)["constants"]["OPEN_MIDI"])


def _table(name: str) -> dict[int, int]:
    return dict(ps.build(name)["hand"]["finger_table"])


def legato(name):
    om = _open(name)
    seq = [
        (0.10, 0.46, om[1] + 2, 0.5),
        (0.45, 0.81, om[1] + 4, 0.55),
        (0.80, 1.16, om[2] + 1, 0.6),
        (1.15, 1.60, om[2] + 5, 0.75),
        (1.70, 2.40, om[1] + 7, 0.45),
        (1.95, 2.25, om[1] + 9, 0.5),
        (2.50, 3.00, om[3] + 2, 0.3),
        (2.99, 3.40, om[0] + 5, 0.85),
    ]
    sec = 3.8
    t = np.arange(int(round(sec * 96000))) / 96000
    dyn = np.where(t < 3.0, 0.35 + 0.4 * np.sin(np.pi * t / 3.0), 0.0)
    kw = dict(
        strokes=[(0.1, 0.8), (0.8, 1.6), (1.7, 2.45), (2.5, 3.0), (2.99, 3.4)],
        bow_dirs=[(0.1, 1), (0.8, 1), (2.5, -1)],
    )
    return _notes(seq), sec, kw, dyn


def articulations(name):
    om = _open(name)
    sul = ps.build(name)["constants"]["STRING_NAMES"][1]
    kinds = ["staccato", "martele", "accent", "ponticello", "tasto", "flautando", f"sul_{sul}"]
    seq, arts = [], []
    t = 0.1
    for k, kind in enumerate(kinds):
        m = om[1] + 2 + k if kind != f"sul_{sul}" else om[2] + 4
        seq.append((t, t + 0.3, m, 0.4 + 0.07 * k))
        arts.append((t, t + 0.3, kind))
        t += 0.35
    # a portato: two dotted notes under one stroke, then a dotted note slurred on
    t0 = t
    for k in range(3):
        seq.append((t, t + 0.26, om[2] + 2 + k, 0.55))
        arts.append((t, t + 0.25, "staccato"))
        t += 0.25
    kw = dict(articulations=arts, strokes=[(0.1 + 0.35 * j, 0.4 + 0.35 * j) for j in range(7)]
              + [(t0, t0 + 0.5), (t0 + 0.5, t)])  # fmt: skip
    return _notes(seq), t + 0.4, kw, None


def chords(name):
    om = _open(name)
    tab = _table(name)
    f1 = min(d for d in tab if d > 0)
    pair = (om[0] + 7, om[1] + 4)
    triple = (om[0] + f1 + 1, om[1] + f1 + 1, om[2] + f1 + 2)
    seq = [(0.2, 0.7, m, 0.6) for m in pair]
    seq += [(0.7, 1.3, m, 0.7) for m in triple]
    seq += [(1.3, 1.8, om[2] + 3, 0.5), (1.8, 2.3, om[1], 0.5), (2.3, 2.8, om[3] + 2, 0.5)]
    kw = dict(chords=[(0.2, 0.7, tuple(sorted(pair))), (0.7, 1.3, tuple(sorted(triple)))])
    return _notes(seq), 3.2, kw, None


def plucked(name):
    om = _open(name)
    seq = [
        (0.10, 0.38, om[1] + 2, 0.5),
        (0.40, 0.80, om[1] + 4, 0.6),
        (0.90, 1.15, om[1] + 7, 0.6),
        (1.30, 1.50, om[2], 0.5),
        (1.55, 1.75, om[2] + 2, 0.6),
        (1.90, 2.10, om[1] + 3, 0.4),
        (2.15, 2.35, om[2] + 1, 0.8),
        (2.50, 2.70, om[2] + 2, 0.5),
        (2.75, 2.95, om[3] + 1, 0.8),
        (3.10, 3.50, om[1] + 5, 0.6),
    ]
    kw = dict(
        pizz=[(0.0, 1.2)],
        tremolo=[(0.4, 0.8, None)],
        slides=[0.9],
        gliss=[(0.9, 3.0)],
        lh_pizz=[(1.2, 1.8)],
        battuto=[(1.8, 2.4)],
        snap=[(2.4, 3.0)],
    )
    return _notes(seq), 3.9, kw, None


def harmonics(name):
    om = _open(name)
    seq = [
        (0.1, 0.6, om[2] + 12, 0.5),
        (0.7, 1.2, om[3] + 19, 0.6),
        (1.3, 1.8, om[1] + 29, 0.6),
        (1.9, 3.0, om[0] + 12, 0.5),
        (3.1, 3.5, om[1] + 3, 0.5),
    ]
    kw = dict(
        articulations=[(0.1, 0.6, "harmonic"), (0.7, 1.2, "harmonic"), (1.3, 1.8, "artificial")],
        hgliss=[(1.9, 3.0, om[0] + 12, om[0] + 19)],
    )
    return _notes(seq), 3.9, kw, None


def trills(name):
    om = _open(name)
    tab = _table(name)
    fb = tab[3]
    a = player.Place(1, 1, 2, 1)
    b = player.Place(1, fb, 9, 6)
    seq = [
        (0.10, 0.90, om[2] + 2, 0.6),
        (1.00, 1.80, om[2] + 4, 0.5),
        (1.90, 2.61, om[1] + 2, 0.6),
        (2.60, 3.40, om[1] + 9, 0.6),
        (3.50, 3.90, om[0] + 5, 0.5),
    ]
    kw = dict(
        trills=[(0.1, 0.9, om[2] + 4, None), (1.0, 1.8, om[2] + 5, 12.0, "upper")],
        fingering=[(1.9, om[1] + 2, a), (2.6, om[1] + 9, b)],
        slides=[2.6],
        gliss=[(2.6, 7.0)],
    )
    return _notes(seq), 4.3, kw, None


def vibrato(name):
    om = _open(name)
    seq = [
        (0.10, 0.90, om[2] + 5, 0.6),
        (0.95, 1.60, om[2] + 9, 0.5),
        (1.70, 2.30, om[1] + 7, 0.4),
        (2.40, 3.00, om[1] + 9, 0.6),
    ]
    kw = dict(
        position=3,
        vibrato_notes=[(0.1, 6.0, 25.0, 0.1, 0.9), (0.95, 5.5, 18.0, 0.1), (1.7, 6.4, 30.0, 0.05)],
        tratto=[(2.4, 3.0)],
        strokes=[(0.1, 1.6), (1.7, 2.3), (2.4, 3.0)],
    )
    return _notes(seq), 3.4, kw, None


def crossings(name):
    om = _open(name)
    seq = [(0.1 + 0.125 * k, 0.1 + 0.125 * (k + 1) + 0.005, m, 0.6)
           for k, m in enumerate([om[3], om[2] + 2, om[1] + 4] * 4)]  # fmt: skip
    seq.append((1.8, 2.2, om[0], 0.5))
    seq.append((2.3, 2.7, om[2], 0.5))
    seq.append((2.8, 3.2, om[1] + 2, 0.5))
    kw = dict(strokes=[(0.1, 0.6), (0.6, 1.1), (1.1, 1.6), (1.8, 2.2), (2.3, 2.7), (2.8, 3.2)])
    return _notes(seq), 3.6, kw, None


def strokes(name):
    """The separate strokes (SR7): spiccato (two notes turning, two under one slur: a flying
    staccato), two ricochet groups (each one stroke), bowed tremolos (unmeasured, then at a
    given rate, slurred on), an ordinary note after."""
    om = _open(name)
    seq, arts = [], []
    for k in range(4):
        t = 0.1 + 0.12 * k
        seq.append((t, t + 0.12, om[2] + 2 * k, 0.5 + 0.1 * (k % 2)))
        arts.append((t, t + 0.12, "spiccato"))
    for k in range(4):
        t = 0.8 + 0.1 * k
        seq.append((t, t + 0.1, om[2] + 4 - k, 0.6))
        arts.append((t, t + 0.1, "ricochet"))
    for k in range(3):
        t = 1.3 + 0.1 * k
        seq.append((t, t + 0.1, om[1] + 5 + k, 0.5))
        arts.append((t, t + 0.1, "ricochet"))
    seq += [(1.8, 2.4, om[1] + 4, 0.5), (2.4, 2.9, om[2] + 1, 0.7), (3.0, 3.4, om[2] + 3, 0.5)]
    kw = dict(
        articulations=arts,
        strokes=[(0.1, 0.22), (0.22, 0.34), (0.34, 0.58), (0.8, 1.2), (1.3, 1.6), (1.8, 2.4),
                 (2.4, 2.9), (3.0, 3.4)],
        tremolo=[(1.8, 2.4, None), (2.4, 2.9, 9.0)],
    )  # fmt: skip
    return _notes(seq), 3.8, kw, None


def extension(name):
    om = _open(name)
    seq = [(0.1, 0.6, om[0] - 4, 0.6), (0.7, 1.2, om[0] - 2, 0.6), (1.3, 1.8, om[0], 0.6),
           (1.9, 2.4, om[0] + 3, 0.6), (2.5, 3.0, om[0] - 1, 0.6)]  # fmt: skip
    return _notes(seq), 3.4, {}, None


def shaped(name, hand=False):
    """What moves inside a note (``perform``'s shapes): the vibrato still then grown in with its
    rate falling; a joined note twice the hand's and dying, the bow going to the bridge; an open
    string with a shape (it stays still); a note from rest sul tasto and pressed; a slide up the
    string (the hand still through it) flautando, its vibrato stepping down; a tremolo that speeds
    up, a measured one that slows; a last note with no shape. ``hand``: with a vibrato per note
    (``vibrato_notes``) under the shapes."""
    om = _open(name)
    tab = _table(name)
    a = player.Place(1, 1, 2, 1)
    b = player.Place(1, tab[3], 9, 6)
    seq = [
        (0.10, 0.90, om[2] + 5, 0.6),
        (0.90, 1.60, om[2] + 9, 0.5),
        (1.60, 2.30, om[2], 0.5),
        (2.40, 3.11, om[1] + 2, 0.6),
        (3.10, 3.90, om[1] + 9, 0.6),
        (4.00, 4.60, om[1] + 4, 0.5),
        (4.60, 5.20, om[2] + 1, 0.7),
        (5.30, 5.80, om[1] + 5, 0.5),
    ]
    sec = 6.2
    t = np.arange(int(round(sec * 96000))) / 96000
    dyn = np.where(t < 3.9, 0.4 + 0.3 * np.sin(np.pi * t / 3.9), 0.0)
    kw = dict(
        strokes=[(0.1, 1.6), (1.6, 2.3), (2.4, 3.9), (4.0, 4.6), (4.6, 5.2), (5.3, 5.8)],
        fingering=[(2.4, om[1] + 2, a), (3.1, om[1] + 9, b)],
        slides=[3.1],
        tremolo=[(4.0, 4.6, None), (4.6, 5.2, 9.0)],
        vibrato_shapes=[
            (0.1, 0.9, [(0.3, 0.0), (0.7, 1.0)]),
            (0.9, 1.6, [(0.0, 2.0), (1.0, 0.0)]),
            (1.6, 2.3, [(0.0, 1.5)]),
            (3.1, 3.9, [(0.0, 1.0), (0.5, 1.0), (0.5, 0.2)]),
        ],
        vibrato_rate_shapes=[(0.1, 0.9, [(0.0, 1.3), (1.0, 0.8)]), (3.1, 3.9, [(0.5, 0.7)])],
        bow_place_shapes=[
            (0.9, 1.6, [(0.2, 0.0), (0.9, -1.0)]),
            (2.4, 3.1, [(0.0, 1.0), (1.0, 0.4)]),
        ],
        bow_press_shapes=[(2.4, 3.1, [(0.0, 0.0), (0.6, 1.0)]), (3.1, 3.9, [(0.0, -1.0)])],
        tremolo_rate_shapes=[
            (4.0, 4.6, [(0.0, 0.5), (1.0, 1.2)]),
            (4.6, 5.2, [(0.0, 1.0), (1.0, 0.4)]),
        ],
    )
    if hand:
        kw["vibrato_notes"] = [(t0, 5.6 + 0.1 * k, 20.0 + k, 0.1, t1)
                               for k, (t0, t1, _m, _v) in enumerate(seq)]  # fmt: skip
        dyn = None
    return _notes(seq), sec, kw, dyn


def shaped_hand(name):
    return shaped(name, hand=True)


# a factor per note on its start (``perform(gestures=)``), slower and faster in turn
GESTURE_FACTORS = (0.5, 2.0, 1.4, 0.7, 3.0, 0.3)


def _gestures(phrase):
    """``phrase`` with every note's start given a factor (GESTURE_FACTORS in turn)."""

    def make(name):
        ev, sec, kw, dyn = phrase(name)
        onsets = sorted({e.t_s for e in ev if e.on})
        x = [GESTURE_FACTORS[k % len(GESTURE_FACTORS)] for k in range(len(onsets))]
        return ev, sec, {**kw, "gestures": list(zip(onsets, x, strict=True))}, dyn

    return make


# a factor per note on its fingers' landing time (``perform(landings=)``): faster, slower,
# at the longest landing and past it
LANDING_FACTORS = (0.5, 4.0, 12.5, 1.0, 30.0, 2.0)


def _landings(phrase):
    """``phrase`` with every note's landing given a factor (LANDING_FACTORS in turn)."""

    def make(name):
        ev, sec, kw, dyn = phrase(name)
        onsets = sorted({e.t_s for e in ev if e.on})
        x = [LANDING_FACTORS[k % len(LANDING_FACTORS)] for k in range(len(onsets))]
        return ev, sec, {**kw, "landings": list(zip(onsets, x, strict=True))}, dyn

    return make


def ends(name, dynamic=False):
    """Notes on the steps past the map's ends (``DYNAMICS_SOFT`` / ``DYNAMICS_LOUD``), under them
    and between them: from rest on every string, then a slur and a bow change on the soft steps;
    ``dynamic``: the score's dynamic passing through both ends inside the notes."""
    om = _open(name)
    seq, t = [], 0.1
    for k, v in enumerate((0.03, 0.05, 0.08, 0.12, 0.16, 0.92, 0.95, 1.0)):
        seq.append((t, t + 0.4, om[k % 4] + 2 + k % 5, v))
        t += 0.5
    t0 = t
    seq += [
        (t0, t0 + 0.36, om[1] + 2, 0.1),
        (t0 + 0.35, t0 + 0.71, om[1] + 4, 0.14),
        (t0 + 0.7, t0 + 1.1, om[1] + 5, 0.07),
    ]
    sec = t0 + 1.5
    dyn = None
    if dynamic:
        tt = np.arange(int(round(sec * 96000))) / 96000
        dyn = np.where(tt < t0 + 1.1, 0.52 + 0.48 * np.sin(2 * np.pi * tt / 1.7), 0.0)
    return _notes(seq), sec, dict(strokes=[(t0, t0 + 0.7), (t0 + 0.7, t0 + 1.1)]), dyn


def ends_dynamic(name):
    return ends(name, dynamic=True)


# a note's own weight at its start from rest (``perform(starts=)``), with its attack_x
START_FACTORS = (2.0, 0.5, 1.0, 3.5, 1.4)


def _starts(phrase):
    """``phrase`` with every note's start given a weight (START_FACTORS in turn) and a factor on
    its acceleration (GESTURE_FACTORS)."""

    def make(name):
        ev, sec, kw, dyn = phrase(name)
        onsets = sorted({e.t_s for e in ev if e.on})
        x = [START_FACTORS[k % len(START_FACTORS)] for k in range(len(onsets))]
        g = [GESTURE_FACTORS[k % len(GESTURE_FACTORS)] for k in range(len(onsets))]
        kw = {**kw, "starts": list(zip(onsets, x, strict=True))}
        return ev, sec, {**kw, "gestures": list(zip(onsets, g, strict=True))}, dyn

    return make


PHRASES = {
    "ends": ends,
    "ends_dynamic": ends_dynamic,
    "ends_starts": _starts(ends),
    "legato_starts": _starts(legato),
    "articulations_starts": _starts(articulations),
    "legato": legato,
    "articulations": articulations,
    "chords": chords,
    "plucked": plucked,
    "harmonics": harmonics,
    "trills": trills,
    "vibrato": vibrato,
    "crossings": crossings,
    "strokes": strokes,
    "shaped": shaped,
    "shaped_hand": shaped_hand,
    "legato_gestures": _gestures(legato),
    "articulations_gestures": _gestures(articulations),
    "chords_gestures": _gestures(chords),
    "legato_landings": _landings(legato),
    "articulations_landings": _landings(articulations),
    "trills_landings": _landings(trills),
    "plucked_landings": _landings(plucked),
}


def python_take(name, ev, sec, dynamic=None, **kw):
    """Python's route: ``<instrument>.perform_plan`` (the violin: ``violin.perform``'s call)."""
    m = ps.instrument_module(name)
    if dynamic is not None:
        kw["dynamic"] = dynamic
    if name == "violin":
        kw.setdefault("tensions_n", tuple(m.tensions_n()))
        kw.setdefault("pad_k_n_m", m.PLUCK.k_n_m)
        kw.setdefault("natural", True)
        kw.setdefault("vibrato", True)
        return player.perform(ev, sec, (m.LENGTH_M,) * 4, **kw)
    saved, m.PLAYER = m.PLAYER, "python"
    try:
        return m.perform_plan(ev, sec, **kw)
    finally:
        m.PLAYER = saved


def assert_same(a, b, plan_a, plan_b) -> None:
    for f in FIELDS:
        x, y = getattr(a, f), getattr(b, f)
        assert (x is None) == (y is None), f"{f}: {type(x)} vs {type(y)}"
        if x is None:
            continue
        x, y = np.asarray(x), np.asarray(y)
        assert x.shape == y.shape, f"{f}: {x.shape} vs {y.shape}"
        same = x == y
        if x.dtype.kind == "f":
            same |= np.isnan(x) & np.isnan(y)
        if not same.all():
            i = np.flatnonzero(~same.reshape(-1))[0]
            raise AssertionError(
                f"{f}: {(~same).sum()} differ, first {np.unravel_index(i, x.shape)}: "
                f"{x.reshape(-1)[i]!r} vs {y.reshape(-1)[i]!r}"
            )
    assert list(a.strikes or []) == list(b.strikes or [])
    assert a.state_scale == b.state_scale
    assert [tuple(q) for q in plan_a.notes] == [tuple(q) for q in plan_b.notes]
    assert [(t, list(ps_)) for t, ps_ in plan_a.chords] == plan_b.chords
    assert dict(plan_a.slides) == plan_b.slides
    assert list(plan_a.bounces) == list(plan_b.bounces)


def run(name, phrase, seed=1, **extra):
    ev, sec, kw, dyn = PHRASES[phrase](name) if isinstance(phrase, str) else phrase(name)
    kw = {**kw, **extra, "seed": seed}
    a, pa = python_take(name, ev, sec, dynamic=dyn, **kw)
    b, pb = ps.perform(name, ev, sec, dynamic=dyn, **kw)
    assert_same(a, b, pa, pb)
    return b, pb


@pytest.mark.parametrize("name", INSTRUMENTS)
@pytest.mark.parametrize("phrase", sorted(PHRASES))
def test_phrase_bit_for_bit(name, phrase):
    run(name, phrase, seed=1)


@pytest.mark.parametrize("name", INSTRUMENTS)
def test_seeds_and_switches(name):
    """Other seeds, the ideal player (no timing draws), the bare player and a caller's force."""
    run(name, "legato", seed=5)
    run(name, "plucked", seed=9)
    run(name, "legato", seed=2, ideal=True, natural=False, vibrato=False)
    run(name, "chords", seed=3, force_scale=(1.3, 1.1, 1.0, 0.9))


@pytest.mark.parametrize("name", INSTRUMENTS)
def test_release_studies(name, monkeypatch):
    """The bow released while it moves (``RELEASE_*``), the hand's damping, the détaché's
    release, the left hand on the open strings (``DAMP_OPEN``), the bite attack, the slurred
    crossing's force and speed, the portato's attack, the louré's slowing and the turn from rest."""
    monkeypatch.setattr(player, "RELEASE_S", 0.06)
    monkeypatch.setattr(player, "RELEASE_SPEED", 0.8)
    monkeypatch.setattr(player, "DETACHE_SHARE", 0.7)
    monkeypatch.setattr(player, "RELEASE_DAMP", "hand")
    run(name, "articulations", seed=4)
    run(name, "crossings", seed=4)
    monkeypatch.setattr(player, "RELEASE_DAMP", "finger")
    monkeypatch.setattr(player, "RELEASE_DAMP_S", 0.05)
    run(name, "legato", seed=4)
    monkeypatch.setattr(player, "RELEASE_S", None)
    monkeypatch.setattr(player, "DAMP_OPEN", 0.3)
    monkeypatch.setattr(player, "ATTACK", "bite")
    monkeypatch.setattr(player, "BITE", 1.4)
    monkeypatch.setattr(player, "PORTATO_ATTACK", True)
    monkeypatch.setattr(player, "LOURE_LAST_SLOWS", True)
    monkeypatch.setattr(player, "REST_TURN_ATTACK", True)
    monkeypatch.setattr(player, "CROSS_FORCE", 1.2)
    run(name, "crossings", seed=6)
    run(name, "chords", seed=6)
    run(name, "articulations", seed=6)


def test_bass_extension():
    """The C extension's notes (the gate and keys as finger columns, ``bass.gate``)."""
    ctl, plan = run("bass", extension)
    assert any(q.offset < 0 for _t, _m, q, _l in plan.notes)
    assert ctl.finger_string.shape[1] > player.N_FINGERS + 1


@pytest.mark.parametrize("name", INSTRUMENTS)
def test_stroke_studies(name, monkeypatch):
    """The strokes' study switches: the stick's and hair's modes, the hairs landing one by one,
    spiccato's landing scaled and its distance, the tremolo's place, its turns and its law, a
    fixed spiccato place, the rigid bow (no hair mass)."""
    monkeypatch.setattr(player, "STICK_NOISE", 0.05)
    monkeypatch.setattr(player, "HAIR_NOISE", 0.02)
    monkeypatch.setattr(player, "SPICC_ROLL", 0.5)
    monkeypatch.setattr(player, "SPICC_LAND_SCALE", 0.5)
    monkeypatch.setattr(player, "SPICC_BETA", 1.3)
    monkeypatch.setattr(player, "TREMOLO_BETA", 1.4)
    monkeypatch.setattr(player, "TREMOLO_TURN_DIP", True)
    monkeypatch.setattr(player, "TREMOLO_LAW", "accel")
    run(name, "strokes", seed=7)
    monkeypatch.setattr(player, "SPICC_HAIR_M", 0.3)
    monkeypatch.setattr(player, "BOUNCE_SLOPE", 1.0)
    run(name, "strokes", seed=8)
    # a shaped tremolo under the acceleration's law, its turns dipped
    run(name, "shaped", seed=7)


def _held(name, **kw):
    """Two joined notes on the second string (a whole step, then a fourth above the open
    string), an open string after a rest, a stopped note after another: (controls, the samples'
    times)."""
    om = _open(name)
    ev = _notes([(0.1, 0.91, om[1] + 2, 0.6), (0.9, 1.7, om[1] + 5, 0.6), (1.9, 2.6, om[1], 0.6),
                 (2.8, 3.5, om[1] + 4, 0.6)])  # fmt: skip
    ctl, _plan = ps.perform(name, ev, 3.9, seed=2, strokes=[(0.1, 1.7), (1.9, 2.6), (2.8, 3.5)],
                            **kw)  # fmt: skip
    return ctl, np.arange(len(ctl.bow_v_m_s)) / player.FS_SIM


@pytest.mark.parametrize("name", INSTRUMENTS)
def test_shapes_say_what_they_mean(name):
    """A shape at the note's own value is the take without it (the bow's place and pressure at
    0, the vibrato's rate at 1); the vibrato's depth is the hand's envelope where the note has a
    shape: at 0 the fingers are the still take's, at 2 they swing twice a shape of 1's, and a
    shape of 1 rolls from the landing (the hand's own starts at ``VIBRATO_START``); an open
    string stays still; the bow's place and pressure move only their notes and the join after."""
    base, t = _held(name)
    span = [(0.1, 0.9), (0.9, 1.7), (1.9, 2.6), (2.8, 3.5)]
    for key, x in (("bow_place_shapes", 0.0), ("bow_press_shapes", 0.0),
                   ("vibrato_rate_shapes", 1.0)):  # fmt: skip
        same, _ = _held(name, **{key: [(a, b, [(0.0, x)]) for a, b in span]})
        for f in FIELDS:
            assert np.array_equal(getattr(same, f), getattr(base, f)), (key, f)
    still, _ = _held(name, vibrato=False)
    assert not np.array_equal(base.finger_x_m, still.finger_x_m)
    none, _ = _held(name, vibrato_shapes=[(a, b, [(0.0, 0.0)]) for a, b in span])
    assert np.array_equal(none.finger_x_m, still.finger_x_m)
    one, _ = _held(name, vibrato_shapes=[(a, b, [(0.0, 1.0)]) for a, b in span])
    two, _ = _held(name, vibrato_shapes=[(a, b, [(0.0, 2.0)]) for a, b in span])
    swing1 = one.finger_x_m - still.finger_x_m
    swing2 = two.finger_x_m - still.finger_x_m
    assert np.abs(swing1).max() > 0
    assert np.allclose(swing2, 2 * swing1, rtol=0, atol=1e-15)
    # from the landing on: wider than the hand's own onset in the first note's first 50 ms
    w = (t > 0.12) & (t < 0.15)
    own = base.finger_x_m - still.finger_x_m
    assert np.abs(swing1[w]).max() > 2 * np.abs(own[w]).max()
    # the open string: nothing rolls while it sounds, whatever its shape says
    w = (t > 2.0) & (t < 2.55)
    assert np.array_equal(two.finger_x_m[w], still.finger_x_m[w])
    # the bow's place: toward the bridge inside the second note, back by the fourth
    pont, _ = _held(name, bow_place_shapes=[(0.9, 1.7, [(0.0, 0.0), (0.8, -1.0)])])
    c = ps.build(name)["constants"]
    i = int(1.65 * player.FS_SIM)
    assert abs(pont.bow_x_m[i] - base.bow_x_m[i]) > 1e-3
    assert pont.bow_x_m[i] < base.bow_x_m[i]
    # (the lean by dynamic of the viola, the cello and the bass reads the force after it, so
    # only the violin's is the mark's ratio exactly)
    at_bridge = pont.bow_force_n[i].sum() / base.bow_force_n[i].sum()
    assert np.isclose(at_bridge, c["PONT_FORCE"], rtol=1e-9 if name == "violin" else 0.25)
    for f in ("bow_x_m", "bow_force_n", "bow_v_m_s"):
        w = (t < 0.9) | (t > 2.8)
        assert np.array_equal(getattr(pont, f)[w], getattr(base, f)[w]), f
    # the pressure: pressed is the flautando's ratio the other way
    press, _ = _held(name, bow_press_shapes=[(0.9, 1.7, [(0.0, 0.0), (0.8, 1.0)])])
    harder = press.bow_force_n[i].sum() / base.bow_force_n[i].sum()
    assert 0.99 / c["FLAUT_FORCE"] < harder < 1.5 / c["FLAUT_FORCE"]
    if name == "violin":
        assert np.isclose(harder, 1 / c["FLAUT_FORCE"])
    assert np.isclose(press.bow_v_m_s[i], base.bow_v_m_s[i] / c["FLAUT_SPEED"])
    assert np.array_equal(press.bow_x_m, base.bow_x_m)


def test_a_shaped_tremolo_follows_its_rate():
    """A tremolo whose rate doubles through its note turns faster at its end, a whole odd number
    of strokes over the note as an unshaped one."""
    ev = _notes([(0.1, 2.1, 69, 0.5)])

    def turns(**kw):
        ctl, _ = ps.perform("violin", ev, 2.5, seed=1, tremolo=[(0.1, 2.1, 8.0)], **kw)
        v = np.asarray(ctl.bow_v_m_s)[int(0.12 * player.FS_SIM) : int(2.09 * player.FS_SIM)]
        return np.flatnonzero(np.diff(np.sign(v)) != 0) / player.FS_SIM

    flat = turns()
    grown = turns(tremolo_rate_shapes=[(0.1, 2.1, [(0.0, 0.6), (1.0, 1.2)])])
    assert len(flat) % 2 == 0 and len(grown) % 2 == 0  # an odd number of strokes
    gaps = np.diff(grown)
    assert gaps[:3].mean() > 1.4 * gaps[-3:].mean()
    assert np.ptp(np.diff(flat)) < 1e-3


@pytest.mark.parametrize(
    "key, bad",
    [
        ("vibrato_shapes", (0.1, 0.5, [(0.0, -0.5)])),
        ("vibrato_shapes", (0.1, 0.5, [])),
        ("vibrato_shapes", (0.5, 0.5, [(0.0, 1.0)])),
        ("vibrato_rate_shapes", (0.1, 0.5, [(0.0, 0.0)])),
        ("bow_place_shapes", (0.1, 0.5, [(0.0, 1.5)])),
        ("bow_press_shapes", (0.1, 0.5, [(0.6, 0.0), (0.4, 1.0)])),
        ("tremolo_rate_shapes", (0.1, 0.5, [(1.2, 1.0)])),
    ],
)
def test_shapes_that_say_nothing_are_refused(key, bad):
    ev = _notes([(0.1, 0.5, 69, 0.6)])
    with pytest.raises(ValueError, match=key):
        ps.perform("violin", ev, 0.8, **{key: [bad]})
    m = ps.instrument_module("violin")
    with pytest.raises(ValueError, match=key):
        player.perform(ev, 0.8, (m.LENGTH_M,) * 4, **{key: [bad]})


def _attack(name, x, string=0, legato=False):
    """Two notes on ``string`` (its open pitch, a whole step above), the second from rest or a bow
    change (``legato``), its start x ``x`` (None: no ``gestures``): the bow's speed."""
    m = _open(name)[string]
    on = 0.5 if legato else 0.6
    ev = _notes([(0.1, 0.5, m, 0.6), (on, 1.0, m + 2, 0.6)])
    kw = {"strokes": [(0.1, 0.5), (0.5, 1.0)]} if legato else {}
    if x is not None:
        kw["gestures"] = [(on, x)]
    ctl, plan = ps.perform(name, ev, 1.3, seed=1, **kw)
    assert {q.string for _t, _m, q, _l in plan.notes} == {string}
    return np.asarray(ctl.bow_v_m_s)


@pytest.mark.parametrize("name", INSTRUMENTS)
def test_gestures_factor_and_limits(name):
    """A factor of 1 is the take without it; the lowest string's limits bind (the cello's C only
    slower, the bass's E only faster: ``ATTACK_X_RANGE``); the D string is free."""
    for legato in (False, True):
        base = _attack(name, None, legato=legato)
        assert np.array_equal(_attack(name, 1.0, legato=legato), base)
        assert np.array_equal(_attack(name, 3.0, legato=legato), base) == (name == "cello")
        assert np.array_equal(_attack(name, 0.3, legato=legato), base) == (name == "bass")
        free = _attack(name, None, string=2, legato=legato)
        for x in (0.3, 3.0):
            assert not np.array_equal(_attack(name, x, string=2, legato=legato), free)
    with pytest.raises(ValueError, match="attack_x"):
        _attack(name, 0.0)


def _start(name, x, vel=0.5, string=0, legato=False, attack_x=None):
    """``_attack``'s two notes, the second with its own start weight ``x`` (None: no ``starts``):
    (the bow's speed, its force on ``string``, the second note's onset sample)."""
    m = _open(name)[string]
    on = 0.5 if legato else 0.6
    # (a bow change needs the keys to overlap: joined notes)
    ev = _notes([(0.1, 0.51 if legato else 0.5, m, vel), (on, 1.9, m + 2, vel)])
    kw = {"strokes": [(0.1, 0.5), (0.5, 1.9)]} if legato else {}
    if x is not None:
        kw["starts"] = [(on, x)]
    if attack_x is not None:
        kw["gestures"] = [(on, attack_x)]
    ctl, _plan = ps.perform(name, ev, 2.2, seed=1, natural=False, vibrato=False, **kw)
    return np.asarray(ctl.bow_v_m_s), np.asarray(ctl.bow_force_n)[:, string], int(on * 96000)


@pytest.mark.parametrize("name", INSTRUMENTS)
def test_starts_weigh_a_start_from_rest(name):
    """A note's start_x is its start's force over the note's, eased back once the bow is at speed;
    it frees the note's attack_x from the string's limits; a bow change is not a start from rest."""
    # (on the top string: the lower strings' lean by dynamic, ``_force_by_dynamic``, reads a
    # heavier start as a louder note and adds to it)
    _v1, f1, i = _start(name, 1.0, string=3)
    _v2, f2, _ = _start(name, 2.0, string=3)
    early, late = i + int(0.01 * 96000), i + int(1.2 * 96000)
    assert f2[early] == pytest.approx(2.0 * f1[early], rel=1e-9)
    assert f2[late] == pytest.approx(f1[late], rel=1e-9)
    # the lowest string's limit on attack_x (the cello's C only slower, the bass's E only faster)
    ax = 0.3 if name == "bass" else 3.0
    v_lim, _f, _ = _start(name, None, attack_x=ax)
    v_free, _f, _ = _start(name, 1.0, attack_x=ax)
    if name in ("cello", "bass"):
        assert not np.array_equal(v_lim, v_free)
    base = _start(name, None, legato=True)
    got = _start(name, 2.0, legato=True)
    assert np.array_equal(base[0], got[0]) and np.array_equal(base[1], got[1])
    with pytest.raises(ValueError, match="start_x"):
        _start(name, 0.0)


@pytest.mark.parametrize("name", INSTRUMENTS)
def test_the_map_past_its_ends(name):
    """Under pp the steps play softer bowings down to the softest, which holds below it; a soft
    note from rest leans (its start's force over its own, eased off); above the last point the
    viola's and the cello's loud step holds, the violin's and the bass's map runs on."""
    m = ps.instrument_module(name)
    with m.playing() if hasattr(m, "playing") else nullcontext():
        d = {v: player.dynamics(v) for v in (0.0, 0.05, 0.12, 0.2, 0.9, 0.95, 1.0)}
        soft, loud = player.DYNAMICS_SOFT, player.DYNAMICS_LOUD
    assert d[0.0] == d[0.05]
    for (u, sx, fx, px), v in zip(soft, (0.05, 0.12), strict=True):
        assert u == v
        want = (sx * d[0.2][0], fx * d[0.2][1], px * d[0.2][2])
        assert d[v] == pytest.approx(want, rel=1e-12)
    assert (d[1.0] == d[0.95]) == (loud is not None)
    assert (loud is not None) == (name in ("viola", "cello"))
    # the level goes as speed / place: every step softer than the one above it
    drive = [d[v][0] / d[v][2] for v in (0.05, 0.12, 0.2)]
    assert drive[0] < drive[1] < drive[2]
    # (against pp's own start: the viola sets its bow down at 0.7 of the note's force)
    _v, f, i = _start(name, None, vel=0.05, string=2)
    _v, g, _ = _start(name, None, vel=0.2, string=2)
    early, late = i + int(0.01 * 96000), i + int(1.2 * 96000)
    assert f[early] / f[late] > 1.2 * g[early] / g[late] > 0


@pytest.mark.parametrize("name", INSTRUMENTS)
def test_the_landing_is_capped(name, monkeypatch):
    """A finger asked to land slower than ``FINGER_CLOSE_MAX_S`` (the user's ear: 100 ms) lands
    in that time, in Python and in Rust: 250 ms and 500 ms are the same take; a landing inside
    the cap is its own."""
    assert player.FINGER_CLOSE_MAX_S == 0.1
    monkeypatch.setattr(player, "FINGER_CLOSE_S", 0.25)
    a, _ = run(name, "legato", seed=3)
    run(name, "trills", seed=3)
    monkeypatch.setattr(player, "FINGER_CLOSE_S", 0.5)
    b, _ = run(name, "legato", seed=3)
    assert np.array_equal(a.finger_press, b.finger_press)
    monkeypatch.setattr(player, "FINGER_CLOSE_S", 0.05)
    c, _ = run(name, "legato", seed=3)
    assert not np.array_equal(a.finger_press, c.finger_press)


def _landing(name, x, pizz=False):
    """A slurred whole step up on the second string, the second note's landing x ``x`` (None:
    no ``landings``), bowed or plucked: the fingers' press tracks."""
    m = _open(name)[1]
    ev = _notes([(0.1, 0.61, m + 2, 0.6), (0.6, 1.1, m + 4, 0.6)])
    kw = {"pizz": [(0.0, 1.4)]} if pizz else {"strokes": [(0.1, 1.1)]}
    if x is not None:
        kw["landings"] = [(0.6, x)]
    ctl, _plan = ps.perform(name, ev, 1.4, seed=1, **kw)
    return np.asarray(ctl.finger_press)


@pytest.mark.parametrize("name", INSTRUMENTS)
def test_landings_factor_and_limits(name):
    """A factor of 1 is the take without it; a slower landing moves the press, up to the
    longest (``FINGER_CLOSE_MAX_S``: x 40 and x 80 are one take); a plucked note keeps the
    rule's; a factor not above 0 is refused."""
    base = _landing(name, None)
    assert np.array_equal(_landing(name, 1.0), base)
    slow = _landing(name, 5.0)
    assert not np.array_equal(slow, base)
    # the fingers spend at least 15 ms longer between off and down around the note's start
    w = slice(int(0.55 * player.FS_SIM), int(0.80 * player.FS_SIM))

    def moving(press):
        four = press[w, : player.N_FINGERS]  # the hand's fingers (not the bass's gate and keys)
        return np.count_nonzero(((four > 0.0) & (four < 1.0)).any(axis=1))

    assert moving(slow) > moving(base) + 0.015 * player.FS_SIM
    assert np.array_equal(_landing(name, 40.0), _landing(name, 80.0))
    assert np.array_equal(_landing(name, 5.0, pizz=True), _landing(name, None, pizz=True))
    with pytest.raises(ValueError, match="landing_x"):
        _landing(name, 0.0)


def test_unknown_argument_is_unplayable():
    ev = _notes([(0.1, 0.5, 69, 0.6)])
    with pytest.raises(ps.Unplayable, match="no_such"):
        ps.perform("violin", ev, 0.8, no_such=1)


def test_ported_sources_are_current():
    """``player.py`` and the wrappers are the Python the Rust player ports: after a change, bring
    the Rust level, pass this file's tests and set ``player_spec.PORTED_SHA256`` to this."""
    assert ps.ported_sources() == ps.PORTED_SHA256


def _public(name, ev, sec, **kw):
    """The instrument's own ``perform`` route: (Controls, Plan; the violin's an empty one)."""
    m = ps.instrument_module(name)
    if name == "violin":
        return m.perform(ev, sec, **kw), player.Plan([], [])
    return m.perform_plan(ev, sec, **kw)


@pytest.mark.parametrize("name", INSTRUMENTS)
def test_instruments_play_rust(name, monkeypatch):
    """``<instrument>.PLAYER`` "rust" takes the Rust route, the same take as "python"."""
    ev, sec, kw, dyn = PHRASES["legato"](name)
    calls = []
    real = ps.perform
    monkeypatch.setattr(ps, "perform", lambda *a, **k: calls.append(1) or real(*a, **k))
    m = ps.instrument_module(name)
    monkeypatch.setattr(m, "PLAYER", "rust")
    b, pb = _public(name, ev, sec, seed=3, dynamic=dyn, **kw)
    assert calls == [1]
    monkeypatch.setattr(m, "PLAYER", "python")
    a, pa = _public(name, ev, sec, seed=3, dynamic=dyn, **kw)
    assert_same(a, b, pa, pb)


def test_falls_back_to_python(monkeypatch):
    """A patched player function plays in Python."""
    ev = _notes([(0.1, 0.3, 50, 0.6), (0.3, 0.5, 52, 0.6)])
    name = next(k for k in ps._FUNCTIONS if k not in ps._OWN)
    monkeypatch.setattr(player, name, lambda *a, **k: None)
    monkeypatch.setattr(ps, "_warned", set())
    with pytest.warns(UserWarning, match=f"player.{name} is patched"):
        assert ps.take("cello", ev, 0.8, seed=2) is None


@pytest.mark.parametrize("name", INSTRUMENTS)
def test_frozen_profile_is_the_live_one(name):
    """``config/strings/<instrument>/player.json`` (``--freeze``) is today's modules' profile."""
    path = ps.frozen_path(name)
    assert path.exists(), f"freeze it: python -m tutti.strings.player_spec --freeze {name}"
    assert json.loads(path.read_text(encoding="utf-8")) == json.loads(json.dumps(ps.build(name)))
