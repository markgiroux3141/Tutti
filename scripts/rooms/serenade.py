"""The opening of Tchaikovsky's Serenade for Strings, Op. 48, in the scoring stage: one player a
part (docs/rooms/ROOM_PLAN.md).

The score is data/scores/tchaikovsky/serenade_strings/opening.ly (its source and what was done
with the divisi: data/scores/README.md), played as its sidecar of edits says
(`serenade_edits.py` writes it: the swell into the violins' and the viola's notes, the breath
over phrases and held notes). Each part is played by the Rust session with its directions, set
to a player's level, seated and turned (tutti.rooms.ensemble), and the room
(config/rooms/scoring_stage.yaml) carries every channel to the microphones.

    uv run python scripts/rooms/serenade.py            # the takes (kept), then the recording
    uv run python scripts/rooms/serenade.py --fresh    # play the parts again
    uv run python scripts/rooms/serenade.py --takes    # only play the parts
    uv run python scripts/rooms/serenade.py --all      # every pair in both rooms
    uv run python scripts/rooms/serenade.py --steady   # the same without the breath -> steady/
    uv run python scripts/rooms/serenade.py --ab       # the recording at four and at nine

-> reports/rooms/serenade/, `serenade_<pair>_<room>.wav`, each at -20 LUFS, and `render.json`.

**The recording is `serenade_mid_detailed.wav`** (the user's choice of pair and of room,
`ensemble.PAIR_*` and `ensemble.FIELD`). `--all` writes the others the user heard it against:

- the pairs: `ortf`, two cardioids 17 cm apart, 110 degrees between them, 2.2 m in front of
  the players' middle and 2.6 m up; `mid`, two omnis 1 m apart, 3.5 m from the middle and 3 m
  up; `far`, two omnis 2 m apart, 9 m from the players;
- the rooms: `detailed`, with the big room's field (tutti.rooms.field: late reflections exact,
  the walls scatter, the tail has directions, nine bands); `basic`, the room as the engine came.

`--steady` plays the piece without the breath (its own copy of the score with its own edits)
and writes the three pairs in the basic room into `steady/`: what the breath was heard against.

**Each player sends nine channels** (second order, docs/rooms/SECOND_ORDER_PLAN.md; the user on
SO4's A / B, 2026-12-15: "nine sounds better, let's adopt it"); `--order 1` plays the four of
first order (the recordings heard before, kept in `first_order/`). `--ab` is SO4's A / B: the
recording (the mid pair, the detailed room) at each order, each from its own takes
(`takes_o1/`, `takes_o2/`), into `second_order/` as `serenade_mid_detailed_o1.wav` and
`_o2.wav`, each at -20 LUFS, the times in `second_order/times.json`.

The room's responses are computed for all three pairs whichever files are asked for (one
scene a room, kept in the cache).

The seating and the microphones' places are design (a string orchestra's usual order from the
listener's left: violin I, violin II, viola, cello, the bass behind the cello). The middle
pair's place is where the direct sound against the room measures halfway between the other two
(the user: the main pair "a little too close to the strings", the far pair "a little too far
away"): from an omni source at the players' middle, in the basic room, the direct sound's 5 ms
over the rest + 8.1 dB at the main pair, - 5.5 dB at the far pair, + 1.8 dB here; C80 + 9.8,
- 1.2, + 3.8 dB.
"""

from __future__ import annotations

import argparse
import json
import shutil
import time

import numpy as np
import serenade_edits as se

from tutti.core.common import REPO
from tutti.rooms import ensemble as en
from tutti.rooms import scene as sc

SCORE = REPO / "data" / "scores" / "tchaikovsky" / "serenade_strings" / "opening.ly"
OUT = REPO / "reports" / "rooms" / "serenade"
ROOM = "scoring_stage"
# the parts: (the instrument, the take's seed: the two violins are two players)
PARTS = {
    "vn1": ("violin", 1),
    "vn2": ("violin", 2),
    "va": ("viola", 3),
    "vc": ("cello", 4),
    "cb": ("bass", 5),
}

# The players' middle in the room (x along its 28.2 m, y across its 16.1 m), and each player's
# seat: the angle seen from the middle (0 = toward +x, where the microphones are), the distance
# from it and the instrument's height over the floor.
# design: the quartet's arc (scripts/rooms/quartet.py) with the bass 1.3 m behind the cello and
# to its outside (a violin at a seated player's shoulder ~1.1 m, a cello's bridge ~0.6 m, a
# bass's bridge beside a player on a stool ~0.9 m: provisional: model knowledge).
MIDDLE_M = np.array([9.0, 8.05])
SEATS = {
    "vn1": en.arc(MIDDLE_M, 1.5, 246.0, 1.1),
    "vn2": en.arc(MIDDLE_M, 1.5, 202.0, 1.1),
    "va": en.arc(MIDDLE_M, 1.5, 158.0, 1.1),
    "vc": en.arc(MIDDLE_M, 1.5, 114.0, 0.6),
    "cb": en.arc(MIDDLE_M, 2.8, 124.0, 0.9),
}
# The other two pairs' places from the players' middle (toward +x) and their heights.
ORTF_M, ORTF_Z_M = 2.2, 2.6
FAR_M, FAR_Z_M = 9.0, 3.5
PAIRS = ("ortf", "mid", "far")
# a shoebox's image sources reach this far in time (as the quartet's)
ISM_S = 0.15
# the rooms: the recording's first
ROOMS = {"detailed": en.FIELD, "basic": None}


def mics() -> list[sc.Mic]:
    """The close pair aimed down at the players' height, the middle pair (the recording's) and
    the far pair."""
    close = [MIDDLE_M[0] + ORTF_M, MIDDLE_M[1], ORTF_Z_M]
    mid = [MIDDLE_M[0] + en.PAIR_FROM_M, MIDDLE_M[1], en.PAIR_UP_M]
    far = [MIDDLE_M[0] + FAR_M, MIDDLE_M[1], FAR_Z_M]
    down = float(np.degrees(np.arctan2(ORTF_Z_M - 1.0, ORTF_M)))
    return (
        en.pair("ortf", close, 180.0, 0.17, 55.0, "cardioid", down)
        + en.pair("mid", mid, 180.0, en.PAIR_APART_M, 0.0, "omni")
        + en.pair("far", far, 180.0, 2.0, 0.0, "omni")
    )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--fresh", action="store_true", help="play the parts again")
    ap.add_argument("--takes", action="store_true", help="only play the parts (takes/)")
    ap.add_argument("--all", action="store_true", help="every pair in both rooms")
    ap.add_argument("--steady", action="store_true", help="without the breath, into steady/")
    ap.add_argument("--order", type=int, choices=(1, 2), default=2, help="the takes' directions")
    ap.add_argument("--ab", action="store_true", help="the recording at both orders (SO4)")
    args = ap.parse_args()
    if args.ab:
        ab(args.fresh)
        return
    t0 = time.time()

    def log(line: str) -> None:
        print(f"[{time.time() - t0:6.0f} s] {line}", flush=True)

    out, score = OUT, SCORE
    wanted = [(p, r) for r in ROOMS for p in PAIRS] if args.all else [("mid", "detailed")]
    if args.steady:  # its own copy of the score, with its own edits beside it
        out = OUT / "steady"
        score = out / "score" / SCORE.name
        score.parent.mkdir(parents=True, exist_ok=True)
        if not score.exists() or score.read_bytes() != SCORE.read_bytes():
            shutil.copyfile(SCORE, score)
        wanted = [(p, "basic") for p in PAIRS]
    out.mkdir(parents=True, exist_ok=True)
    if se.write(score.with_name(se.SIDECAR.name), breath=not args.steady):
        log("the edits written again (scripts/rooms/serenade_edits.py)")
    placed = en.takes(score, PARTS, out / "takes", args.fresh, log, order=args.order)
    if args.takes:
        return
    seats = {p: {"place_m": list(a.place_m), "faces_deg": a.faces_deg} for p, a in SEATS.items()}
    summary = {"seats": seats}
    for room, field in ROOMS.items():
        pairs = [p for p, r in wanted if r == room]
        if not pairs:
            continue
        s = sc.Scene(
            f"serenade_{room}",
            {"preset": ROOM},
            en.sources(placed, PARTS, SEATS),
            mics(),
            ism_s=ISM_S,
            field=field,
        )
        mixes = {f"serenade_{p}_{room}": [f"{p}_L", f"{p}_R"] for p in pairs}
        summary[room] = sc.render(s, out, mixes=mixes, summary_file=False, log=log)
        (out / "render.json").write_text(
            json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
    print(f"{time.time() - t0:.0f} s")


AB = OUT / "second_order"


def scene(placed: dict, room: str = "detailed") -> sc.Scene:
    """The recording's scene: the players seated in the room, every pair's microphones."""
    return sc.Scene(
        f"serenade_{room}",
        {"preset": ROOM},
        en.sources(placed, PARTS, SEATS),
        mics(),
        ism_s=ISM_S,
        field=ROOMS[room],
    )


def ab(fresh: bool) -> None:
    """SO4's A / B: the recording at first and at second order, each from its own takes."""
    AB.mkdir(parents=True, exist_ok=True)
    if se.write(SCORE.with_name(se.SIDECAR.name), breath=True):
        print("the edits written again (scripts/rooms/serenade_edits.py)")
    times_path = AB / "times.json"
    times = json.loads(times_path.read_text(encoding="utf-8")) if times_path.exists() else {}
    for order in (1, 2):
        t0 = time.time()
        lines: list[str] = []

        def log(line: str, t0=t0, lines=lines, order=order) -> None:
            lines.append(line)
            print(f"[o{order} {time.time() - t0:6.0f} s] {line}", flush=True)

        placed = en.takes(SCORE, PARTS, AB / f"takes_o{order}", fresh, log, order=order)
        t_takes = time.time() - t0
        name = f"serenade_mid_detailed_o{order}"
        summary = sc.render(
            scene(placed), AB, mixes={name: ["mid_L", "mid_R"]}, summary_file=False, log=log
        )
        t_room = time.time() - t0 - t_takes
        (AB / f"render_o{order}.json").write_text(
            json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
        times[f"o{order}"] = {
            "takes_s": round(t_takes, 1),
            "room_s": round(t_room, 1),
            "free_cores": en.free_cores(),
            "log": lines,
        }
        times_path.write_text(json.dumps(times, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
