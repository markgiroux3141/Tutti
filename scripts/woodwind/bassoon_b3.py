"""B3, the reed on the bassoon (docs/woodwind/BASSOON_PLAN.md): every chart note at pp / mf / ff on
``main_bassoon().bore(reed=True)`` with ``bassoon_reed.simulate``, checked whole-note against
reality.

- **The breath**: Fuks & Sundberg 1996 Table A7 (player Bn1, a Fox Professional; = their 1999 Table
  VIII), the ascending and descending arpeggios averaged (as the oboe's Ob1), linear in log
  frequency between its notes (Bb1 D2 F2 Bb2 D3 F3 Bb3 D4 F4 Bb4); 1 cm H2O = 98.0665 Pa. Bn2 is not
  used (its mp row is a copy of Bn1's, in print).
- **The lips**: Grothe 2015 Fig. 3(b) (``data/datasheets/grothe_2015_fig3_fig4.csv``), the lip force
  that plays the note in tune on five bassoon-bocal pairs, averaged over the five; to the reed
  through ``bassoon_reed.embouchure`` (his Tables 4.1-4.2 at the lip 10.75 mm). ``--lips paired``
  (the default, decision 8(a)): pp at the largest in-tune force, ff at the smallest, mf at the mean
  (``lip_force_n``); ``--lips mean``: the means at every dynamic.
- **The fingering**: ``bassoon.open_holes(note)``, an open hole's area pi b^2; the whisper pip shut.
- **The note**: tongued as the oboe's player (``attack``: the tongue lets go once the breath is
  built, with Fuks & Sundberg's oboe overshoot; ``--attack breath``: a plain rise, no tongue). The
  sustain is read from ``BODY_S`` on, in ``N_WIN`` windows (a whole note, not the attack).
- The reed's equivalent volume Grothe's 1.9 cm^3 (``bassoon_reed.with_grothe_veq``, the default,
  decision 8(b)); ``--no-veq``: without the lump.
- ``--chimneys``, a probe (heard worse, 2026-12-06): the closed chimneys resonate
  (``bassoon_reed.simulate(chimneys=True)``, Petersen 2021's region of rejection).
- ``play(reed_kw=...)``: probes on the reed (``scripts/woodwind/bassoon_pp_probe.py``).

The checks (``report``):
- pitch: cents re equal temperament at A4 = 440 Hz (Grothe's in-tune reference is 443 Hz, +11.7 c),
  beside his musicians' tendency (thesis Fig. 5.28, ``grothe_2014_fig5_28_intonation.csv``, re 443);
- the regime per window (the note, its octave / twelfth, another) and the pitch's spread over
  windows;
- the share of each period the reed is shut (S < 1 % S0) against Grothe 2015 Table 1's 0.1-0.45;
- the reed pressure's rms (the first node, the reed's tip; Grothe measured 30 mm in) against his
  Fig. 4(a) per note;
- the mean flow against his Fig. 4(b) per note (~2e-4 m^3/s for Bb1-E2).

Beside them: ``ramp`` (the breath up and back per note: where it starts, where it stops),
``passive`` (the tube's peaks and heights against Petersen and Grothe Fig. 2.14, the reed's pull,
the Veq shift), ``tone`` (F1-F4 and the harmonic centroid against TinySOL and Grothe 2015 Table 1;
-20 LUFS files to b3/listen/), ``screen`` (``describe.py``, TinySOL held out), ``compare``.

    uv run python scripts/woodwind/bassoon_b3.py play --name main --jobs 10
    uv run python scripts/woodwind/bassoon_b3.py report|tone|screen|passive --name paired
    uv run python scripts/woodwind/bassoon_b3.py ramp --name ramps --jobs 10
    uv run python scripts/woodwind/bassoon_b3.py compare --runs first paired paired_veq
"""

from __future__ import annotations

import argparse
import csv
import dataclasses
import json
import math
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import signal

from tutti.woodwind import bassoon as bn
from tutti.woodwind import bassoon_reed as br
from tutti.woodwind import double_reed as dr
from tutti.woodwind.air import FS_SIM, Controls
from tutti.woodwind.bassoon_design import main_bassoon

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports/woodwind/bassoon/b3"
DATA = ROOT / "data/datasheets"
NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
CMH2O_PA = 98.0665
# Fuks & Sundberg 1996 Table A7 (Bn1), mean cm H2O: the ascending arpeggio Bb1..Bb4 and the
# descending one F4..Bb1, reversed here to run Bb1..F4.
BN1_MIDI = (34, 38, 41, 46, 50, 53, 58, 62, 65, 70)
BN1_UP = {
    "ff": (26, 27, 31, 35, 35, 37, 53, 61, 65, 56),
    "mf": (18, 21, 23, 28, 28, 30, 39, 45, 48, 43),
    "mp": (15, 17, 17, 21, 21, 24, 31, 37, 38, 33),
    "pp": (13, 16, 16, 19, 19, 22, 28, 32, 33, 29),
}
BN1_DOWN = {  # F4 D4 Bb3 F3 D3 Bb2 F2 D2 Bb1, as printed
    "ff": (58, 60, 52, 37, 35, 32, 25, 25, 23),
    "mf": (43, 44, 38, 28, 25, 26, 20, 19, 15),
    "mp": (36, 35, 31, 25, 22, 23, 19, 17, 16),
    "pp": (32, 32, 28, 23, 21, 21, 17, 16, 16),
}
RISE_S = 0.03
DUR_S = 1.5
BODY_S = 0.5
N_WIN = 4
DEC = 8  # the traces kept at FS_SIM / 8 = 12 kHz; the radiated at 48 kHz
CLOSED_REL = 0.01


def midi(name: str) -> int:
    return 12 * (int(name[-1]) + 1) + NAMES.index(name[:-1])


def hz(m: float, a4: float = 440.0) -> float:
    return a4 * 2 ** ((m - 69) / 12)


def breath_pa(m: int, dyn: str) -> float:
    """Bn1's mouth pressure (Pa) for the note at pp / mp / mf / ff. Above Bb4 (Bn1's top) Bb4's,
    scaled by Grothe 2015 Fig. 3's mean mouth pressure re his Bb4 (five bassoons, an artificial
    mouth: its shape over B4-D5, provisional for a player's level)."""
    down = BN1_DOWN[dyn][::-1] + (BN1_UP[dyn][-1],)  # Bb1..F4, then Bb4 (played once)
    avg = [0.5 * (u + d) for u, d in zip(BN1_UP[dyn], down, strict=True)]
    avg[-1] = BN1_UP[dyn][-1]
    pa = float(np.interp(m, BN1_MIDI, avg)) * CMH2O_PA
    if m > BN1_MIDI[-1]:
        g = grothe("pm_pa")
        pa *= g[m]["mean"] / g[BN1_MIDI[-1]]["mean"]
    return pa


def grothe(quantity: str) -> dict[int, dict[str, float]]:
    """Grothe 2015 Fig. 3 / 4 per note: the five bassoons' means, mins and maxes averaged."""
    acc: dict[int, dict[str, list[float]]] = {}
    with open(DATA / "grothe_2015_fig3_fig4.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["quantity"] == quantity:
                acc.setdefault(int(r["midi"]), {}).setdefault(r["stat"], []).append(
                    float(r["value"])
                )
    return {m: {s: float(np.mean(v)) for s, v in d.items()} for m, d in acc.items()}


def intonation() -> dict[int, float]:
    """Grothe thesis Fig. 5.28: the musician's mean tuning per note (cents re A4 = 443 Hz)."""
    with open(DATA / "grothe_2014_fig5_28_intonation.csv", encoding="utf-8") as f:
        return {int(r["midi"]): float(r["dot_c"]) for r in csv.DictReader(f)}


LIP_STAT = {"pp": "max", "mp": "mean", "mf": "mean", "ff": "min"}


def lip_force_n(m: int, dyn: str = "mf", lips: str = "mean") -> float:
    """Grothe's lip force for the note, the five bassoons averaged. 'mean': their mean markers at
    every dynamic. 'paired': pp at the largest in-tune lip force, ff at the smallest, mf at the mean
    (the thesis' Fig. 5.27: the pianissimo is played at F_l,max with p_m,min; as the breath rises
    the lip is readjusted to hold the pitch, Grothe 2015 p. 66-67, and piano takes ~40 % more lip
    force than forte, Grothe 2012)."""
    return grothe("lip_n")[m][LIP_STAT[dyn] if lips == "paired" else "mean"]


GROTHE_VEQ_M3 = br.GROTHE_VEQ_M3


def _ramp(t: np.ndarray, t0: float, dur: float) -> np.ndarray:
    """0 -> 1 over [t0, t0 + dur], a raised cosine."""
    u = np.clip((t - t0) / dur, 0.0, 1.0)
    return 0.5 - 0.5 * np.cos(np.pi * u)


def attack(t: np.ndarray, pm: float, kind: str = "tongued") -> tuple[np.ndarray, np.ndarray]:
    """The mouth pressure and the tongue. 'tongued': the oboe's player (double_reed.BREATH_ON_S,
    TONGUE_DELAY_S, TONGUE_MOVE_S, ATTACK_OVER_PA, ATTACK_FALL_S: Fuks & Sundberg 1996 Fig. 7's
    overshoot, measured on the oboe; provisional for the bassoon, plan B5): the tongue holds the
    reed shut while the breath builds to pm + the overshoot, lets go, and the overshoot falls back
    to pm. 'breath': a plain rise over RISE_S, no tongue."""
    if kind == "breath":
        return pm * _ramp(t, 0.0, RISE_S), np.zeros(t.size)
    t_go = dr.TONGUE_DELAY_S
    t_fall = t_go + dr.TONGUE_MOVE_S
    over = dr.ATTACK_OVER_PA * (_ramp(t, 0.0, dr.BREATH_ON_S) - _ramp(t, t_fall, dr.ATTACK_FALL_S))
    mouth = pm * _ramp(t, 0.0, dr.BREATH_ON_S) + over
    tongue = 1.0 - _ramp(t, t_go, dr.TONGUE_MOVE_S)
    return mouth, tongue


def play(
    note: str,
    dyn: str,
    lip_n: float | None = None,
    dur_s: float = DUR_S,
    kind: str = "tongued",
    lips: str = "paired",
    veq: bool = True,
    sr_scale: float = 1.0,
    chimneys: bool = False,
    reed_kw: dict | None = None,
    wall: str = "engine",
    full: bool = False,
) -> dict:
    """One note. ``reed_kw``: probes, BassoonReed fields set after the embouchure (and 'q_scale',
    the reed's Qr scaled). ``wall``: the bore's wall loss, a key of WALLS. ``full``: also keep the
    reed's area / S0, the mouthpiece pressure and the flow at FS_SIM ('*_full'; the edges'
    measure, scripts/woodwind/bassoon_corners.py)."""
    m = midi(note)
    body = main_bassoon()
    bore = body.bore(reed=True)
    area = np.zeros((1, len(body.holes)))
    for h, share in bn.hole_fractions(note).items():  # share 1 but for a half-holed finger
        area[0, h] = share * math.pi * body.holes[h].b_m ** 2
    pm = breath_pa(m, dyn)
    lip = lip_force_n(m, dyn, lips) if lip_n is None else lip_n
    n = int(dur_s * FS_SIM)
    t = np.arange(n) / FS_SIM
    ctl = Controls(*attack(t, pm, kind), hole_area_m2=area)
    reed = br.embouchure(lip)
    if sr_scale != 1.0:
        reed = dataclasses.replace(reed, swept_length_m=reed.swept_length_m * sr_scale)
    if reed_kw:
        kw = dict(reed_kw)
        q = kw.pop("q", reed.q) * kw.pop("q_scale", 1.0)
        reed = dataclasses.replace(reed, q=q, **kw)
    if veq:
        reed = br.with_grothe_veq(reed, body.reed_channel_m3())
    t0 = time.perf_counter()
    out = br.simulate(
        bore, ctl, reed, chimneys=chimneys, wall=WALLS[wall], probe_x_m=PROBE_X_M if full else None
    )
    el = time.perf_counter() - t0
    tr = signal.decimate(
        np.stack([out["mouthpiece"], out["reed"] / reed.s0_m2, out["flow"]]), DEC, ftype="fir"
    )
    rad = signal.decimate(out["radiated"], 2, ftype="fir")
    extra = (
        {
            "reed_s0_full": out["reed"] / reed.s0_m2,
            "mouthpiece_full": out["mouthpiece"],
            "flow_full": out["flow"],
            "probe_full": out["probe"],
        }
        if full
        else {}
    )
    return {
        **extra,
        "note": note,
        "midi": m,
        "dyn": dyn,
        "pm_pa": pm,
        "lip_n": lip,
        "reed": reed.__dict__,
        "elapsed_s": el,
        "dur_s": dur_s,
        "fs_trace": FS_SIM / DEC,
        "mouthpiece": tr[0].astype(np.float32),
        "reed_s0": tr[1].astype(np.float32),
        "flow": tr[2].astype(np.float32),
        "radiated": rad.astype(np.float32),
        "closed_full": float(
            np.mean(out["reed"][int(BODY_S * FS_SIM) :] < CLOSED_REL * reed.s0_m2)
        ),
    }


# ``play(full=True)``'s pressure probe, from the reed's tip: Ishibashi & Idogawa 1985's probe
# microphone sat 30-40 mm in (the bocal's entrance, p. 753), Grothe 2015's reed pressure at 30 mm.
PROBE_X_M = 0.035

# The bore's wall loss: the engine's (air.loss_terms, series only) or fitted to Grothe's measured
# impedance (bassoon_reed.GROTHE_WALL; docs/woodwind/BASSOON_PP_HANDOFF.md lead 1).
WALLS = {"engine": None, "grothe": br.GROTHE_WALL}


def _play(args):
    return play(*args)


def regime(cents: float) -> str:
    if not math.isfinite(cents):
        return "none"
    for name, c in (("note", 0), ("octave", 1200), ("twelfth", 1902), ("2oct", 2400)):
        if abs(cents - c) < 150:
            return name
    if abs(cents + 1200) < 150:
        return "sub-octave"
    return f"{cents:+.0f}c"


def analyse(r: dict) -> dict:
    import bassoon_reed_check as chk  # scripts/woodwind, beside this script

    fs = r["fs_trace"]
    x = r["mouthpiece"].astype(float)
    s = r["reed_s0"].astype(float)
    q = r["flow"].astype(float)
    a = int(BODY_S * fs)
    edges = np.linspace(a, x.size, N_WIN + 1).astype(int)
    f0s, pulses, regs = [], [], []
    for i0, i1 in zip(edges, edges[1:], strict=False):
        seg = x[i0:i1] - x[i0:i1].mean()
        if np.sqrt(np.mean(seg**2)) < 0.02 * r["pm_pa"]:
            f0, k = float("nan"), 0
        else:
            f0, k = chk.harmonic_f0(seg, fs, fmin=0.6 * hz(r["midi"]))
        f0s.append(f0)
        pulses.append(k)
        regs.append(regime(1200 * math.log2(f0 / hz(r["midi"])) if math.isfinite(f0) else math.nan))
    body = x[a:]
    cents = [1200 * math.log2(f / hz(r["midi"])) for f in f0s if math.isfinite(f)]
    on = [c for c, g in zip(cents, regs, strict=False) if g == "note"]
    return {
        "note": r["note"],
        "midi": r["midi"],
        "dyn": r["dyn"],
        "pm_pa": r["pm_pa"],
        "lip_n": r["lip_n"],
        "s0_mm2": r["reed"]["s0_m2"] * 1e6,
        "pM_pa": r["reed"]["p_m_pa"],
        "fr_hz": r["reed"]["f_hz"],
        "regimes": regs,
        "f0_hz": f0s,
        "pulses": pulses,
        "cents": float(np.median(on)) if on else None,
        "spread_c": float(max(on) - min(on)) if len(on) > 1 else None,
        "closed": float(np.mean(s[a:] < CLOSED_REL)),
        "pr_rms_pa": float(np.std(body)),
        "flow_m3s": float(np.mean(q[a:])),
        "elapsed_s": r["elapsed_s"],
    }


def run(
    notes: list[str],
    dyns: list[str],
    jobs: int,
    name: str,
    kind: str = "tongued",
    lips: str = "paired",
    veq: bool = True,
    sr_scale: float = 1.0,
    chimneys: bool = False,
    wall: str = "engine",
) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    tasks = [
        (n, d, None, DUR_S, kind, lips, veq, sr_scale, chimneys, None, wall)
        for n in notes
        for d in dyns
    ]
    t0 = time.perf_counter()
    rows = []
    sig = {}
    with ProcessPoolExecutor(jobs) as ex:
        for r in ex.map(_play, tasks):
            a = analyse(r)
            rows.append(a)
            k = f"{r['note']}_{r['dyn']}"
            for key in ("mouthpiece", "reed_s0", "flow", "radiated"):
                sig[f"{k}_{key}"] = r[key]
            print(line(a), flush=True)
    sig["fs_trace"] = FS_SIM / DEC
    sig["fs_radiated"] = FS_SIM / 2
    np.savez_compressed(OUT / f"{name}_signals.npz", **sig)
    meta = {
        "attack": kind,
        "lips": lips,
        "veq": veq,
        "sr_scale": sr_scale,
        "chimneys": chimneys,
        "wall": wall,
        "rise_s": RISE_S,
        "dur_s": DUR_S,
        "body_s": BODY_S,
        "n_win": N_WIN,
        "wall_s": time.perf_counter() - t0,
        "jobs": jobs,
    }
    (OUT / f"{name}.json").write_text(
        json.dumps({"meta": meta, "rows": rows}, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"-> {OUT / name}.json ({meta['wall_s']:.0f} s wall)")


def line(a: dict) -> str:
    c = "   -  " if a["cents"] is None else f"{a['cents']:+5.0f}c"
    sp = "" if a["spread_c"] is None else f" (+-{a['spread_c'] / 2:.0f})"
    return (
        f"{a['note']:4} {a['dyn']:2} pm {a['pm_pa'] / 1e3:4.2f} kPa lip {a['lip_n']:4.2f} N | "
        f"{c}{sp:8} {'/'.join(a['regimes']):28} closed {a['closed']:4.2f} "
        f"prms {a['pr_rms_pa'] / 1e3:4.2f} kPa flow {a['flow_m3s'] * 1e4:4.2f}e-4 "
        f"[{a['elapsed_s'] / DUR_S:.0f}x]"
    )


def ramp_one(note: str, pmax: float, up_s: float, down_s: float, wall: str = "engine") -> dict:
    """The breath up 0 -> pmax and back (no tongue) at the note's lip force: the regime per 0.25 s
    window, so where the note starts on the rise and where it stops on the fall."""
    m = midi(note)
    body = main_bassoon()
    area = np.zeros((1, len(body.holes)))
    for h, share in bn.hole_fractions(note).items():
        area[0, h] = share * math.pi * body.holes[h].b_m ** 2
    nu, nd = int(up_s * FS_SIM), int(down_s * FS_SIM)
    mouth = np.concatenate([np.linspace(0, pmax, nu), np.linspace(pmax, 0, nd)])
    reed = br.embouchure(lip_force_n(m))
    out = br.simulate(
        body.bore(reed=True), Controls(mouth, np.zeros(mouth.size), area), reed, wall=WALLS[wall]
    )
    import bassoon_reed_check as chk

    fs = FS_SIM / DEC
    x = signal.decimate(out["mouthpiece"], DEC, ftype="fir")
    s = signal.decimate(out["reed"] / reed.s0_m2, DEC, ftype="fir")
    pmd = mouth[::DEC][: x.size]
    w = int(0.25 * fs)
    rows = []
    for k in range(0, x.size - w + 1, w):
        seg = x[k : k + w] - x[k : k + w].mean()
        p = float(pmd[k : k + w].mean())
        if np.sqrt(np.mean(seg**2)) < max(0.02 * p, 5.0):
            g, c = "silent", None
        else:
            f0, _ = chk.harmonic_f0(seg, fs, fmin=0.6 * hz(m))
            c = 1200 * math.log2(f0 / hz(m)) if math.isfinite(f0) else None
            g = regime(c if c is not None else math.nan)
        rows.append(
            {
                "t_s": (k + w / 2) / fs,
                "p_pa": p,
                "regime": g,
                "cents": c,
                "rms_pa": float(np.std(seg)),
                "closed": float(np.mean(s[k : k + w] < CLOSED_REL)),
                "up": k + w / 2 < nu / DEC,
            }
        )
    return {"note": note, "midi": m, "lip_n": lip_force_n(m), "rows": rows}


def _ramp_one(args):
    return ramp_one(*args)


def ramps(
    notes: list[str],
    pmax: float,
    up_s: float,
    down_s: float,
    jobs: int,
    name: str,
    wall: str = "engine",
) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    docs = []
    with ProcessPoolExecutor(jobs) as ex:
        for d in ex.map(_ramp_one, [(n, pmax, up_s, down_s, wall) for n in notes]):
            docs.append(d)
            print(ramp_line(d), flush=True)
    (OUT / f"{name}.json").write_text(
        json.dumps(docs, indent=1) + "\n", encoding="utf-8", newline="\n"
    )


def ramp_line(d: dict) -> str:
    """The regimes in order with the pressure where each begins (u rising, d falling)."""
    parts, prev = [], None
    for r in d["rows"]:
        g = r["regime"]
        if g != prev:
            c = "" if r["cents"] is None or g != "note" else f"{r['cents']:+.0f}c"
            parts.append(f"{'u' if r['up'] else 'd'}{r['p_pa'] / 1e3:.1f}:{g}{c}")
            prev = g
    return f"{d['note']:4} lip {d['lip_n']:.2f} N  " + " ".join(parts)


def passive(played: str, wall: str = "engine") -> None:
    """The tube's resonances beside the played notes (no engine change):
    - the first peak at the bocal's input (Petersen's x = 0) against Petersen's measured one;
    - with the reed's channel in front (the engine's bore), and the played pitch against it (the
      reed's pull) from the run ``played``;
    - the shift if the reed's equivalent volume were Grothe's 1.9 cm^3: our channel's own volume is
      in the bore, the blades' pumping adds ``pump`` (its small-signal volume rho c^2 l_b dS/dp at
      the note's lips); the rest a lumped volume at the input;
    - the peaks' heights re the first, and for Bb1 / F3 Grothe's measured (thesis Fig. 2.14 e, g;
      his bassoon, not Petersen's) at the bocal's tip."""
    from tutti.woodwind import bore_impedance as bi
    from tutti.woodwind.air import RHO, C

    rows_played = {
        (r["note"], r["dyn"]): r
        for r in json.loads((OUT / f"{played}.json").read_text(encoding="utf-8"))["rows"]
    }
    meas: dict[str, list[float]] = {}
    with open(DATA / "petersen_2021_fig2_peaks.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            meas.setdefault(r["fingering"], []).append(float(r["f_hz"]))
    body = main_bassoon()
    notes = list(bn.FIRST_REGISTER)
    area = np.zeros((len(notes), len(body.holes)))
    for i, n in enumerate(notes):
        for h in bn.open_holes(n):
            area[i, h] = math.pi * body.holes[h].b_m ** 2
    freqs = np.geomspace(40.0, 2500.0, 6000)
    w = WALLS[wall]
    z_bocal = bi.input_impedance(body.bore(reed=False), area, freqs, wall=w)
    bore_r = body.bore(reed=True)
    shift = bore_r.hole_x_m[0] - body.holes[0].x_m
    xs = np.linspace(0, shift, 400)
    v_channel = float(np.trapezoid(math.pi * bore_r.radius(xs) ** 2, xs))
    z_reed = bi.input_impedance(bore_r, area, freqs, wall=w)
    print(f"the reed's channel in the bore: {v_channel * 1e6:.2f} cm^3 over {shift * 1e3:.0f} mm")
    print(
        "note  Petersen f1 | model f1 c re P. | +reed f1 Hz | played (dyn: c re +reed f1) | "
        "pump cm3 | +Veq 1.9: f1 c, f2 c, f3 c | |Z| peaks 2-5 re 1 (dB)"
    )
    for i, n in enumerate(notes):
        pk_b = bi.peaks(z_bocal[i], freqs, floor=0.02)
        pk_r = bi.peaks(z_reed[i], freqs, floor=0.02)
        f1m = meas[n][0]
        c_tube = 1200 * math.log2(pk_b[0][0] / f1m)
        played_s = []
        for d in ("pp", "mf", "ff"):
            r = rows_played.get((n, d))
            if r and r["cents"] is not None:
                f_play = hz(r["midi"]) * 2 ** (r["cents"] / 1200)
                played_s.append(f"{d} {1200 * math.log2(f_play / pk_r[0][0]):+.0f}")
            else:
                played_s.append(f"{d}  -")
        reed = br.embouchure(lip_force_n(midi(n)))
        pump = RHO * C * C * reed.swept_length_m * reed.gamma * reed.s0_m2 / reed.p_m_pa
        extra = max(GROTHE_VEQ_M3 - v_channel - pump, 0.0)
        z_v = bi.input_impedance(bore_r, area[i : i + 1], freqs, reed_volume_m3=pump, wall=w)[0]
        z_g = bi.input_impedance(
            bore_r, area[i : i + 1], freqs, reed_volume_m3=pump + extra, wall=w
        )[0]
        pv, pg = bi.peaks(z_v, freqs, floor=0.02), bi.peaks(z_g, freqs, floor=0.02)
        dv = [1200 * math.log2(pg[k][0] / pv[k][0]) for k in range(3)]
        hts = [20 * math.log10(pk_b[k][1] / pk_b[0][1]) for k in range(1, 5)]
        print(
            f"{n:4} {f1m:6.1f} | {c_tube:+5.0f} | {pk_r[0][0]:6.1f} | {', '.join(played_s):24} | "
            f"{pump * 1e6:.2f} | {dv[0]:+4.0f} {dv[1]:+4.0f} {dv[2]:+4.0f} | "
            + " ".join(f"{h:+5.1f}" for h in hts)
        )
    # Grothe's measured heights (Fig. 2.14 e, g) against the model's at the bocal's input
    zg: dict[tuple[str, str], list[tuple[float, float]]] = {}
    with open(DATA / "grothe_2014_fig2_14_impedance.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            zg.setdefault((r["fingering"], r["curve"]), []).append(
                (float(r["f_hz"]), float(r["z_pa_s_m3"]))
            )
    for fing in ("A#1", "F3"):
        for curve in ("exp", "num"):
            fz = np.array(sorted(zg[(fing, curve)]))
            grid = np.linspace(max(fz[0, 0], 30.0), 2400.0, 8000)
            # the digitized polyline is a stair at the drawing's precision: the peaks by
            # prominence (3 dB) on its log, each refined as the curve's maximum within it
            lz = 20 * np.log10(np.interp(grid, fz[:, 0], fz[:, 1]))
            k, _ = signal.find_peaks(lz, prominence=3.0)
            pk = [(float(grid[j]), float(10 ** (lz[j] / 20))) for j in k if grid[j] < 700]
            print(
                f"Grothe {fing} {curve}: "
                + " ".join(f"{p[0]:.0f}Hz {20 * math.log10(p[1] / pk[0][1]):+.1f}" for p in pk[:10])
            )
        i = notes.index(fing)
        pk_b = [p for p in bi.peaks(z_bocal[i], freqs, floor=0.02) if p[0] < 700]
        print(
            f"model  {fing}    : "
            + " ".join(f"{p[0]:.0f}Hz {20 * math.log10(p[1] / pk_b[0][1]):+.1f}" for p in pk_b[:10])
        )


def compare(names: list[str]) -> None:
    """The runs side by side: notes on their own regime for the whole sustain (of 60), their pitch
    re A440 and re the musicians' tendency (Grothe Fig. 5.28, re 443 -> +11.7 c), and how many sit
    in Grothe's measured ranges: the closed share 0.1-0.45 (Table 1), the reed pressure's rms and
    the mean flow within the five bassoons' per-note min-max (Fig. 4, averaged)."""
    gp, gq = grothe("pr_rms_pa"), grothe("flow_m3s")
    tend = intonation()
    off = 1200 * math.log2(443 / 440)
    print(
        "run            whole  rms c A440  rms c re tendency  closed in  prms in  flow in  "
        "(of the whole notes)"
    )
    for name in names:
        rows = json.loads((OUT / f"{name}.json").read_text(encoding="utf-8"))["rows"]
        ok = [r for r in rows if all(g == "note" for g in r["regimes"])]
        c = np.array([r["cents"] for r in ok])
        t = np.array([r["cents"] - tend[r["midi"]] - off for r in ok])
        cl = sum(0.1 <= r["closed"] <= 0.45 for r in ok)
        pr = sum(gp[r["midi"]]["min"] <= r["pr_rms_pa"] <= gp[r["midi"]]["max"] for r in ok)
        fl = sum(gq[r["midi"]]["min"] <= r["flow_m3s"] <= gq[r["midi"]]["max"] for r in ok)
        print(
            f"{name:14} {len(ok):2}/{len(rows)}   {np.sqrt(np.mean(c**2)):6.0f}      "
            f"{np.sqrt(np.mean(t**2)):6.0f}             {cl:2}        {pr:2}       {fl:2}"
        )
        by = {}
        for r in rows:
            by.setdefault(r["note"], []).append(
                "o" if all(g == "note" for g in r["regimes"]) else "."
            )
        print("   " + " ".join(f"{n}:{''.join(v)}" for n, v in by.items()))


TINYSOL = ROOT / "real instrument samples/TinySOL bassoon"
GROTHE_FORMANTS_HZ = ((540, 110), (1200, 180), (1900, 200), (3100, 600))  # Grothe 2015 Table 1


def formants(x: np.ndarray, fs: float, n: int = 4) -> list[float]:
    """F1-F4 the way Grothe measured them as near as we can (his: Praat's Burg LPC, four formants
    up to 5 kHz, 1 s of sound): resampled to 10 kHz, pre-emphasis 0.97, 50 ms Hamming frames every
    25 ms, autocorrelation LPC of order 10 (``tutti.voice.reference.lpc``); per frame the roots
    above 200 Hz with bandwidths under 1.5 kHz, the median of each rank over the frames."""
    from tutti.voice.reference import lpc

    y = signal.resample_poly(x, 10_000, int(round(fs)))
    w, hop = 500, 250
    per: list[list[float]] = [[] for _ in range(n)]
    for k in range(0, y.size - w, hop):
        seg = y[k : k + w]
        seg = np.append(seg[0], seg[1:] - 0.97 * seg[:-1]) * np.hamming(w)
        if not np.any(seg):
            continue
        a = lpc(seg, 10)
        cand = sorted(
            np.angle(r) * 1e4 / (2 * np.pi)
            for r in np.roots(a)
            if r.imag > 0
            and -np.log(abs(r)) * 1e4 / np.pi < 1500
            and np.angle(r) * 1e4 / (2 * np.pi) > 200
        )
        for i, f in enumerate(cand[:n]):
            per[i].append(f)
    return [float(np.median(v)) if v else float("nan") for v in per]


def harmonic_centroid_hz(x: np.ndarray, fs: float, f0: float) -> float:
    """The harmonic spectral centroid (Grothe 2015's hsc): the harmonics' amplitude-weighted mean
    frequency, harmonics read as the peak within +-3 % of each h f0 (``core.reference.tone``'s
    rule), up to 5 kHz."""
    xx = x - x.mean()
    nper = min(1 << 15, 1 << int(np.log2(xx.size)))
    f, p = signal.welch(xx, fs, nperseg=nper, window="hann")
    hs, amps = [], []
    for h in range(1, int(5000 / f0) + 1):
        m = (f > h * f0 * 0.97) & (f < h * f0 * 1.03)
        if np.any(m):
            hs.append(h * f0)
            amps.append(np.sqrt(p[m].max()))
    hs, amps = np.array(hs), np.array(amps)
    return float(np.sum(hs * amps) / np.sum(amps))


def _sustain(x: np.ndarray, fs: float, t0: float, t1: float | None = None) -> np.ndarray:
    i1 = x.size if t1 is None else int(t1 * fs)
    return x[int(t0 * fs) : i1].astype(float)


def tinysol(note: str, dyn: str) -> tuple[np.ndarray, float] | None:
    """TinySOL's ordinario note as recorded (the '-N-N' files; the rest were retuned), its sustain:
    from the level's settling to its fall (within 6 dB of its median over the note's loud part)."""
    import soundfile as sf

    path = TINYSOL / f"Bn-ord-{note}-{dyn}-N-N.wav"
    if not path.exists():
        return None
    x, fs = sf.read(path)
    x = x if x.ndim == 1 else x.mean(axis=1)
    hop = int(0.01 * fs)
    lv = np.array(
        [10 * np.log10(np.mean(x[k : k + hop] ** 2) + 1e-20) for k in range(0, x.size - hop, hop)]
    )
    loud = np.flatnonzero(lv > lv.max() - 20)
    med = np.median(lv[loud])
    on = np.flatnonzero(lv > med - 6)
    a, b = on[0] + 10, on[-1] - 10  # 0.1 s in from the onset and the release
    if b - a < 30:
        return None
    return x[a * hop : b * hop], float(fs)


def tone_check(name: str) -> None:
    """The radiated tone of the whole notes of run ``name`` against TinySOL's same note and
    dynamic: F1-F4 and the harmonic centroid, beside Grothe 2015 Table 1 (formants 540 / 1200 / 1900
    / 3100 Hz, radiated centroid 580-1500 Hz). Writes both at -20 LUFS to b3/listen/ (git-ignored)
    for the ear, each the note's sustain."""
    import soundfile as sf

    from tutti.core.common import FS, loudness_gain

    doc = json.loads((OUT / f"{name}.json").read_text(encoding="utf-8"))
    sig = np.load(OUT / f"{name}_signals.npz")
    fs_r = float(sig["fs_radiated"])
    listen = OUT / "listen"
    listen.mkdir(parents=True, exist_ok=True)
    print(
        f"Grothe 2015 Table 1: F1-F4 {[f for f, _ in GROTHE_FORMANTS_HZ]} Hz (+-"
        f"{[s for _, s in GROTHE_FORMANTS_HZ]}), radiated centroid 580-1500 Hz"
    )
    print("note dyn | model F1-F4 Hz            hsc  | TinySOL F1-F4 Hz          hsc")
    res = {"model": [], "tinysol": []}
    for r in doc["rows"]:
        if not all(g == "note" for g in r["regimes"]):
            continue
        k = f"{r['note']}_{r['dyn']}"
        x = _sustain(sig[f"{k}_radiated"], fs_r, BODY_S)
        f0 = hz(r["midi"]) * 2 ** (r["cents"] / 1200)
        fm, cm = formants(x, fs_r), harmonic_centroid_hz(x, fs_r, f0)
        res["model"].append(fm + [cm])
        y48 = signal.resample_poly(x, FS, int(fs_r))
        sf.write(listen / f"{name}_{k}.wav", (y48 * loudness_gain(y48)).astype(np.float32), FS)
        ts = tinysol(r["note"], r["dyn"])
        if ts is None:
            ft, ct = [math.nan] * 4, math.nan
        else:
            xt, fst = ts
            ft, ct = formants(xt, fst), harmonic_centroid_hz(xt, fst, hz(r["midi"]))
            res["tinysol"].append(ft + [ct])
            t48 = signal.resample_poly(xt, FS, int(fst))
            sf.write(listen / f"tinysol_{k}.wav", (t48 * loudness_gain(t48)).astype(np.float32), FS)
        print(
            f"{r['note']:4} {r['dyn']:2}  | {' '.join(f'{v:5.0f}' for v in fm)}  {cm:5.0f} | "
            f"{' '.join(f'{v:5.0f}' for v in ft)}  {ct:5.0f}"
        )
    for key, rows in res.items():
        a = np.array(rows)
        print(
            f"{key:8} median F1-F4 {np.nanmedian(a[:, :4], axis=0).round(0).tolist()} Hz, "
            f"centroid median {np.nanmedian(a[:, 4]):.0f} Hz (n {len(rows)})"
        )


BANDS_HZ = (63, 125, 250, 500, 1000, 2000, 4000, 8000)  # octave bands' centres
PHIL = ROOT / "real instrument samples/Philharmonia bassoon/bassoon"
PHIL_DYN = {"pp": "piano", "mf": "mezzo-forte", "ff": "fortissimo"}


def band_levels(x: np.ndarray, fs: float) -> np.ndarray:
    """The octave bands' power re the whole (dB), from a Welch spectrum of the sustain."""
    xx = x - x.mean()
    nper = min(1 << 14, 1 << int(np.log2(xx.size)))
    f, pw = signal.welch(xx, fs, nperseg=nper, window="hann")
    tot = pw[(f > 40) & (f < 11_300)].sum()
    out = []
    for fc in BANDS_HZ:
        m = (f >= fc / math.sqrt(2)) & (f < fc * math.sqrt(2))
        out.append(10 * math.log10(pw[m].sum() / tot + 1e-12))
    return np.array(out)


def _trim(x: np.ndarray, fs: float) -> np.ndarray | None:
    """The sustain: from the level's settling to its fall (within 6 dB of its loud part's median),
    0.1 s in from each end."""
    hop = int(0.01 * fs)
    lv = np.array(
        [10 * np.log10(np.mean(x[k : k + hop] ** 2) + 1e-20) for k in range(0, x.size - hop, hop)]
    )
    loud = np.flatnonzero(lv > lv.max() - 20)
    on = np.flatnonzero(lv > np.median(lv[loud]) - 6)
    a, b = on[0] + 10, on[-1] - 10
    return None if b - a < 30 else x[a * hop : b * hop]


def philharmonia(note: str, dyn: str) -> tuple[np.ndarray, float] | None:
    """Philharmonia's 1.5 s (else 1 s) 'normal' note at pp -> piano, mf -> mezzo-forte, ff ->
    fortissimo, its sustain (MP3 64 kbit/s: trusted to ~5 kHz)."""
    import soundfile as sf

    nm = note.replace("#", "s")
    for length in ("15", "1"):
        path = PHIL / f"bassoon_{nm}_{length}_{PHIL_DYN[dyn]}_normal.mp3"
        if path.exists():
            x, fs = sf.read(path)
            x = x if x.ndim == 1 else x.mean(axis=1)
            y = _trim(x, fs)
            return None if y is None else (y, float(fs))
    return None


def bands(name: str, show_notes: bool = False) -> dict:
    """The radiated tone's octave bands (re each note's whole) of run ``name``'s whole notes against
    TinySOL's and Philharmonia's same note and dynamic: model - reference (dB) per band, the median
    over notes, by dynamic and register (Bb1-F2, F#2-F3). Positive: the model has too much there."""
    doc = json.loads((OUT / f"{name}.json").read_text(encoding="utf-8"))
    sig = np.load(OUT / f"{name}_signals.npz")
    fs_r = float(sig["fs_radiated"])
    diffs: dict[tuple[str, str, str], list[np.ndarray]] = {}
    for r in doc["rows"]:
        if not all(g == "note" for g in r["regimes"]):
            continue
        x = _sustain(sig[f"{r['note']}_{r['dyn']}_radiated"], fs_r, BODY_S)
        bm = band_levels(x, fs_r)
        reg = "low" if r["midi"] <= midi("F2") else "upper"
        for ref, get in (("TinySOL", tinysol), ("Phil", philharmonia)):
            got = get(r["note"], r["dyn"])
            if got is None:
                continue
            d = bm - band_levels(*got)
            diffs.setdefault((ref, r["dyn"], reg), []).append(d)
            diffs.setdefault((ref, "all", "all"), []).append(d)
            if show_notes and ref == "TinySOL":
                print(f"{r['note']:4} {r['dyn']:2} " + " ".join(f"{v:+5.1f}" for v in d))
    print(f"{name}: model - reference, octave bands re the whole (dB); n notes")
    print("ref      dyn reg    " + " ".join(f"{b:>6}" for b in BANDS_HZ))
    res = {}
    for key in sorted(diffs):
        med = np.median(np.array(diffs[key]), axis=0)
        res["/".join(key)] = med.round(1).tolist()
        print(
            f"{key[0]:8} {key[1]:3} {key[2]:6} "
            + " ".join(f"{v:+6.1f}" for v in med)
            + f"  n {len(diffs[key])}"
        )
    return res


def screen(name: str) -> None:
    """``describe.py`` on every note of run ``name`` (the radiated, attack included) and, held out,
    on TinySOL's same notes as recorded: a real note should read 'note'. Its thresholds were set on
    the clarinet and oboe (plan B0: recalibrate for the bassoon), so TinySOL's reading says how far
    to trust it here."""
    from tutti.woodwind import describe as ds

    doc = json.loads((OUT / f"{name}.json").read_text(encoding="utf-8"))
    sig = np.load(OUT / f"{name}_signals.npz")
    fs_r = float(sig["fs_radiated"])
    seen = set()
    for r in doc["rows"]:
        x = sig[f"{r['note']}_{r['dyn']}_radiated"].astype(float)
        d = ds.describe(x, fs_r, r["midi"])
        line_ = f"{r['note']:4} {r['dyn']:2} model: {ds.sentence(d) or '-'}"
        ts = None if (r["note"], r["dyn"]) in seen else tinysol_full(r["note"], r["dyn"])
        seen.add((r["note"], r["dyn"]))
        if ts is not None:
            line_ += f"   | TinySOL: {ds.sentence(ds.describe(ts[0], ts[1], r['midi'])) or '-'}"
        print(line_)


def tinysol_full(note: str, dyn: str) -> tuple[np.ndarray, float] | None:
    import soundfile as sf

    path = TINYSOL / f"Bn-ord-{note}-{dyn}-N-N.wav"
    if not path.exists():
        return None
    x, fs = sf.read(path)
    return (x if x.ndim == 1 else x.mean(axis=1)), float(fs)


def report(name: str) -> None:
    doc = json.loads((OUT / f"{name}.json").read_text(encoding="utf-8"))
    gl = grothe("lip_n")
    gp = grothe("pr_rms_pa")
    gq = grothe("flow_m3s")
    gm = grothe("pm_pa")
    tend = intonation()
    off443 = 1200 * math.log2(443 / 440)
    print(
        "note dyn  pm kPa (G mean)  cents A440 (musician re A440)  regimes   closed  "
        "prms kPa (G min-max)  flow e-4 (G min-max)"
    )
    for a in doc["rows"]:
        m = a["midi"]
        c = "  -  " if a["cents"] is None else f"{a['cents']:+5.0f}"
        print(
            f"{a['note']:4} {a['dyn']:2}  {a['pm_pa'] / 1e3:4.2f} ({gm[m]['mean'] / 1e3:4.2f})   "
            f"{c} ({tend[m] + off443:+4.0f})   {'/'.join(r[:4] for r in a['regimes']):20} "
            f"{a['closed']:4.2f}   {a['pr_rms_pa'] / 1e3:4.2f} ({gp[m]['min'] / 1e3:4.2f}-"
            f"{gp[m]['max'] / 1e3:4.2f})   {a['flow_m3s'] * 1e4:5.2f} ({gq[m]['min'] * 1e4:4.2f}-"
            f"{gq[m]['max'] * 1e4:4.2f})  lip {a['lip_n']:.2f} ({gl[m]['min']:.1f}-"
            f"{gl[m]['max']:.1f})"
        )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "what",
        choices=("play", "report", "ramp", "passive", "compare", "tone", "screen", "bands"),
    )
    ap.add_argument("--runs", nargs="*", default=["first", "paired", "paired_veq"])
    ap.add_argument("--notes", nargs="*", default=list(bn.FIRST_REGISTER))
    ap.add_argument("--dyn", nargs="*", default=["pp", "mf", "ff"])
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--name", default="main")
    ap.add_argument("--attack", choices=("tongued", "breath"), default="tongued")
    ap.add_argument("--lips", choices=("mean", "paired"), default="paired")
    ap.add_argument(
        "--sr-scale", type=float, default=1.0, help="probe: the blades' surface Sr x this"
    )
    ap.add_argument(
        "--no-veq", dest="veq", action="store_false", help="without the lump to Grothe's 1.9 cm^3"
    )
    ap.add_argument(
        "--chimneys", action="store_true", help="probe: the closed chimneys resonate (heard worse)"
    )
    ap.add_argument("--wall", choices=tuple(WALLS), default="engine", help="the bore's wall loss")
    ap.add_argument("--pmax", type=float, default=7000.0)
    ap.add_argument("--up", type=float, default=4.0)
    ap.add_argument("--down", type=float, default=4.0)
    a = ap.parse_args()
    if a.what == "play":
        run(a.notes, a.dyn, a.jobs, a.name, a.attack, a.lips, a.veq, a.sr_scale, a.chimneys, a.wall)
    elif a.what == "screen":
        screen(a.name)
    elif a.what == "tone":
        tone_check(a.name)
    elif a.what == "bands":
        bands(a.name, show_notes=True)
    elif a.what == "compare":
        compare(a.runs)
    elif a.what == "passive":
        passive(a.name, a.wall)
    elif a.what == "ramp":
        ramps(a.notes, a.pmax, a.up, a.down, a.jobs, a.name, a.wall)
    else:
        report(a.name)
