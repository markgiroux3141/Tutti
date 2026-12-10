"""Do the real bassist's notes show missing harmonics at a bow node? (docs/fable/BASS_TONE_FABLE.md,
question 1.) Each of his single notes (``fable_bass_bodymap.py``'s table) with his body's curve and the
note's own level and tilt removed leaves a residual per harmonic. A bow at 1 / n of the string would
leave harmonics n, 2n, 3n ... low in it. Per note: the deepest such comb over n = 4..12 (the mean of
the multiples of n minus the mean of the rest, harmonics to 30), against the same statistic on the
note's residual shuffled over the harmonics (the null: no order in the harmonic number).

``control``: the statistic on the model's own notes bowed off the nodes, under both friction laws.

    OPENBLAS_NUM_THREADS=1 .venv/Scripts/python.exe scripts/strings/fable_bass_comb.py [control]
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "strings"))


def deepest(res: np.ndarray, hs: np.ndarray) -> tuple[float, int]:
    best, bn = 0.0, 0
    for n in range(4, 13):
        m = hs % n == 0
        if m.sum() < 2:
            continue
        d = res[m].mean() - res[~m].mean()
        if d < best:
            best, bn = d, n
    return best, bn


def main() -> None:
    import fable_bass_bodymap as bm
    import fable_bass_split as fs

    forces = fs.model_forces()
    rows, names = bm.table(bm.notes(), forces)
    nn = len(names)
    e = bm.edges(24)
    bb, fc, _ = bm.solve(rows, nn, 24)
    note = rows[:, 0].astype(int)
    b = np.clip(np.searchsorted(e, rows[:, 2]) - 1, 0, fc.size - 1)
    lf = np.log2(rows[:, 2] / 500.0)
    g = np.random.default_rng(20261209)
    real, null, ns, by_dyn = [], [], [], {}
    for k in range(nn):
        s = (note == k) & (rows[:, 1] <= 30)
        if s.sum() < 20:
            continue
        r = rows[s, 3] - bb[b[s]]
        r = r - np.polyval(np.polyfit(lf[s], r, 1), lf[s])
        hs = rows[s, 1].astype(int)
        d, n = deepest(r, hs)
        real.append(d)
        ns.append(n)
        by_dyn.setdefault(names[k].split("_")[3], []).append(d)
        null.append([deepest(g.permutation(r), hs)[0] for _ in range(40)])
    real, null = np.array(real), np.array(null)
    p95 = np.percentile(null, 5)
    print(f"{real.size} notes with 20 or more clear harmonics to h30")
    print(
        f"deepest comb, median: his notes {np.median(real):+.1f} dB; shuffled {np.median(null):+.1f} dB"
    )
    print(f"notes deeper than the shuffled 5th percentile ({p95:+.1f} dB): {np.mean(real < p95) * 100:.0f} %"
          " (5 % expected with no comb)")  # fmt: skip
    print(f"notes with a comb deeper than -8 dB: {np.mean(real < -8) * 100:.0f} % (shuffled"
          f" {np.mean(null < -8) * 100:.0f} %); deeper than -12 dB: {np.mean(real < -12) * 100:.1f} %"
          f" (shuffled {np.mean(null < -12) * 100:.1f} %)")  # fmt: skip
    print(
        "the n of the deepest comb, counts:",
        dict(zip(*np.unique(ns, return_counts=True), strict=True)),
    )
    for dyn, v in sorted(by_dyn.items()):
        print(f"  {dyn:18} {len(v):3} notes, median {np.median(v):+.1f} dB")


def control() -> None:
    """The same statistic on the model's own bridge force, E2 bowed at twelve places from 0.085 to
    0.178 of the string (none on a node), the 18 mm ribbon, no grain, under the friction curve and
    under the thermal law: would a comb show at a bow place taken at random?"""
    from concurrent.futures import ProcessPoolExecutor

    import fable_bass_node as fnode

    betas = np.linspace(0.085, 0.178, 12)
    jobs = [{"name": f"{bow} {b:.4f}", "bow": bow, "ribbon_m": 0.018, "bow_frac": float(b), "force": 0.8 * (0.104 / b)}
            for bow in ("ribbon", "full") for b in betas]  # fmt: skip
    with ProcessPoolExecutor(12) as ex:
        rows = list(ex.map(fnode.run, jobs))
    g = np.random.default_rng(1)
    for bow, label in (("ribbon", "friction curve"), ("full", "thermal law")):
        real, null = [], []
        for r in rows:
            if r["job"]["bow"] != bow or r["motion"] != "helmholtz":
                continue
            h = np.array(r["h_db"])
            hs = np.arange(1, 25)
            res = h - np.polyval(np.polyfit(np.log2(hs), h, 1), np.log2(hs))
            d, n = deepest(res, hs)
            real.append((r["job"]["bow_frac"], d, n))
            null += [deepest(g.permutation(res), hs)[0] for _ in range(40)]
        print(f"{label}: {len(real)} of 12 notes Helmholtz; deepest comb per note (beta: dB at n):",
              " ".join(f"{b:.3f}:{d:+.0f}@{n}" for b, d, n in real))  # fmt: skip
        if real:
            print(f"   median {np.median([d for _, d, _ in real]):+.1f} dB; shuffled {np.median(null):+.1f} dB,"
                  f" 5th percentile {np.percentile(null, 5):+.1f} dB")  # fmt: skip


if __name__ == "__main__":
    control() if sys.argv[1:] == ["control"] else main()
