"""The trumpet's legato: note changes without the hole (docs/brass/TRUMPET_LEGATO_PLAN.md, L0-L6).

Invented two-note lines, each isolating a kind of join (concert pitches): ``valve`` F4 <-> G4
(open <-> 1+2), ``valve1`` Bb4 <-> A4 (open <-> 2, one finger), ``valve3`` C4 <-> D4 (1+3 <-> 1+2,
three fingers), ``partial`` F4 <-> Bb4 (the lips alone), ``cross`` G4 <-> Bb4 (1+2 <-> open and a
partial). Four notes 0.45 s apart, tongued or slurred, on the trumpet as it plays (the wide door
lip, the steepening, the bell). Per join, on the sound at the listening point:

- ``hole_ms``: how long the level sits 12 dB or more under the quieter of the two held notes (a
  3 ms level every 1 ms, within 100 ms of the change): the silence the ear hears between notes;
  ``hole6_ms`` / ``hole20_ms`` the same at 6 and 20 dB;
- ``dip_db``: the level's lowest point re that held level;
- ``inharmonic_db``: the energy above 500 Hz between both notes' harmonics, its peak over the join
  re the held note after it (scripts/brass/trumpet_diag/join_noise.py; meaningless on ``valve3``,
  whose two notes' harmonics cover the band);
- ``burst_db``: the 8-16 kHz band's peak over that band's own level in the held note;
- ``landed``: the new note on its pitch (10 ms frames within 50 c) over its middle.

    uv run python scripts/brass/trumpet_legato.py refs            # URMP's and PHENICX's joins
    uv run python scripts/brass/trumpet_legato.py run [VARIANT ...] [--seeds 1 2] [--listen]
    uv run python scripts/brass/trumpet_legato.py table [VARIANT ...]
    uv run python scripts/brass/trumpet_legato.py phrase VARIANT ... [--dyns mf]   # for the ear

-> reports/brass/trumpet/legato/<variant>.json, refs.json, phrase.json, listen/*.wav (-20 LUFS)
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np
from scipy import signal

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tutti.brass import brass  # noqa: E402
from tutti.brass import trumpet_lab as lab  # noqa: E402
from tutti.brass import trumpet_player as tp  # noqa: E402
from tutti.brass import trumpet_tension as tension  # noqa: E402
from tutti.core import common  # noqa: E402
from tutti.performance import align  # noqa: E402
from tutti.performance import articulation as art  # noqa: E402
from tutti.woodwind import study  # noqa: E402


def _load(name: str, path: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / "brass" / path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


jn = _load("jn", "trumpet_diag/join_noise.py")
OUT = ROOT / "reports" / "brass" / "trumpet" / "legato"
FS = 48_000
PAIRS = {
    "valve": (65, 67),
    "valve1": (70, 69),
    "valve3": (60, 62),
    "partial": (65, 70),
    "cross": (67, 70),
}
DYNS = ("p", "mf")
ARTS = ("tongued", "slurred")
SPACING_S = 0.45

# Pistons that move at once (the plan's L2, the control): no stagger, no jitter, 0.3 ms strokes.
IDEAL = {"valve_press_s": 3e-4, "valve_release_s": 3e-4, "valve_bias_s": 0.0,
         "valve_jitter_s": 0.0, "valve_speed_spread": 0.0}  # fmt: skip


def fingers(press_ms: float, release_ms: float, bias_ms: float, jitter_ms: float = 1.0) -> dict:
    return {"valve_press_s": press_ms * 1e-3, "valve_release_s": release_ms * 1e-3,
            "valve_bias_s": bias_ms * 1e-3, "valve_jitter_s": jitter_ms * 1e-3}  # fmt: skip


# The bench's base: the lyrical habits as they were before `legato40` was adopted
# (2026-12-13), so every variant's result reproduces.
OLD = {"legato_ease": None, "slur_ease": 0.3, "slur_valve_mid_s": None, "valve_press_s": 0.012,
       "valve_release_s": 0.018, "valve_bias_s": 0.010, "valve_jitter_s": 0.003}  # fmt: skip

# The candidates: overrides of that base. A key starting with "_" is the bench's own
# ("_leak": the pistons' clearance as a share of the port's area, L5; "_arts": the lines played).
VARIANTS: dict[str, dict] = {
    "today": {},
    # L1: a legato tongue (the tongue dips the breath, the lips buzz on), depth x stop
    **{
        f"da{int(d * 10)}_s{int(s * 1e3)}": {"tongue_depth": d, "stop_s": s, "_arts": ("tongued",)}
        for d in (0.3, 0.5, 0.7)
        for s in (0.010, 0.020, 0.030)
    },  # fmt: skip
    # L2: the control, ideal pistons (slurred: under the blown note; tongued: inside the stop)
    "ideal": dict(IDEAL),
    "ideal_lips": {
        **IDEAL,
        "slur_s": 0.003,
        "slur_settle_s": 0.003,
        "slur_overshoot_cents": 0.0,
        "_arts": ("slurred",),
    },  # fmt: skip
    # L3: fast, synchronised fingers (press / release / stagger, ms)
    **{
        f"f{p}_{r}_b{b}": {**fingers(p, r, b), "_arts": ("slurred",)}
        for p, r, b in (
            (3, 5, 0),
            (5, 8, 0),
            (5, 8, 3),
            (8, 12, 0),
            (8, 12, 3),
            (8, 12, 6),
            (12, 18, 0),
            (12, 18, 3),
            (20, 30, 0),
            (30, 45, 0),
        )
    },  # fmt: skip
    # the breath through a slur: not eased, eased by half (today 0.3)
    "ease0": {"slur_ease": 0.0, "_arts": ("slurred",)},
    "ease50": {"slur_ease": 0.5, "_arts": ("slurred",)},
    # L5: the piston's clearance (neither path closes under this share of the port's area)
    **{f"leak{int(s * 100)}": {"_leak": s, "_arts": ("slurred",)} for s in (0.02, 0.05, 0.10)},
    # the linear bore (how much of the join's noise is the steepening's)
    "nl0": {"_nl": 0.0, "_arts": ("slurred",)},
    # slow fingers (20 / 30 ms) in a slur: the breath not eased, some stagger, the timing (L4)
    "slow_e0": {**fingers(20, 30, 0), "slur_ease": 0.0, "_arts": ("slurred",)},
    "f20_30_b3": {**fingers(20, 30, 3), "_arts": ("slurred",)},
    "f20_30_b6": {**fingers(20, 30, 6), "_arts": ("slurred",)},
    "f16_24_b0": {**fingers(16, 24, 0), "_arts": ("slurred",)},
    **{
        f"slow_mid{m}": {**fingers(20, 30, 0), "slur_valve_mid_s": m * 1e-3, "_arts": ("slurred",)}
        for m in (0, 20, 30)
    },
    "slow_lip10": {**fingers(20, 30, 0), "slur_lip_start_s": 0.010, "_arts": ("slurred",)},
    # slow fingers under a legato tongue: as today (they start 40 ms before the onset), or
    # their mid-stroke 10 ms before the tongue opens (inside its dip) or as it opens
    **{
        f"slow_da{int(d * 10)}_s{int(s * 1e3)}{tag}": {
            **fingers(20, 30, 0),
            "tongue_depth": d,
            "stop_s": s,
            "legato_valve_mid_s": mid,
            "_arts": ("tongued",),
        }
        for d, s in ((0.5, 0.010), (0.7, 0.010), (0.7, 0.020), (0.5, 0.020))
        for tag, mid in (("", None), ("_in", -0.010), ("_at", 0.0))
    },  # fmt: skip
    # the legato tongue's own edges (the lip change alone is as noisy under it as a valve
    # change): how fast it closes and releases (today 4 / 12 ms), its stop, its depth
    **{
        f"lt_c{c}_r{r}_s{s}_d{int(d * 100)}": {
            **fingers(20, 30, 0),
            "tongue_depth": d,
            "stop_s": s * 1e-3,
            "legato_valve_mid_s": 0.0,
            "tongue_close_s": c * 1e-3,
            "tongue_release_s": r * 1e-3,
            "_arts": ("tongued",),
        }
        for c, r, s, d in (
            (10, 12, 10, 0.7),
            (20, 12, 10, 0.7),
            (4, 20, 10, 0.7),
            (4, 30, 10, 0.7),
            (10, 20, 10, 0.7),
            (20, 30, 10, 0.7),
            (10, 20, 0, 0.7),
            (20, 30, 0, 0.7),
            (10, 20, 0, 0.85),
            (20, 30, 0, 0.85),
            (15, 25, 5, 0.8),
        )
    },  # fmt: skip
    # the legato tongue as a slur with a dip: the pistons' mid-stroke as the lips are halfway
    # (mid ms after the tongue opens; the lips retune over 40 ms from there), the tongue's lead
    **{
        f"lg_m{m}_l{ld}": {
            **fingers(20, 30, 0),
            "tongue_depth": 0.7,
            "stop_s": 0.0,
            "tongue_close_s": 0.010,
            "tongue_release_s": 0.020,
            "legato_valve_mid_s": m * 1e-3,
            "legato_lead_s": ld * 1e-3,
            "_arts": ("tongued",),
        }
        for m, ld in ((20, 20), (30, 20), (10, 0), (20, 0), (30, 0))
    },  # fmt: skip
    # the "da" as a slur with a deeper dip of the breath (slow fingers, mid-stroke at +20 ms)
    **{
        f"se{int(e * 100)}": {
            **fingers(20, 30, 0),
            "slur_valve_mid_s": 0.020,
            "slur_ease": e,
            "_arts": ("slurred",),
        }
        for e in (0.15, 0.5, 0.6, 0.7, 0.8)
    },  # fmt: skip
    # the candidates for lyrical lines: 20 / 30 ms fingers up to 3 ms apart, their mid-stroke as
    # the lips are halfway, a shallower slur, every tongued note inside a line soft-tongued
    # (the breath dipped by 0.4: URMP's legato tongue; 0.6: the Philharmonia tenuto; 0.8: his
    # tongued slur)
    **{
        f"legato{int(e * 100)}": {
            **fingers(20, 30, 3),
            "slur_valve_mid_s": 0.020,
            "slur_ease": 0.15,
            "legato_ease": e,
        }
        for e in (0.4, 0.6, 0.8)
    },  # fmt: skip
    "lg_m20_l0_fast": {
        **fingers(20, 30, 0),
        "tongue_depth": 0.7,
        "stop_s": 0.010,
        "legato_valve_mid_s": 0.020,
        "legato_lead_s": 0.0,
        "_arts": ("tongued",),
    },  # fmt: skip
}


def line(pair: str, slurred: bool, dyn: str) -> list[tp.LineNote]:
    a, b = PAIRS[pair]
    v = lab.DYNAMICS[dyn]
    return [tp.LineNote(m, 0.3 + k * SPACING_S, SPACING_S if k < 3 else 0.8, slurred and k > 0, v)
            for k, m in enumerate((a, b, a, b))]  # fmt: skip


def level(x: np.ndarray, fs: float, win_s: float = 0.003, hop_s: float = 0.001):
    """The level (dB) in ``win_s`` windows every ``hop_s``."""
    w, hop = int(win_s * fs), int(hop_s * fs)
    p = np.convolve(np.asarray(x, float) ** 2, np.ones(w) / w, "same")[::hop]
    return np.arange(p.size) * hop / fs, 10 * np.log10(np.maximum(p, 1e-24))


def joins_of(x: np.ndarray, fs: float, notes: list[tuple[float, int, float]], which=None):
    """Per join k-1 -> k (``which``: the note indices k; default every note after the first)."""
    t, lv = level(x, fs)
    trk = align.pitch_track(x, fs, fmin=140.0, fmax=1500.0, hop_s=0.01)

    def held(k: int) -> float:
        on, _m, d = notes[k]
        sel = (t >= on + 0.3 * d) & (t <= on + 0.8 * d)
        return float(np.median(lv[sel])) if sel.any() else float("nan")

    # the 8-16 kHz band's own level (5 ms), for the flash: its peak over the join re the
    # brighter of the two held notes (burst_db is re the new note alone, so a step down from a
    # brighter note reads as a burst of the old note's own brightness)
    sos = signal.butter(4, (8000.0, min(16000.0, 0.45 * fs)), "bandpass", fs=fs, output="sos")
    tb, lb = level(signal.sosfilt(sos, x), fs, win_s=0.005)

    def held_band(k: int) -> float:
        on, _m, d = notes[k]
        sel = (tb >= on + 0.3 * d) & (tb <= on + 0.8 * d)
        return float(np.median(lb[sel])) if sel.any() else float("nan")

    ks = list(range(1, len(notes))) if which is None else list(which)
    jm = jn.join_measures(x, fs, [(notes[k][0], jn.hz(notes[k - 1][1]), jn.hz(notes[k][1]))
                                  for k in ks])  # fmt: skip
    rows = []
    for k, j in zip(ks, jm, strict=True):
        on, m, d = notes[k]
        ref = min(held(k - 1), held(k))
        win = (t >= on - 0.1) & (t <= on + 0.1)
        seg = lv[win] - ref
        sel = (trk.t_s >= on + 0.3 * d) & (trk.t_s <= on + 0.8 * d)
        pm = trk.midi[sel]
        rows.append({
            "from": int(notes[k - 1][1]), "to": int(m),
            "hole_ms": float(np.sum(seg <= -12.0)),
            "hole6_ms": float(np.sum(seg <= -6.0)),
            "hole20_ms": float(np.sum(seg <= -20.0)),
            "dip_db": float(seg.min()),
            "inharmonic_db": j["inharmonic"]["peak_db"],
            "burst_db": j["band_8_16k"]["excess_db"],
            "flash_db": float(lb[(tb >= on - 0.06) & (tb <= on + 0.08)].max()
                              - max(held_band(k - 1), held_band(k))),
            "landed": float(np.mean(np.abs(pm - m) < 0.5)) if pm.size else 0.0,
        })  # fmt: skip
    return rows


KEYS = ("hole_ms", "hole6_ms", "hole20_ms", "dip_db", "inharmonic_db", "burst_db",
        "flash_db", "landed")  # fmt: skip


def median_of(rows: list[dict]) -> dict:
    return {k: round(float(np.median([r[k] for r in rows])), 2) for k in KEYS} if rows else {}


def leaky_ports(share: float):
    """``brass.port_areas`` with a clearance around the piston: neither path closes under
    ``share`` of the port's area (the plan's L5; a study's patch, set in every worker)."""
    base = brass.overlap_area

    def port_areas(travel, r_m):
        s = np.asarray(travel) * brass.VALVE_STROKE_M
        full = np.pi * r_m * r_m
        a = np.maximum(base(s, r_m), share * full)
        b = np.maximum(base(brass.VALVE_STROKE_M - s, r_m), share * full)
        return a, b

    return port_areas


_PORTS = brass.port_areas


def _run(args):
    vname, over, pair, art_, dyn, seed, keep = args
    over = dict(over)
    leak = over.pop("_leak", 0.0)
    nl = over.pop("_nl", 1.0)
    over.pop("_arts", None)
    brass.port_areas = leaky_ports(leak) if leak else _PORTS  # set on every job
    ln = line(pair, art_ == "slurred", dyn)
    moves: list = []
    ctl = tp.controls(
        ln,
        tension.chart(),
        tp.seconds_of(ln),
        replace(tp.LYRICAL_EXACT, **{**OLD, **over}),
        seed,
        moves=moves,
    )
    horn, net = lab.net_for()
    out = tp.simulate(horn, ctl, moves, net, nl=nl, radiation=lab.RAD)
    y = study.to48(out["radiated"])
    key = (vname, pair, art_, dyn, seed)
    if not np.all(np.isfinite(y)):
        return key, None, None
    notes = [(n.onset_s, n.midi, n.dur_s) for n in ln]
    trace = None
    if keep:
        trace = {"y": y, "cup": out["mouthpiece"], "ap": out["h"], "flow": out["flow"],
                 "mouth": ctl.mouth_pa * (1 - ctl.tongue), "lip_hz": ctl.lip_hz,
                 "valves": ctl.valves}  # fmt: skip
    return key, joins_of(y, FS, notes), trace


def step_run(names: list[str], seeds: list[int], workers: int, listen: bool, pairs, dyns) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = []
    for v in names:
        over = VARIANTS[v]
        for p in pairs:
            for ar in over.get("_arts", ARTS):
                for d in dyns:
                    for s in seeds:
                        jobs.append((v, over, p, ar, d, s, listen and s == seeds[0]))
    with ProcessPoolExecutor(workers) as ex:
        got = list(ex.map(_run, jobs, chunksize=1))
    for v in names:
        cells, pooled = {}, {}
        for (vn, p, ar, d, s), rows, trace in got:
            if vn != v:
                continue
            cells[f"{p} {ar} {d} s{s}"] = rows
            if rows is not None:
                pooled.setdefault(f"{ar} {p}", []).extend(rows)
                pooled.setdefault(ar, []).extend(rows)
            if trace is not None:
                common.finish("legato/listen", f"{v}_{p}_{ar}_{d}", trace["y"], root=OUT.parent)
                np.savez_compressed(OUT / "listen" / f"{v}_{p}_{ar}_{d}_trace.npz", **trace)
        res = {"habits": {k: x for k, x in VARIANTS[v].items()},
               "median": {k: median_of(r) for k, r in pooled.items()},
               "diverged": [k for k, r in cells.items() if r is None],
               "cells": cells}  # fmt: skip
        (OUT / f"{v}.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
        show(v, res)


def show(v: str, res: dict) -> None:
    for ar in ARTS:
        m = res["median"].get(ar)
        if not m:
            continue
        cells = {p: res["median"][f"{ar} {p}"] for p in PAIRS if f"{ar} {p}" in res["median"]}
        per = "  ".join(
            f"{p}: {c['hole_ms']:.0f}/{c['dip_db']:.0f}/{c['inharmonic_db']:.0f}"
            f"/{c.get('flash_db', float('nan')):+.0f}/{c['landed']:.2f}"
            for p, c in cells.items())  # fmt: skip
        print(f"{v:16s} {ar[:4]} hole {m['hole_ms']:5.1f} ms (6 dB {m['hole6_ms']:5.1f}) dip "
              f"{m['dip_db']:6.1f} inh {m['inharmonic_db']:6.1f} burst {m['burst_db']:+5.1f} "
              f"flash {m.get('flash_db', float('nan')):+5.1f} landed {m['landed']:.2f} | {per}"
              + (f" | DIVERGED {len(res['diverged'])}" if res["diverged"] else ""),
              flush=True)  # fmt: skip


def step_table(names: list[str]) -> None:
    print("variant, art: hole ms (12 dB), dip dB, off-harmonic dB, burst dB, landed | per pair "
          "hole/dip/inh/burst/landed")  # fmt: skip
    for v in names:
        path = OUT / f"{v}.json"
        if path.exists():
            show(v, json.loads(path.read_text(encoding="utf-8")))


def step_refs(phil_only: bool = False) -> None:
    """Real players' joins by kind (tutti.performance.articulation's: detached, tongued =
    legato-tongued, slurred), measured as the renders are."""
    import soundfile as sf

    pm = _load("pm", "trumpet_performance_measure.py")
    path = OUT / "refs.json"
    res: dict = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    sets = []
    if not phil_only:
        sets = [("urmp lyrical", w) for w in sorted(pm.URMP.glob("*/AuSep_*_tpt_*.wav"))
                if w.parent.name.startswith(pm.LYRICAL)]  # fmt: skip
        sets += [("urmp articulated", w) for w in sorted(pm.URMP.glob("*/AuSep_*_tpt_*.wav"))
                 if not w.parent.name.startswith(pm.LYRICAL)]  # fmt: skip
        sets += [("phenicx dry", w)
                 for w in sorted((pm.PHENICX / "audio").glob("*/trumpet*.wav"))]  # fmt: skip
    pooled: dict = {}
    for group, wav in sets:
        x, fs = sf.read(wav)
        if x.ndim > 1:
            x = x.mean(axis=1)
        if group.startswith("urmp"):
            nin = pm.urmp_notes(wav.with_name(wav.name.replace("AuSep_", "Notes_")[:-4] + ".txt"))
        else:
            nin = pm.phenicx_notes(pm.PHENICX / "annotations" / wav.parent.name / "trumpet.txt",
                                   x, fs)  # fmt: skip
        if len(nin) < 4:
            continue
        kinds = [o.kind for o in art.measure(x, fs, nin)]
        notes = [(n.onset_s, int(round(n.midi)), n.dur_s) for n in nin]
        ks = [k for k in range(1, len(notes)) if kinds[k] in ("detached", "tongued", "slurred")
              and notes[k][1] != notes[k - 1][1] and min(notes[k][2], notes[k - 1][2]) >= 0.2
              and notes[k][0] - (notes[k - 1][0] + notes[k - 1][2]) < 0.15]  # fmt: skip
        rows = joins_of(x, fs, notes, ks)
        for k, r in zip(ks, rows, strict=True):
            pooled.setdefault(f"{group} {kinds[k]}", []).append(r)
        print(f"  {group:17s} {wav.stem[:40]:40s} {len(ks)} joins", flush=True)
    # the Philharmonia trumpeter's exercises (one player, a fairly dry room), their notes found
    # from the sound (scripts/brass/trumpet_articulations.py)
    ar = _load("ar", "trumpet_articulations.py")
    for kind in ("tenuto", "tongued-slur", "nonlegato"):
        for f in sorted(ar.PHIL.glob(f"*_phrase_*_{kind}.mp3")):
            x, fs = sf.read(f)
            found = [r for r in ar.notes_of(x, fs) if np.isfinite(r["midi"])]
            notes = [(r["t_ms"] * 1e-3, int(round(r["midi"])),
                      (r["ioi_ms"] if np.isfinite(r["ioi_ms"]) else r["sound_ms"]) * 1e-3)
                     for r in found]  # fmt: skip
            ks = [k for k in range(1, len(notes)) if notes[k][1] != notes[k - 1][1]
                  and np.isfinite(found[k - 1]["ioi_ms"])
                  and min(notes[k][2], notes[k - 1][2]) >= 0.2]  # fmt: skip
            if ks:
                pooled.setdefault(f"philharmonia {kind}", []).extend(joins_of(x, fs, notes, ks))
            print(f"  philharmonia {kind:13s} {f.stem[8:]:40s} {len(ks)} joins", flush=True)
    for key in sorted(pooled):
        rows = pooled[key]
        res[key] = {"joins": len(rows), "median": median_of(rows),
                    "q25": {k: round(float(np.percentile([r[k] for r in rows], 25)), 2)
                            for k in KEYS},
                    "q75": {k: round(float(np.percentile([r[k] for r in rows], 75)), 2)
                            for k in KEYS}}  # fmt: skip
        m = res[key]["median"]
        print(f"{key:28s} {len(rows):4d} joins: hole {m['hole_ms']:5.1f} ms (6 dB "
              f"{m['hole6_ms']:5.1f}, 20 dB {m['hole20_ms']:5.1f}) dip {m['dip_db']:6.1f} inh "
              f"{m['inharmonic_db']:6.1f} burst {m['burst_db']:+5.1f} flash "
              f"{m.get('flash_db', float('nan')):+5.1f}", flush=True)  # fmt: skip
    OUT.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(res, indent=1), encoding="utf-8")


# The listening phrase (invented; concert pitch): steps and small leaps in F, legato-tongued with
# a few slurs, valve changes and lip changes mixed. (midi, beats, slurred from the note before)
PHRASE = ((65, 1, 0), (67, 1, 0), (69, 1, 0), (70, 1, 0), (72, 2, 0), (69, 1, 1), (65, 1, 1),
          (67, 1, 0), (69, 0.5, 1), (70, 0.5, 1), (72, 1, 0), (74, 1, 0), (72, 1, 1), (70, 1, 0),
          (69, 1, 0), (67, 1, 1), (65, 3, 0))  # fmt: skip
BEAT_S = 0.42


def phrase(dyn: str) -> list[tp.LineNote]:
    out, t = [], 0.3
    for m, beats, slurred in PHRASE:
        out.append(tp.LineNote(m, t, beats * BEAT_S, bool(slurred), lab.DYNAMICS[dyn]))
        t += beats * BEAT_S
    return out


def _phrase(args):
    vname, over, dyn, seed = args
    over = {k: v for k, v in over.items() if not k.startswith("_")}
    ln = phrase(dyn)
    moves: list = []
    ctl = tp.controls(
        ln,
        tension.chart(),
        tp.seconds_of(ln),
        replace(tp.LYRICAL_EXACT, **{**OLD, **over}),
        seed,
        moves=moves,
    )
    horn, net = lab.net_for()
    y = study.to48(tp.simulate(horn, ctl, moves, net, nl=1.0, radiation=lab.RAD)["radiated"])
    notes = [(n.onset_s, n.midi, n.dur_s) for n in ln]
    rows = joins_of(y, FS, notes)
    health = tension.note_health(y, FS, notes)
    lost = [k for k, hh in enumerate(health) if hh["on_pitch"] < tension.ON_PITCH]
    return vname, dyn, seed, rows, lost, y


def step_phrase(names: list[str], seeds: list[int], workers: int, dyns) -> None:
    """The listening phrase per variant: its joins by kind and the wavs (-20 LUFS)."""
    jobs = [(v, VARIANTS[v], d, s) for v in names for d in dyns for s in seeds]
    with ProcessPoolExecutor(workers) as ex:
        got = list(ex.map(_phrase, jobs, chunksize=1))
    slurred = [bool(p[2]) for p in PHRASE[1:]]
    res = {}
    for v in names:
        tong, slur, lost = [], [], 0
        for vn, d, s, rows, gone, y in got:
            if vn != v:
                continue
            tong += [r for r, sl in zip(rows, slurred, strict=True) if not sl]
            slur += [r for r, sl in zip(rows, slurred, strict=True) if sl]
            lost += len(gone)
            if s == seeds[0]:
                common.finish("legato/listen", f"phrase_{v}_{d}", y, root=OUT.parent)
        res[v] = {"tongued": median_of(tong), "slurred": median_of(slur), "lost": lost}
        for kind in ("tongued", "slurred"):
            m = res[v][kind]
            print(f"{v:18s} {kind:8s} hole {m['hole_ms']:5.1f} ms (6 dB {m['hole6_ms']:5.1f}) "
                  f"dip {m['dip_db']:6.1f} inh {m['inharmonic_db']:6.1f} burst "
                  f"{m['burst_db']:+5.1f} flash {m['flash_db']:+5.1f} | notes off pitch {lost}",
                  flush=True)  # fmt: skip
    path = OUT / "phrase.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    path.write_text(json.dumps({**old, **res}, indent=1), encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("step", choices=("refs", "run", "table", "phrase"))
    ap.add_argument("variants", nargs="*")
    ap.add_argument("--seeds", nargs="*", type=int, default=[1])
    ap.add_argument("--pairs", nargs="*", default=list(PAIRS), choices=list(PAIRS))
    ap.add_argument("--dyns", nargs="*", default=list(DYNS), choices=list(lab.DYNAMICS))
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--listen", action="store_true", help="write the first seed's lines as wavs")
    ap.add_argument("--phil", action="store_true", help="refs: the Philharmonia files only")
    a = ap.parse_args()
    names = a.variants or list(VARIANTS)
    for v in names:
        if v not in VARIANTS:
            raise SystemExit(f"unknown variant {v}: {', '.join(VARIANTS)}")
    if a.step == "refs":
        step_refs(a.phil)
    elif a.step == "run":
        step_run(names, a.seeds, a.workers, a.listen, a.pairs, a.dyns)
    elif a.step == "phrase":
        step_phrase(names, a.seeds, a.workers, a.dyns)
    else:
        step_table(names)


if __name__ == "__main__":
    main()
