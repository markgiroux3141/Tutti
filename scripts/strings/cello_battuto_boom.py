"""Col legno battuto, the body's boom by hand (docs/strings/CELLO_PLAN.md "Col legno"): a listening
test before any engine change. His battuto has the body's air mode (~95 Hz) as loud as the note's
strongest harmonic over the first 150 ms (median 0 dB, 9 notes; his ordinary notes -47 dB); ours
-20 to -32 dB. The suspect: his stick strikes toward the top (the string's vertical polarization,
which pushes the bridge into the body), ours sideways (the one polarization the string has).

The hand of God: our take as it is, plus A0 (ZWS16's 97 Hz, the body's Q 18: ``cello`` A0) driven
by our own strike's force (``strike_n``), its pressure the mode's acceleration. One gain for the
whole take, set so the boom's median over the five notes (85-112 Hz re the strongest of h1-h7, 0-150
ms) is his median over the same five; a ladder at -6 / +6 dB. Not physics: an ear test of whether
the boom is what makes a stick sound like a stick.

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe
        scripts/strings/cello_battuto_boom.py [--fresh]

-> reports/strings/cello/articulations/col_legno/boom/ (-20 LUFS, seed 7)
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
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "reports" / "strings" / "cello" / "articulations" / "col_legno" / "boom"
A0_HZ, A0_Q = 97.0, 18.0  # cello.py's A0 (ZWS16 ~97 Hz; Q McLennan's 18)
FS = 48_000


def _render(name: str) -> tuple[str, np.ndarray, np.ndarray, list]:
    import cello_col_legno_listen as cl

    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    if name == "battuto_ostinato":
        step = 60 / 132 / 2
        ev = []
        for k, m in enumerate(cl.OSTINATO):
            ev += [Event(0.2 + k * step, m, True, 0.5), Event(0.2 + (k + 0.9) * step, m, False)]
        dur = 0.2 + len(cl.OSTINATO) * step + 1.0
    else:
        ev = []
        for k, m in enumerate(cl.NOTES):
            ev += [
                Event(0.2 + k * cl.GAP_S, m, True, 0.5),
                Event(0.2 + (k + 0.95) * cl.GAP_S, m, False),
            ]
        dur = 0.2 + len(cl.NOTES) * cl.GAP_S + 0.6
    ctl = ce.perform(ev, dur, seed=7, battuto=[(0.0, dur + 1.0)])
    out = ce.simulate(ctl)
    hits = [i / en.FS_SIM for i, *_ in ctl.strikes]
    return name, np.asarray(out["radiated"], float), np.asarray(out["strike_n"], float), hits


def boom(force: np.ndarray, fs_sim: float) -> np.ndarray:
    """A0's pressure (its acceleration, s^2 / (s^2 + w s / Q + w^2)) driven by the force."""
    w = 2 * np.pi * A0_HZ
    b, a = signal.bilinear([1.0, 0.0, 0.0], [1.0, w / A0_Q, w * w], fs_sim)
    return signal.lfilter(b, a, force)


def boom_db(x: np.ndarray, t_s: float, f0: float) -> float:
    a = int(t_s * FS)
    y = x[a : a + int(0.15 * FS)]
    p = np.abs(np.fft.rfft(y * np.hanning(y.size), 1 << 15)) ** 2
    f = np.fft.rfftfreq(1 << 15, 1 / FS)
    hk = max(p[np.abs(f - k * f0) < 0.1 * f0].max() for k in range(1, 8))
    return float(10 * np.log10(p[(f > 85) & (f < 112)].max() / hk))


def his_boom() -> list[float]:
    import cello_col_legno_listen as cl
    import cello_col_legno_ref as ref

    from tutti.strings.violin import philharmonia as ph

    by = {s.midi: s for s in ph.samples("arco-col-legno-battuto", "mezzo-forte", "cello")}
    out = []
    for m in cl.NOTES:
        x, fs = ph.load(by[m])
        x = np.asarray(x, float)
        x = x.mean(1) if x.ndim > 1 else x
        if int(fs) != FS:
            x = signal.resample_poly(x, FS, int(fs))
        out.append(boom_db(x, ref.onset(x, FS) / FS, 440 * 2 ** ((m - 69) / 12)))
    return out


def main() -> None:
    import cello_col_legno_listen as cl
    import fable_cello_listen as li

    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en

    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", action="store_true", help="re-render (else the cached takes)")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    cache = OUT / "takes.npz"
    names = ("battuto_notes", "battuto_ostinato")
    if a.fresh or not cache.exists():
        with ProcessPoolExecutor(2) as ex:
            got = {n: (r, f, h) for n, r, f, h in ex.map(_render, names)}
        np.savez(
            cache,
            **{f"{n}_{k}": np.asarray(v[i]) for n, v in got.items() for i, k in enumerate("rfh")},
        )
    z = np.load(cache)
    takes = {n: (z[f"{n}_r"], z[f"{n}_f"], list(z[f"{n}_h"])) for n in names}

    his = his_boom()
    r, f, hits = takes["battuto_notes"]
    dry, wet = ce.to_wav(r), ce.to_wav(boom(f, en.FS_SIM))
    f0s = [440 * 2 ** ((m - 69) / 12) for m in cl.NOTES]

    def ours(g: float) -> list[float]:
        return [boom_db(dry + g * wet, t, f0) for t, f0 in zip(hits, f0s, strict=True)]

    target = float(np.median(his))
    lo, hi = 1e-6, 1e6  # bisect the gain on a log scale: the median boom rises with it
    for _ in range(80):
        g = np.sqrt(lo * hi)
        lo, hi = (g, hi) if np.median(ours(g)) < target else (lo, g)
    g = float(np.sqrt(lo * hi))
    res = {
        "his_db": [round(v, 1) for v in his],
        "his_median_db": round(target, 1),
        "ours_plain_db": [round(v, 1) for v in ours(0.0)],
        "ours_boom_db": [round(v, 1) for v in ours(g)],
        "gain": g,
        "notes": list(cl.NOTES),
    }
    print(json.dumps(res, indent=1))
    (OUT / "boom.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n")

    li.OUT = OUT
    for n in names:
        r, f, _ = takes[n]
        dry, wet = ce.to_wav(r), ce.to_wav(boom(f, en.FS_SIM))
        li.write(f"{n}_A_plain", dry)
        li.write(f"{n}_B_boom", dry + g * wet)
        if n == "battuto_notes":
            li.write(f"{n}_C_boom_minus6dB", dry + g / 2 * wet)
            li.write(f"{n}_D_boom_plus6dB", dry + g * 2 * wet)
    li.write("real_battuto_notes", cl.real_notes())


if __name__ == "__main__":
    main()
