"""Checks of the stopping finger as physics (docs/strings/FINGER_PLAN.md F1-F2;
``tutti.strings.violin.pad``, ``engine.Pad``, ``engine.simulate(stretch=)``).

    OPENBLAS_NUM_THREADS=1 uv run python scripts/strings/finger_pad_check.py WHAT [--jobs 4]

- ``stretch`` (F1): the open strings plucked at four amplitudes with the stretch on and off: the
  fundamental's pitch early (20-70 ms) and late (300-400 ms), and the tension's rise.
- ``static``: a finger pressed slowly on a string at rest: the pulp's and the board's force, the
  string's depth and the tension's rise against the statics.
- ``q``: S08 Table VI on the pad (the D plucked open and stopped at 1.032 x its frequency; S08's
  decay time ratio 0.661, today's finger 0.655).
- ``tune``: stopped notes plucked on each string, the pad against today's finger and the note.
- ``touch``: a bowed open D touched by a finger held at a force (0.05-6 N): the level, the pitch
  and the spectrum's centroid against the open string's and the stopped note's.

Writes reports/strings/gestures/finger/pad/<what>.json.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import os
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from tutti.score import REPO

OUT = REPO / "reports" / "strings" / "gestures" / "finger" / "pad"


def _mods():
    from tutti.strings.violin import engine as en
    from tutti.strings.violin import pad as pd
    from tutti.strings.violin import violin as vn

    return en, vn, pd


def _pitch(x: np.ndarray, fs: float, f_guess: float, a_s: float, b_s: float) -> float:
    """The fundamental's frequency in x[a:b]: the band's phase slope (Hilbert)."""
    from scipy import signal as sg

    sos = sg.butter(2, (f_guess / 1.12, f_guess * 1.12), "bandpass", fs=fs, output="sos")
    y = sg.sosfiltfilt(sos, x)
    ph = np.unwrap(np.angle(sg.hilbert(y)))
    a, b = int(a_s * fs), int(b_s * fs)
    return float(np.polyfit(np.arange(a, b) / fs, ph[a:b], 1)[0] / (2 * math.pi))


def _cents(f: float, ref: float) -> float:
    return 1200.0 * math.log2(f / ref)


def _pluck_ctl(en, n: int, string: int, x_pluck: float, pull_m: float, t_pull: float, cols: int):
    one = np.ones((n, 1))
    tt = np.arange(n) / en.FS_SIM
    return en.Controls(
        bow_v_m_s=np.zeros(n),
        bow_force_n=np.zeros((n, 4)),
        bow_x_m=np.full(n, 0.05),
        finger_string=np.full((n, cols), -1),
        finger_x_m=np.full((n, cols), 0.3),
        finger_press=np.zeros((n, cols)),
        pluck_string=np.full((n, 1), string),
        pluck_x_m=x_pluck * one,
        pluck_y_m=(pull_m * np.minimum(tt / t_pull, 1.0))[:, None],
        pluck_press=one.copy(),
        pluck_release_n=np.full((n, 1), np.inf),
    )


def _release(ctl, i: int) -> None:
    """The pluck let go at sample i (the grip's limit falls to 0 there)."""
    ctl.pluck_release_n[i:, 0] = 0.0


# ---- F1: the stretch alone


def stretch_job(job: tuple[int, float, bool]) -> dict:
    string, pull_mm, on = job
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    en, vn, pd = _mods()
    fs = en.FS_SIM
    t_pull, t_ring = 0.02, 0.45
    n = int((t_pull + t_ring) * fs)
    ctl = _pluck_ctl(en, n, string, vn.LENGTH_M / 6, 1e-3 * pull_mm, t_pull, 1)
    i_rel = int(t_pull * fs)
    _release(ctl, i_rel)
    w = pd.world(vn)
    gs = w.pop("grids")
    if not on:
        w["stretch"] = None
    pluck = en.Pluck(vn.PLUCK.k_n_m, vn.PLUCK.r_n_s_m, 0.004, 0.05e-3)
    t0 = time.perf_counter()
    out = en.simulate(
        gs, w.pop("body"), vn.FRICTION, vn.fingers(), vn.BOW_WIDTH_M, ctl, pluck=pluck, **w
    )
    secs = time.perf_counter() - t0
    x = out["bridge_n"][i_rel:]
    f0 = vn.OPEN_HZ[string]
    early = _pitch(x, fs, f0, 0.02, 0.07)
    late = _pitch(x, fs, f0, 0.30, 0.40)
    row = {
        "string": "GDAE"[string],
        "pull_mm": pull_mm,
        "stretch": on,
        "early_cents": round(_cents(early, f0), 2),
        "late_cents": round(_cents(late, f0), 2),
        "finite": bool(np.isfinite(out["radiated"]).all()),
        "peak_pa": float(np.max(np.abs(out["radiated"]))),
        "s_per_s": round(secs / (n / fs), 1),
    }
    if on:
        dt = out["tension_n"][:, string]
        row["rise_at_release_pct"] = round(100 * float(dt[i_rel - 1]) / gs[string].tension_n, 3)
        row["rise_cap_pct"] = round(100 * w["stretch"][string][1] / gs[string].tension_n, 2)
    return row


def stretch(jobs: int) -> list[dict]:
    todo = [(s, a, on) for s in (1, 3) for a in (0.5, 1.0, 2.0, 4.0) for on in (False, True)]
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(stretch_job, todo))
    for r in rows:
        print(r)
    return rows


# ---- the pad's statics


def static_job(job: tuple[int, int]) -> dict:
    string, semis = job
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    en, vn, pd = _mods()
    fs = en.FS_SIM
    n = int(0.25 * fs)
    x = vn.LENGTH_M * 2 ** (-semis / 12)
    tt = np.arange(n) / fs
    full = float(pd.seat_force_n(vn, string, x)) + pd.HOLD_N
    ctl = en.Controls(
        bow_v_m_s=np.zeros(n),
        bow_force_n=np.zeros((n, 4)),
        bow_x_m=np.full(n, 0.05),
        finger_string=np.full((n, 1), string),
        finger_x_m=np.full((n, 1), x),
        finger_press=np.ones((n, 1)),
        finger_force_n=(full * np.minimum(tt / 0.15, 1.0) + 1e-9)[:, None],
    )
    w = pd.world(vn)
    gs = w.pop("grids")
    out = en.simulate(
        gs, w.pop("body"), vn.FRICTION, vn.fingers(), vn.BOW_WIDTH_M, ctl, pad=pd.pad(vn), **w
    )
    fn = out["finger_n"][:, 0]
    i_seat = int(np.argmax(fn[:, 1] > 0))
    h = float(en.open_height(vn.BOARD, string, x, vn.LENGTH_M))
    t = gs[string].tension_n
    dl = 0.5 * h * h * (1 / x + 1 / (vn.LENGTH_M - x))
    return {
        "string": "GDAE"[string],
        "semitones": semis,
        "height_mm": round(1e3 * h, 3),
        "seat_force_n_statics": round(float(pd.seat_force_n(vn, string, x)), 3),
        "player_force_at_seating_n": round(float(ctl.finger_force_n[i_seat, 0]), 3),
        "pulp_n_end": round(float(fn[-1, 0]), 3),
        "board_n_end": round(float(fn[-1, 1]), 3),
        "player_n_end": round(full, 3),
        "rise_pct_end": round(100 * float(out["tension_n"][-1, string]) / t, 4),
        "rise_pct_statics": round(100 * pd.STRING_EA_N[string] * dl / vn.LENGTH_M / t, 4),
        "sharpening_cents_statics": round(_cents(float(pd.sharpening(vn, string, x)), 1.0), 2),
        "finite": bool(np.isfinite(out["radiated"]).all()),
    }


def static(jobs: int) -> list[dict]:
    todo = [(s, k) for s in (0, 1, 2, 3) for k in (2, 7, 12, 19)]
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(static_job, todo))
    for r in rows:
        print(r)
    return rows


# ---- S08 Table VI and the tuning: a stopped string plucked


def plucked_job(job: tuple[str, int, float, str]) -> dict:
    """A note plucked on ``string`` stopped at ``ratio`` x the open frequency (1: open) with the
    finger ``model`` ("press" / "pad"); the fundamental's pitch and decay time."""
    from scipy import signal as sg

    tag, string, ratio, model = job
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    en, vn, pd = _mods()
    fs = en.FS_SIM
    t_press, t_pull, t_ring = 0.06, 0.02, 1.15
    n = int((t_press + t_pull + t_ring) * fs)
    stopped = ratio > 1.0
    length = vn.LENGTH_M / ratio
    f1 = vn.OPEN_HZ[string] * ratio
    ctl = _pluck_ctl(en, n, string, length / 18, 1e-3, t_pull, 1)
    tt = np.arange(n) / fs
    # the finger first (pressed over 30 ms), then the pull, the release
    ctl.pluck_y_m[:, 0] = 1e-3 * np.clip((tt - t_press) / t_pull, 0.0, 1.0)
    ctl.pluck_press[tt < t_press, 0] = 0.0
    i_rel = int((t_press + t_pull) * fs)
    _release(ctl, i_rel)
    if stopped:
        corr = vn.stop_correction_m()[string]
        ctl.finger_string[:, 0] = string
        ctl.finger_x_m[:, 0] = length - corr
        ctl.finger_press[:, 0] = np.minimum(tt / 0.03, 1.0) ** 2
    pluck = en.Pluck(vn.PLUCK.k_n_m, vn.PLUCK.r_n_s_m, 0.004, 0.05e-3)
    if model != "press":
        # "pad", and today's finger in the pad's world ("press_w"); "..._body": the vertical
        # polarization on the body's own answer
        pd.VERTICAL_BODY = model.endswith("_body")  # (every job sets it: a pool keeps modules)
        w = pd.world(vn)
        if model.startswith("pad"):
            ctl = pd.forces(vn, ctl)
            w["pad"] = pd.pad(vn)
        out = en.simulate(
            w.pop("grids"), w.pop("body"), vn.FRICTION, vn.fingers(), vn.BOW_WIDTH_M, ctl,
            pluck=pluck, **w,
        )  # fmt: skip
    else:
        out = en.simulate(
            vn.grids(), vn.body(), vn.FRICTION, vn.fingers(), vn.BOW_WIDTH_M, ctl, pluck=pluck
        )
    x = out["bridge_n"][i_rel:]
    sos = sg.butter(2, (f1 / 1.06, f1 * 1.06), "bandpass", fs=fs, output="sos")
    env = np.abs(sg.hilbert(sg.sosfiltfilt(sos, x)))
    t = np.arange(env.size) / fs
    sel = (t > 0.1) & (t < 1.0)
    tau = -1.0 / np.polyfit(t[sel], np.log(env[sel]), 1)[0]
    return {
        "tag": tag,
        "string": "GDAE"[string],
        "ratio": round(ratio, 5),
        "model": model,
        "f1_hz": round(f1, 2),
        "cents": round(_cents(_pitch(x, fs, f1, 0.1, 0.5), f1), 2),
        "tau1_s": round(float(tau), 4),
        "finite": bool(np.isfinite(out["radiated"]).all()),
    }


def q(jobs: int) -> dict:
    models = ("press", "press_w", "pad", "press_w_body", "pad_body")
    todo = [("open", 1, 1.0, m) for m in models] + [("stopped", 1, 1.032, m) for m in models]
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(plucked_job, todo))
    by = {(r["tag"], r["model"]): r for r in rows}
    out = {"s08_tau_ratio": 0.661, "rows": rows}
    for model in models:
        out[f"{model}_tau_ratio"] = round(
            by[("stopped", model)]["tau1_s"] / by[("open", model)]["tau1_s"], 3
        )
    print(json.dumps(out, indent=1))
    return out


def alone_job(job: tuple[int, int, str, float]) -> dict:
    """A stopped note plucked on its string alone on a rigid bridge (10 kg on 20 Hz; no other
    string or body mode near the note), the finger ``model``, the force on the board ``hold_n``:
    the fundamental's pitch 30-250 ms after the release and its decay."""
    from scipy import signal as sg

    string, semis, model, hold_n = job
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    en, vn, pd = _mods()
    fs = en.FS_SIM
    t_press, t_pull, t_ring = 0.06, 0.02, 0.6
    n = int((t_press + t_pull + t_ring) * fs)
    length = vn.LENGTH_M * 2 ** (-semis / 12)
    f1 = vn.OPEN_HZ[string] * 2 ** (semis / 12)
    ctl = _pluck_ctl(en, n, string, length / 18, 0.5e-3, t_pull, 1)
    ctl.bow_force_n = np.zeros((n, 1))
    tt = np.arange(n) / fs
    ctl.pluck_y_m[:, 0] = 0.5e-3 * np.clip((tt - t_press) / t_pull, 0.0, 1.0)
    ctl.pluck_press[tt < t_press, 0] = 0.0
    i_rel = int((t_press + t_pull) * fs)
    _release(ctl, i_rel)
    ctl.finger_string[:, 0] = string
    ctl.finger_x_m[:, 0] = length - vn.stop_correction_m()[string]
    ctl.finger_press[:, 0] = np.minimum(tt / 0.03, 1.0) ** 2
    m, w = 10.0, 2 * math.pi * 20.0
    body = en.Body(
        a=np.array([[0.0, 1.0], [-w * w, -w / 5]]),
        b=np.array([0.0, 1.0 / m]),
        cw=np.array([1.0, 0.0]),
        cp=np.array([0.0, 0.0]),
    )
    pluck = en.Pluck(vn.PLUCK.k_n_m, vn.PLUCK.r_n_s_m, 0.004, 0.05e-3)
    kw = {}
    if model == "pad":
        gs = pd.grids(vn)
        ctl = pd.forces(vn, ctl, hold_n)
        b_ = vn.BOARD
        one = en.Board(
            b_.end_m, (b_.end_height_m[string],), (b_.nut_height_m[string],), b_.k_n_m2, b_.r_n_s_m2
        )
        kw = {
            "vertical": 0.0,
            "pad": dataclasses.replace(pd.pad(vn), board=one, length_m=None),
            "stretch": (pd.stretch(vn, gs)[string],),
        }
        g = gs[string]
    else:
        g = vn.grids()[string]
    ctl.finger_string[ctl.finger_string >= 0] = 0
    ctl.pluck_string[:] = 0
    out = en.simulate(
        [g], body, vn.FRICTION, vn.fingers()[string], vn.BOW_WIDTH_M, ctl, pluck=pluck,
        engine="rust", **kw,
    )  # fmt: skip
    x = out["bridge_n"][i_rel:]
    sos = sg.butter(2, (f1 / 1.06, f1 * 1.06), "bandpass", fs=fs, output="sos")
    env = np.abs(sg.hilbert(sg.sosfiltfilt(sos, x)))
    t = np.arange(env.size) / fs
    sel = (t > 0.05) & (t < 0.5)
    tau = -1.0 / np.polyfit(t[sel], np.log(env[sel] + 1e-30), 1)[0]
    return {
        "string": "GDAE"[string],
        "semitones": semis,
        "model": model,
        "hold_n": hold_n,
        "cents": round(_cents(_pitch(x, fs, f1, 0.03, 0.25), f1), 2),
        "tau1_s": round(float(tau), 4),
    }


def tune(jobs: int) -> list[dict]:
    """Every stop in tune: the pad against today's finger (the reference the player's stops were
    placed for), each string alone, a semitone to two octaves up; then the pad's hold force."""
    semis = (1, 2, 3, 5, 7, 10, 12, 15, 19, 24)
    todo = []
    for s in (0, 1, 2, 3):
        for k in semis:
            todo += [
                (s, k, "press", 0.0),
                (s, k, "pad", 2.7),
                (s, k, "pad", 1.0),
                (s, k, "pad", 5.0),
            ]
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(alone_job, todo))
    for i in range(0, len(rows), 4):
        a, b, c, d = rows[i : i + 4]
        print(
            f"{a['string']} +{a['semitones']:2d}  press {a['cents']:+6.2f} c tau {a['tau1_s']:.3f}"
            f"   pad 2.7 N {b['cents']:+6.2f} c tau {b['tau1_s']:.3f}"
            f"   1 N {c['cents']:+6.2f}   5 N {d['cents']:+6.2f}"
        )
    worst = max(abs(b["cents"] - a["cents"]) for a, b in zip(rows[0::4], rows[1::4], strict=True))
    print(f"the pad's largest departure from today's finger: {worst:.2f} cents")
    return rows


# ---- a bowed open string touched at a force


def touch_job(job: tuple[float, str]) -> dict:
    force_n, model = job
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    en, vn, pd = _mods()
    from tutti.woodwind.air import Event, yin_track

    vn.PLAYER = "python"
    sec = 1.6
    ev = [Event(0.1, 62, True, 0.5), Event(1.4, 62, False, 0.5)]
    ctl = vn.perform(ev, sec, seed=1, vibrato=False, natural=False)
    n = ctl.bow_v_m_s.size
    fs = en.FS_SIM
    tt = np.arange(n) / fs
    x = vn.LENGTH_M * 2 ** (-2 / 12)  # the first finger's E
    col = np.full((n, 1), -1)
    col[tt >= 0.7] = 1
    ctl.finger_string = np.concatenate([ctl.finger_string, col], axis=1)
    ctl.finger_x_m = np.concatenate([ctl.finger_x_m, np.full((n, 1), x)], axis=1)
    ramp = np.clip((tt - 0.7) / 0.05, 0.0, 1.0)[:, None]
    ctl.finger_press = np.concatenate([ctl.finger_press, ramp], axis=1)
    ctl = pd.forces(vn, ctl)
    ctl.finger_force_n[:, -1] = force_n * ramp[:, 0]
    ctl.finger_v_m_s[:] = 0.0
    pd.VERTICAL_BODY = False
    w = pd.world(vn)
    out = en.simulate(
        w.pop("grids"), w.pop("body"), vn.FRICTION, vn.fingers(), vn.BOW_WIDTH_M, ctl,
        bow_model=vn.bow_model(vn.BOW, vn.bowing_speed(ctl)), pad=pd.pad(vn), **w,
    )  # fmt: skip
    y = vn.to_wav(out["radiated"])

    def seg(a: float, b: float) -> np.ndarray:
        return y[int(a * 48_000) : int(b * 48_000)]

    def level(a, b):
        return 20 * math.log10(float(np.sqrt(np.mean(seg(a, b) ** 2))) + 1e-12)

    def centroid(a, b):
        s = np.abs(np.fft.rfft(seg(a, b) * np.hanning(seg(a, b).size)))
        f = np.fft.rfftfreq(seg(a, b).size, 1 / 48_000)
        return float((f * s).sum() / s.sum())

    _t, f0, _r = yin_track(seg(0.95, 1.35), 48_000, fmin=200.0, fmax=450.0, frame_s=0.03)
    f0 = f0[np.isfinite(f0)]
    fn = out["finger_n"][:, -1]
    late = slice(int(0.95 * fs), int(1.35 * fs))
    return {
        "force_n": force_n,
        "pulp_n": round(float(fn[late, 0].mean()), 3),
        "board_n": round(float(fn[late, 1].mean()), 3),
        "grip_rms_n": round(float(np.sqrt(np.mean(fn[late, 2] ** 2))), 4),
        "level_db_re_open": round(level(0.95, 1.35) - level(0.3, 0.65), 1),
        "centroid_hz": round(centroid(0.95, 1.35)),
        "centroid_open_hz": round(centroid(0.3, 0.65)),
        "pitch_hz": round(float(np.median(f0)), 1) if f0.size else None,
        "pitch_spread_cents": round(
            float(1200 * np.log2(np.percentile(f0, 90) / np.percentile(f0, 10))), 1
        )
        if f0.size
        else None,
    }


def touch(jobs: int) -> list[dict]:
    todo = [(f, "pad") for f in (0.05, 0.1, 0.2, 0.4, 0.8, 1.2, 1.6, 2.0, 2.5, 3.5, 5.0)]
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(touch_job, todo))
    for r in rows:
        print(r)
    return rows


# ---- bowed notes in tune, on the whole violin


def bowed_job(job: tuple[int, str]) -> dict:
    """A note bowed mf for a second on the whole violin (no vibrato, no variation), the finger
    ``model``: the pitch held 0.4-0.9 s in against equal temperament (yin on the radiated sound)."""
    midi, model = job
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    _en, vn, _pd = _mods()
    from tutti.woodwind.air import Event, yin_track

    vn.FINGER_MODEL = model
    ev = [Event(0.05, midi, True, 0.5), Event(1.05, midi, False, 0.5)]
    ctl = vn.perform(ev, 1.2, seed=1, vibrato=False, natural=False)
    used = ctl.finger_string[ctl.finger_string >= 0]
    y = vn.to_wav(vn.simulate(ctl)["radiated"])
    f_et = 440.0 * 2 ** ((midi - 69) / 12)
    seg = y[int(0.45 * 48_000) : int(0.95 * 48_000)]
    _t, f0, _r = yin_track(seg, 48_000, fmin=f_et / 1.3, fmax=f_et * 1.3, frame_s=0.03)
    f0 = f0[np.isfinite(f0)]
    return {
        "midi": midi,
        "model": model,
        "string": "GDAE"[int(np.bincount(used).argmax())] if used.size else "open",
        "cents": round(_cents(float(np.median(f0)), f_et), 2) if f0.size else None,
        "spread_cents": round(
            float(1200 * np.log2(np.percentile(f0, 90) / np.percentile(f0, 10))), 2
        )
        if f0.size
        else None,
    }


def bowed(jobs: int) -> list[dict]:
    """Bowed stops in tune on the whole violin: the pad against today's finger."""
    notes = (56, 57, 59, 61, 63, 64, 66, 68, 70, 71, 73, 75, 77, 78, 81, 84, 88, 92, 93, 94, 97)
    todo = [(m, model) for m in notes for model in ("press", "pad")]
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(bowed_job, todo))
    for a, b in zip(rows[0::2], rows[1::2], strict=True):
        print(
            f"midi {a['midi']:3d} {a['string']:>4s}  press {a['cents']} c"
            f" (spread {a['spread_cents']})"
            f"   pad {b['cents']} c (spread {b['spread_cents']})"
        )
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("what", choices=["stretch", "static", "q", "tune", "touch", "bowed"])
    ap.add_argument("--jobs", type=int, default=4)
    args = ap.parse_args()
    res = {
        "stretch": stretch,
        "static": static,
        "q": q,
        "tune": tune,
        "touch": touch,
        "bowed": bowed,
    }[args.what](args.jobs)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{args.what}.json").write_text(
        json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()
