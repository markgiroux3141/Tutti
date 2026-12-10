"""Narrow resonances the third-octave fit can't see (docs/strings/VIOLA_PLAN.md VA4): every held note's
harmonics (to 8 kHz) re the note's total, the model (``viola_tone.py``'s bridge forces through the current
radiation law) less the references' median for the same note and harmonic, gathered by the harmonic's
frequency in 1/12-octave bins. A real body's resonance lifts the harmonics near it in every reference
alike; a resonance only the model has shows as bins where it stands over all of them.

    .venv/Scripts/python.exe scripts/strings/viola_peaks.py [--law FILE]
-> reports/strings/viola/tone/peaks.json, peaks.png
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import sys
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "scripts" / "strings"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

OUT = ROOT / "reports" / "strings" / "viola" / "tone"
REFS = ("iowa96", "iowa12", "phil", "tinysol")
F_TOP_HZ = 8000.0


def harmonics(f: np.ndarray, p: np.ndarray, f0: float) -> dict[int, float]:
    """Harmonic k -> its power re the note's total 100 Hz-8 kHz, dB (each the sum within +-0.4
    semitone of k f0, its frequency taken where the partial is, the string's stiffness spreading them)."""
    tot = p[(f > 100) & (f < F_TOP_HZ)].sum()
    out = {}
    for k in range(1, int(F_TOP_HZ / f0) + 1):
        m = (f > k * f0 * 2 ** (-0.4 / 12)) & (f < k * f0 * 2 ** (0.4 / 12))
        if m.any():
            out[k] = float(10 * np.log10(p[m].sum() / tot + 1e-30))
    return out


EDGES_HZ = 100 * 2 ** (np.arange(0, 12 * np.log2(F_TOP_HZ / 100) + 1) / 12)


def setup(have: dict, f: np.ndarray) -> list[tuple]:
    """Per model note: the harmonics' index ranges on the model's grid ``f``, the references' median
    level for each (dB re the note's total), each harmonic's 1/12-octave bin. Once per fit."""
    import viola_tone as vt

    from tutti.strings.viola import reference as vr

    band = np.flatnonzero((f > 100) & (f < F_TOP_HZ))
    out = []
    refs_by = {
        d: {r: vr.held_notes(r, "mf" if r == "phil" and d == "mf" else d) for r in REFS}
        for d in vt.VEL
    }
    for key, rec in have.items():
        m, s, dyn = rec["midi"], rec["string"], rec["dyn"]
        f0 = 440 * 2 ** ((m - 69) / 12)
        hr = []
        for name, d in refs_by[dyn].items():
            x = d.get((s, m))
            if x is None:
                x = next((v for (s2, m2), v in d.items() if m2 == m), None)
            if x is None:
                continue
            fr, pr = signal.welch(x - x.mean(), vt.FS_REF[name], nperseg=min(1 << 14, x.size))
            hr.append(harmonics(fr, pr, f0))
        if len(hr) < 2:
            continue
        idx, med, bins = [], [], []
        for k in range(1, int(F_TOP_HZ / f0) + 1):
            vals = [h[k] for h in hr if k in h]
            sel = np.flatnonzero((f > k * f0 * 2 ** (-0.4 / 12)) & (f < k * f0 * 2 ** (0.4 / 12)))
            b = int(np.searchsorted(EDGES_HZ, k * f0) - 1)
            if len(vals) < 2 or sel.size == 0 or not 0 <= b < EDGES_HZ.size - 1:
                continue
            idx.append(sel)
            med.append(float(np.median(vals)))
            bins.append(b)
        out.append((key, band, idx, np.array(med), np.array(bins)))
    return out


def bin_devs(prep: list[tuple], have: dict, rad2: np.ndarray, min_n: int = 3) -> np.ndarray:
    """Per 1/12-octave bin the median of (the model's harmonic - the references' median), dB (NaN where
    fewer than ``min_n`` harmonics fall)."""
    per: list[list[float]] = [[] for _ in range(EDGES_HZ.size - 1)]
    for key, band, idx, med, bins in prep:
        p = np.asarray(have[key]["bridge_psd"]) * rad2
        tot = p[band].sum()
        lv = np.array([10 * np.log10(p[i].sum() / tot + 1e-30) for i in idx])
        for b, d in zip(bins, lv - med, strict=True):
            per[b].append(d)
    return np.array([np.median(v) if len(v) >= min_n else np.nan for v in per])


def main() -> None:
    import viola_tone as vt

    from tutti.strings.viola import reference as vr
    from tutti.strings.viola import viola as va
    from tutti.strings.violin import body as bd
    from tutti.strings.violin import engine as en

    ap = argparse.ArgumentParser()
    ap.add_argument("--law", default=None, help="a radiation json (default: the current)")
    ap.add_argument("--tag", default="peaks")
    ap.add_argument("--refs", nargs="*", default=None, help="score against these references only")
    a = ap.parse_args()
    refs_used = tuple(a.refs) if a.refs else REFS
    need = min(2, len(refs_used))
    if a.law:
        r = json.loads(Path(a.law).read_text(encoding="utf-8"))
        law = bd.Radiation(r["air"], r["plate"], r["stat"], r["knee_hz"], r["slope"], r["source"])
        hp = r.get("hp_hz")
    else:
        law, hp = va.RADIATION, va.CANCEL_HZ
    cache = max(
        glob.glob(str(ROOT / "cache/strings/viola/tone_notes_*.json")), key=os.path.getmtime
    )
    have = json.loads(Path(cache).read_text(encoding="utf-8"))
    f = np.fft.rfftfreq(vt.NPER, 1 / en.FS_SIM)
    rad2 = np.abs(vt.areas(law) @ vt.radiativity_basis(f)) ** 2 * va.cancel_power(f, hp)
    edges = 100 * 2 ** (np.arange(0, 12 * np.log2(F_TOP_HZ / 100) + 1) / 12)
    devs: list[list[float]] = [[] for _ in range(edges.size - 1)]
    for dyn in vt.VEL:
        refs = {
            r: vr.held_notes(r, "mf" if r == "phil" and dyn == "mf" else dyn) for r in refs_used
        }
        for rec in have.values():
            if rec["dyn"] != dyn:
                continue
            m, s = rec["midi"], rec["string"]
            f0 = 440 * 2 ** ((m - 69) / 12)
            hm = harmonics(f, np.asarray(rec["bridge_psd"]) * rad2, f0)
            hr = []
            for name, d in refs.items():
                x = d.get((s, m))
                if x is None:
                    x = next((v for (s2, m2), v in d.items() if m2 == m), None)
                if x is None:
                    continue
                fr, pr = signal.welch(x - x.mean(), vt.FS_REF[name], nperseg=min(1 << 14, x.size))
                hr.append(harmonics(fr, pr, f0))
            if len(hr) < need:
                continue
            for k, v in hm.items():
                vals = [h[k] for h in hr if k in h]
                if len(vals) < need:
                    continue
                i = np.searchsorted(edges, k * f0) - 1
                if 0 <= i < len(devs):
                    devs[i].append(v - float(np.median(vals)))
    centre = np.sqrt(edges[:-1] * edges[1:])
    med = np.array([np.median(d) if len(d) >= 3 else np.nan for d in devs])
    n = np.array([len(d) for d in devs])
    # each bin re the smooth trend (a third-octave running median of the bins): the narrow part
    trend = np.array([np.nanmedian(med[max(0, i - 2) : i + 3]) for i in range(med.size)])
    narrow = med - trend
    res = {"law": law.source, "bins_hz": centre.round(1).tolist(), "median_db": np.round(med, 2).tolist(),
           "narrow_db": np.round(narrow, 2).tolist(), "n": n.tolist()}  # fmt: skip
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{a.tag}.json").write_text(
        json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    ok = np.isfinite(med)
    dev = med[ok] - med[ok].mean()
    print(f"against {', '.join(refs_used)}: rms {np.sqrt(np.mean(dev**2)):.2f} dB over {ok.sum()} bins, "
          f"worst +{dev.max():.1f} dB at {centre[ok][np.argmax(dev)]:.0f} Hz")  # fmt: skip
    print("bins where the model stands over the references' median, re the trend (>= +4 dB):")
    for c, v, w, k in zip(centre, med, narrow, n, strict=True):
        if np.isfinite(w) and w >= 4:
            print(f"  {c:7.0f} Hz  {v:+5.1f} dB (re trend {w:+5.1f}, {k} harmonics)")
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(11, 4))
    ax.semilogx(centre, med, "k.-", label="model - references' median, per 1/12 octave")
    ax.semilogx(centre, trend, "b", lw=0.8, label="its third-octave trend")
    ax.axhline(0, color="grey", lw=0.5)
    ax.set_xlabel("harmonic's frequency, Hz")
    ax.set_ylabel("dB")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / f"{a.tag}.png", dpi=100)


if __name__ == "__main__":
    main()
