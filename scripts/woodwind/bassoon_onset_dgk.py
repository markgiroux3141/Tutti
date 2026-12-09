"""The onset's kind from the tube (decision 14 (a), 2026-12-07): Dalmont, Gilbert & Kergomard 2000's
criterion on our bassoon, and on our bassoon with Petersen 2021's measured inharmonicity.

The reed's flow into the tube u = G(pm - p), expanded about the mean: u = A p + B p^2 + C p^3 + ...
(A = -G', B = G''/2, C = -G'''/6 at the mean difference), with G Grothe's law (``bassoon_reed``:
S0 (1 - dp / pM)^gamma, Bernoulli, the reed quasi-static: its resonance ~1.8 kHz is far over 2 f1).
The tube: u_n = Y(n f) p_n. Harmonic balance to the second harmonic (DGK 2000, their Eq. 11):
    (Y1 - A) P1 = K |P1|^2 P1,  K = Re[B^2 / (2 (Y2 - Y1))] + 3 C / 4,
with Y1 = Y(f1) real at the threshold (A = Y1) and Y2 = Y(2 f1). Above the threshold A > Y1, so a
small oscillation exists (a direct onset) only if K < 0; K > 0 is an inverse onset, born large.
kappa = K / (3 |C| / 4): the second harmonic's push against the cubic's (direct below 0).

Y: main's tube with the reed channel (``bore(reed=True)``) and the reed's volume made up to Grothe's
(the lump plus the blades' pumping as a volume, B3 decision 8 (b1)); main's pp reed (paired pp lip).

"Petersen": the second resonance moved by the gap between Petersen's measured inharmonicity
(f2 / 2 f1 at the bocal's input, Fig. 2) and our tube's at the same place, through a one-mode fit of
our second peak (its height and Q kept). "modal": the fit unmoved, a check it gives our Y2 back.

    uv run python scripts/woodwind/bassoon_onset_dgk.py

Writes reports/woodwind/bassoon/pp_regime/dgk.json.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import bassoon_b3 as b3  # noqa: E402
from bassoon_passive import measured  # noqa: E402

from tutti.woodwind import bassoon as bn  # noqa: E402
from tutti.woodwind import bassoon_reed as br  # noqa: E402
from tutti.woodwind import bore_impedance as bi  # noqa: E402
from tutti.woodwind.air import RHO  # noqa: E402
from tutti.woodwind.bassoon_design import main_bassoon  # noqa: E402

OUT = ROOT / "reports/woodwind/bassoon/pp_regime"
FREQS = np.geomspace(40.0, 1400.0, 12000)


def flow(reed: br.BassoonReed):
    def g(dp: np.ndarray) -> np.ndarray:
        dp = np.asarray(dp, float)
        x = np.clip(1 - dp / reed.p_m_pa, 0.0, None)
        return reed.flow_coef * reed.s0_m2 * x**reed.gamma * np.sqrt(2 * np.clip(dp, 0, None) / RHO)

    return g


def derivs(g, d0: float, h: float) -> tuple[float, float, float]:
    """G', G'', G''' at d0 by central differences."""
    f = g(d0 + h * np.arange(-2, 3))
    d1 = (f[3] - f[1]) / (2 * h)
    d2 = (f[3] - 2 * f[2] + f[1]) / h**2
    d3 = (f[4] - 2 * f[3] + 2 * f[1] - f[0]) / (2 * h**3)
    return float(d1), float(d2), float(d3)


def threshold(g, y1: float, pm: float) -> float:
    """The mean difference where A = -G' reaches Y1, on the falling branch (above G's maximum)."""
    lo, hi = pm / 1e3, pm * (1 - 1e-6)
    grid = np.linspace(lo, hi, 4000)
    a = -np.gradient(g(grid), grid)
    k = int(np.argmax(a > y1))
    a_lo, a_hi = grid[max(k - 1, 0)], grid[k]
    for _ in range(60):
        mid = 0.5 * (a_lo + a_hi)
        if -derivs(g, mid, pm * 1e-5)[0] > y1:
            a_hi = mid
        else:
            a_lo = mid
    return 0.5 * (a_lo + a_hi)


def f1_of(y: np.ndarray, z: np.ndarray) -> float:
    """The first peak's phase zero: Im Y = 0 nearest the largest of the first few |Z| peaks."""
    pk = bi.peaks(z, FREQS, floor=0.02)
    fp = pk[0][0]
    i = int(np.searchsorted(FREQS, fp))
    j0, j1 = max(i - 200, 1), min(i + 200, FREQS.size - 1)
    im = y[j0:j1].imag
    s = np.flatnonzero(np.sign(im[1:]) != np.sign(im[:-1]))
    k = j0 + s[np.argmin(np.abs(FREQS[j0 + s] - fp))]
    t = im[k - j0] / (im[k - j0] - im[k - j0 + 1])
    return float(FREQS[k] + t * (FREQS[k + 1] - FREQS[k]))


def second_peak(z: np.ndarray, f1: float) -> tuple[float, float, float]:
    """Our second resonance near 2 f1: its frequency, |Z| at it and its Q (half-power width)."""
    band = (FREQS > 1.5 * f1) & (FREQS < 2.6 * f1)
    idx = np.flatnonzero(band)
    k = idx[int(np.argmax(np.abs(z[idx])))]
    zp = float(np.abs(z[k]))
    half = zp / math.sqrt(2)
    lo = k
    while lo > 0 and abs(z[lo]) > half:
        lo -= 1
    hi = k
    while hi < z.size - 1 and abs(z[hi]) > half:
        hi += 1
    return float(FREQS[k]), zp, float(FREQS[k] / (FREQS[hi] - FREQS[lo]))


def y_mode(f: float, fp: float, zp: float, q: float) -> complex:
    return (1 + 1j * q * (f / fp - fp / f)) / zp


def inharm_c(peaks: list[float]) -> float:
    return 1200 * math.log2(peaks[1] / (2 * peaks[0]))


def kappa(g, d0: float, y1: float, y2: complex, pm: float) -> dict:
    d1, d2, d3 = derivs(g, d0, pm * 1e-4)
    b, c = d2 / 2, -d3 / 6
    k = (b * b / (2 * (y2 - y1))).real + 0.75 * c
    return {"K": k, "kappa": k / (0.75 * abs(c)), "C": c, "B": b}


def main() -> None:
    body = main_bassoon()
    meas = measured()
    notes = list(bn.FIRST_REGISTER)
    area = np.zeros((len(notes), len(body.holes)))
    for i, n in enumerate(notes):
        for h in bn.open_holes(n):
            area[i, h] = math.pi * body.holes[h].b_m ** 2
    z_bocal = bi.input_impedance(body.bore(reed=False), area, FREQS)
    rows = []
    for i, n in enumerate(notes):
        m = b3.midi(n)
        reed = br.with_grothe_veq(
            br.embouchure(b3.lip_force_n(m, "pp", "paired")), body.reed_channel_m3()
        )
        vol = reed.volume_m3 + br.pump_volume_m3(reed)
        z = bi.input_impedance(body.bore(reed=True), area[i : i + 1], FREQS, reed_volume_m3=vol)[0]
        y = 1 / z
        f1 = f1_of(y, z)
        y1 = float(np.interp(f1, FREQS, y.real))
        y2 = complex(np.interp(2 * f1, FREQS, y.real), np.interp(2 * f1, FREQS, y.imag))
        g = flow(reed)
        d0 = threshold(g, y1, reed.p_m_pa)
        row = {"note": n, "f1_hz": round(f1, 2), "threshold_kpa": round(d0 / 1e3, 3)}
        row["y2_over_y1"] = [round(y2.real / y1, 2), round(y2.imag / y1, 2)]
        row.update({k: v for k, v in kappa(g, d0, y1, y2, reed.p_m_pa).items() if k == "kappa"})
        fp, zp, q = second_peak(z, f1)
        row["modal_kappa"] = kappa(g, d0, y1, y_mode(2 * f1, fp, zp, q), reed.p_m_pa)["kappa"]
        ours_b = [f for f, _ in bi.peaks(z_bocal[i], FREQS, floor=0.02)]
        row["inharm_ours_c"] = round(inharm_c(ours_b), 1)
        if n in meas and len(meas[n]) >= 2:
            dc = inharm_c(meas[n]) - inharm_c(ours_b)
            row["inharm_petersen_c"] = round(inharm_c(meas[n]), 1)
            fp2 = fp * 2 ** (dc / 1200)
            row["petersen_kappa"] = kappa(g, d0, y1, y_mode(2 * f1, fp2, zp, q), reed.p_m_pa)[
                "kappa"
            ]
        for k in ("kappa", "modal_kappa", "petersen_kappa"):
            if k in row:
                row[k] = round(row[k], 2)
        rows.append(row)
        print(json.dumps(row))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "dgk.json").write_text(json.dumps(rows, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
