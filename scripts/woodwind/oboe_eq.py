"""The EQ that turns the main oboe's notes into the players' (docs/woodwind/OBOE_TOP_HANDOFF.md, E):
an intuition, not a fix. No EQ goes into the instrument. Results in ``reports/woodwind/oboe/eq/``.

    uv run python scripts/woodwind/oboe_eq.py curves     # ~1 min: the harmonic spectra
    uv run python scripts/woodwind/oboe_eq.py analyse    # the EQs, uniformity, plots
    uv run python scripts/woodwind/oboe_eq.py listen     # K. 314, held notes, scale, phrase, EQ'd

Each spectrum is the mean power per harmonic over 64 ms frames on each frame's own f0
(``oboe_source.measured_f0`` / ``phasors``, as ``oboe_settle.top_of_recording``), up to 16 kHz,
normalized to its total harmonic power (a shape, level-neutral). An EQ is the per-harmonic dB
difference, put on a log-frequency grid (interpolated in log f, held flat past the ends) and
smoothed to 1/3 octave. The players' spectrum is the mean (dB) of Iowa's and Philharmonia's where
both exist.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "woodwind"))

from tutti.woodwind import air  # noqa: E402
from tutti.woodwind import oboe as ob  # noqa: E402

OUT = ROOT / "reports" / "woodwind" / "oboe" / "eq"
FS = air.FS_SIM
NL = chr(10)
TOP_HZ = 16_000.0
FRAME_S = 0.064
# The model's velocity per dynamic (oboe_design's dynamics: pp 0, mf 2/3, ff 1) and Philharmonia's
# names for them.
VEL = {"pp": 0.0, "mf": 2 / 3, "ff": 1.0}
PHIL_DYN = {"pp": "piano", "mf": "mezzo-forte", "ff": "fortissimo"}
REGISTERS = {
    "low": ("A#3", "B3", "C4", "C#4", "D4", "D#4", "E4", "F4"),
    "mid": ("F#4", "G4", "G#4", "A4", "A#4", "B4", "C5", "C#5"),
    "high": (
        "D5",
        "D#5",
        "E5",
        "F5",
        "F#5",
        "G5",
        "G#5",
        "A5",
        "A#5",
        "B5",
        "C6",
        "C#6",
        "D6",
        "D#6",
        "E6",
        "F6",
    ),
}
NOTES = [n for r in REGISTERS.values() for n in r]
STATS_BAND_HZ = (250.0, 12_000.0)  # the residuals' band (the handoff)
GRID_HZ = 2 ** np.arange(math.log2(50.0), math.log2(24_000.0), 1 / 48)  # 1/48 octave
SMOOTH_OCT = 1 / 3
FLOOR_DB = -70.0  # harmonics under this re the total, in either spectrum, are left out


def register_of(note: str) -> str:
    return next(k for k, v in REGISTERS.items() if note in v)


# --- the spectra ---------------------------------------------------------------------------------


def harmonic_spectrum(x: np.ndarray, fs: float, m: int) -> dict | None:
    """Mean power per harmonic (dB re the total harmonic power) over 64 ms frames, half overlapped,
    each on its own f0; frames under -20 dB re the excerpt's rms or > 100 c off the note are
    skipped."""
    from oboe_source import measured_f0, phasors

    x = np.asarray(x, float)
    f_note = air.hz(m)
    nh = int(TOP_HZ // f_note)
    n = int(FRAME_S * fs)
    rms = np.sqrt(np.mean(x**2))
    pw, f0s = [], []
    for a in range(0, x.size - n, n // 2):
        seg = x[a : a + n]
        if np.sqrt(np.mean(seg**2)) < 0.1 * rms:
            continue
        f0 = measured_f0(seg, fs, f_note)
        if not np.isfinite(f0) or abs(1200 * math.log2(f0 / f_note)) > 100:
            continue
        nk = min(nh, int(TOP_HZ // f0))
        p = np.zeros(nh)
        p[:nk] = np.abs(phasors(seg, fs, f0, nk)) ** 2
        pw.append(p)
        f0s.append(f0)
    if len(pw) < 3:
        return None
    p = np.mean(pw, axis=0)
    db = 10 * np.log10(np.maximum(p / p.sum(), 1e-30))
    f0 = float(np.median(f0s))
    return {
        "f0_hz": round(f0, 2),
        "cents": round(1200 * math.log2(f0 / f_note), 1),
        "frames": len(pw),
        "db": [round(float(v), 2) for v in db],
    }


def _model_job(args) -> tuple:
    note, dyn = args
    import oboe_settle as st

    m = ob.midi_of(note)
    out, _ctl = st.held_run(st.geo_of("main"), m, VEL[dyn])
    x = out["radiated"][int(0.4 * FS) : int(1.9 * FS)]
    return note, dyn, harmonic_spectrum(x, FS, m)


def _phil_segment(note: str, dyn: str):
    from oboe_emitter import phil_whole

    for dur in ("15", "1"):
        p = phil_whole(note, dur, PHIL_DYN[dyn])
        if p is not None:
            y, fs = p
            return y[y.size // 4 : 3 * y.size // 4], fs, dur
    return None


def curves(a) -> None:
    from tutti.core import reference as rf

    res: dict = {"model": {}, "iowa": {}, "phil": {}}
    jobs = [(n, d) for n in NOTES for d in VEL]
    with Pool(min(a.workers, len(jobs))) as pool:
        for note, dyn, s in pool.map(_model_job, jobs):
            if s is not None:
                res["model"].setdefault(dyn, {})[note] = s
    for dyn in VEL:
        for octave in rf.OBOE.octaves:
            for m, seg in rf.notes(dyn, octave, rf.OBOE).items():
                note = ob.name_of(m)
                if note not in NOTES:
                    continue
                s = harmonic_spectrum(seg, 44100.0, m)
                if s is not None and abs(s["cents"]) < 50:  # a cut that went wrong is left out
                    res["iowa"].setdefault(dyn, {})[note] = s
        for note in NOTES:
            p = _phil_segment(note, dyn)
            if p is not None:
                s = harmonic_spectrum(p[0], p[1], ob.midi_of(note))
                if s is not None and abs(s["cents"]) < 50:
                    res["phil"].setdefault(dyn, {})[note] = s | {"file_dur": p[2]}
    for src, d in res.items():
        print(src, {dyn: len(v) for dyn, v in d.items()})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "spectra.json").write_text(json.dumps(res, indent=1) + NL, encoding="utf-8", newline=NL)


# --- the EQs -------------------------------------------------------------------------------------


def _smooth(y: np.ndarray, step_oct: float) -> np.ndarray:
    """A 1/3-octave moving average on a log grid of ``step_oct`` spacing (edges held)."""
    w = max(1, int(round(SMOOTH_OCT / step_oct)))
    pad = np.concatenate([np.full(w, y[0]), y, np.full(w, y[-1])])
    return np.convolve(pad, np.ones(w) / w, "same")[w:-w]


def on_grid(x_k: np.ndarray, d_k: np.ndarray, grid: np.ndarray) -> np.ndarray:
    """Per-harmonic dB on a log grid: interpolated in log x, flat past the ends, smoothed to
    1/3 octave."""
    step = math.log2(grid[1] / grid[0])
    return _smooth(np.interp(np.log2(grid), np.log2(x_k), d_k), step)


def pair_diff(spec: dict, src: str, dst: str, dyn: str, note: str):
    """(harmonic numbers, f_k, dst - src dB) for the harmonics up to 16 kHz above the floor in
    both, or None. ``dst`` 'players': the mean dB of Iowa and Philharmonia."""

    def get(s):
        if s == "players":
            ss = [spec[k].get(dyn, {}).get(note) for k in ("iowa", "phil")]
            ss = [x for x in ss if x is not None]
            if not ss:
                return None
            n = min(len(x["db"]) for x in ss)
            return np.mean([np.array(x["db"][:n]) for x in ss], axis=0)
        x = spec[s].get(dyn, {}).get(note)
        return None if x is None else np.array(x["db"])

    a, b = get(src), get(dst)
    if a is None or b is None:
        return None
    n = min(a.size, b.size)
    k = np.arange(1, n + 1)
    ok = (a[:n] > FLOOR_DB) & (b[:n] > FLOOR_DB)
    if ok.sum() < 2:
        return None
    return k[ok], k[ok] * air.hz(ob.midi_of(note)), (b[:n] - a[:n])[ok]


def _rms(v) -> float:
    v = np.asarray(v, float)
    return float(np.sqrt(np.mean(v**2))) if v.size else float("nan")


H_GRID = 2 ** np.arange(0, math.log2(70.0), 1 / 48)  # harmonic numbers 1-70


def eq_set(spec: dict, src: str, dst: str, dyn: str) -> dict:
    """Per note: the smoothed curve on GRID_HZ and on H_GRID, the raw per-harmonic diffs."""
    out = {}
    for note in NOTES:
        d = pair_diff(spec, src, dst, dyn, note)
        if d is None:
            continue
        k, f, dd = d
        out[note] = {
            "k": k,
            "f": f,
            "d": dd,
            "hz": on_grid(f, dd, GRID_HZ),
            "h": on_grid(k, dd, H_GRID),
        }
    return out


def residuals(es: dict, groups: dict) -> dict:
    """rms (dB, 250 Hz-12 kHz, over each note's harmonics) of each note's raw diffs from: its own
    smoothed curve, its group's median (Hz-aligned and harmonic-aligned) and the global median."""
    glob_hz = np.median([v["hz"] for v in es.values()], axis=0)
    glob_h = np.median([v["h"] for v in es.values()], axis=0)
    reg = {}
    for g, names in groups.items():
        sel = [es[n] for n in names if n in es]
        if sel:
            reg[g] = (
                np.median([v["hz"] for v in sel], axis=0),
                np.median([v["h"] for v in sel], axis=0),
            )
    rows = {}
    for note, v in es.items():
        band = (v["f"] >= STATS_BAND_HZ[0]) & (v["f"] <= STATS_BAND_HZ[1])
        if band.sum() < 1:
            continue
        f, k, d = v["f"][band], v["k"][band], v["d"][band]
        ghz, gh = reg[register_of(note)]
        rows[note] = {
            "own": _rms(d - np.interp(np.log2(f), np.log2(GRID_HZ), v["hz"])),
            "register_hz": _rms(d - np.interp(np.log2(f), np.log2(GRID_HZ), ghz)),
            "register_h": _rms(d - np.interp(np.log2(k), np.log2(H_GRID), gh)),
            "global_hz": _rms(d - np.interp(np.log2(f), np.log2(GRID_HZ), glob_hz)),
            "global_h": _rms(d - np.interp(np.log2(k), np.log2(H_GRID), glob_h)),
            "n": int(band.sum()),
        }
    med = {
        key: round(float(np.median([r[key] for r in rows.values()])), 2)
        for key in ("own", "register_hz", "register_h", "global_hz", "global_h")
    }
    return {
        "median": med,
        "notes": {n: {k: round(v, 2) for k, v in r.items()} for n, r in rows.items()},
        "global_hz": glob_hz,
        "global_h": glob_h,
        "register": reg,
    }


BANDS = ((250, 1000), (1000, 2000), (2000, 4000), (4000, 8000), (8000, 16000))


def band_means(curve: np.ndarray) -> dict:
    """A curve's mean dB per band, re its 250-1000 Hz mean (the shape only)."""
    vals = {}
    for lo, hi in BANDS:
        sel = (GRID_HZ >= lo) & (GRID_HZ < hi)
        vals[f"{lo}-{hi}"] = float(np.mean(curve[sel]))
    ref = vals["250-1000"]
    return {k: round(v - ref, 1) for k, v in vals.items()}


def build(spec: dict) -> dict:
    """Every EQ set the report and the listening need: model -> players / Iowa / Philharmonia and
    Iowa -> Philharmonia, per dynamic."""
    sets = {}
    for src, dst in (("model", "players"), ("model", "iowa"), ("model", "phil"), ("iowa", "phil")):
        for dyn in VEL:
            es = eq_set(spec, src, dst, dyn)
            if len(es) >= 4:
                sets[(src, dst, dyn)] = (es, residuals(es, REGISTERS))
    return sets


def analyse(a) -> None:
    spec = json.loads((OUT / "spectra.json").read_text(encoding="utf-8"))
    sets = build(spec)
    report: dict = {"residual_db": {}, "bands_db": {}, "n_notes": {}}
    for (src, dst, dyn), (es, res) in sets.items():
        key = f"{src}->{dst} {dyn}"
        report["residual_db"][key] = res["median"]
        report["n_notes"][key] = len(es)
        report["bands_db"][key] = {"global": band_means(res["global_hz"])} | {
            g: band_means(c[0]) for g, c in res["register"].items()
        }
        print(f"{key:24s} n {len(es):2d} residual {res['median']}")
        print(f"{'':24s} bands {report['bands_db'][key]['global']}")
    # mf against ff: the body is the same at both dynamics, the source isn't
    mvf = {}
    for src, dst in (("model", "players"), ("iowa", "phil")):
        if (src, dst, "mf") in sets and (src, dst, "ff") in sets:
            emf, eff = sets[(src, dst, "mf")][0], sets[(src, dst, "ff")][0]
            both = [n for n in emf if n in eff]
            diffs = {n: band_means(eff[n]["hz"] - emf[n]["hz"]) for n in both}
            rmsd = [
                _rms(
                    (eff[n]["hz"] - emf[n]["hz"])[(GRID_HZ >= 250) & (GRID_HZ <= 12000)]
                    - np.mean((eff[n]["hz"] - emf[n]["hz"])[(GRID_HZ >= 250) & (GRID_HZ <= 1000)])
                )
                for n in both
            ]
            mvf[f"{src}->{dst}"] = {
                "global_ff_minus_mf": band_means(
                    sets[(src, dst, "ff")][1]["global_hz"] - sets[(src, dst, "mf")][1]["global_hz"]
                ),
                "per_register": {
                    g: band_means(
                        sets[(src, dst, "ff")][1]["register"][g][0]
                        - sets[(src, dst, "mf")][1]["register"][g][0]
                    )
                    for g in REGISTERS
                },
                "median_rms_ff_minus_mf_db": round(float(np.median(rmsd)), 2),
                "notes": diffs,
            }
            print(f"ff - mf {src}->{dst}: {mvf[f'{src}->{dst}']['global_ff_minus_mf']}")
    report["mf_vs_ff"] = mvf
    report["per_note"] = {
        f"{s}->{d} {dy}": {
            n: band_means(v["hz"]) | {"residual": r}
            for n, v in es.items()
            for r in [res["notes"].get(n)]
        }
        for (s, d, dy), (es, res) in sets.items()
    }
    (OUT / "eq.json").write_text(json.dumps(report, indent=1) + NL, encoding="utf-8", newline=NL)
    plots(sets)


def plots(sets: dict) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    colours = {"low": "#c0392b", "mid": "#2471a3", "high": "#239b56"}
    for axis, name in (("hz", "curves_hz.png"), ("h", "curves_harmonic.png")):
        grid = GRID_HZ if axis == "hz" else H_GRID
        fig, axs = plt.subplots(1, 3, figsize=(17, 5.2), sharey=True)
        for ax, dyn in zip(axs, VEL, strict=True):
            if ("model", "players", dyn) not in sets:
                continue
            es, res = sets[("model", "players", dyn)]
            if ("iowa", "phil", dyn) in sets:
                fl = np.array([v[axis] for v in sets[("iowa", "phil", dyn)][0].values()])
                ax.fill_between(
                    grid,
                    np.percentile(fl, 10, axis=0),
                    np.percentile(fl, 90, axis=0),
                    color="0.8",
                    label="Iowa -> Phil, 10-90 %",
                )
            for note, v in es.items():
                ax.plot(grid, v[axis], color=colours[register_of(note)], lw=0.7, alpha=0.55)
            for g, c in res["register"].items():
                ax.plot(
                    grid, c[0 if axis == "hz" else 1], color=colours[g], lw=2.4, label=f"{g} median"
                )
            ax.plot(grid, res[f"global_{axis}"], color="k", lw=2.8, label="global median")
            ax.set_xscale("log")
            ax.set_xlim(*((200, 16000) if axis == "hz" else (1, 70)))
            ax.set_ylim(-40, 25)
            ax.axhline(0, color="0.4", lw=0.6)
            ax.grid(alpha=0.3, which="both")
            ax.set_title(f"{dyn}: players - model ({len(es)} notes)")
            ax.set_xlabel("Hz" if axis == "hz" else "harmonic number")
        axs[0].set_ylabel("dB (spectra normalized to total harmonic power)")
        axs[0].legend(fontsize=8, loc="lower left")
        fig.tight_layout()
        fig.savefig(OUT / name, dpi=110)
        plt.close(fig)
    # the global curves of each dynamic together, and Iowa -> Philharmonia
    fig, axs = plt.subplots(1, 2, figsize=(13, 5))
    for dyn, ls in zip(VEL, (":", "--", "-"), strict=True):
        for (s, d), ax in ((("model", "players"), axs[0]), (("iowa", "phil"), axs[1])):
            if (s, d, dyn) in sets:
                ax.plot(
                    GRID_HZ, sets[(s, d, dyn)][1]["global_hz"], "k", ls=ls, lw=2, label=f"{dyn}"
                )
                for g, c in sets[(s, d, dyn)][1]["register"].items():
                    ax.plot(GRID_HZ, c[0], color=colours[g], ls=ls, lw=1.2)
    for ax, t in zip(axs, ("players - model", "Philharmonia - Iowa"), strict=True):
        ax.set_xscale("log")
        ax.set_xlim(200, 16000)
        ax.axhline(0, color="0.4", lw=0.6)
        ax.grid(alpha=0.3, which="both")
        ax.set_title(f"{t}: global (black) and registers (low red, mid blue, high green)")
        ax.set_xlabel("Hz")
        ax.legend()
    axs[0].set_ylabel("dB")
    fig.tight_layout()
    fig.savefig(OUT / "global.png", dpi=110)
    plt.close(fig)


# --- the listening files -------------------------------------------------------------------------


class Equalizer:
    """The model -> players gain per note and velocity: 'note' (its own curve), 'global' (the
    dynamic's median) or 'register' (its register's median), in dB on GRID_HZ; between dynamics
    interpolated by velocity (pp 0, mf 2/3, ff 1)."""

    def __init__(self, sets: dict, mode: str):
        self.mode = mode
        self.c: dict = {}
        for dyn in VEL:
            if ("model", "players", dyn) not in sets:
                continue
            es, res = sets[("model", "players", dyn)]
            for note in NOTES:
                if mode == "note":
                    v = es.get(note)
                    if v is not None:
                        self.c[(note, dyn)] = v["hz"]
                elif mode == "global":
                    self.c[(note, dyn)] = res["global_hz"]
                else:
                    self.c[(note, dyn)] = res["register"][register_of(note)][0]

    def curve(self, note: str, vel: float) -> np.ndarray:
        have = {d: self.c[(note, d)] for d in VEL if (note, d) in self.c}
        if not have:
            return np.zeros_like(GRID_HZ)
        pts = sorted((VEL[d], c) for d, c in have.items())
        vs = np.array([p[0] for p in pts])
        if vel <= vs[0]:
            return pts[0][1]
        if vel >= vs[-1]:
            return pts[-1][1]
        i = int(np.searchsorted(vs, vel))
        w = (vel - vs[i - 1]) / (vs[i] - vs[i - 1])
        return (1 - w) * pts[i - 1][1] + w * pts[i][1]


def apply_eq(
    x: np.ndarray, fs: float, timeline, eq: Equalizer, xfade_s: float = 0.02
) -> np.ndarray:
    """A time-varying zero-phase EQ by STFT (2048-sample frames at 48 kHz, hop 256; scaled to
    ``fs``): each frame takes its sounding note's curve (the last one begun; held through rests),
    crossfaded in dB from the previous note's over ``xfade_s``. ``timeline``: (t0, note, vel)."""
    from scipy import signal

    n = int(round(2048 * fs / 48000))
    hop = n // 8
    f, t, z = signal.stft(x, fs, window="hann", nperseg=n, noverlap=n - hop)
    lf = np.log2(np.maximum(f, 1.0))
    lg = np.log2(GRID_HZ)
    tl = sorted(timeline)
    cache: dict = {}

    def bins(note, vel):
        key = (note, round(vel, 3))
        if key not in cache:
            cache[key] = np.interp(lf, lg, eq.curve(note, vel))
        return cache[key]

    starts = np.array([e[0] for e in tl])
    gain = np.zeros((f.size, t.size))
    for j, tj in enumerate(t):
        i = max(0, int(np.searchsorted(starts, tj, side="right")) - 1)
        g = bins(tl[i][1], tl[i][2])
        dt = tj - tl[i][0]
        if i > 0 and 0 <= dt < xfade_s:
            w = dt / xfade_s
            g = (1 - w) * bins(tl[i - 1][1], tl[i - 1][2]) + w * g
        gain[:, j] = g
    _, y = signal.istft(z * 10 ** (gain / 20), fs, window="hann", nperseg=n, noverlap=n - hop)
    return y[: x.size]


MODES = {"b_note": "note", "c_global": "global", "d_register": "register"}
LISTEN_NOTES = ("A#3", "C4", "E4", "G4", "C5", "E5", "A5")


def _held_listen_job(args):
    note, dyn = args
    import oboe_settle as st

    out, _ = st.held_run(st.geo_of("main"), ob.midi_of(note), VEL[dyn])
    return note, dyn, out["radiated"][int(0.05 * FS) :]


def _timeline_of_events(ev) -> list:
    return [(e.t_s, ob.name_of(e.midi), e.vel) for e in ev if e.on]


def listen(a) -> None:
    """-20 LUFS dry files in ``listen/``: K. 314's takes (a as rendered, b per-note EQ, c global,
    d register), held notes at mf and ff beside Iowa and Philharmonia, the tongued scale and the
    slurred phrase (``oboe_settle.LISTEN_*``) at mf."""
    import oboe_settle as st
    import soundfile as sf
    from clarinet_depth import write_wav
    from oboe_blade import write_references
    from reed_phrases import schedule
    from scipy import signal

    from tutti.woodwind import oboe_design as od

    spec = json.loads((OUT / "spectra.json").read_text(encoding="utf-8"))
    sets = build(spec)
    eqs = {k: Equalizer(sets, m) for k, m in MODES.items()}
    lst = OUT / "listen"
    log = []

    def write_all(stem: str, x96: np.ndarray, timeline) -> None:
        log.append(write_wav(lst / f"{stem}_a_rendered.wav", x96))
        for tag, eq in eqs.items():
            log.append(write_wav(lst / f"{stem}_{tag}.wav", apply_eq(x96, FS, timeline, eq)))

    k314 = ROOT / "reports" / "woodwind" / a.k314_dir
    for take in a.takes:
        passage = take.split("_")[1][1:]
        perf = "performance.json" if passage == "39-47" else f"performance_{passage}.json"
        notes = json.loads((k314 / perf).read_text(encoding="utf-8"))["notes"]
        x, fs = sf.read(k314 / f"{take}.wav")
        x96 = signal.resample_poly(x, FS // fs, 1) if fs != FS else x
        write_all(take, x96, [(n["t_s"], n["note"], n["vel"]) for n in notes])
        print(f"  {take}", flush=True)
    jobs = [(n, d) for n in LISTEN_NOTES for d in ("mf", "ff")]
    with Pool(min(a.workers, len(jobs))) as pool:
        for note, dyn, x in pool.map(_held_listen_job, jobs):
            write_all(f"{note.replace('#', 's')}_{dyn}", x, [(0.0, note, VEL[dyn])])
    geo = st.geo_of("main")
    for name, groups in (("scale_tongued", st.LISTEN_SCALE), ("phrase_slurred", st.LISTEN_SLURRED)):
        ev, _notes, _sw, seconds = schedule("oboe", groups, st.MF)
        out = od.simulate(geo, od.perform(geo, ev, seconds, seed=1))
        write_all(f"{name}_mf", out["radiated"], _timeline_of_events(ev))
        print(f"  {name}", flush=True)
    write_references(lst, LISTEN_NOTES, dyns=("mf", "ff"))
    (lst / "levels.json").write_text(json.dumps(log, indent=1) + NL, encoding="utf-8", newline=NL)


K314_TAKES = ("k314_b32-47", "k314_b82-90")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split(NL)[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("curves")
    p.add_argument("--workers", type=int, default=12)
    sub.add_parser("analyse")
    p = sub.add_parser("listen")
    p.add_argument("--k314-dir", default="mozart_k314_main1205")
    p.add_argument("--takes", nargs="+", default=list(K314_TAKES))
    p.add_argument("--workers", type=int, default=12)
    a = ap.parse_args()
    {"curves": curves, "analyse": analyse, "listen": listen}[a.cmd](a)


if __name__ == "__main__":
    main()
