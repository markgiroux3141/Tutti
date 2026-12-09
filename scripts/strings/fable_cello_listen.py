"""The listening set of docs/fable/CELLO_TONE_FABLE.md: is the roughness the spectrum's balance
(the body and its radiation, a function of frequency) or the bow's texture? No renders: filters on
notes already rendered (fable_cello_probe's cached notes at the defaults, "v0", and on the
corrected body, "v2"), on the current takes in reports/strings/cello/listen/, and on Iowa's notes.

Per held note (Iowa's mf note is its middle half; the model's steady part is cut to the same
length):
    <note>_1_iowa             the real cello
    <note>_2_model            the model as it is
    <note>_3_model_curve      the model through ONE fixed curve, the same for every note and
                              phrase: the third-octave curve that best takes the model's 53 mf
                              notes to Iowa's (fable_cello_source.py, ``v0_eq.json``)
    <note>_4_model_as_iowa    the model with this note's own third-octave balance set to Iowa's
    <note>_5_iowa_as_model    Iowa's note with the model's balance (the swap the other way)
    <note>_6_body_v2          the corrected body (the wolf at ZW14's level, a 4.5 g bridge top, no
                              eliminator; its radiation law refitted)
    <note>_7_body_v2_curve    ... through its own fixed curve (``v2_eq.json``)
Per phrase: <phrase>_2_model, <phrase>_3_model_curve.

Every file at -20 LUFS (``common.loudness_gain``), 48 kHz, dry.

    PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/fable_cello_listen.py

-> reports/strings/cello/fable/*.wav, listen.json (each file's distance from Iowa's balance)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
CACHE = ROOT / "cache" / "strings" / "cello" / "fable"
OUT = ROOT / "reports" / "strings" / "cello" / "fable"
LISTEN = ROOT / "reports" / "strings" / "cello" / "listen"
NOTES = {"a2_sulC": (0, 45), "e3_sulG": (1, 52), "open_d": (2, 50), "b3_sulD": (2, 59)}
PHRASES = ("bach_1007", "scale_c", "legato_tenor", "open_strings")
FS = 48000
MAX_DB = 20.0


def bands(x: np.ndarray) -> np.ndarray:
    import cello_tone as ct

    f, p = signal.welch(x - x.mean(), FS, nperseg=min(1 << 13, x.size))
    return ct._bands(f, p)


def eq(x: np.ndarray, hz: np.ndarray, db: np.ndarray) -> np.ndarray:
    """``x`` through the gain ``db`` at ``hz`` (interpolated on log frequency, held outside,
    limited to +-MAX_DB), zero phase."""
    n = int(2 ** np.ceil(np.log2(x.size + FS)))
    f = np.fft.rfftfreq(n, 1 / FS)
    g = np.interp(np.log(np.maximum(f, 1.0)), np.log(hz), np.clip(db, -MAX_DB, MAX_DB))
    return np.fft.irfft(np.fft.rfft(x, n) * 10 ** (g / 20), n)[: x.size]


def write(name: str, x: np.ndarray) -> None:
    from tutti.core import common

    x = signal.sosfilt(
        signal.butter(2, 20 / (FS / 2), "highpass", output="sos"), np.asarray(x, dtype=float)
    )
    fade = int(0.03 * FS)
    x[:fade] *= np.linspace(0, 1, fade)
    x[-fade:] *= np.linspace(1, 0, fade)
    y = x * common.loudness_gain(x)
    peak = float(np.max(np.abs(y)))
    if peak > 0.99:
        y = y * (0.99 / peak)
        print(f"  {name}: lowered {20 * np.log10(0.99 / peak):.1f} dB (peak)")
    sf.write(OUT / f"{name}.wav", y.astype(np.float32), FS, subtype="FLOAT")


def main() -> None:
    import cello_tone as ct
    import fable_cello_source as so

    from tutti.core import common
    from tutti.strings.violin import cello_reference as cr

    assert common.FS == FS
    OUT.mkdir(parents=True, exist_ok=True)
    fc = ct.BANDS_HZ
    curve = {
        v: json.loads((CACHE / f"{v}_eq.json").read_text(encoding="utf-8")) for v in ("v0", "v2")
    }
    use = (fc > 60) & (fc < 9000)
    held = cr.held_notes("mf")
    report = {}

    def fixed(x: np.ndarray, v: str) -> np.ndarray:
        return eq(x, np.asarray(curve[v]["hz"])[use], np.asarray(curve[v]["db"])[use])

    for note, (s, m) in NOTES.items():
        f0 = 440 * 2 ** ((m - 69) / 12)
        y = signal.resample_poly(held[(s, m)], FS, 44100)
        a = int(0.9 * FS)
        n = min(y.size, int(1.6 * FS))
        y = y[:n]
        key = f"{'CGDA'[s]}{m}"
        x0 = np.load(CACHE / f"v0_{key}.npy").astype(float)[a : a + n]
        x2 = np.load(CACHE / f"v2_{key}.npy").astype(float)[a : a + n]
        ok = so._valid(fc, f0)
        by, bx = bands(y), bands(x0)
        d = 10 * np.log10(by[ok] / bx[ok])
        d -= d.mean()
        files = {
            "1_iowa": y,
            "2_model": x0,
            "3_model_curve": fixed(x0, "v0"),
            "4_model_as_iowa": eq(x0, fc[ok], d),
            "5_iowa_as_model": eq(y, fc[ok], -d),
            "6_body_v2": x2,
            "7_body_v2_curve": fixed(x2, "v2"),
        }
        sel = ok & (fc >= 200) & (fc < 8000)
        for tag, z in files.items():
            write(f"{note}_{tag}", z.copy())
            e = 10 * np.log10(bands(z)[sel] / by[sel])
            report[f"{note}_{tag}"] = round(float(np.std(e)), 1)
            print(
                f"{note}_{tag}: third-octave balance from Iowa's {report[f'{note}_{tag}']} dB rms"
            )
    for ph in PHRASES:
        x, fs = sf.read(LISTEN / f"{ph}.wav")
        assert fs == FS
        write(f"{ph}_2_model", x.copy())
        write(f"{ph}_3_model_curve", fixed(x, "v0"))
        print(ph)
    (OUT / "listen.json").write_text(
        json.dumps(report, indent=1) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()
