# ruff: noqa: E501  (the tables' prints)
"""The oboe's blade as a shell: the bassoon's deep reed (``tutti.woodwind.depth.reed_shell``,
docs/woodwind/BASSOON_DEEP_REED_PLAN.md) carried to the oboe (docs/woodwind/OBOE_DEEP_REED_PLAN.md).

The reed is Almeida, Vergez & Causse 2007's (a Glotin cane reed, moist air, no lips), the one reed
of ours with a measured static law:

- the outline: the tip 7.2 mm wide (Vergez et al. 2003 Fig. 4), the tie 5.1 mm (G. Salter's shaper
  notes, web: grahamsalter.com), 25 mm of free cane (Vergez's 30 mm less ~5 mm tied: provisional);
  these are ``scripts/woodwind/oboe_blade.py``'s;
- the channel: Almeida 2007 Fig. 14's cross-section along the reed (``oboe.CHANNEL_MM2``, a mold of
  the channel) as the lens between the two inner faces, 8 a b / 3, so the rise a(x) follows from
  the width; the tip's own opening ``a_tip_m`` is fitted (the mold's first point is 2.6 mm^2, the
  flow's fit says 3.4 mm^2);
- the thickness: a scrape's centre line (``SCRAPES``: provisional, model knowledge) thinning to
  ``EDGE_SHARE`` of it at the rails (the gouge: 0.59-0.61 mm at the centre, 0.45-0.50 at the sides,
  web: the UNT reed clinic handout), times ``thick_scale``, fitted;
- the cane: 870 kg/m^3 (reed samples 779-963, MDPI Materials 18, 2759, 2025, Table 1; a wet reed
  is heavier: provisional); across over along the grain 0.1 / 3.1 (Ukshini & Dirckx 2020 Table 2,
  wet clarinet reeds in static bending, web: https://pmc.ncbi.nlm.nih.gov/articles/PMC7602428/).
  The modulus along the grain is fitted: the sources span 3.1 GPa (Ukshini's wet clarinet reeds,
  cut through the whole wall) to 15-25 GPa (the MDPI table's reed samples; an oboe's gouged cane is
  the wall's dense outer 0.6 mm).

Two scalars are fitted, the modulus along the grain and the tip's opening, to two features of Almeida's
measured flow (Fig. 13, the rising branch: its largest flow and the pressure that shuts it), through
``double_reed``'s flow law (Bernoulli at the slit, the staple's recovery C_P 0.8 at 4 mm^2). The
checks are then predictions: the whole curve's shape, the flow left when shut, the bare reed's
ringing (Almeida et al. 2002 Fig. 10: ~3 kHz) and where the slit closes first.

    uv run python scripts/woodwind/oboe_reed_shell.py d1 [--scrape short long] [--grid 27 15]
    uv run python scripts/woodwind/oboe_reed_shell.py d2          # the checks on d1's fits

Writes reports/woodwind/oboe/deep_reed/d1.json, d2.json.
"""

from __future__ import annotations

import argparse
import csv
import dataclasses
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tutti.woodwind import double_reed as dr  # noqa: E402
from tutti.woodwind import oboe as ob  # noqa: E402
from tutti.woodwind.air import RHO  # noqa: E402
from tutti.woodwind.depth.reed_shell import Blade, Pair, Shell  # noqa: E402

OUT = ROOT / "reports/woodwind/oboe/deep_reed"
FIG13 = ROOT / "data/datasheets/almeida_2007_fig13.csv"
FIG10 = ROOT / "data/datasheets/almeida_2002_fig10.csv"

LENGTH_M = 25e-3
TIP_W_M = 7.2e-3
TIE_W_M = 5.1e-3
CANE_E_LONG_PA = 20e9  # the fit's start (the MDPI table's 15-25 GPa)
CANE_E_RATIO = 0.1 / 3.1
CANE_RHO = 870.0
EDGE_SHARE = 0.78  # the rails' thickness over the centre line's (0.475 / 0.60, the gouge)
# The centre line's thickness (mm) by distance from the tip (mm). provisional: model knowledge.
# "short": a European scrape, as Almeida's Glotin reed is (the tip, then one slope into the bark
# ~10 mm back); "long": an American scrape (tip, heart, back; oboe_blade.py's SCRAPE_MM).
SCRAPES = {
    "short": ((0.0, 0.10), (1.0, 0.12), (3.0, 0.22), (6.0, 0.40), (10.0, 0.60), (25.0, 0.60)),
    "long": ((0.0, 0.10), (2.0, 0.12), (4.0, 0.33), (7.0, 0.38), (11.0, 0.50), (13.0, 0.60),
             (25.0, 0.60)),
}  # fmt: skip
F_RING_HZ = 3000.0  # Almeida et al. 2002 Fig. 10's ringing after the reed opens (no lips)


@dataclasses.dataclass(frozen=True)
class OboeBlade(Blade):
    """``Blade`` with the oboe's channel and scrape in place of Ewell's bassoon tables."""

    scrape: str = "short"
    edge_share: float = EDGE_SHARE

    def rise(self, x: np.ndarray) -> np.ndarray:
        """Fig. 14's channel as the lens 8 a b / 3, shifted so that the tip's is ``a_tip_m``."""
        xs = np.array(ob.CHANNEL_MM) * 1e-3
        a = 3 * np.array(ob.CHANNEL_MM2) * 1e-6 / (8 * self.half_width(xs))
        return np.interp(np.asarray(x, float), xs, a) - a[0] + self.a_tip_m

    def thickness(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        x = np.atleast_1d(np.asarray(x, float))
        if self.thick_const_m > 0:
            return np.full(x.size, self.thick_const_m)
        tab = np.array(SCRAPES[self.scrape])
        centre = 1e-3 * np.interp(1e3 * x, tab[:, 0], tab[:, 1])
        eta = np.clip(np.atleast_1d(np.asarray(y, float)) / self.half_width(x), -1, 1)
        return centre * (1 - (1 - self.edge_share) * eta**2) * self.thick_scale


def blade(e_long_pa: float, a_tip_m: float, scrape: str = "short", **kw) -> OboeBlade:
    base = {"length_m": LENGTH_M, "tip_w_m": TIP_W_M, "wire_w_m": TIE_W_M,
            "e_ratio": CANE_E_RATIO, "rho": CANE_RHO}  # fmt: skip
    return OboeBlade(a_tip_m=a_tip_m, e_long_pa=e_long_pa, scrape=scrape, **(base | kw))


def pair(bl: OboeBlade, grid: tuple[int, int] = (27, 15)) -> Pair:
    """Both blades; the seams slip in the assembly's bending (as the bassoon rig's)."""
    return Pair(Shell(bl, *grid), Shell(bl, *grid, anti=True, rails_tie=False))


# --- Almeida's measured flow ---------------------------------------------------------------


def fig13(branch: str = "rising") -> tuple[np.ndarray, np.ndarray]:
    """The markers: (p_m - p_r Pa, q m^3/s), sorted by pressure."""
    with FIG13.open(encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["kind"] == "measured" and r["branch"] == branch]
    dp = np.array([float(r["dp_pa"]) for r in rows])
    q = np.array([float(r["q_m3_s"]) for r in rows])
    i = np.argsort(dp)
    return dp[i], q[i]


def binned(dp: np.ndarray, q: np.ndarray, step_pa: float = 1000.0) -> tuple[np.ndarray, np.ndarray]:
    """The markers' mean per pressure bin (they crowd below 4 kPa)."""
    k = np.floor(dp / step_pa).astype(int)
    ks = np.unique(k)
    return (np.array([dp[k == j].mean() for j in ks]), np.array([q[k == j].mean() for j in ks]))


def features(dp: np.ndarray, q: np.ndarray) -> dict:
    """The largest flow (a parabola through the top bins) and the shutting pressure (the falling
    flank's line through 0.7-0.25 of the top, carried to zero flow)."""
    i = int(np.argmax(q))
    sel = slice(max(i - 3, 0), i + 4)
    c = np.polyfit(dp[sel], q[sel], 2)
    p_top = -c[1] / (2 * c[0])
    q_top = float(np.polyval(c, p_top))
    flank = np.flatnonzero((dp > p_top) & (q < 0.7 * q_top) & (q > 0.25 * q_top))
    if flank.size < 2:  # a coarse ladder: the two points that bracket half the top
        k = int(np.flatnonzero((dp > p_top) & (q < 0.5 * q_top))[0])
        flank = np.array([k - 1, k])
    m, b = np.polyfit(dp[flank], q[flank], 1)
    return {"q_top_m3s": q_top, "p_top_pa": float(p_top), "p_shut_pa": float(-b / m)}


def closing(sh: Shell, ps: np.ndarray) -> dict:
    """The slit's area at each pressure on the whole outer face, with the blades' contact; the
    tip's gap across its half width (centre to rail) for the closing's shape."""
    f1 = sh.pressure_load()
    tip = sh.tip_row
    half = tip[len(tip) // 2 :]
    areas, gaps, act = [], [], None
    for p in ps:
        d, act = sh.static_contact(p * f1, act)
        areas.append(sh.slit_area(d))
        gaps.append((2 * np.maximum(sh.rest_gap_half[half] + d[half], 0)).tolist())
    eta = (sh.pts[half, 1] / sh.pts[half[-1], 1]).tolist()
    return {"p_pa": ps.tolist(), "area_m2": areas, "eta": eta, "gap_m": gaps}


def flow_curve(p_c: np.ndarray, area: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """``double_reed``'s flow law at the areas S(p_c): (p_m - p_r, q). Bernoulli at the slit,
    q = S sqrt(2 p_c / rho), the staple's recovery p_m - p_r = p_c (1 - C_P S^2 / S_c^2), never
    more than 1 - RECOVERY_FLOOR of it."""
    q = area * np.sqrt(2 * p_c / RHO)
    share = np.maximum(1 - dr.C_P * area**2 / dr.S_C_M2**2, dr.RECOVERY_FLOOR)
    return p_c * share, q


P_LADDER = np.concatenate([np.linspace(250.0, 6000.0, 12), np.linspace(7000.0, 60000.0, 54)])


def model_curve(sh: Shell, ps: np.ndarray = P_LADDER) -> dict:
    cl = closing(sh, ps)
    dpr, q = flow_curve(ps, np.array(cl["area_m2"]))
    order = np.argsort(dpr)  # the recovery folds the low end: sort for interpolation
    return {"closing": cl, "dp_r_pa": dpr, "q_m3s": q, "order": order}


def fit(scrape: str, grid: tuple[int, int], target: dict, **kw) -> dict:
    """The modulus along the grain and the tip's rise so that the model's flow has the measured
    top and shutting pressure (Newton on the logs, the Jacobian by differences)."""
    x = np.log([CANE_E_LONG_PA, 0.33e-3])

    def resid(v):
        sh = Shell(blade(math.exp(v[0]), math.exp(v[1]), scrape, **kw), *grid)
        mc = model_curve(sh)
        o = mc["order"]
        ft = features(mc["dp_r_pa"][o], mc["q_m3s"][o])
        r = np.array([math.log(ft["q_top_m3s"] / target["q_top_m3s"]),
                      math.log(ft["p_shut_pa"] / target["p_shut_pa"])])  # fmt: skip
        return r, sh, mc, ft

    for _ in range(10):
        r, sh, mc, ft = resid(x)
        if np.max(np.abs(r)) < 3e-3:
            break
        jac = np.zeros((2, 2))
        for j in range(2):
            dx = np.zeros(2)
            dx[j] = 0.05
            jac[:, j] = (resid(x + dx)[0] - r) / 0.05
        x = x - np.linalg.solve(jac, r)
    return {"scrape": scrape, "grid": list(grid), "e_long_gpa": math.exp(x[0]) / 1e9,
            "a_tip_mm": math.exp(x[1]) * 1e3, "resid": r.tolist(), "features": ft, "kw": kw,
            "_sh": sh, "_mc": mc}  # fmt: skip


def measure(sh: Shell) -> dict:
    """The bare reed's small numbers: the area lost per pascal, the modes and which carries the
    slit's answer to pressure."""
    f = sh.pressure_load()
    d = sh.static(f)
    c = -float(sh.area_functional @ d)
    fr, phi = sh.modes(12)
    part = np.array([(sh.area_functional @ phi[:, k]) * (phi[:, k] @ f) for k in range(12)])
    k_reed = int(np.argmax(np.abs(part)))
    return {"compliance_mm2_per_kpa": c * 1e9, "k_s_pa_m2": 1 / c, "modes_hz": fr.tolist(),
            "area_share": (part / part.sum()).tolist(), "reed_mode_hz": float(fr[k_reed]),
            "rest_area_mm2": sh.slit_area(np.zeros(sh.ndof)) * 1e6}  # fmt: skip


def curve_misfit(mc: dict, dp_m: np.ndarray, q_m: np.ndarray) -> dict:
    """The model's flow at the measured bins: rms of the difference re the measured top, the
    largest miss, and the flow left past the shutting pressure."""
    o = mc["order"]
    qi = np.interp(dp_m, mc["dp_r_pa"][o], mc["q_m3s"][o])
    top = q_m.max()
    sel = dp_m < 34e3
    past = dp_m > 38e3
    return {"rms_re_top": float(np.sqrt(np.mean((qi[sel] - q_m[sel]) ** 2)) / top),
            "worst_re_top": float(np.max(np.abs(qi[sel] - q_m[sel])) / top),
            "left_shut_model_l_s": float(qi[past].mean() * 1e3) if past.any() else None,
            "left_shut_measured_l_s": float(q_m[past].mean() * 1e3) if past.any() else None}  # fmt: skip


def ring_hz() -> dict:
    """Fig. 10's unbitten reed: the ringing after each opening (the area's spectrum above the
    playing frequency's first harmonics) and the largest opening."""
    with FIG10.open(encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["kind"] == "unbitten"]
    t = np.array([float(r["t_s"]) for r in rows])
    a = np.array([float(r["area_m2"]) for r in rows])
    return {"area_max_mm2": float(a.max() * 1e6), "span_s": float(t[-1] - t[0]), "n": int(t.size)}


def d1(scrapes: list[str], grid: tuple[int, int]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    dp, q = binned(*fig13("rising"))
    target = features(dp, q)
    print(f"Almeida 2007 Fig. 13, rising: top {target['q_top_m3s'] * 1e3:.3f} l/s at "
          f"{target['p_top_pa'] / 1e3:.1f} kPa, shut at {target['p_shut_pa'] / 1e3:.1f} kPa; "
          f"his fit: k_s {dr.K_S_PA_M2:.3g} Pa/m^2 ({1e9 / dr.K_S_PA_M2:.4f} mm^2/kPa), p_M 35 kPa, "
          f"S0 {dr.P_M_REED_PA / dr.K_S_PA_M2 * 1e6:.2f} mm^2; the ringing ~{F_RING_HZ:.0f} Hz")  # fmt: skip
    cases = [(s, grid, {}) for s in scrapes]
    cases += [(scrapes[0], (41, 21), {})]
    cases += [(scrapes[0], grid, {"e_ratio": 0.1}), (scrapes[0], grid, {"e_ratio": 0.3}),
              (scrapes[0], grid, {"edge_share": 1.0}), (scrapes[0], grid, {"thick_scale": 1.3})]  # fmt: skip
    rows = []
    t0 = time.perf_counter()
    for scrape, g, kw in cases:
        r = fit(scrape, g, target, **kw)
        sh, mc = r.pop("_sh"), r.pop("_mc")
        r |= measure(sh) | curve_misfit(mc, dp, q)
        t = sh.blade.thickness(np.array([0.0, 2e-3, 5e-3, 10e-3]), np.zeros(4))
        r["centre_thickness_mm_at_0_2_5_10"] = (t * 1e3).tolist()
        cl = mc["closing"]
        ar = np.array(cl["area_m2"])
        r["curve"] = {"p_c_pa": cl["p_pa"], "area_mm2": (ar * 1e6).tolist(),
                      "dp_r_pa": mc["dp_r_pa"].tolist(), "q_l_s": (mc["q_m3s"] * 1e3).tolist()}  # fmt: skip
        # where the slit shuts first: the gap across the half width at ~half the shutting pressure
        k = int(np.argmin(np.abs(ar - 0.4 * ar[0])))
        r["gap_at_40pct_um"] = (np.array(cl["gap_m"][k]) * 1e6).round(1).tolist()
        r["eta"] = cl["eta"]
        rows.append(r)
        print(f"  {scrape} {g} {kw}: {time.perf_counter() - t0:.0f} s")
    print("scrape grid    kw                  | E GPa  t(0,2,5,10 mm)        | a_tip mm S0 mm2 | "
          "C mm2/kPa | mode Hz | rms worst (re top) | left shut l/s (meas) | modes Hz (share)")  # fmt: skip
    for r in rows:
        modes = " ".join(f"{f:.0f}({s:+.2f})" for f, s in
                         zip(r["modes_hz"][:5], r["area_share"][:5], strict=True))  # fmt: skip
        print(f"{r['scrape']:5s} {r['grid'][0]}x{r['grid'][1]} {str(r['kw']):20s}| "
              f"{r['e_long_gpa']:5.2f} {' '.join(f'{v:.3f}' for v in r['centre_thickness_mm_at_0_2_5_10'])} | "
              f"{r['a_tip_mm']:.3f}  {r['rest_area_mm2']:.2f}   | {r['compliance_mm2_per_kpa']:.4f}   | "
              f"{r['reed_mode_hz']:.0f}   | {r['rms_re_top']:.3f} {r['worst_re_top']:.3f}       | "
              f"{r['left_shut_model_l_s']:.4f} ({r['left_shut_measured_l_s']:.4f})    | {modes}")  # fmt: skip
    (OUT / "d1.json").write_text(
        json.dumps({"target": target, "rows": rows}, indent=1), encoding="utf-8", newline="\n"
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("d1",))
    ap.add_argument("--scrape", nargs="+", default=["short", "long"])
    ap.add_argument("--grid", nargs=2, type=int, default=[27, 15])
    a = ap.parse_args()
    if a.cmd == "d1":
        d1(a.scrape, tuple(a.grid))


if __name__ == "__main__":
    main()
