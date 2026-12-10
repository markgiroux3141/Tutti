"""VA2: the viola's body fitted to Maestre 2013's measured |Yhh| (``tutti.strings.viola.body_fit``),
saved to config/strings/viola/body.json, with its modes listed and the fit's error in third octaves.

    .venv/Scripts/python.exe scripts/strings/viola_body_fit.py [--plot]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tutti.strings.viola import body_fit as bf  # noqa: E402
from tutti.strings.violin import body_fit as vf  # noqa: E402

OUT = ROOT / "reports" / "strings" / "viola" / "body"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plot", action="store_true")
    a = ap.parse_args()
    body = bf.fit()
    bf.save(body)
    print(body["fit"])
    print(body["tail"])
    for m in body["modes"]:
        if m["f_hz"] < 2500:
            y = m["q"] / (2 * np.pi * m["f_hz"] * m["mass_kg"])
            print(f"  {m['name']:9s} {m['f_hz']:8.1f} Hz  Q {m['q']:6.1f}  m {m['mass_kg']:.4f} kg  "
                  f"peak {y:.4f} m/s/N")  # fmt: skip
    f, y = bf.measured()
    mod = vf.modal_admittance(f, bf.modes(body))
    for c in 10 ** (np.arange(21, 41) / 10):
        m = (f >= c * 2 ** (-1 / 6)) & (f < c * 2 ** (1 / 6))
        d = 10 * np.log10(np.mean(np.abs(mod[m]) ** 2) / np.mean(np.abs(y[m]) ** 2))
        print(
            f"  {c:7.0f} Hz  meas {10 * np.log10(np.mean(np.abs(y[m]) ** 2)):6.1f} dB  model {d:+5.1f}"
        )
    if a.plot:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        OUT.mkdir(parents=True, exist_ok=True)
        fig, ax = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
        ax[0].semilogx(f, 20 * np.log10(np.abs(y)), "k", label="Maestre 2013 viola (measured)")
        for u in (1, 2, 3):
            ax[0].semilogx(f, 20 * np.log10(np.abs(vf.modal_admittance(f, bf.modes(body, u)))),
                           lw=0.8, label=f"model, draw {u}")  # fmt: skip
        ax[0].set_ylabel("|Yhh| dB re 1 m/s/N")
        ax[0].legend()
        ax[1].semilogx(f, np.degrees(np.angle(y)), "k")
        ax[1].semilogx(f, np.degrees(np.angle(mod)), lw=0.8)
        ax[1].set_ylabel("phase deg")
        ax[1].set_xlabel("Hz")
        for x in ax:
            x.axvline(bf.F_FROM_HZ, color="0.7", ls=":")
            x.grid(alpha=0.3)
        fig.tight_layout()
        fig.savefig(OUT / "fit.png", dpi=110)


if __name__ == "__main__":
    main()
