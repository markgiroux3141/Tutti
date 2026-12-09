"""C#4 at pp, our tone against the real cellists' (docs/strings/CELLO_PLAN.md "The stopped notes'
lean"): the note on the C string (Iowa's "sul C" take) and on the A string (the usual fingering;
Iowa's A-string take, the Philharmonia cellist's 1 s and 1.5 s notes), the model's over six seeds of
the tone set's render. Per take the harmonics' levels re the strongest (a steady stretch) and the
third-octave shape re 400-1250 Hz; ours minus theirs. -> reports/strings/cello/ring/cs4/ (WAVs at
-20 LUFS, tone.json)

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_cs4_tone.py
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "reports" / "strings" / "cello" / "ring" / "cs4"
FS = 48000
MIDI = 61
F0 = 440 * 2 ** ((MIDI - 69) / 12)
N_H = 12
BANDS = 1000 * 2.0 ** (np.arange(-6, 11) / 3)  # 250 Hz .. 10 kHz
REF = (BANDS > 350) & (BANDS < 1400)


def measure(x: np.ndarray, fs: float) -> dict:
    x = np.asarray(x, float)
    if int(fs) != FS:
        x = signal.resample_poly(x, FS, int(fs))
    f, p = signal.welch(x, FS, nperseg=1 << 14)
    h = np.array([p[np.abs(f - n * F0) < 0.25 * F0].max() for n in range(1, N_H + 1)])
    hd = 10 * np.log10(h / h.max())
    bands = np.array([p[(f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))].sum() for c in BANDS])
    bd = 10 * np.log10(bands / bands[REF].mean())
    return {
        "harm_db": [round(float(v), 1) for v in hd],
        "bands_db": [round(float(v), 1) for v in bd],
    }


def ours(job: tuple) -> tuple:
    string, seed = job
    from tutti.strings.violin import cello as ce
    from tutti.woodwind.air import Event

    ev = [Event(0.05, MIDI, True, 0.2), Event(2.0, MIDI, False)]
    ctl = ce.perform(ev, 2.3, seed=seed, natural=True, vibrato=False, only_string=string)
    out = ce.simulate(ctl)
    x = ce.to_wav(np.asarray(out["radiated"], float), FS)
    return string, seed, x


def main() -> None:
    import fable_cello_listen as li

    from tutti.strings.violin import cello_reference as cr
    from tutti.strings.violin import philharmonia as ph

    OUT.mkdir(parents=True, exist_ok=True)
    li.OUT = OUT
    takes: dict[str, list[dict]] = {}
    jobs = [(s, 1000 + MIDI + 100 * s + k) for s in (0, 3) for k in range(6)]
    with ProcessPoolExecutor(12) as ex:
        for s, seed, x in ex.map(ours, jobs):
            lab = f"ours_{'sulC' if s == 0 else 'A'}"
            takes.setdefault(lab, []).append(measure(x[int(0.8 * FS) : int(1.9 * FS)], FS))
            if seed % 100 == (1000 + MIDI) % 100:
                li.write(f"Cs4_pp_{lab}", x)
    held = cr.held_notes("pp")
    for s, lab in ((0, "iowa_sulC"), (3, "iowa_A")):
        if (s, MIDI) in held:
            x = held[(s, MIDI)]
            takes[lab] = [measure(x, 44100.0)]
            li.write(f"Cs4_pp_{lab}", signal.resample_poly(np.asarray(x, float), 160, 147))
    for smp in ph.samples("arco-normal", "pianissimo", instrument="cello"):
        if smp.midi == MIDI:
            x, fs = ph.load(smp)
            x = np.asarray(x, float)
            a = int(0.25 * fs)
            seg = x[a : max(x.size - a, a + int(0.3 * fs))]
            lab = "phil_A"
            takes.setdefault(lab, []).append(measure(seg, fs))
            li.write(f"Cs4_pp_phil_{Path(str(smp.path)).stem}", np.asarray(x, float))
    res = {"bands_hz": [round(float(c)) for c in BANDS], "takes": {}}
    for lab, ms in takes.items():
        res["takes"][lab] = {
            "n": len(ms),
            "harm_db": np.round(np.median([m["harm_db"] for m in ms], axis=0), 1).tolist(),
            "bands_db": np.round(np.median([m["bands_db"] for m in ms], axis=0), 1).tolist(),
        }
    for lab, r in res["takes"].items():
        print(f"{lab:10s} n={r['n']} harmonics {r['harm_db']}")
    print("bands", res["bands_hz"])
    for lab, r in res["takes"].items():
        print(f"{lab:10s} {r['bands_db']}")
    for a, b in (("ours_sulC", "iowa_sulC"), ("ours_A", "iowa_A"), ("ours_A", "phil_A")):
        if a in res["takes"] and b in res["takes"]:
            d = np.array(res["takes"][a]["bands_db"]) - np.array(res["takes"][b]["bands_db"])
            print(f"{a} - {b}: {d.round(1).tolist()}")
    (OUT / "tone.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
