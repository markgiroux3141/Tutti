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
REGISTER_MARGIN_DB = 3.0  # the upper notes' peak above the strongest below it (the handoff's T3)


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
    build_note: str | None = None,
) -> dict:
    """One note on the chosen instrument: b3.play's tongued attack and tube, the deep reed in it
    (bassoon_shell_play's patched simulate), ``body`` (None: main_bassoon(), the Petersen fit), the
    embouchure ``emb`` (None: the note's ff reference's). ``area``: per-sample hole areas (n, holes)
    in place of the note's fingering (T6); ``mouth``: (mouth_pa, tongue) per sample in place of the
    tongued attack; ``reed_hook(sr)``: returns the object the tube steps (a wrapper that moves the
    lips while the note sounds); ``build_note``: the reed built for that note's lips (emb.lips) in
    place of this note's (a phrase's one reed, T7). Returns the traces (b3.play's) and the
    radiated."""
    import bassoon_b3 as b3
    import bassoon_shell_play as sp

    from tutti.woodwind import bassoon_reed as br
    from tutti.woodwind.air import FS_SIM, RHO, C, Controls
    from tutti.woodwind.bassoon_design import main_bassoon

    emb = emb or default_emb(note)
    body = body or main_bassoon()
    m = b3.midi(note)
    sr, lip_n = build_reed(build_note or note, emb)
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
    """(note, emb dict, body spec, chimneys, tag[, fractions[, build note]]) -> the analysed row
    (no signals)."""
    note, emb_d, spec, chim, tag = args[:5]
    fr = args[5] if len(args) > 5 else None
    build_note = args[6] if len(args) > 6 else None
    if fr is None and spec and any(spec.get(k) for k in ("keys", "fingerings", "covers")):
        import bassoon_tune as bt

        fr = bt.fractions(note, spec)  # the spec's key map, fingerings and covers
    emb = Emb(**emb_d) if emb_d else default_emb(note)
    r = play_tuned(note, body_of(spec), emb, chimneys=chim, fractions=fr, build_note=build_note)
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
    """Each note's play on the spec's tube (summarise's 'base' row), the rows kept as {tag}.json."""
    jobs = [(n, asdict((embs or {}).get(n) or default_emb(n)), spec, True, "base") for n in notes]
    with (OUT / "logs" / f"{tag}.log").open("w", encoding="utf-8") as log:
        rows = run_jobs(jobs, n_jobs, log)
    (OUT / f"{tag}.json").write_text(json.dumps({"spec": spec, "rows": rows}, indent=1),
                                     encoding="utf-8", newline="\n")  # fmt: skip
    return rows


def fit_rounds(notes: list[str], start_summary: str, tiers: list[str], rounds: int, n_jobs: int,
               name: str, spec0: dict | None = None, heights: dict | None = None,
               holes: list[int] | None = None, embs: dict | None = None,
               fit_notes: list[str] | None = None) -> dict:  # fmt: skip
    """The maker's loop: fit the tube so each note's peak sits at its nominal less the pull, replay,
    re-measure the pull on the new tube, refit; each round freed in ``tiers`` order, stopping at
    the first tier whose replay passes the bar on every note. ``embs``: {note: Emb} where not the
    ff reference's; ``fit_notes``: the notes whose parameters are freed (default all; T3 frees
    the upper register's while every note's residual stays in)."""
    import bassoon_tune as bt

    s = json.loads((OUT / f"{start_summary}_summary.json").read_text(encoding="utf-8"))
    pulls = pulls_from(s, notes)
    pm = pumps(notes, 4)
    spec = dict(spec0 or {})
    hist = []
    for rnd in range(1, rounds + 1):
        for tier in tiers if rnd == 1 else tiers[-1:]:  # later rounds: the last tier refitted
            params = bt.free_params(tier, fit_notes or notes, spec, holes)
            fit = bt.fit_tube(targets_from(pulls), pm, params, spec, heights=heights)
            print(f"round {rnd} tier {tier}: play rms {fit['play_rms_c']:.1f} c, Petersen "
                  f"{fit['petersen_rms_c']:.1f} c, {fit['nfev']} evals {fit['elapsed_s']:.0f} s",
                  flush=True)  # fmt: skip
            tag = f"{name}_r{rnd}_{tier}"
            played = fit_notes or notes  # T3: only the freed notes move, only they replay
            rows = replay(fit["spec"], played, n_jobs, tag, embs)
            sm = summarise(rows, fit["spec"], tag)
            n_pass = sum(1 for n in played if sm[n]["bar"] == "pass")
            rms = _rms([sm[n]["played_c"] for n in played])
            rec = {"round": rnd, "tier": tier, "fit": fit, "pulls_used": pulls,
                   "bar": {n: sm[n]["bar"] for n in played},
                   "played_c": {n: sm[n]["played_c"] for n in played}, "n_pass": n_pass,
                   "played_rms_c": rms}  # fmt: skip
            hist.append(rec)
            print(f"  -> {n_pass}/{len(played)} pass, rms {rms}", flush=True)
            (OUT / f"{name}.json").write_text(json.dumps(hist, indent=1, default=float),
                                              encoding="utf-8", newline="\n")  # fmt: skip
            spec = fit["spec"]
            pulls = pulls_from(sm, notes, pulls)
            if n_pass == len(played):
                return rec
    return hist[-1]


# --- T4: the player's trim ---------------------------------------------------------------------

TRIM_PRESS_UM = (-400.0, 500.0)  # both lips' press (T1: -400 often kills, +500 ~ +30..+60 c)
TRIM_SLOPE_C_PER_UM = 0.1  # T1's press slope where the note holds (C2, C#3, D2: +20..+60 c)
TRIM_BREATH = (0.85, 1.15)  # x the note's ff breath (T1's breath range; more breath is sharper)
TRIM_SLOPE_C_PER_X = 200.0  # T1: x1.15 moves +10..+50 c
TRIM_PLAYS = 6
RESCUE = ((-150.0, 1.0), (150.0, 1.0), (0.0, 1.1), (300.0, 1.0), (-300.0, 1.0), (0.0, 0.9))


def _trim_one(args: tuple) -> list[dict]:
    """One note's trim, played in sequence: a whole note first (RESCUE's presses / breaths if the
    base has none), then the secant on the press toward 0 c, then on the breath if the press can't
    reach the bar; returns every play (the best is picked by the caller)."""
    note, emb_d, spec, base_row = args
    import bassoon_b3 as b3

    emb0 = Emb(**emb_d)
    pm0 = b3.breath_pa(b3.midi(note), "ff") if emb0.pm_pa is None else emb0.pm_pa
    rows = [base_row] if base_row else []

    def play(p_um: float, x: float) -> dict:
        e = replace(emb0, press_lo_um=p_um, press_up_um=p_um, pm_pa=pm0 * x)
        r = job((note, asdict(e), spec, True, f"trim {p_um:+.0f} x{x:.3f}"))
        r["press_um"], r["breath_x"] = p_um, x
        rows.append(r)
        return r

    def ok(r):
        return r["whole"] and r["cents"] is not None

    if base_row is None:
        base_row = play(emb0.press_lo_um, 1.0)
    base_row.setdefault("press_um", emb0.press_lo_um)
    base_row.setdefault("breath_x", 1.0)
    cur = base_row if ok(base_row) else None
    for p, x in RESCUE:
        if cur is not None or len(rows) >= TRIM_PLAYS:
            break
        r = play(p, x)
        cur = r if ok(r) else None
    if cur is None:
        return rows
    # the press: a secant on (press, cents) among the whole plays at this breath
    x = cur["breath_x"]
    pts = [(cur["press_um"], cur["cents"])]
    while len(rows) < TRIM_PLAYS and abs(min(pts, key=lambda q: abs(q[1]))[1]) > 5.0:
        if len(pts) >= 2:
            (p1, c1), (p2, c2) = sorted(pts, key=lambda q: abs(q[1]))[:2]
            s = TRIM_SLOPE_C_PER_UM
            if abs(p2 - p1) > 1 and abs(c2 - c1) > 1:
                s = (c2 - c1) / (p2 - p1)
            s = max(s, 0.02)  # the press always sharpens (T1)
        else:
            p1, c1 = pts[0]
            s = TRIM_SLOPE_C_PER_UM
        p = float(np.clip(p1 - c1 / s, *TRIM_PRESS_UM))
        if any(abs(p - q) < 10 for q, _ in pts):
            break
        r = play(p, x)
        if ok(r):
            pts.append((p, r["cents"]))
        else:  # lost the note: halve back toward the best
            p_half = 0.5 * (p + p1)
            if len(rows) < TRIM_PLAYS and all(abs(p_half - q) >= 10 for q, _ in pts):
                r = play(p_half, x)
                if ok(r):
                    pts.append((p_half, r["cents"]))
            break
    pb, cb = min(pts, key=lambda q: abs(q[1]))
    # the breath, if the press left the note off the bar
    if abs(cb) > PASS_C and len(rows) < TRIM_PLAYS + 2:
        xb = float(np.clip(x - cb / TRIM_SLOPE_C_PER_X, *TRIM_BREATH))
        if abs(xb - x) > 0.01:
            r = play(pb, xb)
            if ok(r) and abs(r["cents"]) < abs(cb) and len(rows) < TRIM_PLAYS + 2:
                s = (r["cents"] - cb) / (xb - x) if abs(r["cents"] - cb) > 1 else TRIM_SLOPE_C_PER_X
                x2 = float(np.clip(x - cb / max(s, 20.0), *TRIM_BREATH))
                if abs(x2 - xb) > 0.01:
                    play(pb, x2)
    return rows


def trim(notes: list[str], spec, n_jobs: int, name: str, start: str | None = None,
         embs: dict | None = None) -> dict:  # fmt: skip
    """Each note's embouchure trimmed to the bar (T4); the table {note: Emb} with the chosen play,
    written to {name}.json (every play) and {name}_table.json."""
    base = {}
    if start:
        for r in json.loads((OUT / f"{start}.json").read_text(encoding="utf-8"))["rows"]:
            if r.get("tag") == "base":
                base[r["note"]] = r
    jobs = [(n, asdict((embs or {}).get(n) or default_emb(n)), spec, base.get(n)) for n in notes]
    out, table = {}, {}
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=n_jobs) as ex, \
            (OUT / "logs" / f"{name}.log").open("w", encoding="utf-8") as log:  # fmt: skip
        for n, rows in zip(notes, ex.map(_trim_one, jobs), strict=True):
            out[n] = rows
            whole = [r for r in rows if r["whole"] and r["cents"] is not None]
            best = min(whole, key=lambda r: abs(r["cents"])) if whole else None
            for r in rows:
                log.write(line(r) + "\n")
            msg = (f"{n:4s} best " + (f"{best['cents']:+6.1f} c ({best['bar']}) press "
                   f"{best.get('press_um', 0):+.0f} um breath x{best.get('breath_x', 1):.3f}"
                   if best else "no whole note") + f"  [{len(rows)} plays]")  # fmt: skip
            print(msg, flush=True)
            log.write(msg + "\n")
            log.flush()
            if best:
                table[n] = {**best["emb"], "cents": best["cents"], "bar": best["bar"]}
    print(f"[trim {len(notes)} notes, {time.perf_counter() - t0:.0f} s]", flush=True)
    (OUT / f"{name}.json").write_text(json.dumps({"spec": spec, "plays": out}, indent=1),
                                      encoding="utf-8", newline="\n")  # fmt: skip
    (OUT / f"{name}_table.json").write_text(json.dumps(table, indent=1), encoding="utf-8",
                                            newline="\n")  # fmt: skip
    return table


# --- T5: the tuned instrument and its check ---------------------------------------------------


def merge(passes: list[str], spec_names: list[str], name: str = "t5_tuned") -> dict:
    """Each note's best whole play over the trim passes (|c| least; a pass gives its spec's
    fingering for the note): the final spec (the first pass's, plus the alternates that won) and
    the embouchure table, written to {name}.json."""
    from tutti.woodwind import bassoon as bn

    best: dict[str, tuple[dict, dict]] = {}
    for pname, sname in zip(passes, spec_names, strict=True):
        plays = json.loads((OUT / f"{pname}.json").read_text(encoding="utf-8"))["plays"]
        spec = json.loads((OUT / f"{sname}.json").read_text(encoding="utf-8"))["spec"]
        for n, rows in plays.items():
            for r in rows:
                if not (r["whole"] and r["cents"] is not None):
                    continue
                if n not in best or abs(r["cents"]) < abs(best[n][0]["cents"]):
                    best[n] = (r, spec)
    spec0 = json.loads((OUT / f"{spec_names[0]}.json").read_text(encoding="utf-8"))["spec"]
    final = {k: v for k, v in spec0.items() if k != "fingerings"}
    fings = dict(spec0.get("fingerings") or {})
    table, chosen = {}, {}
    for n in bn.FULL_RANGE:
        if n not in best:
            continue
        r, spec = best[n]
        f = (spec.get("fingerings") or {}).get(n)
        if f:
            fings[n] = f
        table[n] = {k: v for k, v in r["emb"].items()}
        chosen[n] = {"cents": r["cents"], "bar": r["bar"], "fingering": f or bn.fingering(n),
                     "fingering_source": "WFG alternate" if f else "chart"}  # fmt: skip
    if fings:
        final["fingerings"] = fings
    doc = {"spec": final, "embouchure": table, "chosen": chosen}
    (OUT / f"{name}.json").write_text(json.dumps(doc, indent=1), encoding="utf-8", newline="\n")
    return doc


def check_jobs(doc: dict, chim: bool = True) -> list[tuple]:
    """T5: per note with a trimmed embouchure, its play and the ff breath +-5 % (the bar's
    robustness); per note the mf reference (Grothe's mean lips, Bn1's mf breath), reported."""
    import bassoon_b3 as b3

    from tutti.woodwind import bassoon as bn

    spec = doc["spec"]
    jobs = []
    for n in bn.FULL_RANGE:
        e = doc["embouchure"].get(n)
        if e:
            emb = Emb(**e)
            pm = b3.breath_pa(b3.midi(n), "ff") if emb.pm_pa is None else emb.pm_pa
            jobs.append((n, asdict(emb), spec, chim, "base"))
            for x in (1 - ROBUST_X, 1 + ROBUST_X):
                jobs.append((n, asdict(replace(emb, pm_pa=pm * x)), spec, chim, f"pm x{x:.2f}"))
        mf = Emb(lips="mf", pm_pa=b3.breath_pa(b3.midi(n), "mf"))
        jobs.append((n, asdict(mf), spec, chim, "mf"))
        # the replica tube with the same player (its chart fingering), for comparison
        jobs.append((n, asdict(Emb(**e)) if e else asdict(default_emb(n)), None, chim, "replica"))
    return jobs


def bar_table(rows: list[dict], doc: dict, name: str) -> dict:
    """The bar's answer per note: the played cents, the bar, robust (+-5 % breath within 10 c,
    whole), the mf reference's cents, Grothe Fig. 5.28 (re A440); the rms over the whole notes."""
    from tutti.woodwind import bassoon as bn

    by: dict[str, dict[str, dict]] = {}
    for r in rows:
        by.setdefault(r["note"], {})[r["tag"]] = r
    out, lines = {}, []
    lines.append("note | played c | bar | robust (x0.95 / x1.05) | mf c | replica c (bar) | "
                 "Grothe c | fingering | embouchure")  # fmt: skip
    for n in bn.FULL_RANGE:
        d = by.get(n, {})
        b = d.get("base")
        rob = [d.get(f"pm x{x:.2f}") for x in (1 - ROBUST_X, 1 + ROBUST_X)]
        robust = None
        if b and b["whole"] and all(rob):
            robust = all(r["whole"] and r["cents"] is not None
                         and abs(r["cents"] - b["cents"]) <= ROBUST_C for r in rob)  # fmt: skip
        e = doc["embouchure"].get(n, {})
        ch = doc["chosen"].get(n, {})
        row = {
            "played_c": b.get("cents") if b else None,
            "bar": b["bar"] if b else "no note",
            "robust": robust,
            "robust_c": [r.get("cents") if r else None for r in rob],
            "mf_c": d.get("mf", {}).get("cents"),
            "mf_bar": d.get("mf", {}).get("bar"),
            "replica_c": d.get("replica", {}).get("cents"),
            "replica_bar": d.get("replica", {}).get("bar"),
            "grothe_c": grothe_c(n),
            "fingering": ch.get("fingering", bn.fingering(n)),
            "emb": e,
        }
        out[n] = row

        def fc(v):
            return "  -  " if v is None else f"{v:+5.0f}"

        rb = "-" if robust is None else ("yes" if robust else "NO " + "/".join(
            fc(c) for c in row["robust_c"]))  # fmt: skip
        emb_s = "-"
        if e:
            emb_s = f"lips {e.get('lips')} press {e.get('press_lo_um', 0):+.0f} um"
            if e.get("pm_pa"):
                emb_s += f" breath {e['pm_pa'] / 1e3:.2f} kPa"
        lines.append(f"{n:4s} | {fc(row['played_c'])} | {row['bar']:8s} | {rb:14s} | "
                     f"{fc(row['mf_c'])} | {fc(row['replica_c'])} ({row['replica_bar'] or '-'}) | "
                     f"{fc(row['grothe_c'])} | {row['fingering']:20s} | "
                     f"{emb_s}")  # fmt: skip
    whole = [r["played_c"] for r in out.values() if r["played_c"] is not None]
    summ = {
        "n_notes": len(out),
        "replica_pass": sum(1 for r in out.values() if r["replica_bar"] == "pass"),
        "pass": sum(1 for r in out.values() if r["bar"] == "pass"),
        "close": sum(1 for r in out.values() if r["bar"] == "close"),
        "robust": sum(1 for r in out.values() if r["robust"]),
        "rms_c": _rms(whole),
    }
    lines.append(f"pass {summ['pass']} / close {summ['close']} of {summ['n_notes']}; robust "
                 f"{summ['robust']}; rms over the whole notes {summ['rms_c']:.1f} c")  # fmt: skip
    txt = "\n".join(lines)
    print(txt, flush=True)
    (OUT / f"{name}.txt").write_text(txt + "\n", encoding="utf-8", newline="\n")
    doc_out = {"notes": out, "summary": summ, "rows": rows}
    (OUT / f"{name}.json").write_text(json.dumps(doc_out, indent=1), encoding="utf-8",
                                      newline="\n")  # fmt: skip
    return out


def save_config(name: str = "t5_tuned", bar_name: str = "t5_bar") -> dict:
    """config/woodwind/bassoon_tuned.json (bassoon_tuned.CONFIG) from the merged tuning: the spec,
    the embouchure table with its sources, the bar's answer and Petersen's rms on the tuned tube.
    A switch, off by default (main_bassoon(tuned=True)); nothing is adopted without the ear."""
    import bassoon_tune as bt

    from tutti.woodwind import bassoon_tuned

    doc = json.loads((OUT / f"{name}.json").read_text(encoding="utf-8"))
    spec = doc["spec"]
    r_pet, _ = bt.petersen_resid(bt.body_from_spec(spec), spec)
    r0, _ = bt.petersen_resid(bt.body_from_spec({}), {})
    bar = {}
    if (OUT / f"{bar_name}.json").exists():
        bar = json.loads((OUT / f"{bar_name}.json").read_text(encoding="utf-8"))["summary"]
    out = {
        "source": "design: optimized (played pitch at ff on the deep shell reed with the closed "
        "chimneys, Bn1's ff breath; the maker's loop on the Petersen fit's bocal, reed seat and "
        "provisional holes (T2), the whisper pip, flick holes and half-hole covers (T3); "
        "scripts/woodwind/bassoon_tuning.py, reports/woodwind/bassoon/tuning/)",
        "petersen_rms_c": float(np.sqrt(np.mean(r_pet**2))),
        "petersen_rms_c_replica": float(np.sqrt(np.mean(r0**2))),
        "bar": bar,
        "spec": spec,
        "embouchure_source": "design: optimized (T4: each note's lips' force (Grothe 2015's "
        "paired ff or mean, thesis Fig. 5.27), both lips' press (provisional, -400..+500 um) and "
        "Bn1's ff breath x0.85-1.15 (Fuks & Sundberg 1999), trimmed to 0 c on the tuned tube)",
        "embouchure": doc["embouchure"],
        "fingerings_source": "WFG's Heckel alternates (data/datasheets/wfg_bassoon_alternates.csv) "
        "where one tuned better than the chart",
        "chosen": doc["chosen"],
    }
    bassoon_tuned.CONFIG.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8",
                                    newline="\n")  # fmt: skip
    print(f"wrote {bassoon_tuned.CONFIG}: Petersen {out['petersen_rms_c']:.1f} c "
          f"(replica {out['petersen_rms_c_replica']:.1f})")  # fmt: skip
    return out


def _rms(cs) -> float | None:
    v = [c for c in cs if c is not None]
    return float(np.sqrt(np.mean(np.square(v)))) if v else None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["pin", "pumps", "baseline", "summary", "fit1", "fit2", "trim",
                                    "check", "recheck", "merge", "config"])  # fmt: skip
    ap.add_argument("--tuned", default="t5_tuned",
                    help="recheck / merge / config: the tuned instrument's json")  # fmt: skip
    ap.add_argument("--bar", default="t5_bar", help="config: the bar's json")
    ap.add_argument("--passes", nargs="+", default=["t4_trim"], help="check: the trim passes")
    ap.add_argument("--specs", nargs="+", default=["t3_best"], help="check: each pass's spec")
    ap.add_argument("--spec", default="t2_best", help="fit2: the tube to start from ({spec}.json)")
    ap.add_argument("--embs", default=None, help="fit2: {note: Emb} json in the report folder")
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
    elif a.cmd == "config":
        save_config(a.tuned, a.bar)
    elif a.cmd == "merge":
        # after the reed's substeps: python bassoon_tuning.py merge --passes t6_recheck_pass
        #   t6_retrim t6_retrim2a t6_retrim2b --specs t5_tuned t5_tuned t5_tuned t4_pass2_spec
        #   --tuned t6_tuned
        merge(a.passes, a.specs, a.tuned)
    elif a.cmd == "check":
        # T5: python bassoon_tuning.py check --passes t4_trim t4_trim2 --specs t3_best t4_pass2_spec
        doc = merge(a.passes, a.specs, "t5_tuned")
        with (OUT / "logs" / "t5_check.log").open("w", encoding="utf-8") as log:
            rows = run_jobs(check_jobs(doc), a.jobs, log)
        bar_table(rows, doc, "t5_bar")
    elif a.cmd == "recheck":
        # the saved tuned instrument (t5_tuned.json) replayed on today's reed, e.g. after the
        # reed's substeps (LEDGER B-169): python bassoon_tuning.py recheck --name t5_bar_sub2
        doc = json.loads((OUT / f"{a.tuned}.json").read_text(encoding="utf-8"))
        with (OUT / "logs" / f"{a.name}.log").open("w", encoding="utf-8") as log:
            rows = run_jobs(check_jobs(doc), a.jobs, log)
        bar_table(rows, doc, a.name)
    elif a.cmd == "trim":
        # T4: python bassoon_tuning.py trim --spec t3_best --start t3_best --name t4_trim
        from tutti.woodwind import bassoon as bn

        spec = json.loads((OUT / f"{a.spec}.json").read_text(encoding="utf-8"))["spec"]
        embs = {}
        if a.embs:
            embs = {n: Emb(**{k: v for k, v in e.items() if k in Emb.__dataclass_fields__})
                    for n, e in json.loads((OUT / f"{a.embs}.json").read_text(
                        encoding="utf-8")).items()}  # fmt: skip
        trim(a.notes or list(bn.FULL_RANGE), spec, a.jobs,
             a.name if a.name != "t1_baseline" else "t4_trim",
             None if a.start == "t1_baseline" else a.start, embs)  # fmt: skip
    elif a.cmd == "fit2":
        # T3: the upper register's vents on T2's tube, the first register's residuals kept
        from tutti.woodwind import bassoon as bn

        spec0 = json.loads((OUT / f"{a.spec}.json").read_text(encoding="utf-8"))["spec"]
        embs = {}
        if a.embs:
            embs = {n: Emb(**{k: v for k, v in e.items() if k in Emb.__dataclass_fields__})
                    for n, e in json.loads((OUT / f"{a.embs}.json").read_text(
                        encoding="utf-8")).items()}  # fmt: skip
        upper = [n for n in bn.CHART_UPPER if (not a.notes or n in a.notes)]
        fit_rounds(list(bn.FIRST_REGISTER) + upper, a.start, ["upper"], a.rounds, a.jobs,
                   a.name if a.name != "t1_baseline" else "t3_fit", spec0=spec0,
                   heights={n: REGISTER_MARGIN_DB for n in upper}, embs=embs,
                   fit_notes=upper)  # fmt: skip


if __name__ == "__main__":
    main()
