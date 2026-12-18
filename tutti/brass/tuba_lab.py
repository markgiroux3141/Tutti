"""The tuba's bench: the instrument as it is played on the trumpet's and the horn's stack (the
door lip, ``lips.simulate`` in Rust, later the bell by boundary elements), a held note, and the
measures a tuba needs (docs/brass/TUBA_PLAN.md).

Beside ``tuba.py`` (not edited: its fits are cached on its syntax tree). Its fitted bore and
valve loops are this tuba's tube; its engine constants (``tuba.TUBA_ENGINE``: the 29 mm piston
stroke, slower pistons) reach the door lip only inside ``tuba.engine()``, which every call here
enters (TUBA_PLAN.md "T0").

Two measures of the trumpet's and the horn's do not fit a tuba, so they have their own here:

- **The pitch** (``pitch_hz``): ``lip_soft.line_hz`` reads the strongest line from 80 Hz up, and
  ``horn_lab.low_line_hz`` the line near the note when it is within 15 dB of the strongest.
  A tuba's low notes have their fundamental 13-29 dB under the strongest harmonic (Iowa's
  tubist, WOODWIND_PLAN.md "The tuba"), so either would read a right note on its third or
  fourth harmonic. Here the pitch is the autocorrelation's period (YIN's cumulative mean
  normalized difference, Cheveigne & Kawahara, JASA 111, 2002), refined on the strongest
  harmonic of that period's series; ``pitch_check`` gives a second, independent estimate (the
  harmonic comb's best fundamental near the note) to hold it against.
- **The tone** (``tone``): ``reference.tone``'s Welch spectrum has at most 2^15 points (2.9 Hz a
  bin at 96 kHz), and its harmonic windows are +-3 %: at a 35 Hz fundamental that is +-1 Hz,
  which may hold no bin at all. Here the spectrum's resolution follows the note (at least
  ``BINS_PER_F0`` bins between harmonics) and each window holds at least its nearest bin. The
  bands are ``reference.BANDS_HZ``'s with the first from 20 Hz (theirs from 50 Hz leaves a
  tuba's fundamental out).
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from scipy import signal

from tutti.brass import brass, lips, trumpet_lab, tuba
from tutti.brass import lip_soft as ls
from tutti.brass.brass import FS_SIM, hz
from tutti.core import reference as ref

ROOT = Path(__file__).resolve().parents[2]

# --- the references ---------------------------------------------------------------------------

IOWA = ref.TUBA  # a Miraphone 1865U CC (another instrument, a whole tone higher; a hiss floor)
TINYSOL = ref.SAMPLES / "TinySOL tuba"  # Ircam's SOL bass tuba, ordinario, pp / mf / ff


def tinysol_files(dyn: str = "mf") -> dict[int, Path]:
    """TinySOL's bass tuba at a dynamic: concert MIDI -> its file (the first take of a pitch).
    The names are ``BTb-ord-<pitch>-<dyn>-N-<misc>.wav`` (sharps as #, A4 = 440)."""
    out: dict[int, Path] = {}
    for p in sorted(TINYSOL.glob(f"BTb-ord-*-{dyn}-*.wav")):
        name = p.stem.split("-")[2]
        out.setdefault(tuba.midi_of(name), p)
    return out


def sustain(x: np.ndarray, fs: float, top_db: float = -12.0) -> np.ndarray:
    """A recorded note's held part: the middle 60 % of where its envelope (50 ms rms) is within
    ``top_db`` of its peak."""
    hop = int(0.01 * fs)
    w = int(0.05 * fs)
    n = max(1, (x.size - w) // hop)
    env = np.array([np.sqrt(np.mean(x[k * hop : k * hop + w] ** 2)) for k in range(n)])
    db = 20 * np.log10(np.maximum(env, 1e-12) / max(env.max(), 1e-12))
    on = np.flatnonzero(db > top_db)
    if on.size < 3:
        return x
    a, b = on[0] * hop, on[-1] * hop + w
    cut = int(0.2 * (b - a))
    return x[a + cut : b - cut]


def tinysol(midi: int, dyn: str = "mf") -> tuple[np.ndarray, float] | None:
    """A TinySOL note's held part and its rate, or None."""
    import soundfile as sf

    p = tinysol_files(dyn).get(midi)
    if p is None:
        return None
    x, fs = sf.read(p)
    if x.ndim > 1:
        x = x.mean(axis=1)
    return sustain(x, fs), float(fs)


def iowa(dyn: str = "mf") -> dict[int, tuple[np.ndarray, float]]:
    """Iowa's tuba at a dynamic: concert MIDI -> (the held part, 44.1 kHz), the notes found by
    ``reference.notes`` (its run-pairing from the file's end for the low files)."""
    out = {}
    for octave in IOWA.octaves:
        if not (IOWA.root / f"{IOWA.prefix}.{dyn}.{octave}.aiff").exists():
            continue
        for m, seg in ref.notes(dyn, octave, IOWA).items():
            out[m] = (seg, 44100.0)
    return out


# --- the measures -------------------------------------------------------------------------------

PITCH_FMIN_HZ = 18.0  # under the pedal B flat 0 (29 Hz)
PITCH_FMAX_HZ = 700.0
YIN_THRESH = 0.15


def _decimated(x: np.ndarray, fs: float, top_hz: float = 2400.0) -> tuple[np.ndarray, float]:
    """x low-passed and decimated to a rate near 4 x ``top_hz`` (the pitch needs no more, and
    the period's search is quadratic in the rate)."""
    q = max(1, int(fs // (4 * top_hz)))
    if q == 1:
        return np.asarray(x, float), fs
    return signal.decimate(np.asarray(x, float), q, ftype="fir", zero_phase=True), fs / q


def yin_period_hz(x: np.ndarray, fs: float, fmin: float = PITCH_FMIN_HZ,
                  fmax: float = PITCH_FMAX_HZ, thresh: float = YIN_THRESH) -> float:  # fmt: skip
    """The fundamental of a steady stretch by YIN's cumulative mean normalized difference on
    the whole stretch (the first dip under ``thresh``, else the deepest; parabolic)."""
    y, f = _decimated(x, fs)
    y = y - y.mean()
    n = y.size
    lmax = min(int(f / fmin), n // 2)
    lmin = max(2, int(f / fmax))
    nfft = 1 << int(np.ceil(np.log2(2 * n)))
    spec = np.fft.rfft(y, nfft)
    r = np.fft.irfft(spec * np.conj(spec), nfft)[: lmax + 2]
    e = np.cumsum(y**2)
    # d(tau) = sum_{j < n - tau} (y_j - y_{j+tau})^2 = E[0:n-tau] + E[tau:n] - 2 r(tau)
    taus = np.arange(lmax + 2)
    e_head = e[n - 1 - taus]
    e_tail = e[-1] - np.r_[0.0, e[taus[1:] - 1]]
    d = e_head + e_tail - 2 * r
    d[0] = 0.0
    cm = np.cumsum(d[1:])
    dp = np.ones_like(d)
    dp[1:] = d[1:] * np.arange(1, d.size) / np.maximum(cm, 1e-300)
    k = -1
    for t in range(lmin, lmax):
        if dp[t] < thresh:
            while t + 1 < lmax and dp[t + 1] < dp[t]:
                t += 1
            k = t
            break
    if k < 0:
        k = lmin + int(np.argmin(dp[lmin:lmax]))
    a, b, c = dp[k - 1], dp[k], dp[k + 1]
    den = a - 2 * b + c
    off = 0.5 * (a - c) / den if den != 0 else 0.0
    return float(f / (k + off))


def pitch_hz(x: np.ndarray, fs: float) -> float:
    """A steady stretch's pitch: YIN's period, refined on the strongest of its first ten
    harmonics' lines (+-3 %), over that harmonic's number."""
    f0 = yin_period_hz(x, fs)
    sp = np.abs(np.fft.rfft((x - x.mean()) * np.hanning(x.size)))
    fr = np.fft.rfftfreq(x.size, 1 / fs)
    best, kbest = 0.0, 1
    for k in range(1, 11):
        sel = (fr >= 0.97 * k * f0) & (fr <= 1.03 * k * f0)
        if np.any(sel) and sp[sel].max() > best:
            best, kbest = float(sp[sel].max()), k
    return ls.line_hz(x, fs, lo=0.97 * kbest * f0, hi=1.03 * kbest * f0) / kbest


def comb_hz(x: np.ndarray, fs: float, near_hz: float, n_harm: int = 8) -> float:
    """A second estimate, independent of the autocorrelation: the fundamental between 0.75 and
    1.4 x ``near_hz`` whose first ``n_harm`` harmonics carry the most of the spectrum's
    magnitude (a harmonic sum, each harmonic's magnitude in dB over the floor, so a weak
    fundamental counts as little as it is)."""
    sp = np.abs(np.fft.rfft((x - x.mean()) * np.hanning(x.size)))
    fr = np.fft.rfftfreq(x.size, 1 / fs)
    lsp = 20 * np.log10(sp + 1e-12 * sp.max())
    floor = float(np.median(lsp[(fr > 0.5 * near_hz) & (fr < n_harm * 1.5 * near_hz)]))
    cands = near_hz * 2 ** (np.arange(-500, 581, 2) / 1200)
    score = np.zeros(cands.size)
    for k in range(1, n_harm + 1):
        score += np.maximum(np.interp(k * cands, fr, lsp) - floor, 0.0)
    return float(cands[int(np.argmax(score))])


def pitch_check(x: np.ndarray, fs: float, midi: int) -> dict:
    """Both estimates of a stretch's pitch in cents from the note, and whether they agree
    within ``PITCH_AGREE_C``."""
    a = ls.cents(pitch_hz(x, fs), midi)
    b = ls.cents(comb_hz(x, fs, hz(midi)), midi)
    return {"yin_c": round(a, 1), "comb_c": round(b, 1), "agree": abs(a - b) < PITCH_AGREE_C}


PITCH_AGREE_C = 15.0
BINS_PER_F0 = 16
TONE_BANDS_HZ = ((20, 1500), *ref.BANDS_HZ[1:])


def tone(x: np.ndarray, fs: float, f0: float) -> ref.Tone:
    """``reference.tone`` with the resolution a tuba needs: at least ``BINS_PER_F0`` bins
    between harmonics (Welch, Hann, as long a segment as that asks), each harmonic the peak
    within +-3 % of h f0 or its nearest bin, the bands from 20 Hz. ``f0`` is the measured
    pitch (no refinement here: ``pitch_hz`` has done it)."""
    x = np.asarray(x, float) - np.mean(x)
    need = int(2 ** np.ceil(np.log2(BINS_PER_F0 * fs / f0)))
    nper = min(need, 1 << int(np.log2(x.size)))
    f, p = signal.welch(x, fs, nperseg=nper, window="hann")
    df = f[1] - f[0]
    levels = []
    for h in range(1, ref.N_HARMONICS + 1):
        c = h * f0
        half = max(0.03 * c, 0.75 * df)
        w = (f > c - half) & (f < c + half)
        levels.append(p[w].max() if np.any(w) and c < fs / 2 else 1e-30)
    levels = 10 * np.log10(np.maximum(levels, 1e-30))
    total = p[(f >= TONE_BANDS_HZ[0][0]) & (f < TONE_BANDS_HZ[-1][1])].sum()
    share = [p[(f >= lo) & (f < hi)].sum() / max(total, 1e-300) for lo, hi in TONE_BANDS_HZ]
    bands = 10 * np.log10(np.maximum(share, 1e-12))
    sel = (f >= 20) & (f < 16000)
    centroid = float(np.sum(f[sel] * p[sel]) / np.sum(p[sel]) / f0)
    return ref.Tone(levels - levels.max(), np.array(bands), centroid, f0)


def h1_under_db(t: ref.Tone) -> float:
    """The fundamental under the strongest harmonic, dB (0: the fundamental is the strongest)."""
    return float(-t.harmonics_db[0])


def strongest(t: ref.Tone) -> int:
    """The strongest harmonic's number."""
    return int(np.argmax(t.harmonics_db)) + 1


def measure(out: dict, midi: int, t0: float, t1: float | None = None, bands: bool = True) -> dict:
    """``lip_soft.measure`` for the tuba: the same fields, the pitch by ``pitch_hz`` on the
    cup's pressure (with ``pitch_check``'s second estimate), the tone by ``tone``."""
    a = int(t0 * FS_SIM)
    b = None if t1 is None else int(t1 * FS_SIM)
    cup, rad, h = out["mouthpiece"][a:b], out["radiated"][a:b], out["h"][a:b]
    ac = cup - cup.mean()
    rms = float(np.sqrt(np.mean(ac**2)))
    if not (np.all(np.isfinite(cup)) and rms > 50.0):
        return {"speaks": False, "cup_rms_pa": rms if np.isfinite(rms) else float("nan")}
    f = pitch_hz(cup, FS_SIM)
    res = {
        "speaks": True,
        "cents": round(ls.cents(f, midi), 1),
        "comb_c": round(ls.cents(comb_hz(cup, FS_SIM, hz(midi)), midi), 1),
        "closed": round(float(np.mean(h <= 0)), 4),
        "a_max_mm": round(float(h.max() * 1e3), 3),
        "a_mean_mm": round(float(h.mean() * 1e3), 3),
        "cup_db": round(20 * math.log10(rms / 20e-6), 1),
        "rad_db": round(20 * math.log10(max(float(np.std(rad)), 1e-12) / 20e-6), 1),
        "mod_db": round(ls.envelope_mod_db(rad, FS_SIM), 2),
        **ls.steadiness(cup, rad, FS_SIM, f),
    }
    if "swing" in out:
        res["swing_mm"] = round(float(np.max(out["swing"][a:b]) * 1e3), 2)
    if bands:
        t = tone(rad, FS_SIM, f)
        res["h1_under_db"] = round(h1_under_db(t), 1)
        res["strongest"] = strongest(t)
        res["bands_db"] = [round(float(v), 1) for v in t.bands_db]
        res["rad_h_db"] = [round(float(v), 1) for v in t.harmonics_db[:10]]
        res["cup_h_db"] = [round(float(v), 1) for v in tone(cup, FS_SIM, f).harmonics_db[:8]]
    return res


# --- the instrument as played ---------------------------------------------------------------------

# T3.1: the trumpet's wider door lip as it was (its values' sources there)
LIP = trumpet_lab.LIP_WIDE


TUBE = json.loads((ROOT / "config" / "brass" / "tuba_bore.json").read_text(encoding="utf-8"))
BRANCH = tuba.Branch(TUBE["branch"]["length_m"], tuple(TUBE["branch"]["knots_r_m"]),
                     TUBE["branch"]["leadpipe_m"], TUBE["branch"]["valve_section_m"])  # fmt: skip
LOOPS_M = tuple(TUBE["loops_m"])


def tube(slide_m: float = 0.0) -> tuba.Geometry:
    """The tube: the first tuba's bore fitted to the BE994's impedance and its tuned loops, as
    frozen in config/brass/tuba_bore.json (scripts/brass/tuba_tube.py), the main slide at
    ``slide_m``."""
    return tuba.Geometry(branch=BRANCH, loops_m=LOOPS_M, slide_m=slide_m)


# The breath at mf, provisional (T3.1 looks for tubists' measured pressures): the horn's
# players' law (horn_lab: Ebihara & Yoshikawa 2011's two hornists, F3 2.0 kPa, F4 3.25 kPa, a
# power law between) carried down to the tuba's notes. Provisional: model knowledge, an
# extrapolation two octaves under the measured notes.
BREATH_MF_F3_PA = 2.0e3
BREATH_EXP = math.log(3.25 / 2.0) / math.log(2.0)


def breath_mf_pa(midi: int) -> float:
    return BREATH_MF_F3_PA * (hz(midi) / hz(tuba.midi_of("F3"))) ** BREATH_EXP


def valves_of(midi: int, fingers: dict | None = None) -> np.ndarray | None:
    """The valves down for a note (``fingers``: concert MIDI -> the valves, before the chart)."""
    combo = fingers.get(midi) if fingers else None
    if combo is None:
        entry = tuba.CHART.get(midi)
        if entry is None:
            return None
        combo = entry[0]
    v = np.zeros(tuba.N_VALVES)
    for k in combo:
        v[k - 1] = 1.0
    return v


def controls(midi: int, ratio: float, mouth_pa: float, seconds: float,
             fingers: dict | None = None) -> brass.Controls:  # fmt: skip
    """One note tongued at 10 ms and held, the lips' (opening's) resonance ``ratio`` x the
    note, the breath ``mouth_pa``; the tuba's pistons (``tuba.engine``)."""
    valves = valves_of(midi, fingers)
    chart = brass.Chart(tuba.N_VALVES, lambda _m: (valves, ratio * hz(midi)), "tuba lab")
    ev = [brass.Event(0.01, midi, True, 0.5), brass.Event(seconds + 1.0, midi, False)]
    with tuba.engine():
        ctl = brass.perform(chart, ev, seconds, ideal=True)
    ctl.mouth_pa = ctl.mouth_pa / max(float(ctl.mouth_pa.max()), 1e-9) * mouth_pa
    return ctl


def simulate(geo: tuba.Geometry, ctl: brass.Controls, lip: lips.Lip | None = None,
             nl: float = 0.0, radiation=None, engine: str = "rust") -> dict:  # fmt: skip
    """``lips.simulate`` on the tuba's horn with its pistons (inside ``tuba.engine``)."""
    with tuba.engine():
        return lips.simulate(geo.horn(), ctl, lip or LIP, None, nl=nl, radiation=radiation,
                             engine=engine)  # fmt: skip


def held(midi: int, ratio: float, mouth_pa: float | None = None, seconds: float = 2.0,
         geo: tuba.Geometry | None = None, lip: lips.Lip | None = None, nl: float = 0.0,
         radiation=None, keep: bool = False, bands: bool = True,
         fingers: dict | None = None) -> dict:  # fmt: skip
    """One note held (``measure`` over its last 50 %; a tuba speaks slower than a horn)."""
    geo = geo or tube()
    pa = breath_mf_pa(midi) if mouth_pa is None else mouth_pa
    ctl = controls(midi, ratio, pa, seconds, fingers)
    out = simulate(geo, ctl, lip, nl, radiation)
    res = measure(out, midi, 0.5 * seconds, bands=bands)
    res["mouth_pa"] = round(pa, 1)
    if keep:
        res["out"] = out
    return res


def old_tuba() -> tuba.Geometry:
    """The first tuba as built on 2026-11-29: the tube with its breath law, its lips' ratio per
    note and its slide (config/brass/tuba_bore.json's ``first_tuba``)."""
    ft = TUBE["first_tuba"]
    slots = tuple((int(k), v) for k, v in ft["slots"].items())
    breath = {"breath_k_pa_hz": ft["breath_k_pa_hz"], "breath_exp": ft["breath_exp"]}
    return tuba.Geometry(branch=BRANCH, loops_m=LOOPS_M, slide_m=ft["slide_m"], slots=slots,
                         **breath)  # fmt: skip


def old_blow(geo: tuba.Geometry, midi: int, vel: float = 0.5, seconds: float = 2.0,
             engine: str = "rust") -> dict:  # fmt: skip
    """A note of the first tuba (its one-mode lip, its breath law and slots) through
    ``lips.simulate``: brass.py's lip with the tuba's uncapped rest opening
    (``lips.Lip.h_max_m``'s default is the trumpet's cap, fixed at import)."""
    ev = [brass.Event(0.02, midi, True, vel), brass.Event(seconds, midi, False)]
    ctl = tuba.perform(geo, ev, seconds + 0.01, ideal=True)
    old_lip = lips.Lip(h_max_m=tuba.TUBA_ENGINE["LIP_H_MAX_M"])
    with tuba.engine(**geo.constants()):
        return lips.simulate(geo.horn(), ctl, old_lip, None, engine=engine)


__all__ = [
    "BREATH_EXP", "BREATH_MF_F3_PA", "IOWA", "LIP", "TINYSOL", "breath_mf_pa", "comb_hz",
    "controls", "h1_under_db", "held", "iowa", "measure", "old_blow", "old_tuba", "pitch_check",
    "pitch_hz", "simulate", "strongest", "sustain", "tinysol", "tinysol_files", "tone", "tube",
    "valves_of", "yin_period_hz",
]  # fmt: skip
