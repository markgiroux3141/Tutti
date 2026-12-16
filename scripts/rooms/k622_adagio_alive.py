"""K. 622's Adagio, bars 1-24, played with more life: a copy of the score with its own sidecar.

The user (2026-12-16), on the Adagio in the room with the clarinet's soft end: "try making this
sound less mechanical ... the starts and the ends of the clarinet part fade in and out instead of
starting and stopping abruptly with a tongued sound. This might mean using the breath only
articulation at parts where the tongue start would be audible. Also, the strings aren't very
fluid sounding, they should start more gently and swell and fade with the music, perhaps a bit
more vibrato that kicks in for longer held notes."

The printed score (data/scores/mozart/k622/adagio_1-24.ly) and its playing
(adagio_1-24.edits.ly) stay as they are. This writes `adagio_1-24_alive.ly` (the same score) and
`adagio_1-24_alive.edits.ly`: the clarinet's bar arcs from the original sidecar, and the rules
below, from the score's own notes (`tutti view`). Generated: change the rules here, never the
file. Every size is design, after the Serenade's (scripts/rooms/serenade_edits.py, kept by the
user's ear: "I do like 6", "everything sounds good").

- **The clarinet.** A phrase's first note after a rest starts on the breath (`tongue=breath`,
  the player's `breath`); a note re-tongued inside a phrase (joined in time to the note before,
  not slurred) is the legato tongue (`tongue=leg`: the tongue dabs the reed, no gap); a phrase's
  last note before a rest is let go by the breath (`release=taper`).
- **The strings' starts.** Each bow start (not slurred, not a grace note or its note) comes in
  under its level and grows to it: a note of a beat or longer from `START` of its level over
  `RISE`; a quicker note quicker, in proportion (the Serenade's rule).
- **The breath.** Over each two-bar phrase the level rises to a peak at `PEAK` of it and comes
  back, `ARCH` (in the strings' level, about 1 dB each way at any dynamic). A phrase is the
  clarinet's theme's unit (bars 1-2, 3-4, ...), the tutti's too.
- **Held notes** (a beat or longer, not ending a phrase) bloom `BLOOM` past their level at
  `BLOOM_AT` and ease under it by their end.
- **Phrase ends** (a note before a rest, or the last): the level falls to `TAPER` of it over
  the note's second half.
- **Vibrato** on held notes: under the player's own at the start, grown past it
  (`vib_shape`): a beat or longer `VIB_BEAT`, two beats or longer `VIB_LONG`. The quick slurred
  eighths keep the player's own.

    uv run python scripts/rooms/k622_adagio_alive.py
    uv run python scripts/rooms/k622_adagio.py --score adagio_1-24_alive.ly --tag alive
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

DIR = REPO / "data" / "scores" / "mozart" / "k622"
SCORE = DIR / "adagio_1-24.ly"
EDITS = DIR / "adagio_1-24.edits.ly"
ALIVE = DIR / "adagio_1-24_alive.ly"
ALIVE_EDITS = DIR / "adagio_1-24_alive.edits.ly"
TUTTI = REPO / "target" / "release" / "tutti.exe"
STRINGS = ("vn1", "vn2", "va", "vc", "cb")
BAR = Fraction(3)  # 3/4: quarters a bar
PHRASE_BARS = 2
PEAK = 0.55  # where in a phrase its breath peaks
ARCH = 0.08  # the arch's level, trough to peak (the strings: ~25 dB a unit, so ~ +-1 dB)
LONG = Fraction(1)  # a beat (1.2 s at quarter = 50)
START = 0.55  # a long note's swell starts at this of its level ...
RISE = Fraction(3, 8)  # ... and reaches it over this (0.45 s)
FALL = Fraction(1, 32)  # the last moment of a note before the next bow start
BLOOM = 0.03  # level over the note's at BLOOM_AT, the same under it at its end
BLOOM_AT = Fraction(2, 5)
TAPER = 0.6  # a phrase's last note falls to this of its level
VIB_BEAT = "0:0.4 0.3:1.2 1:1.45"
VIB_LONG = "0:0.3 0.35:1.3 1:1.7"


def view(part: str, score: Path) -> list[dict]:
    """The part's notes as the session reads `score` with its sidecar, if any."""
    cmd = [str(TUTTI), "view", str(score), "--part", part]
    done = subprocess.run(cmd, capture_output=True, text=True, cwd=REPO, check=False)
    if done.returncode != 0:
        raise SystemExit(f"{part}: {done.stderr.strip()}")
    return json.loads(done.stdout)["part"]["notes"]


def bare_view(part: str) -> list[dict]:
    """The part as printed, without any sidecar."""
    with tempfile.TemporaryDirectory() as tmp:
        bare = Path(tmp) / SCORE.name
        shutil.copyfile(SCORE, bare)
        return view(part, bare)


def at(t: Fraction) -> str:
    bar = int(t // BAR)
    return f"{bar + 1}@{t - bar * BAR}"


def num(x: float) -> str:
    return f"{min(max(float(x), 0.0), 1.0):.4f}".rstrip("0").rstrip(".")


def arch(t: Fraction) -> float:
    """The breath at `t` (quarters into the piece), added to the printed level."""
    span = PHRASE_BARS * BAR
    u = float((t % span) / span)
    shape = (
        math.sin(0.5 * math.pi * u / PEAK)
        if u < PEAK
        else math.cos(0.5 * math.pi * (u - PEAK) / (1.0 - PEAK))
    )
    return ARCH * (shape - 0.5)


def rows_of(notes: list[dict]) -> list[dict]:
    rows = []
    for n in notes:
        if "grace" in n["marks"]:
            continue
        t, ln = Fraction(n["onset"]), Fraction(n["beats"])
        rows.append({**n, "t": t, "len": ln, "level": float(n["fields"]["level"]["value"])})
    for i, r in enumerate(rows):
        nxt = rows[i + 1] if i + 1 < len(rows) else None
        r["joined_next"] = nxt is not None and nxt["t"] <= r["t"] + r["len"]
        r["phrase_end"] = not r["joined_next"]
        r["slur_next"] = r["joined_next"] and nxt["slurred"]
        prev = rows[i - 1] if i else None
        r["after_rest"] = prev is None or prev["t"] + prev["len"] < r["t"]
    return rows


def clarinet_lines() -> list[str]:
    graces = {Fraction(n["onset"]) for n in view("cl", SCORE) if "grace" in n["marks"]}
    lines = []
    for r in rows_of(view("cl", SCORE)):
        if r["t"] in graces:
            continue  # a grace note's main note: slurred in from it (the style's)
        if r["after_rest"]:
            lines.append(f"  {r['address']} tongue=breath")
        elif not r["slurred"]:
            lines.append(f"  {r['address']} tongue=leg")
        if r["phrase_end"]:
            lines.append(f"  {r['address']} release=taper")
    return lines


def string_lines(part: str) -> list[str]:
    notes = bare_view(part)
    graces = {Fraction(n["onset"]) for n in notes if "grace" in n["marks"]}
    rows = rows_of(notes)
    pts: dict[Fraction, float] = {}
    notes_lines = []
    for r in rows:
        t, ln, lv = r["t"], r["len"], r["level"]
        end = t + ln - FALL

        def put(x: Fraction, level: float) -> None:
            pts[x] = level + arch(x)

        bowed = not r["slurred"] and t not in graces
        if bowed:
            share = min(Fraction(1), ln / LONG)
            start = 1.0 - (1.0 - START) * math.sqrt(float(share))
            put(t, start * lv)
            put(t + RISE * share, lv)
        else:
            put(t, lv)
        if r["phrase_end"]:
            put(t + ln / 2, lv)
            put(end, TAPER * lv)
        elif ln >= LONG:
            put(t + BLOOM_AT * ln, lv + BLOOM)
            if not r["slur_next"]:
                put(end, lv - BLOOM)
        elif not r["slur_next"]:
            put(end, lv)
        if ln >= 2 * LONG:
            notes_lines.append(f'  {r["address"]} vib_shape="{VIB_LONG}"')
        elif ln >= LONG:
            notes_lines.append(f'  {r["address"]} vib_shape="{VIB_BEAT}"')
    level_lines = [f"  {at(x)} level={num(v)}" for x, v in sorted(pts.items())]
    return level_lines + notes_lines


def text() -> str:
    old = EDITS.read_text(encoding="utf-8")
    body = old[
        old.index("\\edits cl {") + len("\\edits cl {") : old.index("}", old.index("\\edits cl {"))
    ]
    cl_old = [ln for ln in body.splitlines() if ln.strip()]
    out = (
        "% Mozart, K. 622, II, bars 1-24, played with more life: how adagio_1-24_alive.ly is\n"
        "% played. Generated by scripts/rooms/k622_adagio_alive.py (the rules and the user's\n"
        "% words are there; the clarinet's bar arcs from adagio_1-24.edits.ly): never edited by\n"
        "% hand.\n"
    )
    out += "\n\\edits cl {\n" + "\n".join(cl_old + clarinet_lines()) + "\n}\n"
    for part in STRINGS:
        lines = string_lines(part)
        if lines:
            out += f"\n\\edits {part} {{\n" + "\n".join(lines) + "\n}\n"
    return out


def main() -> None:
    shutil.copyfile(SCORE, ALIVE)
    new = text()
    if not ALIVE_EDITS.exists() or ALIVE_EDITS.read_text(encoding="utf-8") != new:
        ALIVE_EDITS.write_text(new, encoding="utf-8", newline="\n")
    for part in ("cl", *STRINGS):
        n = len(view(part, ALIVE))  # the sidecar reads
        print(f"{part}: {n} notes read with the sidecar")
    print(f"wrote {ALIVE} and {ALIVE_EDITS}")


if __name__ == "__main__":
    main()
