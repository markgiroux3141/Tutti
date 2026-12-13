"""Why a cut moved the harmonic glissando of ``violin_articulations_2.ly`` by 12 dB
(docs/orchestration/COMPOSER_APP.md "The fourth round", "The harmonic glissando").

A take that holds a col legno battuto or a snap pizzicato plays every finger as the clamp
(``FINGER_MODEL`` "press"; the pad's landing knock would sound under those strokes, unheard:
docs/strings/FINGER_PLAN.md); any other take plays the pad. The whole sketch holds both strokes,
the piece a cut makes from the glissando on holds neither. This script plays the glissando in
both takes under each finger model, and with one take's controls in the other.

    uv run python scripts/strings/composer_hgliss.py table    # the levels (14 engine runs, ~3 min)
    uv run python scripts/strings/composer_hgliss.py listen   # reports/strings/composer/hgliss/

The frozen instrument through the binding, unworn (the sketch's mute lies over other notes); the
glissando's level is from 0.05 s after its onset to its end, dB re 1 Pa.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from tutti.score import REPO

sys.path.insert(0, str(Path(__file__).parent))

SCORE = REPO / "data/scores/sketches/violin_articulations_2.ly"
OUT = REPO / "reports/strings/composer/hgliss"
NOTE = 16  # the glissando's place among the part's notes
LAST = 23  # one past the part's last note
LUFS = -20.0
CONTROLS = ("bow_v_m_s", "bow_force_n", "bow_x_m", "finger_string", "finger_x_m", "finger_press",
            "noise", "rosin")  # fmt: skip


def performed(first: int, last: int, natural: bool, seed: int):
    """The session's take of the part's notes ``first`` to ``last`` - 1, performed by the Rust
    player: (its controls, the glissando's (onset, end) s, the engine's rate)."""
    import composer_check as cc
    import tutti_engines

    from tutti.strings.violin import engine as en

    prof = json.loads((REPO / "config/strings/violin/player.json").read_text(encoding="utf-8"))
    fs = float(prof["fs"])
    v = json.loads(cc.tutti("request", SCORE, "--notes", f"{first}..{last}", "--take",
                            "--knobs", json.dumps({"seed": seed})))  # fmt: skip
    req = v["request"]
    req["natural"] = natural
    n = int(round(req["seconds"] * fs)) + 2
    dyn = None if v["dynamic"] is None else cc.dynamic_samples(v["dynamic"]["segs"], n, fs)
    o = tutti_engines.strings_perform(json.dumps(prof), json.dumps(req), dyn)
    n = o["n"]

    def cols(key: str, k: int) -> np.ndarray:
        return np.asarray(o[key]).reshape(n, k)

    ctl = en.Controls(
        np.asarray(o["bow_v_m_s"]), cols("bow_force_n", 4), np.asarray(o["bow_x_m"]),
        cols("finger_string", o["fingers"]).astype(int), cols("finger_x_m", o["fingers"]),
        cols("finger_press", o["fingers"]), np.asarray(o["noise"]),
        None if o["rosin"] is None else cols("rosin", o["rosin_points"]),
    )  # fmt: skip
    if o["plucks"] is not None:
        k = o["plucks"]
        ctl.pluck_string = cols("pluck_string", k).astype(int)
        ctl.pluck_x_m = cols("pluck_x_m", k)
        ctl.pluck_y_m = cols("pluck_y_m", k)
        ctl.pluck_press = cols("pluck_press", k)
        ctl.pluck_release_n = cols("pluck_release_n", k)
        if o["pluck_angle"] is not None:
            ctl.pluck_angle = cols("pluck_angle", k)
    if o["strikes"]:
        ctl.strikes = [(int(i), int(s), float(x), float(vv)) for i, s, x, vv in o["strikes"]]
    if o["bow_contact"] is not None:
        ctl.bow_contact = np.asarray(o["bow_contact"])
    if o["state_scale"] is not None:
        ctl.state_scale = [(int(i), int(s), float(f)) for i, s, f in o["state_scale"]]
    t0, t1 = req["hgliss"][0][:2]
    return ctl, (t0, t1), fs


def clamped(ctl):
    """The take made to play the clamp: a strike on the lowest string in its last samples (a
    take with a strike plays "press"; the strike itself falls after everything heard)."""
    n = ctl.bow_v_m_s.shape[0]
    ctl.strikes = [*(getattr(ctl, "strikes", None) or []), (n - 8, 0, 0.03, 0.2)]
    return ctl


def padded(ctl, t0: float, fs: float):
    """The whole take made to play the pad: its strikes and its snaps' angle taken out, and
    nothing sounding until 0.3 s before the glissando (so those notes' other sound is not in
    the comparison either)."""
    k = int(round((t0 - 0.3) * fs))
    f = np.array(ctl.bow_force_n, copy=True)
    f[:k] = 0.0
    ctl = dataclasses.replace(ctl, bow_force_n=f)
    ctl.strikes = []
    if getattr(ctl, "pluck_press", None) is not None:
        for key in ("pluck_press", "pluck_release_n"):
            a = np.array(getattr(ctl, key), copy=True)
            a[:k] = 0.0
            setattr(ctl, key, a)
    if getattr(ctl, "pluck_angle", None) is not None:
        ctl.pluck_angle = np.zeros_like(np.asarray(ctl.pluck_angle))
    return ctl


def borrowed(ctl, t0: float, t1: float, fs: float, natural: bool, seed: int):
    """The piece with every control of the whole take from 0.28 s before the glissando to
    0.2 s after it."""
    whole, (w0, _w1), _fs = performed(0, LAST, natural, seed)
    i0, j0 = int(round(t0 * fs)), int(round(w0 * fs))
    a, b = -int(0.28 * fs), int(round((t1 - t0 + 0.2) * fs))
    new = {}
    for key in CONTROLS:
        src = getattr(whole, key)
        if src is None:
            continue
        src = np.asarray(src)
        own = getattr(ctl, key)
        arr = (np.zeros((ctl.bow_v_m_s.shape[0], *src.shape[1:])) if own is None
               else np.array(own, copy=True))  # fmt: skip
        arr[i0 + a : i0 + b] = src[j0 + a : j0 + b]
        new[key] = arr
    return dataclasses.replace(ctl, **new)


def job(v: tuple) -> tuple:
    """One variant: (its name, the glissando's level dB re 1 Pa, its strongest frequency Hz)."""
    name, first, natural, seed, change = v
    from tutti.strings import spec

    ctl, (t0, t1), fs = performed(first, LAST, natural, seed)
    if change == "clamp":
        ctl = clamped(ctl)
    elif change == "pad":
        ctl = padded(ctl, t0, fs)
    elif change == "borrow":
        ctl = borrowed(ctl, t0, t1, fs, natural, seed)
    y = np.asarray(spec.simulate("violin", ctl)["radiated"], dtype=float)
    seg = y[int(round((t0 + 0.05) * fs)) : int(round(t1 * fs))]
    level = 10 * np.log10(np.mean(seg**2) + 1e-300)
    sp = np.abs(np.fft.rfft(seg * np.hanning(seg.size)))
    return name, float(level), float(np.fft.rfftfreq(seg.size, 1 / fs)[int(np.argmax(sp))])


def table(workers: int) -> None:
    variants = []
    for seed in (1, 2, 3):
        variants += [
            (f"the whole take, seed {seed}: the clamp (as played)", 0, True, seed, None),
            (f"the whole take, seed {seed}: the pad", 0, True, seed, "pad"),
            (f"the piece, seed {seed}: the pad (as played)", NOTE, True, seed, None),
            (f"the piece, seed {seed}: the clamp", NOTE, True, seed, "clamp"),
        ]
    variants += [
        ("the piece, seed 1, the pad, the whole take's controls", NOTE, True, 1, "borrow"),
        ("no variation: the whole take, the pad", 0, False, 1, "pad"),
        ("no variation: the piece, the pad, the whole take's controls", NOTE, False, 1, "borrow"),
    ]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for name, level, peak in pool.map(job, variants):
            print(f"{name:62s} {level:6.1f} dB re 1 Pa, strongest at {peak:5.0f} Hz", flush=True)


def heard(y: np.ndarray, fs: float) -> np.ndarray:
    """48 kHz at -20 LUFS, as the listening files are."""
    import pyloudnorm as pyln
    from scipy.signal import resample_poly

    x = resample_poly(y, 48_000, int(round(fs)))
    return pyln.normalize.loudness(x, pyln.Meter(48_000).integrated_loudness(x), LUFS)


def listen() -> None:
    import composer_check as cc
    import soundfile as sf

    from tutti.strings import spec

    OUT.mkdir(parents=True, exist_ok=True)
    # the glissando's bar alone (the glissando, then the fingered tremolo), one performance
    # under each finger model
    for name, clamp in (("bar7_pad", False), ("bar7_clamp", True)):
        ctl, _span, fs = performed(NOTE, NOTE + 2, True, 1)
        if clamp:
            ctl = clamped(ctl)
        y = np.asarray(spec.simulate("violin", ctl)["radiated"], dtype=float)
        y = y[: y.size - int(0.15 * fs)]  # the made strike's samples
        sf.write(OUT / f"{name}.wav", heard(y, fs).astype(np.float32), 48_000, subtype="FLOAT")
        print(OUT / f"{name}.wav")
    # the sketch as the window plays it (cut into pieces) and as one take
    cc.tutti("render", SCORE, "-o", OUT / "sketch_pieces.wav")
    print(OUT / "sketch_pieces.wav")
    req = OUT / "whole_take.json"
    req.write_text(cc.tutti("request", SCORE, "--take"), encoding="utf-8", newline="\n")
    cc.tutti("play", req, "--instrument", "violin", "-o", OUT / "sketch_one_take.wav")
    req.unlink()
    print(OUT / "sketch_one_take.wav")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("what", choices=("table", "listen"))
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    if a.what == "table":
        table(a.workers)
    else:
        listen()
