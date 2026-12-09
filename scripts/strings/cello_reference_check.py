"""Three recordings of real cellos against each other and against the physical model's radiated
sound (docs/strings/CELLO_PLAN.md "The body and its radiation, session 7").

Iowa MIS (anechoic, its microphone unknown) disagrees with Wofford 2018's measured radiativity times
the model's bridge force (checked against Wofford's measured piezos, ``cello_richness.py``) by ~30 dB
at 80-100 Hz and +15-25 dB above 2 kHz. Two more references break the tie:

- the Philharmonia Orchestra's cello samples (``real instrument samples/Philharmonia strings/cello/``,
  extracted from the "Strings" zip, see ``tutti.strings.violin.philharmonia``; studio, close, dry-ish;
  mono mp3 44.1 kHz): held arco-normal notes, the longest of 1.5 / 1 s, 0.3 s from the start to 0.15 s
  before the end; pianissimo / mezzo-piano / fortissimo for pp / mf / ff, the notes Iowa has at that
  dynamic (by pitch);
- URMP (Li et al. 2018; each player recorded alone in a room, close): the 11 cello stems, whole.

Each a third-octave long-term spectrum, the notes' powers summed as recorded, shape re the mean over
70 Hz-11 kHz (as ``cello_tone.py``); the model: ``compare.json``'s, the radiation law in force.

    PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_reference_check.py
-> reports/strings/cello/body/references.json, .png
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "reports" / "strings" / "cello" / "body"
PHIL_DYN = {"pp": "pianissimo", "mf": "mezzo-piano", "ff": "fortissimo"}


def _ltas(x: np.ndarray, fs: float) -> np.ndarray:
    import cello_tone as ct

    f, p = signal.welch(x - x.mean(), fs, nperseg=min(1 << 13, x.size))
    return ct._bands(f, p)


def philharmonia(dyn: str, midis: set[int]) -> tuple[np.ndarray, int]:
    from tutti.strings.violin import cello_reference as cr
    from tutti.strings.violin import philharmonia as ph

    d = cr.SAMPLES / "Philharmonia strings" / "cello"
    best: dict[int, Path] = {}
    rank = {"15": 0, "1": 1}
    for p in sorted(d.glob(f"cello_*_{PHIL_DYN[dyn]}_arco-normal.mp3")):
        note, length = p.name.split("_")[1:3]
        if length not in rank:
            continue
        m = ph._midi(note.replace("s", "#"))
        if m in midis and (m not in best or rank[length] < rank[best[m].name.split("_")[2]]):
            best[m] = p
    import soundfile as sf

    tot = 0.0
    for p in best.values():
        x, fs = sf.read(p)
        x = x if x.ndim == 1 else x.mean(axis=1)
        tot = tot + _ltas(x[int(0.3 * fs) : x.size - int(0.15 * fs)], fs)
    return tot, len(best)


def urmp() -> tuple[np.ndarray, int]:
    import soundfile as sf

    from tutti.strings.violin import cello_reference as cr

    tot, n = 0.0, 0
    for p in sorted((cr.SAMPLES / "URMP_strings" / "Dataset").glob("*/AuSep_*_vc_*.wav")):
        x, fs = sf.read(p)
        x = x if x.ndim == 1 else x.mean(axis=1)
        tot, n = tot + _ltas(x, fs), n + 1
    return tot, n


def main() -> None:
    import cello_tone as ct

    iowa = ct.iowa_bands()
    comp = json.loads(
        (ROOT / "reports/strings/cello/tone/compare.json").read_text(encoding="utf-8")
    )
    bands = ct.BANDS_HZ
    res = {"bands_hz": bands.round(1).tolist(), "by_dynamic": {}}
    u, nu = urmp()
    res["urmp_db"] = ct._shape(u).round(2).tolist()
    res["urmp_stems"] = nu
    for d in ct.VEL:
        midis = {m for _s, m in iowa[d]}
        ph, nph = philharmonia(d, midis)
        rec = {
            "iowa_db": ct._shape(sum(iowa[d].values())).round(2).tolist(),
            "philharmonia_db": ct._shape(ph).round(2).tolist(),
            "philharmonia_notes": nph,
            "iowa_notes": len(iowa[d]),
            "model_db": comp["by_dynamic"][d]["model_db"],
        }
        res["by_dynamic"][d] = rec
        fit = ct.FIT
        for k in ("philharmonia_db", "model_db"):
            dd = (np.array(rec[k]) - np.array(rec["iowa_db"]))[fit]
            rec[f"{k[:-3]}_vs_iowa_rms_db"] = round(float(np.std(dd)), 2)
        dd = (np.array(rec["model_db"]) - np.array(rec["philharmonia_db"]))[fit]
        rec["model_vs_philharmonia_rms_db"] = round(float(np.std(dd)), 2)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "references.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8",
                                         newline="\n")  # fmt: skip
    print("bands  " + " ".join(f"{int(b):>5}" for b in bands))
    print("URMP   " + " ".join(f"{x:5.1f}" for x in res["urmp_db"]), f"({nu} stems)")
    for d, r in res["by_dynamic"].items():
        print(f"--- {d}: Iowa {r['iowa_notes']} notes, Philharmonia {r['philharmonia_notes']}; "
              f"rms vs Iowa: Philharmonia {r['philharmonia_vs_iowa_rms_db']}, model "
              f"{r['model_vs_iowa_rms_db']}; model vs Philharmonia {r['model_vs_philharmonia_rms_db']}")  # fmt: skip
        for k in ("iowa_db", "philharmonia_db", "model_db"):
            print(f"{k[:6]:6s} " + " ".join(f"{x:5.1f}" for x in r[k]))
    _plot(res)


def _plot(res: dict) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axs = plt.subplots(1, 3, figsize=(15, 4.5), sharey=True)
    b = np.array(res["bands_hz"])
    for ax, (d, r) in zip(axs, res["by_dynamic"].items(), strict=True):
        ax.semilogx(b, r["iowa_db"], "k-o", ms=3, label="Iowa MIS")
        ax.semilogx(b, r["philharmonia_db"], "-o", ms=3, color="C0", label="Philharmonia")
        ax.semilogx(b, res["urmp_db"], "--", color="C2", label="URMP (pieces)")
        ax.semilogx(b, r["model_db"], "-o", ms=3, color="C3", label="model (Wofford's radiativity)")
        ax.set_title(d)
        ax.set_xlim(50, 14000)
        ax.set_ylim(-50, 20)
        ax.grid(alpha=0.3)
        ax.set_xlabel("Hz")
    axs[0].set_ylabel("dB (third octaves, re mean 70 Hz-11 kHz)")
    axs[0].legend(fontsize=8)
    fig.suptitle("Real cellos' long-term spectra against the physical model")
    fig.tight_layout()
    fig.savefig(OUT / "references.png", dpi=110)
    plt.close(fig)


if __name__ == "__main__":
    main()
