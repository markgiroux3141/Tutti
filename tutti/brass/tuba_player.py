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
class Habits(hp.Habits):
    """A tubist's habits: the horn player's (every amount's source there)."""


PLAIN = Habits(drift=0.0, breath_wander=0.0, lip_scatter_cents=0.0, lip_wander_cents=0.0,
               swell_db=0.0)  # fmt: skip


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


def controls(line: list[LineNote], seconds: float | None = None, habits: Habits | None = None,
             seed: int = 1) -> brass.Controls:  # fmt: skip
    """The controls for the line (concert pitches): ``horn_player.controls`` on the tuba."""
    h = habits or Habits()
    seconds = tp.seconds_of(line) if seconds is None else seconds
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
    return th.simulate(t, ctl, nl=nl, radiation=rad, horn=horn)


def heard(sim: dict, point: str = "power") -> np.ndarray:
    """A played line's sound at a listening point of the bell (FS_SIM, Pa)."""
    _t, horn, rad = played()
    rp = replace(rad, point=point)
    tr.prepare(horn, rp)
    return tr.heard(horn, sim, rp)


__all__ = ["DYNAMICS", "PLAIN", "Follow", "Habits", "LineNote", "compensated", "config",
           "controls", "heard", "line_of", "play", "played", "playing", "practised", "slurs",
           "tube"]  # fmt: skip
