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
    assert ch.shape == (9, ref["radiated"].size)
    assert np.array_equal(ch[0], ref["radiated"])
    assert np.array_equal(ch[1], directions.axial(src, holes, bell))
    c = directions.order2(src, holes, bell)
    assert np.array_equal(ch[6], directions.ORDER2_R * c)
    assert np.array_equal(ch[8], directions.ORDER2_U * c)
    assert not ch[[2, 3, 4, 5, 7]].any()
    assert np.array_equal(ch, directions.channels(src, holes, bell))
    assert np.array_equal(directions.channels(src, holes, bell, order=1), ch[:4])
    # the dipole is real but smaller than the sound abeam (the sources span ~0.6 m)
    ratio = float(np.std(ch[1]) / np.std(ch[0]))
    assert 0.05 < ratio < 1.0, ratio
    # the order-2 part too, and smaller than the dipole (one power of omega tau up)
    ratio2 = float(np.std(c) / np.std(ch[1]))
    assert 0.05 < ratio2 < 1.0, ratio2


def _one(tau: float) -> dict:
    src = json.loads(spec.frozen_text("clarinet"))["radiation"]
    return dict(src, x_m=[0.0], delay_s=[0.0], gain=[1.0], tau_s=[tau], scale=1.0)


def test_the_order2_part_at_low_frequencies():
    """At low frequencies tau^2 q'''/3, for a sinusoid -5 j2(omega tau) q' (the doc of
    ``directions.order2``), even in tau."""
    from scipy.special import spherical_jn

    # the last: the narrowest window kept on the clarinet (4 samples), where the linear flow's
    # kinks are 27-30 dB under the term (the doc's sweep)
    cases = (
        (9.536e-4, 60.0, 3e-3),
        (3.0e-4, 200.0, 3e-3),
        (-7.1e-4, 80.0, 3e-3),
        (4.2e-5, 2e3, 0.06),
    )
    for tau, f, tol in cases:
        src = _one(tau)
        n = 96_000
        w = 2 * np.pi * f
        t = np.arange(n) * src["dt"]
        c = directions.order2(src, np.zeros((n, 0)), np.sin(w * t))
        i = np.arange(n // 4, 3 * n // 4)
        t0 = t[i] - src["align_s"]
        size = tau * tau * w**3 / 3
        lf = -size * np.cos(w * t0)
        exact = -5 * spherical_jn(2, w * abs(tau)) * w * np.cos(w * t0)
        assert np.max(np.abs(c[i] - lf)) < (0.03 + tol) * size, (tau, f)
        # within the linear flow's kinks at the samples
        assert np.max(np.abs(c[i] - exact)) < tol * size, (tau, f)


def test_the_order2_taps_are_the_integral_of_the_linear_flow(take):
    """The taps against the integral done directly over each window (the slope of the linear
    flow times the kernel's integral on each piece), on the take's bell flow, every point."""
    perf, geo, _ref, _got = take
    _holes, bell = _flows(perf, geo)
    src = json.loads(spec.frozen_text("clarinet"))["radiation"]
    dt, align = src["dt"], src["align_s"]
    idx = np.linspace(2000, bell.size - 2000, 9).astype(int)
    for tau in src["tau_s"]:
        got = directions.order2(_one(tau), np.zeros((bell.size, 0)), bell)[idx]
        if abs(tau) < directions.ORDER2_MIN_TAU_DT * dt:
            assert not got.any()
            continue
        big_t = abs(tau)

        def big_g(s, big_t=big_t):
            return (s**3 / big_t**2 - s) / 2

        want = []
        for i in idx:
            t = i * dt - align
            acc = 0.0
            j0 = int(np.floor((t - big_t) / dt)) - 1
            for j in range(j0, int(np.floor((t + big_t) / dt)) + 2):
                lo, hi = max(j * dt - t, -big_t), min((j + 1) * dt - t, big_t)
                if hi > lo:
                    acc += (bell[j + 1] - bell[j]) / dt * (big_g(hi) - big_g(lo))
            want.append(2.5 / big_t * acc)
        want = np.array(want)
        assert np.max(np.abs(got - want)) <= 1e-9 * np.max(np.abs(want)) + 1e-15, tau
