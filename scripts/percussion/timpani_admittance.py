"""The point admittance at the strike point against Fleischer 1/05 Abb. 38 (TI4).

Fleischer measured the large Kolberg drum's (his "Pauke II") admittance at the usual strike point,
12 cm from the rim, at D / A / d, each plot normalized so that no peak is clipped. The peaks'
heights re the principal's are read off the figure here (by eye, +-0.03 of the plot's unit) and
compared with the model's |v / F| at the same point, with the stand-in decays the stroke uses
(`timpani_first.stand_rates`) and without them (the head and the air alone).

    python scripts/percussion/timpani_admittance.py            # A2 and D3 (cached modes)

Writes reports/percussion/timpani/response/admittance.json and a plot (git-ignored).
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "percussion" / "timpani" / "response"

# Abb. 38's peaks (normalized |Y|), read off the figure for this work: the (m,1) partials and (0,1).
ABB38 = {
    "D2": {"11": 0.95, "21": 0.93, "31": 0.78},
    "A2": {"11": 0.82, "21": 1.28, "31": 1.60, "41": 1.42, "51": 1.48},
    "D3": {"01": 0.33, "11": 0.37, "21": 0.93, "31": 1.13, "41": 1.30, "51": 1.25},
}


def _first():
    spec = importlib.util.spec_from_file_location(
        "timpani_first", ROOT / "scripts/percussion/timpani_first.py"
    )
    mod = importlib.util.module_from_spec(spec)
    sys.modules["timpani_first"] = mod
    spec.loader.exec_module(mod)
    return mod


def admittance(md, f_hz, extra=None, mass_kg=0.0):
    """|v / F| at the strike point: j w times the modal sum of the window's displacement.

    With ``mass_kg`` the impedance head's mass below its force gauge rides on the head: the gauge
    reads F + j w m v, so the measured admittance is Y / (1 + j w m Y) (Fleischer 1/05 p. 79:
    "an additional mass of a few grams")."""
    om = md.omega + (1j * extra if extra is not None else 0)
    w = 2 * np.pi * f_hz[:, None]
    a = md.win * md.drive
    W = np.sum(a / (w - om) - np.conj(a) / (w + np.conj(om)), axis=1)
    Y = 1j * 2 * np.pi * f_hz * W
    return np.abs(Y / (1 + 1j * 2 * np.pi * f_hz * mass_kg * Y))


def lines(f_hz, Y, df_hz):
    """|Y| as an analyzer with lines df_hz apart shows it: the rms over each line's width."""
    if not df_hz:
        return Y
    k = np.floor(f_hz / df_hz).astype(int)
    s = np.bincount(k, Y**2) / np.maximum(np.bincount(k), 1)
    return np.sqrt(s[k])


def peaks(md, f_hz, Y):
    out = {}
    hz = md.omega.real / 2 / np.pi
    for lab in ("01", "11", "21", "31", "41", "51"):
        sel = [i for i, x in enumerate(md.label) if x == lab and md.coupled[i]]
        if not sel:
            continue
        f0 = hz[sel[0]]
        b = (f_hz > f0 * 0.94) & (f_hz < f0 * 1.03)
        out[lab] = {"hz": float(f0), "y": float(Y[b].max())}
    return out


def main():
    fm = _first()
    f = np.arange(1.0, 520.0, 0.02)
    res = {}
    for tu in ("A2", "D3"):
        _, md = fm.setup(tu)
        ex = fm.stand_rates(md, tu)
        row = {}
        for name, e, df, mk in (
            ("stand", ex, 0.0, 0.0),
            ("head_only", None, 0.0, 0.0),
            ("stand_800", ex, 500 / 800, 0.0),
            ("stand_400", ex, 500 / 400, 0.0),
            ("mass_1g", ex, 500 / 400, 0.001),
            ("mass_2g", ex, 500 / 400, 0.002),
            ("mass_3g", ex, 500 / 400, 0.003),
            ("mass_4g", ex, 500 / 400, 0.004),
        ):
            Y = lines(f, admittance(md, f, e, mk), df)
            pk = peaks(md, f, Y)
            y11 = pk["11"]["y"]
            row[name] = {k: {"hz": v["hz"], "re_11": v["y"] / y11} for k, v in pk.items()}
            if name in ("stand", "head_only"):
                row[name + "_curve"] = [float(f"{y:.4g}") for y in Y[::10]]
        meas = ABB38[tu]
        row["abb38_re_11"] = {k: v / meas["11"] for k, v in meas.items()}
        res[tu] = row
        print(tu)
        for k in meas:
            m = meas[k] / meas["11"]
            s = row["stand"].get(k, {}).get("re_11")
            h = row["head_only"].get(k, {}).get("re_11")
            s8 = row["stand_800"].get(k, {}).get("re_11")
            s4 = row["stand_400"].get(k, {}).get("re_11")
            hz = row["stand"].get(k, {}).get("hz")
            print(
                f"  ({k[0]},{k[1]}) {hz:7.1f} Hz  measured {m:5.2f}  model {s:5.2f}"
                f" ({20 * np.log10(s / m):+5.1f} dB)  head only {h:5.2f};"
                f" on 800 lines {s8:5.2f} ({20 * np.log10(s8 / m):+5.1f} dB),"
                f" 400 lines {s4:5.2f} ({20 * np.log10(s4 / m):+5.1f} dB)"
            )
            print(
                "      with the gauge's mass (400 lines): "
                + "  ".join(
                    f"{g} g {20 * np.log10(row[f'mass_{g}g'][k]['re_11'] / m):+5.1f} dB"
                    for g in (1, 2, 3, 4)
                )
            )
        for g in (1, 2, 3, 4):
            d = [
                20 * np.log10(row[f"mass_{g}g"][k]["re_11"] / (meas[k] / meas["11"]))
                for k in meas
                if k != "11"
            ]
            row[f"mass_{g}g_rms_db"] = float(np.sqrt(np.mean(np.square(d))))
            print(f"    {g} g: rms {row[f'mass_{g}g_rms_db']:.1f} dB over the other peaks")
    res["f_hz"] = [round(float(x), 2) for x in f[::10]]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "admittance.json").write_text(json.dumps(res), encoding="utf-8", newline="\n")
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, axs = plt.subplots(2, 1, figsize=(7, 5.5))
        for ax, tu in zip(axs, ("A2", "D3"), strict=True):
            for name in ("stand", "head_only"):
                Y = np.array(res[tu][name + "_curve"])
                y11 = max(Y[(np.array(res["f_hz"]) > 0.97 * res[tu][name]["11"]["hz"])])
                ax.plot(res["f_hz"], Y / y11 * ABB38[tu]["11"], lw=0.8, label=name)
            for k, v in ABB38[tu].items():
                ax.plot(res[tu]["stand"][k]["hz"], v, "kx")
            ax.set_xlim(0, 500)
            ax.set_ylim(0, 2.2)
            ax.set_title(f"{tu}: |v / F| at 12 cm from the rim (x: Fleischer Abb. 38)")
            ax.legend()
        fig.tight_layout()
        fig.savefig(OUT / "admittance.png", dpi=120)
    except Exception as e:  # noqa: BLE001
        print("no plot:", e)


if __name__ == "__main__":
    main()
