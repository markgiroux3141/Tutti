"""The depth pass's other step-0 measurements (docs/strings/HARP_STRING_DEPTH_BUILD_HANDOFF.md
"The order", 0), no render changes:

- ``bass``: the wound strings' inharmonicity B (f_n = n f0 sqrt(1 + B n^2), a line through
  (f_n / n)^2 against n^2) and their spectra's peaks off the partial series in 0.6-3 kHz (a
  longitudinal mode), on VCSL's and RWC's bass notes, beside the model's B;
- ``glide``: the pitch of one partial over the first 1.5 s of RWC's P and F notes (a loud
  pluck's stretch raises the pitch, which falls back as it decays);
- ``b6``: B6's (string 3's) coupled modes near its partial 1, on the board under string 3: which
  items share them and their decays, against the string's own.

    python scripts/strings/harp_depth_measure.py [bass] [glide] [b6]     (~3 min with RWC cached)
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")

import json  # noqa: E402
import math  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

from tutti.core.common import FS, REPO  # noqa: E402
from tutti.strings.harp import strings as hs  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_attacks as ha  # noqa: E402

OUT = REPO / "reports" / "strings" / "harp" / "depth"

# VCSL's bass notes on the wound strings (the string whose flat or natural pitch is the note)
VCSL_BASS = [("E1", 41.20, "42"), ("G1", 49.00, "41"), ("B1", 61.74, "38"), ("D2", 73.42, "37"),
             ("F2", 87.31, "35")]  # fmt: skip
WOUND = [str(k) for k in range(34, 46)]


def _onset(x: np.ndarray) -> int:
    env = ha.envelope_db(x)
    pk = float(env[: int(3 * FS)].max())
    return int(np.argmax(env > pk - 30.0))


def _peak(spec: np.ndarray, f: np.ndarray, lo: float, hi: float) -> tuple[float, float]:
    """The largest bin in [lo, hi] refined by a parabola through its neighbours (Hz, dB)."""
    sel = np.nonzero((f >= lo) & (f <= hi))[0]
    if sel.size < 3:
        return float("nan"), -300.0
    k = sel[int(np.argmax(spec[sel]))]
    if k <= 0 or k >= spec.size - 1:
        return float(f[k]), float(spec[k])
    a, b, c = spec[k - 1], spec[k], spec[k + 1]
    den = a - 2 * b + c
    d = 0.5 * (a - c) / den if den != 0 else 0.0
    return float(f[k] + d * (f[1] - f[0])), float(b - 0.25 * (a - c) * d)


def spectrum_db(x: np.ndarray, t0_s: float, dur_s: float, pad: int = 4):
    on = _onset(x)
    seg = x[on + int(t0_s * FS) : on + int((t0_s + dur_s) * FS)]
    n = seg.size * pad
    s = 20 * np.log10(np.maximum(np.abs(np.fft.rfft(seg * np.hanning(seg.size), n)), 1e-20))
    return s, np.fft.rfftfreq(n, 1 / FS)


def fit_b(x: np.ndarray, f_guess: float, f_top: float = 3000.0, n_max: int = 45) -> dict:
    """B and f0 from the partials of the first 0.1-1.6 s (each partial accepted 12 dB above the
    spectrum's median around it)."""
    spec, f = spectrum_db(x, 0.1, 1.5)
    # f1 from partials 2-5 (a bass fundamental is weak in a room)
    est = []
    for n in range(2, 6):
        fn, lv = _peak(spec, f, n * f_guess * 0.95, n * f_guess * 1.05)
        est.append(fn / n)
    f0, b = float(np.median(est)), 0.0
    pts = []
    for n in range(1, n_max + 1):
        pred = n * f0 * math.sqrt(1 + b * n * n)
        if pred > f_top:
            break
        half = 0.25 * f0
        fn, lv = _peak(spec, f, pred - half, pred + half)
        around = spec[(f > pred - 1.5 * f0) & (f < pred + 1.5 * f0)]
        if lv < float(np.median(around)) + 12.0:
            continue
        pts.append((n, fn))
        if len(pts) >= 5:
            nn = np.array([p[0] for p in pts], dtype=float)
            ff = np.array([p[1] for p in pts])
            slope, icpt = np.polyfit(nn**2, (ff / nn) ** 2, 1)
            if icpt > 0:
                f0, b = math.sqrt(icpt), max(slope / icpt, 0.0)
    nn = np.array([p[0] for p in pts], dtype=float)
    ff = np.array([p[1] for p in pts])
    resid = ff - nn * f0 * np.sqrt(1 + b * nn * nn)
    return {
        "B": float(b),
        "f0_hz": round(f0, 3),
        "partials_used": int(nn.size),
        "n_top": int(nn.max()) if nn.size else 0,
        "rms_resid_hz": round(float(np.sqrt(np.mean(resid**2))), 3) if nn.size else None,
    }


def off_series(x: np.ndarray, f0: float, b: float, lo: float = 600.0, hi: float = 3000.0) -> dict:
    """Peaks in [lo, hi] over the first second more than 0.2 f0 from every partial, re the
    strongest partial (dB), and the band's highest level re it (any peak)."""
    spec, f = spectrum_db(x, 0.0, 1.0)
    n = np.arange(1, int(hi / f0) + 3)
    fp = n * f0 * np.sqrt(1 + b * n * n)
    strongest = max(_peak(spec, f, fk - 0.2 * f0, fk + 0.2 * f0)[1] for fk in fp if fk < hi)
    band = (f >= lo) & (f <= hi)
    d = np.min(np.abs(f[:, None] - fp[None, :]), axis=1)
    off = band & (d > 0.2 * f0)
    # local maxima off the series
    loc = np.nonzero(off[1:-1] & (spec[1:-1] > spec[:-2]) & (spec[1:-1] >= spec[2:]))[0] + 1
    top = loc[np.argsort(-spec[loc])][:3]
    return {
        "band_max_db_re_strongest": round(float(spec[band].max() - strongest), 1),
        "off_series_peaks": [
            {"f_hz": round(float(f[k]), 1), "db_re_strongest": round(float(spec[k] - strongest), 1)}
            for k in top
        ],
    }


def bass() -> dict:
    res: dict = {"vcsl": {}, "rwc": {}, "model": {}}
    for note, f_note, lab in VCSL_BASS:
        for dyn in ("mp", "mf", "f"):
            x = ha.vcsl(note, dyn)
            if x is None:
                continue
            fb = fit_b(x, f_note)
            res["vcsl"][f"{note} {dyn} (string {lab})"] = {
                **fb,
                **off_series(x, fb["f0_hz"], fb["B"]),
            }
    for lab in WOUND:
        s = hs.string(lab)
        res["model"][lab] = {
            "B": s.inharmonicity(),
            "f0_hz": s.frequency_hz,
            "core_d_mm": round(1e3 * (s.core_diameter_m or 0.0), 3),
            "first_longitudinal_hz": round(
                math.sqrt(
                    s.youngs_modulus_pa
                    * math.pi
                    * (s.core_diameter_m or s.diameter_m) ** 2
                    / 4
                    / s.mu
                )
                / (2 * s.length_m),
                1,
            ),
        }
        for dyn in ("P", "M", "F"):
            x = ha.rwc(lab, dyn)
            if x is None:
                continue
            fb = fit_b(x, s.frequency_hz)
            res["rwc"][f"{lab} {dyn}"] = {**fb, **off_series(x, fb["f0_hz"], fb["B"])}
    return res


def core_fit(bass_res: dict | None = None) -> dict:
    """The wound strings' measured B over the model's: per string the median of the clean fits
    (residual < 4 Hz, >= 20 partials; RWC 192 P / M / F and VCSL), then the median over the
    strings. One factor for the set (other harps: their lengths and tensions differ a little
    from the Camac's), and the solid core's diameter factor that gives it (B ~ EI ~ d^4)."""
    res = bass_res or json.loads((OUT / "measure_bass.json").read_text(encoding="utf-8"))
    per: dict[str, list[float]] = {}
    for src in ("rwc", "vcsl"):
        for key, v in res[src].items():
            if v["rms_resid_hz"] is None or v["rms_resid_hz"] >= 4.0 or v["partials_used"] < 20:
                continue
            lab = key.split()[0] if src == "rwc" else key.split("string ")[1].rstrip(")")
            if v["B"] > 0:
                per.setdefault(lab, []).append(v["B"])
    rows = {}
    for lab in WOUND:
        if lab not in per:
            continue
        b_real = float(np.median(per[lab]))
        b_model = hs.string(lab).inharmonicity()
        rows[lab] = {
            "B_real": b_real,
            "fits": len(per[lab]),
            "B_model": b_model,
            "ratio": round(b_real / b_model, 3),
        }
    ratio = float(np.median([r["ratio"] for r in rows.values()]))
    return {
        "per_string": rows,
        "median_ratio": round(ratio, 3),
        "solid_core_diameter_factor": round(ratio**0.25, 3),
    }


def track(x: np.ndarray, f_part: float, seconds: float = 1.5) -> tuple[np.ndarray, np.ndarray]:
    """The frequency of the partial near ``f_part`` every 5 ms from 30 ms after the onset (80 ms
    Hann frames, zero-padded x16, parabolic peaks within 2 %)."""
    on = _onset(x)
    win = int(0.08 * FS)
    hop = int(0.005 * FS)
    nfft = 1 << int(math.ceil(math.log2(16 * win)))
    f = np.fft.rfftfreq(nfft, 1 / FS)
    w = np.hanning(win)
    ts, fs_ = [], []
    start = on + int(0.03 * FS) - win // 2
    stop = min(on + int(seconds * FS), x.size - win)
    for a in range(max(start, 0), stop, hop):
        spec = 20 * np.log10(np.maximum(np.abs(np.fft.rfft(x[a : a + win] * w, nfft)), 1e-20))
        fk, _ = _peak(spec, f, 0.98 * f_part, 1.02 * f_part)
        ts.append((a + win // 2 - on) / FS)
        fs_.append(fk)
    return np.array(ts), np.array(fs_)


def glide() -> dict:
    res = {}
    for lab in ("45", "42", "38", "34", "28", "24", "17", "14", "10"):
        s = hs.string(lab)
        n = max(1, int(math.ceil(250.0 / s.frequency_hz)))
        for dyn in ("P", "F"):
            x = ha.rwc(lab, dyn)
            if x is None:
                continue
            fb = (
                fit_b(x, s.frequency_hz)
                if s.frequency_hz < 200
                else {"f0_hz": s.frequency_hz, "B": 0}
            )
            f_part = n * fb["f0_hz"] * math.sqrt(1 + fb["B"] * n * n)
            t, fk = track(x, f_part, min(1.5, x.size / FS - 0.2))
            ref = float(np.median(fk[t > 0.7 * t.max()]))
            cents = 1200 * np.log2(fk / ref)
            res[f"{lab} {dyn}"] = {
                "partial": n,
                "f_late_hz": round(ref, 2),
                "cents_at": {
                    f"{q:.2f} s": round(float(np.interp(q, t, cents)), 1)
                    for q in (0.05, 0.1, 0.2, 0.4)
                },
            }
    return res


def b6() -> dict:
    from tutti.strings.harp import coupled as hc

    lab = "3"
    s = hs.string(lab)
    perf = hc.perform([hc.PluckAt(0.0, lab)], 3.0, render=False)
    _, _, c, amp = perf.segments[0]
    own = s.modes()
    f1 = float(own.f_hz[0])
    q = c.end_force()
    port = 2 * s.index
    near = np.nonzero(np.abs(np.abs(c.lam.imag) / (2 * math.pi) - f1) < 12.0)[0]
    rows = []
    it = c.items
    labels = hc.labels()
    for k in near[np.argsort(-np.abs(q[port, near].toarray().ravel() * amp[near]))][:6]:
        col = c.right[:, k].toarray().ravel()
        top = np.argsort(-np.abs(col))[:3]
        rows.append(
            {
                "f_hz": round(float(abs(c.lam[k].imag) / (2 * math.pi)), 3),
                "t60_s": round(hs.DECAY_NEPERS / float(-c.lam[k].real), 2),
                "end_force_at_string_3": float(abs(q[port, k] * amp[k])),
                "items": [
                    {
                        "string": labels[int(it.string[a])],
                        "pol": "in-plane" if it.pol[a] == hc.IN_PLANE else "sideways",
                        "n": int(it.n[a]),
                        "weight": round(float(abs(col[a])), 3),
                    }
                    for a in top
                ],
            }
        )
    mine = it.of(s.index)
    first = mine[it.n[mine] == 1]
    return {
        "string_own_t60_s": round(float(own.t60_s()[0]), 2),
        "items_partial_1_coupled_t60_s": [
            round(hs.DECAY_NEPERS / float(-c.s_items[a].real), 2) for a in first
        ],
        "modes_near_partial_1": rows,
    }


def main() -> None:
    which = sys.argv[1:] or ["bass", "glide", "b6"]
    OUT.mkdir(parents=True, exist_ok=True)
    for name in which:
        t0 = time.time()
        res = {"bass": bass, "glide": glide, "b6": b6, "core_fit": core_fit}[name]()
        (OUT / f"measure_{name}.json").write_text(
            json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n"
        )
        print(json.dumps(res, indent=1))
        print(f"{name}: {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
