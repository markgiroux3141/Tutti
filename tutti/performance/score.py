"""A score as notes with their place in the bar, and a LilyPond subset reader.

The reader covers what the Mutopia flute files use (docs/woodwind/FLUTE_PLAN.md "FL2"):
absolute pitches (``a'``, ``cis''``, ``bes``), durations (omitted = the previous one, dots),
rests, ties ``~``, slurs ``( )``, beams (ignored), ``\\prall``, ``\\trill``, ``\\fermata``,
``\\breathe``, bars
``|``, ``\\time``, ``\\partial``, ``\\repeat volta N { }`` with ``\\alternative { {..} {..} }``,
and skips ``\\key``, ``\\bar``. No ``\\relative`` (refused).

For orchestral parts transcribed from printed scores (docs/orchestration/SCORE_DIGITIZING.md) it
also reads: dynamics (``\\pp`` ... ``\\ff``, ``\\fp``, ``\\sf``, ``\\sfz``), hairpins (``\\<``
``\\>`` ``\\!``), articulations by name or shorthand (``-.`` staccato, ``->`` accent, ``--``
tenuto, ``-^`` marcato, ``-!`` staccatissimo, ``-_`` portato, also with ``^`` / ``_``), text
(``^"con sord."``, ``_"cresc."``), tuplets (``\\tuplet 5/4 { }``, ``\\times 4/5 { }``), grace
notes (``\\grace``, ``\\acciaccatura``, ``\\appoggiatura { }``: no time of their own), chords
(``<g d'>8``: divisi or double stops), tremolo strokes (``c'8:32``), multi-bar rests
(``R4.*6``) and spacers (``s``), ``\\clef`` (kept), ``\\transposition bes`` (a transposing
part is written as printed; the notes come out at sounding pitch), ``\\tempo "Text" 8 = 144``
and ``\\mark "A"`` (marks on the next note), ``\\repeat unfold N { }`` (written out). Marks may
follow a slur's close (``c8)_"dim."``). Bar checks ``|`` are verified (``Movement.bar_errors``).

For string parts (the Tchaikovsky concerto's solo, ``scripts/scores/ly_relative.py``):
``\\downbow``, ``\\upbow``, ``\\glissando`` (to the next note), ``\\open`` (an open string),
``\\flageolet`` (a natural harmonic),
``\\trillflat`` / ``\\trillsharp`` / ``\\trillnatural`` (a trill's accidental, with ``\\trill``),
and artificial harmonics as chords ``<a d'\\harmonic>`` (marks ``harmonic`` and
``touch:<midi>``, the touched note).

``read_lilypond(text, name)`` returns a ``Movement``: its blocks (plain or repeated, each a list
of ``Event``), ``Movement.unfold(repeats)`` the notes as played with the given repeats taken
(beats from the start, bar numbers, beat in the bar).

Marks are strings: the articulation names (``staccato``, ``accent``, ...), ``dyn:pp``,
``hairpin:<`` / ``hairpin:>`` / ``hairpin:end``, ``text:...``, ``trem:32``,
``grace`` / ``acciaccatura`` / ``appoggiatura``, ``tempo:<unit>=<bpm>[:<text>]``,
``rehearsal:A``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from fractions import Fraction

_STEPS = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}
_NOTE = re.compile(r"^([a-g])((?:is|es|s)*)([',]*)(!|\?)?(\d+)?(\.*)(.*)$")
_PITCH = re.compile(r"^([a-g])((?:is|es|s)*)([',]*)(!|\?)?$")
_REST = re.compile(r"^([rRs])(\d+)?(\.*)((?:\*\d+(?:/\d+)?)*)(.*)$")
_CHORD = re.compile(r"^@chord\[([^\]]*)\](\d+)?(\.*)(.*)$")
_MARKS = ("prall", "trill", "fermata", "staccato", "accent", "tenuto", "mordent", "turn",
          "marcato", "staccatissimo", "portato", "downbow", "upbow", "glissando", "open",
          "flageolet", "trillflat", "trillsharp", "trillnatural")  # fmt: skip
_SHORT = {".": "staccato", ">": "accent", "-": "tenuto", "^": "marcato", "!": "staccatissimo",
          "_": "portato"}  # fmt: skip
_DYNAMICS = ("ppppp", "pppp", "ppp", "pp", "p", "mp", "mf", "f", "ff", "fff", "ffff", "fp",
             "sfz", "sfp", "sf", "fz", "rfz")  # fmt: skip
_DYN_RE = re.compile(r"\\(" + "|".join(_DYNAMICS) + r")(?![a-zA-Z])")
_HAIRPIN = {"<": "hairpin:<", ">": "hairpin:>", "!": "hairpin:end"}
_GRACE = ("grace", "acciaccatura", "appoggiatura")
_HARMONIC = "\\harmonic"  # a chord member's touched note


@dataclass
class Event:
    """A note or rest as written (``midi`` None for a rest); ``beats`` in quarter notes (a
    tuplet's scaled, a grace note's 0). ``midi`` is the written pitch (the chord's top note);
    ``chord`` all the chord's written pitches, top first, empty for a single note. ``check`` is
    a bar check, not music."""

    midi: int | None
    beats: Fraction
    tie: bool = False  # tied to the next note
    slur_start: bool = False
    slur_end: bool = False
    marks: frozenset[str] = frozenset()
    chord: tuple[int, ...] = ()
    written: Fraction | None = None  # the printed value when it differs (tuplets, graces)
    check: bool = False


@dataclass
class Block:
    """A plain stretch (``times`` 1) or a repeat (``times`` N) with its alternatives."""

    events: list[Event]
    times: int = 1
    alternatives: list[list[Event]] = field(default_factory=list)


@dataclass
class Note:
    """A note as played: ``onset`` / ``beats`` in quarters from the movement's start (ties
    merged), ``bar`` (1 = the first full bar; 0 an upbeat), ``beat`` within the bar (quarters),
    ``slurred`` (joined to the note before by a slur: no tongue), ``index`` in the played order,
    ``block`` / ``rep`` which block and which time through. ``midi`` and ``chord`` sound
    (a transposing part's written pitch moved by its transposition); ``written`` as printed."""

    midi: int
    onset: Fraction
    beats: Fraction
    bar: int
    beat: Fraction
    slurred: bool
    marks: frozenset[str]
    index: int = 0
    block: int = 0
    rep: int = 0
    rest_before: Fraction = Fraction(0)  # a rest just before it (quarters)
    chord: tuple[int, ...] = ()
    written: int | None = None


@dataclass
class Movement:
    name: str
    time_sig: tuple[int, int]
    partial: Fraction  # the upbeat's length (quarters), 0 for none
    blocks: list[Block]
    transposition: int = 0  # sounding minus written, semitones (\transposition)
    clef: str = ""  # the first \clef
    tempo: tuple[Fraction, int, str] | None = None  # the first \tempo: unit (quarters), bpm, text
    bar_errors: list[str] = field(default_factory=list)

    @property
    def bar_beats(self) -> Fraction:
        n, d = self.time_sig
        return Fraction(4 * n, d)

    def plays(self, repeats: tuple[bool, ...] | None = None) -> list[tuple[int, int, list[Event]]]:
        """(block, rep, events) in played order; ``repeats[k]`` takes repeat block k's repeat
        (default all)."""
        out = []
        r = 0
        for b, blk in enumerate(self.blocks):
            if blk.times == 1:
                out.append((b, 0, blk.events))
                continue
            take = True if repeats is None else repeats[r]
            r += 1
            n = blk.times if take else 1
            for k in range(n):
                tail = []
                if blk.alternatives:
                    alt = blk.alternatives[min(k if take else len(blk.alternatives) - 1,
                                               len(blk.alternatives) - 1)]  # fmt: skip
                    tail = alt
                out.append((b, k, blk.events + tail))
        return out

    @property
    def n_repeats(self) -> int:
        return sum(1 for b in self.blocks if b.times > 1)

    def length(self, repeats: tuple[bool, ...] | None = None) -> Fraction:
        """The played length in quarters."""
        return sum((e.beats for _, _, ev in self.plays(repeats) for e in ev), Fraction(0))

    def n_bars(self, repeats: tuple[bool, ...] | None = None) -> Fraction:
        """Whole bars played after the upbeat (a fraction if the last bar is short)."""
        return (self.length(repeats) - self.partial) / self.bar_beats

    def unfold(self, repeats: tuple[bool, ...] | None = None) -> list[Note]:
        notes: list[Note] = []
        t = Fraction(0)
        pending: Note | None = None
        in_slur = False
        rest = Fraction(0)
        tr = self.transposition
        carry: frozenset[str] = frozenset()  # a rest's marks (a dynamic, a tempo) pass on
        for b, rep, events in self.plays(repeats):
            for e in events:
                if e.check:
                    continue
                if e.midi is None:
                    t += e.beats
                    rest += e.beats
                    pending = None
                    carry = carry | e.marks
                    continue
                if pending is not None and pending.written == e.midi:
                    pending.beats += e.beats
                    pending.marks = pending.marks | e.marks
                else:
                    bar, beat = self.place(t)
                    pending = Note(e.midi + tr, t, e.beats, bar, beat, in_slur and bool(notes),
                                   e.marks | carry, len(notes), b, rep, rest,
                                   tuple(p + tr for p in e.chord), e.midi)  # fmt: skip
                    notes.append(pending)
                    rest = Fraction(0)
                    carry = frozenset()
                if e.slur_start:
                    in_slur = True
                if e.slur_end:
                    in_slur = False
                t += e.beats
                if not e.tie:
                    pending = None
        return notes

    def place(self, t: Fraction) -> tuple[int, Fraction]:
        """(bar, beat in the bar) of a time in quarters from the start."""
        if t < self.partial:
            return 0, self.bar_beats - self.partial + t
        u = t - self.partial
        k = int(u // self.bar_beats)
        return k + 1, u - k * self.bar_beats


def _check_bars(mv: Movement) -> list[str]:
    """Every bar check ``|`` must fall on a barline (the first repeat's way through)."""
    errors = []
    t = Fraction(0)
    n = 0
    for _, rep, events in mv.plays(None):
        if rep:
            continue
        for e in events:
            if e.check:
                n += 1
                bar, beat = mv.place(t)
                if beat != 0 and t != mv.partial:
                    errors.append(
                        f"{mv.name}: bar check {n} (after bar {bar}): "
                        f"{beat} quarters into the bar, not on a barline"
                    )
            t += e.beats
    return errors


def _dur(digits: str | None, dots: str, prev: Fraction) -> Fraction:
    if digits is None:
        return prev
    base = Fraction(4, int(digits))
    out, add = base, base
    for _ in dots:
        add /= 2
        out += add
    return out


def _tokens(text: str) -> tuple[list[str], list[str]]:
    """The tokens, and the quoted strings (each replaced by a ``\\q<n>`` token)."""
    text = re.sub(r"%[^\n]*", "", text)
    quotes: list[str] = []

    def q(m: re.Match) -> str:
        quotes.append(m.group(2))
        return f"{m.group(1)}\\q{len(quotes) - 1} "

    text = re.sub(r'([\^_-]?)"([^"]*)"', q, text)
    # a chord <a c' e'> becomes one token: @chord[a;c';e'] (not \< or -> or ^<)
    text = re.sub(
        r"(?<![\\\-^_])<([^<>]*)>", lambda m: "@chord[" + ";".join(m.group(1).split()) + "]", text
    )
    text = text.replace("{", " { ").replace("}", " } ").replace("|", " | ").replace("~", " ~ ")
    text = re.sub(r"(?<=[\w'.,!?\]])\(", " ( ", text)
    text = re.sub(r"(?<=[\w'.,!?\]])\)", " ) ", text)
    return text.split(), quotes


def _pitch(tk: str) -> int:
    m = _PITCH.match(tk)
    if not m:
        raise ValueError(f"not a pitch: {tk!r}")
    step, acc, octs, _ = m.groups()
    midi = 48 + _STEPS[step] + 12 * (octs.count("'") - octs.count(","))
    return midi + acc.count("is") - acc.count("es") - (1 if acc == "s" else 0)


def _post(rest: str, quotes: list[str]) -> tuple[set[str], bool, bool, bool]:
    """The marks after a note's value: (marks, tie, slur start, slur end)."""
    marks = {k for k in _MARKS if f"\\{k}" in rest}
    marks |= {"dyn:" + m.group(1) for m in _DYN_RE.finditer(rest)}
    marks |= {_HAIRPIN[c] for c in re.findall(r"\\([<>!])", rest)}
    marks |= {_SHORT[c] for c in re.findall(r"(?<!\\)[-^_]([.>\-^!_])", rest)}
    marks |= {"text:" + quotes[int(i)] for i in re.findall(r"\\q(\d+)", rest)}
    marks |= {"trem:" + m for m in re.findall(r":(\d+)", rest)}
    return marks, "~" in rest, "(" in rest, ")" in rest


def read_lilypond(text: str, name: str = "") -> Movement:
    """One movement's music (the braces' content, without ``\\score``)."""
    toks, quotes = _tokens(text)
    i = 0
    prev = Fraction(1)
    time_sig = (4, 4)
    partial = Fraction(0)
    scale = [Fraction(1)]  # tuplets nest
    grace: list[str] = []  # the grace kind while inside \grace { }
    pending_marks: set[str] = set()  # \tempo, \mark: on the next event
    meta: dict = {"transposition": 0, "clef": "", "tempo": None}

    def mark_last(seq: list[Event], **kw) -> None:
        for k in range(len(seq) - 1, -1, -1):
            if seq[k].midi is not None:
                for a, v in kw.items():
                    if a == "marks":
                        seq[k].marks = seq[k].marks | v
                    else:
                        setattr(seq[k], a, v)
                return

    pending_slur = [False]
    blocks: list[Block] = []

    def text_of(tk: str) -> str:
        m = re.match(r"\\q(\d+)$", tk)
        return quotes[int(m.group(1))] if m else tk

    def group(top: bool = False) -> list[Event]:
        """Events up to the matching close brace (the opening one consumed); at the top, up to
        the end, repeats split into blocks."""
        nonlocal i, prev, time_sig, partial
        seq: list[Event] = []
        while i < len(toks):
            tk = toks[i]
            i += 1
            if tk == "}":
                if top:
                    continue
                return seq
            if tk == "{":
                seq += group()
            elif tk == "|":
                seq.append(Event(None, Fraction(0), check=True))
            elif tk in ("[", "]") or tk.startswith("["):
                continue
            elif tk == "~":
                mark_last(seq, tie=True)
            elif tk == "(":
                mark_last(seq, slur_start=True)  # a slur starts on the note it follows
            elif tk == ")":
                mark_last(seq, slur_end=True)
            elif tk == "\\time":
                n, d = toks[i].split("/")
                time_sig = (int(n), int(d))
                i += 1
            elif tk == "\\partial":
                m = re.match(r"(\d+)(\.*)", toks[i])
                partial = _dur(m.group(1), m.group(2), prev)
                i += 1
            elif tk == "\\clef":
                meta["clef"] = meta["clef"] or text_of(toks[i])
                i += 1
            elif tk == "\\bar":
                i += 1
            elif tk == "\\key":
                i += 2
            elif tk == "\\transposition":
                meta["transposition"] = _pitch(toks[i]) - 60
                i += 1
            elif tk == "\\tempo":
                words = ""
                if toks[i].startswith("\\q"):
                    words = text_of(toks[i])
                    i += 1
                unit = bpm = None
                if i + 2 < len(toks) and re.fullmatch(r"\d+\.*", toks[i]) and toks[i + 1] == "=":
                    m = re.match(r"(\d+)(\.*)", toks[i])
                    unit = _dur(m.group(1), m.group(2), prev)
                    bpm = int(toks[i + 2])
                    i += 3
                if meta["tempo"] is None:
                    meta["tempo"] = (unit, bpm, words)
                label = f"{unit}={bpm}" if bpm else ""
                pending_marks.add(f"tempo:{label}" + (f":{words}" if words else ""))
            elif tk == "\\mark":
                pending_marks.add("rehearsal:" + text_of(toks[i]).replace("\\default", "next"))
                i += 1
            elif tk in ("\\tuplet", "\\times"):
                n, d = (int(x) for x in toks[i].split("/"))
                i += 1
                ratio = Fraction(d, n) if tk == "\\tuplet" else Fraction(n, d)
                assert toks[i] == "{", f"{name}: {tk} needs braces"
                i += 1
                scale.append(scale[-1] * ratio)
                seq += group()
                scale.pop()
            elif tk[1:] in _GRACE and tk.startswith("\\"):
                assert toks[i] == "{", f"{name}: {tk} needs braces"
                i += 1
                grace.append(tk[1:])
                seq += group()
                grace.pop()
            elif tk == "\\repeat" and toks[i] == "unfold":
                times = int(toks[i + 1])  # written out: always played, nests anywhere
                i += 2
                assert toks[i] == "{", f"{name}: \\repeat unfold needs braces"
                i += 1
                body = group()
                seq += [replace(e) for _ in range(times) for e in body]
            elif tk == "\\repeat":
                if not top:
                    raise ValueError("nested \\repeat")
                if seq:
                    blocks.append(Block(seq))
                    seq = []
                times = int(toks[i + 1])
                i += 2
                assert toks[i] == "{"
                i += 1
                body = group()
                alts: list[list[Event]] = []
                if i < len(toks) and toks[i] == "\\alternative":
                    i += 2  # the alternatives' opening brace
                    while toks[i] == "{":
                        i += 1
                        alts.append(group())
                    assert toks[i] == "}"
                    i += 1
                blocks.append(Block(body, times, alts))
            elif tk[0] in "-^_" and len(tk) > 1:  # marks after a slur: c8)_"dim." or c8)->
                marks, *_ = _post(tk, quotes)
                mark_last(seq, marks=frozenset(marks))
            elif tk.startswith("\\"):
                key = tk[1:]
                marks, *_ = _post(tk, quotes)
                if key in _MARKS or key == "breathe":
                    mark_last(seq, marks=frozenset({key}))
                elif marks:
                    mark_last(seq, marks=frozenset(marks))
                elif key == "relative":
                    raise ValueError(f"unsupported: {tk}")
            else:
                ev = _event(tk, prev, quotes)
                if ev is None:
                    raise ValueError(f"{name}: unreadable token {tk!r}")
                e, prev = ev
                if scale[-1] != 1:
                    e.written = e.beats
                    e.beats = e.beats * scale[-1]
                if grace:
                    e.written = e.written or e.beats
                    e.beats = Fraction(0)
                    e.marks = e.marks | {grace[-1]}
                if pending_marks:
                    e.marks = e.marks | pending_marks
                    pending_marks.clear()
                if pending_slur[0] and e.midi is not None:
                    e.slur_start = True
                    pending_slur[0] = False
                seq.append(e)
        if top and seq:
            blocks.append(Block(seq))
        return seq

    group(top=True)
    mv = Movement(name, time_sig, partial, blocks, meta["transposition"], meta["clef"],
                  meta["tempo"])  # fmt: skip
    mv.bar_errors = _check_bars(mv)
    return mv


def _event(
    tk: str, prev: Fraction, quotes: list[str] | None = None
) -> tuple[Event, Fraction] | None:
    quotes = quotes or []
    m = _CHORD.match(tk)
    if m:
        members = [p for p in m.group(1).split(";") if p]
        touched = [_pitch(p.removesuffix(_HARMONIC)) for p in members if p.endswith(_HARMONIC)]
        pitches = sorted((_pitch(p.removesuffix(_HARMONIC)) for p in members), reverse=True)
        d = _dur(m.group(2), m.group(3), prev)
        marks, tie, s0, s1 = _post(m.group(4), quotes)
        if touched:  # <a d'\harmonic>: an artificial harmonic, stopped a, touched d'
            marks |= {"harmonic"} | {f"touch:{t}" for t in touched}
        e = Event(pitches[0], d, tie, s0, s1, frozenset(marks), tuple(pitches))
        return e, d
    m = _REST.match(tk)
    if m and not _NOTE.match(tk):
        d = _dur(m.group(2), m.group(3), prev)
        prev_d = d
        for a, b in re.findall(r"\*(\d+)(?:/(\d+))?", m.group(4)):
            d = d * Fraction(int(a), int(b or 1))
        marks, *_ = _post(m.group(5), quotes)
        return Event(None, d, marks=frozenset(marks)), prev_d
    m = _NOTE.match(tk)
    if not m:
        return None
    step, acc, octs, _, digits, dots, rest = m.groups()
    midi = 48 + _STEPS[step] + 12 * (octs.count("'") - octs.count(","))
    midi += acc.count("is") - acc.count("es") - (1 if acc == "s" else 0)
    d = _dur(digits, dots, prev)
    marks, tie, s0, s1 = _post(rest, quotes)
    return Event(midi, d, tie, s0, s1, frozenset(marks)), d


def lilypond_movements(text: str) -> dict[str, Movement]:
    """The ``name = { ... }`` music definitions of a file, by name."""
    out = {}
    for m in re.finditer(r"^(\w+)\s*=\s*\{", text, re.M):
        start = m.end()
        depth, j = 1, start
        while depth:
            c = text[j]
            depth += c == "{"
            depth -= c == "}"
            j += 1
        out[m.group(1)] = read_lilypond(text[start : j - 1], m.group(1))
    return out


def transposed(notes: list[Note], semitones: int) -> list[Note]:
    return [replace(n, midi=n.midi + semitones) for n in notes]
