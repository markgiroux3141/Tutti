"""Write the winds' capability manifests (config/woodwind/<instrument>/manifest.json,
docs/orchestration/SCORE_FORMAT.md "Capability manifests"): the score format's terms each wind
plays today through the session's lowering (crates/tutti-session/src/lower_wind.rs, the player's
marks in tutti/woodwind/clarinet_player.py), docs/woodwind/WINDS_RUST_PLAN.md WR4. Rerun after
either changes.

    uv run python scripts/scores/wind_manifests.py
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INSTRUMENTS = ("clarinet",)
FILL = "crates/tutti-score fill (the style's reading)"
LOWER = "crates/tutti-session lower_wind.rs"
PLAN = "crates/tutti-plan service (the timing planner, the only one a wind shares)"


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
    player = json.loads((ROOT / "config/woodwind" / name / "player.json").read_bytes())
    assert player["family"] == "woodwind", player["family"]
    terms = {
        # every family
        "dyn": built(
            FILL + "; sfz, sf, fz, rfz the player's sfz, fp and sfp its fp (" + LOWER + ")"
        ),
        "hairpin": built(FILL + "; inside a note the player's Note.shape (" + LOWER + ")"),
        "level": built(
            LOWER + ": the velocity on the player's scale (clarinet_player.Note)", rng=(0.0, 1.0)
        ),
        "on_s": built(PLAN),
        "end_s": built(PLAN),
        "on_ms": not_built("ignored", "no per-note onset shift in the player (the timing rules')"),
        "len": not_built(
            "ignored", "the player's own note lengths (Habits: detached, nonleg, stacc ...)"
        ),
        "phrase": built(PLAN + ": the timing rules' arcs"),
        "section": built(PLAN),
        "first_bar": built("crates/tutti-score unfold (addresses)"),
        "tempo": built("crates/tutti-score print"),
        "tempo_bpm": built(PLAN),
        "rall": built(PLAN),
        "tonic": built(PLAN),
        "rubato": built(PLAN),
        "swell_vel": not_built(
            "ignored",
            "K. 622's swells' law (C-006) is the script's, not the player's yet "
            "(docs/woodwind/WINDS_RUST_PLAN.md WR3 'Not ported')",
        ),
        "swell_min_s": not_built("ignored", "as swell_vel"),
        "grace_s": built(
            LOWER
            + ": on the beat, slurred into the note (scripts/woodwind/clarinet_mozart_k622.py "
            "GRACE_S; the user, 2026-12-15)"
        ),
        # the woodwinds
        "tongue": built(
            LOWER + ": clarinet_player's breath, leg, flz (tongued: the player's own)",
            values=("tongued", "breath", "leg", "flz"),
        ),
        "release": built(
            LOWER + ": clarinet_player's taper (tongue: the player's own)",
            values=("tongue", "taper"),
        ),
    }
    return {
        "instrument": name,
        "family": "woodwind",
        "vocabulary": "tutti-score 1.0",
        "strings": [],
        "terms": terms,
        "sources": {
            "player": f"config/woodwind/{name}/player.json"
            " (python -m tutti.woodwind.player_spec --freeze)",
            "instrument": f"config/woodwind/{name}/instrument.json"
            " (python -m tutti.woodwind.spec --freeze)",
        },
    }


def main() -> None:
    for name in INSTRUMENTS:
        out = ROOT / "config/woodwind" / name / "manifest.json"
        text = json.dumps(manifest(name), indent=2, ensure_ascii=False) + "\n"
        out.write_text(text, encoding="utf-8", newline="\n")
        print(out.relative_to(ROOT))


if __name__ == "__main__":
    main()
