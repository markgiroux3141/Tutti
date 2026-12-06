"""D0, the oboe's dynamics measured (2026-12-06; docs/woodwind/OBOE_DYNAMICS_PLAN.md). Probes only:
the main oboe on the Rust engine (``oboe_design.simulate``), its controls reshaped per sample;
nothing in the engine or the instrument changes.

    OPENBLAS_NUM_THREADS=1 uv run python scripts/woodwind/oboe_dynamics.py \
        swell|breath|lips|iowa|all
        [--notes A#3 C4 ...] [--workers 6]

- ``swell``: today's player, a messa di voce pp -> ff -> pp over SWELL_S (``dynamics.curve``
  "<>100", the breath and the embouchure following, as K. 314 plays: ``dynamics.oboe_embouchure``).
- ``breath``: the mf embouchure held, the breath alone ramped 0 -> BREATH_TOP x Ob1's mf -> 0 over
  RAMP_S each way, untongued: where the note starts and stops, how fast the level grows over the
  first 1.3 kPa above its start (Almeida 2016 Fig. 3, a machine-blown YOB-441 C#5: ~11 dB, read by
  eye, docs/woodwind/OBOE_DEPTH_PLAN.md "The darkness") and the hysteresis between the two.
- ``lips``: Ob1's mf breath held, the reed's rest opening S0 swept 1 -> PINCH_LO -> 1 -> OPEN_HI ->
  1 under two laws of the lips:
  - ``ks``: the area stiffness k_s / f, p_M held (S-A, docs/woodwind/OBOE_DEPTH_PLAN.md: the lips
    pinch the reed stiffer, its closing pressure unchanged);
  - ``pm``: p_M x f, k_s held (Grothe 2014 Sec. 4.3, bassoon: the closing pressure proportional to
    the slit under the lip, "tight embouchures, with small slit heights, are required to play
    softly").
- ``iowa``: Iowa MIS's per-note level and top at pp / mf / ff (the reference for the steps).

Per window (WIN_S, hop WIN_S / 2): the drive (velocity, breath Pa, S0 factor), whether the note
speaks (``oboe.sounding``'s criteria as ``woodwind_swell_study``: the staple's AC over 500 Pa rms,
within 50 c, periodic), the radiated level (dB), its top (power over 4 kHz re the total, dB), h1 re
the total (dB), and the share of the period the reed is shut (opening < 2 % of S0,
``oboe_reed_edge.score``'s). Writes reports/woodwind/oboe/dynamics/<kind>.json and listening files
(-20 LUFS).
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import os
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from tutti.woodwind import air  # noqa: E402
from tutti.woodwind import double_reed as dr  # noqa: E402
from tutti.woodwind import dynamics as dy  # noqa: E402
from tutti.woodwind import oboe as ob  # noqa: E402
from tutti.woodwind import oboe_design as od  # noqa: E402

OUT = ROOT / "reports" / "woodwind" / "oboe" / "dynamics"
FS = air.FS_SIM
NOTES = ("A#3", "C4", "E4", "G4", "A4", "C5", "E5", "A5", "C6")
WIN_S = 0.1
ON_S = 0.05
SWELL_S = 4.0  # the messa di voce, as woodwind_swell_study's
RAMP_S = 4.0  # the breath ramp, each way
BREATH_TOP = 1.6  # x Ob1's mf at the ramp's top (Ob1's ff is 1.0-1.3 x its mf)
PINCH_LO, OPEN_HI = 0.3, 2.0  # the S0 factor's extremes (S-A probed 1/3.0-1/0.6 of k_s)
LIPS_LEG_S = 2.0  # each of the four legs of the lips sweep
SHUT = 0.02  # x S0, oboe_reed_edge.score's shut share
ALMEIDA_2016_DB = 11.0  # the rms over the first 1.3 kPa above threshold, by eye (see the docstring)
ALMEIDA_2016_KPA = 1.3


def _ctl(m: int, seconds: float, vel: float = 2 / 3):
    """A held note's controls (``oboe_reed_edge.held``: every embouchure array filled), tongued."""
    import oboe_reed_edge as ore

    return ore.held(od.main_oboe(), m, 1, vel, seconds)


def windows(out: dict, ctl, m: int, drive: dict[str, np.ndarray], t0: float, t1: float) -> list:
    """The per-window measures (see the docstring); ``drive``: per-sample arrays to report."""
    mp, rad, s = out["mouthpiece"], out["radiated"], out["reed"]
    s0 = np.asarray(ctl.p_m_pa) / np.asarray(ctl.k_s_pa_m2)
    f_ref = air.hz(m)
    w, rows, t = int(WIN_S * FS), [], t0
    while t + WIN_S <= t1:
        i0 = int(t * FS)
        i1 = i0 + w
        seg = mp[i0:i1]
        ac = seg - seg.mean()
        r = rad[i0:i1]
        p = np.abs(np.fft.rfft(np.hanning(w) * r)) ** 2
        f = np.fft.rfftfreq(w, 1 / FS)
        tot = float(p[f > 50].sum()) + 1e-30
        row = {"t": round(t + WIN_S / 2, 3)}
        for k, v in drive.items():
            row[k] = round(float(np.mean(v[i0:i1])), 4)
        row["level"] = round(10 * math.log10(float(np.mean(r**2)) + 1e-24), 2)
        row["top"] = round(10 * math.log10(float(p[f > 4000].sum()) / tot + 1e-30), 2)
        h1 = (f > 0.9 * f_ref) & (f < 1.1 * f_ref)
        row["h1"] = round(10 * math.log10(float(p[h1].sum()) / tot + 1e-30), 2)
        row["shut"] = round(float(np.mean(s[i0:i1] < SHUT * s0[i0:i1])), 3)
        row["mean_s"] = round(float(np.mean(s[i0:i1] / s0[i0:i1])), 3)
        if np.sqrt(np.mean(ac**2)) < 500.0:
            row["ok"] = "silent"
        else:
            fq = air.pitch_hz(seg, FS, f_ref)
            c = 1200 * math.log2(fq / f_ref) if np.isfinite(fq) and fq > 0 else float("nan")
            off = ob.off_harmonic_db(seg, fq) if np.isfinite(c) else float("nan")
            row["cents"] = round(c, 1) if np.isfinite(c) else None
            if not np.isfinite(c) or abs(c) > 50:
                row["ok"] = "pitch"
            elif off > ob.PERIODIC_DB:
                row["ok"] = "aperiodic"
            else:
                row["ok"] = "ok"
        rows.append(row)
        t += WIN_S / 2
    return rows


def _simulate(ctl) -> dict:
    return od.simulate(od.main_oboe(), ctl)


# --- the three probes --------------------------------------------------------------------------


def _swell_job(note: str) -> dict:
    m = ob.midi_of(note)
    geo = od.main_oboe()
    seconds = ON_S + SWELL_S + 0.3
    t1 = ON_S + SWELL_S
    shaped = dy.curve(ON_S, t1, m, 0.0, marks="<>100")
    ev = [dr.Event(ON_S, m, True, 0.0), dr.Event(t1, m, False)]
    ctl = od.perform(geo, ev, seconds, ideal=True)
    ctl = dy.apply(ctl, [shaped], geo.breath_at, dy.oboe_embouchure(geo), dr.LEGATO_BREATH_S,
                   dr.EMBOUCHURE_S)  # fmt: skip
    for k in ("p_m_pa", "k_s_pa_m2"):  # the measures need S0 per sample
        if getattr(ctl, k) is None:
            f = geo.lip_pressure_at if k == "p_m_pa" else (lambda mm, _v: geo.stiffness_at(mm))
            setattr(ctl, k, np.full(ctl.mouth_pa.size, f(m, 0.0)))
    out = _simulate(ctl)
    tt = np.arange(ctl.mouth_pa.size) / FS
    vel = np.interp(tt, shaped.knots_t, shaped.knots_v)
    drive = {"vel": vel, "breath": np.asarray(ctl.mouth_pa)}
    return {"note": note, "rows": windows(out, ctl, m, drive, ON_S + 0.15, t1 - 0.05),
            "audio": out["radiated"]}  # fmt: skip


def _breath_job(note: str) -> dict:
    m = ob.midi_of(note)
    seconds = 2 * RAMP_S + 0.2
    ctl = _ctl(m, seconds)
    n = ctl.mouth_pa.size
    tt = np.arange(n) / FS
    p_mf = ob.breath_pa(m, 2 / 3)
    u = np.clip(np.minimum(tt, 2 * RAMP_S - tt) / RAMP_S, 0.0, 1.0)
    ctl = dataclasses.replace(ctl, mouth_pa=BREATH_TOP * p_mf * u, tongue=np.zeros(n))
    out = _simulate(ctl)
    drive = {"breath": np.asarray(ctl.mouth_pa)}
    rows = windows(out, ctl, m, drive, 0.0, 2 * RAMP_S)
    return {"note": note, "p_mf": p_mf, "rows": rows, "audio": out["radiated"]}


def _lips_job(args) -> dict:
    note, law = args
    m = ob.midi_of(note)
    seconds = ON_S + 0.6 + 4 * LIPS_LEG_S + 0.2
    ctl = _ctl(m, seconds)
    n = ctl.mouth_pa.size
    tt = np.arange(n) / FS - (ON_S + 0.6)  # the note settles at its own embouchure first
    knots_t = np.arange(5) * LIPS_LEG_S
    knots_f = np.log([1.0, PINCH_LO, 1.0, OPEN_HI, 1.0])
    fac = np.exp(np.interp(tt, knots_t, knots_f))
    if law == "ks":
        ctl = dataclasses.replace(ctl, k_s_pa_m2=np.asarray(ctl.k_s_pa_m2) / fac)
    else:
        ctl = dataclasses.replace(ctl, p_m_pa=np.asarray(ctl.p_m_pa) * fac)
    out = _simulate(ctl)
    drive = {"s0x": fac}
    rows = windows(out, ctl, m, drive, ON_S + 0.6, seconds - 0.2)
    return {"note": note, "law": law, "rows": rows, "audio": out["radiated"]}


# --- D1: the dynamic as the opening ------------------------------------------------------------

PINCH_PP = (0.4, 0.5, 0.6, 0.75)  # S0 x at pp (D0's ks pinch stopped at 0.31-0.42; A4 0.60)
PINCH_FF = (1.0, 1.4, 2.0)  # S0 x at ff (D0's ks opening spoke to 1.5-2.0)


def pinch_factor(v: np.ndarray, f_pp: float, f_ff: float) -> np.ndarray:
    """The reed's opening x per velocity: f_pp at pp (0), 1 at mf (2/3: today's), f_ff at ff (1),
    log-linear between."""
    mf = 2 / 3
    lo = np.log(f_pp) * (1 - np.clip(v / mf, 0, 1))
    hi = np.log(f_ff) * np.clip((v - mf) / (1 - mf), 0, 1)
    return np.exp(np.where(v < mf, lo, hi))


def pinch_ctl(m: int, f_pp: float, f_ff: float, seconds: float, shaped) -> tuple:
    """A note held at the mf embouchure (cells, lips, damping today's mf), tongued at ON_S; the
    breath Ob1's at the swell's velocity (``oboe.breath_pa``: measured, barely moving), the reed's
    opening pinched per ``pinch_factor`` (the area stiffness / f, p_M held: D0's ``ks``)."""
    ctl = _ctl(m, seconds)
    n = ctl.mouth_pa.size
    tt = np.arange(n) / FS
    v = np.interp(tt, shaped.knots_t, shaped.knots_v, left=shaped.knots_v[0],
                  right=shaped.knots_v[-1])  # fmt: skip
    p_mf = ob.breath_pa(m, 2 / 3)
    ratio = np.array([ob.breath_pa(m, x) for x in v[:: dy.STEP]]) / p_mf
    ratio = np.interp(tt, tt[:: dy.STEP], ratio)
    fac = pinch_factor(v, f_pp, f_ff)
    ctl = dataclasses.replace(ctl, mouth_pa=np.asarray(ctl.mouth_pa) * ratio,
                              k_s_pa_m2=np.asarray(ctl.k_s_pa_m2) / fac)  # fmt: skip
    return ctl, v, fac


def _pinch_job(args) -> dict:
    note, f_pp, f_ff = args
    m = ob.midi_of(note)
    seconds = ON_S + SWELL_S + 0.3
    t1 = ON_S + SWELL_S
    shaped = dy.curve(ON_S, t1, m, 0.0, marks="<>100")
    ctl, v, fac = pinch_ctl(m, f_pp, f_ff, seconds, shaped)
    out = _simulate(ctl)
    drive = {"vel": v, "s0x": fac, "breath": np.asarray(ctl.mouth_pa)}
    rows = windows(out, ctl, m, drive, ON_S + 0.15, t1 - 0.05)
    return {"note": note, "pp": f_pp, "ff": f_ff, "rows": rows, "audio": out["radiated"]}


def swell_stats(rows: list) -> dict:
    """A swell's measures: the share of windows that speak, the level and top steps pp -> ff (the
    windows under vel 0.1 and over 0.9 that speak), the pitch span (c) and the shut share range."""
    ok = _ok(rows)
    lo = [x for x in ok if x["vel"] < 0.1]
    hi = [x for x in ok if x["vel"] > 0.9]
    res = {"ok": round(len(ok) / max(len(rows), 1), 3), "bad": [
        (x["t"], x["ok"]) for x in rows if x["ok"] != "ok"][:4]}  # fmt: skip
    if lo and hi:
        res["level"] = round(float(np.mean([x["level"] for x in hi])
                                   - np.mean([x["level"] for x in lo])), 1)  # fmt: skip
        res["top"] = round(float(np.mean([x["top"] for x in hi])
                                 - np.mean([x["top"] for x in lo])), 1)  # fmt: skip
    cs = [x["cents"] for x in ok if x.get("cents") is not None]
    if cs:
        res["cents"] = round(max(cs) - min(cs), 1)
        res["cents_pp"] = round(float(np.mean([x["cents"] for x in lo])), 1) if lo else None
        res["cents_ff"] = round(float(np.mean([x["cents"] for x in hi])), 1) if hi else None
    if ok:
        res["shut"] = (min(x["shut"] for x in ok), max(x["shut"] for x in ok))
    return res


def summarize_pinch(res: list, iowa: dict) -> None:
    print("D1 pinch: pp -> ff -> pp, mf lips, Ob1's breath, S0 x (pp, 1 at mf, ff)")
    for note in dict.fromkeys(r["note"] for r in res):
        iw = iowa.get(note, {})
        il = iw.get("ff", {}).get("level", np.nan) - iw.get("pp", {}).get("level", np.nan)
        it = iw.get("ff", {}).get("top", np.nan) - iw.get("pp", {}).get("top", np.nan)
        print(f"{note}  (Iowa level {il:+.1f}, top {it:+.1f})")
        for r in (x for x in res if x["note"] == note):
            st = r["stats"]
            cells = [f"  pp {r['pp']:.2f} ff {r['ff']:.1f}", f"ok {st['ok']:.2f}",
                     f"level {st.get('level', np.nan):+5.1f}", f"top {st.get('top', np.nan):+5.1f}",
                     f"cents {st.get('cents', np.nan):5.1f}",
                     f"pp/ff c {st.get('cents_pp')}/{st.get('cents_ff')}",
                     f"shut {st.get('shut')}", f"bad {st['bad'][:2]}"]  # fmt: skip
            print(" ".join(cells))


# --- D1.2: the soft edge, hooks on the Python reference (oboe_reed_edge) -------------------------

SOFT_VARIANTS = (
    "today",
    "sc:5,0.4",  # the user's outward force near closure (a cushion from 0.4 S0), design: swept
    "sc:20,0.3",
    "sc:60,0.2",  # nearly a wall at 0.2 S0
    "kp:1.5",  # Grothe's measured closing law (bassoon), the blades meeting from the corners
    "kp:2",  # Almeida 2007 Fig. 13 fits 1.36-2.11
    "pw:0.4",  # Almeida et al. 2004 Eq. 8 (the paper)
    "cp:2",  # Almeida et al. 2004's Psi = -2 (provisional mapping)
    "ve:0.65,0.35,0.8",  # the lag (R2's gentlest; the paper's unloading hysteresis)
    "vs:2",  # the slit's viscosity (2 mm, provisional; the re-inversion's never-shut reed)
)
SOFT_LEG_S = 2.5
SOFT_ATTACK = (0.5, 0.4)  # S0 x of the pinched pp attacks
SOFT_ATTACK_S = 1.5


def _edge(note: str, ctl, variant: str) -> dict:
    import oboe_behaviour as ob_b
    import oboe_reed_edge as ore

    hooks = {} if variant == "today" else ore.parse_variant(variant)[0]
    out, _c = ob_b.held_run(note, 2 / 3, hooks=hooks, ctl=ctl)
    return out


def _soft_job(args) -> dict:
    note, variant, test = args
    m = ob.midi_of(note)
    if test == "sweep":
        settle = 0.6
        seconds = ON_S + settle + 2 * SOFT_LEG_S + 0.1
        ctl = _ctl(m, seconds)
        tt = np.arange(ctl.mouth_pa.size) / FS - (ON_S + settle)
        fac = np.exp(np.interp(tt, [0, SOFT_LEG_S, 2 * SOFT_LEG_S], np.log([1.0, PINCH_LO, 1.0])))
        ctl = dataclasses.replace(ctl, k_s_pa_m2=np.asarray(ctl.k_s_pa_m2) / fac)
        out = _edge(note, ctl, variant)
        rows = windows(out, ctl, m, {"s0x": fac}, ON_S + 0.2, seconds - 0.1)
        return {"note": note, "variant": variant, "test": test, "rows": rows,
                "audio": out["radiated"]}  # fmt: skip
    if test.startswith("attack"):
        f = float(test[6:])
        ctl = _ctl(m, SOFT_ATTACK_S)
        ctl = dataclasses.replace(ctl, k_s_pa_m2=np.asarray(ctl.k_s_pa_m2) / f)
        out = _edge(note, ctl, variant)
        rows = windows(out, ctl, m, {}, ON_S + 0.1, SOFT_ATTACK_S - 0.15)
        return {"note": note, "variant": variant, "test": test, "rows": rows,
                "audio": out["radiated"]}  # fmt: skip
    seconds = 2 * RAMP_S + 0.2
    ctl = _ctl(m, seconds)
    n = ctl.mouth_pa.size
    tt = np.arange(n) / FS
    p_mf = ob.breath_pa(m, 2 / 3)
    u = np.clip(np.minimum(tt, 2 * RAMP_S - tt) / RAMP_S, 0.0, 1.0)
    ctl = dataclasses.replace(ctl, mouth_pa=BREATH_TOP * p_mf * u, tongue=np.zeros(n))
    out = _edge(note, ctl, variant)
    rows = windows(out, ctl, m, {"breath": np.asarray(ctl.mouth_pa)}, 0.0, 2 * RAMP_S)
    return {"note": note, "variant": variant, "test": test, "p_mf": p_mf, "rows": rows,
            "audio": out["radiated"]}  # fmt: skip


def sweep_stats(rows: list) -> dict:
    """The pinch sweep (1 -> PINCH_LO -> 1): the level at the start (S0 x ~1), how far it softens
    before it first fails (dB), the S0 x where it fails and where it speaks again, the drop at the
    failure (the cliff, dB: the last good window to the next), the top's change."""
    lo_i = int(np.argmin([r["s0x"] for r in rows]))
    down, up = rows[: lo_i + 1], rows[lo_i:]
    ref = [r for r in down[:6] if r["ok"] == "ok"]
    res: dict = {"ok": round(len(_ok(rows)) / len(rows), 3)}
    if not ref:
        return res | {"note_ok": False}
    l0, t0 = np.mean([r["level"] for r in ref]), np.mean([r["top"] for r in ref])
    fail = next((k for k, r in enumerate(down) if r["ok"] != "ok"), None)
    good = [r for r in (down if fail is None else down[:fail]) if r["ok"] == "ok"]
    if not good:
        return res | {"note_ok": False, "stop_x": down[fail]["s0x"] if fail is not None else None}
    q = min(good, key=lambda r: r["level"])
    res |= {"soft_db": round(l0 - q["level"], 1), "top_db": round(t0 - q["top"], 1),
            "quiet_shut": q["shut"], "quiet_x": q["s0x"]}  # fmt: skip
    if fail is not None:
        res["stop_x"] = down[fail]["s0x"]
        res["cliff_db"] = round(good[-1]["level"] - down[fail]["level"], 1) if good else None
        back = next((r for r in up if r["ok"] == "ok"), None)
        res["restart_x"] = back["s0x"] if back else None
    cs = [r["cents"] for r in good if r.get("cents") is not None]
    res["cents"] = round(max(cs) - min(cs), 1) if cs else None
    return res


def summarize_soft(res: list) -> None:
    notes = list(dict.fromkeys(r["note"] for r in res))
    variants = list(dict.fromkeys(r["variant"] for r in res))
    by = {(r["note"], r["variant"], r["test"]): r for r in res}
    print("soft edge: sweep soft dB / top dB / stop x -> restart x / cliff dB | attacks speak share"
          " | breath rise dB, shut at onset")  # fmt: skip
    for v in variants:
        print(v)
        for n in notes:
            sw = by.get((n, v, "sweep"), {}).get("stats", {})
            at = [by.get((n, v, f"attack{f}"), {}).get("stats", {}) for f in SOFT_ATTACK]
            br = by.get((n, v, "breath"), {}).get("stats", {})

            def g(d, k):
                v = d.get(k)
                return np.nan if v is None else v

            cells = [f"  {n:4s}", f"soft {g(sw, 'soft_db'):5.1f}", f"top {g(sw, 'top_db'):5.1f}",
                     f"stop {g(sw, 'stop_x'):.2f}->{g(sw, 'restart_x'):.2f}",
                     f"cliff {g(sw, 'cliff_db'):5.1f}", f"shut@quiet {g(sw, 'quiet_shut'):.2f}",
                     "att " + "/".join(f"{g(x, 'ok'):.2f}" for x in at),
                     f"rise {g(br, 'rise_db'):+5.1f}",
                     f"shut@on {g(br, 'onset_shut')}"]  # fmt: skip
            print(" ".join(cells))


# --- D1.3: the lips' place and damping moving with the pinch (the user's idea 2026-12-06) -------

PLACE_FR = (0.7, 0.85, 1.0, 1.2, 1.4)  # the reed's resonance x at the deepest pinch (lips' place)
PLACE_DM = (0.5, 1.0, 2.0, 4.0)  # the lips' damping x at the deepest pinch


def _place_job(args) -> dict:
    """The pinch sweep (1 -> PINCH_LO -> 1, ``ks``) on the Rust engine with the reed's resonance and
    damping moved along with it: x fr^u and dm^u, u = log(S0 x) / log(PINCH_LO) (0 at rest, 1 at the
    deepest pinch). More lip on the blade: a shorter free blade (higher resonance), more damping."""
    note, fr, dm = args[:3]
    breath_x = args[3] if len(args) > 3 else 1.0  # the breath x Ob1's mf (the pp stop: its pp)
    m = ob.midi_of(note)
    settle = 0.6
    seconds = ON_S + settle + 2 * SOFT_LEG_S + 0.1
    ctl = _ctl(m, seconds)
    tt = np.arange(ctl.mouth_pa.size) / FS - (ON_S + settle)
    fac = np.exp(np.interp(tt, [0, SOFT_LEG_S, 2 * SOFT_LEG_S], np.log([1.0, PINCH_LO, 1.0])))
    u = np.log(fac) / np.log(PINCH_LO)
    ctl = dataclasses.replace(ctl, k_s_pa_m2=np.asarray(ctl.k_s_pa_m2) / fac,
                              mouth_pa=np.asarray(ctl.mouth_pa) * breath_x,
                              reed_hz=np.asarray(ctl.reed_hz) * fr**u,
                              damping_s=np.asarray(ctl.damping_s) * dm**u)  # fmt: skip
    out = _simulate(ctl)
    rows = windows(out, ctl, m, {"s0x": fac}, ON_S + 0.2, seconds - 0.1)
    return {"note": note, "fr": fr, "dm": dm, "rows": rows, "stats": sweep_stats(rows)}


# --- D1.4: the lip law in the player's swell ---------------------------------------------------

LAW_FR_DM = ((0.7, 2.0), (0.7, 4.0), (0.85, 2.0), (0.85, 4.0))  # from ``place`` (design: swept)
LAW_MARGIN = (1.2, 1.4)  # the pp opening x the note's own stop (a player stays clear of it)
LAW_FF = (1.2, 1.4)
SETTLE_X = 0.8  # the attack's opening at least this (provisional: model knowledge, a soft entry is
SETTLE_HOLD_S, SETTLE_GLIDE_S = 0.12, 0.15  # tongued on a more open reed, the lips closing after)


def lip_law(fac: np.ndarray, fr: float, dm: float) -> tuple[np.ndarray, np.ndarray]:
    """The lips' place and damping with the pinch: x fr^u, dm^u, u = log(S0 x) / log(PINCH_LO) where
    pinched (0 at or above rest)."""
    u = np.clip(np.log(np.minimum(fac, 1.0)) / np.log(PINCH_LO), 0.0, None)
    return fr**u, dm**u


def _law_job(args) -> dict:
    note, fr, dm, margin, f_ff, attack = args
    m = ob.midi_of(note)
    pp_x = ob.breath_pa(m, 0.0) / ob.breath_pa(m, 2 / 3)
    stop = _place_job((note, fr, dm, pp_x))["stats"].get("stop_x") or PINCH_LO
    f_pp = min(1.0, stop * margin)
    seconds = ON_S + SWELL_S + 0.3
    t1 = ON_S + SWELL_S
    shaped = dy.curve(ON_S, t1, m, 0.0, marks="<>100")
    ctl = _ctl(m, seconds)
    n = ctl.mouth_pa.size
    tt = np.arange(n) / FS
    v = np.interp(tt, shaped.knots_t, shaped.knots_v)
    p_mf = ob.breath_pa(m, 2 / 3)
    ratio = np.array([ob.breath_pa(m, x) for x in v[:: dy.STEP]]) / p_mf
    ratio = np.interp(tt, tt[:: dy.STEP], ratio)
    fac = pinch_factor(v, f_pp, f_ff)
    if attack.startswith("settle"):
        w = np.clip(1 - (tt - ON_S - SETTLE_HOLD_S) / SETTLE_GLIDE_S, 0.0, 1.0)
        lf = np.log(fac)
        sx = SETTLE_X if attack == "settle" else float(attack[6:])
        fac = np.exp(lf + w * np.maximum(np.log(max(sx, f_pp)) - lf, 0.0))
    kfr, kdm = lip_law(fac, fr, dm)
    ctl = dataclasses.replace(ctl, mouth_pa=np.asarray(ctl.mouth_pa) * ratio,
                              k_s_pa_m2=np.asarray(ctl.k_s_pa_m2) / fac,
                              reed_hz=np.asarray(ctl.reed_hz) * kfr,
                              damping_s=np.asarray(ctl.damping_s) * kdm)  # fmt: skip
    out = _simulate(ctl)
    rows = windows(out, ctl, m, {"vel": v, "s0x": fac}, ON_S + 0.15, t1 - 0.05)
    return {"note": note, "fr": fr, "dm": dm, "margin": margin, "ff": f_ff, "attack": attack,
            "stop": stop, "f_pp": round(f_pp, 3), "rows": rows, "stats": swell_stats(rows),
            "audio": out["radiated"]}  # fmt: skip


def summarize_law(res: list, iowa: dict, today: dict) -> None:
    keys = list(dict.fromkeys((r["fr"], r["dm"], r["margin"], r["ff"], r["attack"]) for r in res))
    notes = list(dict.fromkeys(r["note"] for r in res))
    by = {(r["note"], r["fr"], r["dm"], r["margin"], r["ff"], r["attack"]): r for r in res}
    il = {n: iowa[n]["ff"]["level"] - iowa[n]["pp"]["level"] for n in notes if n in iowa}
    print("lip law swells: all-ok notes, median level step (Iowa median "
          f"{np.median(list(il.values())):.1f}, today {np.median(list(today.values())):.1f}),"
          " median |level - Iowa|, median cents span")  # fmt: skip
    rows = []
    for k in keys:
        rs = [by[(n, *k)] for n in notes if (n, *k) in by]
        full = [r for r in rs if r["stats"]["ok"] >= 0.97]
        lv = [r["stats"].get("level", np.nan) for r in rs]
        dev = [abs(r["stats"].get("level", np.nan) - il.get(r["note"], np.nan)) for r in rs]
        cs = [r["stats"].get("cents", np.nan) for r in rs]
        rows.append((len(full), k, np.nanmedian(lv), np.nanmedian(dev), np.nanmedian(cs), rs))
    rows.sort(key=lambda x: (-x[0], x[3]))
    for nf, k, lv, dev, cs, rs in rows:
        per = " ".join(f"{r['note']}:{r['stats']['ok']:.2f}/{r['stats'].get('level', np.nan):+.0f}"
                       for r in rs)  # fmt: skip
        print(f"  fr {k[0]} dm {k[1]} margin {k[2]} ff {k[3]} {k[4]:6s} ok {nf}/{len(rs)}"
              f" level {lv:+.1f} dev {dev:.1f} cents {cs:.0f} | {per}")  # fmt: skip


CANDIDATE = (0.85, 4.0, 1.1, 1.2, "settle1.0")  # D1's: fr, dm, margin, ff opening, the attack


def _cand_job(note: str) -> dict:
    return _law_job((note, *CANDIDATE))


def fair_steps(rows: list) -> tuple:
    """The level and top steps pp -> ff with pp the falling half's windows under vel 0.1 (past the
    attack, which the settle plays on the mf opening)."""
    ok = _ok(rows)
    half = max(r["t"] for r in rows) / 2
    lo = [r for r in ok if r["vel"] < 0.1 and r["t"] > half]
    hi = [r for r in ok if r["vel"] > 0.9]
    if not lo or not hi:
        return None, None
    lv = np.mean([r["level"] for r in hi]) - np.mean([r["level"] for r in lo])
    tp = np.mean([r["top"] for r in hi]) - np.mean([r["top"] for r in lo])
    return round(float(lv), 1), round(float(tp), 1)


def candidate(workers: int) -> None:
    """Today's swell and D1's candidate on the nine notes: swell9_today.wav / swell9_law.wav (-20
    LUFS, one gain per file) and law_candidate.json (the fair steps beside Iowa's)."""
    from clarinet_depth import write_wav

    iowa = json.loads((OUT / "iowa.json").read_text(encoding="utf-8"))
    a = _pool(_swell_job, list(NOTES), workers)
    b = _pool(_cand_job, list(NOTES), workers)
    gap = np.zeros(int(0.5 * FS))
    print("note  today lvl/top   lip law lvl/top   Iowa lvl/top   law ok  law cents")
    res = {}
    for ra, rb in zip(a, b, strict=True):
        n = ra["note"]
        fa, fb = fair_steps(ra["rows"]), fair_steps(rb["rows"])
        il = iowa[n]["ff"]["level"] - iowa[n]["pp"]["level"]
        it = iowa[n]["ff"]["top"] - iowa[n]["pp"]["top"]
        st = rb["stats"]
        print(f"{n:4s}  {fa[0]:+5.1f}/{fa[1]:+5.1f}     {fb[0]:+5.1f}/{fb[1]:+5.1f}     "
              f"{il:+5.1f}/{it:+5.1f}    {st['ok']:.2f}   {st.get('cents')}")  # fmt: skip
        res[n] = {"today": fa, "law": fb, "iowa": (round(il, 1), round(it, 1)), "law_ok": st["ok"],
                  "law_cents": st.get("cents"), "f_pp": rb["f_pp"], "stop": rb["stop"]}  # fmt: skip
    for k, rs in (("today", a), ("law", b)):
        write_wav(OUT / f"swell9_{k}.wav", np.concatenate([np.r_[r["audio"], gap] for r in rs]))
    data = {"candidate": CANDIDATE, "notes": res}
    text = json.dumps(data, indent=1)
    (OUT / "law_candidate.json").write_text(text, encoding="utf-8", newline=chr(10))


def _stop_job(note: str) -> tuple[str, float | None]:
    m = ob.midi_of(note)
    fr, dm = CANDIDATE[:2]
    pp_x = ob.breath_pa(m, 0.0) / ob.breath_pa(m, 2 / 3)
    st = _place_job((note, fr, dm, pp_x))["stats"]
    return note, st.get("stop_x")


def stops(workers: int) -> None:
    """D2: each of the main oboe's notes' stop under the lip law (the pinch sweep with its
    loading, at the note's pp breath), written with the law into config/woodwind/oboe.json
    ``lip_law``. A note that never stops in the sweep keeps PINCH_LO (the sweep's floor)."""
    cfg = ROOT / "config" / "woodwind" / "oboe.json"
    d = json.loads(cfg.read_text(encoding="utf-8"))
    notes = list(d["embouchure"]["mf"])
    res = dict(_pool(_stop_job, notes, workers))
    fr, dm, margin, ff_open, _attack = CANDIDATE
    d["lip_law"] = {
        "source": "design: swept (docs/woodwind/OBOE_DYNAMICS_PLAN.md D1, scripts/woodwind/"
        "oboe_dynamics.py law / candidate, heard by the user 2026-12-06); the dynamic as the "
        "reed's opening: Grothe 2014 Sec. 4.3, Fuks & Sundberg 1996 (the breath barely moves); "
        "the lips' loading: Almeida et al. 2004's footnote (mass, damping); stop: measured "
        "(oboe_dynamics.py stops)",
        "fr": fr, "dm": dm, "ff_open": ff_open, "margin": margin,
        "start_s": 0.12 - dr.TONGUE_DELAY_S, "dur_s": 0.15,
        "stop": {n: (round(x, 4) if x is not None else PINCH_LO) for n, x in res.items()},
    }  # fmt: skip
    cfg.write_text(json.dumps(d, indent=1) + chr(10), encoding="utf-8", newline=chr(10))
    for n, x in res.items():
        print(f"  {n:4s} stop {x}")


def _init():
    os.environ["OPENBLAS_NUM_THREADS"] = "1"


def _pool(fn, jobs, workers):
    with Pool(workers, initializer=_init) as p:
        return p.map(fn, jobs, chunksize=1)


# --- summaries ---------------------------------------------------------------------------------


def _ok(rows):
    return [r for r in rows if r["ok"] == "ok"]


def _span(rows, k):
    v = [r[k] for r in _ok(rows)]
    return round(max(v) - min(v), 1) if v else None


def summarize_swell(res: list, iowa: dict | None) -> None:
    print("swell (today's player, pp -> ff -> pp): per note, among windows that speak")
    print(f"{'note':5s} {'ok':>5s} {'level pp->ff':>12s} {'Iowa':>6s} {'top span':>9s} {'Iowa':>6s}"
          f" {'shut min-max':>13s} {'mean S/S0':>10s}")  # fmt: skip
    for r in res:
        ok = _ok(r["rows"])
        if not ok:
            print(f"{r['note']:5s} none speak")
            continue
        lo = [x for x in ok if x["vel"] < 0.1]
        hi = [x for x in ok if x["vel"] > 0.9]
        step = (
            np.mean([x["level"] for x in hi]) - np.mean([x["level"] for x in lo])
            if lo and hi
            else float("nan")
        )
        tstep = (
            np.mean([x["top"] for x in hi]) - np.mean([x["top"] for x in lo])
            if lo and hi
            else float("nan")
        )
        iw = (iowa or {}).get(r["note"], {})
        il = (
            iw.get("ff", {}).get("level", np.nan) - iw.get("pp", {}).get("level", np.nan)
            if iw
            else np.nan
        )
        it = (
            iw.get("ff", {}).get("top", np.nan) - iw.get("pp", {}).get("top", np.nan)
            if iw
            else np.nan
        )
        sh = [x["shut"] for x in ok]
        ms = [x["mean_s"] for x in ok]
        cells = [f"{r['note']:5s}", f"{len(ok)}/{len(r['rows']):<3d}", f"{step:+12.1f}",
                 f"{il:+6.1f}", f"{tstep:+9.1f}", f"{it:+6.1f}",
                 f"{min(sh):6.2f}-{max(sh):4.2f}", f"{min(ms):5.2f}-{max(ms):4.2f}"]  # fmt: skip
        print(" ".join(cells))


def onset_stats(rows: list, p_mf: float) -> dict:
    """The breath ramp: where the note first speaks going up (onset) and last speaks coming down
    (extinction), Pa; the level's rise over the first ALMEIDA_2016_KPA above the onset; the level
    and shut share at the onset."""
    half = max(r["t"] for r in rows) / 2
    up = [r for r in rows if r["t"] <= half]
    down = [r for r in rows if r["t"] > half]
    on = next((r for r in up if r["ok"] == "ok"), None)
    off = next((r for r in reversed(down) if r["ok"] == "ok"), None)
    res = {"p_mf": round(p_mf), "onset_pa": None, "extinction_pa": None}
    if on is not None:
        res["onset_pa"] = round(on["breath"])
        top = [
            r
            for r in up
            if r["ok"] == "ok" and r["breath"] <= on["breath"] + 1e3 * ALMEIDA_2016_KPA
        ]
        res["rise_db"] = round(top[-1]["level"] - on["level"], 1)
        res["onset_shut"] = on["shut"]
        res["ok_up"] = sum(r["ok"] == "ok" for r in up)
        at_mf = [r for r in up if r["ok"] == "ok" and abs(r["breath"] - p_mf) < 0.05 * p_mf]
        res["mf_level_re_onset"] = round(at_mf[0]["level"] - on["level"], 1) if at_mf else None
        res["span_up_db"] = _span(up, "level")
        res["top_span_up"] = _span(up, "top")
    if off is not None:
        res["extinction_pa"] = round(off["breath"])
        res["extinction_shut"] = off["shut"]
    return res


def summarize_breath(res: list) -> None:
    print(f"breath ramp (mf lips held, 0 -> {BREATH_TOP} x Ob1 mf -> 0, untongued); Almeida 2016: "
          f"~{ALMEIDA_2016_DB:.0f} dB over {ALMEIDA_2016_KPA} kPa above onset")  # fmt: skip
    heads = [f"{'note':5s}", f"{'Ob1 mf':>7s}", f"{'onset':>6s}", f"{'extinct':>7s}",
             f"{'rise/1.3kPa':>11s}", f"{'shut@on':>7s}", f"{'level span':>10s}",
             f"{'top span':>8s}", f"{'mf re onset':>11s}"]  # fmt: skip
    print(" ".join(heads))
    for r in res:
        st = r["stats"]
        if st["onset_pa"] is None:
            print(f"{r['note']:5s} {st['p_mf']:7d}  never speaks")
            continue
        ex = st["extinction_pa"] if st["extinction_pa"] is not None else -1
        mf = st["mf_level_re_onset"]
        cells = [f"{r['note']:5s}", f"{st['p_mf']:7d}", f"{st['onset_pa']:6d}", f"{ex:7d}",
                 f"{st['rise_db']:+11.1f}", f"{st['onset_shut']:7.2f}",
                 f"{st['span_up_db'] or 0:10.1f}", f"{st['top_span_up'] or 0:8.1f}",
                 f"{mf if mf is not None else float('nan'):+11.1f}"]  # fmt: skip
        print(" ".join(cells))


def summarize_lips(res: list) -> None:
    print(f"lips (Ob1 mf breath held; S0 x 1 -> {PINCH_LO} -> 1 -> {OPEN_HI} -> 1): speaking"
          " range of the S0 factor, level and top over it")  # fmt: skip
    heads = [f"{'note':5s}", f"{'law':3s}", f"{'ok':>6s}", f"{'S0x speaks':>12s}",
             f"{'level span':>10s}", f"{'top span':>8s}", f"{'level@0.5':>9s}",
             f"{'level@1.5':>9s}"]  # fmt: skip
    print(" ".join(heads))
    for r in sorted(
        res, key=lambda x: (x["law"], NOTES.index(x["note"]) if x["note"] in NOTES else 0)
    ):
        ok = _ok(r["rows"])
        if not ok:
            print(f"{r['note']:5s} {r['law']:3s} none speak")
            continue
        xs = [x["s0x"] for x in ok]
        ref = [x["level"] for x in ok if abs(math.log(x["s0x"])) < 0.05]
        ref0 = np.mean(ref) if ref else np.nan

        def at(v, ok=ok, ref0=ref0):
            near = [x["level"] for x in ok if abs(math.log(x["s0x"] / v)) < 0.08]
            return np.mean(near) - ref0 if near else np.nan

        cells = [f"{r['note']:5s}", f"{r['law']:3s}", f"{len(ok)}/{len(r['rows']):<4d}",
                 f"{min(xs):5.2f}-{max(xs):5.2f}", f"{_span(r['rows'], 'level'):10.1f}",
                 f"{_span(r['rows'], 'top'):8.1f}", f"{at(0.5):+9.1f}",
                 f"{at(1.5):+9.1f}"]  # fmt: skip
        print(" ".join(cells))


def iowa_levels(notes) -> dict:
    """Iowa's held middle half per note and dynamic: level (dB, the file's scale) and top (power
    over 4 kHz re the total, dB); the steps between dynamics are what matter."""
    import oboe_behaviour as ob_b

    res: dict = {}
    for note in notes:
        m = ob.midi_of(note)
        for dyn in ("pp", "mf", "ff"):
            x, _oct = ob_b.iowa_held(dyn, m)
            if x is None:
                continue
            fs = 44100
            p = np.abs(np.fft.rfft(np.hanning(x.size) * x)) ** 2
            f = np.fft.rfftfreq(x.size, 1 / fs)
            tot = float(p[f > 50].sum()) + 1e-30
            res.setdefault(note, {})[dyn] = {
                "level": round(10 * math.log10(float(np.mean(x**2)) + 1e-24), 2),
                "top": round(10 * math.log10(float(p[f > 4000].sum()) / tot + 1e-30), 2),
            }
    return res


def _write(kind: str, res: list, extra: dict | None = None) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    keep = [{k: v for k, v in r.items() if k != "audio"} for r in res]
    data = {"kind": kind, "results": keep} | (extra or {})
    (OUT / f"{kind}.json").write_text(json.dumps(data, indent=1), encoding="utf-8", newline=chr(10))


def _listen(kind: str, res: list, names) -> None:
    sel = [r for r in res if r["note"] in names]
    if not sel:
        return
    gap = np.zeros(int(0.5 * FS))
    y = np.concatenate([np.concatenate([r["audio"], gap]) for r in sel])
    from clarinet_depth import write_wav  # -20 LUFS, one gain for the whole file (the swell kept)

    write_wav(OUT / f"{kind}.wav", y)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split(chr(10))[0])
    ap.add_argument(
        "kind",
        choices=(
            "swell",
            "breath",
            "lips",
            "iowa",
            "all",
            "pinch",
            "soft",
            "place",
            "law",
            "candidate",
            "stops",
        ),
    )
    ap.add_argument("--variants", nargs="*", default=list(SOFT_VARIANTS))
    ap.add_argument("--notes", nargs="*", default=list(NOTES))
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--pp", nargs="*", type=float, default=list(PINCH_PP))
    ap.add_argument("--ff", nargs="*", type=float, default=list(PINCH_FF))
    ap.add_argument("--out", default="pinch")
    ap.add_argument("--margin", nargs="*", type=float, default=list(LAW_MARGIN))
    ap.add_argument("--attack", nargs="*", default=["direct", "settle"])
    a = ap.parse_args()
    kinds = ("iowa", "swell", "breath", "lips") if a.kind == "all" else (a.kind,)
    iowa = None
    if "iowa" in kinds or "swell" in kinds:
        iowa = iowa_levels(a.notes)
        (OUT).mkdir(parents=True, exist_ok=True)
        (OUT / "iowa.json").write_text(
            json.dumps(iowa, indent=1), encoding="utf-8", newline=chr(10)
        )
        if a.kind == "iowa":
            for n, d in iowa.items():
                print(n, {k: v for k, v in d.items()})
    if "swell" in kinds:
        res = _pool(_swell_job, a.notes, a.workers)
        _write("swell", res)
        _listen("swell", res, ("E4", "G4", "C5", "A5"))
        summarize_swell(res, iowa)
    if "breath" in kinds:
        res = _pool(_breath_job, a.notes, a.workers)
        for r in res:
            r["stats"] = onset_stats(r["rows"], r["p_mf"])
        _write("breath", res)
        _listen("breath", res, ("E4", "G4", "C5"))
        summarize_breath(res)
    if a.kind == "pinch":
        iowa = json.loads((OUT / "iowa.json").read_text(encoding="utf-8"))
        jobs = [(n, p, f) for n in a.notes for p in a.pp for f in a.ff]
        res = _pool(_pinch_job, jobs, a.workers)
        for r in res:
            r["stats"] = swell_stats(r["rows"])
        _write(a.out, res)
        summarize_pinch(res, iowa)
    if a.kind == "soft":
        tests = ["sweep", *[f"attack{f}" for f in SOFT_ATTACK], "breath"]
        jobs = [(n, v, t) for v in a.variants for n in a.notes for t in tests]
        jobs.sort(key=lambda j: j[2] != "breath")  # the longest first
        res = _pool(_soft_job, jobs, a.workers)
        _write(a.out if a.out != "pinch" else "soft", res)  # the raw windows first
        for r in res:
            if r["test"] == "sweep":
                r["stats"] = sweep_stats(r["rows"])
            elif r["test"] == "breath":
                r["stats"] = onset_stats(r["rows"], r["p_mf"])
            else:
                ok = _ok(r["rows"])
                r["stats"] = {"ok": round(len(ok) / max(len(r["rows"]), 1), 3),
                              "level": round(float(np.mean([x["level"] for x in ok])), 1)
                              if ok else None}  # fmt: skip
        _write(a.out if a.out != "pinch" else "soft", res)
        summarize_soft(res)
    if a.kind == "stops":
        stops(a.workers)
    if a.kind == "candidate":
        candidate(a.workers)
    if a.kind == "law":
        iowa = json.loads((OUT / "iowa.json").read_text(encoding="utf-8"))
        old = json.loads((OUT / "swell.json").read_text(encoding="utf-8"))["results"]
        today = {r["note"]: swell_stats(r["rows"]).get("level", np.nan) for r in old}
        jobs = [(n, fr, dm, mg, ff, at) for n in a.notes for fr, dm in LAW_FR_DM
                for mg in a.margin for ff in LAW_FF for at in a.attack]  # fmt: skip
        res = _pool(_law_job, jobs, a.workers)
        _write("law", res)
        summarize_law(res, iowa, today)
    if a.kind == "place":
        jobs = [(n, fr, dm) for n in a.notes for fr in PLACE_FR for dm in PLACE_DM]
        res = _pool(_place_job, jobs, a.workers)
        _write("place", res)
        print("place: per note, fr dm -> soft dB / top dB / stop x -> restart / cliff / cents")
        for r in res:
            st = r["stats"]
            keys = ("soft_db", "top_db", "stop_x", "restart_x", "cliff_db", "cents")
            cells = "  ".join(f"{k} {st.get(k)}" for k in keys)
            print(f"  {r['note']:4s} fr {r['fr']:.2f} dm {r['dm']:.1f}  {cells}")
    if "lips" in kinds:
        res = _pool(_lips_job, [(n, law) for law in ("ks", "pm") for n in a.notes], a.workers)
        _write("lips", res)
        for law in ("ks", "pm"):
            _listen(f"lips_{law}", [r for r in res if r["law"] == law], ("E4", "G4", "C5"))
        summarize_lips(res)


if __name__ == "__main__":
    main()
