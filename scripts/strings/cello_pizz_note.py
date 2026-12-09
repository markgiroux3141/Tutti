"""One stopped pizzicato note taken apart (docs/strings/CELLO_PLAN.md "The ring"): the model plucks
it (on the default stop, or ``--finger``'s), beside the Philharmonia cellist's same note (cut
from his phrase) and Iowa's. Per take: the broadband level (10 ms RMS) re its peak at fixed
times, and per harmonic its level in the first 50 ms re the strongest and its fall over 0.05-0.3
s; the stopping finger's press is checked. WAVs matched on the first 100 ms's level (not
loudness, so the tails compare as heard against the attack).

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_pizz_note.py
        [--notes 42:0:fortissimo 52:2:piano] [--finger k_n_m=... r_n_s_m=...]

-> reports/strings/cello/ring/note/<midi>_<dyn>_{model,his,iowa}.wav, note.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "reports" / "strings" / "cello" / "ring" / "note"
FS = 48000
TIMES = (0.1, 0.2, 0.3, 0.5, 0.8, 1.2)
N_H = 12
VEL = {"piano": 0.3, "fortissimo": 0.9, "mf": 0.5}


def model(
    midi: int, string: int, dyn: str, finger: dict, hold: float = 1.6
) -> tuple[np.ndarray, dict]:
    from tutti.strings.violin import cello as ce
    from tutti.woodwind.air import Event

    if finger:
        ce.set_finger(**finger)
    t0 = 0.2
    ev = [Event(t0, midi, True, VEL[dyn]), Event(t0 + hold, midi, False)]
    ctl = ce.perform(
        ev, t0 + hold + 0.05, seed=7, only_string=string, pizz=[(0.0, t0 + hold + 1.0)]
    )
    out = ce.simulate(ctl)
    on = (ctl.finger_string == string) & (ctl.finger_press > 0)
    press = float(ctl.finger_press[on].max()) if on.any() else 0.0
    x = ce.to_wav(np.asarray(out["radiated"], float), FS)
    i0 = int((t0 - 0.05) * FS)
    info = {"finger_press_max": round(press, 3), "finger": [ce.FINGER.k_n_m, ce.FINGER.r_n_s_m]}
    return x[i0 : int((t0 + hold) * FS)], info


def his(midi: int, dyn: str) -> np.ndarray | None:
    from cello_pizz_phil import his_notes

    from tutti.strings.violin import philharmonia as ph

    for s in ph.samples("pizz-normal", dyn, instrument="cello"):
        x, fs = ph.load(s)
        rows = [r for r in his_notes()[dyn] if r["midi"] == midi]
        if not rows:
            return None
        r = max(rows, key=lambda r: r["next_s"])
        y = np.asarray(
            x[int((r["onset_s"] - 0.05) * fs) : int((r["onset_s"] + r["next_s"]) * fs)], float
        )
        return signal.resample_poly(y, FS, int(fs)) if int(fs) != FS else y
    return None


def iowa(midi: int, string: int) -> np.ndarray | None:
    from tutti.strings.violin import cello_reference as cr

    got = cr.pizz_notes("mf").get((string, midi))
    if got is None:
        return None
    return signal.resample_poly(np.asarray(got, float), FS, 44100)


def measure(x: np.ndarray, f0: float) -> dict:
    h = int(0.01 * FS)
    e = 10 * np.log10(np.convolve(x * x, np.ones(h) / h, "same") + 1e-20)
    pk = int(np.argmax(e[: int(0.3 * FS)]))
    lev = {}
    for t in TIMES:
        j = pk + int(t * FS)
        lev[f"{t}s"] = round(float(e[j] - e[pk]), 1) if j < x.size else None
    win = int(max(8 / f0, 0.05) * FS)
    nfft = 1 << int(np.ceil(np.log2(win * 2)))
    f = np.fft.rfftfreq(nfft, 1 / FS)

    def harm(t: float) -> np.ndarray:
        a = pk + int(t * FS)
        seg = x[a : a + win]
        if seg.size < win:
            return np.full(N_H, np.nan)
        sp = np.abs(np.fft.rfft(seg * np.hanning(win), nfft))
        return np.array([20 * np.log10(sp[np.abs(f - n * f0) < 0.3 * f0].max() + 1e-20)
                         for n in range(1, N_H + 1)])  # fmt: skip

    h0, h3 = harm(0.0), harm(0.3)
    return {
        "level_re_peak_db": lev,
        "harm_early_db": [round(float(v - np.nanmax(h0)), 1) for v in h0],
        "harm_fall_0_0.3_db": [round(float(b - a), 1) for a, b in zip(h0, h3, strict=True)],
    }


def main() -> None:
    from tutti.core import common

    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--notes", nargs="*", default=["42:0:fortissimo", "52:2:piano", "52:2:fortissimo"]
    )
    ap.add_argument("--finger", nargs="*", default=[], help="cello.FINGER fields, k_n_m=...")
    a = ap.parse_args()
    finger = {k: float(v) for k, v in (kv.split("=") for kv in a.finger)}
    OUT.mkdir(parents=True, exist_ok=True)
    res = {}
    for spec in a.notes:
        m, s, dyn = spec.split(":")
        m, s = int(m), int(s)
        f0 = 440 * 2 ** ((m - 69) / 12)
        takes: dict[str, np.ndarray] = {}
        info = {}
        takes["model"], info["model"] = model(m, s, dyn, finger)
        y = his(m, dyn)
        if y is not None:
            takes["his"] = y
        y = iowa(m, s)
        if y is not None:
            takes["iowa"] = y
        # one gain per take: its first 100 ms at the same level as the model's
        ref = takes["model"]
        pk = int(np.argmax(np.abs(ref[: int(0.3 * FS)])))
        ref_rms = np.sqrt(np.mean(ref[max(pk - 2400, 0) : pk + 4800] ** 2))
        g0 = common.loudness_gain(ref)
        row = {}
        for name, x in takes.items():
            p = int(np.argmax(np.abs(x[: int(0.3 * FS)])))
            rms = np.sqrt(np.mean(x[max(p - 2400, 0) : p + 4800] ** 2))
            y = x * (ref_rms / rms) * g0
            y = y * min(1.0, 0.99 / float(np.max(np.abs(y))))
            import soundfile as sf

            sf.write(OUT / f"{m}_{dyn}_{name}.wav", y.astype(np.float32), FS)
            row[name] = {**measure(x, f0), **info.get(name, {})}
            print(spec, name, row[name]["level_re_peak_db"], info.get(name, ""))
        for name in row:
            print("   ", name, "h early", row[name]["harm_early_db"][:10])
            print("   ", name, "h fall ", row[name]["harm_fall_0_0.3_db"][:10])
        res[spec] = row
    (OUT / "note.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
