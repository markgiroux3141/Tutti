"""Screen a score's takes before the ear: does every written note sound?

For each part of a score, the notes the session's lowering asks for (`tutti request`) against
the part's take (`<folder>/<part>.wav`, as tutti.rooms.ensemble.takes keeps it): per note the
level of its window against the part's median, and the share of the window's power at the
note's first two harmonics (+- 3 %). A note far under the median, or with almost nothing at
its pitch, is listed. A chord's notes share a window, so a share is small there by its nature:
the thresholds are loose, and the ear is final.

    uv run python scripts/rooms/takes_screen.py SCORE.ly TAKES_FOLDER
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

from tutti.core.common import REPO

TUTTI = REPO / "target" / "release" / "tutti.exe"
NAMES = ["c", "cis", "d", "dis", "e", "f", "fis", "g", "gis", "a", "ais", "b"]
QUIET_DB = -15.0  # a note's window this far under the part's median is listed
SHARE_DB = -25.0  # as is a note with less than this share of its window at its pitch


def name(midi: int) -> str:
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"


def run(*args: str) -> str:
    done = subprocess.run([str(TUTTI), *args], capture_output=True, text=True, cwd=REPO)
    if done.returncode != 0:
        raise SystemExit(done.stderr.strip())
    return done.stdout


def notes(score: Path, part: str) -> list[tuple[float, float, int]]:
    """(on, off, midi) of every note the part's request asks for, s into the take."""
    req = json.loads(run("request", str(score), "--part", part))
    if "events" not in req:
        return []  # a wind's line (its own screen: scripts/rooms/clarinet_room.py)
    events = req["events"]
    held, out = {}, []
    for e in sorted(events, key=lambda e: (e["t_s"], e["on"])):
        if e["on"]:
            held.setdefault(e["midi"], []).append(e["t_s"])
        elif held.get(e["midi"]):
            # A repeated pitch's keys overlap (joined notes): a key up ends the earlier one.
            out.append((held[e["midi"]].pop(0), e["t_s"], e["midi"]))
    return sorted(out)


def screen(score: Path, folder: Path, part: str) -> list[str]:
    x, fs = sf.read(folder / f"{part}.wav", dtype="float64")
    x = x.mean(1) if x.ndim > 1 else x
    rows = []
    for on, off, midi in notes(score, part):
        a, b = int((on + 0.04) * fs), int(max(off - 0.01, on + 0.08) * fs)
        seg = x[a:b] * np.hanning(b - a)
        spec = np.abs(np.fft.rfft(seg, 1 << 16)) ** 2
        f = np.fft.rfftfreq(1 << 16, 1 / fs)
        f0 = 440.0 * 2 ** ((midi - 69) / 12)
        at = sum(spec[(f > h * f0 / 1.03) & (f < h * f0 * 1.03)].sum() for h in (1, 2))
        level = 10 * np.log10(np.mean(x[a:b] ** 2) + 1e-30)
        rows.append((on, off, midi, level, 10 * np.log10(at / (spec.sum() + 1e-30) + 1e-30)))
    median = float(np.median([r[3] for r in rows]))
    out = []
    for on, off, midi, level, share in rows:
        if level - median < QUIET_DB or share < SHARE_DB:
            out.append(
                f"  {part} {name(midi):>5} at {on:6.2f}-{off:6.2f} s: level "
                f"{level - median:+5.1f} dB re the part's median, {share:5.1f} dB of its window "
                "at its pitch"
            )
    print(f"{part}: {len(rows)} notes, {len(out)} listed (median level {median:.1f} dB)")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("score", type=Path)
    ap.add_argument("folder", type=Path)
    args = ap.parse_args()
    listed = []
    for part in json.loads(run("parts", str(args.score))):
        if (args.folder / f"{part['id']}.wav").exists():
            listed += screen(args.score, args.folder, part["id"])
    print("\n".join(listed) if listed else "nothing listed")


if __name__ == "__main__":
    main()
