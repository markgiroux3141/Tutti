"""DM4 of docs/strings/VIOLIN_DIRECTIVITY_PLAN.md: four violins, each heard from its own side.

The user's test that started the plan: four violins with their own variation sounded like four
recordings through loudspeakers. Here the same part (Bach's Air, violin I, ``violin_ensemble.py``'s
``air_violin1``: the shared clock, each player's own onset scatter and seed) is played by four
players, each on **their own violin**: a body draw ``unit`` (the Stoppani's measured modes, the
unit's statistical tail and radiating areas under the fitted radiation law; unit 53 the draw nearest
the CNSM recordings, the others drawn from the same law) with that unit's own leans
(``directivity.leans``). The takes keep their bridge force (DM3), so each player's sound is made
afterwards toward each microphone.

**Free field, one spaced pair** (the pair heard in DM2): no room yet (DM5 waits for the room
engine's port). The stage in TU Berlin's room frame (+X toward the audience, +Y the players' left,
Z up), provisional, model knowledge of a string section's spacing: two desks 1.1 m apart front to
back, the stand partners 0.8 m apart; the pair 3 m in front of the first desk at the violins'
height, 1.2 m apart, centred on the section. Each player holds the violin as TU Berlin's violinist
(``directivity.hold``), turned about the vertical by their own yaw and rolled about the strings by
their own roll (sd ``FACING_SD_DEG`` each, ``rng(seed, "section hold <player>")``; provisional:
model knowledge, a section's players don't sit or hold alike). Each path: its delay (343 m/s) and
1 / r.

Files (each at -20 LUFS; the levels before matching in summary.json):

- ``01_section_directional``: the four, each with its directions;
- ``02_section_allround``: the same four takes with every direction their reference sound
  (today's), through the same paths: only the directions differ.

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. uv run python \\
        scripts/strings/violin_directivity_section.py render [--jobs 2]
            (the four takes, ``violin_ensemble.py take``, skipped if on disk)
    ... violin_directivity_section.py mix

-> reports/strings/section/air_violin1/takes/I_p<k>_dm4.*;
   reports/strings/violin/directivity/section/ (the wavs, summary.json)
"""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "strings"))
OUT = ROOT / "reports" / "strings" / "violin" / "directivity" / "section"
PIECE = "air_violin1"
TAKES = ROOT / "reports" / "strings" / "section" / PIECE / "takes"
TAG = "_dm4"
BARS = (1, 6)  # the Air's first phrase (to its repeat)
SEED = 1  # violin_ensemble's --seed: player k plays with seed 1000 + k
# Each player's violin: unit 53 the Stoppani's own draw (nearest its recordings), then the radiation
# fit's own units 1-3 (its expected spectrum was taken over units 1-8; design: any draw of the law)
UNITS = (53, 1, 2, 3)
# (x, y) m in the room frame: desk 1 at x = 0, desk 2 1.1 m behind; partners 0.8 m apart
# (provisional: model knowledge of a section's spacing)
SEATS_M = ((0.0, 0.4), (0.0, -0.4), (-1.1, 0.4), (-1.1, -0.4))
PAIR_X_M, PAIR_SPACING_M = 3.0, 1.2
FACING_SD_DEG = 8.0  # provisional: model knowledge (yaw about the vertical, roll about the strings)
C_AIR = 343.0


def take_stem(k: int) -> Path:
    return TAKES / f"I_p{k}{TAG}"


def render(args) -> None:
    """The four takes, ``args.jobs`` at a time (each ~5 x real time on one core)."""
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", PYTHONPATH=str(ROOT))
    todo = [k for k in range(len(UNITS)) if not take_stem(k).with_suffix(".json").exists()]
    procs: list[subprocess.Popen] = []
    for k in todo:
        cmd = [sys.executable, str(ROOT / "scripts" / "strings" / "violin_ensemble.py"), "take",
               PIECE, "--part", "I", "--player", str(k), "--seed", str(SEED), "--unit",
               str(UNITS[k]), "--bars", str(BARS[0]), str(BARS[1]), "--tag", TAG]  # fmt: skip
        log = open(take_stem(k).with_suffix(".log"), "w", encoding="utf-8")  # noqa: SIM115
        procs.append(subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT))
        while sum(p.poll() is None for p in procs) >= args.jobs:
            procs[[p.poll() is None for p in procs].index(True)].wait()
    for p in procs:
        p.wait()
    bad = [k for k in todo if not take_stem(k).with_suffix(".json").exists()]
    if bad:
        sys.exit(f"takes {bad} failed: see their .log")


def rot_z(deg: float) -> np.ndarray:
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def rot_y(deg: float) -> np.ndarray:
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]])


def player_hold(k: int) -> tuple[np.ndarray, float, float]:
    """Player k's violin axes in the room (columns x, y, z), their yaw and roll in degrees."""
    from tutti.core.common import rng
    from tutti.strings.violin import directivity as dv

    g = rng(SEED, f"section hold {k}")
    yaw, roll = (float(v) for v in g.normal(0.0, FACING_SD_DEG, 2))
    return rot_z(yaw) @ dv.hold() @ rot_y(roll), yaw, roll


def delayed(x: np.ndarray, d: float) -> np.ndarray:
    """``x`` later by ``d`` samples (fractional: a windowed sinc, as section_texture.seat)."""
    n = np.arange(-32, 33)
    h = np.sinc(n - (d - math.floor(d))) * np.hanning(n.size)
    y = np.convolve(x, h / h.sum(), mode="same")
    return np.concatenate([np.zeros(int(math.floor(d))), y])


def mix(args) -> None:
    import violin_directivity_listen as dl

    from tutti.core import common
    from tutti.strings.violin import directivity as dv
    from tutti.strings.violin import violin as vn

    fs = common.FS
    mics = [np.array([PAIR_X_M, side * PAIR_SPACING_M / 2, 0.0]) for side in (1.0, -1.0)]
    tracks = {"directional": [[], []], "allround": [[], []]}
    players = []
    metas = [
        json.loads(take_stem(k).with_suffix(".json").read_text(encoding="utf-8"))
        for k in range(len(UNITS))
    ]
    # each take starts at its first onset less its lead, on the shared clock
    offs = [m["first_onset_s"] - m["lead_s"] for m in metas]
    base = min(offs)
    for k in range(len(UNITS)):
        stem = take_stem(k)
        tk = dv.load_take(stem)
        assert tk.unit == UNITS[k], (tk.unit, UNITS[k])
        ch = dv.take_channels(tk)
        h, yaw, roll = player_hold(k)
        src = np.array([*SEATS_M[k], 0.0])
        ref48 = vn.to_wav(dv.toward(ch, dv.U0), fs)
        row = {"take": stem.name, "unit": tk.unit, "seat_m": list(SEATS_M[k]),
               "yaw_deg": round(yaw, 2), "roll_deg": round(roll, 2), "mics": []}  # fmt: skip
        off = offs[k] - base
        for m, mic in enumerate(mics):
            r = float(np.linalg.norm(mic - src))
            u = (mic - src) / r @ h  # the direction to the microphone, the violin's frame
            p48 = vn.to_wav(dv.toward(ch, u), fs)
            d = (off + r / C_AIR) * fs
            tracks["directional"][m].append(delayed(p48 / r, d))
            tracks["allround"][m].append(delayed(ref48 / r, d))
            row["mics"].append(
                {
                    "distance_m": round(r, 3),
                    "violin_frame": [round(float(v), 3) for v in u],
                    "level_re_reference_db": 10
                    * math.log10(float(np.mean(p48**2)) / float(np.mean(ref48**2))),
                }
            )
        players.append(row)
    summary = {
        "piece": PIECE,
        "bars": list(BARS),
        "law": dv.law().source,
        "pair": {"x_m": PAIR_X_M, "spacing_m": PAIR_SPACING_M},
        "facing_sd_deg": FACING_SD_DEG,
        "players": players,
        "files": {},
    }
    stereo = {}
    for i, (kind, chans) in enumerate(tracks.items(), start=1):
        n = max(t.size for tr in chans for t in tr)
        st = np.stack([sum(np.pad(t, (0, n - t.size)) for t in tr) for tr in chans], axis=1)
        name = f"{i:02d}_section_{kind}"
        dl.finish(name, st, summary["files"], OUT)
        summary["files"][name]["lr_coherence_by_octave"] = coherence(st, fs)
        stereo[kind] = st
    summary["directional_re_allround_db_by_octave"] = band_levels(
        stereo["directional"], fs
    ) - band_levels(stereo["allround"], fs)
    summary["directional_re_allround_db_by_octave"] = {
        str(b): [round(float(x), 2) for x in row]
        for b, row in zip(OCTAVES, summary["directional_re_allround_db_by_octave"], strict=True)
    }
    summary["units_tone_re_53_db"] = units_tone()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "summary.json").write_text(
        json.dumps(summary, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    keys = ("files", "directional_re_allround_db_by_octave", "units_tone_re_53_db")
    print(json.dumps({k: summary[k] for k in keys}, indent=1))


OCTAVES = (250, 500, 1000, 2000, 4000, 8000)


def _band(f: np.ndarray, b: float) -> np.ndarray:
    return (f >= b / math.sqrt(2)) & (f < b * math.sqrt(2))


def coherence(st: np.ndarray, fs: float) -> dict:
    """The two channels' magnitude-squared coherence (Welch, 85 ms segments), its mean per
    octave: 1 the same sound in both, near 0 two unrelated ones."""
    from scipy import signal

    f, c = signal.coherence(st[:, 0], st[:, 1], fs, nperseg=4096)
    return {str(b): round(float(np.mean(c[_band(f, b)])), 3) for b in OCTAVES}


def band_levels(st: np.ndarray, fs: float) -> np.ndarray:
    """Each channel's power per octave, dB: (octaves, channels)."""
    from scipy import signal

    f, p = signal.welch(st, fs, nperseg=8192, axis=0)
    return np.array([10 * np.log10(p[_band(f, b)].sum(axis=0)) for b in OCTAVES])


def units_tone() -> dict:
    """Each player's violin toward the reference direction re unit 53's, octave bands (dB of the
    power radiativity, closed form): how different the four violins are before any direction."""
    from tutti.strings.violin import body as bd
    from tutti.strings.violin import body_fit
    from tutti.strings.violin import violin as vn

    f = np.geomspace(177.0, 11300.0, 2000)
    bands = OCTAVES

    def power(unit: int) -> list[float]:
        modes = body_fit.modes(body_fit.load(vn.BODY_VIOLIN), vn.BODY, unit)
        r = np.abs(bd.radiativity(bd.direct_state_space(modes), f)) ** 2
        return [float(np.mean(r[(f >= b / math.sqrt(2)) & (f < b * math.sqrt(2))])) for b in bands]

    ref = power(53)
    return {
        str(u): {
            str(b): round(10 * math.log10(p / q), 1)
            for b, p, q in zip(bands, power(u), ref, strict=True)
        }
        for u in UNITS
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render")
    r.add_argument("--jobs", type=int, default=2)
    sub.add_parser("mix")
    args = ap.parse_args()
    {"render": render, "mix": mix}[args.cmd](args)


if __name__ == "__main__":
    main()
