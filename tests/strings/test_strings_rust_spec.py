"""An instrument as data (docs/strings/STRINGS_RUST_PLAN.md SR4): what Rust builds from the frozen
spec (config/strings/<instrument>/instrument.json, ``tutti.strings.spec``) against what
``<instrument>.simulate`` builds in Python, on the same controls, for arco (each instrument's own
bow, its thermal kernel from the frozen table), the point bow and the ribbon, torsion, the mute,
col legno tratto, pizzicato, snap pizzicato over the board and col legno battuto.

- The engine's model, field by field: all of it bit for bit but the body, whose step is faer's
  eigenbasis against numpy's (compared by its responses, as ``test_strings_rust_body.py``).
- The take run on each: to the engine test's tolerance (the bodies differ by ~1e-9), the viola's
  output stage included. The point bow's attack, the wood's friction (tratto) and the board's slaps
  are chaotic (the reference parts from itself with its controls one ulp up as it parts from the
  spec's take, up to ~100x per 5 ms), so those takes are compared only as far as they hold.
- A stale spec fails."""

from __future__ import annotations

import json

import numpy as np
import pytest

from tutti.strings import spec as sp
from tutti.strings.bass import bass as bs
from tutti.strings.viola import viola as va
from tutti.strings.violin import cello as ce
from tutti.strings.violin import engine as en
from tutti.strings.violin import violin as vn
from tutti.woodwind.air import Event

RTOL = 1e-6  # test_bowed_rust's
MODULES = {"violin": vn, "viola": va, "cello": ce, "bass": bs}
ENGINES = {name: getattr(m, "ENGINE", None) for name, m in MODULES.items()}
# a low and a high note per instrument
NOTES = {"violin": (67, 76), "viola": (60, 67), "cello": (50, 66), "bass": (40, 47)}
SLAP_S = 0.008  # test_bowed_rust's: the snaps compared to this far past the first slap

# (instrument, perform's articulation, simulate's options)
TAKES = {
    "violin arco": ("violin", {}, {}),
    "violin point": ("violin", {}, {"bow": "point"}),
    "violin no torsion": ("violin", {}, {"torsion": False}),
    "violin muted": ("violin", {}, {"mute_kg": vn.MUTE_KG}),
    "violin tratto": ("violin", {}, {"tratto": True}),
    "violin pizz": ("violin", {"pizz": [(0.0, 1.0)]}, {}),
    "violin snap": ("violin", {"snap": [(0.0, 1.0)]}, {}),
    "violin battuto": ("violin", {"battuto": [(0.0, 1.0)]}, {}),
    "viola arco": ("viola", {}, {}),
    "viola muted": ("viola", {}, {"mute_kg": va.MUTE_KG}),
    "viola pizz": ("viola", {"pizz": [(0.0, 1.0)]}, {}),
    "viola snap": ("viola", {"snap": [(0.0, 1.0)]}, {}),
    "viola battuto": ("viola", {"battuto": [(0.0, 1.0)]}, {}),
    "cello arco": ("cello", {}, {}),
    "cello torsion": ("cello", {}, {"torsion": True}),
    "cello ribbon": ("cello", {}, {"bow": "ribbon"}),
    "cello muted": ("cello", {}, {"mute_kg": ce.MUTE_KG}),
    "cello tratto": ("cello", {}, {"tratto": True}),
    "cello pizz": ("cello", {"pizz": [(0.0, 1.0)]}, {}),
    "cello battuto": ("cello", {"battuto": [(0.0, 1.0)]}, {}),
    "bass arco": ("bass", {}, {}),
    "bass tratto": ("bass", {}, {"tratto": True}),
    "bass pizz": ("bass", {"pizz": [(0.0, 1.0)]}, {}),
    "bass snap": ("bass", {"snap": [(0.0, 1.0)]}, {}),
    "bass battuto": ("bass", {"battuto": [(0.0, 1.0)]}, {}),
}
# the chaotic takes compared this far past the first sound (s): the violin's point bow and tratto
# part by ~1e-8 within 5 ms of their first slips; the bass's tratto holds to 4e-12 through the
# first note, then the second note's slips grow it ~10x per 20 ms (1e-8 at 0.15 s, 1.5e-6 at end)
CHAOTIC = {"violin point": 0.005, "violin tratto": 0.005, "bass tratto": 0.15}


def _phrase(name: str, dur: float) -> list[Event]:
    m0, m1 = NOTES[name]
    return [Event(0.02, m0, True, 0.5), Event(dur / 2, m0, False), Event(dur / 2, m1, True, 0.7),
            Event(dur - 0.02, m1, False)]  # fmt: skip


def _controls(take: str):
    name, art, _ = TAKES[take]
    dur = 0.12 if "snap" in art else 0.25
    if art:  # one note (a stopped one for the snap, over the board)
        note = NOTES[name][1 if "snap" in art else 0]
        ev = [Event(0.03, note, True, 0.6), Event(0.3, note, False)]
    else:
        ev = _phrase(name, dur)
    return MODULES[name].perform(ev, dur, seed=12, **art)


def _reference(monkeypatch: pytest.MonkeyPatch, name: str, ctl, **kw) -> dict:
    """``<instrument>.simulate`` with the engine forced to Rust through ``engine_rust`` (the
    model built in Python: ``ENGINE`` "rust-direct", not the spec's route)."""
    orig = en.simulate
    m = MODULES[name]
    monkeypatch.setattr(en, "simulate", lambda *a, **k: orig(*a, **{**k, "engine": "rust"}))
    if hasattr(m, "ENGINE"):
        monkeypatch.setattr(m, "ENGINE", "rust-direct")
    try:
        return m.simulate(ctl, **kw)
    finally:
        monkeypatch.setattr(en, "simulate", orig)
        if hasattr(m, "ENGINE"):
            monkeypatch.setattr(m, "ENGINE", ENGINES[name])


def _python_model(monkeypatch: pytest.MonkeyPatch, name: str, ctl, **kw) -> dict:
    """The model ``engine_rust`` hands the engine for ``<instrument>.simulate``'s take."""
    import tutti_engines

    got = {}
    real = tutti_engines.bowed_run

    def grab(*a, **k):
        got["model"] = json.loads(a[0])
        return real(*a, **k)

    monkeypatch.setattr(tutti_engines, "bowed_run", grab)
    try:
        _reference(monkeypatch, name, ctl, **kw)
    finally:
        monkeypatch.setattr(tutti_engines, "bowed_run", real)
    return got["model"]


def _transfer(lam, beta, c, z) -> np.ndarray:
    """sum_j c_j beta_j / (z - lam_j): the step's response per held force."""
    return ((c * beta)[None, :] / (z[:, None] - lam[None, :])).sum(axis=1)


def _cx(d: dict, re: str, im: str) -> np.ndarray:
    return np.asarray(d[re]) + 1j * np.asarray(d[im])


def _same_body(py: dict, rs: dict, k: float) -> None:
    """The two steps' responses (their eigenbases differ), as ``test_strings_rust_body.py``."""
    z = np.exp(2j * np.pi * np.geomspace(20.0, 20_000.0, 400) * k)
    lam_p, lam_r = _cx(py, "lam_re", "lam_im"), _cx(rs, "lam_re", "lam_im")
    beta_p, beta_r = _cx(py, "beta_re", "beta_im"), _cx(rs, "beta_re", "beta_im")
    pairs = {
        "admittance": ((_cx(py, "cw_re", "cw_im"), beta_p), (_cx(rs, "cw_re", "cw_im"), beta_r)),
        "radiativity": ((_cx(py, "cp_re", "cp_im"), beta_p), (_cx(rs, "cp_re", "cp_im"), beta_r)),
    }
    vp, vr = py.get("vertical"), rs.get("vertical")
    assert (vp is None) == (vr is None)
    if vp is not None:
        bvp, bvr = _cx(vp, "beta_re", "beta_im"), _cx(vr, "beta_re", "beta_im")
        cvp, cvr = _cx(vp, "cw_re", "cw_im"), _cx(vr, "cw_re", "cw_im")
        cw_p, cw_r = pairs["admittance"][0][0], pairs["admittance"][1][0]
        pairs |= {
            "h per v": ((cw_p, bvp), (cw_r, bvr)),
            "v per h": ((cvp, beta_p), (cvr, beta_r)),
            "v per v": ((cvp, bvp), (cvr, bvr)),
        }
        scale = max(abs(vp["y_hh"]), abs(vp["y_vv"]))
        for key in ("y_hh", "y_hv", "y_vh", "y_vv"):
            assert abs(vr[key] - vp[key]) <= 1e-10 * scale, key
    for what, ((c_p, b_p), (c_r, b_r)) in pairs.items():
        hp, hr = _transfer(lam_p, b_p, c_p, z), _transfer(lam_r, b_r, c_r, z)
        err = float(np.max(np.abs(hr - hp)) / np.max(np.abs(hp)))
        assert err < 1e-8, f"the body's {what}: {err:.2e}"
    assert abs(rs["dp"] - py["dp"]) <= 1e-14 * abs(py["dp"])
    assert abs(rs["y0"] - py["y0"]) <= 1e-10 * abs(py["y0"])


@pytest.mark.parametrize("take", list(TAKES))
def test_the_specs_model_is_the_instruments(take: str, monkeypatch: pytest.MonkeyPatch) -> None:
    name, _, kw = TAKES[take]
    ctl = _controls(take)
    py = _python_model(monkeypatch, name, ctl, **kw)
    rs = sp.model(name, ctl, **kw)
    _same_body(py.pop("body"), rs.pop("body"), py["k"])
    law = ((py.get("bow") or {}).get("thermal") or {}).get("law")
    if law is not None:  # the law's unused parameters: Rust writes its defaults
        for key in ("fall_k", "knee", "norm", "scale"):
            law.setdefault(key, 0.0)
    # JSON's round trip: tuples as lists, the same floats
    assert json.loads(json.dumps(py)) == rs


def _agree(ref: dict, got: dict, until: int | None = None) -> None:
    assert set(ref) == set(got)
    for k, a in ref.items():
        a, b = np.asarray(a), np.asarray(got[k])
        assert a.shape == b.shape, k
        if k == "pluck_release":
            if until is not None:
                a, b = a[a[:, 0] < until], b[b[:, 0] < until]
            np.testing.assert_array_equal(a, b)
            continue
        a, b = a[:until], b[:until]
        peak = float(np.max(np.abs(a))) if a.size else 0.0
        err = float(np.max(np.abs(a - b), initial=0.0))
        assert err <= RTOL * max(peak, 1e-300), f"{k}: {err / max(peak, 1e-300):.2e} of the peak"


@pytest.mark.parametrize("take", list(TAKES))
def test_the_specs_take_is_the_instruments(take: str, monkeypatch: pytest.MonkeyPatch) -> None:
    name, art, kw = TAKES[take]
    ctl = _controls(take)
    ref = _reference(monkeypatch, name, ctl, **kw)
    got = sp.simulate(name, ctl, **kw)
    until = None
    if take in CHAOTIC:
        sound = np.flatnonzero(np.abs(ref["radiated"]) > 0.0)[0]
        until = int(sound + CHAOTIC[take] * en.FS_SIM)
    if "snap" in art:
        hit = np.flatnonzero(ref["board_n"] > 0.0)
        assert hit.size, "it never slapped"
        until = int(hit[0] + SLAP_S * en.FS_SIM)
    _agree(ref, got, until)


def _same(ref: dict, got: dict) -> None:
    assert set(ref) == set(got)
    for k, a in ref.items():
        np.testing.assert_array_equal(np.asarray(got[k]), np.asarray(a), err_msg=k)


@pytest.mark.parametrize("take", list(TAKES))
def test_the_played_take_is_the_direct_one(take: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """``spec.play`` (the spec built live, the kernel from the table, numpy's body step) is the
    take ``engine_rust`` builds from ``<instrument>.simulate``, bit for bit, chaos and all."""
    name, _, kw = TAKES[take]
    ctl = _controls(take)
    _same(_reference(monkeypatch, name, ctl, **kw), sp.play(name, ctl, **kw))


@pytest.mark.parametrize(
    "take",
    ["violin arco", "violin snap", "viola arco", "viola muted", "cello arco", "cello battuto",
     "bass snap", "bass tratto"],
)  # fmt: skip
def test_the_instruments_play_the_spec_route(take: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """``<instrument>.simulate`` with its ``ENGINE`` "rust" plays ``spec.play``."""
    name, _, kw = TAKES[take]
    m = MODULES[name]
    assert m.ENGINE == "rust"
    ctl = _controls(take)
    called = []
    real = sp.play
    monkeypatch.setattr(sp, "play", lambda *a, **k: called.append(a[0]) or real(*a, **k))
    got = m.simulate(ctl, **kw)
    assert called == [name]
    _same(_reference(monkeypatch, name, ctl, **kw), got)


def test_a_studys_patch_plays(monkeypatch: pytest.MonkeyPatch) -> None:
    """Module constants a study patches at run time play on the spec's route: the cello's hair
    (its ``FRICTION`` wouldn't do: the thermal law ``g04`` doesn't read it, on either path), the
    bass's and viola's body draws and the ensemble's violin body (the body's step follows the
    body)."""
    for name, attr, value in (
        ("cello", "HAIR_K_N_M", ce.HAIR_K_N_M * 0.7),
        ("bass", "BODY_UNIT", bs.BODY_UNIT + 1),
        ("viola", "BODY_UNIT", va.BODY_UNIT + 1),
        ("violin", "BODY_VIOLIN", "Klimke"),
    ):
        ctl = _controls(f"{name} arco")
        # the direct path first, before and after (a body cached under the old setting shows;
        # the route rebuilds the viola's, so it would hide one)
        before = _reference(monkeypatch, name, ctl)
        monkeypatch.setattr(MODULES[name], attr, value)
        ref = _reference(monkeypatch, name, ctl)
        assert not np.array_equal(ref["radiated"], before["radiated"]), (name, attr)
        _same(ref, MODULES[name].simulate(ctl))
        monkeypatch.undo()


def test_a_stale_kernel_table_is_fitted_live(monkeypatch: pytest.MonkeyPatch) -> None:
    """A table whose key no longer holds is not read: the module's own fit plays."""
    ctl = _controls("cello arco")
    ref = _reference(monkeypatch, "cello", ctl)  # fits the kernel (cached for play's fit)
    monkeypatch.setattr(sp, "_thermal_key", lambda *a: "stale")
    read = []
    real = sp._frozen_table
    monkeypatch.setattr(sp, "_frozen_table", lambda n: read.append(n) or real(n))
    _same(ref, sp.play("cello", ctl))
    assert read == ["cello"]


def test_what_the_spec_cant_hold_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    """``play`` refuses what the spec doesn't hold (the instruments then play the direct path):
    a bow kind outside the spec, the violin's speed-scale study."""
    ctl = _controls("violin arco")
    with pytest.raises(sp.Unrepresentable, match="full_static"):
        sp.play("violin", ctl, bow="full_static")
    monkeypatch.setattr(vn, "THERMAL_SPEED_SCALE", 1.5)
    with pytest.raises(sp.Unrepresentable, match="THERMAL_SPEED_SCALE"):
        sp.play("violin", ctl)


def test_unit_and_law_play_the_direct_path(monkeypatch: pytest.MonkeyPatch) -> None:
    """A body draw or a radiation law isn't in the spec: ``simulate`` plays ``engine_rust``."""
    monkeypatch.setattr(sp, "play", lambda *a, **k: pytest.fail("the spec's route"))
    ctl = _controls("cello arco")
    assert ce.simulate(ctl, unit=ce.BODY_UNIT)["radiated"].size


@pytest.mark.parametrize("name", list(MODULES))
def test_the_frozen_spec_is_the_instrument(name: str) -> None:
    """The frozen spec is the instrument as its module plays it today, its kernel table's key
    holding (re-freeze: ``python -m tutti.strings.spec --freeze <name>``)."""
    frozen = json.loads(sp.text(name))
    fresh = json.loads(json.dumps(sp.spec(name)))
    ft, tt = frozen.pop("thermal"), fresh.pop("thermal")
    assert fresh == frozen, f"{name}: the spec is stale; re-freeze it"
    if tt is None:
        assert ft is None
        return
    assert ft["kernel"] == tt["kernel"]
    assert ft["key"] == sp._thermal_key(tt["kernel"], sp.SPEEDS_CM), f"{name}: the kernel's key"
    assert ft["speeds_cm"] == list(sp.SPEEDS_CM)
