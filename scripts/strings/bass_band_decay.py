"""The bass strings' high-frequency losses from the Iowa pizzicato (docs/strings/BASS_PLAN.md "The
strings"): the open strings' plucks filtered in octave bands (250 Hz-4 kHz), each band's T60 from
its envelope's slope over its first 25 dB (``reference._line_t60``). The radiated decay includes the
body's losses, so a band's T60 is a lower bound on the string's own. Prints per string the median
over both basses' pp / mf / ff plucks; ``--model`` measures the model's plucks the same way.

    uv run python scripts/strings/bass_band_decay.py [--model]
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy import signal

BANDS = (250, 500, 1000, 2000, 4000)


def band_t60(x: np.ndarray, fs: float) -> list[float]:
    from tutti.strings.violin import reference as vref

    hop = int(0.005 * fs)
    out = []
    for c in BANDS:
        sos = signal.butter(3, (c / np.sqrt(2), c * np.sqrt(2)), "bandpass", fs=fs, output="sos")
        y = signal.sosfiltfilt(sos, x)
        e = np.sqrt(np.convolve(y * y, np.ones(hop) / hop, "same"))[::hop]
        db = 20 * np.log10(np.maximum(e, 1e-12))
        j0 = int(np.argmax(db))
        fl = float(np.percentile(db[j0:], 5)) if db.size > j0 + 10 else db[j0] - 80
        out.append(vref._line_t60(db, 0.005, -3.0, max(-25.0, fl - db[j0] + 8.0)))
    return out


def _model(s: int):
    from tutti.strings.bass import bass as db
    from tutti.woodwind.air import Event

    m = db.OPEN_MIDI[s]
    ev = [Event(0.05, m, True, 0.5), Event(3.9, m, False)]
    ctl, _ = db.perform_plan(ev, 4.0, seed=3, natural=True, vibrato=False, only_string=s,
                             pizz=[(0.0, 4.0)])  # fmt: skip
    x = db.simulate(ctl)["radiated"]
    return s, band_t60(signal.resample_poly(x, 44100, 96000), 44100.0)


def main() -> None:
    from tutti.strings.bass import bass as db
    from tutti.strings.bass import reference as br

    ap = argparse.ArgumentParser()
    ap.add_argument("--model", action="store_true")
    a = ap.parse_args()
    print("bands", BANDS)
    if a.model:
        with ProcessPoolExecutor(4) as ex:
            for s, t in ex.map(_model, range(4)):
                print("model", "EADG"[s], [round(v, 3) for v in t])
        return
    per = {s: [] for s in range(4)}
    for ref in ("iowa01", "iowa12"):
        for dyn in ("pp", "mf", "ff"):
            for (s, m), x in br.pizz_notes(ref, dyn).items():
                if m == db.OPEN_MIDI[s]:
                    per[s].append(band_t60(x, 44100.0))
    for s in range(4):
        v = np.array(per[s], float)
        print("EADG"[s], len(v), "median T60 s:", np.round(np.nanmedian(v, axis=0), 3).tolist())


if __name__ == "__main__":
    main()
