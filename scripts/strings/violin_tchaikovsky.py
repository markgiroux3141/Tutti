r"""Tchaikovsky's Violin Concerto, Op. 35, on our violin: passages of the solo part
(``data/scores/tchaikovsky/violin_concerto/solo_violin.ly``, converted from Mutopia 466 by
``scripts/scores/ly_relative.py``) turned into the violin's ``score.Piece`` and played.

    python scripts/strings/violin_tchaikovsky.py dry PASSAGE     (the piece and its schedule)
    python scripts/strings/violin_tchaikovsky.py take PASSAGE [--seed 1] [--name NAME]

-> reports/strings/violin/tchaikovsky/<name>{,_plate}.wav, .json, .png

The bridge from the score's notes (``tutti.performance.score``) to the violin's notation
(``tutti.strings.violin.score``):
- a stroke per note unless a slur joins it to the one before (ties are one note);
- dynamics to velocity (``VELOCITY``), hairpins and "cresc." / "dim." as ramps to the next
  dynamic (or ``HAIRPIN_STEP`` when none follows);
- staccato ``.``, accent ``>``, tenuto ``t``, marcato ``mart``; a trill ``tr:AUX`` with its upper
  note the next one of the key's scale (``\trillflat`` / ``\trillsharp`` / ``\trillnatural`` move
  it); a measured tremolo ``trem:N`` (``c8:32``: 8 strokes a beat); a glissando ``gliss``; a
  natural harmonic ``harm``, an artificial one (stopped, touched a fourth above) ``aharm`` at its
  sounding pitch, two octaves over the stopped note; "con sord." to "senza sord." ``sord``;
  "pizz." to "arco" ``z``; an open string's "0" ``sul:<string>``;
- a grace note takes ``GRACE_S`` from the note before it (before the beat), in the main note's
  stroke;
- not played: bow directions (the bowing plan decides), fermatas (none in the passages so far).

How it's played (the player's choices, not the instrument's):
- ``--dots``: a dot on a note too short for the staccato's stop (``short_dot_s``: the stroke
  stops on the string after ``player.STACCATO_SHARE`` of the note, then decelerates over
  ``STACCATO_STOP_S``, which needs 0.4 d + 0.1 s < d, so d > 0.167 s) is played as a short
  détaché (``detache``, the default: the dot dropped, a stroke per note, the bow never
  stopping), off the string (``spicc``) or as a staccato anyway (``staccato``). The ear chose
  (the user, 2026-12-09, bars 368-371 A / B): détaché and spiccato "a lot cleaner" than the
  stopped staccato, though the slip counter scored all three alike (12-19 % Helmholtz);
- the passage's drone (``drone``) on its open string (``--no-open-drone``: where the fingering
  plan puts it, stopped where the hand is: the bagpipe's D4 on the G string, 3rd finger).
- ``--bars A B``: a part of the passage (its phrases clipped to it), for A / B takes.
- ``listen NAME ...``: the takes' plate files at -20 LUFS in ``listen/`` for the ear.

Tempo, phrases and the timing rules' keys are each passage's (``PASSAGES``): the edition prints
words only (Andante, ...), so the tempi are provisional.
"""

from __future__ import annotations

import argparse
import math
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "strings"))

SCORE_FILE = ROOT / "data" / "scores" / "tchaikovsky" / "violin_concerto" / "solo_violin.ly"
OUT = ROOT / "reports" / "strings" / "violin" / "tchaikovsky"

# provisional: the Méditation's levels (p 0.3, pp 0.2, più f 0.6, f 0.7) extended evenly
VELOCITY = {"ppp": 0.12, "pp": 0.2, "p": 0.3, "mp": 0.4, "mf": 0.5, "f": 0.7, "ff": 0.85,
            "fff": 0.95}  # fmt: skip
HAIRPIN_STEP = 0.15  # provisional: a hairpin's change when no dynamic ends it
GRACE_S = 0.08  # provisional: a grace note's length, taken from the note before (model knowledge)
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
OPEN = {55: "G", 62: "D", 69: "A", 76: "E"}
GRACE_MARKS = {"grace", "appoggiatura", "acciaccatura"}

PASSAGES = {
    # II, the Canzonetta's theme, con sordino: bars 12 (the upbeat D) to 34. "Andante" is all the
    # edition prints: 56 a quarter is provisional (model knowledge: recordings take ~50-60)
    "canzonetta": {
        "part": "vnSoloII",
        "bars": (12, 34),
        "tempo_bpm": 56.0,
        "scale": {7, 9, 10, 0, 2, 3, 5},  # G minor's signature (two flats): G A Bb C D Eb F
        "keys": {0: 7},  # G minor's tonic for the timing rules (provisional: no harmony read)
        # the theme's phrases (provisional, read from the cadences: 16, 20, 24, 29, 34)
        "phrases": ((12, 16), (17, 20), (21, 24), (25, 29), (30, 34)),
        "title": "Tchaikovsky, Violin Concerto, II Canzonetta, bars 12-34 (the theme, con sordino)",
    },
    # I, the first theme, Moderato assai: bars 28 (after the entrance's fermata) to 35. 80 a quarter
    # is the typesetter's hidden mark (provisional); the CNSM soloist's nine takes of bars 23-29 are
    # what the timing's random part was measured on (config/strings/violin/timing_rules.json)
    "theme": {
        "part": "vnSoloI",
        "bars": (28, 35),
        "tempo_bpm": 80.0,
        "scale": {2, 4, 6, 7, 9, 11, 1},  # D major (two sharps)
        "keys": {0: 2},
        # the theme's phrases (provisional, read from the melody: 28-31 and its answer 32-35)
        "phrases": ((28, 31), (32, 35)),
        "title": "Tchaikovsky, Violin Concerto, I, bars 28-35 (the first theme, Moderato assai)",
    },
    # III, the bagpipe tune's G major return at "Tempo I": the tune in double stops over the open D
    # in 16ths (368-375), f octaves on down bows with glissandi (376-383), the run up to E7 as a
    # natural harmonic (384-392). 155 a quarter is the typesetter's hidden mark (provisional);
    # the artificial harmonics after (393-399, with bar 398's likely typo) are left for later
    "bagpipe": {
        "part": "vnSoloIII",
        "bars": (368, 392),
        "tempo_bpm": 155.0,
        "scale": {7, 9, 11, 0, 2, 4, 6},  # G major (one sharp: global.ily's \key g \major)
        "keys": {0: 7},
        # the bagpipe's drone: the open D under the tune (provisional: model knowledge, the
        # edition marks no string; the drone is the passage's point)
        "drone": (62, "D"),
        "phrases": ((368, 375), (376, 383), (384, 392)),
        "title": "Tchaikovsky, Violin Concerto, III, bars 368-392 (double stops over the open D, "
        "octaves, the run to the E7 harmonic)",
    },
}


def name_of(m: int) -> str:
    return NAMES[m % 12] + str(m // 12 - 1)


def trill_aux(m: int, marks, scale: set[int]) -> int:
    """The trill's upper note: the scale's next note above, moved by the trill's accidental."""
    aux = next(m + k for k in (1, 2) if (m + k) % 12 in scale)
    step = aux - m
    if "trillflat" in marks and step == 2:
        aux -= 1
    elif "trillsharp" in marks and step == 1:
        aux += 1
    elif "trillnatural" in marks:  # the key's flat or sharp on the upper note taken back
        aux += 1 if step == 1 and (m + 2) % 12 not in scale else 0
    return aux


def short_dot_s() -> float:
    """The shortest note whose staccato stops before the next note starts."""
    from tutti.strings.violin import player

    return player.STACCATO_STOP_S / (1.0 - player.STACCATO_SHARE)


def build(spec: dict, bars=None, dots: str = "detache", open_drone: bool = True):
    """The passage (or ``bars`` of it) as a ``score.Piece`` (and the notes it came from)."""
    from tutti.performance.score import lilypond_movements
    from tutti.strings.violin import score as sc

    mv = lilypond_movements(SCORE_FILE.read_text(encoding="utf-8"))[spec["part"]]
    b0, b1 = bars or spec["bars"]
    bpb = float(mv.bar_beats)
    notes = [n for n in mv.unfold() if b0 <= n.bar <= b1]
    beat_s = 60.0 / spec["tempo_bpm"]
    drone = spec.get("drone") if open_drone else None
    short_s = short_dot_s()
    grace_beats = GRACE_S / beat_s
    rows = []  # (onset beats from the passage's first bar, beats, pitch, stroke, flags, marks)
    stroke = 0
    sord = pizz = False
    start = Fraction(b0 - 1) * mv.bar_beats + mv.partial
    pending_grace: list = []
    for n in notes:
        on = float(n.onset - start)
        ln = float(n.beats)
        texts = {m[5:] for m in n.marks if m.startswith("text:")}
        if any("con sord" in t for t in texts):
            sord = True
        if any("senza sord" in t for t in texts):
            sord = False
        if any(t.startswith("pizz") for t in texts):
            pizz = True
        if any(t.startswith("arco") for t in texts):
            pizz = False
        if GRACE_MARKS & set(n.marks):
            pending_grace.append(n)
            continue
        flags = []
        if "staccato" in n.marks:
            if dots == "staccato" or ln * beat_s >= short_s:
                flags.append(".")
            elif dots == "spicc":
                flags.append("spicc")
            # "detache": the dot dropped, the note its own stroke, the bow kept moving
        if "accent" in n.marks:
            flags.append(">")
        if "tenuto" in n.marks:
            flags.append("t")
        if "marcato" in n.marks:
            flags.append("mart")
        if "trill" in n.marks:
            flags.append("tr:" + name_of(trill_aux(n.midi, n.marks, spec["scale"])))
        trem = [m for m in n.marks if m.startswith("trem:")]
        if trem:
            flags.append(f"trem:{int(trem[0][5:]) // 4}")
        if "glissando" in n.marks:
            flags.append("gliss")
        if "flageolet" in n.marks:
            flags.append("harm")
        if "open" in n.marks and n.midi in OPEN:
            flags.append(f"sul:{OPEN[n.midi]}")
        elif drone and not n.chord and n.midi == drone[0]:
            flags.append(f"sul:{drone[1]}")
        if sord:
            flags.append("sord")
        if pizz:
            flags.append("z")
        pitch_midis = sorted(n.chord or (n.midi,))
        if "harmonic" in n.marks:  # an artificial harmonic: a fourth touched, two octaves up
            touch = [int(m[6:]) for m in n.marks if m.startswith("touch:")]
            stopped = min(pitch_midis)
            if touch and touch[0] - stopped != 5:
                raise ValueError(
                    f"bar {n.bar}: a harmonic touched {touch[0] - stopped} semitones up"
                )
            pitch_midis = [stopped + 24]
            flags.append("aharm")
        if not n.slurred:
            stroke += 1
        if pending_grace:  # before the beat: taken from the note before, in this note's stroke
            g_on = on - grace_beats * len(pending_grace)
            if rows and rows[-1][0] + rows[-1][1] > g_on:
                rows[-1] = (rows[-1][0], g_on - rows[-1][0], *rows[-1][2:])
            held = " ".join(f for f in flags if f in ("sord", "z"))  # the mute, pizz.
            for k, g in enumerate(pending_grace):
                rows.append((g_on + k * grace_beats, grace_beats, name_of(g.midi), stroke, held,
                             g.marks))  # fmt: skip
            pending_grace = []
        pitch = "/".join(name_of(m) for m in pitch_midis)
        rows.append((on, ln, pitch, stroke, " ".join(flags), n.marks))
    # bars: each bar's notes, a rest wherever time passes without one
    # The take starts at its first note (an upbeat is counted from its bar's start, so a passage
    # starting on one has it on a beat 0 to the timing rules); a rest inside is written per bar
    # (``"r"``: the timing rules count it in the note before, ``timing_rules.Note.rest_beats``)
    score: dict[int, list] = {}
    t = rows[0][0]
    for on, ln, pitch, st, flags, _m in rows:
        while on > t + 1e-9:  # a rest, split at the barlines
            bar = b0 + int((t + 1e-9) // bpb)
            end = min(on, (bar - b0 + 1) * bpb)
            score.setdefault(bar, []).append(("r", end - t, st, ""))
            t = end
        bar = b0 + int((on + 1e-9) // bpb)
        score.setdefault(bar, []).append((pitch, ln, st, flags))
        t = on + ln
    dyn = dynamics(rows, b0, bpb)
    phrases = tuple((max(a, b0), min(b, b1)) for a, b in spec["phrases"] if a <= b1 and b >= b0)
    pc = sc.Piece(
        sorted(score.items()),
        dyn,
        spec["tempo_bpm"],
        {},
        phrases,
        0.0,
        0.06,  # the Méditation's swell on long notes (provisional there too)
        0.9,
        {},
        bpb,
    )
    return pc, rows


def dynamics(rows, b0: int, bpb: float) -> list:
    """(bar, beat, velocity) breakpoints: a step at each dynamic, ramps over hairpins."""
    pts: list = []

    def at(on: float) -> tuple[int, float]:
        bar = b0 + int((on + 1e-9) // bpb)
        return bar, on - (bar - b0) * bpb

    # grace notes before the first main note take its dynamic (else mf: provisional)
    main = next((r for r in rows if not GRACE_MARKS & set(r[5])), rows[0])
    first = [m[4:] for m in main[5] if m.startswith("dyn:") and m[4:] in VELOCITY]
    level = VELOCITY[first[0] if first else "mf"]
    pts.append((*at(rows[0][0]), level))
    ramp = None  # (onset, from level, direction)
    for on, _ln, _p, _st, _f, marks in rows:
        dyn = [m[4:] for m in marks if m.startswith("dyn:") and m[4:] in VELOCITY]
        texts = {m[5:] for m in marks if m.startswith("text:")}
        ends = "hairpin:end" in marks or dyn or "hairpin:<" in marks or "hairpin:>" in marks
        if ramp is not None and ends and on > ramp[0]:
            target = VELOCITY[dyn[0]] if dyn else min(max(ramp[1] + ramp[2] * HAIRPIN_STEP, 0.1), 1)
            pts.append((*at(ramp[0]), ramp[1]))
            pts.append((*at(on), target))
            level, ramp = target, None
        if dyn:
            new = VELOCITY[dyn[0]]
            if level is not None and new != level:
                pts.append((*at(on - 1e-3), level))
            pts.append((*at(on), new))
            level = new
        if level is None:
            level = VELOCITY["mf"]  # provisional: no dynamic yet
            pts.append((*at(on), level))
        up = "hairpin:<" in marks or any(t.startswith("cresc") for t in texts)
        down = "hairpin:>" in marks or any(t.startswith("dim") for t in texts)
        if up or down:
            ramp = (on, level, 1 if up else -1)
    last = rows[-1][0] + rows[-1][1]
    if ramp is not None:
        pts.append((*at(ramp[0]), ramp[1]))
        level = min(max(ramp[1] + ramp[2] * HAIRPIN_STEP, 0.1), 1)
    pts.append((*at(last), level))
    pts.sort(key=lambda p: (p[0], p[1]))
    return pts


def main() -> None:
    import json

    import violin_meditation as vm

    if len(sys.argv) > 1 and sys.argv[1] == "listen":
        listen(sys.argv[2:])
        return
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("what", choices=("dry", "take"))
    ap.add_argument("passage", choices=sorted(PASSAGES))
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--name", default=None)
    ap.add_argument("--timing-rules", default="elman_1919", help="the timing rules' style, or none")
    ap.add_argument("--timing-noise", choices=("none", "style", "white"), default="none",
                    help="the timing's random part: the CNSM soloist's measured 8 %% a note, "
                    "drifting (style) or each note its own (white)")  # fmt: skip
    ap.add_argument("--bars", type=int, nargs=2, default=None, help="a part of the passage")
    ap.add_argument("--dots", choices=("detache", "spicc", "staccato"), default="detache",
                    help="a dot on a note too short for the staccato's stop")  # fmt: skip
    ap.add_argument("--open-drone", action=argparse.BooleanOptionalAction, default=True,
                    help="the passage's drone on its open string")  # fmt: skip
    args = ap.parse_args()
    spec = PASSAGES[args.passage]
    bars = tuple(args.bars) if args.bars else spec["bars"]
    pc, rows = build(spec, bars, args.dots, args.open_drone)
    bars = (pc.score[0][0], bars[1])  # from a leading grace's bar (before the passage's first)
    if args.timing_rules != "none":
        trules = vm.rules_timing(
            pc, bars, args.timing_rules, None, args.timing_noise, args.seed, spec["keys"]
        )
    else:
        trules = None
    if args.what == "dry":
        from tutti.strings.violin import score as sc

        for bar, content in pc.score:
            print(bar, " ".join(f"{p}:{float(b):.3g}:{s}{(':' + f) if f else ''}"
                                for p, b, s, f in content))  # fmt: skip
        print("dynamics:", [(b, round(bt, 2), v) for b, bt, v in pc.dynamics])
        sch = sc.schedule(pc, bars)
        print(f"{len(sch.notes)} notes, {len(sch.strokes)} strokes, trills {len(sch.trills)}, "
              f"{sch.notes[-1][1]:.1f} s of music; muted {sc.muted_spans(sch.notes)}")  # fmt: skip
        return
    vm.BOWING = True  # the bowing plan's directions (the Air's and the Méditation's default)
    vm.play(
        pc,
        bars,
        args.name or args.passage,
        OUT,
        seed=args.seed,
        extra={
            "piece": spec["title"],
            "source": "data/scores/tchaikovsky/violin_concerto/solo_violin.ly (Mutopia 466)",
            "tempo_bpm": spec["tempo_bpm"],
            "timing_rules": trules,
            "velocity": VELOCITY,
            "grace_s": GRACE_S,
            "dots": args.dots,
            "short_dot_s": short_dot_s(),
            "open_drone": args.open_drone,
        },
    )
    print(json.dumps({"out": str(OUT / (args.name or args.passage))}))


def listen(names: list[str]) -> None:
    """The takes' plate files at -20 LUFS (``common.LUFS_TARGET``) in ``OUT/listen/``."""
    import soundfile as sf

    from tutti.core import common

    (OUT / "listen").mkdir(parents=True, exist_ok=True)
    for name in names:
        x, fs = sf.read(OUT / f"{name}_plate.wav", dtype="float64")
        if fs != common.FS:
            raise ValueError(f"{name}: {fs} Hz, not {common.FS}")
        y = x * common.loudness_gain(x)
        peak = float(abs(y).max())
        if peak > 0.99:  # never clip a file: lower it and say so
            y *= 0.99 / peak
            print(f"{name}: lowered {20 * math.log10(0.99 / peak):.1f} dB")
        sf.write(OUT / "listen" / f"{name}.wav", y.astype("float32"), fs, subtype="FLOAT")
        print(f"listen/{name}.wav")


if __name__ == "__main__":
    main()
