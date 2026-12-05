"""The reed-deep spike, D0-D1: the resolved flow through the double reed's slit
(docs/woodwind/REED_MOUTH_DEEP_PLAN.md; the solver tutti/woodwind/depth/flow2d.py, its Rust port
crates/tutti-deep). Results to reports/woodwind/reed_deep/ (README.md there).

    uv run python scripts/woodwind/reed_deep_flow.py poiseuille        # D0: plane Poiseuille
    uv run python scripts/woodwind/reed_deep_flow.py slot              # D0: a sharp slot's Cd
    uv run python scripts/woodwind/reed_deep_flow.py map [--shapes ...] [--hs ...] [--dps ...]
    uv run python scripts/woodwind/reed_deep_flow.py closing --note A#3 --shape beam
    uv run python scripts/woodwind/reed_deep_flow.py analyse           # D0 Almeida, D1 tables

Every case runs in its own thread (the Rust kernel releases the GIL), one core each.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "woodwind"))

from tutti.woodwind.depth import flow2d as F  # noqa: E402

OUT = ROOT / "reports" / "woodwind" / "reed_deep"
CACHE = ROOT / "cache" / "woodwind" / "reed_deep"
RHO_ENGINE = 1.2  # the engine's air (air.RHO)
SLIT_W_M = 5.5e-3  # Almeida et al. 2002 Fig. 11: 5.3-5.9 mm (oboe_reed_edge.SLIT_W_M)

# The tip's closing shapes (flow2d.ReedTip): the gap g(x) = h + alpha (x - r - lp)+, alpha moving
# linearly with h from alpha_shut (shut) to alpha_open (h 0.5 mm, the rest opening's centre).
#   beam:      oboe_blade.Beam (kappa fitted to Almeida's k_s, uniform pressure, no lip) closing a
#              rest channel rising 0.05 / mm (Almeida et al. 2007 Fig. 14 read by eye: 0.5 mm at
#              the tip, ~1 mm at 10 mm): at tip closure the gap opens 0.081 / mm.
#   beam_flat: the same beam on a rest channel without a rise: 0.031 / mm at closure.
#   lip1, lip3: the tip pressed flat over 1 mm / 3 mm by the lips, then 0.031 / mm (provisional:
#              a bracket, model knowledge; D2 will say which shape the shells take).
SHAPES = {
    "beam": dict(alpha_shut=0.081, alpha_open=0.05, lp=0.0),
    "beam_flat": dict(alpha_shut=0.031, alpha_open=0.0, lp=0.0),
    "lip1": dict(alpha_shut=0.031, alpha_open=0.0, lp=1.0e-3),
    "lip3": dict(alpha_shut=0.031, alpha_open=0.0, lp=3.0e-3),
}
HS_UM = (5, 10, 20, 40, 80, 160, 320, 640)
# The inlets' / outlets' relaxation rates, 1/s (flow2d.run's relax; Poinsot & Lele 1992, Rudy &
# Strikwerda 1980): design: chosen by the slot (d0_slot.json): at 1e5 the start's plenum waves
# leave and the flow settles in ~110 us; at 3e4 it still drifts at 200 us; hard boundaries ring.
RELAX = (1.0e5, 1.0e5)
DPS_KPA = (3, 8, 15, 25, 40)


def nj_for(h: float) -> int:
    """Cells across the half gap: 16 at <= 10 um (Poiseuille: 12 cells within 0.3 %), 32 above."""
    return 16 if h <= 10.5e-6 else 32


def mesh_for(shape: str, h: float, l_ch: float | None = None) -> F.Mesh:
    tip = F.ReedTip(**SHAPES[shape])
    if l_ch is None:
        l_ch = max(4.0e-3, tip.lp + 2.5e-3)
    tip = F.ReedTip(**SHAPES[shape], l_ch=l_ch)
    n_ch = 160 if l_ch <= 4.1e-3 else 200
    return F.reed_mesh(tip, nj=nj_for(h), n_ch=n_ch, h_ref=min(max(h, 20e-6), 200e-6))


def workers() -> int:
    return max(1, (os.cpu_count() or 2) - 1)


def _save(name: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(obj, indent=1))
    print("  ->", OUT / name, flush=True)


# --- D0: Poiseuille -------------------------------------------------------------------------------


def poiseuille(a) -> None:
    """Plane Poiseuille in a 20 um and a 50 um channel: the developed pressure gradient against
    12 mu ubar / h^2 and the profile against the parabola (exact for incompressible laminar
    flow)."""

    def job(case):
        h, dp, nj = case
        length = 50 * h
        m = F.channel_mesh(h, length, 100, nj)
        s = F.Schedule.steady(h, F.P_ATM + dp, F.P_ATM)
        t0 = time.time()
        r = F.run_rust(m, s, 6 * (0.5 * h) ** 2 / (F.MU / 1.2), probe_i=[0, 50, 100], every=1000)
        w = F.to_prim(r["u"])
        g = F.geometry(*m.vertices(h))
        i1, i2 = 40, 80
        pc = w[3].mean(axis=1)
        dpdx = (pc[i2] - pc[i1]) / (g.xc[i2, 0] - g.xc[i1, 0])
        rho = w[0][i1:i2].mean()
        md = r["mdot"][-1]
        ubar = 2 * md[1] / (rho * h)
        ratio = dpdx / (-12 * F.MU * ubar / h**2)
        par = 1.5 * ubar * (1 - (2 * g.yc[60] / h) ** 2)
        prof = w[1][60] / par
        return {
            "h_um": h * 1e6,
            "nj": nj,
            "dp_pa": dp,
            "re": round(ubar * h * rho / F.MU, 1),
            "mach_max": round(float(np.max(w[1] / np.sqrt(F.GAMMA * w[3] / w[0]))), 4),
            "dpdx_over_poiseuille": round(float(ratio), 5),
            "profile_over_parabola_max_dev_excl_wall_cell": round(
                float(np.abs(prof[1:] - 1).max()), 5
            ),
            "profile_wall_cell": round(float(prof[0]), 4),
            "mass_in_mid_out": [float(x) for x in md],
            "seconds": round(time.time() - t0, 1),
        }

    cases = ((20e-6, 2000.0, 16), (50e-6, 600.0, 16), (50e-6, 600.0, 32))
    with ThreadPoolExecutor(3) as ex:
        res = list(ex.map(job, cases))
    for row in res:
        print(row, flush=True)
    _save("d0_poiseuille.json", res)


# --- D0: a sharp slot -----------------------------------------------------------------------------


def slot(a) -> None:
    """A 2D slot 1 mm wide in a 0.1 mm plate, edges rounded 10 um, at 1-4 kPa: the discharge
    coefficient against the free-streamline contraction pi / (pi + 2) = 0.611 (Kirchhoff 1869,
    von Mises 1917: the inviscid 2D slot in a thin wall; the velocity coefficient of a real orifice
    ~0.98 lowers Cd by ~2 %)."""
    h = 1.0e-3
    m = F.plate_mesh(
        h,
        0.1e-3,
        a.r_edge * 1e-6,
        6e-3,
        4e-3,
        n_face=40 // a.coarse,
        n_edge=16 // a.coarse,
        nj=64 // a.coarse,
    )
    i_slot = m.info["i_slot"]

    def job(dp):
        s = F.Schedule.steady(h, F.P_ATM + dp, F.P_ATM)
        t0 = time.time()
        r = F.run_rust(
            m, s, a.t_end * 1e-6, probe_i=[i_slot, m.ni // 2 + 30], every=500, relax=RELAX
        )
        return dp, r, time.time() - t0

    res = []
    with ThreadPoolExecutor(workers()) as ex:
        for dp, r, el in ex.map(job, a.dps):
            ref = 0.5 * h * F.bernoulli_mdot_per_area(F.P_ATM + dp, F.T_ATM, F.P_ATM)
            ideal = 0.5 * h * F.ideal_mdot_per_area(F.P_ATM + dp, F.T_ATM, F.P_ATM)
            md = r["mdot"][:, 0]
            n = len(md)
            last = md[r["t"] > 0.55 * a.t_end * 1e-6]  # settled (the start's waves gone), averaged
            u0 = math.sqrt(2 * dp / 1.2)
            row = {
                "dp_pa": dp,
                "r_edge_um": a.r_edge,
                "grid": f"1/{a.coarse}",
                "re_slot": round(u0 * h / (F.MU / 1.2)),
                "t_end_us": a.t_end,
                "cd_bernoulli": round(float(last.mean() / ref), 4),
                "cd_isentropic": round(float(last.mean() / ideal), 4),
                "cd_spread": round(float((last.max() - last.min()) / ref), 4),
                "cd_history": [round(float(x / ref), 4) for x in md[:: max(1, n // 20)]],
                "seconds": round(el, 1),
            }
            print(row, flush=True)
            res.append(row)
    path = OUT / "d0_slot.json"
    old = json.loads(path.read_text("utf-8")).get("rows", []) if path.exists() else []

    def key(r):
        return (r["dp_pa"], r["r_edge_um"], r["grid"])

    new = {key(x) for x in res}
    keep = [r for r in old if "r_edge_um" in r and key(r) not in new]
    doc = {"kirchhoff_cc": math.pi / (math.pi + 2), "relax": RELAX, "rows": keep + res}
    _save("d0_slot.json", doc)


# --- D1: the quasi-steady map ---------------------------------------------------------------------


WINDOW_S = 30e-6  # the steady flow: averaged over the run's last 30 us


def _map_job(args):
    """One steady case; its throat flow averaged over the run's last WINDOW_S, where it also
    reports its drift and spread (the case's own check that it settled). ``extend``: continue the
    cached run (its state) by t_end."""
    shape, h, dp, t_end, extend = args
    m = mesh_for(shape, h)
    s = F.Schedule.steady(h, F.P_ATM + dp, F.P_ATM)
    it = m.info["i_throat"]
    probes = [it, it + 40, m.ni]
    path = CACHE / f"map_{shape}_{h * 1e6:g}_{dp:g}.npz"
    u0, t_prev, md_prev = None, np.zeros(0), np.zeros((0, len(probes)))
    if extend:
        old = np.load(path)
        u0, t_prev, md_prev = old["u"], old["t"], old["mdot"]
    t0 = time.time()
    try:
        r = F.run_rust(m, s, t_end, u=u0, probe_i=probes, every=500, relax=RELAX)
    except FloatingPointError as e:
        return {"shape": shape, "h_um": h * 1e6, "dp_pa": dp, "error": str(e)}
    t_all = np.concatenate([t_prev, r["t"] + (t_prev[-1] if t_prev.size else 0.0)])
    md = np.concatenate([md_prev, r["mdot"]])
    win = t_all > t_all[-1] - WINDOW_S
    tail = md[win, 0]
    ref = 0.5 * h * F.bernoulli_mdot_per_area(F.P_ATM + dp, F.T_ATM, F.P_ATM)
    w = F.to_prim(r["u"])
    g = F.geometry(*m.vertices(h))
    # the wall's pressure along the inner face (the flow's force on the blade), gauge
    i0 = it
    xs = g.xc[i0:, 0]
    pw = w[3][i0:, 0] - F.P_ATM
    np.savez_compressed(path, u=r["u"], t=t_all, mdot=md)
    return {
        "shape": shape,
        "h_um": h * 1e6,
        "dp_pa": dp,
        "nj": m.nj,
        "steps": int(r["steps"]),
        "seconds": round(time.time() - t0, 1),
        "t_end_us": round(float(t_all[-1]) * 1e6, 1),
        "mdot_throat": float(tail.mean()),
        "mdot_outlet": float(md[win, 2].mean()),
        "cd": float(tail.mean() / ref),
        "window_us": WINDOW_S * 1e6,
        "cd_drift_window": float((tail[-1] - tail[0]) / ref),
        "cd_spread_window": float((tail.max() - tail.min()) / ref),
        "wall_x_mm": [round(float(x) * 1e3, 4) for x in xs[::4]],
        "wall_p_pa": [round(float(p), 1) for p in pw[::4]],
    }


def map_cmd(a) -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    path = OUT / a.out
    old = json.loads(path.read_text("utf-8")) if path.exists() else []
    done = {(r["shape"], r["h_um"], r["dp_pa"]) for r in old if "error" not in r}
    te = a.t_end_us * 1e-6
    ext = a.extend_us > 0
    jobs = [
        (s, h * 1e-6, dp * 1e3, a.extend_us * 1e-6 if ext else te, ext)
        for s in a.shapes
        for h in a.hs
        for dp in a.dps
    ]
    # new cases, or (extend) the cached ones
    jobs = [j for j in jobs if ((j[0], j[1] * 1e6, j[2]) in done) == ext]
    # the slowest (smallest gaps) first
    jobs.sort(key=lambda j: j[1])
    nt = a.threads or workers()
    print(f"{len(jobs)} cases on {nt} threads", flush=True)
    rows = list(old)
    with ThreadPoolExecutor(nt) as ex:
        for row in ex.map(_map_job, jobs):
            key = (row["shape"], row["h_um"], row["dp_pa"])
            rows = [r for r in rows if (r["shape"], r["h_um"], r["dp_pa"]) != key] + [row]
            print(json.dumps({k: row[k] for k in row if not k.startswith("wall")}), flush=True)
            _save(a.out, rows)


# --- D1: the closing gap, unsteady ----------------------------------------------------------------


def lens_centre(area_m2: np.ndarray) -> np.ndarray:
    """The centre's gap of an elliptic slit of width SLIT_W_M and area S: 4 S / (pi W)."""
    return 4 * area_m2 / (math.pi * SLIT_W_M)


def geometric_area(tr) -> np.ndarray:
    """The reed's own opening s from the engine's flow area se = s^2 / (s + a), a = smooth x S0."""
    se = tr["area_m2"]
    aa = float(tr["smooth_s"]) * float(tr["s0_m2"])
    return 0.5 * (se + np.sqrt(se * se + 4 * se * aa))


def constriction_pa(tr) -> np.ndarray:
    """The constriction's pressure (gauge): the staple's top less the recovery,
    p_r - C_P rho/2 (q/S_c)^2."""
    from tutti.woodwind import double_reed as dr

    q = tr["flow_m3_s"]
    return tr["staple_pa"] - dr.C_P * 0.5 * dr.RHO * (q / dr.S_C_M2) ** 2


def staple_drop_pa(tr) -> np.ndarray:
    """The pressure difference across the reed to the staple's top, p_m - p_r (Almeida et al.
    2007's (Delta p)_r): the resolved map's dp (its 2D channel recovers on its own), and the
    analytic laws' with the engine's recovery."""
    return np.maximum(tr["mouth_pa"] - tr["staple_pa"], 0.0)


def with_recovery(se, dp):
    """Bernoulli through the flow area se with the staple's recovery (double_reed: C_P 0.8 at
    S_c 4 mm^2): p_c = p_r - C_P rho/2 (q/S_c)^2 solved for q at dp = p_m - p_r."""
    from tutti.woodwind import double_reed as dr

    se = np.asarray(se, float)
    den = np.sqrt(np.maximum(1 - dr.C_P * se * se / (dr.S_C_M2 * dr.S_C_M2), 1e-6))
    return se * np.sqrt(2 * np.maximum(dp, 0.0) / RHO_ENGINE) / den


def one_period(tr):
    """A closing of the trace: from 0.45 ms before the flow's fall through its mean to 0.12 ms
    after."""
    q = tr["flow_m3_s"]
    fs = float(tr["fs"])
    qm = q.mean()
    idx = np.where((q[:-1] > qm) & (q[1:] <= qm))[0]
    a = idx[10]
    return slice(a - int(0.45e-3 * fs), a + int(0.12e-3 * fs)), a


def closing(a) -> None:
    tr = dict(np.load(CACHE / f"trace_{a.note.replace('#', 's')}.npz"))
    fs = float(tr["fs"])
    sl, a0 = one_period(tr)
    s_geo = geometric_area(tr)[sl]
    hc = np.maximum(lens_centre(s_geo), a.h_min * 1e-6)
    pm = tr["mouth_pa"][sl]
    # the outlet (the channel's end, 4 mm from the tip) at the staple's top: the 2D channel
    # recovers on its own (the map's dp is p_m - p_r too)
    pc = tr["staple_pa"][sl]
    t = (np.arange(sl.start, sl.stop) - sl.start) / fs
    # hold the first sample for a settling stretch, then the trace
    hold = a.hold_us * 1e-6
    tt = np.concatenate([[0.0], t + hold])
    sched = F.Schedule(
        tt,
        np.concatenate([[hc[0]], hc]),
        F.P_ATM + np.concatenate([[pm[0]], pm]),
        np.full(tt.size, F.T_ATM),
        F.P_ATM + np.concatenate([[pc[0]], pc]),
    )
    m = mesh_for(a.shape, 20e-6)
    m = (
        mesh_for(a.shape, 20e-6)
        if a.nj is None
        else F.reed_mesh(F.ReedTip(**SHAPES[a.shape]), nj=a.nj, h_ref=50e-6)
    )
    it = m.info["i_throat"]
    # stop where the centre reaches the floor (shut)
    shut = np.argmax(hc <= a.h_min * 1e-6 * 1.0001)
    t_stop = tt[shut + 1] + 5e-6 if shut > 0 else tt[-1]
    t0 = time.time()
    r = F.run_rust(m, sched, t_stop, probe_i=[it, m.ni], every=50, relax=RELAX)
    el = time.time() - t0
    res = {
        "note": a.note,
        "shape": a.shape,
        "nj": m.nj,
        "hold_us": a.hold_us,
        "h_min_um": a.h_min,
        "seconds": round(el, 1),
        "steps": int(r["steps"]),
        "t_us": [float(x) * 1e6 for x in r["t"]],
        "h_um": [float(x) * 1e6 for x in r["h"]],
        "p0_pa": [float(x - F.P_ATM) for x in r["p0"]],
        "pout_pa": [float(x - F.P_ATM) for x in r["p_out"]],
        "mdot_throat": [float(x) for x in r["mdot"][:, 0]],
        "mdot_outlet": [float(x) for x in r["mdot"][:, 1]],
        "trace_t0_index": int(sl.start),
        "trace_fall_index": int(a0),
    }
    _save(f"d1_closing_{a.note.replace('#', 's')}_{a.shape}.json", res)


# --- analysis: the map as a flow law -------------------------------------------------------------


class CdMap:
    """The resolved discharge coefficient of one closing shape,
    Cd(h, dp) = q' / (h sqrt(2 dp / rho0)) per unit depth of the slit, interpolated linearly
    in (log h, dp); below the smallest gap the Poiseuille limit (Cd ~ h^2 at fixed dp), above the
    largest held."""

    def __init__(self, rows: list[dict], shape: str):
        rs = [r for r in rows if r["shape"] == shape and "error" not in r]
        self.hs = np.array(sorted({r["h_um"] for r in rs})) * 1e-6
        self.dps = np.array(sorted({r["dp_pa"] for r in rs}))
        self.cd = np.full((self.hs.size, self.dps.size), np.nan)
        for r in rs:
            i = int(np.argmin(np.abs(self.hs - r["h_um"] * 1e-6)))
            j = int(np.argmin(np.abs(self.dps - r["dp_pa"])))
            self.cd[i, j] = r["cd"]
        # fill a missing cell from its gap's neighbours in dp
        for i in range(self.hs.size):
            row = self.cd[i]
            ok = np.isfinite(row)
            if ok.any() and not ok.all():
                self.cd[i] = np.interp(self.dps, self.dps[ok], row[ok])

    def __call__(self, h, dp):
        h, dp = np.broadcast_arrays(np.asarray(h, float), np.asarray(dp, float))
        dp = np.clip(dp, self.dps[0], self.dps[-1])
        lh = np.log(np.clip(h, self.hs[0], self.hs[-1]))
        lhs = np.log(self.hs)
        cols = np.stack([np.interp(lh, lhs, self.cd[:, j]) for j in range(self.dps.size)])
        if self.dps.size == 1:
            out = cols[0]
        else:
            k = np.clip(np.searchsorted(self.dps, dp) - 1, 0, self.dps.size - 2)
            w = (dp - self.dps[k]) / (self.dps[k + 1] - self.dps[k])
            lo = np.take_along_axis(cols, k[None], 0)[0]
            hi = np.take_along_axis(cols, (k + 1)[None], 0)[0]
            out = lo * (1 - w) + hi * w
        small = h < self.hs[0]
        return np.where(small, out * (np.maximum(h, 1e-12) / self.hs[0]) ** 2, out)


def slit_flow(cdm, area, dp, n_strip: int = 64, rho0: float = RHO_ENGINE):
    """Volume flow (m^3/s) through an elliptic slit of width SLIT_W_M and area ``area`` (m^2) at the
    pressure difference dp: strips across the width, each at its own gap, Cd from the map (or 1)."""
    area = np.atleast_1d(np.asarray(area, float))
    dp = np.broadcast_to(np.asarray(dp, float), area.shape)
    z = (np.arange(n_strip) + 0.5) / n_strip  # 0..1 across half the width
    prof = np.sqrt(1 - z * z)
    dz = 0.5 * SLIT_W_M / n_strip
    ok = (area > 0) & (dp > 0)
    a_ = np.where(ok, area, 0.0).ravel()
    d_ = np.where(ok, dp, 1.0).ravel()
    hz = lens_centre(a_)[:, None] * prof[None, :]
    cd = np.ones_like(hz) if cdm is None else cdm(hz, np.broadcast_to(d_[:, None], hz.shape))
    out = 2 * np.sum(cd * hz, axis=1) * dz * np.sqrt(2 * d_ / rho0)
    return np.where(ok.ravel(), out, 0.0).reshape(area.shape)


def zeta_eff(law, s0: float, k_s: float, z_c: float = 1.6e8, n: int = 400) -> dict:
    """The static flow law's fold (oboe_edge README): U(dp) with the reed's opening S = S0 - dp/k_s,
    zeta_eff = Z_c max |dU/d dp| on the falling branch (Z_c = rho c / S at the staple's top)."""
    p_m = s0 * k_s
    dp = np.linspace(0.002, 0.999, n) * p_m
    s = s0 - dp / k_s
    u = law(s, dp)
    du = np.gradient(u, dp)
    i = int(np.argmin(du))
    return {
        "zeta_eff": round(float(-du[i] * z_c), 3),
        "at_x": round(float(dp[i] / p_m), 3),
        "u_max_ml_s": round(float(u.max() * 1e6), 1),
        "x_at_max": round(float(dp[np.argmax(u)] / p_m), 3),
    }


def almeida_fit(laws: dict) -> dict:
    """D0's real check: Almeida et al. 2007 Fig. 13's measured reed (no lips; markers, both
    branches), each flow law fitted to them with the static opening S = S0 - dp / k_s (two
    parameters, from the paper's own fit: p_M 35 / 27 kPa, k_s 1.04e10 / 8.86e9). Out per law and
    branch: the fitted p_M and k_s, the rms misfit (ml/s) and the pressure of the peak flow
    (measured: ~7.4 kPa rising, ~5.6 kPa falling; Bernoulli's: p_M / 3)."""
    from scipy.optimize import least_squares

    rows = (ROOT / "data/datasheets/almeida_2007_fig13.csv").read_text("utf-8").splitlines()[1:]
    meas: dict = {}
    for line in rows:
        kind, br, _i, dp, q = line.split(",")
        if kind == "measured" and float(dp) > 300:
            meas.setdefault(br, []).append((float(dp), float(q)))
    start = {"rising": (35e3, 1.04e10), "falling": (27e3, 8.86e9)}
    out = {}
    for br, pts in meas.items():
        pts = np.array(sorted(pts))
        dp, q = pts[:, 0], pts[:, 1]
        out[br] = {"n": int(dp.size), "dp_peak_measured_pa": float(dp[np.argmax(q)])}
        for name, law in laws.items():

            def resid(x, law=law, dp=dp, q=q):
                p_m, k_s = x[0] * 1e3, x[1] * 1e9
                s = np.maximum(p_m / k_s - dp / k_s, 0.0)
                return (law(s, dp) - q) * 1e6

            x0 = np.array([start[br][0] / 1e3, start[br][1] / 1e9])
            fit = least_squares(resid, x0, x_scale=x0, diff_step=1e-3)
            p_m, k_s = fit.x[0] * 1e3, fit.x[1] * 1e9
            grid = np.linspace(300.0, p_m, 2000)
            qg = law(np.maximum(p_m / k_s - grid / k_s, 0.0), grid)
            out[br][name] = {
                "p_m_kpa": round(p_m / 1e3, 2),
                "k_s": float(f"{k_s:.4g}"),
                "s0_mm2": round(p_m / k_s * 1e6, 3),
                "rms_ml_s": round(float(np.sqrt(np.mean(fit.fun**2))), 2),
                "dp_peak_pa": round(float(grid[np.argmax(qg)]), 0),
            }
            print(f"  Almeida {br:7s} {name:22s}", out[br][name], flush=True)
    return out


def analyse(a) -> None:
    # every map file (runs split by shape: d1_map*.json)
    rows = [r for f in sorted(OUT.glob("d1_map*.json")) for r in json.loads(f.read_text("utf-8"))]
    tr = dict(np.load(CACHE / "trace_As3.npz"))
    s0, k_s, sm = float(tr["s0_m2"]), float(tr["k_s_pa_m2"]), float(tr["smooth_s"])
    res = {"note": "A#3", "s0_mm2": s0 * 1e6, "k_s": k_s, "smooth_s": sm, "laws": {}}
    # every law as q(s, dp = p_m - p_r)
    laws = {
        "bernoulli": lambda s, dp: s * np.sqrt(2 * np.maximum(dp, 0.0) / RHO_ENGINE),
        "bernoulli + recovery": lambda s, dp: with_recovery(s, dp),
        "engine": lambda s, dp: with_recovery(s * s / (s + sm * s0), dp),
    }
    shapes = sorted({r["shape"] for r in rows})
    maps = {sh: CdMap(rows, sh) for sh in shapes}
    for sh in shapes:
        laws[f"resolved {sh}"] = (lambda m_: lambda s, dp: slit_flow(m_, s, dp))(maps[sh])
    # the Cd table at the centre (2D) and the engine's se / s at the same mean gap
    tab = {}
    for sh in shapes:
        mp = maps[sh]
        tab[sh] = {
            f"{h * 1e6:g}": [round(float(x), 3) for x in mp.cd[i]] for i, h in enumerate(mp.hs)
        }
    res["cd_2d"] = {"dps_pa": [float(x) for x in maps[shapes[0]].dps], "by_shape": tab}
    res["almeida_2007"] = almeida_fit(laws)
    for name, law in laws.items():
        res["laws"][name] = zeta_eff(law, s0, k_s)
        print(f"{name:22s}", res["laws"][name], flush=True)
    # one-way on the trace: the loop's flow vs each law at the same geometric opening and
    # p_m - p_r ("engine" must give the loop's own flow back)
    s_geo = geometric_area(tr)
    dpc = staple_drop_pa(tr)
    sl, a0 = one_period(tr)
    fs = float(tr["fs"])
    t_us = (np.arange(sl.start, sl.stop) - a0) / fs * 1e6
    oneway = {
        "t_us": [round(float(x), 2) for x in t_us],
        "loop_ml_s": [round(float(x) * 1e6, 2) for x in tr["flow_m3_s"][sl]],
    }
    for name, law in laws.items():
        u = law(s_geo[sl], dpc[sl])
        oneway[name] = [round(float(x) * 1e6, 2) for x in np.atleast_1d(u)]
    res["oneway_period"] = oneway
    # the fall over the whole stretch (oboe_emitter's measures on the quasi-steady flows)
    from oboe_emitter import align, coherent, fit_pulse, period, shape_stats

    from tutti.woodwind import air

    n_h = int(16_000 // air.hz(58))
    falls = {}
    for name, law in [("loop", None), *laws.items()]:
        u = tr["flow_m3_s"] if law is None else np.atleast_1d(law(s_geo, dpc))
        uf, f0s = coherent(u, fs, 229.1, n_h)
        f0 = float(np.median(f0s))
        u_pow = np.mean(np.abs(uf) ** 2, axis=0)
        fit = fit_pulse(u_pow, f0)
        falls[name] = {"fall_ms": fit["fall_ms"], **shape_stats(period(align(uf)))}
        print(
            f"  one-way {name:22s} fall {fit['fall_ms']} ms",
            shape_stats(period(align(uf))),
            flush=True,
        )
    res["oneway_fall"] = falls
    _save("d1_analysis.json", res)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split(chr(10))[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("poiseuille")
    p = sub.add_parser("slot")
    p.add_argument("--dps", nargs="+", type=float, default=[1000.0, 2000.0, 4000.0])
    p.add_argument("--t-end", type=float, default=200.0, help="us")
    p.add_argument("--r-edge", type=float, default=10.0, help="um")
    p.add_argument("--coarse", type=int, default=1, help="cells / this in each direction")
    p = sub.add_parser("map")
    p.add_argument("--shapes", nargs="+", default=list(SHAPES))
    p.add_argument("--hs", nargs="+", type=float, default=list(HS_UM))
    p.add_argument("--dps", nargs="+", type=float, default=list(DPS_KPA))
    p.add_argument("--out", default="d1_map.json")
    p.add_argument("--t-end-us", type=float, default=120.0)
    p.add_argument("--extend-us", type=float, default=0.0, help="continue the cached cases")
    p.add_argument("--threads", type=int, default=0)
    p = sub.add_parser("closing")
    p.add_argument("--note", default="A#3")
    p.add_argument("--shape", default="beam")
    p.add_argument("--hold-us", type=float, default=40.0)
    p.add_argument("--h-min", type=float, default=4.0, help="um")
    p.add_argument("--nj", type=int, default=None)
    sub.add_parser("analyse")
    a = ap.parse_args()
    {
        "poiseuille": poiseuille,
        "slot": slot,
        "map": map_cmd,
        "closing": closing,
        "analyse": analyse,
    }[a.cmd](a)


if __name__ == "__main__":
    main()
