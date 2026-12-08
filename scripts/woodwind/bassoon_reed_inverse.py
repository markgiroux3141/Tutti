"""The reed lab's inverse (docs/woodwind/REED_LAB_SUMMARY.md decision 4, the user 2026-12-07: make
the magic wall's force plausible physics): what force must act on our reed for it to move as the
real pp reed does?

The real pp's motion is the hand of God's (reports/woodwind/bassoon/pp/god.json, decision 10 (a)):
the flow and mouthpiece pressure per harmonic implied by TinySOL's pp / ff ratio, for C#2, D2, E2,
G2, C#3, and the opening from Bernoulli inverted at Bn1's pp breath. Put into our reed's own
equation (bassoon_reed.simulate: S'' + g S' = -(w^2 / k)(dp - pM el(S) - F), the reed under main
pp's lips, ``embouchure(lip_n)``), the missing pressure is

    F = dp - pM el(S) + (k / w^2)(S'' + g S')        (Pa, > 0 pushes the blades apart)

Three phase guesses for the real pp ('ratio': main pp's flow phases, 'ratio_tphase': TinySOL's
radiated phases less our transfer, 'abs': TinySOL's pp through our transfer) and the control 'own'
(main pp's own flow, which must give F ~ 0 wherever the reed is open: the inverse's own error).

What F says about the mechanism:

- **The work it does on the reed per cycle**, W = closed integral of F dS (in pM S0): zero for a
  force of the opening alone (the wall, a lip's static push), negative for a loss (friction,
  squeezed air, damping), positive for a source.
- **Near closure**: the reed's opening at the cycle's smallest against our lips' static law at the
  same drop, and against Grothe's measured bare-reed tail (Fig. 4.16 on Fig. 4.15's law); and the
  same with the law refitted to the cycle's upper part.
- **Fits** of F by least squares on the open samples, each with the embouchure's freedom (a constant
  and pM (S / S0)^(2/3): any other S0', pM' of the same law, i.e. another lip force): + a wall
  (S0 / S)^3, + squeezed air dS/dt / S^3, + Coulomb friction sign(dS/dt), + damping dS/dt, + a mass
  d2S/dt2, + mass and damping. The share of F's variance each explains, and its coefficient.
- **The coefficients against the physics**: the squeeze film's Reynolds coefficient for a strip of
  length L between parallel blades (mu L^2 (w / 1.5)^2, S = 2/3 w h), Grothe's ~1 kPa of static
  hysteresis (thesis Sec. 4.2) for friction.

    uv run python scripts/woodwind/bassoon_reed_inverse.py            # seconds
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from tutti.woodwind import bassoon_reed as br  # noqa: E402
from tutti.woodwind.air import AIR_VISCOSITY, RHO  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
GOD = ROOT / "reports/woodwind/bassoon/pp/god.json"
OUT = ROOT / "reports/woodwind/bassoon/reed_lab"
IMPLIED = OUT / "inverse_implied.json"  # the hand of God's harmonics (B3's main run of 2026-12-06)
GROTHE_FLOW = ROOT / "data/datasheets/grothe_2014_fig4_16_flow.csv"
# Grothe 2014 Fig. 4.15's fit to his bare reed's optical area (the law Fig. 4.16's model uses)
G415_S_M2, G415_PM_PA, G415_KAPPA = 6.90e-6, 8.66e3, 1.48
# Grothe 2014 Fig. 4.22 (a), (c): the lipped reed's flow and lip force, lip at 10.75 mm
LIPPED_FLOW = ROOT / "data/datasheets/grothe_2014_fig4_22_lipped_flow.csv"
# Grothe 2014 Eq. 4.29: the residual flow through the shut reed, any embouchure (m^3/s, dp in Pa)
QRES_SLOPE, QRES_0 = 1.138e-9, 0.289e-5
# Grothe 2014 p. 85 (Fig. 4.20 (b)): the lipped reed's closing pressure is higher under rising
# pressure than under falling, by "approximately 1 kPa" for any embouchure ("possibly due to
# friction between the lateral contact areas of the reed blades"); his fit (Tables 4.1-4.2, our
# law) matches the falling branch, Fig. 4.22, to 3-12 ml/s
HYST_DPM_PA = 1000.0
N_PER = 4096  # samples per period
F_MAX_HZ = 5000.0  # the hand of God's harmonics stop here
OPEN_REL = 0.03  # samples with S below this x S0 are left out of the fits (contact)
VARIANTS = ("own", "ratio", "ratio_tphase", "abs")
# The friction's smoothing: tanh(dS/dt / eps), eps this share of the cycle's peak speed
FRICTION_EPS = 0.05


def implied_all() -> list[dict]:
    """The hand of God's implied harmonics, rebuilt from B3's main run (god.json keeps only their
    measures); checked against god.json's measures. Cached in IMPLIED (minutes to rebuild)."""
    if IMPLIED.exists():
        return json.loads(IMPLIED.read_text(encoding="utf-8"))
    import bassoon_pp_god as god_mod

    from tutti.woodwind import bassoon as bn

    kept = {r["note"]: r for r in json.loads(GOD.read_text(encoding="utf-8"))["implied"]}
    out = []
    for note in bn.FIRST_REGISTER:
        if note not in kept:
            continue
        d = god_mod.implied(note)
        for var, mm in kept[note]["measures"].items():
            assert abs(d["measures"][var]["s_min_rel"] - mm["s_min_rel"]) < 1e-6, (note, var)
        out.append(d)
    IMPLIED.write_text(json.dumps(out), encoding="utf-8")
    return out


def series(c: np.ndarray, f0: float, t: np.ndarray, mean: float) -> np.ndarray:
    k = np.arange(1, c.size + 1)[:, None]
    return mean + np.real(c[:, None] * np.exp(2j * np.pi * k * f0 * t[None, :])).sum(axis=0)


def periodic_derivs(x: np.ndarray, f0: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """x low-passed to F_MAX_HZ (a cosine taper from 0.8 of it) and its first two derivatives."""
    n = x.size
    xf = np.fft.rfft(x)
    f = np.arange(xf.size) * f0
    taper = np.clip((F_MAX_HZ - f) / (0.2 * F_MAX_HZ), 0.0, 1.0)
    taper = 0.5 - 0.5 * np.cos(np.pi * taper)
    xf *= taper
    jw = 2j * np.pi * f
    return (np.fft.irfft(xf, n), np.fft.irfft(jw * xf, n), np.fft.irfft(jw * jw * xf, n))


def trajectory(d: dict, var: str) -> dict:
    """One period of the implied motion and the missing force."""
    f0 = d["f0_hz"]
    t = np.arange(N_PER) / (N_PER * f0)
    c = np.array(d["target"][var][0]) + 1j * np.array(d["target"][var][1])
    z = np.array(d["z"][0]) + 1j * np.array(d["z"][1])
    q = series(c, f0, t, d["q_mean"])
    p = series(z * c, f0, t, d["p_mean"])
    pm = d["pm_pa"]
    dp = pm - p
    ok = (q > 0) & (dp > 0)
    s_raw = np.zeros_like(q)
    s_raw[ok] = q[ok] / np.sqrt(2 * dp[ok] / RHO)
    s_raw = np.minimum(s_raw, 1.5 * d["s0_m2"])
    s, sd, sdd = periodic_derivs(s_raw, f0)
    reed = br.embouchure(d["lip_n"])
    s0, pmr, gam = reed.s0_m2, reed.p_m_pa, reed.gamma
    w2 = (2 * math.pi * reed.f_hz) ** 2
    k = reed.k_pa_m2
    el = 1 - np.sign(s) * np.abs(s / s0) ** (1 / gam)
    f_static = dp - pmr * el
    f_dyn = (k / w2) * (sdd + reed.damping_s * sd)
    return {
        "t": t, "q": q, "dp": dp, "s": s, "sd": sd, "sdd": sdd, "f": f_static + f_dyn,
        "f_static": f_static, "f_dyn": f_dyn, "s0": s0, "pmr": pmr, "gam": gam,
        "reed": reed, "valid": float(np.mean(ok)), "f0": f0,
    }  # fmt: skip


def bases(tr: dict) -> dict[str, np.ndarray]:
    s, sd, sdd, s0, pmr = tr["s"], tr["sd"], tr["sdd"], tr["s0"], tr["pmr"]
    sc = np.maximum(s, OPEN_REL * s0)
    vpk = np.max(np.abs(sd))
    return {
        "const": np.full_like(s, pmr),
        "stiff": pmr * (np.abs(sc) / s0) ** (1 / tr["gam"]),
        "wall": pmr * (s0 / sc) ** 3,
        "squeeze": pmr * (sd / vpk) * (s0 / sc) ** 3,
        "friction": pmr * np.tanh(sd / (FRICTION_EPS * vpk)),
        "damping": pmr * sd / vpk,
        "mass": pmr * sdd / np.max(np.abs(sdd)),
        # Grothe 2014 p. 85: pM differs by ~1 kPa between rising and falling pressure, "possibly due
        # to friction between the lateral contact areas of the reed blades": a pM that depends on
        # the direction, + while closing (its coefficient: the shift, in pM)
        "fric_pm": -pmr * np.tanh(sd / (FRICTION_EPS * vpk)) * (1 - (sc / s0) ** (1 / tr["gam"])),
    }


MODELS = {
    "embouchure": ("const", "stiff"),
    "+wall": ("const", "stiff", "wall"),
    "+squeeze": ("const", "stiff", "squeeze"),
    "+friction": ("const", "stiff", "friction"),
    "+damping": ("const", "stiff", "damping"),
    "+mass": ("const", "stiff", "mass"),
    "+mass+damping": ("const", "stiff", "mass", "damping"),
    "+wall+friction": ("const", "stiff", "wall", "friction"),
    "+squeeze+friction": ("const", "stiff", "squeeze", "friction"),
    "+fric_pm": ("const", "stiff", "fric_pm"),
    "+wall+fric_pm": ("const", "stiff", "wall", "fric_pm"),
}
# The DC the hand of God can't see (TinySOL has no DC): main pp's mean flow and breath, and Grothe
# 2015's softest measured mean flows on these notes, 1.2-1.8 x main pp's at breaths like Bn1's
# (data/datasheets/grothe_2015_fig3_fig4.csv: C#2 119-203 ml/s against 96, D2 131-161 / 85, E2
# 87-192 / 75, G2 65-91 / 51, C#3 35-146 / 57; pm 1.27-1.92 kPa against 1.53-1.96)
DCS = {"main": (1.0, 1.0), "grothe": (1.5, 0.9), "grothe_q1.3": (1.3, 0.9)}


def fit(tr: dict) -> dict:
    """Least squares of F on each model's bases over the open samples: explained share of F's
    variance about zero (F itself, not its mean), the residual rms (Pa) and the coefficients (in pM
    for each basis normalised as in ``bases``)."""
    m = tr["s"] > OPEN_REL * tr["s0"]
    y = tr["f"][m]
    b = bases(tr)
    tot = float(np.sum(y * y))
    out = {}
    for name, keys in MODELS.items():
        a = np.stack([b[k][m] for k in keys], axis=1)
        coef, *_ = np.linalg.lstsq(a, y, rcond=None)
        r = y - a @ coef
        out[name] = {
            "explained": 1 - float(np.sum(r * r)) / tot,
            "resid_rms_pa": float(np.sqrt(np.mean(r * r))),
            "coef": {k: float(v) for k, v in zip(keys, coef, strict=True)},
        }
    return out


def work(tr: dict) -> float:
    """Closed integral of F dS over the cycle, in pM S0 (the force's work on the reed)."""
    return float(np.sum(tr["f"] * tr["sd"]) / (N_PER * tr["f0"]) / (tr["pmr"] * tr["s0"]))


def squeeze_physics(tr: dict, fitted: float, length_m: float) -> float:
    """The Reynolds squeeze film's pressure coefficient for parallel blades of strip length L over
    the fitted one (> 1: the film is stronger than needed). The film: p = -mu L^2 h'/h^3 (two open
    edges), h = 1.5 S / w, so p = -mu L^2 (w / 1.5)^2 S' / S^3. The fitted basis is
    c pM (S' / v_pk)(S0 / S)^3, i.e. a coefficient c pM S0^3 / v_pk on S' / S^3."""
    w = br.GROTHE_W_M
    film = AIR_VISCOSITY * length_m**2 * (w / 1.5) ** 2
    vpk = float(np.max(np.abs(tr["sd"])))
    need = -fitted * tr["pmr"] * tr["s0"] ** 3 / vpk
    return film / need if need != 0 else float("nan")


UPPER_REL = 0.3  # the embouchure's law is fitted where S > this x S0 (the wall acts below)


def near_closure(tr: dict) -> dict:
    """At the cycle's smallest opening: the reed against our lips' law at the same drop ('ours':
    main pp's ``embouchure(lip_n)``) and against that law refitted on the cycle's upper part (a
    constant and pM (S / S0)^(2/3): another pM', S0' of the same law). The excess opening over each
    law and the opening pressure a static force would need to hold it (dp - pM el(S), in pM). The
    upper part's mean F: the closing offset the wide part of the cycle asks for."""
    s, dp, s0, pmr, gam = tr["s"], tr["dp"], tr["s0"], tr["pmr"], tr["gam"]
    up = s > UPPER_REL * s0
    a = np.stack([np.full(up.sum(), pmr), pmr * (s[up] / s0) ** (1 / gam)], axis=1)
    c0, c1 = np.linalg.lstsq(a, tr["f"][up], rcond=None)[0]
    i = int(np.argmin(s))
    out = {"upper_f_pm": float(np.mean(tr["f"][up]) / pmr)}
    for name, pm2, s02 in (
        ("ours", pmr, s0),
        ("refit", pmr * (1 + c0), s0 * ((1 + c0) / (1 - c1)) ** gam),
    ):
        law = s02 * max(1 - dp[i] / pm2, 0.0) ** gam
        out[name] = {
            "pm_ratio": float(pm2 / pmr), "s0_ratio": float(s02 / s0),
            "dp_min_rel": float(dp[i] / pm2), "s_min_rel": float(s[i] / s02),
            "law_min_rel": float(law / s02), "excess_mm2": float((s[i] - law) * 1e6),
            "wall_pm_at_min": float((dp[i] - pm2 * (1 - (s[i] / s02) ** (1 / gam))) / pm2),
        }  # fmt: skip
    return out


def grothe_static() -> list[tuple[float, float, float, float]]:
    """Grothe's measured bare-reed flow (Fig. 4.16) as an area (Bernoulli, his alpha 1.016) against
    his Fig. 4.15 law: (dp / pM, S / S_inf, the law's S / S_inf, the opening pressure / pM a static
    force needs to hold S there)."""
    import csv

    with GROTHE_FLOW.open(encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if r["series"] == "meas"]
    out = []
    for r in rows:
        dp = float(r["dp_kpa"]) * 1e3
        if dp < 0.5 * G415_PM_PA:
            continue
        s = float(r["q_m3s"]) / (1.016 * math.sqrt(2 * dp / RHO))
        x = s / G415_S_M2
        law = max(1 - dp / G415_PM_PA, 0.0) ** G415_KAPPA
        f = (dp - G415_PM_PA * (1 - x ** (1 / G415_KAPPA))) / G415_PM_PA
        out.append((dp / G415_PM_PA, x, law, f))
    return out


LIPPED_AT = (0.6, 0.67, 0.75, 0.8, 0.9)  # dp / pM where the lipped curves are read


def lipped_static() -> list[dict]:
    """Grothe's lipped reed (Fig. 4.22) against our model's law for the same embouchure
    (``embouchure(Fl)`` at the curve's resting lip force: our reed under that lip): the measured
    effective area q / sqrt(2 dp / rho) (our model's S, Grothe's alpha folded into S0), the law's,
    the excess (mm^2) and the opening pressure a static force would need to hold the measured area
    against our law (dp / pM - 1 + (S / S0)^(2/3), in pM), at LIPPED_AT x our pM; the same with
    Eq. 4.29's residual flow taken out of the measured flow. Also Grothe's own complete model (Eq.
    4.28 with Tables 4.1-4.2 at 10.75 mm, the lip force along the curve, + Eq. 4.29) against his
    points: the digitizing's and his fit's check."""
    import csv

    k_lip = br.LIP_POS_MM.index(10.75)
    with LIPPED_FLOW.open(encoding="utf-8") as fh:
        data = list(csv.DictReader(fh))
    out = []
    for k in sorted({int(r["curve"]) for r in data}):
        rr = [r for r in data if int(r["curve"]) == k]
        dp = np.array([float(r["dp_kpa"]) * 1e3 for r in rr])
        q = np.array([float(r["q_m3s"]) for r in rr])
        fl = np.array([float(r["lip_n"]) for r in rr])
        reed = br.embouchure(float(fl[0]))
        s0, pm = reed.s0_m2, reed.p_m_pa
        pairs = list(zip(fl, dp / 1e3, strict=True))
        qa = np.array([br._regress(br.QA_COEF[k_lip], f, p) for f, p in pairs]) * 1e-3
        pmg = np.array([br._regress(br.PM_COEF[k_lip], f, p) for f, p in pairs]) * 1e3
        x = np.clip(dp / pmg, 0.0, 1.0)
        qres = QRES_SLOPE * np.maximum(dp, 0.0) + QRES_0
        q_g = qa * (1 - x) ** 1.5 * np.sqrt(x) + qres
        ok = dp > 500.0
        row = {
            "curve": k, "lip_rest_n": float(fl[0]), "lip_end_n": float(fl[-1]),
            "s0_mm2": s0 * 1e6, "pm_pa": pm, "q_max_ls": float(q.max() * 1e3),
            "grothe_fit_rms_ls": float(np.sqrt(np.mean((q_g - q)[ok] ** 2)) * 1e3),
            "at": [],
        }  # fmt: skip
        for rel in LIPPED_AT:
            d = rel * pm
            if d > dp.max():
                continue
            qi = float(np.interp(d, dp, q))
            for tag, qq in (("all", qi), ("less_qres", qi - QRES_SLOPE * d - QRES_0)):
                s = max(qq, 0.0) / math.sqrt(2 * d / RHO)
                law = s0 * (1 - rel) ** reed.gamma
                row["at"].append({
                    "dp_rel": rel, "flow": tag, "s_rel": s / s0, "law_rel": law / s0,
                    "excess_mm2": (s - law) * 1e6,
                    "push_pm": rel - 1 + (s / s0) ** (1 / reed.gamma),
                })  # fmt: skip
        out.append(row)
    print(
        "\nGrothe's lipped reed (Fig. 4.22, lip 10.75 mm) against our law at the curve's resting"
        " lip force; S / S0 measured (law), excess mm^2, push / pM; [less Eq. 4.29's leak]"
    )
    print(
        "curve  Fl N     S0 mm2  pM kPa  Grothe fit rms l/s | "
        + "   ".join(f"at {r:.2f} pM" for r in LIPPED_AT)
    )
    for row in out:
        cells = []
        for rel in LIPPED_AT:
            a = [e for e in row["at"] if e["dp_rel"] == rel]
            if not a:
                cells.append(" " * 26)
                continue
            e0, e1 = a
            cells.append(f"{e0['s_rel']:.3f}({e0['law_rel']:.3f}) {e0['excess_mm2']:+.2f} "
                         f"{e0['push_pm']:+.3f} [{e1['push_pm']:+.3f}]")  # fmt: skip
        print(f"{row['curve']:4}  {row['lip_rest_n']:.2f}-{row['lip_end_n']:.2f}  "
              f"{row['s0_mm2']:5.2f}  {row['pm_pa'] / 1e3:5.2f}   {row['grothe_fit_rms_ls']:.4f}"
              f"          | " + "  ".join(cells))  # fmt: skip
    return out


def main() -> None:
    god = implied_all()
    rows = []
    print("F: the missing pressure (> 0 opens). Measures over the open part (S > 0.03 S0).")
    print("note var           valid  S/S0 min-max   F min..max /pM  Fstat rms Fdyn rms /pM  "
          "W /(pM S0)")  # fmt: skip
    for d in god:
        for var in VARIANTS:
            tr = trajectory(d, var)
            m = tr["s"] > OPEN_REL * tr["s0"]
            fr = fit(tr)
            row = {
                "note": d["note"], "var": var, "valid": tr["valid"],
                "s_min_rel": float(tr["s"].min() / tr["s0"]),
                "s_max_rel": float(tr["s"].max() / tr["s0"]),
                "f_min_pm": float(tr["f"][m].min() / tr["pmr"]),
                "f_max_pm": float(tr["f"][m].max() / tr["pmr"]),
                "f_static_rms_pm": float(np.sqrt(np.mean(tr["f_static"][m] ** 2)) / tr["pmr"]),
                "f_dyn_rms_pm": float(np.sqrt(np.mean(tr["f_dyn"][m] ** 2)) / tr["pmr"]),
                "work_pm_s0": work(tr), "pm_reed_pa": tr["pmr"], "s0_m2": tr["s0"],
                "breath_pa": d["pm_pa"], "fits": fr,
            }  # fmt: skip
            sq = fr["+squeeze"]["coef"]["squeeze"]
            row["squeeze_film_over_need_L1mm"] = squeeze_physics(tr, sq, 1e-3)
            row["friction_pa"] = fr["+friction"]["coef"]["friction"] * tr["pmr"]
            rows.append(row)
            print(
                f"{d['note']:4} {var:13} {tr['valid']:4.2f}  {row['s_min_rel']:5.2f}-"
                f"{row['s_max_rel']:4.2f}   {row['f_min_pm']:+5.2f}..{row['f_max_pm']:+5.2f}    "
                f"{row['f_static_rms_pm']:5.2f}   {row['f_dyn_rms_pm']:5.2f}     "
                f"{row['work_pm_s0']:+7.4f}"
            )
    print("\nfits: share of F explained (residual rms / pM)")
    names = list(MODELS)
    print("note var           " + " ".join(f"{n[:13]:>13}" for n in names))
    for r in rows:
        print(
            f"{r['note']:4} {r['var']:13} "
            + " ".join(
                f"{r['fits'][n]['explained']:5.2f} "
                f"({r['fits'][n]['resid_rms_pa'] / r['pm_reed_pa']:4.2f})"
                for n in names
            )
        )
    print("\ncoefficients (x pM): +friction's friction (Pa), +squeeze's film needed vs Reynolds "
          "L = 1 mm, +wall's wall, +mass's mass")  # fmt: skip
    for r in rows:
        f = r["fits"]
        print(
            f"{r['note']:4} {r['var']:13} friction {r['friction_pa']:+7.0f} Pa   squeeze "
            f"{f['+squeeze']['coef']['squeeze']:+.4f} "
            f"(film / need {r['squeeze_film_over_need_L1mm']:.2g})"
            f"   wall {f['+wall']['coef']['wall']:+.5f}   mass {f['+mass']['coef']['mass']:+.3f}"
        )
    gs = grothe_static()
    g_dp = np.array([g[0] for g in gs])
    g_ex = np.array([(g[1] - g[2]) * G415_S_M2 * 1e6 for g in gs])
    o = np.argsort(g_dp)
    print("\nnear closure, at the cycle's smallest opening (the estimates that never shut); 'ours':"
          " main pp's lips' law, 'refit': the law refitted above S > 0.3 S0; Grothe's measured "
          "bare-reed excess at the same dp / pM")  # fmt: skip
    print("note var    law    pM'/pM S0'/S0  dp/pM'  S/S0'  law/S0'  excess mm^2 (Grothe)  "
          "wall /pM'  upper F /pM")  # fmt: skip
    nc = {}
    for d in god:
        for var in ("ratio", "abs"):
            tr = trajectory(d, var)
            if tr["s"].min() < OPEN_REL * tr["s0"]:
                continue
            c = near_closure(tr)
            nc[f"{d['note']}_{var}"] = c
            for name in ("ours", "refit"):
                e = c[name]
                e["grothe_excess_mm2"] = float(np.interp(e["dp_min_rel"], g_dp[o], g_ex[o]))
                print(
                    f"{d['note']:4} {var:6} {name:6} {e['pm_ratio']:5.2f}  {e['s0_ratio']:5.2f}   "
                    f"{e['dp_min_rel']:5.2f}  {e['s_min_rel']:5.3f}  {e['law_min_rel']:5.3f}    "
                    f"{e['excess_mm2']:+6.3f} ({e['grothe_excess_mm2']:+5.2f})     "
                    f"{e['wall_pm_at_min']:+5.2f}      {c['upper_f_pm']:+5.2f}"
                )
    print("\nGrothe's bare reed, measured (Fig. 4.16 against Fig. 4.15's law):")
    print("dp/pM  S/S_inf  law/S_inf  excess mm^2  wall /pM")
    for x, s, law, f in gs:
        ex = (s - law) * G415_S_M2 * 1e6
        print(f"{x:5.2f}  {s:6.3f}   {law:6.3f}     {ex:+6.3f}     {f:+5.2f}")
    dc = dc_fits(god)
    lp = lipped_static()
    (OUT / "inverse.json").write_text(
        json.dumps(
            {"rows": rows, "near_closure": nc, "grothe_static": gs, "dc_fits": dc, "lipped": lp},
            indent=1,
        ),
        encoding="utf-8",
    )


def dc_fits(god: list[dict]) -> list[dict]:
    """'ratio' at each DC of DCS: the fits' shares, the wall's w, the direction-dependent pM's
    shift, the work, the opening pressure at the smallest opening (statically, over our law)."""
    keys = ("embouchure", "+wall", "+fric_pm", "+wall+fric_pm", "+squeeze", "+mass+damping")
    print("\n'ratio' at each DC (mean flow x, breath x): share of F explained")
    print("note dc           " + " ".join(f"{k:>13}" for k in keys) + "  w(+wall)  fric_pm Pa  "
          "W/(pM S0)  at min: S/S0 dp/pM push Pa")  # fmt: skip
    out = []
    for d in god:
        for tag, (qk, pk) in DCS.items():
            tr = trajectory(dict(d, q_mean=d["q_mean"] * qk, pm_pa=d["pm_pa"] * pk), "ratio")
            if tr["s"].min() < OPEN_REL * tr["s0"]:
                print(f"{d['note']:4} {tag:12} shuts")
                continue
            fr = fit(tr)
            i = int(np.argmin(tr["s"]))
            x, dpr = tr["s"][i] / tr["s0"], tr["dp"][i] / tr["pmr"]
            push = (dpr - 1 + x ** (1 / tr["gam"])) * tr["pmr"]
            # the closing branch: pM higher by HYST_DPM_PA, the same S0 (statically, at this dp)
            hyst = dpr * tr["pmr"] * (1 - tr["pmr"] / (tr["pmr"] + HYST_DPM_PA))
            w = max(fr["+wall"]["coef"]["wall"], 0.0) ** (1 / 3)
            fpm = fr["+fric_pm"]["coef"]["fric_pm"] * tr["pmr"]
            row = {
                "note": d["note"], "dc": tag, "q_x": qk, "pm_x": pk,
                "explained": {k: fr[k]["explained"] for k in keys}, "wall_w": w,
                "fric_pm_pa": fpm, "work_pm_s0": work(tr), "s_min_rel": float(x),
                "dp_min_rel": float(dpr), "push_at_min_pa": float(push),
                "closing_branch_push_pa": float(hyst),
            }  # fmt: skip
            out.append(row)
            print(
                f"{d['note']:4} {tag:12} "
                + " ".join(f"{fr[k]['explained']:13.2f}" for k in keys)
                + f"  {w:8.3f}  {fpm:+10.0f}  {row['work_pm_s0']:+9.4f}   {x:5.3f} {dpr:5.2f} "
                f"{push:+5.0f} (closing branch {hyst:+4.0f})"
            )
    return out
    plot(god)


def plot(god: list[dict]) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(2, len(god), figsize=(4 * len(god), 7), squeeze=False)
    for j, d in enumerate(god):
        for var, col in zip(VARIANTS, ("0.6", "C0", "C1", "C2"), strict=True):
            tr = trajectory(d, var)
            x = tr["s"] / tr["s0"]
            ax[0, j].plot(tr["dp"] / tr["pmr"], x, color=col, lw=1, label=var)
            ax[1, j].plot(x, tr["f"] / tr["pmr"], color=col, lw=1, label=var)
        dps = np.linspace(0, 1, 200)
        ax[0, j].plot(dps, (1 - dps) ** tr["gam"], "k--", lw=0.8, label="static law")
        ax[0, j].set_title(d["note"])
        ax[0, j].set_xlabel("dp / pM")
        ax[1, j].set_xlabel("S / S0")
        ax[1, j].axhline(0, color="k", lw=0.5)
    ax[0, 0].set_ylabel("S / S0")
    ax[1, 0].set_ylabel("F / pM (> 0 opens)")
    ax[0, 0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(OUT / "inverse.png", dpi=110)


if __name__ == "__main__":
    main()
