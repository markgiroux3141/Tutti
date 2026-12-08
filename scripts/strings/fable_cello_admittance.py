"""The cello body's bridge admittance against its sources' printed levels
(docs/fable/CELLO_TONE_FABLE.md "The audit"). No renders: the model's |Y| at the bridge's top.

    PYTHONPATH=. OPENBLAS_NUM_THREADS=1 .venv/Scripts/python.exe \
        scripts/strings/fable_cello_admittance.py [--png]

Sources (read in cache/sources/bowed_strings/cello/):
- ZW14 Zhang & Woodhouse 2014, Tables I-II: the largest low resonance of a cello "of moderate
  quality", |Y| in dB re 1 m/(s N): steel rig 171.7 Hz Q 18.1 -25.1 dB; foam 176.5 Hz Q 18.5
  -25.6 dB; held by a player 175.1 Hz Q 13.4 -25.0 dB.
- M16 Mansour's thesis 2016, sec. 4.4: his measured cello's two dominant modes 189 / 199 Hz,
  effective masses in the bowing direction 314 g / 1170 g. The 120 g mode (172 Hz, Q 40) is his
  illustration: Mansour, Woodhouse & Scavone 2017 sec. 3.2, "in order to show the effect in a
  rather extreme form, a low effective mass of 120 g is assumed"; the thesis' later studies use
  300 g.
- I08 Inácio 2008 via Gourc 2022: main resonance 196 Hz, zeta 0.7 %, peak 0.163 m/(s N).
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from tutti.strings.violin import body as bd  # noqa: E402
from tutti.strings.violin import cello as ce  # noqa: E402

ZW14_PLAYER_DB = -25.0  # ZW14 Table II, held by a player (Q 13.4, 175.1 Hz)


def db(y: float) -> float:
    return 20 * math.log10(max(abs(y), 1e-30))


def mass_from_peak(f_hz: float, q: float, peak_db: float) -> float:
    """The one-mode effective mass whose peak Q / (m w) is ``peak_db`` re 1 m/(s N)."""
    return q / (2 * math.pi * f_hz * 10 ** (peak_db / 20))


def model_y(spec: bd.BodySpec | None = None, unit: int | None = None) -> tuple:
    spec = ce.BODY if spec is None else spec
    modes = bd.unit_modes(spec, ce.BODY_UNIT if unit is None else unit)
    b = bd.state_space(spec, modes)
    f = np.geomspace(60.0, 8000.0, 6000)
    return f, bd.admittance(b, f)


def bands(f: np.ndarray, y: np.ndarray) -> dict:
    out = {}
    for lo, hi in ((65, 150), (150, 250), (250, 500), (500, 1000), (1000, 2000), (2000, 4000)):
        sel = (f >= lo) & (f < hi)
        out[f"{lo}-{hi}"] = (
            round(db(float(np.sqrt(np.mean(np.abs(y[sel]) ** 2)))), 1),
            round(db(float(np.mean(y[sel].real))), 1),
        )
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--png", action="store_true")
    a = ap.parse_args()

    print("the sources' main low mode as one mode, m = Q / (w |Y|peak):")
    for name, f0, q, pk in (
        ("ZW14 steel rig", 171.7, 18.1, -25.1),
        ("ZW14 foam", 176.5, 18.5, -25.6),
        ("ZW14 player", 175.1, 13.4, -25.0),
        ("I08 (Gourc 2022)", 196.0, 1 / (2 * 0.007), db(0.163)),
    ):
        one_mode_kg = mass_from_peak(f0, q, pk)
        print(f"  {name:18s} {f0:6.1f} Hz Q {q:5.1f} peak {pk:6.1f} dB -> {one_mode_kg:.3f} kg")
    print("  M16 sec. 4.4, measured: 189 Hz 0.314 kg, 199 Hz 1.170 kg (the bowing direction)")
    print(f"  the model: {ce.WOLF_HZ} Hz Q {ce.WOLF_Q} m {ce.WOLF_KG} kg -> one-mode peak "
          f"{db(ce.WOLF_Q / (ce.WOLF_KG * 2 * math.pi * ce.WOLF_HZ)):.1f} dB")  # fmt: skip

    rows = {}
    for label, elim in (("bare", None), ("eliminator", ce.ELIMINATOR_FITTED)):
        spec = ce._spec(ce.WOLF_TRIM, elim)
        f, y = model_y(spec)
        sel = (f > 150) & (f < 215)
        i = int(np.argmax(np.abs(y[sel])))
        print(f"\nthe model's |Y| at the bridge's top, {label} (unit {ce.BODY_UNIT}):")
        print(f"  the largest low peak {f[sel][i]:.1f} Hz, {db(abs(y[sel][i])):.1f} dB "
              f"({abs(y[sel][i]):.3f} s/kg); ZW14's {ZW14_PLAYER_DB} dB "
              f"({10 ** (ZW14_PLAYER_DB / 20):.3f}): "
              f"{db(abs(y[sel][i])) - ZW14_PLAYER_DB:+.1f} dB")  # fmt: skip
        for fo in ce.OPEN_HZ:
            yo = bd.admittance(
                bd.state_space(spec, bd.unit_modes(spec, ce.BODY_UNIT)), np.array([fo])
            )[0]
            print(
                f"  at the open {fo:6.1f} Hz: |Y| {db(abs(yo)):6.1f} dB, "
                f"Re {yo.real:.4f}, Im {yo.imag:+.4f} s/kg"
            )
        print("  bands (rms |Y| dB, mean Re Y dB):", bands(f, y))
        rows[label] = (f, y)
    z = ce.impedances()
    print("\nstring impedances kg/s:", [round(v, 3) for v in z])
    g_stat = 1 / (4 * ce.BODY.mass_stat_kg * ce.BODY.spacing_hz)
    print(
        f"statistical modes' mean conductance 1 / (4 m df) = {g_stat:.4f} s/kg "
        f"({db(g_stat):.1f} dB)"
    )
    if a.png:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(10, 4.5))
        for label, (f, y) in rows.items():
            ax.semilogx(f, 20 * np.log10(np.abs(y)), label=f"model, {label}", lw=1)
        ax.plot(
            [175.1], [ZW14_PLAYER_DB], "ko", label="ZW14 Table II: the wolf mode held by a player"
        )
        ax.set(
            xlim=(60, 4000),
            ylim=(-70, -5),
            xlabel="Hz",
            ylabel="|Y| dB re 1 m/(s N)",
            title="The cello's bridge admittance: the model against ZW14's printed peak",
        )
        ax.set_xticks(
            [65, 100, 200, 500, 1000, 2000, 4000],
            ["65", "100", "200", "500", "1000", "2000", "4000"],
        )
        ax.grid(True, which="both", alpha=0.3)
        ax.legend()
        out = ROOT / "reports" / "strings" / "cello" / "fable" / "admittance.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        fig.tight_layout()
        fig.savefig(out, dpi=110)
        print(out)


if __name__ == "__main__":
    main()
