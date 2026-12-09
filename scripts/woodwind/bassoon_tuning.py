"""Tuning the bassoon, B-flat 1 to D5 (docs/woodwind/BASSOON_TUNING_HANDOFF.md): the chosen
instrument pinned, played on any tube and embouchure, and measured against the bar.

The instrument (the user's calls, 2026-12-09; LEDGER B-162): the deep shell reed at its ff
embouchure (``bassoon_practice_live.session``'s ff reference: the seam build ``SEAM``, two lips at
10.75 mm on Gazengel's 'human small' bodies, Grothe's paired lip force at ff, or at mf where the
note's ff reference is ``ff_mf`` (``practice/live_ff.json``), Bn1's ff breath) with the resonant
closed chimneys on (``bassoon_reed.simulate(chimneys=True)``). ``play_tuned`` reproduces B-155's
chim runs sample for sample (``pin``) and takes a body (the tube) and an embouchure (the player's
levers) as arguments.

The embouchure's levers (``Emb``) and their sources:

- ``pm_pa``: the breath. Fuks & Sundberg 1996 / 1999, Bn1's ff (b3.breath_pa); the trim range is the
  note's ff +-15 % (provisional: model knowledge; Bn1's ascending and descending arpeggios differ
  by up to ~20 % at one note, F2 31 / 25 cm H2O, Table A7);
- ``press_lo_um`` / ``press_up_um``: each lip's body pressed in (+) or eased off (-) from where the
  reed was built (``ShellReed.set_lip_press``; provisional: the practising player's -400..1500 um);
- ``k_lip_n_m`` / ``c_lip_ns_m``: the lips' bodies' spring and damping (Gazengel 2007: 300-11 um/N,
  5.8-29 N s/m; ``ShellReed.set_lip_body``).

The bar (the handoff): every note a whole note (four sustain windows on the note) within +-20 c of
A440, rms <= 12 c; robust: the state held within 10 c at the ff breath +-5 %; "close" +-35 c. The
second reference: Grothe 2014 Fig. 5.28, the musicians' intonation (b3.intonation(), re 443 Hz).

    uv run python scripts/woodwind/bassoon_tuning.py pin                 # T0: B-155 reproduced
    uv run python scripts/woodwind/bassoon_tuning.py baseline --jobs 12  # T1

Results: reports/woodwind/bassoon/tuning/.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, replace
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import numpy as np  # noqa: E402

OUT = ROOT / "reports/woodwind/bassoon/tuning"
LIVE_FF = ROOT / "reports/woodwind/bassoon/practice/live_ff.json"
X_LIP_MM = 10.75
DUR_S = 1.5  # the ff reference's length (bassoon_practice_live.session)
BREATH_SPAN = 0.15  # the ff breath's trim range, x (1 +- this): provisional (see the docstring)
ROBUST_X = 0.05  # the bar's robustness: the ff breath +-5 %
PRESS_RANGE_UM = (-400.0, 1500.0)  # bassoon_practice_live.DOF (provisional)
PASS_C, CLOSE_C, RMS_C, ROBUST_C = 20.0, 35.0, 12.0, 10.0


@dataclass(frozen=True)
class Emb:
    """The player's embouchure for one note. ``lips``: the build's lip force dynamic ('ff' or
    'mf', Grothe's paired force: the ff reference's kind 'ff' / 'ff_mf'); the rest move while the
    note sounds (None: the build's own k / c, today's)."""

    lips: str = "ff"
    pm_pa: float | None = None  # None: Bn1's ff (b3.breath_pa)
    press_lo_um: float = 0.0
    press_up_um: float = 0.0
    k_lip_n_m: float | None = None
    c_lip_ns_m: float | None = None


def ff_kind(note: str) -> str | None:
    """The note's ff reference kind in live_ff.json ('ff', 'ff_mf'), None if no ff was found."""
    refs = json.loads(LIVE_FF.read_text(encoding="utf-8"))
    r = refs.get(f"{note} x{X_LIP_MM:g}")
    if r is None or r.get("ok") is False:
        return None
    return r.get("kind")


def default_emb(note: str) -> Emb:
    """The ff reference's embouchure (B-155's): its lips; the ff lips where it has none."""
    kind = ff_kind(note)
    return Emb(lips="mf" if kind == "ff_mf" else "ff")


def build_reed(note: str, emb: Emb):
    """The deep reed for this note's lips (bassoon_practice_live.session's build, cached)."""
    import bassoon_b3 as b3
    import bassoon_practice_live as pl
    import bassoon_shell_play as sp

    m = b3.midi(note)
    lip_n = b3.lip_force_n(m, emb.lips, "paired")
    var = dict(pl.SEAM, tag="live", two_lips=True, x_lip_mm=X_LIP_MM, body="human small")
    sr = sp.build(lip_n, True, k_lip=var.pop("k_lip"), var=var)
    return sr, lip_n


def apply_emb(sr, emb: Emb) -> None:
    """The player's levers on the built reed, as the practising player applies them (Player._apply:
    the same calls, so the default reproduces its ff reference bit for bit)."""
    k = sr._kb if emb.k_lip_n_m is None else emb.k_lip_n_m
    c = 2 * sr._cu if emb.c_lip_ns_m is None else emb.c_lip_ns_m
    sr.set_lip_press(np.array([emb.press_lo_um, emb.press_up_um]) * 1e-6)
    sr.set_lip_body(k_b=k, c_b=c)


def hole_areas(body, note: str, fractions: dict[int, float] | None = None) -> np.ndarray:
    """(1, holes): each open hole's share x pi b^2 (b3.play's), from bassoon.hole_fractions or a
    given fingering's fractions."""
    from tutti.woodwind import bassoon as bn

    area = np.zeros((1, len(body.holes)))
    fr = bn.hole_fractions(note) if fractions is None else fractions
    for h, share in fr.items():
        area[0, h] = share * math.pi * body.holes[h].b_m ** 2
    return area


def play_tuned(
    note: str,
    body=None,
    emb: Emb | None = None,
    chimneys: bool = True,
    dur_s: float = DUR_S,
    fractions: dict[int, float] | None = None,
    area: np.ndarray | None = None,
    mouth: tuple[np.ndarray, np.ndarray] | None = None,
    reed_hook=None,
) -> dict:
    """One note on the chosen instrument: b3.play's tongued attack and tube, the deep reed in it
    (bassoon_shell_play's patched simulate), ``body`` (None: main_bassoon(), the Petersen fit), the
    embouchure ``emb`` (None: the note's ff reference's). ``area``: per-sample hole areas (n, holes)
    in place of the note's fingering (T6); ``mouth``: (mouth_pa, tongue) per sample in place of the
    tongued attack; ``reed_hook(sr)``: returns the object the tube steps (a wrapper that moves the
    lips while the note sounds). Returns the traces (b3.play's) and the radiated."""
    import bassoon_b3 as b3
    import bassoon_shell_play as sp

    from tutti.woodwind import bassoon_reed as br
    from tutti.woodwind.air import FS_SIM, RHO, C, Controls
    from tutti.woodwind.bassoon_design import main_bassoon

    emb = emb or default_emb(note)
    body = body or main_bassoon()
    m = b3.midi(note)
    sr, lip_n = build_reed(note, emb)
    sr.reset()
    apply_emb(sr, emb)
    sp._DEEP["reed"] = reed_hook(sr) if reed_hook else sr
    pm = b3.breath_pa(m, "ff") if emb.pm_pa is None else emb.pm_pa
    channel = body.reed_channel_m3()
    pump = RHO * C * C * abs(sr.vol_compliance_m3_pa)
    lump = max(br.GROTHE_VEQ_M3 - channel - pump, 0.0)
    if getattr(body, "veq_m3", None) is not None:  # the tuned tube's reed seat (T2's lever)
        lump = max(body.veq_m3 - channel - pump, 0.0)
    if area is None:
        area = hole_areas(body, note, fractions)
    n = int(dur_s * FS_SIM)
    if mouth is None:
        t = np.arange(n) / FS_SIM
        mouth = b3.attack(t, pm, "tongued")
    else:
        n = mouth[0].size
    ctl = Controls(*mouth, hole_area_m2=area)
    reed = replace(br.embouchure(lip_n), s0_m2=sr.flow_area_rest, volume_m3=lump)
    t0 = time.perf_counter()
    out = br.simulate(body.bore(reed=True), ctl, reed, chimneys=chimneys, wall=None,
                      probe_x_m=b3.PROBE_X_M)  # fmt: skip
    from scipy import signal

    tr = signal.decimate(np.stack([out["mouthpiece"], out["reed"] / reed.s0_m2, out["flow"]]),
                         b3.DEC, ftype="fir")  # fmt: skip
    rad = signal.decimate(out["radiated"], 2, ftype="fir")
    return {
        "note": note,
        "midi": m,
        "dyn": "ff",
        "pm_pa": pm,
        "lip_n": lip_n,
        "emb": asdict(emb),
        "reed": reed.__dict__,
        "lump_m3": lump,
        "elapsed_s": time.perf_counter() - t0,
        "dur_s": n / FS_SIM,
        "fs_trace": FS_SIM / b3.DEC,
        "mouthpiece": tr[0].astype(np.float32),
        "reed_s0": tr[1].astype(np.float32),
        "flow": tr[2].astype(np.float32),
        "radiated": rad.astype(np.float32),
        "fs_rad": FS_SIM / 2,
        "mouthpiece_full": out["mouthpiece"],
    }


def window_pitch(r: dict, t0_s: float = 0.5, n_win: int = 4) -> dict:
    """The sustain judged whole (b3.analyse's four windows from 0.5 s on the mouthpiece): each
    window's regime (bassoon_reed_check.harmonic_f0, as b3) and its f0 refined on ten harmonics
    (bassoon_pp_god.refine_f0, +-20 c, to 0.05 c); cents re A440."""
    import bassoon_b3 as b3
    import bassoon_reed_check as chk
    from bassoon_pp_god import refine_f0

    fs = r["fs_trace"]
    x = np.asarray(r["mouthpiece"], float)
    nom = b3.hz(r["midi"])
    a = int(t0_s * fs)
    edges = np.linspace(a, x.size, n_win + 1).astype(int)
    regs, cents = [], []
    for i0, i1 in zip(edges, edges[1:], strict=False):
        seg = x[i0:i1] - x[i0:i1].mean()
        if np.sqrt(np.mean(seg**2)) < 0.02 * r["pm_pa"]:
            regs.append("none")
            cents.append(None)
            continue
        f0, _ = chk.harmonic_f0(seg, fs, fmin=0.6 * nom)
        if not math.isfinite(f0):
            regs.append("none")
            cents.append(None)
            continue
        c = 1200 * math.log2(f0 / nom)
        g = b3.regime(c)
        if g == "note":
            f0 = refine_f0(seg, fs, f0, span_c=20.0)
            c = 1200 * math.log2(f0 / nom)
        regs.append(g)
        cents.append(round(c, 2))
    on = [c for c, g in zip(cents, regs, strict=True) if g == "note"]
    whole = len(on) == n_win
    s = np.asarray(r["reed_s0"], float)[a:]
    return {
        "regimes": regs,
        "cents_win": cents,
        "whole": whole,
        "cents": float(np.median(on)) if on else None,
        "spread_c": float(max(on) - min(on)) if len(on) > 1 else None,
        "shut": float(np.mean(s < b3.CLOSED_REL)),
        "prms_pa": float(np.std(x[a:])),
        "level_db": 20 * math.log10(float(np.std(r["radiated"][int(0.6 * r["fs_rad"]) :])) + 1e-12),
    }


def judge(row: dict) -> str:
    """The bar's word for one note: pass (whole, |c| <= 20), close (<= 35), off, or not whole."""
    if not row.get("whole") or row.get("cents") is None:
        return "no note" if not any(g == "note" for g in row.get("regimes", [])) else "not whole"
    c = abs(row["cents"])
    return "pass" if c <= PASS_C else ("close" if c <= CLOSE_C else "off")


# --- jobs ------------------------------------------------------------------------------------


def body_of(spec):
    """A body from a spec: None (the Petersen fit), or a dict for the tuned tube
    (bassoon_tune.body_from_spec)."""
    if spec is None:
        return None
    import bassoon_tune as bt

    return bt.body_from_spec(spec)


def job(args: tuple) -> dict:
    """(note, emb dict, body spec, chimneys, tag[, fractions]) -> the analysed row (no signals)."""
    note, emb_d, spec, chim, tag = args[:5]
    fr = args[5] if len(args) > 5 else None
    emb = Emb(**emb_d) if emb_d else default_emb(note)
    r = play_tuned(note, body_of(spec), emb, chimneys=chim, fractions=fr)
    row = {"note": note, "tag": tag, "emb": asdict(emb), "pm_pa": r["pm_pa"], "lip_n": r["lip_n"],
           "chimneys": chim, "elapsed_s": r["elapsed_s"], **window_pitch(r)}  # fmt: skip
    row["bar"] = judge(row)
    return row


def run_jobs(jobs: list[tuple], n_jobs: int, log=None) -> list[dict]:
    t0 = time.perf_counter()
    rows = []
    with ProcessPoolExecutor(max_workers=n_jobs) as ex:
        for row in ex.map(job, jobs):
            rows.append(row)
            msg = line(row)
            print(msg, flush=True)
            if log:
                log.write(msg + "\n")
                log.flush()
    print(f"[{len(jobs)} plays, {time.perf_counter() - t0:.0f} s]", flush=True)
    return rows


def line(row: dict) -> str:
    c = "    -  " if row.get("cents") is None else f"{row['cents']:+6.1f}c"
    sp = "" if row.get("spread_c") is None else f" +-{row['spread_c'] / 2:4.1f}"
    e = row["emb"]
    return (
        f"{row['note']:4s} {row['tag']:14s} {c}{sp:8s} {'/'.join(row['regimes']):24s} "
        f"{row['bar']:9s} pm {row['pm_pa'] / 1e3:4.2f} press {e['press_lo_um']:+5.0f}/"
        f"{e['press_up_um']:+5.0f} lips {e['lips']} shut {row['shut']:.2f} "
        f"[{row['elapsed_s']:.0f} s]"
    )


# --- T0 ----------------------------------------------------------------------------------------


def pin(notes: list[str], n_jobs: int) -> None:
    """B-155's chim runs (reports/woodwind/bassoon/passive/closed/fizz_<note>_<kind>_chimneysTrue
    _harm.npz: the radiated at 48 kHz) replayed through play_tuned: sample for sample."""
    OUT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=n_jobs) as ex:
        res = list(ex.map(_pin_one, notes))
    lines = []
    for note, d in zip(notes, res, strict=True):
        lines.append(f"{note}: {d}")
        print(lines[-1], flush=True)
    (OUT / "t0_pin.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def _pin_one(note: str) -> dict:
    kind = ff_kind(note)
    ref = np.load(ROOT / f"reports/woodwind/bassoon/passive/closed/fizz_{note}_{kind}"
                  "_chimneysTrue_harm.npz")  # fmt: skip
    r = play_tuned(note)
    a = np.asarray(r["radiated"], np.float32)
    b = np.asarray(ref["rad"], np.float32)
    n = min(a.size, b.size)
    w = window_pitch(r)
    return {
        "kind": kind,
        "samples": int(n),
        "identical": bool(np.array_equal(a[:n], b[:n])),
        "max_abs_diff": float(np.max(np.abs(a[:n] - b[:n]))),
        "rms_ref": float(np.std(b)),
        "cents": w["cents"],
        "regimes": w["regimes"],
        "elapsed_s": round(r["elapsed_s"], 1),
    }


# --- T1 ----------------------------------------------------------------------------------------


def _pump(note: str) -> dict:
    """The note's reed (its ff reference's lips): the blades' pumping as a volume and the lump that
    makes Grothe's Veq (play_tuned's rule), m^3."""
    from tutti.woodwind import bassoon_reed as br
    from tutti.woodwind.air import RHO, C
    from tutti.woodwind.bassoon_design import main_bassoon

    sr, lip_n = build_reed(note, default_emb(note))
    pump = RHO * C * C * abs(sr.vol_compliance_m3_pa)
    channel = main_bassoon().reed_channel_m3()
    return {"pump_m3": pump, "channel_m3": channel, "lip_n": lip_n,
            "lump_m3": max(br.GROTHE_VEQ_M3 - channel - pump, 0.0)}  # fmt: skip


def pumps(notes: list[str], n_jobs: int) -> dict:
    path = OUT / "pumps.json"
    have = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    need = [n for n in notes if n not in have]
    if need:
        with ProcessPoolExecutor(max_workers=n_jobs) as ex:
            for n, d in zip(need, ex.map(_pump, need), strict=True):
                have[n] = d
        path.write_text(json.dumps(have, indent=1), encoding="utf-8", newline="\n")
    return have


def baseline_jobs(notes: list[str], spec=None, chim: bool = True) -> list[tuple]:
    """The base play per note; for notes with an ff reference also the bar's robustness (the ff
    breath x 0.95 / 1.05) and the trim's range (both lips' press -400 / +500 / +1500 um, the
    breath x 0.85 / 1.15)."""
    import bassoon_b3 as b3

    jobs = []
    for n in notes:
        e = default_emb(n)
        pm = b3.breath_pa(b3.midi(n), "ff")
        jobs.append((n, asdict(e), spec, chim, "base"))
        if ff_kind(n) is None:
            continue
        for x in (1 - ROBUST_X, 1 + ROBUST_X):
            jobs.append((n, asdict(replace(e, pm_pa=pm * x)), spec, chim, f"pm x{x:.2f}"))
        for p in (PRESS_RANGE_UM[0], 500.0, PRESS_RANGE_UM[1]):
            jobs.append((n, asdict(replace(e, press_lo_um=p, press_up_um=p)), spec, chim,
                         f"press {p:+.0f}"))  # fmt: skip
        for x in (1 - BREATH_SPAN, 1 + BREATH_SPAN):
            jobs.append((n, asdict(replace(e, pm_pa=pm * x)), spec, chim, f"pm x{x:.2f}"))
    return jobs


def baseline(notes: list[str], n_jobs: int, name: str = "t1_baseline") -> None:
    from tutti.woodwind import bassoon as bn

    notes = notes or list(bn.FULL_RANGE)
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = baseline_jobs(notes)
    # the slow ones (more plays) first
    print(f"{len(jobs)} plays at {n_jobs} jobs", flush=True)
    (OUT / "logs").mkdir(exist_ok=True)
    with (OUT / "logs" / f"{name}.log").open("w", encoding="utf-8") as log:
        rows = run_jobs(jobs, n_jobs, log)
    (OUT / f"{name}.json").write_text(json.dumps({"rows": rows}, indent=1), encoding="utf-8",
                                      newline="\n")  # fmt: skip


def grothe_c(note: str) -> float | None:
    """Grothe 2014 Fig. 5.28's musicians' mean tuning, re A440 (his re 443 + 11.7 c)."""
    import bassoon_b3 as b3

    g = b3.intonation().get(b3.midi(note))
    return None if g is None else g + 1200 * math.log2(443 / 440)


def summarise(rows: list[dict], spec=None, name: str = "t1") -> dict:
    """Per note: the base play's pitch and state, the passive peak it sits on (chimneys, the reed's
    volume in) and the pull, the bar's robustness (the ff breath +-5 %: the state held within 10 c)
    and the trim's range (the pitch at each end of the presses and the breath)."""
    import bassoon_b3 as b3
    import bassoon_tune as bt

    from tutti.woodwind import bassoon as bn

    by: dict[str, dict[str, dict]] = {}
    for r in rows:
        by.setdefault(r["note"], {})[r["tag"]] = r
    notes = [n for n in bn.FULL_RANGE if n in by]
    pm = pumps(notes, 4)
    f_ref = {}
    for n in notes:
        b = by[n]["base"]
        if b.get("cents") is not None:
            f_ref[n] = b3.hz(b3.midi(n)) * 2 ** (b["cents"] / 1200)
    tp = bt.target_peaks(spec, notes, f_ref, pm, freqs=bt.FREQS)
    tp_nom = bt.target_peaks(spec, notes, {}, pm, freqs=bt.FREQS)
    out = {}
    for n in notes:
        b = by[n]["base"]
        d = {"played_c": b.get("cents"), "spread_c": b.get("spread_c"), "whole": b["whole"],
             "regimes": b["regimes"], "bar": b["bar"], "shut": b["shut"],
             "peak": tp[n], "peak_nominal": tp_nom[n], "grothe_c": grothe_c(n)}  # fmt: skip
        if b.get("cents") is not None:
            d["pull_c"] = b["cents"] - tp[n]["cents_re_nom"]
        rob = [by[n].get(f"pm x{x:.2f}") for x in (1 - ROBUST_X, 1 + ROBUST_X)]
        if all(rob) and b["whole"]:
            d["robust"] = all(
                r["whole"] and r["cents"] is not None and abs(r["cents"] - b["cents"]) <= ROBUST_C
                for r in rob
            )
            d["robust_c"] = [r.get("cents") for r in rob]
        trims = {k: (v.get("cents") if v["whole"] else None, v["bar"]) for k, v in by[n].items()
                 if k.startswith(("press", "pm x0.85", "pm x1.15"))}  # fmt: skip
        if trims:
            d["trim"] = trims
        out[n] = d
    (OUT / f"{name}_summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8",
                                              newline="\n")  # fmt: skip
    return out


def show_summary(s: dict, path: Path | None = None) -> None:
    lines = [
        "note | passive peak: mode, c re nom, dB re below | played c (+-) | regimes | pull c | "
        "robust +-5 % | trim: press -400 / +500 / +1500, breath x0.85 / x1.15 (c) | Grothe c"
    ]

    def fc(v):  # noqa: E306
        return "  -  " if v is None else f"{v:+5.0f}"

    for n, d in s.items():
        pk = d["peak"]
        tr = d.get("trim", {})
        tcs = [tr.get(k, (None, ""))[0] for k in ("press -400", "press +500", "press +1500",
                                                    "pm x0.85", "pm x1.15")]  # fmt: skip
        rob = ""
        if "robust" in d:
            rob = "yes" if d["robust"] else "NO " + "/".join(fc(c) for c in d["robust_c"])
        sp = "" if d.get("spread_c") is None else f"(+-{d['spread_c'] / 2:.0f})"
        lines.append(
            f"{n:4s} | {pk['mode']} {pk['cents_re_nom']:+5.0f} {pk['re_below_db']:+5.1f} | "
            f"{fc(d['played_c'])} {sp:6s} | {'/'.join(r[:4] for r in d['regimes']):19s} | "
            f"{fc(d.get('pull_c'))} | {rob:9s} | {' '.join(fc(c) for c in tcs)} | "
            f"{fc(d['grothe_c'])}"
        )
    txt = "\n".join(lines)
    print(txt)
    if path:
        path.write_text(txt + "\n", encoding="utf-8", newline="\n")


# --- T2 / T3: the tube fitted to played pitch ---------------------------------------------------


def pulls_from(summary: dict, notes: list[str], fallback: dict | None = None) -> dict[str, float]:
    """Each note's pull (played - its passive peak, cents) where it played a note in some window;
    else the fallback's, else interpolated over the neighbours (in semitones) that have one."""
    import bassoon_b3 as b3

    have = {n: summary[n]["pull_c"] for n in notes if summary.get(n, {}).get("pull_c") is not None
            and any(g == "note" for g in summary[n]["regimes"])}  # fmt: skip
    out = {}
    ms = np.array([b3.midi(n) for n in have])
    vs = np.array(list(have.values()))
    for n in notes:
        if n in have:
            out[n] = float(have[n])
        elif fallback and n in fallback:
            out[n] = float(fallback[n])
        else:
            out[n] = float(np.interp(b3.midi(n), ms, vs))
    return out


def targets_from(pulls: dict[str, float]) -> dict[str, float]:
    import bassoon_b3 as b3

    return {n: b3.hz(b3.midi(n)) * 2 ** (-p / 1200) for n, p in pulls.items()}


def replay(spec, notes: list[str], n_jobs: int, tag: str, embs: dict | None = None) -> list[dict]:
    jobs = [(n, asdict((embs or {}).get(n) or default_emb(n)), spec, True, tag) for n in notes]
    with (OUT / "logs" / f"{tag}.log").open("w", encoding="utf-8") as log:
        return run_jobs(jobs, n_jobs, log)


def fit_rounds(notes: list[str], start_summary: str, tiers: list[str], rounds: int, n_jobs: int,
               name: str, spec0: dict | None = None, heights: dict | None = None,
               holes: list[int] | None = None) -> dict:  # fmt: skip
    """The maker's loop: fit the tube so each note's peak sits at its nominal less the pull, replay,
    re-measure the pull on the new tube, refit; each round freed in ``tiers`` order, stopping at
    the first tier whose replay passes the bar on every note."""
    import bassoon_tune as bt

    s = json.loads((OUT / f"{start_summary}_summary.json").read_text(encoding="utf-8"))
    pulls = pulls_from(s, notes)
    pm = pumps(notes, 4)
    spec = dict(spec0 or {})
    hist = []
    for rnd in range(1, rounds + 1):
        for tier in tiers:
            params = bt.free_params(tier, notes, spec, holes)
            fit = bt.fit_tube(targets_from(pulls), pm, params, spec, heights=heights)
            print(f"round {rnd} tier {tier}: play rms {fit['play_rms_c']:.1f} c, Petersen "
                  f"{fit['petersen_rms_c']:.1f} c, {fit['nfev']} evals {fit['elapsed_s']:.0f} s",
                  flush=True)  # fmt: skip
            tag = f"{name}_r{rnd}_{tier}"
            rows = replay(fit["spec"], notes, n_jobs, tag)
            sm = summarise(rows, fit["spec"], tag)
            n_pass = sum(1 for n in notes if sm[n]["bar"] == "pass")
            rms = _rms([sm[n]["played_c"] for n in notes])
            rec = {"round": rnd, "tier": tier, "fit": fit, "pulls_used": pulls,
                   "bar": {n: sm[n]["bar"] for n in notes},
                   "played_c": {n: sm[n]["played_c"] for n in notes}, "n_pass": n_pass,
                   "played_rms_c": rms}  # fmt: skip
            hist.append(rec)
            print(f"  -> {n_pass}/{len(notes)} pass, rms {rms}", flush=True)
            (OUT / f"{name}.json").write_text(json.dumps(hist, indent=1, default=float),
                                              encoding="utf-8", newline="\n")  # fmt: skip
            spec = fit["spec"]
            pulls = pulls_from(sm, notes, pulls)
            if n_pass == len(notes):
                return rec
    return hist[-1]


def _rms(cs) -> float | None:
    v = [c for c in cs if c is not None]
    return float(np.sqrt(np.mean(np.square(v)))) if v else None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["pin", "pumps", "baseline", "summary", "fit1"])
    ap.add_argument("--tiers", nargs="+", default=["global", "holes"])
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--start", default="t1_baseline")
    ap.add_argument("--notes", nargs="+", default=None)
    ap.add_argument("--jobs", type=int, default=12)
    ap.add_argument("--name", default="t1_baseline")
    a = ap.parse_args()
    if a.cmd == "pin":
        pin(a.notes or ["A#1", "D3", "G3"], a.jobs)
    elif a.cmd == "pumps":
        from tutti.woodwind import bassoon as bn

        for n, d in pumps(a.notes or list(bn.FULL_RANGE), a.jobs).items():
            print(n, {k: round(v * 1e6, 3) if k.endswith("m3") else v for k, v in d.items()})
    elif a.cmd == "baseline":
        baseline(a.notes, a.jobs, a.name)
    elif a.cmd == "summary":
        rows = json.loads((OUT / f"{a.name}.json").read_text(encoding="utf-8"))["rows"]
        show_summary(summarise(rows, None, a.name), OUT / f"{a.name}_summary.txt")
    elif a.cmd == "fit1":
        from tutti.woodwind import bassoon as bn

        fit_rounds(a.notes or list(bn.FIRST_REGISTER), a.start, a.tiers, a.rounds, a.jobs,
                   a.name if a.name != "t1_baseline" else "t2_fit")  # fmt: skip


if __name__ == "__main__":
    main()
