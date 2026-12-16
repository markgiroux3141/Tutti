"""The clarinet's player: a line of notes with marks, played on ``clarinet.py``.

Until 2026-12-14 the clarinet's articulations lived in scripts (the K. 622 script's lengths, the
bench's portato and staccato, the gentle takes' breath starts). Here a mark on a note is asked for
by name, as on the trumpet (``tutti.brass.trumpet_player``): a line is a list of ``Note``, each
with its marks (``Note.art``, space separated, ``MARKS``), and ``controls`` turns it into the
engine's inputs. The instrument is untouched: every mark is something the player does with the
keys' times, the tongue and the breath.

    line = [Note(m, 0.3 + 0.25 * k, 0.25, art="stacc") for k, m in enumerate(midis)]
    perf = controls(line, seed=1)
    out = clarinet.simulate(clarinet.tune(verbose=False), perf.ctl)

What each mark does and where its size comes from is at ``MARKS`` and ``Habits``. A slur into
another register is played by the practised crossing (``Habits``' ``break_*``, ``vent_hand_s``,
``leap_dab*``; the user on it and on the marks, 2026-12-14: "let's make these the rule"). A line
with no marks and no such slur is ``clarinet.perform`` on the same keys, sample for sample, and so
is any line with no marks played by ``UNPRACTISED`` (tests/woodwind/test_clarinet_player.py).

Not here yet: a player's wander (``scripts/woodwind/clarinet_human.py``), grace notes and the
score's hairpins as marks (the K. 622 script writes them as ``Note.shape``), vibrato (none of 467
recorded clarinet notes has one), double tonguing, glissando.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from tutti.woodwind import air, loudness
from tutti.woodwind import clarinet as cl
from tutti.woodwind import dynamics as dy

FS = air.FS_SIM

# The marks a note can carry (``Note.art``):
#   (none)  tongued, sounding ``Habits.detached`` of its written length
#   ten     tenuto: its full length; the tongue stops it only for the next note's start
#   leg     legato-tongued (a "tongued slur"): joined to the note before, the tongue dabs the reed
#   nonleg  non legato: detached, ``Habits.nonleg`` of its length
#   stacc   staccato        stmo  staccatissimo
#   acc     accent (>)      sfz   sforzando       fp   forte-piano (its velocity is the forte)
#   flz     flutter-tongued
#   tr      a trill with the note a whole tone above (tr1: a semitone, trN: N semitones)
#   breath  started by the breath alone, the tongue off the reed (a soft entrance)
#   taper   ended by the breath (a note before a silence fading out, not stopped by the tongue)
MARKS = (
    "ten",
    "leg",
    "nonleg",
    "stacc",
    "stmo",
    "acc",
    "sfz",
    "fp",
    "flz",
    "tr",
    "breath",
    "taper",
)
EVENING = loudness.CONFIG / "clarinet_evening.json"  # the evening's measured offsets (``evened``)
SETTLE = loudness.CONFIG / "clarinet_settle.json"  # the soft end's measured settles (``settled``)
LIP = loudness.CONFIG / "clarinet_lip.json"  # the practised lip per note and dynamic (``lipped``)
SLUR_OVERLAP_S = 0.01  # a joined note's key goes down this long before the last is released
BREATH_FINGERS_AHEAD_S = 0.08  # a breath start: the fingers are set this long before the breath


@dataclass(frozen=True)
class Note:
    """A note of a line (concert MIDI): its onset and written length (seconds), whether it is
    slurred from the note before, its velocity (the clarinet's: 0 pp, 0.12 p, 0.25 mf, 0.6 f,
    0.85 ff), its marks, and the dynamic inside it (``shape``: (share of its length, velocity)
    points, linear between; empty: it holds its velocity). ``own``: this note's own value for one
    of the player's sizes ((name of a ``Habits`` field, value), ...), over the habit."""

    midi: int
    onset_s: float
    dur_s: float
    slurred: bool = False
    vel: float = 0.25
    art: str = ""
    shape: tuple[tuple[float, float], ...] = ()
    own: tuple[tuple[str, float], ...] = ()

    def marks(self) -> tuple[str, ...]:
        return tuple(self.art.split())

    def has(self, mark: str) -> bool:
        return mark in self.marks()


@dataclass(frozen=True)
class Habits:
    """The player's sizes. Each line says where its value comes from; "fitted" values are
    ``scripts/woodwind/clarinet_articulations.py``'s against the Philharmonia clarinettist's
    phrase files (one note re-tongued at about 3 a second, mezzo-forte)."""

    # --- lengths: the share of its written length a note's key is held
    detached: float = 0.85  # design: the bench's tongued notes (CLARINET_DEEP_REED_PLAN C-003)
    slur_last: float = 0.70  # a slur's last note before a tongued one (the K. 622 script's; design)
    # non legato: fitted as this share of the note at the files' spacing (``nonleg_at_s``, their
    # median); the gap it leaves (29 ms) is held in time at other lengths (design, after
    # Pamies-Vila 2018: the tongue's contact time does not follow the tempo)
    nonleg: float = 0.92
    nonleg_at_s: float = 0.366
    nonleg_min: float = 0.80  # ... a fast note keeps this share (design: K. 622's tongued 16ths)
    stacc: float = 0.55  # fitted
    stmo_s: float = 0.08  # staccatissimo: the key's time, whatever the length; fitted
    stmo_max: float = 0.45  # ... at most this share of a short note (design)
    # tenuto: the tongue on the reed this long before the next note. Pamies-Vila, Hofmann &
    # Chatziioannou 2018 (Front. Psychol. 9:617), Table 1, portato: T_c 37 (14) ms
    ten_contact_s: float = 0.037
    # --- the tongued attack: the breath this share over the note's behind the tongue, held
    # ``attack_hold_s`` after the tongue leaves, back over ``attack_fall_s`` (None: the
    # clarinet's own, ``clarinet.ATTACK_OVER`` 0.20 / 30 ms / 60 ms). ``clarion_attack_over``:
    # from written B4 up (None: as below it)
    attack_over: float | None = None
    clarion_attack_over: float | None = None
    attack_hold_s: float | None = None
    attack_fall_s: float | None = None
    # --- the tongued slur: the tongue's dab, its depth (1: the reed held shut) and its time
    leg_depth: float = 0.05  # fitted
    leg_contact_s: float = 0.04  # fitted
    # --- accents, as velocity over the note's own, held then let go (``dynamics.curve``'s fp:
    # held 40 ms, down over 120 ms). design: no measured clarinet accent is on disk; Li, Almeida,
    # Smith & Wolfe 2016 (JASA 139, 825) blow accents at ~3.0 kPa against ~2.6 (+15 %)
    acc_vel: float = 0.15
    sfz_vel: float = 0.35
    fp_piano: float = 0.10  # a forte-piano's piano (the velocity it falls to)
    # --- flutter: the breath's pressure swung each way by the tongue's roll; fitted
    flz_hz: float = 41.5
    flz_depth: float = 0.3
    # --- trills; fitted
    trill_hz: float = 5.75  # cycles (two notes) a second
    trill_start_s: float = 0.17  # the main note held first
    trill_upper_share: float = 0.52
    # --- the breath's start: rise time, and how long before the beat the breath starts (None:
    # the note's own practised lead, ``breath_lead``)
    breath_rise_s: float = 0.25  # design (clarinet_k622_gentle.START_S, heard 2026-12-14)
    breath_lead_s: float | None = None
    # --- crossing the break in a slur (``scripts/woodwind/clarinet_break.py``): the register key
    # ahead of the fingers, and the breath pushed through the join
    # (C-013). ``break_tight``: the fingers start together (no control's own lateness, only the
    # jitter); ``break_rule_s``: the register key the last control down going up and the first up
    # going down, by this long; ``vent_hand_s``: between the clarion's two vents the right hand
    # lifts first going up and lands last going down, by this long; ``break_push``: the breath
    # this share over the note's through the join, for ``break_push_s``. Design: sized on
    # that script's slurs; ``UNPRACTISED`` has them off (the clarinet until 2026-12-14).
    break_tight: bool = True
    break_rule_s: float = 0.02
    vent_hand_s: float = 0.015
    break_push: float = 0.15
    break_push_s: float = 0.08
    # a slur down across the break, ``leap_dab_semitones`` wide or wider: the tongue brushes the
    # reed ``leap_dab`` deep (1: held shut) for ``leap_dab_s``, leaving ``leap_dab_after_s``
    # after the fingers start, so the low note starts from its own register and not on the
    # twelfth the upper note leaves sounding (C-014)
    leap_dab: float = 0.3
    leap_dab_s: float = 0.04
    leap_dab_after_s: float = 0.0
    leap_dab_semitones: int = 9
    # --- evening (``evened``): a note sounding louder or softer than its neighbours at a written
    # dynamic is played that much softer or louder, as a player who hears it does. ``even``: the
    # share of the measured difference taken out (0: none, the clarinet as it was; 1: all of it).
    # The differences: ``EVENING``, measured on the clarinet (scripts/woodwind/clarinet_evening.py).
    # ``even_min_s``: a tongued note sounding shorter than this keeps its written velocity (the
    # ear follows a held level, not a short note's; and more breath slows the throat notes'
    # tongued start, so a short A4 evened up sounded weaker; design, 2026-12-16). On (1) since
    # 2026-12-16, the user on reports/woodwind/clarinet/evening/listen/: "B sounds better".
    even: float = 1.0
    even_min_s: float = 0.3
    # --- the soft end (``softened``, ``settled``; docs/woodwind/CLARINET_DEPTH_PLAN.md "The
    # range"): the breath law's pp (Iowa's clarinettist's, 10.9 dB under mf) leaves our pp to ff
    # 13-15 dB against Weinzierl et al. 2018's clarinettists' 33, and the reed holds a note softer
    # than pp only after it has started (scripts/woodwind/clarinet_soft_probe.py). ``soft_db``: how
    # far under the law's pp a written pp is played (0: the law's own, the clarinet before
    # 2026-12-16), the stretch linear in velocity to nothing at mf (a uniform shift after the
    # evening, so the evening holds). A note so played under the law's pp (a velocity under 0)
    # starts at pp's breath, holds it ``settle_hold_s`` after its beat, then eases over
    # ``settle_s`` to the breath whose settled level is its depth (``SETTLE``, measured per note
    # and capped at the note's floor); a joined note arrives there over the legato breath's time,
    # a slur into the other register at pp's breath (back to it over ``settle_s`` before), settled
    # after.
    # A tongued note whose key is down for less than ``settle_min_s`` keeps the law's pp.
    # The times: design, inside the timing pilot's range (a 0.1 s hold and 0.15 s ease settle as
    # a 0.4 / 0.5 s one; the hold past the tongued attack's overshoot, 90 ms after the beat).
    # 8 (design: about the chalumeau's reach, each note capped at its floor) since 2026-12-16, the
    # user on reports/woodwind/clarinet/soft_end/: "this sounds good and should be the new pp-ff
    # range"
    soft_db: float = 8.0
    settle_hold_s: float = 0.12
    settle_s: float = 0.2
    settle_min_s: float = 0.5  # design: the hold and the ease, then a settled tenth of a second
    # --- the lip (``lipped``; docs/woodwind/CLARINET_DEPTH_PLAN.md "The lip"): a clarinettist lips
    # each note into tune at its dynamic, where ours held one embouchure a take (the clarion's top
    # 16-34 c flat at p). ``lip``: the share of the practised lip played (``LIP``: per note, the
    # lip's static pressure on the reed over the embouchure's at each played velocity that puts the
    # held note in tune, measured on the clarinet, scripts/woodwind/clarinet_lip_map.py); 0: the
    # embouchure alone (the clarinet before). A note started by the tongue or the breath starts at
    # the embouchure (a firm lip from the start slows the clarion's tongued start: Bb5 at +2 kPa
    # took ~0.5 s to speak), holds it ``lip_hold_s`` after its beat, then eases to its lip over
    # ``lip_ease_s``; a joined note moves there over the legato breath's time from the note
    # before's; a slur into the other register goes through the embouchure (back to it over
    # ``lip_ease_s`` before the join, as the settle goes through pp's breath), lipped after as a
    # start. A tongued note whose key is down for less than ``lip_min_s`` stays at the embouchure.
    # The times (design, scripts/woodwind/clarinet_lip.py's start probe on Bb5 / G#5 / G5 / D5, two
    # seeds): from 30 ms over 80 ms each note speaks as fast as at the embouchure and is within
    # 5 c 80 ms after its beat; the lip there from the start held Bb5's speech 360 ms, half of
    # it 80 ms, and the settle's times (0.12 + 0.2 s) left a 34 c scoop for 0.2 s. A note held
    # 0.2 s has ~90 ms in tune. 0 until the user's ear (the candidate: ``LIPPED``).
    lip: float = 0.0
    lip_hold_s: float = 0.03
    lip_ease_s: float = 0.08
    lip_min_s: float = 0.2

    def of(self, note: Note, name: str) -> float:
        """This habit for ``note``: its own value where it has one."""
        for key, value in note.own:
            if key == name:
                return value
        return getattr(self, name)


# The player: the fitted marks, the practised crossing (C-013 to C-018), the evening, the soft end.
PLAIN = Habits()
# The player before the evening and the soft end (2026-12-16): the studies of the marks and of the
# crossing play it, so their stored results reproduce.
UNEVEN = replace(PLAIN, even=0.0, soft_db=0.0, lip=0.0)
# The player without the practised crossing, as the clarinet was played until 2026-12-14. The
# studies of the crossing compare against it (scripts/woodwind/clarinet_break.py), so their
# stored results reproduce; performances play ``PLAIN``.
UNPRACTISED = replace(
    PLAIN,
    break_tight=False,
    break_rule_s=0.0,
    vent_hand_s=0.0,
    break_push=0.0,
    leap_dab=0.0,
    leap_dab_semitones=0,
    even=0.0,
    soft_db=0.0,
    lip=0.0,
)
# The candidate (docs/woodwind/CLARINET_LIP_HANDOFF.md step 4): the player with the practised lip,
# for the user's ear before it is the rule.
LIPPED = replace(PLAIN, lip=1.0)


@dataclass(frozen=True)
class Performance:
    """``controls``' result: the engine's inputs, the take's length, and per note of the played
    line (trills written out) its beat, its key's release and its MIDI note."""

    ctl: air.Controls
    seconds: float
    line: tuple[Note, ...]
    keys: tuple[tuple[float, float], ...]


# --- the line ---------------------------------------------------------------------------------


def trill_interval(note: Note) -> int | None:
    for m in note.marks():
        if m == "tr":
            return 2
        if m.startswith("tr") and m[2:].isdigit():
            return int(m[2:])
    return None


def trilled(note: Note, h: Habits = PLAIN) -> list[Note]:
    """``note`` written out as its trill: the main note for ``trill_start_s``, then slurred
    alternations with the upper note at ``trill_hz`` cycles a second, ending on the main note.
    The first note keeps ``note``'s start and its other marks; too short for one cycle, the note
    itself. Between the clarion's vents the right hand's order (``vent_hand_s``: first up, last
    down) would start the upper note early and end it late (its share 0.57 -> 0.74 of the cycle,
    measured, C-018), so its key goes down that much later and comes up that much earlier."""
    interval = trill_interval(note)
    art = " ".join(m for m in note.marks() if not m.startswith("tr"))
    plain = replace(note, art=art)
    if interval is None:
        return [note]
    period = 1.0 / h.of(note, "trill_hz")
    start = h.of(note, "trill_start_s")
    cycles = int((note.dur_s - start) / period)
    if cycles < 1:
        return [plain]
    share = h.of(note, "trill_upper_share")
    up = share * period
    v = h.vent_hand_s if crossing(note.midi, note.midi + interval) == "vents" else 0.0
    v = v if up - 2 * v > 0.02 else 0.0
    out = [replace(plain, dur_s=start + v, shape=())]
    t = note.onset_s + start
    for _ in range(cycles):
        out.append(Note(note.midi + interval, t + v, up - 2 * v, True, note.vel))
        out.append(Note(note.midi, t + up - v, period - up + 2 * v, True, note.vel))
        t += period
    last = out[-1]
    keep = " ".join(m for m in plain.marks() if m == "taper")
    out[-1] = replace(last, dur_s=note.onset_s + note.dur_s - last.onset_s, art=keep)
    return out


_EVENING: dict[str, tuple[list[float], dict[int, list[float]]]] = {}


def evening() -> tuple[list[float], dict[int, list[float]]]:
    """The evening's table: the velocities it was measured at, and per concert MIDI the
    velocity to add at each (``EVENING``, measured on the clarinet with today's lower vent)."""
    import json

    tag = cl.lower_vent_tag()
    if tag not in _EVENING:
        d = json.loads(EVENING.read_text(encoding="utf-8"))
        if d["lower_vent"] != tag:
            raise ValueError(f"{EVENING.name} was measured on {d['lower_vent']!r}, not {tag!r}")
        _EVENING[tag] = ([float(v) for v in d["vels"]],
                         {int(m): [float(x) for x in r] for m, r in d["add"].items()})  # fmt: skip
    return _EVENING[tag]


def lip_evening() -> tuple[list[float], dict[int, list[float]]] | None:
    """The evening measured on the lipped player (``LIP``'s "evening"); None before it is."""
    import json

    lip_table()  # its vent checked
    if LIP.exists():
        d = json.loads(LIP.read_text(encoding="utf-8")).get("evening")
        if d:
            return ([float(v) for v in d["vels"]],
                    {int(m): [float(x) for x in r] for m, r in d["add"].items()})  # fmt: skip
    return None


def evened_vel(midi: int, vel: float, even: float, lip: bool = False) -> float:
    """``vel`` evened ``even`` of the way: the velocity at which ``midi`` sounds at the level
    its neighbours' smooth line has at ``vel`` (linear between the table's velocities, its ends
    held), within [0, 1]. ``lip``: the note lipped (``Habits.lip``), the lipped player's evening
    where it is measured (``lip_evening``)."""
    if even == 0.0:
        return vel
    vels, add = (lip and lip_evening()) or evening()
    row = add.get(midi)
    if row is None:
        return vel
    return min(max(vel + even * float(np.interp(vel, vels, row)), 0.0), 1.0)


def evened(line: list[Note], keys: list[tuple[float, float]], h: Habits = PLAIN) -> list[Note]:
    """A written-out line with each note's velocities evened (``Habits.even``): its own, its
    shape's and a forte-piano's piano (as its own ``fp_piano``). The accents' sizes are over the
    evened velocity. A note not joined to the one before whose key is down for less than
    ``even_min_s`` after its beat is left as written."""
    out = []
    for n, (_on, off) in zip(line, keys, strict=True):
        even = h.of(n, "even")
        if even == 0.0 or (not _joined(n) and off - n.onset_s < h.of(n, "even_min_s")):
            out.append(n)
            continue
        own = n.own
        lip = h.of(n, "lip") > 0.0
        if n.has("fp"):
            piano = evened_vel(n.midi, h.of(n, "fp_piano"), even, lip)
            own = tuple((k, v) for k, v in own if k != "fp_piano") + (("fp_piano", piano),)
        shape = tuple((s, evened_vel(n.midi, v, even, lip)) for s, v in n.shape)
        out.append(replace(n, vel=evened_vel(n.midi, n.vel, even, lip), shape=shape, own=own))
    return out


_SETTLE: dict[str, dict[int, tuple[np.ndarray, np.ndarray]]] = {}


def settle_table() -> dict[int, tuple[np.ndarray, np.ndarray]]:
    """The soft end's table: per concert MIDI, its settled levels (dB re pp, ascending, from its
    floor up to 0 at pp) and the breath's shares of pp's at each (``SETTLE``, measured on the
    clarinet with today's lower vent; empty before it is measured)."""
    import json

    tag = cl.lower_vent_tag()
    if tag not in _SETTLE:
        out = {}
        if SETTLE.exists():
            d = json.loads(SETTLE.read_text(encoding="utf-8"))
            if d["lower_vent"] != tag:
                raise ValueError(f"{SETTLE.name} was measured on {d['lower_vent']!r}, not {tag!r}")
            for m, r in d["notes"].items():
                lv = np.asarray(r["level_db"], float)[::-1]
                out[int(m)] = (lv, np.asarray(r["share"], float)[::-1])
        _SETTLE[tag] = out
    return _SETTLE[tag]


def softened_vel(written: float, played: float, soft_db: float) -> float:
    """``played`` (the written velocity ``written`` evened) with the soft end stretched
    ``soft_db`` under the breath law's pp, linear in the written velocity to nothing at mf. Under
    0 is under the law's pp: the level there continues the law's slope (``settle_share``)."""
    if soft_db == 0.0:
        return played
    mf = loudness.CLARINET_MF_VEL
    k = soft_db * mf / -loudness.CLARINET_PP_DB
    return played - k * max(1.0 - written / mf, 0.0)


def settle_share(midi: int, vel: float, lip: bool = False) -> float:
    """The share of pp's breath at which ``midi`` settles at ``vel`` (under 0: under pp, the level
    falling the law's ``CLARINET_PP_DB`` per mf of velocity; capped at the note's floor); 1 at
    pp and over, or for a note the table lacks. ``lip``: the note lipped (``Habits.lip``), its
    lipped settle where it has one (``lip_settle_table``)."""
    if vel >= 0.0:
        return 1.0
    srow = lip_settle_table().get(midi) if lip else None
    row = settle_table().get(midi) if srow is None else srow[:2]
    if row is None:
        return 1.0
    target = -loudness.CLARINET_PP_DB / loudness.CLARINET_MF_VEL * vel
    return float(np.interp(target, row[0], row[1]))


def softened(
    written: list[Note], played: list[Note], keys: list[tuple[float, float]], h: Habits = PLAIN
) -> list[Note]:
    """The evened line (``played``; ``written`` before the evening) with the soft end stretched
    ``Habits.soft_db``: each velocity, its shape's and a forte-piano's piano. A note not joined to
    the one before whose key is down for less than ``settle_min_s`` after its beat stays at the
    law's pp or over."""
    out = []
    for w, n, (_on, off) in zip(written, played, keys, strict=True):
        soft = h.of(n, "soft_db")
        if soft == 0.0:
            out.append(n)
            continue
        short = not _joined(n) and off - n.onset_s < h.of(n, "settle_min_s")

        def sv(wv: float, pv: float, soft=soft, short=short) -> float:
            v = softened_vel(wv, pv, soft)
            return max(v, 0.0) if short else v

        own = n.own
        if n.has("fp"):
            piano = sv(h.of(w, "fp_piano"), h.of(n, "fp_piano"))
            own = tuple((k, v) for k, v in own if k != "fp_piano") + (("fp_piano", piano),)
        shape = tuple((s, sv(wv, pv)) for (_, wv), (s, pv) in zip(w.shape, n.shape, strict=True))
        out.append(replace(n, vel=sv(w.vel, n.vel), shape=shape, own=own))
    return out


_LIP: dict[str, tuple[np.ndarray, dict[int, np.ndarray]]] = {}
_LIP_SETTLE: dict[str, dict[int, tuple[np.ndarray, np.ndarray, np.ndarray]]] = {}


def lip_table() -> tuple[np.ndarray, dict[int, np.ndarray]]:
    """The practised lip: the played velocities it was measured at and, per concert MIDI, the
    lip's static pressure on the reed (Pa over the embouchure's) at each (``LIP``, measured on
    the clarinet with today's lower vent; empty before it is measured)."""
    import json

    tag = cl.lower_vent_tag()
    if tag not in _LIP:
        vels, out = np.zeros(0), {}
        if LIP.exists():
            d = json.loads(LIP.read_text(encoding="utf-8"))
            if d["lower_vent"] != tag:
                raise ValueError(f"{LIP.name} was measured on {d['lower_vent']!r}, not {tag!r}")
            vels = np.asarray(d["vels"], float)
            out = {int(m): np.asarray(r, float) for m, r in d["lip_pa"].items()}
        _LIP[tag] = (vels, out)
    return _LIP[tag]


def lip_settle_table() -> dict[int, tuple[np.ndarray, np.ndarray, np.ndarray]]:
    """The soft end with the lip (``LIP``'s "settle"): per concert MIDI of the notes the lip
    firms at pp, its settled levels (dB re its pp in tune, ascending, from its floor up to 0),
    the breath's shares of pp's and the lip (Pa) at each; empty before it is measured."""
    import json

    tag = cl.lower_vent_tag()
    if tag not in _LIP_SETTLE:
        out = {}
        if LIP.exists():
            d = json.loads(LIP.read_text(encoding="utf-8"))
            for m, r in d.get("settle", {}).items():
                out[int(m)] = tuple(
                    np.asarray(r[k], float) for k in ("level_db", "share", "lip_pa")
                )
        lip_table()  # its vent checked
        _LIP_SETTLE[tag] = out
    return _LIP_SETTLE[tag]


def lip_of(midi: int, vel: np.ndarray) -> np.ndarray:
    """The practised lip (Pa) of ``midi`` at the played velocities ``vel`` (linear between the
    table's, its ends held; 0 for a note the table lacks); under 0, for a note with a lipped
    settle (``lip_settle_table``), the lip at the settled level the velocity asks for."""
    vels, rows = lip_table()
    row = rows.get(midi)
    if row is None:
        return np.zeros(np.shape(vel))
    lip = np.interp(vel, vels, row)
    srow = lip_settle_table().get(midi)
    if srow is None:
        return lip
    target = -loudness.CLARINET_PP_DB / loudness.CLARINET_MF_VEL * np.asarray(vel, float)
    return np.where(np.asarray(vel) < 0.0, np.interp(target, srow[0], srow[2]), lip)


def _rc(x: np.ndarray) -> np.ndarray:
    return 0.5 - 0.5 * np.cos(np.pi * np.clip(x, 0.0, 1.0))


def settled(
    ctl: air.Controls, line: list[Note], keys: list[tuple[float, float]], h: Habits
) -> air.Controls:
    """The breath of each note played under the law's pp (``softened``) settled to its share of
    pp's (``settle_share``): a note started from silence holds pp's breath ``settle_hold_s``
    after its beat, then eases there over ``settle_s``; a joined note arrives there over the
    legato breath's time (``air.LEGATO_BREATH_S``) from the note before's, but a slur into the
    other register goes through the break at pp's breath, back to it over ``settle_s`` before
    the join and settled after as a start (arriving settled, written G4 -> F5 at pp stayed low on
    one seed of 20; with the rise before, 140 of 140 up and 80 of 80 down landed). Back
    to pp's breath over the tongue's delay from a later note's key. A note's depth follows its
    shape, or a forte-piano's piano. With no note under pp: ``ctl`` itself."""

    def depth(n: Note) -> float:
        return min([n.vel, *(v for _, v in n.shape), h.of(n, "fp_piano") if n.has("fp") else 0.0])

    if all(depth(n) >= 0.0 for n in line):
        return ctl
    size = ctl.mouth_pa.size
    gain = np.ones(size)
    g_end = 1.0
    for k, (n, (on, off)) in enumerate(zip(line, keys, strict=True)):
        a = n.onset_s if _joined(n) else on
        rise = False  # a slur out into the other register: back to pp's breath before it
        if k + 1 < len(line):
            nxt = line[k + 1]
            b = nxt.onset_s if _joined(nxt) else keys[k + 1][0]
            rise = _joined(nxt) and crossing(n.midi, nxt.midi) == "break"
        else:
            b = size / FS
        i0 = min(max(int(round(a * FS)), 0), size)
        i1 = min(max(int(round(b * FS)), i0), size)
        if i1 <= i0:
            continue
        ts = np.arange(i0, i1) / FS
        if n.shape:
            share, vel = (np.array(v, dtype=float) for v in zip(*n.shape, strict=True))
            t1 = max(off, n.onset_s + 0.02)
            v = np.interp(ts, n.onset_s + share * (t1 - n.onset_s), vel)
        else:
            v = np.full(ts.size, h.of(n, "fp_piano") if n.has("fp") else n.vel)
        lipped_ = h.of(n, "lip") > 0.0
        g = np.array([settle_share(n.midi, float(x), lipped_) for x in v])
        across = _joined(n) and k > 0 and crossing(line[k - 1].midi, n.midi) == "break"
        if _joined(n) and not across:
            seg = g_end + (g - g_end) * _rc((ts - n.onset_s) / air.LEGATO_BREATH_S)
        else:
            if across:  # through the break at pp's breath, then settled as a start
                base = g_end + (1.0 - g_end) * _rc((ts - a) / air.LEGATO_BREATH_S)
            else:
                base = g_end + (1.0 - g_end) * _rc((ts - a) / air.TONGUE_DELAY_S)
            t0 = n.onset_s + h.of(n, "settle_hold_s")
            seg = base + (g - 1.0) * _rc((ts - t0) / h.of(n, "settle_s"))
        if rise:
            pre = h.of(n, "settle_s")
            seg = seg + (1.0 - seg) * _rc((ts - (b - pre)) / pre)
        gain[i0:i1] = seg
        g_end = float(seg[-1])
    return replace(ctl, mouth_pa=ctl.mouth_pa * gain)


def lipped(
    ctl: air.Controls, line: list[Note], keys: list[tuple[float, float]], h: Habits
) -> air.Controls:
    """The lip on the reed (``Habits.lip``; ``air.Controls.lip_pa``): each note's practised lip
    (``lip_of``) along its played velocity (its shape's, a forte-piano's piano), reached as the
    settle reaches its breath: a note started by the tongue or the breath from the embouchure,
    ``lip_hold_s`` after its beat over ``lip_ease_s`` (back to the embouchure from the note
    before's over the tongue's delay from its key); a joined note over the legato breath's time
    from the note before's; a slur into the other register through the embouchure (back to it
    over ``lip_ease_s`` before the join, lipped after as a start). A tongued note whose key is
    down for less than ``lip_min_s`` stays at the embouchure. With no lip: ``ctl`` itself."""
    if all(h.of(n, "lip") == 0.0 for n in line):
        return ctl
    size = ctl.mouth_pa.size
    lip = np.zeros(size)
    l_end = 0.0
    for k, (n, (on, off)) in enumerate(zip(line, keys, strict=True)):
        a = n.onset_s if _joined(n) else on
        rise = False  # a slur out into the other register: back to the embouchure before it
        if k + 1 < len(line):
            nxt = line[k + 1]
            b = nxt.onset_s if _joined(nxt) else keys[k + 1][0]
            rise = _joined(nxt) and crossing(n.midi, nxt.midi) == "break"
        else:
            b = size / FS
        i0 = min(max(int(round(a * FS)), 0), size)
        i1 = min(max(int(round(b * FS)), i0), size)
        if i1 <= i0:
            continue
        ts = np.arange(i0, i1) / FS
        if n.shape:
            share, vel = (np.array(v, dtype=float) for v in zip(*n.shape, strict=True))
            t1 = max(off, n.onset_s + 0.02)
            v = np.interp(ts, n.onset_s + share * (t1 - n.onset_s), vel)
        else:
            v = np.full(ts.size, h.of(n, "fp_piano") if n.has("fp") else n.vel)
        target = h.of(n, "lip") * lip_of(n.midi, v)
        if not _joined(n) and off - n.onset_s < h.of(n, "lip_min_s"):
            target = np.zeros(ts.size)
        across = _joined(n) and k > 0 and crossing(line[k - 1].midi, n.midi) == "break"
        if _joined(n) and not across:
            seg = l_end + (target - l_end) * _rc((ts - n.onset_s) / air.LEGATO_BREATH_S)
        else:
            t_back = air.LEGATO_BREATH_S if across else air.TONGUE_DELAY_S
            base = l_end * (1.0 - _rc((ts - a) / t_back))
            t0 = n.onset_s + h.of(n, "lip_hold_s")
            seg = base + target * _rc((ts - t0) / h.of(n, "lip_ease_s"))
        if rise:
            pre = h.of(n, "lip_ease_s")
            seg = seg * (1.0 - _rc((ts - (b - pre)) / pre))
        lip[i0:i1] = seg
        l_end = float(seg[-1])
    return replace(ctl, lip_pa=lip)


def written_out(line: list[Note], h: Habits = PLAIN) -> list[Note]:
    out: list[Note] = []
    for note in sorted(line, key=lambda n: n.onset_s):
        out += trilled(note, h)
    return out


def _joined(note: Note) -> bool:
    """The note is joined to the one before: slurred or legato-tongued."""
    return note.slurred or note.has("leg")


def _breathed(note: Note) -> bool:
    return note.has("breath") and not _joined(note)


def _lead(note: Note, h: Habits) -> float:
    """How long before its beat a ``breath`` note's breath starts."""
    lead = h.of(note, "breath_lead_s")
    return breath_lead(note.midi, note.vel, h.of(note, "breath_rise_s")) if lead is None else lead


def nonleg_share(dur_s: float, h: Habits = PLAIN) -> float:
    """The share of its length a non legato note's key is held: the fitted gap, in time, and at
    least ``nonleg_min`` of the note."""
    return max(1.0 - (1.0 - h.nonleg) * h.nonleg_at_s / dur_s, h.nonleg_min)


def key_times(line: list[Note], h: Habits = PLAIN) -> list[tuple[float, float]]:
    """Per note of a written-out line, its key's press and release (the K. 622 script's
    ``events``): a joined note's key goes down on its beat, overlapping the note before; a
    tongued note's goes down ``air.TONGUE_DELAY_S`` early, so the tongue leaves on the beat; a
    ``breath`` note's goes down before the breath starts (its lead ahead of the beat)."""
    out: list[tuple[float, float]] = []
    last_off = 0.0
    for k, n in enumerate(line):
        nxt = line[k + 1] if k + 1 < len(line) else None
        if nxt is not None and _joined(nxt):
            off = nxt.onset_s + SLUR_OVERLAP_S
        else:
            if any(key == "length" for key, _ in n.own):
                share = dict(n.own)["length"]
            elif n.has("stmo"):
                share = min(h.of(n, "stmo_s") / n.dur_s, h.of(n, "stmo_max"))
            elif n.has("stacc"):
                share = h.of(n, "stacc")
            elif n.has("nonleg"):
                share = nonleg_share(n.dur_s, replace(h, nonleg=h.of(n, "nonleg")))
            elif n.has("ten"):
                gap = h.of(n, "ten_contact_s") - air.TONGUE_DELAY_S
                share = max(1.0 - gap / n.dur_s, 0.5)
            elif _joined(n) and nxt is not None:
                share = h.of(n, "slur_last")
            else:
                share = h.of(n, "detached")
            off = n.onset_s + share * n.dur_s
        if _joined(n):
            on = n.onset_s
        elif _breathed(n):
            on = max(n.onset_s - _lead(n, h) - BREATH_FINGERS_AHEAD_S, last_off + 1e-3)
        else:
            on = max(n.onset_s - air.TONGUE_DELAY_S, last_off + 1e-3)
        out.append((on, off))
        last_off = off
    return out


def events(line: list[Note], keys: list[tuple[float, float]]) -> list[air.Event]:
    """The keys of a written-out line. A note joined to one of the same pitch keeps its key
    down (the later note's press carries its velocity; one release ends both)."""
    ev: list[air.Event] = []
    for k, (n, (on, off)) in enumerate(zip(line, keys, strict=True)):
        nxt = line[k + 1] if k + 1 < len(line) else None
        ev.append(air.Event(on, n.midi, True, n.vel))
        if nxt is None or not (_joined(nxt) and nxt.midi == n.midi):
            ev.append(air.Event(off, n.midi, False))
    return ev


def seconds_of(line: list[Note], tail_s: float = 0.6) -> float:
    return max(n.onset_s + n.dur_s for n in line) + tail_s


# --- the gestures -------------------------------------------------------------------------------


def _window(n: int, t0_s: float, t1_s: float, edge_s: float) -> np.ndarray:
    """0 outside [t0, t1], 1 inside, raised-cosine edges ``edge_s`` long inside the span."""
    t = np.arange(n) / FS
    up = np.clip((t - t0_s) / max(edge_s, 1e-9), 0.0, 1.0)
    down = np.clip((t1_s - t) / max(edge_s, 1e-9), 0.0, 1.0)
    return (0.5 - 0.5 * np.cos(np.pi * up)) * (0.5 - 0.5 * np.cos(np.pi * down))


def shapes(line: list[Note], keys: list[tuple[float, float]], h: Habits) -> list[dy.Shaped]:
    """Each note's dynamic inside it: its ``shape``, or its accent."""
    out = []
    for n, (_on, off) in zip(line, keys, strict=True):
        t0, t1 = n.onset_s, max(off, n.onset_s + 0.02)
        if n.shape:
            share, vel = (np.array(v, dtype=float) for v in zip(*n.shape, strict=True))
            kt = t0 + share * (t1 - t0)
            out.append(dy.Shaped(t0, t1, n.midi, n.vel, kt, np.clip(vel, 0.0, 1.0)))
        elif n.has("fp"):
            out.append(dy.curve(t0, t1, n.midi, n.vel, fp=True, piano=h.of(n, "fp_piano")))
        elif n.has("sfz") or n.has("acc"):
            over = h.of(n, "sfz_vel" if n.has("sfz") else "acc_vel")
            top = min(n.vel + over, 1.0)
            c = dy.curve(t0, t1, n.midi, top, fp=True, piano=n.vel)
            # the note's controls were set at its own velocity: the accent is the curve over it
            out.append(dy.Shaped(t0, t1, n.midi, n.vel, c.knots_t, c.knots_v))
    return out


def _clarion(midi: int) -> bool:
    return midi + cl.WRITTEN_SHIFT >= cl.midi_of("B4")


def attacks(
    ctl: air.Controls, line: list[Note], keys: list[tuple[float, float]], h: Habits
) -> air.Controls:
    """The tongued attacks' overshoot with the player's sizes (``clarinet.attack_overshoot``'s
    shape), per note: every note not joined to the one before and not started by the breath."""
    t = np.arange(ctl.mouth_pa.size) / FS
    gain = np.ones_like(t)
    for n, (on, _off) in zip(line, keys, strict=True):
        if _joined(n) or _breathed(n):
            continue
        over = h.of(n, "clarion_attack_over") if _clarion(n.midi) else None
        over = h.of(n, "attack_over") if over is None else over
        over = cl.ATTACK_OVER if over is None else over
        hold = h.of(n, "attack_hold_s")
        fall = h.of(n, "attack_fall_s")
        hold = cl.ATTACK_HOLD_S if hold is None else hold
        fall = cl.ATTACK_FALL_S if fall is None else fall
        x = (t - (on + air.TONGUE_DELAY_S + hold)) / fall
        bump = np.where(
            t < on, 0.0, np.where(x < 0, 1.0, 0.5 + 0.5 * np.cos(np.pi * np.clip(x, 0, 1)))
        )
        gain *= 1 + over * bump
    return replace(ctl, mouth_pa=ctl.mouth_pa * gain)


def _own_attacks(line: list[Note], h: Habits) -> bool:
    names = ("attack_over", "clarion_attack_over", "attack_hold_s", "attack_fall_s")
    return any(getattr(h, k) is not None for k in names) or any(
        k in names for n in line for k, _ in n.own
    )


def tongue_dabs(ctl: air.Controls, line: list[Note], h: Habits) -> air.Controls:
    """The legato tongue: on each ``leg`` note the tongue leans on the reed ``leg_depth`` deep
    for ``leg_contact_s``, leaving on the beat."""
    tongue = ctl.tongue.copy()
    hit = False
    for n in line:
        if not n.has("leg"):
            continue
        hit = True
        t1 = n.onset_s
        t0 = t1 - h.of(n, "leg_contact_s")
        w = _window(tongue.size, t0, t1, air.TONGUE_MOVE_S)
        tongue = np.maximum(tongue, h.of(n, "leg_depth") * w)
    return replace(ctl, tongue=tongue) if hit else ctl


def flutter(
    ctl: air.Controls, line: list[Note], keys: list[tuple[float, float]], h: Habits
) -> air.Controls:
    """Flutter-tonguing: the mouth pressure swings ``flz_depth`` each way about the note's own
    at ``flz_hz``, through the note and its release (the tongue's roll interrupts the air; the
    reed is not touched)."""
    mouth = ctl.mouth_pa.copy()
    t = np.arange(mouth.size) / FS
    hit = False
    for n, (_on, off) in zip(line, keys, strict=True):
        if not n.has("flz"):
            continue
        hit = True
        w = _window(mouth.size, n.onset_s, off + 0.1, 0.03)
        swing = np.sin(2 * np.pi * h.of(n, "flz_hz") * (t - n.onset_s))
        mouth *= 1 - h.of(n, "flz_depth") * w * swing
    return replace(ctl, mouth_pa=mouth) if hit else ctl


def breath_starts(
    ctl: air.Controls, line: list[Note], keys: list[tuple[float, float]], h: Habits
) -> air.Controls:
    """A ``breath`` note starts without the tongue: the tongue is off the reed from the end of
    the sound before it, and the mouth pressure rises from nothing over ``breath_rise_s``,
    starting the note's lead ahead of its beat (``breath_lead``)."""
    mouth, tongue = ctl.mouth_pa.copy(), ctl.tongue.copy()
    n_s = mouth.size
    hit = False
    for k, n in enumerate(line):
        if not _breathed(n):
            continue
        hit = True
        rise = h.of(n, "breath_rise_s")
        prev_off = keys[k - 1][1] if k else 0.0
        a = max(n.onset_s - _lead(n, h), keys[k][0] + 0.005)
        ia, ib = int(round(a * FS)), min(int(round((a + rise) * FS)), n_s)
        i_prev = min(int(round((prev_off + 0.06) * FS)), ia) if k else 0
        tongue[i_prev:] = np.where(
            np.arange(i_prev, n_s) < int(round(keys[k][1] * FS)), 0.0, tongue[i_prev:]
        )
        mouth[i_prev:ia] = 0.0
        s = np.arange(1, ib - ia + 1) / max(ib - ia, 1)
        mouth[ia:ib] *= 0.5 - 0.5 * np.cos(np.pi * s)
    return replace(ctl, mouth_pa=mouth, tongue=tongue) if hit else ctl


_LEADS: dict[tuple, float] = {}


def breath_lead(midi: int, vel: float, rise_s: float, seeds: tuple[int, ...] = (1, 2, 3)) -> float:
    """How long a note started by the breath alone takes to reach half its level, from the
    breath's start: the note played from silence on ``seeds``, the median (cached in
    cache/woodwind/clarinet_player_leads.json per reed, vents and rise). A note that does not
    speak on every seed gets the rise time itself."""
    import json

    from scipy import ndimage

    tag = f"{cl.reed_tag()}|{cl.VENTS}|{cl.lower_vent_tag()}|{rise_s:.3f}"
    key = (tag, midi, round(vel, 2))
    if key in _LEADS:
        return _LEADS[key]
    path = cl.CACHE / "clarinet_player_leads.json"
    table = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    name = f"{tag}|{midi}|{round(vel, 2):.2f}"
    if name not in table:
        geo = cl.tune(verbose=False)
        a, hold = 0.2, 1.4
        got = []
        for seed in seeds:
            line = [
                Note(
                    midi,
                    a,
                    hold,
                    vel=vel,
                    art="breath",
                    own=(("breath_lead_s", 0.0), ("length", 1.0)),
                )
            ]
            # the written dynamic's note, not evened (the cached leads were measured so)
            out = cl.simulate(geo, controls(line, replace(UNEVEN, breath_rise_s=rise_s), seed).ctl)
            x = np.abs(np.asarray(out["radiated"], float))
            w = max(int(round(2 * FS / air.hz(midi))), int(0.002 * FS))
            env = ndimage.uniform_filter1d(ndimage.maximum_filter1d(x, w), w)
            seg = env[int(a * FS) : int((a + 1.1) * FS)]
            top = float(np.median(seg[2 * seg.size // 3 :]))
            idx = np.flatnonzero(seg >= 0.5 * top) if top > 0 else np.array([])
            if idx.size:
                got.append(idx[0] / FS)
        table[name] = round(float(np.median(got)), 4) if len(got) == len(seeds) else rise_s
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(table, indent=1), encoding="utf-8", newline="\n")
    _LEADS[key] = float(table[name])
    return _LEADS[key]


def crossing(a: int, b: int) -> str:
    """What a move of the fingers from ``a`` to ``b`` (concert) crosses: "break" (the register
    key moves), "vents" (both in the clarion, the register key's vent changes: written G5 up
    plays on the upper vent) or "" (neither)."""
    fa, fb = cl.fingering(a), cl.fingering(b)
    if fa is None or fb is None:
        return ""
    reg = cl.CI["Reg"]
    if fa[reg] != fb[reg]:
        return "break"
    upper = cl.midi_of("G5") - cl.WRITTEN_SHIFT
    if fa[reg] and (a < upper) != (b < upper):
        return "vents"
    return ""


def leap_down(a: int, b: int, semitones: int = 0) -> bool:
    """A move down across the break, ``semitones`` wide or wider."""
    return crossing(a, b) == "break" and a - b >= max(semitones, 1)


def _order(a: int, b: int, h: Habits) -> tuple[bool, dict[int, float]]:
    """How the fingers move in a slur from ``a`` to ``b``: whether they start together
    (``break_tight``), and each control's lead over the others (s; negative: later)."""
    kind = crossing(a, b)
    if not kind:
        return False, {}
    leads: dict[int, float] = {}
    up = b > a
    if kind == "break" and h.break_rule_s:
        # the register key the last control down going up, the first up going down
        leads[cl.CI["Reg"]] = -h.break_rule_s if up else h.break_rule_s
    if kind == "vents" and h.vent_hand_s:
        # the right hand (it switches the vent) lifts first going up, lands last going down
        lead = h.vent_hand_s if up else -h.vent_hand_s
        leads |= {cl.CI[c]: lead for c in cl.RH_DOWN}
    return h.break_tight, leads


def slurs(ev: list[air.Event]) -> list[tuple[float, int, int]]:
    """(time, from, to) of every move of the fingers while a note sounds (``air.perform``'s
    event logic: a key pressed while another is held, or released back to a held one)."""
    kw = cl.KEYWORK
    out: list[tuple[float, int, int]] = []
    held: list[int] = []
    for e in sorted(
        (e for e in ev if kw.fingering(e.midi) is not None), key=lambda e: (e.t_s, e.on)
    ):
        if e.on:
            if held and held[-1] != e.midi:
                out.append((e.t_s, held[-1], e.midi))
            held = [x for x in held if x != e.midi] + [e.midi]
        else:
            was = held[-1] if held else None
            held = [x for x in held if x != e.midi]
            if e.midi == was and held:
                out.append((e.t_s, e.midi, held[-1]))
    return out


def pressed_tracks(ev: list[air.Event], seconds: float, seed: int, h: Habits) -> np.ndarray:
    """``air.perform``'s controls (n x controls, 0 up .. 1 down), draw for draw, with the
    fingers ordered at each crossing slur as ``_order`` says. With nothing to order it is
    ``air.perform``'s own, sample for sample."""
    from tutti.core.common import rng

    kw = cl.KEYWORK
    n = int(round(seconds * FS))
    playable = [e for e in ev if kw.fingering(e.midi) is not None]
    first = next((e.midi for e in playable if e.on), None)
    rest = kw.fingering(first) if first else np.zeros(kw.n_controls)
    tracks = [air._Track(n, float(rest[k])) for k in range(kw.n_controls)]
    gen = rng(seed, kw.rng_name)
    bias = gen.uniform(0.0, air.FINGER_BIAS_S, kw.n_controls)
    target = np.asarray(rest, dtype=float).copy()
    held: list[int] = []

    def move_to(t: float, midi: int, came_from: int | None) -> None:
        nonlocal target
        tight, leads = (False, {}) if came_from is None else _order(came_from, midi, h)
        new = np.asarray(kw.fingering(midi), dtype=float)
        for k in np.flatnonzero(new != target):
            press = new[k] > 0
            late = 0.0 if tight else bias[k]
            delay = max(0.0, late + air.FINGER_JITTER_S * gen.standard_normal())
            base = air.FINGER_CLOSE_S if press else air.FINGER_OPEN_S
            dur = base * max(0.3, 1 + air.FINGER_SPEED_SPREAD * gen.standard_normal())
            t0 = t + delay - leads.get(int(k), 0.0)
            tracks[k].ramp(t0, dur, new[k], "press" if press else "release")
        target = new

    for e in sorted(playable, key=lambda e: (e.t_s, e.on)):
        if e.on:
            came_from = held[-1] if held and held[-1] != e.midi else None
            held = [x for x in held if x != e.midi] + [e.midi]
            move_to(e.t_s, e.midi, came_from)
        else:
            was = held[-1] if held else None
            held = [x for x in held if x != e.midi]
            if e.midi == was and held:
                move_to(e.t_s, held[-1], e.midi)
    return np.stack([tr.a for tr in tracks], axis=1)


def crossings(
    ctl: air.Controls, ev: list[air.Event], seconds: float, seed: int, h: Habits
) -> air.Controls:
    """``ctl`` (``clarinet.perform``'s for the keys ``ev`` and ``seed``) with every slur into
    another register played as ``h`` says: the fingers together and ordered (``_order``), and
    the breath pushed ``break_push`` over the note's through the join for ``break_push_s``
    (from 20 ms before the fingers move). With the crossing habits off: ``ctl`` itself."""
    from tutti.woodwind import fingers

    joins = [(t, a, b) for t, a, b in slurs(ev) if crossing(a, b)]
    if not joins:
        return ctl
    if h.break_tight or h.break_rule_s or h.vent_hand_s:
        hts = air.hole_heights(cl.KEYWORK, pressed_tracks(ev, seconds, seed, h))
        area = fingers.soft_landing(air.hole_area(hts, np.asarray(cl.HOLE_B)))
        ctl = replace(ctl, hole_area_m2=area, hole_h_m=hts)
    low = [t for t, a, b in joins if h.leap_dab and leap_down(a, b, h.leap_dab_semitones)]
    if low:
        tongue = ctl.tongue.copy()
        for t_join in low:
            t1 = t_join + h.leap_dab_after_s
            w = _window(tongue.size, t1 - h.leap_dab_s, t1, air.TONGUE_MOVE_S)
            tongue = np.maximum(tongue, h.leap_dab * w)
        ctl = replace(ctl, tongue=tongue)
    if h.break_push:
        mouth = ctl.mouth_pa.copy()
        t = np.arange(mouth.size) / FS
        for t_join, _a, _b in joins:
            t0 = t_join - 0.02
            x = np.clip((t - t0) / h.break_push_s, 0.0, 1.0)
            mouth *= 1 + h.break_push * np.where((t >= t0) & (x < 1), np.sin(np.pi * x) ** 2, 0.0)
        ctl = replace(ctl, mouth_pa=mouth)
    return ctl


# --- the player ---------------------------------------------------------------------------------


def controls(
    line: list[Note], habits: Habits | None = None, seed: int = 1, tail_s: float = 0.6
) -> Performance:
    """The engine's inputs for ``line`` (any order; concert MIDI), played with ``habits``
    (``PLAIN``). ``seed``: the take (the fingers' and the breath noise's draws,
    ``clarinet.perform``'s)."""
    h = habits or PLAIN
    for n in line:
        for m in n.marks():
            if m not in MARKS and trill_interval(replace(n, art=m)) is None:
                raise ValueError(f"unknown mark {m!r}")
    written = written_out(line, h)
    keys = key_times(written, h)  # a breath start's lead: the written dynamic's
    played = softened(written, evened(written, keys, h), keys, h)
    ev = events(played, keys)
    seconds = seconds_of(played, tail_s)
    tapers = [off for n, (_on, off) in zip(played, keys, strict=True) if n.has("taper")]
    soft = [keys[k][0] for k, n in enumerate(played) if _breathed(n)]
    rel = tapers or "tongue"
    if _own_attacks(played, h):
        ctl = cl.perform(ev, seconds, seed=seed, law="players", attack=False, releases=rel)
        ctl = attacks(ctl, played, keys, h)
    elif soft:  # no tongued attack's overshoot on a note the breath starts
        ctl = cl.perform(
            ev, seconds, seed=seed, law="players", attack=False, releases=tapers or "tongue"
        )
        hard = [t for t in cl.tongued_onsets(ev) if all(abs(t - s) > 1e-9 for s in soft)]
        ctl = cl.attack_overshoot(ctl, hard)
    else:
        ctl = cl.perform(ev, seconds, seed=seed, law="players", releases=tapers or "tongue")
    sh = shapes(played, keys, h)
    if sh:
        with cl.air_reed():
            ctl = dy.apply(ctl, sh, loudness.clarinet_players_gamma, None, air.LEGATO_BREATH_S)
    ctl = settled(ctl, played, keys, h)
    ctl = lipped(ctl, played, keys, h)
    ctl = tongue_dabs(ctl, played, h)
    ctl = flutter(ctl, played, keys, h)
    ctl = breath_starts(ctl, written, keys, h)
    ctl = crossings(ctl, ev, seconds, seed, h)
    return Performance(ctl, seconds, tuple(played), tuple(keys))
