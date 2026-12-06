"""HP4's listening set: the coupled harp heard through its radiation (the rigid box, option C)
at the listening microphone (2.1 m, 1.4 m up, in front), against real harps. Every excerpt at
-28 LUFS (HP1's level).

- ``notes_<string>_<note>.wav``, one register each: the model plucked at p, mf and f; VCSL's
  same note at mf and f (when it has them); RWC's Horngacher (192) at P, M and F. Each excerpt
  matched on its own: the dynamics are heard as timbre; their level steps are in the manifest.
- ``radiation_ab.wav``: strings 24 (B3) and 10 (B5) at mf through HP2's provisional monopoles,
  option B (the patches in free field) and option C (the box).

The model's strings are the flat-tuning strings whose pitch is the reference's note (Cb = B,
Fb = E): 42 E1, 38 B1, 28 E3, 24 B3, 14 E5, 10 B5, 3 B6 (the F strings are 42 / 28 / 14).

    uv run python scripts/strings/harp_radiation_listen.py     (~10 min; run harp_radiation_check.py
                                                                first: it solves the BEM)
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")  # a busy machine's threaded BLAS crawls

import json  # noqa: E402
import math  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
from scipy import signal  # noqa: E402

from tutti.core.common import FS, REPO  # noqa: E402
from tutti.strings.harp import coupled as hc  # noqa: E402
from tutti.strings.harp import strings as hs  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_string_listen as h1  # noqa: E402  (HP1's loudness, writer, T60 and centroid)

OUT = REPO / "reports" / "strings" / "harp" / "hp4" / "listen"
h1.OUT = OUT
VCSL = h1.REFS
RWC = VCSL.parent / "RWC harp" / "192"  # the Horngacher
GAP_S = 0.5
# string, the note it sounds (flat tuning, enharmonic), seconds rendered
REGISTERS = [
    ("42", "E1", 6.0),
    ("38", "B1", 6.0),
    ("28", "E3", 5.0),
    ("24", "B3", 4.0),
    ("14", "E5", 4.0),
    ("10", "B5", 3.0),
    ("3", "B6", 3.0),
]
FORCES_N = {"p": 2.0, "mf": 5.0, "f": 10.0}
"""provisional: inside Chadefaux et al. 2012's measured 1-15 N (Fmax 1.3-8.2 N in musical
context); mf is the config's default pluck."""
N_PARTIALS = 8


def gap() -> np.ndarray:
    return np.zeros(int(GAP_S * FS))


def db(x: float) -> float:
    return round(20 * math.log10(max(x, 1e-30)), 1)


def _resample(x: np.ndarray, fs: int) -> np.ndarray:
    if fs == FS:
        return x
    g = math.gcd(int(fs), FS)
    return signal.resample_poly(x, FS // g, int(fs) // g)


def cut(x: np.ndarray, seconds: float) -> np.ndarray:
    """From 10 ms before the onset (-50 dB of the peak), ``seconds`` long, a 20 ms fade out."""
    on = int(np.argmax(np.abs(x) > 10 ** (-50 / 20) * np.max(np.abs(x))))
    a = max(on - int(0.01 * FS), 0)
    y = x[a : a + int(seconds * FS)].copy()
    y = np.pad(y, (0, max(int(seconds * FS) - y.size, 0)))
    y[-int(0.02 * FS) :] *= np.linspace(1, 0, int(0.02 * FS))
    return y


def vcsl(note: str, dyn: str, seconds: float) -> np.ndarray | None:
    hits = sorted(VCSL.glob(f"KSHarp_{note}_{dyn}*.wav"))
    if not hits:
        return None
    x, fs = sf.read(hits[0], always_2d=True)
    return cut(_resample(x.mean(axis=1), fs), seconds)


def rwc_notes(dyn: str) -> list[np.ndarray]:
    """RWC's normal-long run at one dynamic, split at its digital silences: one array per
    string, ascending (string 45 first)."""
    x, fs = sf.read(RWC / f"192HPNL{dyn}.WAV")
    d = np.diff(np.concatenate([[0], (x == 0).astype(int), [0]]))
    z_start, z_end = np.flatnonzero(d == 1), np.flatnonzero(d == -1)  # zero runs [start, end)
    # zero runs longer than 50 ms are the database's mutes (a zero crossing is a sample or two)
    mutes = [(a, b) for a, b in zip(z_start, z_end, strict=True) if b - a > 0.05 * fs]
    edges = [0] + [v for m in mutes for v in m] + [x.size]  # sound, mute, sound, mute, ...
    notes = []
    for a, b in zip(edges[0::2], edges[1::2], strict=True):
        if b - a > 0.3 * fs:
            notes.append(_resample(x[a:b], fs))
    return notes


def rwc(string: str, dyn: str, seconds: float, cache: dict) -> np.ndarray | None:
    if dyn not in cache:
        cache[dyn] = rwc_notes(dyn)
    notes = cache[dyn]
    i = 45 - int(string)
    if len(notes) != 47 or i >= len(notes):
        return None
    return cut(notes[i], seconds)


def balance(x: np.ndarray, f0: float, seconds: float = 0.5) -> list[float]:
    """Partials 1-N's levels in the first ``seconds`` relative to the strongest (dB), each the peak
    of the spectrum within 3 % of n f0 (inharmonicity and tuning)."""
    n = int(seconds * FS)
    spec = np.abs(np.fft.rfft(x[:n] * np.hanning(n)))
    f = np.fft.rfftfreq(n, 1 / FS)
    lv = []
    for k in range(1, N_PARTIALS + 1):
        sel = (f > k * f0 * 0.97) & (f < k * f0 * 1.03)
        lv.append(float(spec[sel].max()) if sel.any() else 1e-30)
    lv = 20 * np.log10(np.maximum(lv, 1e-30) / max(lv))
    return [round(float(v), 1) for v in lv]


def measures(x: np.ndarray, f0: float) -> dict:
    return {
        "t60_s": {k: h1.partial_t60_s(x, k * f0) for k in (1, 2, 3, 4)},
        "centroid_hz": round(h1.centroid_hz(x), 0),
        "partials_db": balance(x, f0),
    }


def model(string: str, force: float, seconds: float, rad=None) -> np.ndarray:
    perf = hc.perform([hc.PluckAt(0.0, string, hs.Pluck(force_n=force))], seconds)
    return hc.sound(perf, rad=rad)


def register_file(string: str, note: str, seconds: float, rwc_cache: dict) -> dict:
    s = hs.string(string)
    f0 = s.frequency_hz
    parts, steps = [], []
    raw_rms = {}
    for dyn, force in FORCES_N.items():
        y = model(string, force, seconds)
        raw_rms[f"model_{dyn}"] = float(np.sqrt(np.mean(y**2)))
        parts.append(h1.matched(y))
        steps.append({"what": f"model {dyn} ({force} N)", **measures(y, f0)})
    for dyn in ("mf", "f"):
        y = vcsl(note, dyn, seconds)
        if y is not None:
            raw_rms[f"vcsl_{dyn}"] = float(np.sqrt(np.mean(y**2)))
            parts.append(h1.matched(y))
            steps.append({"what": f"VCSL {note} {dyn}", **measures(y, f0)})
    for dyn in ("P", "M", "F"):
        y = rwc(string, dyn, seconds, rwc_cache)
        if y is not None:
            raw_rms[f"rwc_{dyn}"] = float(np.sqrt(np.mean(y**2)))
            parts.append(h1.matched(y))
            steps.append({"what": f"RWC Horngacher {note} {dyn}", **measures(y, f0)})
    x = np.concatenate([p for y in parts for p in (y, gap())])
    levels = {
        "model_f_minus_p_db": db(raw_rms["model_f"] / raw_rms["model_p"]),
        "rwc_F_minus_P_db": db(raw_rms["rwc_F"] / raw_rms["rwc_P"]) if "rwc_F" in raw_rms else None,
        "vcsl_f_minus_mf_db": db(raw_rms["vcsl_f"] / raw_rms["vcsl_mf"])
        if "vcsl_f" in raw_rms and "vcsl_mf" in raw_rms
        else None,
        "model_f_minus_mf_db": db(raw_rms["model_f"] / raw_rms["model_mf"]),
    }
    return h1.write(
        f"notes_{string}_{note}",
        x,
        {
            "string": string,
            "note": note,
            "f0_hz": f0,
            "order": [st["what"] for st in steps],
            "level_steps_unmatched": levels,
            "steps": steps,
            "note_on_levels": "RWC's gain between dynamics is not stated; VCSL's neither",
        },
    )


def ab_file() -> dict:
    parts, steps = [], []
    for string in ("24", "10"):
        for kind in ("hp2", "free", "box"):
            y = model(string, FORCES_N["mf"], 3.0, rad=kind)
            parts.append(h1.matched(y))
            steps.append(
                {"string": string, "radiation": kind, **measures(y, hs.string(string).frequency_hz)}
            )
    x = np.concatenate([p for y in parts for p in (y, gap())])
    return h1.write(
        "radiation_ab",
        x,
        {
            "note": "strings 24 (B3) and 10 (B5) at mf: HP2's monopoles, option B (free field), "
            "option C (the box); each at -28 LUFS",
            "steps": steps,
        },
    )


def main() -> None:
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    files = []
    rwc_cache: dict = {}
    for string, note, seconds in REGISTERS:
        files.append(register_file(string, note, seconds, rwc_cache))
        print(f"{string} {note}: {time.time() - t0:.0f} s", flush=True)
    files.append(ab_file())
    (OUT / "manifest.json").write_text(
        json.dumps({"lufs": h1.LUFS, "files": files}, indent=1, default=float) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"done in {time.time() - t0:.0f} s -> {OUT}")


if __name__ == "__main__":
    main()
