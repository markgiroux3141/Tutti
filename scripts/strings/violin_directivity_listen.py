"""DM2 of docs/strings/VIOLIN_DIRECTIVITY_PLAN.md: one violin take heard from many sides.

One take (an invented phrase, ~15 s: a slow scale up the A and E strings with vibrato, then two
held vibrato notes), rendered once by the violin as it stands (Rust, the pad finger, the
player's vibrato and variation), its bridge force kept. From it the four channels
(``directivity.channels``: unit 53's leans, the fitted law
``config/strings/violin/directivity.json``) and these files, direct sound only, each at -20 LUFS
(the levels before matching in summary.json and the README):

- ``01_top_today``: out of the top plate (the reference direction): exactly today's sound;
- ``02_audience_front``: straight ahead of the player at the violin's height (the audience);
- ``03_audience_left45`` / ``04_audience_right45``: 45 degrees to the player's left (toward the
  scroll) and right, level;
- ``05_neck``: along the neck past the scroll (Weinreich's second direction);
- ``06_player_right``: 90 degrees to the player's right, level;
- ``07_back``: out of the violin's back (no player's body in the model: a real one shadows it);
- ``08_walk_around``: a listener walking once round the player at the violin's height, 1 m away,
  starting in front and going to the player's left (counter-clockwise seen from above);
- ``09_pair_directional`` / ``10_pair_allround``: a spaced pair of omnidirectional microphones
  2 m in front, 1.2 m apart (each 16.7 degrees off the axis), the violin as now built against the
  violin all-round (today's sound in both channels): the user's four-violins test was that an
  all-round source sounds like a loudspeaker.

The player's hold is TU Berlin's (``directivity.hold``). Also reported (summary.json): the level
wobble of the held notes per direction (vibrato sweeping the pattern, Weinreich sec. III B).

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. uv run python \
        scripts/strings/violin_directivity_listen.py [--rerender]

-> reports/strings/violin/directivity/listen/ (the wavs, summary.json); the take's bridge force in
   cache/strings/violin/directivity/ (re-used unless --rerender)
"""

from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "strings" / "violin" / "directivity" / "listen"
CACHE = ROOT / "cache" / "strings" / "violin" / "directivity"
SEED = 7
VELOCITY = 0.6
UNIT = 53
C_AIR = 343.0


def phrase():
    """The scale (A4 up to E6, A major, 0.75 s a note, legato) and two held notes (D5 2.4 s,
    A5 3 s), with gaps; (events, seconds), the held notes' (start, end) times."""
    from tutti.woodwind.air import Event

    ev = []
    t = 0.2
    prev = None
    for m in (69, 71, 73, 74, 76, 78, 80, 81, 83, 85, 86, 88):
        ev.append(Event(t, m, True, VELOCITY))
        if prev is not None:
            ev.append(Event(t + 0.005, prev, False))
        prev = m
        t += 0.75
    ev.append(Event(t, prev, False))
    held = []
    t += 0.5
    for m, dur in ((74, 2.4), (81, 3.0)):
        ev.append(Event(t, m, True, VELOCITY))
        ev.append(Event(t + dur, m, False))
        held.append((m, t, t + dur))
        t += dur + 0.5
    ev.sort(key=lambda e: e.t_s)
    return ev, t + 0.3, held


def take(rerender: bool) -> dict:
    from tutti.strings.violin import violin as vn

    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"phrase_seed{SEED}.npz"
    if f.exists() and not rerender:
        d = np.load(f)
        return {"bridge_n": d["bridge_n"], "radiated": d["radiated"]}
    ev, seconds, _ = phrase()
    t0 = time.time()
    ctl = vn.perform(ev, seconds, seed=SEED)
    out = vn.simulate(ctl)
    print(f"take: {seconds:.1f} s of sound in {time.time() - t0:.0f} s", flush=True)
    np.savez(f, bridge_n=out["bridge_n"], radiated=out["radiated"])
    return {"bridge_n": out["bridge_n"], "radiated": out["radiated"]}


def finish(name: str, x48: np.ndarray, summary: dict, out: Path | None = None) -> None:
    """One file at -20 LUFS (mono or (n, 2)) in ``out`` (None: ``OUT``); records its level
    before matching."""
    import soundfile as sf
    from scipy import signal

    from tutti.core import common

    x = np.asarray(x48, dtype=float)
    sos = signal.butter(2, 20 / (common.FS / 2), "highpass", output="sos")
    x = signal.sosfilt(sos, x, axis=0)
    fade = int(0.02 * common.FS)
    x[-fade:] *= np.linspace(1, 0, fade)[:, None] if x.ndim == 2 else np.linspace(1, 0, fade)
    import pyloudnorm

    lufs = pyloudnorm.Meter(common.FS).integrated_loudness(x)
    g = 10 ** ((common.LUFS_TARGET - lufs) / 20)
    y = x * g
    peak = float(np.max(np.abs(y)))
    if peak > 0.99:
        y *= 0.99 / peak
    out = OUT if out is None else out
    out.mkdir(parents=True, exist_ok=True)
    sf.write(out / f"{name}.wav", y.astype(np.float32), common.FS, subtype="FLOAT")
    summary[name] = {"lufs_before": float(lufs), "peak_lowered": peak > 0.99}


def wobble(p96: np.ndarray, fs: float, t0: float, t1: float) -> float:
    """The level's swing on a held note (after its first 0.6 s): p90 - p10 of the 20 ms rms, dB."""
    a, b = int((t0 + 0.6) * fs), int(t1 * fs)
    seg = p96[a:b]
    hop = int(0.02 * fs)
    n = seg.size // hop
    rms = np.sqrt(np.mean(seg[: n * hop].reshape(n, hop) ** 2, axis=1))
    db = 20 * np.log10(np.maximum(rms, 1e-12))
    return float(np.percentile(db, 90) - np.percentile(db, 10))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--rerender", action="store_true")
    args = ap.parse_args()
    from tutti.core import common
    from tutti.strings.violin import body_fit
    from tutti.strings.violin import directivity as dv
    from tutti.strings.violin import engine as en
    from tutti.strings.violin import violin as vn

    t_start = time.time()
    tk = take(args.rerender)
    modes = body_fit.modes(body_fit.load(vn.BODY_VIOLIN), vn.BODY, UNIT)
    law = dv.law()
    b, _ = dv.leans(modes, UNIT, law)
    ch = dv.channels(modes, b, tk["bridge_n"])
    err = float(
        np.max(np.abs(dv.toward(ch, dv.U0) - tk["radiated"])) / np.max(np.abs(tk["radiated"]))
    )
    print(f"channels: toward u0 against the take's radiated: {err:.1e} of the peak", flush=True)
    fs = en.FS_SIM
    to48 = vn.to_wav
    room = {
        "02_audience_front": dv.room_direction(0.0),
        "03_audience_left45": dv.room_direction(45.0),
        "04_audience_right45": dv.room_direction(-45.0),
        "06_player_right": dv.room_direction(-90.0),
    }
    dirs = {"01_top_today": dv.U0}
    dirs.update({k: dv.room_to_violin(v) for k, v in room.items()})
    dirs["05_neck"] = np.array([0.0, 1.0, 0.0])
    dirs["07_back"] = np.array([0.0, 0.0, -1.0])
    summary = {
        "law": law.source,
        "unit": UNIT,
        "seed": SEED,
        "check_u0": err,
        "files": {},
        "level_re_top_db": {},
        "held_wobble_db": {},
        "directions_violin_frame": {},
    }
    _, _, held = phrase()
    ref = dv.toward(ch, dv.U0)
    ref_ms = float(np.mean(ref**2))
    for name, u in dirs.items():
        p = dv.toward(ch, u)
        finish(name, to48(p, common.FS), summary["files"])
        summary["level_re_top_db"][name] = 10 * math.log10(float(np.mean(p**2)) / ref_ms)
        summary["held_wobble_db"][name] = [wobble(p, fs, t0, t1) for _m, t0, t1 in held]
        summary["directions_violin_frame"][name] = [round(float(x), 3) for x in u]
    # the walk: once round the player, level, counter-clockwise from the front
    n = ch.shape[1]
    az = 360.0 * np.arange(n) / n
    u_room = np.stack([np.cos(np.radians(az)), np.sin(np.radians(az)), np.zeros(n)], axis=1)
    p = dv.walk(ch, dv.room_to_violin(u_room))
    finish("08_walk_around", to48(p, common.FS), summary["files"])
    summary["level_re_top_db"]["08_walk_around"] = 10 * math.log10(float(np.mean(p**2)) / ref_ms)
    # the spaced pair: two omnis 2 m ahead, 1.2 m apart (equal paths: no delay between them)
    half = math.degrees(math.atan2(0.6, 2.0))
    pair = []
    for side in (1.0, -1.0):  # left (the player's left, +Y) then right
        u = dv.room_to_violin(dv.room_direction(side * half))
        pair.append(to48(dv.toward(ch, u), common.FS))
    finish("09_pair_directional", np.stack(pair, axis=1), summary["files"])
    allround = to48(ref, common.FS)
    finish("10_pair_allround", np.stack([allround, allround], axis=1), summary["files"])
    lr = [float(np.corrcoef(pair[0], pair[1])[0, 1])]
    summary["pair_lr_correlation"] = {"directional": lr[0], "allround": 1.0}
    summary["compute_s"] = round(time.time() - t_start, 1)
    (OUT / "summary.json").write_text(
        json.dumps(summary, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    print(
        json.dumps(
            {k: summary[k] for k in ("level_re_top_db", "held_wobble_db", "pair_lr_correlation")},
            indent=1,
        )
    )


if __name__ == "__main__":
    main()
