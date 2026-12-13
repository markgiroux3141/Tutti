"""The violin flags dialect (``tutti.strings.violin.score.Piece``) in and out of the score format
(docs/orchestration/SCORE_FORMAT.md "The other dialects"): the importer's proof that the
existing repertoire fits.

A ``Piece`` is already played: velocities, stroke numbers, per-note flags. Its notes become the
written layer (pitches, values, slurs for the shared strokes, the marks a score prints) and the
rest the extended layer: per-note fields inline (``@{ stroke=spiccato }``), the dynamics as level
breakpoints (``12@1/2 level=0.4``), the tempo and the Piece's settings as whole-part edits,
phrases and sections at their bars, ``Piece.slides`` passages as ``@span{ slide=auto }``. A bar
whose notes don't fill ``beats_per_bar`` gets its own ``\\time``; an excerpt keeps its bar numbers
(``first_bar=``). ``to_piece`` reads it back through the crate (``tutti.score``).
"""

from __future__ import annotations

import re
from fractions import Fraction
from pathlib import Path

from tutti import score as ts

STEPS = "CDEFGAB"
ACC_LY = {"": "", "#": "is", "##": "isis", "b": "es", "bb": "eses"}
ALTER_NAME = {0: "", 1: "#", 2: "##", -1: "b", -2: "bb"}

# written marks: flag -> the mark after the note (LilyPond)
WRITTEN = {".": "-.", ">": "->", "t": "--", "+": "-+", "harm": "\\flageolet",
           "snap": "\\snappizzicato", "gliss": "\\glissando"}  # fmt: skip
NATIVE = {"staccato": ".", "accent": ">", "tenuto": "t", "stopped": "+", "flageolet": "harm",
          "snappizzicato": "snap", "glissando": "gliss"}  # fmt: skip
# bare flags as extended fields
FIELDS = {
    "mart": ("stroke", "martele"),
    "spicc": ("stroke", "spiccato"),
    "ric": ("stroke", "ricochet"),
    "z": ("stroke", "pizz"),
    "clb": ("stroke", "battuto"),
    "clt": ("stroke", "tratto"),
    "trem": ("trem", "unmeasured"),
    "aharm": ("harmonic", "artificial"),
    "pont": ("contact", "ponticello"),
    "tasto": ("contact", "tasto"),
    "flaut": ("contact", "flautando"),
    "sord": ("mute", "on"),
    "mvib": ("vib", "molto"),
    "nvib": ("vib", "non"),
    "port": ("slide", "port"),
    "noport": ("slide", "none"),
}
FIELD_FLAG = {v: k for k, v in FIELDS.items()}
DEFAULTS = {"rubato": 0.0, "swell_vel": 0.0, "swell_min_s": 0.9, "trill_start": "main"}


class Unfit(ValueError):
    """The Piece uses something the format can't hold exactly."""


def ly_pitch(name: str) -> str:
    """'Bb5' -> "bes''" (scientific octave, the written spelling kept)."""
    m = re.fullmatch(r"([A-G])(##|#|bb|b|)(-?\d)", name)
    if not m:
        raise Unfit(f"a pitch {name!r}")
    step, acc, octave = m.group(1).lower(), ACC_LY[m.group(2)], int(m.group(3))
    if acc.startswith("es") and step in "ea":
        acc = acc[1:]  # es, as (LilyPond's own)
    marks = "'" * (octave - 3) if octave >= 3 else "," * (3 - octave)
    return step + acc + marks


def name_of(p: dict) -> str:
    """The crate's pitch {step, alter, octave} -> 'Bb5'."""
    return f"{p['step']}{ALTER_NAME[p['alter']]}{p['octave']}"


def ly_name(ly: str) -> str:
    """A LilyPond pitch (an edit's value) -> 'Bb5'."""
    m = re.fullmatch(r"([a-g])((?:is|es|s)*)([',]*)", ly)
    if not m:
        raise Unfit(f"a pitch {ly!r}")
    acc, alter = m.group(2), 0
    if m.group(1) in "ea" and acc.startswith("s"):  # as, es: LilyPond's short flats
        acc, alter = acc[1:], -1
    alter += acc.count("is") - acc.count("es")
    octave = 3 + m.group(3).count("'") - m.group(3).count(",")
    return f"{m.group(1).upper()}{ALTER_NAME[alter]}{octave}"


def frac(x: float) -> Fraction:
    return Fraction(x).limit_denominator(1 << 12)


def ly_dur(beats: float) -> str:
    """A value in quarters: a written value if one is exact, else a quarter times a ratio."""
    q = frac(beats)
    if q <= 0:
        raise Unfit(f"a note of {beats} beats")
    for base in (1, 2, 4, 8, 16, 32, 64, 128):
        for dots in range(4):
            if Fraction(4, base) * (2 - Fraction(1, 2**dots)) == q:
                return f"{base}{'.' * dots}"
    return f"4*{q.numerator}" + (f"/{q.denominator}" if q.denominator > 1 else "")


def time_sig(beats: float) -> str:
    q = frac(beats)
    for den in (4, 8, 16, 32, 64):
        n = q * den / 4
        if n.denominator == 1 and n > 0:
            return f"{n.numerator}/{den}"
    raise Unfit(f"a bar of {beats} quarters")


def value(v) -> str:
    """A field's value as text (floats exact: Python's repr round-trips)."""
    if isinstance(v, Fraction):
        return str(v)
    s = repr(v) if isinstance(v, float) else str(v)
    return f'"{s}"' if re.search(r'[\s"{}%=]', s) or not s else s


def marks_of(flags: str) -> list[str]:
    from tutti.strings.violin.score import marks

    return marks(flags)


def note_text(name: str, beats: float, flags: str, extra: dict, slur: str = "") -> str:
    """One note or chord (or rest) with its marks, slur and fields; returns the text."""
    dur = ly_dur(beats)
    if name == "r":
        if flags.strip() or extra:
            raise Unfit(f"a rest with flags {flags!r} {extra}")
        return f"r{dur}"
    names = name.split("/")
    head = ly_pitch(names[0]) if len(names) == 1 else "<" + " ".join(map(ly_pitch, names)) + ">"
    post, fields = [], dict(extra)

    def put(k, v):
        if k in fields:
            raise Unfit(f"two values for {k} on {name} ({flags!r})")
        fields[k] = v

    for m in marks_of(flags):
        parts = m.split(":")
        head_mark, args = parts[0], parts[1:]
        if m in WRITTEN:
            post.append(WRITTEN[m])
        elif m in FIELDS:
            put(*FIELDS[m])
        elif head_mark == "trem" and len(args) == 1:
            put("trem_per_beat", args[0])
        elif head_mark == "tr" and len(args) <= 2:
            post.append("\\trill")
            if args:
                put("trill_aux", ly_pitch(args[0]))
            if len(args) == 2:
                put("trill_per_beat", args[1])
        elif head_mark == "ftrem" and 1 <= len(args) <= 2:
            put("ftrem", ly_pitch(args[0]))
            if len(args) == 2:
                put("ftrem_per_beat", args[1])
        elif head_mark == "sul" and len(args) == 1:
            put("string", args[0])
        elif head_mark == "hgliss" and len(args) == 1:
            put("hgliss", ly_pitch(args[0]))
        else:
            raise Unfit(f"a flag {m!r}")
    text = head + dur + "".join(post) + slur
    if fields:
        text += "@{ " + " ".join(f"{k}={value(v)}" for k, v in fields.items()) + " }"
    return text


def to_text(piece, part: str = "vn", instrument: str = "violin", kind: str = "solo") -> str:
    """A Piece as score text (raises Unfit for what doesn't fit exactly)."""
    rows = [(bar, content) for bar, content in piece.score]
    if not rows:
        raise Unfit("an empty piece")
    bars = [b for b, _ in rows]
    if bars != list(range(bars[0], bars[0] + len(bars))):
        raise Unfit(f"bars not consecutive: {bars[:3]}...")
    bpb = piece.beats_per_bar
    # the strokes: each stroke's notes one run (rests between allowed), slurred when 2 or more
    notes = [(bar, i, st) for bar, content in rows for i, (nm, _b, st, _f) in enumerate(content)
             if nm != "r"]  # fmt: skip
    runs: list[list] = []
    for nt in notes:
        if runs and runs[-1][0][2] == nt[2]:
            runs[-1].append(nt)
        else:
            if any(r[0][2] == nt[2] for r in runs):
                raise Unfit(f"stroke {nt[2]} split by another")
            runs.append([nt])
    slur = {}
    for r in runs:
        if len(r) > 1:
            slur[r[0][:2]] = "("
            slur[r[-1][:2]] = ")"
    vib = dict(piece.vibrato or {})
    vib_default = vib.pop("default", None)
    timing = dict(piece.timing or {})
    for key in list(vib) + list(timing):
        b, i = key
        if dict(rows).get(b) is None or i >= len(dict(rows)[b]) or dict(rows)[b][i][0] == "r":
            raise Unfit(f"a recording's value on no note: {key}")
    # slides passages as spans over whole bars
    passage = {}
    for b0, b1, how in piece.slides:
        for b in range(b0, b1 + 1):
            if b in passage:
                raise Unfit("overlapping slide passages")
            passage[b] = {"on": "auto", "off": "none"}[how]
    lines = []
    open_span = None
    regular = True
    # a short first bar is an upbeat (a passage's grace notes before its first downbeat)
    first_len = sum(nt[1] for nt in rows[0][1])
    upbeat = len(rows) > 1 and first_len < bpb - 1e-9
    if upbeat:
        lines.append(f"  \\partial {ly_dur(first_len)}")
    for k, (bar, content) in enumerate(rows):
        length = sum(nt[1] for nt in content)
        here = []
        odd = abs(length - bpb) > 1e-9 and not (upbeat and k == 0)
        if odd:
            regular = False
            here.append(f"\\time {time_sig(length)}")
        for i, (nm, beats, _st, flags) in enumerate(content):
            extra = {}
            if (bar, i) in vib:
                extra.update(zip(("vib_hz", "vib_cents", "vib_rise_s"), vib[(bar, i)], strict=True))
            if (bar, i) in timing:
                extra.update(zip(("on_s", "end_s"), timing[(bar, i)], strict=True))
            here.append(note_text(nm, beats, flags, extra, slur.get((bar, i), "")))
        if odd:
            here.append(f"\\time {time_sig(bpb)}")
        body = " ".join(here) + " |"
        span = passage.get(bar)
        if span != open_span:
            if open_span is not None:
                lines.append("}")
            if span is not None:
                lines.append(f"@span{{ slide={span} }} {{")
            open_span = span
        lines.append("  " + body + f"  % {bar}")
    if open_span is not None:
        lines.append("}")
    first_full = bars[0] + 1 if upbeat else bars[0]
    attrs = f" first_bar={first_full}" if first_full != 1 else ""
    out = [
        "\\tutti {",
        f'  format = "{ts_format()}"',
        f"  part {part} {instrument} {kind}{attrs}",
        "}",
        "",
        f"{part} = {{",
        f"  \\time {time_sig(bpb)}",
        *lines,
        "}",
        "",
        f"\\edits {part} {{",
        f"  * tempo_bpm={value(float(piece.tempo_bpm))}",
    ]
    if not regular:
        out.append(f"  * x-beats_per_bar={value(float(bpb))}")
    for k, d in DEFAULTS.items():
        v = getattr(piece, k)
        if v != d:
            out.append(f"  * {k}={value(v)}")
    if vib_default is not None:
        out.append("  * " + " ".join(
            f"{k}={value(v)}" for k, v in zip(("vib_hz", "vib_cents", "vib_rise_s"), vib_default,
                                              strict=True)))  # fmt: skip
    for b, bt, v in piece.dynamics:
        out.append(f"  {b}@{frac(bt)} level={value(float(v))}")
    for b, f in piece.rall.items():
        out.append(f"  {b}@0 rall={value(float(f))}")
    for b0, b1 in piece.phrases:
        out.append(f"  {b0}@0 phrase={b1}")
    for name, rng in piece.sections.items():
        b0, b1 = rng
        out.append(f'  {b0}@0 section="{name}:{b1}"')
    out.append("}")
    return "\n".join(out) + "\n"


def ts_format() -> str:
    return "tutti-score 1.0"


def to_piece(path: str | Path, part: str = "vn"):
    """A score (the flags dialect's subset) back into a Piece."""
    from tutti.strings.violin.score import Piece

    mv = ts.unfold(path, part)
    errors = [f for f in mv["findings"] if f["level"] == "error"]
    if errors or mv["bar_errors"]:
        raise Unfit(f"{errors} {mv['bar_errors']}")
    whole = {f["attr"]["key"]: f["attr"].get("value") for f in mv["whole_part"]}
    bpb_q = Fraction(mv["meter"][0][1])
    bpb = float(whole["x-beats_per_bar"]) if "x-beats_per_bar" in whole else float(bpb_q)
    # the notes back by bar, rests from the gaps between them (their written positions)
    rows: dict[int, list] = {}
    offset = mv["bar_offset"]
    meter = [(Fraction(s), Fraction(ln), b) for s, ln, b in mv["meter"]]

    def bar_span(t: Fraction) -> tuple[int, Fraction]:
        """The printed bar at t and where it ends (an upbeat ends where bar 1 starts)."""
        k = max(i for i, m in enumerate(meter) if m[0] <= t)
        s, ln, b = meter[k]
        nxt = meter[k + 1][0] if k + 1 < len(meter) else None
        j = 0 if b == 0 else int((t - s) // ln)
        end = nxt if b == 0 else s + ln * (j + 1)
        if nxt is not None:
            end = min(end, nxt)
        return b + j + offset, end

    vibrato, timing, passages = {}, {}, {}
    stroke = 0
    t = Fraction(0)
    for n in mv["notes"]:
        on = Fraction(n["wpos"])
        while t < on:  # a rest: to the note or the barline
            b, bar_end = bar_span(t)
            end = min(on, bar_end)
            rows.setdefault(b, []).append(["r", float(end - t), stroke, ""])
            t = end
        bar = n["address"][0]
        if not n["slurred"]:
            stroke += 1
        names = [name_of(p) for p, _h in n.get("members", [])] or [name_of(n["pitch"])]
        name = "/".join(reversed(names))  # low to high
        flags, fields = [], {}
        for f in n.get("fields", []):
            k, v = f["attr"]["key"], f["attr"].get("value")
            if k == "slide" and f["origin"]["kind"] == "span":
                passages[bar] = v
                continue
            fields[k] = v
        for m in sorted(n["marks"]):
            if m in NATIVE:
                flags.append(NATIVE[m])
            elif m == "trill":
                tr = "tr"
                if "trill_aux" in fields:
                    tr += ":" + ly_name(fields.pop("trill_aux"))
                if "trill_per_beat" in fields:
                    tr += ":" + fields.pop("trill_per_beat")
                flags.append(tr)
            elif not m.startswith(("dyn:", "tempo:", "text:")):
                raise Unfit(f"a mark {m!r} the flags dialect hasn't")
        if "trem_per_beat" in fields:
            flags.append("trem:" + fields.pop("trem_per_beat"))
        if "ftrem" in fields:
            ft = "ftrem:" + ly_name(fields.pop("ftrem"))
            if "ftrem_per_beat" in fields:
                ft += ":" + fields.pop("ftrem_per_beat")
            flags.append(ft)
        if "string" in fields:
            flags.append("sul:" + fields.pop("string"))
        if "hgliss" in fields:
            flags.append("hgliss:" + ly_name(fields.pop("hgliss")))
        index = len(rows.get(bar, []))
        if {"vib_hz", "vib_cents", "vib_rise_s"} <= set(fields):
            vibrato[(bar, index)] = tuple(
                float(fields.pop(k)) for k in ("vib_hz", "vib_cents", "vib_rise_s")
            )
        if {"on_s", "end_s"} <= set(fields):
            timing[(bar, index)] = (float(fields.pop("on_s")), float(fields.pop("end_s")))
        for k, v in fields.items():
            if (k, v) not in FIELD_FLAG:
                raise Unfit(f"a field {k}={v} the flags dialect hasn't")
            flags.append(FIELD_FLAG[(k, v)])
        rows.setdefault(bar, []).append(
            [name, float(Fraction(n["beats"])), stroke, " ".join(flags)]
        )
        t = on + Fraction(n["beats"])
    score = [(b, [tuple(r) for r in rows[b]]) for b in sorted(rows)]
    dynamics, rall, phrases, sections = [], {}, [], {}
    for a in mv["at_edits"]:
        for f in a["fields"]:
            k, v = f["attr"]["key"], f["attr"].get("value")
            beat = Fraction(a["beat"])
            if k == "level":
                dynamics.append((a["bar"], beat.numerator if beat.denominator == 1 else float(beat),
                                 float(v)))  # fmt: skip
            elif k == "rall":
                rall[a["bar"]] = float(v)
            elif k == "phrase":
                phrases.append((a["bar"], int(v)))
            elif k == "section":
                nm, b1 = v.rsplit(":", 1)
                sections[nm] = (a["bar"], int(b1))
            else:
                raise Unfit(f"a position's field {k}")
    slides, run = [], None
    for b in sorted(passages):
        how = {"auto": "on", "none": "off"}[passages[b]]
        if run and run[1] == b - 1 and run[2] == how:
            run[1] = b
        else:
            run = [b, b, how]
            slides.append(run)
    vib_default = None
    if {"vib_hz", "vib_cents", "vib_rise_s"} <= set(whole):
        vib_default = tuple(float(whole[k]) for k in ("vib_hz", "vib_cents", "vib_rise_s"))
    if vib_default is not None:
        vibrato["default"] = vib_default
    pc = Piece(score, dynamics, float(whole["tempo_bpm"]), rall, tuple(phrases),
               beats_per_bar=bpb, sections=sections)  # fmt: skip
    for k, d in DEFAULTS.items():
        if k in whole:
            setattr(pc, k, type(d)(whole[k]))
    pc.vibrato = vibrato or None
    pc.timing = timing or None
    pc.slides = tuple(tuple(s) for s in slides)
    return pc


def normalized(piece) -> dict:
    """What the player reads of a Piece, for comparing two: strokes as their partition (the
    numbers renamed by first use; a rest's number ignored), flags as sorted marks, chords low to
    high, values as exact fractions; a bar's consecutive rests as one, the rests after the last
    note dropped (they only pass time after it); a recording's values keyed by the note's place
    among its bar's notes."""
    from tutti.strings.violin.score import midi

    rename: dict = {}
    score = []
    key_of = {}  # (bar, index with rests) -> (bar, index among notes)
    for bar, content in piece.score:
        row: list = []
        k = 0
        for i, (nm, beats, st, flags) in enumerate(content):
            if nm == "r":
                if row and row[-1][0] == "r":
                    row[-1] = ("r", row[-1][1] + frac(beats), None, ())
                else:
                    row.append(("r", frac(beats), None, ()))
                continue
            key_of[(bar, i)] = (bar, k)
            k += 1
            st = rename.setdefault(st, len(rename))
            nm = "/".join(sorted(nm.split("/"), key=midi))
            row.append((nm, frac(beats), st, tuple(sorted(marks_of(flags)))))
        score.append((bar, row))
    while score and (not score[-1][1] or score[-1][1][-1][0] == "r"):
        bar, row = score.pop()
        if row and row[-1][0] == "r":
            row = row[:-1]
        if row:
            score.append((bar, row))

    def keyed(d):
        if not d:
            return None
        return {(k if k == "default" else key_of[k]): tuple(v) for k, v in d.items()}

    slides, run = [], None
    for b0, b1, how in sorted(piece.slides):
        if run and run[1] + 1 == b0 and run[2] == how:
            run[1] = b1
        else:
            run = [b0, b1, how]
            slides.append(run)
    return {
        "score": score,
        "dynamics": [(b, frac(bt), v) for b, bt, v in piece.dynamics],
        "tempo_bpm": float(piece.tempo_bpm),
        "rall": {b: float(f) for b, f in piece.rall.items()},
        "phrases": [tuple(p) for p in piece.phrases],
        "rubato": piece.rubato,
        "swell_vel": piece.swell_vel,
        "swell_min_s": piece.swell_min_s,
        "sections": {k: tuple(v) for k, v in piece.sections.items()},
        "beats_per_bar": float(piece.beats_per_bar),
        "trill_start": piece.trill_start,
        "timing": keyed(piece.timing),
        "vibrato": keyed(piece.vibrato),
        "slides": [tuple(s) for s in slides],
    }
