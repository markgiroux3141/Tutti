"""The phrase's wrong octaves (docs/fable/BASS_TONE_FABLE.md "Round 2"): which notes of the copied
Philharmonia phrase leave Helmholtz motion, what the bow is doing on each, and what brings them back.

The user (2026-12-09): the phrase "still is jumping an octave in places which makes it hard to
judge. Can we try to get some of these low notes sounding." BASS_PLAN.md session 2 found ~7 of 19
notes wrong on the yin track and left it open.

``diag`` plays the phrase (``bass_phil_copy.events``, seed 7, today's defaults unless ``--set``) and
prints per note the string, the bow's speed, force and place, Schelleng's number N beta / (Z v), and
the string's motion from the slips themselves: the share of slip-to-slip intervals at one period
(Helmholtz), at a half or third (an octave or twelfth up: several slips a period) and at two (an
octave down: period doubling), early and late in the note.

``sweep`` plays it under each of ``SETS`` (run-time patches, set in every job) in a pool and prints
the count of notes whose late half is Helmholtz. ``render`` writes takes for the ear.

    OPENBLAS_NUM_THREADS=1 .venv/Scripts/python.exe scripts/strings/fable_bass_phrase.py diag
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "reports" / "strings" / "bass" / "fable"
NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")

# run-time settings, all set in every job (a pool's processes are reused); None: the default
DEFAULTS = {
    "force": 1.0,  # x the map's bow force
    "speed": 1.0,  # x the planned bow speed (the force kept)
    "x": 1.0,  # x the bow's distance from the bridge
    "points": None,  # the ribbon's contact points (vn.RIBBON_POINTS)
    "law": None,  # the thermal law's name
    "stop_lean": None,  # (low, high) of cello.STOP_LEAN_*
    "z_power": None,  # FORCE_Z_POWER's mf exponent
    "t60_2k": None,  # the four strings' 2 kHz T60s
    "seed": 7,
    "speed_force": 0.0,  # the force follows the speed: force x (v / v_ref)^p per sample
    "floor_v": None,  # the bow never slower than this inside a note (m/s)
    "profile": None,  # player settings over bass.PROFILE (CHANGE_ACCEL, CROSS_SPEED, ...)
    # "each": a bow a note; "adjacent": a new bow where a crossing skips a string; or the bows
    # themselves, (first note, one past the last) each
    "strokes": None,
    "vibrato": False,  # the player's vibrato (bass.VIBRATO_*: M25's bassists)
    "vels": None,  # the notes' velocities (None: the piece's own)
    # the left hand's touch (a press under the finger's clamp: its damping only) on an open
    # string the bow has left for another string (``damp_open``); None: it rings on
    "damp_open": None,
    "mu_s": None,  # the rosin's cold friction (thermal.W03_MU[0])
    "fall": None,  # x the kelvin over which the rosin's friction falls (thermal.W03_FALL_K)
    "patch": 0.0,  # the rosin's patches along the hair: a 4-30 Hz fluctuation of the friction, rms
    "rosin": 0.25,  # the grain, x the violin's ROSIN_NOISE (the bass's default 0.25)
    "band": (50.0, 1000.0),  # the grain's band, Hz
    "slip_v": 0.0,  # > 0: the grain grows with the sliding speed and is gone while sticking
    # the grain's growth with the sliding speed, (|dv| / slip_v) ** slip_exp capped at slip_cap
    # (None: the engine's 0.75 and 10)
    "slip_exp": None,
    "slip_cap": None,
    # the strings' torsion (off in the bass): {"ratio": the torsional fundamental over the
    # transverse one per string, "zt": the torsional impedance over Z0, "q": its Q}
    "torsion": None,
    "hair": 1.0,  # x the hair's stiffness
    "stick": None,  # the bow stick's modes (``simulate``)
    # the bow's bounce on the string's vertical polarization (``fable_bass_bounce.bounce_of``)
    "bounce": None,
    # the engine's rate over FS_SIM (``simulate``): the strings' grids are finer at a higher rate
    # (h as sqrt(k): the loss term sets it), so more contact points fit in the ribbon's width
    # (two spacings apart: 3 in 18 mm at 96 kHz, 4-5 at 192, 5-7 at 384)
    "oversample": 1,
    # the top end's noise uneven along the hair: (the depth, rms, of a slow wander of the grain's
    # level; its band Hz) (``fable_bass_stutter.py`` "grain")
    "grain_patch": None,
    # what is played: "phrase" (the bassist's legato phrase), "scale" (``Scale``: long notes up
    # from the open E, a bow each) or "notes" (the scale's notes each from rest: ``piece_of``)
    "piece": "phrase",
    # the body's signature modes moved in the simulation itself (the string feels them):
    # {"T1": 112.0, ...} Hz; their masses, Qs and areas kept
    "body_f": None,
    "ribbon_m": None,  # the ribbon's width
    "only_string": None,  # every note on this string (0 the E)
    # how each note from rest starts (``gesture``): {"v": points, "f": points, "x": points}
    "gesture": None,
    # the hair's longitudinal waves (``engine.HairWaves``, the violin's option, off in the bass):
    # {"q": the first quarter-wave mode's Q, "z": x the bundle's wave impedance E A / c}
    "hair_waves": None,
    # the friction: "ribbon" the plain friction curve (no contact temperature), None the thermal law
    "bow_kind": None,
    "thermal_force": None,  # the heat kernel's force (bass.THERMAL_FORCE_N, 4 N), N
    # the bow's inertia (``engine.Hand``): {"m": kg, "k": N/m, "r": N s/m (None: critical)}
    "hand": None,
    "t60_500": None,  # the strings' T60 at 500 Hz (bass.STRING_T60_F1_S), s
}


def damp_open(ctl, plan, notes, end_s: float, press: float, fs: float) -> int:
    """The left hand laid on an open string the bow has left for another string: one more
    finger in the controls, on that string beside the hand's place for the new note (an open
    note's: 0.8 of the length from the bridge), its press up over 30 ms from 30 ms after the
    crossing, off 30 ms before that string's next note. provisional: model knowledge (bassists
    stop an open string's ring with the fingers' flats; no measurement). Returns the touches."""
    import numpy as np

    import tutti.strings.bass.bass as db

    n = ctl.bow_v_m_s.size
    st = [int(q[2].string) for q in plan.notes]
    f_s = np.full(n, -1, dtype=ctl.finger_string.dtype)
    f_x = np.full(n, 0.5 * db.LENGTH_M)
    f_p = np.zeros(n)
    count = 0
    for k in range(1, len(notes)):
        left = st[k - 1]
        if st[k] == left or notes[k - 1][1] != db.OPEN_MIDI[left]:
            continue
        back = next((notes[q][0] for q in range(k, len(notes)) if st[q] == left), end_s)
        a, b = int((notes[k][0] + 0.03) * fs), min(int((back - 0.03) * fs), n)
        if b - a < int(0.06 * fs):
            continue
        off = notes[k][1] - db.OPEN_MIDI[st[k]]
        ramp = int(0.03 * fs)
        f_s[a:b] = left
        f_x[a:b] = db.LENGTH_M * (2 ** (-off / 12) if off else 0.8)
        f_p[a:b] = press
        f_p[a : a + ramp] = press * np.linspace(0.0, 1.0, ramp)
        f_p[b - ramp : b] = press * np.linspace(1.0, 0.0, ramp)
        count += 1
    ctl.finger_string = np.concatenate([ctl.finger_string, f_s[:, None]], axis=1)
    ctl.finger_x_m = np.concatenate([ctl.finger_x_m, f_x[:, None]], axis=1)
    ctl.finger_press = np.concatenate([ctl.finger_press, f_p[:, None]], axis=1)
    return count


def hair_waves(spec: dict, hair_k_n_m: float):
    """``violin.hair_waves`` for the bass's bow (the contact at the hair's middle): E A from the
    spring ``hair_k_n_m``, the violin's hair (E 5 GPa, 1300 kg/m^3: provisional there)."""
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import engine as en
    from tutti.strings.violin import violin as vn

    c = math.sqrt(vn.HAIR_E_PA / vn.HAIR_RHO_KG_M3)
    half = db.BOW_HAIR_M / 2
    ea = hair_k_n_m / (2 / half)
    g = math.exp(-math.pi / (2 * spec.get("q", vn.HAIR_WAVE_Q)))
    w = 2 * math.pi * c / (4 * half) / en.FS_SIM
    qa, qb, qc = 1 - g * g, -2 + 2 * g * g * math.cos(w), 1 - g * g
    a = (-qb - math.sqrt(qb * qb - 4 * qa * qc)) / (2 * qa)
    pd = math.atan2(a * math.sin(w), 1 - a * math.cos(w)) / w
    d = max(int(round(2 * half / c * en.FS_SIM - pd)), 2)
    return en.HairWaves(ea / c * spec.get("z", 1.0), (d, d), a)


def gesture(ctl, plan, notes: list, g: dict, fs: float) -> None:
    """Each note's start rewritten in the controls (round 8: "maybe it's a more complex function
    than just speed and force"). ``g``: per track ("v" the bow's speed, "f" its force, "x" its
    place), the points (seconds from the note's start, the value as a share of the note's own
    just after the last point), joined by straight lines; before a track's first point it holds
    that point's value (a bow moving before its force comes on: a landing). The plan's own attack
    must be over by the last point (a fast ``ATTACK_ACCEL``, ``BITE`` 1)."""
    lo = min(p[0] for pts in g.values() for p in pts)
    hi = max(p[0] for pts in g.values() for p in pts)
    if "c" in g and ctl.bow_contact is None:  # the share of the ribbon's hairs on the string
        ctl.bow_contact = np.ones(ctl.bow_v_m_s.size)
    tracks = {"v": ctl.bow_v_m_s, "f": ctl.bow_force_n, "x": ctl.bow_x_m, "c": ctl.bow_contact}
    for k, (t0, _m) in enumerate(notes):
        if abs(ctl.bow_v_m_s[max(int((t0 - 0.01) * fs), 0)]) > 0.01:
            continue  # a bow change, not a start from rest: the plan's
        s = int(plan.notes[k][2].string)
        a, b = max(int((t0 + lo) * fs), 0), int((t0 + hi) * fs)
        t = np.arange(a, b) / fs - t0
        for key, pts in g.items():
            arr = tracks[key]
            col = arr[:, s] if arr.ndim == 2 else arr
            held = float(np.median(col[b : b + int(0.02 * fs)]))
            ts, vs = zip(*pts, strict=True)
            assert vs[-1] == 1.0, "a track ends on the note's own value"
            col[a:b] = held * np.interp(t, ts, vs)


def name(m: int) -> str:
    return f"{NAMES[m % 12]}{m // 12 - 1}"


def torsion_grids(spec: dict) -> list:
    """The bass's torsion grids (as ``cello.torsion_grids``): each string's surface a wave of the
    torsional speed (``ratio`` x the transverse one), its impedance ``zt`` x Z0, its Q ``q``."""
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import engine as en
    from tutti.strings.violin import fd

    out = []
    for rho, f0, ratio in zip(db.rho_l(), db.OPEN_HZ, spec["ratio"], strict=True):
        c = ratio * 2 * db.LENGTH_M * f0
        m = spec["zt"] / ratio * rho
        f1 = c / (2 * db.LENGTH_M)
        t60 = 6.91 * spec["q"] / (math.pi * f1)
        out.append(fd.build(db.LENGTH_M, m * c * c, m, 0.0, (f1, t60, 4 * f1, t60 / 4), en.FS_SIM))
    return out


def _oversample(ctl, r: int):
    """The controls at r x their rate: the bow's speed, force and place interpolated, the
    fingers held, the force's and the rosin's fluctuations resampled."""
    from scipy import signal

    from tutti.strings.violin import engine as en

    assert ctl.pluck_string is None and ctl.bow_contact is None and not ctl.state_scale
    n = ctl.bow_v_m_s.size
    t = np.arange(n * r) / r

    def lin(a):
        a2 = a.reshape(n, -1)
        out = np.stack([np.interp(t, np.arange(n), a2[:, c]) for c in range(a2.shape[1])], 1)
        return out.reshape((n * r,) + a.shape[1:])

    def band(a):
        return None if a is None else signal.resample_poly(a, r, 1, axis=0)

    return en.Controls(
        lin(ctl.bow_v_m_s), lin(ctl.bow_force_n), lin(ctl.bow_x_m),
        np.repeat(ctl.finger_string, r, axis=0), np.repeat(ctl.finger_x_m, r, axis=0),
        np.repeat(ctl.finger_press, r, axis=0), noise=band(ctl.noise), rosin=band(ctl.rosin),
    )  # fmt: skip


def simulate(
    ctl,
    torsion: dict | None = None,
    stick: dict | None = None,
    bounce: dict | None = None,
    oversample: int = 1,
    hand: dict | None = None,
) -> dict:
    """``bass.simulate`` with the strings' torsion, the bow stick's modes (``engine.Stick``:
    the friction along the hair drives the stick's modes, which modulate the bow's force) and the
    bow's bounce on the second polarization (``engine.Bounce``), none of which it passes.
    ``stick``: {"modes": Hz, "q", "gain": the force's relative change per newton of friction at
    resonance}; ``bounce``: ``fable_bass_bounce.bounce_of``'s spec; ``oversample``: the engine at
    that many times FS_SIM (the controls brought up, the outputs brought back down)."""
    import fable_bass_bounce as fbb
    from scipy import signal

    from tutti.strings.bass import bass as db
    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en

    if torsion is None and stick is None and bounce is None and oversample == 1 and not hand:
        return db.simulate(ctl)
    c, bnc = fbb.bounce_of(bounce)
    kw = {
        "torsion": torsion_grids(torsion) if torsion else None,
        "stick": en.Stick(tuple(stick["modes"]), stick["q"], stick["gain"]) if stick else None,
        "bow_model": db.bow_model(db.BOW, ce.bowing_speed(ctl)),
        "engine": db.ENGINE,
        "vertical": c,
        "bounce": bnc,
        "hand": hand_of(hand),
    }
    if oversample == 1:
        return en.simulate(db.grids(), db.body(), db.FRICTION, (db.FINGER,) * 4, 0.0, ctl, **kw)
    assert torsion is None
    fs0 = en.FS_SIM
    en.FS_SIM = fs0 * oversample  # the engines read it at the call
    try:
        out = en.simulate(
            db.grids(en.FS_SIM), db.body(), db.FRICTION, (db.FINGER,) * 4, 0.0,
            _oversample(ctl, oversample), **kw,
        )  # fmt: skip
    finally:
        en.FS_SIM = fs0
    down = {}
    for key, a in out.items():
        if key in ("radiated", "bridge_n"):
            down[key] = signal.resample_poly(a, 1, oversample)
        elif a.size == 0:
            down[key] = a[::oversample]
        else:  # each step's mean (a contact chattering between the finer steps is one state)
            m = a.shape[0] // oversample
            down[key] = a[: m * oversample].reshape((m, oversample) + a.shape[1:]).mean(1)
    return down


def hand_of(spec: dict | None):
    """``engine.Hand`` from a job's {"m", "k", "r"} (r None: critical, 2 sqrt(k m))."""
    from tutti.strings.violin import engine as en

    if not spec:
        return None
    r = spec.get("r")
    return en.Hand(spec["m"], spec["k"], 2 * math.sqrt(spec["k"] * spec["m"]) if r is None else r)


class Ode:
    """A passage in the middle of the bass's range (the user, round 9: "something like ode to
    joy"): the tune in D on the D and G strings (D2-A2: two open strings, a crossing), a bow a
    note, crotchet 0.55 s."""

    Q_S = 0.55
    _BARS = (
        (42, 1), (42, 1), (43, 1), (45, 1), (45, 1), (43, 1), (42, 1), (40, 1),
        (38, 1), (38, 1), (40, 1), (42, 1),
    )  # fmt: skip
    _LINE = (*_BARS, (42, 1.5), (40, 0.5), (40, 2), *_BARS, (40, 1.5), (38, 0.5), (38, 2))
    NOTES: list = []
    _t = 0.1
    for _m, _d in _LINE:
        NOTES.append((round(_t, 6), _m))
        _t += _d * Q_S
    END_S = round(_t, 6)

    # Round 10's feel (the user: "a bit more legato", "softer and louder notes"). design: by ear,
    # a cellist's ordinary bowing of the tune. SLURS: two moving crotchets to a bow, a repeated
    # pitch on a new bow (it needs one to sound again), the dotted crotchet with its quaver.
    # VELS: each four-bar phrase rises to its top A and falls back, the second phrase louder,
    # the cadences tapered (inside the map's pp 0.2 .. f 0.7).
    SLURS = (
        (0, 1), (1, 3), (3, 4), (4, 6), (6, 8), (8, 9), (9, 11), (11, 12), (12, 14), (14, 15),
        (15, 16), (16, 18), (18, 19), (19, 21), (21, 23), (23, 24), (24, 26), (26, 27), (27, 29),
        (29, 30),
    )  # fmt: skip
    VELS = (
        0.44, 0.46, 0.50, 0.55, 0.57, 0.54, 0.50, 0.46, 0.44, 0.46, 0.50, 0.54, 0.56, 0.48, 0.40,
        0.50, 0.53, 0.58, 0.64, 0.66, 0.62, 0.57, 0.52, 0.50, 0.53, 0.57, 0.62, 0.60, 0.50, 0.40,
    )  # fmt: skip

    @staticmethod
    def events(vels=None):
        from tutti.woodwind.air import Event

        ev = []
        for k, (t, m) in enumerate(Ode.NOTES):
            end = Ode.NOTES[k + 1][0] + 0.005 if k + 1 < len(Ode.NOTES) else Ode.END_S
            ev += [Event(t, m, True, 0.5 if vels is None else vels[k]), Event(end, m, False)]
        ev.sort(key=lambda e: (e.t_s, e.on))
        return ev


SCALE_MIDI = (28, 30, 32, 33, 35)
SCALE_NOTE_S = 2.2


class Scale:
    """Long notes up from the lowest (the user, round 6: "an ascending scale of a few notes
    starting on the lowest note ... long enough to stabilize"): E1 F#1 G#1 A1 B1, the notes the
    Philharmonia bassist has as 1.5 s mezzo-fortes (``scale_ref``)."""

    MIDI = SCALE_MIDI
    NOTES = [(0.1 + k * SCALE_NOTE_S, m) for k, m in enumerate(SCALE_MIDI)]
    END_S = 0.1 + len(SCALE_MIDI) * SCALE_NOTE_S

    @staticmethod
    def events():
        from tutti.woodwind.air import Event

        ev = []
        for k, (t, m) in enumerate(Scale.NOTES):
            end = Scale.NOTES[k + 1][0] + 0.005 if k + 1 < len(Scale.NOTES) else Scale.END_S
            ev += [Event(t, m, True, 0.5), Event(end, m, False)]
        ev.sort(key=lambda e: (e.t_s, e.on))
        return ev


NOTES_RING_S = 0.45  # the end of each of the bassist's runs taken as the ring after his bow


def piece_of(name: str):
    """What is played: "phrase" (``bass_phil_copy``), "scale" (``Scale``: one bow after another)
    or "notes": the scale's notes each from rest, as the bassist recorded them (round 7: "make
    the notes start like the ref"), timed as ``scale_ref`` sets his (each bowed for his run less
    ``NOTES_RING_S``)."""
    if name == "scale":
        return Scale
    if name == "ode":
        return Ode
    if name != "notes":
        import bass_phil_copy

        return bass_phil_copy
    if "notes" not in piece_of.__dict__:
        from types import SimpleNamespace

        from tutti.woodwind.air import Event

        _, _, notes, end = scale_ref()
        ons = [t for t, _ in notes] + [end + 0.15]
        offs = [t1 - 0.15 - NOTES_RING_S for t1 in ons[1:]]

        def events():
            ev = []
            for (t, m), t1 in zip(notes, offs, strict=True):
                ev += [Event(t, m, True, 0.5), Event(t1, m, False)]
            return ev

        piece_of.notes = SimpleNamespace(NOTES=list(notes), END_S=end, OFFS=offs, events=events)
    return piece_of.notes


def scale_ref() -> tuple[np.ndarray, float, list, float]:
    """(samples, rate, notes, end) of the bassist's own single notes of the scale set end to
    end (each note's sounding run, 0.15 s apart); written to scale_ref.wav at -20 LUFS."""
    import soundfile as sf
    from scipy import signal

    from tutti.core import common
    from tutti.strings.bass import reference as br

    names = {28: "E1", 30: "Fs1", 32: "Gs1", 33: "A1", 35: "B1"}
    parts, notes, t = [], [], 0.1
    fs = 44100.0
    parts.append(np.zeros(int(0.1 * fs)))
    for m in Scale.MIDI:
        x, fs = br._load(br.PHIL / f"double-bass_{names[m]}_15_mezzo-forte_arco-normal.mp3")
        a, b = max(br._runs(x, fs, -40.0, 0.2), key=lambda r: r[1] - r[0])
        seg = np.asarray(x[a:b], float)
        notes.append((t, m))
        parts += [seg, np.zeros(int(0.15 * fs))]
        t += seg.size / fs + 0.15
    assert fs == 44100
    x = signal.resample_poly(np.concatenate(parts), 160, 147)  # to common.FS
    path = OUT / "scale_ref.wav"
    if not path.exists():
        sf.write(path, x * common.loudness_gain(x), common.FS)
    return x, float(common.FS), notes, t


def finish(name: str, x: np.ndarray) -> None:
    """``common.finish`` without the plate (the user, round 6: the plate is a mess on low
    notes)."""
    from tutti.core import common

    common.finish("fable", name, x, root=OUT.parent)
    (OUT / f"{name}_plate.wav").unlink(missing_ok=True)


def play(job: dict) -> dict:
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en
    from tutti.strings.violin import thermal as th
    from tutti.strings.violin import violin as vn

    j = {**DEFAULTS, **job}
    pc = piece_of(j["piece"])
    keep = play.__dict__.setdefault(
        "keep",
        {"points": vn.RIBBON_POINTS, "law": db.THERMAL_LAW, "t60": db.STRING_T60_F2_S,
         "lean": (ce.STOP_LEAN_LOW, ce.STOP_LEAN_HIGH), "zp": db.FORCE_Z_POWER,
         "profile": dict(db.PROFILE), "mu": th.W03_MU, "fall": th.W03_FALL_K,
         "hair": db.HAIR_K_N_M, "ribbon": db.RIBBON_WIDTH_M, "body": db.BODY},
    )  # fmt: skip
    moved = j["body_f"] or {}
    db.BODY = dataclasses.replace(
        keep["body"],
        signature=tuple(
            dataclasses.replace(m, f_hz=moved.get(m.name, m.f_hz)) for m in keep["body"].signature
        ),
    )
    db.HAIR_K_N_M = keep["hair"] * j["hair"]
    tf = play.__dict__.setdefault("thermal_force", db.THERMAL_FORCE_N)
    db.THERMAL_FORCE_N = tf if j["thermal_force"] is None else j["thermal_force"]
    db.RIBBON_WIDTH_M = keep["ribbon"] if j["ribbon_m"] is None else j["ribbon_m"]
    from tutti.strings.violin import player as pl

    db.PROFILE = {**keep["profile"], **(j["profile"] or {}),
                  "ROSIN_NOISE": j["rosin"] * pl.ROSIN_NOISE, "ROSIN_BAND_HZ": tuple(j["band"]),
                  "ROSIN_POINTS": max(j["points"] or 0, pl.ROSIN_POINTS)}  # fmt: skip
    base_bm = play.__dict__.setdefault("bow_model", db.bow_model)
    slip_v = j["slip_v"]

    def bow_model(kind=db.BOW, speed_m_s=None):
        bm = base_bm(j["bow_kind"] or kind, speed_m_s)
        if bm is not None and j["hair_waves"]:
            bm = dataclasses.replace(bm, hair_waves=hair_waves(j["hair_waves"], bm.hair_k_n_m))
        if bm is None or not slip_v:
            return bm
        return dataclasses.replace(
            bm,
            rosin_slip_v_m_s=slip_v,
            rosin_slip_exp=bm.rosin_slip_exp if j["slip_exp"] is None else j["slip_exp"],
            rosin_slip_cap=bm.rosin_slip_cap if j["slip_cap"] is None else j["slip_cap"],
        )

    db.bow_model = bow_model
    th.W03_MU = keep["mu"] if j["mu_s"] is None else (j["mu_s"], keep["mu"][1])
    th.W03_FALL_K = keep["fall"] * (1.0 if j["fall"] is None else j["fall"])
    vn.RIBBON_POINTS = keep["points"] if j["points"] is None else j["points"]
    db.THERMAL_LAW = keep["law"] if j["law"] is None else j["law"]
    db.STRING_T60_F2_S = keep["t60"] if j["t60_2k"] is None else tuple(j["t60_2k"])
    t1 = play.__dict__.setdefault("t60_500", db.STRING_T60_F1_S)
    db.STRING_T60_F1_S = t1 if j["t60_500"] is None else tuple(j["t60_500"])
    ce.STOP_LEAN_LOW, ce.STOP_LEAN_HIGH = keep["lean"] if j["stop_lean"] is None else j["stop_lean"]
    zp = keep["zp"]
    db.FORCE_Z_POWER = zp if j["z_power"] is None else (zp[0], j["z_power"], zp[2])

    kw = {} if j["only_string"] is None else {"only_string": j["only_string"]}
    ons = [t for t, _ in pc.NOTES] + [pc.END_S]
    events = pc.events() if j["vels"] is None else pc.events(j["vels"])
    if j["strokes"] == "each":
        kw["strokes"] = list(zip(ons[:-1], ons[1:], strict=True))
    elif j["strokes"] is not None and not isinstance(j["strokes"], str):
        kw["strokes"] = [(ons[a], ons[b]) for a, b in j["strokes"]]
    elif j["strokes"] in ("adjacent", "cross"):
        _, plan0 = db.perform_plan(
            events, pc.END_S + 1.0, seed=j["seed"], natural=True, vibrato=j["vibrato"], **kw
        )
        st = [int(p[2].string) for p in plan0.notes]
        gap = 2 if j["strokes"] == "adjacent" else 1
        cuts = [0] + [k for k in range(1, len(st)) if abs(st[k] - st[k - 1]) >= gap]
        ends = cuts[1:] + [len(st)]
        cuts = sorted(
            set(cuts) | {k for a, b in zip(cuts, ends, strict=True) for k in range(a + 4, b, 4)}
        )
        ends = cuts[1:] + [len(st)]
        kw["strokes"] = [(ons[a], ons[b]) for a, b in zip(cuts, ends, strict=True)]
    ctl, plan = db.perform_plan(
        events, pc.END_S + 1.0, seed=j["seed"], natural=True, vibrato=j["vibrato"], **kw
    )
    fs = en.FS_SIM
    v_ref = db.THERMAL_SPEED_M_S
    if j["floor_v"] is not None:
        v = ctl.bow_v_m_s
        fast = np.abs(v) > 0.03  # inside a stroke, not the turn
        ctl.bow_v_m_s = np.where(fast, np.sign(v) * np.maximum(np.abs(v), j["floor_v"]), v)
    ctl.bow_v_m_s = ctl.bow_v_m_s * j["speed"]
    ctl.bow_x_m = ctl.bow_x_m * j["x"]
    ctl.bow_force_n = ctl.bow_force_n * j["force"]
    if j["gesture"]:
        gesture(ctl, plan, pc.NOTES, j["gesture"], fs)
    if j["damp_open"]:
        damp_open(ctl, plan, pc.NOTES, pc.END_S, j["damp_open"], fs)
    if j["speed_force"]:
        g = np.clip(np.abs(ctl.bow_v_m_s) / v_ref, 0.3, 3.0) ** j["speed_force"]
        ctl.bow_force_n = ctl.bow_force_n * g[:, None]
    if j["patch"]:
        from tutti.strings.violin import player

        slow = player._wander(ctl.bow_v_m_s.size, j["seed"], "fable bass patch", (4.0, 30.0))
        ctl.rosin = ctl.rosin + j["patch"] * slow[:, None]
    if j["grain_patch"]:
        from tutti.strings.violin import player

        depth, band = j["grain_patch"]
        slow = player._wander(ctl.bow_v_m_s.size, j["seed"], "fable bass grain", tuple(band))
        ctl.rosin = ctl.rosin * np.maximum(1.0 + depth * slow[:, None], 0.0)
    out = simulate(ctl, j["torsion"], j["stick"], j["bounce"], j["oversample"], j["hand"])
    z = db.impedances()
    corr = db.stop_correction_m()
    rows = []
    for k, (t0, m) in enumerate(pc.NOTES):
        t1 = pc.NOTES[k + 1][0] if k + 1 < len(pc.NOTES) else pc.END_S
        s = int(plan.notes[k][2].string)
        off = m - db.OPEN_MIDI[s]
        f0 = 440 * 2 ** ((m - 69) / 12)
        speaking = db.LENGTH_M * 2 ** (-off / 12) - (corr(s, off) if off else 0.0)
        a, b = int(t0 * fs), int(t1 * fs)
        mid = slice(a + (b - a) // 3, b)
        vb = float(np.median(np.abs(ctl.bow_v_m_s[mid])))
        fn = float(np.median(ctl.bow_force_n[mid, s]))
        x = float(np.median(ctl.bow_x_m[mid]))
        beta = x / speaking
        row = {"k": k, "t": t0, "dur": t1 - t0, "midi": m, "name": name(m), "string": "EADG"[s],
               "offset": off, "v": vb, "n": fn, "x_mm": x * 1e3, "beta": beta,
               "schelleng": fn * beta / (z[s] * max(vb, 1e-3)),
               "turn": bool(np.sign(ctl.bow_v_m_s[a + int(0.1 * fs)]) != np.sign(ctl.bow_v_m_s[a - int(0.05 * fs)]))}  # fmt: skip
        period = fs / f0
        for tag, (u0, u1) in {"early": (0.0, 0.4), "late": (0.4, 1.0)}.items():
            i0, i1 = a + int(u0 * (b - a)), a + int(u1 * (b - a))
            sgn = np.sign(ctl.bow_v_m_s[i0:i1])
            dv = out["slip"][i0:i1, s] * sgn
            vv = float(np.median(np.abs(ctl.bow_v_m_s[i0:i1])))
            st = db.slip_starts(dv, max(vv, 0.02))
            iv = np.diff(st) / period
            n = max(iv.size, 1)
            row[tag] = {
                "helm": float(np.sum(np.abs(iv - 1) < 0.1) / n),
                "up": float(np.sum(iv < 0.7) / n),
                "down": float(np.sum(iv > 1.5) / n),
                "per": float(st.size / max((i1 - i0) / period, 1e-9)),
                "motion": db.classify_motion(dv, f0, max(vv, 0.02)),
            }
        rows.append(row)
    # a note is settled when its late part's slips come a period apart (the count alone reads a
    # slowing bow before the next note as "raucous")
    res = {"job": job, "rows": rows, "ok": int(sum(r["late"]["helm"] >= 0.9 for r in rows)),
           "early": int(sum(r["early"]["helm"] >= 0.6 for r in rows))}  # fmt: skip
    # the sound itself against the bassist's same notes (``fable_bass_ear``); "octave" is left out
    # of the count here: it is the body's (the bridge force's odd share is the sawtooth's on every
    # note), not the bowing's
    import fable_bass_ear as ear

    from tutti.core import common

    wav = db.to_wav(out["radiated"], common.FS)
    refs = play.__dict__.setdefault("refs", {})
    if j["piece"] not in refs and j["piece"] != "ode":
        if j["piece"] in ("scale", "notes"):
            xr, fr, nr, er = scale_ref()
            refs[j["piece"]] = ear.note_measures(xr, fr, nr, er)
        else:
            refs["phrase"] = ear.phrase(OUT / "phrase_ref.wav")
    heard = ear.note_measures(wav, float(common.FS), pc.NOTES, pc.END_S)
    # (a piece with no recording of the bassist's: each note against itself, no flags)
    ref = refs.get(j["piece"], heard)
    for r, h, q in zip(rows, heard, ref, strict=True):
        r["heard"] = h
        r["flags"] = [f for f in ear.flags(h, q) if f != "octave"]
        r["late_ms"] = h["rise"] - q["rise"]
    res["faults"] = int(sum(bool(r["flags"]) or r["late"]["helm"] < 0.9 for r in rows))
    res["late_notes"] = int(sum("late" in r["flags"] for r in rows))
    if "normal_n" in out:
        import fable_bass_bounce as fbb

        res["normal"] = fbb.normal_stats(out["normal_n"], ctl.bow_force_n)
        # the hair's and the player's force, every string's summed, per ms
        ms = int(fs / 1000)
        m_ = out["normal_n"].shape[0] // ms * ms
        res["normal_ms"] = out["normal_n"][:m_].sum(1).reshape(-1, ms).mean(1).tolist()
        res["force_ms"] = ctl.bow_force_n[:m_].sum(1).reshape(-1, ms).mean(1).tolist()
    if j["hand"]:  # the bow's own speed: its ripple in each note's later half, re the plan's
        v = en.hand_speed(ctl.bow_v_m_s, out["bow_n"], hand_of(j["hand"]))
        for r in rows:
            a, b = int((r["t"] + 0.5 * r["dur"]) * fs), int((r["t"] + 0.9 * r["dur"]) * fs)
            vp = ctl.bow_v_m_s[a:b]
            r["hand_ripple"] = float(np.std(v[a:b] - vp) / max(np.mean(np.abs(vp)), 1e-6))
        if job.get("keep_audio"):
            res["bow_v"] = v[:: int(fs / 1000)].astype(np.float32)
            res["plan_v"] = ctl.bow_v_m_s[:: int(fs / 1000)].astype(np.float32)
    if job.get("keep_audio"):
        res["wav"] = wav
    return res


BOWING = {"profile": {"CHANGE_ACCEL": 0.0, "CROSS_SPEED": 0.5}, "strokes": "adjacent"}
# the takes for the ear (``render``): name -> (job, through the three basses' curve?)
TAKES2 = {
    "phrase2_1_today": ({}, True),
    "phrase2_2_bassists_bowing": (BOWING, True),
    "phrase2_3_bowing_patchy_rosin": ({**BOWING, "patch": 0.2}, True),
    "phrase2_4_bowing_patchy_sticky_rosin": ({**BOWING, "patch": 0.2, "mu_s": 1.6}, True),
    "phrase2_5_bassists_bowing_no_curve": (BOWING, False),
    "_seed1": ({**BOWING, "seed": 1}, None),
    "_seed2": ({**BOWING, "seed": 2}, None),
    "_seed3": ({**BOWING, "seed": 3}, None),
}


def render(workers: int, which: str = "3") -> None:
    import fable_bass_bodymap as bm
    import fable_bass_stutter as fs_

    from tutti.core import common

    TAKES = {"2": TAKES2, "3": TAKES3, "4": TAKES4, "5": TAKES5, "5b": TAKES5B, "6": TAKES6,
             "6b": TAKES6B}[which]  # fmt: skip
    jobs = [{**job, "keep_audio": curve is not None} for job, curve in TAKES.values()]
    with ProcessPoolExecutor(min(workers, len(jobs))) as ex:
        out = list(ex.map(play, jobs))
    fc, g = fs_.shared_curve()
    raw = {}
    for (name, (_job, curve)), r in zip(TAKES.items(), out, strict=True):
        wav = r.pop("wav", None)
        r["job"] = {k: v for k, v in r["job"].items() if k != "keep_audio"}
        show(r)
        if wav is not None:
            raw[name] = wav
        if curve is not None:
            finish(name, bm._eq(wav, common.FS, fc, g) if curve else wav)
    np.savez(OUT / f"phrase_takes{which}_audio.npz", **raw)
    (OUT / f"phrase_takes{which}.json").write_text(
        json.dumps(dict(zip(TAKES, out, strict=True)), indent=1, default=float) + "\n",
        encoding="utf-8", newline="\n",
    )  # fmt: skip


def show(res: dict) -> None:
    print(f"\n{res['job']}: settled late {res['ok']} of {len(res['rows'])}, early {res['early']}")
    print(" k note str +st  dur   v m/s  N     x mm  beta  Nb/Zv turn |"
          " early helm/up/down  slips | late helm/up/down  slips  motion")  # fmt: skip
    for r in res["rows"]:
        e, la = r["early"], r["late"]
        print(f"{r['k']:2} {r['name']:4} {r['string']}  {r['offset']:2}  {r['dur']:.2f}  {r['v']:.2f}  {r['n']:5.1f}"
              f" {r['x_mm']:5.0f}  {r['beta']:.3f} {r['schelleng']:5.2f}  {'T' if r['turn'] else '-'}  |"
              f" {e['helm']:.2f} {e['up']:.2f} {e['down']:.2f}  {e['per']:.2f} |"
              f" {la['helm']:.2f} {la['up']:.2f} {la['down']:.2f}  {la['per']:.2f}  {la['motion']}")  # fmt: skip


# the bassist's turns: a bow change no faster than the string's own attack (Guettler's acceleration
# per string, ``bass.ATTACK_STRING``; the violinist's 7.6 m/s^2 floor off), and a new bow where a
# crossing skips a string
BASE = {"profile": {"CHANGE_ACCEL": 0.0}, "strokes": "adjacent"}
# round 3, the grip: a bow change as quick as the violinist's, the new stroke starting at 3 x the
# note's force (eased over ``player.BITE_EASE_S``), the bow at half speed through a crossing, a new
# bow where a crossing skips a string
GRIP = {
    "profile": {"CHANGE_ACCEL": 7.6, "LEGATO_BITE": 3.0, "CROSS_SPEED": 0.5},
    "strokes": "adjacent",
}
# the user's pick of round 3 (the grip, the stickier rosin; the top end is added for the takes)
BEST = {**GRIP, "mu_s": 1.4}
# round 4: the wide ribbon (24 mm, 4 contact points; 18 mm has 3)
WIDE = {**BEST, "ribbon_m": 0.024}
# the widest ribbon tried: 36 mm on 6 contact points (a stand-in for the real ribbon's ~90 hairs,
# not a real bow's width)
WIDE6 = {**BEST, "ribbon_m": 0.036, "points": 6}
# round 3's top end: the grain as friction noise made by sliding (``fable_bass_stutter.py`` "top")
TOP = {"slip_v": 1.0, "band": (3000.0, 12000.0), "rosin": 4.0}
TAKES3 = {
    "phrase3_1_grip": (GRIP, True),
    "phrase3_2_grip_top_end": ({**GRIP, **TOP}, True),
    "phrase3_3_grip_top_end_sticky": ({**GRIP, **TOP, "mu_s": 1.4}, True),
    "_seed1": ({**GRIP, **TOP, "seed": 1}, None),
    "_seed2": ({**GRIP, **TOP, "seed": 2}, None),
    "_seed3": ({**GRIP, **TOP, "seed": 3}, None),
}

TOP8 = {**TOP, "rosin": 8.0}
# round 4: the user's pick of round 3 (the grip, the top end, the stickier rosin) on the wide ribbon
TAKES4 = {
    "phrase4_1_wide_ribbon": ({**WIDE6, **TOP}, True),
    "phrase4_2_wide_ribbon_more_top": ({**WIDE6, **TOP8}, True),
    "phrase4_3_ribbon_24mm": ({**WIDE, **TOP}, True),
    "_seed1": ({**WIDE6, **TOP, "seed": 1}, None),
    "_seed2": ({**WIDE6, **TOP, "seed": 2}, None),
    "_seed1_more_top": ({**WIDE6, **TOP8, "seed": 1}, None),
}
# round 5: the bow's bounce on round 4's pick, and the finer ribbon (6 points in the real 18 mm, on
# a 4 x rate's grid) against today's 3 points and round 4's 36 mm, the top end the same on each
FINE = {**BEST, "points": 6, "oversample": 4}
# the top end's noise uneven along the hair (the held E2's measures nearest his at 0.4, 2-12 Hz)
UNEVEN = {"grain_patch": (0.4, (2.0, 12.0))}
TAKES5B = {
    "phrase5_6_wide_ribbon_uneven_grain": ({**WIDE6, **TOP8, **UNEVEN}, True),
    "phrase5_7_real_ribbon_uneven_grain": ({**BEST, **TOP8, **UNEVEN}, True),
    "phrase5_8_wide_ribbon_uneven_grain_more": (
        {**WIDE6, **TOP8, "grain_patch": (0.7, (2.0, 12.0))},
        True,
    ),
}
# round 6: the scale (``Scale``), a bow a note
SCALE = {"piece": "scale", "strokes": "each"}
STRONG = {"bounce": {"c": 1.0}}
TAKES6 = {
    "scale6_1_round4_pick": ({**WIDE6, **TOP8, **SCALE}, True),
    "scale6_2_bounce_strong": ({**WIDE6, **TOP8, **STRONG, **SCALE}, True),
    "scale6_3_second_polarization_alone": (
        {**WIDE6, **TOP8, "bounce": {"c": 1.0, "bounce": False}, **SCALE},
        True,
    ),
    "scale6_4_no_top_noise": ({**WIDE6, **STRONG, **SCALE}, True),
}
# round 6's top end: the grain following the sliding speed's square (the engine's law is its
# 0.75 power), so it sounds in the main slip only: a tick a period, the harmonics clean under 2 kHz
# (``fable_bass_depth.py`` "tick", "tick2"; design: fitted to the bassist's noise at 4 kHz)
TICK = {"slip_v": 1.0, "band": (3000.0, 12000.0), "rosin": 5.0, "slip_exp": 2.0}
TICK_REAL = {"slip_v": 1.0, "band": (4000.0, 16000.0), "rosin": 5.0, "slip_exp": 2.0}
# round 8's pick (the user: "I like the hair absorbs version ... less distorted, we should go with
# it", `notes8_5`): the rosin's own grip, no second polarization, the tick, the hair carrying waves
PICK8 = {**GRIP, **TICK_REAL, "hair_waves": {"q": 5.0}}
TAKES6B = {
    "phrase6_1_clean_tick": ({**WIDE6, **STRONG, **TICK}, True),
    "phrase6_2_clean_tick_real_ribbon": ({**BEST, **STRONG, **TICK_REAL}, True),
}
TAKES5 = {
    "phrase5_1_real_ribbon_3_points": ({**BEST, **TOP8}, True),
    "phrase5_2_real_ribbon_6_points": ({**FINE, **TOP8}, True),
    "phrase5_3_wide_ribbon_bounce": ({**WIDE6, **TOP8, "bounce": {}}, True),
    "phrase5_4_real_ribbon_6_points_bounce": ({**FINE, **TOP8, "bounce": {}}, True),
    "phrase5_5_wide_ribbon_bounce_strong": ({**WIDE6, **TOP8, "bounce": {"c": 1.0}}, True),
}

# The body's low peaks moved from GBA08's large five-string (A0 63, T1 94 Hz) to the ordinary
# basses' (A82, B04: A0 65-67, T1 110-115 Hz; B04's next plate mode A2 150 / 158 Hz), and the plate
# modes P119 / P237 radiating less (the audit: 11-15 dB over GBA08's Fig. 8, read by eye). As an EQ
# on a finished take (|new radiativity / today's|): the string does not feel the moved modes here.
# provisional: a probe for the ear, not a fit
BODIES = {
    "ordinary_peaks": {"f": {"A0": 66.0, "T1": 112.0, "P119": 150.0}},
    "ordinary_peaks_quiet_plates": {
        "f": {"A0": 66.0, "T1": 112.0, "P119": 150.0}, "area": {"P119": 0.3, "P237": 0.3},
    },
    "quiet_plates": {"area": {"P119": 0.3, "P237": 0.3}},
}  # fmt: skip


def body_eq(var: dict) -> tuple[np.ndarray, np.ndarray]:
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import body as bd

    modes = bd.unit_modes(db.BODY, db.BODY_UNIT)
    areas = db.radiating_areas(modes, db.RADIATION)
    old = [bd.Mode(m.name, m.f_hz, m.q, m.mass_kg, a) for m, a in zip(modes, areas, strict=True)]
    new = [
        bd.Mode(m.name, var.get("f", {}).get(m.name, m.f_hz), m.q, m.mass_kg,
                m.area_m2 * var.get("area", {}).get(m.name, 1.0))
        for m in old
    ]  # fmt: skip
    f = np.geomspace(20.0, 12000.0, 6000)
    r0 = np.abs(bd.radiativity(bd.state_space(db.BODY, old), f))
    r1 = np.abs(bd.radiativity(bd.state_space(db.BODY, new), f))
    return f, 20 * np.log10(r1 / r0)


def bodies(take: str) -> None:
    """``take``'s raw audio through each of ``BODIES`` (and the three basses' curve), the notes'
    odd share and faults against the bassist's, and the takes written."""
    import bass_phil_copy as pc
    import fable_bass_bodymap as bm
    import fable_bass_ear as ear
    import fable_bass_stutter as fs_

    from tutti.core import common

    wav = np.load(OUT / "phrase_takes3_audio.npz")[take]
    ref = ear.phrase(OUT / "phrase_ref.wav")
    fc, g = fs_.shared_curve()
    opts = {"as is": wav, "three basses' curve": bm._eq(wav, common.FS, fc, g)}
    for name, var in BODIES.items():
        f, gd = body_eq(var)
        opts[name] = bm._eq(wav, common.FS, f, gd)
        opts[name + " + curve"] = bm._eq(opts[name], common.FS, fc, g)
    print(f"{'odd share / level dB':34}" + " ".join(f"{r['name']:>10}" for r in ref))
    print(f"{'the bassist':34}" + " ".join(f"{r['odd']:.2f} {r['level']:+5.1f}" for r in ref))
    for name, x in opts.items():
        rows = ear.note_measures(x, float(common.FS), pc.NOTES, pc.END_S)
        octv = sum("octave" in ear.flags(r, q) for r, q in zip(rows, ref, strict=True))
        weak = sum("weak" in ear.flags(r, q) for r, q in zip(rows, ref, strict=True))
        err = np.sqrt(
            np.mean([(r["level"] - q["level"]) ** 2 for r, q in zip(rows, ref, strict=True)])
        )
        print(f"{name[:33]:34}" + " ".join(f"{r['odd']:.2f} {r['level']:+5.1f}" for r in rows)
              + f"   octave {octv} weak {weak}  levels rms {err:.1f} dB")  # fmt: skip
    for name in BODIES:
        common.finish("fable", f"{take}_body_{name}", opts[name], root=OUT.parent)
        common.finish(
            "fable", f"{take}_body_{name}_curve", opts[name + " + curve"], root=OUT.parent
        )


SETS = {
    "force":[{"force": f} for f in (0.7, 0.85, 1.0, 1.2, 1.4, 1.7)],
    "place": [{"x": x} for x in (0.7, 0.85, 1.15, 1.3)],
    "speed": [{"speed": s} for s in (0.7, 0.85, 1.15, 1.3)],
    "points": [{"points": p} for p in (1, 2, 4)],
    "seeds": [{"seed": s} for s in (1, 2, 3, 4)],
    "turns": [
        {"profile": {"CHANGE_ACCEL": 0.0}},
        {"profile": {"CHANGE_ACCEL": 2.0}},
        {"strokes": "each"},
        {"profile": {"CHANGE_ACCEL": 0.0}, "strokes": "each"},
        {"profile": {"CHANGE_ACCEL": 2.0}, "strokes": "each"},
        {"profile": {"CHANGE_ACCEL": 0.0}, "strokes": "adjacent"},
        {"profile": {"CROSS_SPEED": 0.5}},
        {"profile": {"CROSS_SPEED": 0.5, "CROSS_FORCE": 1.3}},
        {"profile": {"CHANGE_ACCEL": 0.0, "CROSS_SPEED": 0.5}},
        {"profile": {"CHANGE_ACCEL": 0.0}, "strokes": "each", "speed": 0.7},
    ],
    # how fast a bow change may be and stay clean: the turn's acceleration (m/s^2; 0: the string's
    # own attack), the force's bite at the new stroke (x the note's, eased over BITE_EASE_S)
    "attack": [
        {"strokes": "adjacent", "profile": {"CROSS_SPEED": 0.5, **p}, **extra}
        for p, extra in (
            ({"CHANGE_ACCEL": 0.0}, {}),
            ({"CHANGE_ACCEL": 1.5}, {}),
            ({"CHANGE_ACCEL": 3.0}, {}),
            ({"CHANGE_ACCEL": 3.0, "LEGATO_BITE": 2.0}, {}),
            ({"CHANGE_ACCEL": 3.0, "LEGATO_BITE": 3.0}, {}),
            ({"CHANGE_ACCEL": 7.6, "LEGATO_BITE": 3.0}, {}),
            ({"CHANGE_ACCEL": 1.5, "LEGATO_BITE": 2.0}, {}),
            ({"CHANGE_ACCEL": 3.0}, {"force": 1.3}),
            ({"CHANGE_ACCEL": 3.0, "LEGATO_BITE": 2.0, "CHANGE_FORCE": 1.0}, {}),
            ({"CHANGE_ACCEL": 3.0, "LEGATO_BITE": 2.0}, {"speed": 0.85}),
        )
    ],
    # the grip: a quick turn with the force's bite, and the same bite landing on a new string
    "attack2": [
        {"strokes": s, "profile": {"CROSS_SPEED": 0.5, "CHANGE_ACCEL": 7.6, **p}}
        for p, s in (
            ({"LEGATO_BITE": 3.0, "CROSS_FORCE": 2.0}, "adjacent"),
            ({"LEGATO_BITE": 3.0, "CROSS_FORCE": 3.0}, "adjacent"),
            ({"LEGATO_BITE": 4.0}, "adjacent"),
            ({"LEGATO_BITE": 5.0}, "adjacent"),
            ({"LEGATO_BITE": 4.0, "CHANGE_ACCEL": 12.0}, "adjacent"),
            ({"LEGATO_BITE": 3.0, "CROSS_FORCE": 2.0, "CROSS_SPEED": 1.0}, "adjacent"),
            ({"LEGATO_BITE": 3.0, "BITE_EASE_S": 0.08}, "adjacent"),
            ({"LEGATO_BITE": 4.0, "CROSS_FORCE": 2.0, "BITE_EASE_S": 0.08}, "adjacent"),
            ({"LEGATO_BITE": 3.0}, "each"),
            ({"LEGATO_BITE": 4.0}, "each"),
        )
    ],
    # control: what the model's strings lack. The strings' torsion: the E string's first torsional
    # mode 294-465 Hz (WSW10: ratio 7.1-11.3 on 41.2 Hz), Q 17 (BSW05); the other strings' ratios and
    # every string's torsional impedance provisional (the cello's M16: Z_T / Z0 1.8 on the C, 2.7 on
    # the D)
    "torsion": [
        {**BEST, "seed": sd, **var}
        for var in (
            {},
            {"torsion": {"ratio": (9.2, 8.0, 7.0, 7.0), "zt": 2.0, "q": 17.0}},
            {"torsion": {"ratio": (9.2, 8.0, 7.0, 7.0), "zt": 1.0, "q": 17.0}},
            {"torsion": {"ratio": (9.2, 8.0, 7.0, 7.0), "zt": 4.0, "q": 17.0}},
            {"torsion": {"ratio": (9.2, 8.0, 7.0, 7.0), "zt": 2.0, "q": 8.0}},
            {"torsion": {"ratio": (7.1, 6.2, 5.4, 5.4), "zt": 2.0, "q": 17.0}},
            {"torsion": {"ratio": (11.3, 9.8, 8.6, 8.6), "zt": 2.0, "q": 17.0}},
        )
        for sd in (7, 1, 2)
    ],
    "bow": [
        {**BEST, "seed": sd, **var}
        for var in (
            {"hair": 0.5}, {"hair": 2.0}, {"ribbon_m": 0.012}, {"ribbon_m": 0.024},
            {"t60_2k": (0.05, 0.25, 0.17, 0.35)}, {"force": 1.15}, {"speed": 0.85},
        )
        for sd in (7, 1, 2)
    ],
    # the ribbon: its width against its number of contact points (``vn.RIBBON_POINTS`` caps them,
    # two grid spacings apart at least: 3 at 18 mm, 4 at 24 mm)
    "ribbon": [
        {**BEST, "seed": sd, **var}
        for var in (
            {"ribbon_m": 0.024, "points": 3},
            {"ribbon_m": 0.030, "points": 5},
            {"ribbon_m": 0.036, "points": 6},
            {"ribbon_m": 0.030, "points": 4},
            {"ribbon_m": 0.024, "hair": 2.0},
        )
        for sd in (7, 1, 2)
    ],
    # a slurred crossing onto a string at rest (the second F#1: 200-310 ms late in every take):
    # the bow nearly stopping and leaning in, or a new bow at every crossing
    "cross": [
        {**WIDE, "seed": sd, **var}
        for var in (
            {"profile": {**GRIP["profile"], "CROSS_SPEED": 0.2}},
            {"profile": {**GRIP["profile"], "CROSS_SPEED": 0.2, "CROSS_FORCE": 2.0}},
            {"profile": {**GRIP["profile"], "CROSS_SPEED": 0.2, "CROSS_FORCE": 3.0}},
            {"profile": {**GRIP["profile"], "CROSS_SPEED": 0.05, "CROSS_FORCE": 3.0}},
            {"strokes": "cross"},
        )
        for sd in (7, 1, 2)
    ],
    # the bow's bounce (``engine.Bounce``, ``fable_bass_bounce.bounce_of``): the second
    # polarization alone, the bounce at the hair's middle (hand-held Q 17, the hair's loss from
    # the steel axis' Q 40), a stronger coupling at the bridge, a firm hand, near the frog
    "bounce": [
        {**WIDE6, "seed": sd, **var}
        for var in (
            {"bounce": {"bounce": False}},
            {"bounce": {}},
            {"bounce": {"c": 1.0}},
            {"bounce": {"q": 5.0}},
            {"bounce": {"hair_m": 0.12}},
            {"bounce": {"hair_m": 0.44}},
        )
        for sd in (7, 1, 2)
    ],
    # the finer ribbon: the real 18 mm with as many contact points as the 36 mm one had, on the
    # finer grid of a 4 x rate (the 3-point ribbon at that rate is the control: what the rate
    # alone does), and the 36 mm ribbon there
    "fine": [
        {**BEST, "seed": sd, "oversample": 4, **var}
        for var in (
            {"points": 3},
            {"points": 6},
            {"ribbon_m": 0.036, "points": 6},
        )
        for sd in (7, 1, 2)
    ],
    # the body's low peaks under the string: GBA08's five-string (A0 63, T1 94 Hz) against the
    # ordinary basses' (A82, B04: A0 65-67, T1 110-115, the next plate mode 150-158 Hz)
    "body": [
        {**WIDE6, "seed": sd, **var}
        for var in (
            {},
            {"body_f": {"A0": 66.0, "T1": 112.0}},
            {"body_f": {"A0": 66.0, "T1": 112.0, "P119": 150.0}},
        )
        for sd in (7, 1, 2)
    ],
    # the grip's robustness: seeds, the bite's neighbours, today's and round 2's for the count
    "grip": [
        {**GRIP, "seed": 1}, {**GRIP, "seed": 2}, {**GRIP, "seed": 3}, {**GRIP, "seed": 4},
        {**GRIP, "profile": {**GRIP["profile"], "LEGATO_BITE": 2.5}},
        {**GRIP, "profile": {**GRIP["profile"], "LEGATO_BITE": 3.5}},
        {}, {**BOWING, "seed": 1},
        {**GRIP, "force": 1.15}, {**GRIP, "mu_s": 1.4},
    ],
    "combo": [
        {**BASE, "mu_s": 1.4},
        {**BASE, "mu_s": 1.6},
        {**BASE, "mu_s": 2.0},
        {**BASE, "speed": 0.85},
        {**BASE, "force": 1.2},
        {**BASE, "profile": {"CHANGE_ACCEL": 0.0, "CROSS_SPEED": 0.5}},
        {**BASE, "profile": {"CHANGE_ACCEL": 0.0, "CROSS_SPEED": 0.5}, "mu_s": 1.6},
        {**BASE, "mu_s": 1.6, "force": 1.2},
        {**BASE, "seed": 1},
        {**BASE, "seed": 2},
    ],
    "rosin": [
        {"mu_s": 1.4}, {"mu_s": 1.6}, {"fall": 0.7}, {"fall": 0.5},
        {"mu_s": 1.4, "fall": 0.7}, {"mu_s": 1.6, "fall": 0.5},
    ],
}  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("diag", "sweep", "render", "bodies"))
    ap.add_argument("--round", default="5", choices=("2", "3", "4", "5", "5b", "6", "6b"))
    ap.add_argument("--take", default="phrase3_2_grip_top_end")
    ap.add_argument("--set", default="force", choices=tuple(SETS))
    ap.add_argument("--job", default="{}")
    ap.add_argument("--workers", type=int, default=10)
    a = ap.parse_args()
    if a.what == "render":
        render(a.workers, a.round)
        return
    if a.what == "bodies":
        bodies(a.take)
        return
    if a.what == "diag":
        res = play(json.loads(a.job))
        show(res)
        tag = "default" if a.job == "{}" else "job"
        (OUT / f"phrase_diag_{tag}.json").write_text(
            json.dumps(res, indent=1, default=float) + "\n", encoding="utf-8", newline="\n"
        )
        return
    jobs = SETS[a.set]
    with ProcessPoolExecutor(min(a.workers, len(jobs))) as ex:
        out = list(ex.map(play, jobs))
    for r in out:
        show(r)
    (OUT / f"phrase_sweep_{a.set}.json").write_text(
        json.dumps(out, indent=1, default=float) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()
