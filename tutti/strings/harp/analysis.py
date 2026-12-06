"""The harp analyser: one note's features, read the same way from the references and from the
model's renders (docs/strings/HARP_REFERENCE_ANALYSIS_HANDOFF.md, step 1).

Per note:

- **the partials**: peaks of a long window's spectrum, found in turn (n = 1, 2, ...), each
  predicted from the stiff string's law f_n = n f_1 sqrt(1 + B n^2) fitted to the ones already
  found; f_1 and B fitted to all of them at the end;
- **each partial's envelope**: a heterodyne done in the frequency domain (the note's spectrum,
  the bins within +-W of f_n, a cos^2 window, shifted to zero and inverse-transformed at a low
  rate). W = min(0.5 f_1, 50 Hz): a neighbour partial lies outside the band. A many-channel
  recording (TU Berlin's 32 microphones) is averaged in **energy**, channel by channel: a sum of
  the pressures would cancel the high partials (the microphones see the harp at different
  distances, so their phases differ);
- from the envelope:
  - the onset level (the rms amplitude over the first max(50 ms, 1.5 / W));
  - the levels in time slices;
  - the decay rate sigma (1/s, amplitude) fitted between the peak and the floor + 10 dB, with
    an early and a late slope (a two-segment fit: double decays);
  - the beats (the dominant modulation of the dB envelope around that fit: rate and
    peak-to-peak depth);
  - the glide (the partial's frequency early against late, in cents, from the heterodyne's
    phase);
- **the floor** per partial: the median level of the two bands halfway between partials;
- **the attack**: the share of energy above 2 kHz and the spectral centroid in time slices;
- **the long-term spectrum**: third-octave levels over the first second;
- **the plucking position**: beta fitted to the onset levels' comb (|sin(n pi beta)| on a smooth
  trend in log f).

``synth_note`` and ``synth_room`` make the synthetic notes the analyser is checked on
(tests/strings/test_harp_analysis.py; the accuracy table in reports/strings/harp/reference/).
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field

import numpy as np

from tutti.core.common import rng

DB_PER_NEPER = 20.0 / math.log(10.0)
SLICES_S = ((0.0, 0.05), (0.05, 0.2), (0.2, 0.5), (0.5, 1.0), (1.0, 2.0), (2.0, 4.0))
THIRD_OCTAVES_HZ = 1000.0 * 2.0 ** (np.arange(-17, 14) / 3.0)  # 20 Hz ... 20 kHz
FS_ENV_TARGET = 400.0  # the envelopes' rate (Hz); the band is +-W <= +-50 Hz


# --- the record ---------------------------------------------------------------------------------


def as_channels(x: np.ndarray) -> np.ndarray:
    """(channels, n) from a mono (n,) or a (channels, n) array."""
    x = np.asarray(x, dtype=float)
    return x[None, :] if x.ndim == 1 else x


def envelope_1ms_db(x: np.ndarray, fs: float) -> np.ndarray:
    """The energy-summed 1 ms moving rms in dB, per sample (over all channels)."""
    xc = as_channels(x)
    n = max(int(round(1e-3 * fs)), 1)
    p = (xc * xc).sum(axis=0)
    c = np.concatenate([[0.0], np.cumsum(p)])
    e = (c[n:] - c[:-n]) / n
    return 10 * np.log10(np.maximum(e, 1e-30))


def onset_s(
    x: np.ndarray, fs: float, below_peak_db: float = 20.0, f0: float | None = None
) -> float:
    """The note's onset: the first 1 ms window within ``below_peak_db`` of the loudest one, on the
    signal high-passed at 0.7 f0 (TU Berlin's pp notes carry a room rumble at 50-100 Hz that
    would otherwise set it)."""
    if f0 is not None:
        from scipy import signal

        sos = signal.butter(4, min(max(0.7 * f0, 15.0), 0.4 * fs), "highpass", fs=fs, output="sos")
        x = signal.sosfiltfilt(sos, as_channels(x), axis=1)
    env = envelope_1ms_db(x, fs)
    i = int(np.argmax(env >= env.max() - below_peak_db))
    return i / fs


# --- the partials -------------------------------------------------------------------------------


def _spectrum(xc: np.ndarray, fs: float, t0: float, t1: float, pad: int = 8):
    a, b = int(t0 * fs), min(int(t1 * fs), xc.shape[1])
    seg = xc[:, a:b]
    w = np.hanning(seg.shape[1])
    nfft = 1 << int(math.ceil(math.log2(seg.shape[1] * pad)))
    p = (np.abs(np.fft.rfft(seg * w[None, :], nfft, axis=1)) ** 2).sum(axis=0)
    return np.fft.rfftfreq(nfft, 1 / fs), 10 * np.log10(np.maximum(p, 1e-30))


def _peak_near(fr: np.ndarray, pdb: np.ndarray, f_c: float, half: float):
    """The highest bin within f_c +- half, refined by a parabola; (f, level, prominence dB over the
    band's median)."""
    lo, hi = np.searchsorted(fr, [f_c - half, f_c + half])
    if hi - lo < 5:
        return None
    k = lo + int(np.argmax(pdb[lo:hi]))
    if k <= lo or k >= hi - 1:
        return None  # on the band's edge: no peak inside
    y0, y1, y2 = pdb[k - 1], pdb[k], pdb[k + 1]
    den = y0 - 2 * y1 + y2
    d = 0.5 * (y0 - y2) / den if den < 0 else 0.0
    f = fr[k] + d * (fr[1] - fr[0])
    return float(f), float(y1), float(y1 - np.median(pdb[lo:hi]))


def fit_stiff(n: np.ndarray, f: np.ndarray) -> tuple[float, float]:
    """(f_1, B) of f_n = n f_1 sqrt(1 + B n^2), least squares on (f_n / n)^2 = f_1^2 (1 + B n^2);
    B >= 0."""
    n = np.asarray(n, dtype=float)
    y = (np.asarray(f, dtype=float) / n) ** 2
    if n.size < 3:
        return float(np.sqrt(np.mean(y))), 0.0
    a, b = np.polyfit(n * n, y, 1)[::-1]
    if b < 0:
        return float(np.sqrt(np.mean(y))), 0.0
    return float(np.sqrt(a)), float(b / a)


def find_partials(
    x: np.ndarray,
    fs: float,
    f0_guess: float,
    t_on: float,
    n_max: int = 40,
    f_top: float = 16_000.0,
    min_prominence_db: float = 15.0,
    window_s: float = 1.5,
) -> tuple[float, float, list[tuple[int, float, float]]]:
    """(f_1, B, [(n, f_n, level dB)]): partials found in turn on the spectrum of
    [onset + 20 ms, onset + 20 ms + window]."""
    xc = as_channels(x)
    t1 = min(t_on + 0.02 + window_s, xc.shape[1] / fs)
    fr, pdb = _spectrum(xc, fs, t_on + 0.02, t1)
    # f_1 from a harmonic sum over +-6 % (the references' tunings, A 440-443, the top +48 c)
    cands = f0_guess * np.linspace(0.94, 1.06, 241)
    df = fr[1] - fr[0]

    def score(f1):
        s = 0.0
        for n in range(1, 7):
            k = int(round(n * f1 / df))
            if k + 2 >= pdb.size:
                break
            s += pdb[max(k - 2, 0) : k + 3].max()
        return s

    f1 = float(cands[int(np.argmax([score(c) for c in cands]))])
    b_fit, found, misses = 0.0, [], 0
    for n in range(1, n_max + 1):
        f_pred = n * f1 * math.sqrt(1 + b_fit * n * n)
        if f_pred > min(f_top, 0.45 * fs):
            break
        # wide until B is measurable (8 partials), then the fitted law's neighbourhood
        half = (
            0.25 * f1 if len(found) < 8 else max(0.06 * f1, 0.005 * f_pred, 3.0 * (fr[1] - fr[0]))
        )
        pk = _peak_near(fr, pdb, f_pred, half)
        # a weaker peak is kept where the fitted law puts it (noise seldom lands there)
        on_law = (
            pk is not None
            and len(found) >= 3
            and abs(pk[0] - f_pred) < max(0.03 * f1, 3.0 * (fr[1] - fr[0]))
        )
        need = min_prominence_db - 5.0 if on_law else min_prominence_db
        if pk is None or pk[2] < need:
            misses += 1
            if misses >= 6:
                break
            continue
        misses = 0
        found.append((n, pk[0], pk[1]))
        if len(found) >= 2:
            nn = np.array([p[0] for p in found])
            ff = np.array([p[1] for p in found])
            f1, b_fit = fit_stiff(nn, ff)
    if not found:
        return f1, 0.0, []
    nn = np.array([p[0] for p in found])
    ff = np.array([p[1] for p in found])
    f1, b_fit = fit_stiff(nn, ff)
    return f1, b_fit, found


class Bands:
    """The note's spectrum once; complex envelopes of any band from it."""

    def __init__(self, x: np.ndarray, fs: float):
        xc = as_channels(x)
        self.fs, self.n = fs, xc.shape[1]
        self.nfft = 1 << int(math.ceil(math.log2(self.n + int(0.5 * fs))))  # the wrap padded off
        self.spec = np.fft.rfft(xc, self.nfft, axis=1)

    def band(self, f: float, half_w: float):
        """(t (m,), y (channels, m), f_bin): A cos(2 pi f t + phi) gives |y| = A / 2, y's phase
        advancing at 2 pi (f - f_bin). The band: a cos^2 window of half-width ``half_w``."""
        df = self.fs / self.nfft
        fs_env = max(FS_ENV_TARGET, 4.0 * half_w)
        m = 1 << int(math.ceil(math.log2(self.nfft * fs_env / self.fs)))
        hw = max(int(math.floor(half_w / df)), 1)
        off = np.arange(-hw, hw + 1)
        win = np.cos(0.5 * np.pi * off / (hw + 1)) ** 2
        k0 = int(round(f / df))
        k = k0 + off
        ok = (k > 0) & (k < self.spec.shape[1])
        buf = np.zeros((self.spec.shape[0], m), dtype=complex)
        buf[:, off[ok] % m] = self.spec[:, k[ok]] * win[ok][None, :]
        y = np.fft.ifft(buf, axis=1) * (m / self.nfft)
        t = np.arange(m) * (self.nfft / m) / self.fs
        keep = t < self.n / self.fs
        return t[keep], y[:, keep], k0 * df


def half_width(f1: float, f_n: float) -> float:
    """A partial's band: half the spacing at most; at least 50 Hz (time resolution ~ 1 / W) or 1 %
    of f_n (a glide of 17 cents stays inside)."""
    return min(0.5 * f1, max(50.0, 0.01 * f_n))


# --- one partial's envelope --------------------------------------------------------------------


@dataclass
class Partial:
    n: int
    f_hz: float
    onset_db: float  # the rms amplitude over the onset window (dB re 1, amplitude)
    peak_db: float
    t_peak_s: float  # after the onset
    floor_db: float
    slices_db: list  # the rms amplitude per SLICES_S (nan past the record)
    sigma: float | None  # amplitude decay (1/s) over the fit
    sigma_early: float | None
    sigma_late: float | None
    t_break_s: float | None  # the double decay's crossover (fast = slow; after the onset)
    double: bool
    fit_s: tuple  # the fit's window (after the onset)
    fall_db: float  # the level fallen over the fit
    level0_db: float | None  # the one-line fit's level at the onset (dB re 1)
    rms_db: float  # the one-line fit's rms residual
    beat_hz: float | None
    beat_db: float | None  # peak to peak
    glide_cents: float | None  # early over late (> 0: starts sharp)
    f_early_hz: float | None
    f_late_hz: float | None
    sigma_0_300: float | None = None  # a line over [fit start, + 0.3 s]: the early rate
    sigma_from_1s: float | None = None  # a line over [max(fit start, 1 s), fit end] (>= 0.8 s)


def _line(t, y):
    a = np.polyfit(t, y, 1)
    r = y - np.polyval(a, t)
    return a, float(np.sum(r * r))


def _two_exp_db(p, t):
    l1, s1, l2, s2 = p
    k = math.log(10) / 10
    return np.logaddexp(l1 * k - 2 * s1 * t, l2 * k - 2 * s2 * t) / k


def _two_exp(t, y):
    """Two decays summed in power (two polarizations, a string and a body mode):
    L(t) = 10 log10(P1 e^(-2 s1 t) + P2 e^(-2 s2 t)), least squares in dB.
    (s_fast, s_slow, t_cross (where the two are equal), sse, fit)."""
    from scipy.optimize import least_squares

    span = t[-1] - t[0]
    a, _ = _line(t, y)
    s0 = max(-a[0] / DB_PER_NEPER, 1e-3)
    best = None
    for f_fast, f_slow, split in ((3.0, 0.4, 0.6), (1.6, 0.5, 0.75), (6.0, 0.6, 0.85)):
        l0 = a[1]
        p0 = [
            l0 + 10 * math.log10(split),
            min(s0 * f_fast, 499.0),  # inside the bounds (a partial decaying > 83 /s)
            l0 + 10 * math.log10(1 - split),
            min(s0 * f_slow, 499.0),
        ]
        r = least_squares(
            lambda p: _two_exp_db(p, t) - y,
            p0,
            bounds=([-400, 0, -400, 0], [400, 500, 400, 500]),
            x_scale=[10, s0, 10, s0],
        )
        sse = float(np.sum(r.fun**2))
        if best is None or sse < best[0]:
            best = (sse, r.x)
    sse, (l1, s1, l2, s2) = best
    if s1 < s2:
        l1, s1, l2, s2 = l2, s2, l1, s1
    t_x = (l1 - l2) * math.log(10) / 10 / (2 * (s1 - s2)) if s1 > s2 else math.inf
    del span
    return float(s1), float(s2), float(t_x), sse, _two_exp_db((l1, s1, l2, s2), t)


def _beat(t, resid, w_band):
    """The dominant modulation of a residual: (rate Hz, peak-to-peak dB, prominence) or None."""
    span = t[-1] - t[0]
    if span < 0.4 or t.size < 32:
        return None
    r = resid - resid.mean()
    w = np.hanning(r.size)
    nfft = 1 << int(math.ceil(math.log2(r.size * 8)))
    dt = t[1] - t[0]
    fr = np.fft.rfftfreq(nfft, dt)
    p = np.abs(np.fft.rfft(r * w, nfft))
    lo, hi = max(2.0 / span, 0.2), min(0.5 * w_band, 25.0)
    sel = (fr >= lo) & (fr <= hi)
    if sel.sum() < 4:
        return None
    k = np.flatnonzero(sel)[int(np.argmax(p[sel]))]
    f = float(fr[k])
    a = np.stack([np.cos(2 * np.pi * f * t), np.sin(2 * np.pi * f * t)], axis=1)
    c, *_ = np.linalg.lstsq(a, r, rcond=None)
    depth = 2.0 * float(np.hypot(*c))
    prom = float(p[k] / (np.median(p[sel]) + 1e-30))
    return f, depth, prom


def partial_features(
    t: np.ndarray,
    y: np.ndarray,
    f_bin: float,
    n: int,
    f_hz: float,
    floor_db: float,
    t_on: float,
    half_w: float,
    t_end_rec: float,
) -> Partial:
    """One partial's features from its complex envelopes ``y`` (channels, m)."""
    pw = (np.abs(y) ** 2).sum(axis=0) / y.shape[0]  # energy average over channels
    amp_db = 10 * np.log10(np.maximum(4 * pw, 1e-30))  # 2|y| is the amplitude
    dt = t[1] - t[0]
    rel = t - t_on
    settle = max(1.5 / half_w, 0.01)
    w_on = max(0.05, settle)
    on = (rel >= 0) & (rel < w_on)
    onset_db = 10 * np.log10(max(np.mean(4 * pw[on]) if on.any() else 1e-30, 1e-30))
    early = (rel >= 0) & (rel < 0.3)
    k_pk = np.flatnonzero(early)[int(np.argmax(amp_db[early]))] if early.any() else 0
    peak_db, t_peak = float(amp_db[k_pk]), float(rel[k_pk])
    slices = []
    for a, b in SLICES_S:
        s = (rel >= a) & (rel < b)
        full = t_on + b <= t_end_rec - settle
        slices.append(
            float(10 * np.log10(max(np.mean(4 * pw[s]), 1e-30))) if s.any() and full else None
        )
    # the decay fit: from max(peak, onset + settle) to the floor + 10 dB or the record's end
    t_a = max(t_peak, settle)
    smooth = np.convolve(amp_db, np.ones(5) / 5, mode="same")
    after = rel >= t_a
    below = after & (smooth < floor_db + 10.0)
    t_b = float(rel[np.argmax(below)]) if below.any() else float(t_end_rec - t_on - settle)
    sel = (rel >= t_a) & (rel <= t_b)
    res = dict(sigma=None, sigma_early=None, sigma_late=None, t_break_s=None, double=False)
    beat_hz = beat_db = None
    fall, rms, level0 = 0.0, float("nan"), None
    if sel.sum() >= 8 and t_b - t_a >= 0.08:
        ts, ys = rel[sel], amp_db[sel]
        a1, sse1 = _line(ts, ys)
        fall = float(-a1[0] * (ts[-1] - ts[0]))
        rms = math.sqrt(sse1 / ts.size)
        res["sigma"] = float(-a1[0] / DB_PER_NEPER)
        level0 = float(a1[1])
        e_sel = ts <= ts[0] + 0.3
        if e_sel.sum() >= 6:
            res["sigma_0_300"] = float(-_line(ts[e_sel], ys[e_sel])[0][0] / DB_PER_NEPER)
        l_sel = ts >= max(ts[0], 1.0)
        if l_sel.sum() >= 8 and ts[-1] - max(ts[0], 1.0) >= 0.8:
            res["sigma_from_1s"] = float(-_line(ts[l_sel], ys[l_sel])[0][0] / DB_PER_NEPER)
        resid = ys - np.polyval(a1, ts)
        if ts.size >= 24 and fall >= 12.0:
            s_fast, s_slow, t_x, sse2, fit2 = _two_exp(ts, ys)
            inside = ts[0] + 0.1 * (ts[-1] - ts[0]) < t_x < ts[-1] - 0.1 * (ts[-1] - ts[0])
            double = bool(sse2 < 0.5 * sse1 and s_fast > 1.5 * max(s_slow, 1e-6) and inside)
            if double:
                res.update(sigma_early=s_fast, sigma_late=s_slow, t_break_s=t_x, double=True)
                resid = ys - fit2
        bt = _beat(ts, resid, half_w)
        if bt is not None and bt[1] >= 1.0 and bt[2] >= 4.0:
            beat_hz, beat_db = bt[0], bt[1]
    # the glide: the phase's slope, energy-weighted, the strongest channel
    ch = int(np.argmax((np.abs(y) ** 2).sum(axis=1)))
    ph = np.unwrap(np.angle(y[ch]))
    f_inst = f_bin + np.gradient(ph, dt) / (2 * np.pi)
    wgt = np.abs(y[ch]) ** 2
    glide = f_e = f_l = None
    e_win = (rel >= settle) & (rel < settle + 0.1)
    if res["sigma"] is not None and e_win.any() and t_b - t_a > 0.4:
        l_win = (rel >= max(t_b - 0.5 * (t_b - t_a), settle + 0.3)) & (rel <= t_b)
        if l_win.sum() > 4 and amp_db[e_win].mean() > floor_db + 20:
            f_e = float(np.sum(f_inst[e_win] * wgt[e_win]) / np.sum(wgt[e_win]))
            f_l = float(np.sum(f_inst[l_win] * wgt[l_win]) / np.sum(wgt[l_win]))
            glide = 1200 * math.log2(f_e / f_l)
    return Partial(
        n=n,
        f_hz=f_hz,
        onset_db=float(onset_db),
        peak_db=peak_db,
        t_peak_s=t_peak,
        floor_db=float(floor_db),
        slices_db=slices,
        fit_s=(float(t_a), float(t_b)),
        fall_db=fall,
        level0_db=level0,
        rms_db=rms,
        beat_hz=beat_hz,
        beat_db=beat_db,
        glide_cents=glide,
        f_early_hz=f_e,
        f_late_hz=f_l,
        **res,
    )


# --- the note -----------------------------------------------------------------------------------


@dataclass
class Note:
    fs: float
    f0_guess_hz: float
    onset_s: float
    duration_s: float
    f1_hz: float
    b: float
    partials: list = field(default_factory=list)
    hf_share: dict = field(default_factory=dict)  # slice -> energy share above 2 kHz
    centroid_hz: dict = field(default_factory=dict)  # slice -> spectral centroid
    third_octaves_db: list = field(default_factory=list)  # first second, per THIRD_OCTAVES_HZ
    beta: float | None = None  # the plucking position fitted to the onset comb
    beta_gain_db: float | None = None  # how much the comb improves the smooth fit (rms dB)
    glide_cents: float | None = None  # the median of partials 1-6's glides

    def to_dict(self) -> dict:
        return asdict(self)

    def by_n(self) -> dict:
        return {p.n: p for p in self.partials}


def _attack(xc, fs, t_on):
    hf, cen = {}, {}
    for a, b in ((0.0, 0.03), (0.03, 0.1), (0.1, 0.3), (0.3, 1.0)):
        i0, i1 = int((t_on + a) * fs), int((t_on + b) * fs)
        if i1 > xc.shape[1]:
            continue
        seg = xc[:, i0:i1]
        p = (np.abs(np.fft.rfft(seg * np.hanning(seg.shape[1])[None, :], axis=1)) ** 2).sum(0)
        fr = np.fft.rfftfreq(seg.shape[1], 1 / fs)
        key = f"{int(a * 1e3)}-{int(b * 1e3)}ms"
        hf[key] = float(p[fr >= 2000].sum() / max(p.sum(), 1e-30))
        cen[key] = float((fr * p).sum() / max(p.sum(), 1e-30))
    return hf, cen


def _third_octaves(xc, fs, t_on, dur=1.0):
    i0, i1 = int(t_on * fs), min(int((t_on + dur) * fs), xc.shape[1])
    seg = xc[:, i0:i1]
    p = (np.abs(np.fft.rfft(seg, axis=1)) ** 2).sum(0) / xc.shape[0]
    fr = np.fft.rfftfreq(seg.shape[1], 1 / fs)
    out = []
    for fc in THIRD_OCTAVES_HZ:
        s = (fr >= fc * 2 ** (-1 / 6)) & (fr < fc * 2 ** (1 / 6))
        out.append(float(10 * np.log10(max(p[s].sum(), 1e-30))) if s.any() else None)
    return out


def fit_beta(n: np.ndarray, level_db: np.ndarray, f_hz: np.ndarray):
    """The plucking position from the onset levels' comb: level = 20 log|sin(n pi beta)| + a
    quadratic in log f; beta on 0.08-0.5. (beta, the rms improvement over the quadratic alone)."""
    if n.size < 8:
        return None, None
    lf = np.log(f_hz)
    a0 = np.stack([np.ones_like(lf), lf, lf * lf], axis=1)

    def resid(comb):
        y = level_db - comb
        c, *_ = np.linalg.lstsq(a0, y, rcond=None)
        r = y - a0 @ c
        return float(np.sqrt(np.mean(r * r)))

    base = resid(np.zeros_like(lf))
    betas = np.linspace(0.08, 0.5, 421)
    rs = [
        resid(20 * np.log10(np.maximum(np.abs(np.sin(n * np.pi * b)), 10 ** (-40 / 20))))
        for b in betas
    ]
    k = int(np.argmin(rs))
    return float(betas[k]), float(base - rs[k])


def _partials_onset(xc, fs, bands, f1, found, t_first):
    """The pluck's onset from the partials' own energy (a click or a placement before the pluck
    can set the broadband onset): the first point of partials 1-6's summed envelope within 12 dB
    of its maximum, refined on the high-passed 1 ms envelope (its first crossing of the local
    peak - 20 dB in the 60 ms before)."""
    tot = None
    for _n, f, _l in found[:6]:
        t, y, _ = bands.band(f, half_width(f1, f))
        pw = (np.abs(y) ** 2).sum(axis=0)
        grid = np.arange(0.0, xc.shape[1] / fs, 0.002)
        pw = np.interp(grid, t, pw)
        tot = pw if tot is None else tot + pw
    db = 10 * np.log10(np.maximum(tot, 1e-30))
    t_c = float(grid[int(np.argmax(db >= db.max() - 12.0))])
    if t_c <= t_first + 0.03:
        return t_first
    from scipy import signal

    sos = signal.butter(4, min(max(0.7 * f1, 15.0), 0.4 * fs), "highpass", fs=fs, output="sos")
    a, b = max(int((t_c - 0.06) * fs), 0), min(int((t_c + 0.03) * fs), xc.shape[1])
    seg = signal.sosfiltfilt(sos, xc[:, max(a - 4096, 0) : b], axis=1)[:, a - max(a - 4096, 0) :]
    env = envelope_1ms_db(seg, fs)
    t_r = (a + int(np.argmax(env >= env.max() - 20.0))) / fs
    # broadband noise louder than the pluck (TU Berlin's pp) moves the refinement far off
    return t_r if abs(t_r - t_c) <= 0.03 else t_c


def analyse(
    x: np.ndarray,
    fs: float,
    f0_guess: float,
    n_max: int = 40,
    f_top: float = 16_000.0,
    t_on: float | None = None,
) -> Note:
    """Every feature of one note (mono or (channels, n), in Pa or any unit)."""
    xc = as_channels(x)
    dur = xc.shape[1] / fs
    auto_onset = t_on is None
    t_on = onset_s(xc, fs, f0=f0_guess) if t_on is None else t_on
    f1, b, found = find_partials(xc, fs, f0_guess, t_on, n_max=n_max, f_top=f_top)
    note = Note(fs=fs, f0_guess_hz=f0_guess, onset_s=t_on, duration_s=dur, f1_hz=f1, b=b)
    note.hf_share, note.centroid_hz = _attack(xc, fs, t_on)
    note.third_octaves_db = _third_octaves(xc, fs, t_on)
    if not found:
        return note
    bands = Bands(xc, fs)
    if auto_onset:
        t_on = _partials_onset(xc, fs, bands, f1, found, t_on)
        note.onset_s = t_on
        note.hf_share, note.centroid_hz = _attack(xc, fs, t_on)
        note.third_octaves_db = _third_octaves(xc, fs, t_on)
    for n, f, _lvl in found:
        w = half_width(f1, f)
        t, y, f_bin = bands.band(f, w)
        # the floor: the bands halfway to the neighbours, half as wide (+3 dB for the partial's
        # band), their mean in dB (the noise interpolated at the partial; TU Berlin's pp rumble
        # makes the low side much louder than the high one)
        sides = []
        for f_side in (f - 0.5 * f1, f + 0.5 * f1):
            if f_side < 5.0:
                continue
            tf, yf, _ = bands.band(f_side, 0.5 * w)
            pf = (np.abs(yf) ** 2).sum(axis=0) / yf.shape[0]
            sides.append(float(10 * np.log10(max(8 * np.median(pf[tf >= t_on]), 1e-30))))
        floor = float(np.mean(sides))
        p = partial_features(t, y, f_bin, n, f, floor, t_on, w, dur)
        if p.onset_db > p.floor_db + 6.0:
            note.partials.append(p)
    if note.partials:
        nn = np.array([p.n for p in note.partials])
        lv = np.array([p.onset_db for p in note.partials])
        fn = np.array([p.f_hz for p in note.partials])
        ok = lv > np.array([p.floor_db for p in note.partials]) + 10
        note.beta, note.beta_gain_db = fit_beta(nn[ok], lv[ok], fn[ok])
        gl = [p.glide_cents for p in note.partials[:6] if p.glide_cents is not None]
        note.glide_cents = float(np.median(gl)) if gl else None
    return note


# --- synthetic notes and rooms (the analyser's checks) -----------------------------------------


@dataclass(frozen=True)
class SynthPartial:
    n: int
    level_db: float  # amplitude at t = 0 (dB re 1)
    sigma: float  # amplitude decay (1/s)
    beat_df_hz: float = 0.0  # a second component this far above (the polarizations' split)
    beat_ratio: float = 0.0  # its amplitude over the first's
    sigma2: float | None = None  # a slower second decay (double decay), mixed at ``mix2``
    mix2: float = 0.0


def synth_note(
    f1: float,
    b: float,
    partials: list[SynthPartial],
    fs: float = 48_000.0,
    seconds: float = 4.0,
    pre_s: float = 0.1,
    glide_cents: float = 0.0,
    glide_tau_s: float = 0.15,
    noise_db: float = -200.0,
    seed: int = 0,
) -> np.ndarray:
    """A plucked note with known values: partials f_n = n f1 sqrt(1 + b n^2) (times a glide
    glide_cents exp(-t / tau) that starts sharp), each a decaying cosine; optional beats (a second
    component), double decays and white noise at ``noise_db`` (rms, dB re 1)."""
    n_s = int(seconds * fs)
    t = np.arange(n_s) / fs - pre_s
    tt = np.maximum(t, 0.0)
    on = t >= 0
    g = rng(seed, "synth_note")
    x = np.zeros(n_s)
    # the glide's phase: integral of f (1 + c exp(-t/tau)) with c in ratio
    c = 2 ** (glide_cents / 1200) - 1
    for p in partials:
        fn = p.n * f1 * math.sqrt(1 + b * p.n * p.n)
        ph = 2 * np.pi * fn * (tt + c * glide_tau_s * (1 - np.exp(-tt / glide_tau_s)))
        a = 10 ** (p.level_db / 20)
        env = np.exp(-p.sigma * tt)
        if p.sigma2 is not None:
            env = (1 - p.mix2) * env + p.mix2 * np.exp(-p.sigma2 * tt)
        phi0 = g.uniform(0, 2 * np.pi)
        x += on * a * env * np.cos(ph + phi0)
        if p.beat_ratio > 0:
            x += (
                on
                * a
                * p.beat_ratio
                * env
                * np.cos(ph + 2 * np.pi * p.beat_df_hz * tt + g.uniform(0, 2 * np.pi))
            )
    if noise_db > -150:
        x += 10 ** (noise_db / 20) * g.standard_normal(n_s)
    return x


def synth_room(t60_s: float, fs: float = 48_000.0, seed: int = 0, early: bool = True) -> np.ndarray:
    """A synthetic room's impulse response: the direct sound (1), a few early reflections
    (3-25 ms, 0.3-0.7) and an exponentially decaying noise tail from 10 ms with T60 ``t60_s``,
    its energy 1.5x the direct sound's (a studio a few metres from the harp)."""
    g = rng(seed, f"synth_room_{t60_s}")
    n = int((t60_s * 1.5 + 0.05) * fs)
    h = np.zeros(n)
    h[0] = 1.0
    if early:
        for _ in range(6):
            k = int(g.uniform(0.003, 0.025) * fs)
            h[k] += g.uniform(0.3, 0.7) * g.choice([-1, 1])
    k0 = int(0.010 * fs)
    tail = g.standard_normal(n - k0) * np.exp(-3 * math.log(10) * np.arange(n - k0) / fs / t60_s)
    h[k0:] += tail * math.sqrt(1.5 / np.sum(tail * tail))
    return h


def convolve(x: np.ndarray, h: np.ndarray) -> np.ndarray:
    n = x.size + h.size - 1
    nfft = 1 << int(math.ceil(math.log2(n)))
    return np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(h, nfft), nfft)[: x.size]
