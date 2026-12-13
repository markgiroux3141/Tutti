"""The stopping finger as physics, by ear (docs/strings/FINGER_PLAN.md;
``tutti.strings.violin.pad``): the finger-landing probe's phrase
(``finger_landing_listen.phrase``: a slur up five notes and back, the same notes on separate
bows, a slow slur a whole step up) on the violin with the pad, at several landing times
(``player.FINGER_CLOSE_S``: here the time the finger's force takes to rise, its speed at the
string ``pad.TAP_M`` over it). Today's finger on the same phrase is the probe's own take
(reports/strings/gestures/finger/listen/violin/), copied beside as ``press_close_<ms>ms.wav``.
The player lands a finger in 100 ms at most (``player.FINGER_CLOSE_MAX_S``, the user's ear on
this set at 8 / 100 / 250 / 500 ms); a longer time asked for here lifts that cap for the study.

    OPENBLAS_NUM_THREADS=1 uv run python scripts/strings/finger_pad_listen.py [--jobs 4]
        [--close 8,100] [--variants pad,pad_tap] [--plain] [--screen-only]
    ... finger_pad_listen.py --slow

``--slow``: the symptom alone (slow_press_pad.wav, slow_press_press.wav, slow_press.json): the
open D bowed while the first finger presses over two seconds, holds and lifts.

Variants: ``pad`` (the vertical polarization private to the finger: today's body and decays),
``pad_tap`` (on the body's own vertical answer: the landing's tap is heard; it also moves the
decays, ``pad.VERTICAL_BODY``).

Writes reports/strings/gestures/finger/pad/listen/<variant>_close_<ms>ms.wav (-20 LUFS; ``--plain``:
vibrato and the human variation off, under _plain/, the measurement's takes) and screen.json: per
landing the time until the string is on the board, the sound's dip, when the new pitch is held, and
the spectrum's centroid between the touch and the board against the note before.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))

from tutti.score import REPO  # noqa: E402

OUT = REPO / "reports" / "strings" / "gestures" / "finger" / "pad" / "listen"
PROBE = REPO / "reports" / "strings" / "gestures" / "finger" / "listen"
CLOSE_MS = (8, 100)
LUFS = -20.0


def _dir(plain: bool) -> Path:
    return OUT / "_plain" if plain else OUT


def _name(variant: str, ms: int) -> str:
    return f"{variant}_close_{ms:03d}ms"


def render(job: tuple[str, int, bool]) -> dict:
    variant, ms, plain = job
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    from finger_landing_listen import phrase
    from scipy.signal import resample_poly

    from tutti.strings.violin import engine as en
    from tutti.strings.violin import pad as pd
    from tutti.strings.violin import player
    from tutti.strings.violin import violin as vn
    from tutti.woodwind.air import Event

    # every job sets its switches (a process pool keeps modules)
    player.FINGER_CLOSE_S = ms / 1000.0
    player.FINGER_CLOSE_MAX_S = max(0.1, ms / 1000.0)  # past the player's cap: a study
    vn.FINGER_MODEL = "pad"
    pd.VERTICAL_BODY = variant == "pad_tap"
    notes, strokes, landings, sec = phrase("violin")
    ev = []
    for t0, t1, mm in notes:
        ev += [Event(t0, mm, True, 0.5), Event(t1, mm, False, 0.5)]
    ev.sort(key=lambda e: (e.t_s, e.on))
    ctl = vn.perform(ev, sec, seed=1, strokes=strokes, vibrato=not plain, natural=not plain)
    t0 = time.perf_counter()
    out = vn.simulate(ctl)
    secs = time.perf_counter() - t0
    x = np.asarray(out["radiated"], dtype=float)
    y = resample_poly(x, 48_000, en.FS_SIM)
    meter = pyln.Meter(48_000)
    y = pyln.normalize.loudness(y, meter.integrated_loudness(y), LUFS)
    dest = _dir(plain) / f"{_name(variant, ms)}.wav"
    dest.parent.mkdir(parents=True, exist_ok=True)
    sf.write(dest, y.astype(np.float32), 48_000, subtype="FLOAT")
    # per landing: when the string reaches the board under the landing finger, and the forces
    fn = out["finger_n"]
    seats = []
    for t in landings:
        i = int(t * en.FS_SIM)
        w = slice(i, i + int(0.8 * en.FS_SIM))
        got = None
        for m in range(fn.shape[1]):
            was = fn[max(i - 480, 0) : i, m, 1].max(initial=0.0) > 0.0
            on = np.flatnonzero(fn[w, m, 1] > 0.0)
            if not was and on.size and (got is None or on[0] / en.FS_SIM < got):
                got = float(on[0] / en.FS_SIM)
        seats.append(got)
    return {
        "variant": variant,
        "close_ms": ms,
        "plain": plain,
        "landings_s": landings,
        "seated_s": seats,
        "tension_rise_max_pct": [
            round(100 * float(out["tension_n"][:, s].max()) / t, 4)
            for s, t in enumerate(vn.tensions_n())
        ],
        "engine_s_per_s": round(secs / sec, 1),
    }


def screen(job: tuple[str, int, bool]) -> dict:
    """The take's WAV measured at each landing (``variant`` "press": the probe's take)."""
    variant, ms, plain = job
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    from finger_landing_listen import _dip, phrase

    from tutti.woodwind.air import yin_track

    y, fs = sf.read(_dir(plain) / f"{_name(variant, ms)}.wav")
    notes, _strokes, landings, _sec = phrase("violin")
    target = {round(t0, 6): mm for t0, _t1, mm in notes}
    order = sorted(notes)
    rows = []
    for t in landings:
        f_new = 440.0 * 2 ** ((target[round(t, 6)] - 69) / 12)
        prev = max((n for n in order if n[0] < t - 1e-6), key=lambda n: n[0])
        f_old = 440.0 * 2 ** ((prev[2] - 69) / 12)
        a, b = int((t - 0.05) * fs), int((t + 0.7) * fs)
        tt, f0, _rms = yin_track(y[a:b], fs, fmin=0.8 * f_old, fmax=1.4 * f_new, frame_s=0.02)
        tt = tt - 0.05
        cents = 1200 * np.log2(np.where(np.isfinite(f0), f0, 1.0) / f_new)
        ok = np.abs(cents) < 30
        hold = max(1, int(round(0.03 / (tt[1] - tt[0]))))
        held = None
        for i in range(ok.size - hold):
            if tt[i] >= 0 and ok[i : i + hold].all():
                held = float(tt[i])
                break
        dip, under = _dip(y, fs, t)

        def centroid(a_s: float, b_s: float) -> float:
            seg = y[int(a_s * fs) : int(b_s * fs)]
            s = np.abs(np.fft.rfft(seg * np.hanning(seg.size)))
            f = np.fft.rfftfreq(seg.size, 1 / fs)
            return float((f * s).sum() / s.sum())

        def level(a_s: float, b_s: float) -> float:
            seg = y[int(a_s * fs) : int(b_s * fs)]
            return float(10 * np.log10(np.mean(seg**2) + 1e-20))

        end = t + max(held or 0.03, 0.03)
        # the pitch between the landing and the new note held: the glide's samples (cents re new)
        mid = [round(float(c), 0) for c, x in zip(cents, tt, strict=True) if 0 <= x <= end][:12]
        rows.append(
            {
                "t_s": round(t, 3),
                "held_ms": None if held is None else round(1e3 * held),
                "dip_db": round(dip, 1),
                "dip_ms": round(1e3 * under),
                "level_change_db": round(level(t, end) - level(t - 0.1, t), 1),
                "centroid_ratio": round(centroid(t, end) / centroid(t - 0.1, t), 2),
                "cents_path": mid,
            }
        )
    return {"variant": variant, "close_ms": ms, "plain": plain, "landings": rows}


SLOW = (0.8, 2.8, 3.3, 3.9, 4.3)  # the press begins, is full, the lift begins, ends, the bow stops


def slow(job: tuple[str, bool]) -> dict:
    """The symptom alone: the open D bowed mf, the first finger (the E a whole step up) pressing
    over two seconds, held, lifted over 0.6 s. ``job``: (model, natural): "pad" (the force rising
    evenly to the full stop's) or "press" (today's finger, its press rising evenly to 1); natural:
    with the player's variation (the bow's wander, the rosin's grain: ``_natural`` in the name).
    Writes slow_press_<model>.wav and returns the sound every 0.1 s (pitch re the open D, level,
    centroid) with the pad's forces."""
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    from scipy.signal import resample_poly

    from tutti.strings.violin import engine as en
    from tutti.strings.violin import pad as pd
    from tutti.strings.violin import violin as vn
    from tutti.woodwind.air import Event, yin_track

    model, natural = job
    t_on, t_full, t_lift, t_off, t_end = SLOW
    vn.FINGER_MODEL = model
    pd.VERTICAL_BODY = False
    om = 62
    ev = [Event(0.1, om, True, 0.5), Event(t_end, om, False, 0.5)]
    ctl = vn.perform(ev, t_end + 0.6, seed=1, vibrato=False, natural=natural)
    n = ctl.bow_v_m_s.size
    tt = np.arange(n) / en.FS_SIM
    ramp = np.clip((tt - t_on) / (t_full - t_on), 0.0, 1.0) * np.clip(
        (t_off - tt) / (t_off - t_lift), 0.0, 1.0
    )
    col = np.where(ramp > 0.0, 1, -1)[:, None]
    ctl.finger_string = np.concatenate([ctl.finger_string, col], axis=1)
    x = vn.LENGTH_M * 2 ** (-2 / 12)
    ctl.finger_x_m = np.concatenate([ctl.finger_x_m, np.full((n, 1), x)], axis=1)
    ctl.finger_press = np.concatenate([ctl.finger_press, ramp[:, None]], axis=1)
    if model == "pad":
        ctl = pd.forces(vn, ctl)
        # the force itself rising evenly to the full stop's (not the press track's reading,
        # ``pad.PRESS_SEAT``); the finger laid on the string, no tap
        full = pd.seat_force_n(vn, 1, ctl.finger_x_m[:, -1]) + pd.HOLD_N
        ctl.finger_force_n[:, -1] = ramp * full
        ctl.finger_v_m_s[:] = 0.0
    out = vn.simulate(ctl)
    y = resample_poly(np.asarray(out["radiated"], dtype=float), 48_000, en.FS_SIM)
    meter = pyln.Meter(48_000)
    y = pyln.normalize.loudness(y, meter.integrated_loudness(y), LUFS)
    OUT.mkdir(parents=True, exist_ok=True)
    tag = f"{model}_natural" if natural else model
    sf.write(OUT / f"slow_press_{tag}.wav", y.astype(np.float32), 48_000, subtype="FLOAT")
    f_open = 440.0 * 2 ** ((om - 69) / 12)
    ref = float(np.sqrt(np.mean(y[int(0.4 * 48_000) : int(0.7 * 48_000)] ** 2)))
    rows = []
    for t in np.arange(0.5, t_end, 0.1):
        seg = y[int(t * 48_000) : int((t + 0.1) * 48_000)]
        _t, f0, _r = yin_track(seg, 48_000, fmin=0.85 * f_open, fmax=1.25 * f_open, frame_s=0.03)
        f0 = f0[np.isfinite(f0)]
        s = np.abs(np.fft.rfft(seg * np.hanning(seg.size)))
        f = np.fft.rfftfreq(seg.size, 1 / 48_000)
        i = int((t + 0.05) * en.FS_SIM)
        row = {
            "t_s": round(float(t), 1),
            "cents_re_open": round(float(1200 * np.log2(np.median(f0) / f_open)), 1)
            if f0.size
            else None,
            "level_db": round(20 * math.log10(float(np.sqrt(np.mean(seg**2))) / ref + 1e-12), 1),
            "centroid_hz": round(float((f * s).sum() / s.sum())),
        }
        if model == "pad":
            row["finger_n"] = round(float(ctl.finger_force_n[i, -1]), 2)
            row["board_n"] = round(float(out["finger_n"][i, -1, 1]), 2)
        else:
            row["press"] = round(float(ramp[i]), 2)
        rows.append(row)
    return {"model": model, "natural": natural, "track": rows}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--close", default=",".join(map(str, CLOSE_MS)))
    ap.add_argument("--variants", default="pad")
    ap.add_argument("--plain", action="store_true")
    ap.add_argument("--screen-only", action="store_true")
    ap.add_argument("--slow", action="store_true", help="the slow press alone, both fingers")
    args = ap.parse_args()
    if args.slow:
        with ProcessPoolExecutor(4) as ex:
            jobs = [(m, False) for m in ("pad", "press")]
            res = list(ex.map(slow, jobs))
        (OUT / "slow_press.json").write_text(
            json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n"
        )
        for r in res:
            if r["natural"]:
                continue
            print(r["model"])
            for q in r["track"]:
                print("  ", q)
        return
    closes = [int(s) for s in args.close.split(",") if s]
    variants = [s for s in args.variants.split(",") if s]
    jobs = [(v, ms, args.plain) for v in variants for ms in closes]
    path = OUT / "screen.json"
    OUT.mkdir(parents=True, exist_ok=True)
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    kept = {(r["variant"], r["close_ms"], r["plain"]): r for r in old}
    if not args.screen_only:
        with ProcessPoolExecutor(args.jobs) as ex:
            for r in ex.map(render, jobs):
                kept[(r["variant"], r["close_ms"], r["plain"])] = r
    # today's finger beside: the probe's takes of the same phrase
    for ms in closes:
        src = (PROBE / "_plain" if args.plain else PROBE) / "violin" / f"close_{ms:02d}ms.wav"
        if src.exists():
            dest = _dir(args.plain) / f"{_name('press', ms)}.wav"
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
            jobs.append(("press", ms, args.plain))
    jobs = [j for j in jobs if (_dir(j[2]) / f"{_name(j[0], j[1])}.wav").exists()]
    with ProcessPoolExecutor(args.jobs) as ex:
        for r in ex.map(screen, jobs):
            key = (r["variant"], r["close_ms"], r["plain"])
            kept[key] = {**kept.get(key, {}), **r}
    rows = sorted(kept.values(), key=lambda r: (r["plain"], r["close_ms"], r["variant"]))
    path.write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8", newline="\n")
    for r in rows:
        if r["plain"] != args.plain or "landings" not in r:
            continue
        print(f"{r['variant']:8} {r['close_ms']:3d} ms  seated {r.get('seated_s')}")
        for q in r["landings"]:
            print(
                f"   t {q['t_s']:5.2f}  held {q['held_ms']}  dip {q['dip_db']:5.1f} dB "
                f"/ {q['dip_ms']:3d} ms  level {q['level_change_db']:+5.1f}  "
                f"centroid x {q['centroid_ratio']:.2f}  cents {q['cents_path']}"
            )


if __name__ == "__main__":
    main()
