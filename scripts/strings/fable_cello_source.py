"""Is the misfit to Iowa the body's or the string's? (docs/fable/CELLO_TONE_FABLE.md "The source,
not the radiation".) No renders: the mf tone set's cached bridge forces (fable_cello_probe's
``<variant>_tone.json``, 53 notes) against Iowa's same notes.

1. The free radiativity. Each note's Iowa spectrum over the model's bridge-force spectrum, in
   third octaves, is the radiativity that note asks for. One curve r[band] for all notes plus a
   level g[note] per note is fitted by least squares: the best that ANY radiation law, body
   level or microphone colour could do, since those are functions of frequency alone. What is
   left is the string's and the bow's: its rms, and its mean by string and octave.
2. The force against a sawtooth. Helmholtz motion with a perfectly sharp corner gives a bridge
   force of harmonics ~ 1 / n. Each note's harmonic powers x n^2, in octave bands, relative to
   harmonics 2-6: how far the model's corner is rounded.

    export PYTHONPATH=.
    .venv/Scripts/python.exe scripts/strings/fable_cello_source.py [--variants v0 v2] [--png]

-> stdout; reports/strings/cello/fable/free_radiativity.png with --png
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
CACHE = ROOT / "cache" / "strings" / "cello" / "fable"
OCT = ((200, 500), (500, 1000), (1000, 2000), (2000, 4000), (4000, 8000))


def _valid(fc: np.ndarray, f0: float) -> np.ndarray:
    """Third-octave bands that hold a harmonic of ``f0`` away from their edges, 60 Hz-9 kHz."""
    lo, hi = fc / 2 ** (1 / 6), fc * 2 ** (1 / 6)
    n = np.arange(1, int(12_000 / f0) + 1) * f0
    inside = np.array(
        [np.any((n > a * 1.03) & (n < b / 1.03)) for a, b in zip(lo, hi, strict=True)]
    )
    return inside & (fc > 60) & (fc < 9000)


def free_fit(d: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """d[note, band] (nan where invalid) = r[band] + g[note] + residual, least squares."""
    ok = np.isfinite(d)
    r, g = np.zeros(d.shape[1]), np.zeros(d.shape[0])
    for _ in range(200):
        g = np.array([np.mean((d[i] - r)[ok[i]]) for i in range(d.shape[0])])
        r = np.array(
            [np.mean((d[:, j] - g)[ok[:, j]]) if ok[:, j].any() else 0.0 for j in range(d.shape[1])]
        )
    res = d - r[None, :] - g[:, None]
    return r, g, res


def study(name: str) -> dict:
    import cello_tone as ct
    import fable_cello_probe as pr

    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import cello_reference as cr
    from tutti.strings.violin import engine as en

    pr.apply(name)  # the variant's body and its refitted law (one variant per process)
    have = json.loads((CACHE / f"{name}_tone.json").read_text(encoding="utf-8"))
    held = cr.held_notes("mf")
    f = np.fft.rfftfreq(ct.NPER, 1 / en.FS_SIM)
    modes, basis = ct.radiativity_basis(f)
    rad2 = np.abs(ct.areas(modes, ce.RADIATION) @ basis) ** 2
    eq = np.full((len(held), ct.BANDS_HZ.size), np.nan)
    fc = ct.BANDS_HZ
    keys = sorted(k for k in held if f"mf:{k[0]}:{k[1]}" in have)
    d = np.full((len(keys), fc.size), np.nan)
    saw = np.full((len(keys), len(OCT)), np.nan)
    for i, (s, m) in enumerate(keys):
        f0 = 440 * 2 ** ((m - 69) / 12)
        psd = np.asarray(have[f"mf:{s}:{m}"]["bridge_psd"], dtype=float)
        x = held[(s, m)]
        fi, pi = signal.welch(x - x.mean(), ct.FS_REF, nperseg=min(1 << 13, x.size))
        real, force = ct._bands(fi, pi), ct._bands(f, psd)
        ok = _valid(fc, f0) & (real > 0) & (force > 0)
        d[i, ok] = 10 * np.log10(real[ok] / force[ok])
        heard = ct._bands(f, psd * rad2)
        eq[i, ok] = 10 * np.log10(real[ok] / np.maximum(heard[ok], 1e-300))
        # the harmonics' powers x n^2 (a sharp sawtooth: flat)
        df = f[1]
        nmax = int(9000 / f0)
        pn = np.array(
            [
                psd[max(int(round(n * f0 / df)) - 3, 0) : int(round(n * f0 / df)) + 4].sum()
                for n in range(1, nmax + 1)
            ]
        )
        lev = 10 * np.log10(np.maximum(pn * np.arange(1, nmax + 1) ** 2, 1e-30))
        ref = np.mean(lev[1:6])
        fn = np.arange(1, nmax + 1) * f0
        for j, (a, b) in enumerate(OCT):
            sel = (fn >= a) & (fn < b) & (np.arange(1, nmax + 1) > 6)
            if sel.sum() >= 2:
                saw[i, j] = np.mean(lev[sel]) - ref
    r, g, res = free_fit(d)
    # the same fit on Iowa over the model's RADIATED spectrum: the EQ the law in force is short of
    r_eq, _g, res_eq = free_fit(eq[: len(keys)])
    before = eq[: len(keys)] - np.nanmean(eq[: len(keys)], axis=1, keepdims=True)
    strings = np.array([k[0] for k in keys])
    by = {}
    for s in range(4):
        row = []
        for a, b in OCT:
            sel = (fc >= a) & (fc < b)
            row.append(round(float(np.nanmean(res[strings == s][:, sel])), 1))
        by["CGDA"[s]] = row
    band_ok = (fc >= 200) & (fc < 8000)
    per_note = np.array([np.sqrt(np.nanmean(res[i, band_ok] ** 2)) for i in range(len(keys))])
    # before the free fit: the same misfit with the radiation law in force (levels matched per note)
    out = {
        "variant": name,
        "notes": len(keys),
        "free_radiativity_db": {
            str(int(round(c))): round(float(v), 1)
            for c, v in zip(fc, r - np.nanmean(r[band_ok]), strict=True)
            if 150 < c < 9000
        },
        "residual_rms_db": round(float(np.sqrt(np.nanmean(res[:, band_ok] ** 2))), 2),
        "residual_per_note_median_db": round(float(np.median(per_note)), 2),
        "residual_per_note_p90_db": round(float(np.percentile(per_note, 90)), 2),
        "residual_mean_by_string_octave_db": by,
        "force_x_n2_by_string_octave_db": {
            "CGDA"[s]: [
                round(float(np.nanmean(saw[strings == s][:, j])), 1) for j in range(len(OCT))
            ]
            for s in range(4)
        },
    }
    out["correction_eq_db"] = {
        str(int(round(c))): round(float(v), 1)
        for c, v in zip(fc, r_eq - np.nanmean(r_eq[band_ok]), strict=True)
        if 150 < c < 9000
    }
    pn0 = np.array([np.sqrt(np.nanmean(before[i, band_ok] ** 2)) for i in range(len(keys))])
    out["law_in_force_per_note_median_db"] = round(float(np.median(pn0)), 2)
    out["law_in_force_per_note_p90_db"] = round(float(np.percentile(pn0, 90)), 2)
    out["law_in_force_rms_db"] = round(float(np.sqrt(np.nanmean(before[:, band_ok] ** 2))), 2)
    (CACHE / f"{name}_eq.json").write_text(
        json.dumps(
            {
                "hz": [float(c) for c in fc],
                "db": [float(v) for v in r_eq - np.nanmean(r_eq[band_ok])],
            }
        ),
        encoding="utf-8",
        newline="\n",
    )
    out["_r"] = r - np.nanmean(r[band_ok])
    out["_eq"] = r_eq - np.nanmean(r_eq[band_ok])
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--variants", nargs="+", default=["v0"], help="one per process: apply() isn't undone"
    )
    ap.add_argument("--png", action="store_true")
    a = ap.parse_args()
    import cello_tone as ct

    for name in a.variants[:1]:
        out = study(name)
        out.pop("_r")
        out.pop("_eq")
        print(json.dumps(out, indent=1))
    if a.png:  # every variant's saved curve (``<variant>_eq.json``)
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(8, 4.2))
        sel = (ct.BANDS_HZ > 60) & (ct.BANDS_HZ < 9000)
        labels = {
            "v0": "the defaults",
            "v2": "the corrected body (wolf -25 dB, bridge top 4.5 g), law refitted",
        }
        for path in sorted(CACHE.glob("*_eq.json")):
            c = json.loads(path.read_text(encoding="utf-8"))
            v = path.stem[:-3]
            ax.semilogx(
                np.asarray(c["hz"])[sel],
                np.asarray(c["db"])[sel],
                marker="o",
                label=f"{v}: {labels.get(v, '')}",
            )
        ax.axhline(0.0, color="k", lw=0.6)
        ax.set_xlabel("Hz (third octaves)")
        ax.set_ylabel("dB (mean of 200 Hz-8 kHz removed)")
        ax.set_title(
            "What the model's radiated sound is short of: Iowa's 53 mf notes over the model's"
        )
        ax.grid(True, which="both", alpha=0.3)
        ax.legend(fontsize=8)
        fig.tight_layout()
        path = ROOT / "reports" / "strings" / "cello" / "fable" / "correction_curve.png"
        fig.savefig(path, dpi=130)
        print(path)


if __name__ == "__main__":
    main()
