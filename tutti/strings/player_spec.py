"""The player as data (docs/strings/STRINGS_RUST_PLAN.md, SR6, decision 6): one resolved profile
per instrument, the Rust player's input (``crates/tutti-strings/src/player/profile.rs``).

``build(instrument)`` reads it live from the modules (``player.py``'s constants under the
instrument's ``playing()``: the violinist's defaults with the instrument's ``PROFILE`` over them;
the instrument's functions the player calls reduced to their numbers; its strings; its
``perform_plan``'s after-steps; the noises' filters), so a study that patches a module plays as
Python plays it. ``--freeze <instrument>`` writes it to ``config/strings/<instrument>/player.json``
for a Rust-only render (SR8). Each key's source is in ``sources``: ``player.KEY`` (the violinist's
default) or ``<module>.PROFILE`` (the instrument's override).

``perform(instrument, events, seconds, ...)`` plays a take through the Rust player with
``<instrument>.perform_plan``'s arguments and returns ``(Controls, Plan)`` as Python's does
(``wrapper=False``: ``player.perform``'s, its defaults and the lengths given).

``take(...)`` is the instruments' route (``<instrument>.PLAYER`` "rust"): ``perform``, or None
where the take plays in Python: a function of ``player`` patched by a study, or the Python it
ports changed since (``PORTED_SHA256``, with a warning)."""

from __future__ import annotations

import argparse
import hashlib
import inspect
import json
import os
import warnings
from contextlib import nullcontext
from pathlib import Path

import numpy as np
from scipy import signal

from tutti.strings.violin import engine as en
from tutti.strings.violin import player

INSTRUMENTS = ("violin", "viola", "cello", "bass")
ROOT = Path(__file__).resolve().parents[2]

# ``player.py``'s module constants the Rust player reads (``profile.rs``'s ``Constants``)
CONSTANTS = (
    "OPEN_MIDI STRING_NAMES N_FINGERS FINGER_CLOSE_S FINGER_CLOSE_MAX_S FINGER_OPEN_S "
    "FINGER_BIAS_S FINGER_JITTER_S "
    "LIFT_TOUCH_PRESS LIFT_TOUCH_S FINGER_SPEED_SPREAD FINGER_HOLD_S SHIFT_S SHIFT_PRESS SLIDE_S "
    "SLIDE_LEAD SLIDE_MAX_PREV SLIDE_PRESS GLISS_S0 GLISS_S_PER_SEMITONE BOW_LENGTH_M CROSS_S "
    "CROSS_LEAD_S CROSS_FIT CROSS_FORCE CROSS_SPEED CROSS_EASE_S ATTACK_S ATTACK SETTLE_S "
    "ATTACK_ACCEL ATTACK_MAX_S CHANGE_ACCEL BITE START_STRING START_EASE_S BITE_EASE_S LEGATO_BITE "
    "BOW_PLAN CHANGE_S CHANGE_FORCE STOP_S LIFT_S RELEASE_S RELEASE_SPEED RELEASE_DAMP "
    "RELEASE_DAMP_S RELEASE_DAMP_HOLD_S DETACHE_SHARE DETACHE_MAX_S RELEASE_RING_S STRING_ANGLE "
    "STRING_HALF_WIDTH DAMP_OPEN PIZZ_X_M PIZZ_STICK_S PIZZ_TOUCH_S PIZZ_LIFT_S PIZZ_FORCE "
    "PIZZ_DAMP_S PIZZ_DAMP_TOUCH_S LH_PIZZ_FINGER LH_PIZZ_FORCE PIZZ_GLISS_PRESS PIZZ_TREMOLO_RATE "
    "LH_PULL_OFF LH_PULL_MIN_SEMITONES BATTUTO_X_M BATTUTO_SPEED SNAP_PULL SNAP_ANGLE_RAD "
    "SNAP_RELEASE_S JUST_CENTS CHORD_FORCE CHORD_BETA_ON CHORD_GUIDED ROLL_S ROLL_CROSS_S "
    "TRILL_RATE TRILL_END_S STACCATO_SHARE STACCATO_STOP_S MARTELE_STOP_S PORTATO_ATTACK "
    "PORTATO_MIN_SPEED LOURE_LAST_SLOWS REST_TURN_ATTACK BOW_X_GLIDE_S ATTACK_STRING DYN_HOLD "
    "ATTACK_X_RANGE "
    "STRING_FORCE MARTELE_BITE MARTELE_ACCEL MARTELE_SHARE ACCENT_BITE HARMONIC_TOUCH_R "
    "HGLISS_FINGER HGLISS_LEAD_S HGLISS_TOUCH_R HGLISS_SPEAK HARMONIC_MAX_N HARMONIC_TOL_CENTS "
    "ARTIFICIAL_MAX_OFFSET HARMONIC_FORCE HARMONIC_SPEED HARMONIC_BETA PONT_X_M PONT_FORCE "
    "TASTO_X_M FLAUT_FORCE FLAUT_SPEED FINGER_FULL_R FINGER_CLAMP_FROM DYNAMICS_POINTS "
    "FORCE_COMPENSATION BETA_RANGE BETA_PER_SPEED BOW_MIN_X_M CHORD_KEEP CHORD_STRETCH BOW_NOISE "
    "DYNAMICS_SOFT DYNAMICS_LOUD DYNAMICS_LOUD_REF SOFT_LEAN_EASE_S "
    "STICK_NOISE HAIR_NOISE VIBRATO_HZ VIBRATO_CENTS VIBRATO_START VIBRATO_ONSET_S VIBRATO_ARRIVE "
    "VIBRATO_GROW_S VIBRATO_HOLD_S VIBRATO_END VIBRATO_END_S VIBRATO_PERIOD_SD VIBRATO_SWING_SD "
    "VIBRATO_SWING_RHO WANDER_SPEED WANDER_FORCE WANDER_X_M INTONATION_CENTS ROSIN_NOISE "
    "ROSIN_POINTS TRATTO_GRAIN TETRA "
    # the separate strokes (SR7)
    "TREMOLO_RATE TREMOLO_LAW TREMOLO_SPEED TREMOLO_ACCEL TREMOLO_ACCEL_REF_VEL TREMOLO_FORCE "
    "TREMOLO_TURN_DIP TREMOLO_BETA SPICC_LAND_SCALE BOW_J_KG_M2 BOW_MASS_KG BOW_BALANCE_M "
    "HAIR_TENSION_N HAIR_LENGTH_M BOUNCE_Q SPICC_HAIR_M SPICC_ABOVE_RATE_HZ SPICC_HAIR_RANGE_M "
    "SPICC_PEAK SPICC_STATIC_SHARE SPICC_SPEED SPICC_LAG_DEG SPICC_BETA SPICC_ROLL BOUNCE_SLOPE "
    "BOUNCE_RIPPLE_HZ BOUNCE_RIPPLE_Q RICOCHET_PRESS RICOCHET_HAIR_M RICOCHET_PEAK_RANGE_N "
    "RICOCHET_SPEED STICK_MODES_HZ STICK_Q HAIR_E_PA HAIR_RHO_KG_M3 HAIR_PLACE_M HAIR_MODE_Q "
    "HAIR_MODES"
).split()

# the stop's correction is frozen per (string, offset) over these offsets (a stop beyond them is
# refused by the Rust player)
STOP_OFFSETS = range(1, 61)

# the player's own functions, as imported (an instrument's ``playing()`` swaps them)
_OWN = {k: getattr(player, k) for k in ("finger_of", "place", "_bow_length")}
_OWN_STOP_FORCE = player.STOP_FORCE
# every function of ``player`` as imported (a study that patches one plays in Python)
_FUNCTIONS = {k: v for k, v in vars(player).items() if inspect.isfunction(v)}

# The Python the Rust player ports: ``player.py`` and the instruments' wrapper functions
# (``ported_sources``). When it changes the instruments play in Python, with a warning, until the
# Rust is brought level, tests/strings/test_strings_rust_player.py passes and this is updated.
PORTED_SHA256 = "a4a91675acd913c15006d260cb17570eb23c4b59a06c52b9e512d91901d0c678"
_WRAPPERS = {
    "violin": ("perform",),
    "viola": ("perform_plan", "playing", "_force_by_dynamic", "_bow_length", "_stop_force"),
    "cello": (
        "perform_plan",
        "playing",
        "_force_by_dynamic",
        "_bow_length",
        "_stop_force",
        "_stop_lean",
    ),
    "bass": (
        "perform_plan",
        "playing",
        "_force_by_dynamic",
        "_bow_length",
        "_stop_force",
        "gate",
        "place",
    ),
}


class Unplayable(Exception):
    """A take the Rust player doesn't play (yet)."""


def instrument_module(instrument: str):
    """The instrument's module (its ``playing()``, strings, ``perform_plan``)."""
    if instrument == "violin":
        from tutti.strings.violin import violin as m
    elif instrument == "cello":
        from tutti.strings.violin import cello as m
    elif instrument == "viola":
        from tutti.strings.viola import viola as m
    elif instrument == "bass":
        from tutti.strings.bass import bass as m
    else:
        raise ValueError(f"no player for {instrument!r} (one of {INSTRUMENTS})")
    return m


def _json(v):
    """A constant as JSON: tuples as lists, int-keyed dicts as sorted [key, value] pairs."""
    if isinstance(v, dict):
        return [[k, _json(x)] for k, x in sorted(v.items())]
    if isinstance(v, (tuple, list)):
        return [_json(x) for x in v]
    if isinstance(v, (np.floating, np.integer)):
        return v.item()
    return v


def _sos(sos: np.ndarray) -> list:
    return [[float(x) for x in row] for row in np.asarray(sos)]


def _finger_table(finger_of) -> list:
    """``finger_of`` as a table on offset - base (checked to depend on nothing else)."""
    table = [[d, finger_of(d, 0)] for d in range(-40, 41) if finger_of(d, 0) is not None]
    for base in (3, 9):
        assert all(finger_of(d + base, base) == f for d, f in table), "finger_of isn't a table"
        assert sum(finger_of(o, base) is not None for o in range(-40, 81)) == len(table)
    return table


def build(instrument: str) -> dict:
    """The instrument's player profile, read live from the modules."""
    m = instrument_module(instrument)
    profile = getattr(m, "PROFILE", {})
    playing = m.playing if hasattr(m, "playing") else nullcontext
    from tutti.strings.violin import violin as vn

    with playing():
        constants = {k: _json(getattr(player, k)) for k in CONSTANTS}
        sources = {
            k: (f"{m.__name__}.PROFILE" if k in profile else f"player.{k}") for k in CONSTANTS
        }
        # the hand
        if player.place is _OWN["place"]:
            unison, ext = 7, None
        elif instrument == "bass" and player.place is m.place:
            unison, ext = 5, (m.EXTENSION_LOW_MIDI if m.EXTENSION else None)
        else:
            raise ValueError(f"{instrument}: player.place is neither the player's nor the bass's")
        hand = {
            "finger_table": _finger_table(player.finger_of),
            "unison_semitones": unison,
            "extension_low_midi": ext,
        }
        # the bow's place and the stop's force
        if player._bow_length is _OWN["_bow_length"]:
            bow_length = {"knee_m": None}
        elif player._bow_length is getattr(m, "_bow_length", None):
            bow_length = {"knee_m": float(m.BOW_KNEE_M)}
        else:
            raise ValueError(f"{instrument}: player._bow_length is not data")
        from tutti.strings.violin import cello as ce

        if player.STOP_FORCE is None:
            stop_force = None
        elif player.STOP_FORCE is getattr(m, "_stop_force", None) and m is not vn:
            stop_force = {
                "length_m": float(m.LENGTH_M),
                "knee_m": float(m.BOW_KNEE_M),
                "power": float(ce.STOP_FORCE_POWER),
                "lean_low": float(ce.STOP_LEAN_LOW),
                "lean_high": float(ce.STOP_LEAN_HIGH),
                "lean_from": float(ce.STOP_LEAN_FROM),
                "lean_to": float(ce.STOP_LEAN_TO),
                # the cello's own (the viola's and bass's read the ramp only)
                "gain": None
                if instrument != "cello" or ce.STOP_FORCE_GAIN is None
                else float(ce.STOP_FORCE_GAIN),
            }
        else:
            raise ValueError(f"{instrument}: player.STOP_FORCE is not data")
        # the strings as the player reads them (``violin`` swapped under ``playing()``)
        corr = vn.stop_correction_m()
        if callable(corr):
            table = [[float(corr(s, o)) for o in STOP_OFFSETS] for s in range(4)]
        else:
            table = [[float(corr[s])] * len(STOP_OFFSETS) for s in range(4)]
        strings = {
            "lengths_m": [float(m.LENGTH_M)] * 4,
            "tensions_n": [float(t) for t in vn.tensions_n()],
            "force_scale": [float(z) for z in vn.force_scale()],
            "stop_correction": table,
            "stop_correction_offset0": STOP_OFFSETS[0],
            "pad_k_n_m": float(m.PLUCK.k_n_m),
        }
        filters = {
            "bow_noise": _sos(signal.butter(2, 40 / (en.FS_SIM / 2), output="sos")),
            # ``_wander``'s band is its default argument's (bound when player.py was imported)
            "wander": _sos(
                signal.butter(2, player._wander.__defaults__[0], "bandpass", fs=200.0, output="sos")
            ),
            "wander_x": _sos(
                signal.butter(2, player.WANDER_X_BAND_HZ, "bandpass", fs=200.0, output="sos")
            ),
            "rosin": _sos(
                signal.butter(2, player.ROSIN_BAND_HZ, "bandpass", fs=en.FS_SIM, output="sos")
            ),
            "tratto_grain": _sos(
                signal.butter(
                    2, player.TRATTO_GRAIN_BAND_HZ, "bandpass", fs=en.FS_SIM, output="sos"
                )
            ),
            "vibrato_drift": _sos(signal.butter(1, 2 / (en.FS_SIM / 2), output="sos")),
        }
    # the wrapper's after-steps (``<instrument>.perform_plan``), outside ``playing()`` as there
    wrapper = {"force_scale": None, "force_by_dynamic": None, "gate": None}
    if instrument != "violin":
        zr = [float(z) for z in m.force_scale()]
        from tutti.strings.violin import cello as ce

        pp, mf, f = (m.DYNAMICS_POINTS[i][2] for i in range(3))
        mf_lo = mf * (m.BOW_KNEE_M / m.LENGTH_M) ** ce.STOP_FORCE_POWER
        p_pp, p_mf, p_f = m.FORCE_Z_POWER
        wrapper["force_scale"] = zr
        wrapper["force_by_dynamic"] = {
            "zr": zr,
            "nodes": [float(x) for x in np.log([pp, mf_lo, mf, f])],
            "powers": [float(p_pp), float(p_mf), float(p_mf), float(p_f)],
        }
    if instrument == "bass" and m.EXTENSION:
        corr = m.stop_correction_m()
        low = m.EXTENSION_LOW_MIDI - m.OPEN_MIDI[0]
        wrapper["gate"] = {
            "lead_s": float(m.EXTENSION_LEAD_S),
            "ramp_s": float(m.EXTENSION_RAMP_S),
            "damp_press": float(m.EXTENSION_DAMP_PRESS),
            "low": low,
            "stops": [
                [o, float(player.stop_m(m.LENGTH_M, o) - corr(0, o))] for o in range(0, low, -1)
            ],
            "damp_x_m": float(0.5 * (m.LENGTH_M + m.extension_m())),
        }
    return {
        "instrument": instrument,
        "fs": float(en.FS_SIM),
        "constants": constants,
        "hand": hand,
        "bow_length": bow_length,
        "stop_force": stop_force,
        "strings": strings,
        "wrapper": wrapper,
        "filters": filters,
        "sources": sources,
    }


def frozen_path(instrument: str) -> Path:
    return ROOT / "config" / "strings" / instrument / "player.json"


def freeze(instrument: str) -> Path:
    """Write the instrument's profile to ``config/strings/<instrument>/player.json``. BLAS pinned
    to one thread (the agreement tests' setting): the cello's and the bass's tensions come out of
    a solve whose last bits move with the thread count."""
    if os.environ.get("OPENBLAS_NUM_THREADS") != "1":
        raise RuntimeError("freeze with OPENBLAS_NUM_THREADS=1 (the tests' BLAS)")
    path = frozen_path(instrument)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(build(instrument), indent=1) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def _spans(v) -> list:
    return [[float(x) for x in s] for s in v or ()]


def request(events, seconds: float, **kw) -> dict:
    """A take's request (``perform``'s arguments as the Rust player reads them)."""
    r: dict = {
        "events": [
            {"t_s": float(e.t_s), "midi": int(e.midi), "on": bool(e.on), "vel": float(e.vel)}
            for e in events
        ],
        "seconds": float(seconds),
    }
    for k in ("seed", "position"):
        if k in kw:
            r[k] = int(kw.pop(k))
    for k in ("ideal", "vibrato", "natural", "wrapper"):
        if k in kw:
            r[k] = bool(kw.pop(k))
    if kw.get("only_string") is not None:
        r["only_string"] = int(kw.pop("only_string"))
    kw.pop("only_string", None)
    for k in ("strokes", "pizz", "lh_pizz", "battuto", "snap", "tratto", "gliss"):
        if kw.get(k):
            r[k] = _spans(kw.pop(k))
        kw.pop(k, None)
    for k in ("force_scale", "tensions_n", "lengths_m"):
        if kw.get(k) is not None:
            r[k] = [float(x) for x in kw.pop(k)]
        kw.pop(k, None)
    if kw.get("pad_k_n_m") is not None:
        r["pad_k_n_m"] = float(kw.pop("pad_k_n_m"))
    kw.pop("pad_k_n_m", None)
    if kw.get("stops"):
        r["stops"] = [[int(s), int(o), float(x)] for (s, o), x in kw.pop("stops").items()]
    kw.pop("stops", None)
    if kw.get("hgliss"):
        r["hgliss"] = [[float(a), float(b), int(m0), int(m1)] for a, b, m0, m1 in kw.pop("hgliss")]
    kw.pop("hgliss", None)
    if kw.get("tremolo"):
        r["tremolo"] = [
            [float(a), float(b), None if q is None else float(q)] for a, b, q in kw.pop("tremolo")
        ]
    kw.pop("tremolo", None)
    if kw.get("trills"):
        r["trills"] = [
            {
                "t0": float(a),
                "t1": float(b),
                "aux": int(aux),
                "rate": None if rate is None else float(rate),
                "upper": bool(how) and how[0] == "upper",
            }
            for a, b, aux, rate, *how in kw.pop("trills")
        ]
    kw.pop("trills", None)
    if kw.get("articulations"):
        r["articulations"] = [[float(a), float(b), str(k)] for a, b, k in kw.pop("articulations")]
    kw.pop("articulations", None)
    if kw.get("chords"):
        r["chords"] = [[float(a), float(b), [int(x) for x in ms]] for a, b, ms in kw.pop("chords")]
    kw.pop("chords", None)
    if kw.get("vibrato_notes"):
        r["vibrato_notes"] = [
            [float(t0), float(rate), float(c), float(rise), None if not end or end[0] is None
             else float(end[0])]
            for t0, rate, c, rise, *end in kw.pop("vibrato_notes")
        ]  # fmt: skip
    kw.pop("vibrato_notes", None)
    if kw.get("fingering"):
        r["fingering"] = [
            [float(t), int(mm), {"string": q.string, "finger": q.finger, "offset": q.offset,
                                 "position": q.position}]
            for t, mm, q in kw.pop("fingering")
        ]  # fmt: skip
    kw.pop("fingering", None)
    if kw.get("slides"):
        r["slides"] = [float(t) for t in kw.pop("slides")]
    kw.pop("slides", None)
    if kw.get("bow_dirs"):
        r["bow_dirs"] = [[float(t), int(d)] for t, d in kw.pop("bow_dirs")]
    kw.pop("bow_dirs", None)
    if kw.get("gestures"):
        r["gestures"] = [[float(t), float(x)] for t, x in kw.pop("gestures")]
    kw.pop("gestures", None)
    if kw.get("starts"):
        r["starts"] = [[float(t), float(x)] for t, x in kw.pop("starts")]
    kw.pop("starts", None)
    if kw.get("landings"):
        r["landings"] = [[float(t), float(x)] for t, x in kw.pop("landings")]
    kw.pop("landings", None)
    # what moves inside a note: (onset, end, [(share, x), ...]) per shaped note
    for k in ("vibrato_shapes", "vibrato_rate_shapes", "bow_place_shapes", "bow_press_shapes",
              "tremolo_rate_shapes"):  # fmt: skip
        if kw.get(k):
            r[k] = [
                [float(a), float(b), [[float(u), float(x)] for u, x in pts]]
                for a, b, pts in kw.pop(k)
            ]
        kw.pop(k, None)
    if kw:
        raise TypeError(f"the Rust player takes no {sorted(kw)}")
    return r


def perform(instrument: str, events, seconds: float, *, dynamic=None, profile=None, **kw):
    """``<instrument>.perform_plan(events, seconds, **kw)`` through the Rust player: ``(Controls,
    Plan)``. ``profile``: a built or frozen profile (default: built live now). ``wrapper=False``
    plays ``player.perform`` (``lengths_m`` then the caller's, its defaults off)."""
    import tutti_engines

    prof = build(instrument) if profile is None else profile
    try:
        req = request(events, seconds, **kw)
    except TypeError as e:
        raise Unplayable(str(e)) from e
    d = None if dynamic is None else np.ascontiguousarray(dynamic, dtype=float)
    try:
        o = tutti_engines.strings_perform(json.dumps(prof), json.dumps(req), d)
    except ValueError as e:
        if str(e).startswith("the Rust player has no"):
            raise Unplayable(str(e)) from e
        raise
    n = o["n"]

    def cols(key: str, k: int) -> np.ndarray:
        return np.asarray(o[key]).reshape(n, k)

    ctl = en.Controls(
        o["bow_v_m_s"],
        cols("bow_force_n", 4),
        o["bow_x_m"],
        cols("finger_string", o["fingers"]).astype(int),
        cols("finger_x_m", o["fingers"]),
        cols("finger_press", o["fingers"]),
        o["noise"],
        None if o["rosin"] is None else cols("rosin", o["rosin_points"]),
    )
    if o["plucks"] is not None:
        k = o["plucks"]
        ctl.pluck_string = cols("pluck_string", k).astype(int)
        ctl.pluck_x_m = cols("pluck_x_m", k)
        ctl.pluck_y_m = cols("pluck_y_m", k)
        ctl.pluck_press = cols("pluck_press", k)
        ctl.pluck_release_n = cols("pluck_release_n", k)
        if o["pluck_angle"] is not None:
            ctl.pluck_angle = cols("pluck_angle", k)
    if o["strikes"]:
        ctl.strikes = [(int(i), int(s), float(x), float(v)) for i, s, x, v in o["strikes"]]
    if o["bow_contact"] is not None:
        ctl.bow_contact = np.asarray(o["bow_contact"])
    if o["state_scale"] is not None:
        ctl.state_scale = [(int(i), int(s), float(f)) for i, s, f in o["state_scale"]]
    raw = json.loads(o["plan"])

    def place(q: dict) -> player.Place:
        return player.Place(q["string"], q["finger"], q["offset"], q["position"])

    plan = player.Plan(
        [(t, mm, place(q), legato) for t, mm, q, legato in raw["notes"]],
        [(t, [place(q) for q in ps]) for t, ps in raw["chords"]],
    )
    plan.slides = {t: s for t, s in raw["slides"]}
    plan.bounces = raw["bounces"]
    return ctl, plan


def ported_sources() -> str:
    """sha256 over ``player.py`` and the instruments' wrapper functions as they stand (a function
    a study patched counts as changed)."""
    h = hashlib.sha256(Path(player.__file__).read_bytes())
    for name in INSTRUMENTS:
        m = instrument_module(name)
        for f in _WRAPPERS[name]:
            h.update(f"\n{name}.{f}\n".encode())
            h.update(inspect.getsource(getattr(m, f)).encode("utf-8"))
    return h.hexdigest()


_warned: set[str] = set()


def take(instrument: str, events, seconds: float, **kw):
    """The instruments' route: ``perform(instrument, events, seconds, **kw)``, or None where the
    take plays in Python (the module's docstring)."""
    changed = ported_sources() != PORTED_SHA256
    # (the ones an instrument's ``playing()`` swaps are read by ``build``)
    patched = sorted(
        k for k, f in _FUNCTIONS.items() if k not in _OWN and getattr(player, k) is not f
    )
    if changed or patched:
        why = "the Python it ports changed" if changed else f"player.{patched[0]} is patched"
        if why not in _warned:
            _warned.add(why)
            warnings.warn(f"the strings play in Python: {why} (SR6)", stacklevel=3)
        return None
    try:
        return perform(instrument, events, seconds, **kw)
    except Unplayable:
        return None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--freeze", nargs="+", choices=INSTRUMENTS + ("all",), required=True)
    args = ap.parse_args()
    names = INSTRUMENTS if "all" in args.freeze else args.freeze
    for name in names:
        print(freeze(name))


if __name__ == "__main__":
    main()
