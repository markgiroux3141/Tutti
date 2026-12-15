"""A clarinettist's unsteadiness: what real players' held notes and timing vary by, the same
measured on today's clarinet, and a player's wander sized from it (the user, 2026-12-14: "what
drift and variation is added right now (if any). It would be cool to hear a few takes where the
breath, lip pressure, timing, wandered by human realistic values ... if there's a long sustained
note, it's dead constant"). And the breath's noise against a recorded player's (the same day:
"the breath is very noticeable").

    uv run python scripts/woodwind/clarinet_human.py players    # the recordings
    uv run python scripts/woodwind/clarinet_human.py breath     # the noise between the harmonics
    uv run python scripts/woodwind/clarinet_human.py ours       # the takes, measured alike
    uv run python scripts/woodwind/clarinet_human.py listen     # the takes for the ear

**The measure of a held note** is ``bassoon_wobble.py``'s (every harmonic's complex amplitude in a
Hann window of four periods, hopped 5 ms): over the note's steady stretch the pitch's rms in cents
and the level's in dB in three bands, slow (0.5-3.5 Hz), the vibrato band (3.5-8 Hz) and fast
(8-25 Hz), the linear trend taken off first; here also that trend's own size (``trend_db``,
``trend_c``: the rms of the straight line through the stretch), which is the wander slower than
the note. Notes with a vibrato (the measure's own test) are counted and left out.

**The recordings:** the Iowa clarinettist's scales (anechoic, pp / mf / ff: asked to hold a note),
the Philharmonia clarinettist's 1.5 s notes at four dynamics (a studio, mp3), URMP's clarinet
parts' notes of a second or more (music in a room: the intent is in them, so an upper bound).

**Timing and the level from note to note** have no score here (URMP's woodwind folders hold no
MIDI for most pieces), so they are read on runs of even notes: a note whose own spacing and its
four neighbours' are within 20 % of their median. Its spacing's deviation from the neighbours'
median, as a share (``ioi``); an onset's own noise is that over sqrt(1.5) if onsets err
independently (a spacing holds two of them, the median of four has a little of its own). The
level's step from the note before, in the same runs.

**The wander** (``Wander``, played by ``clarinet_k622_gentle.py --human``): every size is the
recordings' at degree 1.
- The dynamic inside notes: the take's velocity wanders as noise in four bands (the trend's band
  under 0.5 Hz and the three above), a level in dB turned into velocity by the law's own slope
  (below mf the law is linear in dB). The reed and the tube answer a fast change of the breath
  less than a slow one, so each band's size is trimmed until the rendered notes measure as the
  players' (``TRIM``, from ``ours``).
- The onsets: each note's start moves by a draw, a share of its spacing, at most
  ``Wander.onset_max_s`` (sd).
- A phrase's start: the breath's lead and its rise time by a draw (design).
- A repeated note's mark: its depth by a draw (design).
- **Not the lip:** today's clarinet has one embouchure for a whole take (``air.Controls`` carries
  the breath, the tongue and the holes; the reed's opening and stiffness are constants of the
  run), so the pitch moves only as far as the breath moves it. ``ours`` says how far that is.

Writes reports/woodwind/clarinet/human/ (players.json, breath.json, ours.json) and the takes
into reports/woodwind/mozart_k622/human/.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from dataclasses import dataclass, replace
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bassoon_wobble as bw  # noqa: E402

from tutti.core import common  # noqa: E402
from tutti.core import reference as ref  # noqa: E402

OUT = ROOT / "reports" / "woodwind" / "clarinet" / "human"
SAMPLES = ROOT / "real instrument samples"
PHIL = SAMPLES / "Philharmonia clarinet" / "clarinet"
URMP = SAMPLES / "URMP_woodwinds" / "Dataset"
_PHIL = re.compile(r"clarinet_([A-G]s?\d)_([^_]+)_([^_]+)_(.+)\.mp3$")
KEYS = ("trend_c", "slow_c", "vib_c", "fast_c",
        "trend_db", "level_slow_db", "level_vib_db", "level_fast_db")  # fmt: skip
EVEN = 0.20  # a run of even notes: each spacing within this of the run's median


def save(name: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(obj, indent=1), encoding="utf-8", newline="\n")


def load(name: str):
    return json.loads((OUT / f"{name}.json").read_text(encoding="utf-8"))


def _read(path: Path) -> tuple[np.ndarray, int]:
    import soundfile as sf

    x, fs = sf.read(path)
    return (x.mean(axis=1) if x.ndim > 1 else x), fs


def rsd(v) -> float:
    """A robust spread: 1.4826 x the median absolute deviation."""
    v = np.asarray(v, float)
    return float(1.4826 * np.median(np.abs(v - np.median(v)))) if v.size else float("nan")


# --- a held note ---------------------------------------------------------------------------


def held(x: np.ndarray, fs: float, midi: int, t0: float = 0.0, t1: float | None = None) -> dict:
    """One held note's unsteadiness (the module's doc), or {} where it is too short to tell."""
    t1 = x.size / fs if t1 is None else t1
    seg = np.asarray(x[max(int(t0 * fs), 0) : int(t1 * fs)], float)
    need = bw.MIN_STEADY_S + bw.SKIP_START_S + bw.SKIP_END_S
    if seg.size < int(need * fs):
        return {}
    tr = bw.tracks(seg, fs, bw.hz(midi))
    if not tr:
        return {}
    a, b = bw.SKIP_START_S, tr["t"][-1] - bw.SKIP_END_S
    w = bw.wobble(tr, a, b)
    if w is None:
        return {}
    sel = (tr["t"] >= a) & (tr["t"] <= b)
    t = tr["t"][sel]
    out = {k: round(float(w[k]), 3) for k in KEYS if k in w}
    for key, name in (("cents", "trend_c"), ("level_db", "trend_db")):
        slope = float(np.polyfit(t, tr[key][sel], 1)[0])
        out[name] = round(abs(slope) * (t[-1] - t[0]) / math.sqrt(12.0), 3)
        out[name.replace("trend", "slope") + "_per_s"] = round(slope, 3)
    out.update(midi=int(midi), dur_s=round(float(w["dur_s"]), 2), vibrato=bool(w["present"]),
               cents_off=round(1200 * math.log2(tr["f0_hz"] / bw.hz(midi)), 1))  # fmt: skip
    return out


def summary(rows: list[dict]) -> dict:
    """The medians and quartiles over the notes without a vibrato."""
    plain = [r for r in rows if r and not r["vibrato"]]
    out: dict = {"notes": len([r for r in rows if r]), "with_vibrato": len(rows) - len(plain)}
    for k in KEYS:
        v = [r[k] for r in plain if k in r]
        if v:
            out[k] = [round(float(np.percentile(v, q)), 2) for q in (25, 50, 75)]
            out[k + "_n"] = len(v)
    return out


def _iowa(job) -> list[dict]:
    dyn, octave = job
    rows = []
    for m, y in ref.notes(dyn, octave).items():
        r = held(y, 44_100, m)
        if r:
            rows.append(r | {"dyn": dyn})
    return rows


def _phil(path: Path) -> list[dict]:
    note, length, dyn, art = _PHIL.match(path.name).groups()
    x, fs = _read(path)
    a, b = bw.sounding(x, fs)
    r = held(x[a:b], fs, bw.midi_of(note.replace("s", "#")))
    return [r | {"dyn": dyn, "length": length}] if r else []


def _urmp(folder: Path) -> tuple[str, list[dict], dict]:
    wav = next(folder.glob("AuSep_*_cl_*.wav"))
    notes = np.loadtxt(next(folder.glob("Notes_*_cl_*.txt")))  # onset s, f0 Hz, duration s
    x, fs = _read(wav)
    rows = []
    for on, f0, dur in notes:
        if dur >= 1.0:
            r = held(x, fs, int(round(69 + 12 * math.log2(f0 / 440.0))), on, on + dur)
            if r:
                rows.append(r)
    return folder.name, rows, even_runs(x, fs, notes)


def even_runs(x: np.ndarray, fs: float, notes: np.ndarray) -> dict:
    """Timing and the level's steps on runs of even notes (the module's doc)."""
    on = notes[:, 0]
    ioi = np.diff(on)
    env = np.abs(signal.hilbert(x))
    level = []
    for t, _f, d in notes:
        seg = env[int((t + 0.2 * d) * fs) : int((t + 0.8 * d) * fs)]
        level.append(20 * math.log10(max(float(np.sqrt(np.mean(seg**2))) if seg.size else 0, 1e-9)))
    dev, steps, spacing = [], [], []
    for k in range(2, ioi.size - 2):
        near = np.r_[ioi[k - 2 : k], ioi[k + 1 : k + 3]]
        med = float(np.median(near))
        gap = on[k + 1] - (on[k] + notes[k, 2])  # a rest inside the spacing: not a joined run
        if np.all(np.abs(near / med - 1) < EVEN) and abs(ioi[k] / med - 1) < EVEN and gap < 0.25:
            dev.append(ioi[k] / med - 1)
            steps.append(level[k] - level[k - 1])
            spacing.append(med)
    return {"notes": len(dev), "ioi_share": dev, "level_step_db": steps, "spacing_s": spacing}


def players(workers: int) -> None:
    res: dict = {}
    with Pool(workers) as p:
        jobs = [(d, o) for d in ("pp", "mf", "ff") for o in ref.OCTAVES]
        iowa = [r for rows in p.map(_iowa, jobs) for r in rows]
        files = sorted(PHIL.glob("clarinet_*_15_*_normal.mp3"))
        files += sorted(PHIL.glob("clarinet_*_very-long_piano_normal.mp3"))
        phil = [r for rows in p.map(_phil, files) for r in rows]
        folders = [f for f in sorted(URMP.glob("*_cl*")) if not f.name.startswith("23_")]
        urmp = p.map(_urmp, folders)
    res["iowa"] = {d: summary([r for r in iowa if r["dyn"] == d]) for d in ("pp", "mf", "ff")}
    res["iowa"]["all"] = summary(iowa)
    res["philharmonia"] = {
        d: summary([r for r in phil if r["dyn"] == d])
        for d in ("pianissimo", "piano", "forte", "fortissimo")
    }
    res["philharmonia"]["all"] = summary(phil)
    res["urmp"] = {"all": summary([r for _, rows, _ in urmp for r in rows])}
    timing = {}
    for name, _rows, ev in urmp:
        if ev["notes"] >= 12:
            timing[name] = {
                "notes": ev["notes"],
                "spacing_s": round(float(np.median(ev["spacing_s"])), 3),
                "ioi_share": round(rsd(ev["ioi_share"]), 4),
                "onset_share": round(rsd(ev["ioi_share"]) / math.sqrt(1.5), 4),
                "level_step_db": round(rsd(ev["level_step_db"]), 2),
            }
    res["urmp_even_runs"] = timing
    res["urmp_even_runs_median"] = {
        k: round(float(np.median([t[k] for t in timing.values()])), 4)
        for k in ("ioi_share", "onset_share", "level_step_db")
    }
    res["notes"] = {"iowa": iowa, "philharmonia": phil}
    save("players", res)
    show_players()


def show_players() -> None:
    res = load("players")
    print("held notes without a vibrato: the 25th / 50th / 75th percentile")
    print(f"{'':26s}" + "".join(f"{k:>22s}" for k in KEYS))
    for src in ("iowa", "philharmonia", "urmp"):
        for dyn, s in res[src].items():
            cells = "".join(
                f"{'  '.join(f'{v:5.2f}' for v in s[k]):>22s}" if k in s else f"{'-':>22s}"
                for k in KEYS
            )
            print(f"{src + ' ' + dyn:20s}{s['notes']:4d}  {cells}   vibrato {s['with_vibrato']}")
    print("URMP, runs of even notes: the spacing's spread, an onset's share, the level's step")
    for name, t in res["urmp_even_runs"].items():
        print(f"  {name:28s} {t['notes']:4d} notes at {t['spacing_s']:.3f} s: spacing "
              f"{100 * t['ioi_share']:.1f} %, onset {100 * t['onset_share']:.1f} %, level step "
              f"{t['level_step_db']:.2f} dB")  # fmt: skip
    print("  medians:", res["urmp_even_runs_median"])


# --- the breath's noise --------------------------------------------------------------------

NOISE_BANDS = ((500, 2000), (2000, 4000), (4000, 8000), (8000, 16000))


def noise_re_tone(x: np.ndarray, fs: float, f0: float) -> dict:
    """The noise between the harmonics, per band, in dB re the note's whole power: the median
    density of the bins further than a quarter of f0 from every harmonic, times the band's
    width (a median so that a harmonic's skirt or a stray tone doesn't count)."""
    n = 1 << int(math.log2(0.17 * fs))
    f, p = signal.welch(x - np.mean(x), fs, "hann", n, n // 2, scaling="density")
    f0 = bw.refine_f0(np.asarray(x, float), fs, f0)
    off = np.abs((f / f0 + 0.5) % 1.0 - 0.5) > 0.25
    total = float(np.sum(p) * (f[1] - f[0]))
    out = {}
    if total <= 0:  # a note that did not speak
        return out
    for lo, hi in NOISE_BANDS:
        sel = off & (f >= lo) & (f < min(hi, 0.45 * fs))
        if sel.sum() < 8:
            continue
        out[f"{lo}-{hi}"] = round(10 * math.log10(float(np.median(p[sel])) * (hi - lo) / total), 1)
    return out


def _ours_noise(job) -> dict:
    from tutti.woodwind import clarinet as cl

    m, vel = job
    o = cl.blow(cl.tune(verbose=False), m, seconds=2.0, vel=vel)
    y = signal.resample_poly(o["radiated"], 1, 2)
    return {"midi": m, "vel": vel} | noise_re_tone(y[int(0.6 * 48_000) : int(1.9 * 48_000)],
                                                     48_000, bw.hz(m))  # fmt: skip


def breath(workers: int) -> None:
    """Held notes of the Iowa clarinettist (anechoic) and of today's clarinet (the radiated sound
    at 1 m), the same notes: the noise between the harmonics re the note."""
    rows = []
    for dyn in ("pp", "mf", "ff"):
        for octave in ref.OCTAVES:
            for m, y in ref.notes(dyn, octave).items():
                rows.append({"who": "iowa", "dyn": dyn, "midi": m}
                            | noise_re_tone(y, 44_100, bw.hz(m)))  # fmt: skip
    midis = sorted({r["midi"] for r in rows})
    from tutti.woodwind import clarinet as cl

    cl.tune()
    vels = {"pp": 0.0, "p": 0.12, "mf": 0.25, "ff": 0.85}
    with Pool(workers) as p:
        got = p.map(_ours_noise, [(m, v) for m in midis for v in vels.values()])
    name = {v: k for k, v in vels.items()}
    rows += [{"who": "ours", "dyn": name[g.pop("vel")]} | g for g in got]
    table: dict = {}
    for who, dyn in (("iowa", "pp"), ("ours", "pp"), ("ours", "p"), ("iowa", "mf"), ("ours", "mf"),
                     ("iowa", "ff"), ("ours", "ff")):  # fmt: skip
        sel = [r for r in rows if (r["who"], r["dyn"]) == (who, dyn)]
        table[f"{who} {dyn}"] = {
            f"{lo}-{hi}": round(float(np.median([r[f"{lo}-{hi}"] for r in sel
                                                 if f"{lo}-{hi}" in r])), 1)
            for lo, hi in NOISE_BANDS
        }  # fmt: skip
    save("breath", {"medians_db_re_note": table, "notes": rows})
    print("the noise between the harmonics, dB re the note (medians over the notes)")
    print(f"{'':12s}" + "".join(f"{f'{lo}-{hi} Hz':>16s}" for lo, hi in NOISE_BANDS))
    for k, v in table.items():
        print(f"{k:12s}" + "".join(f"{x:16.1f}" for x in v.values()))


# --- the wander ----------------------------------------------------------------------------


@dataclass(frozen=True)
class Wander:
    """A player's wander at degree 1 (the module's doc). Levels in dB rms per band, the onsets
    as a share of the spacing; ``trim``: each band's factor from the dynamic to the sound."""

    degree: float = 1.0
    level_db: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)  # trend, slow, vib, fast
    trim: tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0)
    note_db: float = 0.0  # a note's own level, sd
    onset_share: float = 0.0
    onset_max_s: float = 0.015
    lead_s: float = 0.010  # design: a phrase start's lead, sd
    rise_log: float = 0.15  # design: its rise time, the sd of the log
    pulse_log: float = 0.20  # design: a repeated note's dip (1 - share), the sd of the log


BANDS_HZ = ((0.08, 0.5), (0.5, 3.5), (3.5, 8.0), (8.0, 25.0))
CUT_SD = 2.0
RATE_HZ = 200.0  # the wander's own rate (``dynamics.curve``'s knots are 5 ms apart)


def band_noise(g: np.random.Generator, n: int, lo: float, hi: float) -> np.ndarray:
    """Unit-rms Gaussian noise in [lo, hi) Hz at RATE_HZ (a brick wall in the spectrum)."""
    m = max(n, int(4 * RATE_HZ / lo)) + 256
    sp = np.fft.rfft(g.standard_normal(m))
    f = np.fft.rfftfreq(m, 1 / RATE_HZ)
    sp[(f < lo) | (f >= hi)] = 0.0
    y = np.fft.irfft(sp, m)[128 : 128 + n]
    return y / max(float(np.sqrt(np.mean(y * y))), 1e-30)


def level_track(w: Wander, seed: int, seconds: float) -> tuple[np.ndarray, np.ndarray]:
    """The take's level wander (times s, dB): the four bands, each its own stream."""
    n = int(math.ceil(seconds * RATE_HZ)) + 1
    y = np.zeros(n)
    for k, (lo, hi) in enumerate(BANDS_HZ):
        g = common.rng(seed, f"clarinet-human-level-{k}")
        y += w.degree * w.level_db[k] * w.trim[k] * band_noise(g, n, lo, hi)
    return np.arange(n) / RATE_HZ, y


def draw(g: np.random.Generator, sd: float) -> float:
    """A normal draw cut at CUT_SD."""
    return float(np.clip(g.standard_normal(), -CUT_SD, CUT_SD)) * sd


# dB of level per unit of velocity: below mf the law's own (``loudness.CLARINET_PP_DB`` over
# mf's velocity); above it 9 (the loudness table's slope on seven notes over the registers: 9-12
# at velocity 0.3, 7-10 at 0.4, 7-9 at 0.6). A level moves along that bent line, so a note at mf
# falls as far as it rises (one slope at the note's own velocity made mf's wander 0.90 dB
# where 0.33 was asked: below mf the same velocity is five times the level).
MF_VEL = 0.25
DB_PER_VEL = (10.9 / 0.25, 9.0)
# The player at degree 1. ``level_db``: the Philharmonia clarinettist's held notes, the medians
# over his four dynamics (``players``: trend 0.40, slow 0.33, vibrato band 0.04, fast 0.04 dB).
# ``note_db``: his repeated notes' level from one to the next, the median of 39 phrase files
# (step 0, C-001: 0.96 dB; a staccato phrase, so an upper bound for joined notes).
# ``onset_share``: half of URMP's clarinet parts' on runs of even notes (the median of six 0.074;
# it holds the annotation's own error and the ensemble's give, so an upper bound), an onset's
# spread 15 ms at most and a phrase start's 10 ms. The user's ear, 2026-12-14, on the measured
# 0.074 with 30 ms at most (the trumpet's cap) and a start's 30 ms: the level's wander "is good",
# but "the timing is a little too off ... too off beat" (the theme's slow notes moved up to 60
# ms, a 32nd at its tempo): "tighten this up a bit while keeping the other drift values". The
# trumpet's onsets were likewise adopted at half the measure.
# ``trim``: from ``ours`` (the rendered notes measured against ``level_db`` over a stretch as
# long as his, 1.8 s). The trend's band is stopped at 2.2: the stretch then shows 0.24 dB of
# trend, between Iowa's 0.12 and his 0.40 (a 1.5 s note's own shape is in his figure), and
# reaching 0.40 would take 1.4 dB rms of wander under 0.5 Hz.
HUMAN = Wander(
    degree=1.0,
    level_db=(0.40, 0.33, 0.04, 0.04),
    trim=(2.2, 0.7, 0.3, 1.7),
    note_db=0.96,
    onset_share=0.037,
)


def level_of(v) -> np.ndarray:
    """A velocity's level, dB re velocity 0, on the bent line above."""
    v = np.asarray(v, float)
    lo, hi = DB_PER_VEL
    return np.where(v < MF_VEL, lo * v, lo * MF_VEL + hi * (v - MF_VEL))


def vel_of(db) -> np.ndarray:
    db = np.asarray(db, float)
    lo, hi = DB_PER_VEL
    return np.where(db < lo * MF_VEL, db / lo, MF_VEL + (db - lo * MF_VEL) / hi)


# the wander sets in over SET_IN_S, from SET_IN_AFTER_S after a phrase's first beat (a soft breath
# start is still growing 0.3-0.4 s after its beat: with the wander on it from the beat the
# theme's first G5 read 111 ms late, 31 ms without)
SET_IN_AFTER_S = 0.3
SET_IN_S = 0.4


def wandered(shapes: list, w: Wander, seed: int, seconds: float, first: set[int]) -> list:
    """The notes' dynamics (``dynamics.Shaped``) with the take's level wander on them.
    ``first``: the indices of the notes that start a phrase. On those the wander sets in over
    SET_IN_S, from SET_IN_AFTER_S after the beat: a breath start sits at the note's threshold,
    where a decibel of the dynamic is 70 ms of its lead (the first takes: starts 100-300 ms late,
    one note silent), and the start is the player's practised gesture, with its own draw."""
    t, db = level_track(w, seed, seconds)
    out = []
    for i, s in enumerate(shapes):
        d = np.interp(s.knots_t, t, db)
        if i in first:
            x = np.clip((s.knots_t - s.t0_s - SET_IN_AFTER_S) / SET_IN_S, 0.0, 1.0)
            d = d * (0.5 - 0.5 * np.cos(np.pi * x))
        out.append(replace(s, knots_v=np.clip(vel_of(level_of(s.knots_v) + d), 0.0, 1.0)))
    return out


def humanized(phr: list[list], w: Wander, seed: int) -> list[list]:
    """The phrases with each note's onset and level moved by its own draw: the onset by a share
    of the spacing before it (a phrase's first note keeps its beat: its draw is the breath's),
    the level by ``note_db``. Joined notes stay joined."""
    g_t = common.rng(seed, "clarinet-human-onsets")
    g_v = common.rng(seed, "clarinet-human-notes")
    out = []
    for notes in phr:
        end = notes[-1].t_s + notes[-1].dur_s
        ts = [notes[0].t_s]
        for a, q in zip(notes, notes[1:], strict=False):
            sd = min(w.onset_share * (q.t_s - a.t_s), w.onset_max_s)
            ts.append(max(q.t_s + draw(g_t, w.degree * sd), ts[-1] + 0.02))
        new = []
        for i, q in enumerate(notes):
            t1 = ts[i + 1] if i + 1 < len(ts) else max(end, ts[i] + 0.05)
            db = draw(g_v, w.degree * w.note_db) if i else 0.0  # a start keeps its dynamic
            vel = float(np.clip(vel_of(level_of(q.vel) + db), 0.02, 1.0))
            new.append(replace(q, t_s=ts[i], dur_s=t1 - ts[i], vel=vel))
        out.append(new)
    return out


# --- ours ----------------------------------------------------------------------------------

OURS_NOTES = ("G3", "D4", "G4", "C5", "F5", "A5", "C6")
OURS_VELS = (0.12, 0.25)
SEEDS = (1, 2, 3)
STRETCH_S = 1.79 + bw.SKIP_START_S + bw.SKIP_END_S  # the Philharmonia notes' steady stretch


def _ours_job(job) -> dict:
    import clarinet_k622_gentle as gentle

    from tutti.woodwind import clarinet as cl

    name, vel, seed, w = job
    midi = cl.midi_of(name) - cl.WRITTEN_SHIFT
    out = gentle.held_take(midi, vel, 1.0 + STRETCH_S + 0.4, seed, w)
    y = signal.resample_poly(out["radiated"], 1, 2)
    r = held(y, 48_000, midi, 0.4 + 1.0, 0.4 + 1.0 + STRETCH_S)
    return r | {"note": name, "vel": vel, "seed": seed, "degree": 0.0 if w is None else w.degree}


def ours(workers: int, trim: tuple[float, ...] | None = None) -> None:
    """Single held notes over the registers at p and mf, started by the breath, with and without
    the wander, measured as the players' notes over a stretch as long as the Philharmonia
    clarinettist's."""
    from tutti.woodwind import clarinet as cl

    w = HUMAN if trim is None else replace(HUMAN, trim=tuple(trim))
    cl.tune()
    jobs = [(n, v, s, x) for n in OURS_NOTES for v in OURS_VELS for s in SEEDS for x in (None, w)]
    with Pool(workers) as p:
        rows = p.map(_ours_job, jobs)
    ref_ = load("players")["philharmonia"]["all"]
    res = {"trim": list(w.trim), "rows": rows, "medians": {}}
    print(f"held notes, the medians ({len(OURS_NOTES)} notes x {len(SEEDS)} seeds); trim {w.trim}")
    print(f"{'':22s}" + "".join(f"{k:>15s}" for k in KEYS))
    print(f"{'the player':22s}" + "".join(f"{ref_[k][1]:15.2f}" for k in KEYS))
    for vel in OURS_VELS:
        for deg in (0.0, w.degree):
            sel = [r for r in rows if r["vel"] == vel and r["degree"] == deg and "slow_c" in r]
            med = {k: round(float(np.median([r[k] for r in sel])), 3) for k in KEYS}
            res["medians"][f"{vel}:{deg}"] = med | {"notes": len(sel)}
            print(f"{f'ours vel {vel} deg {deg}':22s}" + "".join(f"{med[k]:15.2f}" for k in KEYS)
                  + f"   ({len(sel)} notes)")  # fmt: skip
    sel = [r for r in rows if r["degree"] == w.degree and "slow_c" in r]
    want = [ref_[k][1] for k in KEYS[4:]]
    got = [float(np.median([r[k] for r in sel])) for k in KEYS[4:]]
    res["next_trim"] = [round(t * a / max(b, 1e-9), 3) for t, a, b in zip(w.trim, want, got,
                                                                          strict=True)]  # fmt: skip
    print("the level's bands, the player's over ours -> the next trim:", res["next_trim"])
    save("ours", res)


# --- the takes -----------------------------------------------------------------------------

# The takes: (the passage, the seed, the file's tag, the wander; None: the plain no-tongue take).
# Twice the players' sizes was heard as "too chaotic" (the user, 2026-12-14) and is not rendered.
TIGHTER = replace(HUMAN, onset_share=0.0185, onset_max_s=0.008, lead_s=0.005)
TAKES = (
    ("II_b1-8", 1, "human0", None),
    ("II_b1-8", 1, "human1", HUMAN),
    ("II_b1-8", 2, "human1", HUMAN),
    ("I_b134-140", 1, "human1", HUMAN),
    ("I_b57-64", 1, "human0", None),
    ("I_b57-64", 1, "human1", HUMAN),
    ("I_b57-64", 2, "human1", HUMAN),
    ("I_b57-64", 1, "human1_tighter", TIGHTER),
)


def _take_job(job):
    import clarinet_k622_gentle as gentle

    key, seed, _tag, w = job
    res = gentle._gentle_job((key, seed, w))
    key, seed, y, rows, summary_, begun, marked, joined, seconds = res
    plain = gentle.phrases(key)
    phr = gentle.controls(key, seed, w)[1]
    shifts = [1e3 * (q.t_s - a.t_s) for pa, pb in zip(plain, phr, strict=True)
              for a, q in zip(pa, pb, strict=True)]  # fmt: skip
    notes = []
    for ph in phr:
        for q in ph:
            if q.dur_s >= 1.0:
                r = held(y, common.FS, q.midi, q.t_s, q.t_s + q.dur_s)
                if r:
                    notes.append(r | {"bar": q.bar, "written": q.written})
    return job[:3], y, rows, summary_, begun, marked, joined, notes, shifts


def listen(workers: int) -> None:
    import clarinet_k622_gentle as gentle

    from tutti.woodwind import clarinet as cl
    from tutti.woodwind import study

    cl.tune()
    with Pool(workers) as p:
        res = p.map(_take_job, TAKES)
    out = study.ROOT / gentle.k.NAME / "human"
    screen = {}
    for (key, seed, tag), y, rows, summ, begun, marked, joined, notes, shifts in res:
        take = f"k622_{key}_{tag}_seed{seed}"
        bad = [r for r in rows if r["result"] != "ok"]
        holes = [j for j in joined if j["hole_db"] < gentle.HOLE_DB]
        med = {k: round(float(np.median([n[k] for n in notes if k in n])), 2)
               for k in KEYS if any(k in n for n in notes)}  # fmt: skip
        screen[take] = {
            "notes": len(rows), "in_tune": len(rows) - len(bad), "not_ok": bad, "audit": summ,
            "starts": begun, "repeated_note_dips_db": marked, "joins": len(joined),
            "holes": holes, "held_notes": len(notes), "held_medians": med,
            "onset_shift_sd_ms": round(float(np.std(shifts)), 1),
            "onset_shift_max_ms": round(float(np.max(np.abs(shifts))), 1),
        }  # fmt: skip
        print(
            f"{take}: {len(rows) - len(bad)} of {len(rows)} in tune; audit "
            f"{summ.get('notes_faulted')} of {summ.get('audited')} faulted; holes {len(holes)}"
            f" of {len(joined)} joins; starts late {[b['late_ms'] for b in begun]} ms; onsets"
            f" moved sd {np.std(shifts):.1f} ms, at most {np.max(np.abs(shifts)):.0f} ms; "
            f"{len(notes)} held notes: {med}",
            flush=True,
        )
        for r in bad:
            print(f"   bar {r['bar']} {r['written_a']}: {r['result']} {r.get('cents', '')}")
        common.finish("human", take, y, root=study.ROOT / gentle.k.NAME)
    (out / "screen.json").write_text(json.dumps(screen, indent=1), encoding="utf-8", newline="\n")
    print(f"done -> {out}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", nargs="+", choices=("players", "show", "breath", "ours", "listen"))
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--trim", type=float, nargs=4, default=None)
    args = ap.parse_args()
    for what in args.what:
        if what == "show":
            show_players()
        elif what == "ours":
            ours(args.workers, args.trim)
        else:
            {"players": players, "breath": breath, "listen": listen}[what](args.workers)


if __name__ == "__main__":
    main()
