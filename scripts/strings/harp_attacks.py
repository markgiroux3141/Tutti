"""The harp's attacks measured, real and model alike (the depth pass's step 0,
docs/strings/HARP_STRING_DEPTH_BUILD_HANDOFF.md "The real attacks").

Per note, from a 1 ms moving-RMS envelope:

- the onset: the steepest 1 ms rise near the first point within 30 dB of the note's peak, and
  that rise (``jump_db``, the envelope's step between adjacent 1 ms windows);
- the precursor: the contiguous run before the onset where the envelope stays 6 dB above the
  floor (the 10th percentile 20-300 ms before), its length and median level re the peak (the
  slipping phase, Chadefaux et al. 2012);
- the share of the energy above 2 kHz in the first 30 ms and in 30-300 ms;
- partials 2-8 re partial 1 over the first 300 ms;
- the peak's time after the onset, and the level of the first second (unmatched dBFS: RWC's
  P / M / F steps).

The references: VCSL's concert harp (mf / f), RWC's Horngacher (192, P / M / F; its normal-long
runs split at their digital silences once and cached under ``cache/harp/rwc/``) and TU Berlin's
anechoic A3 probes (pp / ff). The model: HP4's listening files (``reports/strings/harp/hp4/listen``)
split on their gaps, or any signal through ``measure``.

    python scripts/strings/harp_attacks.py     (~10 s; RWC's split is cached under cache/harp/rwc)
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")

import json  # noqa: E402
import math  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
from scipy import signal  # noqa: E402

from tutti.core.common import FS, REPO  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_string_listen as h1  # noqa: E402  (the main checkout's recordings)

MAIN = h1._main_checkout()
VCSL = h1.REFS
RWC = VCSL.parent / "RWC harp" / "192"  # the Horngacher
TUB = MAIN / "cache" / "sources" / "harp" / "references" / "tu_berlin_2017" / "probe"
RWC_CACHE = REPO / "cache" / "harp" / "rwc"
HP4 = REPO / "reports" / "strings" / "harp" / "hp4" / "listen"
OUT = REPO / "reports" / "strings" / "harp" / "depth" / "attacks.json"

# string, the note it sounds in flat tuning (Cb = B, Fb = E)
REGISTERS = [
    ("42", "E1"),
    ("38", "B1"),
    ("28", "E3"),
    ("24", "B3"),
    ("14", "E5"),
    ("10", "B5"),
    ("3", "B6"),
]
NOTE_HZ = {
    "E1": 41.2,
    "B1": 61.74,
    "E3": 164.8,
    "B3": 246.9,
    "E5": 659.3,
    "B5": 987.8,
    "B6": 1975.5,
}


def resample(x: np.ndarray, fs: int) -> np.ndarray:
    if fs == FS:
        return x
    g = math.gcd(int(fs), FS)
    return signal.resample_poly(x, FS // g, int(fs) // g)


# --- RWC's split, cached ------------------------------------------------------------------------


def rwc_notes(dyn: str, style: str = "NL") -> list[np.ndarray]:
    """RWC 192's run at one dynamic split at its mutes (zero runs > 50 ms; notes > 0.3 s), one
    array per string ascending (string 45 first), at 48 kHz. Cached as float32."""
    path = RWC_CACHE / f"192HP{style}{dyn}.npz"
    if path.is_file():
        z = np.load(path)
        x, edges = z["x"], z["edges"]
        return [x[a:b].astype(float) for a, b in zip(edges[:-1], edges[1:], strict=True)]
    x, fs = sf.read(RWC / f"192HP{style}{dyn}.WAV")
    d = np.diff(np.concatenate([[0], (x == 0).astype(int), [0]]))
    z_start, z_end = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
    mutes = [(a, b) for a, b in zip(z_start, z_end, strict=True) if b - a > 0.05 * fs]
    cuts = [0] + [v for m in mutes for v in m] + [x.size]
    notes = [
        resample(x[a:b], fs)
        for a, b in zip(cuts[0::2], cuts[1::2], strict=True)
        if b - a > 0.3 * fs
    ]
    RWC_CACHE.mkdir(parents=True, exist_ok=True)
    edges = np.cumsum([0] + [n.size for n in notes])
    np.savez(path, x=np.concatenate(notes).astype(np.float32), edges=edges)
    return notes


def rwc(string: str, dyn: str) -> np.ndarray | None:
    notes = rwc_notes(dyn)
    i = 45 - int(string)
    return notes[i] if len(notes) == 47 else None


def vcsl(note: str, dyn: str) -> np.ndarray | None:
    hits = sorted(VCSL.glob(f"KSHarp_{note}_{dyn}*.wav"))
    if not hits:
        return None
    x, fs = sf.read(hits[0], always_2d=True)
    return resample(x.mean(axis=1), fs)


def tu_berlin(dyn: str) -> np.ndarray:
    x, fs = sf.read(TUB / f"Double_action_harp_modern_et_{dyn}_a3.wav", always_2d=True)
    return resample(x.mean(axis=1), fs)


def split_on_gaps(x: np.ndarray, gap_s: float = 0.3) -> list[np.ndarray]:
    """A listening file's excerpts: split on runs of digital silence >= ``gap_s``; each part keeps
    the 50 ms of silence before it (the model's digital silence before its onset)."""
    d = np.diff(np.concatenate([[0], (x == 0).astype(int), [0]]))
    z_start, z_end = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
    gaps = [(a, b) for a, b in zip(z_start, z_end, strict=True) if b - a >= gap_s * FS]
    cuts = [0] + [v for g in gaps for v in g] + [x.size]
    pre = int(0.05 * FS)
    return [
        x[max(a - pre, 0) : b]
        for a, b in zip(cuts[0::2], cuts[1::2], strict=True)
        if b - a > 0.1 * FS
    ]


# --- the measures --------------------------------------------------------------------------------


def envelope_db(x: np.ndarray, fs: float = FS) -> np.ndarray:
    """env[i]: the RMS of x[i : i + 1 ms] in dB."""
    n = int(round(1e-3 * fs))
    c = np.concatenate([[0.0], np.cumsum(x * x)])
    p = (c[n:] - c[:-n]) / n
    return 10 * np.log10(np.maximum(p, 1e-30))


def hf_share(x: np.ndarray, fs: float = FS, f_cut: float = 2000.0) -> float:
    """The energy share above ``f_cut`` (a Tukey window, 10 % tapers)."""
    if x.size < 16:
        return float("nan")
    w = signal.windows.tukey(x.size, 0.1)
    p = np.abs(np.fft.rfft(x * w, 4 * x.size)) ** 2
    f = np.fft.rfftfreq(4 * x.size, 1 / fs)
    return float(p[f > f_cut].sum() / max(p.sum(), 1e-300))


def partials_db(x: np.ndarray, f0: float, fs: float = FS, n_max: int = 8) -> list[float]:
    """Partials 1..n_max's levels re partial 1 (dB): each the peak within 3 % of n f0 (Hann)."""
    p = np.abs(np.fft.rfft(x * np.hanning(x.size)))
    f = np.fft.rfftfreq(x.size, 1 / fs)
    lv = []
    for k in range(1, n_max + 1):
        sel = (f > k * f0 * 0.97) & (f < k * f0 * 1.03)
        lv.append(float(p[sel].max()) if sel.any() else 1e-30)
    lv = np.array(lv)
    return [round(float(v), 1) for v in 20 * np.log10(np.maximum(lv, 1e-30) / lv[0])]


def measure(x: np.ndarray, f0: float, fs: float = FS) -> dict:
    """The attack's numbers (the module's docstring) for one note."""
    n1 = int(round(1e-3 * fs))
    env = envelope_db(x, fs)
    search = env[: int(min(env.size, 3.0 * fs))]
    i_pk = int(np.argmax(search))
    peak = float(search[i_pk])
    first = int(np.argmax(search > peak - 30.0))
    lo = max(first - int(0.010 * fs), n1)
    hi = min(first + int(0.002 * fs), env.size - 1)
    rise = env[lo:hi] - env[lo - n1 : hi - n1]  # window at i against the adjacent one before
    j = lo + int(np.argmax(rise))
    jump = float(rise[j - lo])
    onset = j  # the first loud window starts here
    # the floor (clamped 90 dB under the peak: digital silence has none) and the precursor; a
    # note with under 14 ms before its onset (RWC's mutes cut some) has no floor to measure on
    a, b = max(onset - int(0.300 * fs), 0), onset - int(0.006 * fs)
    floor = None
    if b - a >= int(0.008 * fs):
        floor = max(float(np.percentile(env[a:b], 10)), peak - 90.0)
    pre_ms, pre_db = 0.0, None
    if floor is not None:
        k = onset - n1
        while k > a and env[k] > floor + 6.0:
            k -= 1
        run = env[k + 1 : onset - n1 + 1]
        pre_ms = run.size / fs * 1e3
        if run.size:
            pre_db = round(float(np.median(run)) - peak, 1)
    early = x[onset : onset + int(0.030 * fs)]
    later = x[onset + int(0.030 * fs) : onset + int(0.300 * fs)]
    first_s = x[onset : onset + int(1.0 * fs)]
    return {
        "jump_db": round(jump, 1),
        "precursor_ms": round(pre_ms, 1),
        "precursor_db_re_peak": pre_db,
        "floor_db_re_peak": None if floor is None else round(floor - peak, 1),
        "pre_onset_s": round(onset / fs, 3),
        "peak_after_onset_ms": round((i_pk - onset) / fs * 1e3, 1),
        "hf_share_0_30ms": round(hf_share(early, fs), 3),
        "hf_share_30_300ms": round(hf_share(later, fs), 3),
        "partials_db_re_1": partials_db(x[onset : onset + int(0.300 * fs)], f0, fs),
        "level_dbfs_first_s": round(10 * math.log10(max(float(np.mean(first_s**2)), 1e-30)), 1),
    }


def model_hp4() -> dict:
    """HP4's model notes (p / mf / f, the first three excerpts of each register file)."""
    out = {}
    man = json.loads((HP4 / "manifest.json").read_text(encoding="utf-8"))
    for f in man["files"]:
        if not f["file"].startswith("notes_"):
            continue
        x, fs = sf.read(HP4 / f["file"])
        parts = split_on_gaps(x)
        note = f["note"]
        for dyn, y in zip(("p", "mf", "f"), parts[:3], strict=False):
            out[f"HP4 model {f['string']} ({note}) {dyn}"] = measure(y, f["f0_hz"])
    return out


def main() -> None:
    t0 = time.time()
    res: dict = {"vcsl": {}, "rwc": {}, "tu_berlin": {}, "model_hp4": {}}
    for string, note in REGISTERS:
        f0 = NOTE_HZ[note]
        for dyn in ("mp", "mf", "f"):
            y = vcsl(note, dyn)
            if y is not None:
                res["vcsl"][f"{note} {dyn}"] = measure(y, f0)
        for dyn in ("P", "M", "F"):
            y = rwc(string, dyn)
            if y is not None:
                res["rwc"][f"{string} {note} {dyn}"] = measure(y, f0)
        print(f"{note}: {time.time() - t0:.0f} s", flush=True)
    for dyn in ("pp", "ff"):
        res["tu_berlin"][f"A3 {dyn}"] = measure(tu_berlin(dyn), 220.0)
    res["model_hp4"] = model_hp4()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n")
    keys = ("jump_db", "precursor_ms", "precursor_db_re_peak", "floor_db_re_peak")
    keys2 = ("peak_after_onset_ms", "hf_share_0_30ms", "hf_share_30_300ms", "level_dbfs_first_s")
    for src, d in res.items():
        print(f"\n{src}")
        for k, v in d.items():
            a = " ".join(f"{v[q]}" for q in keys)
            b = " ".join(f"{v[q]}" for q in keys2)
            print(f"  {k:28s} {a:28s} | {b} | {v['partials_db_re_1'][1:]}")
    print(f"done in {time.time() - t0:.0f} s -> {OUT}")


if __name__ == "__main__":
    main()
