"""The scratch's character (docs/fable/BASS_TONE_FABLE.md, question 3): what lies between the
harmonics in the bassist's E2 and in ours, measured so that the two can be told apart.

A held note's pitch wobbles, so a fixed comb counts a high harmonic's wobble as noise. Each note is
first **warped to a constant pitch** (the fundamental's phase tracked on a strong low harmonic, then
on a higher one; the signal resampled to a whole number of samples per period). In the warped note:

- ``NHR``: the power outside +-0.1 f0 of the harmonics over the power inside, per octave band (the
  fixed comb's, ``bass_note_match.spectrum``, beside it: the difference is the pitch's wobble);
- ``half``: the share of the between-harmonic power that sits within +-0.1 f0 of the half harmonics
  (n + 1/2) f0. Flat noise gives 0.25; more is a period-two motion (every other slip differs: the
  octave below sounding faintly, a rattle);
- ``pulse``: the noise's power over the period (folded on the fundamental's phase): the share of the
  period that holds half of it (0.5: steady hiss; small: a burst once a period) and the depth of its
  once-a-period modulation;
- ``burst``: the noise's power per period, its spread from period to period over what steady noise of
  that bandwidth would give (1: steady; more: the noise comes in events longer than a period);
- ``slope`` and ``peaks``: the noise's spectrum over 1-8 kHz (dB / octave), and how far its strongest
  twelfth-octave stands over the median (a resonance in the noise: a pitch in the scratch);

    OPENBLAS_NUM_THREADS=1 .venv/Scripts/python.exe scripts/strings/fable_bass_noise.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "strings"))
OUT = ROOT / "reports" / "strings" / "bass" / "fable"
OCT = ((250, 500), (500, 1000), (1000, 2000), (2000, 4000), (4000, 8000))
HALF_W = 0.1  # of f0: a harmonic's (and a half harmonic's) window in the warped note


def _band(x: np.ndarray, fs: float, lo: float, hi: float) -> np.ndarray:
    sp = np.fft.rfft(x)
    f = np.fft.rfftfreq(x.size, 1 / fs)
    sp[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(sp, x.size)


def _phase(x: np.ndarray, fs: float, f0: float, k: int) -> np.ndarray:
    """The fundamental's phase from harmonic ``k`` (analytic signal of its band), smoothed."""
    sp = np.fft.fft(x)
    f = np.fft.fftfreq(x.size, 1 / fs)
    sp[(f < (k - 0.35) * f0) | (f > (k + 0.35) * f0)] = 0
    ph = np.unwrap(np.angle(2 * sp_ifft(sp))) / k
    # the wobble slower than ~25 Hz is the pitch; faster is the tracker's noise
    t = np.arange(x.size) / fs
    dev = ph - np.polyval(np.polyfit(t, ph, 1), t)
    sos = signal.butter(2, 25.0, fs=fs, output="sos")
    return ph - dev + signal.sosfiltfilt(sos, dev)


def sp_ifft(sp):
    return np.fft.ifft(sp)


def warp(x: np.ndarray, fs: float, f0: float) -> dict:
    """The note at a constant pitch: ``y`` (``p`` samples a period, ``n_per`` periods), the places
    ``tu`` of its samples (at ``up`` x the rate) in the note upsampled ``up`` x, the pitch's sd in cents."""
    up = 4
    xu = signal.resample_poly(x, up, 1)
    fsu = fs * up
    w = np.abs(np.fft.rfft(x * np.hanning(x.size)))
    fr = np.fft.rfftfreq(x.size, 1 / fs)
    grid = f0 * 2 ** (np.linspace(-60, 60, 241) / 1200)
    f0 = float(
        grid[
            np.argmax(
                [sum(w[np.argmin(np.abs(fr - h * f))] ** 2 for h in range(1, 13)) for f in grid]
            )
        ]
    )
    lv = [w[np.abs(fr - h * f0) < 0.2 * f0].max() for h in range(1, 25)]
    k1 = int(np.argmax(lv[:4])) + 1
    ph = _phase(xu, fsu, f0, k1)
    p = int(round(fs / f0)) * up
    edge = 4  # periods dropped at each end (the band filters' ends)
    n_per = int((ph[-1] - ph[0]) / (2 * np.pi)) - 2 * edge
    tgt = ph[0] + 2 * np.pi * (edge + np.arange(n_per * p) / p)
    tu = np.interp(tgt, ph, np.arange(xu.size))
    y = np.interp(tu, np.arange(xu.size), xu)
    # second pass on the strongest of harmonics 6-24, in the note warped once (a finer ruler)
    k2 = int(np.argmax(lv[5:])) + 6
    if lv[k2 - 1] > 0.02 * max(lv):
        ph2 = _phase(y, fsu, fsu / p, k2)
        n_per -= 2 * edge
        tgt2 = ph2[0] + 2 * np.pi * (edge + np.arange(n_per * p) / p)
        t2 = np.interp(tgt2, ph2, np.arange(y.size))
        tu = np.interp(t2, np.arange(y.size), tu)
        y = np.interp(tu, np.arange(xu.size), xu)
    per = tu[p:] - tu[:-p]  # each period's length in the upsampled note
    cents = 1200 * np.log2(np.median(per) / per)
    return {"y": signal.resample_poly(y, 1, up), "p": p // up, "n_per": n_per, "tu": tu, "up": up,
            "wobble_cents": float(np.std(cents)), "f0": float(fsu / np.median(per)), "n": x.size}  # fmt: skip


def unwarp(z: np.ndarray, w: dict) -> tuple[np.ndarray, slice]:
    """A signal in the warped note's time back at the note's own pitch: (samples, their span in the
    note)."""
    up, tu = w["up"], w["tu"]
    zu = signal.resample_poly(z, up, 1)[: tu.size]
    a, b = int(np.ceil(tu[0] / up)), int(np.floor(tu[-1] / up))
    j = np.arange(a, b) * up
    return np.interp(np.interp(j, tu, np.arange(tu.size)), np.arange(zu.size), zu), slice(a, b)


def split_noise(w: dict):
    """(the harmonics' part, the rest) of a warped note."""
    y, n_per = w["y"], w["n_per"]
    sp = np.fft.rfft(y)
    k = np.arange(sp.size) / n_per
    harm = (np.abs(k - np.round(k)) <= HALF_W) & (np.round(k) >= 1)
    return np.fft.irfft(np.where(harm, sp, 0), y.size), np.fft.irfft(np.where(harm, 0, sp), y.size)


def measures(x: np.ndarray, fs: float, f0_nominal: float) -> dict:
    import bass_note_match as nm

    x = np.asarray(x, dtype=float)
    f0, hb, nb, _, _ = nm.spectrum(x, fs, f0_nominal)
    sel = [np.argmin(np.abs(nm.BANDS - np.sqrt(a * b))) for a, b in OCT]
    fixed = []
    for a, b in OCT:
        m = (nm.BANDS >= a * 0.95) & (nm.BANDS < b * 0.95)
        fixed.append(float(nm._db(nb[m].sum()) - nm._db(hb[m].sum())))
    del sel
    w = warp(x, fs, f0_nominal)
    y, p, n_per, wobble, f0w = w["y"], w["p"], w["n_per"], w["wobble_cents"], w["f0"]
    n = y.size
    sp = np.fft.rfft(y)
    pw = np.abs(sp) ** 2
    k = np.arange(pw.size) / n_per  # in units of f0
    frac = np.abs(k - np.round(k))
    harm = (frac <= HALF_W) & (np.round(k) >= 1)
    half = np.abs(frac - 0.5) <= HALF_W
    f = k * f0w
    out = {"f0": f0w, "wobble_cents": wobble, "nhr_fixed": fixed, "nhr": [], "half": [], "pulse_duty": [],
           "pulse_depth": [], "burst": []}  # fmt: skip
    res = np.fft.irfft(np.where(harm, 0, sp), n)
    for a, b in OCT:
        m = (f >= a) & (f < b)
        noise = pw[m & ~harm].sum() / (1 - 2 * HALF_W)
        out["nhr"].append(float(nm._db(noise) - nm._db(pw[m & harm].sum())))
        out["half"].append(float(pw[m & half].sum() / max(pw[m & ~harm].sum(), 1e-30)))
        r = _band(res, 1.0, a / fs, b / fs)
        e = (r * r).reshape(n_per, p)
        fold = e.mean(axis=0)
        srt = np.sort(fold)[::-1]
        out["pulse_duty"].append(float((np.cumsum(srt) < 0.5 * srt.sum()).mean()))
        out["pulse_depth"].append(
            float(np.abs(np.sum(fold * np.exp(-2j * np.pi * np.arange(p) / p))) / fold.sum())
        )
        per = e.sum(axis=1)
        # steady noise of bandwidth B over a period T: the period's energy has relative sd ~ 1 / sqrt(B T)
        bw = (b - a) * (1 - 2 * HALF_W)
        out["burst"].append(float(np.std(per) / np.mean(per) * np.sqrt(bw / f0w)))
    # the noise's spectrum, twelfth octaves 1-8 kHz
    cs = 1000 * 2 ** (np.arange(0, 37) / 12)
    lv = []
    for c in cs:
        m = (f >= c * 2 ** (-1 / 24)) & (f < c * 2 ** (1 / 24)) & ~harm
        lv.append(nm._db(pw[m].mean()) if m.any() else np.nan)
    lv = np.array(lv)
    ok = np.isfinite(lv)
    c = np.polyfit(np.log2(cs[ok]), lv[ok], 1)
    flat = lv - np.polyval(c, np.log2(cs))
    out["slope_db_oct"] = float(c[0])
    out["peak_db"] = float(np.nanmax(flat) - np.nanmedian(flat))
    out["peak_hz"] = float(cs[np.nanargmax(flat)])
    # where in the period the noise's burst sits against the harmonics' own tick (the flyback):
    # both folded above 2 kHz
    hpart, _ = split_noise(w)
    tick = (_band(hpart, 1.0, 2000 / fs, 8000 / fs) ** 2).reshape(n_per, p).mean(axis=0)
    nfold = (_band(res, 1.0, 2000 / fs, 8000 / fs) ** 2).reshape(n_per, p).mean(axis=0)
    ang = lambda v: np.angle(np.sum(v * np.exp(-2j * np.pi * np.arange(p) / p)))  # noqa: E731
    out["burst_after_tick"] = float(((ang(tick) - ang(nfold)) / (2 * np.pi)) % 1.0)
    # the noise's power over the period (2-8 kHz), the tick at 0, 64 phases, its mean 1
    shift = int(round(-ang(tick) / (2 * np.pi) * p)) % p
    rolled = np.roll(nfold, -shift)
    f64 = np.interp(np.arange(64) / 64 * p, np.arange(p + 1), np.append(rolled, rolled[0]))
    out["fold_2_8k"] = (f64 / f64.mean()).tolist()
    # Kumar's band: the noise at 2.5-5.5 kHz over the note's whole harmonic power
    m = (f >= 2500) & (f < 5500)
    out["noise_2k5_5k5_db"] = float(
        nm._db(pw[m & ~harm].sum() / (1 - 2 * HALF_W)) - nm._db(pw[harm].sum())
    )
    return out


def sources() -> list:
    import bass_note_match as nm
    import soundfile as sf

    from tutti.strings.bass import reference as br

    nmdir = ROOT / "reports" / "strings" / "bass" / "note_match"
    f0 = 440 * 2 ** ((40 - 69) / 12)
    out = [("his E2 in the legato phrase", nm._ref(), 44100.0, f0 * 2 ** (16 / 1200))]
    for name in ("E2_15_mezzo-forte", "E2_1_mezzo-forte", "E2_15_forte", "E2_15_piano"):
        p = br.PHIL / f"double-bass_{name}_arco-normal.mp3"
        if p.exists():
            x, fs = br._load(p)
            a, b = max(br._runs(x, fs, -30.0, 0.2), key=lambda r: r[1] - r[0])
            q = (b - a) // 4
            out.append((f"his single {name}", x[a + q : b - q], fs, f0))
    for ref in ("iowa01", "iowa12"):
        for (s, m), x in br.held_notes(ref, "mf").items():
            if m == 40:
                out.append((f"{ref} E2 mf sul {'EADG'[s]}", np.asarray(x, float), 44100.0, f0))
    for label, p in (("ours today", nmdir / "ours_today.wav"),
                     ("ours matched, thermal (grain 3x)", nmdir / "thermal" / "ours_matched.wav"),
                     ("ours god, thermal", nmdir / "thermal" / "ours_god.wav"),
                     ("ours matched, curve (grain 2x)", nmdir / "ours_matched.wav"),
                     ("ours god, curve", nmdir / "ours_god.wav")):  # fmt: skip
        x, fs = sf.read(p)
        out.append((label, x[int(0.4 * fs) : int(1.4 * fs)], float(fs), f0))
    return out


def show(rows: list) -> None:
    def fmt(v, spec="+5.0f"):
        return " ".join(format(x, spec) for x in v)

    print("octave bands:", " ".join(f"{a}-{b}" for a, b in OCT))
    print(
        f"{'':34} wobble c | NHR fixed comb          | NHR warped              | half-harmonic share (0.25 flat)"
    )
    for name, m in rows:
        print(f"{name:34} {m['wobble_cents']:6.1f}   | {fmt(m['nhr_fixed'])} | {fmt(m['nhr'])} |"
              f" {fmt(m['half'], '5.2f')}")  # fmt: skip
    print(f"\n{'':34} pulse: share of the period holding half the noise | once-a-period depth        |"
          " burst (1 steady)")  # fmt: skip
    for name, m in rows:
        print(f"{name:34} {fmt(m['pulse_duty'], '5.2f')}                 | {fmt(m['pulse_depth'], '5.2f')}"
              f" | {fmt(m['burst'], '5.1f')}")  # fmt: skip
    print(
        f"\n{'':34} noise slope dB/oct | strongest 1/12 oct over median | noise 2.5-5.5 kHz re harmonics | burst after tick (periods)"
    )
    for name, m in rows:
        print(f"{name:34} {m['slope_db_oct']:+7.1f}           | {m['peak_db']:+5.1f} dB at {m['peak_hz']:5.0f} Hz"
              f"           | {m['noise_2k5_5k5_db']:+6.1f} dB | {m['burst_after_tick']:.2f}")  # fmt: skip


def main() -> None:
    rows = []
    for name, x, fs, f0 in sources():
        try:
            rows.append((name, measures(x, fs, f0)))
        except Exception as e:  # a note the tracker can't follow
            print("skipped", name, repr(e))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "noise.json").write_text(json.dumps(rows) + "\n", encoding="utf-8", newline="\n")
    show(rows)


if __name__ == "__main__":
    main()
