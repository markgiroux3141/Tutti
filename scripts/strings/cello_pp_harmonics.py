"""Is our pp fundamental-heavy? The first harmonics re the fundamental (h2-h6, dB) on held pp notes
from D3 to A4 (the D and A strings), the model (one seed a note, natural player, no vibrato) against
Iowa's pp takes on the same string and the Philharmonia cellist's pianissimo notes; per note and the
median over notes of ours minus theirs (and Iowa minus Philharmonia: two real cellos' spread). ->
reports/strings/cello/ring/cs4/pp_harmonics.json

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe
        scripts/strings/cello_pp_harmonics.py
"""

from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "strings" / "cello" / "ring" / "cs4"
FS = 48000
NOTES = (50, 52, 54, 55, 57, 59, 61, 62, 64, 66, 67, 69)
N_H = 6


def harmonics(x: np.ndarray, fs: float, midi: int) -> np.ndarray:
    x = np.asarray(x, float)
    if int(fs) != FS:
        x = signal.resample_poly(x, FS, int(fs))
    f0 = 440 * 2 ** ((midi - 69) / 12)
    f, p = signal.welch(x, FS, nperseg=min(1 << 14, x.size))
    h = np.array([p[np.abs(f - n * f0) < 0.25 * f0].max() for n in range(1, N_H + 1)])
    return 10 * np.log10(h[1:] / h[0])


def string_of(midi: int) -> int:
    return 3 if midi >= 57 else 2


def ours(midi: int) -> tuple:
    from tutti.strings.violin import cello as ce
    from tutti.woodwind.air import Event

    ev = [Event(0.05, midi, True, 0.2), Event(2.0, midi, False)]
    ctl = ce.perform(
        ev, 2.3, seed=2000 + midi, natural=True, vibrato=False, only_string=string_of(midi)
    )
    x = ce.to_wav(np.asarray(ce.simulate(ctl)["radiated"], float), FS)
    return midi, harmonics(x[int(0.8 * FS) : int(1.9 * FS)], FS, midi)


def main() -> None:
    from tutti.strings.violin import cello_reference as cr
    from tutti.strings.violin import philharmonia as ph

    OUT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(12) as ex:
        model = dict(ex.map(ours, NOTES))
    held = cr.held_notes("pp")
    iowa = {
        m: harmonics(held[(string_of(m), m)], 44100.0, m)
        for m in NOTES
        if (string_of(m), m) in held
    }
    phil: dict[int, list] = {}
    for smp in ph.samples("arco-normal", "pianissimo", instrument="cello"):
        if smp.midi in NOTES:
            x, fs = ph.load(smp)
            x = np.asarray(x, float)
            a = int(0.25 * fs)
            if x.size > 2 * a + int(0.3 * fs):
                phil.setdefault(smp.midi, []).append(harmonics(x[a:-a], fs, smp.midi))
    philm = {m: np.median(v, axis=0) for m, v in phil.items()}
    res = {"notes": list(NOTES), "per_note": {}, "median_diff": {}}
    print("midi   ours h2..h6            iowa                   phil")
    for m in NOTES:
        row = {"ours": model[m].round(1).tolist()}
        if m in iowa:
            row["iowa"] = iowa[m].round(1).tolist()
        if m in philm:
            row["phil"] = philm[m].round(1).tolist()
        res["per_note"][m] = row
        print(m, row)
    for a, b, da, db in (
        ("ours", "iowa", model, iowa),
        ("ours", "phil", model, philm),
        ("iowa", "phil", iowa, philm),
    ):
        common = [m for m in NOTES if m in da and m in db]
        d = np.array([da[m] - db[m] for m in common])
        med = np.median(d, axis=0).round(1).tolist()
        res["median_diff"][f"{a}-{b}"] = {"n": len(common), "h2..h6_db": med}
        print(f"{a}-{b} n={len(common)} median h2..h6 {med}")
    (OUT / "pp_harmonics.json").write_text(
        json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()
