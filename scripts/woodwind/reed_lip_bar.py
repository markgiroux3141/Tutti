"""The lip as a body under a reed, on a published reed (docs/fable/REED_LAB_DESIGN.md 0.7).

Avanzini & van Walstijn 2004 (Acta Acustica 90, 537-547; Part I) model a clarinet reed as a
clamped-free bar of non-uniform thickness, bending against the mouthpiece lay, held by a lip that
is a spring and a damping over a fixed segment. Every parameter is printed (Table I, Eqs. 18-19).
van Walstijn & Avanzini 2007 (Acta Acustica 93, 435-446; Part II) distil it into a lumped reed
and print what it does: the stiffness per unit area against the pressure (Fig. 3), the
small-signal resonance and damping near threshold (Fig. 5). Their lip is a water-filled balloon.

This script replicates that reed (the static state with the lay's contact, then the small-signal
response around it, in the frequency domain) and then relaxes one thing: the lip's small-signal
impedance on the same segment, the static state kept. Gazengel et al. 2007 Table 1 gives a human
lower lip and a glycerin lip as a mass, a damping and a compliance (measured under a plate whose
area is not the reed's: an order of magnitude). The question: is the tip's compliance for fast
pressure smaller than for slow (the two-rate reed), under which lips, by how much, from where?

    uv run python scripts/woodwind/reed_lip_bar.py          # ~20 s

Writes reports/woodwind/bassoon/reed_lab/lip_bar.json. A single reed in one dimension, the
pressure uniform along it as in the paper: it tests the mechanism on sourced numbers, it is not
the bassoon's reed.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports/woodwind/bassoon/reed_lab"

# Avanzini & van Walstijn 2004 Table I (M: measured, C: tuned in their simulations).
L_M = 34e-3  # the reed's free length when clamped (M)
W_M = 13e-3  # width (M)
RHO = 500.0  # kg/m^3 (M)
YOUNG = 5.6e9  # N/m^2 (C)
ETA_S = 6.0e-7  # viscoelastic constant (C)
GAMMA_AIR = 100.0  # 1/s (C)
L0_M = 9e-3  # the lay's flat part (M)
K_LAY = 1e8  # N/m^2, the lay's contact stiffness per length (C)
X_LIP = 22e-3  # the lip's place from the clamp (M)
Y_LIP = 3.85e-3  # the uncompressed lip's top (C: set for a rest tip opening of 0.4 mm)
LIP_LEN = 9e-3  # the contact segment (M)
K_LIP = 6.5e4  # N/m^2, the balloon's stiffness per length (M)
GAMMA_LIP = 16000.0  # 1/s, the lip's added damping on the segment (C)
REST_OPENING = 4e-4  # m, their embouchure
DP_PA = 1000.0  # the working point: their threshold region (Part II Fig. 5)


def thickness(x: np.ndarray) -> np.ndarray:
    """Eq. 19: the Rico Plasticover's effective thickness (m), x from the clamp."""
    return 2.2633e-3 - 4.9483e-2 * x - 4.444 * x**2 + 2.0126e2 * x**3 - 2.4385e3 * x**4


def lay(x: np.ndarray) -> np.ndarray:
    """Eq. 18: the Bundy mouthpiece's lay (m), flat to L0."""
    d = np.clip(x - L0_M, 0.0, None)
    return 1.6181 * d**2 + 1.8604 * d**3 + 5.5077e2 * d**4


# Gazengel et al. 2007 Table 1, "LIP": mass (g), damping (N s/m), compliance (um/N).
GAZENGEL_LIPS = {
    "human small": (6.3, 5.8, 300.0),
    "human medium": (2.0, 13.0, 55.0),
    "human high": (2.0, 29.0, 11.0),
    "glycerin small": (1.8, 0.7, 1400.0),
    "glycerin medium": (2.8, 1.15, 434.0),
    "glycerin high": (2.6, 2.7, 163.0),
}


class Bar:
    def __init__(self, n: int = 200) -> None:  # their N (0.17 mm)
        self.n = n
        self.h = L_M / n
        self.x = np.linspace(0.0, L_M, n + 1)[1:]  # nodes 1..n (node 0 clamped)
        b = thickness(self.x)
        self.b = b
        self.m = RHO * W_M * b * self.h
        self.m[-1] *= 0.5
        # curvature at nodes 0..n-1 from the deflections (y_0 = 0, y_-1 = y_1: clamped)
        bm = np.zeros((n, n))
        bm[0, 0] = 2.0
        for i in range(1, n):
            bm[i, i - 1] = -2.0
            bm[i, i] = 1.0
            if i >= 2:
                bm[i, i - 2] = 1.0
        bm /= self.h**2
        xi = np.linspace(0.0, L_M, n + 1)[:-1]
        ei = YOUNG * W_M * thickness(xi) ** 3 / 12.0 * self.h
        ei[0] *= 0.5
        self.k = bm.T @ (ei[:, None] * bm)
        self.seg = np.abs(self.x - X_LIP) <= LIP_LEN / 2
        self.ylay = lay(self.x)
        self._act = self.x <= L0_M

    def modes(self) -> np.ndarray:
        r = 1.0 / np.sqrt(self.m)
        w2 = np.linalg.eigvalsh(r[:, None] * self.k * r[None, :])
        return np.sqrt(w2[:3]) / (2 * math.pi)

    def static(self, dp: float, k_lip: float, y_lip: float) -> tuple[np.ndarray, np.ndarray]:
        """The rest shape under a uniform pressure, the lip's spring and the lay's contact (the
        contact set found from the last call's; raises if it does not settle)."""
        act = self._act.copy()
        for _ in range(300):
            a = self.k + np.diag(self.h * (k_lip * self.seg + K_LAY * act))
            f = self.h * (W_M * dp + k_lip * self.seg * (y_lip + self.b) + K_LAY * act * self.ylay)
            f[-1] -= 0.5 * self.h * W_M * dp
            y = np.linalg.solve(a, f)
            new = y > self.ylay
            if np.array_equal(new, act):
                self._act = act
                return y, act
            act = new
        raise RuntimeError("the lay's contact set did not settle")

    def set_lip(self, k_lip: float, dp: float = 0.0) -> float:
        """The lip's place for the rest tip opening of 0.4 mm (their embouchure), by bisection."""
        lo, hi = -5e-3, 20e-3
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            y, _ = self.static(dp, k_lip, mid)
            if self.ylay[-1] - y[-1] > REST_OPENING:
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)

    def response(self, f_hz: np.ndarray, act: np.ndarray, k_lip: float, c_lip: np.ndarray,
                 m_lip: float) -> np.ndarray:  # fmt: skip
        """The tip's small motion per pascal (m/Pa) around a static state: the contact set held,
        the lip a spring, a damping and a mass per length on the segment."""
        load = self.h * W_M * np.ones(self.n)
        load[-1] *= 0.5
        out = np.zeros(f_hz.size, complex)
        for j, f in enumerate(f_hz):
            w = 2 * math.pi * f
            z = (k_lip - w * w * m_lip) * self.seg * self.h + 1j * w * c_lip * self.h
            a = (
                self.k * (1 + 1j * w * ETA_S)
                + np.diag(z + K_LAY * act * self.h)
                + np.diag(-w * w * self.m + 1j * w * GAMMA_AIR * self.m)
            )
            out[j] = np.linalg.solve(a, load)[-1]
        return out


def peak(f: np.ndarray, h: np.ndarray, above: float = 1000.0) -> tuple[float, float]:
    """The tallest resonance above ``above`` Hz and its half-power width (rad/s)."""
    mag = np.abs(h)
    sel = np.where(f > above)[0]
    i = int(sel[np.argmax(mag[sel])])
    half = mag[i] / math.sqrt(2)
    lo = i
    while lo > 0 and mag[lo] > half:
        lo -= 1
    hi = i
    while hi < f.size - 1 and mag[hi] > half:
        hi += 1
    return float(f[i]), float(2 * math.pi * (f[hi] - f[lo]))


def main() -> None:
    bar = Bar()
    res: dict = {}
    f1 = bar.modes()
    print(f"the bare reed, clamped-free: {f1[0]:.0f} / {f1[1]:.0f} / {f1[2]:.0f} Hz "
          "(Part I Table II: 1405-1408 Hz)")  # fmt: skip
    y, _ = bar.static(0.0, K_LIP, Y_LIP)
    open_mm = (bar.ylay[-1] - y[-1]) * 1e3
    print(f"the lip at the printed y_lip 3.85 mm: rest tip opening {open_mm:.3f} mm "
          "(theirs 0.400: the datum of y_lip is not ours)")  # fmt: skip
    y_lip = bar.set_lip(K_LIP)
    y0, act0 = bar.static(0.0, K_LIP, y_lip)
    force = float(np.sum(K_LIP * (y_lip - y0 + bar.b) * bar.seg) * bar.h)
    print(f"the lip set for their rest opening of 0.400 mm: y_lip {y_lip * 1e3:.2f} mm, lip force "
          f"{force:.2f} N, the reed leaves the lay at {bar.x[act0][-1] * 1e3:.1f} mm")  # fmt: skip
    ka = {}
    for dp in (500.0, 1000.0, 1500.0, 3000.0, 5000.0, 8000.0):
        yd, _ = bar.static(dp, K_LIP, y_lip)
        ka[dp] = dp / (yd[-1] - y0[-1])
    print("static stiffness per area, 1e7 N/m^3 (Part II Fig. 3: 0.75 to 1550 Pa, ~1.0 at 3000, "
          "~1.3 at 5000, ~2.1 at 8000): "
          + "  ".join(f"{dp:.0f}: {v / 1e7:.2f}" for dp, v in ka.items()))  # fmt: skip
    f = np.concatenate([np.array([1.0]), np.arange(20.0, 4000.0, 10.0)])
    _, act = bar.static(DP_PA, K_LIP, y_lip)
    c_bal = GAMMA_LIP * RHO * W_M * bar.b * bar.seg
    h = bar.response(f, act, K_LIP, c_bal, 0.0)
    fr, bw = peak(f, h)
    print(f"small signal at {DP_PA:.0f} Pa: resonance {fr:.0f} Hz, half-power width {bw:.0f} rad/s "
          "(Part II Fig. 5: 1890-1910 Hz, g 2750-3100 1/s)")  # fmt: skip
    res["replica"] = {"f_bare_hz": [float(v) for v in f1], "y_lip_m": y_lip, "lip_force_n": force,
                      "ka": {str(k): float(v) for k, v in ka.items()}, "fr_hz": fr,
                      "g_rad_s": bw}  # fmt: skip

    lips: dict[str, tuple[float, np.ndarray, float]] = {
        "their balloon": (K_LIP, c_bal, 0.0),
        "pinned at the lip": (1e12, 0.0 * c_bal, 0.0),
    }
    for name, (m_g, c, comp) in GAZENGEL_LIPS.items():
        lips[name] = (1e6 / comp / LIP_LEN, c / LIP_LEN * bar.seg, m_g * 1e-3 / LIP_LEN)
    m_g, c, comp = GAZENGEL_LIPS["human small"]
    lips["human small, no mass"] = (1e6 / comp / LIP_LEN, c / LIP_LEN * bar.seg, 0.0)
    lips["human small, no damping"] = (1e6 / comp / LIP_LEN, 0.0 * c_bal, m_g * 1e-3 / LIP_LEN)
    lips["balloon's spring, human small's mass and damping"] = (
        K_LIP, c / LIP_LEN * bar.seg, m_g * 1e-3 / LIP_LEN)  # fmt: skip
    probes = (100.0, 200.0, 300.0, 400.0, 500.0, 650.0, 800.0, 1000.0, 1200.0, 1500.0)
    print(f"\nthe same static state ({force:.2f} N, 0.4 mm, {DP_PA:.0f} Pa); the lip's "
          "small-signal spring, damping and mass on the 9 mm segment changed:")  # fmt: skip
    print("lip | static um/kPa | static / fast stiffness: tip motion re its own static (dB) at "
          + ", ".join(f"{p:.0f}" for p in probes) + " Hz | lag (deg) at 200 / 500 / 800 Hz | "
          "resonance Hz, width rad/s")  # fmt: skip
    for name, (k_lip, c_lip, m_lip) in lips.items():
        h = bar.response(f, act, k_lip, c_lip, m_lip)
        h0 = h[0]
        at = {p: h[int(np.argmin(np.abs(f - p)))] / h0 for p in probes}
        db = "  ".join(f"{20 * math.log10(abs(v)):+.1f}" for v in at.values())
        lag = " / ".join(f"{-math.degrees(np.angle(at[p])):.0f}" for p in (200.0, 500.0, 800.0))
        fr, bw = peak(f, h)
        print(f"{name:48s} | {abs(h0) * 1e9:6.1f} | {db} | {lag} | {fr:.0f}, {bw:.0f}")
        res[name] = {
            "k_lip_n_m2": k_lip, "m_lip_kg_m": m_lip, "static_m_pa": float(abs(h0)),
            "f_hz": [float(v) for v in f],
            "mag_db": [float(20 * math.log10(abs(v / h0))) for v in h],
            "lag_deg": [float(-math.degrees(np.angle(v / h0))) for v in h],
            "fr_hz": fr, "g_rad_s": bw,
        }  # fmt: skip
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "lip_bar.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
