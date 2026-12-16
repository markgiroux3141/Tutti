"""The composer's Rust-only clarinet take against the Python path (docs/woodwind/WINDS_RUST_PLAN.md
WR4): what the session lowers and renders (``crates/tutti-session``, the ``tutti`` command line)
held against ``clarinet_player.controls`` + ``clarinet.simulate`` on the same line.

    uv run --no-sync python scripts/woodwind/clarinet_session_check.py SCORE.ly [--part P]
        [--seed N] [--notes I..J]

Two checks, each printed:

1. the engine's sound: the session's line (``tutti request``) played by the session
   (``tutti play --native``: its player and the frozen engine, before the resampler) against
   ``clarinet_player.controls`` (``PLAIN``, the line's seed and tail) on ``clarinet.simulate``
   (``clarinet.tune()``'s geometry), sample for sample: **to the bit**;
2. the take as heard: the session's take of the part (``tutti render``: cut into pieces at the
   rests, each a take of its own, at -20 LUFS) against each piece's line through the Python
   path, scipy's ``resample_poly``, the pieces laid at their places and
   ``pyloudnorm.normalize.loudness`` (the resamplers and the meters are round-off apart: held
   to -140 dB re the peak). pyloudnorm measures its own normalized take a little off -20 (its
   -70 LUFS gate moves with the gain), so the gains are compared, not a measured -20.

The lowering itself (the score's marks to the player's) is held by the session's Rust tests
(``cargo test -p tutti-session lower_wind``). Nothing is written but WAVs and JSON in a temporary
folder.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

REPO = Path(__file__).resolve().parents[2]
TUTTI = REPO / "target" / "release" / ("tutti.exe" if sys.platform == "win32" else "tutti")
LEAD_S = 0.3  # crates/tutti-session/src/lower.rs LEAD_S


def tutti(*args: str) -> str:
    r = subprocess.run([str(TUTTI), *args], capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise SystemExit(f"tutti {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout


def line_of(request: dict):
    from tutti.woodwind import clarinet_player as cp

    assert request["habits"] == "plain", request["habits"]
    line = [
        cp.Note(
            int(n["midi"]),
            float(n["onset_s"]),
            float(n["dur_s"]),
            slurred=bool(n.get("slurred", False)),
            vel=float(n.get("vel", 0.25)),
            art=str(n.get("art", "")),
            shape=tuple((float(a), float(b)) for a, b in n.get("shape", [])),
            own=tuple((str(a), float(b)) for a, b in n.get("own", [])),
        )
        for n in request["line"]
    ]
    return line, cp.PLAIN, int(request["seed"]), float(request["tail_s"])


def python_take(request: dict) -> np.ndarray:
    """The Python path's sound at the engine's rate, Pa."""
    from tutti.woodwind import clarinet as cl
    from tutti.woodwind import clarinet_player as cp

    line, habits, seed, tail_s = line_of(request)
    perf = cp.controls(line, habits, seed=seed, tail_s=tail_s)
    return cl.simulate(cl.tune(verbose=False), perf.ctl)["radiated"]


def db(x: float) -> float:
    return 20 * np.log10(max(x, 1e-300))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("score", type=Path)
    ap.add_argument("--part", default=None)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--notes", default=None, help="I..J: only these notes (one piece)")
    args = ap.parse_args()
    from scipy.signal import resample_poly

    base = [str(args.score.resolve()), "--knobs", json.dumps({"seed": args.seed})]
    if args.part:
        base += ["--part", args.part]
    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        # 1. the line, whole, to the bit before the resampler
        win = ["--notes", args.notes] if args.notes else []
        req = json.loads(tutti("request", *base, *win))
        (tmp / "line.json").write_text(json.dumps(req), encoding="utf-8")
        tutti(
            "play", str(tmp / "line.json"), "--instrument", "clarinet",
            "-o", str(tmp / "line.wav"), "--raw", "--native", str(tmp / "line.f64"),
        )  # fmt: skip
        got = np.fromfile(tmp / "line.f64", dtype="<f8")
        want = python_take(req)
        same = got.shape == want.shape and np.array_equal(got, want)
        ok &= same
        peak = float(np.max(np.abs(want)))
        m = min(len(got), len(want))
        worst = db(float(np.max(np.abs(got[:m] - want[:m]))) / peak)
        print(
            f"1. the engine's sound, {len(req['line'])} notes, {len(want) / 96000:.2f} s: "
            + ("the same to the bit" if same else
               f"DIFFERS: {got.shape} vs {want.shape}, max {worst:.1f} dB re peak")
        )  # fmt: skip
        if args.notes:
            return 0 if ok else 1

        # 2. the take as heard: the pieces, each the Python path, laid at their places
        import pyloudnorm

        out = tutti("render", *base, "-o", str(tmp / "take.wav"))
        take, fs = sf.read(tmp / "take.wav", dtype="float64")
        assert fs == 48000
        view = json.loads(tutti("view", *base))
        times = view["times_s"]
        pieces = [(int(a), int(b)) for a, b in re.findall(r"notes (\d+)\.\.(\d+):", out)]
        mix = np.zeros(0)
        t0 = times[pieces[0][0]][0]
        for a, b in pieces:
            r = json.loads(tutti("request", *base, "--notes", f"{a}..{b}"))
            y = resample_poly(python_take(r), 1, 2)
            at = round((times[a][0] - t0) * 48000)
            if len(mix) < at + len(y):
                mix = np.concatenate([mix, np.zeros(at + len(y) - len(mix))])
            mix[at : at + len(y)] += y
        meter = pyloudnorm.Meter(48000)
        heard = pyloudnorm.normalize.loudness(mix, meter.integrated_loudness(mix), -20.0)
        n = min(len(heard), len(take))
        peak = float(np.max(np.abs(heard)))
        err = float(np.max(np.abs(take[:n] - heard[:n])))
        same = len(heard) == len(take) and db(err / peak) < -140
        ok &= same
        print(
            f"2. the take as heard, {len(pieces)} piece(s), {len(take) / 48000:.2f} s: "
            f"{db(err / peak):.1f} dB re peak (lengths {len(take)} / {len(heard)})"
            + ("" if same else "  FAILS")
        )
    print("all checks pass" if ok else "A CHECK FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
