"""The violin heard from every side (docs/strings/VIOLIN_DIRECTIVITY_PLAN.md): a lean per body
mode, the four channels from a take's bridge force, the player's hold."""

from __future__ import annotations

import math

import numpy as np
import pytest

from tutti.strings.violin import body as bd
from tutti.strings.violin import directivity as dv
from tutti.strings.violin import engine as en


def _modes(n: int = 60, seed: int = 5) -> list[bd.Mode]:
    """A synthetic body: modes from 200 Hz to 8 kHz, areas scaling with sqrt(mass)."""
    g = np.random.default_rng(seed)
    f = np.geomspace(200.0, 8000.0, n)
    m = 0.05 / np.maximum(g.chisquare(2, n) / 2, 0.05)
    a = 0.01 * np.sqrt(m / 0.05) * g.standard_normal(n)
    return [bd.Mode(f"m{i}", float(f[i]), 40.0, float(m[i]), float(a[i])) for i in range(n)]


@pytest.fixture(scope="module")
def stoppani():
    from tutti.strings.violin import body_fit
    from tutti.strings.violin import violin as vn

    unit = body_fit.radiation_unit(vn.BODY_VIOLIN)
    return body_fit.modes(body_fit.load(vn.BODY_VIOLIN), vn.BODY, unit), unit


def test_a_unit_draws_the_same_leans_every_time() -> None:
    modes = _modes()
    b1, a1 = dv.leans(modes, 3, dv.law())
    b2, a2 = dv.leans(modes, 3, dv.law())
    assert np.array_equal(b1, b2) and np.array_equal(a1, a2)
    b3, _ = dv.leans(modes, 4, dv.law())
    assert not np.allclose(b1, b3)


def test_the_reference_direction_is_todays_sound(stoppani) -> None:
    modes, unit = stoppani
    from tutti.strings.violin import violin as vn

    before = [m.area_m2 for m in modes]
    b, a = dv.leans(modes, unit, dv.law())
    assert [m.area_m2 for m in modes] == before  # today's modes and areas untouched
    assert np.allclose(a + b @ dv.U0, before, rtol=0, atol=1e-15)
    f = np.geomspace(150.0, 20000.0, 400)
    r = dv.radiativity(modes, b, f, dv.U0)
    ref = bd.radiativity(vn.body(), f)
    assert np.max(np.abs(r - ref) / np.abs(ref)) < 1e-10


def test_the_channels_replay_the_engines_body_step() -> None:
    """A random bridge force through the engine's own zero-order-hold body step gives the
    reference direction's pressure; the channels made from it agree."""
    modes = _modes(30)
    b, _ = dv.leans(modes, 2, dv.law())
    g = np.random.default_rng(1)
    force = g.standard_normal(4000) * 0.1
    body = bd.direct_state_space(modes)
    lam, beta, _cw, cp = en._discretize(body, 1.0 / en.FS_SIM)
    q = np.zeros(lam.size, dtype=complex)
    ref = np.empty(force.size)
    for i, fb in enumerate(force):
        q = lam * q + beta * fb
        ref[i] = float(np.real(cp @ q)) + body.dp * fb
    ch = dv.channels(modes, b, force)
    assert np.max(np.abs(dv.toward(ch, dv.U0) - ref)) < 1e-9 * np.max(np.abs(ref))
    # any direction is the closed form's direction (the modes' areas toward it)
    u = np.array([0.3, 0.8, -0.52])
    u /= np.linalg.norm(u)
    au = dv.areas_toward(modes, b, u)
    ms = [bd.Mode(m.name, m.f_hz, m.q, m.mass_kg, float(x)) for m, x in zip(modes, au, strict=True)]
    bu = bd.direct_state_space(ms)
    q = np.zeros(lam.size, dtype=complex)
    _, _, _, cpu = en._discretize(bu, 1.0 / en.FS_SIM)
    want = np.empty(force.size)
    for i, fb in enumerate(force):
        q = lam * q + beta * fb
        want[i] = float(np.real(cpu @ q)) + bu.dp * fb
    assert np.max(np.abs(dv.toward(ch, u) - want)) < 1e-9 * np.max(np.abs(want))


def test_the_leans_fade_below_the_transition(stoppani) -> None:
    """All-round where the violin is small against the wavelength (Weinreich: to ~800 Hz)."""
    modes, unit = stoppani
    law = dv.law()
    b, a = dv.leans(modes, unit, law)
    f = np.array([m.f_hz for m in modes])
    scale = dv.local_rms_area(modes, law.window_oct)
    low = f < 350.0
    assert low.any()
    # rho < 0.05 there, so a lean is a few per cent of the areas around it (4 sigma at most)
    assert np.all(np.linalg.norm(b[low], axis=1) <= 4 * law.rho(f[low]) * scale[low] + 1e-12)
    assert np.all(np.linalg.norm(b[low], axis=1) <= 0.15 * scale[low])
    assert np.all(law.rho(np.array([300.0])) < 0.05)
    assert np.all(law.rho(np.array([20000.0])) <= 1.0)


def test_the_random_lean_is_symmetric_about_the_violin_not_the_reference() -> None:
    """With no shared lean, the top and the back are equally loud on average: the random lean's
    reference part is drawn given the area (the plan's first form made the back louder)."""
    import dataclasses

    law = dataclasses.replace(
        dv.law(), beta=tuple(0.0 for _ in dv.law().beta), rho_inf=0.9, f_t_hz=300.0, onset=1.0
    )
    top, back = [], []
    for unit in range(40):
        modes = _modes(80, seed=100 + unit)
        b, a = dv.leans(modes, unit, law)
        top.append(np.sum((a + b @ dv.U0) ** 2))
        back.append(np.sum((a - b @ dv.U0) ** 2))
    ratio = math.sqrt(np.mean(top) / np.mean(back))
    assert 0.9 < ratio < 1.1


def test_the_hold_is_a_right_handed_frame() -> None:
    h = dv.hold()
    assert np.allclose(h.T @ h, np.eye(3), atol=1e-12)
    assert np.isclose(np.linalg.det(h), 1.0)
    # the top faces up and toward the player's front right, the scroll forward left
    z, y = h[:, 2], h[:, 1]
    assert z[2] > 0.7 and z[0] > 0 and z[1] < 0
    assert y[0] > 0 and y[1] > 0 and abs(y[2]) < 0.05
    # a room direction maps to the violin frame and back
    u = dv.room_direction(30.0, 10.0)
    assert np.allclose(dv.room_to_violin(u) @ h.T, u)


def _body_step(body: bd.Body, force: np.ndarray) -> np.ndarray:
    """The engine's zero-order-hold body step, sample by sample: the take's radiated sound."""
    lam, beta, _cw, cp = en._discretize(body, 1.0 / en.FS_SIM)
    q = np.zeros(lam.size, dtype=complex)
    out = np.empty(force.size)
    for i, fb in enumerate(force):
        q = lam * q + beta * fb
        out[i] = float(np.real(cp @ q)) + body.dp * fb
    return out


def test_a_saved_take_replays_its_layers(stoppani, tmp_path) -> None:
    """DM3: a take's saved bridge forces (an open base, a muted render spliced over it, as
    ``violin_meditation.play`` writes them) give back its sound toward u0, through the body each
    played on; a wrong body or a vertical drive is refused."""
    import dataclasses

    from tutti.strings.violin import violin as vn

    modes, unit = stoppani
    g = np.random.default_rng(4)
    n = 2500
    f0 = 0.1 * g.standard_normal(n)
    f1 = 0.9 * f0 + 0.01 * g.standard_normal(n)
    open_body = bd.direct_state_space(modes)
    muted_body = bd.with_mute(open_body, vn.MUTE_KG, vn.MUTE_F_HZ, vn.MUTE_Q)
    w = np.clip((np.arange(n) - 1000) / 300.0, 0.0, 1.0)
    radiated = (1 - w) * _body_step(open_body, f0) + w * _body_step(muted_body, f1)
    layers = [(f0, 0.0, None), (f1, vn.MUTE_KG, w)]
    arrays = dv.take_arrays(layers, "violin", vn.BODY_VIOLIN, unit, en.FS_SIM, False)
    np.savez(tmp_path / "t_signals.npz", radiated=radiated.astype(np.float32), **arrays)
    tk = dv.load_take(tmp_path / "t")
    assert tk.unit == unit and tk.body == vn.BODY_VIOLIN and len(tk.layers) == 2
    ch = dv.take_channels(tk)  # checks u0 against the saved sound itself
    err = np.max(np.abs(dv.toward(ch, dv.U0) - radiated)) / np.max(np.abs(radiated))
    assert err < 1e-5
    # another direction differs, and the splice holds there too (each layer's own channels)
    lw = dv.law()
    b, a = dv.leans(modes, unit, lw)
    c = dv.leans2(modes, unit, lw, a) if lw.second_order else None
    assert ch.shape[0] == (9 if lw.second_order else 4)
    u = dv.room_to_violin(dv.room_direction(-90.0))
    want = (1 - w) * dv.toward(dv.channels(modes, b, f0, c=c), u) + w * dv.toward(
        dv.channels(modes, b, f1, (vn.MUTE_KG, vn.MUTE_F_HZ, vn.MUTE_Q), c=c), u
    )
    assert np.max(np.abs(dv.toward(ch, u) - want)) < 1e-5 * np.max(np.abs(want))
    assert np.max(np.abs(dv.toward(ch, u) - radiated)) > 1e-2 * np.max(np.abs(radiated))
    unmuted = dataclasses.replace(tk, layers=(tk.layers[0], (tk.layers[1][0], 0.0, w)))
    with pytest.raises(ValueError, match="miss its radiated"):
        dv.take_channels(unmuted)
    with pytest.raises(ValueError, match="vertical"):
        dv.take_channels(dataclasses.replace(tk, vertical_drive=True))


@pytest.mark.parametrize("name", ["violin", "viola", "cello", "bass"])
def test_each_instrument_toward_u0_is_its_own_body(name) -> None:
    """DM6: an instrument's modes and builder (``directivity_kinds``) are the body it plays on:
    toward u0, any leans give its ``body()``'s radiativity (the cello's and the bass's through the
    bridge's own states, ``body.state_space``)."""
    import dataclasses

    from tutti.strings import directivity_kinds as dk

    k = dk.kind(name)
    modes = k.modes()
    law = dataclasses.replace(dv.LAW, rho_inf=0.6, onset=3.0, f_t_hz=dk.f_t_hz(k, 800.0))
    b, _ = dv.leans(modes, k.default_unit(), law, stream=k.stream)
    f = np.geomspace(60.0, 12000.0, 300)
    ref = bd.radiativity(k.module().body(), f)
    r = dv.radiativity(modes, b, f, dv.U0, build=k.build())
    assert np.max(np.abs(r - ref) / np.max(np.abs(ref))) < 1e-8
    h = k.hold()
    assert np.allclose(h.T @ h, np.eye(3), atol=1e-12) and np.isclose(np.linalg.det(h), 1.0)


def test_the_cellos_channels_replay_its_body_step() -> None:
    """A body with the bridge's own states (``state_space``): the four channels are output rows
    on its poles, toward u0 the engine's step, elsewhere the closed form's areas toward it."""
    from tutti.strings import directivity_kinds as dk

    k = dk.kind("cello")
    modes, build = k.modes(), k.build()
    b, _ = dv.leans(modes, 3, dv.LAW, stream=k.stream)
    force = 0.1 * np.random.default_rng(2).standard_normal(3000)
    ch = dv.channels(modes, b, force, build=build)
    ref = _body_step(build(modes), force)
    assert np.max(np.abs(dv.toward(ch, dv.U0) - ref)) < 1e-9 * np.max(np.abs(ref))
    u = np.array([0.6, -0.3, 0.74])
    u /= np.linalg.norm(u)
    au = dv.areas_toward(modes, b, u)
    ms = [bd.Mode(m.name, m.f_hz, m.q, m.mass_kg, float(x)) for m, x in zip(modes, au, strict=True)]
    want = _body_step(build(ms), force)
    assert np.max(np.abs(dv.toward(ch, u) - want)) < 1e-9 * np.max(np.abs(want))


RUST_NOTES = {"violin": 67, "viola": 60, "cello": 50, "bass": 40}


def _rust_take(name: str, **art):
    """A short bowed (or ``art``) note of ``name`` through the spec's Rust route with its
    channels (``spec.play(directions=True)``: Rust's own body step, its four output rows)."""
    from tutti.strings import directivity_kinds as dk
    from tutti.strings import spec as sp
    from tutti.woodwind.air import Event

    note = RUST_NOTES[name]
    ev = [Event(0.02, note, True, 0.6), Event(0.2, note, False)]
    ctl = dk.kind(name).module().perform(ev, 0.25, seed=12, **art)
    return sp.play(name, ctl, directions=True)


@pytest.mark.parametrize("name", ["violin", "viola", "cello", "bass"])
def test_rusts_channels_are_the_python_references(name) -> None:
    """The Rust port: the body's step with four output rows (crates/tutti-strings ``modal`` /
    ``body``) against ``directivity.channels`` on Rust's own bridge force, the instrument's leans
    (its default unit, as the spec holds them) and its output stage (the viola's high-pass): to
    the two eigenbases' round-off. Toward u0, W + Z, the take's own sound."""
    from scipy import signal

    from tutti.strings import directivity_kinds as dk

    out = _rust_take(name)
    ch, rad = out["channels"], out["radiated"]
    k = dk.kind(name)
    lw = dv.law(name)
    rows = 9 if lw.second_order else 4
    assert ch.shape == (rows, rad.size)
    assert np.max(np.abs(dv.toward(ch, dv.U0) - rad)) < 1e-9 * np.max(np.abs(rad))
    unit = k.default_unit()
    modes = k.modes(unit)
    b, a = dv.leans(modes, unit, lw, stream=k.stream)
    c2 = dv.leans2(modes, unit, lw, a, stream=k.stream) if lw.second_order else None
    ref = dv.channels(modes, b, out["bridge_n"], build=k.build(unit), c=c2)
    sos = k.output_sos()
    if sos is not None:
        ref = signal.sosfilt(sos, ref, axis=1)
    for c in range(rows):
        assert np.max(np.abs(ch[c] - ref[c])) < 1e-6 * np.max(np.abs(ref[c])), "WXYZVTRSU"[c]


def test_rusts_channels_hold_a_vertical_drive() -> None:
    """Col legno battuto drives the body's vertical answer too (Python's ``take_channels``
    refuses it: a saved take keeps only the horizontal force); Rust steps the channels from the
    body's state, so toward u0 they are still the take's sound, and the take is unchanged."""
    from tutti.strings import spec as sp

    out = _rust_take("violin", battuto=[(0.0, 1.0)])
    ch, rad = out["channels"], out["radiated"]
    assert np.max(np.abs(rad)) > 0.0
    assert np.max(np.abs(dv.toward(ch, dv.U0) - rad)) < 1e-9 * np.max(np.abs(rad))
    from tutti.strings import directivity_kinds as dk
    from tutti.woodwind.air import Event

    ev = [Event(0.02, RUST_NOTES["violin"], True, 0.6), Event(0.2, RUST_NOTES["violin"], False)]
    ctl = dk.kind("violin").module().perform(ev, 0.25, seed=12, battuto=[(0.0, 1.0)])
    plain = sp.play("violin", ctl)
    assert "channels" not in plain
    # Rust's step against numpy's (the default route's): the same sound to their round-off
    assert np.max(np.abs(plain["radiated"] - rad)) < 1e-6 * np.max(np.abs(rad))


def test_the_frozen_spec_plays_its_channels() -> None:
    """The frozen spec (config/strings/<instrument>/instrument.json, the composer's) holds the
    leans: its take's channels are the live route's, and a take without ``directions`` has none."""
    from tutti.strings import directivity_kinds as dk
    from tutti.strings import spec as sp
    from tutti.woodwind.air import Event

    ev = [Event(0.02, RUST_NOTES["cello"], True, 0.6), Event(0.2, RUST_NOTES["cello"], False)]
    ctl = dk.kind("cello").module().perform(ev, 0.25, seed=12)
    frozen = sp.simulate("cello", ctl, directions=True)
    live = sp.play("cello", ctl, directions=True)
    assert np.max(np.abs(frozen["channels"] - live["channels"])) < 1e-6 * np.max(
        np.abs(live["channels"])
    )
    assert "channels" not in sp.simulate("cello", ctl)


def test_beta_inverts_bissingers_d() -> None:
    for beta in (0.0, 0.2, 0.5, 0.9):
        d = math.sqrt((1 + beta + beta**2 / 3) / (1 - beta + beta**2 / 3))
        assert abs(float(dv.beta_from_d(np.array([d]))[0]) - beta) < 1e-9


# ---- second order (docs/rooms/SECOND_ORDER_PLAN.md SO3) -------------------------------------


def _law2(**kw):
    import dataclasses

    base = dict(gamma_hz=(500.0, 2000.0), gamma=(0.2, -0.3), share_hz=(1000.0,), share=(0.8,))
    base.update(kw)
    return dataclasses.replace(dv.law(), **base)


def test_order2_keeps_the_top_and_the_first_order(stoppani) -> None:
    """Nine channels: toward u0 today's areas (so today's sound), X Y Z the four's to the bit
    (``leans``' draws don't move), W the pattern's mean (W of four minus c . Y2(u0)); toward any
    direction the channels' functions give ``areas_toward``."""
    from tutti.rooms import directivity as rd

    modes, unit = stoppani
    lw = _law2()
    b, a = dv.leans(modes, unit, lw)
    b1, a1 = dv.leans(modes, unit, dv.first_order(lw))
    assert np.array_equal(b, b1) and np.array_equal(a, a1)
    c = dv.leans2(modes, unit, lw, a)
    assert c.shape == (len(modes), 5) and np.any(c != 0)
    assert np.array_equal(c, dv.leans2(modes, unit, lw, a))  # the same every time
    four, nine = dv.channel_areas(modes, b), dv.channel_areas(modes, b, c=c)
    assert np.array_equal(four[1:], nine[1:4])
    assert np.allclose(nine[0], four[0] - c[:, 2], rtol=0, atol=1e-18)  # Y2(+z) = R's 1
    area = np.array([m.area_m2 for m in modes])
    assert np.allclose(rd.toward(nine, dv.U0[None, :])[0], area, rtol=0, atol=1e-15)
    dirs = np.array([[0.6, 0.0, 0.8], [0.0, -1.0, 0.0], [0.48, 0.6, -0.64]])
    for u in dirs:
        assert np.allclose(rd.toward(nine, u[None, :])[0], dv.areas_toward(modes, b, u, c=c))
    f = np.geomspace(150.0, 12000.0, 200)
    r = dv.radiativity(modes, b, f, dirs, c=c)
    for j, u in enumerate(dirs):
        assert np.allclose(r[:, j], dv.radiativity(modes, b, f, u, c=c))
    assert np.allclose(dv.radiativity(modes, b, f, dv.U0, c=c), dv.radiativity(modes, b, f, dv.U0))
    # no order 2 in the law: no order-2 leans
    assert not np.any(dv.leans2(modes, unit, dv.first_order(lw), a))


def test_the_order2_lean_is_round_on_average() -> None:
    """With no shared lean, every direction is as loud as every other on average: the random
    order-2 lean's part along Y2(u0) is drawn given the all-round part (drawn freely, the pinned
    direction gets none of its variance and the edges three times it)."""
    import dataclasses

    law = _law2(gamma=(0.0, 0.0), share=(1.2,), rho_inf=0.6, f_t_hz=300.0, onset=1.0)
    law = dataclasses.replace(law, beta=tuple(0.0 for _ in law.beta))
    dirs = np.array([[0, 0, 1.0], [0, 0, -1.0], [1.0, 0, 0], [0, 1.0, 0], [0.6, 0, 0.8]])
    acc = np.zeros(len(dirs))
    for unit in range(120):
        modes = _modes(80, seed=300 + unit)
        b, a = dv.leans(modes, unit, law)
        c = dv.leans2(modes, unit, law, a)
        acc += np.array([np.sum(dv.areas_toward(modes, b, u, c=c) ** 2) for u in dirs])
    assert np.all(np.abs(10 * np.log10(acc / acc.mean())) < 0.5), acc / acc.mean()


def test_rust_first_order_is_todays_four() -> None:
    """``order=1`` on a body with order-2 leans: the four channels the take had before them,
    the Python reference's four (the order-2 leans dropped) and the nine's X Y Z."""
    from tutti.strings import directivity_kinds as dk
    from tutti.strings import spec as sp
    from tutti.woodwind.air import Event

    if not dv.law("violin").second_order:
        pytest.skip("the violin has no order 2 fitted")
    ev = [Event(0.02, RUST_NOTES["violin"], True, 0.6), Event(0.2, RUST_NOTES["violin"], False)]
    ctl = dk.kind("violin").module().perform(ev, 0.25, seed=12)
    nine = sp.simulate("violin", ctl, directions=True)
    four = sp.simulate("violin", ctl, directions=True, order=1)
    assert nine["channels"].shape[0] == 9 and four["channels"].shape[0] == 4
    assert np.array_equal(nine["radiated"], four["radiated"])
    assert np.array_equal(nine["channels"][1:4], four["channels"][1:4])
    k = dk.kind("violin")
    unit = k.default_unit()
    modes = k.modes(unit)
    b, _ = dv.leans(modes, unit, dv.law("violin"), stream=k.stream)
    ref = dv.channels(modes, b, four["bridge_n"], build=k.build(unit))
    for c in range(4):
        assert np.max(np.abs(four["channels"][c] - ref[c])) < 1e-6 * np.max(np.abs(ref[c]))
