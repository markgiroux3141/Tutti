"""Tune the violin's open strings by the bow (docs/strings/VIOLIN_PLAN.md "Tuned by the bow"; the
viola's, the cello's and the bass's method), as a violinist does.

Each open string is bowed at mf (the player's map, no wander or vibrato, seed 1) and its Helmholtz
period read from the bow's slips over 0.5-1.4 s; its tension is scaled by (f0 / f)^2 and the note
bowed again, ``ROUNDS`` times. The free string's pitch is checked too (the bridge force's
fundamental while it rings after the bow lifts). Writes ``config/strings/violin/tuning.json``
(``violin.TUNE_BY_BOW`` reads it); rerun after any change to the strings, the body or the bow,
then re-freeze the violin (``spec --freeze``, ``player_spec --freeze``).

    OPENBLAS_NUM_THREADS=1 uv run python scripts/strings/violin_tuning.py [--rounds 2] [--verify]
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
    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en
    from tutti.strings.violin import player
    from tutti.strings.violin import violin as vn
    from tutti.woodwind.air import Event

    # the factors over the nominal tensions (the grids, the stop's correction and the player read
    # ``tensions_n`` at call time); pool workers keep module state, so set it whole each job
    vn.TUNE_BY_BOW = False
    vn.tensions_n = lambda: [t * k for t, k in zip(vn.nominal_tensions_n(), factors, strict=True)]
    fs = en.FS_SIM
    midi = player.OPEN_MIDI[s]
    f0 = vn.OPEN_HZ[s]
    ev = [Event(0.05, midi, True, VEL), Event(1.5, midi, False)]
    # the Python player (its plan names the string; the Rust one reads the frozen tensions)
    ctl, plan = player.perform(
        ev,
        3.0,
        (vn.LENGTH_M,) * 4,
        seed=1,
        natural=False,
        vibrato=False,
        tensions_n=tuple(vn.tensions_n()),
        pad_k_n_m=vn.PLUCK.k_n_m,
    )
    assert plan.notes[0][2].string == s and plan.notes[0][2].finger == 0
    out = vn.simulate(ctl)  # the live module in Rust (``spec.play`` builds it as it stands)
    seg = slice(int(0.5 * fs), int(1.4 * fs))
    vb = float(np.median(np.abs(ctl.bow_v_m_s[seg])))
    st = ce.slip_starts(out["slip"][seg, s] * np.sign(ctl.bow_v_m_s[seg]), vb)
    # the period over the whole run (whole-sample intervals step by cents on the E)
    bowed = fs * (st.size - 1) / float(st[-1] - st[0])
    # the free string: its spectral peak within a semitone of f0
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
    from tutti.strings.violin import violin as vn

    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=ROUNDS)
    ap.add_argument(
        "--verify",
        action="store_true",
        help="re-measure the stored tensions only (tension_factor kept), rewrite the cents",
    )
    a = ap.parse_args()
    if a.verify:
        d = json.loads(vn.TUNING_JSON.read_text(encoding="utf-8"))
        with ProcessPoolExecutor(4) as ex:
            res = list(ex.map(bowed_and_free, [(s, tuple(d["tension_factor"])) for s in range(4)]))
        d["bowed_cents"] = [round(b, 2) for b, _ in res]
        d["free_cents"] = [round(f, 2) for _, f in res]
        d["verified"] = "the stored tension_factor re-measured (--verify)"
        print(d["bowed_cents"], d["free_cents"])
        vn.TUNING_JSON.write_text(json.dumps(d, indent=1), encoding="utf-8", newline="\n")
        return
    factors = [1.0] * 4
    log = []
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
            print(log[-1], flush=True)
            if r == a.rounds:
                break
            factors = [k * 2 ** (-2 * b / 1200) for k, (b, _) in zip(factors, res, strict=True)]
    final = log[-1]
    vn.TUNING_JSON.write_text(
        json.dumps(
            {
                "source": "design: tuned by the bow (scripts/strings/violin_tuning.py): each open "
                "string bowed at mf (vel 0.5, seed 1, no wander or vibrato) until its Helmholtz "
                "period is at pitch, as a violinist tunes",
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
