"""The trombone's player: the trumpet's player on the trombone, with the slide
(docs/brass/TROMBONE_PLAN.md "The player").

``trumpet_player`` turns a line of notes into the breath, the tongue and the lips and reads
its instrument from ``trumpet_lab``; here it is given the trombone's (``Follow``: the
dynamics' paths, reports/brass/trombone/dynamics/path_nl.json, and the positions found by
playing, reports/brass/trombone/notes/positions.json) for the length of a call (``playing``),
as the horn's player gives it the horn's. Nothing of the trumpet's or the horn's is edited;
the horn player's slot bound on the lips' random part (``horn_player.in_slot``) is used as
it is.

The trombone's own:

- **The slide** (``slide_track``): each note at its position, the move between two a
  minimum-jerk stroke (Ekdahl 2001, KTH, OptoTrak on two trombonists: the slide comes to
  zero velocity at every position; a push, a pendulum swing, braking). Joined notes move fast:
  ``slide_move_s`` + ``slide_move_per_m_s`` x the length (sized to Lisboa et al., SMC 2023:
  legato transitions over the slide from first to fifth position, about 38 cm, took 98 ms,
  the same transitions on a valve 60 ms; design: the split between the fixed and the
  per-metre part), centred on the soft tongue's dip. A tongued note's slide arrives as its
  tongue releases, taking the gap's time up to the unhurried arm's (``slide_free_s`` +
  ``slide_free_per_m_s`` x the length: Ekdahl's professional at 60 bpm, Fig. 5.4, peaks at
  ~2.4 m/s over 0.40 m and ~0.55 m/s over one position, 0.08 m: as minimum-jerk strokes
  0.31 and 0.27 s), never under the joined notes' time.
- **The legato** (``legato_line``): a slurred note whose slide moves is soft-tongued, the
  tongue dipping the air under the slide's glissando (Lisboa 2023: "tongue articulation was
  necessary for muffling eventual continuous pitch variation"), unless the slur crosses to
  another partial against the slide's way (a natural slur: up with the slide going out, down
  with it coming in, the partial's break hiding the slide; provisional: model knowledge, the
  trombone methods' natural slurs). A slur in one position is the lips alone.
- **The lip slurs** between partials: the rules found by playing on the trombone
  (scripts/brass/trombone_phrases.py: down, the lips go under the lower note; up, past what
  the partial below holds; a table for the pairs the rules miss).
- **The glissando** (the mark ``gliss`` on the note arrived at): the slide and the lips move
  together through the end of the note before (``gliss_from_share`` of it on), no tongue.
- **The embouchure** (``embouchure``): each note's lips (``trombone_lab.embouchure_of``: the
  pedals' wide lip, its mass following the dynamic along the pedal's path; the top's lighter
  mass), moving with the glide between joined notes, set before a tongued note's breath.
- **The slide's placement** (``Habits.slide_err_m``): a note's position missed by a drawn
  amount and put right by ear over ``slide_fix_s`` (Ekdahl 2001: positions vary between
  repetitions, "even for a skilled trombonist", the professional nearer than the student, and
  "errors in the range of centimeters can easily be compensated by how the players uses
  their lips and control the flow of air"; here the miss is the pitch's that is left, a few
  mm of slide: provisional), none in first position (the slide rests on its stops).
- **The dynamics** on the velocity: pp 0, mf 0.5, ff 1 (TU Berlin's trombonist's pp and ff by
  note, ``trombone_dynamics.py path``).

Every random draw comes from ``seed`` through ``tutti.core.common.rng``.
"""

from __future__ import annotations

import json
import math
import os
from contextlib import contextmanager
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

from tutti.brass import brass, horn_player
from tutti.brass import trombone as tb
from tutti.brass import trombone_lab as lab
from tutti.brass import trombone_slide as ts
from tutti.brass import trumpet_player as tp
from tutti.brass.brass import FS_SIM, hz
from tutti.brass.trumpet_player import LineNote
from tutti.core import common

ROOT = Path(__file__).resolve().parents[2]
DYN = ROOT / "reports" / "brass" / "trombone" / "dynamics"
NOTES = ROOT / "reports" / "brass" / "trombone" / "notes"
ENDS = ROOT / "reports" / "brass" / "trombone" / "ends"

# The fit the player reads, by name ($TUTTI_TROMBONE_FIT; TROMBONE_PLAN.md "The top's margin"):
# "" today's, the top's rows (F4 up) placed inside their slots as read with a neighbouring
# partial ringing (dynamics/path_nl.json, player/slurs.json); "floor" the fit before it, each row
# on its slot's floor from silence (path_nl_floor.json, slurs_floor.json), which the player's
# first listening set (player/listen/) was played on.
FIT = os.environ.get("TUTTI_TROMBONE_FIT", "")


def fit_file(folder: Path, stem: str) -> Path:
    return folder / (f"{stem}_{FIT}.json" if FIT else f"{stem}.json")


# The dynamics as velocities: the horn player's (every amount's source there).
DYNAMICS = horn_player.DYNAMICS
# No level is asked more than this over a note's ff (design: the trumpet's bound).
LOUD_OVER_FF_DB = horn_player.LOUD_OVER_FF_DB
# A pitch's slope against the lips' tension (cents of pitch a cent of tension) where the grid
# has none (the pedals: provisional, model knowledge: no resonance under a pedal, so the lips
# set its pitch nearly alone; the trumpet player only sizes its vibrato and wander by it).
PEDAL_SLOPE = 0.6
SLOPE_MIN = 0.05  # a grid's slope under this is its few cells' noise: not read
IN_SLOT_CENTS = 50.0  # a grid cell inside the note's slot: this near the note


def _rising(x) -> np.ndarray:
    """``x`` made strictly increasing (a path's repeated breaths at its soft end) for interp."""
    out = np.asarray(x, dtype=float).copy()
    for k in range(1, out.size):
        out[k] = max(out[k], out[k - 1] * (1 + 1e-6) + 1e-9)
    return out


def _slots(cells, reader) -> dict[float, tuple[float, float, float]]:
    """Per breath of a grid: (the slope of the pitch on the tension, the lowest and the highest
    lip ratio inside the note's slot). ``reader``: a cell's result -> its cents or None."""
    by: dict[float, list[tuple[float, float]]] = {}
    for ry, b, r in cells:
        c = reader(r)
        if c is not None and abs(c) <= IN_SLOT_CENTS:
            by.setdefault(float(b), []).append((float(ry), float(c)))
    out = {}
    for b, pts in by.items():
        rys = np.array([p[0] for p in pts])
        cs = np.array([p[1] for p in pts])
        slope = math.nan
        if rys.size >= 2 and np.ptp(rys) > 0:
            slope = float(np.polyfit(1200 * np.log2(rys), cs, 1)[0])
        out[b] = (slope, float(rys.min()), float(rys.max()))
    return out


class Follow:
    """What ``trumpet_player`` reads from ``trumpet_lab``, for the trombone: the level for a
    velocity (sound power, dB re 1 pW), the breath for it along the lips' path, the path's
    softest breath, the lips' tension against the breath, the pitch's slope against the
    tension; and the horn player's slot bounds (``room``, ``floor``) where the grid knows
    them. The breath is in the player's unit where it says ``over`` (x 7 Pa/Hz x f)."""

    DYNAMICS = DYNAMICS

    def __init__(self) -> None:
        path = json.loads(fit_file(DYN, "path_nl").read_text(encoding="utf-8"))
        tag = "" if lab.LIP_NAME == lab.LIP_DEFAULT else f"_lips_{lab.LIP_NAME}"
        pos = json.loads((NOTES / f"positions{tag}.json").read_text(encoding="utf-8"))["notes"]
        grid = json.loads((DYN / "grid.json").read_text(encoding="utf-8"))["cells"]
        pgrid = {}
        pg = ENDS / "pedal_grid.json"
        if pg.exists():
            pgrid = json.loads(pg.read_text(encoding="utf-8"))["cells"]
        self.rows: dict[int, dict] = {}
        for name, v in path.items():
            if not v.get("ok"):
                continue
            m = tb.midi_of(name)
            pts = v["path"]
            vels = [float(p["vel"]) for p in pts]
            over = _rising([p["breath_x"] * lab.breath_mf_pa(m) / (brass.BREATH_K_PA_HZ * hz(m))
                            for p in pts])  # fmt: skip
            ratio = np.array([float(p["ratio"]) for p in pts])
            mf = float(np.interp(0.5, vels, ratio))
            if v.get("pedal"):
                ext = float(v["ext_m"])
            elif str(m) in pos:
                ext = float(pos[str(m)]["ext_m"])
            else:
                continue
            row = {
                "vels": vels,
                "target_lw": [float(p["target_lw"]) for p in pts],
                "lw": list(_rising([p["lw"] for p in pts])),
                "over": list(over),
                "lip": list(ratio / mf),
                "ratio": mf,
                "partial": lab.CHART[m][1],
                "position": lab.CHART[m][0],
                "ext_m": ext,
                "pedal": bool(v.get("pedal")),
                "mass": [float(p.get("mass", 1.0)) for p in pts],
            }
            self._bounds(row, m, pts, grid, pgrid)
            # a band of breath where the note's period doubles (D5-F5 soft; the path's
            # "bands", trombone_dynamics.py: the clean rows either side, (over, level) each)
            row["bands"] = [
                tuple((b * lab.breath_mf_pa(m) / (brass.BREATH_K_PA_HZ * hz(m)), lv)
                      for b, lv in g)
                for g in v.get("bands", [])
            ]  # fmt: skip
            # the top's rows: the slot's edges as read with a neighbour ringing (the window's,
            # trombone_dynamics.py window), where the path has them
            row["placed"] = any(p.get("floor_c") is not None for p in pts)
            for key, src in (("floor", "floor_c"), ("room", "room_c")):
                seeded = [p.get(src) for p in pts]
                if any(v is not None for v in seeded):
                    old = row.get(key, [math.inf] * len(pts))
                    row[key] = [float(v) if v is not None else o
                                for v, o in zip(seeded, old, strict=True)]  # fmt: skip
            self.rows[m] = row

    @staticmethod
    def _bounds(row: dict, m: int, pts: list, grid: dict, pgrid: dict) -> None:
        """The row's slope, room and floor per path point, from the grid at the path's breath
        (the linear bore's grid: read to its 43 c of tension; a pedal's from the pedal grid at
        the path's lip mass)."""
        bx = [float(p["breath_x"]) for p in pts]
        if row["pedal"]:
            cells = pgrid.get(tb.name_of(m), [])
            masses = sorted({c[0] for c in cells})
            slots: dict[float, tuple[float, float, float]] = {}
            for mass in masses:
                sub = [(ry, b, r) for ms, ry, b, r in cells if ms == mass]
                got = _slots(sub, lambda r: r.get("acf_cents") if r.get("ok") else None)
                if got:
                    sl = [s[0] for s in got.values() if np.isfinite(s[0])]
                    slots[mass] = (
                        float(np.median(sl)) if sl else math.nan,
                        min(s[1] for s in got.values()),
                        max(s[2] for s in got.values()),
                    )
            row["slope"] = [
                (slots[min(slots, key=lambda q: abs(q - p.get("mass", 1.0)))][0]
                 if slots else PEDAL_SLOPE)
                for p in pts
            ]  # fmt: skip
            row["slope"] = [PEDAL_SLOPE if not np.isfinite(s) or s < SLOPE_MIN else s
                            for s in row["slope"]]  # fmt: skip
            return
        cells = grid.get(str(m))
        if not cells:
            row["slope"] = [horn_player.Habits.lip_draw_slope] * len(pts)
            return
        slots = _slots(cells, lambda r: r.get("cents") if r.get("speaks") else None)
        if not slots:
            row["slope"] = [horn_player.Habits.lip_draw_slope] * len(pts)
            return
        bs = np.array(sorted(slots))
        slope = np.array([slots[b][0] for b in bs])
        ok = np.isfinite(slope) & (slope >= SLOPE_MIN)
        lo = np.log(bs)
        row["slope"] = list(np.interp(np.log(bx), lo[ok], slope[ok])) if ok.any() else [
            horn_player.Habits.lip_draw_slope] * len(pts)  # fmt: skip
        ratio = np.asarray(row["lip"]) * row["ratio"]
        top = np.interp(np.log(bx), lo, [slots[b][2] for b in bs])
        bot = np.interp(np.log(bx), lo, [slots[b][1] for b in bs])
        row["room"] = list(np.maximum(1200 * np.log2(top / ratio), 0.0))
        row["floor"] = list(np.maximum(1200 * np.log2(ratio / bot), 0.0))

    def row(self, midi: int) -> dict:
        if midi not in self.rows:
            have = sorted(self.rows)
            raise KeyError(
                f"the trombone has no path for {tb.name_of(midi)} (concert MIDI {midi}): "
                f"{', '.join(tb.name_of(m) for m in have)}"
            )
        return self.rows[midi]

    def follows(self) -> bool:
        return True

    def level_dba(self, midi: int, vel: float) -> float:
        row = self.row(midi)
        return float(np.interp(vel, row["vels"], row["target_lw"]))

    def breath_pa(self, midi: int, vel: float, db: float = 0.0, follow: bool = True) -> float:
        """The mouth pressure for a velocity and ``db`` more level, along the lips' path (the
        horn player's ``Follow.breath_pa``)."""
        row = self.row(midi)
        t = row["target_lw"]
        v = min(max(vel, 0.0), 1.0)
        want = float(np.interp(v, row["vels"], t)) + db + (vel - v) * (t[-1] - t[0])
        want = min(want, t[-1] + LOUD_OVER_FF_DB)
        over, lw = np.asarray(row["over"]), np.asarray(row["lw"])
        if want <= lw[0]:
            o = float(over[0])
        elif want >= lw[-1]:
            o = float(over[-1])
        else:
            o = float(np.exp(np.interp(want, lw, np.log(over))))
        # a level asked inside a doubling band is played at the nearer clean side (the note
        # split there: docs/fable/TROMBONE_GAPS_FABLE.md gap B; design)
        for (o0, l0), (o1, l1) in row.get("bands", ()):
            if o0 < o < o1:
                o = o0 if want - l0 < l1 - want else o1
        return min(o * brass.BREATH_K_PA_HZ * hz(midi), brass.BREATH_MAX_PA)

    def breath_floor_pa(self, midi: int) -> float:
        return float(self.row(midi)["over"][0]) * brass.BREATH_K_PA_HZ * hz(midi)

    def lip_follow(self, midi: int, over):
        row = self.row(midi)
        lo = np.log(np.maximum(np.asarray(over, dtype=float), 1e-6))
        return np.interp(lo, np.log(row["over"]), row["lip"])

    def lip_slope(self, midi: int, over: float) -> float:
        row = self.row(midi)
        return float(np.interp(math.log(max(over, 1e-6)), np.log(row["over"]), row["slope"]))

    def chart(self) -> brass.Chart:
        """Each note's lips' tension at mf; one valve never pressed (the trumpet player needs
        a piston; ``controls`` drops it: the slide is its own track)."""

        def note(m: int):
            if m not in self.rows:
                return None
            return np.zeros(1), self.rows[m]["ratio"] * hz(m)

        return brass.Chart(1, note, "trombone")

    def partial(self, midi: int) -> int | None:
        return self.row(midi).get("partial")

    def room(self, midi: int, over: float) -> float:
        row = self.row(midi)
        if "room" not in row:
            return math.inf
        return float(np.interp(math.log(max(over, 1e-6)), np.log(row["over"]), row["room"]))

    def floor(self, midi: int, over: float) -> float:
        row = self.row(midi)
        if "floor" not in row:
            return math.inf
        return float(np.interp(math.log(max(over, 1e-6)), np.log(row["over"]), row["floor"]))

    def over(self, midi: int, vel: float) -> float:
        return self.breath_pa(midi, vel) / (brass.BREATH_K_PA_HZ * hz(midi))

    def ext_m(self, midi: int) -> float:
        return float(self.row(midi)["ext_m"])

    def embouchure(self, midi: int, vel: float = 0.5) -> tuple[float, float]:
        """(the lips' width, m, their mass law) for a note at a velocity: ``embouchure_of``'s,
        a pedal's mass along its path."""
        w, mu = lab.embouchure_of(midi)
        row = self.row(midi)
        if row["pedal"]:
            mu *= float(np.interp(vel, row["vels"], row["mass"]))
        return float(w), float(mu)


_FOLLOW: list[Follow] = []


def follow() -> Follow:
    if not _FOLLOW:
        _FOLLOW.append(Follow())
    return _FOLLOW[0]


@contextmanager
def playing():
    """``trumpet_player`` reading the trombone for the length of the block."""
    old = tp.lab
    tp.lab = follow()
    try:
        yield tp.lab
    finally:
        tp.lab = old


@dataclass(frozen=True)
class Habits(horn_player.Habits):
    """A trombonist's habits: the horn player's (the trumpet player's with the horn's slot
    bounds; every amount's source there), and the trombone's own."""

    # The slide's move between joined notes: slide_move_s + slide_move_per_m_s x its length
    # (design, sized to Lisboa et al. 2023's 98 ms legato transitions over ~38 cm of slide:
    # 0.04 + 0.15 x 0.38). Between tongued notes as long as the gap allows, up to the arm's
    # unhurried stroke, slide_free_s + slide_free_per_m_s x its length (Ekdahl 2001 Fig. 5.4,
    # subject P at 60 bpm, read off the phase plot: 0.27 s over 0.08 m, 0.31 s over 0.40 m).
    slide_move_s: float = 0.04
    slide_move_per_m_s: float = 0.15
    slide_free_s: float = 0.26
    slide_free_per_m_s: float = 0.125
    # A legato note's move is centred this long after the soft tongue's start (the trumpet
    # player's slur glides over slur_s, its dip's bottom half way: design).
    slide_legato_mid_s: float = 0.02
    # A tongued note's slide arrives this long before the tongue releases (design).
    slide_early_s: float = 0.0
    # The legato over a slide move: soft-tongued (``legato_line``); natural slurs played as
    # lip slurs with the slide moving.
    slide_legato: bool = True
    natural_slurs: bool = True
    # A move shorter than this is a position's tuning (D4 and D5 played 1-3 cm out of first
    # position), not a move to another position: no soft tongue (design: under half the
    # 8-9 cm between first and second position).
    slide_legato_min_m: float = 0.04
    # A tongued note before a move to another position sounds no longer than leaves the
    # slide its joined notes' time before the next tongue (the player stops the note to move:
    # sounding through the move put its tail on a glissando, a far move's notes 15-19 c off
    # at 0.35 s a note), and no shorter than this share of its spacing (design).
    slide_share_min: float = 0.5
    # The top's slots at p (G4 to A sharp 4 hold 0-15 c of tension over the partial below on
    # the grid): every gesture that takes the lips or the breath under a note is bounded by
    # the note's own floor at its dynamic (``Follow.floor``, ``breath_floor_pa``), less
    # lip_draw_room_cents: the tongued onset's scoop (onset_cents), a slur's dip under the
    # note, and the soft tongue's dip of the air, whose bottom stays at soft_floor_x of the
    # note's softest steady breath (design: at the trumpet's 0.8 ease A4 at p, soft-tongued
    # from A sharp 4, fell to the 7th partial at 20 % of its breath).
    floor_bound: bool = True
    soft_floor_x: float = 0.8
    # The glissando: the slide leaves the note before at this share of it (design).
    gliss_from_share: float = 0.25
    # The slide's placement at degree 1 of the drift (``drift``): a draw of this sd (m) per
    # note out of first position, put right by ear to slide_fix_share of it over slide_fix_s
    # (provisional: model knowledge; Ekdahl 2001 shows the spread, not its size in text).
    slide_err_m: float = 0.006
    slide_fix_s: float = 0.12
    slide_fix_share: float = 0.3
    # The lip slurs (scripts/brass/trombone_phrases.py: design, a probe of the reach on
    # two-note slurs at vel 0.2 / 0.5 / 0.8, TROMBONE_PLAN.md "The first listening set"):
    # pairs of partials (from, to) and the cents the lips go past the note (up) or under it
    # (down); other pairs by the horn player's rules.
    slur_up_pairs: tuple[tuple[int, int, float], ...] = ((5, 6, 300.0),)
    slur_down_pairs: tuple[tuple[int, int, float], ...] = ((6, 5, 200.0), (5, 4, 200.0))
    slur_up_max_cents: float = 60.0
    # The practised lip slurs (``practised``: reports/brass/trombone/player/slurs.json, from
    # scripts/brass/trombone_play.py practise): a slur between two partials played from the
    # table where it has the pair, before the pairs above and the rules. Off: the rules alone
    # (what the practice itself plays).
    slur_practised: bool = True
    # The joins between partials among D4 and A4 (partials 5 to 8), pp to mf, slurred or
    # soft-tongued: one gesture (docs/fable/TROMBONE_GAPS_FABLE.md rule R5, design: found by
    # playing on the handoff's 76 joins, adopted by ear 2026-12-17 on player/joins_listen/):
    # the lips r5_up_cents past the note going up, under it going down r5_down_soft_cents to
    # r5_down_soft_vel and r5_down_cents above, no dwell under the note, the air eased r5_ease
    # and not bounded by the note's softest breath, the practised table off. Off: the rules
    # and the table as before (what the studies before it play).
    joins_r5: bool = True
    r5_lo_midi: int = 62
    r5_hi_midi: int = 69
    r5_vel_max: float = 0.5
    r5_up_cents: float = 250.0
    r5_down_soft_cents: float = 175.0
    r5_down_soft_vel: float = 0.275
    r5_down_cents: float = 150.0
    r5_ease: float = 0.8
    # The lips' random draw, the tongued onset's scoop and a slur's dip kept this far inside the
    # slot on the rows the window placed (F4 up; their slots were read with nothing else random:
    # a2_draws.py's room30, design); lip_draw_room_cents elsewhere, where takes were heard.
    lip_draw_room_placed_cents: float = 30.0


# The habits with nothing random: what a study of a rule or of the instrument plays.
PLAIN = Habits(drift=0.0, breath_wander=0.0, lip_scatter_cents=0.0, lip_wander_cents=0.0,
               swell_db=0.0)  # fmt: skip
EXACT = Habits(drift=0.0)


def _marks(note: LineNote) -> list[str]:
    return note.art.split()


def legato_line(line: list[LineNote], h: Habits) -> list[LineNote]:
    """The line as the trumpet player is given it: a glissando's mark taken off (played as a
    slur, ``controls`` moves the lips and the slide through it), a slurred note whose slide
    moves soft-tongued (``leg``) unless it is a natural slur, and each note's own values for
    the slide's time and the slots' floors (``Habits``: ``slide_share_min``,
    ``floor_bound``)."""
    return _owned(_r5_eased(_joined(line, h), h), h)


def r5_join(last: LineNote, note: LineNote, h: Habits) -> bool:
    """Whether ``note`` joined from ``last`` is played by the R5 gesture (``Habits.joins_r5``)."""
    if not h.joins_r5 or note.midi == last.midi:
        return False
    if not (note.slurred or "leg" in _marks(note)) or "tr" in _marks(note):
        return False
    if note.vel > h.r5_vel_max:
        return False
    if not all(h.r5_lo_midi <= m <= h.r5_hi_midi for m in (last.midi, note.midi)):
        return False
    f = follow()
    return f.partial(last.midi) != f.partial(note.midi)


def _r5_eased(line: list[LineNote], h: Habits) -> list[LineNote]:
    """R5's ease on its joins: the note's own slur_ease (slurred) or leg_ease (soft-tongued),
    so the softest breath's bound (``_owned``) and the practised table's ease leave it."""
    out = list(line)
    for k in range(1, len(line)):
        note = line[k]
        if not r5_join(line[k - 1], note, h):
            continue
        key = "slur_ease" if note.slurred else "leg_ease"
        if any(n == key for n, _v in note.own):
            continue
        out[k] = replace(note, own=(*note.own, (key, h.r5_ease)))
    return out


def room_c(h: Habits, f, midi: int) -> float:
    """How far inside a note's slot the lips' draws stay (``lip_draw_room_placed_cents``)."""
    return h.lip_draw_room_placed_cents if f.row(midi).get("placed") else h.lip_draw_room_cents


class _Placed:
    """The fit seen by ``horn_player.in_slot``, which keeps ``lip_draw_room_cents`` inside each
    slot: on a placed row the slot is drawn in by the rest of ``lip_draw_room_placed_cents``."""

    def __init__(self, f: Follow, h: Habits) -> None:
        self._f = f
        self._extra = max(h.lip_draw_room_placed_cents - h.lip_draw_room_cents, 0.0)

    def __getattr__(self, name):
        return getattr(self._f, name)

    def _x(self, midi: int) -> float:
        return self._extra if self._f.row(midi).get("placed") else 0.0

    def room(self, midi: int, over: float) -> float:
        return self._f.room(midi, over) - self._x(midi)

    def floor(self, midi: int, over: float) -> float:
        return self._f.floor(midi, over) - self._x(midi)

    def row(self, midi: int) -> dict:
        row = self._f.row(midi)
        x = self._x(midi)
        if not x:
            return row
        return {**row, **{k: [v - x for v in row[k]] for k in ("floor", "room") if k in row}}


def _joined(line: list[LineNote], h: Habits) -> list[LineNote]:
    f = follow()
    out = []
    for k, note in enumerate(line):
        marks = _marks(note)
        if "gliss" in marks:
            marks = [m for m in marks if m != "gliss"]
            out.append(replace(note, art=" ".join(marks), slurred=True))
            continue
        if k and note.slurred and h.slide_legato and note.midi != line[k - 1].midi:
            last = line[k - 1]
            de = f.ext_m(note.midi) - f.ext_m(last.midi)
            if abs(de) >= h.slide_legato_min_m:
                p0, p1 = f.partial(last.midi), f.partial(note.midi)
                up = note.midi > last.midi
                natural = h.natural_slurs and p0 != p1 and ((up and de > 0) or (not up and de < 0))
                if not natural:
                    out.append(replace(note, slurred=False, art=" ".join([*marks, "leg"])))
                    continue
        out.append(note)
    return out


def _owned(line: list[LineNote], h: Habits) -> list[LineNote]:
    """Each note's own values (``LineNote.own``) where a rule of the trombone's sets one; a
    value the note brings is kept."""
    f = follow()
    out = []
    for k, note in enumerate(line):
        marks = _marks(note)
        have = {n for n, _v in note.own}
        own = list(note.own)
        nxt = line[k + 1] if k + 1 < len(line) else None
        joined_next = nxt is not None and (nxt.slurred or "leg" in _marks(nxt))
        if nxt is not None and not joined_next and "sounding_share" not in have:
            move = abs(f.ext_m(nxt.midi) - f.ext_m(note.midi))
            spacing = nxt.onset_s - note.onset_s
            if move >= 1e-4 and spacing > 0:
                need = h.lead_s + h.slide_move_s + h.slide_move_per_m_s * move
                share = max(h.slide_share_min, (spacing - need) / spacing)
                if share < h.sounding_share:
                    own.append(("sounding_share", share))
        if h.floor_bound:
            over = f.over(note.midi, note.vel)
            floor = f.floor(note.midi, over)
            room = max(floor - room_c(h, f, note.midi), 0.0)
            tongued = k == 0 or not (note.slurred or "leg" in marks)
            if tongued and "onset_cents" not in have and -h.onset_cents > room:
                own.append(("onset_cents", -room))
            if "leg" in marks and "leg_ease" not in have:
                bottom = h.soft_floor_x * f.breath_floor_pa(note.midi)
                ease = max(0.0, 1.0 - bottom / f.breath_pa(note.midi, note.vel))
                if ease < h.leg_ease:
                    own.append(("leg_ease", ease))
        out.append(replace(note, own=tuple(own)) if len(own) != len(note.own) else note)
    return out


def _min_jerk(s: np.ndarray) -> np.ndarray:
    s = np.clip(s, 0.0, 1.0)
    return s * s * s * (10 - 15 * s + 6 * s * s)


def slide_track(line: list[LineNote], played: list[LineNote], gl: list, hs: list,
                h: Habits, seed: int, n: int) -> np.ndarray:  # fmt: skip
    """The slide's extension (m) per sample at FS_SIM through the played line (``line``: the
    line as written, for its glissando marks; ``played``: ``trumpet_player.timed``'s; ``gl``:
    ``horn_player.glides`` of it). A note in the same position as the one before keeps the
    slide where it is; a move starts from where the slide is."""
    f = follow()
    t = np.arange(n) / FS_SIM
    g = common.rng(seed, "trombone slide")
    errs = g.standard_normal(len(played)) * h.slide_err_m * h.drift
    exts = [f.ext_m(note.midi) for note in played]
    # each note's aim: its position missed by its draw (none in first position, on the stops)
    aims = [max(e + err, 0.0) if e > 0 else e for e, err in zip(exts, errs, strict=True)]
    for k in range(1, len(played)):
        if abs(exts[k] - exts[k - 1]) < 1e-9:
            aims[k] = aims[k - 1]
    # the moves: (start s, length s) into note k, None where the slide stays
    moves: list[tuple[float, float] | None] = [None]
    arrive = [0.0]
    for k in range(1, len(played)):
        note, last = played[k], played[k - 1]
        if abs(exts[k] - exts[k - 1]) < 1e-9:
            moves.append(None)
            arrive.append(arrive[-1])
            continue
        dur = h.slide_move_s + h.slide_move_per_m_s * abs(exts[k] - exts[k - 1])
        if "gliss" in _marks(line[k]):
            start = last.onset_s + h.gliss_from_share * (note.onset_s - last.onset_s)
            dur = max(note.onset_s - start, dur)
            start = note.onset_s - dur
        elif gl[k] is not None:
            start = gl[k][0] + h.slide_legato_mid_s - 0.5 * dur
        else:
            release = note.onset_s - h.lead_s - h.slide_early_s
            gap = last.onset_s + hs[k - 1].sounding_share * (note.onset_s - last.onset_s)
            free = h.slide_free_s + h.slide_free_per_m_s * abs(exts[k] - exts[k - 1])
            dur = min(max(release - gap, dur), free)
            start = release - dur
        start = max(start, arrive[-1])
        moves.append((start, dur))
        arrive.append(start + dur)
    # the slide held at each note, put right by ear from its arrival (the miss decays to
    # slide_fix_share of it over slide_fix_s), and moved from where it is to the next aim
    ext = np.empty(n)
    fixing = bool(h.drift and h.slide_err_m)
    pos_end = aims[0]
    k_moves = [k for k in range(len(played)) if moves[k] is not None]
    bounds = [0.0] + [moves[k][0] for k in k_moves] + [n / FS_SIM]
    held = [0] + k_moves  # the note whose aim holds in each stretch
    for j, k in enumerate(held):
        if j:
            start, dur = moves[k]
            i0 = min(max(int(round(start * FS_SIM)), 0), n)
            i1 = min(max(int(round((start + dur) * FS_SIM)), i0), n)
            ext[i0:i1] = pos_end + (aims[k] - pos_end) * _min_jerk((t[i0:i1] - start) / dur)
            a0 = start + dur
        else:
            i1, a0 = 0, 0.0
        i2 = min(max(int(round(bounds[j + 1] * FS_SIM)), i1), n)
        if fixing:
            miss = aims[k] - exts[k]
            keep = h.slide_fix_share + (1 - h.slide_fix_share) * np.exp(
                -np.maximum(t[i1:i2] - a0, 0.0) / h.slide_fix_s
            )
            ext[i1:i2] = exts[k] + miss * keep
        else:
            ext[i1:i2] = aims[k]
        pos_end = float(ext[i2 - 1]) if i2 > i1 else aims[k]
    return np.clip(ext, 0.0, ts.EXT_MAX_M)


SLURS = fit_file(ROOT / "reports" / "brass" / "trombone" / "player", "slurs")
_SLURS: list[dict] = []


def slurs() -> dict:
    """The practised lip slurs: ``{"up": {"4-5": {"vels": [...], "cents": [...]}}, "down":
    {...}}`` keyed by the two notes' partials (from - to): the lips' reach past the note (up)
    or under it (down) at each practised dynamic. {} before the practice."""
    if not _SLURS:
        _SLURS.append(json.loads(SLURS.read_text(encoding="utf-8"))["table"]
                      if SLURS.exists() else {})  # fmt: skip
    return _SLURS[0]


def practised(p0: int | None, p1: int | None, up: bool, vel: float) -> float | None:
    """The practised reach (cents) of the slur from partial ``p0`` to ``p1`` at a velocity
    (between the practised dynamics, held past them); None: not practised."""
    if p0 is None or p1 is None or p0 == p1:
        return None
    row = slurs().get("up" if up else "down", {}).get(f"{p0}-{p1}")
    if row is None:
        return None
    return float(np.interp(vel, row["vels"], row["cents"]))


def _pair(pairs, p0, p1) -> float | None:
    for a, b, c in pairs:
        if (a, b) == (p0, p1):
            return c
    return None


def controls(line: list[LineNote], seconds: float | None = None, habits: Habits | None = None,
             seed: int = 1) -> tuple[brass.Controls, np.ndarray]:  # fmt: skip
    """The breath, tongue and lips (``brass.Controls``) and the slide's extension per sample
    for the line (concert pitches)."""
    h = habits or Habits()
    seconds = tp.seconds_of(line) if seconds is None else seconds
    tline = legato_line(line, h)
    slot = bool(h.lips_in_slot) and bool(
        h.lip_scatter_cents or h.lip_wander_cents or (h.drift and h.pitch_slow_cents)
    )
    with playing() as fol:
        h0 = replace(h, slur_overshoot_cents=0.0)
        ctl = tp.controls(tline, fol.chart(), seconds, h0, seed)
        played = tp.timed(tline, h, seed)
        hs = tp._note_habits(h, played, seed)
        gl = horn_player.glides(played, h, hs)
        t = np.arange(ctl.lip_hz.size) / FS_SIM
        if slot:
            still = tp.controls(
                tline, fol.chart(), seconds,
                replace(h0, lip_scatter_cents=1e-9, lip_wander_cents=0.0, pitch_slow_cents=0.0),
                seed,
            )  # fmt: skip
            ctl.lip_hz = horn_player.in_slot(
                ctl.lip_hz, still.lip_hz, played, h, _Placed(fol, h), gl,
                ctl.mouth_pa if h.lips_floor_played else None,
            )  # fmt: skip
        cents = np.zeros(t.size)
        for k, gk in enumerate(gl):
            note, last = played[k], played[k - 1]
            if gk is None or k == 0 or note.midi == last.midi or "tr" in _marks(note):
                continue
            if "gliss" in _marks(line[k]):
                continue
            t0, slur, kind = gk
            if kind != "slur":
                continue
            p0, p1 = fol.partial(last.midi), fol.partial(note.midi)
            if p0 == p1:
                continue  # the slide alone (soft-tongued): the lips retune with it
            ratio = fol.row(note.midi)["ratio"]
            up = note.midi > last.midi
            if r5_join(last, note, h):
                if up:
                    c, pts = h.r5_up_cents, [0.0, h.r5_up_cents, 0.0]
                    at = [t0, t0 + slur, t0 + slur + h.slur_settle_s]
                else:
                    c = h.r5_down_soft_cents if note.vel <= h.r5_down_soft_vel else h.r5_down_cents
                    pts, at = [0.0, -c, 0.0], [t0, t0 + slur, t0 + slur + h.slur_settle_s]
                cents += np.interp(t, at, pts, left=0.0, right=0.0)
                continue
            got = practised(p0, p1, up, note.vel) if h.slur_practised else None
            if up:
                c = _pair(h.slur_up_pairs, p0, p1) if got is None else got
                if c is None:
                    lo = 1200 * math.log2(h.slur_hold_ratio * (p1 - 1) / (p1 * ratio))
                    c = min(max(lo + h.slur_clear_cents, 0.0), h.slur_up_max_cents)
                cents += np.interp(t, [t0, t0 + slur, t0 + slur + h.slur_settle_s],
                                   [0.0, c, 0.0], left=0.0, right=0.0)  # fmt: skip
            else:
                c = _pair(h.slur_down_pairs, p0, p1) if got is None else got
                if c is None:
                    c = horn_player.under_cents(hs[k], p1)
                    if h.floor_bound:
                        floor = fol.floor(note.midi, fol.over(note.midi, note.vel))
                        c = min(c, max(floor - room_c(h, fol, note.midi), 0.0))
                t1 = t0 + slur + hs[k].slur_under_hold_s
                cents += np.interp(t, [t0, t0 + slur, t1, t1 + h.slur_settle_s],
                                   [0.0, -c, -c, 0.0], left=0.0, right=0.0)  # fmt: skip
        ctl.lip_hz = ctl.lip_hz * 2 ** (cents / 1200)
        ctl.valves = np.zeros((t.size, 0))
        # the glissandi: the lips log-linear with the slide's move through the note before
        ext = slide_track(line, played, gl, hs, h, seed, t.size)
        for k in range(1, len(played)):
            if "gliss" not in _marks(line[k]):
                continue
            note, last = played[k], played[k - 1]
            start = last.onset_s + h.gliss_from_share * (note.onset_s - last.onset_s)
            i0, i1 = int(start * FS_SIM), int(note.onset_s * FS_SIM)
            if i1 <= i0:
                continue
            f0, f1 = ctl.lip_hz[i0], ctl.lip_hz[min(i1 + int(0.1 * FS_SIM), t.size - 1)]
            s = _min_jerk(np.linspace(0, 1, i1 - i0))
            ctl.lip_hz[i0:i1] = f0 * (f1 / f0) ** s
    return ctl, ext


# Where two notes of a line have different embouchures and the lips don't glide between them,
# the embouchure is set over this long, ending where the note's breath starts (the horn's).
EMBOUCHURE_SET_S = horn_player.EMBOUCHURE_SET_S


def embouchure(line: list[LineNote], habits: Habits | None = None, seed: int = 1,
               n: int | None = None):  # fmt: skip
    """The lips' width and mass law through the line (``Follow.embouchure`` per note): one
    (width_m, mu_hz) where every note has the same, else two tracks of ``n`` samples."""
    h = habits or Habits()
    fol = follow()
    vals = [fol.embouchure(note.midi, note.vel) for note in line]
    if len(set(vals)) <= 1:
        return vals[0]
    if n is None:
        raise ValueError("a line with more than one embouchure needs the take's length")
    tline = legato_line(line, h)
    with playing():
        played = tp.timed(tline, h, seed)
        gl = horn_player.glides(played, h, tp._note_habits(h, played, seed))
    ts_, ws, ms = [0.0], [vals[0][0]], [vals[0][1]]
    for k in range(1, len(played)):
        if vals[k] == vals[k - 1]:
            continue
        g = gl[k]
        if g is not None:
            t0, t1 = g[0], g[0] + g[1]
        else:
            t1 = played[k].onset_s - h.lead_s - h.breath_on_s
            t0 = t1 - EMBOUCHURE_SET_S
        t0 = max(t0, ts_[-1])
        t1 = max(t1, t0 + 1.0 / FS_SIM)
        ts_ += [t0, t1]
        ws += [vals[k - 1][0], vals[k][0]]
        ms += [vals[k - 1][1], vals[k][1]]
    t = np.arange(n) / FS_SIM
    return np.interp(t, ts_, ws), np.interp(t, ts_, ms)


def play(
    line: list[LineNote], habits: Habits | None = None, seed: int = 1,
    seconds: float | None = None, nl: float = 1.0, point: str | None = None,
) -> dict:  # fmt: skip
    """The line played on the steepened bore (``nl``): ``trombone_slide.simulate``'s outputs
    ("radiated": the sound at the listening point, ``trombone_lab.POINT`` unless given)."""
    ctl, ext = controls(line, seconds, habits, seed)
    prep = lab.ready(lab.GEO, point)
    emb = embouchure(line, habits, seed, ctl.lip_hz.size)
    return ts.simulate(prep, ctl, lab.LIP, ext, nl=nl, embouchure=emb)


def line_of(notes) -> list[LineNote]:
    """(concert midi, start s, length s, velocity) notes as a line (``horn_player.line_of``)."""
    return horn_player.line_of(notes)


__all__ = [
    "DYNAMICS", "EXACT", "FIT", "PLAIN", "Follow", "fit_file", "Habits", "LineNote", "controls",
    "embouchure", "follow", "legato_line", "line_of", "play", "playing", "practised", "slide_track",
    "slurs",
]  # fmt: skip
