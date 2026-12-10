"""Is Maestre et al. 2013's "dB" re 1 m/s/N? Their cello's measured |Yhh| against Wofford 2018's two
measured cellos (Figs. 2.9 / 2.10, hh), in third-octave bands, and the three Maestre instruments'
broad levels side by side (the viola should sit between the violin and the cello).

    .venv/Scripts/python.exe scripts/strings/viola_maestre_check.py

Reads data/datasheets/maestre_2013_*_measured.csv (scripts/strings/digitize_maestre_2013.py) and
wofford_2018_fig2_{9,10}_mobility_{a,b}.csv (scripts/strings/digitize_wofford_2018.py).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

DS = Path(__file__).resolve().parents[2] / "data" / "datasheets"
BANDS = 1000.0 * 2.0 ** (np.arange(-10, 8) / 3)  # 100 Hz - 5 kHz third-octave centres


def _read(name: str, col: str) -> tuple[np.ndarray, np.ndarray]:
    lines = (DS / name).read_text(encoding="utf-8").splitlines()
    head = lines[0].split(",")
    a = np.array([[float(v) for v in ln.split(",")] for ln in lines[1:]])
    return a[:, 0], a[:, head.index(col)]


def _bands(f: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Each band's mean of |Y|^2 (the power a broadband force would put in), in dB re 1 m/s/N."""
    out = []
    for fc in BANDS:
        m = (f >= fc * 2 ** (-1 / 6)) & (f < fc * 2 ** (1 / 6)) & np.isfinite(y)
        out.append(10 * np.log10(np.mean(y[m] ** 2)) if m.any() else np.nan)
    return np.array(out)


def main() -> None:
    curves = {}
    for inst in ("violin", "viola", "cello"):
        curves[f"maestre_{inst}"] = _bands(
            *_read(f"maestre_2013_{inst}_measured.csv", "hh_m_s_per_n")
        )
    curves["wofford_a"] = _bands(*_read("wofford_2018_fig2_9_mobility_a.csv", "hh_m_per_s_per_N"))
    curves["wofford_b"] = _bands(*_read("wofford_2018_fig2_10_mobility_b.csv", "hh_m_per_s_per_N"))
    names = list(curves)
    print("third-octave |Yhh|^2 means, dB re 1 m/s/N")
    print("   Hz  " + "".join(f"{n:>15s}" for n in names))
    for i, fc in enumerate(BANDS):
        print(f"{fc:6.0f} " + "".join(f"{curves[n][i]:15.1f}" for n in names))
    for ref in ("wofford_a", "wofford_b"):
        d = curves["maestre_cello"] - curves[ref]
        ok = np.isfinite(d)
        lo, hi = np.percentile(d[ok], 10), np.percentile(d[ok], 90)
        print(
            f"Maestre's cello - {ref}: median {np.median(d[ok]):+.1f} dB, "
            f"spread (10-90 %) {lo:+.1f} .. {hi:+.1f} dB"
        )
    d = curves["wofford_a"] - curves["wofford_b"]
    print(
        f"(Wofford's A - B, two real cellos: median {np.nanmedian(d):+.1f} dB, "
        f"10-90 % {np.nanpercentile(d, 10):+.1f} .. {np.nanpercentile(d, 90):+.1f} dB)"
    )
    for inst in ("violin", "viola"):
        d = curves[f"maestre_{inst}"] - curves["maestre_cello"]
        print(f"Maestre's {inst} - cello: median {np.nanmedian(d):+.1f} dB")


if __name__ == "__main__":
    main()
