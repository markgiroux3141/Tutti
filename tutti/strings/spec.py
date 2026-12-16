"""The four bowed strings as data (docs/strings/STRINGS_RUST_PLAN.md SR4).

``freeze(name)`` writes config/strings/<name>/instrument.json: the instrument as its module plays it
today, each part as the module's own builders make it (the strings' ``fd.build`` arguments, the
body's modes from its construction call, the contacts, each bow, the struck bow's step, the board,
the mute, the stopping finger as a body, the output stage), each section with its ``source``: the
Python symbol it came from, whose comments carry the citations. The one fit made per take, the
bow's thermal kernel (an NNLS fit at the take's bowing speed), is frozen as a table by speed. Rust
(crates/tutti-strings ``spec``)
builds the engine's model from the spec and a take's options; ``simulate`` runs a take of the
frozen spec through it (``tutti_engines.strings_run``, the body's step faer's, cached per process)
with ``<instrument>.simulate``'s arguments and outputs.

``play`` (SR5) is the instruments' own route (``<instrument>.simulate`` with ``ENGINE`` "rust"):
the spec built live from the module as it stands (~20-70 ms), so a study's patched constants play;
only the thermal kernel is read from the frozen table, while its key holds; the body's step is
numpy's, so the take is ``engine_rust``'s bit for bit. What the spec can't hold (a body draw, a
radiation law, a bow kind or study setting outside it) plays ``engine_rust`` directly.

    uv run python -m tutti.strings.spec --freeze violin viola cello bass

The freeze reuses a spec's kernel table while its key holds (thermal.py's source, the kernel's
arguments, the speeds); a new table is ~150 fits of ~12 s per instrument, run on ``--workers``.
``tests/strings/test_strings_rust_spec.py`` fails on a stale spec.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import inspect
import json
import math
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from tutti.strings.violin import body as bd
from tutti.strings.violin import engine as en
from tutti.strings.violin import fd
from tutti.strings.violin import thermal as th

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config" / "strings"
MODULES = {
    "violin": "tutti.strings.violin.violin",
    "viola": "tutti.strings.viola.viola",
    "cello": "tutti.strings.violin.cello",
    "bass": "tutti.strings.bass.bass",
}
# the thermal kernel's bow speeds (cm/s): a take's median bowing speed rounded to 1 cm/s, at least
# 2 (``<instrument>.bow_model``); a take beyond the table is refused (freeze a wider one)
SPEEDS_CM = tuple(range(2, 151))


def path(name: str) -> Path:
    return CONFIG / name / "instrument.json"


def _module(name: str):
    return importlib.import_module(MODULES[name])


class Unrepresentable(ValueError):
    """The instrument's live state has something the spec can't hold (a study's setting)."""


_NOT_FITTED = SimpleNamespace(what="a thermal kernel recorded, not fitted (spec.play)")


def _spy(owner, attr: str, make, call: bool = True):
    """``make()`` with ``owner.attr`` recording each call's arguments (defaults applied);
    ``call`` False: not calling it (returning ``_NOT_FITTED``)."""
    real = getattr(owner, attr)
    sig = inspect.signature(real)
    calls = []

    def f(*a, **kw):
        b = sig.bind(*a, **kw)
        b.apply_defaults()
        calls.append(dict(b.arguments))
        return real(*a, **kw) if call else _NOT_FITTED

    setattr(owner, attr, f)
    try:
        out = make()
    finally:
        setattr(owner, attr, real)
    return calls, out


def _grids(make) -> list[dict]:
    """The strings ``make`` builds, as ``fd.build``'s arguments (``grid::StringSpec``)."""
    calls, _ = _spy(fd, "build", make)
    out = []
    for a in calls:
        assert float(a["fs"]) == float(en.FS_SIM), a["fs"]
        out.append({
            "length_m": float(a["length_m"]),
            "tension_n": float(a["tension_n"]),
            "rho_l": float(a["rho_a"]),
            "ei": float(a["ei"]),
            "t60": [float(v) for v in a["t60"]],
            "h_scale": float(a["h_scale"]),
        })  # fmt: skip
    return out


def _body(make) -> tuple[dict, en.Body]:
    """The body ``make`` builds, as ``modal::BodySpec`` (from its one construction call), and
    the body itself."""
    calls = []

    def direct():
        c, out = _spy(bd, "direct_state_space", make)
        calls.extend(("direct_state_space", a) for a in c)
        return out

    c, built = _spy(bd, "state_space", direct)
    calls.extend(("state_space", a) for a in c)
    assert len(calls) == 1, [c[0] for c in calls]
    kind, a = calls[0]
    vt = a.get("vertical")
    spec = {
        "modes": [
            {
                "name": m.name,
                "f_hz": float(m.f_hz),
                "q": float(m.q),
                "mass_kg": float(m.mass_kg),
                "area_m2": float(m.area_m2),
            }
            for m in a["modes"]
        ],  # fmt: skip
        "bridge": None,
        "vertical": None
        if vt is None
        else {
            "gains": [float(g) for g in vt.gains],
            "bounce_kg": float(vt.bounce_kg),
            "bounce_hz": float(vt.bounce_hz),
            "bounce_q": float(vt.bounce_q),
        },
        "mute": None,
        "distance_m": float(a.get("distance_m", 1.0)),
    }
    if kind == "state_space":
        s = a["spec"]
        spec["bridge"] = {
            "mass_kg": float(s.bridge_mass_kg),
            "f_hz": float(s.bridge_f_hz),
            "q": float(s.bridge_q),
        }
    return spec, built


def _leans(name: str, body: dict) -> tuple[int, list[list[float]], list[list[float]]]:
    """(the unit, each mode's lean b as [x, y, z] m^2, each mode's order-2 lean c as [V, T, R,
    S, U] m^2 or none where the law has no order 2) for the body ``body`` (``_body``'s): the
    instrument's own draw on the modes the spec holds (``directivity_kinds.Kind.default_unit``,
    the instrument's law; ``directivity.leans2``, docs/rooms/SECOND_ORDER_PLAN.md SO3)."""
    from tutti.strings import directivity_kinds as dk
    from tutti.strings.violin import directivity as dv

    k = dk.kind(name)
    unit = k.default_unit()
    lw = dv.law(name)
    modes = [
        bd.Mode(m["name"], m["f_hz"], m["q"], m["mass_kg"], m["area_m2"]) for m in body["modes"]
    ]
    b, a = dv.leans(modes, unit, lw, stream=k.stream)
    c = dv.leans2(modes, unit, lw, a, stream=k.stream) if lw.second_order else np.zeros((0, 5))
    return unit, [[float(x) for x in row] for row in b], [[float(x) for x in row] for row in c]


def _friction(f: en.Friction) -> dict:
    return {"mu_s": float(f.mu_s), "mu_d": float(f.mu_d), "v0": float(f.v0_m_s)}


def _bow(bm: en.BowModel | None, friction: en.Friction) -> dict | None:
    """A bow kind (``engine.BowModel``) without its thermal kernel (the table's, by speed)."""
    if bm is None:
        return None
    hw = bm.hair_waves
    return {
        "width": float(bm.width_m),
        "max_points": int(bm.max_points),
        "hair_k": None if math.isinf(bm.hair_k_n_m) else float(bm.hair_k_n_m),
        "thermal": bm.thermal is not None,
        "law": None
        if bm.thermal is None
        else th.law_params(bm.thermal_law, friction.mu_s, friction.mu_d, friction.v0_m_s),
        "rosin_slip_v": float(bm.rosin_slip_v_m_s),
        "rosin_slip_exp": float(bm.rosin_slip_exp),
        "rosin_slip_cap": float(bm.rosin_slip_cap),
        "hair_waves": None
        if hw is None
        else {
            "z": float(hw.z_kg_s),
            "delays": [int(d) for d in hw.delays],
            "loss_a": float(hw.loss_a),
        },
        "flight_cool": None if math.isinf(bm.flight_cool) else float(bm.flight_cool),
    }


def _kernel_job(args) -> tuple[int, list[float], list[float], float, float]:
    """One speed's kernel (a worker's job): (cm/s, poles, residues, K s/m, the fit's rms)."""
    kw, cm = args
    kw = {key: tuple(v) if isinstance(v, list) else v for key, v in kw.items()}
    k = th.kernel(**kw, bow_speed_m_s=cm / 100)
    return cm, k.poles.tolist(), k.residues.tolist(), float(k.k_per_m_s), float(k.fit_rms)


def _thermal_key(kw: dict, speeds: tuple[int, ...]) -> str:
    h = hashlib.sha1(Path(th.__file__).read_bytes())
    h.update(json.dumps({"kw": kw, "speeds": list(speeds)}, sort_keys=True).encode())
    return h.hexdigest()


def _thermal(kw: dict, old: dict | None, workers: int, speeds=SPEEDS_CM) -> dict:
    """The kernel table at the bow's contact (``kw``: ``thermal.kernel``'s arguments but the
    speed), by speed; ``old`` reused if its key holds."""
    key = _thermal_key(kw, speeds)
    if old is not None and old.get("key") == key:
        return old
    jobs = [(kw, cm) for cm in speeds]
    if workers > 1:
        os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
        with ProcessPoolExecutor(workers) as ex:
            rows = list(ex.map(_kernel_job, jobs))
    else:
        rows = [_kernel_job(j) for j in jobs]
    rows.sort()
    poles = rows[0][1]
    assert all(r[1] == poles for r in rows)
    return {
        "key": key,
        "kernel": kw,
        "poles": poles,
        "speeds_cm": [r[0] for r in rows],
        "residues": [r[2] for r in rows],
        "k_per": [r[3] for r in rows],
        "fit_rms": [r[4] for r in rows],
        "source": "tutti.strings.violin.thermal.kernel (Woodhouse 2003's contact, NNLS lags)",
    }


def _striker(strike) -> dict:
    from tutti.strings.violin import engine_rust

    return engine_rust.striker(strike)


def spec(name: str, thermal: dict | None = None) -> dict:
    """The instrument ``name`` as data (``thermal``: its kernel table, None: the arguments only,
    ``"thermal": {"kernel": ...}``)."""
    return _build(name, thermal)[0]


def _build(name: str, thermal: dict | None = None, fit: bool = True) -> tuple[dict, dict]:
    """``spec``'s, and the instrument's bodies as it plays them ({vertical answer: en.Body});
    ``fit`` False: the bows' thermal kernels recorded but not fitted (``play``)."""
    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine_rust
    from tutti.strings.violin import pad as pd
    from tutti.strings.violin import violin as vn

    m = _module(name)
    mod = MODULES[name]
    violin = name == "violin"
    fingers = vn.fingers() if violin else (m.FINGER,) * 4
    strings = _grids(m.grids)
    # the stopping finger as a body: the fingertip, the press tracks read as its force, the
    # strings' stretch (their grids then built with room for the tension to rise). A take with
    # torsion, or with struck or snapped notes on the body's vertical answer, plays without it
    # (the clamp: ``spec::pad_for``, as the instruments' own ``simulate``).
    pad = None
    if m.FINGER_MODEL == "pad":
        if pd.VERTICAL_BODY:
            raise Unrepresentable("pad.VERTICAL_BODY: a study's setting isn't in the spec")
        pad = {
            "tip": engine_rust.pad_model(pd.pad(m)),
            "touch": pd.touch(m),
            "stretch": None,
            "room": math.sqrt(1 + pd.STRETCH_ROOM),  # (``pad.grids``')
        }
        if pd.STRETCH_ON[name]:
            pad["stretch"] = [[float(ea), float(cap)] for ea, cap in pd.stretch(m, pd.grids(m))]
    torsion = _grids(m.torsion_grids) if hasattr(m, "torsion_grids") else None
    if name == "viola":
        m._BODY_CACHE.clear()  # its construction call is what's captured
    body, body_v = _body(lambda: m.body(vertical=True))
    if name == "viola":
        m._BODY_CACHE.clear()
    flat, body_flat = _body(lambda: m.body(vertical=False))
    assert flat["vertical"] is None and {**body, "vertical": None} == flat, name
    # each mode's lean, the body's own draw (a take's channels W X Y Z, ``directions``), and its
    # order-2 lean where the law has one (V T R S U: nine channels)
    lean_unit, body["leans"], leans2 = _leans(name, body)
    if leans2:
        body["leans2"] = leans2
    speed_fn = vn.bowing_speed if violin else ce.bowing_speed
    still = speed_fn(SimpleNamespace(bow_v_m_s=np.zeros(1)))
    if violin and vn.THERMAL_SPEED_SCALE != 1.0:
        raise Unrepresentable("violin.THERMAL_SPEED_SCALE: a study's speed scale isn't in the spec")
    tratto = m.tratto_friction() if hasattr(m, "tratto_friction") else ce.tratto_friction()
    kinds, kernel_kw = {}, []
    for kind in dict.fromkeys((m.BOW, "ribbon", "point")):
        calls, bm = _spy(th, "kernel", lambda kind=kind: m.bow_model(kind, 0.2), call=fit)
        kernel_kw += [{k: v for k, v in c.items() if k != "bow_speed_m_s"} for c in calls]
        kinds[kind] = _bow(bm, m.FRICTION)
    kw = None
    if kernel_kw:
        kw = {k: list(v) if isinstance(v, tuple) else v for k, v in kernel_kw[0].items()}
        assert all({k: list(v) if isinstance(v, tuple) else v for k, v in c.items()} == kw
                   for c in kernel_kw)  # fmt: skip
    battuto_bow = ce.BATTUTO_BOW
    if name in ("violin", "viola"):
        strike, strike_src = m.struck_bow(), f"{mod}.struck_bow"
        setup = {"body_vertical": True, "c": 1.0, "board": True}
        struck, snap, board = setup, setup, m.BOARD
    elif name == "cello":
        strike = m.struck_bow() if battuto_bow else m.STRIKE
        strike_src = f"{mod}.{'struck_bow' if battuto_bow else 'STRIKE'}"
        struck = {"body_vertical": battuto_bow, "c": 1.0 if battuto_bow else None, "board": False}
        snap, board = None, None
    else:
        strike = m.struck_bow() if battuto_bow else ce.STRIKE
        strike_src = f"{mod}.struck_bow" if battuto_bow else "tutti.strings.violin.cello.STRIKE"
        struck = {"body_vertical": battuto_bow, "c": 1.0 if battuto_bow else None,
                  "board": bool(m.BATTUTO_BOARD)}  # fmt: skip
        snap, board = {"body_vertical": False, "c": 1.0, "board": True}, m.BOARD
    stick = None
    if violin and vn.STICK_GAIN_PER_N:
        from scipy import signal

        ba = [signal.iirpeak(f, vn.STICK_Q, fs=en.FS_SIM) for f in vn.STICK_MODES_HZ]
        stick = {
            "b": [list(map(float, b)) for b, _ in ba],
            "a": [list(map(float, a)) for _, a in ba],
            "gain": float(vn.STICK_GAIN_PER_N),
        }
    output = []
    if getattr(m, "CANCEL_HZ", None):
        from scipy import signal

        sos = signal.butter(2, m.CANCEL_HZ, "highpass", fs=en.FS_SIM, output="sos")
        output = [[float(v) for v in row] for row in sos]
    hand = getattr(m, "HAND", None)
    pk = m.PLUCK
    out = {
        "name": name,
        "fs": float(en.FS_SIM),
        "strings": strings,
        "torsion": torsion,
        "torsion_on": bool(getattr(m, "TORSION_ON", False)),
        "body": body,
        "mute": {"mass_kg": float(m.MUTE_KG), "f_hz": m.MUTE_F_HZ, "q": float(m.MUTE_Q)},
        "friction": _friction(m.FRICTION),
        "tratto_friction": _friction(tratto),
        "fingers": [
            {
                "k": f.k_n_m,
                "r": f.r_n_s_m,
                "width": f.width_m,
                "clamp_from": f.clamp_from,
                "pulp_r": f.pulp_r_n_s_m,
                "pulp_offset": f.pulp_offset_m,
                "pulp_width": f.pulp_width_m,
            }
            for f in fingers
        ],  # fmt: skip
        "pad": pad,
        "bow_width": float(vn.BOW_WIDTH_M if violin else 0.0),
        "bow": {"default": m.BOW, "kinds": kinds},
        "speed_when_still": float(still),
        "thermal": thermal if thermal is not None else (None if kw is None else {"kernel": kw}),
        "pluck": {
            "k": pk.k_n_m,
            "r": pk.r_n_s_m,
            "width": pk.width_m,
            "slip_s": pk.slip_s,
            "angle": pk.angle_rad,
            "snap": pk.snap,
        },  # fmt: skip
        "stick": stick,
        "hand": None
        if hand is None
        else {"mass": float(hand.mass_kg), "k": float(hand.k_n_m), "r": float(hand.r_n_s_m)},
        "strike": _striker(strike),
        "board": None
        if board is None
        else {
            "end": float(board.end_m),
            "end_height": [float(v) for v in board.end_height_m],
            "nut_height": [float(v) for v in board.nut_height_m],
            "k": float(board.k_n_m2),
            "r": float(board.r_n_s_m2),
        },
        # (the pad's takes: the vertical polarization private to the finger, spec::build's)
        "vertical_c": vn.VERTICAL_C if violin else None,
        "struck": struck,
        "snap": snap,
        "output": output,
    }
    out["sources"] = {
        "strings": f"{mod}.grids (fd.build's arguments)",
        "torsion": None if torsion is None else f"{mod}.torsion_grids",
        "body": f"{mod}.body (its modes, bridge and vertical answer)",
        "body.leans": f"tutti.strings.violin.directivity.leans (unit {lean_unit}, the stream "
        f"'{name} leans', config/strings/{name}/directivity.json)",
        "body.leans2": f"tutti.strings.violin.directivity.leans2 (unit {lean_unit}, the stream "
        f"'{name} leans order 2', config/strings/{name}/directivity.json's order2)"
        if "leans2" in body
        else None,
        "mute": f"{mod}.MUTE_KG / MUTE_F_HZ / MUTE_Q",
        "friction": f"{mod}.FRICTION",
        "tratto_friction": f"{mod}.tratto_friction" if hasattr(m, "tratto_friction")
        else "tutti.strings.violin.cello.tratto_friction",
        "fingers": "tutti.strings.violin.violin.fingers" if violin else f"{mod}.FINGER",
        "pad": None if pad is None
        else f"tutti.strings.violin.pad (pad, touch, stretch) on {mod}.FINGER_MODEL",
        "bow": f"{mod}.bow_model, {mod}.BOW",
        "speed_when_still": f"{(vn if violin else ce).__name__}.bowing_speed",
        "pluck": f"{mod}.PLUCK",
        "stick": "tutti.strings.violin.violin.STICK_*" if stick else None,
        "hand": f"{mod}.HAND" if hand is not None else None,
        "strike": strike_src,
        "board": f"{mod}.BOARD" if board is not None else None,
        "struck / snap / vertical_c": f"{mod}.simulate (its articulations' set-ups)",
        "output": f"{mod}.CANCEL_HZ (a 2nd-order Butterworth high-pass)" if output else None,
    }  # fmt: skip
    return out, {True: body_v, False: body_flat}


def freeze(name: str, workers: int = 8) -> Path:
    """Writes config/strings/<name>/instrument.json (the kernel table reused if its key holds)."""
    p = path(name)
    old = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    s = spec(name)
    kw = None if s["thermal"] is None else s["thermal"]["kernel"]
    if kw is not None:
        s["thermal"] = _thermal(kw, old.get("thermal"), workers)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(s, indent=1) + "\n", encoding="utf-8", newline="\n")
    return p


_TEXT: dict[str, tuple[float, str]] = {}


def text(name: str) -> str:
    """The frozen spec's JSON (re-read when the file changes)."""
    p = path(name)
    mt = p.stat().st_mtime
    if name not in _TEXT or _TEXT[name][0] != mt:
        _TEXT[name] = (mt, p.read_text(encoding="utf-8"))
    return _TEXT[name][1]


NH = 4  # the four instruments' strings


def _take(
    ctl: en.Controls, torsion, bow, mute_kg, tratto, probes, directions=False, order=2
) -> str:
    if order not in (1, 2):
        raise ValueError(f"order {order}: 1 (W X Y Z, today's) or 2 (nine where the body has)")
    return json.dumps({
        "torsion": torsion,
        "bow": bow,
        "mute_kg": float(mute_kg),
        "tratto": bool(tratto),
        "directions": bool(directions),
        "first_order": order == 1,
        "strikes": [
            (int(i), int(s), float(x), float(v))
            for i, s, x, v in (ctl.strikes or ())
            if int(i) >= 0
        ],
        "scales": [(int(i), int(s), float(f)) for i, s, f in (ctl.state_scale or ())],
        "probes": [int(p) for p in probes],
    })  # fmt: skip


def _engines():
    from tutti.core import engines

    engines.check_build()
    import tutti_engines

    return tutti_engines


def simulate(
    name: str,
    ctl: en.Controls,
    torsion: bool | None = None,
    bow: str | None = None,
    mute_kg: float = 0.0,
    tratto: bool = False,
    probes: tuple[int, ...] = (),
    directions: bool = False,
    order: int = 2,
) -> dict[str, np.ndarray]:
    """A take of the frozen instrument ``name`` in Rust: ``<instrument>.simulate``'s options and
    outputs (``torsion`` / ``bow`` None: the instrument's own). ``directions``: the sound's
    channels beside it, ``channels`` (W X Y Z, and V T R S U where the body has order-2 leans;
    ``order`` 1: the four alone, today's to the bit)."""
    from tutti.strings.violin import engine_rust

    take = _take(ctl, torsion, bow, mute_kg, tratto, probes, directions, order)
    out = _engines().strings_run(
        text(name), take, *engine_rust.controls(ctl, NH), **engine_rust.pad_controls(ctl)
    )
    npk = 0 if ctl.pluck_string is None else ctl.pluck_string.shape[1]
    return engine_rust.outputs(out, ctl.bow_v_m_s.size, NH, len(probes), npk)


def model(
    name: str,
    ctl: en.Controls,
    torsion: bool | None = None,
    bow: str | None = None,
    mute_kg: float = 0.0,
    tratto: bool = False,
    probes: tuple[int, ...] = (),
    directions: bool = False,
    order: int = 2,
) -> dict:
    """The engine's model Rust builds for ``simulate``'s take (``engine_rust``'s shape)."""
    from tutti.strings.violin import engine_rust

    take = _take(ctl, torsion, bow, mute_kg, tratto, probes, directions, order)
    return json.loads(
        _engines().strings_model(
            text(name), take, *engine_rust.controls(ctl, NH), **engine_rust.pad_controls(ctl)
        )
    )


# -- the instruments' route (SR5): ``<instrument>.simulate`` with ``ENGINE`` "rust" plays through
# ``play``. The spec is built live from the module as it stands (a study's patched constants play),
# the thermal kernel comes from the frozen table while its key holds (else it is fitted, as the
# module would), and the body's step is numpy's (``engine_rust.body_model``): the take is the one
# ``engine_rust`` builds from ``<instrument>.simulate``, bit for bit
# (tests/strings/test_strings_rust_spec.py). What the spec can't hold raises ``Unrepresentable``,
# and the instrument plays its direct path.

_FROZEN: dict[str, tuple[float, dict | None]] = {}


def _frozen_table(name: str) -> dict | None:
    """The frozen spec's kernel table (re-read when the file changes); None without a file."""
    p = path(name)
    if not p.exists():
        return None
    mt = p.stat().st_mtime
    if name not in _FROZEN or _FROZEN[name][0] != mt:
        _FROZEN[name] = (mt, json.loads(text(name)).get("thermal"))
    return _FROZEN[name][1]


def _kernel_row(name: str, m, s: dict, ctl: en.Controls, kind: str) -> dict | None:
    """The take's thermal kernel as a one-speed table: the frozen table's row while its key
    holds, else the module's own fit (``bow_model``, cached per process as the direct path's)."""
    b = s["bow"]["kinds"][kind]
    kw = (s["thermal"] or {}).get("kernel")
    if b is None or not b["thermal"] or kw is None:
        return None
    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import violin as vn

    speed = (vn if name == "violin" else ce).bowing_speed(ctl)
    cm = int(round(max(round(float(speed), 2), 0.02) * 100))
    old = _frozen_table(name)
    if old is not None and old.get("key") == _thermal_key(kw, SPEEDS_CM) and cm in old["speeds_cm"]:
        i = old["speeds_cm"].index(cm)
        res, k_per, poles = old["residues"][i], old["k_per"][i], old["poles"]
    else:
        k = m.bow_model(kind, speed).thermal
        k_per = float(k.k_per_m_s or th.kelvin_per_m_s())  # as engine_rust.simulate
        res, poles = k.residues.tolist(), k.poles.tolist()
    return {"poles": poles, "speeds_cm": [cm], "residues": [res], "k_per": [k_per]}


def _play(
    name, ctl, torsion, bow, mute_kg, tratto, probes, directions=False, order=2
) -> tuple[str, str, str | None]:
    """(the live spec, the take, numpy's body step) as JSON, for ``strings_run``; with
    ``directions`` the step None: Rust's own, which carries the channels' output rows (numpy's
    doesn't: the take agrees with ``engine_rust``'s to the steps' round-off, not bit for bit)."""
    from tutti.strings.violin import engine_rust

    m = _module(name)
    s, bodies = _build(name, fit=False)
    kind = "ribbon" if tratto else s["bow"]["default"] if bow is None else bow
    if kind not in s["bow"]["kinds"]:
        raise Unrepresentable(f"{name}: the bow {kind!r} isn't in the spec")
    s["thermal"] = _kernel_row(name, m, s, ctl, kind)
    # the take's body as spec::build makes it: the vertical answer where its articulation
    # drives the body, the take's mute
    struck = any(int(e[0]) >= 0 for e in (ctl.strikes or ()))
    snapped = (
        ctl.pluck_string is not None
        and ctl.pluck_angle is not None
        and bool(np.any(np.asarray(ctl.pluck_angle) != 0.0))
    )
    active = [st for on, st in ((struck, s["struck"]), (snapped, s["snap"])) if on and st]
    vertical = any(a["body_vertical"] for a in active)
    body = bd.with_mute(bodies[vertical], mute_kg, s["mute"]["f_hz"], s["mute"]["q"])
    step = None if directions else engine_rust.body_model(body, 1.0 / s["fs"], vertical)
    take = _take(ctl, torsion, bow, mute_kg, tratto, probes, directions, order)
    return json.dumps(s), take, None if step is None else json.dumps(step)


def play(
    name: str,
    ctl: en.Controls,
    torsion: bool | None = None,
    bow: str | None = None,
    mute_kg: float = 0.0,
    tratto: bool = False,
    probes: tuple[int, ...] = (),
    directions: bool = False,
    order: int = 2,
) -> dict[str, np.ndarray]:
    """A take of the instrument ``name`` as its module stands, in Rust (``simulate``'s options
    and outputs); raises ``Unrepresentable`` for what the spec can't hold."""
    from tutti.strings.violin import engine_rust

    s, take, body = _play(name, ctl, torsion, bow, mute_kg, tratto, probes, directions, order)
    out = _engines().strings_run(
        s, take, *engine_rust.controls(ctl, NH), body=body, **engine_rust.pad_controls(ctl)
    )
    npk = 0 if ctl.pluck_string is None else ctl.pluck_string.shape[1]
    return engine_rust.outputs(out, ctl.bow_v_m_s.size, NH, len(probes), npk)


def play_model(
    name: str,
    ctl: en.Controls,
    torsion: bool | None = None,
    bow: str | None = None,
    mute_kg: float = 0.0,
    tratto: bool = False,
    probes: tuple[int, ...] = (),
    directions: bool = False,
    order: int = 2,
) -> dict:
    """The engine's model ``play`` runs (``engine_rust``'s shape)."""
    from tutti.strings.violin import engine_rust

    s, take, body = _play(name, ctl, torsion, bow, mute_kg, tratto, probes, directions, order)
    return json.loads(
        _engines().strings_model(
            s, take, *engine_rust.controls(ctl, NH), body=body, **engine_rust.pad_controls(ctl)
        )
    )


def pad_forces(name: str, ctl: en.Controls) -> en.Controls:
    """``ctl`` with the fingers' forces as Rust reads them from the press tracks (``pad::forces``
    on the live spec's pad: what ``play`` runs when ``ctl`` has none)."""
    import dataclasses

    from tutti.strings.violin import engine_rust

    s = _build(name, fit=False)[0]
    s["thermal"] = None
    n, nf = ctl.finger_x_m.shape
    x, f, v = _engines().strings_pad_forces(
        json.dumps(s),
        nf,
        engine_rust._flat(ctl.finger_string, n, nf, np.int64),
        engine_rust._flat(ctl.finger_x_m, n, nf),
        engine_rust._flat(ctl.finger_press, n, nf),
    )
    return dataclasses.replace(
        ctl,
        finger_x_m=x.reshape(n, nf),
        finger_force_n=f.reshape(n, nf),
        finger_v_m_s=v.reshape(n, nf),
    )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--freeze", nargs="+", choices=list(MODULES), required=True)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    for name in a.freeze:
        print(freeze(name, a.workers))


if __name__ == "__main__":
    main()
