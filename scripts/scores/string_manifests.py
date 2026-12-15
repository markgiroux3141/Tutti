"""Write the bowed strings' capability manifests (config/strings/<instrument>/manifest.json,
docs/orchestration/SCORE_FORMAT.md "Capability manifests"): the score format's terms each
instrument plays today, read from what the player takes (tutti/strings/violin/score.py's flags,
``Piece``) and the instrument's own config (instrument.json: the board for the snap, the struck
bow, the tratto wood, the mute; player.json: the open strings). Rerun after either changes.

    uv run python scripts/scores/string_manifests.py
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INSTRUMENTS = ("violin", "viola", "cello", "bass")
NAMES = ("C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")
FLAGS = "tutti/strings/violin/score.py (the flags the player reads)"
PIECE = "tutti/strings/violin/score.py Piece"
FILL = "crates/tutti-score fill (the style's reading)"


def built(source: str, values=None, rng=None) -> dict:
    out: dict = {"status": "built", "source": source}
    if values is not None:
        out["values"] = list(values)
    if rng is not None:
        out["range"] = list(rng)
    return out


def not_built(fallback, source: str) -> dict:
    return {"status": "not_built", "fallback": fallback, "source": source}


def manifest(name: str) -> dict:
    ins = json.loads((ROOT / "config/strings" / name / "instrument.json").read_bytes())
    player = json.loads((ROOT / "config/strings" / name / "player.json").read_bytes())
    opens = player["constants"]["OPEN_MIDI"]
    strings = [{"name": NAMES[m % 12], "open_midi": m} for m in opens]
    has = {k: ins.get(k) is not None for k in ("board", "strike", "tratto_friction", "mute")}
    strokes = ["legato", "detache", "staccato", "martele", "portato", "spiccato", "ricochet",
               "pizz", "lh_pizz"]  # fmt: skip
    fallback_stroke = {}
    if has["board"]:
        strokes.append("snap")
    else:
        fallback_stroke["snap"] = "pizz"
    if has["strike"]:
        strokes.append("battuto")
    else:
        fallback_stroke["battuto"] = "detache"
    if has["tratto_friction"]:
        strokes.append("tratto")
    else:
        fallback_stroke["tratto"] = "detache"
    terms = {
        # every family
        "dyn": built(FILL),
        "hairpin": built(FILL),
        "level": built(PIECE + ".dynamics", rng=(0.0, 1.0)),
        "on_s": built(PIECE + ".timing"),
        "end_s": built(PIECE + ".timing"),
        "on_ms": not_built("ignored", "no per-note onset shift in the player (the timing rules')"),
        "len": not_built("ignored", "the player's own note lengths (STACCATO_SHARE, legato)"),
        "phrase": built(PIECE + ".phrases"),
        "section": built(PIECE + ".sections"),
        "first_bar": built("crates/tutti-score unfold (addresses)"),
        "tempo": built("crates/tutti-score print"),
        "tempo_bpm": built(PIECE + ".tempo_bpm"),
        "rall": built(PIECE + ".rall"),
        "rubato": built(PIECE + ".rubato"),
        "swell_vel": built(PIECE + ".swell_vel"),
        "swell_min_s": built(PIECE + ".swell_min_s"),
        "grace_s": built("scripts/strings/violin_tchaikovsky.py (graces before the beat)"),
        # the strings
        "string": built(FLAGS + ": sul:X"),
        "finger": not_built(
            "the fingering planner's", "no finger pin in the player (SR7's planner)"
        ),
        "position": not_built("the fingering planner's", "no position pin in the player"),
        "slide": {
            "status": "partly",
            "values": ["none", "port", "gliss", "auto"],
            "fallback": {"plain": "none", "B": "port", "L": "port"},
            "source": FLAGS + ": port, noport, gliss; Piece.slides (on)",
        },
        "slide_s": not_built("the player's GLISS_S0 + GLISS_S_PER_SEMITONE", FLAGS + ": gliss"),
        "vib": built(FLAGS + ": mvib, nvib", values=("molto", "non", "ord")),
        "vib_hz": built(PIECE + ".vibrato"),
        "vib_cents": built(PIECE + ".vibrato"),
        "vib_shape": built(
            "player.perform(vibrato_shapes=): the hand's depth through the note, on stopped "
            "notes (an open string has no vibrato); design: the player's own swing x 0 to 2",
            rng=(0.0, 2.0),
        ),
        "vib_rate_shape": built(
            "player.perform(vibrato_rate_shapes=): a factor on the note's rate through it; "
            "x 0.75 to 1.35 (the violinists' measured molto is x 1.32; the bottom design)",
            rng=(0.75, 1.35),
        ),
        "vib_rise_s": not_built(
            "the player's own onset (VIBRATO_HOLD_S, VIBRATO_GROW_S)",
            "perform reads vibrato_notes' rise and ignores it (player.py's _rise_s)",
        ),
        "attack_x": built(
            "player.perform(gestures=) inside the strings' ATTACK_X_RANGE "
            "(tutti.score.plan.gestures_of; docs/strings/GESTURES_PLAN.md G2)"
        ),
        "start_x": built(
            "player.perform(starts=): a start from rest's force over the note's, eased over "
            "START_EASE_S (tutti.score.plan.starts_of; docs/strings/BOWING_RANGE_PLAN.md "
            '"The rehearsal")'
        ),
        "landing_x": built(
            "player.perform(landings=) inside FINGER_CLOSE_MAX_S, on bowed stopped notes "
            "(tutti.score.plan.landings_of; docs/strings/GESTURES_PLAN.md G4)"
        ),
        "stroke": {
            "status": "built" if not fallback_stroke else "partly",
            "values": strokes,
            **({"fallback": fallback_stroke} if fallback_stroke else {}),
            "source": FLAGS + " and instrument.json (board: snap; strike: battuto; "
            "tratto_friction: tratto)",
        },
        "spicc_height_m": not_built("the player's landing", "no per-note height in the player"),
        "contact": built(
            FLAGS + ": pont, tasto, flaut", values=("ord", "ponticello", "tasto", "flautando")
        ),  # fmt: skip
        "contact_beta": not_built("the player's bow place", "no per-note bow place in the player"),
        "bow_place_shape": built(
            "player.perform(bow_place_shapes=): the bow's place through the note between the "
            "player's own ends (PONT_X_M, the note's own, TASTO_X_M), on bowed notes",
            rng=(-1.0, 1.0),
        ),
        "bow_press_shape": built(
            "player.perform(bow_press_shapes=): the bow's force and speed through the note "
            "between flautando's (FLAUT_FORCE, FLAUT_SPEED) and their mirror (design: the "
            "pressed end is the flautando's ratios inverted, unheard), on bowed notes",
            rng=(-1.0, 1.0),
        ),
        "bow": built("player.perform(bow_dirs=)", values=("down", "up")),
        "divide": built("player.perform(strokes=): a slur's stroke ends there"),
        "bow_at": not_built("the bowing's", "no hair place pin in the player"),
        "trem": built(FLAGS + ": trem, trem:N", values=("unmeasured", "measured")),
        "trem_per_beat": built(FLAGS + ": trem:N"),
        "trem_hz": not_built("the player's TREMOLO_RATE", "no per-note rate in the player"),
        "trem_rate_shape": built(
            "player.perform(tremolo_rate_shapes=): a factor on a bowed tremolo's rate through "
            "the note (a whole odd number of strokes kept); x 0.3 to 1.1: Moelants 2004's "
            "3.5 to 15 strokes a second against the players' own 11.7 to 13.6",
            rng=(0.3, 1.1),
        ),
        "trill_aux": built(FLAGS + ": tr:PITCH"),
        "trill_per_beat": built(FLAGS + ": tr:PITCH:N"),
        "trill_start": built(PIECE + ".trill_start", values=("main", "upper")),
        "trill_ending": not_built("ignored", "no trill ending in the player"),
        "ftrem": built(FLAGS + ": ftrem:PITCH"),
        "ftrem_per_beat": built(FLAGS + ": ftrem:PITCH:N"),
        "hgliss": built(FLAGS + ": hgliss:PITCH"),
        "harmonic": built(FLAGS + ": harm, aharm", values=("natural", "artificial")),
        "chord": {
            "status": "partly",
            "values": ["double_stop", "rolled"],
            "fallback": {"divisi": "double_stop"},
            "source": FLAGS + ": chords (a section's divisi is the section layer's, not built)",
        },
        "roll_s": not_built("the player's ROLL_S", "no per-chord spread in the player"),
        "mute": built(FLAGS + ": sord", values=("on", "off"))
        if has["mute"]
        else not_built("ignored", "instrument.json has no mute"),
    }
    return {
        "instrument": name,
        "family": "strings",
        "vocabulary": "tutti-score 1.0",
        "strings": strings,
        "terms": terms,
        "sources": {
            "strings": f"config/strings/{name}/player.json OPEN_MIDI",
            "generated": "scripts/scores/string_manifests.py",
        },
    }


def main() -> None:
    for name in INSTRUMENTS:
        out = ROOT / "config/strings" / name / "manifest.json"
        text = json.dumps(manifest(name), indent=2, ensure_ascii=False) + "\n"
        out.write_text(text, encoding="utf-8", newline="\n")
        print(out.relative_to(ROOT))


if __name__ == "__main__":
    main()
