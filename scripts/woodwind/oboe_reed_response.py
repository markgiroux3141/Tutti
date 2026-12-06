"""The physical reed aimed at the real reed's measured response.

Plan: docs/woodwind/OBOE_REED_RESPONSE_PLAN.md. The behavioural reed (oboe_behaviour.py, B0-B3)
was falsified by ear: a prescribed opening sounds synthesized, so the reed must be physical. What
it left is a measurement (``oboe_behaviour.py response``): per harmonic, the opening the real reed
makes per unit drop, from the inversion of Iowa through our body (86 cells). Below ~1.7 kHz it is
flat (|S/dp| -25 to -28 dB re 1 mm^2/kPa, IQR 3-5 dB), lagging ~15-35 deg, on every note and
dynamic. Today's reed has the same compliance within ~4 dB but no lag and a resonance's phase turn
at 1.3-2.2 kHz, and it works far more open (mean 0.23-0.72 of S0 against the real 0.06-0.22).

R1 (``r1``): today's reed moved toward that with the knobs it already has, per note, from the
first sample: the beating pressure p_M x (S0 shrinks with it, the compliance kept: the operating
point), the resonance x (a stiffer reed: flat further up) and the damping as a Q. Held notes at mf
on the Python reference (hooks off), scored on the B0 spec (``oboe_behaviour.score_note``) and
read for the register.

Probes only: nothing in the engine, the instrument or its config changes.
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
sys.path.insert(0, str(ROOT))

import oboe_behaviour as ob_b  # noqa: E402

OUT = ROOT / "reports" / "woodwind" / "oboe" / "reed_response"
NL = chr(10)
R1_NOTES = ("A#3", "C4", "E4", "G4", "A4", "C5", "E5", "A5", "C6")
R1_PM = (
    1.0,
    0.6,
)  # p_M x: 0.6 puts the closing near the real reed's local ~7-8 kPa (response.json)
R1_FR = (
    1.0,
    1.5,
    2.0,
)  # resonance x (design: swept; flat to 1.7 kHz asks for a resonance above it)
R1_Q = (None, 1.0, 0.5)  # None: today's damping (1/s); else damping = 2 pi f_r / Q (design: swept)


def variant_ctl(ctl, pm: float, fr: float, q: float | None):
    """Today's held-note controls with the reed's cell moved (copies)."""
    from dataclasses import replace

    f_r = np.asarray(ctl.reed_hz, float) * fr
    damp = np.asarray(ctl.damping_s, float) if q is None else 2 * math.pi * f_r / q
    return replace(ctl, p_m_pa=np.asarray(ctl.p_m_pa, float) * pm, reed_hz=f_r, damping_s=damp)


def _r1_job(args) -> dict:
    note, pm, fr, q = args
    import os

    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    import oboe_reed_edge as ore

    from tutti.woodwind import oboe as ob
    from tutti.woodwind import oboe_design as od

    m = ob.midi_of(note)
    base = ore.held(od.main_oboe(), m, 1, ob_b.VELS["mf"], ob_b.HELD_S)
    ctl = variant_ctl(base, pm, fr, q)
    return {"note": note, "pm": pm, "fr": fr, "q": q} | measure_run(note, ctl, {})


def measure_run(note: str, ctl, hooks: dict, dyn: str = "mf") -> dict:
    """A held note on ``ctl`` with ``hooks``: the B0 measures and score, the level, the
    operating point and the apparent response (the opening the air sees per drop)."""
    import oboe_god as god

    from tutti.woodwind import oboe as ob

    m = ob.midi_of(note)
    out, _c = ob_b.held_run(note, ob_b.VELS[dyn], hooks=hooks, ctl=ctl)
    meas = ob_b.measure_model(out["radiated"], m)
    row = {"meas": meas}
    i0, i1 = int(0.86 * ob_b.FS_SIM), int(1.94 * ob_b.FS_SIM)
    row["level_db"] = ob_b._r(
        20 * math.log10(float(np.sqrt(np.mean(out["radiated"][i0:i1] ** 2))) + 1e-30), 2
    )
    if meas.get("speaks"):
        row["score"] = ob_b.score_note(meas, note, dyn)
        ph = ob_b.clock_phase_q(out["mouthpiece"], ob_b.hz(m))
        s = god.fold_clock(np.asarray(out["reed"], float), ph) * 1e6
        p = god.fold_clock(out["mouthpiece"], ph) / 1e3
        s0 = float(np.median(ctl.p_m_pa[i0:i1] / ctl.k_s_pa_m2[i0:i1])) * 1e6
        mouth = float(np.median(ctl.mouth_pa[i0:i1])) / 1e3
        resp = ob_b.apparent_response(s, mouth - p, ob_b.hz(m))
        row["operating"] = {
            "mean_s0": ob_b._r(float(s.mean() / s0), 3),
            "shut": ob_b._r(float(np.mean(s < ob_b.SHUT * s0)), 3),
            "mean_mm2": ob_b._r(float(s.mean()), 3),
        }
        row["response"] = {
            "f": resp["f"].tolist(),
            "H_db": np.round(20 * np.log10(np.abs(resp["H"])), 1).tolist(),
            "H_deg": np.round(np.degrees(np.angle(resp["H"])), 0).tolist(),
            "S_rel_db": np.round(resp["S_rel_db"], 1).tolist(),
        }
    return row


def label(r: dict) -> str:
    q = "today" if r["q"] is None else f"{r['q']:g}"
    return f"pm{r['pm']:g} fr{r['fr']:g} Q{q}"


def r1(a) -> None:
    from multiprocessing import get_context

    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [(n, pm, fr, q) for n in a.notes for pm in R1_PM for fr in R1_FR for q in R1_Q]
    with get_context("spawn").Pool(a.workers) as pool:
        rows = list(pool.imap_unordered(_r1_job, jobs))
    order = {n: i for i, n in enumerate(a.notes)}
    rows.sort(key=lambda r: (label(r), order[r["note"]]))
    (OUT / "r1.json").write_text(json.dumps(rows, indent=1), encoding="utf-8", newline=NL)
    summarize(rows, a.notes)


def summarize(rows: list[dict], notes, lab_of=None, is_today=None) -> None:
    """Per variant: the notes in their register and in tune, the B0 checks passed, the top and
    the 1-2 kHz share vs Iowa, the level vs today, the opening's 1.3-1.7 kHz harmonics re h1."""
    spec = ob_b.load_spec()["notes"]
    lab_of = lab_of or label
    is_today = is_today or (lambda r: r["pm"] == 1.0 and r["fr"] == 1.0 and r["q"] is None)
    today = {r["note"]: r for r in rows if is_today(r)}
    by = {}
    for r in rows:
        by.setdefault(lab_of(r), []).append(r)
    wid = max(18, *(len(k) for k in by))
    print(f"{'variant':{wid}s} plays  B0 pass  top-Iowa  1-2k-Iowa  h1-Iowa  level-today  "
          "S@1.3-1.7k  lag<1k  lag1-1.7k  mean/S0")  # fmt: skip
    for lab, rs in by.items():
        plays, ps, of, dtop, d12, dh1, dlev, sf = 0, 0, 0, [], [], [], [], []
        lag_lo, lag_hi, ms0 = [], [], []
        for r in rs:
            mm = r["meas"]
            iw = spec[r["note"]]["iowa"]["mf"]
            if not mm.get("speaks"):
                continue
            ok = abs(mm["cents"]) <= ob_b.IN_TUNE_C and set(mm["words"]) <= {"note"}
            plays += ok
            ps += r["score"]["pass"]
            of += r["score"]["of"]
            if ok:
                dtop.append(mm["top_db"] - iw["top_db"])
                d12.append(mm["bands"]["1-2k"] - iw["bands"]["1-2k"])
                dh1.append(mm["h1_db"] - iw["h1_db"])
                if r["note"] in today:
                    dlev.append(r["level_db"] - today[r["note"]]["level_db"])
                f = np.asarray(r["response"]["f"])
                w = (f >= 1300) & (f < 1700)
                if w.any():
                    sf.append(float(np.max(np.asarray(r["response"]["S_rel_db"])[w])))
                lag = 180 - np.mod(np.asarray(r["response"]["H_deg"]), 360)
                lo_, hi_ = (f >= 200) & (f < 1000), (f >= 1000) & (f < 1700)
                if lo_.any():
                    lag_lo.append(float(np.median(lag[lo_])))
                if hi_.any():
                    lag_hi.append(float(np.median(lag[hi_])))
                ms0.append(r["operating"]["mean_s0"])

        def med(x):
            return f"{np.median(x):+6.1f}" if x else "   -  "

        ms0_ = np.median(ms0) if ms0 else float("nan")
        print(f"{lab:{wid}s} {plays:2d}/{len(rs):<2d}  {ps:3d}/{of:<3d}  {med(dtop)}    "
              f"{med(d12)}    {med(dh1)}   {med(dlev)}      {med(sf)}   {med(lag_lo)}   "
              f"{med(lag_hi)}   {ms0_:.2f}")  # fmt: skip
    print(
        "(real reed, mf: the opening's 1.3-1.7 kHz harmonics re h1 +5.8 dB; today -6.2; "
        "lag 15-35 deg; mean 0.06-0.22 S0)"
    )
    print("per note (top-Iowa / cents / words) for the variants that play most:")
    best = sorted(by, key=lambda k: -sum(
        1 for r in by[k] if r["meas"].get("speaks") and abs(r["meas"]["cents"]) <= ob_b.IN_TUNE_C
        and set(r["meas"]["words"]) <= {"note"}))[:6]  # fmt: skip
    for lab in best:
        cells = []
        for n in notes:
            r = next((x for x in by[lab] if x["note"] == n), None)
            if r is None:
                continue
            mm = r["meas"]
            if not mm.get("speaks"):
                cells.append(f"{n} sil")
                continue
            iw = spec[n]["iowa"]["mf"]
            cells.append(f"{n} {mm['top_db'] - iw['top_db']:+.0f}/{mm['cents']:+.0f}/"
                         f"{','.join(mm['words'])}")  # fmt: skip
        print(f"  {lab}: " + "  ".join(cells))


# --- R2: the lag (the hook ``ve`` in oboe_reed_edge.py) ------------------------------------------

# The relaxation times' grid (s): log-spaced over the band's periods, 0.6-5 ms at 200-1700 Hz
# divided by 2 pi -> 0.1-0.8 ms, widened an octave each side (design: chosen).
VE_TAUS = tuple(float(x) for x in np.geomspace(0.05e-3, 3.2e-3, 7))
FIT_BAND_HZ = (200.0, 1700.0)  # R0: flat and lagging up to ~1.7 kHz; incoherent above
# Sources for the loss (the lag's size itself is fitted to R0): the lips' tissue, by proxy
# vocal-fold tissue tan delta ~0.38 (~21 deg) at 36-200 Hz
# (web: https://pmc.ncbi.nlm.nih.gov/articles/PMC3463281);
# the wet cane's own loss is small, a water / sugar relaxation (Obataya & Norimoto 1999, J. Mater.
# Sci., web: https://link.springer.com/doi/10.1007/BF01177909): provisional: soft-tissue proxy.


def cells(notes, vel: float = 2 / 3) -> dict:
    """Today's embouchure cell per note at ``vel``: f_r (Hz), damping (1/s), p_M (Pa), k_s."""
    from tutti.woodwind import oboe as ob
    from tutti.woodwind import oboe_design as od

    geo = od.main_oboe()
    out = {}
    for n in notes:
        m = ob.midi_of(n)
        out[n] = {"f_r": geo.embouchure_at(m, vel), "g": geo.damping_at(m, vel),
                  "p_m": geo.lip_pressure_at(m, vel), "k_s": geo.stiffness_at(m)}  # fmt: skip
    return out


def lin_h(f, cell: dict, k0: float = 1.0, a=(), tau=(), fr_x: float = 1.0, dm_x: float = 1.0):
    """The reed's linear opening per drop (mm^2/kPa, complex; the closing sign as measured:
    phase 180 = shuts in phase): S'' + g S' + w_r^2 K(w) (S - S0) = -(w_r^2 / k_s) dp, with
    K = k0 + sum a_j i w tau_j / (1 + i w tau_j); the resonance x fr_x is the mass's (the drive
    and the static law are the cell's: ``fr`` in oboe_reed_edge moves w_r^2 in both)."""
    w = 2 * np.pi * np.asarray(f, float)
    wr2 = (2 * np.pi * cell["f_r"] * fr_x) ** 2
    kk = k0 + sum(aj * 1j * w * tj / (1 + 1j * w * tj) for aj, tj in zip(a, tau, strict=True))
    den = kk - w**2 / wr2 + 1j * w * cell["g"] * dm_x / wr2
    return -(1e9 / cell["k_s"]) / den


def targets() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """R0's bands (real, all 86 cells) at their centres: f (Hz), |H| (dB), phase (deg)."""
    rr = json.loads((ob_b.OUT / "response.json").read_text("utf-8"))["real_all"]
    rr = [b for b in rr if b["band_hz"][1] <= FIT_BAND_HZ[1] + 1]
    f = np.array([math.sqrt(b["band_hz"][0] * b["band_hz"][1]) for b in rr])
    return f, np.array([b["H_db"] for b in rr]), np.array([b["phase_deg"] for b in rr])


def interp_target(f: np.ndarray):
    tf, th, tp = targets()
    lf = np.log(f)
    return np.interp(lf, np.log(tf), th), np.interp(lf, np.log(tf), tp)


def harmonics(note: str) -> np.ndarray:
    from tutti.woodwind import oboe as ob

    f0 = ob_b.hz(ob.midi_of(note))
    k = np.arange(1, 30)
    f = k * f0
    return f[(f >= FIT_BAND_HZ[0]) & (f < FIT_BAND_HZ[1])]


def dbs(x) -> str:
    """A complex response as 'dB/deg'."""
    return f"{20 * np.log10(abs(x)):+.1f}/{np.degrees(np.angle(x)):.0f}"


def check_linear(notes) -> None:
    """Today's linear response against today's measured apparent one (r1.json, today's cell)."""
    cs = cells(notes)
    rows = json.loads((OUT / "r1.json").read_text("utf-8"))
    print("today: linear vs measured apparent, per harmonic in 200-1700 Hz (dB / deg)")
    for n in notes:
        r = next(x for x in rows if x["note"] == n and x["pm"] == 1 and x["fr"] == 1
                 and x["q"] is None)  # fmt: skip
        if "response" not in r:
            continue
        f = np.asarray(r["response"]["f"])
        w = (f >= FIT_BAND_HZ[0]) & (f < FIT_BAND_HZ[1])
        h = lin_h(f[w], cs[n])
        mh_ = np.asarray(r["response"]["H_db"])[w]
        md_ = np.asarray(r["response"]["H_deg"])[w]
        cells_ = [
            f"{fk:.0f}:{dbs(hk)} ({mh:+.1f}/{md:.0f})"
            for fk, hk, mh, md in zip(f[w], h, mh_, md_, strict=True)
        ]
        print(f"  {n} f_r {cs[n]['f_r']:.0f} g {cs[n]['g']:.0f}: " + "  ".join(cells_))


def fit_ve(notes, fr_x: float | None = None, dm_x: float | None = None, n_tau=VE_TAUS,
           w_phase_deg: float = 8.0, mag: str = "abs",
           k0: float | None = None) -> dict:  # fmt: skip
    """One reed (k0, a_j on the tau grid, the resonance and damping x) for every note's cell,
    fitted to R0's bands on each note's harmonics in 200-1700 Hz. Residuals: dB, and the phase
    per ``w_phase_deg``. ``mag`` 'abs': the measured |H| (mm^2/kPa); 'rel': R0's |H| re today's
    apparent per band (the absolute level then follows today's)."""
    from scipy.optimize import least_squares

    cs = cells(notes)
    tau = tuple(n_tau)
    rel = None
    if mag == "rel":
        rr = json.loads((ob_b.OUT / "response.json").read_text("utf-8"))
        tf, _th, _tp = targets()
        rd = [b["H_db"] for b in rr["real_all"] if b["band_hz"][1] <= FIT_BAND_HZ[1] + 1]
        td = [b["H_db"] for b in rr["today_mf"] if b["band_hz"][1] <= FIT_BAND_HZ[1] + 1]
        rel = (tf, np.array(rd) - np.array(td))
    free_fr, free_dm, free_k0 = fr_x is None, dm_x is None, k0 is None
    k0_fixed = k0

    def unpack(x):
        i = 0
        k0 = x[i] if free_k0 else k0_fixed
        i += free_k0
        a = x[i : i + len(tau)]
        i += len(tau)
        fx = x[i] if free_fr else fr_x
        i += free_fr
        dx = x[i] if free_dm else dm_x
        return k0, a, fx, dx

    def resid(x):
        k0, a, fx, dx = unpack(x)
        out = []
        for n in notes:
            f = harmonics(n)
            if f.size == 0:
                continue
            th, tp = interp_target(f)
            h = lin_h(f, cs[n], k0, a, tau, fx, dx)
            if rel is not None:
                h0 = lin_h(f, cs[n])
                th = 20 * np.log10(np.abs(h0)) + np.interp(np.log(f), np.log(rel[0]), rel[1])
            out += list(20 * np.log10(np.abs(h)) - th)
            dph = np.degrees(np.angle(h * np.exp(-1j * np.radians(tp))))
            out += list(dph / w_phase_deg)
        return np.array(out)

    x0 = (
        [1.0] * free_k0 + [0.2] * len(tau) + ([1.5] if free_fr else []) + ([1.0] if free_dm else [])
    )
    lo = (
        [0.05] * free_k0
        + [0.0] * len(tau)
        + ([0.7] if free_fr else [])
        + ([0.1] if free_dm else [])
    )
    hi = (
        [3.0] * free_k0
        + [10.0] * len(tau)
        + ([4.0] if free_fr else [])
        + ([10.0] if free_dm else [])
    )
    sol = least_squares(resid, x0, bounds=(lo, hi))
    k0, a, fx, dx = unpack(sol.x)
    return {"k0": float(k0), "a": [float(v) for v in a], "tau": list(tau), "fr_x": float(fx),
            "dm_x": float(dx), "rms": float(np.sqrt(np.mean(sol.fun**2))), "mag": mag}  # fmt: skip


def ve_spec(fit: dict, keep: float = 0.02) -> str:
    """The hook's variant string (branches under ``keep`` x the largest dropped)."""
    big = max(fit["a"]) if fit["a"] else 0
    parts = [f"{fit['k0']:.3f}"]
    for aj, tj in zip(fit["a"], fit["tau"], strict=True):
        if aj > keep * big:
            parts += [f"{aj:.3f}", f"{tj * 1e3:.4g}"]
    s = "ve:" + ",".join(parts)
    if abs(fit["fr_x"] - 1) > 1e-3:
        s += f"+fr:{fit['fr_x']:.3f}"
    if abs(fit["dm_x"] - 1) > 1e-3:
        s += f"+dm:{fit['dm_x']:.3f}"
    return s


def show_fit(fit: dict, notes) -> None:
    cs = cells(notes)
    tf, th, tp = targets()
    print(f"  {ve_spec(fit)}   rms {fit['rms']:.2f}")
    k_band = fit["k0"] + sum(fit["a"])
    print(
        f"  DC stiffness k0 {fit['k0']:.2f} (closes at {fit['k0']:.2f} p_M), band limit "
        f"{k_band:.2f}; resonance x {fit['fr_x']:.2f}, damping x {fit['dm_x']:.2f}"
    )
    print("  band:   " + "  ".join(f"{f:6.0f}" for f in tf))
    print("  R0:     " + "  ".join(f"{h:+.1f}/{p:.0f}" for h, p in zip(th, tp, strict=True)))
    for n in notes:
        h = lin_h(tf, cs[n], fit["k0"], fit["a"], fit["tau"], fit["fr_x"], fit["dm_x"])
        h0 = lin_h(tf, cs[n])
        print(f"  {n:4s} ve " + "  ".join(dbs(x) for x in h)
              + "   today " + "  ".join(dbs(x) for x in h0))  # fmt: skip


R2_K0 = (1.0, 0.8, 0.6, 0.45, 0.33)  # the DC stiffness ladder (closes at k0 x p_M; design: swept)


def design(a) -> None:
    check_linear(a.notes)
    res = {}
    runs = [
        ("free", {}),
        ("res_today", {"fr_x": 1.0, "dm_x": 1.0}),
        ("free_rel", {"mag": "rel"}),
        ("res_today_rel", {"fr_x": 1.0, "dm_x": 1.0, "mag": "rel"}),
    ]
    runs += [(f"k{k0:g}", {"fr_x": 1.0, "dm_x": 1.0, "mag": "rel", "k0": k0}) for k0 in R2_K0]
    for key, kw in runs:
        fit = fit_ve(a.notes, **kw)
        res[key] = fit | {"spec": ve_spec(fit)}
        print(f"== {key}")
        show_fit(fit, a.notes)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "r2_design.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline=NL)


# The over-lagged control: today's DC with ~34 deg at 300 Hz (a 2 at 0.8 ms; the band 3x stiffer):
# the lag apart from the operating point (design: chosen).
R2_CONTROL = "ve:1,2,0.8"
R2_PM = (1.0, 0.6)


def r2_variants() -> list[str]:
    d = json.loads((OUT / "r2_design.json").read_text("utf-8"))
    return ["today"] + [d[f"k{k0:g}"]["spec"] for k0 in R2_K0] + [R2_CONTROL]


def _r2_job(args) -> dict:
    note, spec, pm, dyn, seed = args
    import os

    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    import oboe_reed_edge as ore

    from tutti.woodwind import oboe as ob
    from tutti.woodwind import oboe_design as od

    hooks, fac = ore.parse_variant(spec)
    ctl = ore.held(od.main_oboe(), ob.midi_of(note), seed, ob_b.VELS[dyn], ob_b.HELD_S)
    pm_x = pm
    if isinstance(pm, str):  # "m<x>": p_M set so the static opening at the breath is x S0
        pm_x = pm_for_mean(ctl, float(pm[1:]), hooks.get("VE_K0", 1.0))
    ctl = variant_ctl(ctl, pm_x * fac.get("pm", 1.0), fac.get("fr", 1.0), None)
    if "dm" in fac:
        ctl.damping_s = ctl.damping_s * fac["dm"]
    head = {"note": note, "spec": spec, "pm": pm, "pm_x": pm_x, "dyn": dyn, "seed": seed}
    try:
        return head | measure_run(note, ctl, hooks, dyn)
    except Exception as e:  # noqa: BLE001 (a probe: report and go on)
        return head | {"meas": {"speaks": False}, "error": repr(e)}


def pm_for_mean(ctl, mean_s0: float, k0: float) -> float:
    """The p_M factor whose static law (DC stiffness k0 x k_s, compliance kept) leaves the slit
    at ``mean_s0`` x today's S0 under the note's held breath: S = S0' - p / (k0 k_s), so
    x = mean_s0 + p / (k0 p_M) (the DC closing then k0 x p_M')."""
    i0, i1 = int(0.9 * ob_b.FS_SIM), int(1.9 * ob_b.FS_SIM)
    br = float(np.median(ctl.mouth_pa[i0:i1]))
    p_m = float(np.median(ctl.p_m_pa[i0:i1]))
    return mean_s0 + br / (k0 * p_m)


def r2_label(r: dict) -> str:
    pm = r["pm"]
    return f"{r['spec']} " + (pm if isinstance(pm, str) else f"pm{pm:g}")


def r2(a) -> None:
    from multiprocessing import get_context

    specs = a.variants or r2_variants()
    pms = list(a.pm) + [f"m{x:g}" for x in a.mean]
    jobs = [(n, v, pm, a.dyn, s) for n in a.notes for v in specs for pm in pms for s in a.seeds]
    path = OUT / a.out
    old = json.loads(path.read_text("utf-8")) if path.exists() and a.append else []
    with get_context("spawn").Pool(a.workers) as pool:
        rows = list(pool.imap_unordered(_r2_job, jobs))
    keyed = {(r["note"], r["spec"], r["pm"], r["dyn"], r["seed"]): r for r in old + rows}
    rows = list(keyed.values())
    order = {n: i for i, n in enumerate(a.notes)}
    rows.sort(key=lambda r: (r2_label(r), order.get(r["note"], 99)))
    path.write_text(json.dumps(rows, indent=1), encoding="utf-8", newline=NL)
    summarize_r2(rows, a.notes)


def summarize_r2(rows: list[dict], notes) -> None:
    summarize(rows, notes, lab_of=r2_label,
              is_today=lambda r: r["spec"] == "today" and r["pm"] == 1.0)  # fmt: skip


def pernote(rows: list[dict], notes) -> None:
    """Per variant and note: pitch (c), the describer's words, h1 and the top vs Iowa mf (dB),
    the mean opening and shut share (x today's S0), the DC closing pressure (k0 x p_M', kPa);
    silent notes with their level and the closing against the held breath."""
    from tutti.woodwind import oboe as ob
    from tutti.woodwind import oboe_design as od

    spec = ob_b.load_spec()["notes"]
    geo = od.main_oboe()
    for lab in dict.fromkeys(r2_label(r) for r in rows):
        print("==", lab)
        for n in notes:
            r = next((x for x in rows if r2_label(x) == lab and x["note"] == n), None)
            if r is None:
                continue
            m = r["meas"]
            k0 = float(r["spec"].split(":")[1].split(",")[0]) if r["spec"].startswith("ve") else 1
            mi = ob.midi_of(n)
            p_close = k0 * r.get("pm_x", r["pm"]) * geo.lip_pressure_at(mi, 2 / 3) / 1e3
            if not m.get("speaks"):
                print(f"   {n} silent (level {r.get('level_db')} dB, closes {p_close:.1f} kPa)")
                continue
            iw = spec[n]["iowa"]["mf"]
            op = r["operating"]
            dh1 = m["h1_db"] - iw["h1_db"]
            print(f"   {n} {m['cents']:+.0f}c {','.join(m['words'])} h1 {dh1:+.0f}"
                  f" top {m['top_db'] - iw['top_db']:+.0f} mean {op['mean_s0']:.2f}"
                  f" shut {op['shut']:.2f} closes {p_close:.1f}")  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split(NL)[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("r1")
    p.add_argument("--notes", nargs="*", default=list(R1_NOTES))
    p.add_argument("--workers", type=int, default=14)
    p = sub.add_parser("summary")
    p.add_argument("--notes", nargs="*", default=list(R1_NOTES))
    p = sub.add_parser("design")
    p.add_argument("--notes", nargs="*", default=list(R1_NOTES))
    p = sub.add_parser("r2")
    p.add_argument("--notes", nargs="*", default=list(R1_NOTES))
    p.add_argument("--variants", nargs="*", default=None, help="hook specs (default: the ladder)")
    p.add_argument("--pm", nargs="*", type=float, default=list(R2_PM))
    p.add_argument("--mean", nargs="*", type=float, default=[],
                   help="p_M per note for a static opening of x S0 at the breath")  # fmt: skip
    p.add_argument("--dyn", default="mf")
    p.add_argument("--seeds", nargs="*", type=int, default=[1])
    p.add_argument("--workers", type=int, default=14)
    p.add_argument("--out", default="r2.json")
    p.add_argument("--append", action="store_true")
    p = sub.add_parser("summary2")
    p.add_argument("--notes", nargs="*", default=list(R1_NOTES))
    p.add_argument("--src", nargs="+", default=["r2.json"])
    p.add_argument("--pernote", action="store_true")
    a = ap.parse_args()
    if a.cmd == "r1":
        r1(a)
    elif a.cmd == "design":
        design(a)
    elif a.cmd == "r2":
        r2(a)
    elif a.cmd == "summary2":
        rows = [r for f in a.src for r in json.loads((OUT / f).read_text("utf-8"))]
        (pernote if a.pernote else summarize_r2)(rows, a.notes)
    else:
        summarize(json.loads((OUT / "r1.json").read_text("utf-8")), a.notes)


if __name__ == "__main__":
    main()
