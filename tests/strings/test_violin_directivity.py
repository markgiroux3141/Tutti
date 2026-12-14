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


def test_beta_inverts_bissingers_d() -> None:
    for beta in (0.0, 0.2, 0.5, 0.9):
        d = math.sqrt((1 + beta + beta**2 / 3) / (1 - beta + beta**2 / 3))
        assert abs(float(dv.beta_from_d(np.array([d]))[0]) - beta) < 1e-9
