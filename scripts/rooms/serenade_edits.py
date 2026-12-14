"""The Serenade's opening as the user asked for it played: writes the score's sidecar of edits.

The score (data/scores/tchaikovsky/serenade_strings/opening.ly) stays as printed; how it is
played is `opening.edits.ly` beside it, which the session reads with the score. This script
writes that file from the score's own notes and levels (`tutti view`), so it is generated:
change the rules here, never the file.

The user (2026-12-14), on the opening in the room: the violins' and violas' attacks are abrupt,
"have it swell into these powerful notes a little more gradually" (the cellos and the bass
fine); then, on reports/strings/gestures/swell/: "I do like 6. I think the very first note of
the piece though should keep it's accent, it's just about smoothing the rest out and not having
it so choppy sounding." Then, on the room recording played that way (with the return softer,
which the user took back: "let's keep to the original dynamics for this"): "the swell amount
should be varied based on how fast the notes are being played in succession. The descending
notes in the beginning sound good at this swell, but then there's some notes that ascend a bit
faster so thosed notes should probably attack a little faster. Also, if each held note is
exactly at one dynamic, we should try varying that, have the music breath a little more
dynamically as if they're flowing with it." And on that, the third recording: "everything
sounds good".

The rules (every size is design, kept by the user's ear):

- **The swell** (the violins and the viola; the listening set's file 6 on the long notes): a
  note the bow starts comes in under its level and grows to it, then falls back over its last
  30 ms into the next bow start; its printed accent is taken off. On a note of the pulse (a
  dotted quarter, `LONG`) or longer: from `START` of its level, over `RISE` (0.24 s). **A
  quicker note comes in quicker**: the rise in proportion to the note's length (an eighth
  0.08 s), the start nearer its level by the square root of it (an eighth from 0.75).
- Not swelled: the piece's first note (it keeps its accent and its own start), the last
  chord (a chord's roll is its own start), the cello and the bass (the user: fine as they
  were).
- **The breath** (all five parts, together; `breath`, on: without it is the comparison the
  user heard it against, reports/rooms/serenade/steady/):
  - over a phrase (`PHRASES`: the theme's two-bar units, the climb to bar 7, the last three
    bars driving into the chord) the level rises to a peak and comes back, `ARCH` of the level
    from the phrase's ends to its peak;
  - a held note (the pulse or longer, not under a hairpin, which is already going somewhere)
    blooms past its level and eases under it by its end (`BLOOM`).
  Both ride on the printed dynamics, which are otherwise untouched. A phrase's arch in level is
  a known rule of players (Friberg, Bresin & Sundberg 2006, "Overview of the KTH rule system
  for musical performance", Adv. Cogn. Psychol. 2: the phrase arch; provisional: model
  knowledge of it, its size here design).
- Under a hairpin a note ends at the next note's level (the crescendo goes on through it).

    uv run python scripts/rooms/serenade_edits.py
"""

from __future__ import annotations

import json
import math
import shutil
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path

from tutti.core.common import REPO

SCORE = REPO / "data" / "scores" / "tchaikovsky" / "serenade_strings" / "opening.ly"
SIDECAR = SCORE.with_name("opening.edits.ly")
TUTTI = REPO / "target" / "release" / "tutti.exe"
PARTS = ("vn1", "vn2", "va", "vc", "cb")
BAR = Fraction(3)  # 6/8: quarters a bar
# The swell on a note of the pulse or longer: where it starts, of its own level (the listening
# set's mp under f: 0.4 / 0.7), and its rise in quarters; the fall at a note's end.
LONG = Fraction(3, 2)  # a dotted quarter
START = Fraction(4, 7)
RISE = Fraction(1, 4)  # 0.24 s at eighth = 126
FALL = Fraction(1, 32)  # 30 ms
SWELLS = ("vn1", "vn2", "va")
# The breath. A phrase: (its first bar, its last bar, where in it the peak is). The level goes
# from 1 - ARCH / 2 of the printed one at a phrase's ends to 1 + ARCH / 2 at its peak (at f
# about -1.4 to +1.4 dB: the players' 15-17 dB from pp 0.2 to ff 0.85 is ~25 dB a unit).
# The climb's peak is at bar 7's second sf; the last phrase's at its end (the chord).
PHRASES = ((1, 2, 0.6), (3, 4, 0.6), (5, 7, 0.83), (9, 10, 0.6), (11, 12, 0.6), (13, 15, 1.0))
ARCH = 0.16
# A held note: its level x (1 + BLOOM) at BLOOM_AT of it, x (1 - BLOOM) at its end.
BLOOM = 0.06
BLOOM_AT = Fraction(7, 16)


def view(part: str) -> list[dict]:
    """The part's notes as the session reads the printed score (no sidecar)."""
    with tempfile.TemporaryDirectory() as tmp:
        bare = Path(tmp) / SCORE.name
        shutil.copyfile(SCORE, bare)
        cmd = [str(TUTTI), "view", str(bare), "--part", part]
        done = subprocess.run(cmd, capture_output=True, text=True, cwd=REPO, check=False)
    if done.returncode != 0:
        raise SystemExit(f"{part}: {done.stderr.strip()}")
    return json.loads(done.stdout)["part"]["notes"]


def at(t: Fraction) -> str:
    """A place in the score, `bar@quarters into it`."""
    bar = int(t // BAR)
    return f"{bar + 1}@{t - bar * BAR}"


def num(x: float) -> str:
    return f"{min(float(x), 1.0):.4f}".rstrip("0").rstrip(".")


def arch(t: Fraction) -> float:
    """The phrase's breath at `t` (quarters into the piece): a factor on the printed level."""
    for first, last, peak in PHRASES:
        a, b = (first - 1) * BAR, last * BAR
        if a <= t < b:
            u = float((t - a) / (b - a))
            if u < peak:
                shape = math.sin(0.5 * math.pi * u / peak)
            else:
                shape = math.cos(0.5 * math.pi * (u - peak) / (1.0 - peak))
            return 1.0 + ARCH * (shape - 0.5)
    return 1.0 - 0.5 * ARCH


def swell(length: Fraction) -> tuple[float, Fraction]:
    """A note's start (of its level) and its rise (quarters), by its length."""
    share = min(Fraction(1), length / LONG)
    return 1.0 - (1.0 - float(START)) * math.sqrt(share), RISE * share


def edits(part: str, breath: bool) -> list[str]:
    notes = view(part)
    rows = []
    hairpin = False
    for i, n in enumerate(notes):
        marks = n["marks"]
        if any(m.startswith("dyn:") for m in marks):
            hairpin = False
        if any(m.startswith("hairpin:") for m in marks):
            hairpin = True
        level = float(Fraction(n["fields"]["level"]["value"]))
        t, length = Fraction(n["onset"]), Fraction(n["beats"])
        bowed = "attack_x" in n["fields"] and not n["slurred"]
        inside = 0 < i < len(notes) - 1  # not the piece's first note, nor its last chord
        swells = bowed and inside and part in SWELLS
        rows.append({**n, "t": t, "len": length, "level": level, "swells": swells, "hair": hairpin})
    if not breath and part not in SWELLS:
        return []  # as printed

    def lev(t: Fraction, level: float) -> float:
        return level * arch(t) if breath else level

    lines = []
    for i, r in enumerate(rows):
        nxt = rows[i + 1] if i + 1 < len(rows) else None
        last = nxt is None
        joined = nxt is not None and nxt["t"] == r["t"] + r["len"]
        t, length, level = r["t"], r["len"], r["level"]
        if r["swells"] and "accent" in r["marks"]:
            lines.append(f"  {r['address']} -accent")
        if last:
            continue  # the last chord: as printed
        if r["swells"]:
            start, rise = swell(length)
            lines.append(f"  {at(t)} level={num(start * lev(t, level))}")
            lines.append(f"  {at(t + rise)} level={num(lev(t + rise, level))}")
        elif i > 0 and (breath or rows[i - 1]["swells"]):
            lines.append(f"  {at(t)} level={num(lev(t, level))}")
        blooms = breath and length >= LONG and not r["hair"]
        if blooms:
            mid = t + BLOOM_AT * length
            lines.append(f"  {at(mid)} level={num((1 + BLOOM) * lev(mid, level))}")
        if joined and nxt["slurred"]:
            continue  # the bow goes on into the next note: no fall
        if not breath and not r["swells"] and not (nxt and nxt["swells"]):
            continue  # nothing shaped on either side
        end = t + length - FALL
        to = nxt["level"] if joined and r["hair"] else level
        lines.append(f"  {at(end)} level={num((1 - BLOOM if blooms else 1) * lev(end, to))}")
    return lines


def text(breath: bool = True, log=None) -> str:
    """The sidecar's text: the swell, and with `breath` the phrases' and the held notes' (how
    the piece is played; without it, the comparison the user heard it against)."""
    out = (
        "% Tchaikovsky, Serenade for Strings, Op. 48, I, bars 1-15: how opening.ly is played.\n"
        "% Generated by scripts/rooms/serenade_edits.py (the rules and the user's words are\n"
        "% there): never edited by hand. The printed score is opening.ly.\n"
    )
    for part in PARTS:
        lines = edits(part, breath)
        if log:
            log(f"{part}: {len(lines)} lines")
        if lines:
            out += f"\n\\edits {part} {{\n" + "\n".join(lines) + "\n}\n"
    return out


def write(path: Path = SIDECAR, breath: bool = True, log=None) -> bool:
    """Write the sidecar at `path` if it is not that already (a kept take is as old as it)."""
    new = text(breath, log)
    if path.exists() and path.read_text(encoding="utf-8") == new:
        return False
    path.write_text(new, encoding="utf-8", newline="\n")
    return True


def main() -> None:
    changed = write(SIDECAR, True, print)
    print(SIDECAR.relative_to(REPO).as_posix(), "written" if changed else "unchanged")


if __name__ == "__main__":
    main()
