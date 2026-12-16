# ruff: noqa: E501  (the tables' prints)
"""How even the clarinet's notes are at a written dynamic, against the Iowa clarinettist.

Plays data/scores/sketches/clarinet_chromatic.ly (every note of the chart held 2 s, concert
D3-A#5) through the session at pp, mf and ff with the take's 18 channels, and reads each note's
sound power over its middle half (`tutti.rooms.levels.sources_power_db`, both sources). Beside
it, the Iowa clarinettist's chromatic scales at pp, mf and ff (real instrument samples/Iowa MIS
Bb clarinet: each note's middle half, dB on his files' scale, which is one scale for all three
dynamics). Compared: each dynamic's shape over the range (each note re the dynamic's mean) and
the steps between dynamics.

    uv run python scripts/woodwind/clarinet_evenness.py

-> reports/woodwind/clarinet/evenness/levels.json and a table.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

from tutti.core.common import REPO
from tutti.rooms import levels
from tutti.strings import directivity_kinds as dk

SCORE = REPO / "data" / "scores" / "sketches" / "clarinet_chromatic.ly"
OUT = REPO / "reports" / "woodwind" / "clarinet" / "evenness"
IOWA = REPO / "real instrument samples" / "Iowa MIS Bb clarinet"
TUTTI = REPO / "target" / "release" / "tutti.exe"
DYNAMICS = ("pp", "mf", "ff")
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
LO, HI = 50, 82  # the chart, concert MIDI


def name(m: int) -> str:
    return f"{NAMES[m % 12]}{m // 12 - 1}"


def ours(dyn: str, tmp: Path) -> dict[int, float]:
    score = tmp / f"chromatic_{dyn}.ly"
    score.write_text(
        SCORE.read_text(encoding="utf-8").replace("\\mf", f"\\{dyn}"),
        encoding="utf-8",
        newline="\n",
    )
    req = subprocess.run(
        [str(TUTTI), "request", str(score), "--part", "cl"],
        capture_output=True, text=True, check=True, cwd=REPO,
    )  # fmt: skip
    line = json.loads(req.stdout)["line"]
    ch = tmp / f"chromatic_{dyn}_ch.wav"
    subprocess.run(
        [str(TUTTI), "render", str(score), "--part", "cl", "-o", str(tmp / f"{dyn}.wav"),
         "--channels", str(ch)],
        capture_output=True, text=True, check=True, cwd=REPO,
    )  # fmt: skip
    x, fs = sf.read(ch, dtype="float64")
    along = list(dk.kind("clarinet").places().values())
    out = {}
    for n in line:
        a, b = n["onset_s"] + 0.25 * n["dur_s"], n["onset_s"] + 0.75 * n["dur_s"]
        seg = x[int(a * fs) : int(b * fs)].T
        out[int(n["midi"])] = levels.sources_power_db(seg, along, fs)
    return out


def iowa(dyn: str) -> dict[int, float]:
    """Each note's middle half: the notes are the runs 12 dB over the file's floor (its 5th
    percentile of 10 ms powers) and within 45 dB of its loudest, gaps under 0.3 s joined, longer
    than 1 s, as many as the file's name says."""
    out = {}
    for f, first, last in (("D3B3", 50, 59), ("C4B4", 60, 71), ("C5B5", 72, 83)):
        x, fs = sf.read(IOWA / f"BbClar.{dyn}.{f}.aiff", dtype="float64")
        x = x.mean(axis=1) if x.ndim > 1 else x
        hop = int(0.01 * fs)
        env = 10 * np.log10(
            np.array([np.mean(x[i : i + hop] ** 2) for i in range(0, len(x) - hop, hop)]) + 1e-20
        )
        on = env > max(np.percentile(env, 5) + 12, env.max() - 45)
        runs, i = [], 0
        while i < len(on):
            if not on[i]:
                i += 1
                continue
            j = i
            while j < len(on) and on[j]:
                j += 1
            if runs and i - runs[-1][1] < 30:  # a gap under 0.3 s inside a note
                runs[-1] = (runs[-1][0], j)
            else:
                runs.append((i, j))
            i = j
        runs = [(a, b) for a, b in runs if b - a > 100]  # his notes are ~4 s
        want = last - first + 1
        if len(runs) != want:
            raise SystemExit(f"Iowa {dyn} {f}: {len(runs)} notes found, {want} expected")
        for k, (a, b) in enumerate(runs):
            if first + k > HI:
                break
            seg = x[(a + (b - a) // 4) * hop : (a + 3 * (b - a) // 4) * hop]
            out[first + k] = float(10 * np.log10(np.mean(seg**2)))
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    data = {"ours_lw_db": {}, "iowa_db": {}}
    with tempfile.TemporaryDirectory() as tmp:
        for dyn in DYNAMICS:
            data["ours_lw_db"][dyn] = ours(dyn, Path(tmp))
            data["iowa_db"][dyn] = iowa(dyn)
            print(f"{dyn} played", flush=True)
    notes = list(range(LO, HI + 1))
    print(f"{'note':5}" + "".join(f"  {d:>2} ours  Iowa" for d in DYNAMICS))
    shape = {}
    for src in ("ours_lw_db", "iowa_db"):
        shape[src] = {}
        for dyn in DYNAMICS:
            v = data[src][dyn]
            mean = float(np.mean([v[m] for m in notes]))
            shape[src][dyn] = {m: v[m] - mean for m in notes}
    for m in notes:
        print(
            f"{name(m):5}"
            + "".join(
                f"  {shape['ours_lw_db'][d][m]:+5.1f} {shape['iowa_db'][d][m]:+5.1f}"
                for d in DYNAMICS
            )
        )
    summary = {}
    for dyn in DYNAMICS:
        a = np.array([shape["ours_lw_db"][dyn][m] for m in notes])
        b = np.array([shape["iowa_db"][dyn][m] for m in notes])
        # note to note: each note against the mean of its two neighbours
        jag = lambda v: np.abs(v[1:-1] - (v[:-2] + v[2:]) / 2)  # noqa: E731
        summary[dyn] = {
            "spread_ours_db": round(float(a.std()), 2),
            "spread_iowa_db": round(float(b.std()), 2),
            "jag_ours_db_median": round(float(np.median(jag(a))), 2),
            "jag_iowa_db_median": round(float(np.median(jag(b))), 2),
            "jag_ours_db_max": round(float(jag(a).max()), 2),
            "jag_iowa_db_max": round(float(jag(b).max()), 2),
            "rms_ours_vs_iowa_db": round(float(np.sqrt(np.mean((a - b) ** 2))), 2),
        }
        print(dyn, summary[dyn])
    steps = {}
    for src in ("ours_lw_db", "iowa_db"):
        mean = {d: float(np.mean([data[src][d][m] for m in notes])) for d in DYNAMICS}
        steps[src] = {"mf_minus_pp": mean["mf"] - mean["pp"], "ff_minus_mf": mean["ff"] - mean["mf"]}
        print(src, {k: round(v, 1) for k, v in steps[src].items()})
    data.update({"shape": shape, "summary": summary, "steps": steps})
    (OUT / "levels.json").write_text(
        json.dumps(data, indent=1) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()
