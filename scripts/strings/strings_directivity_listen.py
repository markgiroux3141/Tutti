"""DM6's listening set (docs/strings/VIOLIN_DIRECTIVITY_PLAN.md): the viola, the cello or the
double bass heard from many sides, as the violin's DM2 (``violin_directivity_listen.py``).

One take per instrument (an invented phrase, ~15 s: a slow scale up its two upper strings' range
with vibrato, then two held notes; seed 7, velocity 0.6), rendered by the instrument as it stands,
its bridge force kept (``directivity.take_arrays``). The four channels from it through the
instrument's body (``tutti.strings.directivity_kinds``) and its fitted law
(``config/strings/<instrument>/directivity.json``), checked toward the reference direction against
the take's own sound. Direct sound only, 1 m, each file at -20 LUFS:

- ``01_top_today``: out of the top (the reference direction): exactly today's sound;
- ``02_audience_front``, ``03_audience_left45``, ``04_audience_right45``, ``06_player_right``: in
  the room, level with the instrument's centre, the player holding it as TU Berlin's did
  (``Kind.hold``: the viola as the violin; the cello upright, its top to the front; the bass the
  same, provisional);
- ``05_neck``: along the strings past the scroll; ``07_back``: out of the back (no player);
- ``08_walk_around``: once round the player, from the front to the left;
- ``09_pair_directional`` / ``10_pair_allround``: the spaced pair heard in DM2 (2 m ahead, 1.2 m
  apart) against the instrument all-round.

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. uv run python \\
        scripts/strings/strings_directivity_listen.py {viola,cello,bass} [--rerender]

-> reports/strings/<instrument>/directivity/listen/ (the wavs, summary.json); the take in
   cache/strings/<instrument>/directivity/
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "strings"))
SEED = 7
VELOCITY = 0.6
# (the scale's MIDI notes, the held notes): each up its two upper strings, D major (the violin's
# was A4-E6 on its A and E)
PHRASES = {
    "viola": ((62, 64, 66, 67, 69, 71, 73, 74, 76, 78, 79, 81), (67, 74)),  # D4-A5, G4 / D5
    "cello": ((50, 52, 54, 55, 57, 59, 61, 62, 64, 66, 67, 69), (55, 62)),  # D3-A4, G3 / D4
    "bass": ((38, 40, 42, 43, 45, 47, 49, 50, 52, 54, 55, 57), (45, 50)),  # D2-A3, A2 / D3
}


def phrase(name: str):
    from tutti.woodwind.air import Event

    scale, holds = PHRASES[name]
    ev, t, prev = [], 0.2, None
    for m in scale:
        ev.append(Event(t, m, True, VELOCITY))
        if prev is not None:
            ev.append(Event(t + 0.005, prev, False))
        prev = m
        t += 0.75
    ev.append(Event(t, prev, False))
    held = []
    t += 0.5
    for m, dur in zip(holds, (2.4, 3.0), strict=True):
        ev.append(Event(t, m, True, VELOCITY))
        ev.append(Event(t + dur, m, False))
        held.append((m, t, t + dur))
        t += dur + 0.5
    ev.sort(key=lambda e: e.t_s)
    return ev, t + 0.3, held


def take(name: str, rerender: bool):
    """The take as a ``directivity.Take`` (cached with its bridge force)."""
    from tutti.strings import directivity_kinds as dk
    from tutti.strings.violin import directivity as dv
    from tutti.strings.violin import engine as en

    k = dk.kind(name)
    cache = ROOT / "cache" / "strings" / name / "directivity"
    cache.mkdir(parents=True, exist_ok=True)
    f = cache / f"phrase_seed{SEED}_signals.npz"
    if not f.exists() or rerender:
        mod = k.module()
        ev, seconds, _ = phrase(name)
        t0 = time.time()
        out = mod.simulate(mod.perform(ev, seconds, seed=SEED))
        print(f"take: {seconds:.1f} s of sound in {time.time() - t0:.0f} s", flush=True)
        layers = [(out["bridge_n"], 0.0, None)]
        np.savez_compressed(
            f,
            radiated=out["radiated"].astype(np.float32),
            **dv.take_arrays(layers, name, "", k.default_unit(), en.FS_SIM, False),
        )
    return dv.load_take(f)


def main() -> None:
    import violin_directivity_listen as dl

    from tutti.core import common
    from tutti.strings import directivity_kinds as dk
    from tutti.strings.violin import directivity as dv
    from tutti.strings.violin import engine as en

    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("instrument", choices=tuple(PHRASES))
    ap.add_argument("--rerender", action="store_true")
    args = ap.parse_args()
    name = args.instrument
    k = dk.kind(name)
    out = ROOT / "reports" / "strings" / name / "directivity" / "listen"
    t_start = time.time()
    tk = take(name, args.rerender)
    ch = dv.take_channels(tk)  # checks the reference direction against the take's sound
    ref = dv.toward(ch, dv.U0)
    err = float(np.max(np.abs(ref - tk.radiated)) / np.max(np.abs(tk.radiated)))
    print(f"channels: toward u0 against the take's radiated: {err:.1e} of the peak", flush=True)
    to48 = k.module().to_wav
    dirs = {"01_top_today": dv.U0}
    for key, az in (
        ("02_audience_front", 0.0),
        ("03_audience_left45", 45.0),
        ("04_audience_right45", -45.0),
        ("06_player_right", -90.0),
    ):
        dirs[key] = k.room_to_instrument(dv.room_direction(az))
    dirs["05_neck"] = np.array([0.0, 1.0, 0.0])
    dirs["07_back"] = np.array([0.0, 0.0, -1.0])
    dirs = dict(sorted(dirs.items()))
    summary = {
        "instrument": name,
        "law": dv.law(name).source,
        "unit": tk.unit,
        "seed": SEED,
        "check_u0": err,
        "files": {},
        "level_re_top_db": {},
        "octaves_re_top_db": {},
        "held_wobble_db": {},
        "directions_instrument_frame": {},
    }
    _, _, held = phrase(name)
    ref_ms = float(np.mean(ref**2))
    fs = en.FS_SIM
    from scipy import signal

    fr, p_ref = signal.welch(ref, fs, nperseg=8192)
    octs = (250, 500, 1000, 2000, 4000, 8000)

    def octave_db(p: np.ndarray) -> list[float]:
        _, pw = signal.welch(p, fs, nperseg=8192)
        return [
            round(
                10
                * math.log10(
                    pw[(fr >= b / math.sqrt(2)) & (fr < b * math.sqrt(2))].sum()
                    / p_ref[(fr >= b / math.sqrt(2)) & (fr < b * math.sqrt(2))].sum()
                ),
                1,
            )
            for b in octs
        ]

    for key, u in dirs.items():
        p = dv.toward(ch, u)
        dl.finish(key, to48(p, common.FS), summary["files"], out)
        summary["level_re_top_db"][key] = round(10 * math.log10(float(np.mean(p**2)) / ref_ms), 2)
        summary["octaves_re_top_db"][key] = octave_db(p)
        summary["held_wobble_db"][key] = [round(dl.wobble(p, fs, t0, t1), 2) for _m, t0, t1 in held]
        summary["directions_instrument_frame"][key] = [round(float(x), 3) for x in u]
    n = ch.shape[1]
    az = 2 * math.pi * np.arange(n) / n
    u_room = np.stack([np.cos(az), np.sin(az), np.zeros(n)], axis=1)
    p = dv.walk(ch, k.room_to_instrument(u_room))
    dl.finish("08_walk_around", to48(p, common.FS), summary["files"], out)
    half = math.degrees(math.atan2(0.6, 2.0))
    pair = [
        to48(dv.toward(ch, k.room_to_instrument(dv.room_direction(side * half))), common.FS)
        for side in (1.0, -1.0)
    ]
    dl.finish("09_pair_directional", np.stack(pair, axis=1), summary["files"], out)
    allround = to48(ref, common.FS)
    dl.finish("10_pair_allround", np.stack([allround, allround], axis=1), summary["files"], out)
    summary["pair_lr_correlation"] = float(np.corrcoef(pair[0], pair[1])[0, 1])
    summary["octaves_hz"] = list(octs)
    summary["compute_s"] = round(time.time() - t_start, 1)
    (out / "summary.json").write_text(
        json.dumps(summary, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    print(
        json.dumps(
            {
                k_: summary[k_]
                for k_ in ("level_re_top_db", "octaves_re_top_db", "pair_lr_correlation")
            },
            indent=1,
        )
    )


if __name__ == "__main__":
    main()
