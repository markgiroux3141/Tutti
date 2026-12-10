"""What "clean" and "depth" are in the reference (docs/fable/BASS_TONE_FABLE.md "Round 6"): the
scale's long notes split into their harmonics and the noise between them, the bassist's single
notes and Iowa's against ours.

    split [files]   per octave band, the mean over the scale's notes of: the harmonics' level and
                    the noise's (dB re the note), the noise under the harmonics (dB), how much of
                    the noise comes once a period (depth 0..1) and how short it is (duty), and
                    how alike neighbouring periods are (1 harmonics, 0.2-0.3 noise)
    tail            the bassist's notes after the bow stops, per band (is there a room?)
    move [files]    how much a held note moves inside: each harmonic's level over frames of 8
                    periods (sd, dB), the 4-8 kHz band's, the pitch's
    sweep --set S   a set of bows on the scale against the bassist's noise
    render --set S --pick "<label>=<file>"   a sweep's takes written at -20 LUFS (no plate)

    OPENBLAS_NUM_THREADS=1 .venv/Scripts/python.exe scripts/strings/fable_bass_depth.py split
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy import signal

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fable_bass_noise as fn  # noqa: E402

OUT = fn.OUT
OCT = ((60, 125), (125, 250), (250, 500), (500, 1000), (1000, 2000), (2000, 4000), (4000, 8000),
       (8000, 16000))  # fmt: skip
HALF_W = 0.1


def split(x: np.ndarray, fs: float, f0: float) -> dict:
    """One steady note: per band the harmonics' and the noise's share of the note (dB), the
    noise's once-a-period depth and duty, and the period-to-period sd of its energy."""
    w = fn.warp(np.asarray(x, float), fs, f0)
    y, p, n_per, f0w = w["y"], w["p"], w["n_per"], w["f0"]
    n = y.size
    sp = np.fft.rfft(y)
    # the levels on a Hann window: a note that swells or fades leaks out of a bare FFT's lines
    # (the bassist's 1.5 s notes read 10 dB of "noise" between their low harmonics without it)
    pw = np.abs(np.fft.rfft(y * np.hanning(n))) ** 2
    k = np.arange(pw.size) / n_per
    harm = (np.abs(k - np.round(k)) <= HALF_W) & (np.round(k) >= 1)
    f = k * f0w
    total = pw[f > 30].sum()
    res = np.fft.irfft(np.where(harm, 0, sp), n)
    fsw = f0w * p  # the warped note's rate
    out = {"harm": [], "noise": [], "depth": [], "duty": [], "alike": [],
           "wobble": w["wobble_cents"]}  # fmt: skip
    for a, b in OCT:
        m = (f >= a) & (f < b)
        noise = pw[m & ~harm].sum() / (1 - 2 * HALF_W)
        out["harm"].append(
            10 * np.log10(max(pw[m & harm].sum() - 2 * HALF_W * noise, 1e-30) / total)
        )
        out["noise"].append(10 * np.log10(max(noise, 1e-30) / total))
        if b >= fsw / 2:
            out["depth"].append(np.nan)
            out["duty"].append(np.nan)
            out["alike"].append(np.nan)
            continue
        sos = signal.butter(4, (a, b), "bandpass", fs=fsw, output="sos")
        out["alike"].append(_alike(signal.sosfiltfilt(sos, y), p, n_per, fsw / a))
        r = signal.sosfiltfilt(sos, res)
        fold = (r * r).reshape(n_per, p).mean(axis=0)
        srt = np.sort(fold)[::-1]
        out["duty"].append(float((np.cumsum(srt) < 0.5 * srt.sum()).mean()))
        out["depth"].append(
            float(np.abs(np.sum(fold * np.exp(-2j * np.pi * np.arange(p) / p))) / fold.sum())
        )
    return out


def _alike(r: np.ndarray, p: int, n_per: int, cycle: float) -> float:
    """How alike a band's neighbouring periods are (the whole note's band, not the residual): the
    median of their best normalized correlation within 3/4 of the band's longest cycle. 1: the
    same every period (harmonics); ~0.2-0.3: new every period (noise)."""
    lag = max(2, int(round(0.75 * cycle)))
    rows = np.arange(1, n_per - 2)
    u = r[rows[:, None] * p + np.arange(p)]
    eu = np.sqrt((u * u).sum(axis=1))
    best = np.full(rows.size, -1.0)
    for d in range(-lag, lag + 1):
        v = r[(rows[:, None] + 1) * p + d + np.arange(p)]
        c = (u * v).sum(axis=1) / (eu * np.sqrt((v * v).sum(axis=1)) + 1e-30)
        best = np.maximum(best, c)
    return float(np.median(best))


def notes_of(source: str):
    """(label, [(samples, rate, f0)]) of a source: "phil" (the bassist's single notes), "iowa01",
    "iowa12", or a scale take's file name."""
    import fable_bass_phrase as fph
    import soundfile as sf

    out = []
    if source == "phil":
        x, fs, notes, end = fph.scale_ref()
        ons = [t for t, _ in notes] + [end]
        for (t, m), t1 in zip(notes, ons[1:], strict=True):
            out.append((x[int((t + 0.35) * fs) : int((t1 - 0.45) * fs)], fs, m))
        return "the bassist's single notes", out
    if source.startswith("iowa"):
        from tutti.strings.bass import reference as br

        held = br.held_notes(source, "mf")
        for m in fph.SCALE_MIDI:
            xs = [np.asarray(v, float) for (s, mm), v in held.items() if mm == m]
            if xs:
                v = max(xs, key=len)
                q = v.size // 5
                out.append((v[q : v.size - q], 44100.0, m))
        return source, out
    x, fs = sf.read(OUT / source)
    if source.startswith("notes"):  # the notes each from rest: the bassist's own window
        pc = fph.piece_of("notes")
        for (t, m), t1 in zip(pc.NOTES, pc.OFFS, strict=True):
            out.append((x[int((t + 0.35) * fs) : int(t1 * fs)], float(fs), m))
        return source, out
    for k, (t, m) in enumerate(fph.Scale.NOTES):
        t1 = fph.Scale.NOTES[k + 1][0] if k + 1 < len(fph.Scale.NOTES) else fph.Scale.END_S
        out.append((x[int((t + 0.7) * fs) : int((t1 - 0.25) * fs)], float(fs), m))
    return source, out


def run_split(files: list[str]) -> None:
    rows = {}
    for src in ["phil", "iowa01", "iowa12", *files]:
        label, notes = notes_of(src)
        if not notes:
            continue
        ms = [split(x, fs, 440 * 2 ** ((m - 69) / 12)) for x, fs, m in notes]
        rows[label] = {
            key: np.nanmean([m_[key] for m_ in ms], axis=0).tolist()
            for key in ("harm", "noise", "depth", "duty", "alike")
        }
        rows[label]["notes"] = len(ms)
        rows[label]["wobble"] = float(np.mean([m_["wobble"] for m_ in ms]))
    head = " ".join(f"{a if a < 1000 else str(a // 1000) + 'k':>6}" for a, _ in OCT)
    for key, title, spec in (
        ("harm", "the harmonics, dB re the note", "+6.1f"),
        ("noise", "the noise between them, dB re the note", "+6.1f"),
        ("nhr", "the noise under the harmonics, dB", "+6.1f"),
        ("depth", "the noise's once-a-period depth (0 steady, 1 one tick)", "6.2f"),
        ("duty", "the share of the period holding half the noise", "6.2f"),
        ("alike", "neighbouring periods alike (1 harmonics, 0.2-0.3 noise)", "6.2f"),
    ):
        print(f"\n{title}\n{'octave from (Hz)':42} {head}")
        for label, r in rows.items():
            v = np.subtract(r["noise"], r["harm"]) if key == "nhr" else r[key]
            print(f"{label[:42]:42} " + " ".join(format(x, spec) for x in v))
    print("\npitch wobble, cents:", {k[:30]: round(r["wobble"], 1) for k, r in rows.items()})
    (OUT / "depth_split.json").write_text(
        json.dumps(rows, indent=1) + "\n", encoding="utf-8", newline="\n"
    )


def _job(item) -> tuple:
    import fable_bass_bodymap as bm
    import fable_bass_phrase as fph
    import fable_bass_stutter as fs_

    from tutti.core import common

    label, job = item
    r = fph.play({**job, "piece": "scale", "strokes": "each", "keep_audio": True})
    fc, g = fs_.shared_curve()
    wav = bm._eq(r["wav"], common.FS, fc, g)
    ms = []
    for k, (t, m) in enumerate(fph.Scale.NOTES):
        t1 = fph.Scale.NOTES[k + 1][0] if k + 1 < len(fph.Scale.NOTES) else fph.Scale.END_S
        seg = wav[int((t + 0.7) * common.FS) : int((t1 - 0.25) * common.FS)]
        ms.append(split(seg, float(common.FS), 440 * 2 ** ((m - 69) / 12)))
    row = {key: np.nanmean([m_[key] for m_ in ms], axis=0).tolist()
           for key in ("harm", "noise", "depth", "duty", "alike")}  # fmt: skip
    row["flags"] = [",".join(x["flags"]) for x in r["rows"]]
    row["late_helm"] = [x["late"]["helm"] for x in r["rows"]]
    return label, row, wav


def run_sweep(name: str, workers: int) -> None:
    """A set of bows on the scale against the bassist's single notes: the noise's level per band
    (ours less his, dB), and its once-a-period depth and duty at 2, 4 and 8 kHz."""
    from concurrent.futures import ProcessPoolExecutor

    _, notes = notes_of("phil")
    hm = [split(x, fs, 440 * 2 ** ((m - 69) / 12)) for x, fs, m in notes]
    his = {key: np.nanmean([m_[key] for m_ in hm], axis=0)
           for key in ("noise", "depth", "duty", "alike")}  # fmt: skip
    jobs = SETS[name]
    with ProcessPoolExecutor(min(workers, len(jobs))) as ex:
        res = list(ex.map(_job, jobs.items()))
    print(
        f"{'':40} noise, ours less his (dB), octaves from      | depth at 2k 4k 8k   | duty at 2k 4k 8k    | alike at 1k 2k 4k 8k"
    )
    print(f"{'':40} " + " ".join(f"{a if a < 1000 else str(a // 1000) + 'k':>5}" for a, _ in OCT))
    print(f"{'his (noise dB re the note)':40} " + " ".join(f"{v:+5.0f}" for v in his["noise"])
          + "  | " + " ".join(f"{v:5.2f}" for v in his["depth"][5:]) + "   | "
          + " ".join(f"{v:5.2f}" for v in his["duty"][5:]) + "   | "
          + " ".join(f"{v:5.2f}" for v in his["alike"][4:]))  # fmt: skip
    for label, row, _ in res:
        d = np.subtract(row["noise"], his["noise"])
        bad = sum(bool(f) for f in row["flags"])
        print(f"{label[:40]:40} " + " ".join(f"{v:+5.1f}" for v in d) + "  | "
              + " ".join(f"{v:5.2f}" for v in row["depth"][5:]) + "   | "
              + " ".join(f"{v:5.2f}" for v in row["duty"][5:]) + "   | "
              + " ".join(f"{v:5.2f}" for v in row["alike"][4:])
              + f"   | flagged {bad}, slips even {sum(h >= 0.9 for h in row['late_helm'])}/5")  # fmt: skip
    (OUT / f"depth_sweep_{name}.json").write_text(
        json.dumps({label: row for label, row, _ in res}, indent=1) + "\n",
        encoding="utf-8", newline="\n",
    )  # fmt: skip
    np.savez(OUT / f"depth_sweep_{name}_audio.npz", **{label: wav for label, _, wav in res})


def run_render(name: str, picks: list[str]) -> None:
    """--pick "<label>=<file name>" ...: a sweep's takes written at -20 LUFS (no plate)."""
    import fable_bass_phrase as fph

    z = np.load(OUT / f"depth_sweep_{name}_audio.npz")
    for item in picks:
        label, fname = item.split("=")
        fph.finish(fname, z[label])
        print("wrote", fname)


def _sets() -> dict:
    import fable_bass_phrase as fph

    wide, real = fph.WIDE6, fph.BEST
    strong = {"bounce": {"c": 1.0}}

    def grain(x, band=(3000.0, 12000.0), exp=None, cap=None, v=1.0):
        return {"slip_v": v, "band": band, "rosin": x, "slip_exp": exp, "slip_cap": cap}

    return {
        # how the grain follows the sliding speed: the engine's 0.75 (a rough contact's noise as
        # V^0.7-1, Ben Abdelounis 2010) spreads it over every small slip of the ribbon's points;
        # a steeper law keeps it to the main slip (the tick)
        "tick": {
            "round 5's best (36 mm, grain 8 x, exp 0.75)": {**wide, **strong, **grain(8.0)},
            "no grain": {**wide, **strong},
            "36 mm, exp 1.5, 3 x": {**wide, **strong, **grain(3.0, exp=1.5)},
            "36 mm, exp 2, 1.5 x": {**wide, **strong, **grain(1.5, exp=2.0)},
            "36 mm, exp 2, 3 x": {**wide, **strong, **grain(3.0, exp=2.0)},
            "36 mm, exp 3, 1 x, cap 30": {**wide, **strong, **grain(1.0, exp=3.0, cap=30.0)},
            "36 mm, exp 2, 3 x, 5-16 kHz": {**wide, **strong, **grain(3.0, (5000.0, 16000.0), 2.0)},
            "18 mm, grain 8 x, exp 0.75": {**real, **strong, **grain(8.0)},
            "18 mm, exp 2, 1.5 x": {**real, **strong, **grain(1.5, exp=2.0)},
            "18 mm, exp 2, 3 x": {**real, **strong, **grain(3.0, exp=2.0)},
            "18 mm, exp 2, 3 x, 5-16 kHz": {**real, **strong, **grain(3.0, (5000.0, 16000.0), 2.0)},
            "18 mm, no grain": {**real, **strong},
        },
        # the steep law's level raised to the bassist's top (4 and 8 kHz)
        "tick2": {
            "36 mm, no grain": {**wide, **strong},
            "36 mm, exp 2, 5 x": {**wide, **strong, **grain(5.0, exp=2.0)},
            "36 mm, exp 2, 8 x": {**wide, **strong, **grain(8.0, exp=2.0)},
            "36 mm, exp 2, 6 x, 5-16 kHz": {**wide, **strong, **grain(6.0, (5000.0, 16000.0), 2.0)},
            "36 mm, exp 2, 10 x, 5-16 kHz": {
                **wide,
                **strong,
                **grain(10.0, (5000.0, 16000.0), 2.0),
            },
            "36 mm, exp 2, 5 x, 4-16 kHz": {**wide, **strong, **grain(5.0, (4000.0, 16000.0), 2.0)},
            "36 mm, exp 3, 3 x, cap 30": {**wide, **strong, **grain(3.0, exp=3.0, cap=30.0)},
            "36 mm, exp 1.5, 6 x": {**wide, **strong, **grain(6.0, exp=1.5)},
            "18 mm, exp 2, 5 x": {**real, **strong, **grain(5.0, exp=2.0)},
            "18 mm, exp 2, 5 x, 4-16 kHz": {**real, **strong, **grain(5.0, (4000.0, 16000.0), 2.0)},
            "18 mm, exp 2, 8 x, 5-16 kHz": {**real, **strong, **grain(8.0, (5000.0, 16000.0), 2.0)},
            "36 mm, exp 2, 5 x, no second polarization": {**wide, **grain(5.0, exp=2.0)},
        },
    }


SETS: dict = {}


def run_tail() -> None:
    """The bassist's notes after the bow stops: per band, the level (dB re the held note's) every
    50 ms from the stop. A room would show a step down (the direct sound gone) and then one slow
    fall in every note and band; a dry take falls with the strings and stops at the recorder's
    noise. (A 60 dB time fitted to the fall reads that noise as a 1.5 s room at 4-12 kHz.)"""
    from tutti.strings.bass import reference as br

    for nm in ("E1", "Fs1", "Gs1", "A1", "B1"):
        x, fs = br._load(br.PHIL / f"double-bass_{nm}_15_mezzo-forte_arco-normal.mp3")
        print(f"{nm}: {x.size / fs:.2f} s")
        for a, b in ((60, 250), (250, 1000), (1000, 4000), (4000, 12000)):
            y = signal.sosfiltfilt(signal.butter(4, (a, b), "bandpass", fs=fs, output="sos"), x)
            hop = int(0.005 * fs)
            e = 10 * np.log10(
                np.convolve(y * y, np.ones(6 * hop) / (6 * hop), "same")[::hop] + 1e-20
            )
            held = np.median(e[int(0.4 * e.size) : int(0.6 * e.size)])
            # the stop: the last time within 3 dB of the held level
            i0 = np.flatnonzero(e > held - 3)[-1]
            pts = [e[min(i0 + 10 * k, e.size - 1)] - held for k in range(13)]
            print(
                f"  {a:5}-{b:5} Hz, the stop at {i0 * 0.005:.2f} s: "
                + " ".join(f"{v:+5.0f}" for v in pts)
            )


FRAME = 8  # periods a frame of ``move``
GROUPS = ((1, 4), (5, 12), (13, 30), (31, 60))


def move(x: np.ndarray, fs: float, f0: float) -> list[float]:
    """One held note: the sd over frames of each harmonic's level re the note's (dB, a line taken
    out, the median harmonic of each of ``GROUPS``), of the 4-8 kHz band's level (dB), and of the
    pitch (cents)."""
    w = fn.warp(np.asarray(x, float), fs, f0)
    y, p, n_per = w["y"], w["p"], w["n_per"]
    half = FRAME // 2
    win = np.hanning(FRAME * p)
    amps = np.asarray([
        np.abs(np.fft.rfft(y[i * half * p : (i * half + FRAME) * p] * win))[FRAME * np.arange(1, 61)]
        for i in range((n_per - FRAME) // half)
    ])  # fmt: skip
    out = [np.nan] * len(GROUPS)
    if amps.shape[0] >= 4:
        rel = 20 * np.log10(amps + 1e-12) - 10 * np.log10((amps**2).sum(axis=1))[:, None]
        t = np.arange(rel.shape[0]) - (rel.shape[0] - 1) / 2
        flat = rel - rel.mean(axis=0) - np.outer(t, t @ (rel - rel.mean(axis=0)) / (t @ t))
        out = [float(np.median(flat[:, lo - 1 : hi].std(axis=0))) for lo, hi in GROUPS]
    fsw = w["f0"] * p
    r = signal.sosfiltfilt(signal.butter(4, (4000, 8000), "bandpass", fs=fsw, output="sos"), y)
    n_fr = n_per // FRAME
    e = (r[: n_fr * FRAME * p] ** 2).reshape(n_fr, FRAME * p).mean(axis=1)
    return [*out, float(np.std(10 * np.log10(e + 1e-20))), w["wobble_cents"]]


def run_move(files: list[str]) -> None:
    print(f"{'':44} harmonics' level sd (dB)       4-8 kHz  pitch")
    print(f"{'':44}   1-4   5-12  13-30  31-60     sd dB    cents (median note)")
    for src in ["phil", "iowa01", "iowa12", *files]:
        label, notes = notes_of(src)
        rows = np.asarray([move(x, fs, 440 * 2 ** ((m - 69) / 12)) for x, fs, m in notes])
        if not rows.size:
            continue
        ok = np.isfinite(rows[:, 0])
        print(f"{label[:44]:44} " + " ".join(f"{v:6.2f}" for v in rows[ok, :4].mean(axis=0))
              + f"   {rows[ok, 4].mean():7.2f}  {np.median(rows[:, 5]):7.1f}   ({int(ok.sum())} notes)")  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("split", "tail", "move", "sweep", "render"))
    ap.add_argument("files", nargs="*")
    ap.add_argument("--set", default="tick")
    ap.add_argument("--pick", nargs="*", default=[])
    ap.add_argument("--workers", type=int, default=12)
    a = ap.parse_args()
    SETS.update(_sets())
    if a.what == "tail":
        run_tail()
    elif a.what == "move":
        run_move(a.files)
    elif a.what == "sweep":
        run_sweep(a.set, a.workers)
    elif a.what == "render":
        run_render(a.set, a.pick)
    else:
        run_split(a.files)


if __name__ == "__main__":
    main()
