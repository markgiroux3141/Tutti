"""How a loud note comes in: the Serenade's first three bars on the violin and the viola, the
attacks softened three ways, for the ear (dry, no room).

The user (2026-12-14, on the Serenade's opening in the room): the violins' and violas' attacks
are abrupt; "have it swell into these powerful notes a little more gradually". Three things
make a note's start here, each a field of the score format (so each file is the same score with
other `\\edits` lines):

- the printed accents (bars 1-2's first three notes): the bow's force x 1.6 at the start and
  the level raised 0.12 over the first 0.15 s (`player.ACCENT_BITE`, the style's `accent_vel`);
- the bow's acceleration into the note (`attack_x`: a factor on the player's rule, at f
  4 m/s^2 from rest and 7.6 m/s^2 at a bow change);
- the level through the note (`level` points: the player's own dynamic per sample, the bow's
  speed, force and place together), here from mp at the note's start up to f.

    uv run python scripts/strings/attack_swell_listen.py

-> reports/strings/gestures/swell/: `<instrument>_<n>_<variant>.wav`, each at -20 LUFS, and
`rise.json`: per file the time each long note takes from its start to half and to 90 % of its
own level (the envelope of the take, 10 ms).
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path

import numpy as np
import soundfile as sf

from tutti.core.common import REPO

OUT = REPO / "reports" / "strings" / "gestures" / "swell"
TUTTI = REPO / "target" / "release" / "tutti.exe"
HEAD = '\\clef {clef} \\key c \\major \\time 6/8 \\tempo "Andante non troppo" 8 = 126'
# data/scores/tchaikovsky/serenade_strings/opening.ly, bars 1-3: the notes, each bar's onsets
# in quarters (a tied note once) with the note's length, and the take's seed in the Serenade
PARTS = {
    "violin": {
        "clef": "treble",
        "seed": 1,
        "last": "3.3",
        "notes": "c'''4.\\f-> <c'' b''>4.-> |\n  <c'' a''>4.-> <c'' g''>8 <c'' a''>8 c'''8 |\n"
        "  <g' g''>4. ~ <g' g''>4 f''8 |",
        "onsets": [
            [(Fraction(0), Fraction(3, 2)), (Fraction(3, 2), Fraction(3, 2))],
            [
                (Fraction(0), Fraction(3, 2)),
                (Fraction(3, 2), Fraction(1, 2)),
                (Fraction(2), Fraction(1, 2)),
                (Fraction(5, 2), Fraction(1, 2)),
            ],
            [(Fraction(0), Fraction(5, 2)), (Fraction(5, 2), Fraction(1, 2))],
        ],
    },
    "viola": {
        "clef": "alto",
        "seed": 3,
        "last": "3.2",
        "notes": "<c' e'>4.\\f-> <c' e'>4.-> |\n  <c' f'>4.-> c'8 c'8 <g g'>8 |\n"
        "  <g d'>4. <b d'>4. |",
        "onsets": [
            [(Fraction(0), Fraction(3, 2)), (Fraction(3, 2), Fraction(3, 2))],
            [
                (Fraction(0), Fraction(3, 2)),
                (Fraction(3, 2), Fraction(1, 2)),
                (Fraction(2), Fraction(1, 2)),
                (Fraction(5, 2), Fraction(1, 2)),
            ],
            [(Fraction(0), Fraction(3, 2)), (Fraction(3, 2), Fraction(3, 2))],
        ],
    },
}
QUARTER_S = 2 * 60 / 126
LEAD_S = 0.3  # the session's lead-in before the first note (tutti-session lower::LEAD_S)
F, MP = 0.7, 0.4  # config/styles/strings/default.json "levels"
# a swell's rise in quarters (1/8: 0.12 s, 1/4: 0.24 s); an eighth note's is 1/8 at most, and
# the level falls back over a note's last 1/32 (30 ms), into the bow change. design: the
# sizes are for the ear to choose between.
SHORT_RISE = Fraction(1, 8)
FALL = Fraction(1, 32)
# variant -> (accents kept, attack_x, the swell's rise in quarters)
VARIANTS = {
    "1_as_it_is": (True, None, None),
    "2_no_accents": (False, None, None),
    "3_bow_half_as_fast": (False, 0.5, None),
    "4_bow_a_quarter_as_fast": (False, 0.25, None),
    "5_swell_120ms": (False, None, Fraction(1, 8)),
    "6_swell_240ms": (False, None, Fraction(1, 4)),
}


def edits(part: dict, accents: bool, attack_x: float | None, rise: Fraction | None) -> str:
    """The `\\edits` lines of a variant."""
    lines = []
    fields = ([] if accents else ["-accent"]) + ([f"attack_x={attack_x}"] if attack_x else [])
    if fields:
        lines.append(f"  1.1-{part['last']} " + " ".join(fields))
    if rise is not None:
        for bar, notes in enumerate(part["onsets"], start=1):
            for at, length in notes:
                up = min(rise, SHORT_RISE) if length <= Fraction(1, 2) else rise
                lines.append(f"  {bar}@{at} level={MP}")
                lines.append(f"  {bar}@{at + up} level={F}")
                lines.append(f"  {bar}@{at + length - FALL} level={F}")
    return "\\edits p {\n" + "\n".join(lines) + "\n}\n" if lines else ""


def score(part: dict, variant: str) -> str:
    head = HEAD.format(clef=part["clef"])
    text = '\\tutti {\n  format = "tutti-score 1.0"\n  title = "Sketch: how a loud note comes in"\n'
    text += f"  part p {part['instrument']} solo\n}}\n\np = {{\n  {head}\n  {part['notes']}\n}}\n\n"
    return text + edits(part, *VARIANTS[variant])


def rise_ms(path: Path, part: dict) -> dict:
    """Per long note (a dotted quarter or more): ms from its written start to half and to 90 %
    of its own level (the median of its middle half), from the take's 10 ms envelope."""
    x, fs = sf.read(path, dtype="float64")
    w = int(0.01 * fs)
    env = np.sqrt(np.convolve(x**2, np.ones(w) / w, mode="same"))
    half, most = [], []
    for bar, notes in enumerate(part["onsets"]):
        for at, length in notes:
            if length < Fraction(3, 2):
                continue
            t0 = LEAD_S + (3 * bar + float(at)) * QUARTER_S
            n = float(length) * QUARTER_S
            a, b = int(t0 * fs), int((t0 + n) * fs)
            level = float(np.median(env[a + (b - a) // 4 : b - (b - a) // 4]))
            seg = env[a:b]
            half.append(float(np.argmax(seg >= 0.5 * level)) / fs * 1e3)
            most.append(float(np.argmax(seg >= 0.9 * level)) / fs * 1e3)
    return {"to_half_ms": [round(v) for v in half], "to_90_ms": [round(v) for v in most]}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = {}
    with tempfile.TemporaryDirectory() as tmp:
        for instrument, part in PARTS.items():
            part = {**part, "instrument": instrument}
            for variant in VARIANTS:
                ly = Path(tmp) / f"{instrument}_{variant}.ly"
                ly.write_text(score(part, variant), encoding="utf-8", newline="\n")
                wav = OUT / f"{instrument}_{variant}.wav"
                cmd = [str(TUTTI), "render", str(ly), "--part", "p", "-o", str(wav)]
                cmd += ["--knobs", json.dumps({"seed": part["seed"]})]
                done = subprocess.run(cmd, capture_output=True, text=True, cwd=REPO, check=False)
                if done.returncode != 0:
                    raise SystemExit(f"{wav.name}: {done.stderr.strip()}\n{ly.read_text('utf-8')}")
                rows[wav.name] = rise_ms(wav, part)
                r = rows[wav.name]
                print(f"{wav.name}: to half {r['to_half_ms']} ms, to 90 % {r['to_90_ms']} ms")
                print("  " + done.stdout.strip().replace("\n", "\n  "), flush=True)
    text = json.dumps(rows, indent=2) + "\n"
    (OUT / "rise.json").write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
