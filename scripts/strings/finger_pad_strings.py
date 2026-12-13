"""The pad on the viola, the cello and the bass (docs/strings/FINGER_PLAN.md F5;
``tutti.strings.violin.pad``, each instrument's ``FINGER_MODEL``): does anything break? Every take
is played with today's finger ("press") and with the pad, on the Rust engine; the bass without its
C extension (the pad isn't built for the gate and the keys).

    OPENBLAS_NUM_THREADS=1 uv run python scripts/strings/finger_pad_strings.py <what> [--jobs 4]
        [--only viola,cello,bass]

- ``tune``: each string bowed open and stopped 2, 5, 7 and 12 semitones up, separate bows, the
  player's variation off: each note's pitch (cents re equal temperament, YIN's median over the
  note's second half) and level. The open string shows what the strings' stretch does alone
  (``pad.STRETCH_ON``: the viola's only; a bowed steel string swinging came out far sharp), the
  stops the finger.
- ``ring``: each string plucked open and stopped 3 and 7 semitones up: the decay (dB/s, a line
  through the 20 ms levels from 0.1 s) and the pitch. Seated, the pad is the instrument's fitted
  stop, so the stopped decays should hold.
- ``slow``: the symptom alone, as the violin's (``finger_pad_listen.py --slow``): the open second
  string bowed while the first finger presses a whole step up over two seconds, holds and lifts.
  Writes <instrument>/slow_press_<model>.wav.
- ``phrase``: the finger-landing probe's phrase (``finger_landing_listen.phrase``) as the player
  plays it today (the finger's 8 ms, vibrato and the human variation on). Writes
  <instrument>/phrase_<model>.wav and, per landing, the dip and when the new pitch is held.

Everything under reports/strings/gestures/finger/pad/<instrument>/ (WAVs at -20 LUFS, <what>.json).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))

from finger_pad_arts import PAD, SLOW, _module  # noqa: E402

INSTRUMENTS = ("viola", "cello", "bass")
MODELS = ("press", "pad")
LUFS = -20.0
NAMES = {"viola": "CGDA", "cello": "CGDA", "bass": "EADG", "violin": "GDAE"}


def _hz(midi: float) -> float:
    return 440.0 * 2 ** ((midi - 69) / 12)


def _events(notes):
    from tutti.woodwind.air import Event

    ev = []
    for t0, t1, m, v in notes:
        ev += [Event(t0, m, True, v), Event(t1, m, False, v)]
    ev.sort(key=lambda e: (e.t_s, e.on))
    return ev


def _sound(out) -> np.ndarray:
    from scipy.signal import resample_poly

    from tutti.strings.violin import engine as en

    return resample_poly(np.asarray(out["radiated"], dtype=float), 48_000, en.FS_SIM)


def _write(path: Path, y: np.ndarray) -> None:
    meter = pyln.Meter(48_000)
    z = pyln.normalize.loudness(y, meter.integrated_loudness(y), LUFS)
    path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(path, z.astype(np.float32), 48_000, subtype="FLOAT")


def _pitch(y: np.ndarray, a_s: float, b_s: float, f: float) -> float | None:
    """YIN's median over y[a:b], cents re f (None: no pitch found)."""
    from tutti.woodwind.air import yin_track

    seg = y[int(a_s * 48_000) : int(b_s * 48_000)]
    _t, f0, _r = yin_track(seg, 48_000, fmin=0.8 * f, fmax=1.25 * f, frame_s=max(0.03, 4 / f))
    f0 = f0[np.isfinite(f0)]
    return round(float(1200 * np.log2(np.median(f0) / f)), 1) if f0.size else None


def _level(y: np.ndarray, a_s: float, b_s: float) -> float:
    seg = y[int(a_s * 48_000) : int(b_s * 48_000)]
    return round(10 * math.log10(float(np.mean(seg**2)) + 1e-20), 1)


def _pad_rows(m, out) -> dict:
    if "finger_n" not in out:
        return {}
    fn = out["finger_n"]
    row = {"board_n_max": round(float(fn[:, :, 1].max()), 1)}
    if "tension_n" in out:
        rise = out["tension_n"] / np.asarray(m.tensions_n())[None, :]
        row["tension_rise_max_pct"] = round(100 * float(rise.max()), 2)
    return row


def _setup(instrument: str, model: str):
    """The instrument's module with this job's switches (a process pool keeps modules)."""
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    from tutti.strings.violin import pad as pd

    m = _module(instrument)
    m.FINGER_MODEL = model
    pd.VERTICAL_BODY = False
    return m


def tune(job: tuple[str, int, str]) -> dict:
    instrument, string, model = job
    m = _setup(instrument, model)
    k = SLOW[instrument]
    d, gap = 0.7 * k, 0.2 * k
    om = m.OPEN_MIDI[string]
    notes, t = [], 0.1
    for off in (0, 2, 5, 7, 12):
        notes.append((t, t + d, om + off, 0.5))
        t += d + gap
    ctl = m.perform(
        _events(notes),
        t + 0.3,
        seed=1,
        vibrato=False,
        natural=False,
        only_string=string,
        strokes=[(a, b) for a, b, _m, _v in notes],
    )
    out = m.simulate(ctl)
    y = _sound(out)
    row = {"instrument": instrument, "string": NAMES[instrument][string], "model": model}
    row["finite"] = bool(np.isfinite(y).all())
    row["notes"] = {
        f"+{mm - om}": {
            "cents": _pitch(y, a + 0.5 * d, b - 0.03, _hz(mm)),
            "level_db": _level(y, a + 0.5 * d, b - 0.03),
        }
        for a, b, mm, _v in notes
    }
    return {**row, **_pad_rows(m, out)}


def ring(job: tuple[str, int, str]) -> dict:
    instrument, string, model = job
    m = _setup(instrument, model)
    k = SLOW[instrument]
    held, gap = 1.3 * k, 0.5 * k
    om = m.OPEN_MIDI[string]
    notes, t = [], 0.4
    for off in (0, 3, 7):
        notes.append((t, t + held, om + off, 0.6))
        t += held + gap
    ctl = m.perform(
        _events(notes),
        t + 0.2,
        seed=1,
        vibrato=False,
        natural=False,
        only_string=string,
        pizz=[(0.0, t + 0.2)],
    )
    out = m.simulate(ctl)
    y = _sound(out)
    row = {"instrument": instrument, "string": NAMES[instrument][string], "model": model}
    row["finite"] = bool(np.isfinite(y).all())
    row["plucks"] = {}
    w = int(0.02 * 48_000)
    for a, b, mm, _v in notes:
        i0, i1 = int((a + 0.1) * 48_000), int((b - 0.05) * 48_000)
        lv = [10 * math.log10(float(np.mean(y[i : i + w] ** 2)) + 1e-20) for i in range(i0, i1, w)]
        tt = np.arange(len(lv)) * 0.02
        ok = np.asarray(lv) > max(lv) - 40.0  # down to the floor only
        slope = float(np.polyfit(tt[ok], np.asarray(lv)[ok], 1)[0]) if ok.sum() > 3 else None
        row["plucks"][f"+{mm - om}"] = {
            "decay_db_s": None if slope is None else round(slope, 1),
            "cents": _pitch(y, a + 0.1, a + 0.1 + 0.4 * k, _hz(mm)),
            "level_db": _level(y, a + 0.02, a + 0.3),
        }
    return {**row, **_pad_rows(m, out)}


SLOW_PRESS = (0.8, 2.8, 3.3, 3.9, 4.3)  # the press begins, is full, the lift begins, ends, the bow


def slow(job: tuple[str, str]) -> dict:
    instrument, model = job
    m = _setup(instrument, model)
    from tutti.strings.violin import engine as en
    from tutti.strings.violin import pad as pd

    t_on, t_full, t_lift, t_off, t_end = SLOW_PRESS
    om = m.OPEN_MIDI[1]
    ctl = m.perform(_events([(0.1, t_end, om, 0.5)]), t_end + 0.6, seed=1, natural=False)
    n = ctl.bow_v_m_s.size
    tt = np.arange(n) / en.FS_SIM
    ramp = np.clip((tt - t_on) / (t_full - t_on), 0.0, 1.0) * np.clip(
        (t_off - tt) / (t_off - t_lift), 0.0, 1.0
    )
    col = np.where(ramp > 0.0, 1, -1)[:, None].astype(ctl.finger_string.dtype)
    ctl.finger_string = np.concatenate([ctl.finger_string, col], axis=1)
    x = m.LENGTH_M * 2 ** (-2 / 12)
    ctl.finger_x_m = np.concatenate([ctl.finger_x_m, np.full((n, 1), x)], axis=1)
    ctl.finger_press = np.concatenate([ctl.finger_press, ramp[:, None]], axis=1)
    if model == "pad":
        ctl = pd.forces(m, ctl)
        # the force itself rising evenly to the full stop's; the finger laid on, no tap
        full = pd.seat_force_n(m, 1, ctl.finger_x_m[:, -1]) + pd.hold_force_n(m)
        ctl.finger_force_n[:, -1] = ramp * full
        ctl.finger_v_m_s[:] = 0.0
    out = m.simulate(ctl)
    y = _sound(out)
    _write(PAD / instrument / f"slow_press_{model}.wav", y)
    f_open = _hz(om)
    ref = _level(y, 0.4, 0.7)
    rows = []
    for t in np.arange(0.5, t_end - 0.05, 0.1):
        seg = y[int(t * 48_000) : int((t + 0.1) * 48_000)]
        s = np.abs(np.fft.rfft(seg * np.hanning(seg.size)))
        f = np.fft.rfftfreq(seg.size, 1 / 48_000)
        i = int((t + 0.05) * en.FS_SIM)
        c = _pitch(y, t, t + 0.1, f_open * 2 ** (1 / 12))  # the open string to a whole step up
        row = {
            "t_s": round(float(t), 1),
            "cents_re_open": None if c is None else round(c + 100.0, 1),
            "level_db": round(_level(y, t, t + 0.1) - ref, 1),
            "centroid_hz": round(float((f * s).sum() / s.sum())),
        }
        if model == "pad":
            row["finger_n"] = round(float(ctl.finger_force_n[i, -1]), 2)
            row["board_n"] = round(float(out["finger_n"][i, -1, 1]), 2)
        else:
            row["press"] = round(float(ramp[i]), 2)
        rows.append(row)
    return {"instrument": instrument, "model": model, "track": rows, **_pad_rows(m, out)}


def phrase(job: tuple[str, str]) -> dict:
    instrument, model = job
    m = _setup(instrument, model)
    from finger_landing_listen import _dip
    from finger_landing_listen import phrase as probe

    from tutti.woodwind.air import yin_track

    notes, strokes, landings, sec = probe(instrument)
    ev = _events([(a, b, mm, 0.5) for a, b, mm in notes])
    ctl = m.perform(ev, sec, seed=1, strokes=strokes, vibrato=True, natural=True)
    t0 = time.perf_counter()
    out = m.simulate(ctl)
    secs = time.perf_counter() - t0
    y = _sound(out)
    _write(PAD / instrument / f"phrase_{model}.wav", y)
    target = {round(a, 6): mm for a, _b, mm in notes}
    order = sorted(notes)
    rows = []
    for t in landings:
        f_new = _hz(target[round(t, 6)])
        prev = max((q for q in order if q[0] < t - 1e-6), key=lambda q: q[0])
        a, b = int((t - 0.05) * 48_000), int((t + 0.7) * 48_000)
        frame = max(0.02, 3 / _hz(prev[2]))
        tt, f0, _r = yin_track(
            y[a:b], 48_000, fmin=0.8 * _hz(prev[2]), fmax=1.4 * f_new, frame_s=frame
        )
        tt = tt - 0.05
        ok = np.abs(1200 * np.log2(np.where(np.isfinite(f0), f0, 1.0) / f_new)) < 30
        hold = max(1, int(round(0.03 / (tt[1] - tt[0]))))
        held = None
        for i in range(ok.size - hold):
            if tt[i] >= 0 and ok[i : i + hold].all():
                held = float(tt[i])
                break
        dip, under = _dip(y, 48_000, t)
        rows.append(
            {
                "t_s": round(t, 3),
                "held_ms": None if held is None else round(1e3 * held),
                "dip_db": round(dip, 1),
                "dip_ms": round(1e3 * under),
            }
        )
    return {
        "instrument": instrument,
        "model": model,
        "finite": bool(np.isfinite(y).all()),
        "landings": rows,
        "engine_s_per_s": round(secs / sec, 1),
        **_pad_rows(m, out),
    }


WHAT = {"tune": tune, "ring": ring, "slow": slow, "phrase": phrase}


def _show(what: str, rows: list[dict]) -> None:
    by = {}
    for r in rows:
        by.setdefault((r["instrument"], r.get("string", "")), {})[r["model"]] = r
    for (inst, string), pair in by.items():
        a, b = pair.get("press"), pair.get("pad")
        if a is None or b is None:
            continue
        extra = f"board {b.get('board_n_max')} N, tension +{b.get('tension_rise_max_pct')} %"
        print(f"\n{inst} {string}  (pad: {extra})")
        if what == "tune":
            for kk, p in a["notes"].items():
                q = b["notes"][kk]
                print(f"   {kk:4s} press {p['cents']} c {p['level_db']} dB   "
                      f"pad {q['cents']} c {q['level_db']} dB")  # fmt: skip
        elif what == "ring":
            for kk, p in a["plucks"].items():
                q = b["plucks"][kk]
                print(f"   {kk:4s} press {p['decay_db_s']} dB/s {p['cents']} c {p['level_db']} dB"
                      f"  pad {q['decay_db_s']} dB/s {q['cents']} c {q['level_db']}")  # fmt: skip
        elif what == "slow":
            for p, q in zip(a["track"], b["track"], strict=True):
                print(f"   {p['t_s']:.1f}  press {p['press']:.2f}: {p['cents_re_open']} c "
                      f"{p['level_db']} dB   pad {q['finger_n']} N (board {q['board_n']}): "
                      f"{q['cents_re_open']} c {q['level_db']} dB")  # fmt: skip
        else:
            print(f"   engine {a['engine_s_per_s']} / {b['engine_s_per_s']} s per s")
            for p, q in zip(a["landings"], b["landings"], strict=True):
                print(f"   t {p['t_s']:5.2f}  press held {p['held_ms']} ms dip {p['dip_db']} dB"
                      f"   pad held {q['held_ms']} ms dip {q['dip_db']} dB")  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("what", choices=list(WHAT))
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--only", default=",".join(INSTRUMENTS))
    args = ap.parse_args()
    insts = [s for s in args.only.split(",") if s]
    if args.what in ("tune", "ring"):
        jobs = [(i, s, mdl) for i in insts for s in range(4) for mdl in MODELS]
    else:
        jobs = [(i, mdl) for i in insts for mdl in MODELS]
    with ProcessPoolExecutor(args.jobs) as ex:
        rows = list(ex.map(WHAT[args.what], jobs))
    for inst in insts:
        mine = [r for r in rows if r["instrument"] == inst]
        path = PAD / inst / f"{args.what}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(mine, indent=1) + "\n", encoding="utf-8", newline="\n")
    _show(args.what, rows)


if __name__ == "__main__":
    main()
