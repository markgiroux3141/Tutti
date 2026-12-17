"""Massenet, Thaïs, the Méditation, bars 1-21, in the scoring stage: the solo violin, the harp
and the strings, one player a part (data/scores/massenet/thais/meditation.ly, its rall. in
meditation.edits.ly; the winds of the score left out).

    uv run python scripts/rooms/meditation.py            # takes (kept), recording
    uv run python scripts/rooms/meditation.py --fresh    # play the parts again

-> reports/rooms/meditation/: `meditation_mid_detailed.wav` (the mid pair in the detailed room,
the user's defaults from the Serenade, -20 LUFS), `meditation_sv_dry.wav` and
`meditation_hp_dry.wav` (the solo violin's and the harp's takes dry, as the session writes
them), `takes/`, `render.json` (the seats, the levels).

Every part is played by the Rust session (`tutti render`: the planners, the player, the take,
its nine channels, ringing out), the harp as it was heard in K. 299's entry (its drift at the
player's own degree, 1; its pedals planned by the lowering, `lower_harp::pedal_plan`).

The seats (design):
- the strings where the Serenade's and K. 622's sit (the quartet's arc about the players'
  middle, the bass behind the cello);
- the soloist standing in front, on the conductor's left (the listener's left, in front of the
  first violins), facing the pair, as K. 622's clarinet; the violin 1.45 m up (provisional:
  model knowledge: a standing violinist's instrument at about shoulder height);
- the harp behind the first violins on the listener's left (an orchestra's usual place),
  turned toward the pair, the box's middle 0.70 m up (`tutti.strings.harp.radiation`).
The levels are each instrument's (config/rooms/source_levels.json: a player's ff); nothing is
balanced by hand.
"""

from __future__ import annotations

import argparse
import json
import shutil
import time

import numpy as np

from tutti.core.common import REPO
from tutti.rooms import ensemble as en
from tutti.rooms import scene as sc

SCORE = REPO / "data" / "scores" / "massenet" / "thais" / "meditation.ly"
OUT = REPO / "reports" / "rooms" / "meditation"
ROOM = "scoring_stage"
ISM_S = 0.15  # as the quartet's, the Serenade's and K. 622's

PARTS = {
    "sv": ("violin", 6),
    "hp": ("harp", 7),
    "vn1": ("violin", 1),
    "vn2": ("violin", 2),
    "va": ("viola", 3),
    "vc": ("cello", 4),
    "cb": ("bass", 5),
}
MIDDLE_M = np.array([9.0, 8.05])
PAIR_AT_M = np.array([MIDDLE_M[0] + en.PAIR_FROM_M, MIDDLE_M[1]])


def _harp_seat() -> en.Seat:
    """Behind the first violins (2.8 m from the middle at 236 degrees, the bass's place
    mirrored), facing the pair."""
    a = np.radians(236.0)
    xy = MIDDLE_M + 2.8 * np.array([np.cos(a), np.sin(a)])
    to = PAIR_AT_M - xy
    return en.Seat((float(xy[0]), float(xy[1]), 0.70), float(np.degrees(np.arctan2(to[1], to[0]))))


SEATS = {
    "vn1": en.arc(MIDDLE_M, 1.5, 246.0, 1.1),
    "vn2": en.arc(MIDDLE_M, 1.5, 202.0, 1.1),
    "va": en.arc(MIDDLE_M, 1.5, 158.0, 1.1),
    "vc": en.arc(MIDDLE_M, 1.5, 114.0, 0.6),
    "cb": en.arc(MIDDLE_M, 2.8, 124.0, 0.9),
    "sv": en.Seat((9.6, 7.3, 1.45), 0.0),
    "hp": _harp_seat(),
}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--fresh", action="store_true", help="play the parts again")
    args = ap.parse_args()
    t0 = time.time()

    def log(line: str) -> None:
        print(f"[{time.time() - t0:6.0f} s] {line}", flush=True)

    OUT.mkdir(parents=True, exist_ok=True)
    folder = OUT / "takes"
    placed = en.takes(SCORE, PARTS, folder, args.fresh, log)
    for part in ("sv", "hp"):
        shutil.copyfile(folder / f"{part}.wav", OUT / f"meditation_{part}_dry.wav")
    mid = [PAIR_AT_M[0], PAIR_AT_M[1], en.PAIR_UP_M]
    scene = sc.Scene(
        "meditation",
        {"preset": ROOM},
        en.sources(placed, PARTS, SEATS),
        en.pair("mid", mid, 180.0, en.PAIR_APART_M, 0.0, "omni"),
        ism_s=ISM_S,
        field=en.FIELD,
    )
    seats = {p: {"place_m": list(a.place_m), "faces_deg": a.faces_deg} for p, a in SEATS.items()}
    summary = {"seats": seats}
    summary["render"] = sc.render(
        scene,
        OUT,
        mixes={"meditation_mid_detailed": ["mid_L", "mid_R"]},
        summary_file=False,
        log=log,
    )
    (OUT / "render.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    log("done")


if __name__ == "__main__":
    main()
