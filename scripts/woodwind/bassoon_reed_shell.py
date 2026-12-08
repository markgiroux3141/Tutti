"""The bassoon's deep reed, tier 1 (docs/woodwind/BASSOON_DEEP_REED_PLAN.md): the blade as a shell
(``tutti/woodwind/depth/reed_shell.py``) against Grothe's reed.

``d1``: the linear shell fitted to Grothe's bare reed (Selmer 270M, plastic; his thesis 2014 Table
3.2, Fig. 4.13 model (c)): two unknowns, the along-grain modulus and the thickness field's scale
(Ewell's shape), against two numbers, the reed's resonance (1306 Hz) and its compliance at rest (the
static law's slope, gamma S0 / pM = 1.31 mm^2/kPa); then predicted, not fitted: the blades' pumping
area Sr (26 mm^2, "rough, x 2"), the reed's higher modes, the thickness it implies. The loss factor
is fitted to Qr 4.3. Swept over the unsourced: the ratio across / along the grain, the rails held or
free in plane, the grid.

``d2``: the fitted bare shells closed by a uniform pressure with contact (the blades held off the
mid-plane, an active set): the slit's area against the pressure, Grothe's law's form fitted to it
(S0, pM, gamma against his 8.44 mm^2, 9.5 kPa, 1.47; none of them fitted in d1 but S0, which is the
geometry), and the gap across the tip as it closes (Grothe 2014 Fig. 4.12: from the corners inward).

    uv run python scripts/woodwind/bassoon_reed_shell.py d1      # ~8 min
    uv run python scripts/woodwind/bassoon_reed_shell.py d2      # ~1 min (after d1)

Writes reports/woodwind/bassoon/deep_reed/d1.json, d2.json."""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tutti.woodwind import bassoon_reed as br  # noqa: E402
from tutti.woodwind.depth.reed_shell import Blade, Shell, ewell_fields  # noqa: E402

OUT = ROOT / "reports/woodwind/bassoon/deep_reed"
# Grothe's reed, the bare reed's numbers (bassoon_reed.GROTHE_*: Table 3.2, Fig. 4.13 model (c)).
TARGET_FR_HZ = br.GROTHE_FR_HZ
TARGET_QR = br.GROTHE_QR
TARGET_C = br.GROTHE_GAMMA * br.GROTHE_S0_M2 / br.GROTHE_PM_PA  # m^2 / Pa, the law's slope at rest
TARGET_SR = br.GROTHE_SR_M2
TIP_W = br.GROTHE_W_M  # Table 3.1
# The rest: Ewell's means (blade length tip to collar, collar width; provisional for a plastic reed:
# Grothe's reed's outline is not printed), the tip's rise from S0 (a lens of 8 a b / 3).
_EW = ewell_fields()
LENGTH = _EW["blade_m"]
WIRE_W = _EW["collar_w_m"]
A_TIP = 3 * br.GROTHE_S0_M2 / (8 * 0.5 * TIP_W)
RHO_PLASTIC = 950.0  # provisional: model knowledge (polypropylene 900-950 kg/m^3)
RATIO_PRIOR = 1.9 / 7.5  # Ukshini & Dirckx 2020 Table 2, synthetic reeds (REED_LAB_DESIGN.md 2.2)


def grothe_blade(e_pa: float, scale: float, ratio: float = RATIO_PRIOR) -> Blade:
    return Blade(
        length_m=LENGTH,
        tip_w_m=TIP_W,
        wire_w_m=WIRE_W,
        a_tip_m=A_TIP,
        e_long_pa=e_pa,
        e_ratio=ratio,
        rho=RHO_PLASTIC,
        thick_scale=scale,
    )


def measure(sh: Shell, eta: float | None = None) -> dict:
    """The bare reed's numbers: the whole outer face loaded, the slit's area out."""
    f = sh.pressure_load()
    d = sh.static(f)
    c = -float(sh.area_functional @ d)  # area lost per pascal
    y = -2 * float(d[sh.tip_centre])  # the tip's centre height lost per pascal (both blades)
    sr = -float(sh.volume_functional @ d) / y
    fr, phi = sh.modes(12)
    part = np.array([(sh.area_functional @ phi[:, k]) * (phi[:, k] @ f) for k in range(12)])
    k_reed = int(np.argmax(np.abs(part)))
    out = {
        "compliance_mm2_per_kpa": c * 1e9,
        "sr_mm2": sr * 1e6,
        "modes_hz": fr.tolist(),
        "area_share": (part / part.sum()).tolist(),
        "reed_mode_hz": float(fr[k_reed]),
    }
    if eta is not None:
        hz = np.linspace(300, 4000, 1500)
        h = np.abs(sh.response(f, sh.area_functional, hz, eta))
        i = int(np.argmax(h))
        half = h[i] / math.sqrt(2)
        lo = hz[:i][h[:i] < half]
        hi = hz[i:][h[i:] < half]
        q = hz[i] / (hi[0] - lo[-1]) if lo.size and hi.size else float("nan")
        out.update(peak_hz=float(hz[i]), q=float(q))
    return out


def fit(ratio: float, nx: int, ny: int, rails_hold: bool = False) -> dict:
    """E along and the thickness scale so that the reed mode is 1306 Hz and the compliance 1.31
    mm^2/kPa (Newton on the logs, the Jacobian by differences)."""
    x = np.log([3e9, 1.0])

    def resid(v):
        sh = Shell(
            grothe_blade(math.exp(v[0]), math.exp(v[1]), ratio), nx=nx, ny=ny, rails_hold=rails_hold
        )
        m = measure(sh)
        return (
            np.array(
                [
                    math.log(m["reed_mode_hz"] / TARGET_FR_HZ),
                    math.log(m["compliance_mm2_per_kpa"] * 1e-9 / TARGET_C),
                ]
            ),
            sh,
            m,
        )

    for _ in range(12):
        r, sh, m = resid(x)
        if np.max(np.abs(r)) < 2e-3:
            break
        jac = np.zeros((2, 2))
        for j in range(2):
            dx = np.zeros(2)
            dx[j] = 0.05
            jac[:, j] = (resid(x + dx)[0] - r) / 0.05
        x = x - np.linalg.solve(jac, r)
    e, s = math.exp(x[0]), math.exp(x[1])
    # the loss factor for Qr
    lo_eta, hi_eta = 0.02, 0.8
    for _ in range(18):
        eta = math.sqrt(lo_eta * hi_eta)
        q = measure(sh, eta)["q"]
        if q > TARGET_QR:
            lo_eta = eta
        else:
            hi_eta = eta
    m = measure(sh, eta)
    t = sh.blade.thickness(np.array([1e-3, 4e-3, 8e-3, 20e-3]), np.zeros(4))
    return {
        "ratio": ratio,
        "rails_hold": rails_hold,
        "grid": [nx, ny],
        "e_long_gpa": e / 1e9,
        "e_across_gpa": e * ratio / 1e9,
        "thick_scale": s,
        "centre_thickness_mm_at_1_4_8_20": (t * 1e3).tolist(),
        "eta": eta,
        **m,
    }


def d1() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    print(
        f"Grothe's reed: tip {TIP_W * 1e3:.1f} mm wide, rise {A_TIP * 1e3:.3f} mm (S0 "
        f"{br.GROTHE_S0_M2 * 1e6:.2f} mm^2), blade {LENGTH * 1e3:.1f} mm, collar "
        f"{WIRE_W * 1e3:.2f} mm; targets fr {TARGET_FR_HZ:.0f} Hz, C {TARGET_C * 1e9:.3f} "
        "mm^2/kPa, Qr 4.3; predicted Sr (target 26 mm^2, x 2)"
    )
    rows = []
    t0 = time.perf_counter()
    for nx, ny in ((27, 15), (41, 21), (55, 29)):
        rows.append(fit(RATIO_PRIOR, nx, ny))
        print(f"  grid {nx} x {ny}: {time.perf_counter() - t0:.0f} s")
    for ratio in (0.05, 0.12, 0.5, 1.0):
        rows.append(fit(ratio, 41, 21))
    rows.append(fit(RATIO_PRIOR, 41, 21, rails_hold=True))
    print(f"{time.perf_counter() - t0:.0f} s")
    print(
        "ratio rails grid  | E along / across GPa | scale  t(1,4,8,20 mm) | eta  | mode Hz peak Q "
        "| C mm2/kPa | Sr mm2 | modes Hz (area share)"
    )
    for r in rows:
        modes = " ".join(
            f"{f:.0f}({s:+.2f})"
            for f, s in zip(r["modes_hz"][:6], r["area_share"][:6], strict=True)
        )
        print(
            f"{r['ratio']:.3f} {'held' if r['rails_hold'] else 'free'} "
            f"{r['grid'][0]}x{r['grid'][1]} "
            f"| {r['e_long_gpa']:6.2f} / {r['e_across_gpa']:5.2f} | {r['thick_scale']:.2f} "
            f"{' '.join(f'{v:.2f}' for v in r['centre_thickness_mm_at_1_4_8_20'])} | "
            f"{r['eta']:.2f} | {r['reed_mode_hz']:.0f} {r['peak_hz']:.0f} {r['q']:.1f} | "
            f"{r['compliance_mm2_per_kpa']:.3f} | {r['sr_mm2']:5.1f} | {modes}"
        )
    (OUT / "d1.json").write_text(
        json.dumps({"rows": rows}, indent=1), encoding="utf-8", newline="\n"
    )


def closing(sh: Shell, ps: np.ndarray) -> dict:
    """The slit's area (the tip's gaps, trapezoid across) and the gap across the tip's half
    (centre to rail) at each pressure, with contact."""
    f1 = sh.pressure_load()
    tip = np.flatnonzero(sh.vx_i == 0)
    tip = tip[np.argsort(sh.pts[tip, 1])]
    half = tip[len(tip) // 2 :]
    y = sh.pts[tip, 1]
    areas, gaps, act = [], [], None
    for p in ps:
        d, act = sh.static_contact(p * f1, act)
        gap = 2 * np.maximum(sh.rest_gap_half[tip] + d[tip], 0)
        areas.append(float(np.trapezoid(gap, y)))
        gaps.append((2 * np.maximum(sh.rest_gap_half[half] + d[half], 0)).tolist())
    eta = (sh.pts[half, 1] / sh.pts[half[-1], 1]).tolist()
    return {"p_pa": ps.tolist(), "area_m2": areas, "eta": eta, "gap_m": gaps}


def law_fit(ps: np.ndarray, areas: np.ndarray) -> tuple[float, float, float]:
    from scipy.optimize import curve_fit

    def law(p, s0, pm, g):
        return s0 * np.clip(1 - p / pm, 0, None) ** g

    sel = areas > 0.02 * areas[0]
    popt, _ = curve_fit(law, ps[sel], areas[sel], p0=(areas[0], 8e3, 1.3), maxfev=20000)
    return float(popt[0]), float(popt[1]), float(popt[2])


def d2() -> None:
    rows = json.loads((OUT / "d1.json").read_text(encoding="utf-8"))["rows"]
    ps = np.linspace(0, 14e3, 57)
    out = []
    print(
        "ratio rails | law fit: S0 mm^2  pM kPa  gamma (Grothe 8.44, 9.5, 1.47) | "
        "area at 4 / 6 / 8 kPa "
        "(Grothe's law) | gap / rest at 6 kPa: centre, eta 0.5, 0.8"
    )
    g_law = [
        br.GROTHE_S0_M2 * max(1 - p / br.GROTHE_PM_PA, 0) ** br.GROTHE_GAMMA
        for p in (4e3, 6e3, 8e3)
    ]
    for r in rows:
        if r["grid"] != [41, 21]:
            continue
        sh = Shell(
            grothe_blade(r["e_long_gpa"] * 1e9, r["thick_scale"], r["ratio"]),
            nx=41,
            ny=21,
            rails_hold=r["rails_hold"],
        )
        c = closing(sh, ps)
        a = np.array(c["area_m2"])
        s0, pm, g = law_fit(ps, a)
        at = [float(np.interp(p, ps, a)) for p in (4e3, 6e3, 8e3)]
        i6 = int(np.argmin(np.abs(ps - 6e3)))
        rest = np.array(c["gap_m"][0])
        rel = np.array(c["gap_m"][i6]) / np.where(rest > 0, rest, np.nan)
        e = np.array(c["eta"])
        rel_at = [float(rel[int(np.argmin(np.abs(e - v)))]) for v in (0.0, 0.5, 0.8)]
        out.append(
            {
                "ratio": r["ratio"],
                "rails_hold": r["rails_hold"],
                "law_s0_m2": s0,
                "law_pm_pa": pm,
                "law_gamma": g,
                "rel_gap_6kpa": rel_at,
                **c,
            }
        )
        print(
            f"{r['ratio']:.3f} {'held' if r['rails_hold'] else 'free'} | "
            f"{s0 * 1e6:5.2f} {pm / 1e3:6.2f} "
            f"{g:5.2f} | {' / '.join(f'{v * 1e6:.2f}' for v in at)} ("
            f"{' / '.join(f'{v * 1e6:.2f}' for v in g_law)}) | "
            f"{' '.join(f'{v:.2f}' for v in rel_at)}"
        )
    (OUT / "d2.json").write_text(
        json.dumps({"rows": out}, indent=1), encoding="utf-8", newline="\n"
    )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["d1", "d2"])
    a = ap.parse_args()
    if a.cmd == "d1":
        d1()
    if a.cmd == "d2":
        d2()


if __name__ == "__main__":
    main()
