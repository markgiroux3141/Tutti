"""The cello's pizzicato for the ear (docs/strings/CELLO_PLAN.md "CE6", "The body and its radiation"):
invented phrases plucked by the model on the cello's defaults, and real cellists' pizzicato beside them.

    model_open_strings   the open C, G, D, A at mf, each let ring 2 s
    model_walking        a walking line in C (quarters at 100 bpm, mf): the C and G strings, stopped
    model_ladder         the D3 plucked pp -> ff (vel 0.2, 0.35, 0.5, 0.7, 0.9), 1.2 s apart
    real_philharmonia_p  the Philharmonia's cellist, a pizzicato phrase, piano (untracked samples)
    real_philharmonia_ff the same, fortissimo
    real_iowa_c_mf       Iowa MIS, the C string's chromatic pizzicato C2-B2, mf

-20 LUFS, 48 kHz, dry, seed 7. The real files are copies for listening only (not committed; WAVs are
git-ignored).

    PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_pizz_listen.py
-> reports/strings/cello/pizz/listen/*.wav
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "reports" / "strings" / "cello" / "pizz" / "listen"
Q = 0.6  # a quarter at 100 bpm
WALK = (36, 40, 43, 45, 41, 45, 48, 50, 43, 47, 50, 53, 48, 43, 40, 36)


def _phrases() -> dict:
    from tutti.woodwind.air import Event

    out = {}
    ev, t = [], 0.3
    for m in (36, 43, 50, 57):
        ev += [Event(t, m, True, 0.5), Event(t + 2.0, m, False)]
        t += 2.2
    out["model_open_strings"] = (ev, t + 0.5)
    ev, t = [], 0.3
    for m in WALK:
        ev += [Event(t, m, True, 0.5), Event(t + Q * 0.95, m, False)]
        t += Q
    out["model_walking"] = (ev, t + 1.0)
    ev, t = [], 0.3
    for v in (0.2, 0.35, 0.5, 0.7, 0.9):
        ev += [Event(t, 50, True, v), Event(t + 1.1, 50, False)]
        t += 1.2
    out["model_ladder"] = (ev, t + 0.8)
    return out


def main() -> None:
    import fable_cello_listen as li
    import soundfile as sf

    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import cello_reference as cr

    li.OUT = OUT
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (ev, dur) in _phrases().items():
        ctl = ce.perform(ev, dur, seed=7, pizz=[(0.0, dur + 1.0)])
        out = ce.simulate(ctl)
        li.write(name, ce.to_wav(out["radiated"], 48000).astype(float))
        print(name)
    ph = cr.SAMPLES / "Philharmonia strings" / "Strings.zip"
    import io
    import zipfile

    with zipfile.ZipFile(ph) as z:
        for tag, member in (("p", "cello_C2_phrase_piano_pizz-normal.mp3"),
                            ("ff", "cello_C2_phrase_fortissimo_pizz-normal.mp3")):  # fmt: skip
            x, fs = sf.read(io.BytesIO(z.read(f"Strings/cello/{member}")))
            x = x if x.ndim == 1 else x.mean(axis=1)
            li.write(f"real_philharmonia_{tag}", _to48(x, fs))
            print("real_philharmonia", tag)
    x, fs = sf.read(cr.PIZZ_ROOT / "Cello.pizz.mf.sulC.C2B2.aiff")
    x = x if x.ndim == 1 else x.mean(axis=1)
    li.write("real_iowa_c_mf", _to48(x, fs))
    print("real_iowa_c_mf")


def _to48(x: np.ndarray, fs: float) -> np.ndarray:
    from scipy import signal

    return signal.resample_poly(x, 48000, int(fs)) if int(fs) != 48000 else x


if __name__ == "__main__":
    main()
