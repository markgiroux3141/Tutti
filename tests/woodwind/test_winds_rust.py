"""The winds as frozen data and their take in Rust (docs/woodwind/WINDS_RUST_PLAN.md WR1):
``tutti.woodwind.spec``'s frozen clarinet played by ``tutti_engines.winds_run``
(crates/tutti-woodwind/src/spec.rs, radiate.rs) against ``clarinet.simulate``, and the sound
toward every side against its Python reference ``tutti.woodwind.directions``."""

from __future__ import annotations

import json

import numpy as np
import pytest

pytest.importorskip("tutti_engines")

import tutti_engines  # noqa: E402

from tutti.woodwind import air, directions, reed_rust, spec  # noqa: E402
from tutti.woodwind import clarinet as cl  # noqa: E402
from tutti.woodwind import clarinet_player as cp  # noqa: E402


def _line() -> list[cp.Note]:
    """Tongued from silence, a slur up across the break and back, staccato, an accent, a
    breath start and a taper: every hole moving, the register key, the tongue."""
    w = lambda n: cl.midi_of(n) - cl.WRITTEN_SHIFT  # noqa: E731
    return [
        cp.Note(w("G4"), 0.05, 0.25, vel=0.25),
        cp.Note(w("C5"), 0.30, 0.25, slurred=True, vel=0.25),
        cp.Note(w("E4"), 0.55, 0.25, slurred=True, vel=0.12),
        cp.Note(w("E5"), 0.85, 0.15, vel=0.6, art="stacc"),
        cp.Note(w("A4"), 1.05, 0.2, vel=0.4, art="acc"),
        cp.Note(w("F4"), 1.45, 0.4, vel=0.12, art="breath taper"),
    ]


@pytest.fixture(scope="module")
def take():
    perf = cp.controls(_line(), seed=3)
    geo = cl.tune(verbose=False)
    ref = cl.simulate(geo, perf.ctl)
    got = spec.simulate("clarinet", perf.ctl, directions=True)
    return perf, geo, ref, got


def test_the_frozen_clarinet_is_fresh():
    assert not spec.stale("clarinet")


def test_the_take_is_clarinet_simulate_to_the_bit(take):
    _perf, _geo, ref, got = take
    for k in ("radiated", "mouthpiece", "reed"):
        assert np.array_equal(ref[k], got[k]), k
    assert np.max(np.abs(ref["radiated"])) > 0.01  # it sounds


def _flows(perf, geo):
    with cl.air_reed():
        model = reed_rust.single_model(geo.bore())
    n = perf.ctl.mouth_pa.size
    area = np.ascontiguousarray(perf.ctl.hole_area_m2, dtype=float).ravel()
    holes, bell, *_ = tutti_engines.single_reed_run(
        json.dumps(model), perf.ctl.mouth_pa, perf.ctl.tongue, area
    )
    return holes.reshape(n, model["tube"]["nh"]), bell


def test_the_abeam_reference_is_reed_rusts_radiation(take):
    perf, geo, _ref, _got = take
    holes, bell = _flows(perf, geo)
    bore = geo.bore()
    with cl.air_reed():
        old = reed_rust._radiate(bore, holes, bell, air)
        src = directions.sources(bore, air)
    assert np.array_equal(directions.abeam(src, holes, bell), old)


def test_the_channels_are_their_python_reference(take):
    perf, geo, ref, got = take
    holes, bell = _flows(perf, geo)
    src = json.loads(spec.frozen_text("clarinet"))["radiation"]
    ch = got["channels"]
    assert ch.shape == (4, ref["radiated"].size)
    assert np.array_equal(ch[0], ref["radiated"])
    assert np.array_equal(ch[1], directions.axial(src, holes, bell))
    assert not ch[2:].any()
    # the dipole is real but smaller than the sound abeam (the sources span ~0.6 m)
    ratio = float(np.std(ch[1]) / np.std(ch[0]))
    assert 0.05 < ratio < 1.0, ratio
