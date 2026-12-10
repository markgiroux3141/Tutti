"""The double bass's mute (docs/strings/BASS_PLAN.md "The mute"): a mass on a compliant clip on the
bridge's top (``body.with_mute``, the violin's model), fitted through the bass's body the way the
cello's was (``scripts/strings/cello_mute.py``). The body's pressure per bridge force
(``body.radiativity``) is taken on the harmonic lines of the Philharmonia bassist's con sordino
notes (a sawtooth's 1 / k force); each note's third-octave bands are muted re unmuted, and the
median is taken over the notes. That is compared with his con sordino notes re his ordinary notes
(``reports/strings/bass/articulations/reference.json``, 21 pairs at f and mf). Both are taken re a
reference band, and the error is the rms over the fit bands. The muted radiativity is R / (1 + Y Z)
(exact; ``--check`` compares it with ``body.with_mute``).

The bass's reference band is the question: re 400-1250 Hz (the cello's) his muted top rises 4-6 dB,
which is what a mute that cuts 630-1250 Hz does to a ratio. So the fit runs re 400-1250 Hz and re
250-500 Hz and reports both, and a third score with a free level offset over every band ("all"),
which no notch can hide in.

Grid: mass 3-80 g, clip 150-3000 Hz, Q 1-14 (provisional: model knowledge; rubber and wooden bass
mutes weigh some tens of grams, heavy practice mutes 100 g or more).

    OPENBLAS_NUM_THREADS=1 .venv/Scripts/python.exe scripts/strings/bass_mute.py
-> reports/strings/bass/articulations/mute/fit.json
"""

from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "reports" / "strings" / "bass" / "articulations" / "mute"
BANDS = (250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000, 6300, 8000)
REFS = {"400-1250": (400, 500, 630, 800, 1000, 1250), "250-500": (250, 315, 400, 500), "all": None}
F_MAX = 9000.0
MASSES = (3e-3, 5e-3, 8e-3, 12e-3, 18e-3, 25e-3, 35e-3, 50e-3, 80e-3)
CLIPS = (
    150.0,
    200.0,
    300.0,
    400.0,
    500.0,
    650.0,
    800.0,
    1000.0,
    1300.0,
    1600.0,
    2000.0,
    2500.0,
    3000.0,
)
QS = (1.0, 1.5, 2.5, 4.0, 6.0, 9.0, 14.0)


def _bands(f: np.ndarray, p: np.ndarray) -> np.ndarray:
    out = []
    for c in BANDS:
        m = (f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))
        out.append(10 * np.log10(p[m].sum() + 1e-30))
    return np.array(out)


def main() -> None:
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import body as bd

    reference = json.loads((OUT.parent / "reference.json").read_text(encoding="utf-8"))
    real_rows = [r for r in reference["colours"]["con-sord"]["rows"] if "thirds_diff_db" in r]
    midis = sorted({r["midi"] for r in real_rows})
    diffs = np.array([[r["thirds_diff_db"][str(b)] for b in BANDS] for r in real_rows])
    real = np.median(diffs, axis=0)
    spread = np.percentile(diffs, [25, 75], axis=0)

    base = db.body()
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
        return np.median(np.array(out), axis=0)

    if "--check" in sys.argv:
        f, _a = lines[len(lines) // 2]
        mb = bd.with_mute(base, 20e-3, 500.0, 2.5)
        direct = bd.radiativity(mb, f)
        i0 = sum(g.size for g, _b in lines[: len(lines) // 2])
        closed = (r_all / (1.0 + y_all * z_mute(20e-3, 500.0, 2.5)))[i0 : i0 + f.size]
        print("closed form vs with_mute, max rel err", float(np.max(np.abs(closed / direct - 1))))
        return

    grid = []
    for mass, f_hz, q in itertools.product(MASSES, CLIPS, QS):
        grid.append(((mass, f_hz, q), band_diffs(r_all / (1.0 + y_all * z_mute(mass, f_hz, q)))))
    for mass in MASSES:
        grid.append(
            ((mass, None, None), band_diffs(r_all / (1.0 + y_all * z_mute(mass, None, None))))
        )

    res = {
        "source": __doc__.split("\n\n")[0].replace("\n", " "),
        "notes": midis,
        "pairs": len(real_rows),
        "bands_hz": list(BANDS),
        "real_abs_db": [round(float(x), 2) for x in real],
        "real_iqr_db": [[round(float(a), 1), round(float(b), 1)] for a, b in spread.T],
        "fits": {},
    }
    for ref_name, ref_bands in REFS.items():
        ref = np.isin(BANDS, ref_bands) if ref_bands else np.ones(len(BANDS), bool)
        fit = ~ref if ref_bands else ref
        real_rel = real - real[ref].mean()
        rows = []
        for (mass, f_hz, q), d in grid:
            d_rel = d - d[ref].mean()
            err = float(np.sqrt(np.mean((d_rel - real_rel)[fit] ** 2)))
            rows.append({"mass_kg": mass, "f_hz": f_hz, "q": q, "err_db": round(err, 2),
                         "bands_rel_db": [round(float(x), 2) for x in d_rel],
                         "drop_db": round(float(d[ref].mean()), 2)})  # fmt: skip
        rows.sort(key=lambda r: r["err_db"])
        res["fits"][ref_name] = {
            "real_rel_db": [round(float(x), 2) for x in real_rel],
            "unmuted_err_db": round(float(np.sqrt(np.mean(real_rel[fit] ** 2))), 2),
            "best": rows[:8],
        }
        print(ref_name, "real", res["fits"][ref_name]["real_rel_db"])
        print("  none", res["fits"][ref_name]["unmuted_err_db"])
        for r in rows[:5]:
            print(
                " ", r["mass_kg"], r["f_hz"], r["q"], r["err_db"], r["drop_db"], r["bands_rel_db"]
            )
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "fit.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
