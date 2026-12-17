"""Players in a room: a score's parts played by the Rust session with their directions, set to
the players' levels, seated and turned (docs/rooms/ROOM_PLAN.md).

What every room recording of bowed strings needs between a score and `tutti.rooms.scene`:

- `takes`: each part through `tutti render --channels` (the take's sound toward every side as
  W, X, Y, Z in pascals at 1 m), kept in a folder, laid at its place in the score's time;
- `Seat` and `sources`: where each player sits and faces, the instrument held as its kind is
  (`tutti.strings.directivity_kinds`), its level a player's beside the others
  (`tutti.rooms.levels`);
- `pair`: two microphones as a stereo pair looking at a point.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf

from tutti.core.common import FS, REPO
from tutti.rooms import levels
from tutti.rooms import scene as sc
from tutti.rooms.field import Field
from tutti.strings import directivity_kinds as dk

TUTTI = REPO / "target" / "release" / "tutti.exe"

# How a recording is made unless a piece asks otherwise, by the user's ear on the Serenade for
# Strings (2026-12-14, reports/rooms/serenade/README.md):
# - the room with the big room's field, all four switches ("I like the 4 improvements that the
#   'detailed' renders use");
# - the pair: two omnis `PAIR_APART_M` apart, `PAIR_FROM_M` from the players' middle and
#   `PAIR_UP_M` up ("the mid room setup should be the default": between a main pair at 2.2 m,
#   "a little too close to the strings", and omnis at 9 m, "a little too far away"; placed
#   where the direct sound against the room measures halfway between those two).
FIELD = Field(exact_orders=2, scatter=True, directions=True, wide=True)
PAIR_FROM_M, PAIR_UP_M, PAIR_APART_M = 3.5, 3.0, 1.0


@dataclass(frozen=True)
class Seat:
    """A player in the room: the instrument's place (x, y, z in m) and where the player faces
    (degrees counterclockwise from the room's +x, seen from above)."""

    place_m: tuple[float, float, float]
    faces_deg: float


def arc(middle_m, radius_m: float, angle_deg: float, height_m: float) -> Seat:
    """A seat on an arc about `middle_m` (x, y), at `angle_deg` seen from the middle, the
    player facing the middle."""
    a = np.radians(angle_deg)
    x, y = np.asarray(middle_m, float) + radius_m * np.array([np.cos(a), np.sin(a)])
    return Seat((float(x), float(y), float(height_m)), angle_deg - 180.0)


def free_cores() -> int:
    """The machine's cores that nothing else is using now, at least 2 (1 on a machine of one):
    its cores proper (not their second threads), less what is busy over a third of a second.
    `$TUTTI_JOBS` sets it."""
    env = os.environ.get("TUTTI_JOBS")
    if env:
        return max(1, int(env))
    logical = os.cpu_count() or 1
    try:
        import psutil

        cores = psutil.cpu_count(logical=False) or max(1, logical // 2)
        busy = psutil.cpu_percent(interval=0.33) / 100.0 * logical
    except ImportError:  # not a dependency: without it, the cores proper
        cores, busy = max(1, logical // 2), 0.0
    return max(min(2, cores), min(cores, round(logical - busy)))


def takes(
    score: Path,
    parts: dict[str, tuple[str, int]],
    folder: Path,
    fresh: bool = False,
    log=print,
    jobs: int | None = None,
    order: int = 2,
    knobs: dict | None = None,
) -> dict[str, np.ndarray]:
    """Each part's channels (4, n), or (9, n) for a second-order take
    (docs/rooms/SECOND_ORDER_PLAN.md), or (18, n) for a wind's two second-order sources (the
    holes' nine about their centre, then the bell's nine about its mouth: SO2b, ``sources``),
    at 48 kHz in pascals at 1 m, at its place in the score's time (all of one length).
    `parts`: the score's part -> (the instrument, the take's seed). `knobs`: the session's other
    knobs for every part (`tutti render --knobs`; the harp's `drift_degree`).
    Kept in `folder` (`<part>.wav` the listening take, `<part>_wxyz.wav`, `starts.json`) and
    played again when the score or its edits have changed since, or `fresh`. A part ends
    where its last note has rung down (`tutti render --ring-out`), so the parts' own lengths
    differ (a cello's open strings ring about 7 s after a loud chord, a violin's stopped
    notes under a second).

    `order`: the takes' directions, 2 (nine channels a source, docs/rooms/SECOND_ORDER_PLAN.md)
    or 1 (the four alone: `tutti render --order 1`). A kept channels file of the other order is
    stale (its channel count says which: four is first order), so a folder holds one order;
    keep each order's takes in its own folder.

    The parts that are played are played side by side, `jobs` at a time (None: `free_cores`),
    each its own process with its own seed: a part's samples are the same whatever plays
    beside it. Inside a part the session plays its pieces side by side too
    (crates/tutti-session `render::jobs`), with the cores the parts leave it."""
    folder.mkdir(parents=True, exist_ok=True)
    starts_path = folder / "starts.json"
    starts = json.loads(starts_path.read_text(encoding="utf-8")) if starts_path.exists() else {}
    # the session reads a score with its sidecar of edits (`x.edits.ly`) when there is one
    side = score.with_name(f"{score.stem}.edits.ly")
    stamp = max(p.stat().st_mtime for p in (score, side) if p.exists())

    if order not in (1, 2):
        raise ValueError(f"order {order}: 1 or 2")

    def stale(part: str) -> bool:
        wxyz = folder / f"{part}_wxyz.wav"
        if not wxyz.exists() or wxyz.stat().st_mtime < stamp or part not in starts:
            return True
        return (sf.info(wxyz).channels == 4) != (order == 1)

    todo = [part for part in parts if fresh or stale(part)]
    if todo:
        cores = free_cores()
        side_by_side = max(1, min(len(todo), jobs or cores))
        # what a part's own pieces may use: the cores shared out, rounded up
        env = {**os.environ, "TUTTI_JOBS": str(max(1, -(-cores // side_by_side)))}

        def play(part: str) -> tuple[str, float]:
            t0 = time.time()
            wav, wxyz = folder / f"{part}.wav", folder / f"{part}_wxyz.wav"
            cmd = [str(TUTTI), "render", str(score), "--part", part, "-o", str(wav)]
            kn = {**(knobs or {}), "seed": parts[part][1]}
            cmd += ["--channels", str(wxyz), "--knobs", json.dumps(kn)]
            cmd += ["--order", str(order)]
            # a room answers a ring cut short: each part ends where its last note has died
            cmd += ["--ring-out"]
            done = subprocess.run(
                cmd, capture_output=True, text=True, cwd=REPO, check=False, env=env
            )
            if done.returncode != 0:
                raise SystemExit(f"{part}: {done.stderr.strip()}")
            return done.stdout.strip(), time.time() - t0

        t_all = time.time()
        with ThreadPoolExecutor(side_by_side) as pool:  # threads that wait on processes
            playing = {pool.submit(play, part): part for part in todo}
            for done in as_completed(playing):
                said, seconds = done.result()
                log(f"{said} ({seconds:.0f} s)")
                at = re.search(r"the take starts ([-\d.]+) s into the score", said)
                starts[playing[done]] = float(at.group(1))
                # in the parts' order, whichever finished first
                kept = {p: starts[p] for p in (*parts, *starts) if p in starts}
                starts_path.write_text(
                    json.dumps(kept, indent=2) + "\n", encoding="utf-8", newline="\n"
                )
        if len(todo) > 1:
            log(f"{len(todo)} parts, {side_by_side} at a time: {time.time() - t_all:.0f} s")
    out = {}
    for part in parts:
        wxyz = folder / f"{part}_wxyz.wav"
        x, fs = sf.read(wxyz, dtype="float64")
        assert fs == FS and x.shape[1] in CHANNELS, (fs, x.shape)
        assert (x.shape[1] == 4) == (order == 1), (part, x.shape, order)
        out[part] = (starts[part], x.T)
    first = min(t for t, _ in out.values())
    n = max(int(round((t - first) * FS)) + x.shape[1] for t, x in out.values())
    placed = {}
    for part, (t, x) in out.items():
        k = int(round((t - first) * FS))
        placed[part] = np.pad(x, ((0, 0), (k, n - k - x.shape[1])))
    return placed


def sources(
    placed: dict[str, np.ndarray],
    parts: dict[str, tuple[str, int]],
    seats: dict[str, Seat],
    alike: bool = False,
    turned: dict[str, float] | None = None,
) -> list[sc.Source]:
    """The players seated, each at its instrument's level. `alike`: each sends its sound
    toward the top (W + Z, and + R for nine channels) every way. `turned`: degrees added to
    where a part's player faces.

    A wind's take of 18 channels is two sources (docs/rooms/SECOND_ORDER_PLAN.md SO2b),
    `<part>:holes` and `<part>:bell`: the seat's place is the bore's middle, each source sits at
    its centre along the bore as the player holds it (`WindKind.places`, the room's +x of the
    instrument the bell's aim), and both turn with the player."""
    out = []
    for part, take in placed.items():
        seat, instrument = seats[part], parts[part][0]
        az = seat.faces_deg + (turned or {}).get(part, 0.0)
        ch = levels.gain(instrument) * take
        frame = sc.facing(az, dk.kind(instrument).hold())
        if len(ch) == 2 * 9:
            kind = dk.kind(instrument)
            if not isinstance(kind, dk.WindKind):
                raise ValueError(
                    f"{part}: 18 channels are a wind's two sources, not {instrument}'s"
                )
            here = np.asarray(seat.place_m, float)
            for k, (name, along_m) in enumerate(kind.places().items()):
                one = ch[9 * k : 9 * (k + 1)]
                place = here + along_m * frame[:, 0]
                sig = _top(one) if alike else sc.seated(one, frame)
                out.append(sc.Source(f"{part}:{name}", place, sig))
        elif alike:
            out.append(sc.Source(part, seat.place_m, _top(ch)))
        else:
            out.append(sc.Source(part, seat.place_m, sc.seated(ch, frame)))
    return out


CHANNELS = (4, 9, 18)  # a take's channels: first order, second order, a wind's two sources


def _top(ch: np.ndarray) -> np.ndarray:
    """The sound toward the instrument's top (W + Z, and + R for nine: R's (3 - 1) / 2)."""
    return ch[0] + ch[3] if len(ch) == 4 else ch[0] + ch[3] + ch[6]


def pair(
    name: str,
    at_m,
    looks_deg: float,
    apart_m: float,
    splay_deg: float,
    pattern: str,
    down_deg: float = 0.0,
) -> list[sc.Mic]:
    """Two microphones about `at_m` (x, y, z) looking along `looks_deg` (counterclockwise from
    +x), `apart_m` apart across that line, each turned `splay_deg` outward and `down_deg` down;
    `<name>_L` is on the left of someone looking that way, panned left."""
    at = np.asarray(at_m, float)
    a = np.radians(looks_deg)
    left = np.array([-np.sin(a), np.cos(a), 0.0])
    out = []
    for side, pan in (("L", -1.0), ("R", 1.0)):
        place = at - pan * 0.5 * apart_m * left
        az = looks_deg - pan * splay_deg
        out.append(sc.Mic(f"{name}_{side}", place, az, -down_deg, pattern, pan))
    return out
