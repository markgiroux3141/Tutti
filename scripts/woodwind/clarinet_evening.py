# ruff: noqa: E501  (the tables' prints)
"""The clarinet player's evening (``clarinet_player.evened``, ``Habits.even``): measured.

A player hears a note sound louder or softer than its neighbours at the same written dynamic and
plays it that much softer or louder. Here the clarinet's held notes are measured at each written
dynamic (data/scores/sketches/clarinet_chromatic.ly through the session, every note D3-A#5 held
2 s, the sound power of the take's 18 channels: ``clarinet_evenness.ours``), and for each note
and dynamic the velocity is found at which the note sounds at its neighbours' smooth line: the
mean of the other notes' levels at that dynamic weighted by a Gaussian of ``SIGMA`` semitones
(the note itself left out). The broad shape of the range stays (a player does not make the
throat as loud as the clarion's top), the note-to-note steps go.

    uv run python scripts/woodwind/clarinet_evening.py measure     # ~10 min: the six dynamics
    uv run python scripts/woodwind/clarinet_evening.py table       # -> config/woodwind/clarinet_evening.json
    uv run python scripts/woodwind/clarinet_evening.py check       # the six dynamics played evened
    uv run python scripts/woodwind/clarinet_evening.py listen      # the A / B for the ear

``check`` plays the chromatic scale with ``Habits.even`` 1 (``player.json`` frozen with it for
the run, then frozen back) and writes the evened levels beside the measured ones. Re-run all
three after anything that moves the clarinet's levels (the vents, the breath's table), then
``python -m tutti.woodwind.player_spec --freeze clarinet``.

``listen`` renders the break's line (data/scores/sketches/clarinet_break_levels.ly) and the
held chromatic scale at mf and p through the session (its take at -20 LUFS), as played and
evened, and each note's sound power.

-> reports/woodwind/clarinet/evening/levels.json, listen/
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

import numpy as np
import soundfile as sf

from tutti.core.common import REPO
from tutti.rooms import levels
from tutti.strings import directivity_kinds as dk
from tutti.woodwind import clarinet as cl
from tutti.woodwind import clarinet_player as cp
from tutti.woodwind import player_spec

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clarinet_evenness as ce  # noqa: E402

OUT = REPO / "reports" / "woodwind" / "clarinet" / "evening"
# The written dynamics measured and their velocities (config/styles/woodwind/clarinet.json)
DYNAMICS = {"pp": 0.0, "p": 0.12, "mf": 0.25, "f": 0.6, "ff": 0.85, "fff": 1.0}
SIGMA = 3.0  # semitones, the neighbours' line (design: a third either side carries most weight)


def measure(tag: str) -> dict[str, dict[int, float]]:
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        for dyn in DYNAMICS:
            out[dyn] = ce.ours(dyn, Path(tmp))
            print(f"{tag} {dyn} played", flush=True)
    return out


BREAK = REPO / "data" / "scores" / "sketches" / "clarinet_break_levels.ly"


def render(score: Path, wav: Path, tmp: Path) -> list[float]:
    """The session's take of ``score`` (its part ``cl``) to ``wav``, and each note's sound power
    over its middle half (a staccato note's sounding share), dB re 1 pW."""
    req = subprocess.run(
        [str(ce.TUTTI), "request", str(score), "--part", "cl"],
        capture_output=True, text=True, check=True, cwd=REPO,
    )  # fmt: skip
    ch = tmp / "ch.wav"
    subprocess.run(
        [str(ce.TUTTI), "render", str(score), "--part", "cl", "-o", str(wav), "--channels", str(ch)],
        capture_output=True, text=True, check=True, cwd=REPO,
    )  # fmt: skip
    x, fs = sf.read(ch, dtype="float64")
    along = list(dk.kind("clarinet").places().values())
    out = []
    for n in json.loads(req.stdout)["line"]:
        d = n["dur_s"] * (cp.PLAIN.stacc if "stacc" in n["art"].split() else 1.0)
        a, b = n["onset_s"] + 0.25 * d, n["onset_s"] + 0.75 * d
        out.append(levels.sources_power_db(x[int(a * fs) : int(b * fs)].T, along, fs))
    return out


@contextmanager
def with_even(even: float):
    """``player.json`` frozen with ``PLAIN.even`` set, for a block; frozen back after."""
    plain = cp.PLAIN
    try:
        cp.PLAIN = replace(plain, even=even)
        player_spec.path("clarinet").write_text(
            player_spec._text(player_spec.build("clarinet")), encoding="utf-8", newline="\n"
        )
        yield
    finally:
        cp.PLAIN = plain
        player_spec.freeze("clarinet")


def listen(d: dict) -> None:
    out = OUT / "listen"
    out.mkdir(parents=True, exist_ok=True)
    rows: dict = {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        scores = {"break_line": BREAK}
        for dyn in ("mf", "p"):
            sc = tmp / f"chromatic_{dyn}.ly"
            text = ce.SCORE.read_text(encoding="utf-8").replace("\\mf", f"\\{dyn}")
            sc.write_text(text, encoding="utf-8", newline="\n")
            scores[f"chromatic_{dyn}"] = sc
        for take, even in (("A_played", 0.0), ("B_evened", 1.0)):
            with with_even(even):
                for name, sc in scores.items():
                    wav = tmp / f"{name}_{take}.wav"
                    rows.setdefault(name, {})[take] = render(sc, wav, tmp)
                    shutil.copy(wav, out / f"{name}_{take}.wav")
                    print(f"{name} {take}", flush=True)
    d["listen_lw_db"] = rows
    for name, r in rows.items():
        for take, v in r.items():
            v = np.array(v)
            jag = np.abs(v[1:-1] - (v[:-2] + v[2:]) / 2)
            print(f"{name:14} {take:9} note to note: median {np.median(jag):.2f} dB, worst "
                  f"{jag.max():.2f} dB")  # fmt: skip


def neighbours(levels: dict[int, float]) -> dict[int, float]:
    """Each note's neighbours' line: the other notes' levels, Gaussian-weighted."""
    notes = sorted(levels)
    out = {}
    for m in notes:
        w = np.array([0.0 if k == m else np.exp(-0.5 * ((k - m) / SIGMA) ** 2) for k in notes])
        out[m] = float(np.sum(w * np.array([levels[k] for k in notes])) / w.sum())
    return out


def table(meas: dict[str, dict[int, float]]) -> dict:
    vels = list(DYNAMICS.values())
    notes = sorted(meas["mf"])
    lines = {d: neighbours(meas[d]) for d in DYNAMICS}
    add = {}
    for m in notes:
        lv = np.maximum.accumulate([meas[d][m] for d in DYNAMICS])
        lv = lv + 1e-6 * np.arange(lv.size)  # strictly increasing for the inverse
        row = []
        for d, v in DYNAMICS.items():
            target = lines[d][m]
            if target >= lv[-1]:
                want = vels[-1]
            elif target <= lv[0]:
                want = vels[0]
            else:
                want = float(np.interp(target, lv, vels))
            row.append(round(want - v, 4))
        add[m] = row
    return {"vels": vels, "add": add, "lines": lines}


def stats(levels: dict[str, dict[int, float]]) -> dict:
    out = {}
    for d in DYNAMICS:
        v = np.array([levels[d][m] for m in sorted(levels[d])])
        jag = np.abs(v[1:-1] - (v[:-2] + v[2:]) / 2)
        line = neighbours(levels[d])
        off = np.array([levels[d][m] - line[m] for m in sorted(levels[d])])
        out[d] = {
            "mean_db": round(float(v.mean()), 2),
            "off_line_rms_db": round(float(np.sqrt(np.mean(off**2))), 2),
            "off_line_max_db": round(float(np.abs(off).max()), 2),
            "jag_median_db": round(float(np.median(jag)), 2),
            "jag_max_db": round(float(jag.max()), 2),
        }
    return out


def load() -> dict:
    path = OUT / "levels.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def save(d: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "levels.json").write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8", newline="\n")


def ints(d: dict) -> dict[str, dict[int, float]]:
    return {k: {int(m): float(x) for m, x in v.items()} for k, v in d.items()}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("step", choices=("measure", "table", "check", "listen"))
    a = ap.parse_args()
    d = load()
    if a.step == "measure":
        if player_spec.stale("clarinet"):
            raise SystemExit("player.json is stale: freeze it first")
        with with_even(0.0):  # as played, before the evening (the player's default since 12-16)
            d = {"lower_vent": cl.lower_vent_tag(), "measured_lw_db": measure("measured")}
        d["measured_stats"] = stats(ints(d["measured_lw_db"]))
        save(d)
        print(json.dumps(d["measured_stats"], indent=1))
    elif a.step == "table":
        if d.get("lower_vent") != cl.lower_vent_tag():
            raise SystemExit("measured on another lower vent: measure again")
        t = table(ints(d["measured_lw_db"]))
        cp.EVENING.write_text(
            json.dumps(
                {
                    "lower_vent": d["lower_vent"],
                    "vels": t["vels"],
                    "add": {str(m): r for m, r in t["add"].items()},
                    "source": "scripts/woodwind/clarinet_evening.py: each note's held sound power "
                    "through the session at pp p mf f ff fff (reports/woodwind/clarinet/evening/"
                    f"levels.json), the velocity at which it meets its neighbours' line (Gaussian, "
                    f"{SIGMA:g} semitones, itself left out; design), minus the dynamic's velocity",
                },
                indent=1,
            )
            + "\n",
            encoding="utf-8",
            newline="\n",
        )
        print(f"wrote {cp.EVENING}")
        for m, r in t["add"].items():
            print(f"{ce.name(m):5} " + " ".join(f"{x:+.3f}" for x in r))
    elif a.step == "listen":
        if player_spec.stale("clarinet"):
            raise SystemExit("player.json is stale: freeze it (with the evening's table) first")
        listen(d)
        save(d)
    else:
        if player_spec.stale("clarinet"):
            raise SystemExit("player.json is stale: freeze it (with the evening's table) first")
        with with_even(1.0):
            d["evened_lw_db"] = measure("evened")
        d["evened_stats"] = stats(ints(d["evened_lw_db"]))
        save(d)
        for k in ("measured_stats", "evened_stats"):
            print(k)
            for dyn, s in d[k].items():
                print(f"  {dyn:4} {s}")


if __name__ == "__main__":
    main()
