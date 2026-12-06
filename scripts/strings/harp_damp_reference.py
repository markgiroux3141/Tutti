"""How a real harpist's damp sounds: RWC's staccato runs (three harps, 191 / 192 / 193, at F / M /
P, every string: each note plucked, then stopped by the player), measured note by note. The target
for a finger or hand placed on a ringing string (a replucked string, a damp).

Per note, on 2 ms frames of the broadband level and the level above 4 kHz:
- the damp's start: the first frame, 30 ms or more after the peak, from which the level falls
  10 dB within the next 25 ms (the free decay falls far slower);
- the fall: from the level at the damp's start to 30 dB under it (ms), or to the end of the file;
- the damp's noise: the most above 4 kHz in the 15 ms from the damp's start, re the most above
  4 kHz in the note's first 15 ms (the attack), and re the level just before the damp
  (whether the damp adds a transient, or only cuts the note).

    python scripts/strings/harp_damp_reference.py     -> reports/strings/harp/damp/reference.json
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_attacks as ha  # noqa: E402
import harp_reference_reverse as rv  # noqa: E402

from tutti.core.common import FS, REPO  # noqa: E402

OUT = REPO / "reports" / "strings" / "harp" / "damp"
FRAME_S = 0.002
SOS_HF = signal.butter(4, 4000, "high", fs=FS, output="sos")


def notes(harp: str, dyn: str) -> list[np.ndarray]:
    """The run split at its digital silences (``harp_attacks.rwc_notes``' rule), at 48 kHz."""
    x, fs = sf.read(ha.RWC.parent / harp / f"{harp}HPST{dyn}.WAV")
    d = np.diff(np.concatenate([[0], (x == 0).astype(int), [0]]))
    z_start, z_end = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
    mutes = [(a, b) for a, b in zip(z_start, z_end, strict=True) if b - a > 0.05 * fs]
    cuts = [0] + [v for m in mutes for v in m] + [x.size]
    return [
        ha.resample(x[a:b], fs)
        for a, b in zip(cuts[0::2], cuts[1::2], strict=True)
        if b - a > 0.15 * fs
    ]


def frames_db(x: np.ndarray) -> np.ndarray:
    n = int(FRAME_S * FS)
    m = x.size // n
    e = np.mean(x[: m * n].reshape(m, n) ** 2, axis=1)
    return 10 * np.log10(e + 1e-20)


def measure(x: np.ndarray) -> dict | None:
    lv = frames_db(x)
    hf = frames_db(signal.sosfiltfilt(SOS_HF, x))
    ipk = int(np.argmax(lv))
    on = int(np.flatnonzero(lv > lv[ipk] - 20)[0])
    k30, k25 = int(0.03 / FRAME_S), int(0.025 / FRAME_S)
    start = None
    for i in range(ipk + k30, lv.size - k25):
        if lv[i] - lv[i : i + k25].min() >= 10.0:
            start = i
            break
    if start is None:
        return None
    ref = lv[start]
    below = np.flatnonzero(lv[start:] < ref - 30)
    fall_ms = (below[0] if below.size else lv.size - start) * FRAME_S * 1e3
    k15 = int(0.015 / FRAME_S)
    hf_att = hf[on : on + k15].max()
    hf_damp = hf[start : start + k15].max()
    hf_before = np.median(hf[max(start - k15, on + k15) : start]) if start > on + k15 else hf[start]
    return {
        "held_ms": round((start - on) * FRAME_S * 1e3, 1),
        "fall_30db_ms": round(fall_ms, 1),
        "fall_reached": bool(below.size),
        "hf_damp_re_attack_db": round(float(hf_damp - hf_att), 1),
        "hf_damp_re_before_db": round(float(hf_damp - hf_before), 1),
        "level_before_re_peak_db": round(float(ref - lv[ipk]), 1),
    }


def main() -> None:
    res = {}
    for harp in ("191", "192", "193"):
        for dyn in ("F", "M", "P"):
            ns = notes(harp, dyn)
            rows = []
            for k, x in enumerate(ns):
                lab = str(45 - k) if len(ns) == 47 else None
                r = measure(x)
                if r is not None:
                    rows.append({"string": lab, **r})
            res[f"{harp} {dyn}"] = {"notes": len(ns), "measured": len(rows), "rows": rows}
    print(
        "harp dyn: notes measured | held ms | fall 30 dB ms"
        " | damp >4 kHz re attack / re just before"
    )
    summary = {}
    for key, v in res.items():
        r = v["rows"]
        if not r:
            continue
        med = {
            k: float(np.median([x[k] for x in r]))
            for k in ("held_ms", "fall_30db_ms", "hf_damp_re_attack_db", "hf_damp_re_before_db")
        }
        summary[key] = med
        print(
            f"  {key}: {v['notes']} {v['measured']} | {med['held_ms']:.0f} | "
            f"{med['fall_30db_ms']:.0f} | {med['hf_damp_re_attack_db']:+.1f} / "
            f"{med['hf_damp_re_before_db']:+.1f}"
        )
    print("\nby register (all harps and dynamics; strings labelled where the run has 47 notes)")
    by_reg = {}
    for v in res.values():
        for x in v["rows"]:
            if x["string"] is None:
                continue
            i = 0 if x["string"] == "00" else int(x["string"]) + 1  # index into LABELS
            by_reg.setdefault(rv.register_of(i), []).append(x)
    for reg, *_ in rv.REGISTERS:
        r = by_reg.get(reg, [])
        if not r:
            continue
        q = lambda k, r=r: np.percentile([x[k] for x in r], [25, 50, 75])  # noqa: E731
        f, a, b = q("fall_30db_ms"), q("hf_damp_re_attack_db"), q("hf_damp_re_before_db")
        print(
            f"  {reg:22s} n {len(r):3d} | fall {f[1]:.0f} ms ({f[0]:.0f}-{f[2]:.0f}) | >4 kHz re"
            f" attack {a[1]:+.1f} ({a[0]:+.1f}..{a[2]:+.1f}) | re before {b[1]:+.1f}"
            f" ({b[0]:+.1f}..{b[2]:+.1f})"
        )
        summary[reg] = {
            "n": len(r),
            "fall_30db_ms_q": [round(float(v), 1) for v in f],
            "hf_damp_re_attack_db_q": [round(float(v), 1) for v in a],
            "hf_damp_re_before_db_q": [round(float(v), 1) for v in b],
        }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "reference.json").write_text(
        json.dumps({"summary": summary, "runs": res}, indent=1, default=float),
        encoding="utf-8",
        newline="\n",
    )
    _ = math


if __name__ == "__main__":
    main()
