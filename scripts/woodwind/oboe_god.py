"""The hand of God: can our oboe sound like Iowa / Philharmonia at all, and where does it fail?

Probes only, physics broken on purpose (the user, 2026-12-05: "completely break physics ... just to
see if we can even replicate the iowa or philharmonic sound ... then we can work backwards").
Nothing in the engine, the instrument or its config changes. Top-down, each level one step closer
to a self-sounding reed:

- **L1, the players' flow by hand** (``GOD_Q``): no reed, no flow law. The reed's flow is
  prescribed per sample: a player's harmonics (Iowa / Philharmonia mf, 64 ms frames) divided by our
  body's flow-to-sound transfer (``oboe_emitter.body``, linear), each frame's harmonics interpolated
  in time on the frame's own f0 (the player's own wobble kept). Level: ``oboe_emitter``'s (the
  model's radiated rms less Iowa's mf step, 2.9 dB) x ``gain`` (the players' absolute level is
  unknown); the mean flow puts the averaged period's minimum at 0 (the reed just shut: an
  assumption, as there). Our time-domain body radiates it: does it sound like the player?
- **L2, the opening that flow needs**: the slit area the engine's own flow law (Bernoulli with the
  staple's recovery) needs to pass L1's flow at L1's pressure difference, per sample. Infeasible
  where it needs flow against the pressure.
- **L3, a puppet reed** (``GOD_PUPPET``): the loop closed again. The air sees an opening shape
  (one period, NPTS points, m^2) clocked by a ``Clock`` on the staple's pressure: a causal
  band-pass at the note's fundamental, its downward zero crossings (God's tuned ear). The shape
  is measured on the same clock in L1 (``clock_phase`` over L1's staple pressure), so no lag is
  guessed. The flow law is live; the bore's pressure sets the timing and the pitch. Ramped in over
  0.2-0.45 s from the reed's own opening (the attack is today's); no crossing for 2.5 periods: the
  shape's mean (no puffing without a sounding bore). Shapes: the player's (L2's), today's own
  (the machinery's control), today's at the player's mean size, the player's at today's mean size.

    uv run python scripts/woodwind/oboe_god.py run [--notes A#3 B3 C4 D4 E4 F4]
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

import oboe_reed_edge as ore  # noqa: E402

from tutti.woodwind import air  # noqa: E402
from tutti.woodwind import double_reed as dr  # noqa: E402
from tutti.woodwind import oboe as ob  # noqa: E402
from tutti.woodwind import oboe_design as od  # noqa: E402

OUT = ROOT / "reports" / "woodwind" / "oboe" / "god"
FS = air.FS_SIM
MF = 2 / 3
SECONDS = 2.1
T_ON = 0.05  # the prescribed flow starts (s)
T_OFF = 2.0
A0, A1 = 0.6, 1.8  # the stretch periods are folded over (s)
NPTS = 512
NL = chr(10)
WHOS = ("iowa_mf", "phil_mf")
GAINS = (1.0, 0.7, 0.5)  # the players' flow x (design: chosen; their absolute level is unknown)
MF_STEP_DB = 2.9  # oboe_emitter's: Iowa's median mf - ff step
FEASIBLE = 0.005  # a gain is feasible when under 0.5 % of the cycle needs flow against the pressure
CLOCK_Q = 2.0  # the clock's band-pass (design: chosen; wide enough for the players' vibrato)


def engine(note: str, hooks: dict, seed: int = 1):
    """The hooked reference on today's held-note controls (2.1 s)."""
    geo = od.main_oboe()
    ctl = ore.held(geo, ob.midi_of(note), seed, MF, SECONDS)
    keep = dr.SMOOTH_S, dr.HOLE_VISCOUS
    if geo.smooth_s is not None:
        dr.SMOOTH_S = geo.smooth_s
    if geo.hole_viscous is not None:
        dr.HOLE_VISCOUS = geo.hole_viscous
    try:
        out = ore.edge_simulate(geo.bore(), ctl, geo.reed(), hooks)
    finally:
        dr.SMOOTH_S, dr.HOLE_VISCOUS = keep
    return out, ctl


def player_flow(note: str, who: str, rad_rms: float, n: int):
    """L1's flow (m^3/s per sample at FS, gain 1) and its phase (rad) from a player's recording."""
    from oboe_emitter import align, body, coherent, period, references

    m = ob.midi_of(note)
    f_note = air.hz(m)
    n_h = int(16_000 // f_note)
    x, fs = references(note, m)[who]
    rows, f0r = coherent(x, fs, f_note, n_h)
    f_med = float(np.median(f0r))
    k = np.arange(1, n_h + 1)
    h, _z = body(od.main_oboe(), m)(f_med * k)
    step = MF_STEP_DB if who.endswith("mf") else 0.0
    scale = rad_rms * 10 ** (-step / 20) / float(np.sqrt(np.mean(np.asarray(x) ** 2)))
    ur = rows / h[None, :] * scale
    ur = ur * np.exp(-1j * k[None, :] * np.angle(ur[:, :1]))  # each frame: h1's phase 0
    nfr = int(0.064 * fs)
    tc = (np.arange(len(f0r)) * (nfr // 2) + nfr / 2) / fs  # the frames' centres (s)
    span = tc[-1] - tc[0]
    t = np.arange(n) / FS
    cyc = np.mod(np.clip(t - T_ON, 0.0, None), 2 * span)  # ping-pong through the frames
    tau = tc[0] + np.where(cyc < span, cyc, 2 * span - cyc)
    phi = 2 * math.pi * np.cumsum(np.interp(tau, tc, f0r)) / FS
    u = np.zeros(n)
    for j in range(n_h):
        if (j + 1) * f_med > 20_000:
            break
        re = np.interp(tau, tc, ur[:, j].real)
        im = np.interp(tau, tc, ur[:, j].imag)
        u += re * np.cos((j + 1) * phi) - im * np.sin((j + 1) * phi)
    dc = -float(period(align(ur)).min())
    env = np.clip((t - T_ON) / 0.03, 0.0, 1.0) * np.clip((T_OFF - t) / 0.05, 0.0, 1.0)
    return env * (u + dc), phi, {"f0_hz": round(f_med, 2), "dc_ml_s": round(dc * 1e6, 2)}


def required_opening(q: np.ndarray, p0: np.ndarray, pm: np.ndarray) -> tuple[np.ndarray, float]:
    """L2: the slit area the flow law needs to pass q at the drop pm - p0 (the staple's recovery
    included): 1 / S^2 = 2 dp / (rho q^2) + C_P / S_c^2. Returns it and the infeasible share
    (q > 0 at dp <= 0) of 0.5-1.9 s."""
    dp = pm - p0
    inv_sc2 = dr.C_P / (dr.S_C_M2 * dr.S_C_M2)
    s = np.zeros(q.size)
    ok = (q > 1e-9) & (dp > 0)
    s[ok] = 1.0 / np.sqrt(2 * dp[ok] / (dr.RHO * q[ok] ** 2) + inv_sc2)
    bad = (q > 1e-7) & (dp <= 0)
    return s, round(float(np.mean(bad[int(0.5 * FS) : int(1.9 * FS)])), 4)


class Clock:
    """God's tuned ear: a causal band-pass (RBJ, constant 0 dB peak, Q ``CLOCK_Q``) at the note's
    fundamental on the staple's pressure; its downward zero crossings (at least 0.7 nominal periods
    apart) mark the periods. ``step`` -> the phase in [0, 1), or None (no crossing yet, or none for
    2.5 periods)."""

    def __init__(self, f_note: float):
        w = 2 * math.pi * f_note / FS
        al = math.sin(w) / (2 * CLOCK_Q)
        a0 = 1 + al
        self.b = (al / a0, 0.0, -al / a0)
        self.a = (-2 * math.cos(w) / a0, (1 - al) / a0)
        self.z = [0.0, 0.0, 0.0, 0.0]  # x1 x2 y1 y2
        self.t0 = FS / f_note
        self.T = self.t0
        self.last = None

    def step(self, i: int, p: float) -> float | None:
        x1, x2, y1, y2 = self.z
        y = self.b[0] * p + self.b[1] * x1 + self.b[2] * x2 - self.a[0] * y1 - self.a[1] * y2
        self.z = [p, x1, y, y1]
        if y1 > 0 >= y and (self.last is None or i - self.last > 0.7 * self.t0):
            if self.last is not None:
                self.T = min(max(i - self.last, 0.8 * self.t0), 1.25 * self.t0)
            self.last = i
        if self.last is None or i - self.last > 2.5 * self.T:
            return None
        return min((i - self.last) / self.T, 0.999)


def clock_phase(mp: np.ndarray, f_note: float) -> np.ndarray:
    """The clock run over a staple-pressure record (``out["mouthpiece"]``; the puppet hears the
    previous sample's, so shifted by one), NaN where it has no phase."""
    c = Clock(f_note)
    ph = np.full(mp.size, np.nan)
    prev = 0.0
    for i in range(mp.size):
        v = c.step(i, prev)
        prev = mp[i]
        if v is not None:
            ph[i] = v
    return ph


def fold_clock(x: np.ndarray, ph: np.ndarray) -> np.ndarray:
    """One period of ``x`` on the clock's phase (NPTS bins), over A0-A1."""
    i0, i1 = int(A0 * FS), int(A1 * FS)
    p_, x_ = ph[i0:i1], x[i0:i1]
    ok = np.isfinite(p_)
    b = (p_[ok] * NPTS).astype(int) % NPTS
    acc = np.bincount(b, weights=x_[ok], minlength=NPTS)
    cnt = np.bincount(b, minlength=NPTS)
    per = acc / np.maximum(cnt, 1)
    empty = cnt == 0
    if empty.any():  # bins the clock never reached (a short period): interpolated
        idx = np.arange(NPTS)
        per[empty] = np.interp(idx[empty], idx[~empty], per[~empty], period=NPTS)
    return per


class Puppet:
    """L3: the air sees ``shape`` (on the ``Clock``'s phase), ramped in from the reed's own opening
    over ``ramp`` (s); without a clock, the shape's mean. ``tongue`` (the controls' per-sample
    tongue, 0-1; None: ignored, as the first runs): a tongue on the tip shuts what the air sees,
    x (1 - tongue), so a puppet in from the note's start still waits for the tongue's release
    (docs/woodwind/OBOE_CLOSING_HANDOFF.md C0)."""

    def __init__(self, shape: np.ndarray, f_note: float, ramp=(0.2, 0.45), tongue=None):
        self.shape = shape
        self.mean = float(shape.mean())
        self.clock = Clock(f_note)
        self.r0, self.r1 = int(ramp[0] * FS), max(int(ramp[1] * FS), int(ramp[0] * FS) + 1)
        self.tongue = tongue

    def step(self, i: int, s: float, se: float, p: float) -> float:
        val = self._step(i, s, se, p)
        if self.tongue is not None:
            val *= max(1.0 - float(self.tongue[i]), 0.0)
        return val

    def _step(self, i: int, s: float, se: float, p: float) -> float:
        ph = self.clock.step(i, p)
        g = min(max((i - self.r0) / (self.r1 - self.r0), 0.0), 1.0)
        if g == 0.0:
            return se
        if ph is None:
            val = self.mean
        else:
            x = ph * NPTS
            j = int(x)
            fr = x - j
            val = (1 - fr) * self.shape[j % NPTS] + fr * self.shape[(j + 1) % NPTS]
        return (1 - g) * se + g * val


# --- plots: one period on the signal's own phase ------------------------------------------------


def fold(x: np.ndarray, phi: np.ndarray) -> np.ndarray:
    """One period of ``x`` over A0-A1 by the phase ``phi`` (rad, NPTS bins)."""
    i0, i1 = int(A0 * FS), int(A1 * FS)
    b = (np.mod(phi[i0:i1], 2 * math.pi) / (2 * math.pi) * NPTS).astype(int) % NPTS
    acc = np.bincount(b, weights=x[i0:i1], minlength=NPTS)
    return acc / np.maximum(np.bincount(b, minlength=NPTS), 1)


def own_phase(q: np.ndarray, f0: float) -> np.ndarray:
    """A free-running note's phase: the Hilbert phase of its flow's fundamental (zero-phase
    band-pass 0.7-1.4 f0)."""
    from scipy import signal

    sos = signal.butter(2, [0.7 * f0, 1.4 * f0], "bandpass", fs=FS, output="sos")
    return np.unwrap(np.angle(signal.hilbert(signal.sosfiltfilt(sos, q))))


def down_shift(per: np.ndarray) -> int:
    """The roll that starts a period where it crosses its mean downward."""
    mu = per.mean()
    down = np.flatnonzero((per >= mu) & (np.roll(per, -1) < mu))
    return -int(down[0]) - 1 if down.size else 0


def aligned(flow, opening, dp) -> dict:
    """The three periods rolled together so the opening's downward mean crossing starts them."""
    k = down_shift(opening)
    return {"flow_ml_s": np.roll(flow, k) * 1e6, "opening_s0": np.roll(opening, k),
            "dp_kpa": np.roll(dp, k) / 1e3}  # fmt: skip


def _plot(note: str, periods: dict, path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(1, 3, figsize=(15, 4))
    ph = np.arange(NPTS) / NPTS
    titles = ("flow (ml/s)", "the air's opening (x S0)", "mouth - staple (kPa)")
    for who, p in periods.items():
        for a_, key, lab in zip(ax, ("flow_ml_s", "opening_s0", "dp_kpa"), titles, strict=True):
            a_.plot(ph, p[key], label=who)
            a_.set_title(lab)
            a_.set_xlabel("period (from the opening's downward mean crossing)")
    ax[0].legend()
    fig.suptitle(f"{note}: one period, today's main oboe vs the players' flow through our body")
    fig.tight_layout()
    fig.savefig(path, dpi=90)
    plt.close(fig)


# --- the run ------------------------------------------------------------------------------------


def measure(x: np.ndarray, m: int) -> dict:
    from oboe_settle import top_of_recording

    from tutti.woodwind import describe as ds

    seg = x[int(0.86 * FS) : int(1.94 * FS)]
    rms = float(np.sqrt(np.mean(seg**2)))
    if not np.isfinite(rms) or 20 * math.log10(rms + 1e-30) < ore.SILENT_DB:
        return {"speaks": False}
    _t, fy, _e = air.yin_track(seg, FS, fmin=0.4 * air.hz(m), fmax=2.6 * air.hz(m))
    v = np.isfinite(fy)
    cents = 1200 * np.log2(fy[v] / air.hz(m)) if v.any() else np.array([np.nan])
    d = ds.describe(x, FS, m, 0.0, 1.95)
    return {
        "speaks": True,
        "top": top_of_recording(seg, FS, m),
        "cents": round(float(np.median(cents)), 1),
        "cents_sd": round(float(np.std(cents)), 1),
        "level_db": round(20 * math.log10(rms), 2),
        "words": sorted({s["word"] for s in d["segments"]}),
    }


def opening_stats(s: np.ndarray, s0: float) -> dict:
    st = s[int(A0 * FS) : int(A1 * FS)]
    return {
        "opening_mean_s0": round(float(st.mean() / s0), 3),
        "opening_max_s0": round(float(np.percentile(st, 99) / s0), 3),
        "shut_share": round(float(np.mean(st < 0.02 * s0)), 3),
    }


def _note_job(args) -> dict:
    note, ramp = args if isinstance(args, tuple) else (args, (0.2, 0.45))
    import os

    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    from clarinet_depth import write_wav

    m = ob.midi_of(note)
    f_note = air.hz(m)
    tag = note.replace("#", "s")
    res = {"note": note}
    files = {}
    today, ctl = engine(note, {})
    tg = ctl.tongue if ramp[0] < 0.2 else None  # a puppet in early waits for the tongue
    i0, i1 = int(0.6 * FS), int(1.6 * FS)
    rad_rms = float(np.sqrt(np.mean(today["radiated"][i0:i1] ** 2)))
    s0 = float(np.median(ctl.p_m_pa / ctl.k_s_pa_m2))
    res["today"] = (measure(today["radiated"], m) | opening_stats(today["reed"], s0)
                    | {"flow_mean_ml_s": round(float(np.mean(today["flow"][i0:i1])) * 1e6, 1),
                       "s0_mm2": round(s0 * 1e6, 4)})  # fmt: skip
    files["a_today"] = today["radiated"]
    ph_t = own_phase(today["flow"], f_note)
    periods = {"today": aligned(fold(today["flow"], ph_t), fold(today["reed"], ph_t) / s0,
                                fold(ctl.mouth_pa - today["mouthpiece"], ph_t))}  # fmt: skip
    t_shape = fold_clock(today["reed"], clock_phase(today["mouthpiece"], f_note))
    n = ctl.mouth_pa.size
    for wi, who in enumerate(WHOS):
        q1, phi, info = player_flow(note, who, rad_rms, n)
        r = {"info": info}
        best = None
        for gain in GAINS:
            q = q1 * gain
            l1, _c = engine(note, {"GOD_Q": q})
            s_req, bad = required_opening(q, l1["mouthpiece"], ctl.mouth_pa)
            rg = {"L1": measure(l1["radiated"], m),
                  "L2": {"infeasible_share": bad,
                         "flow_mean_ml_s": round(float(np.mean(q[i0:i1])) * 1e6, 1)}
                  | opening_stats(s_req, s0)}  # fmt: skip
            if gain == 1.0:
                files[f"{'bc'[wi]}_L1_{who}_flow"] = l1["radiated"]
            shape = fold_clock(s_req, clock_phase(l1["mouthpiece"], f_note))
            l3, _c = engine(note, {"GOD_PUPPET": Puppet(shape, f_note, ramp, tg)})
            rg["L3"] = measure(l3["radiated"], m)
            files[f"{'de'[wi]}_L3_{who}_g{gain:g}"] = l3["radiated"]
            r[f"gain{gain:g}"] = rg
            key = (bad >= FEASIBLE, bad if bad >= FEASIBLE else -gain)
            if best is None or key < best[0]:
                per = aligned(fold(q, phi), fold(s_req, phi) / s0,
                              fold(ctl.mouth_pa - l1["mouthpiece"], phi))  # fmt: skip
                best = (key, gain, per, shape)
        r["chosen_gain"] = best[1]
        periods[f"{who} (gain {best[1]:g})"] = best[2]
        if who == "iowa_mf":  # size vs shape, closed loop
            p_shape = best[3]
            ratio = float(p_shape.mean() / t_shape.mean())
            for label, shp in (("control_today_shape", t_shape), ("size_only", t_shape * ratio),
                               ("shape_only", p_shape / ratio)):  # fmt: skip
                l3, _c = engine(note, {"GOD_PUPPET": Puppet(shp, f_note, ramp, tg)})
                r[f"L3_{label}"] = measure(l3["radiated"], m) | {
                    "opening_mean_s0": round(float(shp.mean() / s0), 3),
                    "opening_max_s0": round(float(shp.max() / s0), 3),
                }
                files[f"f_L3_{label}"] = l3["radiated"]
            res["shapes_s0"] = {"today": np.round(t_shape[::4] / s0, 4).tolist(),
                                "iowa_mf": np.round(p_shape[::4] / s0, 4).tolist()}  # fmt: skip
        res[who] = r
    for label, x in files.items():
        write_wav(OUT / "listen" / f"{tag}_{label}.wav", x[int(0.04 * FS) :])
    _plot(note, periods, OUT / f"periods_{tag}.png")
    return res


def run(a) -> None:
    from multiprocessing import get_context

    from oboe_blade import write_references

    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "god.json"
    old = json.loads(path.read_text("utf-8")) if path.exists() else {}
    with get_context("spawn").Pool(min(len(a.notes), a.workers)) as pool:
        for res in pool.imap_unordered(_note_job, [(n, tuple(a.ramp)) for n in a.notes]):
            old[res["note"]] = res
            print(f"== {res['note']} done", flush=True)
    path.write_text(json.dumps(old, indent=1), encoding="utf-8", newline=NL)
    write_references(OUT / "listen", a.notes, dyns=("mf",))


# --- working backwards: the reed that would make the player's opening ----------------------


def reed_period(x, dpc_k, smooth_s0, s0_ref, n_h):
    """The engine's reed (``double_reed.simulate``: s'' + g s' + w^2 (s - s0) = -(w^2 / k_s) dpc)
    driven by the periodic ``dpc`` (harmonic phasors ``dpc_k``, k = 0..n_h) in steady state; its
    opening the air sees, S^2 / (S + sm S0_ref) for S > 0, one period at NPTS points. ``x``: (log
    f_r, log g, log k_s, s0). The wall's contact is left out (a linear reed; the opening clips)."""
    fr, g, ks, s0 = math.exp(x[0]), math.exp(x[1]), math.exp(x[2]), x[3]
    w2 = (2 * math.pi * fr) ** 2
    k = np.arange(n_h + 1)
    wk = 2 * math.pi * k * dpc_k["f0"]
    resp = w2 / (w2 - wk**2 + 1j * g * wk)
    sk = -resp * dpc_k["ph"] / ks
    sk[0] += s0
    t = np.arange(NPTS) / NPTS
    s = np.real(np.exp(2j * math.pi * np.outer(t, k)) @ (sk * np.where(k > 0, 2.0, 1.0)))
    sp = np.maximum(s, 0.0)
    return sp * sp / (sp + smooth_s0 * s0_ref + 1e-30), s


def harmonics(per: np.ndarray, n_h: int) -> np.ndarray:
    """Phasors k = 0..n_h of one period (x = Re sum_k c_k P_k e^{j k w t}, c_0 = 1, c_k = 2)."""
    return np.fft.rfft(per)[: n_h + 1] / per.size


def fit_reed(s_target, dpc_per, f0, smooth_s0, s0_ref, x0):
    from scipy.optimize import least_squares

    n_h = min(int(8000 // f0), NPTS // 2 - 1)
    dk = {"f0": f0, "ph": harmonics(dpc_per, n_h)}
    scale = float(s_target.max())

    def res(x):
        se, _s = reed_period(x, dk, smooth_s0, s0_ref, n_h)
        return (se - s_target) / scale

    lo = [math.log(150.0), math.log(20.0), x0[2] - math.log(20), 0.02 * s0_ref]
    hi = [math.log(12_000.0), math.log(2e5), x0[2] + math.log(20), 4.0 * s0_ref]
    best = None
    for df in (0.5, 1.0, 2.0):  # a few starts in the resonance
        for dg in (0.3, 1.0, 3.0):
            xs = np.clip([x0[0] + math.log(df), x0[1] + math.log(dg), x0[2], x0[3]], lo, hi)
            r = least_squares(res, xs, bounds=(lo, hi))
            if best is None or r.cost < best.cost:
                best = r
    se, s = reed_period(best.x, dk, smooth_s0, s0_ref, n_h)
    rms = float(np.sqrt(np.mean((se - s_target) ** 2)) / scale)
    return best.x, se, rms


def _fit_job(note: str) -> dict:
    import os

    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    g_all = json.loads((OUT / "god.json").read_text("utf-8"))
    gain = g_all[note]["iowa_mf"]["chosen_gain"]
    m = ob.midi_of(note)
    f_note = air.hz(m)
    today, ctl = engine(note, {})
    i0, i1 = int(0.6 * FS), int(1.6 * FS)
    rad_rms = float(np.sqrt(np.mean(today["radiated"][i0:i1] ** 2)))
    s0 = float(np.median(ctl.p_m_pa / ctl.k_s_pa_m2))
    ks0 = float(np.median(ctl.k_s_pa_m2))
    fr0 = float(np.median(ctl.reed_hz))
    g0 = float(np.median(ctl.damping_s))
    sm = float(np.median(ctl.smooth_s))
    inv_sc2 = dr.C_P / (dr.S_C_M2 * dr.S_C_M2)
    x0 = [math.log(fr0), math.log(g0), math.log(ks0), s0]
    rows = {"note": note, "gain": gain,
            "today_params": {"f_r_hz": round(fr0, 1), "damping_s": round(g0, 1),
                             "k_s_pa_m2": round(ks0, 1), "s0_mm2": round(s0 * 1e6, 4),
                             "p_M_kpa": round(ks0 * s0 / 1e3, 2),
                             "mouth_kpa": round(float(np.median(ctl.mouth_pa[i0:i1])) / 1e3,
                                                2)}}  # fmt: skip

    def drive(q, p0):  # the constriction's drop the reed feels: (pm - p0) + rho q^2 C_P / (2 S_c^2)
        return ctl.mouth_pa - p0 + 0.5 * dr.RHO * q * np.abs(q) * inv_sc2

    def report(label, opening, dpc, phi, f0):
        tgt = fold(opening, phi)
        dpp = fold(dpc, phi)
        x, se, rms = fit_reed(tgt, dpp, f0, sm, s0, x0)
        fr, g, ks, s0f = math.exp(x[0]), math.exp(x[1]), math.exp(x[2]), x[3]
        rows[label] = {"f_r_hz": round(fr, 1), "damping_s": round(g, 1),
                       "q_factor": round(2 * math.pi * fr / g, 2), "k_s_pa_m2": round(ks, 1),
                       "s0_mm2": round(s0f * 1e6, 4), "p_M_kpa": round(ks * s0f / 1e3, 2),
                       "misfit_rms": round(rms, 3),
                       "drive_mean_kpa": round(float(dpp.mean()) / 1e3, 2),
                       "drive_pp_kpa": round(float(dpp.max() - dpp.min()) / 1e3, 2)}  # fmt: skip
        return tgt, se

    # the check: today's own reed (its parameters known)
    ph_t = own_phase(today["flow"], f_note)
    f_t = float(np.median(np.diff(ph_t[i0:i1]))) * FS / (2 * math.pi)
    tt, st = report(
        "fit_today", today["reed"], drive(today["flow"], today["mouthpiece"]), ph_t, f_t
    )
    # the player: L1's flow and pressure, L2's opening
    q1, phi, info = player_flow(note, "iowa_mf", rad_rms, ctl.mouth_pa.size)
    q = q1 * gain
    l1, _c = engine(note, {"GOD_Q": q})
    s_req, _bad = required_opening(q, l1["mouthpiece"], ctl.mouth_pa)
    ti, si = report("fit_iowa", s_req, drive(q, l1["mouthpiece"]), phi, info["f0_hz"])
    rows["periods_s0"] = {k: np.round(v[::8] / s0, 4).tolist() for k, v in
                          (("today", tt), ("today_fit", st), ("iowa", ti),
                           ("iowa_fit", si))}  # fmt: skip
    return rows


def fit(a) -> None:
    from multiprocessing import get_context

    with get_context("spawn").Pool(min(len(a.notes), a.workers)) as pool:
        res = {r["note"]: r for r in pool.imap_unordered(_fit_job, a.notes)}
    for note in a.notes:
        r = res[note]
        print(f"== {note} (Iowa gain {r['gain']})  today's reed: {json.dumps(r['today_params'])}")
        for k in ("fit_today", "fit_iowa"):
            print(f"  {k:10s} {json.dumps(r[k])}")
    (OUT / "reed_fit.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline=NL)


RAMP = "@0.2-0.45"


def physical_variants(r: dict) -> dict:
    """The fitted reed back in the real engine (no hand of God): control factors on today's cell
    (``oboe_reed_edge.parse_variant``: fr, dm, ks, pm), ramped in after the note speaks."""
    t, f = r["today_params"], r["fit_iowa"]
    fr = f["f_r_hz"] / t["f_r_hz"]
    dm = f["damping_s"] / t["damping_s"]
    ks = f["k_s_pa_m2"] / t["k_s_pa_m2"]
    pm = f["p_M_kpa"] / t["p_M_kpa"]
    return {
        "g_fit_all": f"fr:{fr:.4g}+dm:{dm:.4g}+ks:{ks:.4g}+pm:{pm:.4g}{RAMP}",
        "h_fit_statics": f"ks:{ks:.4g}+pm:{pm:.4g}{RAMP}",
        "i_fit_dynamics": f"fr:{fr:.4g}+dm:{dm:.4g}{RAMP}",
        "j_fit_pM_only": f"pm:{pm:.4g}{RAMP}",
    }


def _phys_job(args) -> dict:
    note, label, variant = args
    import os

    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    from clarinet_depth import write_wav

    out, _c, s0 = ore.run(note, variant, 1, MF, seconds=SECONDS)
    m = ob.midi_of(note)
    row = {"note": note, "label": label, "variant": variant} | measure(out["radiated"], m)
    row |= opening_stats(out["reed"], s0)
    write_wav(
        OUT / "listen" / f"{note.replace('#', 's')}_{label}.wav", out["radiated"][int(0.04 * FS) :]
    )
    return row


def physical(a) -> None:
    from multiprocessing import get_context

    fits = json.loads((OUT / "reed_fit.json").read_text("utf-8"))
    jobs = [(n, lab, v) for n in a.notes for lab, v in physical_variants(fits[n]).items()]
    with get_context("spawn").Pool(a.workers) as pool:
        rows = list(pool.imap_unordered(_phys_job, jobs))
    rows.sort(key=lambda r: (a.notes.index(r["note"]), r["label"]))
    for r in rows:
        w = sorted(set(r.get("words", [])) - {"note", "onset"})
        cells = (f"top {r['top']} c {r['cents']}±{r['cents_sd']} L {r['level_db']} open mean "
                 f"{r['opening_mean_s0']} max {r['opening_max_s0']} shut {r['shut_share']} {w}"
                 if r.get("speaks") else "silent")  # fmt: skip
        print(f"{r['note']:4s} {r['label']:15s} {cells}   ({r['variant']})")
    (OUT / "physical.json").write_text(json.dumps(rows, indent=1), encoding="utf-8", newline=NL)


class Governor:
    """A player who listens (``double_reed.simulate``'s ``player``, every 5 ms): from 0.45 s on, the
    staple's pressure swing over the last 20 ms (peak to peak) is held at ``target_pa`` by the
    breath (x exp(0.15 log(target / swing)) a call, the total within 0.5-1.5 of the start). Non-
    physical in its aim (it knows Iowa's swing), physical in its knob (the mouth pressure)."""

    def __init__(self, target_pa: float):
        self.target = target_pa
        self.total = 1.0
        self.log = []

    def __call__(self, i: int, mp: np.ndarray, knobs: dict) -> None:
        if i < int(0.45 * FS) or i > int((T_OFF - 0.1) * FS):
            return
        w = mp[i - int(0.02 * FS) : i]
        pp = float(w.max() - w.min())
        if pp <= 0:
            return
        f = math.exp(0.15 * math.log(self.target / pp))
        f = min(max(self.total * f, 0.5), 1.5) / self.total
        self.total *= f
        knobs["mouth"][i:] *= f
        self.log.append((round(i / FS, 3), round(pp, 0), round(self.total, 3)))


def _gov_job(args) -> dict:
    note, label, variant, target = args
    import os

    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    from clarinet_depth import write_wav

    gv = Governor(target)
    out, ctl, s0 = ore.run(note, variant, 1, MF, seconds=SECONDS, player=gv)
    m = ob.midi_of(note)
    row = (
        {
            "note": note,
            "label": label,
            "variant": variant,
            "target_kpa": round(target / 1e3, 2),
            "breath_x_end": gv.total,
        }
        | measure(out["radiated"], m)
        | opening_stats(out["reed"], s0)
    )
    seg = out["mouthpiece"][int(1.2 * FS) : int(1.9 * FS)]
    row["swing_kpa_held"] = round(float(seg.max() - seg.min()) / 1e3, 2)
    write_wav(
        OUT / "listen" / f"{note.replace('#', 's')}_{label}.wav", out["radiated"][int(0.04 * FS) :]
    )
    return row


def governed(a) -> None:
    """Today's reed and the fitted ones, each with the Governor holding Iowa's staple swing."""
    from multiprocessing import get_context

    fits = json.loads((OUT / "reed_fit.json").read_text("utf-8"))
    jobs = []
    for n in a.notes:
        tgt = fits[n]["fit_iowa"]["drive_pp_kpa"] * 1e3
        pv = physical_variants(fits[n])
        for lab, v in (("k_gov_today_reed", "today"), ("l_gov_fit_all", pv["g_fit_all"]),
                       ("m_gov_fit_dynamics", pv["i_fit_dynamics"])):  # fmt: skip
            jobs.append((n, lab, v, tgt))
    with get_context("spawn").Pool(a.workers) as pool:
        rows = list(pool.imap_unordered(_gov_job, jobs))
    rows.sort(key=lambda r: (a.notes.index(r["note"]), r["label"]))
    for r in rows:
        w = sorted(set(r.get("words", [])) - {"note", "onset"})
        cells = (f"top {r['top']} c {r['cents']}±{r['cents_sd']} L {r['level_db']} swing "
                 f"{r['swing_kpa_held']} (target {r['target_kpa']}) breath x{r['breath_x_end']:.2f}"
                 f" open mean {r['opening_mean_s0']} max {r['opening_max_s0']} shut "
                 f"{r['shut_share']} {w}" if r.get("speaks") else "silent")  # fmt: skip
        print(f"{r['note']:4s} {r['label']:19s} {cells}")
    (OUT / "governed.json").write_text(json.dumps(rows, indent=1), encoding="utf-8", newline=NL)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split(NL)[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("physical", "governed"):
        p = sub.add_parser(name)
        p.add_argument("--notes", nargs="+", default=["A#3", "B3", "C4", "D4", "E4", "F4"])
        p.add_argument("--workers", type=int, default=12)
    p = sub.add_parser("_unused")
    p.add_argument("--notes", nargs="+", default=["A#3", "B3", "C4", "D4", "E4", "F4"])
    p.add_argument("--workers", type=int, default=12)
    for name in ("run", "fit"):
        p = sub.add_parser(name)
        p.add_argument("--notes", nargs="+", default=["A#3", "B3", "C4", "D4", "E4", "F4"])
        p.add_argument("--workers", type=int, default=6)
        p.add_argument(
            "--ramp",
            nargs=2,
            type=float,
            default=[0.2, 0.45],
            help="L3's puppet's ramp (s); from before 0.2 s it waits for the tongue",
        )
    a = ap.parse_args()
    {"run": run, "fit": fit, "physical": physical, "governed": governed}[a.cmd](a)


if __name__ == "__main__":
    main()
