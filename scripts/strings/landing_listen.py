"""The fingers' landing as a gesture, by ear (docs/strings/GESTURES_PLAN.md G4): one invented
slurred phrase per instrument, its notes' ``landing_x`` drawn by the gestures planner at degree 0
(today's player: every landing its 8 ms), 0.5 and 1 (two seeds), and one take with every landing
at the player's longest (100 ms). The bow's own gestures stay the rule's (``attack_x`` at degree
0), so only the landings differ. Loudness-matched at -20 LUFS.

The phrase isolates the landing: on the second string, slurred steps up and down (each new note a
finger landing or lifting under a moving bow), quarters, a half, eighths, a whole note. mf, 80 a
quarter.

    uv run python scripts/strings/landing_listen.py [--jobs 2] [--only violin,cello]

Writes reports/strings/gestures/landing/<instrument>/*.wav, screen.json (each take's landing
times and when each note's pitch is held) and the planner's reasons in plan_<take>.json.

``--lift``: instead, the lift's A / B (reports/strings/gestures/finger/pad/README.md "The lift's
pull-off"): take a with the held string returning to its line (``pad.PAD_RETURN_S``, the default)
and held where it was caught (0), to reports/strings/gestures/landing/lift/.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))

from gestures_listen import INSTRUMENTS, LEAD_S, LUFS, STYLE, TAIL_S, ly  # noqa: E402

from tutti.score import REPO, flags  # noqa: E402
from tutti.score import fill as score_fill  # noqa: E402
from tutti.score import plan as rplan  # noqa: E402

OUT = REPO / "reports" / "strings" / "gestures" / "landing"
# (semitones above the second string, duration in LilyPond, the slur's mark); one slur a bar
PHRASE = (
    [(2, "4", "("), (4, "4", ""), (5, "4", ""), (7, "4", ")")],
    [(9, "2", "("), (7, "4", ""), (5, "4", ")")],
    [(4, "8", "("), (5, "8", ""), (7, "8", ""), (9, "8", ""), (7, "8", ""), (5, "8", ""),
     (4, "8", ""), (2, "8", ")")],
    [(4, "1", "")],
)  # fmt: skip
# take name -> (the landing's degree, seed), or a factor on every landing (by hand)
TAKES = {
    "a_degree0": (0.0, 1),
    "b_degree0.5_seed1": (0.5, 1),
    "c_degree1_seed1": (1.0, 1),
    "d_degree1_seed2": (1.0, 2),
    "e_all_longest_x12.5": 12.5,
}


def score_text(instrument: str, low: int) -> str:
    bars = []
    for k, bar in enumerate(PHRASE):
        notes = []
        for j, (iv, dur, mark) in enumerate(bar):
            dyn = "\\mf" if k == 0 and j == 0 else ""
            notes.append(ly(low + iv) + dur + dyn + mark)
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


def _planned(instrument: str, work: Path) -> Path:
    from tutti.strings import player_spec as ps

    low = ps.build(instrument)["constants"]["OPEN_MIDI"][1]
    src = work / f"{instrument}.ly"
    src.write_text(score_text(instrument, low), encoding="utf-8", newline="\n")
    filled = score_fill(
        src, "p", STYLE, REPO / "config" / "strings" / instrument / "manifest.json",
        rplan.profile(instrument),
    )  # fmt: skip
    path = work / f"{instrument}.json"
    path.write_text(json.dumps(filled), encoding="utf-8", newline="\n")
    return path


# A note's key is held this long into the next note's (``tutti.strings.violin.score``'s): the
# player reads joined notes from keys that overlap. Without it (this script until 2026-12-12)
# every note's key went up as the next went down, and the player took each falling note's upper
# finger off as from a string the bow has left: held 0.15 s, eased through its damping touch for
# 0.08 s, then lifted, so the lower note came 0.23 s late out of a muffled touch.
KEY_OVERLAP_S = 0.01


def _events(planned: dict):
    """The key events and the strokes (one per slur) of the planned part."""
    from tutti.woodwind.air import Event

    ev, strokes = [], []
    notes, times = planned["part"]["notes"], planned["times_s"]
    for i, (n, (t0, t1)) in enumerate(zip(notes, times, strict=True)):
        vel = float(n["fields"]["level"]["value"])
        joined = i + 1 < len(times) and abs(times[i + 1][0] - t1) < 1e-9
        ev += [Event(t0 + LEAD_S, int(n["midi"]), True, vel),
               Event(t1 + LEAD_S + (KEY_OVERLAP_S if joined else 0.0), int(n["midi"]), False,
                     vel)]  # fmt: skip
        if n["slurred"] and strokes:
            strokes[-1] = (strokes[-1][0], t1 + LEAD_S)
        else:
            strokes.append((t0 + LEAD_S, t1 + LEAD_S))
    ev.sort(key=lambda e: (e.t_s, e.on))
    return ev, strokes, times[-1][1] + LEAD_S + TAIL_S


def _held_s(y: np.ndarray, fs: int, t0: float, t1: float, midi: int) -> float | None:
    """When the note's pitch is first held (within 30 c for 30 ms) after ``t0``, in seconds."""
    from tutti.woodwind.air import yin_track

    f_new = 440.0 * 2 ** ((midi - 69) / 12)
    a, b = int(max(t0 - 0.05, 0.0) * fs), int(min(t1, t0 + 0.6) * fs)
    tt, f0, _r = yin_track(
        y[a:b], fs, fmin=0.7 * f_new, fmax=1.4 * f_new, frame_s=max(0.02, 3 / f_new)
    )
    tt = tt + a / fs - t0
    ok = np.abs(1200 * np.log2(np.where(np.isfinite(f0), f0, 1.0) / f_new)) < 30
    hold = max(1, int(round(0.03 / (tt[1] - tt[0]))))
    for i in range(len(ok) - hold):
        if tt[i] >= 0.0 and ok[i : i + hold].all():
            return float(tt[i])
    return None


def render(job: tuple[str, str, object, str, float | None, str | None]) -> dict:
    """``job``: the instrument, the take, its landings, the work folder, the held string's return
    time (None: the instrument's own) and the file to write (None: the take's own)."""
    instrument, take, how, work, return_s, dest_name = job
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    from scipy.signal import resample_poly

    from tutti.strings import player_spec as ps
    from tutti.strings.violin import pad as pd

    m = ps.instrument_module(instrument)
    if return_s is not None:  # (set on every job of a run that sets it at all: workers are reused)
        pd.PAD_RETURN_S = return_s
    path = Path(work) / f"{instrument}.json"
    degree, seed = how if isinstance(how, tuple) else (0.0, 1)
    planned = rplan.part(path, instrument, STYLE, gestures="default", gestures_degree=0.0,
                         landing_degree=degree, seed=seed, bowing="player")  # fmt: skip
    landings = rplan.landings_of(planned, offset_s=LEAD_S)
    if not isinstance(how, tuple):
        landings = [(t, float(how)) for t, _x in landings]
    ev, strokes, sec = _events(planned)
    ctl = m.perform(ev, sec, seed=1, strokes=strokes, landings=landings)
    out = m.simulate(ctl)
    x = np.asarray(out["radiated"], dtype=float)
    fs_sim = round(len(x) / sec)
    y = resample_poly(x, 48_000, fs_sim) if fs_sim != 48_000 else x
    meter = pyln.Meter(48_000)
    y = pyln.normalize.loudness(y, meter.integrated_loudness(y), LUFS)
    dest = OUT / instrument / f"{take}.wav" if dest_name is None else OUT / dest_name
    dest.parent.mkdir(parents=True, exist_ok=True)
    sf.write(dest, y.astype(np.float32), 48_000, subtype="FLOAT")
    if dest_name is None:
        (dest.parent / f"plan_{take}.json").write_text(
            json.dumps({"landings": landings, "notes": planned["part"]["notes"]}, indent=1),
            encoding="utf-8", newline="\n",
        )  # fmt: skip
    end = planned["times_s"][-1][1] + LEAD_S
    tail_db = 10 * np.log10(
        (np.mean(y[int((end + 0.3) * 48_000) : int((end + 0.7) * 48_000)] ** 2) + 1e-30)
        / (np.mean(y[int((end - 1.1) * 48_000) : int((end - 0.1) * 48_000)] ** 2) + 1e-30)
    )
    own_s = float(ps.build(instrument)["constants"]["FINGER_CLOSE_S"])
    x_at = {round(t, 6): v for t, v in landings}
    notes = []
    for n, (t0, t1) in zip(planned["part"]["notes"], planned["times_s"], strict=True):
        fx = x_at.get(round(t0 + LEAD_S, 6))
        notes.append(
            {
                "on_s": t0 + LEAD_S,
                "landing_ms": None if fx is None else round(1e3 * own_s * fx, 1),
                "held_ms": (lambda h: None if h is None else round(1e3 * h))(
                    _held_s(y, 48_000, t0 + LEAD_S, t1 + LEAD_S, int(n["midi"]))
                ),
            }
        )
    return {"instrument": instrument, "take": take, "finite": bool(np.isfinite(y).all()),
            "tail_db_re_last_note": round(float(tail_db), 1), "notes": notes}  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--only", default=",".join(INSTRUMENTS))
    ap.add_argument("--lift", action="store_true", help="the lift's A / B instead (lift/)")
    args = ap.parse_args()
    names = [s for s in args.only.split(",") if s]
    work = OUT / "_work"
    work.mkdir(parents=True, exist_ok=True)
    for name in names:
        _planned(name, work)
    if args.lift:
        from tutti.strings.violin import pad as pd

        ab = {"string_returns": pd.PAD_RETURN_S, "string_held": 0.0}
        jobs = [(name, "a_degree0", TAKES["a_degree0"], str(work), ret, f"lift/{name}_{tag}.wav")
                for name in names for tag, ret in ab.items()]  # fmt: skip
        with ProcessPoolExecutor(args.jobs) as ex:
            results = list(ex.map(render, jobs))
        for (_n, _t, _h, _w, ret, dest), r in zip(jobs, results, strict=True):
            r["file"], r["return_s"] = dest, ret
            print(f"{dest:36} the tail after the last lift {r['tail_db_re_last_note']:+6.1f} dB"
                  " re the last note")  # fmt: skip
        (OUT / "lift" / "screen.json").write_text(
            json.dumps(results, indent=1) + "\n", encoding="utf-8", newline="\n"
        )
        return
    jobs = [(name, take, how, str(work), None, None)
            for name in names for take, how in TAKES.items()]  # fmt: skip
    with ProcessPoolExecutor(args.jobs) as ex:
        results = list(ex.map(render, jobs))
    (OUT / "screen.json").write_text(
        json.dumps(results, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    for r in results:
        ms = " ".join(
            "-" if n["landing_ms"] is None else f"{n['landing_ms']:.0f}" for n in r["notes"]
        )
        held = " ".join("-" if n["held_ms"] is None else f"{n['held_ms']}" for n in r["notes"])
        print(f"{r['instrument']:6} {r['take']:22} landing ms [{ms}]\n{'':30} held ms    [{held}]")


if __name__ == "__main__":
    main()
