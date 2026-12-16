"""The stopping finger as physics (docs/strings/FINGER_PLAN.md; ``engine.Pad``, the string's
stretch ``engine.simulate(stretch=)``): each instrument's ``FINGER_MODEL`` "pad", the default
since the user's ear (2026-12-11; "press": the spring and damper on a press ramp it replaced, the
reference its stops were fitted with). In Rust (``crates/tutti-strings/src/pad.rs``: the engine's
branch and ``forces``; the instrument's spec carries the pad, ``tutti.strings.spec``) with this
Python as the reference (tests/strings/test_bowed_rust.py, test_pad_strings.py). Built on the
violin; the viola, the cello and the bass take it through ``extras`` (their own strings, board and
fitted stop; the hand's values scaled, ``scale``).

What a landing is here: the fingertip (a mass under the player's force) reaches the string with a
speed, its pulp pushes the string down against the string's own tension, the skin's friction holds
the string's motion across the board as far as the pulp's force allows, the string reaches the
board, and seated between the pulp and the board it is today's stop (the instrument's ``FINGER``:
the violin's fitted to S08 Table VI, the others' to Iowa's stopped plucks). Pushed down, the
string is longer: its tension and pitch rise (Kirchhoff-Carrier).

The player still writes press tracks (``player.perform``'s ``finger_press``, 0..1); ``forces`` reads
them as the finger's force, 1 the full stop's.
"""

from __future__ import annotations

import dataclasses
import math

import numpy as np

from tutti.strings.violin import engine as en
from tutti.strings.violin import fd

# Each string's longitudinal stiffness E A (G D A E), N: D1's Young's moduli (Desvages 2018's
# table, from Pickering 1985) on the core's section, the core D1's rule for bending (radius r / 2:
# the winding carries no tension; provisional), the plain steel E on its whole section. The
# strain at pitch T / E A comes out 6.8, 8.6, 4.4 and 0.72 %: a synthetic core stretches by
# percents, a steel E by well under one (why an E needs a fine tuner).
STRING_EA_N = (
    4.79e9 * math.pi * (0.425e-3 / 2) ** 2,
    4.56e9 * math.pi * (0.44e-3 / 2) ** 2,
    19.5e9 * math.pi * (0.30e-3 / 2) ** 2,
    200e9 * math.pi * 0.13e-3**2,
)
# The grids' room for the tension to rise (the explicit scheme sits at its stability bound: a
# string 5 % tighter needs a spacing 2.5 % wider). Design: a stop pressed in a high position on
# the E raises it ~1.3 %, a snap pizzicato lifted 6 mm ~6 %; past the room the rise is capped.
STRETCH_ROOM = 0.05
# Which instruments' strings stretch. The steel-strung ones don't yet (2026-12-11,
# reports/strings/gestures/finger/pad/README.md "The other strings"): with ``string_ea_n``'s E A a
# plucked open string glides about as Iowa's do at mf (cello C 13 c, G 5 c, bass E 17 c from the
# first 0.2 s to 0.6-1.2 s; Iowa's 10, 4, 12 c), but the bowed open strings then play far sharp as
# they get loud (cello C -3 / +15 / +63 c at pp / mf / ff, bass E -5 / +28 / +91 c, the string
# swinging 5-17 mm at the player's speeds), where Iowa's cellist and bassists stay within 3 c from
# pp to ff. Either the low strings' swing is too large (the violinists' bow speeds on every
# instrument) or the cores stretch more easily than estimated: open. Off, the finger and the board
# work as built and a pressed string keeps its tension.
STRETCH_ON = {"violin": True, "viola": True, "cello": False, "bass": False}

# Steel, for the steel-cored strings' E A (``string_ea_n``).
STEEL_E_PA = 200e9

# The fingertip (``engine.Pad``).
# - mass 6 g, the hand's damping 3 N s/m: provisional: model knowledge (Hajian & Howe, J. Biomech.
#   Eng. 119, 1997: the index fingertip's effective mass and damping in extension, ~6 g and 2-4
#   N s/m; to verify).
# - the pulp's law N = (b / m)(exp(m c) - 1), b 0.19 N/mm, m 2.1 /mm: provisional: model knowledge
#   (Pawluk & Howe, J. Biomech. Eng. 121, 1999: the fingerpad's instantaneous elastic response
#   against a flat probe; to verify; a string indents the pulp more than a plate).
# - the pulp's damping over its stiffness: the plucking pad's (``violin.PLUCK``: 2.0 N s/m on
#   1.5e3 N/m, 1.3 ms), the same tissue.
# - the pulp's stiffness in shear over that in compression 0.3: provisional: model knowledge (an
#   incompressible pad's G = E / 3; Nakazawa, Ikeura & Inooka, Biol. Cybern. 82, 2000 measured a
#   fingertip's shear stiffness ~0.3-1.5 N/mm growing with the normal force; to verify).
# - the skin's friction on the string 0.8: provisional: model knowledge (a fingertip on a smooth
#   hard surface 0.5-1.5, falling with the load; Derler & Gerhardt, Tribol. Lett. 45, 2012).
# - the board's force at which the string is seated, 0.5 N: design (half of Kinoshita & Obata's
#   lightest playing force on the board, ~1 N at fast tempi, whose notes are clean).
# - the board under the finger: ``violin.BOARD``'s contact per length over the finger's width.
# - the held string's return to its line, 20 ms: design (no source; by the tail after a lift,
#   ``PAD_RETURN_S`` below).
PAD_MASS_KG = 0.006
PAD_HAND_R_N_S_M = 3.0
PAD_PULP_B_N_M = 190.0
PAD_PULP_M_PER_M = 2100.0
PAD_SHEAR_RATIO = 0.3
PAD_MU = 0.8
PAD_SEAT_N = 0.5
# A finger that lands on a sounding string seats it where it lies at that instant, anywhere in
# its swing (0.16 mm aside on the violin's D at mf, more on the cello), and the grip then held it
# there: 0.1-0.3 N sideways under each finger for as long as it stayed down, let go at the lift
# as a pluck of the string below (the user, 2026-12-11: "a pulling off, almost pluck sound of the
# finger as it releases ... very noticable"). After a slurred phrase's last lift the tail stood
# 19-21 dB under the last note on the violin (the old finger's clamp, a spring to the rest line:
# 40-44 dB), 27-40 dB on the viola (43-48), 1.5-11 dB on the cello (12.5-13), 22-23 dB on the
# bass (24-26). The holds' offsets now decay to the string's rest line in this time: the tail
# 45-47, 44-47, 13.4-13.7 and 25-28 dB under (two draws each; 10, 20 and 30 ms alike on the
# cello). Design, no source: what would do it in a hand is the string's own swing shaking the
# seat's friction loose, and the fingertip never still; the time is short against a note and long
# against the string's period. 0: the holds stay where the string was caught.
PAD_RETURN_S = 0.020

# The player's force (``forces``). On the board under a pressed finger Kinoshita & Obata (JASA 126,
# 2009, a force sensor in the fingerboard; as cited by Hofmann & Goebl 2016) measured 2.7 N on
# average, ~1 N at fast tempi, up to 5 N loud; the sensor reads what reaches the board, so the
# finger's own force is that plus what holds the string down there, T h (1 / a + 1 / b) (1-2.5 N
# on this violin). ``HOLD_N``: the force on the board at a full press (the average; by tempo and
# dynamic later, FINGER_PLAN.md F3).
HOLD_N = 2.7
# The player's press track (0..1, made for today's finger) read as a force: up to ``PRESS_SEAT`` the
# finger's force rises to what holds the string on the board (a harmonic's touch at 0.054 and the
# careful lift's at 0.04 hang the string in the pulp), above it the force on the board rises to
# ``HOLD_N``. Design: the knee under the player's sliding press (``player.SLIDE_PRESS`` 0.35), so a
# sliding finger keeps the string on the board, lightly (0.2 N: with the press as a plain share of
# the full force the slide left the board and sounded muffled, 6 dB down;
# reports/strings/gestures/finger/pad/README.md "Everything else the left hand does"). A stand-in
# until the player gives forces itself (FINGER_PLAN.md F3).
PRESS_SEAT = 0.3
# Below the knee the force is the seat force x (press / PRESS_SEAT) ^ TOUCH_EXP. Design: fitted so
# the harmonic glissando sounds at today's finger's level (itself fitted to the Philharmonia
# violinist; ``scripts/strings/finger_pad_arts.py --only hgliss --set TOUCH_EXP=``: 1.0 -8.7 dB,
# 1.25 +2.1 dB, 1.5 +4.9 dB, 2 the open string sounds). Natural harmonics don't care (0.1 dB).
TOUCH_EXP = 1.2
# The finger's speed as it reaches the string: its last ``TAP_M`` in the landing's time, at least
# ``TAP_MIN_S`` (0.5 m/s in ``player.FINGER_CLOSE_S``'s 8 ms; provisional: design. Baader et al.
# 2005 saw the velocity peak at the impact, a tap, without its value). The floor: a finger that
# arrives with its press already full (a shift's arrival, a pizzicato's stop) came out at 4 m/s
# and hit the board with 27-37 N.
TAP_M = 0.004
TAP_MIN_S = 0.008
# A pressed finger moved in one sample by more than its own width (``jump_m``: the instrument's
# ``FINGER.width_m``) has left the string and landed again: the player moves the hand at once at a
# shift between detached notes, 24-32 mm in one sample, and a fingertip kept down through that met
# the board at the new place with 27 N. A smaller step is the fingertip re-placed where it stands
# (it rolls on its pulp): the player's intonation draws move fingers already down by 0.2-2.5 mm at
# a note's start (to 4.7 mm on the cello, 6 mm on the bass), and the finger stays down through
# them. Design. (Until the adoption's tests, 2026-12-11, a jump was a speed, 5 m/s: 52 um in one
# sample at 96 kHz, so every re-placed finger let go for a sample; under a pizzicato that was the
# sample the pluck released, the string slipped 0.7 mm under the fingers and was held there: the
# pluck 6 dB quieter, and a pull-off as loud as the pluck when the finger lifted.)


def name(vn) -> str:
    """The instrument a module is: "violin", "viola", "cello" or "bass"."""
    return vn.__name__.rsplit(".", 1)[-1]


def string_ea_n(vn) -> tuple[float, ...]:
    """Each string's longitudinal stiffness E A, N (low string first).

    - violin: ``STRING_EA_N``.
    - viola (Dominant, perlon cores): the violin's strings' strains at pitch T / E A carried to the
      same maker's viola strings of the same build (C and G as the violin's silver-wound G, 6.8 %;
      D as its D, 8.6 %; A as its aluminium-wound A, 4.4 %). provisional: by analogy, no viola
      string's core measured.
    - cello (M16's Kaplan Solutions) and bass (Spirocore): steel cores. From the string's bending
      stiffness as a solid steel core's, E I = E pi r^4 / 4, so E A = 2 sqrt(pi E (E I)): the
      cello's M16 Table 2.1 E I, the bass's fitted to Iowa's inharmonicity (``bass.ei_n_m2``).
      provisional: design (the windings carry part of a wound string's bending, which makes this
      too high; a rope core bends more easily than it stretches, which makes it too low). The
      strains at pitch come out 0.33-0.62 % on the cello and 0.19-0.37 % on the bass, inside steel
      music strings' working range (model knowledge: 0.2-0.6 %)."""
    from tutti.strings.violin import violin as _violin

    n = name(vn)
    if n == "violin":
        return STRING_EA_N
    if n == "viola":
        g, d, a = (
            t / ea for t, ea in zip(_violin.nominal_tensions_n()[:3], STRING_EA_N[:3], strict=True)
        )
        return tuple(t / e for t, e in zip(vn.tensions_n(), (g, g, d, a), strict=True))
    ei = vn.ei_n_m2() if n == "bass" else [s.ei for s in vn.STRINGS]
    return tuple(2.0 * math.sqrt(math.pi * STEEL_E_PA * x) for x in ei)


def scale(vn) -> float:
    """The instrument's strings' mean tension over the violin's (1 on the violin; ~0.9 the viola,
    2.4 the cello, 5.3 the bass): what the hand's forces are scaled by off the violin.
    provisional: design. What holds a string on the board is T h (1 / a + 1 / b), so a hand that
    keeps the violinists' margin over it presses in proportion (no measured finger forces for the
    larger instruments here)."""
    from tutti.strings.violin import violin as _violin

    # over the violin's nominal tensions: its tuning by the bow moves no other instrument's hand
    return float(np.mean(vn.tensions_n()) / np.mean(_violin.nominal_tensions_n()))


def hold_force_n(vn) -> float:
    """The force on the board at a full press: ``HOLD_N`` x ``scale``."""
    return HOLD_N * scale(vn)


def jump_m(vn) -> float:
    """The step along the string in one sample past which a pressed finger has lifted and landed
    again: the fingertip's own width on the string (the instrument's ``FINGER.width_m``)."""
    return float(vn.FINGER.width_m)


def pad(vn) -> en.Pad:
    """The instrument's fingertip (``vn``: its module): the violin's, the board's force that
    seats the string scaled as the hand's (``scale``), the board's contact over the instrument's
    own finger width."""
    return en.Pad(
        mass_kg=PAD_MASS_KG,
        hand_r_n_s_m=PAD_HAND_R_N_S_M,
        pulp_b_n_m=PAD_PULP_B_N_M,
        pulp_m_per_m=PAD_PULP_M_PER_M,
        pulp_tau_s=vn.PLUCK.r_n_s_m / vn.PLUCK.k_n_m,
        shear_ratio=PAD_SHEAR_RATIO,
        mu=PAD_MU,
        seat_n=PAD_SEAT_N * scale(vn),
        board=vn.BOARD,
        board_k_n_m=vn.BOARD.k_n_m2 * vn.FINGER.width_m,
        board_r_n_s_m=vn.BOARD.r_n_s_m2 * vn.FINGER.width_m,
        # the board's line ends at the nut on every string (the bass's extended E runs past it)
        length_m=(vn.LENGTH_M,) * len(vn.tensions_n()),
        return_s=PAD_RETURN_S,
    )


def clamps_past(vn) -> tuple[int, float] | None:
    """(string, x m from the bridge): the fingers on that string farther out are clamps, not
    fingertips. The bass's C extension (``bass.EXTENSION``): its gate at the nut, its keys beyond
    and the touch that damps the string behind the gate (``bass.gate``) stop the E string as
    ``bass.FINGER`` on their press tracks. From a quarter tone under the nut: no finger stops
    there (the first finger's semitone, with its vibrato, stays 12 mm short of it; the gate sits
    2 mm inside the nut by its stop's correction). None: every finger is a fingertip."""
    if getattr(vn, "EXTENSION", False):
        return (0, vn.LENGTH_M * 2 ** (-0.5 / 12))
    return None


def touch(vn) -> dict:
    """``forces``' values as data (the spec's ``pad.touch``, Rust's ``pad::Touch``)."""
    cl = clamps_past(vn)
    return {
        "hold": float(hold_force_n(vn)),
        "press_seat": PRESS_SEAT,
        "touch_exp": TOUCH_EXP,
        "tap": TAP_M,
        "tap_min_s": TAP_MIN_S,
        "jump": jump_m(vn),
        "tension": [float(t) for t in vn.tensions_n()],
        "ea": [float(e) for e in string_ea_n(vn)] if STRETCH_ON[name(vn)] else None,
        "clamps": None if cl is None else [int(cl[0]), float(cl[1])],
    }


def grids(vn, fs: float = en.FS_SIM) -> list[fd.Grid]:
    """The instrument's grids (``vn.grids``: its own strings and losses) built again with room for
    the tension to rise (``STRETCH_ROOM``)."""
    room = math.sqrt(1 + STRETCH_ROOM)
    return [
        fd.build(g.length_m, g.tension_n, g.rho_a, g.ei, g.t60, fs, h_scale=room)
        for g in vn.grids(fs)
    ]


def stretch(vn, gs: list[fd.Grid], fs: float = en.FS_SIM) -> tuple:
    """Per string (E A, the tension's largest rise on its grid) for ``engine.simulate``."""
    out = []
    for g, ea in zip(gs, string_ea_n(vn), strict=True):
        cap = fd.tension_cap(g.h, g.tension_n, g.rho_a, g.ei, g.t60, fs)
        out.append((ea, 0.999 * (cap - g.tension_n)))
    return tuple(out)


def seat_force_n(vn, string: int, x_m):
    """What holds the open string down on the board at ``x_m`` from the bridge: T h (1 / a +
    1 / b), a and b the string's two parts."""
    length = vn.LENGTH_M
    h = en.open_height(vn.BOARD, string, x_m, length)
    return vn.tensions_n()[string] * h * (1.0 / x_m + 1.0 / (length - x_m))


def sharpening(vn, string: int, x_m):
    """The pitch ratio a stop's own push adds (the string pressed to the board at ``x_m`` is
    longer by h^2 / 2 (1 / a + 1 / b): the tension's rise over the tension, halved in pitch)."""
    length = vn.LENGTH_M
    h = en.open_height(vn.BOARD, string, x_m, length)
    dl = 0.5 * h * h * (1.0 / x_m + 1.0 / (length - x_m))
    return np.sqrt(1.0 + string_ea_n(vn)[string] * dl / length / vn.tensions_n()[string])


def forces(vn, ctl: en.Controls, hold_n: float | None = None) -> en.Controls:
    """``ctl`` with the fingers' forces and landing speeds read from its press tracks
    (``PRESS_SEAT``): a press of 1 is the full stop's force (what holds the string on the board
    there plus ``hold_n``, default the instrument's ``hold_force_n``), a touch its share of the
    seat force. A finger that
    reaches the board while it is down (a stop, a slide) is placed farther from the bridge by its
    stop's own sharpening (a player places by ear; only where the strings stretch, ``STRETCH_ON``);
    a touch stays where it was asked. A landing's
    speed: ``TAP_M`` x the press it rises to, over the rise's time (``TAP_MIN_S`` at least). A
    pressed finger that jumps along the string (``jump_m``) lifts and lands at the new place.
    A clamp (``clamps_past``: the bass's gate and keys) keeps its place and its press track; its
    force is NaN, which the engine reads as today's stop. Rust's ``pad::forces`` is this
    (tests/strings/test_pad_strings.py)."""
    hold = hold_force_n(vn) if hold_n is None else hold_n
    jump_len = jump_m(vn)
    cl = clamps_past(vn)
    fs_ = ctl.finger_string
    x = ctl.finger_x_m.copy()
    p = ctl.finger_press
    f = np.zeros_like(p)
    v = np.zeros_like(p)
    lim = vn.LENGTH_M - 1e-3
    for m in range(p.shape[1]):
        clamp = np.zeros(p.shape[0], dtype=bool)
        if cl is not None:
            clamp = (fs_[:, m] == cl[0]) & (x[:, m] > cl[1])
            f[clamp, m] = np.nan
        live = (fs_[:, m] >= 0) & (p[:, m] > 0.0) & ~clamp
        jump = np.r_[False, np.abs(np.diff(x[:, m])) > jump_len]
        change = np.r_[True, fs_[1:, m] != fs_[:-1, m]] | jump
        starts = np.flatnonzero(live & (np.r_[True, ~live[:-1]] | change))
        ends = np.flatnonzero(live & (np.r_[~live[1:], True] | np.r_[change[1:], True])) + 1
        for i0, i1 in zip(starts, ends, strict=True):
            s = int(fs_[i0, m])
            run = slice(i0, i1)
            pp = p[run, m]
            xs = np.minimum(x[run, m], lim)
            if pp.max() >= PRESS_SEAT and STRETCH_ON[name(vn)]:
                xs = np.minimum(xs * sharpening(vn, s, xs), lim)
            x[run, m] = xs
            f[run, m] = seat_force_n(vn, s, xs) * np.minimum(pp / PRESS_SEAT, 1.0) ** TOUCH_EXP + (
                hold * np.maximum(pp - PRESS_SEAT, 0.0) / (1.0 - PRESS_SEAT)
            )
            # the landing: from the press leaving 0 (or the finger changing string) to where its
            # rise ends
            rise = np.flatnonzero(np.diff(pp[: en.FS_SIM]) <= 0.0)
            k = int(rise[0]) if rise.size else 0
            dur = max((k + 1) / en.FS_SIM, TAP_MIN_S)
            land = i0
            if jump[i0] and i0 > 0 and live[i0 - 1] and i1 - i0 > 1:
                f[i0, m] = 0.0  # off the string for a sample: the engine lands it anew
                land = i0 + 1
            v[land, m] = TAP_M * min(float(pp[k]), 1.0) / dur
    return dataclasses.replace(ctl, finger_x_m=x, finger_force_n=f, finger_v_m_s=v)


# The strings' vertical polarization at the bridge. False: private to the finger (the bridge rigid
# to it, c = 0): the pad's force, the board and the stretch work on it, and the bowed polarization
# plays on today's body, so today's decays hold (S08 Table VI). True: on the body's own vertical
# answer (``violin.body(vertical=True)``, the struck and snapped notes' setting), where a landing's
# tap is heard; it also couples the two polarizations at the bridge, which moves every plucked
# decay (the open D's 0.42 -> 0.38 s, the stopped / open ratio 0.655 -> 0.91: the fits to S08 and
# Iowa would need redoing in it; reports/strings/gestures/finger/pad/README.md).
VERTICAL_BODY = False


def world(vn, unit=None, mute_kg: float = 0.0, struck: bool = False) -> dict:
    """The engine's arguments the pad needs: the grids with room, the stretch, the body and the
    vertical polarization's end (``VERTICAL_BODY``; struck and snapped notes always the body's)."""
    from tutti.strings.violin import body as bd

    gs = grids(vn)
    own = VERTICAL_BODY or struck
    return {
        "grids": gs,
        "body": bd.with_mute(vn.body(unit, vertical=own), mute_kg, vn.MUTE_F_HZ, vn.MUTE_Q),
        "vertical": 1.0 if own else 0.0,
        "stretch": stretch(vn, gs),
    }


def simulate(vn, ctl: en.Controls, unit, bow, mute_kg: float, tratto: bool, **kw) -> dict:
    """``violin.simulate`` on the pad and the stretching strings, built here in Python (``engine``
    "rust": ``engine_rust``'s loop; "python": the reference); the board's barrier too for struck
    and snapped notes."""
    kw.setdefault("engine", "rust")
    snapped = ctl.pluck_angle is not None and bool(np.any(ctl.pluck_angle != 0.0))
    struck = bool(ctl.strikes) or snapped
    if ctl.finger_force_n is None:
        ctl = forces(vn, ctl)
    w = world(vn, unit, mute_kg, struck)
    return en.simulate(
        w.pop("grids"),
        w.pop("body"),
        vn.tratto_friction() if tratto else vn.FRICTION,
        vn.fingers(),
        vn.BOW_WIDTH_M,
        ctl,
        bow_model=vn.bow_model(
            "ribbon" if tratto else vn.BOW if bow is None else bow, vn.bowing_speed(ctl)
        ),
        pluck=vn.PLUCK if ctl.pluck_string is not None else None,
        stick=en.Stick(vn.STICK_MODES_HZ, vn.STICK_Q, vn.STICK_GAIN_PER_N)
        if vn.STICK_GAIN_PER_N
        else None,
        strike=vn.struck_bow() if ctl.strikes else None,
        board=vn.BOARD if struck else None,
        pad=pad(vn),
        **w,
        **kw,
    )


def extras(vn, ctl: en.Controls, struck: bool = False) -> tuple[en.Controls, dict]:
    """For an instrument's own ``simulate`` (the viola's, the cello's, the bass's): ``ctl`` with
    the fingers' forces, and the engine's arguments the pad adds or replaces: ``grids`` (with
    room), ``stretch``, ``pad`` and ``vertical`` (0: the vertical polarization private to the
    finger; 1 for a take with struck or snapped notes, which play on the body's own vertical
    answer). Without the stretch (``STRETCH_ON``) the instrument's own grids play. The bass's C
    extension plays beside the pads (``clamps_past``)."""
    if ctl.finger_force_n is None:
        ctl = forces(vn, ctl)
    out = {"pad": pad(vn), "vertical": 1.0 if struck else 0.0}
    if STRETCH_ON[name(vn)]:
        gs = grids(vn)
        out.update(grids=gs, stretch=stretch(vn, gs))
    return ctl, out
