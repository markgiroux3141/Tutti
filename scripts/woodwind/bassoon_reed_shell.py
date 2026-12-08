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
import dataclasses
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tutti.woodwind import bassoon_reed as br  # noqa: E402
from tutti.woodwind.depth.reed_shell import Blade, Lip, Pair, Shell, ewell_fields  # noqa: E402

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


def grothe_blade(
    e_pa: float, scale: float, ratio: float = RATIO_PRIOR, a_tip: float = A_TIP
) -> Blade:
    return Blade(
        length_m=LENGTH,
        tip_w_m=TIP_W,
        wire_w_m=WIRE_W,
        a_tip_m=a_tip,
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


# ----------------------------------------------------------------------------- the rig (V3)
# Grothe 2014 Sec. 4.3.1, Fig. 4.19: his reed clamped at its tail, one lip pressed on one blade at
# five places x_l, no pressure: the slit height h_inf and the assembly's shift s against the lip
# force. Every curve starts at h0 = 1.37-1.41 mm: the bare reed. (Figs. 4.13-4.16's law, S_inf
# 8.44 / 6.90 mm^2, was measured pre-deflected by the lip, Fig. 4.11's h_inf: Table 3.2 reads
# h_inf = 1 mm, Fig. 4.4's run starts at 0.9 mm. d1 / d2 took it for the bare reed.)
FIG419 = ROOT / "data/datasheets/grothe_2014_fig4_19_lip_force.csv"
FIG420 = ROOT / "data/datasheets/grothe_2014_fig4_20_lipped_params.csv"
LIP_X_M = tuple(x * 1e-3 for x in br.LIP_POS_MM)
# The lip's contact along the blade: Fig. 3.7's lip module is a cylinder ~13 mm across (read from
# the drawing's 173 mm dimension), across the blade's width; a soft cylinder pressed 0.5-2 mm
# touches over 2 sqrt(2 R c) = 5-10 mm (provisional: model knowledge, swept). Its pressure uniform
# over the contact (a glycerin-filled balloon, Sec. 3.3.3).
LIP_LEN_M = 8e-3


def _um(x_m: float) -> int:
    return round(x_m * 1e6)


def fig419() -> dict[tuple[str, int], tuple[np.ndarray, np.ndarray]]:
    """(panel 'h' / 's' / 'line', x_l in um) -> (force N, value m), sorted by force."""
    import csv

    raw: dict[tuple[str, int], list[tuple[float, float]]] = {}
    with FIG419.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            key = (r["panel"] if r["series"] == "meas" else "line", _um(float(r["x_l_mm"]) * 1e-3))
            raw.setdefault(key, []).append((float(r["f_n"]), float(r["value_mm"]) * 1e-3))
    return {k: tuple(np.array(c) for c in zip(*sorted(v), strict=True)) for k, v in raw.items()}


def _h0_bare() -> float:
    d = fig419()
    return float(np.mean([d[("h", _um(x))][1][0] for x in LIP_X_M]))


H0_BARE = _h0_bare()  # Fig. 4.19 (b): the slit at F = 0, the five curves' mean (1.39 mm)
A_TIP_BARE = H0_BARE / 2


def k0_meas(x_l: float, drop_m: float = 0.25e-3) -> float:
    """Fig. 4.19 (b)'s initial slit stiffness at x_l (N/m): a line through the points within
    ``drop_m`` of h0."""
    f, h = fig419()[("h", _um(x_l))]
    sel = h > h[0] - drop_m
    return -1.0 / float(np.polyfit(f[sel], h[sel], 1)[0])


def lip_patch(sh: Shell, x_l: float, length: float = LIP_LEN_M) -> np.ndarray:
    """1 N spread uniformly over the strip |x - x_l| <= length / 2, the blade's full width."""
    f = sh.pressure_load(lambda x, y: 1.0 if abs(x - x_l) <= length / 2 else 0.0)
    return f / sh.load_area(f)


def reed_mode_hz(sh: Shell) -> float:
    fr, phi = sh.modes(8)
    f = sh.pressure_load()
    part = np.array([(sh.area_functional @ phi[:, k]) * (phi[:, k] @ f) for k in range(8)])
    return float(fr[int(np.argmax(np.abs(part)))])


def slit_k(sh: Shell, f1: np.ndarray) -> float:
    """The rig's slit stiffness (N/m): one lip's force F on one blade is F / 2 on each in the
    symmetric part (it narrows the slit by twice the blade's w) and F / 2 in the antisymmetric
    part (the shift): dh = 2 w(F / 2) = w(F)."""
    return 1.0 / -float(sh.static(f1)[sh.tip_centre])


def rig_fit(
    ratio: float, rails_hold: bool, length: float, x_fit: float, nx: int = 41, ny: int = 21
) -> dict:
    """E along and the thickness scale for the bare reed at h0 (Fig. 4.19 (b)): the reed mode at
    1306 Hz (Table 3.2, the free blades on the impedance head) and the slit stiffness at x_fit
    Fig. 4.19 (b)'s initial one. K is linear in E: E from the frequency at each scale, the scale
    by the secant on logs."""
    e0 = 1e9
    target = k0_meas(x_fit)

    def at(log_s: float) -> tuple[float, float, Shell]:
        sh = Shell(grothe_blade(e0, math.exp(log_s), ratio, A_TIP_BARE), nx, ny, rails_hold)
        e = e0 * (TARGET_FR_HZ / reed_mode_hz(sh)) ** 2
        return e, slit_k(sh, lip_patch(sh, x_fit, length)) * e / e0, sh

    xs = [math.log(1.0), math.log(1.6)]
    rs = [math.log(at(x)[1] / target) for x in xs]
    for _ in range(12):
        x_new = xs[-1] - rs[-1] * (xs[-1] - xs[-2]) / (rs[-1] - rs[-2])
        xs.append(x_new)
        rs.append(math.log(at(x_new)[1] / target))
        if abs(rs[-1]) < 2e-3:
            break
    e, _, _ = at(xs[-1])
    return {
        "ratio": ratio,
        "rails_hold": rails_hold,
        "lip_len_mm": length * 1e3,
        "x_fit_mm": x_fit * 1e3,
        "e_long_gpa": e / 1e9,
        "thick_scale": math.exp(xs[-1]),
        "grid": [nx, ny],
    }


def rig_shell(r: dict, anti: bool = False, tie: bool = True) -> Shell:
    bl = grothe_blade(r["e_long_gpa"] * 1e9, r["thick_scale"], r["ratio"], A_TIP_BARE)
    return Shell(bl, *r["grid"], rails_hold=r["rails_hold"], anti=anti, rails_tie=tie)


def rig_curve(sh: Shell, x_l: float, length: float, forces: np.ndarray) -> np.ndarray:
    """The slit height at the tip's centre under the rig's lip force F (F / 2 on the blade in the
    symmetric part), with contact."""
    f1 = lip_patch(sh, x_l, length)
    h, act = [], None
    a_c = float(sh.rest_gap_half[sh.tip_centre])
    for F in forces:
        d, act = sh.static_contact(0.5 * F * f1, act)
        h.append(2 * (a_c + float(d[sh.tip_centre])))
    return np.array(h)


def rig_predict(r: dict) -> dict:
    """Fig. 4.19 from a fitted shell: the initial slit stiffness at the five places, the curves
    h(F) with contact (rms against the points, the force that closes the slit to 0.03 mm), the
    assembly's stiffness F / s (tied and slipping seams; clamped at the wire, Grothe's rig at the
    reed's tail: the tube's own bending is missing, so ours is an upper bound), the bare reed's
    compliance to a uniform pressure and the reed mode."""
    data = fig419()
    sh = rig_shell(r)
    out = {
        "reed_mode_hz": reed_mode_hz(sh),
        "bare_c_mm2_per_kpa": -float(sh.area_functional @ sh.static(sh.pressure_load())) * 1e9,
        "places": [],
    }
    anti = {t: rig_shell(r, anti=True, tie=t) for t in (True, False)}
    L = r["lip_len_mm"] * 1e-3
    for x in LIP_X_M:
        f1 = lip_patch(sh, x, L)
        fd, hd = data[("h", _um(x))]
        F = np.linspace(0, fd.max() * 1.3, 40)
        hm = rig_curve(sh, x, L, F)
        hm_at = np.interp(fd, F, hm)
        closed = F[hm < 0.03e-3]
        line = data[("line", _um(x))]
        k_asm_meas = float(line[0][-1] / line[1][-1])
        k_asm = {
            ("tied" if t else "slip"): 2 / -float(a.static(lip_patch(a, x, L))[a.tip_centre])
            for t, a in anti.items()
        }
        out["places"].append(
            {
                "x_l_mm": x * 1e3,
                "k0_meas_n_mm": k0_meas(x) / 1e3,
                "k0_model_n_mm": slit_k(sh, f1) / 1e3,
                "rms_h_mm": float(np.sqrt(np.mean((hm_at - hd) ** 2))) * 1e3,
                "f_close_meas_n": float(fd[hd < 0.03e-3][0]) if np.any(hd < 0.03e-3) else None,
                "f_close_model_n": float(closed[0]) if closed.size else None,
                "h_at_half_meas_mm": float(np.interp(0.5 * fd.max(), fd, hd)) * 1e3,
                "h_at_half_model_mm": float(np.interp(0.5 * fd.max(), F, hm)) * 1e3,
                "k_asm_meas_n_mm": k_asm_meas / 1e3,
                "k_asm_tied_n_mm": k_asm["tied"] / 1e3,
                "k_asm_slip_n_mm": k_asm["slip"] / 1e3,
                "curve_f_n": F.tolist(),
                "curve_h_mm": (hm * 1e3).tolist(),
            }
        )
    return out


def rig() -> None:
    """Fit the bare shell to 1306 Hz and Fig. 4.19 (b)'s initial stiffness at one lip place;
    predict the rest of Fig. 4.19. Swept: the place fitted, the lip's length, the grain's ratio,
    the rails held."""
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"bare reed: h0 {H0_BARE * 1e3:.3f} mm (Fig. 4.19 b), a_tip {A_TIP_BARE * 1e3:.3f} mm, "
          f"S0 as a lens {8 * A_TIP_BARE * TIP_W / 2 / 3 * 1e6:.2f} mm^2")  # fmt: skip
    cases = [(RATIO_PRIOR, False, LIP_LEN_M, 10.75e-3)]
    cases += [(RATIO_PRIOR, False, LIP_LEN_M, x) for x in (7e-3, 12e-3)]
    cases += [(RATIO_PRIOR, False, L, 10.75e-3) for L in (5e-3, 11e-3)]
    cases += [(q, False, LIP_LEN_M, 10.75e-3) for q in (0.05, 1.0)]
    cases += [(RATIO_PRIOR, True, LIP_LEN_M, 10.75e-3)]
    rows = []
    t0 = time.perf_counter()
    for c in cases:
        r = rig_fit(*c)
        r.update(rig_predict(r))
        rows.append(r)
        print(f"  {time.perf_counter() - t0:.0f} s")
        print(
            f"ratio {r['ratio']:.2f} {'held' if r['rails_hold'] else 'free'} "
            f"lip {r['lip_len_mm']:.0f}"
            f" mm fit at {r['x_fit_mm']:.2f}: E {r['e_long_gpa']:.2f} GPa, scale "
            f"{r['thick_scale']:.2f}, mode {r['reed_mode_hz']:.0f} Hz, bare C "
            f"{r['bare_c_mm2_per_kpa']:.2f} mm^2/kPa"
        )
        print("   x_l | k0 meas model N/mm | h rms mm | F close meas model N | h(F/2) meas model "
              "| F/s meas, tied, slip N/mm")  # fmt: skip
        for p in r["places"]:
            fc = p["f_close_model_n"]
            fm = p["f_close_meas_n"]
            print(
                f"  {p['x_l_mm']:5.2f} | {p['k0_meas_n_mm']:5.2f} {p['k0_model_n_mm']:5.2f} | "
                f"{p['rms_h_mm']:.3f} | {fm if fm is None else round(fm, 2)} "
                f"{fc if fc is None else round(fc, 2)} | {p['h_at_half_meas_mm']:.2f} "
                f"{p['h_at_half_model_mm']:.2f} | {p['k_asm_meas_n_mm']:.2f} "
                f"{p['k_asm_tied_n_mm']:.2f} {p['k_asm_slip_n_mm']:.2f}"
            )
    (OUT / "rig.json").write_text(json.dumps({"rows": rows}, indent=1), encoding="utf-8",
                                  newline="\n")  # fmt: skip


# The rig's reed itself (Grothe 2014 p. 62, "a synthetic bassoon reed (Selmer Premium Plastic
# Medium 270M) used in this study", veneer caliper): the channel 14.4 mm wide and 1.6 mm high at
# the tip, 7.2 and 4.4 mm at the first wire 26.5 mm behind, both linear between. The tip's height
# is Fig. 4.19's optical 1.39 mm here (the reed in the rig); the caliper's 1.6 mm kept as the
# slope's start.
SELMER = {"length_m": 26.5e-3, "tip_w_m": 14.4e-3, "wire_w_m": 7.2e-3,
          "rise_slope": (4.4e-3 - 1.6e-3) / 2 / 26.5e-3}  # fmt: skip
LIP_R_M = 6.5e-3  # Fig. 3.7: the lip a cylinder ~13 mm across (read from the drawing's scale)


def rig_blade(e_pa: float, scale: float, ratio: float, geom: str) -> Blade:
    if geom == "ewell":
        return grothe_blade(e_pa, scale, ratio, A_TIP_BARE)
    return Blade(a_tip_m=A_TIP_BARE, e_long_pa=e_pa, e_ratio=ratio, rho=RHO_PLASTIC,
                 thick_scale=scale, **SELMER)  # fmt: skip


def rig_pair(bl: Blade, grid: tuple[int, int]) -> Pair:
    """The rig's reed: the seams slip (Fig. 4.19 (a), the rig sweep: tied seams are 5 x stiffer
    than the measured assembly)."""
    return Pair(Shell(bl, *grid), Shell(bl, *grid, anti=True, rails_tie=False))


def press(pair: Pair, lip: Lip, f_stop: float, n: int = 30, h_stop: float = 0.02e-3) -> dict:
    """The rig's lip pressed in (displacement control, no pressure) until its force reaches
    f_stop or the slit closes: the curves F, h, s, contact area."""
    f0 = np.zeros(pair.sym.ndof)
    z0 = pair.sym.lip_touch(lip)
    # the press's depth for f_stop, guessed from a small step's stiffness
    st = pair.solve(f0, [(lip, z0 - 0.05e-3)])
    depth = 0.05e-3 * max(f_stop / max(st["lip_n"][0], 1e-6), 1.0) ** 0.75
    out = {"f_n": [0.0], "h_m": [2 * A_TIP_BARE], "s_m": [0.0], "area_m2": [0.0]}
    st = None
    for dz in np.linspace(0, depth * 1.6, n + 1)[1:]:
        st = pair.solve(f0, [(lip, z0 - dz)], st)
        out["f_n"].append(st["lip_n"][0])
        out["h_m"].append(st["h_m"])
        out["s_m"].append(st["shift_m"])
        out["area_m2"].append(st["lip_area_m2"][0])
        if st["lip_n"][0] > f_stop or st["h_m"] < h_stop:
            break
    return {k: np.array(v) for k, v in out.items()}


def f_at_drop(curve: dict, drop_m: float = 0.25e-3) -> float:
    """The lip force that narrows the slit by drop_m."""
    h = curve["h_m"]
    return float(np.interp(-(h[0] - drop_m), -h, curve["f_n"]))


def rig2_fit(ratio: float, geom: str, k_lip: float, grid: tuple[int, int], x_fit: float) -> dict:
    """E along (1306 Hz) and the thickness scale so that the rig's force at a 0.25 mm narrowing
    at x_fit is Fig. 4.19 (b)'s (the cushion lip; secant on the log scale)."""
    fd, hd = fig419()[("h", _um(x_fit))]
    target = float(np.interp(-(hd[0] - 0.25e-3), -hd, fd))
    e0 = 1e9
    lip = Lip(x_fit, LIP_R_M, k_lip)

    def at(log_s: float) -> tuple[float, float]:
        bl = rig_blade(e0, math.exp(log_s), ratio, geom)
        sh = Shell(bl, *grid)
        e = e0 * (TARGET_FR_HZ / reed_mode_hz(sh)) ** 2
        pair = rig_pair(dataclasses.replace(bl, e_long_pa=e), grid)
        return e, f_at_drop(press(pair, lip, 3 * target, n=12, h_stop=hd[0] - 0.35e-3))

    xs = [0.0, math.log(1.5)]
    rs = [math.log(at(x)[1] / target) for x in xs]
    for _ in range(10):
        xs.append(xs[-1] - rs[-1] * (xs[-1] - xs[-2]) / (rs[-1] - rs[-2]))
        rs.append(math.log(at(xs[-1])[1] / target))
        if abs(rs[-1]) < 5e-3:
            break
    e, _ = at(xs[-1])
    return {"ratio": ratio, "geom": geom, "k_lip_pa_m": k_lip, "grid": list(grid),
            "x_fit_mm": x_fit * 1e3, "e_long_gpa": e / 1e9,
            "thick_scale": math.exp(xs[-1])}  # fmt: skip


def rig2_predict(r: dict) -> dict:
    data = fig419()
    bl = rig_blade(r["e_long_gpa"] * 1e9, r["thick_scale"], r["ratio"], r["geom"])
    pair = rig_pair(bl, tuple(r["grid"]))
    places = []
    for x in LIP_X_M:
        fd, hd = data[("h", _um(x))]
        fs, sd = data[("s", _um(x))]
        c = press(pair, Lip(x, LIP_R_M, r["k_lip_pa_m"]), 1.25 * fd.max())
        hm = np.interp(fd, c["f_n"], c["h_m"], right=np.nan)
        ok = np.isfinite(hm)
        sm = np.interp(fs, c["f_n"], -c["s_m"], right=np.nan)
        oks = np.isfinite(sm)
        closed = c["f_n"][c["h_m"] < 0.03e-3]
        places.append(
            {
                "x_l_mm": x * 1e3,
                "rms_h_mm": float(np.sqrt(np.mean((hm[ok] - hd[ok]) ** 2))) * 1e3,
                "rms_s_mm": float(np.sqrt(np.mean((sm[oks] - sd[oks]) ** 2))) * 1e3,
                "f_close_meas_n": float(fd[hd < 0.03e-3][0]) if np.any(hd < 0.03e-3) else None,
                "f_close_model_n": float(closed[0]) if closed.size else None,
                "k_init_meas": 0.25e-3 / float(np.interp(-(hd[0] - 0.25e-3), -hd, fd)),
                "f_drop_meas": float(np.interp(-(hd[0] - 0.25e-3), -hd, fd)),
                "f_drop_model": f_at_drop(c),
                "h_at_f": [[float(F), float(np.interp(F, fd, hd)) * 1e3,
                            float(np.interp(F, c["f_n"], c["h_m"], right=np.nan)) * 1e3]
                           for F in (0.25 * fd.max(), 0.5 * fd.max(), 0.75 * fd.max())],
                "curve": {k: v.tolist() for k, v in c.items()},
            }
        )  # fmt: skip
    return {"reed_mode_hz": reed_mode_hz(pair.sym), "places": places}


def rig2(grid: tuple[int, int], cases: list[tuple[float, str, float]]) -> None:
    """The rig with the cushion lip, the reed's own outline (Grothe p. 62) or Ewell's, the
    grain's ratio: fit at 10.75 mm, predict Fig. 4.19 (b) at five places and (a)."""
    rows = []
    t0 = time.perf_counter()
    for ratio, geom, k in cases:
        r = rig2_fit(ratio, geom, k, grid, 10.75e-3)
        r.update(rig2_predict(r))
        rows.append(r)
        print(f"{time.perf_counter() - t0:.0f} s: ratio {ratio:.2f} {geom} k_lip {k:.0e} Pa/m: "
              f"E {r['e_long_gpa']:.2f} GPa, scale {r['thick_scale']:.2f}")  # fmt: skip
        print("   x_l | F(dh 0.25) meas model | h at 1/4, 1/2, 3/4 of F max: meas / model mm | "
              "F close meas model | rms h, s mm")  # fmt: skip
        for p in r["places"]:
            hs = "  ".join(f"{m:.2f}/{v:.2f}" for _, m, v in p["h_at_f"])
            print(f"  {p['x_l_mm']:5.2f} | {p['f_drop_meas']:.2f} {p['f_drop_model']:.2f} | {hs} | "
                  f"{p['f_close_meas_n']} {p['f_close_model_n']} | {p['rms_h_mm']:.3f} "
                  f"{p['rms_s_mm']:.3f}")  # fmt: skip
    path = OUT / "rig2.json"
    old = json.loads(path.read_text(encoding="utf-8"))["rows"] if path.exists() else []
    path.write_text(json.dumps({"rows": old + rows}, indent=1), encoding="utf-8", newline="\n")


def fig420() -> dict[str, list[tuple[float, float, float, str]]]:
    """param -> [(x_l m, h_inf m, value, branch)] (S_inf m^2, pM Pa, kappa, alpha)."""
    import csv

    unit = {"s_inf_mm2": 1e-6, "pm_kpa": 1e3, "kappa": 1.0, "alpha": 1.0}
    out: dict[str, list] = {}
    with FIG420.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out.setdefault(r["param"], []).append(
                (float(r["x_l_mm"]) * 1e-3, float(r["h_inf_mm"]) * 1e-3,
                 float(r["value"]) * unit[r["param"]], r["branch"])
            )  # fmt: skip
    return out


def set_h_inf(pair: Pair, lip: Lip, h_inf: float) -> tuple[float, dict]:
    """The lip's height that presses the slit to h_inf (no pressure), by the secant on h(z)."""
    f0 = np.zeros(pair.sym.ndof)
    z0 = pair.sym.lip_touch(lip)
    if h_inf >= 2 * A_TIP_BARE:
        return z0, pair.solve(f0, [(lip, z0)])
    hi, h_hi = z0, 2 * A_TIP_BARE  # the bracket: h above the target at hi, below at lo
    lo, h_lo = None, None
    z, st = z0 - 0.3e-3, None
    for _ in range(60):
        st = pair.solve(f0, [(lip, z)], st)
        h = st["h_m"]
        if abs(h - h_inf) < 2e-6:
            return z, st
        if h > h_inf:
            hi, h_hi = z, h
        else:
            lo, h_lo = z, h
        if lo is None:  # press further until the slit passes the target
            z = hi - 2 * (z0 - hi) - 0.3e-3
            continue
        z = hi + (h_inf - h_hi) * (lo - hi) / (h_lo - h_hi)  # inside the bracket
        if not (min(lo, hi) < z < max(lo, hi)) or h_lo <= 0:
            z = 0.5 * (lo + hi)
    raise RuntimeError("h_inf not reached")


def lipped_closing(pair: Pair, lip: Lip | None, h_inf: float, dps: np.ndarray) -> dict:
    """Grothe Sec. 4.3.2's run: the lip pressed to h_inf and held there, the pressure difference
    raised over the whole outer face (his artificial mouth's housing holds the reed; the lip
    doesn't seal); the slit's area, height and the lip's force at each step."""
    fp = pair.sym.pressure_load()
    if lip is None:
        z, st = 0.0, None
        lips = []
    else:
        z, st = set_h_inf(pair, lip, h_inf)
        lips = [(lip, z)]
    out = {"dp_pa": [], "area_m2": [], "h_m": [], "lip_n": []}
    for dp in dps:
        st = pair.solve(dp * fp, lips, st)
        out["dp_pa"].append(float(dp))
        out["area_m2"].append(st["slit_area_m2"])
        out["h_m"].append(st["h_m"])
        out["lip_n"].append(st["lip_n"][0] if lips else 0.0)
    return {k: np.array(v) for k, v in out.items()}


def grothe_law_fit(dps: np.ndarray, areas: np.ndarray, floor_m2: float = 0.2e-6) -> tuple:
    """Eq. 4.20c, S = S_inf (1 - dp / pM)^kappa, fitted to the areas Grothe's camera could see
    (above ~0.2 mm^2, p. 80): (S_inf, pM, kappa)."""
    from scipy.optimize import curve_fit

    def law(p, s0, pm, g):
        return s0 * np.clip(1 - p / pm, 0, None) ** g

    sel = areas > floor_m2
    p0 = (areas[0], dps[sel][-1] * 1.2, 1.4)
    popt, _ = curve_fit(law, dps[sel], areas[sel], p0=p0, maxfev=20000)
    return tuple(float(v) for v in popt)


def lipped(
    grid: tuple[int, int],
    k_lip: float = 1e8,
    places: tuple = (7e-3, 10.75e-3),
    ratio: float = RATIO_PRIOR,
) -> None:
    """V1 / V3 on the rig's fitted reed (rig2: the reed's outline, ratio 0.25, the cushion lip
    k_lip): Fig. 4.20's law against h_inf at the lip places, Fig. 4.21's lip force fall, and
    the bare reed's law. Nothing fitted here."""
    rows = json.loads((OUT / "rig2.json").read_text(encoding="utf-8"))["rows"]
    r = next(
        x for x in rows
        if x["geom"] == "selmer" and abs(x["ratio"] - ratio) < 1e-3
        and x["k_lip_pa_m"] == k_lip and x["grid"] == list(grid)
    )  # fmt: skip
    bl = rig_blade(r["e_long_gpa"] * 1e9, r["thick_scale"], r["ratio"], r["geom"])
    pair = rig_pair(bl, grid)
    data = fig420()
    dps = np.arange(0, 16.01e3, 250.0)
    out = []
    t0 = time.perf_counter()
    c = lipped_closing(pair, None, 2 * A_TIP_BARE, dps)
    s0, pm, g = grothe_law_fit(dps, c["area_m2"])
    print(f"bare: S0 {s0 * 1e6:.2f} mm^2, pM {pm / 1e3:.2f} kPa, kappa {g:.2f} "
          f"(Fig. 4.20's lines at h0: pM {9.41 * H0_BARE * 1e3:.1f}, "
          f"S {9.03 * H0_BARE * 1e3:.1f})")  # fmt: skip
    out.append({"x_l_mm": None, "h_inf_mm": H0_BARE * 1e3, "s_inf_mm2": s0 * 1e6,
                "pm_kpa": pm / 1e3, "kappa": g,
                **{k: v.tolist() for k, v in c.items()}})  # fmt: skip
    print("x_l   h_inf | S_inf mm^2 (Fig. 4.20 near) | pM kPa (near) | kappa (near) | lip dF/dp "
          "mm^2 (Fig. 4.21: 60-100) | lip N at 0")  # fmt: skip
    for x in places:
        lip = Lip(x, LIP_R_M, r["k_lip_pa_m"])
        for h in (0.3e-3, 0.6e-3, 0.9e-3, 1.2e-3):
            c = lipped_closing(pair, lip, h, dps)
            s0, pm, g = grothe_law_fit(dps, c["area_m2"])
            near = {
                k: float(np.median([v for xl, hh, v, _ in data[k]
                                    if abs(hh - h) < 0.12e-3 and abs(xl - x) < 1.4e-3] or [np.nan]))
                for k in ("s_inf_mm2", "pm_kpa", "kappa")
            }  # fmt: skip
            sel = (c["dp_pa"] > 2e3) & (c["dp_pa"] < 8e3) & (c["lip_n"] > 0)
            slope = -np.polyfit(c["dp_pa"][sel], c["lip_n"][sel], 1)[0] if sel.sum() > 3 else 0
            print(f"{x * 1e3:5.2f} {h * 1e3:.1f} | {s0 * 1e6:5.2f} "
                  f"({near['s_inf_mm2'] * 1e6:5.2f}) | {pm / 1e3:5.2f} "
                  f"({near['pm_kpa'] / 1e3:5.2f}) | {g:.2f} ({near['kappa']:.2f}) "
                  f"| {slope * 1e6:5.0f} | {c['lip_n'][0]:.2f}   "
                  f"[{time.perf_counter() - t0:.0f} s]")  # fmt: skip
            out.append({"x_l_mm": x * 1e3, "h_inf_mm": h * 1e3, "s_inf_mm2": s0 * 1e6,
                        "pm_kpa": pm / 1e3, "kappa": g, "lip_slope_mm2": slope * 1e6,
                        "near": near, **{k: v.tolist() for k, v in c.items()}})  # fmt: skip
    path = OUT / "lipped.json"
    old = json.loads(path.read_text(encoding="utf-8"))["runs"] if path.exists() else []
    old = [x for x in old if x["reed"] != r]
    path.write_text(json.dumps({"runs": old + [{"reed": r, "rows": out}]}, indent=1),
                    encoding="utf-8", newline="\n")  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["d1", "d2", "rig", "rig2", "lipped"])
    ap.add_argument("--grid", type=int, nargs=2, default=(27, 15))
    ap.add_argument("--ratios", type=float, nargs="+", default=[RATIO_PRIOR, 1.0])
    ap.add_argument("--geoms", nargs="+", default=["selmer"])
    ap.add_argument("--k-lip", type=float, nargs="+", default=[1e8])
    ap.add_argument("--places", type=float, nargs="+", default=[7.0, 10.75], help="mm")
    a = ap.parse_args()
    if a.cmd == "d1":
        d1()
    if a.cmd == "d2":
        d2()
    if a.cmd == "rig":
        rig()
    if a.cmd == "rig2":
        cases = [(q, g, k) for g in a.geoms for q in a.ratios for k in a.k_lip]
        rig2(tuple(a.grid), cases)
    if a.cmd == "lipped":
        lipped(tuple(a.grid), a.k_lip[0], tuple(x * 1e-3 for x in a.places), a.ratios[0])


if __name__ == "__main__":
    main()
