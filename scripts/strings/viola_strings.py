"""VA1: the viola's strings against Iowa's open plucks (docs/strings/VIOLA_PLAN.md VA1; the bass's
``bass_strings.py`` and ``bass_band_decay.py`` methods).

- ``b``: each open string's inharmonicity from both Iowa violas' plucks (pp / mf / ff where the open
  string was played): partials 2-16 fitted by f_n = n f0 sqrt(1 + B n^2); beside Percival 2013's B
  (viola I) and the EI each implies at the model's tension.
- ``decay``: the open plucks' octave-band T60 (250 Hz-4 kHz; each band's envelope slope over its first
  25 dB), the median per string, beside the T60 that Percival's measured decay rates give in each
  band (r_n at the partial nearest the band's centre, interpolated over his r1-r5, r10; both are
  radiated decays of mounted strings: the body's losses are in them). ``--model`` measures the
  model's open plucks the same way (4 strings x 3 s, ~5 min on four cores).
- ``--write``: config/strings/viola/stiffness.json from Iowa's median B (if asked).

    .venv/Scripts/python.exe scripts/strings/viola_strings.py b|decay [--model] [--write]
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import optimize, signal

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

BANDS = (250, 500, 1000, 2000, 4000)
FS_REF = {"iowa96": 44100.0, "iowa12": 96000.0}
# Percival 2013 Table 3.5, viola I (C G D A): median decay rates r1-r5, r10 (1/s)
P13_R = {
    0: (0.6, 1.8, 3.4, 4.2, 6.3, 11.5),
    1: (1.4, 1.1, 3.3, 3.2, 3.9, 18.2),
    2: (1.3, 4.2, 2.9, 4.5, 6.0, 17.5),
    3: (2.9, 3.1, 6.1, 8.3, 7.2, 21.6),
}
P13_N = (1, 2, 3, 4, 5, 10)


def partials(x: np.ndarray, fs: float, f0: float, n_max: int = 16) -> list[tuple[int, float]]:
    """(n, Hz) of the partials near n f0 (``bass_strings.partials``)."""
    a = int(0.04 * fs)
    seg = x[a : a + int(1.2 * fs)]
    seg = seg * np.hanning(seg.size)
    nfft = 1 << 20
    sp = np.abs(np.fft.rfft(seg, nfft))
    f = np.fft.rfftfreq(nfft, 1 / fs)
    floor = np.median(sp[(f > 60) & (f < 6000)])
    w = (f > f0 * 0.97) & (f < f0 * 1.03)
    f1 = float(f[w][np.argmax(sp[w])])
    out, b_guess = [], 0.0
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
    ns = np.array([p[0] for p in ps], float)
    fr = np.array([p[1] for p in ps])
    use = ns >= 2

    def res(v):
        f0, b = v
        return 1200 * np.log2(fr[use] / (ns[use] * f0 * np.sqrt(1 + b * ns[use] ** 2)))

    sol = optimize.least_squares(res, [fr[0] / ns[0], 1e-4], bounds=([0, 0], [1e4, 0.05]))
    return float(sol.x[0]), float(sol.x[1]), float(np.sqrt(np.mean(sol.fun**2)))


def open_plucks():
    from tutti.strings.viola import reference as ref
    from tutti.strings.viola import viola as va

    for r in ("iowa96", "iowa12"):
        for dyn in ref.DYNAMICS:
            for (s, m), x in ref.pizz_notes(r, dyn).items():
                if m == va.OPEN_MIDI[s]:
                    yield r, dyn, s, x, FS_REF[r]


def cmd_b(write: bool) -> None:
    from tutti.strings.viola import viola as va

    recs = {s: [] for s in range(4)}
    for r, dyn, s, x, fs in open_plucks():
        ps = partials(x, fs, va.OPEN_HZ[s])
        if sum(1 for n, _ in ps if n >= 2) < 6:
            continue
        f0, b, rms = fit_b(ps)
        recs[s].append({"ref": r, "dyn": dyn, "f0": round(f0, 3), "B": b, "rms_c": round(rms, 2),
                        "partials": len(ps)})  # fmt: skip
        print(r, dyn, "CGDA"[s], f"B {b:.2e} rms {rms:.1f} c, {len(ps)} partials")
    ts = va.tensions_n()
    ei, per = [], {}
    for s in range(4):
        bs = [x["B"] for x in recs[s]]
        b = float(np.median(bs)) if bs else float("nan")
        e = b * ts[s] * va.LENGTH_M**2 / math.pi**2
        ep = va.ei_percival()[s]
        ei.append(e if math.isfinite(e) else ep)
        per["CGDA"[s]] = {"B_median": b, "EI": ei[-1], "B_percival": va.STRINGS[s].b_inharm,
                          "EI_percival": ep, "plucks": recs[s]}  # fmt: skip
        print("CGDA"[s], f"Iowa B {b:.2e} (n {len(bs)}) -> EI {ei[-1]:.2e}; Percival B "
              f"{va.STRINGS[s].b_inharm:.2e} -> EI {ep:.2e}")  # fmt: skip
    if write:
        p = va.STIFFNESS_JSON
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({
            "source": "design: fitted to the open strings' plucks of both Iowa MIS violas "
            "(scripts/strings/viola_strings.py b: f_n = n f0 sqrt(1 + B n^2), partials 2-16, the median B "
            "per string; EI = B T L^2 / pi^2 at the model's tension); Percival 2013's B beside it",
            "ei_n_m2": ei, "strings": per}, indent=1) + "\n", encoding="utf-8", newline="\n")  # fmt: skip
        print("wrote", p)


def band_t60(x: np.ndarray, fs: float) -> list[float]:
    from tutti.strings.violin import reference as vref

    hop = int(0.005 * fs)
    out = []
    for c in BANDS:
        sos = signal.butter(3, (c / np.sqrt(2), c * np.sqrt(2)), "bandpass", fs=fs, output="sos")
        y = signal.sosfiltfilt(sos, x)
        e = np.sqrt(np.convolve(y * y, np.ones(hop) / hop, "same"))[::hop]
        db = 20 * np.log10(np.maximum(e, 1e-12))
        j0 = int(np.argmax(db))
        fl = float(np.percentile(db[j0:], 5)) if db.size > j0 + 10 else db[j0] - 80
        out.append(vref._line_t60(db, 0.005, -3.0, max(-25.0, fl - db[j0] + 8.0)))
    return out


def percival_t60(s: int, f0: float) -> list[float]:
    """T60 per band from P13's r_n (log-interpolated in n; past r10 extrapolated on his fit's
    (n - 1)^2 growth from r10)."""
    out = []
    ns, rs = np.array(P13_N, float), np.array(P13_R[s])
    for c in BANDS:
        n = c / f0
        if n < 1:
            out.append(float("nan"))
            continue
        r = float(np.exp(np.interp(n, ns, np.log(rs)))) if n <= 10 else rs[-1] * ((n - 1) / 9) ** 2
        out.append(math.log(1000) / r)
    return out


def _model(s: int):
    from tutti.strings.viola import viola as va
    from tutti.woodwind.air import Event

    m = va.OPEN_MIDI[s]
    ev = [Event(0.05, m, True, 0.5), Event(2.9, m, False)]
    ctl, _ = va.perform_plan(
        ev, 3.0, seed=3, natural=True, vibrato=False, only_string=s, pizz=[(0.0, 3.0)]
    )
    x = va.simulate(ctl)["radiated"]
    return s, band_t60(x, 96000.0)


def cmd_decay(model: bool) -> None:
    from tutti.strings.viola import viola as va

    print("bands", BANDS)
    per = {s: [] for s in range(4)}
    for _r, _dyn, s, x, fs in open_plucks():
        per[s].append(band_t60(x, fs))
    for s in range(4):
        v = np.array(per[s], float)
        med = np.nanmedian(v, axis=0) if v.size else [float("nan")] * len(BANDS)
        print("CGDA"[s], "Iowa", len(v), "median T60 s:", np.round(med, 3).tolist(),
              " Percival:", np.round(percival_t60(s, va.OPEN_HZ[s]), 3).tolist())  # fmt: skip
    if model:
        with ProcessPoolExecutor(4) as ex:
            for s, t in ex.map(_model, range(4)):
                print("model", "CGDA"[s], [round(v, 3) for v in t])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("b", "decay"))
    ap.add_argument("--model", action="store_true")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    if a.cmd == "b":
        cmd_b(a.write)
    else:
        cmd_decay(a.model)


if __name__ == "__main__":
    main()
