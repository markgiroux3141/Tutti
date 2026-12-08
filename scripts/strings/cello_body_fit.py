"""The cello's body and radiation fitted to two measured cellos (docs/strings/CELLO_PLAN.md "The
body and its radiation, session 7"), in place of the radiation fitted to Iowa's player.

1. ``mobility``: the body's unknowns fitted so its horizontal bridge mobility (``body.admittance``,
   bare: no eliminator) matches Wofford 2018 Figs. 2.9 / 2.10 (cellos A and B, horizontal force
   and motion; their power mean), third octaves 63 Hz-5 kHz, with the wolf mode's coupled peak held
   at Zhang & Woodhouse 2014's -25.0 dB re 1 m/(s N) (Table II, a player holding the cello) by a
   penalty. Free: the wolf's mass (its neighbours P200 / P209 / B1+ keep their peaks' ratio to
   it), A0's mass, the bridge's top mass, rocking frequency and Q, the statistical modes' mean
   mass. The modes' frequencies and Qs stay the sources'.
2. ``radiation``: on that body, the radiating areas fitted so the radiativity (``body.radiativity``
   at 1 m, / 1.6 for the microphone's distance) matches Wofford Fig. 2.8 (A and B, horizontal
   force; power mean), third octaves 63 Hz-5 kHz. Free: each signature mode's area (signed: the
   modes' shapes are not in the sources) and the statistical modes' law (``body.Radiation``'s
   stat, knee, slope). The radiativity is linear in the areas (``cello_tone.radiativity_basis``).

Iowa is not used: it is the check afterwards (``cello_split.py``, ``cello_tone.py compare``).

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_body_fit.py \
        mobility|radiation|both

-> reports/strings/cello/body/fit.json (the fitted values, to be written into cello.py by hand
with their source) and config/strings/cello/radiation.json (step 2, with --write)
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from scipy import optimize

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "reports" / "strings" / "cello" / "body"
PEAK_DB = -25.0  # ZW14 Table II, held by a player
PEAK_WEIGHT = 3.0  # the peak's dB residual counts as three bands
F_WOLF = np.linspace(150.0, 215.0, 261)
# A0's peak in the mobility: the band levels can't see it (the fit ran A0's mass to any bound), so
# it is held at Wofford's own: cello A -39.0 dB at 90.4 Hz, B -40.5 dB at 93.0 Hz (Figs. 2.9 /
# 2.10, the digitized curves' maxima over 80-115 Hz), their mean
A0_PEAK_DB = -39.75
F_A0 = np.linspace(85.0, 110.0, 101)
MIC_M = 1.6
SIG = ("A0", "B1-", "P200", "P209", "B1+")


def target(kind: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(grid Hz, the two cellos' power mean on it, third-octave centres used)."""
    import cello_body_check as bc
    import cello_tone as ct

    w = bc.wofford()
    a, b = (w["mob_a"], w["mob_b"]) if kind == "mobility" else (w["rad_a"], w["rad_b"])
    f = a[0]
    v = np.sqrt(0.5 * (a[1] ** 2 + b[1] ** 2))
    fc = ct.BANDS_HZ[(ct.BANDS_HZ >= 63) & (ct.BANDS_HZ <= 5000)]
    return f, v, fc


def _bands(f: np.ndarray, v: np.ndarray, fc: np.ndarray) -> np.ndarray:
    import cello_body_check as bc

    return bc.bands(f, v, fc)


def build(p: dict):
    """The cello's bare body spec with the parameters ``p`` set (this process's module)."""
    from tutti.strings.violin import cello as ce

    ce.WOLF_KG = p["wolf_kg"]
    ce.BRIDGE_KG = p["bridge_kg"]
    ce.BRIDGE_HZ = p["bridge_hz"]
    ce.A0_KG = p["a0_kg"]
    spec = ce._spec(ce.WOLF_TRIM, None)
    return dataclasses.replace(spec, bridge_q=p["bridge_q"], mass_stat_kg=p["mass_stat_kg"])


NAMES = ("wolf_kg", "a0_kg", "bridge_kg", "bridge_hz", "bridge_q", "mass_stat_kg")
LO = np.log([0.05, 0.05, 0.002, 600.0, 1.0, 0.05])
HI = np.log([1.5, 50.0, 0.03, 3000.0, 12.0, 3.0])


def fit_mobility() -> dict:
    from tutti.strings.violin import body as bd
    from tutti.strings.violin import cello as ce

    f, v, fc = target("mobility")
    real = _bands(f, v, fc)
    ff = np.concatenate([f, F_WOLF, F_A0])
    x0 = np.log(
        [ce.WOLF_KG, ce.A0_KG, ce.BRIDGE_KG, ce.BRIDGE_HZ, ce.BRIDGE_Q, ce.BODY.mass_stat_kg]
    )
    calls = [0]

    def run(x):
        p = dict(zip(NAMES, np.exp(x), strict=True))
        spec = build(p)
        body = bd.state_space(spec, bd.unit_modes(spec, ce.BODY_UNIT))
        y = np.abs(bd.admittance(body, ff))
        n, m = f.size, f.size + F_WOLF.size
        return p, y[:n], 20 * math.log10(y[n:m].max()), 20 * math.log10(y[m:].max())

    def resid(x):
        calls[0] += 1
        _p, y, pk, a0 = run(x)
        d = _bands(f, y, fc) - real
        pen = [PEAK_WEIGHT * (pk - PEAK_DB), PEAK_WEIGHT * (a0 - A0_PEAK_DB)]
        return np.concatenate([np.nan_to_num(d), pen])

    t0 = time.time()
    p0, y0, pk0, a00 = run(x0)
    d0 = _bands(f, y0, fc) - real
    r = optimize.least_squares(resid, x0, bounds=(LO, HI), diff_step=0.02, max_nfev=150)
    p, y, pk, a0 = run(r.x)
    d = _bands(f, y, fc) - real
    out = {
        "before": {k: round(float(v), 5) for k, v in p0.items()} | {
            "peak_db": round(pk0, 2), "a0_peak_db": round(a00, 2), "band_rms_db": round(float(np.sqrt(np.nanmean(d0**2))), 2)
        },
        "fitted": {k: round(float(v), 5) for k, v in p.items()} | {
            "peak_db": round(pk, 2), "a0_peak_db": round(a0, 2), "band_rms_db": round(float(np.sqrt(np.nanmean(d**2))), 2)
        },
        "bands_hz": [round(float(c), 1) for c in fc],
        "wofford_db": np.round(real, 2).tolist(),
        "model_before_db": np.round(_bands(f, y0, fc), 2).tolist(),
        "model_fitted_db": np.round(_bands(f, y, fc), 2).tolist(),
        "evals": calls[0],
        "seconds": round(time.time() - t0, 1),
    }  # fmt: skip
    return out


def fit_radiation(p: dict | None) -> dict:
    """On the body as the module has it (after ``build(p)`` when given)."""
    import cello_tone as ct

    from tutti.strings.violin import body as bd
    from tutti.strings.violin import cello as ce

    if p is not None:
        spec = build(p)
        ce.BODY = spec
    f, v, fc = target("radiation")
    real = _bands(f, v * MIC_M, fc)  # at 1 m (1 / r)
    modes, basis = ct.radiativity_basis(f)
    sig = [i for i, m in enumerate(modes) if m.name in SIG or m.name.startswith("B1-")]
    stat = [i for i in range(len(modes)) if i not in sig]
    a_sig0 = np.array([modes[i].area_m2 for i in sig])
    fs = np.array([modes[i].f_hz for i in stat])
    a_stat0 = np.array([modes[i].area_m2 for i in stat])

    def areas(x):
        a = np.zeros(len(modes))
        a[sig] = a_sig0 * x[: len(sig)]
        law = bd.Radiation(1.0, 1.0, math.exp(x[-3]), math.exp(x[-2]), x[-1], "")
        a[stat] = a_stat0 * np.array([law.stat_scale(fi) for fi in fs])
        return a

    def resid(x):
        y = np.abs(areas(x) @ basis)
        return np.nan_to_num(_bands(f, y, fc) - real)

    x0 = np.concatenate([np.ones(len(sig)), [0.0, math.log(3000.0), 1.0]])
    law0 = ce.RADIATION
    xin = np.concatenate([
        [law0.air if modes[i].name == "A0" else law0.plate for i in sig],
        [math.log(law0.stat), math.log(law0.knee_hz), law0.slope],
    ])  # fmt: skip
    lo = np.concatenate([np.full(len(sig), -60.0), [math.log(0.01), math.log(200.0), -3.0]])
    hi = np.concatenate([np.full(len(sig), 60.0), [math.log(100.0), math.log(12000.0), 3.0]])
    best = None
    # the signature modes' signs are unknown: every sign pattern at a common magnitude, then the
    # law in force's values
    starts = [np.clip(xin, lo + 1e-6, hi - 1e-6)]
    for k in range(2 ** len(sig)):
        sgn = np.array([1.0 if (k >> j) & 1 else -1.0 for j in range(len(sig))])
        starts.append(np.concatenate([5.0 * sgn, x0[len(sig) :]]))
    for start in starts:
        r = optimize.least_squares(resid, start, bounds=(lo, hi), max_nfev=400)
        if best is None or r.cost < best.cost:
            best = r
    x = best.x
    d_in = resid(xin)
    d = resid(x)
    out = {
        "signature_area_factor": {modes[i].name: round(float(k), 3)
                                  for i, k in zip(sig, x[: len(sig)], strict=True)},
        "signature_area_m2": {modes[i].name: float(a_sig0[j] * x[j]) for j, i in enumerate(sig)},
        "stat": round(math.exp(x[-3]), 4),
        "knee_hz": round(math.exp(x[-2]), 1),
        "slope": round(float(x[-1]), 3),
        "band_rms_db_law_in_force": round(float(np.sqrt(np.mean(d_in**2))), 2),
        "band_rms_db_fitted": round(float(np.sqrt(np.mean(d**2))), 2),
        "bands_hz": [round(float(c), 1) for c in fc],
        "wofford_db_at_1m": np.round(real, 2).tolist(),
        "model_in_force_db": np.round(real + d_in, 2).tolist(),
        "model_fitted_db": np.round(real + d, 2).tolist(),
    }  # fmt: skip
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("mobility", "radiation", "both"))
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "fit.json"
    res = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if a.what in ("mobility", "both"):
        res["mobility"] = fit_mobility()
        print(json.dumps({k: res["mobility"][k] for k in ("before", "fitted", "evals", "seconds")},
                         indent=1))  # fmt: skip
        for c, w, b0, b1 in zip(res["mobility"]["bands_hz"], res["mobility"]["wofford_db"],
                                res["mobility"]["model_before_db"],
                                res["mobility"]["model_fitted_db"], strict=True):  # fmt: skip
            print(f"{c:7.0f}  wofford {w:6.1f}  before {b0:6.1f}  fitted {b1:6.1f}")
    if a.what in ("radiation", "both"):
        if a.what == "both":
            p = {k: res["mobility"]["fitted"][k] for k in NAMES}
        else:  # the body as cello.py has it, bare (Wofford's cellos had no eliminator)
            from tutti.strings.violin import cello as ce

            vals = (ce.WOLF_KG, ce.A0_KG, ce.BRIDGE_KG, ce.BRIDGE_HZ, ce.BRIDGE_Q)
            p = dict(zip(NAMES, (*vals, ce.BODY.mass_stat_kg), strict=True))
        res["radiation"] = fit_radiation(p)
        rr = res["radiation"]
        print(json.dumps({k: v for k, v in rr.items() if not k.endswith("_db") and k != "bands_hz"
                          and not k.startswith("wofford")}, indent=1))  # fmt: skip
        for c, w, b0, b1 in zip(rr["bands_hz"], rr["wofford_db_at_1m"], rr["model_in_force_db"],
                                rr["model_fitted_db"], strict=True):  # fmt: skip
            print(f"{c:7.0f}  wofford {w:6.1f}  in force {b0:6.1f}  fitted {b1:6.1f}")
    path.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
