"""How a held bassoon note moves: vibrato and unsteadiness, measured alike on real players and
on our takes (docs/woodwind/BASSOON_PHRASE_PLAYER_HANDOFF.md step 2.1; LEDGER B-229 on).

The measure (``tracks`` then ``wobble``): every harmonic's complex amplitude in a Hann window of
four periods (the neighbours fall on the window's zeros), hopped 5 ms. The pitch is each
harmonic's phase advance between frames, weighted by its power; the level is the harmonics'
power, whole, under 1 kHz and at 1-4 kHz (the bassoon's formant, which is what grows with the
dynamic). A window of four periods smooths what is faster than about a quarter of the note's
frequency: on B flat 1 (58 Hz) the 8-25 Hz band is mostly lost, so every figure is compared
between real and model notes of the same register, measured the same way.

Over a note's steady stretch, per track, the variance in three bands of a Hann-tapered
periodogram of the linearly detrended track: slow (0.5-3.5 Hz: the drift), the vibrato band
(3.5-8 Hz) and fast (8-25 Hz: jitter, shimmer). A vibrato is **present** when the stretch is
``MIN_VIB_S`` or longer (a shorter note's spectrum cannot tell a peak from the drift's skirt:
the first bar, a share of the 2-12 Hz variance, called 304 notes a vibrato, 203 of them
shorter than 1.5 s, their rates piled at the band's lower edge, 3.5-4.5 Hz), the pitch's
spectrum has a peak in the vibrato band that stands ``PEAK_RATIO`` times over the density
1.5-3 Hz to either side of it, and that peak swings at least ``MIN_EXTENT_C`` peak to trough
(design: a sine on the drift's red spectrum passes, the drift alone does not; the bar is
printed with the distributions so it can be judged).

    uv run python scripts/woodwind/bassoon_wobble.py selftest
    uv run python scripts/woodwind/bassoon_wobble.py sets [--only TinySOL Bach10 ...] [--jobs 3]
    uv run python scripts/woodwind/bassoon_wobble.py show

Writes reports/woodwind/bassoon/lip_follow/player/real.json.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

OUT = ROOT / "reports/woodwind/bassoon/lip_follow/player"
SAMPLES = ROOT / "real instrument samples"
FS = 48_000
HOP_S = 0.005
WIN_PERIODS = 4
F_TOP_HZ = 5000.0
BANDS = {"slow": (0.5, 3.5), "vib": (3.5, 8.0), "fast": (8.0, 25.0)}
PEAK_RATIO = 4.0
MIN_EXTENT_C = 6.0
MIN_VIB_S = 1.5
SKIP_START_S, SKIP_END_S = 0.15, 0.10  # a note's attack and release are not its steady stretch
MIN_STEADY_S = 0.6
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def midi_of(name: str) -> int:
    m = re.fullmatch(r"([A-G])(#|s|b)?(-?\d)", name)
    pc = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}[m.group(1)]
    pc += {"#": 1, "s": 1, "b": -1, None: 0}[m.group(2)]
    return 12 * (int(m.group(3)) + 1) + pc


def name_of(midi: int) -> str:
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"


def hz(midi: float) -> float:
    return 440.0 * 2 ** ((midi - 69) / 12)


# ---- the tracks ---------------------------------------------------------------------------------


def refine_f0(x: np.ndarray, fs: float, f0: float, span_c: float = 80.0) -> float:
    """The note's own f0 near a guess: the comb (harmonics under 2 kHz) with the most power."""
    n = min(x.size, int(4.0 * fs))
    seg = x[(x.size - n) // 2 : (x.size - n) // 2 + n]
    nfft = 1 << int(math.ceil(math.log2(8 * n)))
    sp = np.abs(np.fft.rfft(seg * np.hanning(n), nfft)) ** 2
    df = fs / nfft
    best, f_best = -1.0, f0
    for c in np.arange(-span_c, span_c + 0.5, 1.0):
        f = f0 * 2 ** (c / 1200)
        k = np.arange(1, int(2000.0 / f) + 1)
        e = float(sp[np.round(k * f / df).astype(int)].sum())
        if e > best:
            best, f_best = e, f
    return f_best


def tracks(x: np.ndarray, fs: float, f0: float, refine: bool = True) -> dict:
    """A held note's tracks every HOP_S: ``t`` (s), ``cents`` (re the note's median), ``f0_hz``
    (the median), ``level_db`` (the harmonics to F_TOP_HZ), ``low_db`` (under 1 kHz), ``up_db``
    (1-4 kHz)."""
    x = np.asarray(x, float)
    if refine:
        f0 = refine_f0(x, fs, f0)
    n_win = int(round(WIN_PERIODS * fs / f0))
    hop = int(round(HOP_S * fs))
    m = (x.size - n_win) // hop
    if m < 8:
        return {}
    idx = np.arange(n_win)[None, :] + hop * np.arange(m)[:, None]
    w = np.hanning(n_win)
    kmax = max(int(min(F_TOP_HZ, 0.45 * fs) / f0), 1)
    k = np.arange(1, kmax + 1)
    fb = WIN_PERIODS * k * fs / n_win  # bin 4k: harmonic k of the window's own f0
    ph = np.exp(-2j * np.pi * np.outer(np.arange(n_win), fb / fs))
    z = (x[idx] * w) @ ph  # (frames, harmonics)
    p = np.abs(z) ** 2
    adv = np.angle(z[1:] * np.conj(z[:-1]))
    exp = 2 * np.pi * fb * hop / fs
    d = np.angle(np.exp(1j * (adv - exp[None, :])))
    f_k = (fb[None, :] + d * fs / (2 * np.pi * hop)) / k[None, :]
    wt = np.sqrt(p[1:] * p[:-1])
    wt = np.where(wt >= 1e-3 * wt.max(axis=1, keepdims=True), wt, 0.0)  # within 30 dB
    f_t = np.sum(wt * f_k, axis=1) / np.maximum(np.sum(wt, axis=1), 1e-300)
    pm = 0.5 * (p[1:] + p[:-1])
    fk = k * f0

    def db(sel) -> np.ndarray:
        return 10 * np.log10(np.maximum(pm[:, sel].sum(axis=1), 1e-30))

    med = float(np.median(f_t))
    return {
        "t": (np.arange(1, m) * hop + n_win / 2 - hop / 2) / fs,
        "cents": 1200 * np.log2(np.maximum(f_t, 1e-9) / med),
        "f0_hz": med,
        "level_db": db(slice(None)),
        "low_db": db(fk < 1000.0) if np.any(fk < 1000.0) else db(slice(0, 1)),
        "up_db": db((fk >= 1000.0) & (fk < 4000.0)),
    }


def _spectrum(v: np.ndarray, rate: float, pad: int = 8) -> tuple[np.ndarray, np.ndarray]:
    """A track's one-sided spectrum (frequencies, complex) with its linear trend removed, Hann
    tapered, scaled so that sum |X|^2 over a band is the variance in it."""
    n = v.size
    t = np.arange(n)
    v = v - np.polyval(np.polyfit(t, v, 1), t)
    w = np.hanning(n)
    nfft = pad * n
    sp = np.fft.rfft(v * w, nfft) * math.sqrt(2.0 / (pad * n * float(np.sum(w * w))))
    return np.fft.rfftfreq(nfft, 1 / rate), sp


def wobble(tr: dict, t0: float | None = None, t1: float | None = None) -> dict | None:
    """The stretch [t0, t1] of a note's tracks (the module's doc). Pitch in cents rms per band
    (``slow_c``, ``vib_c``, ``fast_c``), levels in dB rms (``level_*``, ``up_*``: the 1-4 kHz
    band, ``bright_*``: that band re the part under 1 kHz); the vibrato band's peak: ``rate_hz``,
    ``extent_c`` (peak to trough of a sine with the variance within +-1 Hz of the peak),
    ``prominence``, ``present``; at the peak the level's answer to the pitch: ``level_extent_db``
    and ``up_extent_db`` (peak to trough), ``level_per_c`` / ``up_per_c`` / ``bright_per_c`` (dB
    per cent, signed by the phase's cosine), ``level_phase_deg`` (0: loudest when sharpest)."""
    if not tr:
        return None
    t = tr["t"]
    sel = np.ones(t.size, bool)
    if t0 is not None:
        sel &= t >= t0
    if t1 is not None:
        sel &= t <= t1
    n = int(sel.sum())
    rate = 1.0 / HOP_S
    dur = n / rate
    if dur < MIN_STEADY_S:
        return None
    out: dict = {"dur_s": dur, "f0_hz": tr["f0_hz"]}
    bright = tr["up_db"] - tr["low_db"]
    sps = {}
    for key, v in (("c", tr["cents"]), ("level", tr["level_db"]), ("up", tr["up_db"]),
                   ("bright", bright)):  # fmt: skip
        f, sp = _spectrum(v[sel], rate)
        sps[key] = sp
        p = np.abs(sp) ** 2
        for band, (lo, hi) in BANDS.items():
            if band == "slow" and dur < 1.5:
                continue
            unit = "c" if key == "c" else "db"
            name = f"{band}_c" if key == "c" else f"{key}_{band}_{unit}"
            out[name] = float(np.sqrt(p[(f >= lo) & (f < hi)].sum()))
    p = np.abs(sps["c"]) ** 2
    band = (f >= BANDS["vib"][0]) & (f < BANDS["vib"][1] + 0.5)
    j = int(np.flatnonzero(band)[np.argmax(p[band])])
    near = np.abs(f - f[j]) <= 1.0
    wide = (f >= 2.0) & (f < 12.0)
    var = float(p[near].sum())
    out["rate_hz"] = float(f[j])
    out["extent_c"] = float(2 * math.sqrt(2 * var))
    out["prominence"] = float(var / max(p[wide].sum(), 1e-30))
    out["cycles"] = float(f[j] * dur)
    core = float(np.mean(p[np.abs(f - f[j]) <= 0.4]))
    flanks = []
    for lo, hi in ((f[j] - 3.0, f[j] - 1.5), (f[j] + 1.5, f[j] + 3.0)):
        m = (f >= max(lo, 0.7)) & (f <= hi)
        flanks.append(float(np.mean(p[m])) if m.any() else float("inf"))
    out["peak_ratio"] = float(core / max(max(flanks), 1e-30))
    out["present"] = bool(dur >= MIN_VIB_S and out["peak_ratio"] >= PEAK_RATIO
                          and out["extent_c"] >= MIN_EXTENT_C
                          and BANDS["vib"][0] + 0.2 <= f[j] <= BANDS["vib"][1])  # fmt: skip
    for key in ("level", "up", "bright"):
        cross = np.sum(sps[key][near] * np.conj(sps["c"][near]))
        gain = abs(cross) / max(var, 1e-30)
        phase = float(np.angle(cross))
        own = float(np.sum(np.abs(sps[key][near]) ** 2))
        out[f"{key}_extent_db"] = float(2 * math.sqrt(2 * own))
        out[f"{key}_per_c"] = float(gain * math.cos(phase))
        out[f"{key}_phase_deg"] = math.degrees(phase)
        out[f"{key}_coherence"] = float(abs(cross) ** 2 / max(var * own, 1e-30))
    return out


def onset_s(tr: dict, rate_hz: float, t0: float) -> float | None:
    """How far into a note its vibrato starts (s after the note's start): the start of the first
    stretch, one cycle long or more, where the vibrato band's envelope stays over half its
    median in the note's second half. The track is cut at ``t0`` (the attack's scoop rings the
    band-pass: the first version read every onset as 10 ms) and the cut's first half cycle is
    not trusted."""
    from scipy import signal

    t = tr["t"]
    keep = (t >= t0) & (t <= t[-1] - SKIP_END_S)
    c, t = tr["cents"][keep], t[keep]
    if c.size < 100:
        return None
    sos = signal.butter(2, (max(rate_hz - 1.5, 2.5), rate_hz + 1.5), "bandpass", fs=1 / HOP_S,
                        output="sos")  # fmt: skip
    env = np.abs(signal.hilbert(signal.sosfiltfilt(sos, c - np.median(c))))
    late = env[t >= 0.5 * (t[0] + t[-1])]
    over = env >= 0.5 * np.median(late)
    need = max(int(round(1.0 / (rate_hz * HOP_S))), 1)
    run = 0
    for k, o in enumerate(over):
        run = run + 1 if o else 0
        if run >= need:
            return float(max(t[k - need + 1], t0 + 0.5 / rate_hz))
    return None


# ---- notes in a recording ---------------------------------------------------------------------


def sounding(x: np.ndarray, fs: float, gate_db: float = 30.0) -> tuple[int, int]:
    """The stretch within ``gate_db`` of the file's loud level (first and last sample)."""
    n = int(0.02 * fs)
    e = np.array([np.mean(x[i : i + n] ** 2) for i in range(0, x.size - n, n)])
    on = np.flatnonzero(10 * np.log10(e + 1e-30) > 10 * np.log10(np.percentile(e, 95)) - gate_db)
    if on.size == 0:
        return 0, x.size
    return int(on[0] * n), int((on[-1] + 1) * n)


def find_notes(x: np.ndarray, fs: float, min_s: float = 0.75, gate_db: float = 35.0) -> list:
    """Held notes in a passage: [(midi, t0 s, t1 s)]: runs of frames (0.1 s, hopped 25 ms) whose
    harmonic f0 stays within 60 c of the run's median, at least ``min_s`` long."""
    import bassoon_reed_check as chk

    w, hop = int(0.1 * fs), int(0.025 * fs)
    f0s, lv = [], []
    for i in range(0, x.size - w, hop):
        seg = x[i : i + w] - np.mean(x[i : i + w])
        lv.append(10 * math.log10(float(np.mean(seg * seg)) + 1e-30))
        f0, _ = chk.harmonic_f0(seg, fs, fmin=50.0)
        f0s.append(f0 if math.isfinite(f0) and 50.0 < f0 < 700.0 else np.nan)
    f0s, lv = np.array(f0s), np.array(lv)
    f0s[lv < np.percentile(lv, 95) - gate_db] = np.nan
    semis = 69 + 12 * np.log2(f0s / 440.0)
    out, i = [], 0
    while i < semis.size:
        if not np.isfinite(semis[i]):
            i += 1
            continue
        j = i + 1
        while j < semis.size and np.isfinite(semis[j]) and abs(
                semis[j] - np.median(semis[i:j])) < 0.6:  # fmt: skip
            j += 1
        t0, t1 = i * hop / fs, ((j - 1) * hop + w) / fs
        if t1 - t0 >= min_s:
            out.append((int(round(float(np.median(semis[i:j])))), t0, t1))
        i = j
    return out


def measure_note(x: np.ndarray, fs: float, midi: int, t0: float, t1: float) -> dict | None:
    """One held note of a recording between t0 and t1 (s): its steady stretch's wobble."""
    seg = x[max(int(t0 * fs), 0) : int(t1 * fs)]
    if seg.size < int((MIN_STEADY_S + SKIP_START_S + SKIP_END_S) * fs):
        return None
    tr = tracks(seg, fs, hz(midi))
    if not tr:
        return None
    w = wobble(tr, SKIP_START_S, tr["t"][-1] - SKIP_END_S)
    if w is None:
        return None
    w["cents_off"] = 1200 * math.log2(tr["f0_hz"] / hz(midi))
    lv = tr["level_db"]
    w["level_range_db"] = float(np.percentile(lv, 95) - np.percentile(lv, 5))
    if w["present"]:
        w["onset_s"] = onset_s(tr, w["rate_hz"], SKIP_START_S)
    w.update(midi=midi, note=name_of(midi), t0=t0, t1=t1)
    return w


def _load(path: Path) -> np.ndarray:
    from tutti.woodwind import flute_tone as ft

    return ft.load(path)


def _file(args: tuple) -> list[dict]:
    set_, path, midi, dyn, kind = args
    try:
        x = _load(Path(path))
    except Exception as exc:  # noqa: BLE001 (a file the reader can't open)
        return [{"set": set_, "file": Path(path).name, "error": repr(exc)}]
    rows = []
    if midi is not None:  # one note a file
        i0, i1 = sounding(x, FS)
        notes = [(midi, i0 / FS, i1 / FS)]
    else:
        notes = find_notes(x, FS)
    for m, t0, t1 in notes:
        try:
            w = measure_note(x, FS, m, t0, t1)
        except Exception as exc:  # noqa: BLE001
            rows.append({"set": set_, "file": Path(path).name, "error": repr(exc), "t0": t0})
            continue
        if w:
            rows.append(w | {"set": set_, "file": Path(path).name, "dyn": dyn, "kind": kind})
    return rows


def set_files(only: list[str] | None) -> list[tuple]:
    """Every set's files: (set, path, midi or None, dynamic or None, single / passage)."""
    out = []
    for p in sorted((SAMPLES / "TinySOL bassoon").glob("Bn-ord-*.wav")):
        _, _, note, dyn, *_ = p.stem.split("-")
        out.append(("TinySOL", str(p), midi_of(note), dyn, "single"))
    for p in sorted((SAMPLES / "Philharmonia bassoon/bassoon").glob("*_normal.mp3")):
        _, note, length, dyn, _ = p.stem.split("_")
        if length in ("1", "15", "long", "very-long") and "cresc" not in dyn:
            out.append(("Philharmonia", str(p), midi_of(note), dyn, "single"))
    for p in sorted((SAMPLES / "Iowa MIS bassoon").glob("Bassoon.*.aiff")):
        out.append(("Iowa", str(p), None, p.name.split(".")[1], "single"))
    for p in sorted((SAMPLES / "RWC bassoon/301").glob("*.WAV")):
        out.append(("RWC", str(p), None, {"F": "ff", "M": "mf", "P": "pp"}[p.stem[-1]], "single"))
    for p in sorted((SAMPLES / "Bach10 bassoon").glob("*-bassoon.wav")):
        out.append(("Bach10", str(p), None, None, "passage"))
    for p in sorted((SAMPLES / "PHENICX-Anechoic bassoon/audio").glob("*/*.wav")):
        out.append(("PHENICX", str(p), None, None, "passage"))
    for p in sorted((SAMPLES / "URMP bassoon/Dataset").glob("*/AuSep_*.wav")):
        out.append(("URMP", str(p), None, None, "passage"))
    for p in sorted((SAMPLES / "TU Berlin anechoic Beethoven 8 bassoon").glob("*/anechoic/*.wav")):
        out.append(("TUBerlin", str(p), None, None, "passage"))
    return [o for o in out if not only or o[0] in only]


def register(midi: int) -> str:
    return "A#1-B2" if midi < 48 else "C3-B3" if midi < 60 else "C4 up"


def _med(rows: list[dict], key: str) -> str:
    v = [r[key] for r in rows if r.get(key) is not None]
    if not v:
        return "   -  "
    return f"{np.median(v):6.2f}"


def _iqr(rows: list[dict], key: str) -> str:
    v = [r[key] for r in rows if r.get(key) is not None]
    if not v:
        return "-"
    a, b, c = np.percentile(v, [25, 50, 75])
    return f"{b:.2f} ({a:.2f}-{c:.2f})"


def show(rows: list[dict]) -> None:
    rows = [r for r in rows if "error" not in r]
    print(f"{len(rows)} held notes with a steady stretch of {MIN_STEADY_S} s or more")
    print(f"\nPer set: notes, those of {MIN_VIB_S} s or more, of them with a vibrato (the bar: "
          f"a peak {PEAK_RATIO} x over both flanks, >= {MIN_EXTENT_C} c peak to trough)"
          )  # fmt: skip
    for s in sorted({r["set"] for r in rows}):
        rs = [r for r in rows if r["set"] == s]
        long_ = [r for r in rs if r["dur_s"] >= MIN_VIB_S]
        vl = [r for r in long_ if r["present"]]
        print(f"  {s:13} {len(rs):4d} notes, {len(long_):3d} long, {len(vl):3d} with vibrato")
    vs = [r for r in rows if r["present"]]
    print(f"\nThe notes with a vibrato ({len(vs)}): median (quartiles)")
    for label, rs in [("all", vs)] + [(g, [r for r in vs if register(r["midi"]) == g])
                                      for g in ("A#1-B2", "C3-B3", "C4 up")] + [
            (s, [r for r in vs if r["set"] == s])
            for s in sorted({r["set"] for r in vs})]:  # fmt: skip
        if not rs:
            continue
        print(f"  {label:13} n {len(rs):3d} | rate Hz {_iqr(rs, 'rate_hz')} | pitch c p-t "
              f"{_iqr(rs, 'extent_c')} | level dB p-t {_iqr(rs, 'level_extent_db')} | 1-4 kHz dB "
              f"p-t {_iqr(rs, 'up_extent_db')} | level dB per c {_iqr(rs, 'level_per_c')} | "
              f"1-4 kHz dB per c {_iqr(rs, 'up_per_c')} | bright dB per c "
              f"{_iqr(rs, 'bright_per_c')} | level phase deg {_iqr(rs, 'level_phase_deg')} | "
              f"onset s {_iqr(rs, 'onset_s')}")  # fmt: skip
    print("\nBy the dynamic (sets that name one): long notes, with vibrato, pitch c p-t, level dB "
          "p-t, onset s")  # fmt: skip
    for s in sorted({r["set"] for r in rows if r.get("dyn")}):
        for dyn in ("pp", "mf", "ff"):
            rs = [r for r in rows if r["set"] == s and r.get("dyn") == dyn
                  and r["dur_s"] >= MIN_VIB_S]  # fmt: skip
            vv = [r for r in rs if r["present"]]
            if rs:
                print(f"  {s:13} {dyn} {len(rs):3d} {len(vv):3d} | {_iqr(vv, 'extent_c')} | "
                      f"{_iqr(vv, 'level_extent_db')} | {_iqr(vv, 'onset_s')}")  # fmt: skip
    long_ = [r for r in rows if r["dur_s"] >= MIN_VIB_S and r["set"] not in ("RWC", "TinySOL")]
    print("\nBy the note's length (the sets whose players use vibrato): notes, with vibrato")
    for lo, hi in ((1.5, 2.0), (2.0, 3.0), (3.0, 99.0)):
        rs = [r for r in long_ if lo <= r["dur_s"] < hi]
        print(f"  {lo:.1f}-{hi:.1f} s: {len(rs):3d} {sum(r['present'] for r in rs):3d}")
    st = [r for r in rows if not r["present"] and r["dur_s"] >= MIN_VIB_S]
    print(
        f"\nThe straight notes of {MIN_VIB_S} s or more ({len(st)}): medians. pitch c rms slow / "
        "vibrato band / fast | level dB rms slow / vib / fast | 1-4 kHz dB rms slow / vib / fast"
    )
    groups = [("all", st)]
    for s in sorted({r["set"] for r in st}):
        for g in ("A#1-B2", "C3-B3", "C4 up"):
            sel = [r for r in st if r["set"] == s and register(r["midi"]) == g]
            groups.append((f"{s} {g}", sel))
    for dyn in ("pp", "mf", "ff"):
        sel = [r for r in st if r["set"] == "TinySOL" and r["dyn"] == dyn]
        groups.append((f"TinySOL {dyn}", sel))
    for label, rs in groups:
        if len(rs) < 3:
            continue
        print(f"  {label:22} n {len(rs):3d} | {_med(rs, 'slow_c')} {_med(rs, 'vib_c')} "
              f"{_med(rs, 'fast_c')} | {_med(rs, 'level_slow_db')} {_med(rs, 'level_vib_db')} "
              f"{_med(rs, 'level_fast_db')} | {_med(rs, 'up_slow_db')} {_med(rs, 'up_vib_db')} "
              f"{_med(rs, 'up_fast_db')}")  # fmt: skip


def selftest() -> None:
    """A synthetic note with a known vibrato and jitter through the measure."""
    from tutti.core.common import rng

    g = rng(1, "wobble selftest")
    fs, dur = FS, 3.0
    t = np.arange(int(dur * fs)) / fs
    print("f0 Hz | set: rate Hz, pitch c p-t, level dB p-t, jitter c rms (8-25 Hz) | measured")
    for f0 in (58.27, 130.8, 261.6):
        rate, ext_c, am_db, jit_c = 5.6, 24.0, 2.0, 1.5
        vib = 0.5 * ext_c * np.sin(2 * np.pi * rate * t)
        from scipy import signal

        sos = signal.butter(2, (8.0, 25.0), "bandpass", fs=fs, output="sos")
        j = signal.sosfilt(sos, g.standard_normal(t.size))
        j *= jit_c / np.std(j)
        cents = vib + j
        phase = 2 * np.pi * np.cumsum(f0 * 2 ** (cents / 1200)) / fs
        amp = 10 ** (0.5 * am_db * np.sin(2 * np.pi * rate * t) / 20)
        x = sum(amp * np.sin(k * phase) / k for k in range(1, int(4000 / f0)))
        w = wobble(tracks(x, fs, f0 * 1.01), SKIP_START_S, dur - SKIP_END_S - 0.1)
        print(f"{f0:6.1f} | {rate} {ext_c} {am_db} {jit_c} | {w['rate_hz']:.2f} "
              f"{w['extent_c']:.1f} {w['level_extent_db']:.2f} {w['fast_c']:.2f} | present "
              f"{w['present']} prominence {w['prominence']:.2f} level per c {w['level_per_c']:.3f} "
              f"phase {w['level_phase_deg']:.0f}")  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["selftest", "sets", "show"])
    ap.add_argument("--only", nargs="+", default=None)
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    path = OUT / "real.json"
    if a.cmd == "selftest":
        selftest()
    elif a.cmd == "sets":
        files = set_files(a.only)
        print(f"{len(files)} files", flush=True)
        old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
        keep = [r for r in old if a.only and r["set"] not in a.only]
        with ProcessPoolExecutor(max_workers=a.jobs) as ex:
            rows = [r for rs in ex.map(_file, files, chunksize=4) for r in rs]
        OUT.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(keep + rows, indent=1, default=float), encoding="utf-8",
                        newline="\n")  # fmt: skip
        err = [r for r in rows if "error" in r]
        print(f"{len(rows) - len(err)} notes measured, {len(err)} errors")
        for r in err[:10]:
            print("  ", r)
        show(keep + rows)
    elif a.cmd == "show":
        show(json.loads(path.read_text(encoding="utf-8")))


if __name__ == "__main__":
    main()
