"""Is the cello's balance error in the string or after it? (docs/strings/CELLO_PLAN.md "The body
and its radiation, session 7".)

The "free curve" (fable_cello_source.free_fit): Iowa's note over the model's radiated note, in
third octaves, fitted as one gain per band for all notes plus a level per note: the best any
frequency-only correction (body, radiation, microphone) can do. Fitted here separately on

- the tone set's held notes at pp, mf and ff (``cello_tone.render``'s cache: the bridge force of
  each note through the radiation in force), the same notes, bowed with different forces and speeds;
- pizzicato (Iowa's plucks against the model's, the same notes, the first 0.6 s from the onset):
  no bow at all, a different source on the string.

If the curves agree, the error is in what follows the string (the body's admittance, the
radiation, the microphone): a physical fix there is right. If the plucked curve differs, part of
it is the source.

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_split.py \
        [--workers 12] [--png]

-> reports/strings/cello/split/split.json (and .png)
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "reports" / "strings" / "cello" / "split"
FS_IOWA = 44100.0
PIZZ_WIN_S = (0.005, 0.6)


def _curve(d: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """(the free curve re its 200 Hz-8 kHz mean, per-note residual rms, per-note median before)."""
    import cello_tone as ct
    import fable_cello_source as so

    fc = ct.BANDS_HZ
    band = (fc >= 200) & (fc < 8000)
    r, _g, res = so.free_fit(d)
    before = d - np.nanmean(d, axis=1, keepdims=True)
    pn0 = np.array([np.sqrt(np.nanmean(before[i, band] ** 2)) for i in range(d.shape[0])])
    pn = np.array([np.sqrt(np.nanmean(res[i, band] ** 2)) for i in range(d.shape[0])])
    return r - np.nanmean(r[band]), pn, float(np.median(pn0))


def arco(workers: int) -> dict:
    import cello_tone as ct
    import fable_cello_source as so

    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import cello_reference as cr
    from tutti.strings.violin import engine as en

    have = ct.render(workers)
    f = np.fft.rfftfreq(ct.NPER, 1 / en.FS_SIM)
    modes, basis = ct.radiativity_basis(f)
    rad2 = np.abs(ct.areas(modes, ce.RADIATION) @ basis) ** 2
    fc = ct.BANDS_HZ
    out = {}
    for dyn in ("pp", "mf", "ff"):
        held = cr.held_notes(dyn)
        keys = sorted(k for k in held if f"{dyn}:{k[0]}:{k[1]}" in have)
        d = np.full((len(keys), fc.size), np.nan)
        for i, (s, m) in enumerate(keys):
            f0 = 440 * 2 ** ((m - 69) / 12)
            heard = ct._bands(f, np.asarray(have[f"{dyn}:{s}:{m}"]["bridge_psd"]) * rad2)
            x = held[(s, m)]
            fi, pi = signal.welch(x - x.mean(), FS_IOWA, nperseg=min(1 << 13, x.size))
            real = ct._bands(fi, pi)
            ok = so._valid(fc, f0) & (real > 0) & (heard > 0)
            d[i, ok] = 10 * np.log10(real[ok] / heard[ok])
        out[dyn] = d
    return out


def _pluck(args: tuple[int, int]) -> tuple[tuple[int, int], np.ndarray]:
    s, midi = args
    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    t0, hold = 0.3, 1.2
    ev = [Event(t0, midi, True, 0.5), Event(t0 + hold, midi, False)]
    ctl = ce.perform(ev, t0 + hold + 0.2, seed=1, only_string=s, pizz=[(0.0, t0 + hold + 1.0)])
    out = ce.simulate(ctl)
    fs = en.FS_SIM
    rel = out["pluck_release"]
    i0 = int(rel[0, 0]) if len(rel) else int(t0 * fs)
    y = out["radiated"][i0 + int(PIZZ_WIN_S[0] * fs) : i0 + int(PIZZ_WIN_S[1] * fs)]
    return (s, midi), ce.to_wav(y, int(FS_IOWA))


def _onset(x: np.ndarray) -> int:
    """The pluck's attack: the first sample over a tenth of the 2 ms envelope's peak."""
    w = int(0.002 * FS_IOWA)
    env = np.convolve(x**2, np.ones(w) / w, mode="same")
    return int(np.argmax(env > 0.1 * env.max()))


def pizz(workers: int) -> tuple[np.ndarray, list]:
    import cello_tone as ct
    import fable_cello_source as so

    from tutti.strings.violin import cello_reference as cr

    real = cr.pizz_notes("mf")
    keys = sorted(real)
    with ProcessPoolExecutor(workers) as ex:
        model = dict(ex.map(_pluck, keys))
    fc = ct.BANDS_HZ
    d = np.full((len(keys), fc.size), np.nan)
    for i, (s, m) in enumerate(keys):
        f0 = 440 * 2 ** ((m - 69) / 12)
        x = real[(s, m)]
        a = _onset(x)
        xr = x[a + int(PIZZ_WIN_S[0] * FS_IOWA) : a + int(PIZZ_WIN_S[1] * FS_IOWA)]
        y = model[(s, m)]
        n = min(xr.size, y.size)
        if n < int(0.3 * FS_IOWA):
            continue
        fr, pr = signal.welch(xr[:n] - xr[:n].mean(), FS_IOWA, nperseg=1 << 13)
        fm, pm = signal.welch(y[:n], FS_IOWA, nperseg=1 << 13)
        br, bm = ct._bands(fr, pr), ct._bands(fm, pm)
        ok = so._valid(fc, f0) & (br > 0) & (bm > 0)
        d[i, ok] = 10 * np.log10(br[ok] / bm[ok])
    return d, keys


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=int(os.environ.get("CELLO_WORKERS", "12")))
    ap.add_argument("--png", action="store_true")
    a = ap.parse_args()
    import cello_tone as ct

    fc = ct.BANDS_HZ
    sel = (fc > 90) & (fc < 9000)
    curves, res = {}, {}
    for dyn, d in arco(a.workers).items():
        r, pn, before = _curve(d)
        curves[dyn] = r
        res[dyn] = {"notes": d.shape[0], "per_note_before_db": round(before, 2),
                    "per_note_after_db": round(float(np.median(pn)), 2)}  # fmt: skip
    d, keys = pizz(a.workers)
    r, pn, before = _curve(d)
    curves["pizz"] = r
    res["pizz"] = {"notes": len(keys), "per_note_before_db": round(before, 2),
                   "per_note_after_db": round(float(np.median(pn)), 2)}  # fmt: skip
    # how far each curve is from mf's, and how much mf's curve does for each set
    band = (fc >= 200) & (fc < 8000)
    for k, r in curves.items():
        dd = (r - curves["mf"])[band]
        res[k]["rms_from_mf_curve_db"] = round(float(np.sqrt(np.nanmean(dd**2))), 2)
    res["curves_db"] = {
        str(int(round(c))): {k: round(float(v[j]), 1) for k, v in curves.items()}
        for j, c in enumerate(fc)
        if sel[j]
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "split.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8",
                                    newline="\n")  # fmt: skip
    print(json.dumps({k: v for k, v in res.items() if k != "curves_db"}, indent=1))
    for c, row in res["curves_db"].items():
        print(f"{c:>6s}", "  ".join(f"{k} {v:+6.1f}" for k, v in row.items()))
    if a.png:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(8, 4.2))
        for k, r in curves.items():
            ax.semilogx(fc[sel], r[sel], marker="o", label=k)
        ax.axhline(0, color="k", lw=0.6)
        ax.set_xlabel("Hz (third octaves)")
        ax.set_ylabel("dB: Iowa over the model (free curve)")
        ax.set_title("The free curve by dynamic and for pizzicato")
        ax.legend()
        fig.tight_layout()
        fig.savefig(OUT / "split.png", dpi=110)


if __name__ == "__main__":
    main()
