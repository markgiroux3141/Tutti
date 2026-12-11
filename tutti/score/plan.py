"""The players' planners in Rust (``crates/tutti-plan``, docs/strings/STRINGS_RUST_PLAN.md SR7)
through their command line, ``tutti-plan``: for experiments and the agreement tests. The planners
read fill's interpreted part (``tutti.score.fill``) and write their fields with the reason for
each; pins (the score's or an edit's) are kept. Nothing here plays anything.
"""

from __future__ import annotations

import json
from pathlib import Path

from tutti.score import REPO, run

FINGERING_STYLES = REPO / "config" / "strings" / "violin" / "fingering.json"
# the vibrato styles: the violinists', then the cellists' (``vibrato_rules.style``'s order)
VIBRATO_RULES = (
    REPO / "config" / "strings" / "violin" / "vibrato_rules.json",
    REPO / "config" / "strings" / "cello" / "vibrato_rules.json",
)


def profile(instrument: str) -> Path:
    """An instrument's frozen player (``python -m tutti.strings.player_spec --freeze``)."""
    return REPO / "config" / "strings" / instrument / "player.json"


def batch(requests: list[dict]) -> list[dict]:
    """The agreement tests' requests (``tutti-plan``'s docs), one ``{"ok": ...}`` or
    ``{"err": ...}`` each."""
    return json.loads(run("batch", crate="tutti-plan", stdin=json.dumps(requests)))


def part(
    filled: str | Path,
    instrument: str,
    style: str | Path | None = None,
    fingering: str | None = None,
    bowing: str | None = None,
    slides: str | None = None,
    silent: bool = False,
    vibrato: str | None = None,
    vibrato_depth: float | None = None,
) -> dict:
    """The planners on a filled part (``filled``: ``tutti-score fill``'s JSON in a file).
    ``fingering``: a style's name, "default" or "player"; ``bowing``: "plan" or "player";
    ``vibrato``: a style's name (``vibrato_rules.style``'s) or "player"; unset: the style's
    ``planners``. -> {"part", "times_s", "timing"}."""
    args: list[str | Path] = [
        "part",
        filled,
        "--profile",
        profile(instrument),
        "--fingering-styles",
        FINGERING_STYLES,
        "--vibrato-rules",
        ",".join(str(p) for p in VIBRATO_RULES),
    ]
    for flag, v in (
        ("--style", style),
        ("--fingering", fingering),
        ("--bowing", bowing),
        ("--slides", slides),
        ("--vibrato", vibrato),
        ("--vibrato-depth", None if vibrato_depth is None else repr(vibrato_depth)),
    ):
        if v is not None:
            args += [flag, v]
    if silent:
        args.append("--silent")
    return json.loads(run(*args, crate="tutti-plan"))
