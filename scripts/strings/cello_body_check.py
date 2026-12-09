"""The cello's body against two measured cellos (docs/strings/CELLO_PLAN.md "The body and its
radiation, session 7"): Wofford 2018's radiativity (Fig. 2.8, Pa/N at 160 cm in front, horizontal
force) and bridge mobility (Figs. 2.9 / 2.10, horizontal force and motion), digitized by
``digitize_wofford_2018.py``, against the model's (``body.radiativity`` at 1 m, scaled to 1.6 m by
1 / r; ``body.admittance``), in third octaves (power means on a 1/48-octave grid).

Also what Iowa asked of the model's radiation (``cello_split.py``'s mf free curve, a shape: its
level is free) laid on the model's radiativity: if the real cellos look like that, the free curve
is the body's and its radiation, not the string's.

    PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_body_check.py [--png] [--variant NAME]

-> reports/strings/cello/body/check.json (and .png)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
DATA = ROOT / "data" / "datasheets"
OUT = ROOT / "reports" / "strings" / "cello" / "body"
MIC_M = 1.6


def wofford() -> dict[str, tuple[np.ndarray, np.ndarray]]:
    out = {}
    for name, col in (
        ("rad_a", ("fig2_8_radiativity", "a_horizontal_Pa_per_N")),
        ("rad_b", ("fig2_8_radiativity", "b_horizontal_Pa_per_N")),
        ("mob_a", ("fig2_9_mobility_a", "hh_m_per_s_per_N")),
        ("mob_b", ("fig2_10_mobility_b", "hh_m_per_s_per_N")),
    ):
        lines = (DATA / f"wofford_2018_{col[0]}.csv").read_text(encoding="utf-8").split()
        head = lines[0].split(",")
        rows = np.array([[float(v) for v in ln.split(",")] for ln in lines[1:]])
        out[name] = (rows[:, 0], rows[:, head.index(col[1])])
    return out


def bands(f: np.ndarray, v: np.ndarray, fc: np.ndarray) -> np.ndarray:
    """Third-octave power means of |v| (dB re 1), nan where the band has no point."""
    out = np.full(fc.size, np.nan)
    for i, c in enumerate(fc):
        m = (f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6)) & np.isfinite(v)
        if m.sum() >= 2:
            out[i] = 10 * np.log10(np.mean(np.abs(v[m]) ** 2))
    return out


def model(f: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    from tutti.strings.violin import body as bd
    from tutti.strings.violin import cello as ce

    b = ce.body()
    return bd.radiativity(b, f) / MIC_M, bd.admittance(b, f)


def study() -> dict:
    import cello_tone as ct

    fc = ct.BANDS_HZ
    sel = (fc >= 63) & (fc <= 5000)
    w = wofford()
    f = w["rad_a"][0]
    rad, mob = model(f)
    res = {"bands_hz": [round(float(c), 1) for c in fc[sel]]}
    res["model_rad_db"] = bands(f, rad, fc)[sel]
    res["model_mob_db"] = bands(f, mob, fc)[sel]
    for k, (ff, v) in w.items():
        res[f"wofford_{k}_db"] = bands(ff, v, fc)[sel]
    split = ROOT / "reports" / "strings" / "cello" / "split" / "split.json"
    if split.exists():
        cur = json.loads(split.read_text(encoding="utf-8"))["curves_db"]
        asked = np.array([cur.get(str(int(round(c))), {}).get("mf", np.nan) for c in fc[sel]])
        res["model_rad_plus_iowa_curve_db"] = res["model_rad_db"] + asked
    # shapes: re each curve's 200 Hz-4 kHz mean
    mid = (fc[sel] >= 200) & (fc[sel] <= 4000)
    real = 10 * np.log10(
        0.5 * (10 ** (res["wofford_rad_a_db"] / 10) + 10 ** (res["wofford_rad_b_db"] / 10))
    )
    res["wofford_rad_mean_db"] = real
    rows = {}
    for k in ("model_rad_db", "model_rad_plus_iowa_curve_db"):
        if k in res:
            d = (res[k] - np.nanmean(res[k][mid])) - (real - np.nanmean(real[mid]))
            rows[k] = round(float(np.sqrt(np.nanmean(d[(fc[sel] >= 90)] ** 2))), 2)
    ab = (res["wofford_rad_a_db"] - np.nanmean(res["wofford_rad_a_db"][mid])) - (
        res["wofford_rad_b_db"] - np.nanmean(res["wofford_rad_b_db"][mid])
    )
    rows["cello_a_vs_b"] = round(float(np.sqrt(np.nanmean(ab[(fc[sel] >= 90)] ** 2))), 2)
    res["shape_rms_db_from_wofford_mean"] = rows
    res["level_db_200_4k"] = {
        k: round(float(np.nanmean(res[k][mid])), 1)
        for k in ("model_rad_db", "wofford_rad_a_db", "wofford_rad_b_db")
    }
    res["mobility_level_db_200_4k"] = {
        k: round(float(np.nanmean(res[k][mid])), 1)
        for k in ("model_mob_db", "wofford_mob_a_db", "wofford_mob_b_db")
    }
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--png", action="store_true")
    a = ap.parse_args()
    res = study()
    fc = np.array(res["bands_hz"])
    print("shape rms (dB, >= 90 Hz):", res["shape_rms_db_from_wofford_mean"])
    print("radiativity level 200 Hz-4 kHz:", res["level_db_200_4k"])
    print("mobility level 200 Hz-4 kHz:", res["mobility_level_db_200_4k"])
    keys = [k for k in res if k.endswith("_db") and isinstance(res[k], np.ndarray)]
    print("    Hz " + " ".join(f"{k.replace('_db', ''):>14.14s}" for k in keys))
    for i, c in enumerate(fc):
        print(f"{c:6.0f} " + " ".join(f"{res[k][i]:14.1f}" for k in keys))
    OUT.mkdir(parents=True, exist_ok=True)
    js = {k: (np.round(v, 2).tolist() if isinstance(v, np.ndarray) else v) for k, v in res.items()}
    (OUT / "check.json").write_text(json.dumps(js, indent=1) + "\n", encoding="utf-8",
                                    newline="\n")  # fmt: skip
    if a.png:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8.5, 7.5), sharex=True)
        for k, lab, st in (
            ("wofford_rad_a_db", "Wofford cello A", "-"),
            ("wofford_rad_b_db", "Wofford cello B", "-"),
            ("model_rad_db", "model (law in force), at 1.6 m", "--"),
            ("model_rad_plus_iowa_curve_db", "model + Iowa's free curve (shape)", ":"),
        ):
            if k in res:
                y = res[k]
                if k == "model_rad_plus_iowa_curve_db":  # a shape: matched to the real mean
                    mid = (fc >= 200) & (fc <= 4000)
                    y = y - np.nanmean(y[mid]) + np.nanmean(res["wofford_rad_mean_db"][mid])
                ax1.semilogx(fc, y, st, marker="o", ms=3, label=lab)
        ax1.set_ylabel("dB re 1 Pa/N")
        ax1.set_title("Radiativity, horizontal force (third octaves)")
        ax1.legend(fontsize=8)
        for k, lab, st in (
            ("wofford_mob_a_db", "Wofford cello A", "-"),
            ("wofford_mob_b_db", "Wofford cello B", "-"),
            ("model_mob_db", "model", "--"),
        ):
            ax2.semilogx(fc, res[k], st, marker="o", ms=3, label=lab)
        ax2.set_ylabel("dB re 1 m/s/N")
        ax2.set_xlabel("Hz")
        ax2.set_title("Bridge mobility, horizontal")
        ax2.legend(fontsize=8)
        for ax in (ax1, ax2):
            ax.grid(True, which="both", lw=0.3)
        fig.tight_layout()
        fig.savefig(OUT / "check.png", dpi=110)


if __name__ == "__main__":
    main()
