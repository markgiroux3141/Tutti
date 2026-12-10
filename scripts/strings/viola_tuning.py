"""Tune the viola's open strings by the bow (docs/strings/VIOLA_PLAN.md VA3; the cello's method), as a violist
does.

Each open string is bowed at mf (the player's map, no wander or vibrato, seed 1) and its Helmholtz
period read from the bow's slips over 0.5-1.4 s; its tension is scaled by (f0 / f)^2 and the note
bowed again, ``ROUNDS`` times. The free string's pitch is checked too (the bridge force's
fundamental while it rings after the bow lifts). Writes ``config/strings/viola/tuning.json``
(``viola.TUNE_BY_BOW`` reads it); rerun after any change to the strings, the body or the bow.

    OPENBLAS_NUM_THREADS=1 .venv/Scripts/python.exe scripts/strings/viola_tuning.py [--rounds 2]
"""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

ROUNDS = 2
VEL = 0.5


def bowed_and_free(args: tuple[int, tuple[float, ...]]) -> tuple[float, float]:
    """(bowed cents, free cents) of open string ``s`` with the tension factors given."""
    s, factors = args
    from tutti.strings.viola import viola as va
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    va.TUNE_BY_BOW = False
    # pool workers keep module state between jobs: patch over the original, never over a patch
    base = va.__dict__.setdefault("_tensions_unpatched", va.tensions_n)
    va.tensions_n = lambda: [t * k for t, k in zip(base(), factors, strict=True)]
    fs = en.FS_SIM
    midi = va.OPEN_MIDI[s]
    f0 = va.OPEN_HZ[s]
    ev = [Event(0.05, midi, True, VEL), Event(1.5, midi, False)]
    ctl, plan = va.perform_plan(ev, 3.0, seed=1, natural=False, vibrato=False)
    assert plan.notes[0][2].string == s and plan.notes[0][2].finger == 0
    out = va.simulate(ctl)
    seg = slice(int(0.5 * fs), int(1.4 * fs))
    vb = float(np.median(np.abs(ctl.bow_v_m_s[seg])))
    # the slips' starts with hysteresis (``cello.slip_starts``, the cello's lesson: a bare -2 v_b
    # threshold counted the rounded slip's shoulder twice, and read the D's round 2 +188 cents), the
    # period their median interval
    st = va.slip_starts(out["slip"][seg, s] * np.sign(ctl.bow_v_m_s[seg]), vb)
    # the period over the whole run, not the median interval: the intervals are whole samples, and
    # the A's period is 218 samples at 96 kHz, so their median steps by 7.9 cents (it read the A
    # -14.4 -> +9.4 -> -6.5 c, one sample either side, and never converged)
    bowed = fs * (st.size - 1) / float(st[-1] - st[0])
    # the free string: its spectral peak within a semitone of f0 (zero crossings in a band read
    # the sum with the sympathetic strings: with the wolf eliminator the D rings out faster and
    # the open C's second harmonic, 131 Hz, as loud, read the D 114 cents flat at 146.3 Hz)
    x = out["bridge_n"][int(1.8 * fs) : int(2.95 * fs)]
    n = 1 << 21
    sp = np.abs(np.fft.rfft(x * signal.windows.hann(x.size), n))
    f = np.fft.rfftfreq(n, 1 / fs)
    band = np.flatnonzero((f > f0 * 2 ** (-1 / 12)) & (f < f0 * 2 ** (1 / 12)))
    i = band[np.argmax(sp[band])]
    a, b, c = np.log(sp[i - 1 : i + 2])
    free = f[i] + (a - c) / (2 * (a - 2 * b + c)) * (f[1] - f[0])
    return 1200 * np.log2(bowed / f0), 1200 * np.log2(free / f0)


def main() -> None:
    from tutti.strings.viola import viola as va

    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=ROUNDS)
    ap.add_argument(
        "--verify",
        action="store_true",
        help="re-measure the stored tensions only (tension_factor kept), rewrite the cents",
    )
    a = ap.parse_args()
    factors = [1.0] * 4
    log = []
    if a.verify:
        d = json.loads(va.TUNING_JSON.read_text(encoding="utf-8"))
        with ProcessPoolExecutor(4) as ex:
            res = list(ex.map(bowed_and_free, [(s, tuple(d["tension_factor"])) for s in range(4)]))
        d["bowed_cents"] = [round(b, 2) for b, _ in res]
        d["free_cents"] = [round(f, 2) for _, f in res]
        d["verified"] = "the stored tension_factor re-measured (--verify)"
        print(d["bowed_cents"], d["free_cents"])
        va.TUNING_JSON.write_text(json.dumps(d, indent=1), encoding="utf-8", newline="\n")
        return
    with ProcessPoolExecutor(4) as ex:
        for r in range(a.rounds + 1):
            res = list(ex.map(bowed_and_free, [(s, tuple(factors)) for s in range(4)]))
            log.append(
                {
                    "round": r,
                    "factors": [round(k, 5) for k in factors],
                    "bowed_cents": [round(b, 2) for b, _ in res],
                    "free_cents": [round(f, 2) for _, f in res],
                }
            )
            print(log[-1])
            if r == a.rounds:
                break
            factors = [k * 2 ** (-2 * b / 1200) for k, (b, _) in zip(factors, res, strict=True)]
    final = log[-1]
    va.TUNING_JSON.parent.mkdir(parents=True, exist_ok=True)
    va.TUNING_JSON.write_text(
        json.dumps(
            {
                "source": "design: tuned by the bow (scripts/strings/viola_tuning.py): each open "
                "string bowed at mf (vel 0.5, seed 1, no wander or vibrato) until its Helmholtz "
                "period is at pitch, as a violist tunes",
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
