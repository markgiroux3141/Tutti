"""The four bowed strings as data (docs/strings/STRINGS_RUST_PLAN.md SR4).

``freeze(name)`` writes config/strings/<name>/instrument.json: the instrument as its module plays it
today, each part as the module's own builders make it (the strings' ``fd.build`` arguments, the
body's modes from its construction call, the contacts, each bow, the struck bow's step, the board,
the mute, the output stage), each section with its ``source``: the Python symbol it came from,
whose comments carry the citations. The one fit made per take, the bow's thermal kernel (an NNLS fit
at the take's bowing speed), is frozen as a table by speed. Rust (crates/tutti-strings ``spec``)
builds the engine's model from the spec and a take's options; ``simulate`` runs a take through it
(``tutti_engines.strings_run``) with ``<instrument>.simulate``'s arguments and outputs.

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


def _spy(owner, attr: str, make):
    """``make()`` with ``owner.attr`` recording each call's arguments (defaults applied)."""
    real = getattr(owner, attr)
    sig = inspect.signature(real)
    calls = []

    def f(*a, **kw):
        b = sig.bind(*a, **kw)
        b.apply_defaults()
        calls.append(dict(b.arguments))
        return real(*a, **kw)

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


def _body(make) -> dict:
    """The body ``make`` builds, as ``modal::BodySpec`` (from its one construction call)."""
    calls = []

    def direct():
        c, out = _spy(bd, "direct_state_space", make)
        calls.extend(("direct_state_space", a) for a in c)
        return out

    c, _ = _spy(bd, "state_space", direct)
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
    return spec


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
    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import violin as vn

    m = _module(name)
    mod = MODULES[name]
    violin = name == "violin"
    fingers = vn.fingers() if violin else (m.FINGER,) * 4
    strings = _grids(m.grids)
    torsion = _grids(m.torsion_grids) if hasattr(m, "torsion_grids") else None
    if name == "viola":
        m._BODY_CACHE.clear()  # its construction call is what's captured
    body = _body(lambda: m.body(vertical=True))
    if name == "viola":
        m._BODY_CACHE.clear()
    flat = _body(lambda: m.body(vertical=False))
    assert flat["vertical"] is None and {**body, "vertical": None} == flat, name
    speed_fn = vn.bowing_speed if violin else ce.bowing_speed
    still = speed_fn(SimpleNamespace(bow_v_m_s=np.zeros(1)))
    if violin:
        assert vn.THERMAL_SPEED_SCALE == 1.0, "a study's speed scale isn't frozen"
    tratto = m.tratto_friction() if hasattr(m, "tratto_friction") else ce.tratto_friction()
    kinds, kernel_kw = {}, []
    for kind in dict.fromkeys((m.BOW, "ribbon", "point")):
        calls, bm = _spy(th, "kernel", lambda kind=kind: m.bow_model(kind, 0.2))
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
        "vertical_c": vn.VERTICAL_C if violin else None,
        "struck": struck,
        "snap": snap,
        "output": output,
    }
    out["sources"] = {
        "strings": f"{mod}.grids (fd.build's arguments)",
        "torsion": None if torsion is None else f"{mod}.torsion_grids",
        "body": f"{mod}.body (its modes, bridge and vertical answer)",
        "mute": f"{mod}.MUTE_KG / MUTE_F_HZ / MUTE_Q",
        "friction": f"{mod}.FRICTION",
        "tratto_friction": f"{mod}.tratto_friction" if hasattr(m, "tratto_friction")
        else "tutti.strings.violin.cello.tratto_friction",
        "fingers": "tutti.strings.violin.violin.fingers" if violin else f"{mod}.FINGER",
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
    return out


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


def _take(ctl: en.Controls, torsion, bow, mute_kg, tratto, probes) -> str:
    return json.dumps({
        "torsion": torsion,
        "bow": bow,
        "mute_kg": float(mute_kg),
        "tratto": bool(tratto),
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
) -> dict[str, np.ndarray]:
    """A take of the frozen instrument ``name`` in Rust: ``<instrument>.simulate``'s options and
    outputs (``torsion`` / ``bow`` None: the instrument's own)."""
    from tutti.strings.violin import engine_rust

    take = _take(ctl, torsion, bow, mute_kg, tratto, probes)
    out = _engines().strings_run(text(name), take, *engine_rust.controls(ctl, NH))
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
) -> dict:
    """The engine's model Rust builds for ``simulate``'s take (``engine_rust``'s shape)."""
    from tutti.strings.violin import engine_rust

    take = _take(ctl, torsion, bow, mute_kg, tratto, probes)
    return json.loads(_engines().strings_model(text(name), take, *engine_rust.controls(ctl, NH)))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--freeze", nargs="+", choices=list(MODULES), required=True)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    for name in a.freeze:
        print(freeze(name, a.workers))


if __name__ == "__main__":
    main()
