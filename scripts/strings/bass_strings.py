"""The bass strings' bending stiffness from the Iowa pizzicato (docs/strings/BASS_PLAN.md "The
strings"): no stiffness is published for spiral- or rope-cored bass strings, so each open string's
partials are read from both Iowa basses' plucks (pp / mf / ff where the open string was played) and
fitted by f_n = n f0 sqrt(1 + B n^2) (partials 2-16 that stand 20 dB over the floor); then
EI = B T L^2 / pi^2 with the model's tension. Writes config/strings/bass/stiffness.json
(``bass.ei_n_m2`` reads it).

    uv run python scripts/strings/bass_strings.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from scipy import optimize

ROOT = Path(__file__).resolve().parents[2]


def partials(x: np.ndarray, fs: float, f0: float, n_max: int = 16) -> list[tuple[int, float]]:
    """(n, Hz) of the partials found near n f0 (searched within +-4 % of a stiff guess)."""
    a = int(0.04 * fs)
    seg = x[a : a + int(1.2 * fs)]
    seg = seg * np.hanning(seg.size)
    nfft = 1 << 20
    sp = np.abs(np.fft.rfft(seg, nfft))
    f = np.fft.rfftfreq(nfft, 1 / fs)
    floor = np.median(sp[(f > 30) & (f < 3000)])
    # f0 refined first
    w = (f > f0 * 0.97) & (f < f0 * 1.03)
    f1 = float(f[w][np.argmax(sp[w])])
    out = []
    b_guess = 0.0
    for n in range(1, n_max + 1):
        fc = n * f1 * math.sqrt(1 + b_guess * n * n)
        w = (f > fc * 0.985) & (f < fc * 1.015)
        if not np.any(w):
            break
        i = np.flatnonzero(w)[np.argmax(sp[w])]
        if sp[i] < 10 * floor:
            continue
        y0, y1, y2 = np.log(sp[i - 1 : i + 2])
        fi = f[i] + 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2) * (f[1] - f[0])
        out.append((n, float(fi)))
        if len(out) >= 4:
            ns = np.array([p[0] for p in out], float)
            fs_ = np.array([p[1] for p in out])
            r = (fs_ / (ns * out[0][1] / out[0][0])) ** 2 - 1
            b_guess = max(float(np.polyfit(ns**2, r, 1)[0]), 0.0)
    return out


def fit_b(ps: list[tuple[int, float]]) -> tuple[float, float, float]:
    """(f0, B, rms cents) of f_n = n f0 sqrt(1 + B n^2) over partials 2+."""
    ns = np.array([p[0] for p in ps], float)
    fr = np.array([p[1] for p in ps])
    use = ns >= 2

    def res(v):
        f0, b = v
        return 1200 * np.log2(fr[use] / (ns[use] * f0 * np.sqrt(1 + b * ns[use] ** 2)))

    sol = optimize.least_squares(res, [fr[0] / ns[0], 1e-4], bounds=([0, 0], [1e4, 0.05]))
    return float(sol.x[0]), float(sol.x[1]), float(np.sqrt(np.mean(sol.fun**2)))


def main() -> None:
    from tutti.strings.bass import bass as db
    from tutti.strings.bass import reference as br

    recs = {s: [] for s in range(4)}
    for ref in ("iowa01", "iowa12"):
        for dyn in br.DYNAMICS:
            for (s, m), x in br.pizz_notes(ref, dyn).items():
                if m != db.OPEN_MIDI[s]:
                    continue
                ps = partials(x, 44100.0, db.OPEN_HZ[s])
                if sum(1 for n, _ in ps if n >= 2) < 6:
                    continue
                f0, b, rms = fit_b(ps)
                recs[s].append({"ref": ref, "dyn": dyn, "f0": round(f0, 3), "B": b,
                                "rms_c": round(rms, 2), "partials": len(ps)})  # fmt: skip
                print(ref, dyn, "EADG"[s], f"B {b:.2e} rms {rms:.1f} c, {len(ps)} partials")
    ts = db.tensions_n()
    ei, per = [], {}
    for s in range(4):
        bs = [r["B"] for r in recs[s]]
        b = float(np.median(bs)) if bs else float("nan")
        e = b * ts[s] * db.LENGTH_M**2 / math.pi**2
        ei.append(e if math.isfinite(e) else db.STRINGS[s].ei)
        per["EADG"[s]] = {"B_median": b, "EI": ei[-1], "EI_core_guess": db.STRINGS[s].ei,
                          "plucks": recs[s]}  # fmt: skip
        print("EADG"[s], f"B {b:.2e} -> EI {ei[-1]:.2e} (core guess {db.STRINGS[s].ei:.2e})")
    out = ROOT / "config" / "strings" / "bass" / "stiffness.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(
            {
                "source": "design: fitted to the open strings' plucks of both Iowa MIS basses "
                "(scripts/strings/bass_strings.py: f_n = n f0 sqrt(1 + B n^2), partials 2-16, "
                "the median B per string; EI = B T L^2 / pi^2 at the model's tension)",
                "ei_n_m2": ei,
                "strings": per,
            },
            indent=1,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )


if __name__ == "__main__":
    main()
