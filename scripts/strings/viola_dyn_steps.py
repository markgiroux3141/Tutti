"""The references' steps between dynamics on the same held notes (docs/strings/VIOLA_PLAN.md VA5): the
level (rms, dB) and the brightness (the spectral centroid over 100 Hz-8 kHz, and the energy share
over 1.5 kHz) from pp to mf and mf to ff, per string, the median over the notes held at both. The
Iowas were recorded at a fixed gain per session (their steps are levels); TinySOL's too (IRCAM's SOL
keeps the recorded level); Philharmonia's files are normalized (only its brightness steps count).
The model's steps from ``viola_tone.py``'s cache beside them.

    .venv/Scripts/python.exe scripts/strings/viola_dyn_steps.py
-> reports/strings/viola/tone/dyn_steps.json
"""

from __future__ import annotations

import glob
import json
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

FS_REF = {"iowa96": 44100.0, "iowa12": 96000.0, "tinysol": 44100.0, "phil": 44100.0}
REFS = ("iowa96", "iowa12", "tinysol", "phil")
OUT = ROOT / "reports" / "strings" / "viola" / "tone" / "dyn_steps.json"


def measures(x: np.ndarray, fs: float) -> tuple[float, float, float]:
    """(level dB re full scale, centroid Hz over 100 Hz-8 kHz, dB share over 1.5 kHz)."""
    n = 1 << 15
    hop = n // 2
    if x.size < n:
        x = np.pad(x, (0, n - x.size))
    w = np.hanning(n)
    p = np.zeros(n // 2 + 1)
    for i in range(0, x.size - n + 1, hop):
        p += np.abs(np.fft.rfft(x[i : i + n] * w)) ** 2
    f = np.fft.rfftfreq(n, 1 / fs)
    band = (f >= 100) & (f <= 8000)
    cen = float(np.sum(f[band] * p[band]) / np.sum(p[band]))
    hi = float(10 * np.log10(np.sum(p[(f > 1500) & (f <= 8000)]) / np.sum(p[band])))
    return float(10 * np.log10(np.mean(x * x) + 1e-30)), cen, hi


def ref_table(ref: str) -> dict:
    from tutti.strings.viola import reference as vr

    return {
        d: {k: measures(v, FS_REF[ref]) for k, v in vr.held_notes(ref, d).items()}
        for d in ("pp", "mf", "ff")
    }


def model_table() -> dict:
    """``viola_tone.py``'s newest cache: per note the radiated psd's level and brightness."""
    p = max(
        glob.glob(str(ROOT / "cache/strings/viola/**/tone_notes_*.json"), recursive=True),
        key=os.path.getmtime,
    )
    d = json.loads(Path(p).read_text(encoding="utf-8"))
    out = {"pp": {}, "mf": {}, "ff": {}}
    from tutti.strings.violin import engine as en

    for r in d.values():
        pr = np.asarray(r["radiated_psd"])
        f = np.linspace(0, en.FS_SIM / 2, pr.size)
        band = (f >= 100) & (f <= 8000)
        cen = float(np.sum(f[band] * pr[band]) / np.sum(pr[band]))
        hi = float(10 * np.log10(np.sum(pr[(f > 1500) & (f <= 8000)]) / np.sum(pr[band])))
        out[r["dyn"]][(r["string"], r["midi"])] = (20 * np.log10(r["rms_pa"] / 2e-5), cen, hi)
    return out


def steps(t: dict) -> dict:
    res = {}
    for a, b in (("pp", "mf"), ("mf", "ff")):
        per = {}
        for s in (0, 1, 2, 3, -1):
            keys = [k for k in t[a] if k in t[b] and k[0] == s]
            if not keys:
                continue
            dl = [t[b][k][0] - t[a][k][0] for k in keys]
            dc = [1200 * np.log2(t[b][k][1] / t[a][k][1]) for k in keys]
            dh = [t[b][k][2] - t[a][k][2] for k in keys]
            per["CGDA?"[s]] = {"n": len(keys), "level_db": round(float(np.median(dl)), 1),
                               "centroid_cents": round(float(np.median(dc))), "hi_share_db": round(float(np.median(dh)), 1)}  # fmt: skip
        res[f"{a}->{b}"] = per
    return res


def main() -> None:
    out = {r: steps(ref_table(r)) for r in REFS}
    out["model"] = steps(model_table())
    OUT.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    for step in ("pp->mf", "mf->ff"):
        print(step, "   level dB / centroid cents / >1.5k share dB, per string C G D A")
        for r, v in out.items():
            row = []
            for s in "CGDA?":
                if s in v[step]:
                    e = v[step][s]
                    row.append(
                        f"{s} {e['level_db']:+5.1f} {e['centroid_cents']:+5d} {e['hi_share_db']:+5.1f} ({e['n']})"
                    )
            print(f"  {r:8s} " + " | ".join(row))


if __name__ == "__main__":
    main()
