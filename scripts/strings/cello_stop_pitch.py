"""The stopped notes' bowed pitch (docs/strings/CELLO_PLAN.md "The ring"): each string's notes 2, 5,
7, 12 and 16 semitones up, bowed at mf without vibrato or the hand's scatter (``natural=False``),
the Helmholtz pitch read from the slips over 0.5-1.1 s against equal temperament on the open
string's own pitch, and the share of periods with one slip.

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_stop_pitch.py
        [--finger k_n_m=... r_n_s_m=...] [--const] [--tag NAME]

``--const``: the stop's correction T / k at every pitch (session 8's), not the pitch's own.
-> reports/strings/cello/ring/stop_pitch_<tag>.json
"""

from __future__ import annotations

import argparse
import json
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "strings" / "cello" / "ring"
OFFSETS = (2, 5, 7, 12, 16)


def one(job: tuple) -> dict:
    s, off, finger, const = job
    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    if finger:
        ce.set_finger(**finger)
    if const:
        ce.VIOLIN_PROFILE["stop_correction_m"] = lambda: tuple(
            t / ce.FINGER.k_n_m for t in ce.tensions_n()
        )
    midi = ce.OPEN_MIDI[s] + off
    ev = [Event(0.05, midi, True, 0.5), Event(1.2, midi, False)]
    ctl = ce.perform(ev, 1.3, seed=1, natural=False, vibrato=False, only_string=s)
    out = ce.simulate(ctl)
    fs = en.FS_SIM
    seg = slice(int(0.5 * fs), int(1.1 * fs))
    vb = float(np.median(np.abs(ctl.bow_v_m_s[seg])))
    st = ce.slip_starts(out["slip"][seg, s] * np.sign(ctl.bow_v_m_s[seg]), vb)
    f_et = ce.OPEN_HZ[s] * 2 ** (off / 12)
    if st.size < 3:
        return {"string": s, "offset": off, "cents": None, "helmholtz": 0.0}
    iv = np.diff(st) / (fs / f_et)
    f = fs * (st.size - 1) / float(st[-1] - st[0])
    return {
        "string": s,
        "offset": off,
        "cents": round(1200 * math.log2(f / f_et), 2),
        "helmholtz": round(float(np.mean(np.abs(iv - 1) < 0.1)), 3),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--finger", nargs="*", default=[])
    ap.add_argument("--const", action="store_true")
    ap.add_argument("--tag", default="defaults")
    ap.add_argument("--workers", type=int, default=12)
    a = ap.parse_args()
    finger = {k: float(v) for k, v in (kv.split("=") for kv in a.finger)}
    jobs = [(s, o, finger, a.const) for s in range(4) for o in OFFSETS]
    with ProcessPoolExecutor(a.workers) as ex:
        rows = list(ex.map(one, jobs))
    c = [r["cents"] for r in rows if r["cents"] is not None]
    summary = {
        "median_cents": round(float(np.median(c)), 2),
        "rms_cents": round(float(np.sqrt(np.mean(np.square(c)))), 2),
        "helmholtz_mean": round(float(np.mean([r["helmholtz"] for r in rows])), 3),
    }
    print(a.tag, summary)
    for s in range(4):
        print(
            "  string",
            s,
            [(r["offset"], r["cents"], r["helmholtz"]) for r in rows if r["string"] == s],
        )
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"stop_pitch_{a.tag}.json").write_text(
        json.dumps({"finger": finger, "const": a.const, "summary": summary, "rows": rows}, indent=1)
        + "\n",
        encoding="utf-8",
        newline="\n",
    )


if __name__ == "__main__":
    main()
