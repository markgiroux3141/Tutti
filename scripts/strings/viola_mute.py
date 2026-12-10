"""The viola's mute (docs/strings/VIOLA_PLAN.md VA7 group 3; the cello's method, ``cello_mute``):
a mass on a compliant clip on the bridge's top (``body.with_mute``, the violin's model,
docs/strings/VIOLIN_PLAN.md "The mute"), fitted through the viola's body as the violin's was: the
body's pressure per bridge force (``body.radiativity``) on the harmonic lines of the Philharmonia
violist's con sordino notes (a sawtooth's 1 / k force), each note's third-octave bands muted re
unmuted, the median over the notes, against his con sordino re his ordinary notes
(``reports/strings/viola/articulations/colour.json``, 26 pairs); both re their 400-1250 Hz bands,
the error the rms over the bands from 630 Hz to 8 kHz. The mute loads the drive point, so the
muted radiativity is R / (1 + Y Z), R and Y the bare body's radiativity and admittance, Z the clip
and mass's impedance (k + c s) m s / (m s^2 + c s + k): exact, and one eigen-decomposition for the
whole grid (``--check`` compares it with ``body.with_mute``).

    PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/viola_mute.py
-> reports/strings/viola/articulations/mute/fit.json
"""

from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "strings" / "viola" / "articulations" / "mute"
BANDS = (250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000, 6300, 8000)
REF = (400, 500, 630, 800, 1000, 1250)
FIT = tuple(b for b in BANDS if b >= 630)
F_MAX = 9000.0


def _bands(f: np.ndarray, p: np.ndarray) -> np.ndarray:
    out = []
    for c in BANDS:
        m = (f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))
        out.append(10 * np.log10(p[m].sum() + 1e-30))
    return np.array(out)


def main() -> None:
    from tutti.strings.viola import viola as ce
    from tutti.strings.violin import body as bd

    colour = json.loads((OUT.parent / "colour.json").read_text(encoding="utf-8"))
    real_rows = [r for r in colour["con-sord"]["rows"] if "thirds_diff_db" in r]
    midis = sorted({r["midi"] for r in real_rows if r["midi"] >= 48})
    real = np.array([np.median([r["thirds_diff_db"][str(b)] for r in real_rows]) for b in BANDS])
    ref = np.isin(BANDS, REF)
    fit = np.isin(BANDS, FIT)
    real_rel = real - real[ref].mean()

    base = ce.body()
    lines = []
    for m in midis:
        f0 = 440.0 * 2 ** ((m - 69) / 12)
        k = np.arange(1, int(F_MAX / f0) + 1)
        lines.append((k * f0, 1.0 / k))
    f_all = np.concatenate([f for f, _a in lines])
    cut = np.cumsum([f.size for f, _a in lines])[:-1]
    r_all = bd.radiativity(base, f_all)
    y_all = bd.admittance(base, f_all)
    s_all = 2j * np.pi * f_all

    def z_mute(mass, f_hz, q):
        if f_hz is None:
            return mass * s_all
        wr = 2 * np.pi * f_hz
        kk, cc = mass * wr * wr, mass * wr / q
        return (kk + cc * s_all) * mass * s_all / (mass * s_all**2 + cc * s_all + kk)

    def band_diffs(r_m):
        out = []
        for (f, a), r0, r1 in zip(lines, np.split(r_all, cut), np.split(r_m, cut), strict=True):
            out.append(_bands(f, np.abs(r1) ** 2 * a**2) - _bands(f, np.abs(r0) ** 2 * a**2))
        d = np.median(np.array(out), axis=0)
        return d - d[ref].mean()

    def score(mass, f_hz, q=2.0):
        d_rel = band_diffs(r_all / (1.0 + y_all * z_mute(mass, f_hz, q)))
        return float(np.sqrt(np.mean((d_rel - real_rel)[fit] ** 2))), d_rel

    if "--check" in sys.argv:
        f, _a = lines[len(lines) // 2]
        mb = bd.with_mute(base, 2e-3, 1000.0, 2.5)
        direct = bd.radiativity(mb, f)
        i0 = sum(g.size for g, _b in lines[: len(lines) // 2])
        closed = (r_all / (1.0 + y_all * z_mute(2e-3, 1000.0, 2.5)))[i0 : i0 + f.size]
        print("closed form vs with_mute, max rel err", float(np.max(np.abs(closed / direct - 1))))
        return

    rows = []
    for mass, f_hz, q in itertools.product(
        (1e-3, 1.5e-3, 2e-3, 3e-3, 4e-3, 5e-3, 6e-3, 8e-3, 12e-3),
        (500.0, 600.0, 800.0, 1000.0, 1150.0, 1300.0, 1450.0, 1600.0, 2000.0, 2200.0, 2500.0,
         2800.0, 3200.0, 4000.0),
        (0.5, 0.7, 1.0, 1.5, 2.5, 4.0, 6.0, 9.0, 14.0),
    ):  # fmt: skip
        err, d = score(mass, f_hz, q)
        rows.append({"mass_kg": mass, "f_hz": f_hz, "q": q, "err_db": round(err, 2),
                     "bands_rel_db": [round(float(x), 2) for x in d]})  # fmt: skip
    rows.sort(key=lambda r: r["err_db"])
    rigid = []
    for mass in (1e-3, 2e-3, 4e-3, 8e-3):
        err, d = score(mass, None)
        rigid.append({"mass_kg": mass, "err_db": round(err, 2),
                      "bands_rel_db": [round(float(x), 2) for x in d]})  # fmt: skip
    res = {
        "source": __doc__.split("\n\n")[0].replace("\n", " "),
        "notes": midis,
        "bands_hz": list(BANDS),
        "real_rel_db": [round(float(x), 2) for x in real_rel],
        "best": rows[:8],
        "rigid": rigid,
        "unmuted_rel_err_db": round(float(np.sqrt(np.mean(real_rel[fit] ** 2))), 2),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "fit.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("real  ", res["real_rel_db"])
    for r in rows[:5]:
        print(r["mass_kg"], r["f_hz"], r["q"], r["err_db"], r["bands_rel_db"])
    print("rigid", rigid, "none", res["unmuted_rel_err_db"])


if __name__ == "__main__":
    main()
