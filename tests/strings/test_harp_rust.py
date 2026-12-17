"""The harp's Rust engine (`crates/tutti-harp`) against its Python reference (`tutti/strings/harp`):
the coupled modes, a finger's window, a whole take's port and axial forces and its sound, to
round-off (docs/strings/HARP_RUST_PLAN.md HR2). The frozen body and transfer
(`python -m tutti.strings.harp.spec --freeze`) are made here when missing.

Run with `OPENBLAS_NUM_THREADS=2` (as the frozen body was made): the body's Ritz modes come out of
a solve whose shapes move with the BLAS thread count, and the statistical modes above 2.5 kHz
follow them; on another count the Python reference's body differs from the frozen one and four
cases fail at ~1e-5."""

from __future__ import annotations

import json
from dataclasses import asdict, replace

import numpy as np
import pytest

from tutti.core.common import REPO
from tutti.strings.harp import coupled as hc
from tutti.strings.harp import finger as hf
from tutti.strings.harp import loud as hl
from tutti.strings.harp import spec

te = pytest.importorskip("tutti_engines")

TOL = 1e-9  # relative to the largest value; measured 1e-12 (the sums' order)


@pytest.fixture(scope="module")
def frozen():
    if not (spec.OUT / "transfer_listening.bin").exists():
        spec.freeze()
    return {
        "harp": (REPO / "config/strings/harp/atlantide.json").read_text(encoding="utf-8"),
        "body": (spec.OUT / "body.json").read_text(encoding="utf-8"),
        "head": (spec.OUT / "transfer_listening.json").read_text(encoding="utf-8"),
        "raw": (spec.OUT / "transfer_listening.bin").read_bytes(),
    }


def _arrays(t: hc.Tuning):
    c, d = dict(t.cents), dict(t.discs)
    return [float(c.get(x, 0.0)) for x in hc.labels()], [int(d.get(x, 0)) for x in hc.labels()]


def _rel(a, b) -> float:
    a, b = np.asarray(a), np.asarray(b)
    return float(np.max(np.abs(a - b)) / max(np.max(np.abs(b)), 1e-300))


TUNING = hc.HARP_TUNING.with_pedals({"F": hc.SHARP, "C": hc.SHARP, "B": hc.NATURAL})


def test_coupled_modes(frozen):
    cents, discs = _arrays(TUNING)
    r = te.harp_coupled(frozen["harp"], frozen["body"], cents, discs)
    c = hc.coupled(TUNING, frozenset(), None, hc._BODY)
    # inside a strong cluster the eigensolvers (LAPACK, faer) list its modes in their own order:
    # compared by frequency (the take's forces below agree either way)
    lam = r["lam_re"] + 1j * r["lam_im"]
    assert _rel(lam[np.argsort(lam.imag)], c.lam[np.argsort(c.lam.imag)]) < TOL
    assert _rel(r["s_re"] + 1j * r["s_im"], c.s_items) < TOL
    assert r["clusters"] == c.info["clusters"]
    assert r["largest_cluster"] == c.info["largest_cluster"]
    # the same partition (cluster ids are each side's own)
    pairs = set(zip(r["cluster"].tolist(), c.cluster.tolist(), strict=True))
    assert len(pairs) == len(set(r["cluster"].tolist())) == len(set(c.cluster.tolist()))


@pytest.mark.parametrize(
    ("label", "gesture", "pad"),
    [
        ("20", hf.Gesture(), hf.Pad()),
        ("35", hf.DYNAMICS["f"], hf.Pad()),
        ("5", replace(hf.DYNAMICS["p"], **hf.QUICK), hf.Pad()),
        (
            "30",
            replace(hf.Gesture(), **hf.FLICK, land_speed_m_s=0.4),
            replace(hf.Pad(), **hf.SOFT_PAD),
        ),
    ],
)
def test_finger_window(frozen, label, gesture, pad):
    cents, discs = _arrays(TUNING)
    si = hc.labels().index(label)
    r = te.harp_play(
        frozen["harp"], cents, discs, si, json.dumps(asdict(gesture)), json.dumps(asdict(pad))
    )
    w = hf.play(TUNING.string(label).modes(), gesture, pad)
    assert r["n_steps"] == w.n_steps
    assert (r["landed_s"], r["turn_s"], r["slip_s"]) == (w.landed_s, w.turn_s, w.slip_s)
    for k in ("q", "v", "end_force"):
        assert _rel(r[k], getattr(w, k)) < TOL, k


@pytest.fixture(scope="module")
def take(frozen):
    """Four fingers: a repluck inside the first note's loud window, a forte, a low string."""
    events = [
        hc.FingerAt(0.05, "20", hf.Gesture()),
        hc.FingerAt(0.40, "22", hf.DYNAMICS["f"]),
        hc.FingerAt(0.70, "20", replace(hf.Gesture(), **hf.QUICK)),
        hc.FingerAt(0.90, "13", hf.Gesture()),
    ]
    seconds, loud = 2.0, hl.Loud()
    cents, discs = _arrays(TUNING)
    req = {
        "cents": cents,
        "discs": discs,
        "events": [
            {
                "t_s": e.t_s,
                "string": hc.labels().index(e.label),
                "gesture": asdict(e.gesture),
                "pad": asdict(e.pad),
            }
            for e in events
        ],
        "seconds": seconds,
        "fs": 48_000.0,
        "loud": asdict(loud),
        "axial": True,
    }
    r = te.harp_perform(frozen["harp"], frozen["body"], json.dumps(req))
    p = hc.perform(events, seconds, tuning=TUNING, loud=loud)
    return r, p


def test_take_forces(take):
    r, p = take
    assert [w[2] for w in r["windows"]] == [w.seconds for _, _, w in p.windows]
    assert _rel(r["forces"], p.forces) < TOL
    assert _rel(r["axial"], p.axial) < TOL


def test_take_sound(frozen, take):
    _, p = take
    s = te.harp_sound(frozen["body"], frozen["head"], frozen["raw"], p.forces, p.axial, p.fs)
    assert _rel(s, hc.sound(p)) < TOL


def test_player_plan(frozen):
    """A phrase with a repeat placed on a ringing string, a quick one flicked high up, chords and
    the drift: the Rust player's plan is the Python player's."""
    from tutti.strings.harp import player as hp

    notes = [
        hp.Note(0.0, 60, "LH", "mf"),
        hp.Note(0.0, 72, "RH", "f"),
        hp.Note(0.5, 76, "RH", "mf", level_db=-3.0),
        hp.Note(0.75, 79, "RH", "p"),
        hp.Note(1.0, 60, "LH", "mf"),
        hp.Note(1.0, 79, "RH", "p", own=(("angle_deg", 30.0),)),
        hp.Note(1.12, 79, "RH", "p"),
        hp.Note(1.5, 72, "RH", "mf", own=(("onset_s", 1.52),)),
    ]
    tuning = hc.HARP_TUNING.with_pedals({k: hc.NATURAL for k in hc.PEDAL_LETTERS})
    cents, discs = _arrays(tuning)
    habits = hp.Habits(drift=0.7)
    p = hp.plan(notes, tuning, habits, seed=3)
    js = json.dumps([{**asdict(n), "own": [list(x) for x in n.own]} for n in notes])
    r = json.loads(
        te.harp_plan(frozen["harp"], js, cents, discs, json.dumps(asdict(habits)), 3, 48_000.0)
    )
    assert r["notes"] == p.notes
    assert r["merged"] == p.merged
    assert r["seconds"] == pytest.approx(p.seconds, abs=1e-12)
    assert len(r["events"]) == len(p.events)
    for a, b in zip(r["events"], p.events, strict=True):
        assert a["t_s"] == pytest.approx(b.t_s, abs=1e-12)
        assert a["string"] == hc.labels().index(b.label)
        assert a["gesture"] == pytest.approx(asdict(b.gesture), abs=1e-12)
        assert a["pad"] == asdict(b.pad)


def _f_strings() -> list[str]:
    return [x for x in hc.labels() if hc.letter(x) == "F"]


@pytest.fixture(scope="module")
def pedal_take(frozen):
    """Pedal changes under ringing strings: an F plucked, the F pedal down a notch inside its loud
    window (the string lengthened), another F after it, then the B pedal up (the B plucked before
    it shortened) and a C plucked across both: the Rust take is the Python take."""
    f1, f2 = _f_strings()[2], _f_strings()[3]
    b = next(x for x in hc.labels() if hc.letter(x) == "B" and 15 <= int(x) <= 25)
    events = [
        hc.FingerAt(0.05, f1, hf.Gesture()),
        hc.FingerAt(0.10, b, hf.DYNAMICS["f"]),
        hc.PedalAt(0.45, "F", hc.NATURAL),
        hc.FingerAt(0.60, f2, hf.Gesture()),
        hc.PedalAt(0.75, "B", hc.SHARP),
        hc.FingerAt(0.80, "20", hf.Gesture()),
    ]
    seconds, loud = 1.4, hl.Loud()
    cents, discs = _arrays(TUNING)
    req = {
        "cents": cents,
        "discs": discs,
        "events": [
            {
                "t_s": e.t_s,
                "string": hc.labels().index(e.label),
                "gesture": asdict(e.gesture),
                "pad": asdict(e.pad),
            }
            for e in events
            if isinstance(e, hc.FingerAt)
        ],
        "pedals": [asdict(e) for e in events if isinstance(e, hc.PedalAt)],
        "seconds": seconds,
        "fs": 48_000.0,
        "loud": asdict(loud),
        "axial": True,
    }
    r = te.harp_perform(frozen["harp"], frozen["body"], json.dumps(req))
    p = hc.perform(events, seconds, tuning=TUNING, loud=loud)
    return r, p


def test_pedal_take_forces(pedal_take):
    r, p = pedal_take
    assert [w[2] for w in r["windows"]] == [w.seconds for _, _, w in p.windows]
    assert _rel(r["forces"], p.forces) < TOL
    assert _rel(r["axial"], p.axial) < TOL


def test_player_plan_pedals(frozen):
    """A line that needs the F pedal moved and back, a change written on a note of its letter's
    (kept clear of the finger) and one far from any: the Rust plan is the Python plan."""
    from tutti.strings.harp import player as hp

    notes = [
        hp.Note(0.0, 65, "RH", "mf"),
        hp.Note(0.5, 69, "RH", "mf"),
        hp.Note(1.0, 66, "RH", "mf"),
        hp.Note(1.5, 77, "RH", "p"),
        hp.Note(2.0, 65, "RH", "mf"),
        hp.Note(2.5, 58, "LH", "mf"),
    ]
    pedals = (
        hc.PedalAt(0.8, "F", hc.SHARP),
        hc.PedalAt(1.5, "F", hc.NATURAL),  # on the F's own onset: moved clear of its finger
        hc.PedalAt(2.2, "B", hc.FLAT),
    )
    tuning = hc.HARP_TUNING.with_pedals({k: hc.NATURAL for k in hc.PEDAL_LETTERS})
    cents, discs = _arrays(tuning)
    habits = hp.Habits(drift=0.7)
    p = hp.plan(notes, tuning, habits, seed=3, pedals=pedals)
    js = json.dumps([{**asdict(n), "own": [list(x) for x in n.own]} for n in notes])
    r = json.loads(
        te.harp_plan(
            frozen["harp"],
            js,
            cents,
            discs,
            json.dumps(asdict(habits)),
            3,
            48_000.0,
            json.dumps([asdict(x) for x in pedals]),
        )
    )
    assert r["notes"] == p.notes
    assert r["pedals"] == p.pedals
    fingers = [e for e in p.events if isinstance(e, hc.FingerAt)]
    moved = [e for e in p.events if isinstance(e, hc.PedalAt)]
    assert len(r["events"]) == len(fingers)
    for a, b in zip(r["events"], fingers, strict=True):
        assert a["t_s"] == pytest.approx(b.t_s, abs=1e-12)
        assert a["string"] == hc.labels().index(b.label)
    for a, b in zip(r["pedal_events"], moved, strict=True):
        assert a["t_s"] == pytest.approx(b.t_s, abs=1e-12)
        assert (a["letter"], a["notch"]) == (b.letter, b.notch)
    # the change written on the F's onset went before its finger's gesture
    f_on = next(e for e in fingers if hc.letter(e.label) == "F" and e.t_s > moved[0].t_s + 0.3)
    assert moved[1].t_s <= f_on.t_s - hp.PEDAL_CLEAR_S + 1e-12
    assert [x["string"] for x in p.notes if x["midi"] in (65, 66, 77)] == [
        [x for x in hc.labels() if tuning.midi(x) == 65][0],
        [x for x in hc.labels() if tuning.with_pedal("F", hc.SHARP).midi(x) == 66][0],
        [x for x in hc.labels() if tuning.midi(x) == 77][0],
        [x for x in hc.labels() if tuning.midi(x) == 65][0],
    ]
