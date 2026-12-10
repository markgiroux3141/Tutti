"""The violists' vibrato in URMP (docs/strings/VIOLA_PLAN.md VA5; the cello's ``cello_vibrato_urmp.py``):
rate and depth per held note from the dataset's annotated pitch tracks.

URMP (Li, Liu, Dinesh, Duan & Sharma, IEEE Trans. Multimedia 2019): chamber parts recorded one
player at a time, each with a hand-corrected note list (``Notes_*``: onset s, f0 Hz, duration s)
and a pitch track every 10 ms (``F0s_*``). The viola parts (``viola.reference.urmp_stems``: each
distinct take once, K. 515's two violists both). Per note of at least ``MIN_NOTE_S``, away
from the open strings (an open string can't vibrate): the track from ``SKIP_ON_S`` after the onset
to ``SKIP_OFF_S`` before the end, in cents about its median, a line removed; the rate is the
periodogram's peak in 3.5-9 Hz (zero-padded), the depth half the swing (sqrt 2 x the rms of the
3-10 Hz band), as ``player.VIBRATO_CENTS`` is defined. A note counts as vibrato when the band holds
at least half of the detrended variance.

    .venv/Scripts/python.exe scripts/strings/viola_vibrato_urmp.py

-> reports/strings/viola/vibrato_urmp.json (per piece and pooled: medians, quartiles, by register)
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
URMP = ROOT / "real instrument samples" / "URMP_strings" / "Dataset"
if not URMP.exists():  # a worktree reaches the main checkout's samples
    URMP = (
        ROOT.parent
        / "Tutti Physics Based Instruments"
        / "real instrument samples"
        / "URMP_strings"
        / "Dataset"
    )
OUT = ROOT / "reports" / "strings" / "viola" / "vibrato_urmp.json"
OPEN_HZ = tuple(440.0 * 2 ** ((m - 69) / 12) for m in (48, 55, 62, 69))
MIN_NOTE_S = 0.6
SKIP_ON_S = 0.15
SKIP_OFF_S = 0.08
HOP_S = 0.01


def _note_vibrato(c: np.ndarray) -> tuple[float, float, float] | None:
    """(rate Hz, half swing cents, the band's share of the variance) of a cents track."""
    n = c.size
    t = np.arange(n) * HOP_S
    c = c - np.polyval(np.polyfit(t, c, 1), t)
    var = float(np.mean(c * c))
    if var <= 0:
        return None
    nfft = 4096
    spec = np.abs(np.fft.rfft(c * np.hanning(n), nfft)) ** 2
    f = np.fft.rfftfreq(nfft, HOP_S)
    w = (f >= 3.5) & (f <= 9.0)
    rate = float(f[w][np.argmax(spec[w])])
    full = np.fft.rfft(c, nfft)
    band = (f >= 3.0) & (f <= 10.0)
    cb = np.fft.irfft(np.where(band, full, 0), nfft)[:n]
    share = float(np.mean(cb * cb) / var)
    return rate, math.sqrt(2.0) * float(np.sqrt(np.mean(cb * cb))), share


def piece_notes(notes_f: Path) -> list[dict]:
    f0_f = notes_f.with_name(notes_f.name.replace("Notes_", "F0s_"))
    if not notes_f.exists() or not f0_f.exists():
        return []
    tr = np.loadtxt(f0_f)
    out = []
    for on, hz, dur in np.loadtxt(notes_f).reshape(-1, 3):
        if dur < MIN_NOTE_S or min(abs(1200 * math.log2(hz / o)) for o in OPEN_HZ) < 40:
            continue
        w = (tr[:, 0] >= on + SKIP_ON_S) & (tr[:, 0] <= on + dur - SKIP_OFF_S) & (tr[:, 1] > 0)
        f = tr[w, 1]
        if f.size < 30:
            continue
        c = 1200 * np.log2(f / np.median(f))
        c = c[np.abs(c) < 150]  # octave slips of the tracker
        if c.size < 30:
            continue
        v = _note_vibrato(c)
        if v is None:
            continue
        out.append(
            {
                "onset_s": float(on),
                "f0_hz": float(hz),
                "dur_s": float(dur),
                "rate_hz": v[0],
                "cents": v[1],
                "share": v[2],
            }
        )
    return out


def _summary(notes: list[dict]) -> dict:
    vib = [n for n in notes if n["share"] >= 0.5]
    if not vib:
        return {"notes": len(notes), "vibrato_notes": 0}
    r = np.array([n["rate_hz"] for n in vib])
    c = np.array([n["cents"] for n in vib])
    return {
        "notes": len(notes),
        "vibrato_notes": len(vib),
        "rate_hz_median": round(float(np.median(r)), 2),
        "rate_hz_iqr": [round(float(x), 2) for x in np.percentile(r, [25, 75])],
        "cents_median": round(float(np.median(c)), 1),
        "cents_iqr": [round(float(x), 1) for x in np.percentile(c, [25, 75])],
    }


def main() -> None:
    pieces, pooled = {}, []
    import sys

    sys.path.insert(0, str(ROOT))
    from tutti.strings.viola import reference as vr

    for _wav, notes_f in vr.urmp_stems():
        notes = piece_notes(notes_f)
        pieces[notes_f.stem] = _summary(notes)
        pooled += notes
    bands = {"C3-B3": (130, 260), "C4-B4": (260, 520), "C5-": (520, 4000)}
    by_reg = {
        k: _summary([n for n in pooled if lo <= n["f0_hz"] < hi]) for k, (lo, hi) in bands.items()
    }
    res = {
        "source": "URMP (Li et al. 2019), the viola parts' Notes_* and F0s_* (10 ms)",
        "method": __doc__.split("\n\n")[1].replace("\n", " "),
        "pooled": _summary(pooled),
        "by_register": by_reg,
        "pieces": pieces,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps({"pooled": res["pooled"], "by_register": by_reg}, indent=1))
    for k, v in pieces.items():
        print(k, v)


if __name__ == "__main__":
    main()
