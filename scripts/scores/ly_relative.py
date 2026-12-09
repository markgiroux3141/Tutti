r"""Convert a Mutopia part written in relative pitches with English note names into the LilyPond
subset ``tutti.performance.score`` reads: absolute pitches, Dutch note names, a bar check at
every barline with the bar's number, layout commands dropped, ``\markup`` text as quoted text.

First used on Tchaikovsky's Violin Concerto (``data/scores/tchaikovsky/violin_concerto/mutopia``,
Mutopia 466): the solo part of each movement (``mvmt<N>/solo.ily``), timed against the score's
own map of tempi, time and key signatures (``mvmt<N>/global.ily``'s ``barlines``).

    python scripts/scores/ly_relative.py MUTOPIA_DIR --out data/scores/.../solo_violin.ly
        [--midi-dir cache/scores/sources/tchaikovsky_op35]   (compare with Mutopia's MIDI)

What it does with the source's constructs:
- ``\relative p { }``: LilyPond's rule (each note within a fourth of the one before, by letter;
  a chord's first note from the note before, the others from the chord's note before; after a
  chord, its first note). English names (``csharp``, ``bflat``, ``fsharpsharp``) -> Dutch.
- ``<< {A} \\ {B} >>`` (two voices on the solo staff): the voices are merged into the first one.
  A note of another voice that starts with one of the first voice's becomes part of its chord (a
  double stop); a spacer's marks (``s4\startTrillSpan``) go on the note sounding then; any other
  note is left out and listed (``Conversion.dropped``).
- ``\appoggiatura x8`` without braces gets them; ``\startTrillSpan`` -> ``\trill``;
  ``^\trillflat`` (the edition's trill with an accidental, ``defs.ily``) -> ``\trill \trillflat``;
  ``\cr`` (``defs.ily``: the text cresc.) -> ``_"cresc."``; ``-0`` -> ``\open`` on an
  open string's pitch, else ``\flageolet`` (the edition's "0" over a high note is the natural
  harmonic's circle);
  other fingerings, phrasing slurs ``\( \)``, beams, ``\noDynamic`` (a dynamic hidden in print
  only: the dynamic itself is kept), ``\ottava`` (print only: the pitches are as written), stems,
  overrides and ``\set`` are dropped. A tremolo's bare ``:`` gets the last tremolo's value.
- ``\markup { \dynamic p \italic {molto espress.} }`` -> ``\p ^"molto espress."``.
- The score's tempo marks (``global.ily``, printed words and the typesetter's hidden metronome
  marks, which only set Mutopia's MIDI: provisional) and the solo's own are put on the note at
  their place, ``\time`` at its bar; multi-bar rests are split at those places.

Corrections to the source (proofreading against a scan) go in ``CORRECTIONS``, applied to the
source text before conversion, so the output is regenerated, never hand-edited.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field, replace
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

STEPS = "cdefgab"
SEMI = [0, 2, 4, 5, 7, 9, 11]
ALTER = {"": 0, "sharp": 1, "flat": -1, "sharpsharp": 2, "flatflat": -2}
DUTCH = {0: "", 1: "is", -1: "es", 2: "isis", -2: "eses"}
DYNAMICS = {"ppp", "pp", "p", "mp", "mf", "f", "ff", "fff", "fp", "sf", "sfz", "fz", "sfp", "rfz"}
# post-event commands kept as they are (the subset reader's marks)
KEEP = {"downbow", "upbow", "glissando", "fermata", "trill", "marcato", "staccato", "accent",
        "tenuto", "prall", "mordent", "turn", "breathe"}  # fmt: skip
TRILL_ACC = {"trillflat", "trillsharp", "trillnatural"}
OPEN_STRINGS = {55, 62, 69, 76}  # the violin's G3 D4 A4 E5
# commands dropped with their arguments: name -> number of following tokens to skip
DROP = {"stemUp": 0, "stemDown": 0, "stemNeutral": 0, "slurUp": 0, "slurDown": 0,
        "slurNeutral": 0, "noBeam": 0, "break": 0, "noBreak": 0, "noDynamic": 0, "ottava": 1,
        "bar": 1, "stopTrillSpan": 0, "cadenzaOn": 0, "cadenzaOff": 0, "include": 1,
        "version": 1, "once": 0, "clef": 1}  # fmt: skip

# (file relative to the Mutopia folder, the exact text, its replacement, why): proofreading
CORRECTIONS: list[tuple[str, str, str, str]] = []

TOKEN = re.compile(
    r"""
 (?P<ws>\s+)
|(?P<comment>%[^\n]*)
|(?P<string>"[^"]*")
|(?P<markup>\\markup)
|(?P<voicesep>\\\\)
|(?P<span>\\[<>!()])
|(?P<cmd>\\[a-zA-Z]+)
|(?P<sim_open><<)
|(?P<sim_close>>>)
|(?P<script>[-^_](?:[.>\-^!_+]|\d+))
|(?P<dir>[-^_])
|(?P<scheme>\#\#?(?:'?[\w.\-]+|"[^"]*"))
|(?P<frac>\d+/\d+)
|(?P<num>\d+\.*)
|(?P<note>(?:[a-g](?:sharpsharp|flatflat|sharp|flat)?|[rRs])(?![a-zA-Z])[',]*[!?]?(?:\d+\.*)?(?:\*\d+(?:/\d+)?)*)
|(?P<trem>:\d*)
|(?P<punct>[{}()\[\]~|<>=])
|(?P<word>[A-Za-z][\w.\-]*)
""",
    re.X,
)
NOTE = re.compile(
    r"^(?:([a-g])(sharpsharp|flatflat|sharp|flat)?|([rRs]))([',]*)([!?]?)(\d+)?(\.*)((?:\*\d+(?:/\d+)?)*)$"
)


@dataclass
class Tok:
    kind: str
    text: str
    line: int


def tokens(text: str) -> list[Tok]:
    out, pos, line = [], 0, 1
    while pos < len(text):
        m = TOKEN.match(text, pos)
        if not m:
            raise ValueError(f"line {line}: can't read {text[pos : pos + 30]!r}")
        kind = m.lastgroup
        s = m.group()
        if kind == "markup":  # its argument: a braced group, read raw
            j = m.end()
            while text[j].isspace():
                j += 1
            if text[j] == "{":
                depth, k = 0, j
                while True:
                    depth += text[k] == "{"
                    depth -= text[k] == "}"
                    k += 1
                    if depth == 0:
                        break
                s = text[j:k]
            else:
                k = re.match(r"\\?[\w.]+", text[j:]).end() + j
                s = text[j:k]
            out.append(Tok("markup", s, line))
            line += text[pos:k].count("\n")
            pos = k
            continue
        if kind not in ("ws", "comment"):
            out.append(Tok(kind, s, line))
        line += s.count("\n")
        pos = m.end()
    return out


def markup_text(raw: str) -> tuple[list[str], str]:
    """(dynamics, words) of a markup's raw text."""
    dyn = re.findall(r"\\dynamic\s+(\w+)", raw)
    raw = re.sub(r"\\dynamic\s+\w+", " ", raw)
    raw = re.sub(r"\\(raise|lower|fontsize|abs-fontsize|hspace)\s+#?-?[\d.]+", " ", raw)
    raw = re.sub(r"\\[a-zA-Z-]+", " ", raw)
    raw = raw.replace('""', " ").replace('"', " ")
    words = " ".join(raw.replace("{", " ").replace("}", " ").split())
    return dyn, words


@dataclass
class Ev:
    kind: str  # "note" (one or more pitches: a chord), "rest", "mrest" (R), "skip"
    pitches: list = field(default_factory=list)  # (step number N = 7 * octave + step, alter, "!")
    harm: list = field(default_factory=list)  # per pitch: touched (a harmonic's node)
    dur: Fraction = Fraction(1)  # written, quarters
    dur_str: str = "4"
    mult: Fraction = Fraction(1)
    posts: list = field(default_factory=list)
    trem: str = ""
    tup: tuple = ()  # ((n, d, group id), ...) outermost first
    grace: tuple | None = None  # (kind, group id)
    line: int = 0
    time: Fraction = Fraction(0)  # onset, quarters from the movement's start

    @property
    def length(self) -> Fraction:
        if self.grace:
            return Fraction(0)
        r = self.dur * self.mult
        for n, d, _ in self.tup:
            r *= Fraction(d, n)
        return r


def midi_of(p) -> int:
    n, alt, _ = p
    return 48 + 12 * (n // 7) + SEMI[n % 7] + alt


def name_of(p) -> str:
    n, alt, caut = p
    step = STEPS[n % 7]
    acc = DUTCH[alt]
    if step in "ea" and acc.startswith("es"):
        acc = acc[1:]  # es, as (ees, aes), eses, ases
    octs = n // 7
    return step + acc + ("'" * octs if octs > 0 else "," * -octs) + caut


@dataclass
class Conversion:
    events: list
    dropped: list = field(default_factory=list)  # (line, text) left out of merged voices
    unknown: set = field(default_factory=set)


class Parser:
    def __init__(self, toks: list[Tok], defs: dict[str, list[Tok]] | None = None):
        self.t = toks
        self.i = 0
        self.ref: int | None = None  # relative mode's reference step number, None = absolute
        self.prev = (Fraction(1), "4")
        self.trem = ""
        self.gid = 0
        self.dropped: list = []
        self.unknown: set = set()
        self.defs = defs or {}

    def peek(self, k: int = 0) -> Tok | None:
        j = self.i + k
        return self.t[j] if j < len(self.t) else None

    def take(self) -> Tok:
        tk = self.t[self.i]
        self.i += 1
        return tk

    # -- pitches ----------------------------------------------------------------------------
    def pitch(self, letter: str, alt: str, octs: str, caut: str, chord_ref: int | None = None):
        idx = STEPS.index(letter)
        up, down = octs.count("'"), octs.count(",")
        ref = self.ref if chord_ref is None else chord_ref
        if ref is None:  # absolute: c = the octave below middle C
            n = idx + 7 * (up - down)
        else:
            base = idx + 7 * (ref // 7)
            n = min((base - 7, base, base + 7), key=lambda c: abs(c - ref))
            n += 7 * (up - down)
        return (n, ALTER[alt], caut)

    def duration(self, digits: str | None, dots: str):
        if digits is None:
            return self.prev
        base = Fraction(4, int(digits))
        out, add = base, base
        for _ in dots:
            add /= 2
            out += add
        self.prev = (out, digits + dots)
        return self.prev

    # -- music -------------------------------------------------------------------------------
    def seq(self, ctx: dict, until: str | None = "}") -> list[Ev]:
        out: list[Ev] = []
        while self.i < len(self.t):
            tk = self.peek()
            if until is not None and tk.text == until and tk.kind in ("punct", "sim_close"):
                self.take()
                return out
            if until is not None and tk.kind == "voicesep":
                return out  # the caller splits voices
            out += self.item(ctx, out)
        return out

    def item(self, ctx: dict, out: list[Ev]) -> list[Ev]:
        tk = self.take()
        k, s = tk.kind, tk.text
        if k == "punct" and s == "{":
            return self.seq(ctx)
        if k == "punct" and s == "<":
            return [self.chord(ctx, tk)]
        if k == "note":
            return [self.note(ctx, tk)]
        if k == "sim_open":
            return self.simultaneous(ctx, tk)
        if k in ("punct", "span", "script", "dir", "markup", "trem", "string") or (
            k == "cmd" and self.is_post(s[1:])
        ):
            self.i -= 1
            self.posts(out[-1] if out else None, ctx)
            return []
        if k == "cmd":
            return self.command(s[1:], ctx, tk, out)
        if k in ("scheme", "num", "word", "frac"):
            return []  # an argument of something dropped
        raise ValueError(f"line {tk.line}: unexpected {s!r}")

    def is_post(self, name: str) -> bool:
        return (
            name in DYNAMICS
            or name in KEEP
            or name in TRILL_ACC
            or name
            in (
                "cr",
                "cresc",
                "dim",
                "decresc",
                "startTrillSpan",
                "stopTrillSpan",
                "harmonic",
                "noDynamic",
            )  # fmt: skip
        )

    def command(self, name: str, ctx: dict, tk: Tok, out: list[Ev]) -> list[Ev]:
        if name == "relative":
            nt = self.take()
            m = NOTE.match(nt.text)
            self.ref = None
            p = self.pitch(m.group(1), m.group(2) or "", m.group(4), "")
            self.ref = p[0]
            return []
        if name in ("tuplet", "times"):
            n, d = (int(x) for x in self.take().text.split("/"))
            if name == "times":
                n, d = d, n
            self.gid += 1
            c = dict(ctx, tup=ctx.get("tup", ()) + ((n, d, self.gid),))
            body = self.take()
            assert body.text == "{", f"line {tk.line}: \\{name} needs braces"
            return self.seq(c)
        if name in ("grace", "appoggiatura", "acciaccatura"):
            self.gid += 1
            c = dict(ctx, grace=(name, self.gid))
            if self.peek().text == "{":
                self.take()
                return self.seq(c)
            evs = self.item(c, [])
            while self.peek() and (
                self.peek().kind in ("script", "dir", "span", "trem")
                or (self.peek().kind == "punct" and self.peek().text in "()[]~")
            ):
                self.posts(evs[-1], c)
            return evs
        if name == "tempo":
            words = self.take().text.strip('"') if self.peek().kind == "string" else ""
            bpm = None
            if self.peek() and self.peek().kind == "num" and self.peek(1).text == "=":
                unit = self.take().text
                self.take()
                bpm = (unit, self.take().text)
            ctx.setdefault("pending", []).append(("tempo", words, bpm))
            return []
        if name == "key":
            self.take()
            self.take()
            return []
        if name == "time":
            self.take()
            return []
        if name in ("override", "set", "revert", "unset"):
            # \override Grob.prop = value  /  \set Ctx.prop = value  /  \revert Grob.prop
            self.take()
            while (
                self.peek() and self.peek().kind == "scheme" and self.peek().text.startswith("#'")
            ):
                self.take()
            if name in ("override", "set") and self.peek() and self.peek().text == "=":
                self.take()
                self.take()
            return []
        if name in DROP:
            for _ in range(DROP[name]):
                self.take()
            return []
        if name in self.defs:  # a music variable (\theCadenza): left to its own variable
            ctx.setdefault("pending", []).append(("include", name, None))
            return []
        if name in ("major", "minor"):
            return []
        self.unknown.add(name)
        return []

    def posts(self, ev: Ev | None, ctx: dict) -> None:
        """Read the post-events after a note into its ``posts`` (one token here)."""
        tk = self.take()
        k, s = tk.kind, tk.text
        add: list[str] = []
        if k == "dir":  # ^ _ - only place what follows (marks are read without their side)
            return
        if k == "punct":
            if s in "()~":
                add.append(s)
            elif s in "[]|":
                pass
            else:
                raise ValueError(f"line {tk.line}: unexpected {s!r}")
        elif k == "span":
            if s in ("\\<", "\\>", "\\!"):
                add.append(s)
        elif k == "script":
            body = s[1:]
            if body.isdigit():
                # the edition's "0": an open string on an open string's pitch, else the
                # harmonic's circle (the finale's E7 "0", two octaves over the open E; line 372's
                # G4 "0" after a glissando from the open G: the octave harmonic)
                if body == "0" and ev is not None:
                    on_open = {midi_of(p) for p in ev.pitches} <= OPEN_STRINGS
                    add.append("\\open" if on_open else "\\flageolet")
            else:
                add.append("-" + body)
        elif k == "trem":
            if ev is not None:
                val = s[1:] or self.trem
                self.trem = val
                ev.trem = ":" + val
            return
        elif k == "markup":
            dyn, words = markup_text(s)
            add += ["\\" + d for d in dyn]
            if words:
                add.append(f'^"{words}"')
        elif k == "string":
            add.append(f'^"{s.strip(chr(34))}"')
        elif k == "cmd":
            name = s[1:]
            if name in DYNAMICS or name in KEEP:
                add.append(s)
            elif name in TRILL_ACC:
                add += ["\\trill", s]
            elif name == "startTrillSpan":
                add.append("\\trill")
            elif name in ("cr", "cresc"):
                add.append('_"cresc."')
            elif name in ("dim", "decresc"):
                add.append('_"dim."')
            elif name == "harmonic":
                if ev is not None and ev.harm:
                    ev.harm[-1] = True
                return
        if ev is None:
            if add:
                ctx.setdefault("orphan", []).extend(add)
            return
        ev.posts += add

    def make(self, ctx: dict, tk: Tok, **kw) -> Ev:
        ev = Ev(tup=ctx.get("tup", ()), grace=ctx.get("grace"), line=tk.line, **kw)
        pend = ctx.get("pending", [])  # shared with the enclosing contexts: emptied in place
        if pend:
            ev.posts = [("marker",) + p for p in pend] + ev.posts
            pend.clear()
        return ev

    def note(self, ctx: dict, tk: Tok) -> Ev:
        m = NOTE.match(tk.text)
        if not m:
            raise ValueError(f"line {tk.line}: not a note {tk.text!r}")
        letter, alt, rest, octs, caut, digits, dots, mult = m.groups()
        dur, dstr = self.duration(digits, dots)
        mul = Fraction(1)
        for a, b in re.findall(r"\*(\d+)(?:/(\d+))?", mult):
            mul *= Fraction(int(a), int(b or 1))
        if rest:
            kind = {"r": "rest", "R": "mrest", "s": "skip"}[rest]
            return self.make(ctx, tk, kind=kind, dur=dur, dur_str=dstr, mult=mul)
        p = self.pitch(letter, alt or "", octs, caut)
        if self.ref is not None:
            self.ref = p[0]
        ev = self.make(ctx, tk, kind="note", pitches=[p], harm=[False], dur=dur, dur_str=dstr)
        self.after_note(ev, ctx)
        return ev

    def chord(self, ctx: dict, tk: Tok) -> Ev:
        pitches, harm = [], []
        tied = False
        cref = self.ref
        while True:
            t = self.take()
            if t.kind == "punct" and t.text == ">":
                break
            if t.kind == "cmd" and t.text == "\\harmonic":
                harm[-1] = True
                continue
            if t.kind == "punct" and t.text == "~":  # a tie on one of the chord's notes
                tied = True
                continue
            m = NOTE.match(t.text)
            if not m or not m.group(1):
                raise ValueError(f"line {t.line}: in a chord {t.text!r}")
            p = self.pitch(m.group(1), m.group(2) or "", m.group(4), m.group(5), cref)
            if cref is not None:
                cref = p[0]
            pitches.append(p)
            harm.append(False)
        if self.ref is not None:
            self.ref = pitches[0][0]
        dur, dstr = self.prev
        nxt = self.peek()
        if nxt and nxt.kind == "num":  # the chord's duration ('>8.' reads as '>' and '8.')
            m = re.fullmatch(r"(\d+)(\.*)", self.take().text)
            dur, dstr = self.duration(m.group(1), m.group(2))
        ev = self.make(ctx, tk, kind="note", pitches=pitches, harm=harm, dur=dur, dur_str=dstr)
        if tied:
            ev.posts.append("~")
        self.after_note(ev, ctx)
        return ev

    def after_note(self, ev: Ev, ctx: dict) -> None:
        orphan = ctx.get("orphan", [])
        ev.posts = orphan + ev.posts
        orphan.clear()
        while self.i < len(self.t):
            nxt = self.peek()
            if (
                nxt.kind in ("script", "dir", "span", "markup", "trem", "string")
                or (nxt.kind == "punct" and nxt.text in "()[]~|")
                or (nxt.kind == "cmd" and self.is_post(nxt.text[1:]))
            ):
                if nxt.kind == "cmd" and nxt.text == "\\noDynamic":  # the next note's
                    break
                self.posts(ev, ctx)
            else:
                break

    def simultaneous(self, ctx: dict, tk: Tok) -> list[Ev]:
        """``<< A \\ B >>`` or ``<< A {B} >>``: each element from the same reference, merged."""
        ref0 = self.ref
        elements: list[list[Ev]] = []
        refs = []
        while True:
            self.ref = ref0
            nxt = self.peek()
            if nxt.kind == "sim_close":
                self.take()
                break
            if nxt.kind == "voicesep":
                self.take()
                continue
            c = dict(ctx)
            c.pop("pending", None)
            if nxt.text == "{":
                self.take()
                el = self.seq(c)
            else:
                el = self.item(c, [])
                while self.peek().kind not in ("sim_close", "voicesep") and self.peek().text != "{":
                    el += self.item(c, el)
            elements.append(el)
            refs.append(self.ref)
        # after >>, the last element's last pitch (Mutopia's MIDI: mvmt1/solo.ily line 46's
        # < d b' g' > after the voices is D4-B4-G5, from the second voice's < d,! c' >)
        self.ref = refs[-1] if refs else ref0
        return self.merge(elements, ctx, tk)

    def merge(self, elements: list[list[Ev]], ctx: dict, tk: Tok) -> list[Ev]:
        def timed(evs):
            t, out = Fraction(0), []
            for e in evs:
                out.append((t, e))
                t += e.length
            return out

        notes = [sum(1 for e in el if e.kind == "note") for el in elements]
        a = max(range(len(elements)), key=lambda j: (notes[j], -j))
        main = timed(elements[a])
        pend = ctx.pop("pending", [])
        if pend and main:
            main[0][1].posts = [("marker",) + p for p in pend] + main[0][1].posts
        for j, el in enumerate(elements):
            if j == a:
                continue
            for t, e in timed(el):
                if e.kind in ("rest", "mrest"):
                    continue
                if e.kind == "skip":
                    hosts = [
                        m
                        for tm, m in main
                        if m.kind == "note" and tm <= t < tm + max(m.length, Fraction(1, 10**6))
                    ]
                    if hosts and e.posts:
                        hosts[0].posts += [p for p in e.posts if isinstance(p, str)]
                    continue
                same = [
                    m
                    for tm, m in main
                    if tm == t and m.kind == "note" and not m.grace and not e.grace
                ]
                if same:
                    host = same[0]
                    for p, h in zip(e.pitches, e.harm, strict=True):
                        if midi_of(p) not in [midi_of(q) for q in host.pitches]:
                            host.pitches.append(p)
                            host.harm.append(h)
                    host.posts += [
                        p
                        for p in e.posts
                        if isinstance(p, str) and p not in host.posts and p not in ("(", ")")
                    ]
                else:
                    self.dropped.append(
                        (e.line, " ".join(name_of(p) for p in e.pitches) + e.dur_str)
                    )
        return [e for _, e in main]


def parse_music(text: str, var: str, defs: dict | None = None) -> tuple[list[Ev], Parser]:
    m = re.search(rf"^{var}\s*=\s*", text, re.M)
    toks = tokens(text[m.end() :])
    first = text[: m.end()].count("\n")
    for tk in toks:  # the source file's own line numbers
        tk.line += first
    # the variable's music: \relative p { ... } or { ... }
    p = Parser(toks, defs)
    ctx: dict = {}
    out: list[Ev] = []
    if toks[0].text == "\\relative":
        p.take()
        out += p.command("relative", ctx, toks[0], out)
    assert p.take().text == "{"
    out += p.seq(ctx)
    p.t = p.t[: p.i]
    t = Fraction(0)
    for e in out:
        e.time = t
        t += e.length
    return out, p


def timeline(text: str) -> tuple[list, Fraction]:
    """The score's ``barlines``: [(time, kind, value)] for \\time, \\tempo; and its length."""
    m = re.search(r"^barlines\s*=\s*\{", text, re.M)
    toks = tokens(text[m.end() :])
    out, t, i, depth = [], Fraction(0), 0, 1
    prev = Fraction(4)
    hidden = False
    while i < len(toks) and depth:
        tk = toks[i]
        i += 1
        if tk.text == "{":
            depth += 1
        elif tk.text == "}":
            depth -= 1
        elif tk.text == "\\key":
            i += 2
        elif tk.text == "\\time":
            n, d = toks[i].text.split("/")
            out.append((t, "time", (int(n), int(d))))
            i += 1
        elif tk.text == "\\set" and toks[i].text == "Score.tempoHideNote":
            hidden = toks[i + 2].text == "##t"
            i += 3
        elif tk.text == "\\tempo":
            words = ""
            if toks[i].kind == "string":
                words = toks[i].text.strip('"')
                i += 1
            bpm = None
            if i + 2 < len(toks) and toks[i].kind == "num" and toks[i + 1].text == "=":
                bpm = (toks[i].text, toks[i + 2].text)
                i += 3
            out.append((t, "tempo", (words, bpm, hidden)))
        elif tk.kind == "note":
            nm = NOTE.match(tk.text)
            if nm.group(6):
                base = Fraction(4, int(nm.group(6)))
                d, add = base, base
                for _ in nm.group(7):
                    add /= 2
                    d += add
                prev = d
            mul = Fraction(1)
            for a, b in re.findall(r"\*(\d+)(?:/(\d+))?", nm.group(8)):
                mul *= Fraction(int(a), int(b or 1))
            t += prev * mul
    return out, t


@dataclass
class Bars:
    """Bar lines from the time signatures: barline times and the bar's length."""

    changes: list  # (time, (n, d))

    def starts(self, end: Fraction) -> list[Fraction]:
        out, t = [], Fraction(0)
        k = 0
        sig = self.changes[0][1]
        while t < end:
            while k + 1 < len(self.changes) and self.changes[k + 1][0] <= t:
                k += 1
                sig = self.changes[k][1]
            out.append(t)
            t += Fraction(4 * sig[0], sig[1])
        out.append(t)
        return out


def serialize(evs: list[Ev], tl: list, var: str, first_bar: int = 1) -> tuple[str, list[str]]:
    """The subset text of one part: a line per bar ending in its bar check and number."""
    problems: list[str] = []
    end = max((e.time + e.length for e in evs), default=Fraction(0))
    changes = [(t, v) for t, k, v in tl if k == "time"] or [(Fraction(0), (4, 4))]
    starts = Bars(changes).starts(end)
    tempi = [(t, v) for t, k, v in tl if k == "tempo"]
    sig_at = {t: v for t, v in changes}
    # split multi-bar rests at the barline of a time change or of the bar a tempo mark falls in
    # (a mark inside a bar of rest goes on the next note)
    bar_set = set(starts)
    cut_times = {max(s for s in starts if s <= t) for t, _ in tempi} | set(sig_at)
    cut_times &= bar_set
    out_evs: list[Ev] = []
    for e in evs:
        if e.kind == "mrest" and e.mult > 1:
            t, left = e.time, e.length
            unit = e.dur * Fraction(1)
            pieces: list[Ev] = []
            while left > 0:
                nxt = [c for c in sorted(cut_times) if t < c < t + left]
                span = (nxt[0] - t) if nxt else left
                n = span / unit
                pieces.append(replace(e, mult=n, time=t, posts=list(e.posts) if not pieces else []))
                t += span
                left -= span
            out_evs += pieces
        else:
            out_evs.append(e)
    lines: list[str] = []
    cur: list[str] = []
    bar_i = 0  # index into starts of the current bar
    tup_open: list = []
    grace_open = None
    tempo_k = 0
    sig = None

    def close_groups(target_tup, target_grace):
        nonlocal grace_open
        if grace_open is not None and grace_open != target_grace:
            cur.append("}")
            grace_open = None
        while tup_open and (
            len(tup_open) > len(target_tup) or tup_open[-1] != target_tup[len(tup_open) - 1]
        ):
            cur.append("}")
            tup_open.pop()

    def flush_bars(t: Fraction) -> None:
        nonlocal bar_i, cur
        while bar_i + 1 < len(starts) and starts[bar_i + 1] <= t:
            if tup_open or grace_open is not None:
                problems.append(
                    f"{var}: a tuplet or grace group crosses the barline at bar {first_bar + bar_i}"
                )
            lines.append("  " + " ".join(cur) + f" |  % {first_bar + bar_i}")
            cur = []
            bar_i += 1

    for e in out_evs:
        close_groups(e.tup, e.grace)
        if not tup_open and grace_open is None:
            flush_bars(e.time)
        # the bar's time signature
        bt = starts[bar_i]
        if bt in sig_at and sig != sig_at[bt] and not cur:
            sig = sig_at[bt]
            cur.append(f"\\time {sig[0]}/{sig[1]}")
        # tempo marks up to this event
        while tempo_k < len(tempi) and tempi[tempo_k][0] <= e.time:
            words, bpm, hidden = tempi[tempo_k][1]
            s = "\\tempo"
            if words:
                s += f' "{words}"'
            if bpm:
                s += f" {bpm[0]} = {bpm[1]}"
            if hidden and not words:
                s += "  % Mutopia's MIDI tempo (the typesetter's, not printed: provisional)\n "
            cur.append(s)
            tempo_k += 1
        for p in e.posts:
            if isinstance(p, tuple) and p[1] == "tempo":
                _, _, words, bpm = p
                s = "\\tempo"
                if words:
                    s += f' "{words}"'
                if bpm:
                    s += f" {bpm[0]} = {bpm[1]}"
                cur.append(s)
            elif isinstance(p, tuple) and p[1] == "include":
                cur.append(f"% here: \\{p[2]} (its own variable)")
        # open groups
        for k in range(len(tup_open), len(e.tup)):
            n, d, _ = e.tup[k]
            cur.append(f"\\tuplet {n}/{d} {{")
            tup_open.append(e.tup[k])
        if e.grace and grace_open is None:
            cur.append(f"\\{e.grace[0]} {{")
            grace_open = e.grace
        # the event
        if e.kind == "note":
            if len(e.pitches) == 1 and not e.harm[0]:
                head = name_of(e.pitches[0])
            else:
                low_high = sorted(zip(e.pitches, e.harm, strict=True), key=lambda x: midi_of(x[0]))
                parts = [name_of(p) + ("\\harmonic" if h else "") for p, h in low_high]
                head = "<" + " ".join(parts) + ">"
            s = head + e.dur_str + e.trem
        elif e.kind == "mrest":  # whole bars: R<the bar's value>*<bars>
            bar_len = starts[bar_i + 1] - starts[bar_i]
            n = e.length / bar_len
            val = {Fraction(4): "1", Fraction(3): "2.", Fraction(2): "2", Fraction(6): "1."}[
                bar_len
            ]
            s = f"R{val}" + (f"*{n}" if n != 1 else "")
        else:
            letter = {"rest": "r", "mrest": "R", "skip": "s"}[e.kind]
            s = letter + e.dur_str
            if e.mult != 1:
                s += f"*{e.mult.numerator}" + (
                    f"/{e.mult.denominator}" if e.mult.denominator != 1 else ""
                )
        posts = [p for p in e.posts if isinstance(p, str)]
        cur.append(" ".join([s] + posts))
        if e.kind == "mrest" and e.length >= starts[bar_i + 1] - starts[bar_i]:
            # a multi-bar rest: one line for all its bars
            t_end = e.time + e.length
            b0 = first_bar + bar_i
            n = 0
            while bar_i + 1 < len(starts) and starts[bar_i + 1] <= t_end:
                bar_i += 1
                n += 1
            if starts[bar_i] != t_end:
                problems.append(f"{var}: a multi-bar rest ends inside bar {first_bar + bar_i}")
            rng = f"{b0}" if n == 1 else f"{b0}-{b0 + n - 1}"
            lines.append("  " + " ".join(cur) + f" |  % {rng}")
            cur = []
    close_groups((), None)
    flush_bars(end)
    if cur:
        lines.append("  " + " ".join(cur) + f"  % {first_bar + bar_i} (incomplete)")
        problems.append(f"{var}: ends inside bar {first_bar + bar_i}")
    return "\n".join(lines), problems


def apply_corrections(folder: Path, rel: str, text: str) -> str:
    for f, old, new, _why in CORRECTIONS:
        if f == rel:
            assert text.count(old) == 1, f"correction not found once in {rel}: {old!r}"
            text = text.replace(old, new)
    return text


def convert_movement(folder: Path, mv: int):
    rel = f"mvmt{mv}/solo.ily"
    text = apply_corrections(folder, rel, (folder / rel).read_text(encoding="utf-8"))
    defs = {}
    if mv == 1:
        defs["theCadenza"] = True
    evs, p = parse_music(text, "theSolo", defs)
    tl, length = timeline((folder / f"mvmt{mv}/global.ily").read_text(encoding="utf-8"))
    return evs, p, tl, length


def compare_midi(evs: list[Ev], midi_path: Path, track_name: str = "solo:") -> list[str]:
    """Our notes against Mutopia's MIDI of the same source: every non-grace, non-tremolo note's
    (onset, pitch) must be there, and the MIDI must have no other notes (graces and tremolos
    aside). Proves the conversion, not the edition."""
    import mido

    m = mido.MidiFile(midi_path)
    tr = next(
        t for t in m.tracks if any(x.type == "track_name" and x.name == track_name for x in t)
    )
    tpb = m.ticks_per_beat
    t, midi_notes = 0, []
    for x in tr:
        t += x.time
        if x.type == "note_on" and x.velocity > 0:
            midi_notes.append((t, x.note))  # ticks

    def tick(q: Fraction) -> int:  # tuplets' times fall between ticks: the nearest
        return round(q * tpb)

    ours = []
    skip_windows = []
    after_grace = False
    held: set[int] = set()  # pitches tied over from the note before (one note in the MIDI)
    for e in evs:
        if e.kind != "note":
            held = set()
            continue
        if e.grace or e.trem:
            skip_windows.append((tick(e.time - Fraction(1, 2)), tick(e.time + e.length)))
            after_grace = bool(e.grace)
            if e.trem:
                held = set()
            continue
        for p in e.pitches:
            if midi_of(p) in held:
                continue
            slack = tick(e.length) if after_grace else 1
            ours.append((tick(e.time), midi_of(p), e.line, tuple(e.harm), slack))
        held = {midi_of(p) for p in e.pitches} if "~" in e.posts else set()
        after_grace = False
    have = {}
    for tm, n in midi_notes:
        have.setdefault((tm, n), 0)
        have[(tm, n)] += 1
    problems = []
    for tm, n, line, harm, slack in ours:
        # within a tick; after an appoggiatura, LilyPond's MIDI starts the note late
        near = [k for k, c in have.items() if c > 0 and k[1] == n and tm - 1 <= k[0] <= tm + slack]
        if near:
            have[min(near, key=lambda k: abs(k[0] - tm))] -= 1
        elif any(harm):
            continue  # a harmonic's touched note may be absent from the MIDI
        else:
            problems.append(f"line {line}: ours {n} at {tm / tpb:.4f} q not in the MIDI")
    extra = [(tm, n) for (tm, n), c in have.items() if c > 0 for _ in range(c)]
    extra = [x for x in extra if not any(a <= x[0] <= b for a, b in skip_windows)]
    for tm, n in sorted(extra)[:40]:
        problems.append(f"MIDI note {n} at {tm / tpb:.4f} q not ours")
    return problems


HEADER = r"""% Tchaikovsky, Violin Concerto in D major, Op. 35: the solo violin part.
%
% Generated by scripts/scores/ly_relative.py from the Mutopia Project's edition (piece 466,
% Mutopia-2017/11/06-466, typeset by Will Oram from Eulenburg, 1920; public domain), the source in
% mutopia/ (data/scores/README.md). Do not edit by hand: corrections go in the script's
% CORRECTIONS and the file is regenerated.
%
% The LilyPond subset tutti.performance.score reads: absolute pitches, a bar check at every
% barline with the bar's number. Tempo marks are the score's (global.ily): the printed words, and
% the typesetter's metronome marks, which were hidden in print and only set Mutopia's MIDI
% (provisional). Marks beyond the subset's articulations: \downbow, \upbow, \glissando, \open (an
% open string) and \flageolet (a natural harmonic: both the edition's "0"), \trillflat /
% \trillsharp / \trillnatural (a trill's accidental), <a d'\harmonic> (an artificial harmonic:
% stopped a, touched d').
"""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("folder", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--midi-dir", type=Path)
    args = ap.parse_args()
    folder = args.folder
    blocks = [HEADER]
    names = {1: "vnSoloI", 2: "vnSoloII", 3: "vnSoloIII"}
    midi = {1: "tchai_op35.mid", 2: "tchai_op35-1.mid", 3: "tchai_op35-2.mid"}
    bad = 0
    for mv in (1, 2, 3):
        evs, p, tl, length = convert_movement(folder, mv)
        cut = None
        for k, e in enumerate(evs):
            if any(isinstance(x, tuple) and x[1] == "include" for x in e.posts):
                cut = k
                break
        # movement 1: up to the cadenza (the cadenza and the rest are not converted yet)
        part = evs if cut is None else evs[:cut]
        body, problems = serialize(part, tl, names[mv])
        note = ""
        if cut is not None:
            note = "\n  % the cadenza and the rest of the movement: not converted yet"
        head = f"% Movement {mv} (mvmt{mv}/solo.ily)\n{names[mv]} = {{\n  \\clef treble\n"
        blocks.append(f"{head}{body}{note}\n}}\n")
        bars = len(body.splitlines())
        print(f"movement {mv}: {len(part)} events, {bars} lines; score length {float(length)} q")
        for x in problems:
            print("  PROBLEM", x)
        bad += len(problems)
        if p.unknown:
            print("  unknown commands:", sorted(p.unknown))
            bad += 1
        for line, s in p.dropped:
            print(f"  left out of a merged voice: line {line}: {s}")
        if args.midi_dir:
            mp = compare_midi(part, args.midi_dir / midi[mv])
            if cut is not None:  # the MIDI's notes from the cadenza on are not ours yet
                t_cut = float(evs[cut].time)
                mp = [
                    x
                    for x in mp
                    if not (x.startswith("MIDI") and float(x.split(" at ")[1].split()[0]) >= t_cut)
                ]
            print(f"  against the MIDI: {len(mp)} differences")
            for x in mp[:30]:
                print("   ", x)
            bad += len(mp)
    args.out.write_text("\n".join(blocks), encoding="utf-8", newline="\n")
    print(f"-> {args.out}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
