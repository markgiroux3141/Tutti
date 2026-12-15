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
TIMING_RULES = REPO / "config" / "strings" / "violin" / "timing_rules.json"
GESTURES = REPO / "config" / "strings" / "violin" / "gestures.json"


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
    timing: str | None = None,
    timing_amount: float | None = None,
    timing_noise: str | None = None,
    seed: int | None = None,
    gestures: str | None = None,
    gestures_degree: float | None = None,
    landing_degree: float | None = None,
) -> dict:
    """The planners on a filled part (``filled``: ``tutti-score fill``'s JSON in a file).
    ``fingering``: a style's name, "default" or "player"; ``bowing``: "plan" or "player";
    ``vibrato``: a style's name (``vibrato_rules.style``'s) or "player"; ``timing``: a style of
    ``timing_rules.json`` or "player" (``timing_noise``: "style", "white" or "none"; ``seed``
    the random part's); ``gestures``: a style of ``gestures.json``, "default" or "player"
    (``gestures_degree``: 0 the player's rule, 1 the measured spread; ``landing_degree``: the
    fingers' landing's own, else the gestures'); unset: the style's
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
        "--timing-rules",
        TIMING_RULES,
        "--gestures-file",
        GESTURES,
    ]
    for flag, v in (
        ("--style", style),
        ("--fingering", fingering),
        ("--bowing", bowing),
        ("--slides", slides),
        ("--vibrato", vibrato),
        ("--vibrato-depth", None if vibrato_depth is None else repr(vibrato_depth)),
        ("--timing", timing),
        ("--timing-amount", None if timing_amount is None else repr(timing_amount)),
        ("--timing-noise", timing_noise),
        ("--seed", None if seed is None else str(seed)),
        ("--gestures", gestures),
        ("--gestures-degree", None if gestures_degree is None else repr(gestures_degree)),
        ("--landing-degree", None if landing_degree is None else repr(landing_degree)),
    ):
        if v is not None:
            args += [flag, v]
    if silent:
        args.append("--silent")
    return json.loads(run(*args, crate="tutti-plan"))


def gestures_of(planned: dict, offset_s: float = 0.0) -> list[tuple[float, float]]:
    """A planned part's ``attack_x`` (planned or pinned) as the player's ``gestures``: (onset,
    factor) per note that has one, the onsets the planner's (``times_s``) + ``offset_s`` (where the
    take's events start)."""
    notes, times = planned["part"]["notes"], planned["times_s"]
    return [
        (t0 + offset_s, float(n["fields"]["attack_x"]["value"]))
        for n, (t0, _t1) in zip(notes, times, strict=True)
        if "attack_x" in n["fields"]
    ]


def starts_of(planned: dict, offset_s: float = 0.0) -> list[tuple[float, float]]:
    """A planned part's ``start_x`` (a rehearsed passage's, or pinned) as the player's
    ``starts``: (onset, factor) per note that has one, timed as ``gestures_of``."""
    notes, times = planned["part"]["notes"], planned["times_s"]
    return [
        (t0 + offset_s, float(n["fields"]["start_x"]["value"]))
        for n, (t0, _t1) in zip(notes, times, strict=True)
        if "start_x" in n["fields"]
    ]


def landings_of(planned: dict, offset_s: float = 0.0) -> list[tuple[float, float]]:
    """A planned part's ``landing_x`` (planned or pinned) as the player's ``landings``: (onset,
    factor) per note that has one, timed as ``gestures_of``."""
    notes, times = planned["part"]["notes"], planned["times_s"]
    return [
        (t0 + offset_s, float(n["fields"]["landing_x"]["value"]))
        for n, (t0, _t1) in zip(notes, times, strict=True)
        if "landing_x" in n["fields"]
    ]
