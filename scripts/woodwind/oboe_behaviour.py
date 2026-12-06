"""The behavioural reed: the hand-of-God puppet made an instrument (OBOE_BEHAVIOUR_HANDOFF.md).

A behavioural reed, not emergent physics: the opening a real reed makes is drawn by rules fitted
to the players (Iowa MIS inversions through our body), in the closed loop with our real tube,
flow law and radiation. Results in ``reports/woodwind/oboe/behaviour/`` (README.md there).

    uv run python scripts/woodwind/oboe_behaviour.py spec        # B0: the spec (spec.json)
    uv run python scripts/woodwind/oboe_behaviour.py baseline    # B0: today's oboe scored
    uv run python scripts/woodwind/oboe_behaviour.py why         # B1: why G4 / C5 failed (why.json)
    uv run python scripts/woodwind/oboe_behaviour.py invert      # B1: L1-L3, Bb3-D6, pp mf ff
    uv run python scripts/woodwind/oboe_behaviour.py rules       # B1: the periods' numbers, fits
    uv run python scripts/woodwind/oboe_behaviour.py pfit        # B1: pulse + ring (unidentifiable)
    uv run python scripts/woodwind/oboe_behaviour.py decide      # B1: rule vs own puppets, scored
    uv run python scripts/woodwind/oboe_behaviour.py listen_b1   # B1: the held-note listening set

Export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 first (spawned workers).

Nothing in the engine, the instrument or its config changes; the reed is a ``GOD_PUPPET`` object
in ``oboe_reed_edge.edge_simulate`` (every hook off: the reference to the last bit).
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "woodwind"))

OUT = ROOT / "reports" / "woodwind" / "oboe" / "behaviour"
NL = chr(10)
DYNS = ("pp", "mf", "ff")
PHIL_DYN = {"pp": "piano", "mf": "mezzo-forte", "ff": "fortissimo"}
# K. 314's passages play D4-D6 (scripts/woodwind/oboe_mozart_k314.py); the spec covers Bb3-D6
SPEC_MIDI = range(58, 87)
BANDS = ((0, 1000), (1000, 2000), (2000, 4000), (4000, 8000), (8000, 16000))
ATTACK_WINDOWS = ((0.0, 0.05), (0.05, 0.1), (0.1, 0.2), (0.2, 0.4))


def name_of(m: int) -> str:
    from tutti.woodwind import oboe as ob

    return ob.name_of(m)


def hz(m: int) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


def _r(v, nd: int = 2):
    return None if v is None or not np.isfinite(v) else round(float(v), nd)


# --- measuring a note (the players and the model alike) ------------------------------------------


def harmonic_profile(x: np.ndarray, fs: float, m: int) -> dict:
    """A held stretch: harmonics (dB re the total, Welch), the band shares, the centroid, the
    formant (the strongest harmonic's frequency), h1, the pitch and the raw level."""
    from oboe_profile import refine_f0
    from scipy import signal as sg

    x = np.asarray(x, float) - float(np.mean(x))
    f, p = sg.welch(x, fs, window="hann", nperseg=min(16384, x.size))
    f0 = refine_f0(f, p, hz(m))
    band = (f > 50) & (f < 16000)
    tot = float(np.sum(p[band]))
    hs = []
    k = 1
    while k * f0 < 16000:
        w = (f > k * f0 * 0.97) & (f < k * f0 * 1.03)
        hs.append(10 * math.log10(max(float(np.sum(p[w])), 1e-30) / tot))
        k += 1
    bands = {
        f"{lo // 1000}-{hi // 1000}k": _r(
            10 * math.log10(max(float(np.sum(p[(f >= max(lo, 50)) & (f < hi)])), 1e-30) / tot), 1
        )
        for lo, hi in BANDS
    }
    kmax = int(np.argmax(hs))
    return {
        "f0_hz": _r(f0, 2),
        "cents": _r(1200 * math.log2(f0 / hz(m)), 1),
        "h_db": [_r(v, 1) for v in hs[:16]],
        "bands": bands,
        "centroid_hz": _r(float(np.sum(f[band] * p[band]) / tot), 0),
        "formant_hz": _r((kmax + 1) * f0, 0),
        "formant_h": kmax + 1,
        "h1_db": _r(hs[0], 1),
        "level_db": _r(10 * math.log10(max(float(np.mean(x * x)), 1e-30)), 2),
    }


def top_db(x: np.ndarray, fs: float, m: int):
    from oboe_settle import top_of_recording

    return top_of_recording(np.asarray(x, float), fs, m)


def attack_profile(x: np.ndarray, fs: float, m: int) -> dict:
    """A note with its attack: per window from the onset (``oboe_emitter.trajectory``: the first
    40 ms frame within 20 dB of the loudest), the level (dB re the loudest frame), the top and the
    1.5-4 kHz share; the rise from -20 to -3 dB (ms)."""
    from oboe_emitter import trajectory

    rows = trajectory(np.asarray(x, float), fs, hz(m))
    out = {}
    for a, b in ATTACK_WINDOWS:
        sel = [r for r in rows if a <= r["t"] < b]
        if sel:
            out[f"{int(a * 1e3)}-{int(b * 1e3)}ms"] = {
                k: _r(10 * math.log10(np.mean([10 ** (r[k] / 10) for r in sel])), 1)
                for k in ("level", "top", "mid")
            }
    held = [r for r in rows if 0.4 <= r["t"] < 1.0]
    if held:
        ref = 10 * math.log10(np.mean([10 ** (r["level"] / 10) for r in held]))
        t3 = next((r["t"] for r in rows if r["level"] >= ref - 3), None)
        out["rise_ms"] = _r(1e3 * t3, 0) if t3 is not None else None
        out["held_top"] = _r(10 * math.log10(np.mean([10 ** (r["top"] / 10) for r in held])), 1)
    return out


# --- B0: the spec --------------------------------------------------------------------------------


_CUTS: dict = {}


def iowa_cut(dyn: str, octave: str) -> dict:
    """One Iowa take cut into notes by pitch (``reference.notes`` assigns runs in order, which
    shifts the pp C4-B4 take: its C#4 is missing and D#4 leaves a 0.3 s fragment). Runs above
    -35 dB re the take's peak envelope lasting > 0.6 s; each run's note is the MIDI within +-3 of
    its slot whose first 6 harmonics carry the most power (each harmonic's peak within +-3 %;
    the slot: its order in the take). Two
    runs on one note: the longer kept. -> {midi: (whole note from 20 ms before its run, held
    middle half)} at 44.1 kHz."""
    import soundfile as sf

    from tutti.core import reference as rf

    key = (dyn, octave)
    if key in _CUTS:
        return _CUTS[key]
    x, fs = sf.read(rf.OBOE.root / f"{rf.OBOE.prefix}.{dyn}.{octave}.aiff")
    x = x.mean(axis=1) if x.ndim > 1 else x
    hop = int(0.01 * fs)
    env = np.sqrt(np.convolve(x * x, np.ones(hop) / hop, "same"))[::hop]
    on = 20 * np.log10(np.maximum(env, 1e-12) / env.max()) > -35
    runs, start = [], None
    for i, v in enumerate(np.append(on, False)):
        if v and start is None:
            start = i
        elif not v and start is not None:
            if (i - start) * 0.01 > 0.6:
                runs.append((start * hop, i * hop))
            start = None
    midis = list(rf.OBOE.octaves[octave])
    out: dict = {}
    for slot, (a, b) in enumerate(runs):
        q = (b - a) // 4
        held = x[a + q : b - q]
        n = held.size
        sp = np.abs(np.fft.rfft(np.hanning(n) * (held - held.mean()), 8 * n))
        f = np.fft.rfftfreq(8 * n, 1 / fs)
        guess = midis[min(slot, len(midis) - 1)]
        cands = range(guess - 3, guess + 4)

        def power(c, f=f, sp=sp):
            return sum(float(sp[(f > 0.97 * k * hz(c)) & (f < 1.03 * k * hz(c))].max())
                       for k in range(1, 7))  # fmt: skip

        m = max(cands, key=power)
        if m in out and out[m][2] >= b - a:
            continue
        out[m] = (x[max(a - 2 * hop, 0) : b], held, b - a)
    _CUTS[key] = {m: (w, h) for m, (w, h, _n) in out.items()}
    return _CUTS[key]


def _octave_of(m: int) -> str:
    from tutti.core import reference as rf

    return next(k for k, v in rf.OBOE.octaves.items() if m in v)


def iowa_held(dyn: str, m: int):
    octave = _octave_of(m)
    got = iowa_cut(dyn, octave).get(m)
    return (got[1] if got else None), octave


def iowa_whole(dyn: str, m: int):
    got = iowa_cut(dyn, _octave_of(m)).get(m)
    return got[0] if got else None


def phil_file(m: int, dyn: str):
    p = ROOT / "real instrument samples" / "Philharmonia oboe" / "oboe"
    tag = name_of(m).replace("#", "s")
    for d in ("15", "1"):
        f = p / f"oboe_{tag}_{d}_{PHIL_DYN[dyn]}_normal.mp3"
        if f.exists():
            return f
    return None


def phil_held_and_whole(m: int, dyn: str):
    """Philharmonia's note (mono, rate): the middle half of its sounding part, and the whole."""
    import soundfile as sf

    f = phil_file(m, dyn)
    if f is None:
        return None
    y, fs = sf.read(f)
    y = y.mean(axis=1) if y.ndim > 1 else y
    hop = int(0.01 * fs)
    e = np.sqrt(np.convolve(y * y, np.ones(hop) / hop, "same"))
    on = np.flatnonzero(e > e.max() * 10 ** (-15 / 20))
    q = (on[-1] - on[0]) // 4
    return y[on[0] + q : on[-1] - q], y, float(fs), f.name


def _spec_job(m: int) -> dict:
    import os

    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    row = {"note": name_of(m), "midi": m, "iowa": {}, "phil": {}}
    for dyn in DYNS:
        seg, octave = iowa_held(dyn, m)
        if seg is not None:
            r = harmonic_profile(seg, 44100.0, m) | {"top_db": top_db(seg, 44100.0, m)}
            r["octave_file"] = octave
            r["valid"] = r["cents"] is not None and abs(r["cents"]) < 50
            w = iowa_whole(dyn, m)
            if w is not None:
                r["attack"] = attack_profile(w, 44100.0, m)
            row["iowa"][dyn] = r
        ph = phil_held_and_whole(m, dyn)
        if ph is not None:
            seg, whole, fs, fname = ph
            r = harmonic_profile(seg, fs, m) | {"top_db": top_db(seg, fs, m), "file": fname}
            r["valid"] = r["cents"] is not None and abs(r["cents"]) < 50
            r["attack"] = attack_profile(whole, fs, m)
            row["phil"][dyn] = r
    return row


def phrase_evenness(notes: dict) -> dict:
    """Iowa's per-note level within each take (one player, one gain, a chromatic scale at one
    dynamic): the steps between neighbouring notes (dB) and each note's level against a straight
    line over the take (the take's own slope removed)."""
    out = {}
    for dyn in DYNS:
        takes = {}
        for r in notes.values():
            i = r["iowa"].get(dyn)
            if i and i["valid"]:
                takes.setdefault(i["octave_file"], []).append((r["midi"], i["level_db"]))
        steps, resid, per_take = [], [], {}
        for octave, rows in takes.items():
            rows.sort()
            if len(rows) < 3:
                continue
            mm = np.array([a for a, _ in rows], float)
            lv = np.array([b for _, b in rows], float)
            st = np.abs(np.diff(lv))
            fit = np.polyval(np.polyfit(mm, lv, 1), mm)
            steps += st.tolist()
            resid += (lv - fit).tolist()
            slope = float(np.polyfit(mm, lv, 1)[0])
            per_take[octave] = {"spread_db": _r(float(lv.max() - lv.min()), 1),
                                "slope_db_per_semitone": _r(slope, 2)}  # fmt: skip
        out[dyn] = {
            "step_median_db": _r(float(np.median(steps)), 2),
            "step_p90_db": _r(float(np.percentile(steps, 90)), 2),
            "resid_rms_db": _r(float(np.sqrt(np.mean(np.square(resid)))), 2),
            "resid_max_db": _r(float(np.max(np.abs(resid))), 2),
            "takes": per_take,
        }
    return out


def level_steps(notes: dict) -> dict:
    """Iowa's level steps per note (one gain for pp / mf / ff within an octave's files), and the
    medians; Philharmonia's (its peaks differ by dynamic, ``phil_peaks``, so its files are not
    normalised; whether its gain was fixed is not stated: a second opinion only)."""
    rows = {}
    for r in notes.values():
        i = r["iowa"]
        if all(d in i and i[d]["valid"] for d in DYNS):
            rows[r["note"]] = {
                "mf_minus_pp": _r(i["mf"]["level_db"] - i["pp"]["level_db"], 1),
                "ff_minus_mf": _r(i["ff"]["level_db"] - i["mf"]["level_db"], 1),
            }
    a = [v["mf_minus_pp"] for v in rows.values()]
    b = [v["ff_minus_mf"] for v in rows.values()]
    ph = {}
    for r in notes.values():
        p = r["phil"]
        if all(d in p and p[d]["valid"] for d in DYNS):
            ph[r["note"]] = (p["mf"]["level_db"] - p["pp"]["level_db"],
                             p["ff"]["level_db"] - p["mf"]["level_db"])  # fmt: skip
    return {"per_note": rows, "median_mf_minus_pp": _r(float(np.median(a)), 1),
            "median_ff_minus_mf": _r(float(np.median(b)), 1),
            "phil_median_mf_minus_pp": _r(float(np.median([v[0] for v in ph.values()])), 1),
            "phil_median_ff_minus_mf": _r(float(np.median([v[1] for v in ph.values()])), 1),
            "phil_n": len(ph)}  # fmt: skip


def phil_peaks() -> dict:
    """Each Philharmonia file's peak (dBFS): are they normalised?"""
    import soundfile as sf

    out = {}
    for m in SPEC_MIDI:
        for dyn in DYNS:
            f = phil_file(m, dyn)
            if f is not None:
                y, _fs = sf.read(f)
                out[f"{name_of(m)}_{dyn}"] = _r(20 * math.log10(float(np.max(np.abs(y)))), 1)
    return out


def spec(a) -> None:
    from multiprocessing import get_context

    OUT.mkdir(parents=True, exist_ok=True)
    with get_context("spawn").Pool(a.workers) as pool:
        notes = {r["note"]: r for r in pool.imap(_spec_job, list(SPEC_MIDI))}
    res = {
        "about": "B0: the behaviour spec (docs/woodwind/OBOE_BEHAVIOUR_HANDOFF.md). Iowa MIS oboe "
        "(Howarth S5, Kira Wharton 1997, anechoic, KM 84 at 5 ft; one gain per octave's take for "
        "pp / mf / ff) and Philharmonia (1.5 s notes, piano / mezzo-forte / fortissimo; its gain "
        "across dynamics not "
        "stated). Held = the middle half of the note. Bands, harmonics: dB re the note's total "
        "(Welch); top: the 4-16 kHz share of the harmonics per 64 ms frame (oboe_settle).",
        "notes": notes,
        "level_steps": level_steps(notes),
        "phrase_evenness": phrase_evenness(notes),
        "phil_peaks_dbfs": phil_peaks(),
    }
    (OUT / "spec.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline=NL)
    print_spec(res)


def print_spec(res: dict) -> None:
    print("note dyn | Iowa: cen form(h) h1 1-2k 2-4k top cents L | Phil: cen form h1 1-2k top")
    for name, r in res["notes"].items():
        for dyn in DYNS:
            i, p = r["iowa"].get(dyn), r["phil"].get(dyn)
            ci = (f"{i['centroid_hz']:5.0f} {i['formant_hz']:5.0f}({i['formant_h']}) "
                  f"{i['h1_db']:6.1f} {i['bands']['1-2k']:5.1f} {i['bands']['2-4k']:6.1f} "
                  f"{i['top_db'] if i['top_db'] is not None else float('nan'):6.1f} "
                  f"{i['cents']:+5.0f} {i['level_db']:6.1f}{'' if i['valid'] else ' BAD'}"
                  if i else " " * 52)  # fmt: skip
            cp = (f"{p['centroid_hz']:5.0f} {p['formant_hz']:5.0f} {p['h1_db']:6.1f} "
                  f"{p['bands']['1-2k']:5.1f} "
                  f"{p['top_db'] if p['top_db'] is not None else float('nan'):6.1f}"
                  f"{'' if p['valid'] else ' BAD'}" if p else "")  # fmt: skip
            print(f"{name:4s} {dyn} | {ci} | {cp}")
    print("level steps:", {k: v for k, v in res["level_steps"].items() if k != "per_note"})
    print("phrase evenness:", json.dumps({d: {k: v for k, v in e.items() if k != "takes"}
                                          for d, e in res["phrase_evenness"].items()}))  # fmt: skip


# --- B0: the score -------------------------------------------------------------------------------

# A metric passes inside the two players' bracket [min(Iowa, Phil), max(Iowa, Phil)] widened by a
# measurement floor (design: chosen, about the metric's frame-to-frame scatter on the players);
# with one player only, Iowa +- the players' median disagreement over the notes.
FLOORS = {"centroid_oct": 0.1, "formant_oct": 0.15, "h1_db": 2.0, "1-2k": 1.5, "2-4k": 2.0,
          "4-8k": 2.0, "top_db": 2.0}  # fmt: skip
IN_TUNE_C = 20.0  # design: chosen (the earlier screens' 35 c "plays"; Iowa's own notes: +-18 c)
STEP_TOL_DB = 3.0  # a dynamic's level step within this of the players' bracket (design: chosen)

_SPEC = None


def load_spec() -> dict:
    global _SPEC
    if _SPEC is None:
        _SPEC = json.loads((OUT / "spec.json").read_text("utf-8"))
    return _SPEC


def _metrics(r: dict) -> dict:
    return {"centroid_oct": math.log2(r["centroid_hz"]), "formant_oct": math.log2(r["formant_hz"]),
            "h1_db": r["h1_db"], "1-2k": r["bands"]["1-2k"], "2-4k": r["bands"]["2-4k"],
            "4-8k": r["bands"]["4-8k"], "top_db": r["top_db"]}  # fmt: skip


def disagreement() -> dict:
    """The players' median |Iowa - Phil| per metric over every note and dynamic both have."""
    sp = load_spec()
    d: dict = {k: [] for k in FLOORS}
    for r in sp["notes"].values():
        for dyn in DYNS:
            i, p = r["iowa"].get(dyn), r["phil"].get(dyn)
            if i and p and i["valid"] and p["valid"]:
                mi, mp = _metrics(i), _metrics(p)
                for k in FLOORS:
                    if mi[k] is not None and mp[k] is not None:
                        d[k].append(abs(mi[k] - mp[k]))
    return {k: float(np.median(v)) for k, v in d.items()}


def bracket(note: str, dyn: str) -> dict:
    """Per metric (lo, hi) for a held note at a dynamic."""
    sp = load_spec()
    r = sp["notes"][note]
    i, p = r["iowa"].get(dyn), r["phil"].get(dyn)
    i = i if i and i["valid"] else None
    p = p if p and p["valid"] else None
    dis = disagreement()
    out = {}
    for k, fl in FLOORS.items():
        vi = _metrics(i)[k] if i else None
        vp = _metrics(p)[k] if p else None
        if vi is not None and vp is not None:
            out[k] = (min(vi, vp) - fl, max(vi, vp) + fl)
        elif vi is not None or vp is not None:
            v = vi if vi is not None else vp
            out[k] = (v - dis[k] - fl, v + dis[k] + fl)
    return out


def score_note(meas: dict, note: str, dyn: str) -> dict:
    """A model's held note (``harmonic_profile`` + ``top_db`` + words) against the bracket."""
    if not meas.get("speaks", True):
        return {"pass": 0, "of": 1, "fails": ["silent"]}
    mm = _metrics(meas)
    fails, n = [], 0
    for k, (lo, hi) in bracket(note, dyn).items():
        v = mm[k]
        n += 1
        if v is None or not lo <= v <= hi:
            fails.append(k)
    n += 2
    if meas["cents"] is None or abs(meas["cents"]) > IN_TUNE_C:
        fails.append("cents")
    bad = set(meas.get("words", [])) - {"note", "onset", "release", "transient"}
    if bad:
        fails.append("words:" + "/".join(sorted(bad)))
    return {"pass": n - len(fails), "of": n, "fails": fails}


def score_steps(levels: dict, note: str) -> dict:
    """The model's level steps (dB: mf - pp, ff - mf) against the players' bracket (Iowa's and
    Philharmonia's per note, or their medians), widened by STEP_TOL_DB."""
    ls = load_spec()["level_steps"]
    i = ls["per_note"].get(note)
    rows = {}
    for key, a, b, pk in (("mf_minus_pp", "pp", "mf", "phil_median_mf_minus_pp"),
                          ("ff_minus_mf", "mf", "ff", "phil_median_ff_minus_mf")):  # fmt: skip
        if a not in levels or b not in levels:
            continue
        v = levels[b] - levels[a]
        ref = [i[key]] if i else [ls[f"median_{key}"]]
        ref.append(ls[pk])
        lo, hi = min(ref) - STEP_TOL_DB, max(ref) + STEP_TOL_DB
        rows[key] = {"model": _r(v, 1), "players": [_r(x, 1) for x in ref], "pass": lo <= v <= hi}
    return rows


def expected_level_db(vel: float) -> float:
    """A note's level re its mf at a velocity: Iowa's median steps (pp -12.4, ff +2.5 dB re mf,
    ``spec.json`` level_steps), linear in velocity between pp (0), mf (2/3) and ff (1)."""
    ls = load_spec()["level_steps"]
    return float(np.interp(vel, (0.0, 2 / 3, 1.0),
                           (-ls["median_mf_minus_pp"], 0.0, ls["median_ff_minus_mf"])))  # fmt: skip


def score_phrase(levels_db: list[float], vels: list[float]) -> dict:
    """Level evenness in a phrase: each note's held level less the arc's expected level (its
    velocity through ``expected_level_db``), mean removed; its rms, max and the neighbours' steps
    against Iowa's chromatic takes at mf (one player at one dynamic: ``phrase_evenness``)."""
    ev = load_spec()["phrase_evenness"]["mf"]
    res = np.array(levels_db) - np.array([expected_level_db(v) for v in vels])
    res -= res.mean()
    steps = np.abs(np.diff(res))
    out = {
        "resid_rms_db": _r(float(np.sqrt(np.mean(res**2))), 2),
        "resid_max_db": _r(float(np.max(np.abs(res))), 2),
        "step_p90_db": _r(float(np.percentile(steps, 90)), 2) if steps.size else None,
        "iowa": {k: ev[k] for k in ("resid_rms_db", "resid_max_db", "step_p90_db")},
        "resid_db": [_r(v, 1) for v in res],
    }
    out["pass"] = bool(out["resid_rms_db"] <= ev["resid_rms_db"]
                       and out["resid_max_db"] <= ev["resid_max_db"])  # fmt: skip
    return out


# --- the model's held notes ----------------------------------------------------------------------

FS_SIM = 96_000
# silent under this held level (dB re 1 Pa at 1 m): oboe_reed_edge's -30 judged the players' pp
# (12 dB under mf) silent; the model's mf sits at -14 to -30 dB, so -55 (design: chosen)
SILENT_DB = -55.0
HELD_S = 2.1
VELS = {"pp": 0.0, "mf": 2 / 3, "ff": 1.0}


def held_run(note: str, vel: float, hooks: dict | None = None, seed: int = 1,
             seconds: float = HELD_S, ctl=None):  # fmt: skip
    """The hooked reference (``oboe_reed_edge.edge_simulate``) on a tongued held note at ``vel``
    (``oboe_reed_edge.held``: the key at 0.05 s, released at seconds - 0.1). -> (out, ctl)."""
    import oboe_reed_edge as ore

    from tutti.woodwind import double_reed as dr
    from tutti.woodwind import oboe as ob
    from tutti.woodwind import oboe_design as od

    geo = od.main_oboe()
    if ctl is None:
        ctl = ore.held(geo, ob.midi_of(note), seed, vel, seconds)
    keep = dr.SMOOTH_S, dr.HOLE_VISCOUS
    if geo.smooth_s is not None:
        dr.SMOOTH_S = geo.smooth_s
    if geo.hole_viscous is not None:
        dr.HOLE_VISCOUS = geo.hole_viscous
    try:
        out = ore.edge_simulate(geo.bore(), ctl, geo.reed(), hooks or {})
    finally:
        dr.SMOOTH_S, dr.HOLE_VISCOUS = keep
    return out, ctl


def measure_model(x: np.ndarray, m: int, t0: float = 0.86, t1: float = 1.94) -> dict:
    """A model's held note (radiated, FS_SIM): the profile on t0-t1, the top, the describer's
    words on the held part (``oboe_closing.held_words``), the attack from the start."""
    from oboe_closing import held_words

    seg = x[int(t0 * FS_SIM) : int(t1 * FS_SIM)]
    rms = float(np.sqrt(np.mean(seg**2)))
    if not np.isfinite(rms) or 20 * math.log10(rms + 1e-30) < SILENT_DB:
        return {"speaks": False}
    r = harmonic_profile(seg, FS_SIM, m) | {"top_db": top_db(seg, FS_SIM, m), "speaks": True}
    r["words"] = held_words(x, m)
    r["attack"] = attack_profile(x[int(0.04 * FS_SIM) :], FS_SIM, m)
    return r


def _baseline_job(args) -> dict:
    note, dyn = args
    import os

    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    from tutti.woodwind import oboe as ob

    out, _ctl = held_run(note, VELS[dyn])
    meas = measure_model(out["radiated"], ob.midi_of(note))
    return {"note": note, "dyn": dyn, "meas": meas}


def baseline(a) -> None:
    """Today's main oboe, held notes Bb3-D6 at pp / mf / ff, scored."""
    from multiprocessing import get_context

    notes = a.notes or [name_of(m) for m in SPEC_MIDI]
    jobs = [(n, d) for n in notes for d in DYNS]
    with get_context("spawn").Pool(a.workers) as pool:
        rows = list(pool.imap_unordered(_baseline_job, jobs))
    res = {}
    for r in rows:
        res.setdefault(r["note"], {})[r["dyn"]] = r["meas"]
    report = score_table(res)
    (OUT / "baseline_today.json").write_text(json.dumps({"meas": res, "score": report}, indent=1),
                                             encoding="utf-8", newline=NL)  # fmt: skip


def score_table(res: dict, label: str = "today") -> dict:
    """Scores a {note: {dyn: meas}} set; prints one line per note and dynamic."""
    out = {}
    tot, of = 0, 0
    print(f"{label}: note dyn  pass/of  cen  form  h1  1-2k  top  cents | fails")
    for m in SPEC_MIDI:
        note = name_of(m)
        if note not in res:
            continue
        sc = {}
        for dyn in DYNS:
            meas = res[note].get(dyn)
            if meas is None:
                continue
            s = score_note(meas, note, dyn)
            sc[dyn] = s
            tot += s["pass"]
            of += s["of"]
            if meas.get("speaks", True):
                print(f"  {note:4s} {dyn}  {s['pass']:2d}/{s['of']}  {meas['centroid_hz']:5.0f} "
                      f"{meas['formant_hz']:5.0f} {meas['h1_db']:6.1f} "
                      f"{meas['bands']['1-2k']:5.1f} "
                      f"{meas['top_db'] if meas['top_db'] is not None else float('nan'):6.1f} "
                      f"{meas['cents']:+5.0f} | {' '.join(s['fails'])}")  # fmt: skip
            else:
                print(f"  {note:4s} {dyn}  silent")
        lv = {d: res[note][d]["level_db"] for d in DYNS if res[note].get(d, {}).get("speaks")}
        sc["steps"] = score_steps(lv, note)
        out[note] = sc
    print(f"{label}: {tot} of {of} metric checks pass")
    st = [v for s in out.values() for v in s["steps"].values()]
    a_ = [s["steps"]["mf_minus_pp"]["model"] for s in out.values() if "mf_minus_pp" in s["steps"]]
    b_ = [s["steps"]["ff_minus_mf"]["model"] for s in out.values() if "ff_minus_mf" in s["steps"]]
    print(f"{label}: level steps pass {sum(v['pass'] for v in st)} of {len(st)}; "
          f"median mf-pp {np.median(a_):.1f} dB, ff-mf {np.median(b_):.1f} dB")  # fmt: skip
    return {"per_note": out, "pass": tot, "of": of}


# --- B1: the players' flow through our body (oboe_god L1 / L2, any dynamic) ---------------------

MF_STEP_DB = 2.9  # oboe_emitter's level reference (oboe_god.player_flow): Iowa's median mf - ff
T_ON = 0.05


def player_flow(note: str, dyn: str, rad_rms: float, n: int, mf_rms: float | None = None):
    """``oboe_god.player_flow`` for Iowa at any dynamic, from ``iowa_cut``. The scale is set at mf
    (today's radiated rms less MF_STEP_DB, over Iowa's mf rms) and kept for pp / ff, so the takes'
    real level steps carry over (one gain per octave's take). -> (flow m^3/s per sample at
    FS_SIM, gain 1; its phase, rad; info)."""
    from oboe_emitter import align, body, coherent, period

    from tutti.woodwind import oboe as ob
    from tutti.woodwind import oboe_design as od

    m = ob.midi_of(note)
    f_note = hz(m)
    n_h = int(16_000 // f_note)
    x, _o = iowa_held(dyn, m)
    if mf_rms is None:
        xm, _o = iowa_held("mf", m)
        mf_rms = float(np.sqrt(np.mean(np.asarray(xm) ** 2)))
    fs = 44100.0
    rows, f0r = coherent(x, fs, f_note, n_h)
    f_med = float(np.median(f0r))
    k = np.arange(1, n_h + 1)
    h, _z = body(od.main_oboe(), m)(f_med * k)
    scale = rad_rms * 10 ** (-MF_STEP_DB / 20) / mf_rms
    ur = rows / h[None, :] * scale
    ur = ur * np.exp(-1j * k[None, :] * np.angle(ur[:, :1]))
    nfr = int(0.064 * fs)
    tc = (np.arange(len(f0r)) * (nfr // 2) + nfr / 2) / fs
    span = tc[-1] - tc[0]
    t = np.arange(n) / FS_SIM
    cyc = np.mod(np.clip(t - T_ON, 0.0, None), 2 * span)
    tau = tc[0] + np.where(cyc < span, cyc, 2 * span - cyc)
    phi = 2 * math.pi * np.cumsum(np.interp(tau, tc, f0r)) / FS_SIM
    u = np.zeros(n)
    for j in range(n_h):
        if (j + 1) * f_med > 20_000:
            break
        re = np.interp(tau, tc, ur[:, j].real)
        im = np.interp(tau, tc, ur[:, j].imag)
        u += re * np.cos((j + 1) * phi) - im * np.sin((j + 1) * phi)
    dc = -float(period(align(ur)).min())
    env = np.clip((t - T_ON) / 0.03, 0.0, 1.0) * np.clip((HELD_S - 0.1 - t) / 0.05, 0.0, 1.0)
    return env * (u + dc), phi, {"f0_hz": round(f_med, 2), "dc_ml_s": round(dc * 1e6, 2)}


class ClockQ:
    """``oboe_god.Clock`` with its band-pass Q and its period clamp free (``clamp`` None: none)."""

    def __init__(self, f_note: float, q: float = 2.0, clamp=(0.8, 1.25)):
        w = 2 * math.pi * f_note / FS_SIM
        al = math.sin(w) / (2 * q)
        a0 = 1 + al
        self.b = (al / a0, 0.0, -al / a0)
        self.a = (-2 * math.cos(w) / a0, (1 - al) / a0)
        self.z = [0.0, 0.0, 0.0, 0.0]
        self.t0 = FS_SIM / f_note
        self.T = self.t0
        self.last = None
        self.clamp = clamp

    def step(self, i: int, p: float):
        x1, x2, y1, y2 = self.z
        y = self.b[0] * p + self.b[1] * x1 + self.b[2] * x2 - self.a[0] * y1 - self.a[1] * y2
        self.z = [p, x1, y, y1]
        if y1 > 0 >= y and (self.last is None or i - self.last > 0.5 * self.t0):
            if self.last is not None:
                T = i - self.last
                if self.clamp is not None:
                    T = min(max(T, self.clamp[0] * self.t0), self.clamp[1] * self.t0)
                self.T = T
            self.last = i
        if self.last is None or i - self.last > 2.5 * self.T:
            return None
        return min((i - self.last) / self.T, 0.999)


def inversion(note: str, dyn: str, gain: float, ctl=None, rad_rms=None):
    """L1 + L2 at a gain: (flow, phase, info, L1 out, the required opening, infeasible share,
    ctl)."""
    import oboe_god as god

    from tutti.woodwind import oboe as ob

    m = ob.midi_of(note)
    if rad_rms is None:
        today, _c = held_run(note, VELS["mf"])
        i0, i1 = int(0.6 * FS_SIM), int(1.6 * FS_SIM)
        rad_rms = float(np.sqrt(np.mean(today["radiated"][i0:i1] ** 2)))
    if ctl is None:
        import oboe_reed_edge as ore

        from tutti.woodwind import oboe_design as od

        ctl = ore.held(od.main_oboe(), m, 1, VELS[dyn], HELD_S)
    q1, phi, info = player_flow(note, dyn, rad_rms, ctl.mouth_pa.size)
    q = q1 * gain
    l1, _c = held_run(note, VELS[dyn], {"GOD_Q": q}, ctl=ctl)
    s_req, bad = god.required_opening(q, l1["mouthpiece"], ctl.mouth_pa)
    return q, phi, info, l1, s_req, bad, ctl, rad_rms


def _why_job(args) -> dict:
    """One diagnosis run: (note, gain, label, clock spec or 'open')."""
    note, gain, label, clk = args
    import os

    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    import oboe_god as god

    from tutti.woodwind import oboe as ob

    m = ob.midi_of(note)
    q, phi, info, l1, s_req, bad, ctl, _rr = inversion(note, "mf", gain)
    row = {"note": note, "gain": gain, "label": label, "infeasible": bad,
           "L1": measure_model(l1["radiated"], m)}  # fmt: skip
    if clk == "open":  # no loop: the required opening itself, per sample, the flow law live
        out, _c = held_run(note, VELS["mf"], {"GOD_S": s_req}, ctl=ctl)
    else:
        qv, clamp = clk
        shape = god.fold_clock(s_req, god.clock_phase(l1["mouthpiece"], hz(m)))
        pup = god.Puppet(shape, hz(m), (T_ON, T_ON + 0.05), ctl.tongue)
        pup.clock = ClockQ(hz(m), qv, clamp)
        # the shape was folded on the default clock; for another Q, refold on that clock
        if (qv, clamp) != (2.0, (0.8, 1.25)):
            c = ClockQ(hz(m), qv, clamp)
            ph = np.full(l1["mouthpiece"].size, np.nan)
            prev = 0.0
            for i in range(ph.size):
                v = c.step(i, prev)
                prev = l1["mouthpiece"][i]
                if v is not None:
                    ph[i] = v
            pup.shape = god.fold_clock(s_req, ph)
            pup.mean = float(pup.shape.mean())
        out, _c = held_run(note, VELS["mf"], {"GOD_PUPPET": pup}, ctl=ctl)
    row["L3"] = measure_model(out["radiated"], m)
    return row


def tube_peaks(notes=None) -> dict:
    """Per fingering, the input impedance's peaks at the reed's node (``oboe_radiation.
    tube_solution``, linear, the held mf note's hole areas): the first near the note (cents re the
    written pitch), the second's ratio to it."""
    from oboe_emitter import body

    from tutti.woodwind import oboe_design as od

    geo = od.main_oboe()
    out = {}
    for m in notes or SPEC_MIDI:
        f_note = hz(m)
        bz = body(geo, m)
        f = f_note * 2 ** (np.linspace(-500, 2900, 3401) / 1200)
        _h, z = bz(f)
        za = np.abs(z)
        pk = [i for i in range(1, za.size - 1) if za[i] > za[i - 1] and za[i] >= za[i + 1]]
        pk = [i for i in pk if za[i] > 0.05 * za.max()]
        if not pk:
            continue
        near = min(pk, key=lambda i: abs(math.log2(f[i] / f_note)))
        nxt = [i for i in pk if f[i] > 1.5 * f[near]]
        out[name_of(m)] = {
            "peak1_cents": _r(1200 * math.log2(f[near] / f_note), 0),
            "peak1_ohm_db": _r(20 * math.log10(za[near]), 1),
            "peak2_ratio": _r(f[nxt[0]] / f[near], 3) if nxt else None,
            "peak2_re_peak1_db": _r(20 * math.log10(za[nxt[0]] / za[near]), 1) if nxt else None,
        }
    return out


def why(a) -> None:
    """B1 first: why G4 and C5 failed under the puppet."""
    from multiprocessing import get_context

    default = (2.0, (0.8, 1.25))
    jobs = [("G4", g, f"g{g:g}", default) for g in (0.5, 0.35, 0.25, 0.18, 0.12)]
    jobs += [("G4", g, f"g{g:g}_open", "open") for g in (0.35, 0.25, 0.18)]
    for g in (0.7, 0.5):
        jobs += [("C5", g, f"g{g:g}_Q{qv:g}", (qv, (0.8, 1.25))) for qv in (1.0, 2.0, 4.0, 8.0)]
        jobs += [("C5", g, f"g{g:g}_noclamp", (2.0, None)), ("C5", g, f"g{g:g}_open", "open")]
    jobs += [("E4", 0.5, "g0.5_ctrl", default), ("E4", 0.5, "g0.5_open", "open")]
    with get_context("spawn").Pool(a.workers) as pool:
        rows = list(pool.imap_unordered(_why_job, jobs))
    rows.sort(key=lambda r: (r["note"], r["label"]))
    for r in rows:
        cells = []
        for k in ("L1", "L3"):
            v = r[k]
            if v.get("speaks"):
                cells.append(f"{k}: top {v['top_db']} c {v['cents']:+.0f} "
                             f"cen {v['centroid_hz']:.0f} form {v['formant_hz']:.0f} "
                             f"L {v['level_db']:.1f} {v['words']}")  # fmt: skip
            else:
                cells.append(f"{k}: silent")
        print(f"{r['note']} {r['label']:12s} infeas {r['infeasible']:.3f} | " + " | ".join(cells))
    tp = tube_peaks()
    print("tube peaks:", json.dumps(tp))
    (OUT / "why.json").write_text(json.dumps({"runs": rows, "tube_peaks": tp}, indent=1),
                                  encoding="utf-8", newline=NL)  # fmt: skip


# --- B1: the inversion over the range ------------------------------------------------------------

CLOCK_Q = 4.0  # B1 'why': Q 2 lets the staple's 2nd harmonic through (C5 unpitched); 4 holds A#3-C5
FEASIBLE = 0.005  # oboe_god's: under 0.5 % of the cycle needing flow against the pressure
GAIN_LO, GAIN_HI, BISECT = 0.04, 2.0, 6
OP_SHARE = 0.7  # the second gain probed, x the largest feasible (what the unknown level moves)
NPTS = 512
SHUT = 0.02  # x S0: shut below this (oboe_god / oboe_closing)


def clock_phase_q(mp: np.ndarray, f_note: float, q: float = CLOCK_Q) -> np.ndarray:
    c = ClockQ(f_note, q)
    ph = np.full(mp.size, np.nan)
    prev = 0.0
    for i in range(mp.size):
        v = c.step(i, prev)
        prev = mp[i]
        if v is not None:
            ph[i] = v
    return ph


def period_numbers(s_per: np.ndarray, f0: float, s0: float) -> dict:
    """One period of an opening (m^2, on the clock's phase): the mean and peak (x S0 and mm^2),
    the shut share, the closing 80 -> 10 % and reopening 10 -> 80 % (ms, oboe_closing), the
    phase of its peak and of its shut stretch's middle (0-1 from the clock's crossing)."""
    from oboe_closing import close_open_ms

    tc, to = close_open_ms(s_per, f0)
    shut = s_per < SHUT * s0
    if shut.any() and not shut.all():
        ang = 2 * math.pi * np.arange(NPTS)[shut] / NPTS
        shut_mid = (math.atan2(np.sin(ang).mean(), np.cos(ang).mean()) / (2 * math.pi)) % 1.0
    else:
        shut_mid = None
    return {
        "mean_s0": _r(s_per.mean() / s0, 4), "peak_s0": _r(s_per.max() / s0, 4),
        "mean_mm2": _r(s_per.mean() * 1e6, 4), "peak_mm2": _r(s_per.max() * 1e6, 4),
        "shut": _r(float(np.mean(shut)), 4), "close_ms": tc, "reopen_ms": to,
        "peak_phase": _r(int(np.argmax(s_per)) / NPTS, 3),
        "shut_phase": _r(shut_mid, 3) if shut_mid is not None else None,
    }  # fmt: skip


def _invert_job(args) -> dict:
    note, dyn = args
    import os

    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    import oboe_god as god
    import oboe_reed_edge as ore

    from tutti.woodwind import oboe as ob
    from tutti.woodwind import oboe_design as od

    m = ob.midi_of(note)
    f_note = hz(m)
    row = {"note": note, "dyn": dyn, "midi": m}
    x, _o = iowa_held(dyn, m)
    if x is None:
        return row | {"missing": True}
    today, _c = held_run(note, VELS["mf"])
    i0, i1 = int(0.6 * FS_SIM), int(1.6 * FS_SIM)
    rad_rms = float(np.sqrt(np.mean(today["radiated"][i0:i1] ** 2)))
    ctl = ore.held(od.main_oboe(), m, 1, VELS[dyn], HELD_S)
    s0 = float(np.median(ctl.p_m_pa[i0:i1] / ctl.k_s_pa_m2[i0:i1]))
    row |= {
        "s0_mm2": _r(s0 * 1e6, 4),
        "mouth_kpa": _r(float(np.median(ctl.mouth_pa[i0:i1])) / 1e3, 3),
    }
    q1, phi, info = player_flow(note, dyn, rad_rms, ctl.mouth_pa.size)
    row["f0_hz"] = info["f0_hz"]
    cache = {}

    def at(g):
        if g not in cache:
            l1, _c = held_run(note, VELS[dyn], {"GOD_Q": q1 * g}, ctl=ctl)
            s_req, bad = god.required_opening(q1 * g, l1["mouthpiece"], ctl.mouth_pa)
            cache[g] = (l1, s_req, bad)
        return cache[g]

    lo, hi = math.log(GAIN_LO), math.log(GAIN_HI)
    if at(GAIN_LO)[2] >= FEASIBLE:
        return row | {"infeasible_everywhere": True}
    if at(GAIN_HI)[2] < FEASIBLE:
        lo = hi
    else:
        for _ in range(BISECT):
            mid = 0.5 * (lo + hi)
            if at(math.exp(mid))[2] < FEASIBLE:
                lo = mid
            else:
                hi = mid
    g_star = math.exp(lo)
    row["gain_star"] = _r(g_star, 4)
    row["flow_mean_ml_s"] = _r(float(np.mean(q1[i0:i1])) * g_star * 1e6, 2)
    for label, g in (("star", g_star), ("op", OP_SHARE * g_star)):
        l1, s_req, bad = at(g)
        ph = clock_phase_q(l1["mouthpiece"], f_note)
        shape = god.fold_clock(s_req, ph)
        dpc = ctl.mouth_pa - l1["mouthpiece"]
        r = {"gain": _r(g, 4), "infeasible": bad, "L1": measure_model(l1["radiated"], m)}
        r["numbers"] = period_numbers(shape, info["f0_hz"], s0)
        r["dp_kpa"] = {"mean": _r(float(np.mean(dpc[i0:i1])) / 1e3, 3),
                       "swing": _r(float(np.percentile(dpc[i0:i1], 99)
                                         - np.percentile(dpc[i0:i1], 1)) / 1e3, 3)}  # fmt: skip
        r["shape_s0"] = np.round(shape[::4] / s0, 5).tolist()
        r["p_staple_kpa"] = np.round(god.fold_clock(l1["mouthpiece"], ph)[::4] / 1e3, 4).tolist()
        # the loop closed: the puppet on this shape, in from the note's first 50 ms, clock Q 4
        pup = god.Puppet(shape, f_note, (T_ON, T_ON + 0.05), ctl.tongue)
        pup.clock = ClockQ(f_note, CLOCK_Q)
        out, _c = held_run(note, VELS[dyn], {"GOD_PUPPET": pup}, ctl=ctl)
        r["L3"] = measure_model(out["radiated"], m)
        if label == "op":
            from clarinet_depth import write_wav

            write_wav(OUT / "listen" / "B1" / f"{note.replace('#', 's')}_{dyn}_own.wav",
                      out["radiated"][int(0.04 * FS_SIM) :])  # fmt: skip
        row[label] = r
    return row


def invert(a) -> None:
    from multiprocessing import get_context

    (OUT / "listen" / "B1").mkdir(parents=True, exist_ok=True)
    notes = a.notes or [name_of(m) for m in SPEC_MIDI]
    jobs = [(n, d) for n in notes for d in (a.dyns or DYNS)]
    path = OUT / "inversion.json"
    old = json.loads(path.read_text("utf-8")) if path.exists() else {}
    with get_context("spawn").Pool(a.workers) as pool:
        for r in pool.imap_unordered(_invert_job, jobs):
            old[f"{r['note']}_{r['dyn']}"] = r
            st = r.get("star", {})
            print(f"{r['note']:4s} {r['dyn']} g* {r.get('gain_star')} "
                  f"{json.dumps(st.get('numbers'))} L3 {st.get('L3', {}).get('cents')} "
                  f"{st.get('L3', {}).get('top_db')} {st.get('L3', {}).get('words')}",
                  flush=True)  # fmt: skip
            path.write_text(json.dumps(old, indent=1), encoding="utf-8", newline=NL)


# --- B1: the numbers as rules --------------------------------------------------------------------

DYN_V = {"pp": 0.0, "mf": 2 / 3, "ff": 1.0}
RULE_KEYS = ("mean_mm2", "peak_mm2", "shut", "close_ms", "reopen_ms", "shut_phase")


def load_inversion(which: str = "op") -> list[dict]:
    """The inverted notes that close the loop cleanly at ``which`` ('op' or 'star'): rows with
    the note, dyn, f0, the period's numbers and its shape."""
    inv = json.loads((OUT / "inversion.json").read_text("utf-8"))
    rows = []
    for r in inv.values():
        st = r.get(which)
        if not st:
            continue
        l3 = st["L3"]
        ok = (l3.get("speaks") and l3["cents"] is not None and abs(l3["cents"]) <= IN_TUNE_C
              and not (set(l3.get("words", []))
                       - {"note", "onset", "release", "transient"}))  # fmt: skip
        rows.append({"note": r["note"], "dyn": r["dyn"], "midi": r["midi"], "f0": r["f0_hz"],
                     "s0_mm2": r["s0_mm2"], "gain": st["gain"], "clean": bool(ok),
                     "L3": l3, "L1": st["L1"], "dp": st["dp_kpa"],
                     **st["numbers"], "shape_s0": np.array(st["shape_s0"])})  # fmt: skip
    rows.sort(key=lambda r: (r["midi"], DYNS.index(r["dyn"])))
    return rows


def design_matrix(x: np.ndarray, v: np.ndarray) -> np.ndarray:
    """The rule's smooth basis: 1, x, x^2, v, v x (x = log2(f0 / 440), v the dynamic 0-1)."""
    return np.stack([np.ones_like(x), x, x * x, v, v * x], axis=1)


def fit_rule(x: np.ndarray, v: np.ndarray, y: np.ndarray, log: bool) -> dict:
    """A robust least-squares fit (Huber) of y (or log y) on ``design_matrix``; residuals."""
    from scipy.optimize import least_squares

    yy = np.log(np.maximum(y, 1e-6)) if log else y
    a = design_matrix(x, v)
    c0 = np.linalg.lstsq(a, yy, rcond=None)[0]
    sc = float(np.std(yy - a @ c0)) or 1.0
    res = least_squares(lambda c: (a @ c - yy) / sc, c0, loss="huber", f_scale=1.0)
    pred = a @ res.x
    resid = yy - pred
    tot = float(np.var(yy))
    return {"coef": [round(float(c), 5) for c in res.x], "log": log,
            "r2": _r(1 - float(np.var(resid)) / tot if tot > 0 else float("nan"), 3),
            "resid_rms": _r(float(np.sqrt(np.mean(resid**2))), 4), "resid": resid}  # fmt: skip


def rule_value(rule: dict, f0: float, v: float) -> float:
    a = design_matrix(np.array([math.log2(f0 / 440.0)]), np.array([v]))
    y = float((a @ np.array(rule["coef"]))[0])
    return math.exp(y) if rule["log"] else y


def rules(a) -> None:
    """B1: the periods' numbers per note and dynamic; whether the timings are constant in ms or
    in phase; smooth rules over (f0, dynamic); the shapes' principal components."""
    rows = load_inversion(a.which)
    clean = [
        r for r in rows if r["clean"] and r["close_ms"] is not None and r["reopen_ms"] is not None
    ]
    print(
        f"{len(rows)} inverted, {len(clean)} clean in the closed loop (puppet, Q 4) at '{a.which}'"
    )
    print(
        "note dyn  gain  mean mm2 (S0)  peak mm2  shut  close ms  reopen ms  shut@  "
        "L3 top / Iowa  clean"
    )
    sp = load_spec()["notes"]
    for r in rows:
        it = sp[r["note"]]["iowa"].get(r["dyn"], {}).get("top_db")
        print(f"{r['note']:4s} {r['dyn']}  {r['gain']:.3f}  "
              f"{r['mean_mm2']:.3f} ({r['mean_s0']:.2f})  "
              f"{r['peak_mm2']:.2f}  {r['shut']:.3f}  {r['close_ms']}  {r['reopen_ms']}  "
              f"{r['shut_phase']}  {r['L3'].get('top_db')} / {it}  "
              f"{'ok' if r['clean'] else 'NO ' + str(r['L3'].get('words'))} "
              f"{'' if r['clean'] else r['L3'].get('cents')}")  # fmt: skip
    # constant in ms or in phase? the spread (coefficient of variation) across notes, per dynamic
    hyp = {}
    for dyn in DYNS:
        rr = [r for r in clean if r["dyn"] == dyn]
        if len(rr) < 4:
            continue
        hyp[dyn] = {}
        for k in ("close_ms", "reopen_ms"):
            ms = np.array([r[k] for r in rr])
            ph = ms * np.array([r["f0"] for r in rr]) / 1e3
            lx = np.log2(np.array([r["f0"] for r in rr]))
            slope = float(np.polyfit(lx, np.log2(ms), 1)[0])  # 0: constant in ms, -1: in phase
            hyp[dyn][k] = {"cv_ms": _r(float(np.std(ms) / np.mean(ms)), 3),
                           "cv_phase": _r(float(np.std(ph) / np.mean(ph)), 3),
                           "log_slope": _r(slope, 2),
                           "median_ms": _r(float(np.median(ms)), 3)}  # fmt: skip
    print("timings (slope of log ms on log f0: 0 constant in ms, -1 constant in phase):")
    print(json.dumps(hyp, indent=1))
    # smooth rules
    x = np.array([math.log2(r["f0"] / 440.0) for r in clean])
    v = np.array([DYN_V[r["dyn"]] for r in clean])
    fits = {}
    for k in RULE_KEYS:
        y = np.array([r[k] if r[k] is not None else np.nan for r in clean], float)
        ok = np.isfinite(y)
        if k == "shut_phase":  # circular: unwrap about its median
            med = float(np.median(y[ok]))
            y = med + ((y - med + 0.5) % 1.0) - 0.5
        fits[k] = fit_rule(
            x[ok], v[ok], y[ok], log=k in ("mean_mm2", "peak_mm2", "close_ms", "reopen_ms")
        )
        res = fits[k].pop("resid")
        idx = np.flatnonzero(ok)
        bad = [f"{clean[i]['note']}_{clean[i]['dyn']}" for i, e in zip(idx, res, strict=True)
               if abs(e) > 2.5 * fits[k]["resid_rms"]]  # fmt: skip
        fits[k]["outliers"] = bad
        print(
            f"rule {k:10s} r2 {fits[k]['r2']}  resid rms {fits[k]['resid_rms']} "
            f"({'log' if fits[k]['log'] else 'lin'})  outliers {bad}"
        )
    # the shapes: principal components, on the clock's phase, each shape over its own mean
    sh = np.array([r["shape_s0"] / r["shape_s0"].mean() for r in clean])
    mu = sh.mean(axis=0)
    _u, sv, vt = np.linalg.svd(sh - mu, full_matrices=False)
    var = sv**2 / np.sum(sv**2)
    print("shape PCs (phase): variance share", [round(float(x), 3) for x in var[:6]])
    out = {"which": a.which, "n_clean": len(clean), "timing_hypothesis": hyp, "rules": fits,
           "shape_pc_var": [round(float(x), 4) for x in var[:8]],
           "shape_mean": np.round(mu, 5).tolist(), "shape_pcs": np.round(vt[:4], 5).tolist(),
           "table": [{k: (r[k] if k != "shape_s0" else None) for k in
                      ("note", "dyn", "f0", "gain", "clean", "mean_mm2", "mean_s0", "peak_mm2",
                       "shut", "close_ms", "reopen_ms", "shut_phase", "peak_phase")}
                     for r in rows]}  # fmt: skip
    (OUT / f"rules_{a.which}.json").write_text(
        json.dumps(out, indent=1), encoding="utf-8", newline=NL
    )
    plot_shapes(rows, OUT / f"shapes_{a.which}.png")


def plot_shapes(rows: list[dict], path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(2, 3, figsize=(16, 8))
    cmap = plt.get_cmap("viridis")
    for j, dyn in enumerate(DYNS):
        rr = [r for r in rows if r["dyn"] == dyn]
        for r in rr:
            c = cmap((r["midi"] - 58) / 28)
            ph = np.arange(r["shape_s0"].size) / r["shape_s0"].size
            ls = "-" if r["clean"] else ":"
            ax[0, j].plot(ph, r["shape_s0"] * r["s0_mm2"], ls, color=c, lw=1)
            t_ms = ph / r["f0"] * 1e3
            ax[1, j].plot(t_ms, r["shape_s0"] * r["s0_mm2"], ls, color=c, lw=1)
        ax[0, j].set_title(
            f"{dyn}: the opening (mm^2) on the clock's phase (Bb3 dark .. D6 yellow)"
        )
        ax[1, j].set_title(f"{dyn}: the same in ms")
        ax[0, j].set_xlabel("phase from the staple pressure's downward crossing")
        ax[1, j].set_xlabel("ms")
        ax[0, j].set_ylim(0, 3)
        ax[1, j].set_ylim(0, 3)
    fig.tight_layout()
    fig.savefig(path, dpi=90)
    plt.close(fig)


# --- B1: the period as a pulse and a ring ---------------------------------------------------------
#
# The inverted openings carry the formant themselves (B1 'ring': the strongest component above h1
# is the radiated formant, 1.2-1.6 kHz at mf / ff on C4-C5), so the period is reduced to a beating
# pulse in phase plus a damped ring fixed in Hz, started where the pulse reopens:
#   h(t) = (sin(pi u)^g - c) / (1 - c) + a e^(-pi f_r tau / Q) sin(2 pi f_r tau),  u = t f0,
#   tau = t (and t + T, the previous period's tail), S = M max(h, 0) / mean(max(h, 0)),
# rolled so the pulse starts at phase p0 of the clock. Seven numbers: M (mm^2), g, c, f_r (Hz),
# Q, a, p0.
PULSE_NAMES = ("mean_mm2", "gamma", "cut", "ring_hz", "ring_q", "ring_a", "phase0")
PULSE_LO = (0.005, 0.3, -0.5, 300.0, 0.5, 0.0, -1.0)
PULSE_HI = (2.0, 8.0, 0.95, 4000.0, 20.0, 3.0, 2.0)


def pulse_shape(x, f0: float, n: int = NPTS) -> np.ndarray:
    """One period (n points, m^2) of the pulse-and-ring family (above)."""
    mm, g, c, fr, q, a, p0 = x
    u = np.arange(n) / n
    base = (np.sin(math.pi * u) ** g - c) / (1 - c)
    t = u / f0
    ring = np.zeros(n)
    for k in (0, 1):
        tau = t + k / f0
        ring += np.exp(-math.pi * fr * tau / q) * np.sin(2 * math.pi * fr * tau)
    h = np.maximum(base + a * ring, 0.0)
    if h.mean() <= 0:
        return np.zeros(n)
    h = h / h.mean() * mm * 1e-6
    return np.roll(h, int(round((p0 % 1.0) * n)))


def fit_pulse_to(shape_m2: np.ndarray, f0: float) -> tuple[np.ndarray, float]:
    """The family fitted to one period (least squares, several starts): (x, rms misfit / rms)."""
    from scipy.optimize import least_squares

    n = shape_m2.size
    tgt = shape_m2 * 1e6
    scale = float(np.sqrt(np.mean(tgt**2)))
    mm0 = float(tgt.mean())

    def res(x):
        return (pulse_shape(x, f0, n) * 1e6 - tgt) / scale

    best = None
    for fr in (900.0, 1300.0, 1700.0, 2.0 * f0):
        for p0 in np.arange(0, 1, 0.125):
            x0 = np.clip([mm0, 2.0, 0.3, fr, 3.0, 0.5, p0], PULSE_LO, PULSE_HI)
            r = least_squares(res, x0, bounds=(PULSE_LO, PULSE_HI), max_nfev=400)
            if best is None or r.cost < best.cost:
                best = r
    x = best.x.copy()
    x[6] %= 1.0
    return x, float(np.sqrt(np.mean(res(x) ** 2)))


def pfit(a) -> None:
    """Each clean note's period fitted by the pulse and ring; its numbers' smooth rules."""
    rows = [r for r in load_inversion(a.which) if r["clean"]]
    out = []
    print("note dyn  misfit  mean mm2  gamma  cut  ring Hz  Q  a  phase0")
    for r in rows:
        shape = np.repeat(r["shape_s0"], 4) * r["s0_mm2"] * 1e-6  # back to NPTS points
        x, mis = fit_pulse_to(shape, r["f0"])
        d = {"note": r["note"], "dyn": r["dyn"], "f0": r["f0"], "misfit": round(mis, 3)}
        d |= {k: round(float(v), 4) for k, v in zip(PULSE_NAMES, x, strict=True)}
        out.append(d)
        print(
            f"{r['note']:4s} {r['dyn']}  {mis:.2f}  "
            + "  ".join(f"{d[k]:.3g}" for k in PULSE_NAMES)
        )
    x = np.array([math.log2(d["f0"] / 440.0) for d in out])
    v = np.array([DYN_V[d["dyn"]] for d in out])
    good = np.array([d["misfit"] < a.max_misfit for d in out])
    fits = {}
    for k in PULSE_NAMES:
        y = np.array([d[k] for d in out], float)
        if k == "phase0":
            med = float(np.median(y[good]))
            y = med + ((y - med + 0.5) % 1.0) - 0.5
        lg = k in ("mean_mm2", "gamma", "ring_hz", "ring_q")
        fits[k] = fit_rule(x[good], v[good], y[good], log=lg)
        fits[k].pop("resid")
        at_a4 = " / ".join(f"{rule_value(fits[k], 440.0, vv):.3g}" for vv in (0, 2 / 3, 1))
        print(f"rule {k:9s} r2 {fits[k]['r2']}  resid rms {fits[k]['resid_rms']} "
              f"({'log' if lg else 'lin'})  at A4 pp/mf/ff: {at_a4}")  # fmt: skip
    rh = np.array([d["ring_hz"] for d in out])
    for dyn in DYNS:
        sel = (
            good
            & (np.array([d["dyn"] for d in out]) == dyn)
            & (np.array([d["f0"] for d in out]) < 600)
        )
        if sel.any():
            print(f"ring Hz {dyn} (good fits under 600 Hz): median {np.median(rh[sel]):.0f} "
                  f"IQR {np.percentile(rh[sel], 25):.0f}-{np.percentile(rh[sel], 75):.0f}"
                  f"  n {sel.sum()}")  # fmt: skip
    (OUT / f"pulse_{a.which}.json").write_text(json.dumps({"fits": out, "rules": fits,
        "max_misfit": a.max_misfit, "about": "B1 pulse-and-ring fits; rules fit: Iowa MIS "
        "inversion (oboe_god L2) through the main oboe, design_matrix 1, x, x^2, v, v x"},
        indent=1), encoding="utf-8", newline=NL)  # fmt: skip


def rule_shape(f0: float, v: float, rules_: dict) -> np.ndarray:
    """The rule's period at (f0, dynamic v): every number from its smooth rule."""
    x = [rule_value(rules_[k], f0, v) for k in PULSE_NAMES]
    x = np.clip(x, PULSE_LO, PULSE_HI)
    x[6] %= 1.0
    return pulse_shape(x, f0)


# --- B1: the period as a spectral envelope in Hz (the rule adopted for B2) ------------------------
#
# The pulse-and-ring family above is not identifiable (its numbers pin to their bounds; ring 0.35-
# 3.5 kHz). What collapses across notes is the opening's harmonic levels re its mean against
# ABSOLUTE frequency (B1 'collapse': one curve per dynamic explains ~75 % of their variance; a peak
# at ~1.35 kHz at mf / ff, none at pp). The phases do not collapse in Hz. So the rule's period is:
#   S(phi) = M (1 + sum_k E(k f0; v) cos(2 pi k phi + theta_k)), clipped at 0, rescaled to mean M,
# with E the envelope (a smoothing fit over log f per dynamic, linear in v between pp, mf, ff),
# M the mean opening's rule, theta_1 the fundamental's phase in the clock's frame (its rule),
# theta_k - k theta_1 (k >= 2) the minimum phase of E (the phase a resonance gives its envelope).
# The 'pulse' variant (tried, worse: 473 against 497 of 774, decide_pulse.json) gives h1, h2
# their own rules (levels, h2's phase re h1), lets each envelope knot move with log f0, and rounds
# the floor.
RULE_VARIANT = "envelope"  # B1 decide: 'envelope' 497 / 774 (decide_envelope.json), 'pulse' 473
ENV_KNOTS_HZ = (250, 400, 600, 800, 1000, 1200, 1400, 1700, 2100, 2700, 3500, 4500, 6000, 8000)


def harmonic_table(rows: list[dict]) -> list[dict]:
    out = []
    for r in rows:
        sh = r["shape_s0"]
        c = np.fft.rfft(sh) / sh.size
        k = np.arange(1, sh.size // 2)
        out.append({"r": r, "f": k * r["f0"], "rel": c[1 : sh.size // 2] * 2 / c[0].real,
                    "th1": float(np.angle(c[1]))})  # fmt: skip
    return out


def fit_envelope(tab: list[dict]) -> dict:
    """Per dynamic, the levels of harmonics 3 and up (dB re the mean) against log f: piecewise-
    linear hat functions on ENV_KNOTS_HZ, each knot's level linear in x = log2(f0 / 440) (B1: the
    pitch term takes the residual from ~8.4 to ~6.4 dB), mildly smoothed (second differences)."""
    kn = np.log2(np.array(ENV_KNOTS_HZ, float))
    nk = kn.size
    env = {}
    for dyn in DYNS:
        F, M, X = [], [], []
        for t in tab:
            if t["r"]["dyn"] != dyn:
                continue
            k = np.arange(1, t["f"].size + 1)
            k_min = 3 if RULE_VARIANT == "pulse" else 1
            ok = (t["f"] >= ENV_KNOTS_HZ[0]) & (t["f"] <= ENV_KNOTS_HZ[-1]) & (k >= k_min)
            F += list(np.log2(t["f"][ok]))
            M += list(20 * np.log10(np.abs(t["rel"][ok]) + 1e-6))
            X += [math.log2(t["r"]["f0"] / 440.0)] * int(ok.sum())
        F, M, X = np.array(F), np.array(M), np.array(X)
        h = np.array([np.interp(F, kn, np.eye(nk)[j]) for j in range(nk)]).T
        xx = X if RULE_VARIANT == "pulse" else 0 * X
        a = np.hstack([h, h * xx[:, None]])
        d2 = np.diff(np.eye(nk), 2, axis=0) * math.sqrt(0.3 * F.size / nk)
        reg = np.vstack([np.hstack([d2, 0 * d2]), np.hstack([0 * d2, d2])])
        coef = np.linalg.lstsq(np.vstack([a, reg]), np.r_[M, np.zeros(reg.shape[0])], rcond=None)[0]
        resid = M - a @ coef
        env[dyn] = {"db": [round(float(c), 2) for c in coef[:nk]],
                    "db_per_oct_f0": [round(float(c), 2) for c in coef[nk:]],
                    "resid_rms_db": _r(float(np.std(resid)), 2),
                    "explained": _r(1 - float(np.var(resid) / np.var(M)), 3)}  # fmt: skip
    return {"knots_hz": list(ENV_KNOTS_HZ), "per_dyn": env}


def envelope_db(env: dict, f: np.ndarray, v: float, f0: float = 440.0) -> np.ndarray:
    kn = np.log2(np.array(env["knots_hz"], float))
    lf = np.log2(np.clip(f, env["knots_hz"][0], env["knots_hz"][-1]))
    x = math.log2(f0 / 440.0)
    per = {d: np.interp(lf, kn, np.array(env["per_dyn"][d]["db"])
                        + x * np.array(env["per_dyn"][d].get("db_per_oct_f0", 0.0)))
           for d in DYNS}  # fmt: skip
    w_pp = float(np.clip(1 - v / (2 / 3), 0, 1))
    w_ff = float(np.clip((v - 2 / 3) / (1 / 3), 0, 1))
    return w_pp * per["pp"] + (1 - w_pp - w_ff) * per["mf"] + w_ff * per["ff"]


def min_phase(env: dict, v: float, f0: float, nh: int) -> np.ndarray:
    """The minimum phase of the envelope (folded cepstrum on a dense grid), at k f0, k = 1..nh,
    less k x its value at f0 (only the shape's own phases; the fundamental's has its own rule)."""
    nfft = 8192
    fs = 32000.0
    f = np.arange(nfft // 2 + 1) * fs / nfft
    lm = envelope_db(env, np.maximum(f, 1.0), v, f0) / 20 * math.log(10)
    full = np.r_[lm, lm[-2:0:-1]]
    cep = np.fft.ifft(full).real
    w = np.zeros(nfft)
    w[0] = 1
    w[1 : nfft // 2] = 2
    w[nfft // 2] = 1
    ph = np.imag(np.fft.fft(cep * w))[: nfft // 2 + 1]
    pk = np.interp(np.arange(1, nh + 1) * f0, f, ph)
    return pk - np.arange(1, nh + 1) * pk[0]


SOFT_FLOOR = 0.05  # x the mean: the closing's rounding (design: chosen; the players close gently)


def spectral_shape(f0: float, v: float, rr: dict, own_rel=None, own_th1=None) -> np.ndarray:
    """The rule's period (NPTS, m^2): the beating pulse (h1, h2: their levels re the mean and h2's
    phase re h1's, rules over pitch and dynamic), harmonics 3 and up from the envelope in Hz with
    minimum phase, the fundamental at its rule's phase in the clock's frame, a soft floor
    (SOFT_FLOOR) where the sum goes below 0. ``own_rel``: the hybrid (the rule's levels, the
    note's own phases)."""
    nh = int(min(8000 // f0, NPTS // 2 - 1))
    k = np.arange(1, nh + 1)
    mag = 10 ** (envelope_db(rr["envelope"], k * f0, v, f0) / 20)
    pulse = rr.get("variant") == "pulse"
    if pulse:
        mag[0] = 10 ** (rule_value(rr["h1_db"], f0, v) / 20)
        if nh > 1:
            mag[1] = 10 ** (rule_value(rr["h2_db"], f0, v) / 20)
    th1 = rule_value(rr["theta1"], f0, v) if own_th1 is None else own_th1
    if own_rel is not None:
        ph = np.angle(own_rel[:nh])
    else:
        ph = k * th1 + min_phase(rr["envelope"], v, f0, nh)
        if pulse and nh > 1:
            ph[1] = 2 * th1 + rule_value(rr["theta21"], f0, v)
    t = np.arange(NPTS) / NPTS
    y = 1 + (mag * np.cos(2 * math.pi * np.outer(t, k) + ph)).sum(axis=1)
    s = SOFT_FLOOR * np.logaddexp(0.0, y / SOFT_FLOOR) if pulse else np.maximum(y, 0.0)
    mean = rule_value(rr["mean_mm2"], f0, v) * 1e-6
    return s / max(s.mean(), 1e-9) * mean


def spectral_rules(rows: list[dict]) -> dict:
    tab = harmonic_table(rows)
    env = fit_envelope(tab)
    x = np.array([math.log2(t["r"]["f0"] / 440.0) for t in tab])
    v = np.array([DYN_V[t["r"]["dyn"]] for t in tab])
    th = np.array([t["th1"] for t in tab])
    med = float(np.angle(np.mean(np.exp(1j * th))))
    th_u = med + (th - med + math.pi) % (2 * math.pi) - math.pi
    r_th = fit_rule(x, v, th_u, log=False)
    r_th.pop("resid")
    r_th["coherence"] = _r(float(abs(np.mean(np.exp(1j * th)))), 3)
    mm = np.array([t["r"]["mean_mm2"] for t in tab])
    r_m = fit_rule(x, v, mm, log=True)
    r_m.pop("resid")
    pulse = {}
    for kk, name in ((0, "h1_db"), (1, "h2_db")):
        y = np.array([20 * math.log10(abs(t["rel"][kk]) + 1e-6) for t in tab])
        pulse[name] = fit_rule(x, v, y, log=False)
        pulse[name].pop("resid")
    d21 = np.array([float(np.angle(t["rel"][1] * np.conj(t["rel"][0]) ** 2)) for t in tab])
    m21 = float(np.angle(np.mean(np.exp(1j * d21))))
    pulse["theta21"] = fit_rule(
        x, v, m21 + (d21 - m21 + math.pi) % (2 * math.pi) - math.pi, log=False
    )
    pulse["theta21"].pop("resid")
    pulse["theta21"]["coherence"] = _r(float(abs(np.mean(np.exp(1j * d21)))), 3)
    return {"variant": RULE_VARIANT, "envelope": env, "theta1": r_th, "mean_mm2": r_m, **pulse,
            "source": "fit: Iowa MIS inversion (oboe_god L2) through the main oboe, the clean "
                      "puppets at 0.7 x the largest feasible gain (B1 invert)"}  # fmt: skip


def _decide_job(args) -> dict:
    key, variant = args
    import os

    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    import oboe_god as god
    import oboe_reed_edge as ore
    from clarinet_depth import write_wav

    from tutti.woodwind import oboe as ob
    from tutti.woodwind import oboe_design as od

    rr = json.loads((OUT / "rules_spectral.json").read_text("utf-8"))
    row = [r for r in load_inversion("op") if f"{r['note']}_{r['dyn']}" == key][0]
    note, dyn = row["note"], row["dyn"]
    m = ob.midi_of(note)
    f_note = hz(m)
    ctl = ore.held(od.main_oboe(), m, 1, VELS[dyn], HELD_S)
    v = DYN_V[dyn]
    if variant == "rule":
        shape = spectral_shape(row["f0"], v, rr)
    else:  # hybrid: the rule's levels, the note's own phases and mean
        tab = harmonic_table([row])[0]
        shape = spectral_shape(row["f0"], v, rr, own_rel=tab["rel"])
        shape = shape / shape.mean() * row["mean_mm2"] * 1e-6
    pup = god.Puppet(shape, f_note, (T_ON, T_ON + 0.05), ctl.tongue)
    pup.clock = ClockQ(f_note, CLOCK_Q)
    out, _c = held_run(note, VELS[dyn], {"GOD_PUPPET": pup}, ctl=ctl)
    write_wav(OUT / "listen" / "B1" / f"{note.replace('#', 's')}_{dyn}_{variant}.wav",
              out["radiated"][int(0.04 * FS_SIM) :])  # fmt: skip
    return {
        "key": key,
        "variant": variant,
        "meas": measure_model(out["radiated"], m),
        "shape_mean_mm2": _r(float(shape.mean()) * 1e6, 4),
    }


def decide(a) -> None:
    """B1's decision point: the spectral rules, then the puppet (clock Q 4) on the rule's period
    and on the hybrid, beside each note's own (``invert``'s L3), all scored against B0."""
    from multiprocessing import get_context

    global RULE_VARIANT
    RULE_VARIANT = a.variant
    rows = load_inversion("op")
    clean = [r for r in rows if r["clean"]]
    rr = spectral_rules(clean)
    (OUT / "rules_spectral.json").write_text(json.dumps(rr, indent=1), encoding="utf-8", newline=NL)
    e = rr["envelope"]["per_dyn"]
    print("envelope (dB re mean) at the knots", rr["envelope"]["knots_hz"])
    for d in DYNS:
        print(f"  {d}: {e[d]['db']}  explained {e[d]['explained']} resid {e[d]['resid_rms_db']} dB")
    print(
        f"theta1 rule r2 {rr['theta1']['r2']} coherence {rr['theta1']['coherence']}; "
        f"mean_mm2 rule r2 {rr['mean_mm2']['r2']}; h1_db r2 {rr['h1_db']['r2']} rms "
        f"{rr['h1_db']['resid_rms']}; h2_db r2 {rr['h2_db']['r2']} rms {rr['h2_db']['resid_rms']}; "
        f"theta21 r2 {rr['theta21']['r2']} coherence {rr['theta21']['coherence']}"
    )
    keys = [f"{r['note']}_{r['dyn']}" for r in rows]
    jobs = [(k, var) for k in keys for var in ("rule", "hybrid")]
    with get_context("spawn").Pool(a.workers) as pool:
        res = list(pool.imap_unordered(_decide_job, jobs))
    got = {(r["key"], r["variant"]): r["meas"] for r in res}
    table, sums = [], {"own": [0, 0], "rule": [0, 0], "hybrid": [0, 0], "today": [0, 0]}
    base = json.loads((OUT / "baseline_today.json").read_text("utf-8"))["meas"]
    print(
        "note dyn | own: pass top c | rule: pass top c words | hybrid: pass top c | "
        "today pass | Iowa top"
    )
    sp = load_spec()["notes"]
    for r in rows:
        k = f"{r['note']}_{r['dyn']}"
        cells = {"own": r["L3"], "rule": got[(k, "rule")], "hybrid": got[(k, "hybrid")],
                 "today": base[r["note"]][r["dyn"]]}  # fmt: skip
        sc = {lab: score_note(mm, r["note"], r["dyn"]) for lab, mm in cells.items()}
        for lab, s in sc.items():
            sums[lab][0] += s["pass"]
            sums[lab][1] += s["of"]

        def c(lab, cells=cells, sc=sc):
            mm = cells[lab]
            if not mm.get("speaks"):
                return "silent"
            return f"{sc[lab]['pass']}/{sc[lab]['of']} {mm['top_db']} {mm['cents']:+.0f}"

        bad = sorted(
            set(cells["rule"].get("words", [])) - {"note", "onset", "release", "transient"}
        )
        print(
            f"{r['note']:4s} {r['dyn']} | {c('own')} | {c('rule')} {bad} | {c('hybrid')} | "
            f"{sc['today']['pass']}/{sc['today']['of']} | "
            f"{sp[r['note']]['iowa'].get(r['dyn'], {}).get('top_db')}"
        )
        table.append({"key": k, **{lab: {"score": sc[lab], "top": cells[lab].get("top_db"),
                      "cents": cells[lab].get("cents"), "words": cells[lab].get("words")}
                      for lab in cells}})  # fmt: skip
    print("totals:", {k: f"{v[0]}/{v[1]}" for k, v in sums.items()})
    (OUT / f"decide_{a.variant}.json").write_text(
        json.dumps({"table": table, "totals": sums}, indent=1),
                                     encoding="utf-8", newline=NL)  # fmt: skip


LISTEN_B1 = [(n, "mf") for n in ("A#3", "C4", "E4", "G4", "A4", "C5", "E5", "G5", "A5", "C6", "D6")]
LISTEN_B1 += [(n, d) for n in ("E4", "C5", "A5") for d in ("pp", "ff")]


def _today_job(args):
    note, dyn = args
    import os

    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    from clarinet_depth import write_wav

    out, _c = held_run(note, VELS[dyn])
    write_wav(OUT / "listen" / "B1" / f"{note.replace('#', 's')}_{dyn}_a_today.wav",
              out["radiated"][int(0.04 * FS_SIM) :])  # fmt: skip
    return note


def listen_b1(a) -> None:
    """B1's held-note set (-20 LUFS, dry): today, the puppet on the note's own shape (b_own), on
    the rule (c_rule), on the hybrid (d_hybrid), Iowa and Philharmonia."""
    from multiprocessing import get_context

    from clarinet_depth import write_wav
    from scipy import signal as sg

    from tutti.woodwind import oboe as ob

    d = OUT / "listen" / "B1"
    for f in d.glob("*_own.wav"):
        f.replace(d / f.name.replace("_own.wav", "_b_own.wav"))
    for f in d.glob("*_rule.wav"):
        f.replace(d / f.name.replace("_rule.wav", "_c_rule.wav"))
    for f in d.glob("*_hybrid.wav"):
        f.replace(d / f.name.replace("_hybrid.wav", "_d_hybrid.wav"))
    with get_context("spawn").Pool(a.workers) as pool:
        list(pool.imap_unordered(_today_job, LISTEN_B1))
    for note, dyn in LISTEN_B1:
        tag = f"{note.replace('#', 's')}_{dyn}"
        m = ob.midi_of(note)
        held, _o = iowa_held(dyn, m)
        if held is not None:
            write_wav(d / f"{tag}_z_iowa.wav", sg.resample_poly(held, 320, 147))
        ph = phil_held_and_whole(m, dyn)
        if ph is not None:
            seg, _w, fs, _n = ph
            up, dn = (320, 147) if int(fs) == 44100 else (FS_SIM, int(fs))  # write_wav takes FS_SIM
            write_wav(d / f"{tag}_z_philharmonia.wav", sg.resample_poly(seg, up, dn))
    keep = {f"{n.replace('#', 's')}_{dy}" for n, dy in LISTEN_B1}
    for f in d.glob("*.wav"):  # only the chosen set stays (the rest are in decide/inversion json)
        if "_".join(f.stem.split("_")[:2]) not in keep:
            f.unlink()
    print(f"listening set: {len(list(d.glob('*.wav')))} files in {d}")


# --- B2: the behavioural reed --------------------------------------------------------------------

K_LOCK = 0.08  # the lock's strength, x the free frequency (Hz per unit error): design: swept (B2)
DET_LP = 0.5  # the error's low-pass corner, x the free frequency (removes the 2 f ripple): design
AMP_TAU_S = 0.01  # the staple pressure's amplitude follower (design: chosen)
LOCK_REF_PA = 300.0  # the lock engages fully once the staple's swing reaches this (design: chosen)
BLOCK_S = 0.005  # the opening's shape is redrawn from the rules every 5 ms, interpolated between


class BehaviouralReed:
    """The opening a real reed makes, drawn by rules, in the closed loop (a ``GOD_PUPPET`` object:
    ``step(i, s, se, p_staple) -> the area the air sees``). Not emergent physics: the reed's
    behaviour fitted to the players (docs/woodwind/OBOE_BEHAVIOUR_HANDOFF.md B2).

    - A phase oscillator softly locked to the staple's pressure (Adler / first-order PLL):
      dphi/dt = f_free + K e, e = -(p_ac / A) cos(2 pi phi) low-passed: its mean is
      sin(2 pi (phi_p - phi)) / 2, where phi_p is the phase of the pressure's fundamental counted
      from its downward zero crossing (the frame the shapes were measured in, ``ClockQ``). Only the
      fundamental gives a mean, so the lock keeps the register; the tube sets the pitch through it
      when K is strong. K ramps in with the pressure's swing (no lock on a silent bore).
    - The opening: ``shape_of(f0, v)`` -> one period (NPTS points, m^2, on that phase), redrawn
      every BLOCK_S from the fingered note's frequency and the player's dynamic v.
    - The attack: the shape's swing about its mean grows from 0 over ``onset_s(v)`` once the
      tongue lets go; the tongue shuts what the air sees, x (1 - tongue).
    - The breath: under the note's threshold no swing (silence), then full within 20 %.

    ``f_free``, ``v``, ``tongue``, ``mouth``, ``threshold``: per-sample arrays (Hz, 0-1, 0-1, Pa,
    Pa)."""

    def __init__(self, f_free, v, tongue, mouth, threshold, shape_of, onset_s,
                 k_lock: float = K_LOCK, f_lock=None):  # fmt: skip
        n = len(f_free)
        self.f_free = np.asarray(f_free, float)
        self.f_lock = self.f_free if f_lock is None else np.asarray(f_lock, float)
        self.tongue = np.asarray(tongue, float)
        self.k = k_lock
        nb = int(round(BLOCK_S * FS_SIM))
        idx = np.arange(0, n + nb, nb)
        idx[-1] = min(idx[-1], n - 1)
        idx = np.unique(np.minimum(idx, n - 1))
        self.block = nb
        self.shapes = np.array([shape_of(float(self.f_free[j]), float(v[j])) for j in idx])
        self.means = self.shapes.mean(axis=1)
        self.idx = idx
        # the swing's envelope: the onset after each release of the tongue, the breath's gate
        env = np.zeros(n)
        g = np.clip((np.asarray(mouth, float) / np.asarray(threshold, float) - 1.0) / 0.2, 0, 1)
        free = self.tongue < 0.5
        t_on = None
        on_s = np.array([onset_s(float(x)) for x in np.asarray(v, float)[idx]])
        on_full = np.interp(np.arange(n), idx, on_s)
        for i in range(n):
            if free[i] and (i == 0 or not free[i - 1]):
                t_on = i
            if not free[i]:
                t_on = None
            if t_on is not None:
                u = (i - t_on) / (on_full[i] * FS_SIM)
                env[i] = 1.0 if u >= 1 else 0.5 - 0.5 * math.cos(math.pi * u)
        self.env = env * g
        self.phi = 0.0
        self.dc = 0.0
        self.ms = 0.0
        self.ef = 0.0
        self.a_dc = 1 - math.exp(-2 * math.pi * 0.25 * float(np.median(self.f_free)) / FS_SIM)
        self.a_ms = 1 - math.exp(-1 / (AMP_TAU_S * FS_SIM))
        self.log_f = np.zeros(n)

    def step(self, i: int, s: float, se: float, p: float) -> float:
        ff = self.f_free[i]
        self.dc += self.a_dc * (p - self.dc)
        pac = p - self.dc
        self.ms += self.a_ms * (pac * pac - self.ms)
        amp = math.sqrt(2 * self.ms)
        e = -pac / max(amp, 1e-3) * math.cos(2 * math.pi * self.phi)
        a_e = 1 - math.exp(-2 * math.pi * DET_LP * ff / FS_SIM)
        self.ef += a_e * (e - self.ef)
        lock = min(amp / LOCK_REF_PA, 1.0)
        f = ff + self.k * self.f_lock[i] * lock * self.ef
        self.log_f[i] = f
        self.phi = (self.phi + f / FS_SIM) % 1.0
        # the shape at this block, interpolated to the next
        b = min(i // self.block, len(self.idx) - 2)
        w = (i - self.idx[b]) / max(self.idx[b + 1] - self.idx[b], 1)
        x = self.phi * NPTS
        j = int(x)
        fr = x - j
        j1 = (j + 1) % NPTS
        v0 = (1 - fr) * self.shapes[b, j] + fr * self.shapes[b, j1]
        v1 = (1 - fr) * self.shapes[b + 1, j] + fr * self.shapes[b + 1, j1]
        val = (1 - w) * v0 + w * v1
        mean = (1 - w) * self.means[b] + w * self.means[b + 1]
        val = mean + self.env[i] * (val - mean)
        return max(val, 0.0) * max(1.0 - self.tongue[i], 0.0)


# Under the threshold the reed has no swing; players blow pp at ~1.1-1.35 x the threshold
# (Pamies-Vila, Hofmann & Chatziioannou 2018, clarinet; no oboe figure): the threshold is the
# note's pp breath / 1.25 (provisional: the clarinet's figure carried to the oboe).
PP_OVER_THRESHOLD = 1.25


def reed_inputs(geo, events, n: int, v_curve=None):
    """Per sample from the key events: the fingered note's frequency (the last key pressed and
    still down; after a release the note it left, so the oscillator runs on), gliding in log
    frequency over the embouchure's move (``double_reed.EMBOUCHURE_S``) on each change; the
    dynamic v (``v_curve`` an array, or each key's velocity held); the breath's threshold."""
    from tutti.woodwind import double_reed as dr

    down: dict = {}
    cur_m = events[0].midi
    cur_v = events[0].vel
    marks = []  # (sample, midi, vel)
    for e in sorted(events, key=lambda e: e.t_s):
        i = int(round(e.t_s * FS_SIM))
        if e.on:
            down[e.midi] = (i, e.vel)
            cur_m, cur_v = e.midi, down[e.midi][1]
        else:
            down.pop(e.midi, None)
            if down:
                cur_m = max(down, key=lambda k: down[k][0])
                cur_v = down[cur_m][1]
        marks.append((i, cur_m, cur_v))
    midi = np.full(n, float(marks[0][1]))
    vel = np.full(n, float(marks[0][2]))
    for (i, m, vv), nxt in zip(marks, [*marks[1:], (n, None, None)], strict=True):
        midi[i : nxt[0]] = m
        vel[i : nxt[0]] = vv
    lf = np.log2(440.0) + (midi - 69) / 12
    k = max(int(round(dr.EMBOUCHURE_S * FS_SIM)), 1)
    lf = np.convolve(np.r_[np.full(k - 1, lf[0]), lf], np.ones(k) / k, "valid")  # a linear glide
    f_free = 2**lf
    v = vel if v_curve is None else np.asarray(v_curve, float)
    mi = np.round(midi).astype(int)
    thr_of = {m: geo.breath_at(int(m), 0.0) / PP_OVER_THRESHOLD for m in np.unique(mi)}
    thr = np.array([thr_of[m] for m in mi])
    return f_free, v, thr, mi


# --- B2: the reed's behaviour from the per-note inverted openings ("own", heard usable) ----------

# Cells whose own puppet failed the describer (inversion.json op L3): replaced by the fill below.
# Warbles stay (heard usable by the user, 2026-12-06).
OWN_DROP = ("D4_mf", "G#4_mf", "F5_mf", "F#5_mf", "F#5_ff", "G5_mf")
ONSET_S = 0.03  # the swing's growth after the tongue (design: player_flow's 30 ms ramp, B1)


def own_table() -> dict:
    """{midi: {dyn: one period (NPTS, m^2)}} from inversion.json's op shapes (each x its own S0),
    every note Bb3-D6 at pp / mf / ff. A dropped or missing cell: blended in v from the same
    note's cells on both sides; else the nearest notes' cells at that dynamic (ties averaged),
    as a share of S0, x this note's S0 (provisional: the neighbours' behaviour carried over)."""
    inv = json.loads((OUT / "inversion.json").read_text("utf-8"))
    rel, s0 = {}, {}
    for r in inv.values():
        if r.get("missing") or "op" not in r:
            continue
        key = f"{r['note']}_{r['dyn']}"
        s0[r["midi"]] = s0.get(r["midi"], {}) | {r["dyn"]: r["s0_mm2"] * 1e-6}
        if key in OWN_DROP:
            continue
        sh = np.asarray(r["op"]["shape_s0"], float)
        xs = np.arange(sh.size) * (NPTS // sh.size)
        rel.setdefault(r["midi"], {})[r["dyn"]] = np.interp(np.arange(NPTS), xs, sh, period=NPTS)
    table = {}
    for m in SPEC_MIDI:
        row = {}
        for d in DYNS:
            s0m = s0.get(m, {}).get(d) or np.median(list(s0.get(m, {}).values()))
            if d in rel.get(m, {}):
                row[d] = rel[m][d] * s0m
                continue
            lo = [e for e in DYNS if DYN_V[e] < DYN_V[d] and e in rel.get(m, {})]
            hi = [e for e in DYNS if DYN_V[e] > DYN_V[d] and e in rel.get(m, {})]
            if lo and hi:
                a, b = lo[-1], hi[0]
                w = (DYN_V[d] - DYN_V[a]) / (DYN_V[b] - DYN_V[a])
                row[d] = ((1 - w) * rel[m][a] + w * rel[m][b]) * s0m
                continue
            near = sorted((abs(k - m), k) for k in rel if d in rel[k])
            best = [k for dist, k in near if dist == near[0][0]]
            row[d] = np.mean([rel[k][d] for k in best], axis=0) * s0m
        table[m] = row
    return table


def own_shape_of(table: dict):
    """-> shape_of(f0, v): the nearest note's period, piecewise linear in v over pp / mf / ff."""
    vs = np.array([DYN_V[d] for d in DYNS])

    def shape_of(f0: float, v: float) -> np.ndarray:
        m = int(round(69 + 12 * math.log2(f0 / 440.0)))
        m = min(max(m, SPEC_MIDI[0]), SPEC_MIDI[-1])
        v = min(max(v, 0.0), 1.0)
        k = int(np.clip(np.searchsorted(vs, v) - 1, 0, len(vs) - 2))
        w = (v - vs[k]) / (vs[k + 1] - vs[k])
        return (1 - w) * table[m][DYNS[k]] + w * table[m][DYNS[k + 1]]

    return shape_of


def behaviour_run(ctl, events, v_curve, k_lock: float = K_LOCK, detune_c: float = 0.0,
                  table=None):  # fmt: skip
    """The hooked reference with the behavioural reed on ``ctl`` (the designed oboe's geometry
    constants set, as ``held_run``). -> (out, the reed)."""
    import oboe_reed_edge as ore

    from tutti.woodwind import double_reed as dr
    from tutti.woodwind import oboe_design as od

    geo = od.main_oboe()
    n = ctl.mouth_pa.size
    f_free, v, thr, _mi = reed_inputs(geo, events, n, v_curve)
    reed = BehaviouralReed(f_free * 2 ** (detune_c / 1200), v, ctl.tongue, ctl.mouth_pa, thr,
                           own_shape_of(table or own_table()), lambda _v: ONSET_S,
                           k_lock, f_lock=f_free)  # fmt: skip
    keep = dr.SMOOTH_S, dr.HOLE_VISCOUS
    if geo.smooth_s is not None:
        dr.SMOOTH_S = geo.smooth_s
    if geo.hole_viscous is not None:
        dr.HOLE_VISCOUS = geo.hole_viscous
    try:
        out = ore.edge_simulate(geo.bore(), ctl, geo.reed(), {"GOD_PUPPET": reed})
    finally:
        dr.SMOOTH_S, dr.HOLE_VISCOUS = keep
    return out, reed


def _lock_job(args) -> dict:
    note, dyn, k_lock, detune_c = args
    import os

    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    import oboe_reed_edge as ore

    from tutti.woodwind import air
    from tutti.woodwind import oboe as ob
    from tutti.woodwind import oboe_design as od

    m = ob.midi_of(note)
    vel = VELS[dyn]
    ctl = ore.held(od.main_oboe(), m, 1, vel, HELD_S)
    ev = [air.Event(0.05, m, True, vel), air.Event(HELD_S - 0.1, m, False)]
    out, reed = behaviour_run(ctl, ev, None, k_lock, detune_c)
    meas = measure_model(out["radiated"], m)
    i0, i1 = int(0.86 * FS_SIM), int(1.94 * FS_SIM)
    f_osc = float(np.median(reed.log_f[i0:i1]))
    row = {"note": note, "dyn": dyn, "k": k_lock, "detune_c": detune_c, "meas": meas,
           "osc_cents": _r(1200 * math.log2(f_osc / hz(m)), 1)}  # fmt: skip
    if meas.get("speaks"):
        row["score"] = score_note(meas, note, dyn)
    return row


def lock(a) -> None:
    """B2's check: is the pitch the tube's? Held notes under the behavioural reed, the lock's
    strength K and the free frequency's detuning varied."""
    from multiprocessing import get_context

    jobs = [(n, "mf", k, d) for n in a.notes for k in a.ks for d in a.detunes]
    with get_context("spawn").Pool(a.workers) as pool:
        rows = list(pool.imap_unordered(_lock_job, jobs))
    rows.sort(key=lambda r: (hz_of(r["note"]), r["k"], r["detune_c"]))
    for r in rows:
        mm = r["meas"]
        sc = r.get("score", {})
        if mm.get("speaks"):
            print(
                f"{r['note']:4s} K {r['k']:.2f} detune {r['detune_c']:+4.0f} c | played "
                f"{mm['cents']:+5.0f} c osc {r['osc_cents']:+6.1f} c top {mm['top_db']} "
                f"form {mm['formant_hz']:.0f} {mm['words']} pass {sc.get('pass')}/{sc.get('of')}"
            )
        else:
            print(f"{r['note']:4s} K {r['k']:.2f} detune {r['detune_c']:+4.0f} c | silent")
    (OUT / "lock.json").write_text(json.dumps(rows, indent=1), encoding="utf-8", newline=NL)


def hz_of(note: str) -> float:
    from tutti.woodwind import oboe as ob

    return hz(ob.midi_of(note))


# --- B3 (cut short by the user, 2026-12-06): the three K. 314 passages ---------------------------


def v_curve_of(shaped, n: int) -> np.ndarray:
    """Per sample, the player's dynamic (``dynamics.Shaped``): each note's curve while it sounds,
    held between notes."""
    t = np.arange(n) / FS_SIM
    v = np.full(n, np.nan)
    for s in shaped:
        i0, i1 = int(round(s.t0_s * FS_SIM)), min(int(round(s.t1_s * FS_SIM)), n)
        if i1 > i0:
            v[i0:i1] = np.interp(t[i0:i1], s.knots_t, s.knots_v)
    ok = np.flatnonzero(np.isfinite(v))
    return np.interp(np.arange(n), ok, v[ok])


def _k314_job(args):
    passage, seed, which = args
    import os

    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    import oboe_mozart_k314 as k314

    from tutti.woodwind import oboe_design as od
    from tutti.woodwind import vibrato

    geo = od.main_oboe()
    inst = k314._geometry()
    played = k314.perform(False, passage)
    ev = k314.events(played)
    seconds = max(e.t_s for e in ev) + 0.6
    ctl = inst.perform(ev, seconds, seed=seed, ideal=False)
    ctl = k314.with_dynamics(ctl, played, passage, "lips", geo)
    spans = [(p.t_s, p.t_s + p.dur_s) for p in played]
    ctl = vibrato.apply(ctl, spans, vibrato.Vibrato(), seed)
    if which == "today":
        y = inst.simulate(ctl)["radiated"]
    else:
        v = v_curve_of(k314.shapes(played, passage), ctl.mouth_pa.size)
        y = behaviour_run(ctl, ev, v)[0]["radiated"]
    return passage, which, y, [(p.t_s, p.dur_s, p.midi) for p in played]


def k314_notes(y: np.ndarray, notes) -> dict:
    """Per played note over 80 ms: in tune (the median pitch of its middle half within IN_TUNE_C
    of the written, ``oboe_closing``'s pitch track) and its level (dB); -> counts and levels."""

    def f0_track(seg, fs, f_note):
        """The played pitch: the candidate (an octave below to a twelfth above the written, 5 c
        steps) whose first six harmonics have the highest mean log power (zero-padded FFT)."""
        x = (seg - seg.mean()) * np.hanning(seg.size)
        nfft = 1 << 18
        pw = np.abs(np.fft.rfft(x, nfft)) ** 2 + 1e-30
        cands = f_note * 2 ** (np.arange(-1250, 1955, 5) / 1200)
        k = np.arange(1, 7)
        bins = np.round(cands[:, None] * k[None, :] * nfft / fs).astype(int)
        ok_ = bins < pw.size
        sc = np.where(ok_, np.log(pw[np.minimum(bins, pw.size - 1)]), np.nan)
        return float(cands[int(np.nanargmax(np.nanmean(sc, axis=1)))])

    ok, bad, lev = 0, [], []
    for t0, dur, m in notes:
        if dur < 0.08:
            continue
        a, b = int((t0 + 0.25 * dur) * FS_SIM), int((t0 + 0.75 * dur) * FS_SIM)
        seg = y[a:b]
        lev.append(_r(20 * math.log10(float(np.sqrt(np.mean(seg**2))) + 1e-30), 1))
        f = f0_track(seg, FS_SIM, hz(m))
        c = 1200 * math.log2(f / hz(m)) if f and f > 0 else None
        if c is not None and abs(c) <= IN_TUNE_C:
            ok += 1
        else:
            bad.append((round(t0, 2), name_of(m), None if c is None else round(c)))
    return {"in_tune": ok, "of": ok + len(bad), "off": bad, "levels_db": lev}


def k314(a) -> None:
    """The three K. 314 passages, the behavioural reed beside today's oboe (same player, seed
    1), into listen/B3 at -20 LUFS (dry)."""
    from multiprocessing import get_context

    from clarinet_depth import write_wav

    d = OUT / "listen" / "B3"
    d.mkdir(parents=True, exist_ok=True)
    jobs = [(p, 1, w) for p in a.passages for w in a.which]
    res = {}
    with get_context("spawn").Pool(min(a.workers, len(jobs))) as pool:
        for passage, which, y, notes in pool.imap_unordered(_k314_job, jobs):
            tag = "a_today" if which == "today" else "b_behavioural"
            write_wav(d / f"k314_b{passage}_{tag}.wav", y)
            res[f"{passage}_{which}"] = k314_notes(y, notes)
            r = res[f"{passage}_{which}"]
            print(f"{passage} {which}: in tune {r['in_tune']}/{r['of']} off {r['off']}", flush=True)
    path = OUT / "k314.json"
    old = json.loads(path.read_text("utf-8")) if path.exists() else {}
    path.write_text(json.dumps(old | res, indent=1), encoding="utf-8", newline=NL)


# --- B4: what the real reed does, as a response (opening per drop, harmonic by harmonic) ---------

RESP_BANDS_HZ = (200, 400, 700, 1000, 1300, 1700, 2200, 3000, 4500)
RESP_NOTES = ("A#3", "C4", "D4", "E4", "F#4", "G4", "A4", "C5", "D5", "E5", "G5", "A5", "C6", "D6")


def apparent_response(s_mm2: np.ndarray, dp_kpa: np.ndarray, f0: float) -> dict:
    """One period of the opening the air sees and of the drop (mouth - staple), on the same
    phase: per harmonic under 6 kHz, H_k = S_k / dp_k (mm^2/kPa) and S_k re S_1 (dB)."""
    s_f = np.fft.rfft(s_mm2) / s_mm2.size
    p_f = np.fft.rfft(dp_kpa) / dp_kpa.size
    k = np.arange(1, 25)
    k = k[k * f0 < 6000]
    return {"f": k * f0, "H": s_f[k] / p_f[k], "S_rel_db": 20 * np.log10(np.abs(s_f[k] / s_f[1]))}


def band_table(rows: list[dict]) -> list[dict]:
    """The responses pooled in bands of absolute frequency: |H| median and IQR (dB), the mean
    phase (deg), the opening's harmonics re its first (median dB)."""
    out = []
    for lo, hi in zip(RESP_BANDS_HZ[:-1], RESP_BANDS_HZ[1:], strict=True):
        h, ph, sr = [], [], []
        for r in rows:
            m = (r["f"] >= lo) & (r["f"] < hi)
            h += list(20 * np.log10(np.abs(r["H"][m])))
            ph += list(np.angle(r["H"][m]))
            sr += list(r["S_rel_db"][m])
        if h:
            q1, q3 = np.percentile(h, [25, 75])
            mean_ph = float(np.degrees(np.angle(np.mean(np.exp(1j * np.array(ph))))))
            out.append({"band_hz": [lo, hi], "n": len(h), "H_db": _r(float(np.median(h)), 1),
                        "H_iqr_db": _r(float(q3 - q1), 1), "phase_deg": _r(mean_ph, 0),
                        "S_rel_db": _r(float(np.median(sr)), 1)})  # fmt: skip
    return out


def _today_resp_job(note: str) -> dict:
    import os

    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    import oboe_god as god

    from tutti.woodwind import oboe as ob

    m = ob.midi_of(note)
    out, ctl = held_run(note, VELS["mf"])
    ph = clock_phase_q(out["mouthpiece"], hz(m))
    s = god.fold_clock(np.asarray(out["reed"], float), ph) * 1e6
    p = god.fold_clock(out["mouthpiece"], ph) / 1e3
    i0, i1 = int(0.6 * FS_SIM), int(1.6 * FS_SIM)
    mouth = float(np.median(ctl.mouth_pa[i0:i1])) / 1e3
    s0 = float(np.median(ctl.p_m_pa[i0:i1] / ctl.k_s_pa_m2[i0:i1])) * 1e6
    return {"note": note, "midi": m, "f0": hz(m), "s": s, "dp": mouth - p, "s0": s0}


def response(a) -> None:
    """B4: the real reed's apparent response from the inversion (every cell, op gain) beside
    today's reed's (held mf, folded the same way). -> response.json, reed_response.png."""
    from multiprocessing import get_context

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    inv = json.loads((OUT / "inversion.json").read_text("utf-8"))
    real = []
    for r in inv.values():
        if "op" not in r:
            continue
        s = np.asarray(r["op"]["shape_s0"]) * r["s0_mm2"]
        dp = r["mouth_kpa"] - np.asarray(r["op"]["p_staple_kpa"])
        real.append(apparent_response(s, dp, r["f0_hz"]) | {"midi": r["midi"], "dyn": r["dyn"]})
    with get_context("spawn").Pool(a.workers) as pool:
        tod = pool.map(_today_resp_job, RESP_NOTES)
    today = [apparent_response(t["s"], t["dp"], t["f0"]) | {"midi": t["midi"], "dyn": "mf"}
             for t in tod]  # fmt: skip
    res = {
        "real_all": band_table(real),
        "real_mf": band_table([r for r in real if r["dyn"] == "mf"]),
        "today_mf": band_table(today),
        "operating": {t["note"]: {"mean_s0": _r(float(t["s"].mean() / t["s0"]), 3),
                                  "peak_s0": _r(float(t["s"].max() / t["s0"]), 3),
                                  "shut": _r(float(np.mean(t["s"] < SHUT * t["s0"])), 3)}
                      for t in tod},
    }  # fmt: skip
    for k in ("real_all", "real_mf", "today_mf"):
        print(k)
        for b in res[k]:
            print(
                f"  {b['band_hz'][0]:4d}-{b['band_hz'][1]:<5d} n {b['n']:3d}  |H| {b['H_db']:6.1f} "
                f"(IQR {b['H_iqr_db']:4.1f})  phase {b['phase_deg']:5.0f}  "
                f"S re S1 {b['S_rel_db']:6.1f}"
            )
    (OUT / "response.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline=NL)
    fig, ax = plt.subplots(3, 2, figsize=(12, 10), sharex=True)
    cm = plt.get_cmap("viridis")
    for j, (rows, lab) in enumerate(((real, "the real reed (inverted, all cells)"),
                                     (today, "today's reed (held mf)"))):  # fmt: skip
        for r in rows:
            c = cm((r["midi"] - 58) / 28)
            ax[0, j].semilogx(r["f"], 20 * np.log10(np.abs(r["H"])), ".-", color=c, lw=0.5, ms=3)
            ax[1, j].semilogx(r["f"], np.degrees(np.angle(r["H"])), ".", color=c, ms=3)
            ax[2, j].semilogx(r["f"], r["S_rel_db"], ".-", color=c, lw=0.5, ms=3)
        ax[0, j].set_title(f"{lab}: |S_k / dp_k| (dB re 1 mm^2/kPa)")
        ax[1, j].set_title("phase (deg; 180: the opening shuts as the drop rises)")
        ax[2, j].set_title("the opening's harmonics re its first (dB)")
        ax[2, j].set_xlabel("Hz (colour: Bb3 dark -> D6 yellow)")
        ax[0, j].set_ylim(-60, 10)
        ax[2, j].set_ylim(-50, 10)
        for x in ax[:, j]:
            x.grid(True, which="both", alpha=0.3)
            x.axvspan(1100, 1600, color="r", alpha=0.08)
    fig.tight_layout()
    fig.savefig(OUT / "reed_response.png", dpi=110)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split(NL)[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("spec")
    p.add_argument("--workers", type=int, default=12)
    p = sub.add_parser("baseline")
    p.add_argument("--notes", nargs="*", default=None)
    p.add_argument("--workers", type=int, default=14)
    p = sub.add_parser("why")
    p.add_argument("--workers", type=int, default=14)
    p = sub.add_parser("invert")
    p.add_argument("--notes", nargs="*", default=None)
    p.add_argument("--dyns", nargs="*", default=None)
    p.add_argument("--workers", type=int, default=14)
    p = sub.add_parser("rules")
    p.add_argument("--which", default="op", choices=("op", "star"))
    p = sub.add_parser("pfit")
    p.add_argument("--which", default="op", choices=("op", "star"))
    p.add_argument("--max-misfit", type=float, default=0.35)
    p = sub.add_parser("decide")
    p.add_argument("--workers", type=int, default=14)
    p.add_argument("--variant", default="envelope", choices=("envelope", "pulse"))
    p = sub.add_parser("listen_b1")
    p.add_argument("--workers", type=int, default=14)
    p = sub.add_parser("lock")
    p.add_argument("--notes", nargs="*", default=["E4", "C5", "A5"])
    p.add_argument("--ks", nargs="*", type=float, default=[0.04, 0.08, 0.16])
    p.add_argument("--detunes", nargs="*", type=float, default=[-25.0, 0.0, 25.0])
    p.add_argument("--workers", type=int, default=14)
    p = sub.add_parser("response")
    p.add_argument("--workers", type=int, default=14)
    p = sub.add_parser("k314")
    p.add_argument("--passages", nargs="*", default=["39-47", "32-47", "82-90"])
    p.add_argument("--which", nargs="*", default=["behavioural", "today"])
    p.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    {
        "spec": spec,
        "baseline": baseline,
        "why": why,
        "invert": invert,
        "rules": rules,
        "pfit": pfit,
        "decide": decide,
        "listen_b1": listen_b1,
        "lock": lock,
        "k314": k314,
        "response": response,
    }[a.cmd](a)


if __name__ == "__main__":
    main()
