"""VA1 / VA5: the strings' own loss refitted to Iowa's open plucks, per partial (docs/strings/VIOLA_PLAN.md
VA1: "if they disagree, Iowa's plucks win"). Percival 2013's two decay points (r1 at the
fundamental, r10 at the tenth partial) put the model's open plucks ~2 x too lossy above 1 kHz
(scripts/strings/ viola_ring.py: 2 kHz 192 dB/s predicted, Iowa 69-100). Here, per string, each
open-string partial's decay in both Iowa violas (pp / mf / ff; ``cello_ring.partial_rates``) less
the bridge's predicted loss there (4 Z0 Re Y per round trip, the fitted body) is the string's own
loss; the scheme's law sigma0 + sigma1 xi(f) (``fd.losses``) is fitted to it by least squares in
dB/s (sigma0 >= 0, sigma1 >= 0), each octave band's median counting once, then written as two T60
points (the open fundamental and 2 kHz) to config/strings/viola/losses.json (``viola.t60_points``
reads it). Where a string has too few clear partials the other strings' median sigma1 is used with
its own sigma0.

    .venv/Scripts/python.exe scripts/strings/viola_string_loss.py [--write]
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import optimize

ROOT = Path(__file__).resolve().parents[2]
for p in (ROOT, Path(__file__).resolve().parent):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

F2_HZ = 2000.0
DB = 20 / math.log(10)  # amplitude nepers/s -> dB/s
# strings whose fundamental's point is Percival's measured r1, not the law's (VIOLA_PLAN.md VA6):
# the law, ruled by the high bands, left the open G's fundamental at 3.9 dB/s (T60 19.6 s) where
# Percival measured 12.2 and both Iowas' open G3 plucks decay at 13-20; the bridge drains < 1 there
FUNDAMENTAL_MEASURED = (1,)


def main() -> None:
    from viola_ring import iowa

    from tutti.strings.viola import viola as va
    from tutti.strings.violin import body as bd

    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    io = [r for r in iowa() if r["open"]]
    b = va.body()
    rows, fits = {}, {}
    for s in range(4):
        t, rho, ei = va.tensions_n()[s], va.rho_l()[s], va.ei_n_m2()[s]
        z0, c, kappa = math.sqrt(t * rho), math.sqrt(t / rho), math.sqrt(ei / rho)
        f0 = va.OPEN_HZ[s]
        pts = [(p["hz"], p["rate_db_s"]) for r in io if r["string"] == s for p in r["partials"]]
        hz = np.array([p[0] for p in pts])
        rate = np.array([p[1] for p in pts])
        bridge = DB / 2 * 4 * z0 * np.maximum(np.real(bd.admittance(b, hz)), 0) * f0  # dB/s
        own = rate - bridge
        w = 2 * math.pi * hz
        xi = (-(c * c) + np.sqrt(c**4 + 4 * kappa**2 * w * w)) / (2 * kappa**2)
        rows[s] = (hz, rate, bridge, own, xi)
        # each octave band's median (own loss, xi) counts once: a partial near a strong body mode,
        # where our body's bridge loss is not Iowa's violas', moves one band, not the fit
        med = []
        for lo in (100, 200, 400, 800, 1600, 3200):
            m = (hz >= lo) & (hz < 2 * lo)
            if m.sum() >= 2:
                med.append((float(np.median(own[m])), float(np.median(xi[m]))))
        if len(med) >= 3:
            ob, xb = np.array(med).T
            sol = optimize.lsq_linear(
                np.stack([np.full_like(xb, DB), DB * xb], 1), ob, bounds=(0, np.inf)
            )
            fits[s] = (float(sol.x[0]), float(sol.x[1]), hz.size)
    s1_med = float(np.median([v[1] for v in fits.values()]))
    out_pts = []
    for s in range(4):
        hz, rate, bridge, own, xi = rows[s]
        t, rho, ei = va.tensions_n()[s], va.rho_l()[s], va.ei_n_m2()[s]
        c, kappa = math.sqrt(t / rho), math.sqrt(ei / rho)
        if s in fits:
            sig0, sig1, n = fits[s]
        else:
            sig1, n = s1_med, hz.size
            sig0 = max(float(np.median(own / DB - sig1 * xi)), 0.0) if hz.size else 0.3
        f0 = va.OPEN_HZ[s]

        def t60(f, sig0=sig0, sig1=sig1, c=c, kappa=kappa):
            w = 2 * math.pi * f
            x = (-(c * c) + math.sqrt(c**4 + 4 * kappa**2 * w * w)) / (2 * kappa**2)
            return math.log(1000) / (sig0 + sig1 * x)

        old = va.t60_points()[s]
        print(f"{'CGDA'[s]}: {n} partials; sigma0 {sig0:.3f} /s, sigma1 {sig1:.2e} m^2/s -> T60 "
              f"{t60(f0):.2f} s at {f0:.0f} Hz, {t60(F2_HZ):.3f} s at 2 kHz "
              f"(Percival's points: {old[1]:.2f} s at {old[0]:.0f}, {old[3]:.2f} s at {old[2]:.0f})")  # fmt: skip
        for lo, hi in ((0, 400), (400, 800), (800, 1600), (1600, 3200), (3200, 8000)):
            m = (hz >= lo) & (hz < hi)
            if m.any():
                pred = DB * (sig0 + sig1 * xi[m])
                print(f"   {lo:5d}-{hi:<5d} Hz: Iowa {np.median(rate[m]):6.1f} dB/s, bridge {np.median(bridge[m]):5.1f}, "
                      f"own {np.median(own[m]):6.1f}, law {np.median(pred):6.1f} ({m.sum()})")  # fmt: skip
        t60_f0 = math.log(1000) / va.STRINGS[s].r1 if s in FUNDAMENTAL_MEASURED else t60(f0)
        out_pts.append([f0, t60_f0, F2_HZ, t60(F2_HZ)])
    if a.write:
        va.LOSSES_JSON.parent.mkdir(parents=True, exist_ok=True)
        va.LOSSES_JSON.write_text(json.dumps({
            "source": "design: fitted to both Iowa MIS violas' open plucks per partial (pp / mf / ff), each "
            "partial's decay less the bridge's predicted loss, the scheme's sigma0 + sigma1 xi by least squares "
            "(scripts/strings/viola_string_loss.py); replaces Percival 2013's r1 / r10 points, ~2 x too lossy "
            "above 1 kHz against Iowa; the G's fundamental point is Percival's measured r1 "
            "(Table 3.5, 1.4 /s; "
            "VIOLA_PLAN.md VA6: the law left it at 3.9 dB/s, Iowa's open G3 13-20)",
            "t60_points": out_pts}, indent=1) + "\n", encoding="utf-8", newline="\n")  # fmt: skip
        print("wrote", va.LOSSES_JSON)


if __name__ == "__main__":
    main()
