"""The finger's landing, by ear (docs/strings/GESTURES_PLAN.md "the finger's landing"): one invented
phrase per instrument at several landing times (``player.FINGER_CLOSE_S``: the press from the first
touch to the stop, today 8 ms, provisional), every other setting today's. No measurement of the
landing time exists (Kazennikov & Wiesendanger 2009 sampled at 200 Hz and saw only that the finger's
velocity peaks at the impact), so the ear sets the range.

The phrase (on the instrument's second string, mf, vibrato and the human variation on):
1. a slur up five notes (each a finger landing while the bow sounds: a hammer-on), then down
   (each a finger lifting: unchanged, a control);
2. the same notes separate bows (each landing at a bow change);
3. a slow slur, two half notes a whole step apart, the second a landing (where a gentle finger
   would sound most).

    uv run python scripts/strings/finger_landing_listen.py [--jobs 2] [--only violin,cello,bass]

Writes reports/strings/gestures/finger/listen/<instrument>/close_<ms>ms.wav (-20 LUFS) and
screen.json: per landing, the dip of the sound at the change (10 ms RMS, the lowest within 60 ms
after the landing, dB re the median of the 100 ms before) and how long the dip lasts (under -3 dB).
"""

from __future__ import annotations

import argparse
import json
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pyloudnorm as pyln
import soundfile as sf

from tutti.score import REPO

OUT = REPO / "reports" / "strings" / "gestures" / "finger" / "listen"
INSTRUMENTS = ("violin", "cello", "bass")
CLOSE_MS = (4, 8, 16, 32, 64)
LUFS = -20.0
STEPS = (0, 2, 4, 5, 7)  # a major scale's first five notes above the open string
NOTE_S = {"violin": 0.3, "viola": 0.3, "cello": 0.36, "bass": 0.45}  # a slurred note's length


def phrase(instrument: str):
    """-> (notes [(t0, t1, midi)], strokes [(t0, t1)], landings [t])."""
    from tutti.strings import player_spec as ps

    om = ps.build(instrument)["constants"]["OPEN_MIDI"][1]
    d = NOTE_S[instrument]
    notes, strokes, landings = [], [], []
    t = 0.3
    # 1. a slur up and down (the notes overlap by 10 ms: a key pressed while another is held)
    seq = [om + s for s in STEPS] + [om + s for s in reversed(STEPS[:-1])]
    t0 = t
    for k, m in enumerate(seq):
        notes.append((t, t + d + (0.01 if k < len(seq) - 1 else 0.0), m))
        if 0 < k < len(STEPS):
            landings.append(t)
        t += d
    strokes.append((t0, t))
    t += 0.5
    # 2. separate bows
    for k, s in enumerate(STEPS):
        notes.append((t, t + d, om + s))
        strokes.append((t, t + d))
        if k > 0:
            landings.append(t)
        t += d
    t += 0.5
    # 3. a slow slur, a whole step up
    notes += [(t, t + 1.01, om + 2), (t + 1.0, t + 2.0, om + 4)]
    strokes.append((t, t + 2.0))
    landings.append(t + 1.0)
    return notes, strokes, landings, t + 2.0 + 1.2


def _dip(y: np.ndarray, fs: int, t: float) -> tuple[float, float]:
    w = int(0.01 * fs)
    env = np.sqrt(np.convolve(y**2, np.ones(w) / w, mode="same") + 1e-20)
    i = int(t * fs)
    ref = np.median(env[i - int(0.1 * fs) : i])
    seg = env[i : i + int(0.06 * fs)]
    db = 20 * np.log10(seg / ref)
    return float(db.min()), float((db < -3.0).sum() / fs)


def _dir(instrument: str, plain: bool):
    return OUT / "_plain" / instrument if plain else OUT / instrument


def render(job: tuple[str, int, bool]) -> dict:
    instrument, ms, plain = job
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    from tutti.strings import player_spec as ps
    from tutti.strings.violin import player
    from tutti.woodwind.air import Event

    player.FINGER_CLOSE_S = ms / 1000.0  # every job sets it (a process pool keeps modules)
    m = ps.instrument_module(instrument)
    notes, strokes, landings, sec = phrase(instrument)
    ev = []
    for t0, t1, mm in notes:
        ev += [Event(t0, mm, True, 0.5), Event(t1, mm, False, 0.5)]
    ev.sort(key=lambda e: (e.t_s, e.on))
    ctl = m.perform(ev, sec, seed=1, strokes=strokes, vibrato=not plain, natural=not plain)
    out = m.simulate(ctl)
    x = np.asarray(out["radiated"], dtype=float)
    fs_sim = round(len(x) / sec)
    from scipy.signal import resample_poly

    y = resample_poly(x, 48_000, fs_sim) if fs_sim != 48_000 else x
    meter = pyln.Meter(48_000)
    y = pyln.normalize.loudness(y, meter.integrated_loudness(y), LUFS)
    dest = _dir(instrument, plain) / f"close_{ms:02d}ms.wav"
    dest.parent.mkdir(parents=True, exist_ok=True)
    sf.write(dest, y.astype(np.float32), 48_000, subtype="FLOAT")
    dips = [_dip(y, 48_000, t) for t in landings]
    return {"instrument": instrument, "close_ms": ms, "landings_s": landings, "dips": dips}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--only", default=",".join(INSTRUMENTS))
    ap.add_argument("--screen-only", action="store_true", help="screen the WAVs already written")
    ap.add_argument(
        "--plain", action="store_true", help="vibrato and the human variation off (screen only)"
    )
    ap.add_argument(
        "--close", default=",".join(map(str, CLOSE_MS)), help="landing times in ms (comma list)"
    )
    args = ap.parse_args()
    names = [s for s in args.only.split(",") if s]
    closes = [int(s) for s in args.close.split(",") if s]
    jobs = [(name, ms, args.plain) for name in names for ms in closes]
    screen = OUT / ("screen_plain.json" if args.plain else "screen.json")
    # the screen keeps every take rendered so far, by (instrument, landing time)
    old = json.loads(screen.read_text(encoding="utf-8")) if screen.exists() else []
    kept = {(r["instrument"], r["close_ms"]): r for r in old}
    if args.screen_only:
        results = [kept[(name, ms)] for name, ms, _p in jobs]
    else:
        with ProcessPoolExecutor(args.jobs) as ex:
            results = list(ex.map(render, jobs))
    with ProcessPoolExecutor(args.jobs) as ex:
        changes = list(ex.map(pitch_changes, jobs))
    for r, c in zip(results, changes, strict=True):
        r["change_s"] = c
        kept[(r["instrument"], r["close_ms"])] = r
    merged = sorted(
        kept.values(), key=lambda r: (INSTRUMENTS.index(r["instrument"]), r["close_ms"])
    )
    screen.write_text(json.dumps(merged, indent=1), encoding="utf-8", newline="\n")
    for r in results:
        dips = " ".join(f"{d:5.1f}/{1e3 * s:3.0f}" for d, s in r["dips"])
        ch = " ".join("  - " if c is None else f"{1e3 * c:4.0f}" for c in r["change_s"])
        print(f"{r['instrument']:6} {r['close_ms']:2d} ms  dip dB / ms under -3: {dips}")
        print(f"{'':12} the new pitch held (ms after the landing): {ch}")


def pitch_changes(job: tuple[str, int, bool]) -> list[float | None]:
    """Per landing: the time from the landing until the sound's pitch (YIN) is within 30 cents of
    the new note and stays there 30 ms (None: never within 0.3 s)."""
    instrument, ms, plain = job
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    from tutti.woodwind.air import yin_track

    y, fs = sf.read(_dir(instrument, plain) / f"close_{ms:02d}ms.wav")
    notes, _strokes, landings, _sec = phrase(instrument)
    target = {round(t0, 6): mm for t0, _t1, mm in notes}
    out: list[float | None] = []
    for t in landings:
        f_new = 440.0 * 2 ** ((target[round(t, 6)] - 69) / 12)
        a, b = int((t - 0.02) * fs), int((t + 0.35) * fs)
        frame = max(0.02, 2.5 / f_new)
        tt, f0, _rms = yin_track(y[a:b], fs, fmin=0.7 * f_new, fmax=1.5 * f_new, frame_s=frame)
        tt = tt - 0.02  # yin_track's times are the frames' middles; re the landing
        ok = np.abs(1200 * np.log2(np.where(np.isfinite(f0), f0, 1.0) / f_new)) < 30
        hold = max(1, int(round(0.03 / (tt[1] - tt[0]))))
        got = None
        for i in range(ok.size - hold):
            if tt[i] >= 0 and ok[i : i + hold].all():
                got = float(tt[i])
                break
        out.append(got)
    return out


if __name__ == "__main__":
    main()
