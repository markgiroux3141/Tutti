"""The oboe's source taken apart: attacks, and an emitter fitted through the body to a real oboe.

Probes only: nothing in the engine, the instrument or its config changes. Results in
``reports/woodwind/oboe_emitter/`` (README.md there).

    uv run python scripts/woodwind/oboe_emitter.py onsets [--notes A#3 C4 ...]
    uv run python scripts/woodwind/oboe_emitter.py early [--notes ...]

- ``onsets``: the colour of a note over time from its onset (40 ms frames, 10 ms hop): the 4-16 kHz
  share ("top"), the 1.5-4 kHz share, the level re the note's body. Iowa mf, Philharmonia mf
  (1.5 s and 0.25 s notes), the main oboe today and the settled states of
  ``oboe_darkness.SETTLED``. Do real players start bright and settle?
- ``early``: the settled embouchure moved inside the attack (from 0-60 ms after the tongue lets go,
  over 20-100 ms): how early can the move be and still land in the dark state?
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

from tutti.woodwind import air  # noqa: E402
from tutti.woodwind import oboe as ob  # noqa: E402
from tutti.woodwind import oboe_design as od  # noqa: E402

OUT = ROOT / "reports" / "woodwind" / "oboe_emitter"
FS = air.FS_SIM
MF = 2 / 3
PHIL = ROOT / "real instrument samples" / "Philharmonia oboe" / "oboe"
NOTES = ("A#3", "C4", "D4", "E4", "G4", "A4", "C5", "E5")
# Time windows from the onset (s) the trajectories are summarized in.
WINDOWS = ((0.0, 0.05), (0.05, 0.1), (0.1, 0.2), (0.2, 0.4), (0.4, 0.8), (0.8, 1.4))


def _r(v, nd: int = 1):
    if isinstance(v, (list, tuple, np.ndarray)):
        return [_r(x, nd) for x in v]
    return None if v is None or not np.isfinite(v) else round(float(v), nd)


# --- reading a note over time ------------------------------------------------------------------


def trajectory(x: np.ndarray, fs: float, f_note: float, win_s=0.04, hop_s=0.01) -> list[dict]:
    """Per frame from the onset (the first frame within 20 dB of the note's loudest): t, the level
    re the loudest frame, the top (4-16 kHz share of the harmonics' power), the 1.5-4 kHz share."""
    from oboe_source import measured_f0, phasors

    n, hop = int(win_s * fs), int(hop_s * fs)
    lev = np.array(
        [10 * np.log10(np.mean(x[a : a + n] ** 2) + 1e-30) for a in range(0, x.size - n, hop)]
    )
    on = int(np.flatnonzero(lev > lev.max() - 20)[0])
    nh = int(16_000 // f_note)
    fk = f_note * np.arange(1, nh + 1)
    rows = []
    for i in range(on, lev.size):
        if lev[i] < lev.max() - 30:
            break
        seg = x[i * hop : i * hop + n]
        f0 = measured_f0(seg, fs, f_note)
        h = np.abs(phasors(seg, fs, f0, nh)) ** 2
        tot = h.sum()
        rows.append(
            {
                "t": (i - on) * hop_s,
                "level": lev[i] - lev.max(),
                "top": 10 * np.log10(h[fk >= 4000].sum() / tot + 1e-30),
                "mid": 10 * np.log10(h[(fk >= 1500) & (fk < 4000)].sum() / tot + 1e-30),
            }
        )
    return rows


def summarize(rows: list[dict]) -> dict:
    """The trajectory's mean per WINDOWS stretch (power means of the shares)."""
    out = {}
    for a, b in WINDOWS:
        sel = [r for r in rows if a <= r["t"] < b]
        if not sel:
            continue
        key = f"{int(a * 1000)}-{int(b * 1000)}"
        out[key] = {
            k: _r(10 * np.log10(np.mean([10 ** (r[k] / 10) for r in sel])))
            for k in ("level", "top", "mid")
        }
    return out


def iowa_whole(dyn: str, m: int) -> np.ndarray | None:
    """Iowa's note with its attack (``reference.notes``' runs, not their middle half), 44.1 kHz."""
    import soundfile as sf

    from tutti.core import reference as rf

    octave = next(k for k, v in rf.OBOE.octaves.items() if m in v)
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
            if (i - start) * 0.01 > 0.3:
                runs.append((start * hop, i * hop))
            start = None
    for mm, (a, b) in zip(list(rf.OBOE.octaves[octave]), runs, strict=False):
        if mm == m:
            return x[max(a - 2 * hop, 0) : b]
    return None


def phil_whole(note: str, dur: str, pdyn: str = "mezzo-forte") -> np.ndarray | None:
    """A Philharmonia file (mono, at its rate) and its rate."""
    import soundfile as sf

    f = PHIL / f"oboe_{note.replace('#', 's')}_{dur}_{pdyn}_normal.mp3"
    if not f.exists():
        return None
    y, fs = sf.read(f)
    return (y.mean(axis=1) if y.ndim > 1 else y), fs


# --- the model's runs ----------------------------------------------------------------------------


def settled_run(geo, m, x, t0=0.20, t1=0.45, seed=1, breath_x=1.0):
    """``oboe_darkness._settled_run`` with the move's times free (s from the run's start; the key at
    0.05, the tongue lets go ~0.075)."""
    from oboe_darkness import ramp

    ev = [air.Event(0.05, m, True, MF), air.Event(2.0, m, False)]
    ctl = od.perform(geo, ev, 2.1, seed=seed)
    n = ctl.mouth_pa.size
    for k, v in (
        ("reed_hz", geo.embouchure_at(m, MF)),
        ("p_m_pa", geo.lip_pressure_at(m, MF)),
        ("damping_s", geo.damping_at(m, MF)),
        ("smooth_s", geo.smoothing_at(m, MF)),
        ("k_s_pa_m2", geo.stiffness_at(m)),
    ):
        cur = getattr(ctl, k)
        setattr(ctl, k, np.array(np.full(n, v) if cur is None else cur, dtype=float))
    ctl.mouth_pa = np.array(ctl.mouth_pa, dtype=float)
    ks, pm, damp, fr = x
    ctl.k_s_pa_m2 *= ramp(n, t0, t1, ks)
    ctl.p_m_pa *= ramp(n, t0, t1, pm)
    ctl.damping_s *= ramp(n, t0, t1, damp)
    ctl.reed_hz *= ramp(n, t0, t1, fr)
    ctl.mouth_pa *= ramp(n, t0, t1, breath_x)
    return od.simulate(geo, ctl), ctl


def _fmt_summary(name: str, s: dict) -> str:
    cells = []
    for _k, v in s.items():
        cells.append(f"{v['top']:6.1f}/{v['mid']:5.1f}")
    return f"  {name:22s} " + " ".join(cells)


def onsets(a) -> None:
    from oboe_darkness import SETTLED

    OUT.mkdir(parents=True, exist_ok=True)
    geo = od.main_oboe()
    res = {}
    head = " ".join(f"{int(x * 1000):>5d}-{int(y * 1000):<5d}" for x, y in WINDOWS)
    print(f"top / 1.5-4 kHz share (dB), per stretch from the onset (ms):\n  {'':22s} {head}")
    for note in a.notes:
        m = ob.midi_of(note)
        f = air.hz(m)
        row = {}
        seg = iowa_whole("mf", m)
        if seg is not None:
            row["iowa_mf"] = summarize(trajectory(seg, 44100.0, f))
        seg = iowa_whole("ff", m)
        if seg is not None:
            row["iowa_ff"] = summarize(trajectory(seg, 44100.0, f))
        for dur in ("15", "025"):
            p = phil_whole(note, dur)
            if p is not None:
                row[f"phil_mf_{dur}"] = summarize(trajectory(p[0], p[1], f))
        out, _ = settled_run(geo, m, (1.0, 1.0, 1.0, 1.0))
        row["model_today"] = summarize(trajectory(out["radiated"], FS, f))
        for k, x in enumerate(SETTLED.get(note, ())):
            out, _ = settled_run(geo, m, x)
            row[f"model_settled_{'bc'[k]}"] = summarize(trajectory(out["radiated"], FS, f))
        res[note] = row
        print(f"== {note}")
        for name, s in row.items():
            print(_fmt_summary(name, s))
    (OUT / "onsets.json").write_text(json.dumps(res, indent=1), "utf-8")


# --- the move inside the attack ----------------------------------------------------------------

EARLY_STARTS_S = (0.075, 0.09, 0.11, 0.135)  # the tongue lets go ~0.075 s into the run
EARLY_DURS_S = (0.02, 0.05, 0.1)


def early(a) -> None:
    from oboe_darkness import SETTLED, _body

    from tutti.woodwind import describe as ds

    OUT.mkdir(parents=True, exist_ok=True)
    geo = od.main_oboe()
    res = []
    for note in a.notes:
        m = ob.midi_of(note)
        f = air.hz(m)
        x = SETTLED[note][-1]
        print(f"== {note}  settled state {x}")
        for t0 in a.starts:
            for d in a.durs:
                for seed in (1, 2, 3):
                    out, ctl = settled_run(geo, m, x, t0=t0, t1=t0 + d, seed=seed)
                    body = _body(out, ctl, m)
                    row = {"note": note, "x": x, "t0": t0, "dur": d, "seed": seed} | body
                    if body["speaks"]:
                        s = summarize(trajectory(out["radiated"], FS, f))
                        row["onset"] = s
                        d_ = ds.describe(out["radiated"], FS, m, 0.0, 1.95)
                        row["words"] = sorted({s["word"] for s in d_["segments"]})
                    res.append(row)
                    if seed == 1 or not body["speaks"]:
                        on = row.get("onset", {})
                        print(
                            f"  move at {1000 * (t0 - 0.075):+4.0f} ms over {1000 * d:3.0f} ms "
                            f"seed {seed}: "
                            + (
                                f"body top {body['top_db']} {body['cents']:+.0f} c, "
                                f"0-50 {on.get('0-50', {}).get('top')} 50-100 "
                                f"{on.get('50-100', {}).get('top')} 100-200 "
                                f"{on.get('100-200', {}).get('top')} {row.get('words')}"
                                if body["speaks"]
                                else "SILENT"
                            )
                        )
    (OUT / a.out).write_text(json.dumps(res, indent=1), "utf-8")


# --- the emitter: the reed's flow a real oboe needs, through our body ---------------------------

EMIT_NOTES = ("A#3", "C4", "D4", "E4")
FRAME_S = 0.064
EM_EDGES = (0, 700, 1500, 2500, 4000, 6000, 9000, 16000)
RHO = 1.2


def body(geo, m: int):
    """The main oboe's body for note ``m`` as played (the holes' areas of a held mf note): a
    function f -> (H radiated Pa per m^3/s at the references' listener, Z the pressure at the reed's
    node per m^3/s), ``oboe_radiation.tube_solution`` (linear: the holes' jet loss left out)."""
    from oboe_darkness import held_ctl
    from oboe_radiation import abeam, monopole_sum, tube_solution

    ctl = held_ctl(geo, m, 1.0)
    area = np.asarray(ctl.hole_area_m2)[int(0.6 * FS)]

    def at(freqs):
        freqs = np.atleast_1d(np.asarray(freqs, dtype=float))
        sol = tube_solution(geo, area, freqs)
        return monopole_sum(sol, freqs, abeam(sol)), sol["p"][0]

    return at


def coherent(x: np.ndarray, fs: float, f_note: float, n_h: int, frame_s=FRAME_S):
    """Harmonic phasors per frame (the frame's own f0), each frame rotated so h1's phase is 0, and
    the frames' f0s. Rows: frames."""
    from oboe_source import measured_f0, phasors

    n = int(frame_s * fs)
    rows, f0s = [], []
    for a in range(0, x.size - n, n // 2):
        seg = x[a : a + n]
        f0 = measured_f0(seg, fs, f_note)
        ph = phasors(seg, fs, f0, n_h)
        rows.append(ph)
        f0s.append(f0)
    return np.array(rows), np.array(f0s)


def align(rows: np.ndarray) -> np.ndarray:
    """Each frame's phasors rotated so h1's phase is 0 (a time shift per frame), then averaged."""
    k = np.arange(1, rows.shape[1] + 1)
    rot = np.exp(-1j * k[None, :] * np.angle(rows[:, :1]))
    return (rows * rot).mean(axis=0)


def band_db(fk: np.ndarray, power: np.ndarray, edges=EM_EDGES) -> dict:
    tot = power.sum()
    out = {}
    for lo, hi in zip(edges[:-1], edges[1:], strict=True):
        s = (fk >= lo) & (fk < hi)
        out[f"{lo}-{hi}"] = _r(10 * np.log10(power[s].sum() / tot)) if s.any() else None
    return out


def period(ph: np.ndarray, npts: int = 512, dc: float = 0.0) -> np.ndarray:
    """One period from harmonic phasors (x = Re sum P_k e^{j k w t})."""
    t = np.arange(npts) / npts
    k = np.arange(1, ph.size + 1)
    return dc + np.real(np.exp(2j * math.pi * np.outer(t, k)) @ ph)


def shape_stats(u: np.ndarray) -> dict:
    """The flow period's shape: the share of the period within 3 % (of its peak-to-peak) of its
    minimum (a flat bottom: the reed shut) and of its maximum, and the steepest fall / rise (per
    period, in peak-to-peak units)."""
    pp = u.max() - u.min()
    d = np.diff(np.append(u, u[0])) * u.size / pp
    return {
        "near_min": _r(float(np.mean(u < u.min() + 0.03 * pp)), 3),
        "near_max": _r(float(np.mean(u > u.max() - 0.03 * pp)), 3),
        "steepest_fall": _r(float(-d.min()), 1),
        "steepest_rise": _r(float(d.max()), 1),
    }


def references(note: str, m: int) -> dict:
    """The real players' held stretches (mono, rate): Iowa mf / ff (the middle half), Philharmonia
    mf / ff (1.5 s notes, the middle)."""
    from tutti.core import reference as rf

    out = {}
    octave = next(k for k, v in rf.OBOE.octaves.items() if m in v)
    for dyn in ("mf", "ff"):
        seg = rf.notes(dyn, octave, rf.OBOE).get(m)
        if seg is not None:
            out[f"iowa_{dyn}"] = (seg, 44100.0)
    for dyn, pdyn in (("mf", "mezzo-forte"), ("ff", "fortissimo")):
        p = phil_whole(note, "15", pdyn)
        if p is not None:
            y, fs = p
            hop = int(0.01 * fs)
            e = np.sqrt(np.convolve(y * y, np.ones(hop) / hop, "same"))
            on = np.flatnonzero(e > e.max() * 10 ** (-15 / 20))
            q = (on[-1] - on[0]) // 4
            out[f"phil_{dyn}"] = (y[on[0] + q : on[-1] - q], fs)
    return out


def emitter(a) -> None:
    """Step 1 (the check): the model's own flow through ``body`` against its radiated sound. Step 2:
    each real player's harmonics divided by H: the reed's flow our body needs to sound like them;
    its band shares beside the model's flow, one period of it and of the staple's pressure Z U, the
    flow's shape (a flat bottom: the reed shut)."""
    from oboe_darkness import held_ctl

    OUT.mkdir(parents=True, exist_ok=True)
    geo = od.main_oboe()
    res = {}
    for note in a.notes:
        m = ob.midi_of(note)
        f_note = air.hz(m)
        n_h = int(16_000 // f_note)
        at = body(geo, m)
        ctl = held_ctl(geo, m, 1.8)
        out = od.simulate(geo, ctl)
        i0, i1 = int(0.6 * FS), int(1.6 * FS)
        uf, f0s = coherent(out["flow"][i0:i1], FS, f_note, n_h)
        pr, _ = coherent(out["radiated"][i0:i1], FS, f_note, n_h)
        f0 = float(np.median(f0s))
        fk = f0 * np.arange(1, n_h + 1)
        h, z = at(fk)
        # step 1: |P| / |U| per harmonic (frame-averaged power) against |H|
        u_pow = np.mean(np.abs(uf) ** 2, axis=0)
        p_pow = np.mean(np.abs(pr) ** 2, axis=0)
        err_db = 10 * np.log10(p_pow / u_pow) - 20 * np.log10(np.abs(h))
        check = {
            f"{lo}-{hi}": _r(float(np.median(err_db[(fk >= lo) & (fk < hi)])))
            for lo, hi in zip(EM_EDGES[:-1], EM_EDGES[1:], strict=True)
            if ((fk >= lo) & (fk < hi)).any()
        }
        mouth = float(np.median(ctl.mouth_pa[i0:i1]))
        u_model = align(uf)
        row = {"f0_hz": _r(f0, 2), "mouth_pa": _r(mouth, 0), "check_td_minus_fd_db": check}
        mean_flow = float(np.mean(out["flow"][i0:i1]))
        rad_rms = float(np.sqrt(np.mean(out["radiated"][i0:i1] ** 2)))
        whos = {"model": (u_model, u_pow, mean_flow)}
        for who, (x, fs) in references(note, m).items():
            rows, f0r = coherent(x, fs, f_note, n_h)
            fr = float(np.median(f0r)) * np.arange(1, n_h + 1)
            hr, _ = at(fr)
            ur = rows / hr[None, :]
            # the level: the radiated rms x Iowa's step under ff (provisional: the model's mf
            # measures as the players' ff, docs/fable/OBOE_DARKNESS_FINDINGS.md; Iowa's median
            # mf - ff 2.9 dB), so the flow's scale is the model's, the colour the player's
            step = 2.9 if who.endswith("mf") else 0.0
            scale = rad_rms * 10 ** (-step / 20) / float(np.sqrt(np.mean(x**2)))
            ur = ur * scale
            whos[who] = (align(ur), np.mean(np.abs(ur) ** 2, axis=0), None)
        for who, (u_al, u_p, mflow) in whos.items():
            u_ac = period(u_al)
            p_st = period(u_al * z)
            # the mean flow: the model's own; for a player, the value that puts the flow's minimum
            # at 0 (the reed just shut) -- an assumption the shape below tests
            dc = mflow if mflow is not None else -u_ac.min()
            r = {
                "bands_db": band_db(fk, u_p),
                "h1_ml_s": _r(abs(u_al[0]) * 1e6, 2),
                "shape": shape_stats(u_ac),
                "staple_swing_pa": [_r(float(p_st.min()), 0), _r(float(p_st.max()), 0)],
                "min_flow_ml_s_at_model_dc": _r((u_ac.min() + mean_flow) * 1e6, 1)
                if mflow is None
                else _r((u_ac.min() + dc) * 1e6, 1),
                "period_flow_ml_s": _r((u_ac[::8] + dc) * 1e6, 2),
                "period_staple_pa": _r(p_st[::8], 0),
            }
            row[who] = r
        res[note] = row
        print(
            f"== {note}  f0 {f0:.1f} Hz, the breath {mouth:.0f} Pa, the model's mean flow "
            f"{mean_flow * 1e6:.1f} ml/s\n  check (time domain - H, dB per band): {check}"
        )
        keys = list(row["model"]["bands_db"])
        print(
            "  flow, band shares (dB)  "
            + " ".join(f"{k:>10s}" for k in keys)
            + "   near_min near_max fall  rise   staple swing (Pa)   min flow @model dc"
        )
        for who in whos:
            r = row[who]
            print(
                f"  {who:22s}  "
                + " ".join(f"{r['bands_db'][k]:10.1f}" for k in keys)
                + f"   {r['shape']['near_min']:7.3f} {r['shape']['near_max']:7.3f} "
                f"{r['shape']['steepest_fall']:5.1f} {r['shape']['steepest_rise']:5.1f}   "
                f"{r['staple_swing_pa']}   {r['min_flow_ml_s_at_model_dc']}"
            )
    (OUT / "emitter.json").write_text(json.dumps(res, indent=1), "utf-8")


# --- a parametric emitter: a pulse with a rise, a fall and a soft closing edge ------------------

PULSE_N = 4096
FIT_TOP_HZ = 9000.0
FIT_FLOOR_DB = 70.0  # harmonics more than this under the strongest are left out of the fit


def pulse_phasors(tp: float, tn: float, ta_s: float, f0: float, n_h: int) -> np.ndarray:
    """A flow pulse (period 1): a raised-cosine rise over ``tp``, a quarter-cosine fall over ``tn``
    (it meets zero with a corner: an abrupt closure), shut for the rest; the closing corner then
    softened by a first-order low-pass of time constant ``ta_s`` (the glottal pulse's "return
    phase", Fant, Liljencrants & Lin 1985). Its harmonic phasors, peak 1 before the softening."""
    t = np.arange(PULSE_N) / PULSE_N
    u = np.zeros(PULSE_N)
    r = t < tp
    u[r] = 0.5 * (1 - np.cos(math.pi * t[r] / tp))
    f = (t >= tp) & (t < tp + tn)
    u[f] = np.cos(0.5 * math.pi * (t[f] - tp) / tn)
    spec = np.fft.rfft(u)[1 : n_h + 1] * 2 / PULSE_N
    k = np.arange(1, n_h + 1)
    return spec / (1 + 2j * math.pi * k * f0 * ta_s)


def fit_pulse(u_pow: np.ndarray, f0: float) -> dict:
    """The pulse whose harmonic levels best match ``u_pow`` (dB, harmonics to FIT_TOP_HZ within
    FIT_FLOOR_DB of the strongest; the level free)."""
    from scipy.optimize import least_squares

    n_h = u_pow.size
    fk = f0 * np.arange(1, n_h + 1)
    target = 10 * np.log10(u_pow + 1e-300)
    use = (fk <= FIT_TOP_HZ) & (target > target.max() - FIT_FLOOR_DB)

    def res(v):
        tp, tn, ta = v[0], v[1], v[2] * 1e-3
        if tp + tn > 0.98:
            return np.full(use.sum(), 1e3)
        m = 20 * np.log10(np.abs(pulse_phasors(tp, tn, ta, f0, n_h)) + 1e-300)
        d = (m - target)[use]
        return d - d.mean()

    best = None
    for tp in (0.2, 0.4, 0.6):
        for tn in (0.05, 0.15, 0.3):
            for ta in (0.02, 0.1, 0.3):
                if tp + tn > 0.95:
                    continue
                s = least_squares(res, [tp, tn, ta], bounds=([0.05, 0.01, 0.0], [0.93, 0.9, 1.5]))
                if best is None or s.cost < best.cost:
                    best = s
    tp, tn, ta = best.x
    rms = float(np.sqrt(np.mean(res(best.x) ** 2)))
    return {
        "tp": _r(tp, 3),
        "tn": _r(tn, 3),
        "ta_ms": _r(ta, 3),
        "fall_ms": _r(tn / f0 * 1e3, 3),
        "rms_db": _r(rms, 2),
        "n_fit": int(use.sum()),
    }


def synth(ph: np.ndarray, f0: float, seconds: float = 1.6) -> np.ndarray:
    """A frozen periodic tone from harmonic phasors at FS (the player's motion left out, so every
    file differs only in its emitter or its body)."""
    t = np.arange(int(seconds * FS)) / FS
    x = np.zeros(t.size)
    for k, p in enumerate(ph, start=1):
        if k * f0 < 20_000:
            x += np.real(p * np.exp(2j * math.pi * k * f0 * t))
    return x


def lanczos(ph: np.ndarray) -> np.ndarray:
    """Lanczos' sigma factors (a period drawn from a truncated series without Gibbs' ringing)."""
    n = ph.size + 1
    k = np.arange(1, n)
    return ph * np.sinc(k / n)


def pulses(a) -> None:
    """The pulse fitted to each source's flow (the model's own; the players' through ``body``), and
    listening files: each emitter alone (radiated into free air: its flow's derivative) and the
    fitted pulses through the main oboe's body, frozen, -20 LUFS."""
    from clarinet_depth import write_wav
    from oboe_darkness import held_ctl

    geo = od.main_oboe()
    lst = OUT / "listen"
    res = {}
    for note in a.notes:
        m = ob.midi_of(note)
        tag = note.replace("#", "s")
        f_note = air.hz(m)
        n_h = int(16_000 // f_note)
        at = body(geo, m)
        ctl = held_ctl(geo, m, 1.8)
        out = od.simulate(geo, ctl)
        i0, i1 = int(0.6 * FS), int(1.6 * FS)
        uf, f0s = coherent(out["flow"][i0:i1], FS, f_note, n_h)
        f0 = float(np.median(f0s))
        fk = f0 * np.arange(1, n_h + 1)
        h, z = at(fk)
        rad_rms = float(np.sqrt(np.mean(out["radiated"][i0:i1] ** 2)))
        srcs = {"model": (align(uf), np.mean(np.abs(uf) ** 2, axis=0))}
        for who, (x, fs) in references(note, m).items():
            rows, f0r = coherent(x, fs, f_note, n_h)
            hr, _ = at(float(np.median(f0r)) * np.arange(1, n_h + 1))
            ur = rows / hr[None, :]
            srcs[who] = (align(ur), np.mean(np.abs(ur) ** 2, axis=0))
        row = {}
        fits = {}
        for who, (u_al, u_p) in srcs.items():
            fits[who] = fit_pulse(u_p, f0)
            row[who] = {
                "pulse": fits[who],
                "period_flow_norm": _r(_norm(period(lanczos(u_al)))[::8], 3),
            }
        res[note] = row
        print(
            f"== {note}  pulse fits (tp, tn: shares of the period; the fall, ms; the edge's "
            f"time constant ta, ms; rms misfit dB over {fits['model']['n_fit']} harmonics)"
        )
        for who, fpar in fits.items():
            print(
                f"  {who:10s} tp {fpar['tp']:.3f} tn {fpar['tn']:.3f} (fall {fpar['fall_ms']:.3f} "
                f"ms) ta {fpar['ta_ms']:.3f} ms   misfit {fpar['rms_db']:.2f} dB"
            )
        # listening: the emitters alone (j k U: a monopole in free air), frozen
        for i, who in enumerate(("model", "iowa_mf", "phil_mf")):
            if who in srcs:
                ph = srcs[who][0] * 1j * np.arange(1, n_h + 1)
                write_wav(lst / f"{tag}_{i + 1}_emitter_alone_{who}.wav", synth(ph, f0))
        # through the body: the fitted pulses, and the model's pulse with the player's edge
        mp = fits["model"]
        for name, (tp, tn, ta) in {
            "4_body_model_pulse": (mp["tp"], mp["tn"], mp["ta_ms"]),
            "5_body_model_pulse_iowa_edge": (mp["tp"], mp["tn"], fits["iowa_mf"]["ta_ms"]),
            "6_body_model_pulse_iowa_fall": (
                mp["tp"],
                fits["iowa_mf"]["tn"],
                fits["iowa_mf"]["ta_ms"],
            ),
            "7_body_iowa_mf_pulse": (
                fits["iowa_mf"]["tp"],
                fits["iowa_mf"]["tn"],
                fits["iowa_mf"]["ta_ms"],
            ),
        }.items():
            ph = pulse_phasors(tp, tn, ta * 1e-3, f0, n_h) * h
            x = synth(ph, f0)
            write_wav(lst / f"{tag}_{name}.wav", x * rad_rms / np.sqrt(np.mean(x**2)))
            row.setdefault("renders", {})[name] = {
                "top_db": _r(_top(np.abs(ph) ** 2, fk)),
                "mid_db": _r(_mid(np.abs(ph) ** 2, fk)),
            }
        write_wav(lst / f"{tag}_8_model_today_mf.wav", out["radiated"][i0:i1])
        from oboe_blade import write_references

        write_references(lst, [note], dyns=("mf",))
        for name, r in row["renders"].items():
            print(f"  render {name:32s} top {r['top_db']:6.1f}  1.5-4 kHz {r['mid_db']:6.1f}")
        _plot(note, f0, srcs, OUT / f"emitter_{tag}.png")
    (OUT / "pulses.json").write_text(json.dumps(res, indent=1), "utf-8")


def _norm(u: np.ndarray) -> np.ndarray:
    return (u - u.min()) / (u.max() - u.min())


def _top(p: np.ndarray, fk: np.ndarray) -> float:
    return 10 * np.log10(p[fk >= 4000].sum() / p.sum())


def _mid(p: np.ndarray, fk: np.ndarray) -> float:
    return 10 * np.log10(p[(fk >= 1500) & (fk < 4000)].sum() / p.sum())


COLORS = {"model": "#257de0", "iowa_mf": "#f47230", "iowa_ff": "#00b894", "phil_mf": "#f2a600"}
LABELS = {
    "model": "model (today, mf)",
    "iowa_mf": "Iowa mf",
    "iowa_ff": "Iowa ff",
    "phil_mf": "Philharmonia mf",
}


def _plot(note: str, f0: float, srcs: dict, path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.2))
    tms = np.arange(512) / 512 / f0 * 1e3
    for who in COLORS:
        if who not in srcs:
            continue
        u_al, u_p = srcs[who]
        u = _norm(period(lanczos(u_al)))
        d = np.diff(np.append(u, u[0]))
        u = np.roll(u, 380 - int(np.argmin(d)))  # the steepest fall at the same place
        ax1.plot(tms, u, color=COLORS[who], lw=2, label=LABELS[who])
        fk = f0 * np.arange(1, u_p.size + 1)
        db = 10 * np.log10(u_p / u_p.sum())
        ax2.plot(fk / 1e3, db, color=COLORS[who], lw=2, marker="o", ms=3, label=LABELS[who])
        ax2.annotate(
            LABELS[who],
            (fk[min(25, fk.size - 1)] / 1e3, db[min(25, fk.size - 1)]),
            fontsize=8,
            color="#333333",
            xytext=(4, 4),
            textcoords="offset points",
        )
    ax1.set_title(f"{note}: one period of the reed's flow (normalized)", fontsize=10)
    ax1.set_xlabel("ms")
    ax2.set_title(f"{note}: the flow's harmonics (dB re their total)", fontsize=10)
    ax2.set_xlabel("kHz")
    ax2.set_xlim(0, 10)
    ax2.set_ylim(-90, 0)
    for ax in (ax1, ax2):
        ax.grid(color="#e6e6e6", lw=0.8)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    ax1.legend(frameon=False, fontsize=8, loc="upper left")
    fig.text(
        0.01,
        0.01,
        "players' flows: their recordings divided by the main oboe's body "
        "(oboe_radiation.tube_solution); frozen coherent averages over 64 ms frames",
        fontsize=7,
        color="#666666",
    )
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(path, dpi=130)
    plt.close(fig)


def early_listen(a) -> None:
    """The whole note (attack and 1.8 s): today's, the settled state moved over 0.2-0.45 s (the
    files the user heard in oboe_darkness/listen/settled/), and moved with the tongue (0-50 ms
    after it lets go); Iowa and Philharmonia beside them."""
    from clarinet_depth import write_wav
    from oboe_blade import write_references
    from oboe_darkness import SETTLED

    geo = od.main_oboe()
    lst = OUT / "listen_early"
    for note in a.notes:
        m = ob.midi_of(note)
        tag = note.replace("#", "s")
        x = SETTLED[note][-1]
        for name, (st, t0, t1) in {
            "a_today": ((1, 1, 1, 1), 0.2, 0.45),
            "b_settled_late": (x, 0.20, 0.45),
            "c_settled_with_tongue": (x, 0.075, 0.125),
        }.items():
            out, _ = settled_run(geo, m, st, t0=t0, t1=t1)
            write_wav(lst / f"{tag}_{name}.wav", out["radiated"][int(0.05 * FS) : int(1.9 * FS)])
        write_references(lst, [note], dyns=("mf",))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("onsets")
    p.add_argument("--notes", nargs="+", default=list(NOTES))
    p = sub.add_parser("early")
    p.add_argument("--notes", nargs="+", default=list(NOTES))
    p.add_argument("--starts", nargs="+", type=float, default=list(EARLY_STARTS_S))
    p.add_argument("--durs", nargs="+", type=float, default=list(EARLY_DURS_S))
    p.add_argument("--out", default="early.json")
    p = sub.add_parser("emitter")
    p.add_argument("--notes", nargs="+", default=list(EMIT_NOTES))
    p = sub.add_parser("pulses")
    p.add_argument("--notes", nargs="+", default=list(EMIT_NOTES))
    p = sub.add_parser("early-listen")
    p.add_argument("--notes", nargs="+", default=list(NOTES))
    a = ap.parse_args()
    {
        "onsets": onsets,
        "early": early,
        "emitter": emitter,
        "pulses": pulses,
        "early-listen": early_listen,
    }[a.cmd](a)


if __name__ == "__main__":
    main()
