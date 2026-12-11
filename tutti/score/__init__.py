"""Tutti's score format (docs/orchestration/SCORE_FORMAT.md), read through the Rust crate
``crates/tutti-score``: for experiments and the importers' proofs.

The crate is the format's only reader. It stays out of ``tutti_engines`` (the user's call,
2026-12-11: score edits move no engine-hash cache), so Python reaches it through its command
line, ``tutti-score``, built on first use (``cargo build -p tutti-score --release``) and called
with JSON out; the planners' crate likewise (``tutti-plan``, ``tutti.score.plan``). Nothing here
plays anything.
"""

from __future__ import annotations

import json
import subprocess
from functools import cache
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


class ScoreError(RuntimeError):
    """The crate refused the score (a parse error, an unknown part, ...)."""


@cache
def binary(crate: str = "tutti-score") -> Path:
    """The crate's executable (``tutti-score``, ``tutti-plan``), built (or brought up to date)
    once a session."""
    out = subprocess.run(
        ["cargo", "build", "-p", crate, "--release", "--message-format=json"],
        cwd=REPO,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    if out.returncode:
        raise ScoreError(f"cargo build -p {crate} failed:\n{out.stderr[-4000:]}")
    exe = None
    for line in out.stdout.splitlines():
        msg = json.loads(line)
        if msg.get("reason") == "compiler-artifact" and msg.get("executable"):
            if msg["target"]["name"] == crate:
                exe = msg["executable"]
    if exe is None:
        raise ScoreError(f"cargo built no {crate} executable")
    return Path(exe)


def run(*args: str | Path, crate: str = "tutti-score", stdin: str | None = None) -> str:
    """One command's output (stdout); a refusal raises ScoreError with the crate's message."""
    out = subprocess.run(
        [str(binary(crate)), *map(str, args)],
        input=stdin,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    if out.returncode:
        raise ScoreError(out.stderr.strip())
    return out.stdout


def parts(path: str | Path) -> list[str]:
    return json.loads(run("parts", path))


def parse(path: str | Path) -> dict:
    """The stored model as JSON (the document tree; the sidecar's edits merged)."""
    return json.loads(run("parse", path))


def format_text(path: str | Path) -> str:
    """The canonical text (a .ly or the model's .json)."""
    return run("format", path)


def unfold(
    path: str | Path, part: str, compat: bool = False, repeats: tuple[bool, ...] | None = None
) -> dict:
    """The played view of a part (``compat``: the old reader's quirks, for the importer's
    proof)."""
    args: list[str | Path] = ["unfold", path, part]
    if compat:
        args.append("--compat")
    if repeats is not None:
        args += ["--repeats", ",".join("1" if r else "0" for r in repeats)]
    return json.loads(run(*args))


def fill(
    path: str | Path,
    part: str,
    style: str | Path,
    manifest: str | Path | None = None,
    player: str | Path | None = None,
    version: str = "",
) -> dict:
    """The defaults step: every note's fields with their provenance (not played)."""
    args: list[str | Path] = ["fill", path, part, "--style", style, "--version", version]
    if manifest is not None:
        args += ["--manifest", manifest]
    if player is not None:
        args += ["--player", player]
    return json.loads(run(*args))


def print_score(path: str | Path) -> dict:
    """The printable projection: {"text": the conventional score, "dropped": [...]}."""
    return json.loads(run("print", path))


def check(path: str | Path, *manifests: str | Path) -> list[dict]:
    """The findings against the instruments' manifests."""
    return json.loads(run("check", path, *manifests))
