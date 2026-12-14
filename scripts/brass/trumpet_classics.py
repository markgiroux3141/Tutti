r"""Real phrases with written dynamics on the trumpet (docs/brass/TRUMPET_PLAN.md "Real phrases,
soft and loud"; the user, 2026-12-13: "render a few real classical phrases that use soft dynamics,
and one that uses very loud dynamics").

The parts are Mutopia's public-domain LilyPond sources (``data/scores/trumpet/*.ly``, each file
the source as it is, with its header's attribution), read by the small reader here:
relative pitches (Dutch or Catalan names), lengths, ties (the sources also write them as a slur
between two notes of one pitch), slurs, the marks ``-.`` ``->`` ``--``, the written dynamics and
hairpins. ``check`` compares the reading with the source's own MIDI file.

What the reading does with the dynamics: a mark is the level from its note on
(``trumpet_lab.DYNAMICS``); a hairpin runs from its note to the note with ``\!`` (or the next
mark), to the mark written at its end, else one dynamic step (design); the level between is
even in velocity. A note under a hairpin carries it as its shape. The time is straight at the
tempo given; the player's habits do the rest (``trumpet_player.LYRICAL`` on the lyrical ones).

``line_of(ex, feel)`` with ``feel`` over 0 phrases the excerpt as a player would
(``tutti.performance.rules.interpret`` with ``style_of``: breaths at the score's boundaries,
taken from the note before, the tempo eased toward each phrase's end and the excerpt's last
notes, a slow tempo wander, a small arch of the level over a phrase); ``render --drift X
--feel Y`` plays it with the player's drift at X (default: the player's own,
``trumpet_player.Habits.drift``) and the phrasing at Y (default ``FEEL``). Both 0: the exact
take. docs/brass/TRUMPET_PLAN.md "A player's drift"; the listening set was
scripts/brass/trumpet_drift.py's.

    check    the reading against the sources' MIDI files (cache/scores/sources/trumpet/, fetched
             from Mutopia by hand: see EXCERPTS' urls)
    render   each excerpt at the listening point (trumpet_lab.RAD), -20 LUFS, dry and with the plate
    table    each rendered note: its level, pitch, steadiness

    uv run python scripts/brass/trumpet_classics.py render [--only ave_maria_opening ...]

-> reports/brass/trumpet/classics/ (<excerpt>.wav, _plate.wav, .png, classics.json).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tutti.brass import trumpet as tr  # noqa: E402
from tutti.brass import trumpet_lab as lab  # noqa: E402
from tutti.brass import trumpet_player as tp  # noqa: E402
from tutti.brass import trumpet_tension as tension  # noqa: E402
from tutti.brass.brass import FS_SIM  # noqa: E402
from tutti.performance import rules  # noqa: E402
from tutti.performance.score import Note  # noqa: E402

SCORES = ROOT / "data" / "scores" / "trumpet"
MIDIS = ROOT / "cache" / "scores" / "sources" / "trumpet"
OUT = ROOT / "reports" / "brass" / "trumpet" / "classics"
HEAD_S = 0.3
TAIL_S = 0.7
LADDER = ("ppp", "pp", "p", "mp", "mf", "f", "ff", "fff")
# A breath where the score gives no rest: the gap it leaves before the next note, taken from
# the note before (URMP's trumpeters, playing to a guide, add 0.03-0.11 s for a breath and
# leave gaps of 0.14-0.41 s, medians over three pieces: reports/brass/trumpet_pieces/), and at
# most this share of that note.
BREATH_GAP_S = 0.25
BREATH_SHARE = 0.4
MUTOPIA = "https://www.mutopiaproject.org/ftp/"


@dataclass(frozen=True)
class Excerpt:
    """A span of a source's trumpet part. ``bars``: first and last bar (1 = the part's first
    bar; ``last_q``: only this many quarters of the last bar). ``shift``: semitones from the
    part as written to the sound. ``level``: the dynamic where the source writes none."""

    file: str
    url: str
    what: str
    var: str  # the music's variable, or "" for the first \relative block
    lang: str  # the note names: "nederlands" | "catalan"
    time: tuple[int, int]
    bpm: float
    tempo_source: str
    bars: tuple[int, int]
    shift: int
    shift_source: str
    habits: str  # "lyrical" | "plain"
    level: str = "mf"
    last_q: float | None = None


EXCERPTS = {
    # Soft: pp with a swell on each long note, to p.
    "ave_maria_opening": Excerpt(
        "gounod_ave_maria.ly",
        MUTOPIA + "GounodC/AveMaria/AveMaria.ly",
        "Gounod, Ave Maria (Meditation on Bach's first prelude), bars 5-15: pp, the swells, p",
        "",
        "nederlands",
        (4, 4),
        100.0,
        "the source's MIDI tempo (Moderato)",
        (5, 15),
        -2,
        "transcribed for trumpet in F major: read on the Bb trumpet, sounding Eb major",
        "lyrical",
        last_q=2.0,
    ),
    # Loud inside a soft piece: pp, the long crescendo to the ff top, the fall back to p.
    "ave_maria_climax": Excerpt(
        "gounod_ave_maria.ly",
        MUTOPIA + "GounodC/AveMaria/AveMaria.ly",
        "Gounod, Ave Maria, bars 29-40: pp, crescendo to ff on the top note, diminuendo to p",
        "",
        "nederlands",
        (4, 4),
        100.0,
        "the source's MIDI tempo (Moderato)",
        (29, 40),
        -2,
        "transcribed for trumpet in F major: read on the Bb trumpet, sounding Eb major",
        "lyrical",
    ),
    # Soft and lyrical: mf espressivo with hairpins, p, a bar of f.
    "bist_du_bei_mir": Excerpt(
        "bach_bist_du_bei_mir.ly",
        MUTOPIA + "BachJS/BWV508/BistDuBeiMir/BistDuBeiMir.ly",
        "Bach (Stoelzel), Bist du bei mir BWV 508, bars 1-9: mf espressivo e legato, p, f",
        "",
        "nederlands",
        (3, 4),
        108.0,
        "the source's MIDI tempo (Moderato)",
        (1, 9),
        -2,
        "a trumpet transcription in C major: read on the Bb trumpet, sounding Bb major",
        "lyrical",
    ),
    # Soft and light: the cornet solo, p grazioso, staccato sixteenths and accents.
    "danse_napolitaine": Excerpt(
        "tchaikovsky_danse_napolitaine.ly",
        MUTOPIA + "TchaikovskyPI/dansenapolitaine/dansenapolitaine.ly",
        "Tchaikovsky, Swan Lake, Danse napolitaine (the cornet solo), bars 2-11: p grazioso",
        "trompette",
        "catalan",
        (2, 4),
        92.0,
        "provisional: model knowledge (Comodo; the solo is usually taken near 88-96)",
        (2, 11),
        0,
        "the arrangement's trumpet in Eb major with its piano: at pitch (the ballet's key)",
        "plain",
        level="p",
    ),
    # Very loud: the trumpets' tune of the Fireworks' rejoicing.
    "la_rejouissance": Excerpt(
        "handel_la_rejouissance.ly",
        MUTOPIA + "HandelGF/BWV351/LaRej/LaRej.ly",
        "Handel, Music for the Royal Fireworks, La Rejouissance, bars 1-9 (the first strain): ff",
        "trompette",
        "nederlands",
        (4, 4),
        100.0,
        "the source's tempo",
        (1, 9),
        -4,
        "the source's own transpositions (the part to C for the Bb trumpet, the organ to Bb"
        " major): sounding Bb major",
        "plain",
        level="ff",
    ),
}
# La Rejouissance has no dynamics (1749); ff is ours: the piece was written for a hundred winds
# outdoors, and the user asked for one very loud phrase.

# --- the reader -----------------------------------------------------------------------------

STEP_SEMI = (0, 2, 4, 5, 7, 9, 11)
NAMES = {
    "nederlands": ({"c": 0, "d": 1, "e": 2, "f": 3, "g": 4, "a": 5, "b": 6},
                   {"": 0, "is": 1, "es": -1, "s": -1, "isis": 2, "eses": -2},
                   r"[a-g]", r"isis|eses|is|es|s"),
    "catalan": ({"do": 0, "re": 1, "mi": 2, "fa": 3, "sol": 4, "la": 5, "si": 6},
                {"": 0, "d": 1, "s": 1, "b": -1, "dd": 2, "ss": 2, "bb": -2},
                r"do|re|mi|fa|sol|la|si", r"bb|b|dd|d|ss|s"),
}  # fmt: skip


@dataclass
class Ev:
    """A note of the part: its onset and length in quarters, the written pitch (MIDI)."""

    onset: Fraction
    beats: Fraction
    midi: int
    slurred: bool = False
    marks: set = field(default_factory=set)


@dataclass
class Part:
    notes: list[Ev]
    dynamics: list[tuple[Fraction, str]]  # (time, mark)
    hairpins: list[tuple[Fraction, Fraction, int]]  # (from, to, +1 crescendo | -1)


def music_of(text: str, var: str) -> tuple[str, str]:
    """The braces' content of ``var = \\relative x { ... }`` (or the first ``\\relative``) and
    the pitch it is relative to."""
    text = re.sub(r"%.*", "", text)
    head = (re.escape(var) + r"\s*=\s*" if var else "") + r"\\relative\s+([a-z]+[',]*)\s*\{"
    m = re.search(head, text)
    if not m:
        raise ValueError(f"no \\relative block for {var!r}")
    depth, i = 1, m.end()
    while depth:
        depth += {"{": 1, "}": -1}.get(text[i], 0)
        i += 1
    return text[m.end() : i - 1], m.group(1)


def clean(body: str) -> str:
    """Layout commands dropped; a markup's ``\\dynamic x`` kept as ``\\x``."""

    def markup(m: re.Match) -> str:
        dyn = re.search(r"\\dynamic\s+([a-z]+)", m.group(0))
        return f" \\{dyn.group(1)} " if dyn else " "

    body = re.sub(r"[\^_-]?\\markup\s*\{(?:[^{}]|\{[^{}]*\})*\}", markup, body)
    for pat in (
        r"\\once\s+", r"\\override\s+\S+\s+#'\S+\s*=\s*#\S+", r"\\set\s+\S+\s*=\s*#*\S+",
        r"\\mark\s+\\default", r"\\bar\s+\"[^\"]*\"", r"\\clef\s+\w+", r"\\key\s+\w+\s+\\\w+",
        r"\\time\s+\d+/\d+", r"\\break",
    ):  # fmt: skip
        body = re.sub(pat, " ", body)
    return body


def pitch_of(steps: dict, alters: dict, token: str, acc: str, octs: str, prev: tuple[int, int]):
    """LilyPond's relative rule: the note within a fourth of the one before by letter, then
    the octave marks. Returns ((step, octave), midi)."""
    step = steps[token]
    octave = prev[1]
    if step - prev[0] > 3:
        octave -= 1
    elif step - prev[0] < -3:
        octave += 1
    octave += octs.count("'") - octs.count(",")
    return (step, octave), 12 * (octave + 1) + STEP_SEMI[step] + alters[acc or ""]


def read_part(text: str, var: str, lang: str) -> Part:
    steps, alters, name_re, acc_re = NAMES[lang]
    body, rel = music_of(text, var)
    body = clean(body)
    m = re.fullmatch(rf"({name_re})({acc_re})?([',]*)", rel)
    prev = (steps[m.group(1)], 3 + m.group(3).count("'") - m.group(3).count(","))
    token = re.compile(
        rf"(?P<mrest>R(?P<md>\d+)(?P<mdots>\.*)(?:\*(?P<mn>\d+))?)"
        rf"|(?P<note>{name_re})(?P<acc>{acc_re})?(?P<oct>[',]*)[!?]?(?P<nd>\d+)?(?P<ndots>\.*)"
        rf"|(?P<rest>r)(?P<rd>\d+)?(?P<rdots>\.*)"
        r"|(?P<post>~|\\\(|\\\)|\(|\)|\[|\]|-\.|->|--|\\[a-zA-Z]+|\\<|\\>|\\!)"
        r"|(?P<skip>[|\^_\s-])"
    )
    notes: list[Ev] = []
    dynamics: list[tuple[Fraction, str]] = []
    hair: list[list] = []
    t = Fraction(0)
    last_t = Fraction(0)  # the onset of the last note or rest (what a mark attaches to)
    dur = Fraction(1)
    slur_open = False
    tie = False
    last_note: Ev | None = None  # the note a rest hasn't yet separated from the next
    pos = 0

    def length(d: str | None, dots: str) -> Fraction:
        nonlocal dur
        if d:
            dur = Fraction(4, int(d)) * (2 - Fraction(1, 2 ** len(dots)))
        return dur

    while pos < len(body):
        m = token.match(body, pos)
        if not m:
            raise ValueError(f"cannot read {body[pos : pos + 30]!r}")
        pos = m.end()
        if m.group("skip"):
            continue
        if m.group("mrest"):
            t += length(m.group("md"), m.group("mdots")) * int(m.group("mn") or 1)
            last_t, last_note, tie = t, None, False
        elif m.group("rest"):
            last_t = t
            t += length(m.group("rd"), m.group("rdots"))
            last_note, tie = None, False
        elif m.group("note"):
            prev, midi = pitch_of(steps, alters, m.group("note"), m.group("acc"), m.group("oct"),
                                  prev)  # fmt: skip
            beats = length(m.group("nd"), m.group("ndots"))
            last_t = t
            same = last_note is not None and last_note.midi == midi
            if same and (tie or slur_open):  # a tie, or the sources' slur between one pitch
                last_note.beats += beats
            else:
                last_note = Ev(t, beats, midi, slurred=slur_open)
                notes.append(last_note)
            tie = False
            t += beats
        else:
            p = m.group("post")
            if p == "~":
                tie = True
            elif p == "(":
                slur_open = True
            elif p == ")":
                slur_open = False
            elif p in ("-.", "->", "--") and last_note is not None:
                # a mark on a tied-on note belongs to the whole note
                last_note.marks.add({"-.": "stacc", "->": "acc", "--": "ten"}[p])
            elif p in ("\\<", "\\>"):
                if hair and hair[-1][1] is None:
                    hair[-1][1] = last_t
                hair.append([last_t, None, 1 if p == "\\<" else -1])
            elif p == "\\!":
                if hair and hair[-1][1] is None:
                    hair[-1][1] = last_t
            elif p[1:] in LADDER:
                dynamics.append((last_t, p[1:]))
                if hair and hair[-1][1] is None:
                    hair[-1][1] = last_t
            elif p in ("\\trill", "\\fermata"):
                if last_note is not None:
                    last_note.marks.add(p[1:])
            elif p in ("\\(", "\\)", "[", "]"):
                pass  # phrasing slurs and beams
            else:
                raise ValueError(f"unknown command {p}")
    hairpins = [(a, b if b is not None else t, s) for a, b, s in hair]
    return Part(notes, dynamics, hairpins)


def level_track(part: Part, first: str) -> list[tuple[Fraction, float]]:
    """The written level as (time, velocity) knots, linear between: each mark from its note
    on, each hairpin to the mark at its end or one dynamic step."""
    marks = dict(part.dynamics)
    events = sorted({a for a, _ in part.dynamics} | {a for a, _, _ in part.hairpins})
    ends = {a: (b, s) for a, b, s in part.hairpins}
    cur = lab.DYNAMICS[first]
    knots: list[tuple[Fraction, float]] = [(Fraction(0), cur)]
    eps = Fraction(1, 1000)
    for a in events:
        if a in marks:
            new = lab.DYNAMICS[marks[a]]
            if knots[-1][0] < a - eps:
                knots.append((a - eps, knots[-1][1]))
            knots.append((a, new))
            cur = new
        if a in ends:
            b, sign = ends[a]
            if b in marks:
                target = lab.DYNAMICS[marks[b]]
            else:
                rung = int(np.argmin([abs(lab.DYNAMICS[x] - cur) for x in LADDER]))
                target = lab.DYNAMICS[LADDER[min(max(rung + sign, 0), len(LADDER) - 1)]]
            if knots[-1][0] < a:
                knots.append((a, knots[-1][1]))
            knots.append((b - eps, target))
            cur = target
    return knots


# The phrasing's degree, with the player's drift (the user, 2026-12-13, on the takes at
# 0 / 0.5 / 1 / 1.5 of both: "half works, anything more than that is too much drift").
FEEL = 0.5


def style_of(ex: Excerpt, feel: float) -> rules.Style:
    """The phrasing of these accompanied melodies at ``feel`` 1. The flute's measured styles
    (``rules.STYLES``) are a soloist alone (a phrase's end 5-28 % slower than its middle, an
    arch of 0.5-3 dB): not carried over. URMP's trumpeters play to a guide, so their tempo's
    shape is partly the guide's: the amounts are theirs where measured and design otherwise.
    The onset noise and the level's noise are the player's drift, not the interpretation's."""
    return rules.Style(
        s_per_quarter=60.0 / ex.bpm,
        tempo_arch=0.06 * feel,  # URMP's trumpeters: a phrase's end 3.8-7.8 % slower
        final_ritard=0.10 * feel,  # design (URMP's: -1 to +8 % over the last two bars)
        tempo_drift=0.03 * feel,  # design (URMP's 6.5-12 % holds the guide's own tempo changes)
        onset_jitter=0.0,
        level_arch_db=0.5 * feel,  # URMP's trumpeters: 0.1-0.6 dB
        level_tilt_db=0.0,
        level_note_db=0.0,
        breath_s=0.0,  # a breath takes its time from the note before (BREATH_GAP_S)
        phrase_s=6.0,  # design (URMP's trumpeters: 4.1-5.5 s between gaps, medians)
        vibrato_hz=0.0,
        vibrato_cents=0.0,
        source="scripts/brass/trumpet_classics.py style_of",
    )


def phrased(ex: Excerpt, notes: list[Ev], feel: float, seed: int) -> list[rules.Played]:
    """The excerpt's notes as the interpretation times them (one played note per written
    note; no breath inside a slur)."""
    bar_q = Fraction(4 * ex.time[0], ex.time[1])
    start = notes[0].onset
    score = []
    for k, n in enumerate(notes):
        prev_end = notes[k - 1].onset + notes[k - 1].beats if k else n.onset
        score.append(
            Note(n.midi + ex.shift, n.onset - start, n.beats, int(n.onset // bar_q) + 1,
                 n.onset % bar_q, n.slurred and k > 0, frozenset(), k,
                 rest_before=max(n.onset - prev_end, Fraction(0)))
        )  # fmt: skip
    style = style_of(ex, feel)
    breaths = [k for k in rules.plan_breaths(score, style) if not score[k + 1].slurred]
    return rules.interpret(score, style, seed, breaths=breaths)


def line_of(ex: Excerpt, feel: float = FEEL, seed: int = 1) -> tuple[list[tp.LineNote], list[dict]]:
    """The excerpt as the player's line (concert pitch, seconds) and its notes' record.
    ``feel`` over 0: phrased (``phrased``), else straight at the tempo."""
    part = read_part((SCORES / ex.file).read_text(encoding="utf-8"), ex.var, ex.lang)
    bar_q = Fraction(4 * ex.time[0], ex.time[1])
    t0 = (ex.bars[0] - 1) * bar_q
    t1 = ex.bars[1] * bar_q
    if ex.last_q is not None:
        t1 = (ex.bars[1] - 1) * bar_q + Fraction(ex.last_q)
    knots = level_track(part, ex.level)
    kt = np.array([float(a) for a, _ in knots])
    kv = np.array([v for _, v in knots])
    spq = 60.0 / ex.bpm
    line, rows = [], []
    notes = [n for n in part.notes if t0 <= n.onset < t1]
    start = notes[0].onset
    played = phrased(ex, notes, feel, seed) if feel > 0 else None
    for k, n in enumerate(notes):
        midi = n.midi + ex.shift
        a, b = float(n.onset), float(n.onset + n.beats) - 2e-3
        v0 = float(np.interp(a, kt, kv))
        inner = [a] + [float(x) for x in kt if a < x < b] + [b]
        base = lab.level_dba(midi, v0)
        shape = tuple(
            ((x - a) / (b - a), lab.level_dba(midi, float(np.interp(x, kt, kv))) - base)
            for x in inner
        )
        if max(abs(d) for _, d in shape) < 0.5:
            shape = ()
        art = " ".join(sorted(n.marks & {"stacc", "acc", "ten"}))
        on, dur = HEAD_S + float(n.onset - start) * spq, float(n.beats) * spq
        dyn_db, breath = 0.0, False
        if played is not None:
            pl = played[k]
            on, dur, dyn_db = HEAD_S + pl.onset_s, pl.dur_s, pl.dyn_db
            nxt = notes[k + 1] if k + 1 < len(notes) else None
            if nxt is not None and nxt.onset > n.onset + n.beats:
                # before a written rest: the note's written share of the time to the next
                dur *= float(n.beats) / float(nxt.onset - n.onset)
            elif pl.breath_after:
                breath = True
                dur -= min(BREATH_GAP_S, BREATH_SHARE * dur)
        line.append(tp.LineNote(midi, on, dur, n.slurred, v0, dyn_db, art, shape))
        rows.append({
            "bar": int(n.onset // bar_q) + 1, "midi": midi, "onset_s": round(on, 3),
            "dur_s": round(dur, 3), "vel": round(v0, 3),
            "end_db": round(shape[-1][1], 1) if shape else 0.0, "slurred": n.slurred,
            "marks": art, "dyn_db": round(dyn_db, 2), "breath_after": breath,
        })  # fmt: skip
    line[0].slurred = False
    lo, hi = min(tr.NOTES), max(tr.NOTES)
    if not all(lo <= x.midi <= hi for x in line):
        raise ValueError(f"{ex.file}: a note outside the trumpet's {lo}-{hi}")
    return line, rows


# --- check ----------------------------------------------------------------------------------


def step_check() -> None:
    """Each source's whole part as read here against the source's MIDI file: the pitches in
    order (to a constant transposition) and the onsets (quarters, to a constant)."""
    from tutti.performance import midi

    seen = set()
    for ex in EXCERPTS.values():
        if ex.file in seen:
            continue
        seen.add(ex.file)
        part = read_part((SCORES / ex.file).read_text(encoding="utf-8"), ex.var, ex.lang)
        path = MIDIS / (Path(ex.url).stem + ".mid")
        if not path.exists():
            print(f"  {ex.file}: no MIDI at {path}")
            continue
        smf = midi.read(path)
        ours = [(float(n.onset), n.midi) for n in part.notes]
        best = None
        for trk in smf.tracks:
            try:
                got = smf.notes_of(trk)
            except ValueError:
                continue  # a keyboard's track
            theirs = {round(float(n.onset), 3): n.midi for n in got}
            # each note read here against the MIDI's note at its onset (the MIDI plays the
            # sources' one-pitch slurs as two notes; here they are ties)
            hit = [(m - theirs[round(t, 3)]) for t, m in ours if round(t, 3) in theirs]
            if best is None or len(hit) > len(best[0]):
                best = (hit, len(got), trk.name)
        hit, n_theirs, name = best
        shifts = sorted(set(hit))
        ok = len(hit) == len(ours) and len(shifts) == 1
        print(f"  {ex.file}: {len(ours)} notes read, {len(hit)} found at their onsets in the"
              f" MIDI's {name!r} ({n_theirs} notes); pitch offsets {shifts}"
              f"  {'agree' if ok else 'DIFFER'}")  # fmt: skip


# --- render ---------------------------------------------------------------------------------


def _render(args):
    """(excerpt, seed[, drift, feel, folder under reports/brass/trumpet/, take]) -> the take
    written and its notes' record (the notes as the player timed them)."""
    name, seed, drift, feel, folder, take = (
        *args,
        *(None, FEEL, "classics", None)[len(args) - 2 :],
    )
    from dataclasses import replace

    from tutti.brass import lips
    from tutti.core import common
    from tutti.woodwind import study

    ex = EXCERPTS[name]
    line, rows = line_of(ex, feel, seed)
    habits = tp.LYRICAL if ex.habits == "lyrical" else tp.Habits()
    if drift is not None:  # None: the player's own degree
        habits = replace(habits, drift=drift)
    seconds = tp.seconds_of(line, TAIL_S)
    ctl = tp.controls(line, tension.chart(), seconds, habits, seed)
    line = tp.timed(line, habits, seed)
    for r, n in zip(rows, line, strict=True):
        r["onset_s"], r["dur_s"] = round(n.onset_s, 3), round(n.dur_s, 3)
    horn, net = lab.net_for()
    y = lips.simulate(horn, ctl, lab.LIP, net, nl=1.0, radiation=lab.RAD)["radiated"]
    health = tension.note_health(y, FS_SIM, [(n.onset_s, n.midi, n.dur_s) for n in line])
    spec = importlib.util.spec_from_file_location(
        "df", ROOT / "scripts" / "brass" / "trumpet_door_fit.py"
    )
    df = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(df)
    for r, h, n in zip(rows, health, line, strict=True):
        a = int((n.onset_s + 0.2 * n.dur_s) * FS_SIM)
        b = int((n.onset_s + 0.8 * n.dur_s) * FS_SIM)
        r["dba"] = round(df.a_weighted_db(y[a:b], FS_SIM), 1) if b - a > 256 else None
        r["on_pitch"] = h["on_pitch"]
        r["steady"] = h["steady"]
        r["pa"] = round(float(np.median(ctl.mouth_pa[a:b]))) if b > a else None
    common.finish(folder, take or name, study.to48(y), root=OUT.parent)
    return take or name, rows


def step_render(only: list[str], seed: int, workers: int, drift: float | None, feel: float) -> None:
    from tutti.core import common

    common.plate_response()
    names = only or list(EXCERPTS)
    path = OUT / "classics.json"
    res = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    with ProcessPoolExecutor(min(workers, len(names))) as pool:
        for name, rows in pool.map(_render, [(n, seed, drift, feel) for n in names]):
            res[name] = {"what": EXCERPTS[name].what, "drift": drift, "feel": feel,
                         "notes": rows}  # fmt: skip
            print(f"  {name}: {len(rows)} notes", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(res, indent=1, default=float), encoding="utf-8", newline="\n")
    show()


PITCHES = ("C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")


def nm(m: int) -> str:
    return f"{PITCHES[m % 12]}{m // 12 - 1}"


def show() -> None:
    res = json.loads((OUT / "classics.json").read_text(encoding="utf-8"))
    for name, d in res.items():
        rows = d["notes"]
        off = [r for r in rows if r["on_pitch"] is not None and r["on_pitch"] < 0.5]
        rough = [r for r in rows if r["steady"] is False]
        lv = [r["dba"] for r in rows if r["dba"] is not None]
        print(f"== {name}: {d['what']}")
        print(f"   {len(rows)} notes, {len(off)} off pitch, {len(rough)} unsteady;"
              f" levels {min(lv):.0f}-{max(lv):.0f} dB(A) at the listening point")  # fmt: skip
        for r in rows:
            flag = ("x" if r in off else "") + ("?" if r in rough else "")
            lvl = "     " if r["dba"] is None else f"{r['dba']:5.1f}"
            print(f"     bar {r['bar']:2d} {nm(r['midi']):4s} {r['dur_s']:5.2f} s  vel"
                  f" {r['vel']:5.2f} {r['end_db']:+5.1f} dB  {lvl} dB(A)"
                  f" {'slur' if r['slurred'] else '    '} {r['marks']:9s} {flag}")  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("step", choices=("check", "lines", "render", "table"))
    ap.add_argument("--only", nargs="*", default=[])
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--drift", type=float, default=None,
                    help="the player's drift (default: the player's own; 0: exact)")  # fmt: skip
    ap.add_argument("--feel", type=float, default=FEEL, help="the phrasing (0: straight time)")
    a = ap.parse_args()
    if a.step == "check":
        step_check()
    elif a.step == "lines":
        for name in a.only or EXCERPTS:
            line, rows = line_of(EXCERPTS[name], a.feel, a.seed)
            print(f"== {name}: {len(line)} notes, {tp.seconds_of(line, TAIL_S):.1f} s")
            for r in rows:
                print(f"     bar {r['bar']:2d} {nm(r['midi']):4s} at {r['onset_s']:6.2f} s"
                      f" {r['dur_s']:5.2f} s  vel {r['vel']:5.2f} {r['end_db']:+5.1f} dB"
                      f" {r['dyn_db']:+5.2f} {'slur' if r['slurred'] else '    '} {r['marks']}"
                      f"{'  breath' if r['breath_after'] else ''}")  # fmt: skip
    elif a.step == "render":
        step_render(a.only, a.seed, a.workers, a.drift, a.feel)
    else:
        show()


if __name__ == "__main__":
    main()
