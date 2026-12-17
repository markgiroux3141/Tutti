"""The harpist: a line of notes made into the finger's gestures on the harp's strings
(docs/strings/HARP_RUST_PLAN.md HR0-HR1; the rules' story: docs/strings/HARP_PLAYER_PLAN.md).

A note sounds at its finger's release, so each gesture starts its window before the note. The
rules (moved here from ``scripts/strings/harp_mozart_k299.py``, unchanged; provisional: model
knowledge, harp technique, unless said):

- **pitches to strings** by the tuning's pedal setting (``coupled.Tuning.with_pedals``) and the
  changes the score asks for (``coupled.PedalAt`` at its written time: a note at or after it is on
  the new setting); a pitch no string plays is an error;
- **a pedal change** goes at its written time, kept ``PEDAL_CLEAR_S`` clear of the fingers on its
  letter's strings: after the last release before it, before the first gesture after it (the
  played onsets drift); a letter needed at two notches inside one finger's window is an error;
- **a string played again while it rings is placed** (``finger.Gesture.place_s``): the finger
  set on it lets it die, as harpists place. The player places as late as the gap allows (the old
  note rings at least ``Habits.ring_min_frac`` of the gap) and only as long as the string needs
  to settle for a clean landing (``finger.settle_time``): the gentlest placing that settles it in
  time with the full pull, else the quick pull (``finger.QUICK``), else firmer (x2 at a time, up
  to the skin's whole loss); at least ``Habits.place_min_s``; the placed finger pulls from the
  string (its ``gap_m`` the landing's tolerance);
- **a repeat too fast for that**, from string ``Habits.flick_lowest`` up, is a soft flick through
  the ringing string (``finger.flick_gesture``, ``finger.SOFT_PAD``, at the pull's loudness);
  below it a handover: the next finger placed ``Habits.handover_ring_s`` after the last lets go;
  if no finger can, the ringing string stands for the note (``Plan.merged``).

**A player's drift** (HR1, the user's ask 2026-12-16: "drift to the dynamics, etc. that a real
human player would add"): no pluck is made the same twice. Each note's gesture is the rule with a
draw of a set degree (``Habits.drift``: 0 the rules exactly, ``EXACT``; 1 the measured amounts)
and the note's own values on top (``Note.own``). The amounts are real harpists'
(``scripts/strings/harp_drift_sources.py``, reports/strings/harp/drift/sources.json):

- the onsets, each early or late by ``Habits.onset_drift`` of its spacing (Chadefaux's thesis,
  Fig. 4.7: three harpists' chord durations off their mean, sd 3.1 %, so 2.2 % an onset), at
  most ``onset_drift_max_s``;
- the level: each note's own draw and a slow wander (the same chord's onset level in Fig. 4.7,
  sd 1.9 dB with the phrasing, split evenly between the two in variance), carried by the grip
  (the release's energy goes as about 20 log10 of the grip: a probe, HARP_RUST_PLAN.md);
- the gesture (``DRIFT``): the sticking phase, the finger's turn and the pull's direction, each
  harpist's own pluck-to-pluck spread in Chadefaux et al. 2012 (Tables II, IV, VI); the plucking
  position, half the < 1 % of the length between fingers there (provisional).

Every draw is a normal one cut at ``DRIFT_CUT_SD``, from its own stream named by the draw and
the note's written place (``rng(seed, 'harp player drift <name> <ms> <midi>')``), so an edit to
one note leaves the others' draws alone.
"""

from __future__ import annotations

import dataclasses
import math
from dataclasses import dataclass, replace

import numpy as np

from tutti.core.common import rng
from tutti.strings.harp import coupled as hc
from tutti.strings.harp import finger as hf

GRIP_MIN_N, GRIP_MAX_N = 1.3, 15.0
"""The grip a drawn level may take: Chadefaux et al. 2013 Tables III / V's 1.3-8.2 N measured,
2012's "up to 15 N"."""
SLIDE_PER_N = 0.133e-3
"""The slide grows with the grip (``finger.DYNAMICS``' mapping: 0.4 mm at 2 N plus this a
newton); a drawn grip moves the dynamic's slide by this."""
DRIFT_CUT_SD = 2.0
LEAD_S = 0.3  # silence before the first landing
PEDAL_CLEAR_S = 0.02
"""A pedal change's distance from a finger on its letter (s): after the last release, before the
next gesture's start. design: a margin, so a played onset's drift never puts the change inside a
finger's window (the engine refuses that) and a loud window ends a few samples before it."""
TAIL_S = 3.0  # after the last note

# A gesture made anew on every pluck: how its draw acts ("x": a factor, the sd of its log; "+":
# added, in the gesture's unit), the amount at ``Habits.drift`` 1 and the range it stays in.
DRIFT: dict[str, tuple[str, float, float, float]] = {
    # the sticking phase: Chadefaux et al. 2012 Table II, ten harpists' own spread, median 6.9 %
    "stick_s": ("x", 0.069, 0.02, 0.6),
    # the finger's turn: Table IV (the string's largest angular deviation), median 15.6 %
    "turn_deg": ("x", 0.156, 10.0, 90.0),
    # the pull's direction: Table VI (the release's polarization), median 4.0 deg
    "angle_deg": ("+", 4.0, 2.0, 60.0),
    # where the string is plucked (a fraction of its length): provisional, half of 2012's < 1 %
    "position": ("+", 0.005, 0.15, 0.5),
}


@dataclass(frozen=True)
class Habits:
    """The harpist's habits (seconds, dB)."""

    ring_min_frac: float = 0.5
    handover_ring_s: float = 0.015
    flick_lowest: int = 14
    """The lowest string a soft flick replays (too quick to damp); below it, placed. design:
    probed (scratch flick_scan.py: strings 00-14 flick within 0.3-2.1 dB and 2.3 ms at every
    arrival phase; from string 17 down, once the swing passes ~0.5 mm, 9-15 dB and 28 ms late;
    the user, 2026-12-06: "it can only be for higher notes")."""
    place_min_s: float = 0.02
    repluck: str = "place"  # "place" (the rules) or "flick" (every replay from flick_lowest up)
    drift: float = 1.0
    """The degree of the player's drift: 0 the rules exactly (``EXACT``), 1 the harpists'
    measured amounts. 1 by ear (the user, 2026-12-16, on K. 299 in the room at 0.5 and 1: "drift
    1 sounds better"; the trumpet's is 0.5, HARP_RUST_PLAN.md HR1)."""
    drift_sd: tuple[tuple[str, float], ...] = ()  # a gesture's own amount in place of DRIFT's
    onset_drift: float = 0.022
    onset_drift_max_s: float = 0.030  # the trumpet's bound (design)
    level_drift_db: float = 1.35
    level_slow_db: float = 1.35
    slow_drift_s: float = 4.0
    """The slow wander's span: about two bars of an Allegro (design)."""


EXACT = Habits(drift=0.0)


@dataclass(frozen=True)
class Note:
    """A written note: its onset (s), its pitch (MIDI), the hand, its dynamic (``finger.DYNAMICS``)
    and a level re it (dB, the written shading); ``own``: its own values for any of ``DRIFT``'s
    gestures or ``level_db`` / ``onset_s`` (the player's drift then leaves them alone)."""

    t_s: float
    midi: int
    hand: str = ""
    dyn: str = "mf"
    level_db: float = 0.0
    own: tuple[tuple[str, float], ...] = ()


@dataclass
class Plan:
    """What the player does: the engine's events, a record per played note, the notes merged into
    a ringing string, and the take's length."""

    events: list
    notes: list
    merged: list
    seconds: float
    lead_s: float
    pedals: list = dataclasses.field(default_factory=list)  # a record per pedal change


def _draw(seed: int, name: str, note: Note) -> float:
    z = rng(seed, f"harp player drift {name} {round(note.t_s * 1e3)} {note.midi}").standard_normal()
    return float(np.clip(z, -DRIFT_CUT_SD, DRIFT_CUT_SD))


def _slow(seed: int, name: str, notes: list[Note], span_s: float) -> np.ndarray:
    """A slow wander of unit variance at the notes' onsets: each note's own white draw smoothed by
    a Gaussian of ``span_s`` (the trumpet's ``_slow``)."""
    t = np.array([n.t_s for n in notes])
    raw = np.array([_draw(seed, name, n) for n in notes])
    kern = np.exp(-0.5 * ((t[:, None] - t[None, :]) / span_s) ** 2)
    return (kern @ raw) / np.sqrt(np.sum(kern**2, axis=1))


def timed(notes: list[Note], h: Habits, seed: int) -> list[Note]:
    """The notes as the player times them: each onset moved by its draw, sd ``onset_drift`` of its
    spacing (the nearest other onset, before or after) and at most ``onset_drift_max_s``."""
    if not (h.drift and h.onset_drift) or not notes:
        return notes
    ons = sorted({n.t_s for n in notes})
    out = []
    for n in notes:
        own = dict(n.own)
        if "onset_s" in own:
            out.append(replace(n, t_s=own["onset_s"]))
            continue
        i = ons.index(n.t_s)
        near = [ons[j + 1] - ons[j] for j in (i - 1, i) if 0 <= j < len(ons) - 1]
        spacing = min(near) if near else 0.0
        sd = min(h.onset_drift * spacing, h.onset_drift_max_s)
        out.append(replace(n, t_s=n.t_s + h.drift * sd * _draw(seed, "onset", n)))
    return out


def levels(notes: list[Note], h: Habits, seed: int) -> list[float]:
    """Each note's level re its dynamic (dB): the written shading, its draw and the slow wander."""
    lv = [n.level_db for n in notes]
    if h.drift and (h.level_drift_db or h.level_slow_db):
        slow = _slow(seed, "level slow", notes, h.slow_drift_s)
        lv = [
            x + h.drift * (h.level_drift_db * _draw(seed, "level", n) + h.level_slow_db * s)
            for x, n, s in zip(lv, notes, slow, strict=True)
        ]
    return [dict(n.own).get("level_db", x) for x, n in zip(lv, notes, strict=True)]


def shaped(g: hf.Gesture, label: str, level_db: float, factors: dict) -> hf.Gesture:
    """Gesture ``g`` at ``level_db`` re its own level, with the drift's values (``factors``: the
    gesture's name -> its value, from ``drifted``). The level moves the grip (and the slide with
    it); a flick's speed instead."""
    out = g
    if level_db:
        r = 10.0 ** (level_db / 20.0)
        if g.flick:
            out = replace(out, land_speed_m_s=g.land_speed_m_s * r)
        else:
            grip = float(np.clip(g.grip_n * r, GRIP_MIN_N, GRIP_MAX_N))
            out = replace(out, grip_n=grip, slide_m=g.slide_m + SLIDE_PER_N * (grip - g.grip_n))
    for name, (how, val) in factors.items():
        base = getattr(g, name)
        if name == "position" and base is None:
            base = hf.plucking_position(label)
        _, _, lo, hi = DRIFT[name]
        out = replace(
            out, **{name: float(np.clip(base * val if how == "x" else base + val, lo, hi))}
        )
    return out


def drifted(note: Note, h: Habits, seed: int) -> dict:
    """The note's drawn gestures: name -> (how, the factor or the offset). Its own values are set
    after (``_own``)."""
    if not h.drift:
        return {}
    sd_of = dict(h.drift_sd)
    out = {}
    for name, (how, sd, _, _) in DRIFT.items():
        a = h.drift * sd_of.get(name, sd) * _draw(seed, name, note)
        out[name] = (how, math.exp(a) if how == "x" else a)
    return out


def _own(g: hf.Gesture, note: Note) -> hf.Gesture:
    own = {k: v for k, v in note.own if k in DRIFT}
    return replace(g, **own) if own else g


def plan_repeat(
    m, gap_s: float, prev: hf.Window, gestures: list, window, h: Habits, tol_m: float
) -> tuple | None:
    """The placing for a string played again ``gap_s`` after its last release (``prev``: that
    release, from rest): (the gesture with its placing, the tier), or None. ``gestures``: the full
    and the quick pull; ``window``: a gesture's window from rest (s)."""
    lam = -m.sigma + 1j * m.omega_d
    z0 = prev.q - 1j * (prev.v + m.sigma * prev.q) / m.omega_d
    firms, f = [], 1.0
    while True:
        firms.append(f)
        if f >= hf.max_firm(m):
            break
        f = min(2.0 * f, hf.max_firm(m))
    for tier, ring_min in (("ring", h.ring_min_frac * gap_s), ("handover", h.handover_ring_s)):
        z = z0 * np.exp(lam * ring_min)  # the earliest the placing may start
        q, v = z.real, (lam * z).real
        for firm in firms:
            for gest in gestures:
                avail = gap_s - ring_min - window(gest)
                if avail < h.place_min_s:
                    continue
                gf = dataclasses.replace(gest, place_firm=firm)
                t_set = hf.settle_time(m, q, v, gf, max_s=avail, tol_m=tol_m)
                if t_set is not None:
                    return dataclasses.replace(gf, place_s=max(t_set, h.place_min_s)), tier
    return None


class _Strings:
    """The strings' modes and the gestures' windows from rest, built once."""

    def __init__(self, tuning: hc.Tuning, fs: float):
        self.tuning, self.fs = tuning, fs
        self.modes: dict = {}
        self.windows: dict = {}
        self.quick: dict = {}
        self.flicks: dict = {}
        self.soft = dataclasses.replace(hf.Pad(), **hf.SOFT_PAD)

    def m(self, lab: str):
        if lab not in self.modes:
            self.modes[lab] = hc._string_modes(self.tuning, lab)
        return self.modes[lab]

    def pad(self, g: hf.Gesture) -> hf.Pad:
        return self.soft if g.flick else hf.Pad()

    def solo(self, lab: str, g: hf.Gesture) -> hf.Window:
        if (lab, g) not in self.windows:
            self.windows[lab, g] = hf.play(self.m(lab), g, self.pad(g), fs_out=self.fs)
        return self.windows[lab, g]

    def window(self, lab: str, g: hf.Gesture) -> float:
        return self.solo(lab, g).seconds

    def quick_of(self, lab: str, g: hf.Gesture) -> hf.Gesture:
        if (lab, g) not in self.quick:
            self.quick[lab, g] = hf.quick_gesture(self.m(lab), g)
        return self.quick[lab, g]

    def flick_of(self, lab: str, g: hf.Gesture) -> hf.Gesture:
        if (lab, g) not in self.flicks:
            self.flicks[lab, g] = hf.flick_gesture(self.m(lab), g, self.soft)
        return self.flicks[lab, g]


def plan(
    notes: list[Note],
    tuning: hc.Tuning,
    habits: Habits | None = None,
    seed: int = 1,
    fs: float = 48_000.0,
    pedals: tuple = (),
) -> Plan:
    """The player's gestures for ``notes`` on the harp tuned ``tuning`` (its pedals set at the
    start), with the pedal changes ``pedals`` (``coupled.PedalAt``, at the notes' written times)."""
    h = habits or Habits()
    changes = sorted(pedals, key=lambda x: x.t_s)

    def tuning_at(t_s: float) -> hc.Tuning:
        tu = tuning
        for x in changes:
            if x.t_s <= t_s:
                tu = tu.with_pedal(x.letter, x.notch)
        return tu

    by_pitch: dict = {}

    def pitches(tu: hc.Tuning) -> dict:
        if tu not in by_pitch:
            by_pitch[tu] = {tu.midi(lab): lab for lab in hc.labels()}
        return by_pitch[tu]

    missing = sorted({n.midi for n in notes if n.midi not in pitches(tuning_at(n.t_s))})
    if missing:
        raise ValueError(f"no string plays MIDI {missing} in the pedal setting of its time")
    written = sorted(notes, key=lambda n: (n.t_s, n.midi, n.hand))
    lv = dict(zip(written, levels(written, h, seed), strict=True))
    played = sorted(
        zip(timed(written, h, seed), written, strict=True), key=lambda x: (x[0].t_s, x[0].midi)
    )
    strings: dict = {}
    chosen, records, merged = [], [], []
    last: dict = {}  # string -> (its previous note's time, gesture)
    for n, w in played:
        tu = tuning_at(w.t_s)
        st = strings.setdefault(tu, _Strings(tu, fs))
        lab = pitches(tu)[n.midi]
        t = n.t_s
        base = hf.DYNAMICS[n.dyn]
        fac = drifted(w, h, seed)

        def made(g: hf.Gesture, lab=lab, w=w, fac=fac) -> hf.Gesture:
            return _own(shaped(g, lab, lv[w], fac), w)

        g = made(base)
        tier, ring = "", None
        if lab in last and h.repluck == "flick" and int(lab) <= h.flick_lowest:
            g, tier = made(st.flick_of(lab, base)), "flick"
            ring = t - last[lab][0] - st.window(lab, g)
        elif lab in last:
            t_prev, g_prev = last[lab]
            gap = t - t_prev
            prev = st.solo(lab, dataclasses.replace(g_prev, place_s=0.0))
            # a placed finger pulls from the string: its approach was the placing
            tol = max(hf.LAND_TOL_M, hf.LAND_TOL_FRAC * st.solo(lab, g).release["displacement_m"])
            placed = [dataclasses.replace(x, gap_m=tol) for x in (g, made(st.quick_of(lab, base)))]
            got = plan_repeat(
                st.m(lab), gap, prev, placed, lambda x, lab=lab, st=st: st.window(lab, x), h, tol
            )
            if (got is None or got[1] == "handover") and int(lab) <= h.flick_lowest:
                # too quick to damp, high enough to flick: a soft flick through the ringing string
                got = (made(st.flick_of(lab, base)), "flick")
            if got is None:  # no finger could: the ringing string stands for the note
                merged.append(
                    {
                        "t_s": round(t, 4),
                        "midi": n.midi,
                        "string": lab,
                        "gap_ms": round(gap * 1e3, 1),
                    }
                )
                continue
            g, tier = got
            ring = gap - st.window(lab, g)
        last[lab] = (t, g)
        chosen.append((t, lab, g, st, w.t_s))
        records.append(
            {
                "t_s": round(t, 4),
                "written_s": round(w.t_s, 4),
                "midi": n.midi,
                "string": lab,
                "hand": n.hand,
                "level_db": round(lv[w], 2),
                "place_ms": round(g.place_s * 1e3, 1),
                "place_firm": round(g.place_firm, 2),
                "ring_ms": round(ring * 1e3, 1) if ring is not None else None,
                "tier": tier,
                "stick_ms": round(g.stick_s * 1e3),
                "grip_n": round(g.grip_n, 2),
                "turn_deg": round(g.turn_deg, 1),
                "angle_deg": round(g.angle_deg, 1),
                "position": None if g.position is None else round(g.position, 4),
                "flick_m_s": round(g.land_speed_m_s, 3) if g.flick else None,
            }
        )
    if not chosen:
        return Plan([], [], merged, 0.0, 0.0)
    lead = LEAD_S + max(st.window(lab, g) for _, lab, g, st, _ in chosen)
    events = [
        hc.FingerAt(lead + t - st.window(lab, g), lab, g, st.pad(g)) for t, lab, g, st, _ in chosen
    ]
    moved = []
    for x in changes:
        on = [c for c in chosen if hc.letter(c[1]) == x.letter]
        lo = max((t for t, _, _, _, wt in on if wt < x.t_s), default=-math.inf) + PEDAL_CLEAR_S
        hi = (
            min(
                (t - st.window(lab, g) for t, lab, g, st, wt in on if wt >= x.t_s),
                default=math.inf,
            )
            - PEDAL_CLEAR_S
        )
        if lo > hi:
            raise ValueError(
                f"pedal {x.letter} to {x.notch} at {x.t_s} s: its letter's fingers leave it no time"
                f" ({lo - PEDAL_CLEAR_S:.3f} s to {hi + PEDAL_CLEAR_S:.3f} s)"
            )
        t_p = max(min(max(x.t_s, lo), hi), -lead)
        events.append(hc.PedalAt(lead + t_p, x.letter, x.notch))
        moved.append(
            {
                "t_s": round(lead + t_p, 4),
                "written_s": round(x.t_s, 4),
                "letter": x.letter,
                "notch": x.notch,
            }
        )
    for x in records:
        x["t_s"] = round(x["t_s"] + lead, 4)
    seconds = max(x["t_s"] for x in records) + TAIL_S
    return Plan(events, records, merged, seconds, lead, moved)
