"""Gap C, checks 1 and 2: is the 88H's miss ours or the drawing's, and where along the bore is it?

1. Our 88H (``trombone.GEO_88H``: the transfer-matrix model with the wall's dispersion, loaded
   at the bell's cut by its cached boundary-element solution) against Braden's own two models of
   the same measured bore (Fig. 8.4: spherical waves, 11 modes) and against his measurement
   (BIAS), all as the equivalent fundamental pitch re resonance 4.
2. Where a small widening of the drawing would have to be to make the difference between the
   measurement and the models: the bore's radius x 1.03 over 10 cm at each place along it, the
   shift of each resonance's EFP re 4, and the least-squares fit of one such widening (its
   place and size) to the measured-minus-model pattern over resonances 2-10.

    .venv/Scripts/python.exe docs/fable/trombone_gaps/c1_where.py
"""

from __future__ import annotations

import json
import math
import sys

import numpy as np
from common import ROOT, lab, save, tb  # first: it puts the repo and scripts/brass on the path
from scipy import signal
from scipy.interpolate import CubicSpline

sys.path.insert(0, str(ROOT / "scripts" / "brass"))
import trombone_bore as bore  # noqa: E402

from tutti.brass import horn_radiation as hr  # noqa: E402

F = np.arange(30.0, 700.0, 0.25)
NS = list(range(2, 11))
WIDEN, SPAN_M, STEP_M = 1.03, 0.10, 0.05


def loaded(geo):
    """(the bore's points to the bell's cut, the BEM's load there)."""
    rad = lab.rad_for(geo, "power")
    r = hr.bem(rad, 2)
    zr, zi = CubicSpline(r["f_hz"], r["z"].real), CubicSpline(r["f_hz"], r["z"].imag)
    pts = list(geo.points(0.0))
    xs = np.array([q[0] for q in pts])
    rs = np.array([q[1] for q in pts])
    k = int(np.flatnonzero(rs < rad.cut_r_m)[-1])
    x_cut = float(np.interp(rad.cut_r_m, rs[k : k + 2], xs[k : k + 2]))
    cut = [q for q in pts if q[0] < x_cut] + [(x_cut, rad.cut_r_m)]
    return cut, (lambda ff: zr(ff) + 1j * zi(ff))


def efp_re4(pts, load) -> dict[int, float]:
    pk = bore.peaks(bore.tmm(pts, F, load), F)[:10]
    efp = {n: 1200 * math.log2(pk[n - 1][0] / (n * bore.BRADEN_F_HZ)) for n in range(1, 11)}
    return {n: efp[n] - efp[4] for n in NS}


def fig_peaks(d: dict, key: str) -> list[tuple[float, float]]:
    """Fig. 8.3's peaks (Hz, Pa s / m^3) of the measurement or of his 11-mode model."""
    a = np.array(d["fig8_3_88h_impedance_hz_kohm"][key])
    a = a[np.argsort(a[:, 0])]
    f = np.arange(20, 900, 0.25)
    z = np.interp(f, a[:, 0], a[:, 1]) * 1e3
    k, _ = signal.find_peaks(z, prominence=0.05 * z.max(), distance=80)
    return [(float(f[i]), float(z[i])) for i in k]


def widened(pts, x0: float, x1: float, factor: float):
    """The bore with its radius x ``factor`` between x0 and x1 (1 mm tapers at the two ends)."""
    xs = np.array([p[0] for p in pts])
    rs = np.array([p[1] for p in pts])
    s = tb.STEP_M
    grid = sorted({*xs.tolist(), x0, x0 + s, x1 - s, x1})
    out = []
    for x in grid:
        r = float(np.interp(x, xs, rs))
        if x0 + s <= x <= x1 - s:
            r *= factor
        out.append((x, r))
    return out


def main() -> None:
    d = json.loads((ROOT / "data/datasheets/braden_2006_trombones.json").read_text("utf-8"))
    fig = d["fig8_4_88h_efp_F58.3"]
    re4 = {k: {n: float(v[str(n)]) - float(v["4"]) for n in NS} for k, v in fig.items()}
    pts, load = loaded(tb.GEO_88H)
    ours = efp_re4(pts, load)
    rows = []
    print("res.  measured  spherical  11 modes  ours   ours-sph  meas-sph  meas-ours")
    for n in NS:
        rows.append({"n": n, "measured": re4["measured"][n], "spherical": re4["spherical"][n],
                     "modes11": re4["modes11"][n], "ours": round(ours[n], 1)})  # fmt: skip
        print(f"{n:3d}  {re4['measured'][n]:+8.1f}  {re4['spherical'][n]:+8.1f}  "
              f"{re4['modes11'][n]:+8.1f}  {ours[n]:+6.1f}  {ours[n] - re4['spherical'][n]:+7.1f}"
              f"  {re4['measured'][n] - re4['spherical'][n]:+8.1f}"
              f"  {re4['measured'][n] - ours[n]:+8.1f}")  # fmt: skip
    rms_model = math.sqrt(np.mean([(ours[n] - re4["spherical"][n]) ** 2 for n in NS]))
    rms_meas = math.sqrt(np.mean([(ours[n] - re4["measured"][n]) ** 2 for n in NS]))
    print(f"ours against his spherical model: {rms_model:.1f} c rms; against the measurement:"
          f" {rms_meas:.1f} c rms")  # fmt: skip

    # 1b. the peaks' heights: ours against his 11-mode model and against the measurement
    meas, mod = fig_peaks(d, "measured"), fig_peaks(d, "modes11")
    pk = bore.peaks(bore.tmm(pts, F, load), F)[:10]
    print()
    print("heights, dB: ours over his model / his model over the measurement / ours over it")
    for n in NS:
        o = 10 ** (pk[n - 1][1] / 20) * 1e6
        h = {"ours_over_model": 20 * math.log10(o / mod[n - 1][1]),
             "model_over_measured": 20 * math.log10(mod[n - 1][1] / meas[n - 1][1]),
             "ours_over_measured": 20 * math.log10(o / meas[n - 1][1])}  # fmt: skip
        rows[n - 2].update({k: round(v, 1) for k, v in h.items()})
        print(f"{n:3d}  {h['ours_over_model']:+5.1f}  {h['model_over_measured']:+5.1f}"
              f"  {h['ours_over_measured']:+5.1f}")  # fmt: skip

    # 2. the place of one widening that makes the measured-minus-ours pattern
    want = np.array([re4["measured"][n] - ours[n] for n in NS])
    x_end = pts[-1][0]
    scan = []
    for x0 in np.arange(0.10, x_end - SPAN_M, STEP_M):
        got = efp_re4(widened(pts, float(x0), float(x0) + SPAN_M, WIDEN), load)
        dv = np.array([got[n] - ours[n] for n in NS])
        a = float(dv @ want / max(dv @ dv, 1e-12))  # the size (x this widening) that fits best
        left = float(np.sqrt(np.mean((want - a * dv) ** 2)))
        scan.append({"x_m": round(float(x0 + SPAN_M / 2), 3),
                     "shift": [round(float(v), 2) for v in dv],
                     "size": round(a, 2), "left_rms": round(left, 2)})  # fmt: skip
    base = float(np.sqrt(np.mean(want**2)))
    best = sorted(scan, key=lambda r: r["left_rms"])[:6]
    print(f"\nmeasured minus ours, resonances 2-10: {[round(float(v), 1) for v in want]}"
          f" ({base:.1f} c rms)")  # fmt: skip
    print("one widening (the radius x 1.03 over 10 cm, sized freely) that leaves the least:")
    for r in best:
        print(f"  at {r['x_m']:.2f} m from the rim: x {r['size']:+.2f} of it, leaves "
              f"{r['left_rms']:.1f} c rms; shifts {[float(v) for v in r['shift']]}")  # fmt: skip
    slide0 = tb.H88_FRONT_M
    mid = slide0 + 0.5 * tb.H88_SLIDE_M
    print(f"the slide: {slide0:.3f} to {slide0 + tb.H88_SLIDE_M:.3f} m, its middle (the bow) at"
          f" {mid:.3f} m; the tuning slide's bow near {1.9242 + 0.11:.2f} m")  # fmt: skip
    save("c1_where", {"rows": rows, "rms_vs_spherical": rms_model, "rms_vs_measured": rms_meas,
                      "want": want.tolist(), "base_rms": base, "scan": scan,
                      "slide_m": [slide0, slide0 + tb.H88_SLIDE_M], "bow_m": mid})  # fmt: skip


if __name__ == "__main__":
    main()
