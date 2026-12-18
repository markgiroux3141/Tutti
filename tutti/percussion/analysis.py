"""Measures of a timpano stroke, the same for a recording and a render
(docs/percussion/TIMPANI_PLAN.md, TI4-TI5): the principal by a harmonic sieve over the (m,1)
family's 1 : 1.5 : 2 : 2.5, each partial's level at the onset and its T60 from a short-time
spectrum, the principal's glide, the share of the attack above 700 Hz and 2 kHz.
"""

from __future__ import annotations

import numpy as np

RATIOS = (1.0, 1.5, 2.0, 2.5)  # (1,1) (2,1) (3,1) (4,1) on a tuned drum (Rossing 1992)
NAMES = ("11", "21", "31", "41")


def onset(x: np.ndarray, frac: float = 0.05) -> int:
    return int(np.argmax(np.abs(x) > frac * np.abs(x).max()))


def _spectrum(seg: np.ndarray, fs: int, pad: int = 8):
    n = len(seg)
    X = np.abs(np.fft.rfft(seg * np.hanning(n), pad * n))
    return np.fft.rfftfreq(pad * n, 1 / fs), X


def principal(x: np.ndarray, fs: int, lo: float = 55.0, hi: float = 260.0) -> float:
    """The f maximizing the summed log level at f, 1.5 f, 2 f (the principal family), over the
    first second after the onset's first 50 ms."""
    i0 = onset(x)
    seg = x[i0 + int(0.05 * fs) : i0 + int(1.05 * fs)]
    fr, X = _spectrum(seg, fs)
    L = 20 * np.log10(X + 1e-12 * X.max())
    cand = np.arange(lo, hi, 0.25)
    score = sum(np.interp(r * cand, fr, L) for r in RATIOS[:3])
    f0 = cand[int(np.argmax(score))]
    # refine on the principal's own peak
    band = (fr > 0.97 * f0) & (fr < 1.03 * f0)
    return float(fr[band][np.argmax(X[band])])


def partials(
    x: np.ndarray, fs: int, f1: float, hop_s: float = 0.02, win_s: float = 0.2, t_max: float = 4.0
) -> dict:
    """Per partial (m,1): its level in the first window (dB re the principal) and its T60 from
    a straight line through the level 3-33 dB under its own peak (or what is there)."""
    i0 = onset(x)
    n_w, hop = int(win_s * fs), int(hop_s * fs)
    t, lev = [], {k: [] for k in NAMES}
    for s0 in range(i0, min(len(x) - n_w, i0 + int(t_max * fs)), hop):
        fr, X = _spectrum(x[s0 : s0 + n_w], fs, pad=4)
        t.append((s0 - i0) / fs)
        for k, r in zip(NAMES, RATIOS, strict=True):
            band = (fr > r * f1 * 0.975) & (fr < r * f1 * 1.025)
            lev[k].append(20 * np.log10(X[band].max() + 1e-20))
    t = np.array(t)
    out = {}
    ref = lev["11"][0] if lev["11"] else 0.0
    for k in NAMES:
        L = np.array(lev[k])
        if not len(L):
            continue
        ipk = int(np.argmax(L))
        rel = L - L[ipk]
        sel = (np.arange(len(L)) >= ipk) & (rel <= -3) & (rel >= -33)
        t60 = None
        if sel.sum() >= 4:
            sl = np.polyfit(t[sel], L[sel], 1)[0]
            t60 = float(-60.0 / sl) if sl < 0 else None
        out[k] = {
            "onset_db_re_11": float(L[0] - ref),
            "peak_db_re_11": float(L[ipk] - ref),
            "t60_s": t60,
        }
    return out


def glide_cents(x: np.ndarray, fs: int, f1: float, win_s: float = 0.15) -> dict:
    """The principal's frequency in windows after the onset, in cents re its value at 1.5-2 s."""
    i0 = onset(x)
    n_w = int(win_s * fs)

    def f_at(t0):
        s0 = i0 + int(t0 * fs)
        seg = x[s0 : s0 + n_w]
        if len(seg) < n_w:
            return None
        fr, X = _spectrum(seg, fs, pad=32)
        band = (fr > 0.95 * f1) & (fr < 1.05 * f1)
        k = np.argmax(X[band])
        # parabolic interpolation on the log magnitude
        Lb = np.log(X[band] + 1e-30)
        if 0 < k < len(Lb) - 1:
            d = 0.5 * (Lb[k - 1] - Lb[k + 1]) / (Lb[k - 1] - 2 * Lb[k] + Lb[k + 1])
        else:
            d = 0.0
        return float(fr[band][k] + d * (fr[1] - fr[0]))

    ref = f_at(1.5)
    ts = (0.02, 0.1, 0.2, 0.4, 0.8)
    out = {}
    for t0 in ts:
        f = f_at(t0)
        if f is not None and ref:
            out[f"{t0:g}s"] = float(1200 * np.log2(f / ref))
    return out


def attack_top(x: np.ndarray, fs: int, win_s: float = 0.06) -> dict:
    """The first 60 ms: energy above 700 Hz and above 2 kHz, dB re below 700 Hz."""
    i0 = onset(x)
    e = x[i0 : i0 + int(win_s * fs)]
    E = np.abs(np.fft.rfft(e * np.hanning(len(e)))) ** 2
    fe = np.fft.rfftfreq(len(e), 1 / fs)
    lo = E[fe <= 700].sum()
    return {
        "above_700_db": float(10 * np.log10(E[fe > 700].sum() / lo)),
        "above_2k_db": float(10 * np.log10(E[fe > 2000].sum() / lo)),
    }


def describe(x: np.ndarray, fs: int, f1: float | None = None) -> dict:
    f = f1 or principal(x, fs)
    return {
        "principal_hz": f,
        "partials": partials(x, fs, f),
        "glide_cents": glide_cents(x, fs, f),
        "attack": attack_top(x, fs),
    }
