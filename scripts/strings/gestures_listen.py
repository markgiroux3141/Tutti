"""G3, the gestures' listening set (docs/strings/GESTURES_PLAN.md): one invented phrase per
instrument, its notes' attack_x drawn by the gestures planner at degree 0 (today's player), 0.5
and 1 (two seeds each), and two takes with factors set by hand (every bow start slower, every one
faster; the strings' limits hold). Loudness-matched at -20 LUFS.

The phrase isolates the attack: from the instrument's lowest open string up a major scale, separate
bows (bow changes), a rest (a start from rest), four staccato notes (each from rest), two halves, a
whole note back on the open string (the cello's C, the bass's E: their limits). mf, 80 a quarter.

    uv run python scripts/strings/gestures_listen.py [--jobs 2] [--only violin,cello]

Writes reports/strings/gestures/listen/<instrument>/*.wav and README.md's table (each take's
factors and its notes' level and time to speak), the planner's reasons in plan_<take>.json.
"""

from __future__ import annotations

import argparse
import json
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
import soundfile as sf

from tutti.score import REPO, flags
from tutti.score import fill as score_fill
from tutti.score import plan as rplan

OUT = REPO / "reports" / "strings" / "gestures" / "listen"
STYLE = REPO / "config" / "styles" / "strings" / "default.json"
INSTRUMENTS = ("violin", "viola", "cello", "bass")
LEAD_S = 0.3  # silence before the first note
TAIL_S = 1.2  # the ring after the last
LUFS = -20.0
NAMES = ("c", "cis", "d", "ees", "e", "f", "fis", "g", "aes", "a", "bes", "b")
# (semitones above the lowest open string, duration in LilyPond, marks); None a rest
PHRASE = (
    [(0, "4", ""), (2, "4", ""), (4, "4", ""), (5, "4", "")],
    [(7, "2", ""), (None, "4", ""), (0, "4", "")],
    [(9, "4", "-."), (7, "4", "-."), (5, "4", "-."), (4, "4", "-.")],
    [(2, "2", ""), (4, "2", "")],
    [(0, "1", "")],
)
# take name -> (degree, seed) for the planner, or a factor on every bow start (by hand)
TAKES = {
    "a_degree0": (0.0, 1),
    "b_degree0.5_seed1": (0.5, 1),
    "c_degree0.5_seed2": (0.5, 2),
    "d_degree1_seed1": (1.0, 1),
    "e_degree1_seed2": (1.0, 2),
    "f_all_slower_x0.5": 0.5,
    "g_all_faster_x2": 2.0,
}


def ly(midi: int) -> str:
    octave = midi // 12 - 4
    return NAMES[midi % 12] + ("'" * octave if octave > 0 else "," * -octave)


def score_text(instrument: str, low: int) -> str:
    bars = []
    for k, bar in enumerate(PHRASE):
        notes = []
        for j, (iv, dur, marks) in enumerate(bar):
            dyn = "\\mf" if k == 0 and j == 0 else ""
            notes.append(("r" if iv is None else ly(low + iv)) + dur + marks + dyn)
        bars.append("  " + " ".join(notes) + " |")
    return "\n".join(
        [
            "\\tutti {",
            f'  format = "{flags.ts_format()}"',
            f"  part p {instrument} solo",
            "}",
            "",
            "p = {",
            "  \\time 4/4 \\tempo 4 = 80",
            *bars,
            "}",
            "",
        ]
    )


def _planned(instrument: str, work: Path) -> tuple[Path, dict]:
    from tutti.strings import player_spec as ps

    low = ps.build(instrument)["constants"]["OPEN_MIDI"][0]
    src = work / f"{instrument}.ly"
    src.write_text(score_text(instrument, low), encoding="utf-8", newline="\n")
    filled = score_fill(
        src, "p", STYLE, REPO / "config" / "strings" / instrument / "manifest.json",
        rplan.profile(instrument),
    )  # fmt: skip
    path = work / f"{instrument}.json"
    path.write_text(json.dumps(filled), encoding="utf-8", newline="\n")
    return path, filled


def _events(planned: dict):
    from tutti.woodwind.air import Event

    ev, arts = [], []
    for n, (t0, t1) in zip(planned["part"]["notes"], planned["times_s"], strict=True):
        f = n["fields"]
        vel = float(f["level"]["value"])
        ev += [Event(t0 + LEAD_S, int(n["midi"]), True, vel), Event(t1 + LEAD_S, int(n["midi"]),
                                                                       False, vel)]  # fmt: skip
        if f.get("stroke", {}).get("value") == "staccato":
            arts.append((t0 + LEAD_S, t1 + LEAD_S, "staccato"))
    return ev, arts, planned["times_s"][-1][1] + LEAD_S + TAIL_S


def _speak_s(x: np.ndarray, fs: int, t0: float, t1: float) -> tuple[float, float]:
    """A note's level (dB re the take's loudest note, set later) and the time its 10 ms RMS takes
    to reach -6 dB under its own peak (the attack's length as heard)."""
    a, b = int(t0 * fs), int(t1 * fs)
    seg = x[a:b]
    w = int(0.01 * fs)
    rms = np.sqrt(np.convolve(seg**2, np.ones(w) / w, mode="valid") + 1e-20)
    peak = rms.max()
    i = int(np.argmax(rms >= peak * 0.5))
    return 20 * np.log10(peak), i / fs


def render(job: tuple[str, str, object, str]) -> dict:
    instrument, take, how, work = job
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    from tutti.strings import player_spec as ps

    m = ps.instrument_module(instrument)
    path = Path(work) / f"{instrument}.json"
    if isinstance(how, tuple):
        degree, seed = how
        planned = rplan.part(path, instrument, STYLE, gestures="default", gestures_degree=degree,
                             seed=seed, bowing="plan")  # fmt: skip
        gestures = rplan.gestures_of(planned, offset_s=LEAD_S)
    else:
        planned = rplan.part(path, instrument, STYLE, gestures="default", gestures_degree=0.0,
                             bowing="plan")  # fmt: skip
        gestures = [(t, float(how)) for t, _x in rplan.gestures_of(planned, offset_s=LEAD_S)]
    ev, arts, sec = _events(planned)
    ctl = m.perform(ev, sec, seed=1, gestures=gestures, articulations=arts)
    out = m.simulate(ctl)
    x = np.asarray(out["radiated"], dtype=float)
    fs_sim = round(len(x) / sec)
    from scipy.signal import resample_poly

    y = resample_poly(x, 48_000, fs_sim) if fs_sim != 48_000 else x
    meter = pyln.Meter(48_000)
    y = pyln.normalize.loudness(y, meter.integrated_loudness(y), LUFS)
    dest = OUT / instrument / f"{take}.wav"
    dest.parent.mkdir(parents=True, exist_ok=True)
    sf.write(dest, y.astype(np.float32), 48_000, subtype="FLOAT")
    (dest.parent / f"plan_{take}.json").write_text(
        json.dumps({"gestures": gestures, "notes": planned["part"]["notes"]}, indent=1),
        encoding="utf-8", newline="\n",
    )  # fmt: skip
    notes = []
    for t0, t1 in planned["times_s"]:
        lvl, sp = _speak_s(y, 48_000, t0 + LEAD_S, t1 + LEAD_S)
        x_at = dict((round(t, 6), v) for t, v in gestures).get(round(t0 + LEAD_S, 6))
        notes.append({"on_s": t0 + LEAD_S, "attack_x": x_at, "level_db": lvl, "speak_s": sp})
    return {"instrument": instrument, "take": take, "notes": notes}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--only", default=",".join(INSTRUMENTS))
    args = ap.parse_args()
    names = [s for s in args.only.split(",") if s]
    work = OUT / "_work"
    work.mkdir(parents=True, exist_ok=True)
    for name in names:
        _planned(name, work)
    jobs = [(name, take, how, str(work)) for name in names for take, how in TAKES.items()]
    with ProcessPoolExecutor(args.jobs) as ex:
        results = list(ex.map(render, jobs))
    (OUT / "screen.json").write_text(json.dumps(results, indent=1), encoding="utf-8",
                                     newline="\n")  # fmt: skip
    for r in results:
        xs = " ".join("-" if n["attack_x"] is None else f"{n['attack_x']:.2f}" for n in r["notes"])
        sp = " ".join(f"{1e3 * n['speak_s']:.0f}" for n in r["notes"])
        print(f"{r['instrument']:6} {r['take']:20} x [{xs}]\n{'':27} speak ms [{sp}]")


if __name__ == "__main__":
    main()
