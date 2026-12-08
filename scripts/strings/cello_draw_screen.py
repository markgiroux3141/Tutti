"""The body's statistical draw and the radiation's summation, screened against the Philharmonia cello
(docs/strings/CELLO_PLAN.md "The body and its radiation": the muffle).

For a draw of the statistical modes (``body.unit_modes``' unit), the radiation law (A0's area, the
statistical level, knee, slope) refitted to the Philharmonia cello's held notes (90 Hz-11 kHz, pp / mf / ff,
mf x 2) on the cached bowed bridge forces, and judged against Philharmonia and URMP (held out), with
the residual at 1.6-3.2 kHz. Summation: ``coherent`` (one point, as the engine), ``directions`` (the
mean over 8 sign draws of the statistical areas), ``power`` (the statistical modes summed in power).

    PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_draw_screen.py UNIT [coherent power ...]

Draw 1 vs 10 (2026-12-08): see CELLO_PLAN.md; the bridge forces were the draw-1 renders' (a screen).
"""

import math
import sys

import numpy as np
from scipy import optimize

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import cello_radiation_fit as rf  # noqa: E402
import cello_reference_check as rc  # noqa: E402
import cello_tone as ct  # noqa: E402

from tutti.strings.violin import cello as ce  # noqa: E402
from tutti.strings.violin import engine as en  # noqa: E402

have = ct.render(12, keyed=False)
f = np.fft.rfftfreq(ct.NPER, 1 / en.FS_SIM)
UNIT = int(sys.argv[1]) if len(sys.argv) > 1 else 1
modes, basis = ct.radiativity_basis(f, UNIT)
sig = np.array([not m.name.startswith("m") for m in modes])
iowa = ct.iowa_bands()
by = {
    d: [r for r in have.values() if r["dyn"] == d and (r["string"], r["midi"]) in iowa[d]]
    for d in ct.VEL
}
phil = {d: rf.phil_per_midi(d, {r["midi"] for r in by[d]}) for d in ct.VEL}
real = {d: ct._shape(sum(phil[d].values())) for d in ct.VEL}
urmp = ct._shape(rc.urmp()[0])
band = ct.FIT & (ct.BANDS_HZ >= 90)
g = np.random.default_rng(5)
flips = [np.where(sig, 1.0, g.choice([-1.0, 1.0], size=sig.size)) for _ in range(8)]
flips[0] = np.ones(sig.size)


def rad2(x, how):
    law = ct.law_of(np.array([x[0], 0.0, x[1], x[2], x[3]]))
    a = ct.areas(modes, law)
    if how == "coherent":
        return np.abs(a @ basis) ** 2
    if how == "power":
        return np.abs(a[sig] @ basis[sig]) ** 2 + (np.abs(a[~sig, None] * basis[~sig]) ** 2).sum(0)
    return np.mean([np.abs((a * s) @ basis) ** 2 for s in flips], axis=0)


def model(d, r2):
    tot = np.zeros(ct.BANDS_HZ.size)
    for m in phil[d]:
        rs = [r for r in by[d] if r["midi"] == m]
        tot += sum(ct._bands(f, np.asarray(r["bridge_psd"]) * r2) for r in rs) / len(rs)
    return ct._shape(tot)


law0 = ce.RADIATION
x0 = np.array([math.log(law0.air), math.log(law0.stat), math.log(law0.knee_hz), law0.slope])
lo = np.array([math.log(0.02), math.log(0.05), math.log(300), -3.0])
hi = np.array([math.log(20), math.log(200), math.log(12000), 3.0])
fc = ct.BANDS_HZ
hb = (fc > 1500) & (fc < 3500)
for how in sys.argv[2:] or ("coherent", "directions", "power"):

    def resid(x, how=how):
        r2 = rad2(x, how)
        out = []
        for d, w in (("pp", 1), ("mf", 2), ("ff", 1)):
            dd = (model(d, r2) - real[d])[band]
            out.append(math.sqrt(w) * (dd - dd.mean()))
        return np.concatenate(out)

    sol = optimize.least_squares(resid, x0, bounds=(lo, hi))
    r2 = rad2(sol.x, how)
    rms = {d: round(float(np.std((model(d, r2) - real[d])[band])), 2) for d in ct.VEL}
    mi = ct._shape(ct._model_bands(by["mf"], f, r2))
    ur = round(float(np.std((mi - urmp)[band])), 2)
    dd = model("mf", r2) - real["mf"]
    dd -= dd[band].mean()
    print(
        f"unit {UNIT} {how:10s} air {math.exp(sol.x[0]):.3f} stat {math.exp(sol.x[1]):.2f} knee "
        f"{math.exp(sol.x[2]):.0f} slope {sol.x[3]:.2f} | phil {rms} urmp {ur} | mf 1.6-3.2k",
        dict(zip(fc[hb].round().astype(int).tolist(), dd[hb].round(1).tolist(), strict=True)),
    )
