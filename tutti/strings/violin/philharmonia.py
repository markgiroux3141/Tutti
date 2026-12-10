"""The Philharmonia Orchestra's violin samples: a real violinist's articulations
(docs/strings/VIOLIN_PLAN.md "Articulations from notation").

The orchestra's free sound samples (web: https://philharmonia.co.uk/audio-sound-samples/, the
"Strings" zip: https://philharmonia-assets.s3-eu-west-1.amazonaws.com/uploads/2020/02/12112005/
Strings.zip), recorded by the orchestra's players; licence: "free to use ... the only
restriction is they must not be sold or made available 'as is'", so they stay in the untracked
``real instrument samples/Philharmonia strings/violin/`` and are only measured here. One violin,
mono mp3 at 44.1 kHz, named ``violin_<note>_<length>_<dynamic>_<technique>.mp3`` (``As4`` = A#4;
lengths 025 / 05 / 1 / 15 seconds, ``long``, ``very-long``, ``phrase``). The techniques measured:
arco-tremolo (pp / mp / mf / ff), arco-major-trill (mp), arco-martele, arco-staccato,
arco-spiccato, arco-sul-ponticello, arco-sul-tasto, natural- / artificial-harmonic, con-sord,
arco-normal. The recording's distance and room are unknown (close, dry-ish): compare shapes and
rates, not absolute levels.

The measures take any mono pressure signal, so the model's takes go through the same functions.

The same zip holds the orchestra's cellist (``Strings/cello/``, extracted beside the violinist's to
``.../Philharmonia strings/cello/``; docs/strings/CELLO_ARTICULATIONS_HANDOFF.md): ``samples`` and
``available`` take the ``instrument``, and the measures an ``instrument`` whose analysis settings
(``ANALYSIS``) suit its range. The violin's are the ones every violin figure was measured with.
The bassist (``instrument="double-bass"``, the folder ``double bass``; docs/strings/
BASS_ARTICULATIONS_HANDOFF.md) likewise: 852 files, C1-G4 (the extension's C1-D#1 too).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy import signal

from tutti.core import reference as wr

SAMPLES = wr.SAMPLES
if not (SAMPLES / "Philharmonia strings").exists():  # a worktree reaches the main checkout's samples
    SAMPLES = SAMPLES.parents[1] / "Tutti Physics Based Instruments" / "real instrument samples"
INSTRUMENTS = ("violin", "viola", "cello", "double-bass")
# a folder named otherwise than its files' prefix (the bassist's: "double bass/double-bass_*.mp3")
FOLDERS = {"double-bass": "double bass"}


def folder(instrument: str = "violin") -> Path:
    return SAMPLES / "Philharmonia strings" / FOLDERS.get(instrument, instrument)


DIR = folder("violin")
_RE = re.compile(r"([a-z-]+)_([A-G]s?\d)_([^_]+)_([^_]+)_(.+)\.mp3$")


@dataclass(frozen=True)
class Analysis:
    """An instrument's analysis settings. ``pad``: the spectra's zero padding (a factor on the
    window's length), so a harmonic's +-3 % band holds bins at the instrument's lowest note (the
    violin's 0.1 s window has 10 Hz bins: G3's band is 11.8 Hz wide, the cello's C2's 3.9 Hz, none);
    ``env_s``: ``tremolo``'s level window; ``art_s``: ``articulated``'s and ``stroke_envelope``'s
    (each at least a period of the lowest note, so the level doesn't ripple at f0: the violin's 5 /
    10 ms over G3's 5.1 ms, the cello's C2 has 15.3 ms); ``harm_cycles``: ``harmonicity``'s window at
    least this many periods of f0 (0: ``win_s`` alone), so the Hann window's main lobe (+-2 / T) fits
    inside the +-3 % bands: the 0.1 s window smears +-20 Hz, wider than a C3's band (+-3.9 Hz), and
    read the cello's clean octave harmonics on C and G as not speaking (CELLO_PLAN.md "Harmonics")."""

    pad: int = 1
    env_s: float = 0.005
    art_s: float = 0.01
    harm_cycles: float = 0.0


ANALYSIS = {
    "violin": Analysis(),
    # design: the bands hold >= 3 bins at C2 (1.25 Hz), the windows a period and a half of C2
    # harm_cycles 100: the main lobe +-2 % of f0 (C3 0.76 s, C4 0.38 s, A5 0.11 s)
    "cello": Analysis(pad=8, env_s=0.02, art_s=0.02, harm_cycles=100.0),
    # the bass's lowest file is C1 (32.7 Hz, the extension; his E1 41.2 Hz): design, as the cello's
    # on C2: the bands hold >= 3 bins at C1 (0.625 Hz in a 1.96 Hz band), the windows 1.3 periods
    # of C1 (30.6 ms), the harmonicity's window 100 periods (C1 3.1 s, E1 2.4 s: most notes are
    # shorter and take one window)
    "double-bass": Analysis(pad=16, env_s=0.04, art_s=0.04, harm_cycles=100.0),
}


@dataclass(frozen=True)
class Sample:
    path: Path
    note: str  # "A#4"
    midi: int
    length: str
    dynamic: str
    technique: str
    instrument: str = "violin"


def available(instrument: str = "violin") -> bool:
    return folder(instrument).exists()


def samples(
    technique: str | None = None, dynamic: str | None = None, instrument: str = "violin"
) -> list[Sample]:
    out = []
    for p in sorted(folder(instrument).glob(f"{instrument}_*.mp3")):
        m = _RE.match(p.name)
        if not m or m.group(1) != instrument:
            continue
        _inst, note, length, dyn, tech = m.groups()
        name = note.replace("s", "#")
        if (technique is None or tech == technique) and (dynamic is None or dyn == dynamic):
            out.append(Sample(p, name, _midi(name), length, dyn, tech, instrument))
    return out


def _midi(name: str) -> int:
    pcs = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
    pc = pcs[name[0]] + (1 if "#" in name else 0)
    return 12 * (int(name[-1]) + 1) + pc


def load(s: Sample) -> tuple[np.ndarray, float]:
    import soundfile as sf

    x, fs = sf.read(s.path)
    x = x if x.ndim == 1 else x.mean(axis=1)
    return x.astype(float), float(fs)


def envelope_db(x: np.ndarray, fs: float, win_s: float = 0.005, hop_s: float = 0.001):
    """(t_s, rms level in dB) on a ``hop_s`` grid over ``win_s`` windows."""
    w, h = max(int(win_s * fs), 1), max(int(hop_s * fs), 1)
    p = np.convolve(x * x, np.ones(w) / w, "same")[::h]
    return np.arange(p.size) * h / fs, 10 * np.log10(np.maximum(p, 1e-20))


def active(t: np.ndarray, db: np.ndarray, below_db: float = 20.0, trim_s: float = 0.15):
    """The span where the level is within ``below_db`` of its 95th percentile, its first and last
    ``trim_s`` left out (the attack and the release)."""
    top = np.percentile(db, 95)
    on = np.flatnonzero(db > top - below_db)
    if on.size == 0:
        return slice(0, 0)
    a, b = t[on[0]] + trim_s, t[on[-1]] - trim_s
    return slice(int(np.searchsorted(t, a)), int(np.searchsorted(t, b)))


def _welch(y: np.ndarray, fs: float, nper: int, pad: int):
    """Welch with the instrument's zero padding (``pad`` 1: scipy's default nfft, the violin's)."""
    if pad == 1:
        return signal.welch(y, fs=fs, nperseg=nper, window="hann")
    return signal.welch(y, fs=fs, nperseg=nper, window="hann", nfft=nper * pad)


def spectrum(
    x: np.ndarray, fs: float, f0: float, n_harm: int = 10, instrument: str = "violin"
) -> dict:
    """A held (or tremolo) note's long-term spectrum over its active span (Welch, 0.1 s Hann
    segments, so vibrato stays within each harmonic's band): ``harm_db`` each harmonic's power
    (+-3 % of n f0) in dB re the first ``n_harm``'s sum; ``floor_db`` the power between harmonics
    (the bands at (n + 1/2) f0, n = 1..8, +-3 %) re the mean harmonic's in those bands' range;
    ``centroid_hz`` the harmonics' power centroid."""
    t, db = envelope_db(x, fs)
    sl = active(t, db)
    i0, i1 = int(t[sl.start] * fs) if sl.stop > sl.start else 0, int(t[max(sl.stop - 1, 0)] * fs)
    y = x[i0:i1]
    nper = min(int(0.1 * fs), y.size)
    if nper < int(0.05 * fs):
        return {}
    f, p = _welch(y, fs, nper, ANALYSIS[instrument].pad)

    def band(fc: float) -> float:
        m = (f > fc * 0.97) & (f < fc * 1.03)
        return float(p[m].sum()) if np.any(m) else 1e-30

    h = np.array([band(k * f0) for k in range(1, n_harm + 1)])
    mid = np.array([band((k + 0.5) * f0) for k in range(1, 9)])
    harm_mid = np.array([band(k * f0) for k in range(1, 10)])
    k = np.arange(1, n_harm + 1) * f0
    return {
        "harm_db": [round(float(v), 2) for v in 10 * np.log10(h / h.sum())],
        "floor_db": round(float(10 * np.log10(mid.mean() / harm_mid.mean())), 2),
        "centroid_hz": round(float(np.sum(k * h) / h.sum()), 1),
    }


OCTAVES_HZ = (250.0, 500.0, 1000.0, 2000.0, 4000.0, 8000.0)


def interharmonic(
    x: np.ndarray,
    fs: float,
    f0: float,
    max_k: int = 25,
    mid: float = 0.2,
    instrument: str = "violin",
) -> dict:
    """Where a held note's noise lies (docs/strings/VIOLIN_PLAN.md "The bow's noise"): over the active
    span (Welch, 0.1 s Hann segments, as ``spectrum``), per octave from each of ``OCTAVES_HZ``, the
    median power density in the middle of the gaps between harmonics (|f / f0 - k - 1/2| <
    ``mid``), as the power in one f0 of bandwidth, in dB re the note's total harmonic power
    (``noise_db``) and re the mean harmonic in that octave (``snr_db``, negative: noise under the
    harmonics). An octave reaching past harmonic ``max_k`` is None (vibrato smears the gaps)."""
    t, db = envelope_db(x, fs)
    sl = active(t, db)
    i0, i1 = int(t[sl.start] * fs) if sl.stop > sl.start else 0, int(t[max(sl.stop - 1, 0)] * fs)
    y = x[i0:i1]
    nper = min(int(0.1 * fs), y.size)
    if nper < int(0.05 * fs):
        return {}
    f, p = _welch(y, fs, nper, ANALYSIS[instrument].pad)
    kk = np.arange(1, int(min(fs / 2, 20000.0) / f0) + 1)
    hp = np.array([float(p[(f > k * f0 * 0.97) & (f < k * f0 * 1.03)].sum()) for k in kk])
    total = float(hp.sum())
    frac = f / f0 - np.floor(f / f0)
    gap = np.abs(frac - 0.5) < mid
    noise, snr = {}, {}
    for lo in OCTAVES_HZ:
        hi = 2 * lo
        key = f"{int(lo)}"
        inb = gap & (f >= max(lo, 0.5 * f0 + f0)) & (f < hi)
        hk = (kk * f0 >= lo) & (kk * f0 < hi)
        if hi / f0 > max_k or not np.any(inb) or not np.any(hk) or hi > fs / 2:
            noise[key], snr[key] = None, None
            continue
        per_f0 = float(np.median(p[inb])) * f0
        noise[key] = round(float(10 * np.log10(per_f0 / total)), 2)
        snr[key] = round(float(10 * np.log10(per_f0 / hp[hk].mean())), 2)
    # the recording's background: the quietest 0.1 s of the file, the same units (None for a take
    # without silence, e.g. a model's anechoic note that starts at once)
    seg = int(0.1 * fs)
    bg = {}
    if x.size > 3 * seg:
        e = np.array([np.mean(x[j : j + seg] ** 2) for j in range(0, x.size - seg, seg // 2)])
        j = int(np.argmin(e)) * (seg // 2)
        fb, pb = signal.welch(x[j : j + seg], fs=fs, nperseg=seg, window="hann")
        for lo in OCTAVES_HZ:
            m = (fb >= lo) & (fb < 2 * lo)
            bg[f"{int(lo)}"] = (
                round(float(10 * np.log10(np.median(pb[m]) * f0 / total + 1e-30)), 2)
                if np.any(m)
                else None
            )
    return {"noise_db": noise, "snr_db": snr, "background_db": bg}


def tremolo(x: np.ndarray, fs: float, band_hz=(4.0, 30.0), instrument: str = "violin") -> dict:
    """A bowed tremolo's stroke rate (strokes a second: the level dips at each reversal, so the
    envelope's modulation peak) and its dips: per stroke, the level's swing (max - min, dB) on a
    5 ms envelope (the instrument's ``env_s``), the median and quartiles; ``mod_db`` the envelope's
    rms deviation (dB)."""
    t, db = envelope_db(x, fs, win_s=ANALYSIS[instrument].env_s)
    sl = active(t, db)
    e = db[sl]
    if e.size < 400:
        return {"rate_hz": float("nan")}
    e = e - signal.savgol_filter(e, min(301, e.size // 2 * 2 - 1), 2)  # the slow dynamic out
    f, pxx = signal.welch(e, fs=1000.0, nperseg=min(1024, e.size), detrend="constant")
    m = (f >= band_hz[0]) & (f <= band_hz[1])
    k = int(np.argmax(pxx[m]))
    rate = float(f[m][k])
    # refine: parabolic on log power
    i = np.flatnonzero(m)[k]
    if 0 < i < f.size - 1:
        a, b, c = np.log(pxx[i - 1 : i + 2] + 1e-30)
        rate += float(0.5 * (a - c) / (a - 2 * b + c + 1e-30) * (f[1] - f[0]))
    per = max(int(round(1000.0 / rate)), 2)
    swings = [float(np.ptp(e[j : j + per])) for j in range(0, e.size - per, per)]
    return {
        "rate_hz": round(rate, 2),
        "swing_db": [round(float(q), 2) for q in np.percentile(swings, (25, 50, 75))],
        "mod_db": round(float(np.std(e)), 2),
        "seconds": round(float(e.size) / 1000.0, 2),
    }


def trill(x: np.ndarray, fs: float, f_main: float, f_aux: float, hop_s: float = 0.002) -> dict:
    """A trill between ``f_main`` and ``f_aux`` (Hz): each note's fundamental band energy (+-1/4
    of the interval), their level difference over time; a note change where it crosses its
    median. ``rate_hz`` notes a second (two per cycle), ``transition_s`` the median 20-80 % time
    of the difference's swing at a change, ``depth_db`` the difference's swing (the median of each
    cycle's max - min)."""
    nper = int(0.03 * fs)
    hop = int(hop_s * fs)
    f, tt, z = signal.stft(x, fs=fs, nperseg=nper, noverlap=nper - hop, nfft=8 * nper)
    p = np.abs(z) ** 2
    half = 0.25 * abs(f_aux - f_main)

    def band(fc: float) -> np.ndarray:
        m = (f > fc - half) & (f < fc + half)
        return 10 * np.log10(p[m].sum(axis=0) + 1e-20)

    d = band(f_aux) - band(f_main)
    tot = 10 * np.log10(p.sum(axis=0) + 1e-20)
    sl = active(tt, tot)
    d = d[sl]
    if d.size < 50:
        return {"rate_hz": float("nan")}
    d = signal.savgol_filter(d, 5, 2)
    mid = np.median(d)
    s = np.sign(d - mid)
    zc = np.flatnonzero(s[1:] * s[:-1] < 0)
    if zc.size < 3:
        return {"rate_hz": float("nan"), "changes": int(zc.size)}
    rate = float((zc.size - 1) / ((zc[-1] - zc[0]) * hop_s))
    lo, hi = np.percentile(d, (10, 90))
    trans = []
    for i in zc:
        j0, j1 = i, i + 1
        up = d[i + 1] > d[i]
        a20 = lo + 0.2 * (hi - lo)
        a80 = lo + 0.8 * (hi - lo)
        while j0 > 0 and ((d[j0] > a20) if up else (d[j0] < a80)):
            j0 -= 1
        while j1 < d.size - 1 and ((d[j1] < a80) if up else (d[j1] > a20)):
            j1 += 1
        trans.append((j1 - j0) * hop_s)
    cyc = max(int(round(2.0 / rate / hop_s)), 2)
    swings = [float(np.ptp(d[j : j + cyc])) for j in range(0, d.size - cyc, cyc)]
    return {
        "rate_hz": round(rate, 2),
        "transition_s": round(float(np.median(trans)), 4),
        "depth_db": round(float(np.median(swings)), 2) if swings else float("nan"),
        "seconds": round(float(d.size) * hop_s, 2),
    }


def _yin(x: np.ndarray, fs: float, starts: np.ndarray, w: int, lo_s: float, hi_s: float):
    """YIN (de Cheveigné & Kawahara, JASA 111, 2002) on frames of ``w`` samples from ``starts``:
    per frame the period (s) where the cumulative mean normalized difference is least within
    [``lo_s``, ``hi_s``] (parabolic), and that minimum (0 periodic .. 1 not)."""
    tmax = int(np.ceil(hi_s * fs)) + 1
    tmin = max(int(np.floor(lo_s * fs)), 1)
    n = 1 << int(np.ceil(np.log2(w + tmax + w)))
    per, aper = np.full(starts.size, np.nan), np.full(starts.size, 1.0)
    for i, c in enumerate(starts):
        seg = x[c : c + w + tmax]
        if seg.size < w + tmax:
            break
        a = seg[:w]
        r = np.fft.irfft(np.conj(np.fft.rfft(a, n)) * np.fft.rfft(seg, n), n)[: tmax + 1]
        cs = np.concatenate([[0.0], np.cumsum(seg * seg)])
        lag = np.arange(tmax + 1)
        d = np.maximum(cs[w] + (cs[w + lag] - cs[lag]) - 2 * r, 0.0)
        d[0] = 0.0
        cm = np.cumsum(d)
        dn = np.ones_like(d)
        dn[1:] = d[1:] * lag[1:] / np.maximum(cm[1:], 1e-30)
        k = tmin + int(np.argmin(dn[tmin:tmax]))
        aper[i] = float(dn[k])
        if 0 < k < tmax:
            y0, y1, y2 = dn[k - 1], dn[k], dn[k + 1]
            den = y0 - 2 * y1 + y2
            k = k + (0.5 * (y0 - y2) / den if den > 0 else 0.0)
        per[i] = k / fs
    return per, aper


def trill_track(
    x: np.ndarray,
    fs: float,
    f_main: float,
    span_st: float = 5.0,
    hop_s: float = 0.002,
    aperiodic: float = 0.35,
) -> dict:
    """``trill`` by the period instead of the fundamentals' bands, for trills whose bands overlap
    (the violin's G3-F#4, every low cello trill: C2-D2 are 8 Hz apart, a 30 ms window's bins
    33 Hz). YIN within ``span_st`` semitones of ``f_main`` on frames of 2.5 periods of the lowest
    pitch searched (a frame blurs a change by its length: compare ``transition_s`` only between
    takes measured alike), frames whose YIN minimum is over ``aperiodic`` left out. The two notes
    are found in the track (two means of its cents), not taken from a file's name (the cellist's
    "F3" major trill sounds G#3-A#3); ``pos`` is each frame's place between them (0 the lower, 1
    the upper), a note change where it crosses 1/2. ``rate_hz`` notes a second, ``transition_s``
    the median 20-80 % time at a change, ``notes_c`` the two notes in cents re ``f_main`` (a
    short trill's frames between them pull the two together), ``frames_ok`` the share of periodic
    frames, ``changes``, ``seconds`` the span read. On the Philharmonia violinist's 21 major trills
    the rate's median 12.3 (the bands' on his clean 13: 12.9)."""
    lo_f, hi_f = f_main * 2 ** (-span_st / 12), f_main * 2 ** (span_st / 12)
    w = int(2.5 * fs / lo_f)
    hop = max(int(hop_s * fs), 1)
    t, db = envelope_db(x, fs)
    sl = active(t, db)
    if sl.stop <= sl.start:
        return {"rate_hz": float("nan")}
    i0, i1 = int(t[sl.start] * fs), int(t[sl.stop - 1] * fs)
    starts = np.arange(i0, max(i1 - w, i0), hop)
    per, aper = _yin(x, fs, starts, w, 1 / hi_f, 1 / lo_f)
    with np.errstate(invalid="ignore", divide="ignore"):
        c = 1200 * np.log2(1 / per / f_main)
    ok = np.isfinite(c) & (aper < aperiodic)
    if ok.sum() < 30:
        return {"rate_hz": float("nan"), "frames_ok": round(float(ok.mean()), 3)}
    v = c[ok]
    a, b = np.percentile(v, 15), np.percentile(v, 85)
    for _ in range(20):
        m = np.abs(v - a) < np.abs(v - b)
        if m.all() or (~m).all():
            break
        a, b = float(v[m].mean()), float(v[~m].mean())
    lo_c, hi_c = min(a, b), max(a, b)
    tt = np.arange(c.size) * hop_s
    pos = np.interp(tt, tt[ok], (v - lo_c) / max(hi_c - lo_c, 1e-9))
    pos = signal.savgol_filter(pos, 5, 2)
    out = {
        "notes_c": [round(lo_c, 1), round(hi_c, 1)],
        "frames_ok": round(float(ok.mean()), 3),
        "seconds": round(float(pos.size) * hop_s, 2),
    }
    s = np.sign(pos - 0.5)
    zc = np.flatnonzero(s[1:] * s[:-1] < 0)
    out["changes"] = int(zc.size)
    if zc.size < 4:  # three changes: two notes' lengths, too few for a rate
        return {"rate_hz": float("nan"), **out}
    rate = float((zc.size - 1) / ((zc[-1] - zc[0]) * hop_s))
    trans = []
    for i in zc:
        up = pos[i + 1] > pos[i]
        j0, j1 = i, i + 1
        while j0 > 0 and ((pos[j0] > 0.2) if up else (pos[j0] < 0.8)):
            j0 -= 1
        while j1 < pos.size - 1 and ((pos[j1] < 0.8) if up else (pos[j1] > 0.2)):
            j1 += 1
        trans.append((j1 - j0) * hop_s)
    return {"rate_hz": round(rate, 2), "transition_s": round(float(np.median(trans)), 4), **out}


def phrase_notes(
    x: np.ndarray,
    fs: float,
    lo_hz: float,
    hi_hz: float,
    hop_s: float = 0.01,
    min_s: float = 0.15,
    gap_s: float = 0.08,
    aperiodic: float = 0.3,
    below_db: float = 30.0,
) -> list[tuple[float, float, int]]:
    """A phrase's notes by their pitch (the Philharmonia cellist's phrase files are melodies, each
    pitch held 0.2-0.8 s): YIN between ``lo_hz`` and ``hi_hz`` every ``hop_s``, frames periodic
    (minimum under ``aperiodic``) and within ``below_db`` of the loudest, rounded to the semitone;
    a run of one semitone, bridging gaps under ``gap_s`` (a tremolo's reversals, a staccato's
    stop), at least ``min_s`` long, is a note: (t0, t1, midi)."""
    w = int(2.2 * fs / lo_hz)
    hop = int(hop_s * fs)
    starts = np.arange(0, max(x.size - w - int(fs / lo_hz) - 2, 0), hop)
    if starts.size == 0:
        return []
    per, aper = _yin(x, fs, starts, w, 1 / hi_hz, 1 / lo_hz)
    t, db = envelope_db(x, fs, win_s=0.02, hop_s=hop_s)
    lv = np.interp(starts / fs + 0.5 * w / fs, t, db)
    ok = (aper < aperiodic) & np.isfinite(per) & (lv > np.percentile(db, 99) - below_db)
    with np.errstate(invalid="ignore", divide="ignore"):
        mid = np.where(ok, np.round(69 + 12 * np.log2(1 / per / 440.0)), -1).astype(int)
    tt = starts / fs + 0.5 * w / fs
    notes: list[list] = []
    for i in np.flatnonzero(ok):
        if notes and notes[-1][2] == mid[i] and tt[i] - notes[-1][1] <= gap_s + hop_s:
            notes[-1][1] = tt[i]
        else:
            notes.append([tt[i], tt[i], int(mid[i])])
    return [(round(a, 3), round(b + hop_s, 3), m) for a, b, m in notes if b + hop_s - a >= min_s]


def articulated(
    x: np.ndarray,
    fs: float,
    rise_db: float = 10.0,
    min_gap_s: float = 0.12,
    instrument: str = "violin",
) -> dict:
    """Repeated articulated notes (staccato, martelé, détaché): onsets where the 10 ms level (the
    instrument's ``art_s``) rises ``rise_db`` within 40 ms from a local minimum; per note but the
    last (to the next onset): ``ioi_s``, ``attack_s`` (onset to 3 dB under the note's peak),
    ``fall10_s`` (the peak to 10 dB under it), ``end_db`` (the level just before the next onset re
    the peak). Medians over the notes and the count."""
    t, db = envelope_db(x, fs, win_s=ANALYSIS[instrument].art_s, hop_s=0.002)
    hop = t[1] - t[0]
    w = int(0.04 / hop)
    ons = []
    i = w
    while i < db.size:
        lo = int(np.argmin(db[i - w : i])) + i - w
        if db[i] - db[lo] >= rise_db and db[i] > np.percentile(db, 99) - 30:
            ons.append(lo)
            i = lo + int(min_gap_s / hop)
            continue
        i += 1
    rows = []
    for a, b in zip(ons[:-1], ons[1:], strict=False):
        seg = db[a:b]
        k = int(np.argmax(seg))
        pk = seg[k]
        att = int(np.flatnonzero(seg >= pk - 3)[0])
        below = np.flatnonzero(seg[k:] < pk - 10)
        rows.append(
            {
                "ioi_s": (b - a) * hop,
                "attack_s": att * hop,
                "fall10_s": (below[0] if below.size else seg.size - k) * hop,
                "end_db": float(np.min(seg[-int(0.02 / hop) :]) - pk),
            }
        )
    if not rows:
        return {"notes": 0}
    return {
        "notes": len(rows),
        **{k: round(float(np.median([r[k] for r in rows])), 3) for k in rows[0]},
    }


THIRDS_HZ = (
    250,
    315,
    400,
    500,
    630,
    800,
    1000,
    1250,
    1600,
    2000,
    2500,
    3150,
    4000,
    5000,
    6300,
    8000,
    10000,
)


def thirds(x: np.ndarray, fs: float) -> dict:
    """Third-octave levels over the active span (``active``), dB re the summed power in 400-1250
    Hz (docs/strings/VIOLIN_HANDOFF.md: compare held notes by energy, not by a mean of band dB)."""
    t, db = envelope_db(x, fs)
    sl = active(t, db)
    i0, i1 = (
        (int(t[sl.start] * fs), int(t[max(sl.stop - 1, 0)] * fs)) if sl.stop > sl.start else (0, 0)
    )
    y = x[i0:i1] if i1 - i0 > int(0.2 * fs) else x
    f, p = signal.welch(y - y.mean(), fs, nperseg=min(4096, y.size))
    ref = p[(f >= 400 / 2 ** (1 / 6)) & (f < 1250 * 2 ** (1 / 6))].sum()
    out = {}
    for c in THIRDS_HZ:
        m = (f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))
        out[c] = round(float(10 * np.log10(max(p[m].sum(), 1e-30) / max(ref, 1e-30))), 2)
    return out


def pitch_hz(x: np.ndarray, fs: float, guess_hz: float) -> float:
    """The strongest spectral peak within a semitone of ``guess_hz`` over the active span (a
    sample's sounding pitch check: a file whose peak there is weak is off its name)."""
    t, db = envelope_db(x, fs)
    sl = active(t, db)
    i0, i1 = (
        (int(t[sl.start] * fs), int(t[max(sl.stop - 1, 0)] * fs)) if sl.stop > sl.start else (0, 0)
    )
    y = x[i0:i1] if i1 - i0 > int(0.2 * fs) else x
    f, p = signal.welch(y, fs=fs, nperseg=min(int(0.2 * fs), y.size), nfft=1 << 16)
    m = (f > guess_hz * 2 ** (-1 / 12)) & (f < guess_hz * 2 ** (1 / 12))
    return float(f[m][np.argmax(p[m])])


def harmonicity(
    x: np.ndarray, fs: float, f0: float, win_s: float = 0.1, instrument: str = "violin"
) -> dict:
    """Does a note speak at ``f0``: per ``win_s`` window over the active span, the share of the
    power within +-3 % of k f0 (k = 1..20, below fs / 2.2); ``share`` the median window's,
    ``speaks`` the share of windows above 0.8 whose strongest component is a harmonic of f0. A
    measure of the sound, for notes the bowed string's averaged slip can't judge (a harmonic's
    short segment under the ribbon: docs/strings/VIOLIN_PLAN.md "Harmonics")."""
    t, db = envelope_db(x, fs)
    sl = active(t, db)
    if sl.stop <= sl.start:
        return {"share": float("nan"), "speaks": 0.0}
    i0, i1 = int(t[sl.start] * fs), int(t[sl.stop - 1] * fs)
    w = int(max(win_s, ANALYSIS[instrument].harm_cycles / f0) * fs)
    if ANALYSIS[instrument].harm_cycles:  # one window over a note shorter than that
        w = min(w, max(i1 - i0, 1))
    n = w * ANALYSIS[instrument].pad
    shares, oks = [], []
    for a in range(i0, i1 - w + 1, w):
        y = x[a : a + w]
        sp = np.abs(np.fft.rfft((y - y.mean()) * np.hanning(w), n)) ** 2
        f = np.fft.rfftfreq(n, 1 / fs)
        m = (f > 0.5 * f0) & (f < fs / 2.2)
        hm = np.zeros_like(m)
        for k in range(1, 21):
            hm |= (f > k * f0 * 0.97) & (f < k * f0 * 1.03)
        tot = sp[m].sum()
        if tot <= 0:
            continue
        sh = float(sp[m & hm].sum() / tot)
        j = int(np.argmax(np.where(m, sp, 0.0)))
        shares.append(sh)
        oks.append(sh > 0.8 and bool(hm[j]))
    if not shares:
        return {"share": float("nan"), "speaks": 0.0}
    return {"share": round(float(np.median(shares)), 3), "speaks": round(float(np.mean(oks)), 3)}


def stroke_envelope(
    x: np.ndarray,
    fs: float,
    span_s: float = 0.26,
    rise_db: float = 10.0,
    min_gap_s: float = 0.12,
    instrument: str = "violin",
) -> list[float]:
    """Repeated articulated notes' shape: each note's 10 ms level from its onset (``articulated``'s
    onsets) re its peak, over ``span_s``; the median over the notes on a 10 ms grid (NaN where
    no note reaches). The shoulder and fall a ``fall10_s`` alone can't tell apart."""
    t, db = envelope_db(x, fs, win_s=ANALYSIS[instrument].art_s, hop_s=0.002)
    hop = t[1] - t[0]
    w = int(0.04 / hop)
    ons = []
    i = w
    while i < db.size:
        lo = int(np.argmin(db[i - w : i])) + i - w
        if db[i] - db[lo] >= rise_db and db[i] > np.percentile(db, 99) - 30:
            ons.append(lo)
            i = lo + int(min_gap_s / hop)
            continue
        i += 1
    rows = []
    for a, b in zip(ons[:-1], ons[1:], strict=False):
        seg = db[a:b]
        g = np.full(int(span_s / hop), np.nan)
        n = min(g.size, seg.size)
        g[:n] = seg[:n] - seg.max()
        rows.append(g)
    if not rows:
        return []
    with np.errstate(all="ignore"):
        m = np.nanmedian(np.array(rows), axis=0)
    step = int(round(0.01 / hop))
    return [round(float(v), 2) for v in m[::step]]
