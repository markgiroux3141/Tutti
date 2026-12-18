"""The tuba's player: the trumpet's player on the tuba, with the horn's rules for what a low
brass instrument's partials ask (docs/brass/TUBA_PLAN.md "T7").

``trumpet_player`` turns a line of notes into the breath, the tongue, the lips and the valves
and reads its instrument from ``trumpet_lab``. Here, as the horn's player does
(``horn_player``), it is given the tuba's (``Follow``, from config/brass/tuba_play.json, written
by scripts/brass/tuba_dynamics.py) for the length of a call (``playing``); the horn's slur rules
(``horn_player.glides``, ``in_slot``, ``reach_cents``, ``slur_from``, ``under_cents``) read the
tuba through the same ``Follow`` interface. Nothing of the trumpet's or the horn's is edited.

The tuba's own:

- **The levels are sound power** (dB re 1 pW) on the velocity: pp 0, mf 0.5, ff 1, the
  players' (TUBA_TOP_FABLE.md: TU Berlin's calibrated tubist's pp and ff, mf 13 dB under ff),
  each note's held inside what its path reaches.
- **The compensating loops move with their pistons** (``compensated``): with valve 4 down the
  air returns through the first three valves, so a compensating loop is open only where both
  its valve and the fourth are down: its travel is the lesser of the two pistons'. The
  trumpet player times each piston on its own; the compensating loops' own timings are
  replaced.
- **The lip's mass per sample** (``tuba_horn.simulate``: the floor of the write-up's lip).

``Habits`` are the horn player's (every amount's source there; none is fitted to a tubist).
Every random draw comes from ``seed`` through ``tutti.core.common.rng`` (the trumpet player's
streams).
"""

from __future__ import annotations

import json
import math
from contextlib import contextmanager
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

from tutti.brass import brass, tuba
from tutti.brass import horn_player as hp
from tutti.brass import trumpet_player as tp
from tutti.brass import tuba_bore as tb
from tutti.brass import tuba_horn as th
from tutti.brass import tuba_radiation as tr
from tutti.brass.brass import FS_SIM, hz
from tutti.brass.trumpet_player import LineNote

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config" / "brass" / "tuba_play.json"
SLURS = ROOT / "config" / "brass" / "tuba_slurs.json"
HAND = "tuba"  # the horn's rules key their practised table by a hand: the tuba has one

DYNAMICS = hp.DYNAMICS
LOUD_OVER_FF_DB = hp.LOUD_OVER_FF_DB
_CONFIG: dict = {}
_PLAYED: dict = {}


def config() -> dict:
    if not _CONFIG:
        if not CONFIG.exists():
            raise FileNotFoundError(f"{CONFIG}: run scripts/brass/tuba_dynamics.py grid path write")
        _CONFIG.update(json.loads(CONFIG.read_text(encoding="utf-8")))
    return _CONFIG


def slurs() -> dict:
    """The practised lip slurs (``horn_player.slurs``' layout, the tuba's own file; {}: none)."""
    if not SLURS.exists():
        return {}
    return json.loads(SLURS.read_text(encoding="utf-8")).get("hands", {})


def practised(p0: int | None, p1: int | None, up: bool, vel: float):
    if p0 is None or p1 is None or p0 == p1:
        return None
    row = slurs().get(HAND, {}).get("up" if up else "down", {}).get(f"{p0}-{p1}")
    if row is None:
        return None
    return (float(np.interp(vel, row["vels"], row["ease"])),
            float(np.interp(vel, row["vels"], row["ratio"])))  # fmt: skip


def tube() -> th.Tube:
    """The tube the dynamics were fitted on: the refitted bore, its loops, the compensating
    loops, the main slide."""
    c = config()
    t = tb.frozen()
    return th.Tube(t.bore, t.loops_m, tuple(c["comp_loops_m"]), float(c["slide_m"]))


def played():
    """(the tube, its horn, its radiation at the sound power), the bell's load prepared once."""
    if not _PLAYED:
        t = tube()
        horn = t.horn()
        rad = tb.rad_of(horn)
        tr.prepare(horn, rad)
        _PLAYED["v"] = (t, horn, rad)
    return _PLAYED["v"]


class Follow(hp.Follow):
    """``horn_player.Follow`` for the tuba: what ``trumpet_player`` reads, from the tuba's
    config (the horn's methods, which read only ``self.rows``)."""

    def __init__(self) -> None:  # noqa: D107 (the horn's reads a hand from the horn's file)
        c = config()
        self.hand = HAND
        self.slide_m = float(c["slide_m"])
        self.tube = tube()
        self.n_valves = self.tube.n_valves
        # the horn's rules read a note's fingering as "valves" (``horn_player.slur_from``)
        self.rows = {int(m): {**v, "valves": list(v["keys"])} for m, v in c["notes"].items()}

    def row(self, midi: int) -> dict:
        if midi not in self.rows:
            raise KeyError(
                f"the tuba has no {tuba.name_of(midi)} (concert MIDI {midi}): "
                f"{tuba.name_of(min(self.rows))} to {tuba.name_of(max(self.rows))}"
            )
        return self.rows[midi]

    def chart(self) -> brass.Chart:
        t = self.tube

        def note(m: int):
            if m not in self.rows:
                return None
            return th.keys_down(self.rows[m]["keys"], t), self.rows[m]["ratio"] * hz(m)

        return brass.Chart(self.n_valves, note, "tuba")

    def embouchure(self, midi: int) -> tuple[float, float]:
        return th.LIP.width_m, th.LIP.mu_hz

    def mass_x(self, midi: int) -> float:
        """The lip's mass by the note (``tuba_horn.mass_track``; TUBA_PLAN.md "T8"): the
        config's, else 1."""
        return float(self.row(midi).get("mass_x", 1.0))


def mass_x_track(line: list[LineNote], habits: Habits | None = None, seed: int = 1,
                 n: int | None = None):  # fmt: skip
    """The lip's mass factor through the line (``Follow.mass_x`` per note): one value where
    every note has the same, else a track of ``n`` samples at FS_SIM, moved as the horn moves
    its embouchure (``horn_player.embouchure``): with the glide between two notes the lips
    glide into (the slur's or the tongue's own time), elsewhere set over
    ``horn_player.EMBOUCHURE_SET_S`` before the note's breath."""
    h = habits or Habits()
    with playing() as follow:
        vals = [follow.mass_x(note.midi) for note in line]
    if len(set(vals)) <= 1:
        return vals[0] if vals else 1.0
    if n is None:
        raise ValueError("a line with more than one lip's mass needs the take's length")
    played_ = tp.timed(line, h, seed)
    gl = hp.glides(played_, h, tp._note_habits(h, played_, seed))
    ts, ms = [0.0], [vals[0]]
    for k in range(1, len(played_)):
        if vals[k] == vals[k - 1]:
            continue
        g = gl[k]
        if g is not None:
            t0, t1 = g[0], g[0] + g[1]
        else:
            t1 = played_[k].onset_s - h.lead_s - h.breath_on_s
            t0 = t1 - hp.EMBOUCHURE_SET_S
        t0 = max(t0, ts[-1])
        t1 = max(t1, t0 + 1.0 / FS_SIM)
        ts += [t0, t1]
        ms += [vals[k - 1], vals[k]]
    return np.interp(np.arange(n) / FS_SIM, ts, ms)


@contextmanager
def playing():
    """``trumpet_player`` reading the tuba for the length of the block."""
    old = tp.lab
    tp.lab = Follow()
    try:
        yield tp.lab
    finally:
        tp.lab = old


@dataclass(frozen=True)
class Release:
    """A slur up played as a release and a restart (docs/fable/TUBA_SLURS_FABLE.md; adopted by
    ear 2026-12-17). Each size is a value or (velocities, values) read at the note's velocity.

    On a slur up from a sounding note the lips do not glide to the new note's tension: they
    tighten ``release_c`` over the *old* note's own tension within ``lip_s`` (no partial near
    the old note has a growing mode there: the lips stop feeding it and the breath through
    the small opening damps the tube's ring), stay ``dwell_s``, and relax to the new note's
    own tension over ``settle_s``, the breath going to the new note's with them and ``push``
    over it when soft. Measured upward slurs on horns are such a collapse of the lips' opening
    and a restart, 80-100 ms between the steady notes, with a dip (Logie et al., DAGA 2009;
    Logie, Chick, Stevenson & Campbell, CFA 2010). The sizes are design: optimized on this
    model (``scripts/brass/fable_tuba_slur.py release | soft``, ``fable_tuba_push.py``), none a
    measurement of a tubist."""

    # "lip": slurs up on one tube; "up": every slur up; "all": tongued notes up inside a line
    # too (the lips over the old note behind the tongue's stop, relaxing as it opens; the
    # breath is the tongue's own); "none": no release
    which: str = "lip"
    release_c: float | tuple = 1100.0  # the lips over the old note's own tension, cents
    lip_s: float = 0.02  # ... reached within (design: half the player's slur_s)
    dwell_s: float | tuple = 0.035  # ... held
    settle_s: float | tuple = 0.05  # ... to the new note's own tension over
    push: float | tuple = 0.3  # the breath over the note's own as the lips settle
    push_s: float = 0.06  # ... eased back over (design)
    min_room: float = 1.3  # the note must last this x the gesture, or the player's own slur
    # a tongued note's own sizes (None: the slur's) and the loudest velocity that gets it
    tongue_release_c: float | None = None
    tongue_dwell_s: float | None = None
    tongue_max_vel: float = 1.0
    # ... and over ``tongue_room_vel``, only where the note's room over its tension
    # (``Follow.room``) is at least ``tongue_room_c``: the arpeggio's D3 after B flat 2 at f / ff
    # (47 c of room) went a partial up with it, where C4, D4 and F3 (69-177 c) land only with
    # it (TUBA_PLAN.md "The tongued C4"; design: optimized on the screen's lines)
    tongue_room_vel: float = 0.6
    tongue_room_c: float = 0.0
    # A tongued note up whose slot has little floor (the lips' path near the partial below's
    # edge, ``Follow.floor``) arrives above its tension: as the release relaxes, the lips go
    # on to ``arrive_c`` over the note's own (no more than its room less ``arrive_room_c``,
    # ``Follow.room``), stay ``arrive_hold_s`` while the breath builds behind the tongue, and
    # settle to it over ``arrive_settle_s``; to ``arrive_max_vel``, where the floor is under
    # ``arrive_floor_c`` (TUBA_PLAN.md "The tongued C4"). The tongued C4 after B flat 3 (the
    # open tube's 8th to 9th partial, a floor of 39 c) stayed on the 8th one take in two. The
    # horn's slur arrives where the note has room (``horn_player.reach_cents``); this is the
    # tongued note's. All design: optimized on the lines of the screen (``RELEASE``'s gate
    # 100 c: on the player's soft lines over six seeds 3 notes missed, at 60 c 9, at 75 c 7).
    arrive_c: float = 0.0
    arrive_hold_s: float = 0.05
    arrive_settle_s: float = 0.1
    arrive_room_c: float = 15.0
    arrive_max_vel: float = 0.6
    arrive_floor_c: float = 60.0

    def at(self, name: str, vel: float) -> float:
        v = getattr(self, name)
        if isinstance(v, tuple):
            return float(np.interp(vel, v[0], v[1]))
        return float(v)


# The sizes by dynamic (velocity: pp 0, p 0.2, mf 0.5), design: optimized
# (reports/brass/tuba2/fable_slurs/: slur_release.json, slur_soft.json; the push the least that
# lands the seven lip slurs as played, push.txt: more leaves an accent of 5-10 dB). On every
# slur up, and on tongued notes up inside a line at every dynamic (the candidate's to mf:
# louder, it found a tongued note landing by itself and the release sending it a partial high,
# TUBA_SLURS_FABLE.md section 4; with the player's random part a tongued C4 after B flat 3 at
# f stayed on the 8th partial two seeds in three without it and landed with it, TUBA_PLAN.md
# "The tongued C4"), the soft ones with a narrow floor arriving above their tension.
_BY_DYNAMIC = (0.0, 0.2, 0.5)
RELEASE = Release(which="all", dwell_s=(_BY_DYNAMIC, (0.05, 0.05, 0.035)),
                  settle_s=(_BY_DYNAMIC, (0.08, 0.08, 0.05)),
                  push=(_BY_DYNAMIC, (0.6, 0.3, 0.0)), tongue_max_vel=1.0,
                  tongue_room_c=60.0, arrive_c=60.0, arrive_floor_c=100.0)  # fmt: skip
# The candidate as Fable left it (adopted by ear 2026-12-17, tests/brass/test_tuba_player.py).
FABLE_RELEASE = replace(RELEASE, tongue_max_vel=0.6, tongue_room_c=0.0, arrive_c=0.0)


@dataclass(frozen=True)
class Habits(hp.Habits):
    """A tubist's habits: the horn player's (every amount's source there), and the tuba's
    own: a slur up as a release (``Release``; None: the player before 2026-12-17)."""

    release: Release | None = RELEASE


PLAIN = Habits(drift=0.0, breath_wander=0.0, lip_scatter_cents=0.0, lip_wander_cents=0.0,
               swell_db=0.0)  # fmt: skip
# The player before the release (T7's screens and practised table, TUBA_PLAN.md "T7"): the
# studies that stored results with it play it, so they reproduce.
UNRELEASED = replace(PLAIN, release=None)


def line_of(notes) -> list[LineNote]:
    return hp.line_of(notes)


def compensated(valves: np.ndarray) -> np.ndarray:
    """The pistons' travel with each compensating loop's the lesser of its valve's and the
    fourth's (``brass.Controls.valves``: samples x valves; columns valves 1-4, then the
    compensating loops of 1-3)."""
    v = np.array(valves, dtype=float, copy=True)
    if v.shape[1] > tuba.N_VALVES:
        for k in range(v.shape[1] - tuba.N_VALVES):
            v[:, tuba.N_VALVES + k] = np.minimum(v[:, k], v[:, th.FOURTH - 1])
    return v


def eased(line: list[LineNote], h: Habits, seed: int, follow: Follow) -> list[LineNote]:
    """``horn_player.eased`` on the tuba's practised table."""
    played_ = tp.timed(line, h, seed)
    gl = hp.glides(played_, h, tp._note_habits(h, played_, seed))
    out = list(line)
    for k, g in enumerate(gl):
        note, last = line[k], line[k - 1]
        if (
            g is None
            or g[2] != "slur"
            or not note.slurred
            or note.midi == last.midi
            or "tr" in note.art.split()
            or any(n == "slur_ease" for n, _v in note.own)
        ):
            continue  # fmt: skip
        p0, by_table = hp.slur_from(follow, last, note, h)
        got = practised(p0, follow.partial(note.midi), note.midi > last.midi,
                        note.vel) if by_table else None  # fmt: skip
        if got is not None:
            out[k] = replace(note, own=(*note.own, ("slur_ease", got[0])))
    return out


_SHORT = ("stacc", "stmo", "marc", "nonleg")


def _ramp(t: np.ndarray, a: float, b: float) -> np.ndarray:
    x = np.clip((t - a) / max(b - a, 1e-9), 0.0, 1.0)
    return 0.5 - 0.5 * np.cos(np.pi * x)


def released(line: list[LineNote], h: Habits, seed: int, rel: Release) -> dict[int, tuple]:
    """{note index: (kind, the lips' rise's start s, the dwell's start s, the player's own
    lips settled by s)} of the notes that get the release: "slur", slurred (or soft-tongued) up
    from a sounding note (on one tube for "lip"), and for "all" also "tongue", tongued up
    inside a line (no rest before it, the note before not cut short)."""
    if rel.which == "none":
        return {}
    out = {}
    with tuba.engine(), playing() as follow:
        played_ = tp.timed(line, h, seed)
        hs = tp._note_habits(h, played_, seed)
        gl = hp.glides(played_, h, hs)
        for k, g in enumerate(gl):
            if k == 0:
                continue
            note, last = played_[k], played_[k - 1]
            if note.midi <= last.midi or "tr" in note.art.split():
                continue
            length = rel.lip_s + rel.at("dwell_s", note.vel) + rel.at("settle_s", note.vel)
            if note.dur_s < rel.min_room * length:
                continue
            if g is not None and g[2] == "slur":
                same = list(follow.row(last.midi)["keys"]) == list(follow.row(note.midi)["keys"])
                if rel.which == "lip" and not same:
                    continue
                t0 = float(g[0])
                out[k] = ("slur", t0, t0 + rel.lip_s, float(g[0] + g[1] + h.slur_settle_s))
            elif g is None and rel.which == "all":
                gap = note.onset_s - (last.onset_s + last.dur_s)
                if gap > tp.REST_S or set(last.art.split()) & set(_SHORT):
                    continue
                if note.vel > rel.tongue_max_vel:
                    continue
                if rel.tongue_room_c and note.vel > rel.tongue_room_vel:
                    over = follow.over(note.midi, note.vel)
                    if follow.room(note.midi, over) < rel.tongue_room_c:
                        continue
                t_on = note.onset_s - h.lead_s
                out[k] = ("tongue", t_on - h.breath_on_s - rel.lip_s, t_on,
                          t_on + hs[k].settle_s)  # fmt: skip
    return out


def controls(line: list[LineNote], seconds: float | None = None, habits: Habits | None = None,
             seed: int = 1) -> brass.Controls:  # fmt: skip
    """The controls for the line (concert pitches): ``horn_player.controls`` on the tuba, with
    a slur up played as a release (``Habits.release``): the notes ``released`` names have
    their lips' track through the slur replaced by the gesture, the breath's ease at the slur
    taken out (``slur_ease`` 0 as the note's own value) and the push put in."""
    h = habits or Habits()
    seconds = tp.seconds_of(line) if seconds is None else seconds
    rel = getattr(h, "release", None)
    marks = released(line, h, seed, rel) if rel is not None else {}
    if not marks:
        return _followed(line, seconds, h, seed)
    line2 = [
        replace(n, own=(*(o for o in n.own if o[0] != "slur_ease"), ("slur_ease", 0.0)))
        if k in marks and marks[k][0] == "slur" else n for k, n in enumerate(line)
    ]  # fmt: skip
    ctl = _followed(line2, seconds, h, seed)
    t = np.arange(ctl.lip_hz.size) / FS_SIM
    lips = ctl.lip_hz.copy()
    breath = ctl.mouth_pa.copy()
    for k, (kind, t0, t_dwell, t_own) in marks.items():
        vel = line[k].vel
        ta = t0 + rel.lip_s
        dwell = rel.at("dwell_s", vel)
        cents = rel.at("release_c", vel)
        if kind == "tongue":
            dwell = dwell if rel.tongue_dwell_s is None else rel.tongue_dwell_s
            cents = cents if rel.tongue_release_c is None else rel.tongue_release_c
        tb_ = t_dwell + dwell
        tc = tb_ + rel.at("settle_s", vel)
        la = float(ctl.lip_hz[max(int(t0 * FS_SIM) - 1, 0)])
        lb = float(ctl.lip_hz[min(int(max(t_own, tc) * FS_SIM) + 1, lips.size - 1)])
        up = la * 2 ** (cents / 1200)
        s1, s2 = _ramp(t, t0, ta), _ramp(t, tb_, tc)
        g = la * (up / la) ** s1 * (lb / up) ** s2
        sel = (t >= t0) & (t < max(tc, t_own))
        lips[sel] = g[sel]
        if kind != "slur":
            continue  # a tongued note's breath is the tongue's
        # the breath: the old note's until the lips relax, the new note's as they do, the push
        pa = float(breath[max(int(t0 * FS_SIM) - 1, 0)])
        pb = float(breath[min(int(tc * FS_SIM), breath.size - 1)])
        in_gesture = (t >= t0) & (t < tc)
        breath[in_gesture] = (pa + (pb - pa) * s2)[in_gesture]
        push = rel.at("push", vel)
        if push:
            breath *= 1.0 + push * s2 * (1.0 - _ramp(t, tc, tc + rel.push_s))
    if rel.arrive_c:
        lips = lips * 2 ** (arrivals(line, marks, rel, t) / 1200)
    ctl.lip_hz = lips
    ctl.mouth_pa = breath
    return ctl


def arrivals(line: list[LineNote], marks: dict, rel: Release, t: np.ndarray) -> np.ndarray:
    """The lips' arrival above a tongued note's tension (cents over the take's samples ``t``;
    ``Release.arrive_c``)."""
    cents = np.zeros(t.size)
    with playing() as follow:
        for k, (kind, _t0, t_dwell, _t_own) in marks.items():
            vel = line[k].vel
            if kind != "tongue" or vel > rel.arrive_max_vel:
                continue
            over = follow.over(line[k].midi, vel)
            if follow.floor(line[k].midi, over) >= rel.arrive_floor_c:
                continue
            a = max(min(rel.arrive_c, follow.room(line[k].midi, over) - rel.arrive_room_c), 0.0)
            tb_ = t_dwell + rel.at("dwell_s", vel)
            tc = tb_ + rel.at("settle_s", vel)
            te = tc + rel.arrive_hold_s
            cents += np.interp(t, [tb_, tc, te, te + rel.arrive_settle_s], [0.0, a, a, 0.0],
                               left=0.0, right=0.0)  # fmt: skip
    return cents


def _followed(line: list[LineNote], seconds: float, h: Habits, seed: int) -> brass.Controls:
    """The player without the release: ``horn_player.controls``' rules on the tuba."""
    reach = bool(getattr(h, "slur_reach", False))
    under = bool(getattr(h, "slur_under_cents", 0.0))
    slot = bool(getattr(h, "lips_in_slot", False)) and bool(
        h.lip_scatter_cents or h.lip_wander_cents or (h.drift and h.pitch_slow_cents)
    )
    with tuba.engine(), playing() as follow:
        table = bool(getattr(h, "slur_practised", False)) and bool(slurs().get(HAND))
        if table:
            line = eased(line, h, seed, follow)
        h0 = replace(h, slur_overshoot_cents=0.0) if reach else h
        ctl = tp.controls(line, follow.chart(), seconds, h0, seed)
        ctl.valves = compensated(ctl.valves)
        if not (reach or under or slot or table):
            return ctl
        played_ = tp.timed(line, h, seed)
        hs = tp._note_habits(h, played_, seed)
        gl = hp.glides(played_, h, hs)
        t = np.arange(ctl.lip_hz.size) / FS_SIM
        if slot:
            still = tp.controls(
                line, follow.chart(), seconds,
                replace(h0, lip_scatter_cents=1e-9, lip_wander_cents=0.0, pitch_slow_cents=0.0),
                seed,
            )  # fmt: skip
            ctl.lip_hz = hp.in_slot(
                ctl.lip_hz, still.lip_hz, played_, h, follow, gl,
                ctl.mouth_pa if getattr(h, "lips_floor_played", False) else None,
            )  # fmt: skip
        cents = np.zeros(t.size)
        for k, g in enumerate(gl):
            note, last = played_[k], played_[k - 1]
            if g is None or "tr" in note.art.split() or note.midi == last.midi:
                continue
            t0, slur, kind = g
            p1 = follow.partial(note.midi)
            p0, by_table = hp.slur_from(follow, last, note, h)
            got = None
            if table and kind == "slur" and by_table:
                got = practised(p0, p1, note.midi > last.midi, note.vel)
            if got is not None:
                over = follow.over(note.midi, note.vel)
                own = float(follow.lip_follow(note.midi, over)) * follow.row(note.midi)["ratio"]
            if note.midi > last.midi:
                if got is not None or (reach and kind == "slur"):
                    c = (1200 * math.log2(got[1] / own) if got is not None
                         else hp.reach_cents(hs[k], follow, p0, note))  # fmt: skip
                    cents += np.interp(t, [t0, t0 + slur, t0 + slur + h.slur_settle_s],
                                       [0.0, c, 0.0], left=0.0, right=0.0)  # fmt: skip
                continue
            if got is None and (not under or (p0 is not None and p0 == p1)):
                continue
            c = (max(1200 * math.log2(own / got[1]), 0.0) if got is not None
                 else hp.under_cents(hs[k], p1))  # fmt: skip
            t1 = t0 + slur + hs[k].slur_under_hold_s
            cents += np.interp(t, [t0, t0 + slur, t1, t1 + h.slur_settle_s],
                               [0.0, -c, -c, 0.0], left=0.0, right=0.0)  # fmt: skip
        ctl.lip_hz = ctl.lip_hz * 2 ** (cents / 1200)
    return ctl


def play(line: list[LineNote], habits: Habits | None = None, seed: int = 1,
         seconds: float | None = None, nl: float = 1.0) -> dict:  # fmt: skip
    """The line played: ``tuba_horn.simulate``'s outputs ("radiated": the sound power's
    signal, Pa at FS_SIM at the power point)."""
    ctl = controls(line, seconds, habits, seed)
    t, horn, rad = played()
    mx = mass_x_track(line, habits, seed, ctl.lip_hz.size)
    return th.simulate(t, ctl, nl=nl, radiation=rad, horn=horn, mass_x=mx)


def heard(sim: dict, point: str = "power") -> np.ndarray:
    """A played line's sound at a listening point of the bell (FS_SIM, Pa)."""
    _t, horn, rad = played()
    rp = replace(rad, point=point)
    tr.prepare(horn, rp)
    return tr.heard(horn, sim, rp)


__all__ = ["DYNAMICS", "FABLE_RELEASE", "PLAIN", "RELEASE", "UNRELEASED", "Follow",
           "Habits", "LineNote", "Release", "arrivals", "compensated", "config", "controls",
           "heard", "line_of", "mass_x_track", "play", "played", "playing", "practised",
           "released", "slurs", "tube"]  # fmt: skip
