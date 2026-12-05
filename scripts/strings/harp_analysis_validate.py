"""The harp analyser checked on synthetic notes with known values, dry and through synthetic rooms
(docs/strings/HARP_REFERENCE_ANALYSIS_HANDOFF.md step 0). Writes
reports/strings/harp/reference/validation.json: per case and feature, the error.

    python scripts/strings/harp_analysis_validate.py     (~1 min)
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")

import json  # noqa: E402
import math  # noqa: E402

import numpy as np  # noqa: E402

from tutti.core.common import REPO  # noqa: E402
from tutti.strings.harp import analysis as an  # noqa: E402

OUT = REPO / "reports" / "strings" / "harp" / "reference"
FS = 48_000.0

# (name, f1, B, partials, sigma law); levels follow a pluck at beta, decays a loss law
CASES = [
    ("B0 wound", 30.9, 4e-4, 30, 0.33),
    ("B1 wound", 61.7, 2e-4, 30, 0.35),
    ("E3 gut", 164.8, 3e-5, 25, 0.385),
    ("A3 gut", 220.0, 3e-5, 20, 0.385),
    ("E5 nylon", 659.3, 1e-5, 12, 0.35),
    ("B5 nylon", 987.8, 1e-5, 10, 0.33),
    ("B6 nylon", 1975.5, 1e-5, 6, 0.33),
]


def make(f1, b, n_max, beta, seed):
    parts = []
    for n in range(1, n_max + 1):
        fn = n * f1 * math.sqrt(1 + b * n * n)
        if fn > 15_000:
            break
        lvl = 20 * math.log10(max(abs(math.sin(n * math.pi * beta)), 1e-3) / n) - 0.002 * fn / 10
        sigma = 0.15 + 0.6 * (fn / 1000) ** 0.7 + 0.2 * math.sqrt(f1 / 100)
        kw = {}
        if n == 1:
            kw = dict(beat_df_hz=1.3, beat_ratio=0.4)
        if n == 2:
            kw = dict(sigma2=sigma / 4, mix2=0.2)
        parts.append(an.SynthPartial(n, lvl, sigma, **kw))
    return parts


def run(name, f1, b, n_max, beta, t60):
    parts = make(f1, b, n_max, beta, 0)
    x = an.synth_note(f1, b, parts, FS, seconds=6.0, glide_cents=8.0, noise_db=-110)
    if t60:
        x = an.convolve(x, an.synth_room(t60, FS, seed=1))
    note = an.analyse(x, FS, f1 * 1.01)
    got = note.by_n()
    rows = []
    for p in parts:
        q = got.get(p.n)
        if q is None:
            rows.append({"n": p.n, "found": False})
            continue
        fn = p.n * f1 * math.sqrt(1 + b * p.n * p.n)
        sig_true = p.sigma if p.sigma2 is None else None
        rows.append(
            {
                "n": p.n,
                "found": True,
                "f_err_cents": 1200 * math.log2(q.f_hz / fn),
                "onset_err_db": q.onset_db - p.level_db,
                "level0_err_db": None if q.level0_db is None else q.level0_db - p.level_db,
                "sigma_rel_err": None
                if (q.sigma is None or sig_true is None)
                else q.sigma / sig_true - 1,
                "double": q.double,
                "sigma_early_rel": None if (q.sigma_early is None) else q.sigma_early / p.sigma - 1,
                "beat_hz": q.beat_hz,
                "beat_db": q.beat_db,
                "glide_cents": q.glide_cents,
                "fall_db": q.fall_db,
            }
        )
    return {
        "case": name,
        "t60": t60,
        "f1_err_cents": 1200 * math.log2(note.f1_hz / f1),
        "b_rel_err": note.b / b - 1,
        "beta": note.beta,
        "beta_true": beta,
        "found": f"{len(note.partials)}/{len(parts)}",
        "partials": rows,
    }


def summary(r):
    ok = [p for p in r["partials"] if p["found"]]
    on = np.array([p["onset_err_db"] for p in ok])
    l0 = np.array([p["level0_err_db"] for p in ok if p["level0_err_db"] is not None and p["n"] > 2])
    sg = np.array([p["sigma_rel_err"] for p in ok if p["sigma_rel_err"] is not None])
    p1 = r["partials"][0]
    p2 = r["partials"][1]
    gl = [p["glide_cents"] for p in ok[:3] if p["glide_cents"] is not None]
    return (
        f"{r['case']:9s} T60={r['t60'] or 0:.1f} found {r['found']:6s} "
        f"f1 {r['f1_err_cents']:+.2f}c "
        f"B {r['b_rel_err']:+.2f} beta {r['beta']} | onset err med {np.median(on):+.2f} "
        f"p90|{np.percentile(np.abs(on), 90):.2f}| l0 {np.median(l0):+.2f} "
        f"p90|{np.percentile(np.abs(l0), 90):.2f}| dB | sigma rel med {np.median(sg):+.3f} "
        f"p90|{np.percentile(np.abs(sg), 90):.3f}| | beat1 {p1.get('beat_hz')} {p1.get('beat_db')} "
        f"| dbl2 {p2.get('double')} early {p2.get('sigma_early_rel')} | glide {gl}"
    )


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    res = []
    for case in CASES:
        for t60 in (None, 0.3, 0.6, 1.0):
            r = run(*case, t60)
            print(summary(r), flush=True)
            res.append(r)
    (OUT / "validation.json").write_text(
        json.dumps(res, indent=1, default=float), encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()
