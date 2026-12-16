# ruff: noqa: E501  (the tables' prints)
"""The clarinet's marks against the Philharmonia clarinettist
(``tutti.woodwind.clarinet_player``; docs/woodwind/CLARINET_DEEP_REED_PLAN.md, C-014 on).

- ``refs``: what the player's files measure. The phrase files (one note re-tongued, mezzo-forte:
  staccato, staccatissimo, nonlegato, tongued-slur) by the bench's envelope measures
  (``clarinet_tonguing.measure_env``); the flutter-tongued files' pulse (rate, depth); the trill
  files' rate, first note and upper share.
- ``fit``: our line for each mark (the same sounding note at the file's rate, mf, three seeds),
  the same measures, over a few sizes of the mark's habit.
- ``show``: ours at the player's habits beside the references.
- ``listen``: the listening set (reports/woodwind/clarinet/articulations/listen/, -20 LUFS).

    uv run python scripts/woodwind/clarinet_articulations.py refs
    uv run python scripts/woodwind/clarinet_articulations.py fit [--marks stacc stmo ...]
    uv run python scripts/woodwind/clarinet_articulations.py show
    uv run python scripts/woodwind/clarinet_articulations.py listen
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402
from scipy import signal  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import clarinet_tonguing as ct  # noqa: E402

from tutti.core import common  # noqa: E402
from tutti.woodwind import air, study  # noqa: E402
from tutti.woodwind import clarinet as cl  # noqa: E402
from tutti.woodwind import clarinet_player as cp  # noqa: E402

OUT = ROOT / "reports/woodwind/clarinet/articulations"
PHIL = ROOT / "real instrument samples" / "Philharmonia clarinet" / "clarinet"
_NAME = re.compile(r"clarinet_([A-G]s?\d)_([^_]+)_([^_]+)_(.+)\.mp3$")
FILE_OF = {"stacc": "staccato", "stmo": "staccatissimo", "nonleg": "nonlegato", "leg": "tongued-slur"}  # fmt: skip
SEEDS = (1, 2, 3)
KEYS = ("half_ms", "dip_db", "rise_ms", "fall_ms", "over_db", "len_ms")
# the sizes tried per mark: (the habit's field, values)
GRID = {
    "stacc": [{"stacc": v} for v in (0.35, 0.45, 0.55)],
    "stmo": [{"stmo_s": v} for v in (0.03, 0.045, 0.06, 0.08)],
    "nonleg": [{"nonleg": v} for v in (0.75, 0.85, 0.92)],
    "leg": [{"leg_depth": d, "leg_contact_s": c} for d in (0.01, 0.02, 0.05, 0.1) for c in (0.02, 0.04)],  # fmt: skip
}


# the tongued attack's strength, on staccato notes (the clarion's slow start)
ATTACK_GRID = {
    "stacc": [{"stacc": 0.55}]
    + [{"stacc": 0.55, "clarion_attack_over": o, "attack_hold_s": hd} for o in (0.35, 0.5, 0.7) for hd in (0.03, 0.06)]
}


def _midi(file_note: str) -> int:
    return cl.midi_of(file_note.replace("s", "#"))  # the files name the sounding pitch


def _in_range(m: int) -> bool:
    return cl.NOTES[0] <= m <= cl.NOTES[-1]


# --- the references ----------------------------------------------------------------------------


def pulse(env: np.ndarray, fs: float) -> dict:
    """An envelope's pulse over its loud middle (above 0.4 of the upper quartile of the sounding
    part): the strongest rate in 10-60 Hz and the depth (1 - the 5th over the 95th percentile of
    the envelope there)."""
    loud = np.flatnonzero(env > 0.4 * np.percentile(env[env > 0.05 * env.max()], 75))
    if loud.size < int(0.4 * fs):
        return {}
    a, b = loud[0] + int(0.1 * fs), loud[-1] - int(0.1 * fs)
    seg = env[a:b]
    if seg.size < int(0.3 * fs):
        return {}
    slow = signal.sosfiltfilt(signal.butter(2, 8.0, "highpass", fs=fs, output="sos"), seg)
    spec = np.abs(np.fft.rfft(slow * np.hanning(slow.size), 8 * slow.size))
    f = np.fft.rfftfreq(8 * slow.size, 1 / fs)
    band = (f >= 10) & (f <= 60)
    lo, hi = np.percentile(seg, [5, 95])
    return {"hz": round(float(f[band][np.argmax(spec[band])]), 1), "depth": round(float(1 - lo / hi), 3)}  # fmt: skip


def trill_measure(x: np.ndarray, fs: float, m: int) -> dict:
    """A trill file: the pitch track's crossings of the middle between its two notes: cycles a
    second, the time before the first crossing, the share of the time on the upper note."""
    y = signal.resample_poly(x, 1, 2) if fs > 30_000 else x
    fy = fs / 2 if fs > 30_000 else fs
    t, f0, rms = air.yin_track(y, fy, fmin=0.7 * air.hz(m), fmax=1.6 * air.hz(m), hop_s=0.004)
    ok = np.isfinite(f0) & (rms > 0.2 * np.nanmax(rms))
    if ok.sum() < 30:
        return {}
    c = 1200 * np.log2(f0[ok] / air.hz(m))
    tt = t[ok]
    lo, hi = np.percentile(c, [10, 90])
    if hi - lo < 60:
        return {}
    up = c > 0.5 * (lo + hi)
    flips = np.flatnonzero(np.diff(up.astype(int)) != 0)
    if flips.size < 6:
        return {}
    span = tt[flips[-1]] - tt[flips[0]]
    return {
        "interval_c": round(float(hi - lo)),
        "hz": round(float((flips.size - 1) / 2 / span), 2),
        "start_s": round(float(tt[flips[0]] - tt[0]), 3),
        "upper_share": round(float(np.mean(up[flips[0] : flips[-1]])), 2),
        "hz_first_last": [round(float(2.5 / (tt[flips[5]] - tt[flips[0]])), 2), round(float(2.5 / (tt[flips[-1]] - tt[flips[-6]])), 2)],  # fmt: skip
    }


def refs() -> None:
    res: dict = {"phrases": {}, "flutter": {}, "trills": {}}
    for path in sorted(PHIL.glob("clarinet_*_phrase_mezzo-forte_*.mp3")):
        note, _, _, art = _NAME.match(path.name).groups()
        m = _midi(note)
        x, fs = ct._read(path)
        env = ct.envelope(x, fs, air.hz(m))
        if art == "fluttertonguing":
            p = pulse(env, fs)
            if p:
                res["flutter"][note] = p
            continue
        rows = [r for r in ct.measure_env(env, ct.hf_power(x, fs), fs, ct.bounds_auto(env, fs)) if "level_db" in r]  # fmt: skip
        if len(rows) < 3:
            continue
        s = ct.stats(rows[1:])
        s["rate_per_s"] = round(1e3 / float(np.median([r["len_ms"] for r in rows[1:-1]])), 2)
        res["phrases"][f"{note}_{art}"] = s
    for path in sorted(PHIL.glob("clarinet_*_long_mezzo-forte_*-trill.mp3")):
        note, _, _, art = _NAME.match(path.name).groups()
        x, fs = ct._read(path)
        tr = trill_measure(x, fs, _midi(note))
        if tr:
            res["trills"][f"{note}_{art}"] = tr
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "refs.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    print("flutter: note, rate Hz, depth")
    for k, v in res["flutter"].items():
        print(f"   {k:4s} {v['hz']:5.1f} {v['depth']:.2f}")
    fl = list(res["flutter"].values())
    print(f"   medians: {np.median([v['hz'] for v in fl]):.1f} Hz, depth {np.median([v['depth'] for v in fl]):.2f}")
    print("trills: file, interval c, cycles/s (first / last five changes), start s, upper share")
    for k, v in res["trills"].items():
        print(f"   {k:16s} {v['interval_c']:4d} {v['hz']:5.2f} ({v['hz_first_last'][0]:.1f} / {v['hz_first_last'][1]:.1f}) {v['start_s']:.3f} {v['upper_share']:.2f}")
    tr = list(res["trills"].values())
    print(f"   medians: {np.median([v['hz'] for v in tr]):.2f} cycles/s, start {np.median([v['start_s'] for v in tr]):.3f} s, upper {np.median([v['upper_share'] for v in tr]):.2f}")


def references() -> dict:
    return json.loads((OUT / "refs.json").read_text(encoding="utf-8"))


# --- ours ---------------------------------------------------------------------------------------


def phrase_line(m: int, mark: str, rate: float, count: int = 8, vel: float = 0.25) -> list[cp.Note]:
    sp = 1.0 / rate
    return [cp.Note(m, 0.3 + sp * k, sp, vel=vel, art=mark if (k or mark != "leg") else "") for k in range(count)]  # fmt: skip


def _fit_job(job: tuple) -> dict:
    mark, note, rate, over, seed = job
    m = _midi(note)
    h = replace(cp.UNEVEN, **over)
    line = phrase_line(m, mark, rate)
    perf = cp.controls(line, h, seed)
    out = cl.simulate(cl.tune(verbose=False), perf.ctl)
    fs = common.FS
    y = study.to48(out["radiated"])
    env = ct.envelope(y, fs, air.hz(m))
    marks = [n.onset_s for n in line]
    b = ct.bounds_from_marks(env, fs, marks, line[-1].onset_s + line[-1].dur_s)
    rows = [r for r in ct.measure_env(env, ct.hf_power(y, fs), fs, b) if "level_db" in r]
    return {"mark": mark, "note": note, "over": over, "seed": seed, "stats": ct.stats(rows[1:])}


def _cell(v) -> str:
    return "   - " if v is None else f"{v:6.0f}"


def fit(marks: list[str], jobs: int, grid: dict | None = None, name: str = "fit") -> None:
    ref = references()["phrases"]
    cl.tune(verbose=False)
    grid = grid or GRID
    want = []
    for mark in marks:
        for key, s in ref.items():
            note, art = key.split("_")
            if art != FILE_OF[mark] or not _in_range(_midi(note)):
                continue
            want += [(mark, note, s["rate_per_s"], over, seed) for over in grid[mark] for seed in SEEDS]  # fmt: skip
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(_fit_job, want, chunksize=2))
    path = OUT / f"{name}.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    old = [r for r in old if r["mark"] not in marks]
    path.write_text(json.dumps(old + rows), encoding="utf-8", newline="\n")
    table(marks, name)


def table(marks: list[str], name: str = "fit") -> None:
    ref = references()["phrases"]
    rows = json.loads((OUT / f"{name}.json").read_text(encoding="utf-8"))
    for mark in marks:
        sel = [r for r in rows if r["mark"] == mark]
        overs = list({json.dumps(r["over"], sort_keys=True): r["over"] for r in sel}.values())
        notes = list(dict.fromkeys(r["note"] for r in sel))
        print(f"{mark}: per sounding note, the player's file then ours per size: " + " / ".join(KEYS))
        miss = {json.dumps(o, sort_keys=True): [] for o in overs}
        for note in notes:
            r0 = ref[f"{note}_{FILE_OF[mark]}"]
            print(f"   {note:3s} player ({r0['rate_per_s']:.2f}/s) " + " ".join(_cell(r0.get(k, [None])[0]) for k in KEYS))
            for o in overs:
                got = [r["stats"] for r in sel if r["note"] == note and r["over"] == o]
                med = {k: float(np.median([g[k][0] for g in got if k in g])) if any(k in g for g in got) else None for k in KEYS}
                print(f"       {json.dumps(o):44s} " + " ".join(_cell(med[k]) for k in KEYS))
                if med["half_ms"] is not None and med["dip_db"] is not None:
                    miss[json.dumps(o, sort_keys=True)].append((med["half_ms"] / r0["half_ms"][0], med["dip_db"] - r0["dip_db"][0]))
        print("   over the notes: ours / the player's time above half level (median), our dip - the player's dB (median)")
        for k, v in miss.items():
            if v:
                print(f"       {k:44s} x {np.median([a for a, _ in v]):.2f}   {np.median([b for _, b in v]):+5.1f} dB")


FLZ_NOTES = ("E3", "G3", "A3", "D4", "E4", "A4", "B4", "E5", "F5")  # the files', sounding
FLZ_DEPTHS = (0.12, 0.17, 0.23, 0.3, 0.4, 0.5)


def _flz_job(job: tuple) -> dict:
    note, depth, seed = job
    m = _midi(note)
    h = replace(cp.UNEVEN, flz_depth=depth)
    line = [cp.Note(m, 0.3, 1.6, vel=0.25, art="flz", own=(("length", 1.0),))]
    out = cl.simulate(cl.tune(verbose=False), cp.controls(line, h, seed).ctl)
    y = study.to48(out["radiated"])
    env = ct.envelope(y, common.FS, air.hz(m))
    body = env[int(0.6 * common.FS) : int(1.7 * common.FS)]
    return {"note": note, "breath": depth, "seed": seed, "level_db": round(20 * float(np.log10(np.mean(body**2) ** 0.5)), 1),
            "end_blip_db": round(20 * float(np.log10(env[int(1.8 * common.FS) :].max() / np.percentile(body, 95))), 1)} | pulse(env, common.FS)  # fmt: skip


def flutter_fit(jobs: int) -> None:
    """The flutter's depth: the breath's pulse that gives the player's pulse of the sound."""
    ref = references()["flutter"]
    cl.tune(verbose=False)
    want = [(n, d, s) for n in FLZ_NOTES if _in_range(_midi(n)) for d in FLZ_DEPTHS for s in SEEDS]
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(_flz_job, want, chunksize=2))
    (OUT / "flutter_fit.json").write_text(json.dumps(rows), encoding="utf-8", newline="\n")
    print(f"flutter at {cp.PLAIN.flz_hz} Hz: the sound's pulse depth (rate Hz), per breath depth; the player's last")
    for n in FLZ_NOTES:
        cells = []
        for d in FLZ_DEPTHS:
            got = [r for r in rows if r["note"] == n and r["breath"] == d and "depth" in r]
            cells.append(f"{d}: {np.median([r['depth'] for r in got]):.2f} ({np.median([r['hz'] for r in got]):.0f} Hz, {np.median([r['level_db'] for r in got]):.1f} dB, end {np.median([r['end_blip_db'] for r in got]):+.1f})" if got else f"{d}: -")
        print(f"   {n:3s} " + "  ".join(cells) + f"   | {ref[n]['depth']:.2f} ({ref[n]['hz']:.0f})")


# --- the listening set --------------------------------------------------------------------------

LISTEN = OUT / "listen"
LOW, HIGH = "D4", "E5"  # sounding: the chalumeau's written E4, the clarion's written F#5
# name: (the player's file's articulation, our mark)
BESIDE = {
    "01_staccato": ("staccato", "stacc"),
    "02_staccatissimo": ("staccatissimo", "stmo"),
    "03_nonlegato": ("nonlegato", "nonleg"),
    "04_tongued_slur": ("tongued-slur", "leg"),
    "05_flutter": ("fluttertonguing", "flz"),
}
TRILLS = {"06_trill": (("D4", "major-trill", "tr"), ("F5", "minor-trill", "tr1"))}
BEAT_S = 0.6


def _w(name: str) -> int:
    """A written note of the B flat clarinet, as concert MIDI."""
    return cl.midi_of(name) - cl.WRITTEN_SHIFT


def mixed(shift: int) -> list[cp.Note]:
    """An invented phrase with the marks in context (written for the B flat clarinet, ``shift``
    semitones off the clarion's): a breath start swelling into a slur, staccato eighths, an accent
    and a tenuto, a forte-piano, a trill slurred on to a turn, a non legato note, a last note
    tapered by the breath. It stays inside one register (no slur across the break)."""
    b = BEAT_S
    n = lambda name, beat, beats, **kw: cp.Note(_w(name) + shift, 0.6 + b * beat, b * beats, **kw)  # noqa: E731
    return [
        n("C5", 0, 2, art="breath", vel=0.12, shape=((0.0, 0.12), (1.0, 0.3))),
        n("E5", 2, 1, slurred=True, vel=0.3),
        n("F5", 3, 1, slurred=True, vel=0.3),
        n("F5", 4, 0.5, art="stacc"),
        n("E5", 4.5, 0.5, art="stacc"),
        n("C5", 5, 0.5, art="stacc"),
        n("E5", 5.5, 0.5, art="stacc"),
        n("F5", 6, 1, art="acc"),
        n("E5", 7, 1, art="ten"),
        n("D5", 8, 2, art="fp", vel=0.6),
        n("E5", 10, 2, art="tr1", vel=0.25),
        n("D5", 12, 0.5, slurred=True),
        n("C5", 12.5, 0.5, slurred=True),
        n("D5", 13, 1, art="nonleg"),
        n("C5", 14, 3, art="taper", vel=0.25, shape=((0.0, 0.25), (0.3, 0.3), (1.0, 0.1))),
    ]


def accents(m: int) -> list[cp.Note]:
    """One note four times: plain, accented, sforzando, forte-piano."""
    return [cp.Note(m, 0.3 + 1.1 * k, 0.9, vel=0.25, art=a) for k, a in enumerate(("", "acc", "sfz", "fp"))]


def starts(m: int) -> list[cp.Note]:
    """One note twice: tongued and stopped by the tongue, then begun and ended by the breath."""
    return [cp.Note(m, 0.3, 1.2, vel=0.25, own=(("length", 1.0),)), cp.Note(m, 2.6, 1.2, vel=0.25, art="breath taper")]


def _lines() -> dict[str, list[tuple[list[cp.Note], str | None]]]:
    """Per listening file, its parts in order: (our line, or None; the player's file, or None)."""
    ref = references()["phrases"]
    out: dict[str, list] = {}
    for name, (art, mark) in BESIDE.items():
        parts = []
        for note in (LOW, HIGH):
            m = _midi(note)
            file = PHIL / f"clarinet_{note}_phrase_mezzo-forte_{art}.mp3"
            if mark == "flz":
                line = [cp.Note(m, 0.3, 1.6, vel=0.25, art="flz", own=(("length", 1.0),))]
            else:
                line = phrase_line(m, mark, ref[f"{note}_{art}"]["rate_per_s"], count=6)
            parts += [(None, str(file)), (line, None)]
        out[f"{name}_player_then_ours_low_then_high"] = parts
    for name, cases in TRILLS.items():
        parts = []
        for note, art, mark in cases:
            file = PHIL / f"clarinet_{note}_long_mezzo-forte_{art}.mp3"
            line = [cp.Note(_midi(note), 0.3, 2.4, vel=0.25, art=mark, own=(("length", 1.0),))]
            parts += [(None, str(file)), (line, None)]
        out[f"{name}_player_then_ours_major_low_then_minor_high"] = parts
    out["07_plain_accent_sforzando_fortepiano_low_then_high"] = [(accents(_midi(n)), None) for n in (LOW, HIGH)]
    out["08_tongued_then_breath_start_and_taper_low_then_high"] = [(starts(_midi(n)), None) for n in (LOW, HIGH)]
    out["09_phrase_with_marks_clarion"] = [(mixed(0), None)]
    out["10_phrase_with_marks_chalumeau"] = [(mixed(-12), None)]
    return out


def _level(x: np.ndarray) -> np.ndarray:
    """At -20 LUFS, high-passed at 20 Hz, the ends faded."""
    x = signal.sosfilt(signal.butter(2, 20 / (common.FS / 2), "highpass", output="sos"), np.asarray(x, dtype=float))
    fade = int(0.02 * common.FS)
    x[:fade] *= np.linspace(0, 1, fade)
    x[-fade:] *= np.linspace(1, 0, fade)
    return x * common.loudness_gain(x)


def _ours_job(job: tuple) -> tuple:
    name, k, line, seed = job
    perf = cp.controls(line, cp.UNEVEN, seed)
    out = cl.simulate(cl.tune(verbose=False), perf.ctl)
    y = study.to48(out["radiated"])
    from tutti.woodwind import audit

    notes = [(n.midi, n.onset_s, off) for n, (_on, off) in zip(perf.line, perf.keys, strict=True) if off - n.onset_s > 0.08]
    summary = audit.summary(audit.audit(out["radiated"], air.FS_SIM, notes))
    cents = []
    for n, (_on, off) in zip(perf.line, perf.keys, strict=True):
        if off - n.onset_s < 0.12 or n.has("flz"):
            continue
        a, b = n.onset_s + 0.5 * (off - n.onset_s), off - 0.01
        x = signal.resample_poly(out["mouthpiece"][int(a * air.FS_SIM) : int(b * air.FS_SIM)], 1, 2)
        if x.size < 0.03 * air.FS_SIM / 2:
            continue
        _, f0, _ = air.yin_track(x, air.FS_SIM / 2, fmin=110, fmax=2700, frame_s=0.02, hop_s=0.005)
        cents.append(round(1200 * float(np.log2(np.nanmedian(f0) / air.hz(n.midi))), 1) if np.any(np.isfinite(f0)) else None)
    return name, k, seed, y, {"notes": len(notes), "audit": summary, "cents": cents}


def listen(jobs: int, seeds: tuple[int, ...] = SEEDS) -> None:
    """The listening set: seed 1 is written; every seed is screened (the audit, the pitch of each
    note's second half)."""
    import shutil

    import soundfile as sf

    cl.tune(verbose=False)
    files = _lines()
    want = [(name, k, line, seed) for name, parts in files.items() for k, (line, _f) in enumerate(parts) if line for seed in seeds]  # fmt: skip
    with ProcessPoolExecutor(jobs) as ex:
        got = list(ex.map(_ours_job, want))
    if LISTEN.exists():
        shutil.rmtree(LISTEN)
    LISTEN.mkdir(parents=True)
    screen: dict = {}
    gap = np.zeros(int(0.5 * common.FS))
    for name, parts in files.items():
        chunks = []
        for k, (line, file) in enumerate(parts):
            if line is None:
                x, fs = ct._read(Path(file))
                x = signal.resample_poly(x, common.FS, fs) if fs != common.FS else x
                loud = np.flatnonzero(np.abs(x) > 0.02 * np.abs(x).max())
                x = x[max(loud[0] - int(0.1 * common.FS), 0) : loud[-1] + int(0.2 * common.FS)]
                x = x[: int(6.0 * common.FS)]  # the first six seconds of a long file
            else:
                x = next(y for n, j, seed, y, _s in got if (n, j, seed) == (name, k, seeds[0]))
                for n, j, seed, _y, sc in got:
                    if (n, j) == (name, k):
                        screen[f"{name}/part{k}/seed{seed}"] = sc
            chunks += [_level(x), gap]
        sf.write(LISTEN / f"{name}.wav", np.concatenate(chunks[:-1]).astype(np.float32), common.FS)
    (OUT / "screen.json").write_text(json.dumps(screen, indent=1), encoding="utf-8", newline="\n")
    print("screen: file / part / seed: notes audited, faulted | notes' cents (second half), the worst")
    for key, sc in screen.items():
        c = [v for v in sc["cents"] if v is not None]
        lost = sum(v is None for v in sc["cents"])
        worst = max(c, key=abs) if c else None
        print(f"   {key:70s} {sc['audit'].get('audited')} audited, {sc['audit'].get('notes_faulted')} faulted | worst {worst} c, off by > 30 c: {sum(abs(v) > 30 for v in c)}, no pitch: {lost}")
    print(f"done -> {LISTEN}")


def show(jobs: int) -> None:
    """Ours at the player's habits beside the references, every mark with a phrase file."""
    grid = {
        "stacc": [{"stacc": cp.PLAIN.stacc}],
        "stmo": [{"stmo_s": cp.PLAIN.stmo_s}],
        "nonleg": [{"nonleg": cp.PLAIN.nonleg}],
        "leg": [{"leg_depth": cp.PLAIN.leg_depth, "leg_contact_s": cp.PLAIN.leg_contact_s}],
    }
    fit(list(grid), jobs, grid, "show")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)  # fmt: skip
    ap.add_argument("cmd", choices=("refs", "fit", "table", "flutter", "attack", "show", "listen"))
    ap.add_argument("--marks", nargs="+", default=list(GRID))
    ap.add_argument("--jobs", type=int, default=10)
    a = ap.parse_args()
    if a.cmd == "refs":
        refs()
    elif a.cmd == "attack":
        fit(["stacc"], a.jobs, ATTACK_GRID, "attack")
    elif a.cmd == "flutter":
        flutter_fit(a.jobs)
    elif a.cmd == "show":
        show(a.jobs)
    elif a.cmd == "listen":
        listen(a.jobs)
    elif a.cmd == "fit":
        fit(a.marks, a.jobs)
    else:
        table(a.marks)


if __name__ == "__main__":
    main()
