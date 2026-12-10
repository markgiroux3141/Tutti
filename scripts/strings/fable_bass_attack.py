"""How a note starts (docs/fable/BASS_TONE_FABLE.md "Round 7"): the bassist's single notes
against ours, per band.

    onsets [files]   per note and band: the time from the note's first sound (the 60-250 Hz band
                     30 dB under its held level) to 10 and 3 dB under the held level, and the
                     most the band passes its held level in the first 0.3 s (a hit, a scratch)
    changes [files]  the legato phrase's notes: the most each band passes the note's held level
                     in the 0.15 s after the note's start (the bow change's hit), his and ours
    sweep --set S    a set of bows on the notes each from rest (``fable_bass_phrase.piece_of``),
                     or on the phrase (the sets named "phrase_...": the bow changes)
    render --set S --pick "<label>=<file>"   a sweep's takes written at -20 LUFS (no plate)
    ode              the Ode's takes (round 9), written and measured
    takes8           round 8's checks with the physics relaxed (``magic_start``, ``splice``), from
                     the "model" sweep's audio

    OPENBLAS_NUM_THREADS=1 .venv/Scripts/python.exe scripts/strings/fable_bass_attack.py onsets
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from scipy import signal

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fable_bass_noise as fn  # noqa: E402

OUT = fn.OUT
BANDS = ((60, 250), (250, 1000), (1000, 4000), (4000, 12000))
HOP_S = 0.005


def envelopes(x: np.ndarray, fs: float) -> np.ndarray:
    """The bands' levels (dB), a row per ``HOP_S`` (a 15 ms window; 30 ms in the lowest band)."""
    hop = int(HOP_S * fs)
    rows = []
    for k, (a, b) in enumerate(BANDS):
        y = signal.sosfiltfilt(signal.butter(4, (a, b), "bandpass", fs=fs, output="sos"), x)
        w = (6 if k == 0 else 3) * hop
        rows.append(10 * np.log10(np.convolve(y * y, np.ones(w) / w, "same")[::hop] + 1e-20))
    return np.asarray(rows).T


def onset(x: np.ndarray, fs: float, t_on: float, t_end: float) -> dict:
    """One note between ``t_on`` (its planned start) and ``t_end``: per band the held level (the
    median of the note's 40-80 %), the times from the first sound to 10 and 3 dB under it, and the
    most the band passes it in the first 0.3 s."""
    a = max(int((t_on - 0.1) * fs), 0)
    e = envelopes(x[a : int(t_end * fs)], fs)
    n = e.shape[0]
    i_on = int(0.1 / HOP_S)
    body = e[i_on + int(0.4 * (n - i_on)) : i_on + int(0.8 * (n - i_on))]
    held = np.median(body, axis=0)
    rel = e - held
    first = np.flatnonzero(rel[max(i_on - 10, 0) :, 0] > -30)
    i0 = (first[0] if first.size else 0) + max(i_on - 10, 0)
    out = {
        "t0": a / fs + i0 * HOP_S,
        "t10": [],
        "t3": [],
        "over": [],
        "rel": rel[i0 - 10 : i0 + 120],
    }
    for k in range(len(BANDS)):
        r = rel[i0:, k]
        for key, lv in (("t10", -10.0), ("t3", -3.0)):
            hit = np.flatnonzero(r > lv)
            out[key].append(float(hit[0] * HOP_S * 1e3) if hit.size else np.nan)
        out["over"].append(float(r[: int(0.3 / HOP_S)].max()))
    return out


def alike_at(y: np.ndarray, fs: float, f0: float, t: float) -> float:
    """The period starting at ``t`` against the next one: their correlation at the best lag
    within 4 % of the period."""
    p = fs / f0
    a, n = int(t * fs), int(round(p))
    u = y[a : a + n]
    best = -1.0
    for lag in range(int(p * 0.96), int(p * 1.04) + 1):
        v = y[a + lag : a + lag + n]
        if v.size < n or u.size < n:
            break
        d = np.sqrt((u * u).sum() * (v * v).sum())
        if d > 0:
            best = max(best, float((u * v).sum() / d))
    return best


PER_MS = tuple(range(0, 610, 10))


def start(x: np.ndarray, fs: float, t_on: float, t_end: float, midi: int) -> dict:
    """``onset`` with the start's shape (round 8): "per" the time (ms) from the first sound after
    which neighbouring periods stay alike (under 250 Hz: 0.9; 250 Hz - 1 kHz: 0.8; 1 - 4 kHz: 0.7;
    looked at every 10 ms to 0.6 s), "pre" the 4-12 kHz band's level re its held level in the 40 ms before the
    first sound (the hair heard before the tone; floored at -40 dB), "trace" the three lower
    bands' levels re held every 10 ms of the first 0.2 s (floored at -30 dB)."""
    o = onset(x, fs, t_on, t_end)
    f0 = 440 * 2 ** ((midi - 69) / 12)
    o["per"] = []
    for (a, b), lim in (((30, 250), 0.9), ((250, 1000), 0.8), ((1000, 4000), 0.7)):
        y = signal.sosfiltfilt(signal.butter(4, (a, b), "bandpass", fs=fs, output="sos"), x)
        al = np.array([alike_at(y, fs, f0, o["t0"] + ms / 1e3) for ms in PER_MS])
        bad = np.flatnonzero(al < lim)
        o["per"].append(float(PER_MS[bad[-1]] + 10) if bad.size else 0.0)
    o["pre"] = float(np.maximum(o["rel"][2:10, 3], -40.0).mean())
    o["trace"] = np.maximum(o["rel"][10:51:2, :3], -30.0)
    return o


def notes_of(source: str):
    """(label, samples, rate, [(on, end, midi)]) of "phil" (the bassist's single notes set end to
    end) or a take's file (the scale's or the separate notes' timing by its name)."""
    import fable_bass_phrase as fph
    import soundfile as sf

    if source == "phil":
        x, fs, notes, end = fph.scale_ref()
        ons = [t for t, _ in notes] + [end]
        return "the bassist", x, fs, [(t, t1, m) for (t, m), t1 in zip(notes, ons[1:], strict=True)]
    x, fs = sf.read(OUT / source)
    pc = fph.piece_of("notes" if source.startswith("notes") else "scale")
    ons = [t for t, _ in pc.NOTES] + [pc.END_S]
    return source, x, float(fs), [(t, t1, m) for (t, m), t1 in zip(pc.NOTES, ons[1:], strict=True)]


def changes(x: np.ndarray, fs: float, notes: list, end: float) -> np.ndarray:
    """A legato line's notes: per note and band, the most the band's level passes the note's held
    level (the median of its 40-90 %) from 30 ms before the note's start to 150 ms after it."""
    e = envelopes(x, fs)
    ons = [t for t, _ in notes] + [end]
    out = []
    for t, t1 in zip(ons[:-1], ons[1:], strict=True):
        a, b = int(t / HOP_S), int(t1 / HOP_S)
        held = np.median(e[a + int(0.4 * (b - a)) : a + int(0.9 * (b - a))], axis=0)
        out.append(e[max(a - 6, 0) : a + 30].max(axis=0) - held)
    return np.asarray(out)


def run_changes(files: list[str]) -> None:
    import bass_phil_copy as pc
    import soundfile as sf

    print(
        f"{'the bow changes: over the held level (dB)':50} the median note, 4 bands   | the worst quarter"
    )
    for name in ["phrase_ref.wav", *files]:
        x, fs = sf.read(OUT / name)
        c = changes(x, float(fs), pc.NOTES, pc.END_S)[1:]  # the first note starts from rest
        print(f"{name[:50]:50} " + " ".join(f"{v:+5.1f}" for v in np.median(c, axis=0))
              + "   | " + " ".join(f"{v:+5.1f}" for v in np.percentile(c, 75, axis=0)))  # fmt: skip


def _phrase_job(item) -> tuple:
    import bass_phil_copy as pc
    import fable_bass_bodymap as bm
    import fable_bass_phrase as fph
    import fable_bass_stutter as fs_

    from tutti.core import common

    label, job = item
    r = fph.play({**job, "keep_audio": True})
    fc, g = fs_.shared_curve()
    wav = bm._eq(r["wav"], common.FS, fc, g)
    c = changes(wav, float(common.FS), pc.NOTES, pc.END_S)[1:]
    row = {"over": np.median(c, axis=0).tolist(), "over_q3": np.percentile(c, 75, axis=0).tolist(),
           "flags": [",".join(x["flags"]) for x in r["rows"]],
           "late_ms": [x["late_ms"] for x in r["rows"]]}  # fmt: skip
    return label, row, wav


def run_phrase_sweep(name: str, workers: int) -> None:
    import json
    from concurrent.futures import ProcessPoolExecutor

    import bass_phil_copy as pc
    import soundfile as sf

    x, fs = sf.read(OUT / "phrase_ref.wav")
    c = changes(x, float(fs), pc.NOTES, pc.END_S)[1:]
    jobs = SETS[name]
    with ProcessPoolExecutor(min(workers, len(jobs))) as ex:
        res = list(ex.map(_phrase_job, jobs.items()))
    print(f"{'the bow changes: over the held level (dB)':44} the median note, 4 bands   | the worst quarter"
          "          | notes flagged (of 19)")  # fmt: skip
    print(f"{'his':44} " + " ".join(f"{v:+5.1f}" for v in np.median(c, axis=0))
          + "   | " + " ".join(f"{v:+5.1f}" for v in np.percentile(c, 75, axis=0)))  # fmt: skip
    for label, row, _ in res:
        bad = [k for k, f in enumerate(row["flags"]) if f]
        print(f"{label[:44]:44} " + " ".join(f"{v:+5.1f}" for v in row["over"])
              + "   | " + " ".join(f"{v:+5.1f}" for v in row["over_q3"])
              + f"   | {len(bad)}: " + ", ".join(f"{k} {row['flags'][k]}" for k in bad))  # fmt: skip
    (OUT / f"attack_sweep_{name}.json").write_text(
        json.dumps({label: row for label, row, _ in res}, indent=1) + "\n",
        encoding="utf-8", newline="\n",
    )  # fmt: skip
    np.savez(OUT / f"attack_sweep_{name}_audio.npz", **{label: wav for label, _, wav in res})


def run_onsets(files: list[str]) -> None:
    head = "  ".join(f"{a}-{b}".center(17) for a, b in BANDS)
    print(
        f"{'':30} to -10 / -3 dB (ms), the most over the held level (dB), per band\n{'':30} {head}"
    )
    for src in ["phil", *files]:
        label, x, fs, notes = notes_of(src)
        print(label)
        rows = []
        for t, t1, m in notes:
            o = onset(x, fs, t, t1)
            rows.append([o["t10"], o["t3"], o["over"]])
            print(f"   midi {m:3} first sound {1e3 * (o['t0'] - t):+5.0f} ms".ljust(31) + "  ".join(
                f"{a:5.0f} {b:5.0f} {c:+5.1f}" for a, b, c in zip(o["t10"], o["t3"], o["over"], strict=True)))  # fmt: skip
        r = np.nanmedian(np.asarray(rows), axis=0)
        print("   the median note".ljust(31) + "  ".join(
            f"{a:5.0f} {b:5.0f} {c:+5.1f}" for a, b, c in zip(*r, strict=True)))  # fmt: skip


def _job(item) -> tuple:
    import fable_bass_bodymap as bm
    import fable_bass_depth as fd
    import fable_bass_phrase as fph
    import fable_bass_stutter as fs_

    from tutti.core import common

    label, job = item
    r = fph.play({"piece": "notes", "strokes": None, **job, "keep_audio": True})
    fc, g = fs_.shared_curve()
    wav = bm._eq(r["wav"], common.FS, fc, g)
    pc = fph.piece_of("notes")
    ons = [t for t, _ in pc.NOTES] + [pc.END_S]
    fs = float(common.FS)
    on = [start(wav, fs, t, t1, m) for (t, m), t1 in zip(pc.NOTES, ons[1:], strict=True)]
    sp = [fd.split(wav[int((t + 0.35) * fs) : int(t1 * fs)], fs, 440 * 2 ** ((m - 69) / 12))
          for (t, m), t1 in zip(pc.NOTES, pc.OFFS, strict=True)]  # fmt: skip
    row = {
        key: np.nanmedian([o[key] for o in on], axis=0).tolist() for key in ("t10", "t3", "over")
    }
    row["t3_low"] = [o["t3"][0] for o in on]
    row["per"] = np.median([o["per"] for o in on], axis=0).tolist()
    row["per_low"] = [o["per"][0] for o in on]
    row["pre"] = float(np.median([o["pre"] for o in on]))
    row["trace"] = [o["trace"].tolist() for o in on]
    row["early"] = [(round(x["early"]["up"], 2), round(x["early"]["down"], 2)) for x in r["rows"]]
    row["per_mid"] = [o["per"][1] for o in on]
    row["per_top"] = [o["per"][2] for o in on]
    if "hand_ripple" in r["rows"][0]:
        row["hand_ripple"] = [x["hand_ripple"] for x in r["rows"]]
    row |= {key: np.nanmean([m_[key] for m_ in sp], axis=0).tolist()
            for key in ("harm", "noise", "alike")}  # fmt: skip
    row["per_note"] = [{key: list(m_[key]) for key in ("harm", "noise")} for m_ in sp]
    row["flags"] = [",".join(x["flags"]) for x in r["rows"]]
    row["early_helm"] = [x["early"]["helm"] for x in r["rows"]]
    row["late_helm"] = [x["late"]["helm"] for x in r["rows"]]
    row["bow"] = [(round(x["v"], 3), round(x["n"], 2), round(x["x_mm"], 1)) for x in r["rows"]]
    return label, row, wav


def his() -> dict:
    """The bassist's notes on the sweep's measures."""
    import fable_bass_depth as fd

    _, x, fs, notes = notes_of("phil")
    on = [start(x, fs, t, t1, m) for t, t1, m in notes]
    row = {key: np.nanmedian([o[key] for o in on], axis=0) for key in ("t10", "t3", "over")}
    row["per"] = np.median([o["per"] for o in on], axis=0)
    row["pre"] = float(np.median([o["pre"] for o in on]))
    row["trace"] = [o["trace"] for o in on]
    _, held = fd.notes_of("phil")
    sp = [fd.split(v, f, 440 * 2 ** ((m - 69) / 12)) for v, f, m in held]
    row |= {key: np.nanmean([m_[key] for m_ in sp], axis=0) for key in ("harm", "noise", "alike")}
    row["per_note"] = [{key: list(m_[key]) for key in ("harm", "noise")} for m_ in sp]
    return row


E_NOTES, A_NOTES = (0, 1, 2), (3, 4)  # the scale's notes on the E string and on the A string


def _line(label: str, row: dict, ref: dict | None) -> str:
    def per(key, which, bands):  # a string's notes, a band: the mean of ours less his (or his own)
        v = np.asarray([row["per_note"][k][key] for k in which])[:, bands]
        if ref:
            v = v - np.asarray([ref["per_note"][k][key] for k in which])[:, bands]
        return v.mean(axis=0)

    d = (lambda key: np.subtract(row[key], ref[key])) if ref else (lambda key: np.asarray(row[key]))
    # the first 0.2 s's levels against his same notes' (rms dB over the three lower bands)
    apart = np.median([np.sqrt(np.mean((np.asarray(a) - np.asarray(b)) ** 2))
                       for a, b in zip(row["trace"], (ref or row)["trace"], strict=True)])  # fmt: skip
    return (
        f"{label[:40]:40} " + " ".join(f"{v:4.0f}" for v in row["t3"])
        + "  | " + " ".join(f"{v:4.0f}" for v in row["per"]) + f" {row['pre']:+6.1f} {apart:5.1f}"
        + "  | " + " ".join(f"{v:+5.1f}" for v in row["over"])
        + "  | " + " ".join(f"{v:+5.1f}" for v in (*per("harm", E_NOTES, [4, 5]), *per("noise", E_NOTES, [4, 5])))
        + "  | " + " ".join(f"{v:+5.1f}" for v in (*per("harm", A_NOTES, [4, 5]), *per("noise", A_NOTES, [4, 5])))
        + "  | " + " ".join(f"{v:+5.1f}" for v in d("noise")[6:8])
        + "  | " + " ".join(f"{v:4.2f}" for v in np.asarray(row["alike"])[4:6])
    )  # fmt: skip


def run_sweep(name: str, workers: int) -> None:
    """A set of bows on the notes each from rest. Per bow, the median note's time to 3 dB under
    the held level, the start's shape (``start``) and the most over the held level in the first
    0.3 s (the four bands), then the held note,
    ours less his (dB): the harmonics and the noise at 1k / 2k on the E string's notes and on
    the A string's, the noise at 4k / 8k; neighbouring periods alike at 1k / 2k."""
    import json
    from concurrent.futures import ProcessPoolExecutor

    ref = his()
    jobs = SETS[name]
    with ProcessPoolExecutor(min(workers, len(jobs))) as ex:
        res = list(ex.map(_job, jobs.items()))
    print(
        f"{'':40} to -3 dB (ms), 4 bands | regular from (ms: <250, 250-1k, 1-4k), hair before"
        " the tone (dB), the first 0.2 s apart from his (dB)"
    )
    print(f"{'':40} {'':19} | {'':24} | most over held (dB)     | E: harm 1k 2k, noise 1k 2k"
          " | A: harm 1k 2k, noise 1k 2k | noise 4k 8k | alike 1k 2k | notes")  # fmt: skip
    print(_line("his (the held note: dB re the note)", ref, None))
    for label, row, _ in res:
        slow = sum(v > 150 or not np.isfinite(v) for v in row["t3_low"])
        print(_line(label, row, ref) + f"  | flagged {sum(bool(f) for f in row['flags'])},"
              f" slow {slow}, slips even {sum(h >= 0.9 for h in row['late_helm'])}/5"
              + "  | per note, regular from: "
              + " ".join(f"{a:.0f}/{b:.0f}/{c:.0f}" for a, b, c in
                         zip(row["per_low"], row["per_mid"], row["per_top"], strict=True))
              + ("" if "hand_ripple" not in row else "  | the bow's ripple "
                 + " ".join(f"{100 * v:.0f}" for v in row["hand_ripple"]) + " %"))  # fmt: skip
    (OUT / f"attack_sweep_{name}.json").write_text(
        json.dumps({label: row for label, row, _ in res}, indent=1) + "\n",
        encoding="utf-8", newline="\n",
    )  # fmt: skip
    np.savez(OUT / f"attack_sweep_{name}_audio.npz", **{label: wav for label, _, wav in res})


TRIM_HZ = (500.0, 1000.0, 2000.0, 4000.0, 8000.0)


def trim(x: np.ndarray, ref: np.ndarray, fs: float) -> tuple[np.ndarray, list[float]]:
    """An EQ test, not a model: ``x`` with its octave bands from 500 Hz to 8 kHz moved onto the
    reference's (each re the file's own level under 355 Hz); the gains (dB)."""
    import fable_bass_bodymap as bm

    def bands(v):
        fr, p = signal.welch(v, fs, nperseg=1 << 14)
        low = p[(fr >= 45) & (fr < 355)].sum()
        return np.array([10 * np.log10(p[(fr >= c / 2**0.5) & (fr < c * 2**0.5)].sum() / low)
                         for c in TRIM_HZ])  # fmt: skip

    g = bands(ref) - bands(x)
    return bm._eq(x, fs, np.array([100.0, 250.0, *TRIM_HZ]), np.array([0.0, 0.0, *g])), g.tolist()


def run_render(name: str, picks: list[str], balance: bool) -> None:
    """--pick "<label>=<file name>" ...: a sweep's takes written at -20 LUFS (no plate);
    ``--balance``: through ``trim`` against the bassist's phrase or notes."""
    import fable_bass_phrase as fph
    import soundfile as sf

    z = np.load(OUT / f"attack_sweep_{name}_audio.npz")
    for item in picks:
        label, fname = item.split("=")
        x = z[label]
        if balance:
            ref, fs = sf.read(
                OUT / ("phrase_ref.wav" if name.startswith("phrase") else "scale_ref.wav")
            )
            x, g = trim(x, ref, float(fs))
            print("the trim at", TRIM_HZ, "Hz:", [round(v, 1) for v in g], "dB")
        fph.finish(fname, x)
        print("wrote", fname)


# ---------------------------------------------------------------- physics relaxed (round 8)
# The user: "I'll relax physics and let you ... vary the params of the bow mid note ... as a sanity
# check to see if we can get the sound right". Two checks on finished takes, neither a model.
MAGIC_PRE_S = 0.35  # the bow's own start hidden: the note is let in this long after the bow moves
# The bassist's median start per band (under 250 Hz, 250 Hz - 1 kHz, 1 - 4 kHz, over 4 kHz): seconds
# from the tone's start, dB re the held level (``start``'s traces of his five notes, joined by
# straight lines; no overshoot)
MAGIC_RISE = (
    ((-0.03, -60.0), (0.0, -25.0), (0.09, 0.0)),
    ((-0.03, -60.0), (0.0, -27.0), (0.01, -12.0), (0.03, -4.0), (0.06, 0.0)),
    ((-0.005, -60.0), (0.0, -24.0), (0.01, -5.0), (0.02, 0.0)),
    ((-0.005, -60.0), (0.0, -8.0), (0.01, 0.0)),
)
# the hair heard before his tone: the two upper bands' levels (dB re held) in his files' 50 ms
# before the tone (medians of the five mezzo-fortes; the files start there, so 50 ms is a floor)
MAGIC_HAIR_DB = (None, None, -23.0, -8.0)
MAGIC_HAIR_S = 0.05


def bands4(x: np.ndarray, fs: float) -> list[np.ndarray]:
    """``x`` in four bands that sum to it (zero-phase low-passes at 250 Hz, 1 and 4 kHz)."""
    lp = [signal.sosfiltfilt(signal.butter(4, f, "lowpass", fs=fs, output="sos"), x)
          for f in (250.0, 1000.0, 4000.0)]  # fmt: skip
    return [lp[0], lp[1] - lp[0], lp[2] - lp[1], x - lp[2]]


def magic_start(x: np.ndarray, fs: float, notes: list, hair: bool, seed: int = 0) -> np.ndarray:
    """A check, not a model: each note's own start hidden (``MAGIC_PRE_S``; the last note's ring
    faded before it) and the settled tone let in with the bassist's rise per band
    (``MAGIC_RISE``); ``hair``: before the tone, ``MAGIC_HAIR_S`` of noise with the two upper
    bands' held spectra (their phases scrambled) at his levels. The notes start ``MAGIC_PRE_S``
    late."""
    from tutti.core import common

    ys = bands4(x, fs)
    gain = [np.ones(x.size) for _ in ys]
    extra = np.zeros(x.size)
    for k, (t0, _m) in enumerate(notes):
        ts = t0 + MAGIC_PRE_S
        a, b = int((t0 - 0.15) * fs), int((t0 - 0.05) * fs)
        for g in gain:
            if a >= 0:
                g[a:b] *= np.linspace(1.0, 0.0, b - a)
            g[max(b, 0) : int(ts * fs)] = 0.0
        for i, pts in enumerate(MAGIC_RISE):
            tp, vp = zip(*pts, strict=True)
            i0, i1 = int((ts + tp[0] - 0.01) * fs), int((ts + tp[-1]) * fs)
            tt = np.arange(i0, i1) / fs - ts
            gain[i][i0:i1] = 10 ** (np.interp(tt, tp, vp, left=-200.0) / 20)
            if not hair or MAGIC_HAIR_DB[i] is None:
                continue
            held = ys[i][int((ts + 0.2) * fs) : int((ts + 0.5) * fs)]
            spec = np.abs(np.fft.rfft(held))
            ph = common.rng(seed, f"fable bass magic hair {k} {i}").uniform(0, 2 * np.pi, spec.size)
            noise = np.fft.irfft(spec * np.exp(1j * ph), held.size)
            noise *= 10 ** (MAGIC_HAIR_DB[i] / 20) * np.sqrt(np.mean(held**2) / np.mean(noise**2))
            n0, n1, n2 = int(0.005 * fs), int(MAGIC_HAIR_S * fs), int(0.01 * fs)
            env = np.concatenate([np.linspace(0, 1, n0), np.ones(n1 - n0), np.linspace(1, 0, n2)])
            j0 = int((ts - MAGIC_HAIR_S) * fs)
            extra[j0 : j0 + env.size] += noise[: env.size] * env
    return sum(g * y for g, y in zip(gain, ys, strict=True)) + extra


def splice(a: np.ndarray, b: np.ndarray, fs: float, notes: list, end: float,
           at_s: float = 0.3, fade_s: float = 0.03) -> np.ndarray:  # fmt: skip
    """A check, not a model (a bow whose rosin changes mid-note): each note's first ``at_s`` from
    take ``a``, the rest from take ``b``, ``b`` slid by under a period to meet ``a``'s waveform."""
    out = a.copy()
    nf = int(fade_s * fs)
    w = np.linspace(0.0, 1.0, nf)
    ons = [t for t, _ in notes] + [end]
    for (t0, m), t1 in zip(notes, ons[1:], strict=True):
        p = int(round(fs / (440 * 2 ** ((m - 69) / 12))))
        i, j = int((t0 + at_s) * fs), min(int((t1 - 0.05) * fs), a.size - p - nf)
        ref = a[i : i + 3 * p]
        lag = max(range(p), key=lambda q: float(ref @ b[i + q : i + q + 3 * p]))
        seg = b[i + lag : j + lag]
        out[i:j] = seg
        out[i : i + nf] = a[i : i + nf] * (1 - w) + seg[:nf] * w
        out[j - nf : j] = seg[-nf:] * (1 - w) + a[j - nf : j] * w
    return out


# round 8's takes for the ear, from the "model" sweep's audio: name -> (what, the notes' delay)
def takes8() -> None:
    import fable_bass_phrase as fph
    import soundfile as sf

    z = np.load(OUT / "attack_sweep_model_audio.npz")
    pc = fph.piece_of("notes")
    ref, fs_ref = sf.read(OUT / "scale_ref.wav")
    fs = float(fs_ref)
    pick, own, plain = (z[k] for k in ("round 6's pick", "the rosin's own grip",
                                       "own grip, no bounce (the tick kept)"))  # fmt: skip
    takes = {
        "notes8_1_cleanest_bowed_start": (plain, 0.0),
        "notes8_2_plain_rosin_start_then_sticky": (splice(own, pick, fs, pc.NOTES, pc.END_S), 0.0),
        "notes8_3_magic_start": (magic_start(pick, fs, pc.NOTES, False), MAGIC_PRE_S),
        "notes8_4_magic_start_hair_first": (magic_start(pick, fs, pc.NOTES, True), MAGIC_PRE_S),
    }
    h = his()
    print(f"{'':50} to -3 dB (ms), 4 bands | regular from (ms) | the first 0.2 s apart (dB)")
    print(f"{'his':50} " + " ".join(f"{v:4.0f}" for v in h["t3"]) + "    | "
          + " ".join(f"{v:4.0f}" for v in h["per"]))  # fmt: skip
    ons = [t for t, _ in pc.NOTES] + [pc.END_S]
    for name, (x, late) in takes.items():
        x, g = trim(x, ref, fs)
        on = [start(x, fs, t + late, t1, m) for (t, m), t1 in zip(pc.NOTES, ons[1:], strict=True)]
        apart = np.median([np.sqrt(np.mean((o["trace"] - q) ** 2))
                           for o, q in zip(on, h["trace"], strict=True)])  # fmt: skip
        print(f"{name:50} " + " ".join(f"{v:4.0f}" for v in np.nanmedian([o["t3"] for o in on], axis=0))
              + "    | " + " ".join(f"{v:4.0f}" for v in np.median([o["per"] for o in on], axis=0))
              + f"        | {apart:5.1f}   (the trim {[round(v, 1) for v in g]} dB)")  # fmt: skip
        fph.finish(f"{name}_his_balance", x)


# ---------------------------------------------------------------- the Ode (round 9)
# round 8's EQ test onto the bassist's balance, as `notes8_5` had it (dB at ``TRIM_HZ``): the Ode
# has no recording of his to trim against
ODE_TRIM_DB = (0.8, -1.0, -3.6, -2.5, 0.9)
LOSS9 = (0.2, 0.4, 0.7, 1.25)  # the strings' 500 Hz T60 for the "lose more" check (s)


def settle(x: np.ndarray, fs: float, t0: float, t1: float, midi: int) -> list[float]:
    """A note inside a line: per band (under 250 Hz, 250 Hz - 1 kHz, 1 - 4 kHz) the time (ms)
    from its start after which neighbouring periods stay alike (0.9 / 0.8 / 0.7), looked at every
    10 ms to 0.5 s or the note's end."""
    f0 = 440 * 2 ** ((midi - 69) / 12)
    last = min(t1 - t0 - 3 / f0, 0.5)
    out = []
    for (a, b), lim in (((30, 250), 0.9), ((250, 1000), 0.8), ((1000, 4000), 0.7)):
        y = signal.sosfiltfilt(signal.butter(4, (a, b), "bandpass", fs=fs, output="sos"),
                               x[int((t0 - 0.1) * fs) : int((t1 + 0.1) * fs)])  # fmt: skip
        ms = np.arange(0, int(1e3 * last), 10)
        al = np.array([alike_at(y, fs, f0, 0.1 + t / 1e3) for t in ms])
        bad = np.flatnonzero(al < lim)
        out.append(float(ms[bad[-1]] + 10) if bad.size else 0.0)
    return out


def _ode_job(item) -> tuple:
    import fable_bass_bodymap as bm
    import fable_bass_phrase as fph
    import fable_bass_stutter as fs_

    from tutti.core import common

    name, job = item
    r = fph.play({**job, "piece": "ode", "keep_audio": True})
    fc, g = fs_.shared_curve()
    wav = bm._eq(r["wav"], common.FS, fc, g)
    wav = bm._eq(
        wav, common.FS, np.array([100.0, 250.0, *TRIM_HZ]), np.array([0.0, 0.0, *ODE_TRIM_DB])
    )
    pc = fph.Ode
    ons = [t for t, _ in pc.NOTES] + [pc.END_S]
    fs = float(common.FS)
    st = [settle(wav, fs, t, t1, m) for (t, m), t1 in zip(pc.NOTES, ons[1:], strict=True)]
    c = changes(wav, fs, pc.NOTES, pc.END_S)[1:]
    fph.finish(name, wav)
    lv = []  # each note's level over its last two thirds, dB re the take's median note
    for (t, _), t1 in zip(pc.NOTES, ons[1:], strict=True):
        seg = wav[int((t + (t1 - t) / 3) * fs) : int(t1 * fs)]
        lv.append(10 * np.log10(float(np.mean(seg**2)) + 1e-20))
    return name, {
        "level": (np.asarray(lv) - float(np.median(lv))).tolist(),
        "settle": st,
        "over": np.median(c, axis=0).tolist(),
        "over_q3": np.percentile(c, 75, axis=0).tolist(),
        "even": [x["late"]["helm"] for x in r["rows"]],
        "string": [x["string"] for x in r["rows"]],
        "ripple": [x.get("hand_ripple") for x in r["rows"]],
    }


def run_ode(workers: int, which: str = "ode") -> None:
    """The Ode's takes written (-20 LUFS, no plate) and measured: per band the median note's
    time to a regular waveform after its bow change (and the worst quarter's), the bow change's
    most over the held level, the notes whose slips end a period apart, the notes' levels'
    spread (softest to loudest, dB)."""
    import json
    from concurrent.futures import ProcessPoolExecutor

    jobs = SETS[which]
    with ProcessPoolExecutor(min(workers, len(jobs))) as ex:
        res = list(ex.map(_ode_job, jobs.items()))
    print(f"{'':44} regular from (ms; 3 bands): the median note | the worst quarter | the change's"
          " most over held (dB, 4 bands) | even slips")  # fmt: skip
    for name, row in res:
        st = np.asarray(row["settle"])
        print(f"{name[:44]:44} " + " ".join(f"{v:4.0f}" for v in np.median(st, axis=0)) + "   | "
              + " ".join(f"{v:4.0f}" for v in np.percentile(st, 75, axis=0)) + "   | "
              + " ".join(f"{v:+5.1f}" for v in row["over"])
              + f"   | {sum(h >= 0.9 for h in row['even'])} of {len(row['even'])}"
              + f"   | levels {min(row['level']):+.1f} .. {max(row['level']):+.1f} dB")  # fmt: skip
    (OUT / ("ode_takes9.json" if which == "ode" else f"{which}_takes.json")).write_text(
        json.dumps(dict(res), indent=1) + "\n", encoding="utf-8", newline="\n"
    )


def _sets() -> dict:
    import fable_bass_phrase as fph

    # round 6's pick: the real ribbon, the stickier rosin, the tick (``scale6_7``)
    base = {**fph.BEST, **fph.STRONG, **fph.TICK_REAL, "strokes": None}

    phrase = {**fph.BEST, **fph.STRONG, **fph.TICK_REAL}

    def prof(**kw):
        return {**base, "profile": {**fph.BEST["profile"], **kw}}

    def accel(x):  # the mf attack's acceleration (m/s^2), the strings' factors off
        return {"ATTACK_ACCEL": ((0.2, x), (0.5, x), (0.7, x)), "ATTACK_STRING": None}

    def pick8(t=0.06):  # round 8's pick, the bow set on the string and off over ``t``
        return {**fph.PICK8, "strokes": None,
                "profile": {**fph.GRIP["profile"], **accel(16.0)},
                "gesture": {"v": [(0.0, 0.0), (t, 1.0)], "f": [(-0.05, 0.0), (0.0, 1.0)]}}  # fmt: skip

    def gest(v, f, **kw):  # a start written point by point (``fable_bass_phrase.gesture``)
        return {**prof(**accel(16.0)), "gesture": {"v": v, "f": f}, **kw}

    def land(t, light=0.0, pre=0.06, peak=1.0):
        """The bow already moving (up to speed in the air, 30 ms), touching the string ``pre``
        before the note with ``light`` of the note's force, the force then up over ``t`` (to
        ``peak``, eased to the note's over 0.15 s)."""
        f = [(-pre, 0.0), (-pre + 0.01, light), (0.0, light), (t, peak)]
        return gest([(-pre - 0.03, 0.0), (-pre, 1.0), (0.0, 1.0)],
                    f if peak == 1.0 else [*f, (t + 0.15, 1.0)])  # fmt: skip

    def together(t, **kw):  # the speed and the force up together from nothing
        return gest([(0.0, 0.0), (t, 1.0)], [(0.0, 0.0), (t, 1.0)], **kw)

    def placed(t, b=1.0, hold=True, **kw):
        """The bow set on the string over 50 ms (``b`` x the note's force), then moved off over
        ``t`` in a straight line; the force held to ``t`` and eased over 0.15 s, or (``hold``
        False) let go as the speed comes."""
        f = (
            [(-0.05, 0.0), (0.0, b), (t, b), (t + 0.15, 1.0)]
            if hold
            else [(-0.05, 0.0), (0.0, b), (t, 1.0)]
        )
        return gest([(0.0, 0.0), (t, 1.0)], f if b != 1.0 else [(-0.05, 0.0), (0.0, 1.0)], **kw)

    return {
        # round 8: the start as a gesture
        "gesture": {
            "accel 4 (round 7)": prof(**accel(4.0)),
            **{
                f"landing, the force over {1e3 * t:g} ms": land(t) for t in (0.02, 0.04, 0.08, 0.15)
            },
            **{
                f"landing {1e3 * t:g} ms, touching at {x:g}": land(t, x)
                for t in (0.04, 0.08)
                for x in (0.1, 0.25)
            },
            **{f"together over {1e3 * t:g} ms": together(t) for t in (0.04, 0.08, 0.15)},
            "placed, off over 60 ms": placed(0.06),
            **{
                f"placed, off over {1e3 * t:g} ms, force x {b:g}": placed(t, b)
                for t, b in (
                    (0.12, 2.0),
                    (0.12, 3.0),
                    (0.25, 1.5),
                    (0.25, 2.0),
                    (0.25, 3.0),
                    (0.5, 2.0),
                    (0.5, 3.0),
                )
            },
            **{
                f"placed, off over {1e3 * t:g} ms, force x {b:g} let go": placed(t, b, False)
                for t, b in ((0.06, 2.0), (0.12, 2.0), (0.25, 3.0))
            },
        },
        # where the whole stroke sits in Schelleng's window (the least force ~ v / beta^2, the most
        # ~ v / beta): the bow slower, heavier, farther from the bridge; the start the same (set on
        # the string, off over 60 ms)
        "window": {
            f"speed x {v:g}, place x {x:g}, force x {f:g}": placed(0.06, speed=v, x=x, force=f)
            for v in (0.5, 0.7, 1.0)
            for x in (1.0, 1.3, 1.6)
            for f in (1.0, 1.5, 2.0)
        },
        # the other side of the window: lighter, faster, nearer the bridge; set on the string and
        # moved off, or the force coming with the speed
        "light": {
            f"{nm}: speed x {v:g}, place x {x:g}, force x {f:g}": fn_(t, speed=v, x=x, force=f)
            for nm, fn_, t in (("placed", placed, 0.06), ("together", together, 0.08))
            for v in (1.0, 1.4)
            for x in (0.8, 1.0)
            for f in (0.4, 0.55, 0.7, 0.85)
        },
        # which of the tone's ingredients slow the start's locking (set on the string, off over
        # 60 ms): the tick's grain, the stickier rosin, the bounce, the ribbon's points
        "model": {
            f"{nm}{', force x 0.85' if f != 1.0 else ''}": placed(0.06, force=f, **kw)
            for f in (1.0, 0.85)
            for nm, kw in (
                ("round 6's pick", {}),
                ("no grain", {"rosin": 0.0}),
                ("the rosin's own grip", {"mu_s": None}),
                ("no bounce, no second polarization", {"bounce": None}),
                ("none of the three", {"rosin": 0.0, "mu_s": None, "bounce": None}),
                ("own grip, no bounce (the tick kept)", {"mu_s": None, "bounce": None}),
            )
        },
        # what damps the start's stray waves at the bow (the rosin's own grip, no second
        # polarization: the engine has no torsion with it): the strings' torsion, the hair's give,
        # the ribbon's width, the friction law
        "damp": {
            nm: placed(0.06, mu_s=None, bounce=None, **kw)
            for nm, kw in (
                ("own grip, no bounce", {}),
                *(
                    (
                        f"torsion, Zt {zt:g} Z0, Q {q:g}",
                        {"torsion": {"ratio": (9.2, 8.0, 7.0, 7.0), "zt": zt, "q": q}},
                    )
                    for zt, q in ((4.0, 17.0), (2.0, 17.0), (1.0, 17.0), (1.0, 8.0))
                ),
                *((f"hair x {x:g}", {"hair": x}) for x in (0.25, 0.5, 2.0)),
                ("ribbon 24 mm, 4 points", {"ribbon_m": 0.024}),
                ("ribbon 36 mm, 6 points", {"ribbon_m": 0.036, "points": 6}),
                ("the law w03", {"law": "w03"}),
                ("the A's 2 kHz T60 0.1 s", {"t60_2k": (0.05, 0.1, 0.21, 0.54)}),
            )
        },
        # Guettler's diagram: the start's force against the time the bow takes to its speed (set
        # on the string; the rosin's own grip, no second polarization, the tick kept)
        "guettler": {
            f"off over {1e3 * t:g} ms, force x {b:g}": placed(t, b, mu_s=None, bounce=None)
            for t in (0.5, 0.25, 0.125, 0.06, 0.03, 0.015)
            for b in (0.5, 0.75, 1.0, 1.5, 2.5)
        },
        # the hair's longitudinal waves (``engine.HairWaves``: the sticking bow no longer a rigid
        # end for the string's waves; the bass's hair is ~6 x the E string's impedance, the
        # violin's ~100 x its strings'): its loss, its impedance; with the E's 2 kHz loss back at
        # Iowa's plucks' (0.31 s; 0.05 s was the design that stopped its double slips)
        "hairwaves": {
            nm: placed(0.06, **{"mu_s": None, "bounce": None, **kw})
            for nm, kw in (
                ("the hair a spring (today)", {}),
                *((f"hair waves, Q {q:g}", {"hair_waves": {"q": q}}) for q in (20.0, 5.0, 2.0)),
                *(
                    (f"hair waves, Q {q:g}, Z x {z:g}", {"hair_waves": {"q": q, "z": z}})
                    for q, z in ((5.0, 0.5), (5.0, 0.25), (2.0, 0.25))
                ),
                (
                    "round 6's pick + hair waves Q 5",
                    {"hair_waves": {"q": 5.0}, "mu_s": 1.4, "bounce": {"c": 1.0}},
                ),
                ("spring, the E's loss Iowa's", {"t60_2k": (0.31, 0.38, 0.21, 0.54)}),
                *(
                    (
                        f"hair waves Q {q:g}, Z x {z:g}, the E's loss Iowa's",
                        {"hair_waves": {"q": q, "z": z}, "t60_2k": (0.31, 0.38, 0.21, 0.54)},
                    )
                    for q, z in ((5.0, 1.0), (2.0, 0.25))
                ),
            )
        },
        # the friction law: the plain curve (no contact temperature), the heat kernel's force
        "friction": {
            nm: placed(0.06, **{"mu_s": None, "bounce": None, **kw})
            for nm, kw in (
                ("thermal (today)", {}),
                ("the friction curve", {"bow_kind": "ribbon"}),
                ("the friction curve, force x 0.7", {"bow_kind": "ribbon", "force": 0.7}),
                ("the friction curve, force x 1.5", {"bow_kind": "ribbon", "force": 1.5}),
                ("the friction curve, force x 2.5", {"bow_kind": "ribbon", "force": 2.5}),
                (
                    "the friction curve, the E's loss Iowa's",
                    {"bow_kind": "ribbon", "t60_2k": (0.31, 0.38, 0.21, 0.54)},
                ),
                ("thermal, the kernel's force 1 N", {"thermal_force": 1.0}),
                ("thermal, the kernel's force 8 N", {"thermal_force": 8.0}),
                ("thermal, the kernel's force 16 N", {"thermal_force": 16.0}),
                ("thermal, force x 1.5", {"force": 1.5}),
                ("thermal, force x 0.7", {"force": 0.7}),
            )
        },
        # the Ode (``fable_bass_phrase.Ode``): round 8's pick a bow a note (round 7's softer bow
        # changes, the first note off at 4 m/s^2), with the bow's inertia, with the strings
        # losing more at 500 Hz
        "ode": {
            nm: {
                **fph.PICK8,
                "strokes": "each",
                "profile": {**fph.GRIP["profile"], "LEGATO_BITE": 1.5, **accel(4.0)},
                **kw,
            }
            for nm, kw in (
                ("ode9_1_round8_pick", {}),
                ("ode9_2_bow_with_inertia", {"hand": {"m": 0.3, "k": 1000.0}}),
                ("ode9_3_strings_lose_more", {"t60_500": LOSS9}),
                (
                    "ode9_4_round6_pick_for_comparison",
                    {
                        **fph.BEST,
                        **fph.STRONG,
                        **fph.TICK_REAL,
                        "hair_waves": False,
                        "strokes": "each",
                        "profile": {**fph.GRIP["profile"], "LEGATO_BITE": 1.5, **accel(4.0)},
                    },
                ),
            )
        },  # fmt: skip
        # round 10 (the user: the heavy bow in a soft hand, ``notes9_3``, on the Ode; then "some
        # feel": more legato, softer and louder notes, vibrato). M25's abstract gives the vibrato
        # "19 cents wide": the bass takes it as the whole swing (9.5 c each side); the last take
        # reads it as each side
        "ode10": {
            nm: {
                **fph.PICK8,
                "strokes": "each",
                "profile": {**fph.GRIP["profile"], "LEGATO_BITE": 1.5, **accel(4.0)},
                "hand": {"m": 0.6, "k": 300.0},
                **kw,
            }
            for nm, kw in (
                ("ode10_1_heavy_bow_soft_hand", {}),
                ("ode10_2_slurred", {"strokes": fph.Ode.SLURS}),
                ("ode10_3_slurred_dynamics", {"strokes": fph.Ode.SLURS, "vels": fph.Ode.VELS}),
                (
                    "ode10_4_slurred_dynamics_vibrato",
                    {"strokes": fph.Ode.SLURS, "vels": fph.Ode.VELS, "vibrato": True},
                ),
                (
                    "ode10_6_slurred_dynamics_vibrato_hand_damps_open_strings",
                    {
                        "strokes": fph.Ode.SLURS,
                        "vels": fph.Ode.VELS,
                        "vibrato": True,
                        "damp_open": 0.4,
                    },
                ),
                (
                    "ode10_5_slurred_dynamics_wider_vibrato",
                    {
                        "strokes": fph.Ode.SLURS,
                        "vels": fph.Ode.VELS,
                        "vibrato": True,
                        "profile": {
                            **fph.GRIP["profile"],
                            "LEGATO_BITE": 1.5,
                            **accel(4.0),
                            "VIBRATO_CENTS": 19.0,
                        },
                    },
                ),
                (  # take 4 with round 8's planned bow speed, for the bow's inertia by ear
                    "ode10_7_slurred_dynamics_vibrato_bow_without_inertia",
                    {
                        "strokes": fph.Ode.SLURS,
                        "vels": fph.Ode.VELS,
                        "vibrato": True,
                        "hand": False,
                    },
                ),
            )
        },
        # round 11 (the user: ``ode10_6`` the best; "a bit of a crunch at the start of the notes",
        # to tame only with a player's own means and without losing the attack): the bow change's
        # settings one at a time on ``ode10_6``
        "ode11": {
            nm: {
                **fph.PICK8,
                "strokes": fph.Ode.SLURS,
                "vels": fph.Ode.VELS,
                "vibrato": True,
                "damp_open": 0.4,
                "hand": {"m": 0.6, "k": 300.0},
                **kw,
                "profile": {**fph.GRIP["profile"], "LEGATO_BITE": 1.5, **accel(4.0), **p},
            }
            for nm, p, kw in (
                ("ode11_1_no_extra_force_at_the_bow_change", {"LEGATO_BITE": 1.0}, {}),
                ("ode11_2_less_extra_force_at_the_bow_change", {"LEGATO_BITE": 1.25}, {}),
                ("ode11_3_lighter_through_the_turn", {"CHANGE_FORCE": 0.25}, {}),
                ("ode11_4_slower_turn", {"CHANGE_S": 0.06}, {}),
                ("ode11_5_hair_absorbs_more", {}, {"hair_waves": {"q": 2.0}}),
                ("ode11_6_bow_without_inertia", {}, {"hand": False}),
                (
                    "ode11_7_no_extra_force_hair_absorbs_more",
                    {"LEGATO_BITE": 1.0},
                    {"hair_waves": {"q": 2.0}},
                ),
                # by chance or not: ``ode10_6`` and take 1 on two other seeds (measured only)
                ("ode11_check_pick_seed_1", {}, {"seed": 1}),
                ("ode11_check_take_1_seed_1", {"LEGATO_BITE": 1.0}, {"seed": 1}),
                ("ode11_check_pick_seed_2", {}, {"seed": 2}),
                ("ode11_check_take_1_seed_2", {"LEGATO_BITE": 1.0}, {"seed": 2}),
            )
        },
        # the user's pick of round 11 (``ode11_7``: "we should adopt it") on two other seeds
        # (measured only): does the top A come out weak, as without the extra force at Q 5
        "ode11_seeds": {
            f"ode11_check_take_7_seed_{sd}": {
                **fph.PICK8,
                "strokes": fph.Ode.SLURS,
                "vels": fph.Ode.VELS,
                "vibrato": True,
                "damp_open": 0.4,
                "hand": {"m": 0.6, "k": 300.0},
                "hair_waves": {"q": 2.0},
                "profile": {**fph.GRIP["profile"], "LEGATO_BITE": 1.0, **accel(4.0)},
                "seed": sd,
            }
            for sd in (1, 2, 3)
        },
        # round 9's other ideas on round 8's pick (seeds: how far the measure moves by chance)
        "ideas": {
            nm: {**pick8(), **kw}
            for nm, kw in (
                ("round 8's pick", {}),
                ("round 8's pick, seed 1", {"seed": 1}),
                ("round 8's pick, seed 2", {"seed": 2}),
                # physics relaxed, a diagnosis: the stray waves' own decay (the strings' 500 Hz
                # T60, Iowa's plucks' E 0.5, A 1.3 s)
                ("the 500 Hz T60 E 0.2, A 0.4 s", {"t60_500": (0.2, 0.4, 2.32, 4.18)}),
                (
                    "the 500 Hz T60 E 0.2, A 0.2 s, the A's 2 kHz 0.1",
                    {"t60_500": (0.2, 0.2, 2.32, 4.18), "t60_2k": (0.05, 0.1, 0.21, 0.54)},
                ),
                # the gesture's other tracks
                (
                    "the bow from 1.6 x its place, in over 150 ms",
                    {"gesture": {**pick8()["gesture"], "x": [(0.0, 1.6), (0.15, 1.0)]}},
                ),
                (
                    "the bow from 0.7 x its place, out over 150 ms",
                    {"gesture": {**pick8()["gesture"], "x": [(0.0, 0.7), (0.15, 1.0)]}},
                ),
                (
                    "one hair row first, the ribbon down over 100 ms",
                    {
                        "gesture": {
                            **pick8()["gesture"],
                            "c": [(-0.05, 0.34), (0.0, 0.34), (0.1, 1.0)],
                        }
                    },
                ),
                (
                    "the speed over its mark (x 1.5 at 60 ms, back by 200)",
                    {
                        "gesture": {
                            "v": [(0.0, 0.0), (0.06, 1.5), (0.2, 1.0)],
                            "f": [(-0.05, 0.0), (0.0, 1.0)],
                        }
                    },
                ),
                (
                    "the force dipping after the first slips (x 0.6 at 40 ms)",
                    {
                        "gesture": {
                            "v": [(0.0, 0.0), (0.06, 1.0)],
                            "f": [(-0.05, 0.0), (0.0, 1.0), (0.04, 0.6), (0.15, 1.0)],
                        }
                    },
                ),
                (
                    "the force from x 0.5, up over 150 ms",
                    {
                        "gesture": {
                            "v": [(0.0, 0.0), (0.06, 1.0)],
                            "f": [(-0.05, 0.0), (0.0, 0.5), (0.15, 1.0)],
                        }
                    },
                ),
                (
                    "the hair's waves at a quarter of the impedance, Q 2",
                    {"hair_waves": {"q": 2.0, "z": 0.25}},
                ),
            )
        },
        # round 9: the bow's inertia (``engine.Hand``) on round 8's pick: the mass the friction
        # works against (the bow 0.14 kg; with the hand's share more), the hand's stiffness and
        # damping (r None: critical)
        "hand": {
            nm: {**pick8(), **kw}
            for nm, kw in (
                ("round 8's pick (the bow a plan)", {}),
                *(
                    (f"bow {m:g} kg, hand {k_:g} N/m", {"hand": {"m": m, "k": k_}})
                    for m, k_ in (
                        (0.15, 300.0),
                        (0.3, 300.0),
                        (0.6, 300.0),
                        (1.5, 300.0),
                        (0.3, 100.0),
                        (0.3, 1000.0),
                        (0.3, 3000.0),
                        (0.15, 1000.0),
                    )
                ),
                *(
                    (
                        f"bow 0.3 kg, hand 300 N/m, damping {r:g} N s/m",
                        {"hand": {"m": 0.3, "k": 300.0, "r": r}},
                    )
                    for r in (5.0, 60.0)
                ),
                (
                    "bow 0.15 kg, hand 300 N/m, damping 3",
                    {"hand": {"m": 0.15, "k": 300.0, "r": 3.0}},
                ),
            )
        },
        # how fast the bow moves off, and the force it starts with
        "accel": {
            "today (round 6's pick, from rest)": base,
            **{f"accel {x:g}": prof(**accel(x)) for x in (0.5, 1.0, 2.0, 4.0, 8.0, 16.0)},
            **{f"accel {x:g}, bite 1.5": prof(**accel(x), BITE=1.5) for x in (2.0, 4.0, 8.0)},
            **{f"accel {x:g}, bite 0.6": prof(**accel(x), BITE=0.6) for x in (2.0, 4.0)},
        },
        # the held note's harmonics at 1-2 kHz (5-6 dB over his): what in the bow sets them
        "tone": {
            "accel 4": prof(**accel(4.0)),
            **{f"force x {x:g}": {**prof(**accel(4.0)), "force": x} for x in (0.8, 0.65, 0.5)},
            **{f"place x {x:g}": {**prof(**accel(4.0)), "x": x} for x in (1.25, 1.5)},
            "place x 1.25, force x 0.8": {**prof(**accel(4.0)), "x": 1.25, "force": 0.8},
            "the rosin's own grip (1.4 off)": {**prof(**accel(4.0)), "mu_s": None},
            "speed x 0.8": {**prof(**accel(4.0)), "speed": 0.8},
            "speed x 1.25": {**prof(**accel(4.0)), "speed": 1.25},
            "ribbon 24 mm": {**prof(**accel(4.0)), "ribbon_m": 0.024},
            "ribbon 36 mm, 6 points": {**prof(**accel(4.0)), "ribbon_m": 0.036, "points": 6},
        },
        # the A string's notes are 6-16 dB over the three basses at 1-2 kHz (its 2 kHz T60 is
        # Iowa's plucks', 0.38 s; the E's was cut to 0.05 s by design): what damps a bowed string
        # the scale's five notes all on the E string (the A string's notes are the bright ones)
        "sul_e": {
            "accel 4": prof(**accel(4.0)),
            "accel 4, all on the E string": {**prof(**accel(4.0)), "only_string": 0},
            "accel 8, bite 1.5, all on the E string": {
                **prof(**accel(8.0), BITE=1.5),
                "only_string": 0,
            },
        },
        # the legato phrase's bow changes: the force's bite at the change (the grip's 3), how fast
        # the bow turns, the grain
        "phrase_change": {
            "round 6's pick (the grip: bite 3)": phrase,
            **{
                f"bite {x:g}": {**phrase, "profile": {**fph.BEST["profile"], "LEGATO_BITE": x}}
                for x in (2.0, 1.5, 1.0)
            },
            **{
                f"bite {x:g}, the turn at 4 m/s2": {
                    **phrase,
                    "profile": {**fph.BEST["profile"], "LEGATO_BITE": x, "CHANGE_ACCEL": 4.0},
                }
                for x in (3.0, 1.5)
            },
            **{
                f"bite {x:g}, the turn at 15 m/s2": {
                    **phrase,
                    "profile": {**fph.BEST["profile"], "LEGATO_BITE": x, "CHANGE_ACCEL": 15.0},
                }
                for x in (3.0, 1.5)
            },
            "bite 3, no grain": {**phrase, "rosin": 0.0},
            "bite 3, the grain's cap 3": {**phrase, "slip_cap": 3.0},
            "bite 1.5, the grain's cap 3": {
                **phrase,
                "slip_cap": 3.0,
                "profile": {**fph.BEST["profile"], "LEGATO_BITE": 1.5},
            },
        },
        "astring": {
            "accel 4": prof(**accel(4.0)),
            **{
                f"the A's 2 kHz T60 {x:g} s": {
                    **prof(**accel(4.0)),
                    "t60_2k": (0.05, x, 0.21, 0.54),
                }
                for x in (0.2, 0.1)
            },  # 0.08 s is the law's floor with the 500 Hz point
            # (the engine has no torsion with the second polarization: these go without it)
            "no second polarization": {**prof(**accel(4.0)), "bounce": None},
            **{
                f"torsion, Zt {zt:g} Z0, Q {q:g}": {
                    **prof(**accel(4.0)),
                    "bounce": None,
                    "torsion": {"ratio": (9.2, 8.0, 7.0, 7.0), "zt": zt, "q": q},
                }
                for zt, q in ((2.0, 17.0), (1.0, 17.0), (1.0, 8.0), (4.0, 17.0))
            },
            "hair x 0.5": {**prof(**accel(4.0)), "hair": 0.5},
            "hair x 0.25": {**prof(**accel(4.0)), "hair": 0.25},
            "the A's T60 0.1 s, torsion 2 Z0": {
                **prof(**accel(4.0)),
                "t60_2k": (0.05, 0.1, 0.21, 0.54),
                "bounce": None,
                "torsion": {"ratio": (9.2, 8.0, 7.0, 7.0), "zt": 2.0, "q": 17.0},
            },
        },
    }


SETS: dict = {}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("onsets", "changes", "sweep", "render", "takes8", "ode"))
    ap.add_argument("files", nargs="*")
    ap.add_argument("--set", default="accel")
    ap.add_argument("--pick", nargs="*", default=[])
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--balance", action="store_true")
    a = ap.parse_args()
    SETS.update(_sets())
    if a.what == "onsets":
        run_onsets(a.files)
    elif a.what == "changes":
        run_changes(a.files)
    elif a.what == "takes8":
        takes8()
    elif a.what == "ode":
        run_ode(a.workers, a.set if a.set.startswith("ode") else "ode")
    elif a.what == "sweep" and a.set.startswith("phrase"):
        run_phrase_sweep(a.set, a.workers)
    elif a.what == "sweep":
        run_sweep(a.set, a.workers)
    else:
        run_render(a.set, a.pick, a.balance)


if __name__ == "__main__":
    main()
