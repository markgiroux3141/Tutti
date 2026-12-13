"""The stopping finger as a pad on the four instruments (docs/strings/FINGER_PLAN.md F5;
``tutti.strings.violin.pad``, each instrument's ``FINGER_MODEL``, the default): the hand's values
per instrument, the bass's extension beside it, Rust's reading of the press tracks against the
reference's, the routes a take plays, and a stopped bowed note that speaks as the clamp's does."""

from __future__ import annotations

import importlib

import numpy as np
import pytest

from tutti.strings.violin import engine as en
from tutti.strings.violin import fd
from tutti.strings.violin import pad as pd
from tutti.strings.violin import violin as vn
from tutti.woodwind.air import Event

MODULES = {
    "viola": "tutti.strings.viola.viola",
    "cello": "tutti.strings.violin.cello",
    "bass": "tutti.strings.bass.bass",
}


def _module(name: str, monkeypatch=None):
    if name == "violin":
        return vn
    return importlib.import_module(MODULES[name])


def _phrase(m, name: str):
    """A phrase that lands, shifts, slurs, crosses strings and plays a harmonic (and, on the
    bass, the extension's D1 and a stopped note on its E string)."""
    o = getattr(m, "OPEN_MIDI", (55, 62, 69, 76))
    notes = [o[0] + (-2 if name == "bass" else 3), o[0] + 2, o[1] + 4, o[1] + 5, o[2] + 7,
             o[3] + 12, o[0] + 1, o[2] + 12]  # fmt: skip
    ev, t = [], 0.03
    for i, n in enumerate(notes):
        ev += [
            Event(t, n, True, 0.4 + 0.07 * i),
            Event(t + 0.1 + (0.005 if i % 2 else 0), n, False),
        ]
        t += 0.1
    ev.sort(key=lambda e: (e.t_s, e.on))
    return ev, t + 0.05


def test_the_violin_is_the_reference():
    """The violin's hand is the measured one (no scaling), and its looser grids are its own
    strings built again."""
    assert pd.scale(vn) == 1.0
    assert pd.hold_force_n(vn) == pd.HOLD_N
    assert pd.jump_m(vn) == vn.FINGER.width_m
    assert pd.string_ea_n(vn) is pd.STRING_EA_N
    for g, loose in zip(vn.grids(), pd.grids(vn), strict=True):
        again = fd.build(
            g.length_m,
            g.tension_n,
            g.rho_a,
            g.ei,
            g.t60,
            en.FS_SIM,
            h_scale=(1 + pd.STRETCH_ROOM) ** 0.5,
        )
        assert loose.n == again.n < g.n
        assert loose.tension_n == g.tension_n


@pytest.mark.parametrize("name", list(MODULES))
def test_the_hand_per_instrument(name, monkeypatch):
    m = _module(name, monkeypatch)
    assert pd.name(m) == name
    ea, t = pd.string_ea_n(m), m.tensions_n()
    strain = [ti / e for ti, e in zip(t, ea, strict=True)]
    # synthetic cores stretch by percents, steel by tenths of one
    lo, hi = (0.03, 0.10) if name == "viola" else (0.001, 0.008)
    assert all(lo < s < hi for s in strain), strain
    assert pd.hold_force_n(m) == pytest.approx(pd.HOLD_N * pd.scale(m))
    p = pd.pad(m)
    assert p.board is m.BOARD and p.seat_n == pytest.approx(pd.PAD_SEAT_N * pd.scale(m))
    # what holds the string on the board is under the full stop's force everywhere it is stopped
    for s in range(4):
        x = m.LENGTH_M * 2.0 ** (-np.arange(1, 20) / 12)
        seat = pd.seat_force_n(m, s, x)
        assert np.all(seat > 0) and np.all(seat < 3 * pd.hold_force_n(m))


def test_the_pad_is_the_default():
    for name in ("violin", *MODULES):
        assert _module(name).FINGER_MODEL == "pad", name


def test_the_bass_extensions_gate_and_keys_stay_clamps():
    """``clamps_past``: from between the first finger's place and the gate's; the gate's, the
    keys' and the damping touch's forces are NaN (the engine's clamp), their places untouched."""
    from tutti.strings.bass import bass
    from tutti.strings.violin import player

    assert bass.EXTENSION  # the default
    s, cx = pd.clamps_past(bass)
    corr = bass.stop_correction_m()
    gate = player.stop_m(bass.LENGTH_M, 0) - corr(0, 0)
    first = player.stop_m(bass.LENGTH_M, 1) - corr(0, 1)
    assert s == 0 and first + 0.02 < cx < gate - 0.02
    assert pd.clamps_past(vn) is None
    ev = [Event(0.05, 30, True, 0.5), Event(0.3, 30, False), Event(0.3, 26, True, 0.5),
          Event(0.55, 26, False)]  # fmt: skip
    ev.sort(key=lambda e: (e.t_s, e.on))
    ctl = bass.perform(ev, 0.6, seed=2)  # F#1 under a finger, the gate closed; D1 on its key
    got = pd.forces(bass, ctl)
    f = got.finger_force_n
    ext = (ctl.finger_string == 0) & (ctl.finger_x_m > cx)
    assert ext.any() and not ext[:, :-5].any()
    assert np.isnan(f[ext]).all() and np.isfinite(f[~ext]).all()
    np.testing.assert_array_equal(got.finger_x_m[ext], ctl.finger_x_m[ext])
    assert pd.pad(bass).length_m == (bass.LENGTH_M,) * 4  # the board's line ends at the gate
    _, extra = pd.extras(bass, ctl)
    assert "stretch" not in extra and extra["vertical"] == 0.0


@pytest.mark.parametrize("name", ["violin", *MODULES])
def test_rusts_forces_are_the_references(name):
    """``pad::forces`` (what a take through the spec runs) against ``pad.forces``: the places,
    the forces and the landing speeds, the clamps' NaN where the reference's are."""
    from tutti.strings import spec as sp

    m = _module(name)
    ev, dur = _phrase(m, name)
    for kw in ({}, {"pizz": [(0.0, dur)]}):
        ctl = m.perform(ev, dur, seed=3, **kw)
        py, rs = pd.forces(m, ctl), sp.pad_forces(name, ctl)
        assert np.count_nonzero(np.nan_to_num(py.finger_v_m_s)) >= 4  # landings
        for key in ("finger_x_m", "finger_force_n", "finger_v_m_s"):
            a, b = getattr(py, key), getattr(rs, key)
            np.testing.assert_array_equal(np.isnan(a), np.isnan(b), err_msg=key)
            np.testing.assert_allclose(b, a, rtol=1e-13, atol=0.0, err_msg=key)
        assert np.isnan(py.finger_force_n).any() == (name == "bass")


@pytest.mark.parametrize("name", ["violin", *MODULES])
def test_a_take_plays_the_spec_with_the_pad(name, monkeypatch):
    """``<instrument>.simulate`` plays the spec's route with the pad in it (the forces read in
    Rust), the take the direct path builds from the reference's forces; a take with torsion
    plays the clamp."""
    from tutti.strings import spec as sp

    m = _module(name)
    ev, dur = _phrase(m, name)
    ev = [e for e in ev if e.t_s < 0.25]
    ctl = m.perform(ev, 0.3, seed=5)
    called = []
    real = sp.play
    monkeypatch.setattr(sp, "play", lambda *a, **k: called.append(a[0]) or real(*a, **k))
    got = m.simulate(ctl)
    assert called == [name] and "finger_n" in got
    assert ("tension_n" in got) == pd.STRETCH_ON[name]
    ref = m.simulate(ctl, engine="rust-direct")
    assert set(ref) == set(got)
    for k, a in ref.items():
        tol = 1e-9 * np.max(np.abs(a), initial=0.0)
        np.testing.assert_allclose(got[k], a, rtol=0.0, atol=tol, err_msg=k)
    if name in ("violin", "cello"):  # (the others' ``simulate`` has no torsion)
        assert "finger_n" not in m.simulate(ctl, torsion=True)
        assert "finger_n" not in m.simulate(ctl, torsion=True, engine="rust-direct")


@pytest.mark.parametrize("name", list(MODULES))
def test_a_stopped_note_speaks_as_todays(name, monkeypatch):
    """A bowed whole step above the second string: the pad's note within 2 dB and 5 cents of
    the clamp's (``FINGER_MODEL`` "press", the stop the pad seats the string into)."""
    m = _module(name, monkeypatch)
    midi = m.OPEN_MIDI[1] + 2
    f = 440.0 * 2 ** ((midi - 69) / 12)
    ev = [Event(0.05, midi, True, 0.5), Event(0.75, midi, False, 0.5)]
    got = {}
    for model in ("press", "pad"):
        monkeypatch.setattr(m, "FINGER_MODEL", model)
        ctl = m.perform(ev, 0.85, seed=1, vibrato=False, natural=False)
        out = m.simulate(ctl)
        y = np.asarray(out["radiated"], dtype=float)
        assert np.isfinite(y).all()
        seg = y[int(0.4 * en.FS_SIM) : int(0.72 * en.FS_SIM)]
        nfft = 1 << 21
        s = np.abs(np.fft.rfft(seg * np.hanning(seg.size), nfft))
        fr = np.fft.rfftfreq(nfft, 1 / en.FS_SIM)
        sel = np.flatnonzero((fr > 0.94 * f) & (fr < 1.06 * f))
        got[model] = (
            1200 * np.log2(fr[sel[np.argmax(s[sel])]] / f),
            10 * np.log10(np.mean(seg**2)),
        )
        assert ("finger_n" in out) == (model == "pad")
    assert abs(got["pad"][0] - got["press"][0]) < 5.0, got
    assert abs(got["pad"][1] - got["press"][1]) < 2.0, got


def test_a_string_caught_aside_returns_to_its_line(monkeypatch):
    """A finger landing on a sounding string seats it where it lies; ``pad.PAD_RETURN_S`` lets
    the holds return to the string's rest line, so the fingers hold nothing sideways once the bow
    has left (0: they keep the string aside, and the lift plucks it)."""
    ev = [Event(0.05, 64, True, 0.5), Event(0.56, 64, False, 0.5),
          Event(0.55, 66, True, 0.5), Event(1.05, 66, False, 0.5)]  # fmt: skip
    ev.sort(key=lambda e: (e.t_s, e.on))
    held, own = {}, pd.PAD_RETURN_S
    for ret in (own, 0.0):
        monkeypatch.setattr(pd, "PAD_RETURN_S", ret)
        ctl = vn.perform(ev, 1.4, seed=1, strokes=[(0.05, 1.05)], vibrato=False, natural=False)
        a, b = int(1.14 * en.FS_SIM), int(1.19 * en.FS_SIM)
        assert not np.any(ctl.bow_force_n[a:b] > 0.0)
        down = np.flatnonzero(ctl.finger_press[a:b].min(axis=0) > 0.9)
        assert down.size == 2
        grip = vn.simulate(ctl)["finger_n"][a:b, :, 2]
        held[ret] = np.abs(grip[:, down].mean(axis=0))
    assert own > 0.0
    assert held[own].max() < 0.02, held
    assert held[0.0].max() > 0.1, held
