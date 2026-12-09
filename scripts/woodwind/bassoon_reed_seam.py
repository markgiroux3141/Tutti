"""The bassoon's deep reed: the seam (docs/woodwind/BASSOON_DEEP_REED_PLAN.md; reports/woodwind/
bassoon/deep_reed/README.md "The seam").

Grothe 2014 Fig. 4.20 read as the law's initial area compliance c0 = kappa S_inf / pM: his reed
stiffens about 2 x as the lip closes the slit (0.79 / 1.15 / 1.35 / 1.47 mm^2/kPa at h_inf 0.3 /
0.6 / 0.9 / 1.2 mm, every lip place, both branches), and so does its lipped resonance (Grothe
2012 Fig. 4: 1.40 -> 1.8 kHz, an acoustic measurement without flow) and the rig's own curve (Fig.
4.19 (b): dF/dh 3.84 -> 7.90 N/mm at 10.75 mm). The linear shell with the inner face's parabola
running to the rail (a V of slope 2 a / b at the seam) has a constant c0. With the seam
(``reed_shell.Blade.seam_*``: the inner faces meeting the rail at a small slope over a band) the
contact spreads in from the rails as the arch flattens: pinned rails at a loose lip, clamped ones
at a tight lip.

    uv run python scripts/woodwind/bassoon_reed_seam.py screen        # ~20 s a case
    uv run python scripts/woodwind/bassoon_reed_seam.py full 0.45 0.09 [--refit]  # ~3-6 min
    uv run python scripts/woodwind/bassoon_reed_seam.py base   # today's shell, the same checks

Writes reports/woodwind/bassoon/deep_reed/seam.json (rows keyed by their case)."""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402
import scipy.sparse as sp  # noqa: E402
import scipy.sparse.linalg as spla  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import bassoon_reed_shell as rs  # noqa: E402

from tutti.woodwind import bassoon_reed as br  # noqa: E402
from tutti.woodwind.depth.reed_shell import Blade, Lip, Pair, Shell  # noqa: E402

OUT = rs.OUT
GRID = (27, 15)
X_FIT = 10.75e-3
H_LIST = (0.3e-3, 0.6e-3, 0.9e-3, 1.2e-3)
# Fig. 4.20's pM lines through the digitized points (the branches; h_inf in mm -> kPa)
PM_LINES = {"incr": (6.781, 3.042), "decr": (6.949, 2.029)}
S_LINE = (9.02, -0.30)  # Fig. 4.20 (a): S_inf mm^2 against h_inf mm, both branches
# Fig. 4.12 (1.5 S / h against h, the medians of the 12 runs' points in each band)
FIG412 = {(0.1, 0.2): 11.40, (0.2, 0.3): 12.08, (0.3, 0.4): 12.58, (0.4, 0.6): 12.85,
          (0.6, 0.8): 13.11, (0.8, 1.0): 13.29, (1.0, 1.2): 13.48}  # fmt: skip
# Fig. 4.19 (b)'s incremental slit stiffness dF/dh (N/mm) at h 1.2 / 0.6 / 0.3 mm (the points
# within 0.12 mm, a line)
FIG419_SLOPES = {7.0: (1.96, 3.00, 3.49), 8.25: (2.42, 3.86, 4.64), 9.5: (3.01, 5.12, 6.17),
                 10.75: (3.84, 6.47, 7.90), 12.0: (4.71, 8.03, 9.99)}  # fmt: skip
K_LIP = 1e9  # Fig. 4.21's lip-force fall (60-100 mm^2) needs the stiffer cushion (README)


def grothe_pm(h_m: float, branch: str = "mean") -> float:
    hm = h_m * 1e3
    v = {b: a * hm + c for b, (a, c) in PM_LINES.items()}
    v["mean"] = 0.5 * (v["incr"] + v["decr"])
    return v[branch] * 1e3


def grothe_c0(h_m: float) -> float:
    """m^2/Pa: kappa 1.5 x S_inf / pM (the branches' mean)."""
    return 1.5 * (S_LINE[0] * h_m * 1e3 + S_LINE[1]) * 1e-6 / grothe_pm(h_m)


def rig2_blade() -> Blade:
    rows = json.loads((OUT / "rig2.json").read_text(encoding="utf-8"))["rows"]
    r = next(
        x for x in rows
        if x["geom"] == "selmer" and abs(x["ratio"] - rs.RATIO_PRIOR) < 1e-3
        and x["k_lip_pa_m"] == 1e8 and x["grid"] == list(GRID)
    )  # fmt: skip
    return rs.rig_blade(r["e_long_gpa"] * 1e9, r["thick_scale"], r["ratio"], r["geom"])


def make_pair(bl: Blade) -> Pair:
    return Pair(Shell(bl, *GRID), Shell(bl, *GRID, anti=True, rails_tie=False))


def h0_of(pair: Pair) -> float:
    return 2 * float(pair.sym.rest_gap_half[pair.sym.tip_centre])


def set_h(pair: Pair, lip: Lip, h_inf: float) -> tuple[float, dict]:
    """The lip's height that presses the slit to h_inf (no pressure)."""
    f0 = np.zeros(pair.sym.ndof)
    z0 = pair.sym.lip_touch(lip)
    hi, h_hi = z0, h0_of(pair)
    lo = h_lo = None
    z, st = z0 - 0.3e-3, None
    for _ in range(80):
        st = pair.solve(f0, [(lip, z)], st)
        h = st["h_m"]
        if abs(h - h_inf) < 2e-6:
            return z, st
        if h > h_inf:
            hi, h_hi = z, h
        else:
            lo, h_lo = z, h
        if lo is None:
            z = hi - 2 * (z0 - hi) - 0.3e-3
            continue
        z = hi + (h_inf - h_hi) * (lo - hi) / (h_lo - h_hi)
        if not (min(lo, hi) < z < max(lo, hi)) or h_lo <= 0:
            z = 0.5 * (lo + hi)
    raise RuntimeError("h_inf not reached")


def f_drop(pair: Pair, k_lip: float = K_LIP, x_l: float = X_FIT, drop: float = 0.25e-3) -> float:
    """The rig's lip force at a ``drop`` narrowing (Fig. 4.19 (b)'s fitted measure)."""
    _, st = set_h(pair, Lip(x_l, rs.LIP_R_M, k_lip), h0_of(pair) - drop)
    return st["lip_n"][0]


def f_drop_meas(x_l: float = X_FIT, drop: float = 0.25e-3) -> float:
    fd, hd = rs.fig419()[("h", rs._um(x_l))]
    return float(np.interp(-(hd[0] - drop), -hd, fd))


def screen(bl: Blade, k_lip: float = K_LIP) -> dict:
    """The fast screen: the bare reed mode, the rig's F(0.25 mm), and at each h_inf (lip at 10.75
    mm) c0 over a 500 Pa step and the lip's force fall per pascal."""
    pair = make_pair(bl)
    lip = Lip(X_FIT, rs.LIP_R_M, k_lip)
    fp = pair.sym.pressure_load()
    rows = []
    for h in H_LIST:
        z, st = set_h(pair, lip, h)
        st2 = pair.solve(500.0 * fp, [(lip, z)], st)
        rows.append({"h_mm": h * 1e3,
                     "c0_mm2_kpa": (st["slit_area_m2"] - st2["slit_area_m2"]) / 500 * 1e9,
                     "c0_grothe": grothe_c0(h) * 1e9,
                     "dfdp_mm2": (st["lip_n"][0] - st2["lip_n"][0]) / 500 * 1e6})  # fmt: skip
    return {"mode_hz": rs.reed_mode_hz(pair.sym), "f_drop_n": f_drop(pair, k_lip),
            "f_drop_meas_n": f_drop_meas(), "rows": rows}  # fmt: skip


def refit(bl: Blade, k_lip: float = K_LIP) -> Blade:
    """E along from the bare reed mode (1306 Hz, Table 3.2) and the thickness scale from the
    rig's F(0.25 mm) at 10.75 mm (secant on the log scale)."""
    target = f_drop_meas()

    def at(log_s: float) -> tuple[float, Blade]:
        b = dataclasses.replace(bl, e_long_pa=1e9, thick_scale=math.exp(log_s))
        e = 1e9 * (rs.TARGET_FR_HZ / rs.reed_mode_hz(Shell(b, *GRID))) ** 2
        b = dataclasses.replace(b, e_long_pa=e)
        return math.log(f_drop(make_pair(b), k_lip) / target), b

    xs = [math.log(bl.thick_scale), math.log(bl.thick_scale * 1.1)]
    rr = [at(x)[0] for x in xs]
    for _ in range(10):
        xs.append(xs[-1] - rr[-1] * (xs[-1] - xs[-2]) / (rr[-1] - rr[-2]))
        r, b = at(xs[-1])
        rr.append(r)
        if abs(r) < 3e-3:
            return b
    return b


# ------------------------------------------------------------------------------- full checks
def v1(pair: Pair, k_lip: float = K_LIP) -> list[dict]:
    """Fig. 4.20 at 10.75 mm (the law fitted above Grothe's 0.2 mm^2 floor), Fig. 4.21's slope
    over 2-8 kPa, and Fig. 4.12's width 1.5 S / h along each closing."""
    lip = Lip(X_FIT, rs.LIP_R_M, k_lip)
    fp = pair.sym.pressure_load()
    dps = np.arange(0, 16.01e3, 250.0)
    out = []
    for h in H_LIST:
        z, st = set_h(pair, lip, h)
        a, hh, fl = [], [], []
        for dp in dps:
            st = pair.solve(dp * fp, [(lip, z)], st)
            a.append(st["slit_area_m2"])
            hh.append(st["h_m"])
            fl.append(st["lip_n"][0])
        a, hh, fl = np.array(a), np.array(hh), np.array(fl)
        s0, pm, kap = rs.grothe_law_fit(dps, a)
        sel = (dps > 2e3) & (dps < 8e3) & (fl > 0) & (a > 0.2e-6)
        slope = -np.polyfit(dps[sel], fl[sel], 1)[0] if sel.sum() > 3 else float("nan")
        out.append({"h_mm": h * 1e3, "s_inf_mm2": s0 * 1e6, "pm_kpa": pm / 1e3, "kappa": kap,
                    "pm_decr_kpa": grothe_pm(h, "decr") / 1e3,
                    "pm_incr_kpa": grothe_pm(h, "incr") / 1e3,
                    "s_inf_grothe_mm2": S_LINE[0] * h * 1e3 + S_LINE[1],
                    "dfdp_mm2": slope * 1e6, "lip_n": float(fl[0]),
                    "h_m": hh.tolist(), "area_m2": a.tolist()})  # fmt: skip
    return out


def fig412(v1_rows: list[dict]) -> list[dict]:
    h = np.concatenate([np.array(r["h_m"]) for r in v1_rows])
    a = np.concatenate([np.array(r["area_m2"]) for r in v1_rows])
    w = np.where(h > 1e-6, 1.5 * a / np.maximum(h, 1e-9), np.nan)
    out = []
    for (lo, hi), g in FIG412.items():
        sel = (h >= lo * 1e-3) & (h < hi * 1e-3) & np.isfinite(w)
        out.append({"h_mm": [lo, hi], "wbar_mm": float(np.median(w[sel])) * 1e3 if sel.any()
                    else float("nan"), "grothe_mm": g})  # fmt: skip
    return out


def v3(pair: Pair, k_lip: float = K_LIP) -> list[dict]:
    """Fig. 4.19 at the five places: rms of h and s, the force to close, dF/dh along the curve."""
    data = rs.fig419()
    out = []
    for x in rs.LIP_X_M:
        fd, hd = data[("h", rs._um(x))]
        fs, sd = data[("s", rs._um(x))]
        c = rs.press(pair, Lip(x, rs.LIP_R_M, k_lip), 1.25 * fd.max(), n=30)
        hm = np.interp(fd, c["f_n"], c["h_m"], right=np.nan)
        sm = np.interp(fs, c["f_n"], -c["s_m"], right=np.nan)
        ok, oks = np.isfinite(hm), np.isfinite(sm)
        closed = c["f_n"][c["h_m"] < 0.03e-3]
        o = np.argsort(c["h_m"])
        hs_, fs_ = c["h_m"][o], c["f_n"][o]
        slopes = [float((np.interp(h - 5e-5, hs_, fs_) - np.interp(h + 5e-5, hs_, fs_)) / 1e-4
                        / 1e3) for h in (1.2e-3, 0.6e-3, 0.3e-3)]  # fmt: skip
        out.append({"x_l_mm": x * 1e3,
                    "rms_h_mm": float(np.sqrt(np.mean((hm[ok] - hd[ok]) ** 2))) * 1e3,
                    "rms_s_mm": float(np.sqrt(np.mean((sm[oks] - sd[oks]) ** 2))) * 1e3,
                    "f_close_meas_n": float(fd[hd < 0.03e-3][0]) if np.any(hd < 0.03e-3) else None,
                    "f_close_n": float(closed[0]) if closed.size else None,
                    "dfdh_n_mm": slopes,
                    "dfdh_meas_n_mm": list(FIG419_SLOPES[round(x * 1e3, 2)])})  # fmt: skip
    return out


def resonance(pair: Pair, lip: Lip, z: float, st: dict, eta: float = 1 / br.GROTHE_QR) -> tuple:
    """The lipped reed's small-signal area response to dp at the state st (the lip's patch and the
    blades' contact held): its peak (Hz) and Q."""
    s, a = pair.sym, pair.anti
    n = s.ndof
    _, kl, _, _ = s.lip_terms(lip, z, st["ds"] + st["da"])
    held = np.flatnonzero(st["act"])
    keep = np.concatenate([np.setdiff1d(s.free, held), n + a.free])
    kc = sp.bmat([[s.K + 0.5 * kl, 0.5 * lip.side * kl], [0.5 * lip.side * kl, a.K + 0.5 * kl]])
    kc = kc.tocsr()[keep][:, keep].tocsc()
    mc = sp.block_diag([s.M, a.M]).tocsr()[keep][:, keep].tocsc()
    fp = np.zeros(2 * n)
    fp[:n] = s.pressure_load()
    fp = fp[keep]
    tip = s.tip_row
    y = s.pts[tip, 1]
    w = np.zeros(y.size)
    w[:-1] += 0.5 * np.diff(y)
    w[1:] += 0.5 * np.diff(y)
    av = np.zeros(2 * n)
    av[tip] = 2 * w * (s.rest_gap_half[tip] + st["ds"][tip] > 1e-9)
    av = av[keep]
    vals, vecs = spla.eigsh(kc, k=24, M=mc, sigma=0.0, which="LM")
    w2 = np.maximum(vals, 0)
    ab = (av @ vecs) * (vecs.T @ fp)
    rem = av @ spla.spsolve(kc, fp) - np.sum(ab / w2)
    hz = np.linspace(400, 4000, 1801)
    om2 = (2 * math.pi * hz) ** 2
    mag = np.abs(np.array([np.sum(ab / (w2 * (1 + 1j * eta) - o)) for o in om2]) + rem)
    i = int(np.argmax(mag))
    lo = hz[:i][mag[:i] < mag[i] / math.sqrt(2)]
    hi = hz[i:][mag[i:] < mag[i] / math.sqrt(2)]
    q = hz[i] / (hi[0] - lo[-1]) if lo.size and hi.size else float("nan")
    return float(hz[i]), float(q)


def v4(pair: Pair, k_lip: float = K_LIP) -> list[dict]:
    """Grothe 2012 Fig. 4: the lipped resonance at his rest heights (lip at 10.75 mm)."""
    lip = Lip(X_FIT, rs.LIP_R_M, k_lip)
    out = []
    for h_mm, fr_g, q_g in zip(br.FIG4_H_MM, br.FIG4_FR_KHZ, br.FIG4_QR, strict=True):
        z, st = set_h(pair, lip, h_mm * 1e-3)
        fr, q = resonance(pair, lip, z, st)
        out.append({"h_mm": h_mm, "fr_hz": fr, "q": q, "fr_grothe_hz": fr_g * 1e3, "q_grothe": q_g,
                    "contact": int(st["act"].sum())})  # fmt: skip
    return out


def v2(bl: Blade, k_lip: float = K_LIP) -> list[dict]:
    """Fig. 4.22: the lipped reed's quasi-static flow, 11 embouchures at 10.75 mm, the lip held in
    place (its rest force from the curve's lip_n at dp = 0). Ours: Bernoulli through the shell's
    slit area (the tube's flow law; Grothe's residual leak, Eq. 4.29, off as on the tube)."""
    import csv

    from tutti.woodwind.air import RHO as rho  # the tube's air

    pts: dict[int, list] = {}
    with open(ROOT / "data/datasheets/grothe_2014_fig4_22_lipped_flow.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            pts.setdefault(int(r["curve"]), []).append(
                (float(r["dp_kpa"]) * 1e3, float(r["q_m3s"]), float(r["lip_n"]))
            )
    pair = make_pair(bl)
    lip = Lip(X_FIT, rs.LIP_R_M, k_lip)
    fp = pair.sym.pressure_load()
    out = []
    for c, p in sorted(pts.items()):
        a = np.array(sorted(p))
        f0 = float(np.polyval(np.polyfit(a[:, 0], a[:, 2], 1), 0.0))
        z = _z_at_force(pair, lip, f0)
        h_rest = pair.solve(np.zeros(pair.sym.ndof), [(lip, z)])["h_m"]
        st, qm = None, []
        for dp in a[:, 0]:
            st = pair.solve(dp * fp, [(lip, z)], st)
            qm.append(st["slit_area_m2"] * math.sqrt(2 * max(dp, 0.0) / rho))
        qm = np.array(qm)
        hi = a[:, 0] > 4e3
        out.append({"curve": c, "lip_n": f0, "h_mm": h_rest * 1e3,
                    "q_peak_meas_ls": float(a[:, 1].max() * 1e3),
                    "q_peak_model_ls": float(qm.max() * 1e3),
                    "rms_ml_s": float(np.sqrt(np.mean((qm - a[:, 1]) ** 2)) * 1e6),
                    "rms_above_4k_ml_s": float(np.sqrt(np.mean((qm[hi] - a[hi, 1]) ** 2)) * 1e6)
                    if hi.any() else None,
                    "dp_kpa": (a[:, 0] / 1e3).tolist(), "q_meas_m3s": a[:, 1].tolist(),
                    "q_model_m3s": qm.tolist()})  # fmt: skip
    return out


def _z_at_force(pair: Pair, lip: Lip, force_n: float) -> float:
    """The lip's height whose rest force is force_n (bisection)."""
    f0 = np.zeros(pair.sym.ndof)
    hi = pair.sym.lip_touch(lip)
    lo = hi - 2.5e-3
    st = None
    for _ in range(60):
        z = 0.5 * (lo + hi)
        st = pair.solve(f0, [(lip, z)], st)
        if abs(st["lip_n"][0] - force_n) < 1e-3 * max(force_n, 0.05):
            break
        lo, hi = (lo, z) if st["lip_n"][0] < force_n else (z, hi)
    return z


def full(bl: Blade, k_lip: float = K_LIP) -> dict:
    pair = make_pair(bl)
    v1r = v1(pair, k_lip)
    return {"mode_hz": rs.reed_mode_hz(pair.sym), "f_drop_n": f_drop(pair, k_lip), "v1": v1r,
            "fig412": fig412(v1r), "v3": v3(pair, k_lip), "v4": v4(pair, k_lip)}  # fmt: skip


def show_full(tag: str, r: dict) -> None:
    print(f"{tag}: bare mode {r['mode_hz']:.0f} Hz (1306), F(0.25) {r['f_drop_n']:.3f} N "
          f"({f_drop_meas():.3f})")  # fmt: skip
    print("  V1 h | S_inf (G) | pM (G decr / incr) | kappa (1.5) | dF/dp mm^2 (Fig. 4.21: 60-100)")
    for x in r["v1"]:
        print(f"   {x['h_mm']:.1f} | {x['s_inf_mm2']:5.2f} ({x['s_inf_grothe_mm2']:5.2f}) | "
              f"{x['pm_kpa']:5.2f} ({x['pm_decr_kpa']:5.2f} / {x['pm_incr_kpa']:5.2f}) | "
              f"{x['kappa']:.2f} | {x['dfdp_mm2']:4.0f}")  # fmt: skip
    print("  Fig. 4.12 1.5 S/h mm (G): " + "  ".join(
        f"{x['h_mm'][0]:.1f}-{x['h_mm'][1]:.1f}: {x['wbar_mm']:.1f} ({x['grothe_mm']:.1f})"
        for x in r["fig412"]))  # fmt: skip
    print("  V3 x_l | rms h, s mm | F close meas / model | dF/dh 1.2 / 0.6 / 0.3 meas / model")
    for x in r["v3"]:
        fc = x["f_close_n"]
        print(f"   {x['x_l_mm']:5.2f} | {x['rms_h_mm']:.3f} {x['rms_s_mm']:.3f} | "
              f"{x['f_close_meas_n']} {None if fc is None else round(fc, 2)} | " + " ".join(
                  f"{a:.2f}/{b:.2f}" for a, b in zip(x["dfdh_meas_n_mm"], x["dfdh_n_mm"],
                                                     strict=True)))  # fmt: skip
    print("  V4 h | fr Hz (G) | Q (G) | contact vertices")
    for x in r["v4"]:
        print(f"   {x['h_mm']:.2f} | {x['fr_hz']:5.0f} ({x['fr_grothe_hz']:5.0f}) | {x['q']:.1f} "
              f"({x['q_grothe']:.1f}) | {x['contact']}")  # fmt: skip


def _save(key: str, value: dict) -> None:
    path = OUT / "seam.json"
    d = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    d[key] = value
    path.write_text(json.dumps(d, indent=1), encoding="utf-8", newline="\n")


def _screen_case(args: tuple) -> dict:
    e_mm, slope, power = args
    bl = dataclasses.replace(rig2_blade(), seam_m=e_mm * 1e-3, seam_slope=slope, seam_power=power)
    return {"seam_mm": e_mm, "slope": slope, "power": power, **screen(bl)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["screen", "full", "base", "v2"])
    ap.add_argument("seam", type=float, nargs="*", help="full / v2: width mm, slope [, power]")
    ap.add_argument("--widths", type=float, nargs="+", default=[0.25, 0.35, 0.45, 0.6])
    ap.add_argument("--slopes", type=float, nargs="+", default=[0.04, 0.05, 0.07, 0.09, 0.12])
    ap.add_argument("--power", type=float, default=1.0)
    ap.add_argument("--refit", action="store_true")
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    t0 = time.perf_counter()
    if a.cmd == "screen":
        cases = [(e, s, a.power) for e in a.widths for s in a.slopes]
        with ProcessPoolExecutor(max_workers=a.jobs) as ex:
            rows = list(ex.map(_screen_case, cases))
        print("seam mm slope | mode Hz | F(0.25) N | c0 mm^2/kPa at 0.3 / 0.6 / 0.9 / 1.2 (Grothe) "
              "| dF/dp mm^2")  # fmt: skip
        for r in rows:
            print(f"{r['seam_mm']:.2f} {r['slope']:.3f} | {r['mode_hz']:5.0f} | "
                  f"{r['f_drop_n']:.3f} | " + " ".join(
                      f"{x['c0_mm2_kpa']:.2f}({x['c0_grothe']:.2f})" for x in r["rows"])
                  + " | " + " ".join(f"{x['dfdp_mm2']:.0f}" for x in r["rows"]))  # fmt: skip
        _save(f"screen_p{a.power:g}", {"rows": rows})
    elif a.cmd == "base":
        r = full(rig2_blade(), 1e8)
        show_full("today's shell (rig2, cushion 1e8)", r)
        _save("base", r)
    elif a.cmd == "v2":
        if a.seam:
            bl = dataclasses.replace(rig2_blade(), seam_m=a.seam[0] * 1e-3, seam_slope=a.seam[1],
                                     seam_power=a.seam[2] if len(a.seam) > 2 else 1.0)  # fmt: skip
            bl, k, tag = (refit(bl) if a.refit else bl), K_LIP, f"v2 seam {a.seam}"
        else:
            bl, k, tag = rig2_blade(), 1e8, "v2 base"
        rows = v2(bl, k)
        print(f"{tag}: Fig. 4.22 curve | lip N | h mm | peak flow l/s meas / model | rms ml/s "
              "(all, dp > 4 kPa)")  # fmt: skip
        for r in rows:
            r4 = r["rms_above_4k_ml_s"]
            print(
                f"  {r['curve']:2d} | {r['lip_n']:4.2f} | {r['h_mm']:4.2f} | "
                f"{r['q_peak_meas_ls']:.3f} / {r['q_peak_model_ls']:.3f} | {r['rms_ml_s']:5.1f} "
                f"{'' if r4 is None else f'{r4:5.1f}'}"
            )
        _save(tag, {"rows": rows})
    else:
        e_mm, slope = a.seam[0], a.seam[1]
        power = a.seam[2] if len(a.seam) > 2 else 1.0
        bl = dataclasses.replace(rig2_blade(), seam_m=e_mm * 1e-3, seam_slope=slope,
                                 seam_power=power)  # fmt: skip
        if a.refit:
            bl = refit(bl)
        r = full(bl)
        r["blade"] = {"seam_mm": e_mm, "slope": slope, "power": power, "refit": a.refit,
                      "e_long_gpa": bl.e_long_pa / 1e9, "thick_scale": bl.thick_scale,
                      "k_lip_pa_m": K_LIP}  # fmt: skip
        tag = f"seam {e_mm:g} mm / {slope:g} / p {power:g}" + (" refit" if a.refit else "")
        show_full(tag, r)
        _save(tag, r)
    print(f"[{time.perf_counter() - t0:.0f} s]")


if __name__ == "__main__":
    main()
