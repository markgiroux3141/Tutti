"""Tune the bass's open strings by the bow (``scripts/strings/cello_tuning.py`` for the bass): each
open string bowed at mf (no wander or vibrato, seed 1), its Helmholtz period read from the bow's
slips, its tension scaled by (f0 / f)^2, ``ROUNDS`` times. Writes config/strings/bass/tuning.json
(``bass.TUNE_BY_BOW`` reads it); rerun after any change to the strings, the body or the bow.

    OPENBLAS_NUM_THREADS=1 uv run python scripts/strings/bass_tuning.py [--rounds 2] [--verify]
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy import signal

ROUNDS = 2
VEL = 0.5
SECONDS = 3.5


def bowed_and_free(args: tuple[int, tuple[float, ...]]) -> tuple[float, float]:
    s, factors = args
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    db.TUNE_BY_BOW = False
    base = db.__dict__.setdefault("_tensions_unpatched", db.tensions_n)
    db.tensions_n = lambda: [t * k for t, k in zip(base(), factors, strict=True)]
    fs = en.FS_SIM
    midi, f0 = db.OPEN_MIDI[s], db.OPEN_HZ[s]
    ev = [Event(0.05, midi, True, VEL), Event(2.0, midi, False)]
    ctl, plan = db.perform_plan(ev, SECONDS, seed=1, natural=False, vibrato=False, only_string=s)
    assert plan.notes[0][2].string == s and plan.notes[0][2].finger == 0
    out = db.simulate(ctl)
    seg = slice(int(0.7 * fs), int(1.9 * fs))
    vb = float(np.median(np.abs(ctl.bow_v_m_s[seg])))
    st = db.slip_starts(out["slip"][seg, s] * np.sign(ctl.bow_v_m_s[seg]), vb)
    bowed = fs / float(np.median(np.diff(st)))
    x = out["bridge_n"][int(2.3 * fs) : int((SECONDS - 0.05) * fs)]
    n = 1 << 21
    sp = np.abs(np.fft.rfft(x * signal.windows.hann(x.size), n))
    f = np.fft.rfftfreq(n, 1 / fs)
    band = np.flatnonzero((f > f0 * 2 ** (-1 / 12)) & (f < f0 * 2 ** (1 / 12)))
    i = band[np.argmax(sp[band])]
    a, b, c = np.log(sp[i - 1 : i + 2])
    free = f[i] + (a - c) / (2 * (a - 2 * b + c)) * (f[1] - f[0])
    return 1200 * np.log2(bowed / f0), 1200 * np.log2(free / f0)


def main() -> None:
    from tutti.strings.bass import bass as db

    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=ROUNDS)
    ap.add_argument("--verify", action="store_true")
    a = ap.parse_args()
    factors = [1.0] * 4
    log = []
    if a.verify:
        d = json.loads(db.TUNING_JSON.read_text(encoding="utf-8"))
        with ProcessPoolExecutor(4) as ex:
            res = list(ex.map(bowed_and_free, [(s, tuple(d["tension_factor"])) for s in range(4)]))
        d["bowed_cents"] = [round(b, 2) for b, _ in res]
        d["free_cents"] = [round(f, 2) for _, f in res]
        print(d["bowed_cents"], d["free_cents"])
        db.TUNING_JSON.write_text(json.dumps(d, indent=1), encoding="utf-8", newline="\n")
        return
    with ProcessPoolExecutor(4) as ex:
        for r in range(a.rounds + 1):
            res = list(ex.map(bowed_and_free, [(s, tuple(factors)) for s in range(4)]))
            log.append({"round": r, "factors": [round(k, 5) for k in factors],
                        "bowed_cents": [round(b, 2) for b, _ in res],
                        "free_cents": [round(f, 2) for _, f in res]})  # fmt: skip
            print(log[-1], flush=True)
            if r == a.rounds:
                break
            # a reading off by more than a semitone is a double slip (the octave), not a tuning:
            # that string keeps its factor (round 0 of 2026-12-09 read +1191 c on the E and set
            # its tension x 0.25)
            factors = [k * 2 ** (-2 * b / 1200) if abs(b) < 100 else k
                       for k, (b, _) in zip(factors, res, strict=True)]  # fmt: skip
    final = log[-1]
    db.TUNING_JSON.parent.mkdir(parents=True, exist_ok=True)
    db.TUNING_JSON.write_text(
        json.dumps(
            {
                "source": "design: tuned by the bow (scripts/strings/bass_tuning.py): each open "
                "string bowed at mf (vel 0.5, seed 1, no wander or vibrato) until its Helmholtz "
                "period is at pitch, as a bassist tunes",
                "tension_factor": final["factors"],
                "bowed_cents": final["bowed_cents"],
                "free_cents": final["free_cents"],
                "rounds": log,
            },
            indent=1,
        ),
        encoding="utf-8",
        newline="\n",
    )


if __name__ == "__main__":
    main()
