"""The real reed's closing with real physics (docs/woodwind/OBOE_CLOSING_HANDOFF.md).

Probes only: nothing in the engine, the instrument or its config changes. Results in
``reports/woodwind/oboe/closing/`` (README.md there).

- **C0, the reference** (``target``): ``oboe_god``'s L3 (our oboe, closed loop, with Iowa's opening
  clocked by its own bore) with the puppet ramped in over the note's first 50 ms (the players are
  bright only for ~50 ms, reports/woodwind/oboe_emitter/README.md Sec. 1), the tongue respected.
- **C1, the target per note** (``target``): from L2 at the feasible gain (``god.json``'s
  ``chosen_gain``; G4 / C5 chosen the same way), one period of Iowa's required opening S(t), the
  drop the reed feels dpc(t) = p_m - p_c (the staple's pressure plus the recovery's suction, as the
  engine's reed is driven) and the flow q(t), on the player's own phase. Where the drop is <= 0 or
  the flow ~0, L2 can't say what the opening is (no flow either way): ``undetermined``.

    uv run python scripts/woodwind/oboe_closing.py target [--notes A#3 B3 C4 D4 E4 F4 G4 C5]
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

import oboe_god as god  # noqa: E402
import oboe_reed_edge as ore  # noqa: E402

from tutti.woodwind import air  # noqa: E402
from tutti.woodwind import double_reed as dr  # noqa: E402
from tutti.woodwind import oboe as ob  # noqa: E402

OUT = ROOT / "reports" / "woodwind" / "oboe" / "closing"
FS = air.FS_SIM
NPTS = god.NPTS
NL = chr(10)
NOTES = ("A#3", "B3", "C4", "D4", "E4", "F4")
REF_RAMP = (god.T_ON, god.T_ON + 0.05)  # C0: the puppet in over the note's first 50 ms
SHUT = 0.02  # x S0: the opening counts as shut below this (oboe_god's)
INV_SC2 = dr.C_P / (dr.S_C_M2 * dr.S_C_M2)


def drive(pm, p0, q):
    """The drop the engine's reed feels, p_m - p_c = (p_m - p0) + C_P rho q|q| / (2 S_c^2)."""
    return pm - p0 + 0.5 * dr.RHO * q * np.abs(q) * INV_SC2


def close_open_ms(per: np.ndarray, f0: float) -> tuple[float, float]:
    """One period of an opening: the time it takes to fall from 80 % to 10 % of its peak before
    its first dip under 10 % (closing), and to rise from 10 % to 80 % after (reopening), ms."""
    n = per.size
    top = float(per.max())
    if top <= 0:
        return float("nan"), float("nan")
    lo, hi = 0.1 * top, 0.8 * top
    below = per < lo
    if not below.any() or below.all():
        return float("nan"), float("nan")
    # the start of the longest run under lo (circular)
    k0 = int(np.flatnonzero(below & ~np.roll(below, 1))[0])
    j = k0
    while per[(j - 1) % n] < hi and (k0 - j) < n:
        j -= 1
    t_close = (k0 - j) / n / f0 * 1e3
    k1 = k0
    while below[k1 % n] and (k1 - k0) < n:
        k1 += 1
    j = k1
    while per[j % n] < hi and (j - k1) < n:
        j += 1
    t_open = (j - k1) / n / f0 * 1e3
    return round(t_close, 3), round(t_open, 3)


def period_stats(s_per: np.ndarray, dpc_per: np.ndarray, f0: float, s0: float) -> dict:
    """An opening's period (m^2) and its drop's (Pa): mean / max (x S0), shut share, closing and
    reopening times, the drop's mean and swing."""
    tc, to = close_open_ms(s_per, f0)
    return {
        "open_mean_s0": round(float(s_per.mean() / s0), 4),
        "open_max_s0": round(float(s_per.max() / s0), 4),
        "shut": round(float(np.mean(s_per < SHUT * s0)), 4),
        "close_ms": tc,
        "reopen_ms": to,
        "dpc_mean_kpa": round(float(dpc_per.mean()) / 1e3, 3),
        "dpc_pp_kpa": round(float(dpc_per.max() - dpc_per.min()) / 1e3, 3),
    }


def best_shift(a: np.ndarray, b: np.ndarray) -> int:
    """The circular roll of ``a`` that best matches ``b`` (cross-correlation of the AC parts)."""
    fa = np.fft.rfft(a - a.mean())
    fb = np.fft.rfft(b - b.mean())
    return int(np.argmax(np.fft.irfft(np.conj(fa) * fb, a.size)))


def distance(s_model: np.ndarray, s_target: np.ndarray) -> float:
    """The periods' distance: rms(model - target) / rms(target), the model rolled to its best."""
    k = best_shift(s_model, s_target)
    d = np.roll(s_model, k) - s_target
    return round(float(np.sqrt(np.mean(d**2)) / np.sqrt(np.mean(s_target**2))), 4)


def early_tops(x: np.ndarray, m: int) -> dict:
    """The top on short windows from the note's start (s after T_ON): is it dark from ~50 ms?"""
    from oboe_settle import top_of_recording

    res = {}
    for a, b in ((0.03, 0.13), (0.08, 0.18), (0.15, 0.30), (0.30, 0.50)):
        seg = x[int((god.T_ON + a) * FS) : int((god.T_ON + b) * FS)]
        res[f"{int(a * 1e3)}-{int(b * 1e3)}ms"] = top_of_recording(seg, FS, m)
    return res


def choose_gain(note: str, q1, ctl, force=None) -> tuple[float, np.ndarray, dict]:
    """The largest of ``oboe_god.GAINS`` that never needs flow against the pressure (as there);
    ``force``: a gain given (the reference must play a clean note, C0)."""
    if force is not None:
        l1, _c = god.engine(note, {"GOD_Q": q1 * force})
        return force, l1, {"source": "given: the largest feasible gain whose C0 reference is clean"}
    g_all = json.loads((god.OUT / "god.json").read_text("utf-8"))
    if note in g_all:
        gain = g_all[note]["iowa_mf"]["chosen_gain"]
        l1, _c = god.engine(note, {"GOD_Q": q1 * gain})
        return gain, l1, {"source": "god.json"}
    tried = {}
    best = None
    for gain in god.GAINS:
        l1, _c = god.engine(note, {"GOD_Q": q1 * gain})
        _s, bad = god.required_opening(q1 * gain, l1["mouthpiece"], ctl.mouth_pa)
        tried[f"{gain:g}"] = bad
        key = (bad >= god.FEASIBLE, bad if bad >= god.FEASIBLE else -gain)
        if best is None or key < best[0]:
            best = (key, gain, l1)
    return best[1], best[2], {"source": "chosen here", "infeasible_by_gain": tried}


def _target_job(args) -> dict:
    note, force = args
    import os

    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    from clarinet_depth import write_wav

    m = ob.midi_of(note)
    f_note = air.hz(m)
    tag = note.replace("#", "s")
    today, ctl = god.engine(note, {})
    i0, i1 = int(0.6 * FS), int(1.6 * FS)
    rad_rms = float(np.sqrt(np.mean(today["radiated"][i0:i1] ** 2)))
    s0 = float(np.median(ctl.p_m_pa / ctl.k_s_pa_m2))
    n = ctl.mouth_pa.size
    q1, phi, info = god.player_flow(note, "iowa_mf", rad_rms, n)
    gain, l1, gsrc = choose_gain(note, q1, ctl, force)
    q = q1 * gain
    s_req, bad = god.required_opening(q, l1["mouthpiece"], ctl.mouth_pa)
    dpc = drive(ctl.mouth_pa, l1["mouthpiece"], q)
    undet = ((ctl.mouth_pa - l1["mouthpiece"]) <= 0) | (q <= 1e-9)
    f0 = info["f0_hz"]
    # C1: the target's period on the player's phase
    t_s, t_d, t_q = god.fold(s_req, phi), god.fold(dpc, phi), god.fold(q, phi)
    t_u = god.fold(undet.astype(float), phi)
    t_p0 = god.fold(l1["mouthpiece"], phi)
    k = god.down_shift(t_s)
    t_s, t_d, t_q, t_u, t_p0 = (np.roll(v, k) for v in (t_s, t_d, t_q, t_u, t_p0))
    shut = t_s < SHUT * s0
    res = {
        "note": note,
        "f0_hz": f0,
        "gain": gain,
        "gain_source": gsrc,
        "s0_mm2": round(s0 * 1e6, 4),
        "mouth_kpa": round(float(np.median(ctl.mouth_pa[i0:i1])) / 1e3, 3),
        "infeasible_share": bad,
        "target": period_stats(t_s, t_d, f0, s0)
        | {
            # of the shut share, how much is shut with the drop pushing (a real closure) and how
            # much is undetermined (drop <= 0 or no flow: L2 can't tell)
            "shut_pushed": round(float(np.mean(shut & (t_u < 0.5))), 4),
            "shut_undetermined": round(float(np.mean(shut & (t_u >= 0.5))), 4),
            "dpc_min_kpa": round(float(t_d.min()) / 1e3, 3),
            "dpc_max_kpa": round(float(t_d.max()) / 1e3, 3),
            "flow_mean_ml_s": round(float(t_q.mean()) * 1e6, 2),
        },
        "period": {
            "open_s0": np.round(t_s / s0, 5).tolist(),
            "dpc_kpa": np.round(t_d / 1e3, 4).tolist(),
            "flow_ml_s": np.round(t_q * 1e6, 3).tolist(),
            "p_staple_kpa": np.round(t_p0 / 1e3, 4).tolist(),
            "undetermined": np.round(t_u, 3).tolist(),
        },
    }
    # today's, on its own phase, for the overlay and as the baseline score
    ph_t = god.own_phase(today["flow"], f_note)
    f_t = float(np.median(np.diff(ph_t[i0:i1]))) * FS / (2 * math.pi)
    d_t = drive(ctl.mouth_pa, today["mouthpiece"], today["flow"])
    o_s, o_d = god.fold(today["reed"], ph_t), god.fold(d_t, ph_t)
    kk = best_shift(o_s, t_s)
    o_s, o_d = np.roll(o_s, kk), np.roll(o_d, kk)
    res["today"] = period_stats(o_s, o_d, f_t, s0) | {"distance": distance(o_s, t_s)}
    res["today"] |= god.measure(today["radiated"], m) | {"early": early_tops(today["radiated"], m)}
    res["period_today"] = {
        "open_s0": np.round(o_s / s0, 5).tolist(),
        "dpc_kpa": np.round(o_d / 1e3, 4).tolist(),
    }
    # C0: the hand of God in from the note's first 50 ms
    shape = god.fold_clock(s_req, god.clock_phase(l1["mouthpiece"], f_note))
    l3, _c = god.engine(note, {"GOD_PUPPET": god.Puppet(shape, f_note, REF_RAMP, ctl.tongue)})
    res["god_ref"] = god.measure(l3["radiated"], m) | {"early": early_tops(l3["radiated"], m)}
    lst = OUT / "listen"
    write_wav(lst / f"{tag}_a_today.wav", today["radiated"][int(0.04 * FS) :])
    write_wav(lst / f"{tag}_c_god_ref.wav", l3["radiated"][int(0.04 * FS) :])
    return res


def _ref_job(args) -> dict:
    """C0's reference at another gain / ramp: (note, gain, (t0, t1) after T_ON, write)."""
    note, gain, ramp, write = args
    import os

    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    from clarinet_depth import write_wav

    m = ob.midi_of(note)
    f_note = air.hz(m)
    today, ctl = god.engine(note, {})
    i0, i1 = int(0.6 * FS), int(1.6 * FS)
    rad_rms = float(np.sqrt(np.mean(today["radiated"][i0:i1] ** 2)))
    q1, _phi, _info = god.player_flow(note, "iowa_mf", rad_rms, ctl.mouth_pa.size)
    q = q1 * gain
    l1, _c = god.engine(note, {"GOD_Q": q})
    s_req, bad = god.required_opening(q, l1["mouthpiece"], ctl.mouth_pa)
    shape = god.fold_clock(s_req, god.clock_phase(l1["mouthpiece"], f_note))
    rp = (god.T_ON + ramp[0], god.T_ON + ramp[1])
    l3, _c = god.engine(note, {"GOD_PUPPET": god.Puppet(shape, f_note, rp, ctl.tongue)})
    row = {"note": note, "gain": gain, "ramp": list(ramp), "infeasible": bad}
    row |= god.measure(l3["radiated"], m) | {"early": early_tops(l3["radiated"], m)}
    if write:
        write_wav(OUT / "listen" / f"{note.replace('#', 's')}_c_god_ref.wav",
                  l3["radiated"][int(0.04 * FS) :])  # fmt: skip
    return row


def refs(a) -> None:
    """C0's reference tried at gains x ramps (s after the note's start); ``--write`` the first."""
    from multiprocessing import get_context

    ramps = [tuple(float(x) for x in r.split("-")) for r in a.ramps]
    jobs = [(n, g, r, a.write) for n in a.notes for g in a.gains for r in ramps]
    with get_context("spawn").Pool(min(len(jobs), a.workers)) as pool:
        for r in pool.imap_unordered(_ref_job, jobs):
            print(json.dumps(r), flush=True)


def _plot_target(res: dict, path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    notes = list(res)
    fig, ax = plt.subplots(2, len(notes), figsize=(3.2 * len(notes), 6.4), squeeze=False)
    ph = np.arange(NPTS) / NPTS
    for j, note in enumerate(notes):
        r = res[note]
        t, o = r["period"], r["period_today"]
        a = ax[0, j]
        a.plot(ph, t["open_s0"], label="Iowa (L2)")
        a.plot(ph, o["open_s0"], label="today", alpha=0.7)
        u = np.asarray(t["undetermined"]) >= 0.5
        a.fill_between(ph, 0, 1, where=u, color="0.85", transform=a.get_xaxis_transform())
        a.set_title(f"{note}: opening (x S0)")
        a = ax[1, j]
        a.plot(t["dpc_kpa"], t["open_s0"], label="Iowa (L2)")
        a.plot(o["dpc_kpa"], o["open_s0"], label="today", alpha=0.7)
        a.set_xlabel("p_m - p_c (kPa)")
        a.set_title("the loop: opening vs drop")
    ax[0, 0].legend(fontsize=7)
    fig.suptitle("C1: the opening a real reed must make (grey: L2 can't tell: drop <= 0, no flow)")
    fig.tight_layout()
    fig.savefig(path, dpi=80)
    plt.close(fig)


def target(a) -> None:
    from multiprocessing import get_context

    from oboe_blade import write_references

    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "target.json"
    old = json.loads(path.read_text("utf-8")) if path.exists() else {}
    with get_context("spawn").Pool(min(len(a.notes), a.workers)) as pool:
        forced = dict(kv.split("=") for kv in a.gain)
        jobs = [(n, float(forced[n]) if n in forced else None) for n in a.notes]
        for r in pool.imap_unordered(_target_job, jobs):
            old[r["note"]] = r
            print(f"== {r['note']} gain {r['gain']}  target {json.dumps(r['target'])}", flush=True)
            print(f"   today {json.dumps({k: v for k, v in r['today'].items() if k != 'words'})}")
            print(f"   god_ref {json.dumps(r['god_ref'])}", flush=True)
    order = [n for n in (*NOTES, "G4", "C5") if n in old]
    old = {n: old[n] for n in order}
    path.write_text(json.dumps(old, indent=1), encoding="utf-8", newline=NL)
    _plot_target(old, OUT / "target.png")
    write_references(OUT / "listen", a.notes, dyns=("mf",))


# --- C1's loop read off: which static law does the target's opening follow? --------------------


def roll_open(d: np.ndarray, a: float, p: float, at: float, g: float) -> np.ndarray:
    """The clarinet's roll (Dalmont et al. 2003 Fig. 8, ``air.REED_ROLL``) as a static law in area:
    d = p (1 - S / a) + p g ((at a - S) / a)^2 below S = at a; solved for S (0 past closure)."""
    x = d / p
    s = a * (1 - x)
    # below the roll's start: x = 1 - u + g (at - u)^2, u = S / a -> g u^2 - (1 + 2 g at) u + ...
    lo = s < at * a
    bq = 1 + 2 * g * at
    cq = 1 + g * at * at - x
    disc = np.maximum(bq * bq - 4 * g * cq, 0.0)
    u = (bq - np.sqrt(disc)) / (2 * g) if g > 0 else 1 - x
    s = np.where(lo, a * u, s)
    return np.maximum(s, 0.0)


LAWS = {
    # name: (params' names, S(d, *params), x0 in units of (S0, p_M today, ...))
    "linear": (("a_s0", "p_kpa"), lambda d, a, p: np.maximum(a * (1 - d / p), 0.0)),
    "power": (("a_s0", "p_kpa", "n"), lambda d, a, p, n: a * np.maximum(1 - d / p, 0.0) ** n),
    "two_slits": (
        ("a_s0", "p_kpa", "side_a_s0", "side_p_kpa"),
        lambda d, a, p, sa, sp: (
            np.maximum(a * (1 - d / p), 0.0) + np.maximum(sa * (1 - d / sp), 0.0)
        ),
    ),
    "roll": (("a_s0", "p_kpa", "at", "gain"), roll_open),
}
X0 = {
    "linear": ([1.0, 6.0], [0.05, 0.5], [5.0, 60.0]),
    "power": ([1.0, 8.0, 2.0], [0.05, 0.5, 0.3], [5.0, 80.0, 8.0]),
    "two_slits": ([1.0, 5.0, 0.1, 20.0], [0.05, 0.5, 0.0, 2.0], [5.0, 60.0, 1.0, 200.0]),
    "roll": ([1.0, 5.0, 0.4, 3.0], [0.05, 0.5, 0.02, 0.0], [5.0, 60.0, 1.0, 200.0]),
}


def loopfit(a) -> None:
    """Static laws S(dpc) fitted to each note's target period where L2 can tell, in the flow's
    domain (S's error x sqrt(2 dpc / rho)), with the share of the flow's variance each leaves; and
    the loop's hysteresis (its area over its box)."""
    from scipy.optimize import least_squares

    tg = json.loads((OUT / "target.json").read_text("utf-8"))
    res = {}
    for note, r in tg.items():
        per = r["period"]
        s = np.asarray(per["open_s0"])
        d = np.asarray(per["dpc_kpa"])
        ok = np.asarray(per["undetermined"]) < 0.5
        w = np.sqrt(np.maximum(d, 0.0))
        q_t = s * w
        row = {}
        for law, (names, fn) in LAWS.items():
            x0, lo, hi = X0[law]

            def resid(x, fn=fn, d=d, s=s, w=w, ok=ok):
                return (fn(d[ok], *x) - s[ok]) * w[ok]

            best = None
            for k in (0.5, 1.0, 2.0):
                xs = np.clip(np.array(x0) * np.r_[1.0, k, np.ones(len(x0) - 2)], lo, hi)
                fit_ = least_squares(resid, xs, bounds=(lo, hi))
                if best is None or fit_.cost < best.cost:
                    best = fit_
            q_m = fn(d, *best.x) * w
            left = float(np.sum((q_m - q_t)[ok] ** 2) / np.sum((q_t[ok] - q_t[ok].mean()) ** 2))
            row[law] = {n_: round(float(v), 4) for n_, v in zip(names, best.x, strict=True)} | {
                "flow_var_left": round(left, 4)
            }
        # hysteresis: the loop's (shoelace) area over its bounding box
        area = 0.5 * abs(float(np.sum(d * np.roll(s, -1) - np.roll(d, -1) * s)))
        box = float((d.max() - d.min()) * (s.max() - s.min()))
        row["hysteresis"] = round(area / box, 4)
        res[note] = row
        print(f"== {note} (S0 {r['s0_mm2']} mm^2, mouth {r['mouth_kpa']} kPa) "
              f"hysteresis {row['hysteresis']}")  # fmt: skip
        for law in LAWS:
            print(f"   {law:10s} {json.dumps(row[law])}")
    (OUT / "loopfit.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline=NL)


# --- C3: the self-oscillating reed with a mechanism, scored against the target and Iowa -----------

BAD_WORDS = {
    "squeak",
    "octave",
    "double",
    "twelfth",
    "below",
    "unpitched",
    "warble",
    "off_pitch",
    "in_between",
    "silent",
}  # describe.WORDS less the clean ones
_TARGETS = None


def _targets() -> tuple[dict, dict]:
    global _TARGETS
    if _TARGETS is None:
        tg = json.loads((OUT / "target.json").read_text("utf-8"))
        pl = json.loads((ROOT / "reports/woodwind/oboe/shallow/targets.json").read_text("utf-8"))
        _TARGETS = (tg, pl)
    return _TARGETS


HELD_FROM_S = 0.8  # the held note: the describer's segments that reach past this


def held_words(x: np.ndarray, m: int) -> list[str]:
    """The describer's words on the held note only (segments reaching past HELD_FROM_S): a
    ramped hook's transition or the attack doesn't count (they are judged on their own)."""
    from tutti.woodwind import describe as ds

    d = ds.describe(x, FS, m, 0.0, 1.95)
    return sorted({s["word"] for s in d["segments"] if s["t_s"] + s["dur_s"] > HELD_FROM_S})


def score_run(out: dict, ctl, note: str, dyn: str = "mf") -> dict:
    """A run's held note against C1's target: its opening (what the air sees) and drop folded on
    its own phase; the top vs Iowa mf; the pitch; the describer."""
    tg, pl = _targets()
    t = tg[note]
    m = ob.midi_of(note)
    f_note = air.hz(m)
    row = god.measure(out["radiated"], m)
    if not row.get("speaks"):
        return row
    row["held_words"] = held_words(out["radiated"], m)
    s0 = t["s0_mm2"] * 1e-6  # today's rest opening: areas compared absolutely
    i0, i1 = int(god.A0 * FS), int(god.A1 * FS)
    ph = god.own_phase(out["flow"], f_note)
    f0 = float(np.median(np.diff(ph[i0:i1]))) * FS / (2 * math.pi)
    d = drive(ctl.mouth_pa, out["mouthpiece"], out["flow"])
    o_s, o_d = god.fold(out["air"], ph), god.fold(d, ph)
    t_s = np.asarray(t["period"]["open_s0"]) * s0
    row |= period_stats(o_s, o_d, f0, s0) | {"distance": distance(o_s, t_s)}
    if row["top"]:
        row["top_vs_iowa"] = round(row["top"] - pl[note][f"iowa_{dyn}"]["top"], 1)
        row["top_vs_phil"] = round(row["top"] - pl[note][f"phil_{dyn}"]["top"], 1)
    else:
        row["top_vs_iowa"] = row["top_vs_phil"] = None
    row["early"] = early_tops(out["radiated"], m)
    return row


def _screen_job(args) -> dict:
    note, variant, seed, vel = args if len(args) == 4 else (*args, god.MF)
    import os

    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    dyn = "ff" if vel > 0.9 else "mf"
    try:
        out, ctl, _s0 = ore.run(note, variant, seed, vel, seconds=god.SECONDS)
        row = {"note": note, "variant": variant, "seed": seed}
        if vel != god.MF:
            row["vel"] = vel
        row |= score_run(out, ctl, note, dyn)
    except Exception as e:  # noqa: BLE001 (a probe: report and go on)
        row = {"note": note, "variant": variant, "seed": seed, "error": repr(e)}
    return row


def fmt(r: dict) -> str:
    if "error" in r:
        return f"{r['note']:4s} {r['variant']:40s} ERROR {r['error'][:90]}"
    if not r.get("speaks"):
        return f"{r['note']:4s} {r['variant']:40s} silent"
    w = sorted(set(r.get("words", [])) - {"note", "onset", "attack", "transient"})
    return (f"{r['note']:4s} {r['variant']:40s} top {r['top']} ({r['top_vs_iowa']:+}) "
            f"c {r['cents']} L {r['level_db']} | open {r['open_mean_s0']} shut {r['shut']} "
            f"cl {r['close_ms']} re {r['reopen_ms']} dpc {r['dpc_pp_kpa']} dist {r['distance']} "
            f"{' '.join(w)}")  # fmt: skip


def screen(a) -> None:
    from multiprocessing import get_context

    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [(n, v, s, a.vel) for n in a.notes for v in a.variants for s in a.seeds]
    path = OUT / a.out
    old = json.loads(path.read_text("utf-8")) if path.exists() else []
    keyed = {(r["note"], r["variant"], r["seed"], r.get("vel")): r for r in old}
    with get_context("spawn").Pool(a.workers) as pool:
        for r in pool.imap_unordered(_screen_job, jobs):
            keyed[(r["note"], r["variant"], r["seed"], r.get("vel"))] = r
            print(fmt(r), flush=True)
            if len(keyed) % 24 == 0:  # saved as it goes
                path.write_text(json.dumps(list(keyed.values()), indent=1), "utf-8", newline=NL)
    path.write_text(json.dumps(list(keyed.values()), indent=1), encoding="utf-8", newline=NL)


def ok_note(r: dict) -> bool:
    """Plays the note: speaks, within 35 c, and the describer finds no fault."""
    if not r.get("speaks") or r.get("cents") is None or abs(r["cents"]) > 35:
        return False
    return not (set(r.get("held_words", r.get("words", []))) & BAD_WORDS)


def rank(a) -> None:
    """Per variant over its notes: how many play the note, the median top vs Iowa and distance
    to the target over those that do, and the worst."""
    rows = json.loads((OUT / a.src).read_text("utf-8"))
    by = {}
    for r in rows:
        by.setdefault(r["variant"], []).append(r)
    lines = []
    for v, rs in by.items():
        good = [r for r in rs if ok_note(r)]
        tv = [r["top_vs_iowa"] for r in good if r.get("top_vs_iowa") is not None]
        ds = [r["distance"] for r in good]
        bad = sorted(f"{r['note']}" for r in rs if not ok_note(r))
        lines.append((len(good), -float(np.median(tv)) if tv else -99, v, len(rs),
                      float(np.median(tv)) if tv else None, float(np.median(ds)) if ds else None,
                      bad))  # fmt: skip
    lines.sort(key=lambda x: (-x[0], -x[1]))
    for n_ok, _k, v, n, tv, dmed, bad in lines[: a.top]:
        tv_s = f"{tv:+.1f}" if tv is not None else "  -  "
        d_s = f"{dmed:.2f}" if dmed is not None else " - "
        print(f"{n_ok}/{n}  top-iowa {tv_s}  dist {d_s}  {v:44s} bad: {' '.join(bad)}")


# --- C5: the listening set and the low phrases ------------------------------------------------


def parse_cand(specs: list[str]) -> dict:
    """``NOTE=variant`` per note (``*=variant``: the default for any other note)."""
    return dict(sp.split("=", 1) for sp in specs)


def _listen_job(args) -> str:
    note, variant, label = args
    import os

    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    from clarinet_depth import write_wav

    out, _c, _s = ore.run(note, variant, 1, god.MF, seconds=god.SECONDS)
    write_wav(OUT / "listen" / f"{note.replace('#', 's')}_b_{label}.wav",
              out["radiated"][int(0.04 * FS) :])  # fmt: skip
    return f"{note} b_{label} ({variant})"


def listen(a) -> None:
    """Per note, the candidate's held note beside today's, the god reference (``target`` wrote
    a_today and c_god_ref) and Iowa / Philharmonia mf (z_). Each file alone at -20 LUFS, dry."""
    from multiprocessing import get_context

    from oboe_blade import write_references

    cand = parse_cand(a.cand)
    jobs = [(n, cand.get(n, cand.get("*")), a.label) for n in a.notes]
    with get_context("spawn").Pool(min(len(jobs), a.workers)) as pool:
        for r in pool.imap_unordered(_listen_job, jobs):
            print("  wrote", r, flush=True)
    write_references(OUT / "listen", a.notes, dyns=("mf",))


def phrase_controls(geo, ctl, notes, cand: dict):
    """Each note's control factors (``pm``, ``ks``, ``dm``, ``fr``, ``br``) from its key-down,
    gliding in log over ``double_reed.EMBOUCHURE_S`` as the embouchure's cells do; the hooks must
    be the same for every note (one reed). Returns the hooks."""
    n = ctl.mouth_pa.size
    t = np.arange(n) / FS
    reed = geo.reed()
    # each control's value where the controls leave it empty (``double_reed.simulate``'s)
    keys = (("pm", "p_m_pa", reed.p_m_pa), ("ks", "k_s_pa_m2", dr.K_S_PA_M2),
            ("dm", "damping_s", reed.damping_s or dr.REED_DAMPING_S),
            ("fr", "reed_hz", reed.f_hz or dr.REED_F_HZ), ("br", "mouth_pa", None))  # fmt: skip
    hooks0 = None
    logf = {k: np.zeros(n) for k, _a, _b in keys}
    for m, t0, _t1, _kind in notes:
        v = cand.get(ob.name_of(m), cand.get("*"))
        hooks, fac = ore.parse_variant(v)
        hooks.pop("RAMP_T", None)
        if hooks0 is None:
            hooks0 = hooks
        if hooks != hooks0:
            raise ValueError(f"one reed: {ob.name_of(m)}'s hooks {hooks} differ from {hooks0}")
        u = np.clip((t - t0) / dr.EMBOUCHURE_S, 0.0, 1.0)
        for k, _a, _b in keys:
            target_ = math.log(fac.get(k, 1.0))
            logf[k] = logf[k] + u * (target_ - logf[k])
    for k, attr, base in keys:
        if not np.any(logf[k]):
            continue
        arr = getattr(ctl, attr)
        if arr is None:
            arr = np.full(n, base)
        setattr(ctl, attr, np.asarray(arr, float) * np.exp(logf[k]))
    return hooks0 or {}


def _phrase_job(args) -> dict:
    pname, groups, label, cand, seed = args
    import os

    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    from clarinet_depth import write_wav
    from reed_phrases import schedule

    from tutti.woodwind import describe as ds

    ev, notes, _sw, seconds = schedule("oboe", groups, god.MF)
    from tutti.woodwind import oboe_design as od

    geo = od.main_oboe()
    ctl = od.perform(geo, ev, seconds, seed=seed)
    hooks = phrase_controls(geo, ctl, notes, cand) if cand else {}
    keep = dr.SMOOTH_S, dr.HOLE_VISCOUS
    if geo.smooth_s is not None:
        dr.SMOOTH_S = geo.smooth_s
    if geo.hole_viscous is not None:
        dr.HOLE_VISCOUS = geo.hole_viscous
    try:
        out = ore.edge_simulate(geo.bore(), ctl, geo.reed(), hooks)
    finally:
        dr.SMOOTH_S, dr.HOLE_VISCOUS = keep
    x = out["radiated"]
    words = []
    for m, t0, t1, _kind in notes:
        d = ds.describe(x, FS, m, t0, t1)
        words.append(f"{ob.name_of(m)}:" + "/".join(sorted({s["word"] for s in d["segments"]})))
    write_wav(OUT / "listen" / f"phrase_{pname}_{label}.wav", x)
    return {"phrase": pname, "label": label, "words": words}


def phrases(a) -> None:
    """``oboe_shallow.low_phrases`` at mf: today's and the candidate's (per-note factors)."""
    from multiprocessing import get_context

    from oboe_shallow import low_phrases

    cand = parse_cand(a.cand)
    jobs = []
    for pname, groups in low_phrases().items():
        jobs.append((pname, groups, "a_today", {}, a.seed))
        jobs.append((pname, groups, f"b_{a.label}", cand, a.seed))
    res = {}
    with get_context("spawn").Pool(min(len(jobs), a.workers)) as pool:
        for r in pool.imap_unordered(_phrase_job, jobs):
            print(f"  phrase_{r['phrase']}_{r['label']}: " + " ".join(r["words"]), flush=True)
            res[f"{r['phrase']}/{r['label']}"] = r["words"]
    path = OUT / "phrases.json"
    old = json.loads(path.read_text("utf-8")) if path.exists() else {}
    old.update(res)
    path.write_text(json.dumps(old, indent=1), encoding="utf-8", newline=NL)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split(NL)[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("target")
    p.add_argument("--notes", nargs="+", default=list(NOTES))
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--gain", nargs="*", default=["B3=0.7", "E4=0.5"], help="NOTE=gain")
    sub.add_parser("loopfit")
    p = sub.add_parser("refs")
    p.add_argument("--notes", nargs="+", default=["E4"])
    p.add_argument("--gains", nargs="+", type=float, default=[1.0, 0.7])
    p.add_argument("--ramps", nargs="+", default=["0-0.05", "0.03-0.08"])
    p.add_argument("--write", action="store_true")
    p.add_argument("--workers", type=int, default=4)
    p = sub.add_parser("screen")
    p.add_argument("--notes", nargs="+", default=list(NOTES))
    p.add_argument("--variants", nargs="+", default=["today"])
    p.add_argument("--seeds", nargs="+", type=int, default=[1])
    p.add_argument("--workers", type=int, default=12)
    p.add_argument("--out", default="screen.json")
    p.add_argument("--vel", type=float, default=god.MF, help="mf 2/3; ff 1.0 (scored vs ff)")
    for name in ("listen", "phrases"):
        p = sub.add_parser(name)
        p.add_argument("--cand", nargs="+", required=True, help="NOTE=variant ... (*=default)")
        p.add_argument("--label", default="candidate")
        p.add_argument("--notes", nargs="+", default=list(NOTES))
        p.add_argument("--seed", type=int, default=1)
        p.add_argument("--workers", type=int, default=6)
    p = sub.add_parser("rank")
    p.add_argument("--src", default="screen.json")
    p.add_argument("--top", type=int, default=40)
    a = ap.parse_args()
    {
        "target": target,
        "loopfit": loopfit,
        "refs": refs,
        "screen": screen,
        "rank": rank,
        "listen": listen,
        "phrases": phrases,
    }[a.cmd](a)


if __name__ == "__main__":
    main()
