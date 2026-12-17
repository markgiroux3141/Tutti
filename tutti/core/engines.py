"""The Rust engines (``tutti_engines``, built from crates/tutti-py) and the check that the
installed build matches the working tree.

``crates/tutti-py/build.rs`` embeds ``SOURCE_HASH``: FNV-1a 64 over every engine crate's
``Cargo.toml`` and ``src/**/*.rs`` (the crates in ``ENGINE_CRATES``), each file fed as its
name ``<crate>/<path>`` (``/`` separators), a 0 byte, its bytes, a 0 byte, sorted by name.
``source_hash`` computes the same from the tree; ``check_build`` refuses a stale build, so a
Rust edit can't be measured through the old engine.
"""

from __future__ import annotations

from functools import cache
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CRATES = REPO / "crates"
ENGINE_CRATES = (
    "tutti-brass",
    "tutti-deep",
    "tutti-harp",
    "tutti-numpy",
    "tutti-py",
    "tutti-strings",
    "tutti-woodwind",
)

MISSING = (
    "the Rust engines (tutti_engines) aren't installed: run `uv sync` (it builds crates/tutti-py "
    "with maturin; needs cargo), or pass engine='python' for the Python reference loops"
)


class EngineUnavailable(RuntimeError):
    """tutti_engines isn't installed."""


class StaleBuild(RuntimeError):
    """The installed tutti_engines was built from other sources than the working tree's."""


def available() -> bool:
    try:
        import tutti_engines  # noqa: F401
    except ImportError:
        return False
    return True


def source_hash() -> str:
    """The engine crates' hash, as crates/tutti-py/build.rs computes it."""
    named = []
    for crate in ENGINE_CRATES:
        root = CRATES / crate
        for p in [root / "Cargo.toml", *(root / "src").rglob("*.rs")]:
            named.append((f"{crate}/{p.relative_to(root).as_posix()}", p))
    h = 0xCBF29CE484222325
    for name, path in sorted(named):
        for b in name.encode() + b"\0" + path.read_bytes() + b"\0":
            h = ((h ^ b) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return f"{h:016x}"


@cache
def check_build() -> str:
    """The installed build's source hash; raises EngineUnavailable when it isn't installed and
    StaleBuild when the crates changed since it was built."""
    try:
        import tutti_engines
    except ImportError as e:
        raise EngineUnavailable(MISSING) from e
    built = tutti_engines.SOURCE_HASH
    if CRATES.exists() and built != (now := source_hash()):
        raise StaleBuild(
            f"tutti_engines was built from sources {built}, the working tree has {now}: "
            "rebuild with `uv sync` (or run through `uv run`, which syncs first)"
        )
    return built
