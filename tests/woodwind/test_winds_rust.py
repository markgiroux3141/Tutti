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


def test_the_room_sources_are_their_python_reference(take):
    """The two room sources (SO2b): the holes' nine channels about their mean place and the
    bell's through its pattern's filters, Rust = Python to the bit."""
    perf, geo, ref, got = take
    holes, bell = _flows(perf, geo)
    rooms = json.loads(spec.frozen_text("clarinet"))["rooms"]
    ch = got["channels"]
    assert ch.shape == (2, 9, ref["radiated"].size)
    assert np.array_equal(ch, directions.room_channels(rooms, holes, bell))
    h, b = ch
    assert np.array_equal(h[0], directions.order0(rooms["holes"], holes, bell))
    assert np.array_equal(h[1], directions.axial(rooms["holes"], holes, bell))
    c = directions.order2(rooms["holes"], holes, bell)
    assert np.array_equal(h[6], directions.ORDER2_R * c)
    assert np.array_equal(h[8], directions.ORDER2_U * c)
    for s in (h, b):
        assert not s[[2, 3, 4, 5, 7]].any()
        assert np.array_equal(s[8], -np.sqrt(3.0) * s[6])
    # the holes' points are the holes alone, about their mean place
    assert rooms["holes"]["index"] == list(range(holes.shape[1]))
    assert abs(np.mean(rooms["holes"]["x_m"])) < 1e-12
    assert spec.places("clarinet") == {
        "holes": rooms["holes"]["centre_m"],
        "bell": rooms["bell"]["centre_m"],
    }
    # every source sounds; the dipole and the order-2 part smaller than the mean
    for s in (h, b):
        assert np.std(s[0]) > 0.0
        assert 0.02 < float(np.std(s[1]) / np.std(s[0])) < 1.0
        assert 0.005 < float(np.std(s[6]) / np.std(s[0])) < 1.0


def test_the_bell_filters_are_its_projected_pattern():
    """The bell's taps answer d_l(f) e^{-j omega align} (``bell_filters``) on the BEM's grid,
    to the cut's error, and d0(0) = 1: at low frequencies the bell's W is its monopole."""
    b = json.loads(spec.frozen_text("clarinet"))["rooms"]["bell"]
    geo = cl.tune(verbose=False)
    f, proj = directions.bell_projection(directions.bell_bem(directions.bell_body(geo.bore())))
    dt, k, m = b["dt"], b["k"], b["m"]
    j = np.arange(-m, m + 1)
    sel = f <= directions.BELL_TOP_HZ[0]
    for name, d in zip(("w", "x", "c"), proj, strict=True):
        h = np.asarray(b[name])
        resp = (h[None, :] * np.exp(-2j * np.pi * f[sel, None] * (k + j)[None, :] * dt)).sum(1)
        want = d[sel] * np.exp(-2j * np.pi * f[sel] * (1.0 / air.C) * air.LISTENER_M)
        assert np.max(np.abs(resp - want)) < 2e-3, name
    assert abs(sum(b["w"]) - 1.0) < 1e-3
    assert abs(sum(b["x"])) < 1e-3 and abs(sum(b["c"])) < 1e-3
    # the pattern's power is the monopole's (the normalization) and beams forward up high
    i = int(np.argmin(np.abs(f - 6000.0)))
    assert abs(proj[0, i]) < 0.8 and abs(proj[1, i]) > 0.8


def test_the_sources_add_to_the_line_abeam_at_low_frequencies(take):
    """Under 400 Hz the two sources' patterns abeam in the far field (W - c / 2 each, the
    centres in step there) are the line model's far-field abeam, every source in step (the sum
    of the q_k'): the order-2 expansion about each centre holds where k T is under ~2 (the
    farthest hole's next term, 9 P4(0) j4(k T), is ~4 % at 400 Hz)."""
    perf, geo, _ref, got = take
    from scipy.signal import butter, sosfiltfilt

    holes, bell = _flows(perf, geo)
    src = json.loads(spec.frozen_text("clarinet"))["radiation"]
    far = dict(src, delay_s=[src["align_s"]] * len(src["tau_s"]), gain=[1.0] * len(src["tau_s"]))
    line = directions.abeam(far, holes, bell)
    ch = got["channels"]
    two = (ch[:, 0] - (ch[:, 6] / directions.ORDER2_R) / 2).sum(axis=0)
    sos = butter(4, 400.0, fs=air.FS_SIM, output="sos")
    a, r = sosfiltfilt(sos, two), sosfiltfilt(sos, line)
    i = slice(int(0.1 * air.FS_SIM), int(1.8 * air.FS_SIM))
    err = np.std(a[i] - r[i]) / np.std(r[i])
    assert err < 0.03, err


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
