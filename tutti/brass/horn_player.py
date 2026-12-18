"""The horn's player: the trumpet's player on the horn, with what the horn asks of its own
(docs/brass/HORN_PLAN.md "The player").

``trumpet_player`` turns a line of notes into the breath, the tongue, the lips and the valves
and reads its instrument from ``trumpet_lab``: the breath for a level, the lips' tension
following the breath, the softest steady breath, the pitch's slope against the tension. Here
the same player is given the horn's (``Follow``, from config/brass/horn.json, written by
scripts/brass/horn_dynamics.py) for the length of a call (``playing``), as the viola and the
cello are given to the violin's player; nothing of the trumpet's is edited.

The horn's own:

- **A hand per take** (``hand``: horn_lab.HANDS): each hand has its notes, tensions and levels
  (the stopped horn its own chart and about twice the breath).
- **The slur down across partials** (``Habits.slur_under_cents``): the lips drop under the lower
  note's tension, stay there ``slur_under_hold_s`` and settle. The horn's partials lie a third
  to a tone apart where it plays, and the lips' resonance for the lower note is still inside
  the upper partial's window: gliding straight to the new tension the note stays on the upper
  partial (F4 to D4 hung 216 c over D4 for the whole note at any glide time), as the
  trumpet's upward slur hung without its reach past the note.
- **The slur up** (``Habits.slur_reach``): where the lips arrive is the note's own: past a
  note whose partial below lies close (the 9th partial), under a note played near its slot's
  top (the flat 5th resonance's), in place of the trumpet player's 60 c past every note.
- **The practised lip slurs** (``slurs``, ``practised``): lips that hold a sounding partial
  further than the rules allow for (the horn's own lips) have each slur between two partials
  practised, the breath's dip and the lips' arrival found by playing
  (scripts/brass/horn_phrases.py practise -> config/brass/horn_slurs_<lip>.json); a slur whose
  partials are in the table is played from it, any other by the rules.
- **The dynamics** on the velocity: pp 0, mf 0.5, ff 1 (``DYNAMICS``).

Every random draw comes from ``seed`` through ``tutti.core.common.rng`` (the trumpet player's
streams).
"""

from __future__ import annotations

import json
import math
from contextlib import contextmanager
from dataclasses import dataclass, replace

import numpy as np

from tutti.brass import brass, horn, horn_embouchure, lips
from tutti.brass import horn_lab as lab
from tutti.brass import trumpet_player as tp
from tutti.brass.brass import FS_SIM, hz
from tutti.brass.trumpet_player import LineNote

_CONFIG: dict[str, dict] = {}  # per lip (horn_lab.LIP_NAME)
_SLURS: dict[str, dict] = {}  # per lip: the practised slurs' table ({}: none)

# The dynamics as velocities: 0 the softest a player plays, 1 the loudest, mf halfway in dB
# (scripts/brass/horn_dynamics.py: Iowa's hornist's mf sits halfway between his pp and ff).
# p, mp, f: provisional (model knowledge: spaced around mf). ppp and fff: design, 3 dB past
# the ends where the lips' path reaches.
DYNAMICS = {"ppp": -0.11, "pp": 0.0, "p": 0.2, "mp": 0.35, "mf": 0.5, "f": 0.75, "ff": 1.0,
            "fff": 1.11}  # fmt: skip
# No level is asked more than this over a note's ff (an accent, a swell, fff on an ff note stop
# there). Design: the trumpet's bound (trumpet_lab.LOUD_OVER_FF_DB; the user on the trumpet,
# 2026-12-13: past a player's loudest "sounding fake like a sawtooth").
LOUD_OVER_FF_DB = 3.0


def config() -> dict:
    """The dynamics of the lips in use (``horn_lab.LIP_NAME``: each lip has its own file)."""
    name = lab.LIP_NAME
    if name not in _CONFIG:
        path = lab.config_path(name)
        if not path.exists():
            raise FileNotFoundError(
                f"{path}: run scripts/brass/horn_dynamics.py grid path write --lip {name}"
            )
        _CONFIG[name] = json.loads(path.read_text(encoding="utf-8"))
    return _CONFIG[name]


def slurs_path(name: str | None = None):
    """The practised slurs' file of a lip (beside its dynamics)."""
    return lab.config_path(name).with_name(f"horn_slurs{lab.lip_tag(name)}.json")


def slurs() -> dict:
    """The practised lip slurs of the lips in use, per hand: ``{"up": {"5-6": {"vels": [...],
    "ease": [...], "ratio": [...]}}, "down": {...}}``, keyed by the two notes' partials (from -
    to): at each practised dynamic the share the breath dips through the slur and where the
    lips arrive (their resonance over the new note's frequency; going down: the lowest they
    go). {} where nothing is practised (the first lips: the rules alone)."""
    name = lab.LIP_NAME
    if name not in _SLURS:
        path = slurs_path(name)
        _SLURS[name] = (json.loads(path.read_text(encoding="utf-8"))["hands"]
                        if path.exists() else {})  # fmt: skip
    return _SLURS[name]


def practised(hand: str, p0: int | None, p1: int | None, up: bool,
              vel: float) -> tuple[float, float] | None:  # fmt: skip
    """(the breath's ease, the lips' arrival over the note's frequency) of the practised slur
    from partial ``p0`` to ``p1`` at a velocity (between the practised dynamics, held past
    them); None: not practised."""
    if p0 is None or p1 is None or p0 == p1:
        return None
    row = slurs().get(hand, {}).get("up" if up else "down", {}).get(f"{p0}-{p1}")
    if row is None:
        return None
    return (float(np.interp(vel, row["vels"], row["ease"])),
            float(np.interp(vel, row["vels"], row["ratio"])))  # fmt: skip


class Follow:
    """What ``trumpet_player`` reads from ``trumpet_lab``, for the horn with one hand: the
    level for a velocity (sound power, dB re 1 pW), the breath for it along the lips' path, the
    path's softest breath, the lips' tension against the breath, the pitch's slope against the
    tension. The breath is in the player's unit where it says ``over`` (x 7 Pa/Hz x f)."""

    DYNAMICS = DYNAMICS

    def __init__(self, hand: str = "normal") -> None:
        hands = config()["hands"]
        if hand not in hands:
            raise KeyError(
                f"no dynamics for the hand {hand!r} in {lab.config_path().name}: {sorted(hands)}"
            )
        self.hand = hand
        self.slide_m = float(hands[hand]["slide_m"])
        # the double horn where the hand's dynamics were fitted on it (the F side's valves)
        double = bool(hands[hand].get("f_loops_m"))
        self.n_valves = horn.N_VALVES + (len(horn.F_SPANS_M) if double else 0)
        self.rows = {int(m): v for m, v in hands[hand]["notes"].items()}

    def row(self, midi: int) -> dict:
        if midi not in self.rows:
            raise KeyError(
                f"the horn ({self.hand} hand) has no {horn.name_of(midi)} (concert MIDI {midi}): "
                f"{horn.name_of(min(self.rows))} to {horn.name_of(max(self.rows))}"
            )
        return self.rows[midi]

    def follows(self) -> bool:
        return True

    def level_dba(self, midi: int, vel: float) -> float:
        """The level a note is played at for a velocity (the trumpet's name; the horn's is
        sound power, dB re 1 pW)."""
        row = self.row(midi)
        return float(np.interp(vel, row["vels"], row["target_lw"]))

    def breath_pa(self, midi: int, vel: float, db: float = 0.0, follow: bool = True) -> float:
        """The mouth pressure for a velocity (past 0 and 1 the range carried on at its dB per
        velocity) and ``db`` more level, along the lips' path, held at the path's ends and
        ``LOUD_OVER_FF_DB`` over the note's ff."""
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
        """Each note's valves and its lips' tension at mf (the opening's resonance, Hz)."""

        n = self.n_valves

        def note(m: int):
            if m not in self.rows:
                return None
            return horn.valve_vector(self.rows[m]["valves"], n), self.rows[m]["ratio"] * hz(m)

        return brass.Chart(n, note, f"horn {self.hand}")

    def partial(self, midi: int) -> int | None:
        return self.row(midi).get("partial")

    def room(self, midi: int, over: float) -> float:
        """How far (cents of tension) the lips' path lies under the top of the note's slot at
        a breath: over it the horn sounds the next partial (``horn_dynamics.room_of``: read to
        the grid's 43 c)."""
        row = self.row(midi)
        if "room" not in row:
            return math.inf
        return float(np.interp(math.log(max(over, 1e-6)), np.log(row["over"]), row["room"]))

    def floor(self, midi: int, over: float) -> float:
        """How far (cents of tension) the lips' path lies over the bottom of the note's slot
        at a breath: under it the horn sounds the partial below (``horn_dynamics.floor_of``;
        a path fitted without the edge margin has none: no bound)."""
        row = self.row(midi)
        if "floor" not in row:
            return math.inf
        return float(np.interp(math.log(max(over, 1e-6)), np.log(row["over"]), row["floor"]))

    def over(self, midi: int, vel: float) -> float:
        """A velocity's breath in the player's unit."""
        return self.breath_pa(midi, vel) / (brass.BREATH_K_PA_HZ * hz(midi))

    def embouchure(self, midi: int) -> tuple[float, float]:
        """(the lips' width, m, their mass law, ``Lip.mu_hz``) the note was fitted with: its
        own where the config has one (the low register's, ``horn_lab.embouchure_of``), else
        the lips' in use."""
        emb = self.row(midi).get("embouchure")
        if emb is None:
            return lab.LIP.width_m, lab.LIP.mu_hz
        return float(emb[0]), float(emb[1])


@contextmanager
def playing(hand: str = "normal"):
    """``trumpet_player`` reading the horn's dynamics for the length of the block."""
    old = tp.lab
    tp.lab = Follow(hand)
    try:
        yield tp.lab
    finally:
        tp.lab = old


@dataclass(frozen=True)
class Habits(tp.Habits):
    """A horn player's habits: the trumpet player's (every amount's source there; none is
    fitted to a horn player yet), and the horn's own."""

    # The breath's noise as the trumpet player's was until 2026-12-17 (brass.BREATH_NOISE, the
    # same at every dynamic): the trumpet's is sized to trumpeters since, on its lips' timed
    # contact. The horn's, the trombone's and the tuba's takes were adopted by ear with this
    # one and reproduce with it; theirs to size against their own players.
    breath_noise: float | None = None
    breath_noise_loud: float = 0.0

    # A slur down to another partial: the lips this far under the lower note's tension (cents
    # of the opening's resonance) by the slur's end, held, then settling over slur_settle_s.
    # Design: set on the slurred call F4 D4 B flat 3 F3 at mf (the scratch study behind
    # HORN_PLAN.md "The slur"): without it D4 and B flat 3 stay 216 / 270 c high for the whole
    # note at glide times of 20-120 ms; 100 c held 20 ms lands the three within 50 ms; 200 and
    # 350 c land too with a deeper sag (to -46 / -127 c in the first 100 ms); the breath eased
    # alone needs 70 %. No measurement of a hornist's lips in a slur was found (provisional:
    # model knowledge, players speak of dropping the jaw into the lower note).
    slur_under_cents: float = 100.0
    slur_under_hold_s: float = 0.02
    # ... and no more than this share of the way to the partial below the lower note (design:
    # the 10th to the 12th partials lie 182 to 151 c apart).
    slur_under_share: float = 0.5
    # A slur up: where the lips arrive by the glide's end, against the note's own tension,
    # before settling there over slur_settle_s (``reach_cents``). The trumpet player reaches
    # 60 c past every note (slur_overshoot_cents, not used while slur_reach is on). On the
    # horn that is right for one kind of note and wrong for another (14 lip slurs between open
    # partials at p, mf, f, each up twice, the reach the same for all: scratch study, in
    # HORN_PLAN.md "The slur up"):
    # - B flat 4 to C5 (the 8th to the 9th partial, a tone apart) hangs on B flat 4 at a
    #   reach of -80 to +20 c and lands at +40 and +60: the partial below still holds the
    #   lips at C5's own tension, 1.28 x its frequency, and lets go by 1.31 x. So the lips
    #   arrive slur_clear_cents over slur_hold_ratio x the partial below (design, from that
    #   one pair: the 9th partial's notes take 45-80 c, no other note any).
    # - F3 to D4 lands on the 6th partial (F4, whose resonance F3's second harmonic is
    #   already driving) at +40 and +60, at p also at 0 and +20, and lands at -40 and -80:
    #   D4 is played 19 c under its slot's top (the 5th resonance is flat and the lips are
    #   pushed up for it). So the lips arrive slur_room_cents under the slot's top or lower
    #   (``Follow.room``; design), slur_leap_room_cents on a leap over a partial (at p the
    #   leap still missed from 22 c under the note), and never more than
    #   slur_reach_min_cents under the note.
    # Every other slur of the 14 landed at every reach from -80 to +60 c.
    slur_reach: bool = True
    slur_hold_ratio: float = 1.30
    slur_clear_cents: float = 35.0
    slur_room_cents: float = 40.0
    slur_leap_room_cents: float = 80.0
    slur_reach_min_cents: float = -80.0
    # The lips' random part (the trumpet player's draw per note, wander and slow drift of the
    # tension) inside the horn's slots (``in_slot``). Sized for the trumpet (a draw of 50 c
    # sd, 100 c at most), it took slurred notes out of the horn's: of the slurs that land
    # with nothing random, the ones lost with it were notes drawn 57-60 c under their own
    # tension (C5 from B flat 4, F4 from D4: back where the partial below holds, before the
    # new one had spoken) or 73-82 c over it (D4 and B flat 3 from above, whose slots have
    # 19-30 c of room). So (design):
    # - the random part never takes the lips nearer than lip_draw_room_cents to the top of
    #   the note's slot (``Follow.room``), nor to its bottom where the path knows it
    #   (``Follow.floor``: the horn's own lips hold a tongued C5 at p only 37 c of tension
    #   over the partial below, and a draw took it and the next B flat 4 there);
    # - a slurred note is found at its own tension: the random part stays off
    #   slur_draw_hold_s after the glide and comes in over slur_draw_s (the trumpet player
    #   settles into the draw over slur_settle_s, 40 ms; a horn's slur lands in 30-65 ms).
    # - it is sized in pitch: the draws were set in tension against players' pitch on the
    #   trumpet, whose pitch answers the tension by about 0.18 c a cent (trumpet_player: a
    #   scatter of 40 c gave a spread of 7.3 c). The horn with the normal hand answers by
    #   0.12-0.31 (a median 0.16), the stopped horn by 0.20-2.0 (a median 0.37: its weak
    #   resonances hold the lips less), where the same draws put a stopped D4 56 c flat and
    #   an F4 41 c in the second listening set's melody. A note takes lip_draw_slope over
    #   its own slope at mf of the random part, never more than all of it.
    # The practised slurs (``slurs``): a slur between two partials that the lips in use have
    # practised is played from the table (its breath's ease as the note's own slur_ease, its
    # arrival in place of the rules above). Off: the rules alone (what the practice itself
    # and a study of the rules play).
    # A slur between two fingerings, judged on the new note's tube (``slur_from``). The rules
    # and the table read a slur by its two notes' resonance numbers, which is the lips' move
    # only on one tube. On the double horn's chart B flat 3 (open, the 4th) to C4 (1-3, the
    # 6th) is a whole tone, not a leap of two partials: the table's 4-6 row (B flat 3 to F4)
    # took the lips 74 c over C4's tension, whose slot has 39 c of room, and C4 and the D4
    # slurred from it sounded a partial up (the melody, 2026-12-16). The lips come from the
    # new tube's partial nearest the old note's pitch: where that is the new note's own, the
    # valves alone make the slur; where it is another than the old note's number, the rules
    # play it from there (the table is practised on one tube: not used). Off: the two notes'
    # own numbers (every take before 2026-12-16).
    slur_by_tube: bool = True
    # Two more cases of a slur between two fingerings, found by slurs in and out of the low
    # register (2026-12-16, HORN_PLAN.md "The slurs across the join"; both design, set on 34
    # pairs a fourth to an octave apart and two slurred descents G3 to C3, at p, mf, f, the
    # even player):
    # - down onto a lower-numbered partial that the new tube has where the old note was
    #   (F sharp 3 on 2-3, the 4th, to F3 open, the 3rd): judged "the valves alone", the lips
    #   stayed between the open horn's 3rd and 4th resonances, 330-400 c over F3, and so did
    #   the notes slurred on down from it (E3, D sharp 3, D3). The lips go under the note as
    #   on a lip slur down (``under_cents``): 57 of 57 slurred notes land, 30 without. Off:
    #   the valves alone (takes before 2026-12-16's embouchure).
    slur_down_under: bool = True
    # - the practised table only where the old note lies within this of the new tube's
    #   partial of its own number (cents): F2 (1-3, the 2nd) to F3 (open, the 3rd) is an
    #   octave, and was played by the table's row for the open horn's 2nd to 3rd, a fifth
    #   (hung 331 c over F3 at f; D sharp 3 to B flat 3 by the row for a fourth, 259-318 c
    #   over at p and f). Further off, the rules play it from that partial: 18 of 18 land on
    #   the six such pairs, 15 by the table. ``math.inf``: the table whenever the numbers
    #   match (takes before 2026-12-16's embouchure).
    slur_table_near_cents: float = 100.0
    slur_practised: bool = True
    lips_in_slot: bool = True
    # The random part's bound at the slot's bottom follows the breath as played, and counts
    # where the lips already are under the note's own tension (a tongued note's lips arrive
    # from 20-30 c under it). The bound was read at the note's written dynamic: a tongued
    # B flat 4 at p, its level drawn 0.5 dB down, had 45 c of floor for the 53 the bound was
    # read at, started 74 c under its tension and sounded the partial below for the whole note
    # (``soft_top``, 2026-12-16). Off: the bound at the written dynamic (takes before it).
    lips_floor_played: bool = True
    lip_draw_room_cents: float = 10.0
    slur_draw_hold_s: float = 0.06
    slur_draw_s: float = 0.15
    lip_draw_slope: float = 0.18


# The habits with nothing random: what a study of a rule or of the instrument plays.
PLAIN = Habits(drift=0.0, breath_wander=0.0, lip_scatter_cents=0.0, lip_wander_cents=0.0,
               swell_db=0.0)  # fmt: skip
EXACT = Habits(drift=0.0)


def line_of(notes) -> list[LineNote]:
    """(concert midi, start s, length s, velocity) notes as a line: a note starting before the
    last ends is slurred from it (``horn_lab.line``'s convention)."""
    out, end = [], -1.0
    for m, t, d, v in notes:
        out.append(LineNote(int(m), float(t), float(d), t < end, float(v)))
        end = t + d
    for k in range(len(out) - 1):  # a slurred note's overlap is not part of its length
        if out[k + 1].slurred:
            out[k].dur_s = out[k + 1].onset_s - out[k].onset_s
    return out


def glides(line: list[LineNote], h: tp.Habits, hs: list[tp.Habits]):
    """Per note of the timed line, where ``trumpet_player.controls`` has the lips glide into it
    from the note before: (the glide's start s, its length s, "slur" for a slur or a soft
    tongue, whose lips then settle over slur_settle_s, "tongue" for a legato tongue), else
    None. The player's own rules, rebuilt here (tests/brass/test_horn_player.py holds them
    against its lips' ramps): it must stay level with ``trumpet_player.controls``."""
    out: list[tuple[float, float, str] | None] = []
    sounding = cut = False
    for k, note in enumerate(line):
        marks = note.art.split()
        hn = hs[k]
        nxt = line[k + 1] if k + 1 < len(line) else None
        soft = None
        if sounding and not note.slurred and not (cut or any(m in marks for m in tp.HARD)):
            soft = (hn.ten_ease if "ten" in marks else hn.leg_ease if "leg" in marks
                    else hn.legato_ease)  # fmt: skip
        slur = 0.0
        if sounding:
            spacing = note.onset_s - line[k - 1].onset_s
            slur = min(h.slur_s, h.slur_share * spacing) if h.slur_share else h.slur_s
        if (note.slurred or soft is not None) and sounding:
            t0 = note.onset_s if soft is None else note.onset_s - h.soft_lead_s
            out.append((t0 + h.slur_lip_start_s, slur, "slur"))
        elif sounding and h.tongue_depth < 1.0:
            lead = h.lead_s if h.legato_lead_s is None else h.legato_lead_s
            out.append((note.onset_s - lead, slur, "tongue"))
        else:
            out.append(None)
        sounding = True
        share = (hn.stmo_share if "stmo" in marks else hn.stacc_share if "stacc" in marks
                 else hn.marc_share if "marc" in marks
                 else hn.nonleg_share if "nonleg" in marks else None)  # fmt: skip
        end = note.onset_s + note.dur_s
        if share is not None:
            spacing = nxt.onset_s - note.onset_s if nxt is not None else note.dur_s
            end = note.onset_s + min(max(share * min(spacing, note.dur_s), h.short_min_s),
                                     note.dur_s)  # fmt: skip
        rest = tp.REST_S if share is None else tp.SHORT_REST_S
        cut = False
        if nxt is None or nxt.onset_s - end > rest:
            sounding = False
        elif share is not None:
            cut = True
    return out


def under_cents(h: Habits, partial: int | None) -> float:
    """How far under the lower note's tension the lips go on a slur down to ``partial``."""
    if partial is None or partial < 2:
        return h.slur_under_cents
    below = 1200 * math.log2(partial / (partial - 1))
    return min(h.slur_under_cents, h.slur_under_share * below)


def reach_cents(h: Habits, follow: Follow, partial_from: int | None, note: LineNote) -> float:
    """Where the lips arrive on a slur up into ``note``, cents re its own tension (``Habits``,
    "A slur up"): over what the partial below still holds, under the slot's top; between the
    two where both cannot be had."""
    over = follow.over(note.midi, note.vel)
    p = follow.partial(note.midi)
    leap = p is not None and partial_from is not None and p - partial_from >= 2
    hi = follow.room(note.midi, over) - (h.slur_leap_room_cents if leap else h.slur_room_cents)
    lo = 0.0
    if p is not None and p > 2 and p != partial_from:
        ratio = float(follow.lip_follow(note.midi, over)) * follow.row(note.midi)["ratio"]
        lo = max(0.0, 1200 * math.log2(h.slur_hold_ratio * (p - 1) / (p * ratio))
                 + h.slur_clear_cents)  # fmt: skip
    c = lo if lo <= hi else 0.5 * (lo + hi) if lo > 0.0 else hi
    return max(c, h.slur_reach_min_cents)


def slur_from(follow: Follow, last: LineNote, note: LineNote,
              h: Habits) -> tuple[int | None, bool]:  # fmt: skip
    """(the partial the lips come from on a slur from ``last`` into ``note``, whether the
    practised table may play it): ``Habits.slur_by_tube``, ``slur_down_under`` (the old
    note's own partial, so that the rules take the lips under the new note) and
    ``slur_table_near_cents``."""
    p0, p1 = follow.partial(last.midi), follow.partial(note.midi)
    if (
        not getattr(h, "slur_by_tube", False)
        or p0 is None
        or p1 is None
        or p0 == p1
        or list(follow.row(last.midi)["valves"]) == list(follow.row(note.midi)["valves"])
    ):
        return p0, True
    real = p1 * hz(last.midi) / hz(note.midi)  # the old note on the new tube's partials
    near = round(real)
    if near == p0:
        off = abs(1200 * math.log2(real / near))
        return p0, off <= getattr(h, "slur_table_near_cents", math.inf)
    if near == p1 and p0 > p1 and note.midi < last.midi and getattr(h, "slur_down_under", False):
        return p0, False
    return near, False


def eased(line: list[LineNote], h: Habits, seed: int, follow: Follow) -> list[LineNote]:
    """The line with each practised slur's own ease of the breath (``LineNote.own``'s
    slur_ease; a note that brings its own keeps it)."""
    played = tp.timed(line, h, seed)
    gl = glides(played, h, tp._note_habits(h, played, seed))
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
        p0, by_table = slur_from(follow, last, note, h)
        got = practised(follow.hand, p0, follow.partial(note.midi),
                        note.midi > last.midi, note.vel) if by_table else None  # fmt: skip
        if got is not None:
            out[k] = replace(note, own=(*note.own, ("slur_ease", got[0])))
    return out


def in_slot(
    lip_hz: np.ndarray, still_hz: np.ndarray, played: list[LineNote], h: Habits,
    follow: Follow, gl: list, mouth_pa: np.ndarray | None = None,
) -> np.ndarray:  # fmt: skip
    """The lips with their random part (``lip_hz`` against ``still_hz``, the same take without
    it) kept inside each note's slot, and held off a slurred note until it has landed
    (``Habits.lips_in_slot``). ``gl``: ``glides`` of the played line. ``mouth_pa``: the breath
    as played, for the bound at the slot's bottom (``Habits.lips_floor_played``)."""
    n = lip_hz.size
    t = np.arange(n) / FS_SIM
    off = 1200 * np.log2(lip_hz / still_hz)
    cap = np.full(n, np.inf)
    low = np.full(n, -np.inf)
    gate = np.ones(n)
    share = np.ones(n)
    # a note's stretch starts where its lips are set: a glide's end (the random part of the
    # note before has run out there), a tongued note's start
    starts = [g[0] + g[1] if g is not None else note.onset_s - h.lead_s - h.breath_on_s
              for g, note in zip(gl, played, strict=True)]  # fmt: skip
    edges = [min(max(int(s * FS_SIM), 0), n) for s in starts] + [n]
    for k, note in enumerate(played):
        i0, i1 = edges[k], max(edges[k + 1], edges[k])
        room = follow.room(note.midi, follow.over(note.midi, note.vel))
        cap[i0:i1] = max(room - h.lip_draw_room_cents, 0.0)
        floor = follow.floor(note.midi, follow.over(note.midi, note.vel))
        low[i0:i1] = -max(floor - h.lip_draw_room_cents, 0.0)
        row = follow.row(note.midi)
        if mouth_pa is not None and "floor" in row and i1 > i0:
            at = np.log(np.maximum(
                mouth_pa[i0:i1] / (brass.BREATH_K_PA_HZ * hz(note.midi)), 1e-6))  # fmt: skip
            grid = np.log(row["over"])
            own_hz = np.interp(at, grid, row["lip"]) * row["ratio"] * hz(note.midi)
            sag = np.minimum(1200 * np.log2(still_hz[i0:i1] / own_hz), 0.0)
            room = np.maximum(np.interp(at, grid, row["floor"]) - h.lip_draw_room_cents, 0.0)
            low[i0:i1] = np.minimum(-room - sag, 0.0)
        slope = follow.lip_slope(note.midi, follow.over(note.midi, DYNAMICS["mf"]))
        share[i0:i1] = min(1.0, h.lip_draw_slope / max(slope, 0.05))
        g = gl[k]
        if g is not None and g[2] == "slur":
            t_in = starts[k] + h.slur_draw_hold_s
            gate[i0:i1] = np.clip((t[i0:i1] - t_in) / h.slur_draw_s, 0.0, 1.0)
    return still_hz * 2 ** (np.maximum(np.minimum(off * share, cap), low) * gate / 1200)


def controls(
    line: list[LineNote], hand: str = "normal", seconds: float | None = None,
    habits: Habits | None = None, seed: int = 1,
) -> brass.Controls:  # fmt: skip
    """The controls for the line (concert pitches) on the horn with ``hand`` in the bell."""
    h = habits or Habits()
    seconds = tp.seconds_of(line) if seconds is None else seconds
    reach = bool(getattr(h, "slur_reach", False))
    under = bool(getattr(h, "slur_under_cents", 0.0))
    slot = bool(getattr(h, "lips_in_slot", False)) and bool(
        h.lip_scatter_cents or h.lip_wander_cents or (h.drift and h.pitch_slow_cents)
    )
    with playing(hand) as follow:
        table = bool(getattr(h, "slur_practised", False)) and bool(slurs().get(hand))
        if table:
            line = eased(line, h, seed, follow)
        # with the horn's own arrival on a slur up, the trumpet player's reach past is off
        h0 = replace(h, slur_overshoot_cents=0.0) if reach else h
        ctl = tp.controls(line, follow.chart(), seconds, h0, seed)
        if not (reach or under or slot or table):
            return ctl
        played = tp.timed(line, h, seed)
        hs = tp._note_habits(h, played, seed)
        gl = glides(played, h, hs)
        t = np.arange(ctl.lip_hz.size) / FS_SIM
        if slot:
            # the same take with the lips' random part off (the draw kept, at no size: the
            # player's stream of draws stays in step)
            still = tp.controls(
                line, follow.chart(), seconds,
                replace(h0, lip_scatter_cents=1e-9, lip_wander_cents=0.0, pitch_slow_cents=0.0),
                seed,
            )  # fmt: skip
            ctl.lip_hz = in_slot(
                ctl.lip_hz, still.lip_hz, played, h, follow, gl,
                ctl.mouth_pa if getattr(h, "lips_floor_played", False) else None,
            )  # fmt: skip
        cents = np.zeros(t.size)
        for k, g in enumerate(gl):
            note, last = played[k], played[k - 1]
            if g is None or "tr" in note.art.split() or note.midi == last.midi:
                continue
            t0, slur, kind = g
            p1 = follow.partial(note.midi)
            p0, by_table = slur_from(follow, last, note, h)
            got = None
            if table and kind == "slur" and by_table:
                got = practised(hand, p0, p1, note.midi > last.midi, note.vel)
            if got is not None:  # the lips' own tension for the note, at its breath
                over = follow.over(note.midi, note.vel)
                own = float(follow.lip_follow(note.midi, over)) * follow.row(note.midi)["ratio"]
            if note.midi > last.midi:
                if got is not None or (reach and kind == "slur"):
                    c = (1200 * math.log2(got[1] / own) if got is not None
                         else reach_cents(hs[k], follow, p0, note))  # fmt: skip
                    cents += np.interp(t, [t0, t0 + slur, t0 + slur + h.slur_settle_s],
                                       [0.0, c, 0.0], left=0.0, right=0.0)  # fmt: skip
                continue
            if got is None and (not under or (p0 is not None and p0 == p1)):
                continue  # the valves alone: the same partial of a longer horn
            c = (max(1200 * math.log2(own / got[1]), 0.0) if got is not None
                 else under_cents(hs[k], p1))  # fmt: skip
            t1 = t0 + slur + hs[k].slur_under_hold_s
            cents += np.interp(t, [t0, t0 + slur, t1, t1 + h.slur_settle_s],
                               [0.0, -c, -c, 0.0], left=0.0, right=0.0)  # fmt: skip
        ctl.lip_hz = ctl.lip_hz * 2 ** (cents / 1200)
    return ctl


# Where two notes of a line have different embouchures and the lips don't glide between them
# (a note after a rest or a hard tongue), the embouchure is set over this long, ending where
# the note's breath starts (design: the lips are at rest there; a step would do the same).
EMBOUCHURE_SET_S = 0.02


def embouchure(
    line: list[LineNote], hand: str = "normal", habits: Habits | None = None, seed: int = 1,
    n: int | None = None,
):  # fmt: skip
    """The lips' width and mass law through the line (``Follow.embouchure`` per note): one
    (width_m, mu_hz) where every note has the same, else two tracks of ``n`` samples at
    FS_SIM. Between two notes the lips glide into, the embouchure moves with the glide (the
    slur's or the tongue's own time, ``glides``); elsewhere it is set before the note's breath
    (``EMBOUCHURE_SET_S``)."""
    h = habits or Habits()
    with playing(hand) as follow:
        vals = [follow.embouchure(note.midi) for note in line]
    if len(set(vals)) <= 1:
        return vals[0] if vals else (lab.LIP.width_m, lab.LIP.mu_hz)
    if n is None:
        raise ValueError("a line with more than one embouchure needs the take's length")
    played = tp.timed(line, h, seed)
    gl = glides(played, h, tp._note_habits(h, played, seed))
    ts, ws, ms = [0.0], [vals[0][0]], [vals[0][1]]
    for k in range(1, len(played)):
        if vals[k] == vals[k - 1]:
            continue
        g = gl[k]
        if g is not None:
            t0, t1 = g[0], g[0] + g[1]
        else:
            t1 = played[k].onset_s - h.lead_s - h.breath_on_s
            t0 = t1 - EMBOUCHURE_SET_S
        t0 = max(t0, ts[-1])
        t1 = max(t1, t0 + 1.0 / FS_SIM)
        ts += [t0, t1]
        ws += [vals[k - 1][0], vals[k][0]]
        ms += [vals[k - 1][1], vals[k][1]]
    t = np.arange(n) / FS_SIM
    return np.interp(t, ts, ws), np.interp(t, ts, ms)


def play(
    line: list[LineNote], hand: str = "normal", habits: Habits | None = None, seed: int = 1,
    seconds: float | None = None, nl: float = 1.0, lip: lips.Lip | None = None, rad=None,
) -> dict:  # fmt: skip
    """The line played: ``lips.simulate``'s outputs ("radiated": the sound at the listening
    point, Pa at FS_SIM). ``rad``: another bell than the hand's own (a study's variant of the
    hand, played with the hand's tables). ``lip``: None for the lips in use (``horn_lab.LIP``,
    whose tables the player reads) with each note's own embouchure (``embouchure``: one lip
    for the take where the line has one, the two as tracks where it crosses between them,
    ``horn_embouchure.simulate``); a lip given is played as it is."""
    ctl = controls(line, hand, seconds, habits, seed)
    geo = geo_of(hand)
    rad = rad_of(hand) if rad is None else rad
    h, _prep = lab.ready(geo, rad)
    if lip is not None:
        return lips.simulate(h, ctl, lip, None, nl=nl, radiation=rad)
    emb = embouchure(line, hand, habits, seed, ctl.lip_hz.size)
    if isinstance(emb[0], float):
        own = (lab.LIP.width_m, lab.LIP.mu_hz)
        one = lab.LIP if emb == own else replace(lab.LIP, width_m=emb[0], mu_hz=emb[1])
        return lips.simulate(h, ctl, one, None, nl=nl, radiation=rad)
    return horn_embouchure.simulate(h, ctl, lab.LIP, emb[0], emb[1], nl=nl, radiation=rad)


def geo_of(hand: str = "normal") -> horn.Geometry:
    """The horn the hand's dynamics were fitted on: the slide, and the F side's loops where
    it is the double horn (the config's ``f_loops_m``)."""
    h = config()["hands"][hand]
    loops = h.get("f_loops_m")
    f_loops = None if not loops else tuple(float(x) for x in loops)
    return horn.Geometry(slide_m=float(h["slide_m"]), f_loops_m=f_loops)


def rad_of(hand: str = "normal"):
    return lab.rad_for(geo_of(hand), lab.HANDS[hand])


def heard(sim: dict, hand: str = "normal") -> np.ndarray:
    """A played line's sound at the listening point (FS_SIM, Pa)."""
    return lab.heard(sim, geo_of(hand), rad_of(hand))


__all__ = [
    "DYNAMICS", "EXACT", "PLAIN", "Follow", "Habits", "LineNote", "config", "controls", "geo_of",
    "eased", "embouchure", "glides", "heard", "in_slot", "line_of", "play", "playing",
    "practised", "rad_of",
    "reach_cents", "slur_from", "slurs", "slurs_path", "under_cents",
]  # fmt: skip
