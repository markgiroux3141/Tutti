"""The bowed bridge force's harmonic richness against Wofford's measured piezos (docs/strings/CELLO_PLAN.md
"The body and its radiation, session 7").

Wofford 2018 (thesis, Sec. 8.5, Eq. 8.1, Table 8.11): the bridge piezos under a professional cellist's
E-flat2 (string IV) and E-flat4 (string I), Cello A, four repetitions: the harmonic spectral centroid
mu over 20 harmonics (amplitude-weighted, in harmonics), the spread sigma, the tristimulus T_low (h1),
T_mid (h2-5), T_high (h6-20). An ideal sawtooth: mu 5.56, T 0.28 / 0.36 / 0.37.

Held notes (the steady player, no vibrato, 2.3 s), each note's bridge force over 0.8-1.9 s, the same
descriptors; also the tone set's notes at pp / mf / f.

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_richness.py \
        [--workers 12] [--redo]
"""

from __future__ import annotations

import argparse
import json
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "strings" / "cello" / "body" / "richness.json"
# (string, midi): Wofford's two notes first, then the corner probe's
NOTES = ((0, 39), (3, 63), (0, 36), (0, 45), (1, 43), (1, 50), (2, 50), (2, 57), (3, 57), (3, 64))
VELS = (0.2, 0.5, 0.8)
# Wofford 2018 Table 8.11: (mu, sigma, T_low, T_mid, T_high) per repetition
WOFFORD = {
    39: [(2.83, 2.99, 0.44, 0.45, 0.11), (2.97, 3.21, 0.45, 0.42, 0.13),
         (3.40, 3.62, 0.40, 0.42, 0.18), (3.09, 3.29, 0.42, 0.44, 0.14)],
    63: [(2.42, 2.56, 0.52, 0.39, 0.09), (2.37, 2.61, 0.55, 0.37, 0.08),
         (2.69, 3.07, 0.52, 0.38, 0.11), (3.05, 3.31, 0.46, 0.40, 0.14)],
}  # fmt: skip


def descriptors(w: np.ndarray) -> tuple[float, ...]:
    """Wofford's Eq. 8.1 on harmonic amplitudes w[0..19]."""
    n = np.arange(1, 21)
    s = w.sum()
    mu = float((n * w).sum() / s)
    sig = float(np.sqrt(((n - mu) ** 2 * w).sum() / s))
    return mu, sig, float(w[0] / s), float(w[1:5].sum() / s), float(w[5:].sum() / s)


def _one(job: tuple[int, int, float]) -> dict:
    s, midi, vel = job
    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    fs = en.FS_SIM
    ev = [Event(0.05, midi, True, vel), Event(2.0, midi, False)]
    ctl, _ = ce.perform_plan(ev, 2.3, seed=1, natural=False, vibrato=False, only_string=s)
    out = ce.simulate(ctl)
    a, b = int(0.8 * fs), int(1.9 * fs)
    f, p = signal.welch(out["bridge_n"][a:b], fs, nperseg=1 << 15)
    f0 = 440 * 2 ** ((midi - 69) / 12)
    df = f[1] - f[0]
    w = max(int(0.03 * f0 / df), 2)
    h = np.array([p[max(int(round(k * f0 / df)) - w, 0) : int(round(k * f0 / df)) + w + 1].sum()
                  for k in range(1, 21)])  # fmt: skip
    vb = float(np.median(np.abs(ctl.bow_v_m_s[a:b])))
    dv = out["slip"][a:b, s] * np.sign(ctl.bow_v_m_s[a:b])
    return {"s": s, "midi": midi, "vel": vel, "d": [round(x, 3) for x in descriptors(np.sqrt(h))],
            "force_n": round(float(np.median(ctl.bow_force_n[a:b, s])), 3), "v_m_s": round(vb, 3),
            "bow_x_mm": round(1e3 * float(np.median(ctl.bow_x_m[a:b])), 1),
            "motion": ce.classify_motion(dv, f0, vb, fs)}  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=int(os.environ.get("CELLO_WORKERS", "12")))
    ap.add_argument("--redo", action="store_true")
    a = ap.parse_args()
    have = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() and not a.redo else {}
    jobs = [(s, m, v) for s, m in NOTES for v in VELS if f"{s}:{m}:{v}" not in have]
    if jobs:
        with ProcessPoolExecutor(a.workers) as ex:
            for r in ex.map(_one, jobs):
                have[f"{r['s']}:{r['midi']}:{r['vel']}"] = r
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(have, indent=1), encoding="utf-8", newline="\n")
    saw = descriptors(1 / np.arange(1, 21))
    print("            mu    sigma  T_low  T_mid  T_high")
    print("sawtooth  ", " ".join(f"{x:6.2f}" for x in saw))
    for m, reps in WOFFORD.items():
        lo, hi = np.min(reps, axis=0), np.max(reps, axis=0)
        print(f"Wofford {m}", " ".join(f"{x:.2f}-{y:.2f}" for x, y in zip(lo, hi, strict=True)))
    for s, m in NOTES:
        for v in VELS:
            r = have[f"{s}:{m}:{v}"]
            print(f"{'CGDA'[s]}{m} v{v}", " ".join(f"{x:6.2f}" for x in r["d"]),
                  f"| {r['force_n']} N {r['v_m_s']} m/s {r['bow_x_mm']} mm {r['motion']}")  # fmt: skip


if __name__ == "__main__":
    main()
