"""What nine channels cost the room (docs/rooms/SECOND_ORDER_PLAN.md SO1): the Serenade's
responses (scripts/rooms/serenade.py: five players, three pairs) in the detailed room and the
basic one, each player's four channels and the same nine (V-U nought: the responses depend on
the places alone), timed step by step, a room's runs bracketed (four, nine, four channels) so a
load that drifts shows; the other processes' load (the machine's less this one's) sampled
through each run. The nine's first four rows are held against the four's: equal to the bit with
BLAS on one thread; with threaded BLAS the traced field's smoothing (`field.trace`: two matrix
products whose shapes grow with the channels) moves them by ~1e-17 of the largest value or
less (2026-12-15: 1.6e-17).

    uv run python scripts/rooms/second_order_speed.py [--rooms detailed,basic]

-> reports/rooms/second_order/so1_times.json. Never reads or writes the responses' cache.
"""

from __future__ import annotations

import argparse
import json
import threading
import time

import numpy as np
import psutil
import room_speed as rs
import serenade as piece

from tutti.core.common import REPO
from tutti.rooms import ensemble as en
from tutti.rooms import scene as sc

OUT = REPO / "reports" / "rooms" / "second_order"


def scene(room: str, channels: int) -> sc.Scene:
    placed = {p: np.zeros((channels, 8)) for p in piece.PARTS}
    return sc.Scene(
        f"serenade_{room}_{channels}ch",
        {"preset": piece.ROOM},
        en.sources(placed, piece.PARTS, piece.SEATS),
        piece.mics(),
        ism_s=piece.ISM_S,
        field=rs.ROOMS[room],
    )


class Load:
    """The other processes' CPU use (all cores, %: the machine's less this process's) sampled
    every 2 s while a run lasts."""

    def __init__(self):
        self.samples: list[float] = []
        self._stop = threading.Event()
        self._me = psutil.Process()
        self._cores = psutil.cpu_count()
        psutil.cpu_percent(None)
        self._me.cpu_percent(None)
        self._t = threading.Thread(target=self._run, daemon=True)
        self._t.start()

    def _run(self):
        while not self._stop.wait(2.0):
            total = psutil.cpu_percent(None)
            mine = self._me.cpu_percent(None) / self._cores
            self.samples.append(max(0.0, total - mine))

    def stop(self) -> dict:
        self._stop.set()
        self._t.join()
        s = np.array(self.samples or [np.nan])
        return {
            "others_mean_percent": round(float(np.mean(s)), 1),
            "others_min_percent": round(float(np.min(s)), 1),
            "others_max_percent": round(float(np.max(s)), 1),
        }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--rooms", default="detailed,basic")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "so1_times.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    data["cores"] = psutil.cpu_count()
    for room in args.rooms.split(","):
        got = {}
        for run, channels in enumerate((4, 9, 4)):
            s = scene(room, channels)
            load = Load()
            t0 = time.perf_counter()
            log, lines = rs.stamp(t0)
            h = rs.fresh(s, log)
            seconds = time.perf_counter() - t0
            if run < 2:
                got[channels] = h
            del h
            key = f"{room}_{channels}ch" + ("_again" if run == 2 else "")
            data[key] = {
                "seconds": round(seconds, 1),
                "steps": rs.steps(lines),
                "engine_sources": len(sc._parts(s)[0]),
                "load": load.stop(),
            }
            print(key, json.dumps(data[key]), flush=True)
        _, _, _, rows = sc._parts(scene(room, 9))
        first = [k for k, (_, ci) in enumerate(rows) if ci < 4]
        four = 0.5 * (data[f"{room}_4ch"]["seconds"] + data[f"{room}_4ch_again"]["seconds"])
        data[f"{room}_ratio"] = round(data[f"{room}_9ch"]["seconds"] / four, 2)
        a, b = got[9][first], got[4]
        data[f"{room}_first_four"] = {
            "same": bool(np.array_equal(a, b)),
            "largest_difference_re_largest": float(np.abs(a - b).max() / np.abs(b).max()),
        }
        print(room, "ratio", data[f"{room}_ratio"], data[f"{room}_first_four"], flush=True)
        del got, a, b
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
