"""The string's force at the bridge against a sawtooth (docs/strings/CELLO_PLAN.md "The body and its
radiation, session 7"): Helmholtz motion puts a sawtooth on the bridge, harmonics ~ 1 / n, so each
harmonic's power x n^2 is flat; a rounded corner (the bow's width, the string's losses) falls at
the top.

- the model: the tone set's bridge force (``cello_tone.render``'s cache, mf), each harmonic's power;
- Iowa: each held mf note's harmonics over Wofford 2018's measured radiativity (Fig. 2.8, the two
  cellos' power mean, smoothed over a third octave): the force the real string must have put on
  the bridge, if Iowa's cello radiated as Wofford's do toward his microphone.

Each in octave bands of the harmonic's frequency, dB re its harmonics 2-6, median over the notes,
by string. If the model's force is a sawtooth and Iowa's implied one isn't, the radiativity (or
Iowa's microphone) differs; if the model's falls where Iowa's doesn't, the string is too dark.

    PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_source_check.py

-> reports/strings/cello/body/source_check.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "reports" / "strings" / "cello" / "body"
OCT = ((60, 250), (250, 500), (500, 1000), (1000, 2000), (2000, 4000), (4000, 8000))
FS_IOWA = 44100.0


def harmonics(f: np.ndarray, p: np.ndarray, f0: float, fmax: float = 8000.0) -> np.ndarray:
    df = f[1] - f[0]
    n = np.arange(1, int(fmax / f0) + 1)
    w = max(int(0.03 * f0 / df), 2)
    return np.array([p[max(int(round(k * f0 / df)) - w, 0) : int(round(k * f0 / df)) + w + 1].sum()
                     for k in n])  # fmt: skip


def radiativity_smoothed() -> tuple[np.ndarray, np.ndarray]:
    import cello_body_check as bc

    w = bc.wofford()
    f = w["rad_a"][0]
    v2 = 0.5 * (w["rad_a"][1] ** 2 + w["rad_b"][1] ** 2)
    lf = np.log2(f)
    sm = np.array([np.mean(v2[np.abs(lf - x) <= 1 / 6]) for x in lf])
    return f, sm


def profile(lev: np.ndarray, fn: np.ndarray) -> list[float]:
    ref = np.mean(lev[1:6])
    return [float(np.mean(lev[(fn >= a) & (fn < b)]) - ref) if np.any((fn >= a) & (fn < b))
            else np.nan for a, b in OCT]  # fmt: skip


def main() -> None:
    import cello_tone as ct

    from tutti.strings.violin import cello_reference as cr
    from tutti.strings.violin import engine as en

    have = ct.render(12)
    held = cr.held_notes("mf")
    fr, r2 = radiativity_smoothed()
    f = np.fft.rfftfreq(ct.NPER, 1 / en.FS_SIM)
    rows = {"model": {s: [] for s in "CGDA"}, "iowa_over_wofford": {s: [] for s in "CGDA"},
            "iowa_raw": {s: [] for s in "CGDA"}}  # fmt: skip
    for (s, m), x in sorted(held.items()):
        key = f"mf:{s}:{m}"
        if key not in have:
            continue
        f0 = 440 * 2 ** ((m - 69) / 12)
        hm = harmonics(f, np.asarray(have[key]["bridge_psd"]), f0)
        fi, pi = signal.welch(x - x.mean(), FS_IOWA, nperseg=min(1 << 14, x.size))
        hi = harmonics(fi, pi, f0)
        n = np.arange(1, hm.size + 1)
        fn = n * f0
        ok = fn < 5000  # Wofford's figure ends at 5.1 kHz
        rad = np.interp(np.log2(fn), np.log2(fr), r2)
        lm = 10 * np.log10(np.maximum(hm * n**2, 1e-30))
        li = 10 * np.log10(np.maximum(hi * n**2 / rad, 1e-30))
        lr = 10 * np.log10(np.maximum(hi * n**2, 1e-30))
        st = "CGDA"[s]
        rows["model"][st].append(profile(lm, fn))
        rows["iowa_over_wofford"][st].append(profile(np.where(ok, li, np.nan), fn))
        rows["iowa_raw"][st].append(profile(lr, fn))
    res = {"octaves_hz": [list(o) for o in OCT]}
    for k, by in rows.items():
        res[k] = {}
        for st, v in by.items():
            a = np.array(v)
            res[k][st] = [round(float(x), 1) for x in np.nanmedian(a, axis=0)]
        allv = np.array([r for v in by.values() for r in v])
        res[k]["all"] = [round(float(x), 1) for x in np.nanmedian(allv, axis=0)]
    print("octaves:", OCT)
    for k in rows:
        print(k)
        for st, v in res[k].items():
            print(f"  {st:4s}", " ".join(f"{x:6.1f}" for x in v))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "source_check.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8",
                                           newline="\n")  # fmt: skip


if __name__ == "__main__":
    main()
