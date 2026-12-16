# ruff: noqa: E501  (the tables' prints)
"""The clarinet's lower register vent, today's against the redesigned one, where it matters: the
level of concert A4 and A#4 (written B4, C5) against their neighbours.

The line is the session's (`tutti request data/scores/sketches/clarinet_break_levels.ly`), played
by `clarinet_player.controls` (PLAIN) and `clarinet.simulate` with each vent
(`clarinet.use_lower_vent`: "designed" today's, b 1.05 mm with a 2.5 mm chimney; "redesigned",
b 1.05 mm with a 6.0 mm chimney, design: optimized 2026-12-03 by
scripts/woodwind/clarinet_lower_vent.py, docs/woodwind/CLARINET_DEPTH_PLAN.md "Written B4"), each
with its own tuning and level table. Each note's level (its middle half; a staccato note's
sounding 55 %) is printed beside the Iowa clarinettist's at mf (his chromatic scales, the same
measure), and each take's notes are checked in tune (K. 622's check: the middle half's pitch
within 50 c).

    uv run python scripts/woodwind/clarinet_vent_ab.py

-> reports/woodwind/clarinet/vent/: listen/break_levels_A_today.wav, listen/break_levels_B_redesigned.wav
(each at -20 LUFS), levels.json.

**A record since 2026-12-15:** the user adopted the redesigned vent ("let's adopt the vent"),
then, as the 6.0 mm chimney lost a note in K. 622's Rondo, chose a 4.0 mm chimney with a player who
evens out what is left (2026-12-16; reports/woodwind/clarinet/vent/README.md "The user's call").
Neither 2.5 nor 6.0 mm is an option now (no opt-in for the old), so this no longer runs as written.
Its results are in reports/woodwind/clarinet/vent/levels.json.
"""

from __future__ import annotations

import json
import math
import subprocess

import numpy as np
import soundfile as sf

from tutti.core import common
from tutti.core.common import REPO
from tutti.woodwind import air, study
from tutti.woodwind import clarinet as cl
from tutti.woodwind import clarinet_player as cp

SCORE = REPO / "data" / "scores" / "sketches" / "clarinet_break_levels.ly"
OUT = REPO / "reports" / "woodwind" / "clarinet" / "vent"
IOWA = REPO / "real instrument samples" / "Iowa MIS Bb clarinet"
TUTTI = REPO / "target" / "release" / "tutti.exe"
VENTS = {"A_today": "designed", "B_redesigned": "redesigned"}
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def name(m: int) -> str:
    return f"{NAMES[m % 12]}{m // 12 - 1}"


def line() -> tuple[list[cp.Note], int, float]:
    out = subprocess.run(
        [str(TUTTI), "request", str(SCORE), "--part", "cl"],
        capture_output=True,
        text=True,
        check=True,
        cwd=REPO,
    )
    r = json.loads(out.stdout)
    notes = [
        cp.Note(
            int(n["midi"]),
            float(n["onset_s"]),
            float(n["dur_s"]),
            slurred=bool(n["slurred"]),
            vel=float(n["vel"]),
            art=str(n["art"]),
            shape=tuple((float(a), float(b)) for a, b in n["shape"]),
            own=tuple((str(a), float(b)) for a, b in n["own"]),
        )
        for n in r["line"]
    ]
    return notes, int(r["seed"]), float(r["tail_s"])


def body(n: cp.Note) -> tuple[float, float]:
    """The note's middle half (a staccato note's sounding 55 %, `Habits.stacc`), s."""
    d = n.dur_s * (cp.PLAIN.stacc if n.has("stacc") else 1.0)
    return n.onset_s + 0.25 * d, n.onset_s + 0.75 * d


def levels_db(x: np.ndarray, fs: float, notes: list[cp.Note]) -> list[float]:
    out = []
    for n in notes:
        a, b = body(n)
        seg = x[int(a * fs) : int(b * fs)]
        out.append(float(10 * np.log10(np.mean(seg**2) + 1e-30)))
    return out


def cents(mouthpiece: np.ndarray, notes: list[cp.Note]) -> list[float]:
    """K. 622's check: the middle half's median pitch re the note, cents."""
    from scipy import signal

    x = signal.resample_poly(mouthpiece, 1, 2)
    fs = common.FS
    out = []
    for n in notes:
        a, b = body(n)
        seg = x[int(a * fs) : max(int(b * fs), int(a * fs) + int(0.045 * fs))]
        _, f0, _ = air.yin_track(seg, fs, fmin=110, fmax=2700, frame_s=0.02, hop_s=0.005)
        f = float(np.nanmedian(f0)) if np.any(np.isfinite(f0)) else float("nan")
        out.append(1200 * math.log2(f / air.hz(n.midi)) if np.isfinite(f) else float("nan"))
    return out


def iowa_mf() -> dict[int, float]:
    """The Iowa clarinettist's mf, each note's middle half, dB re full scale (his chromatic
    scales: the notes are the runs over -40 dB of the file's peak, longer than 0.3 s)."""
    out = {}
    for f, first in (("D3B3", 50), ("C4B4", 60), ("C5B5", 72)):
        x, fs = sf.read(IOWA / f"BbClar.mf.{f}.aiff", dtype="float64")
        x = x.mean(axis=1) if x.ndim > 1 else x
        hop = int(0.01 * fs)
        env = np.array([np.mean(x[i : i + hop] ** 2) for i in range(0, len(x) - hop, hop)])
        on = 10 * np.log10(env + 1e-20) > 10 * np.log10(env.max()) - 40
        k, i = 0, 0
        while i < len(on):
            if not on[i]:
                i += 1
                continue
            j = i
            while j < len(on) and on[j]:
                j += 1
            if j - i > 30:
                seg = x[(i + (j - i) // 4) * hop : (i + 3 * (j - i) // 4) * hop]
                out[first + k] = float(10 * np.log10(np.mean(seg**2)))
                k += 1
            i = j
    return out


def main() -> None:
    raise SystemExit(
        "a record: the redesigned vent is the clarinet's since 2026-12-15 (see the docstring)"
    )
    notes, seed, tail_s = line()
    (OUT / "listen").mkdir(parents=True, exist_ok=True)
    result: dict = {"score": SCORE.relative_to(REPO).as_posix(), "takes": {}}
    for take, vent in VENTS.items():
        cl.use_lower_vent(vent)
        geo = cl.tune(verbose=True)
        perf = cp.controls(notes, cp.PLAIN, seed=seed, tail_s=tail_s)
        out = cl.simulate(geo, perf.ctl)
        x = study.to48(out["radiated"])
        lv = levels_db(x, common.FS, notes)
        c = cents(out["mouthpiece"], notes)
        y = x * common.loudness_gain(x)
        sf.write(OUT / "listen" / f"break_levels_{take}.wav", y.astype(np.float32), common.FS)
        result["takes"][take] = {"vent": vent, "levels_db": lv, "cents": c}
        print(f"{take}: {sum(abs(v) < 50 for v in c)} of {len(c)} in tune", flush=True)
    cl.use_lower_vent("designed")
    ref = iowa_mf()
    a, b = (result["takes"][k]["levels_db"] for k in VENTS)
    ca, cb = (result["takes"][k]["cents"] for k in VENTS)
    print(
        f"{'note':5} {'t s':>6} {'art':7} {'today':>6} {'redes.':>6} {'Iowa mf':>7}  cents today / redes."
    )
    rows = []
    for n, la, lb, xa, xb in zip(notes, a, b, ca, cb, strict=True):
        r = ref.get(n.midi)
        print(
            f"{name(n.midi):5} {n.onset_s:6.2f} {n.art or '-':7} {la:6.1f} {lb:6.1f} "
            f"{'' if r is None else f'{r:7.1f}'}  {xa:+.0f} / {xb:+.0f}"
        )
        rows.append({"midi": n.midi, "onset_s": n.onset_s, "art": n.art, "today_db": la,
                     "redesigned_db": lb, "iowa_mf_db": r, "cents_today": xa,
                     "cents_redesigned": xb})  # fmt: skip
    result["rows"] = rows
    # the dip: each A4 / A#4 against the mean of the notes either side of it
    for take, lv in (("today", a), ("redesigned", b)):
        dips = [
            lv[i] - (lv[i - 1] + lv[i + 1]) / 2
            for i, n in enumerate(notes)
            if n.midi in (69, 70) and 0 < i < len(notes) - 1
        ]
        result[f"dip_{take}_db"] = dips
        print(f"{take}: A4 / A#4 against their neighbours, median {np.median(dips):+.1f} dB "
              f"(range {min(dips):+.1f} to {max(dips):+.1f})")  # fmt: skip
    iowa = [ref[m] - (ref[m - 1] + ref[m + 1]) / 2 for m in (69, 70)]
    result["dip_iowa_db"] = iowa
    print(f"Iowa mf: A4 {iowa[0]:+.1f}, A#4 {iowa[1]:+.1f} dB against the semitones either side")
    (OUT / "levels.json").write_text(
        json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()
