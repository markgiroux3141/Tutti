"""The clarinet's tongued attacks at speed, and today's clarinet against measured players
(docs/woodwind/CLARINET_DEEP_REED_PLAN.md, step 0; the user, 2026-12-14: the clarinet "has a little
difficulty with fast attacks"). Nothing in the package changes: today's clarinet is played as it is.

Invented phrases that isolate a tongued attack at speed (written pitch):
- ``rep_<note>``: one note re-tongued at 4, 6, 8, 10, 12 a second (1.5 s of notes a take), in the
  chalumeau (E3, G3, C4), the throat (G4, A#4) and the clarion (B4, D5, G5, C6). Today's clarinet
  ends at written C6: it has no altissimo.
- runs: a tongued scale in the low register, one through the break, one in the clarion, and an
  arpeggio over the three registers, each note a 4th to a 12th of a second.
Articulations are the keys' timing, as everywhere in the clarinet's player (``air.perform``: the
tongue lies on the reed from a key's release until ``air.TONGUE_DELAY_S`` after the next key):
"tongued" (the phrase bench's and K. 622's detached note: the key held 85 % of the note), "portato"
(the tongue's contact 37 ms whatever the tempo: Pàmies-Vilà, Hofmann & Chatziioannou 2018, Table 1),
"staccato" (45 %, the bench's and K. 622's). Dynamics: the bench's velocities p 0.12, mf 0.25,
f 0.6.
Every take is drawn over seeds (the fingers' and the breath's random parts).

Per note, on the radiated sound (the same code reads the recordings, ``players``):
- the envelope: |x|'s running maximum over two periods of the take's lowest note, averaged over two
  more (Pàmies-Vilà et al.'s upper envelope, their Sec. 2.4, on the sound, not the mouthpiece);
- a note's bounds: the envelope's minimum near each onset; ``rise_ms`` from the first 5 % of the
  note's peak (the bound, where the sound has not fallen under 5 %) to its first 95 %;
  ``rise_steady_ms`` to 95 % of the note's steady level (the envelope's median where it is over half
  the peak: an attack's overshoot does not shorten it); ``dip_db`` the envelope at the bound before
  the note re its peak (how far the sound falls between two notes); ``half_ms`` the time over half
  the peak; ``level_db`` the peak;
- ``click_db``: the loudest 2 ms of the 6-16 kHz band from the bound to the note's 95 %, over that
  band's median through the note's body (docs/woodwind/WOODWIND_PLAN.md "The fingers' clicks": real
  players' tongued starts read under 15 dB).
On the mouthpiece (ours only): the phrase bench's pitch read (``reed_phrases.measure``: settle_ms,
wrong_ms, cents, ok / late / wrong / silent), ``lat_ms`` from the key to half the note's peak, and
Pàmies-Vilà et al.'s own measures (``tutti.woodwind.depth.articulation.measure``: T_A, T_ce, ...).
A note's level is then read against the same note at 4 a second (``table``): "weak" 6 dB under it,
"lost" 20 dB under it.

    uv run python scripts/woodwind/clarinet_tonguing.py baseline   # the handoff's table again
    uv run python scripts/woodwind/clarinet_tonguing.py players    # the recorded clarinettists
    uv run python scripts/woodwind/clarinet_tonguing.py run [--seeds 1 2 3] [--only rep_D5 ...]
    uv run python scripts/woodwind/clarinet_tonguing.py table
    uv run python scripts/woodwind/clarinet_tonguing.py listen     # the listening set, worst first
        -> reports/woodwind/clarinet/deep_reed/step0/
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy import ndimage, signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "woodwind"))

from tutti.woodwind import air  # noqa: E402
from tutti.woodwind import clarinet as cl  # noqa: E402

OUT = ROOT / "reports" / "woodwind" / "clarinet" / "deep_reed" / "step0"
SAMPLES = ROOT / "real instrument samples"
FS = 48_000
LUFS = -20.0
RATES = (4, 6, 8, 10, 12)
DYN = {"p": 0.12, "mf": 0.25, "f": 0.6}  # scripts/woodwind/reed_phrases.py DYN["clarinet"]
ARTS = ("tongued", "portato", "staccato")
PORTATO_TC_S = 0.037  # Pàmies-Vilà et al. 2018, Table 1: the tongue's contact, portato
REGISTERS = {
    "chalumeau": ("E3", "G3", "C4"),
    "throat": ("G4", "A#4"),
    "clarion": ("B4", "D5", "G5", "C6"),
}
REPEAT_S = 1.5  # a repeated-note take: this long at every rate
RUNS = {
    "run_low_scale": "G3 A3 B3 C4 D4 E4 F#4 G4 F#4 E4 D4 C4 B3 A3 G3",
    "run_break_scale": "E4 F4 G4 A4 A#4 B4 C5 D5 E5 D5 C5 B4 A#4 A4 G4 F4 E4",
    "run_clarion_scale": "B4 C5 D5 E5 F5 G5 A5 B5 C6 B5 A5 G5 F5 E5 D5 C5 B4",
    "run_arpeggio": "C4 E4 G4 C5 E5 G5 C6 G5 E5 C5 G4 E4 C4",
}
WEAK_DB = -6.0
LOST_DB = -20.0
START_S = 0.15
TAIL_S = 0.35


def register_of(written: str) -> str:
    m = cl.midi_of(written)
    if m <= cl.midi_of("F#4"):
        return "chalumeau"
    return "throat" if m <= cl.midi_of("A#4") else "clarion"


def phrases() -> dict[str, list[str]]:
    out = {f"rep_{n}": [n] for notes in REGISTERS.values() for n in notes}
    out |= {k: v.split() for k, v in RUNS.items()}
    return out


def notes_of(phrase: str) -> list[str]:
    """A phrase's notes; ``rep_<note>`` is any written note repeated."""
    known = phrases()
    return known[phrase] if phrase in known else [phrase.removeprefix("rep_")]


def key_share(art: str, period_s: float) -> float:
    """The share of a note's time its key is held."""
    if art == "tongued":
        return 0.85
    if art == "staccato":
        return 0.45
    if art == "portato":
        return max(1.0 - (PORTATO_TC_S - air.TONGUE_DELAY_S) / period_s, 0.5)
    raise ValueError(art)


def schedule(phrase: str, rate: float, art: str) -> list[tuple[str, float, float]]:
    """(written, key on, key off) per note."""
    names = notes_of(phrase)
    if len(names) == 1:
        names = names * round(REPEAT_S * rate)
    period = 1.0 / rate
    hold = key_share(art, period) * period
    return [(n, START_S + k * period, START_S + k * period + hold) for k, n in enumerate(names)]


# --- the measures (a render or a recording) -----------------------------------------------------


def envelope(x: np.ndarray, fs: float, f_low_hz: float) -> np.ndarray:
    w = max(int(round(2 * fs / f_low_hz)), int(0.002 * fs))
    return ndimage.uniform_filter1d(ndimage.maximum_filter1d(np.abs(x), w), w)


def hf_power(x: np.ndarray, fs: float) -> np.ndarray:
    """The 6-16 kHz band's power in 2 ms windows (per sample)."""
    hi = min(16_000.0, 0.45 * fs)
    y = signal.sosfilt(signal.butter(4, (6000.0, hi), "bandpass", fs=fs, output="sos"), x)
    return ndimage.uniform_filter1d(y * y, int(0.002 * fs))


def bounds_from_marks(env: np.ndarray, fs: float, marks_s: list[float], end_s: float) -> list[int]:
    """A bound per note: the envelope's minimum near each onset mark (40 % of the gap to the mark
    before it, at most 60 ms, to 40 % of the gap after it, at most 40 ms); the last note's end."""
    b = []
    for k, t in enumerate(marks_s):
        before = 0.06 if k == 0 else min(0.06, 0.4 * (t - marks_s[k - 1]))
        after = min(0.04, 0.4 * ((marks_s[k + 1] if k + 1 < len(marks_s) else end_s) - t))
        i0, i1 = max(int((t - before) * fs), 0), min(int((t + after) * fs), env.size - 1)
        b.append(i0 + int(np.argmin(env[i0 : max(i1, i0 + 1)])))
    b.append(min(int(end_s * fs), env.size - 1))
    return b


def bounds_auto(env: np.ndarray, fs: float) -> list[int]:
    """Bounds of a recording of separate notes: the minima between the envelope's peaks (8 dB
    prominent on a 15 ms mean, 80 ms apart), the first and last where it passes 30 dB under."""
    sm = ndimage.uniform_filter1d(env, int(0.015 * fs))
    db = 20 * np.log10(np.maximum(sm, 1e-12) / sm.max())
    pk, _ = signal.find_peaks(db, prominence=8.0, distance=int(0.08 * fs), height=-25.0)
    if pk.size == 0:
        return []
    lo = np.flatnonzero(db[: pk[0]] < db[pk[0]] - 30)
    hi = np.flatnonzero(db[pk[-1] :] < db[pk[-1]] - 30)
    b = [int(lo[-1]) if lo.size else 0]
    b += [int(a + np.argmin(env[a:c])) for a, c in zip(pk[:-1], pk[1:], strict=True)]
    b.append(int(pk[-1] + hi[0]) if hi.size else env.size - 1)
    return b


def measure_env(env: np.ndarray, hf: np.ndarray, fs: float, bounds: list[int]) -> list[dict]:
    rows = []
    for a, b in zip(bounds[:-1], bounds[1:], strict=True):
        seg = env[a:b]
        if seg.size < 8 or seg.max() <= 0:
            rows.append({"t_s": a / fs})
            continue
        peak = float(seg.max())
        i5 = int(np.argmax(seg >= 0.05 * peak))
        i50 = int(np.argmax(seg >= 0.5 * peak))
        i95 = int(np.argmax(seg >= 0.95 * peak))
        over = np.flatnonzero(seg >= 0.5 * peak)
        steady = float(np.median(seg[over]))
        s95 = int(np.argmax(seg >= 0.95 * steady))
        j95 = int(np.flatnonzero(seg >= 0.95 * steady)[-1])
        j5 = int(np.flatnonzero(seg >= 0.05 * peak)[-1])
        silent = seg[0] < 0.05 * peak
        start = i5 if silent else 0
        body = hf[a + s95 : a + max(j95, s95 + 1)]
        att = hf[max(a - int(0.005 * fs), 0) : a + max(i95, 1)]
        click = 10 * math.log10(max(float(att.max()), 1e-30) / max(float(np.median(body)), 1e-30))
        rows.append(
            {
                "t_s": round(a / fs, 4),
                "t50_s": round((a + i50) / fs, 4),
                "level_db": round(20 * math.log10(peak), 2),
                "steady_db": round(20 * math.log10(steady), 2),
                "over_db": round(20 * math.log10(peak / steady), 2),
                "dip_db": round(20 * math.log10(max(float(seg[0]), 1e-12) / peak), 1),
                "rise_ms": round(1e3 * (i95 - start) / fs, 1),
                "rise_steady_ms": round(1e3 * (s95 - start) / fs, 1),
                "fall_ms": round(1e3 * (j5 - j95) / fs, 1),
                "half_ms": round(1e3 * over.size / fs, 1),
                "len_ms": round(1e3 * (b - a) / fs, 1),
                "click_db": round(click, 1),
            }
        )
    return rows


def stats(rows: list[dict], keys=None) -> dict:
    """Medians (and the 10th-90th percentiles) of the measures over notes that have them."""
    keys = keys or (
        "rise_ms",
        "rise_steady_ms",
        "fall_ms",
        "half_ms",
        "len_ms",
        "dip_db",
        "over_db",
        "click_db",
    )
    out = {"notes": len(rows)}
    for k in keys:
        v = np.array([r[k] for r in rows if r.get(k) is not None and np.isfinite(r[k])])
        if v.size:
            out[k] = [round(float(np.median(v)), 1)] + [
                round(float(np.percentile(v, q)), 1) for q in (10, 90)
            ]
    lv = np.array([r["level_db"] for r in rows if "level_db" in r])
    if lv.size > 2:
        out["level_sd_db"] = round(float(np.std(lv[1:])), 2)  # without the first note
    return out


# --- today's clarinet --------------------------------------------------------------------------


def render(phrase: str, rate: float, art: str, dyn: str, seed: int) -> tuple[dict, dict, list]:
    """(the engine's output, the controls, the schedule) of one take."""
    notes = schedule(phrase, rate, art)
    ev = []
    for w, on, off in notes:
        m = cl.midi_of(w) - cl.WRITTEN_SHIFT
        ev += [air.Event(on, m, True, DYN[dyn]), air.Event(off, m, False)]
    seconds = notes[-1][2] + TAIL_S
    ctl = cl.perform(sorted(ev, key=lambda e: (e.t_s, e.on)), seconds, seed=seed)
    return cl.simulate(cl.tune(verbose=False), ctl), ctl, notes


def take_rows(job) -> list[dict]:
    import reed_phrases as rp

    from tutti.woodwind.depth import articulation as ar

    phrase, rate, art, dyn, seed = job
    out, ctl, notes = render(phrase, rate, art, dyn, seed)
    rad = signal.resample_poly(out["radiated"], 1, 2)
    mp = signal.resample_poly(out["mouthpiece"], 1, 2)
    midis = [cl.midi_of(w) - cl.WRITTEN_SHIFT for w, *_ in notes]
    f_low = min(air.hz(m) for m in midis)
    end = notes[-1][2] + 0.25
    marks = [on for _, on, _ in notes]
    env = envelope(rad, FS, f_low)
    rows = measure_env(env, hf_power(rad, FS), FS, bounds_from_marks(env, FS, marks, end))
    env_mp = envelope(mp, FS, f_low)
    mp_rows = measure_env(env_mp, hf_power(mp, FS), FS, bounds_from_marks(env_mp, FS, marks, end))
    keyed = [(m, on, off, "t") for m, (_, on, off) in zip(midis, notes, strict=True)]
    pitch = rp.measure(mp, FS, keyed)
    # Pàmies-Vilà et al.'s own read is built for their tempi (2 and 4 notes a second): its windows
    # overlap past about 6 a second, so it is taken there only
    pv = None
    if rate <= 6:
        try:
            pv = ar.measure(
                out,
                ctl,
                [ar.Note(w, on, off, True, k == 0) for k, (w, on, off) in enumerate(notes)],
            )
        except ValueError:
            pv = None
    res = []
    for k, (w, on, _off) in enumerate(notes):
        m = mp_rows[k]
        r = rows[k] | {
            "phrase": phrase, "rate": rate, "art": art, "dyn": dyn, "seed": seed, "k": k,
            "note": w, "register": register_of(w),
            "lat_ms": round(1e3 * (m.get("t50_s", math.nan) - on), 1),
            "mp_level_db": m.get("level_db"),
            "mp_rise_ms": m.get("rise_ms"),
            "mp_rise_steady_ms": m.get("rise_steady_ms"),
            "mp_dip_db": m.get("dip_db"),
            "mp_fall_ms": m.get("fall_ms"),
            "pitch": pitch[k].get("result"),
            "cents": pitch[k].get("cents"),
            "settle_ms": pitch[k].get("settle_ms"),
            "wrong_ms": pitch[k].get("wrong_ms"),
        }  # fmt: skip
        if pv is not None:
            pvn = pv["notes"][k]
            r |= {
                "pv_T_A_ms": round(pvn["T_A_ms"], 1),
                "pv_T_A_steady_ms": round(pvn["T_A_steady_ms"], 1),
                "pv_env_over_pm": round(pvn["env_mean_kpa"] / pvn["pm_mean_kpa"], 3),
                "shut": round(pvn["shut_share"], 3),
            }
            if k and pv["transitions"][k - 1]["T_ce_ms"] is not None:
                r["pv_T_ce_ms"] = round(pv["transitions"][k - 1]["T_ce_ms"], 1)
                r["pv_T_c_ms"] = round(pv["transitions"][k - 1]["T_c_ms"], 1)
        res.append(r)
    return res


def run(only: list[str] | None, seeds: list[int], workers: int, name: str) -> None:
    cl.tune(verbose=False)
    jobs = [
        (p, r, a, d, s)
        for p in (only or phrases())
        for r in RATES
        for a in ARTS
        for d in DYN
        for s in seeds
    ]
    with Pool(min(workers, len(jobs))) as pool:
        res = pool.map(take_rows, jobs, chunksize=4)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.json"
    rows = [r for take in res for r in take]
    if only and path.exists():
        old = json.loads(path.read_text(encoding="utf-8"))
        rows = [r for r in old if r["phrase"] not in only] + rows
    path.write_text(json.dumps(rows), encoding="utf-8", newline="\n")
    print(f"{len(jobs)} takes, {len(rows)} notes -> {path}")


def judged(rows: list[dict]) -> list[dict]:
    """Each note's level re the same note (phrase, articulation, dynamic, place in the phrase) at
    the slowest rate (the median over its seeds and, in a repeated-note take, its notes after the
    first), and its verdict: lost / weak (the level), wrong / late (the pitch read), ok."""
    ref: dict = {}
    for r in rows:
        if r["rate"] == RATES[0] and "level_db" in r and r["k"] > 0:
            k = r["k"] if r["phrase"].startswith("run_") else 0
            ref.setdefault((r["phrase"], r["art"], r["dyn"], k), []).append(r["level_db"])
    out = []
    for r in rows:
        k = r["k"] if r["phrase"].startswith("run_") else 0
        base = ref.get((r["phrase"], r["art"], r["dyn"], k))
        r = dict(r)
        if "level_db" not in r or base is None:
            r["verdict"] = "lost"
        else:
            r["rel_db"] = round(r["level_db"] - float(np.median(base)), 2)
            if r["rel_db"] < LOST_DB or r["pitch"] == "silent":
                r["verdict"] = "lost"
            elif r["rel_db"] < WEAK_DB:
                r["verdict"] = "weak"
            elif r["pitch"] in ("wrong", "late"):
                r["verdict"] = r["pitch"]
            else:
                r["verdict"] = "ok"
        out.append(r)
    return out


def _med(rows, key, digits=0):
    v = [r[key] for r in rows if r.get(key) is not None and np.isfinite(r[key])]
    return "-" if not v else f"{float(np.median(v)):.{digits}f}"


def _counts(rows) -> str:
    c = {v: sum(r["verdict"] == v for r in rows) for v in ("ok", "late", "wrong", "weak", "lost")}
    bad = " ".join(f"{n} {v}" for v, n in c.items() if v != "ok" and n)
    return f"{c['ok']} / {len(rows)}" + (f" ({bad})" if bad else "")


def table(name: str) -> None:
    rows = judged(json.loads((OUT / f"{name}.json").read_text(encoding="utf-8")))
    rows = [r for r in rows if r["k"] > 0]  # a take's first note starts from silence: apart
    lines = [
        "# Today's clarinet, tongued notes at speed (step 0)",
        "",
        "Notes after a take's first. ok / all, then what the others are; the level re the same "
        "note at 4 a second (median, worst); the key to half level on the mouthpiece; the rise "
        "5-95 % of the radiated envelope; the fall between notes (radiated; mouthpiece); the "
        "start's click.",
        "",
    ]
    head = (
        "| what | dyn | art | rate /s | ok | level dB (worst) | key to half ms | rise ms | "
        "dip dB (mouthpiece) | click dB |"
    )
    sep = "|---" * 10 + "|"

    def block(title, pick):
        lines.extend([f"## {title}", "", head, sep])
        for what in pick:
            for dyn in DYN:
                for art in ARTS:
                    for rate in RATES:
                        rs = [
                            r for r in rows
                            if pick[what](r) and (r["dyn"], r["art"], r["rate"]) == (dyn, art, rate)
                        ]  # fmt: skip
                        if not rs:
                            continue
                        rel = [r["rel_db"] for r in rs if "rel_db" in r]
                        lines.append(
                            f"| {what} | {dyn} | {art} | {rate} | {_counts(rs)} | "
                            f"{np.median(rel):+.1f} ({min(rel):+.1f}) | {_med(rs, 'lat_ms')} | "
                            f"{_med(rs, 'rise_ms')} | "
                            f"{_med(rs, 'dip_db')} ({_med(rs, 'mp_dip_db')}) | "
                            f"{_med(rs, 'click_db')} |"
                        )
        lines.append("")

    block(
        "One note repeated, by register",
        {
            g: (lambda r, g=g: r["phrase"].startswith("rep_") and r["register"] == g)
            for g in REGISTERS
        },
    )
    block("Runs", {p: (lambda r, p=p: r["phrase"] == p) for p in RUNS})
    lines.extend(["## One note repeated, by note (all dynamics and articulations)", ""])
    lines.append("| note | " + " | ".join(f"{r} /s" for r in RATES) + " |")
    lines.append("|---" * (len(RATES) + 1) + "|")
    for notes in REGISTERS.values():
        for n in notes:
            cells = [
                _counts([r for r in rows if r["phrase"] == f"rep_{n}" and r["rate"] == rate])
                for rate in RATES
            ]
            lines.append(f"| {n} | " + " | ".join(cells) + " |")
    lines.append("")
    (OUT / f"{name}_table.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    takes: dict = {}
    for r in rows:
        takes.setdefault((r["phrase"], r["rate"], r["art"], r["dyn"], r["seed"]), []).append(r)
    scored = []
    for key, rs in takes.items():
        bad = [r for r in rs if r["verdict"] != "ok"]
        scored.append(
            {
                "take": list(key),
                "notes": len(rs),
                "bad": len(bad),
                "verdicts": [r["verdict"] for r in rs],
                "worst_db": min((r.get("rel_db", -99) for r in rs), default=0),
                "level_sd_db": round(float(np.std([r.get("rel_db", -30) for r in rs])), 2),
                "click_db": float(_med(rs, "click_db", 1)) if _med(rs, "click_db") != "-" else None,
            }
        )
    scored.sort(key=lambda s: (-s["bad"] / s["notes"], s["worst_db"]))
    (OUT / f"{name}_takes.json").write_text(json.dumps(scored), encoding="utf-8", newline="\n")
    tot = {v: sum(r["verdict"] == v for r in rows) for v in ("ok", "late", "wrong", "weak", "lost")}
    print(tot, f"-> {OUT / f'{name}_table.md'}")


# --- the recorded players ----------------------------------------------------------------------

_PHIL = re.compile(r"clarinet_([A-G]s?\d)_([^_]+)_([^_]+)_(.+)\.mp3$")


def _read(path: Path) -> tuple[np.ndarray, int]:
    import soundfile as sf

    x, fs = sf.read(path)
    return (x.mean(axis=1) if x.ndim > 1 else x), fs


def players() -> None:
    """The same envelope measures on the Philharmonia clarinettist (one note re-tongued in a phrase,
    and single quarter-second notes at four dynamics) and on URMP's clarinet parts (the annotated
    onsets; a note counts as tongued where the sound falls 6 dB or more before it)."""
    res: dict = {"philharmonia_phrases": {}, "philharmonia_short": {}, "urmp": {}}
    phil = SAMPLES / "Philharmonia clarinet" / "clarinet"
    for path in sorted(phil.glob("clarinet_*_phrase_mezzo-forte_*.mp3")):
        note, _, _, art = _PHIL.match(path.name).groups()
        if art not in ("staccato", "staccatissimo", "nonlegato", "tongued-slur"):
            continue
        x, fs = _read(path)
        m = cl.midi_of(note.replace("s", "#"))  # the files name the sounding pitch
        env = envelope(x, fs, air.hz(m))
        rows = measure_env(env, hf_power(x, fs), fs, bounds_auto(env, fs))
        rows = [r for r in rows if "level_db" in r]
        if len(rows) < 3:
            continue
        s = stats(rows[1:])
        s["rate_per_s"] = round(1e3 / float(np.median([r["len_ms"] for r in rows[1:-1]])), 2)
        s["register"] = register_of(cl.name_of(m + cl.WRITTEN_SHIFT))
        res["philharmonia_phrases"][f"{note}_{art}"] = s
    for path in sorted(phil.glob("clarinet_*_025_*_normal.mp3")):
        note, _, dyn, _ = _PHIL.match(path.name).groups()
        x, fs = _read(path)
        m = cl.midi_of(note.replace("s", "#"))
        if not cl.midi_of("D3") <= m <= cl.midi_of("A#5"):  # today's clarinet's range, sounding
            continue
        env = envelope(x, fs, air.hz(m))
        b = bounds_auto(env, fs)
        if len(b) != 2:
            continue
        r = measure_env(env, hf_power(x, fs), fs, b)[0]
        if "level_db" in r:
            reg = register_of(cl.name_of(m + cl.WRITTEN_SHIFT))
            res["philharmonia_short"].setdefault(f"{reg}_{dyn}", []).append(r)
    res["philharmonia_short"] = {k: stats(v) for k, v in sorted(res["philharmonia_short"].items())}
    bins = ((0.0, 0.11), (0.11, 0.15), (0.15, 0.21), (0.21, 0.35), (0.35, 9.0))
    pooled: dict = {}
    for folder in sorted((SAMPLES / "URMP_woodwinds" / "Dataset").glob("*_cl*")):
        wav = next(folder.glob("AuSep_*_cl_*.wav"), None)
        ann = next(folder.glob("Notes_*_cl_*.txt"), None)
        if wav is None or ann is None or folder.name.startswith("23_"):  # 23 is 21's take
            continue
        x, fs = _read(wav)
        notes = np.loadtxt(ann)  # onset s, f0 Hz, duration s
        env = envelope(x, fs, float(notes[:, 1].min()))
        hf = hf_power(x, fs)
        marks = notes[:, 0].tolist()
        b = bounds_from_marks(env, fs, marks, marks[-1] + notes[-1, 2] + 0.1)
        rows = measure_env(env, hf, fs, b)
        piece = []
        for k in range(1, len(rows)):
            r = rows[k]
            gap = marks[k] - (marks[k - 1] + notes[k - 1, 2])
            if "level_db" not in r or gap > 0.25:  # after a rest: a start from silence, apart
                continue
            r["ioi_s"] = float(notes[k, 2] if k + 1 == len(rows) else marks[k + 1] - marks[k])
            r["repeat"] = bool(abs(1200 * math.log2(notes[k, 1] / notes[k - 1, 1])) < 50)
            r["tongued"] = bool(r["dip_db"] <= -6.0)
            piece.append(r)
        for lo, hi in bins:
            sel = [r for r in piece if lo <= r["ioi_s"] < hi and r["tongued"]]
            pooled.setdefault(f"{lo}-{hi}", []).extend(sel)
        res["urmp"][folder.name] = {
            "notes": len(piece),
            "tongued": sum(r["tongued"] for r in piece),
            "repeats": sum(r["repeat"] for r in piece),
            "repeats_tongued": sum(r["repeat"] and r["tongued"] for r in piece),
            "fastest_tongued_ioi_s": round(
                min((r["ioi_s"] for r in piece if r["tongued"]), default=0), 3
            ),
        }  # fmt: skip
    res["urmp_tongued_by_ioi_s"] = {k: stats(v) for k, v in pooled.items()}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "players.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    for k, v in res.items():
        print(k)
        for kk, vv in v.items():
            print("  ", kk, json.dumps(vv))


# --- the handoff's table, re-measured ----------------------------------------------------------

TONE_DYN = {"pp": 0.0, "mf": 0.25, "ff": 0.85}  # clarinet_depth.levels' velocities


def _tone_job(args) -> tuple[int, str, list, list, float]:
    from tutti.core import reference as ref

    m, dyn = args
    o = cl.blow(cl.tune(verbose=False), m, seconds=0.8, vel=TONE_DYN[dyn])
    t = ref.tone(o["radiated"][int(0.4 * air.FS_SIM) :], air.FS_SIM, air.hz(m))
    return m, dyn, t.harmonics_db.tolist(), t.bands_db.tolist(), t.centroid_h


def tone_change(workers: int) -> dict:
    """How the tone changes with the dynamic, ours against the Iowa clarinettist's, per register:
    each band's share of the note's energy (``reference.BANDS_HZ``) and the centroid at pp, mf, ff,
    and the distance to the player at each dynamic (rms dB over 12 harmonics and the four bands,
    ``clarinet_tone.score``'s measure, here on every note both have)."""
    from tutti.core import reference as ref

    iowa = {d: ref.reference_tones(d, verify_cents=60.0) for d in TONE_DYN}
    notes = [m for m in cl.NOTES if all(m in iowa[d] for d in TONE_DYN)]
    with Pool(workers) as pool:
        got = pool.map(_tone_job, [(m, d) for m in notes for d in TONE_DYN])
    ours = {(m, d): (np.array(h), np.array(b), c) for m, d, h, b, c in got}
    res: dict = {"bands_hz": ref.BANDS_HZ, "notes": len(notes)}
    res |= {"by_register": {}, "distance_db": {}}
    for reg in (*REGISTERS, "all"):
        ms = [m for m in notes if reg == "all" or register_of(cl.name_of(m + 2)) == reg]
        row: dict = {"notes": len(ms)}
        for d in TONE_DYN:
            row[d] = {
                "ours_bands_db": np.median([ours[m, d][1] for m in ms], axis=0).round(1).tolist(),
                "iowa_bands_db": np.median([iowa[d][m].bands_db for m in ms], axis=0)
                .round(1)
                .tolist(),
                "ours_centroid_h": round(float(np.median([ours[m, d][2] for m in ms])), 2),
                "iowa_centroid_h": round(float(np.median([iowa[d][m].centroid_h for m in ms])), 2),
            }  # fmt: skip
        for a, b in (("pp", "mf"), ("mf", "ff"), ("pp", "ff")):
            row[f"{a}->{b}"] = {
                "ours_bands_db": np.median(
                    [ours[m, b][1] - ours[m, a][1] for m in ms], axis=0
                ).round(1).tolist(),
                "iowa_bands_db": np.median(
                    [iowa[b][m].bands_db - iowa[a][m].bands_db for m in ms], axis=0
                ).round(1).tolist(),
            }  # fmt: skip
        res["by_register"][reg] = row
        for d in TONE_DYN:
            dh = [np.clip(ours[m, d][0][:12] - iowa[d][m].harmonics_db[:12], -30, 30) for m in ms]
            db = [ours[m, d][1] - iowa[d][m].bands_db for m in ms]
            both = np.concatenate([np.ravel(dh), np.ravel(db)])
            res["distance_db"][f"{reg}_{d}"] = round(float(np.sqrt(np.mean(both**2))), 2)
    return res


def baseline(workers: int) -> None:
    """The handoff's table on today's clarinet (the fingers changed on 2026-12-06): Pàmies-Vilà et
    al.'s melody read with their definitions, every note at pp-ff by the whole-note audit with the
    level steps against Iowa's, the tone against Iowa at mf and ff, the tone's change with the
    dynamic, and the phrase bench (``reed_phrases.py --tag step0 --no-audio``)."""
    import subprocess

    import clarinet_depth as cd

    cd.OUT = OUT  # its commands write under their own names here
    OUT.mkdir(parents=True, exist_ok=True)
    cl.tune(verbose=False)
    res: dict = {}
    pv = cd.pv(["ours"], name="pv")
    res["melody"] = {k: v["summary"] for k, v in pv.items()}
    audit = cd.notes_audit(["now"], workers=workers, out_name="notes_audit")
    res["notes_audit"] = audit["summary"]["now"]
    res["tone_vs_iowa"] = cd.tone(["clarinet"], [0.25, 0.85], out_name="tone")
    res["tone_change"] = tone_change(workers)
    subprocess.run(
        [sys.executable, str(ROOT / "scripts/woodwind/reed_phrases.py"), "--inst", "clarinet",
         "--no-audio", "--tag", "step0", "--workers", str(workers)],
        check=True,
    )  # fmt: skip
    bench = json.loads(
        (ROOT / "reports/woodwind/phrases/clarinet/measures_step0.json").read_text(encoding="utf-8")
    )
    notes = [n for t in bench.values() for n in t["notes"]]
    res["phrase_bench"] = {
        v: sum(n["result"] == v for n in notes) for v in ("ok", "late", "wrong", "silent")
    }
    res["phrase_bench"]["not_ok"] = [
        f"{t['take']} {n['note']} {n['result']} {n.get('settle_ms')}"
        for t in bench.values()
        for n in t["notes"]
        if n["result"] != "ok"
    ]
    (OUT / "baseline.json").write_text(
        json.dumps(res, indent=1, default=float), encoding="utf-8", newline="\n"
    )
    show = ("notes_audit", "tone_vs_iowa", "phrase_bench")
    print(json.dumps({k: res[k] for k in show}, indent=1))


# --- listening ---------------------------------------------------------------------------------


def to_lufs(y: np.ndarray, fs: int = FS) -> np.ndarray:
    """At -20 LUFS, faded 20 ms at both ends (a short take is padded for the meter)."""
    import pyloudnorm

    sos = signal.butter(2, 20.0, "highpass", fs=fs, output="sos")
    y = signal.sosfilt(sos, np.asarray(y, float))
    y = y / max(float(np.max(np.abs(y))), 1e-300) * 0.3
    fade = int(0.02 * fs)
    y[:fade] *= np.linspace(0, 1, fade)
    y[-fade:] *= np.linspace(1, 0, fade)
    meter = pyloudnorm.Meter(fs)
    z = y if y.size > 0.5 * fs else np.tile(y, int(np.ceil(0.5 * fs / y.size)) + 1)
    y = y * 10 ** ((LUFS - meter.integrated_loudness(z)) / 20)
    return y * min(1.0, 0.99 / float(np.max(np.abs(y))))


def take_audio(phrase: str, rate: float, art: str, dyn: str, seed: int) -> np.ndarray:
    out, _, _ = render(phrase, rate, art, dyn, seed)
    return signal.resample_poly(out["radiated"], 1, 2)


def _audio_job(job) -> np.ndarray:
    return take_audio(*job)


def _fade(y: np.ndarray, fs: int = FS) -> np.ndarray:
    y = np.array(y, dtype=float)
    n = int(0.02 * fs)
    y[:n] *= np.linspace(0, 1, n)
    y[-n:] *= np.linspace(1, 0, n)
    return y


def _join(parts: list[np.ndarray], gap_s: float = 0.4) -> np.ndarray:
    gap = np.zeros(int(gap_s * FS))
    out = []
    for y in parts:
        out += [y, gap]
    return np.concatenate(out[:-1])


def player_phrase(note: str, art: str, n_notes: int) -> tuple[np.ndarray, float]:
    """The Philharmonia clarinettist's first ``n_notes`` of a phrase file (``note`` as the file
    names it, the sounding pitch) at 48 kHz, and the notes' rate."""
    path = SAMPLES / "Philharmonia clarinet" / "clarinet"
    x, fs = _read(path / f"clarinet_{note}_phrase_mezzo-forte_{art}.mp3")
    env = envelope(x, fs, air.hz(cl.midi_of(note.replace("s", "#"))))
    b = bounds_auto(env, fs)
    rate = fs * n_notes / (b[n_notes] - b[0])
    cut = x[max(b[0] - int(0.03 * fs), 0) : b[n_notes]]
    return signal.resample_poly(cut, 160, 147) if fs == 44_100 else cut, rate


def _held_job(args) -> np.ndarray:
    m, vel = args
    o = cl.blow(cl.tune(verbose=False), m, seconds=1.8, vel=vel)
    y = signal.resample_poly(o["radiated"], 1, 2)
    return y[int(0.5 * FS) : int(1.7 * FS)]


def dynamics_pair(m: int, ours: dict[str, np.ndarray]) -> tuple[np.ndarray, dict]:
    """One sounding note pp, mf, ff by the Iowa clarinettist (the middle of each held note, the
    recording's own levels kept between the three), then by today's clarinet (its own levels
    kept); each trio at -20 LUFS as a whole. And the level steps of both, dB."""
    from tutti.core import reference as ref

    octave = next(k for k, r in ref.OCTAVES.items() if m in r)
    trios, steps = [], {}
    for who in ("iowa", "ours"):
        segs = []
        for dyn in TONE_DYN:
            if who == "iowa":
                y = ref.notes(dyn, octave)[m]
                y = signal.resample_poly(y[: int(1.2 * 44_100)], 160, 147)
            else:
                y = ours[dyn]
            segs.append(_fade(y))
        db = [20 * math.log10(float(np.sqrt(np.mean(y**2)))) for y in segs]
        steps[who] = {"mf-pp": round(db[1] - db[0], 1), "ff-mf": round(db[2] - db[1], 1)}
        trios.append(to_lufs(_join(segs, 0.3)))
    return _join(trios, 0.8), steps


# The listening set: (file, phrase, articulation, dynamic, the rates played in a row, what it is).
# Ordered by the screen: the worst first, the controls last.
LISTEN = (
    ("01_clarion_D5_staccato_mf", "rep_D5", "staccato", "mf", RATES,
     "written D5 repeated staccato, 4 6 8 10 12 notes a second"),
    ("02_clarion_scale_staccato_mf", "run_clarion_scale", "staccato", "mf", (4, 6, 8),
     "the clarion scale B4-C6-B4 staccato, 4 6 8 notes a second"),
    ("03_clarion_G5_staccato_f", "rep_G5", "staccato", "f", (4, 8, 12),
     "written G5 repeated staccato, forte, 4 8 12 a second"),
    ("04_clarion_B4_tongued_mf", "rep_B4", "tongued", "mf", (4, 6, 8),
     "written B4 (the clarion's lowest note) repeated, tongued, 4 6 8 a second"),
    ("05_clarion_G5_staccato_p", "rep_G5", "staccato", "p", (4, 8, 12),
     "written G5 repeated staccato, piano, 4 8 12 a second"),
    ("06_chalumeau_E3_staccato_mf", "rep_E3", "staccato", "mf", RATES,
     "written E3 (the lowest note) repeated staccato, 4 6 8 10 12 a second"),
    ("07_clarion_scale_tongued_mf", "run_clarion_scale", "tongued", "mf", (4, 8, 12),
     "the clarion scale B4-C6-B4 tongued (full-length notes), 4 8 12 a second"),
    ("08_arpeggio_tongued_mf", "run_arpeggio", "tongued", "mf", (4, 8, 12),
     "an arpeggio C4-C6-C4 over the three registers tongued, 4 8 12 a second"),
    ("09_break_scale_tongued_mf", "run_break_scale", "tongued", "mf", (4, 8, 12),
     "a scale through the break E4-E5-E4 tongued, 4 8 12 a second"),
    ("10_clarion_G5_tongued_mf", "rep_G5", "tongued", "mf", RATES,
     "written G5 repeated, tongued (full-length notes), 4 6 8 10 12 a second"),
    ("11_chalumeau_G3_tongued_mf", "rep_G3", "tongued", "mf", RATES,
     "written G3 repeated, tongued, 4 6 8 10 12 a second"),
    ("12_low_scale_tongued_mf", "run_low_scale", "tongued", "mf", (4, 8, 12),
     "the low scale G3-G4-G3 tongued, 4 8 12 a second"),
    ("13_throat_As4_tongued_mf", "rep_A#4", "tongued", "mf", RATES,
     "written A#4 (throat) repeated, tongued, 4 6 8 10 12 a second: the control"),
)  # fmt: skip
# The recorded player's staccato phrase, then ours on the same note at the player's rate:
# (file, the file's sounding note, our written note)
PLAYER_AB = (
    ("14_player_then_ours_clarion_G5_staccato", "F5", "G5"),
    ("15_player_then_ours_clarion_B4_staccato", "A4", "B4"),
    ("16_player_then_ours_chalumeau_E3_staccato", "D3", "E3"),
)
DYNAMICS_AB = (
    ("17_dynamics_iowa_then_ours_G3", "G3"),
    ("18_dynamics_iowa_then_ours_A4", "A4"),
    ("19_dynamics_iowa_then_ours_G5", "G5"),
)
SEED = 1
MARK = {"ok": ".", "late": "L", "wrong": "X", "weak": "w", "lost": "-"}


def listen(workers: int, name: str) -> None:
    """The listening set in reports/.../step0/listen/: every take at -20 LUFS on its own before
    joining (0.4 s between), then the file again; ``README.txt`` with what the screen read in the
    take played (seed ``SEED``; one mark a note after the first: . ok, w weak, - lost, L late,
    X wrong) and over the three draws."""
    import soundfile as sf

    out = OUT / "listen"
    out.mkdir(parents=True, exist_ok=True)
    rows = judged(json.loads((OUT / f"{name}.json").read_text(encoding="utf-8")))
    ab = {f: (player_phrase(pn, "staccato", 8), w) for f, pn, w in PLAYER_AB}
    jobs = {(p, r, a, d, SEED) for _, p, a, d, rates, _ in LISTEN for r in rates}
    jobs |= {(f"rep_{w}", round(rate, 2), "staccato", "mf", SEED) for (_, rate), w in ab.values()}
    jobs = sorted(jobs)
    held = [
        (cl.midi_of(w) - cl.WRITTEN_SHIFT, v) for _, w in DYNAMICS_AB for v in TONE_DYN.values()
    ]
    cl.tune(verbose=False)
    with Pool(min(workers, len(jobs))) as pool:
        audio = dict(zip(jobs, pool.map(_audio_job, jobs), strict=True))
        tones = dict(zip(held, pool.map(_held_job, held), strict=True))
    lines = [
        "Today's clarinet, tongued notes at speed: the listening set of step 0 (2026-12-14).",
        "Every file is the dry radiated sound at -20 LUFS; notes are named as written.",
        "The question: which files have the difficulty with fast attacks that you hear?",
        "The marks are the screen's read of the take played, one a note after the first of each",
        "rate (. ok, w weak: 6 dB under the same note at 4 a second, - lost: 20 dB under, L late:",
        "over 50 ms to its pitch); 'bad' counts the same over three draws.",
        "",
    ]
    for f, phrase, art, dyn, rates, what in LISTEN:
        y = to_lufs(_join([to_lufs(audio[phrase, r, art, dyn, SEED]) for r in rates]))
        sf.write(out / f"{f}.wav", y.astype(np.float32), FS, subtype="FLOAT")
        lines.append(f"{f}.wav  ({y.size / FS:.0f} s)\n    {what}")
        for r in rates:
            sel = [
                x for x in rows
                if (x["phrase"], x["art"], x["dyn"], x["rate"]) == (phrase, art, dyn, r) and x["k"]
            ]  # fmt: skip
            one = sorted((x for x in sel if x["seed"] == SEED), key=lambda x: x["k"])
            bad = sum(x["verdict"] != "ok" for x in sel)
            rise = _med(one, "rise_ms")
            lines.append(
                f"    {r:2d} a second: {''.join(MARK[x['verdict']] for x in one)}   "
                f"bad {bad} of {len(sel)}; rise {rise} ms, falls {_med(one, 'dip_db')} dB between"
            )
    for f, ((cut, rate), w) in ab.items():
        ours = audio[f"rep_{w}", round(rate, 2), "staccato", "mf", SEED]
        ours = ours[: int((START_S + 8 / rate + 0.1) * FS)]
        y = to_lufs(_join([to_lufs(cut), to_lufs(ours)], 0.8))
        sf.write(out / f"{f}.wav", y.astype(np.float32), FS, subtype="FLOAT")
        lines.append(
            f"{f}.wav  ({y.size / FS:.0f} s)\n    the Philharmonia clarinettist's staccato phrase "
            f"(a studio recording, mp3; its first 8 notes, {rate:.1f} a second), then today's "
            f"clarinet on the same note (written {w}) at that rate, staccato, mf"
        )
    for f, w in DYNAMICS_AB:
        m = cl.midi_of(w) - cl.WRITTEN_SHIFT
        y, steps = dynamics_pair(m, {d: tones[m, v] for d, v in TONE_DYN.items()})
        sf.write(out / f"{f}.wav", y.astype(np.float32), FS, subtype="FLOAT")
        lines.append(
            f"{f}.wav  ({y.size / FS:.0f} s)\n    written {w} held pp, mf, ff by the Iowa "
            f"clarinettist (anechoic; the recording's own levels between the three), then by "
            f"today's clarinet.\n    level steps, the player: {steps['iowa']}; "
            f"ours: {steps['ours']}"
        )
    (out / "README.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=("run", "table", "players", "baseline", "listen"))
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--seeds", type=int, nargs="*", default=[1, 2, 3])
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--name", default="rows")
    a = ap.parse_args()
    if a.what == "run":
        run(a.only, a.seeds, a.workers, a.name)
        table(a.name)
    elif a.what == "table":
        table(a.name)
    elif a.what == "players":
        players()
    elif a.what == "listen":
        listen(a.workers, a.name)
    else:
        baseline(a.workers)


if __name__ == "__main__":
    main()
