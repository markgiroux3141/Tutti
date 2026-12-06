"""Profiles for the closing candidate (reports/woodwind/oboe/closing/): the user's ear, 2026-12-05.

    harmonics  per note, each harmonic's level (dB re the note's total) and band shares:
               today, the candidate, the god reference, Iowa and Philharmonia (listen/)
    phrases    per note in the low phrases: held level (dB re the phrase's median note),
               pitch (cents), 4-8 kHz; Iowa's raw per-note levels at mf (one session's gain)
               as the real spread; each note's breath in the phrase against the held note's

Writes profile.json beside the closing report.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "woodwind"))

OUT = ROOT / "reports" / "woodwind" / "oboe" / "closing"
LST = OUT / "listen"
NOTES = ("A#3", "B3", "C4", "D4", "E4")
LABELS = ("a_today", "b_candidate", "c_god_ref", "mf_z_iowa", "mf_z_philharmonia")
BANDS = ((0, 1000), (1000, 2000), (2000, 4000), (4000, 8000), (8000, 16000))
NL = "\n"


def hz_of(note: str) -> float:
    from tutti.woodwind import oboe as ob

    return 440.0 * 2 ** ((ob.midi_of(note) - 69) / 12)


def spectrum(x: np.ndarray, fs: int, nfft: int = 16384) -> tuple[np.ndarray, np.ndarray]:
    from scipy import signal as sg

    f, p = sg.welch(x, fs, window="hann", nperseg=min(nfft, x.size), noverlap=None)
    return f, p


def refine_f0(f: np.ndarray, p: np.ndarray, f_guess: float) -> float:
    """The f0 within +-60 c of the written pitch maximising the first 8 harmonics' power."""
    best, f_best = -1.0, f_guess
    for c in np.arange(-60, 61, 2):
        f0 = f_guess * 2 ** (c / 1200)
        s = sum(np.interp(k * f0, f, p) for k in range(1, 9))
        if s > best:
            best, f_best = s, f0
    return f_best


def harmonic_levels(x: np.ndarray, fs: int, f_guess: float) -> dict:
    f, p = spectrum(x, fs)
    f0 = refine_f0(f, p, f_guess)
    tot = float(np.sum(p[(f > 50) & (f < 16000)]))
    hs = []
    k = 1
    while k * f0 < 16000:
        w = (f > k * f0 * 0.97) & (f < k * f0 * 1.03)
        hs.append(round(10 * np.log10(max(float(np.sum(p[w])), 1e-30) / tot), 1))
        k += 1
    bands = {
        f"{lo // 1000}-{hi // 1000}k": round(
            10 * np.log10(max(float(np.sum(p[(f >= max(lo, 50)) & (f < hi)])), 1e-30) / tot), 1
        )
        for lo, hi in BANDS
    }
    cen = float(np.sum(f[(f > 50) & (f < 16000)] * p[(f > 50) & (f < 16000)]) / tot)
    return {"f0": round(f0, 2), "h": hs, "bands": bands, "centroid_hz": round(cen)}


def harmonics(_a) -> dict:
    import soundfile as sf

    res = {}
    for note in NOTES:
        tag = note.replace("#", "s")
        res[note] = {}
        for lab in LABELS:
            path = LST / f"{tag}_{lab}.wav"
            if not path.exists():
                continue
            x, fs = sf.read(path)
            # the held part: past the attack (0.3 s), before the release (0.15 s); the
            # references are cut already, so they keep more
            a0 = int((0.05 if "z_" in lab else 0.3) * fs)
            x = x[a0 : x.size - int(0.15 * fs)]
            res[note][lab] = harmonic_levels(x, fs, hz_of(note))
    for note, d in res.items():
        print(f"\n{note}  (dB re total; harmonics 1-12, then bands)")
        for lab, r in d.items():
            hs = " ".join(f"{v:6.1f}" for v in r["h"][:12])
            bs = " ".join(f"{k}:{v:6.1f}" for k, v in r["bands"].items())
            print(f"  {lab:18s} {hs}   | {bs}  cen {r['centroid_hz']}")
    return res


def held_level_db(x: np.ndarray, fs: int, t0: float, t1: float) -> float:
    a, b = int((t0 + 0.08) * fs), int((t1 - 0.03) * fs)
    seg = x[a:b]
    return 20 * np.log10(max(float(np.sqrt(np.mean(seg * seg))), 1e-12))


def phrases(_a) -> dict:
    import oboe_god as god
    import soundfile as sf
    from oboe_reed_edge import held
    from oboe_shallow import low_phrases
    from reed_phrases import schedule

    from tutti.core import reference as rf
    from tutti.woodwind import oboe as ob
    from tutti.woodwind import oboe_design as od

    geo = od.main_oboe()
    res = {"phrases": {}, "iowa_raw_mf": {}, "breath": {}}
    for pname, groups in low_phrases().items():
        _ev, notes, _sw, seconds = schedule("oboe", groups, god.MF)
        ctl = od.perform(geo, _ev, seconds, seed=1)
        fs_c = round(ctl.mouth_pa.size / seconds)
        res["breath"][pname] = []
        for m, t0, t1, _k in notes:
            name = ob.name_of(m)
            seg = ctl.mouth_pa[int((t0 + 0.08) * fs_c) : int((t1 - 0.03) * fs_c)]
            hc = held(geo, m, 1, god.MF)
            ref = float(np.median(hc.mouth_pa[int(0.3 * fs_c) : int(1.5 * fs_c)]))
            res["breath"][pname].append({
                "note": name, "median_x": round(float(np.median(seg)) / ref, 3),
                "min_x": round(float(seg.min()) / ref, 3),
                "max_x": round(float(seg.max()) / ref, 3),
                "held_pa": round(ref),
            })  # fmt: skip
        for lab in ("a_today", "b_candidate"):
            x, fs = sf.read(LST / f"phrase_{pname}_{lab}.wav")
            rows = []
            for m, t0, t1, _k in notes:
                lv = held_level_db(x, fs, t0, t1)
                a, b = int((t0 + 0.08) * fs), int((t1 - 0.03) * fs)
                hl = harmonic_levels(x[a:b], fs, 440.0 * 2 ** ((m - 69) / 12))
                cents = 1200 * np.log2(hl["f0"] / (440.0 * 2 ** ((m - 69) / 12)))
                rows.append({"note": ob.name_of(m), "level_db": lv, "cents": round(float(cents)),
                             "top": hl["bands"]["4-8k"], "bands": hl["bands"]})  # fmt: skip
            med = float(np.median([r["level_db"] for r in rows]))
            for r in rows:
                r["level_db"] = round(r["level_db"] - med, 1)
            res["phrases"][f"{pname}/{lab}"] = rows
    # Iowa's notes at mf, raw (each octave's file is one take at one gain): the real spread of level
    for note in ("A#3", "B3", "C4", "D4", "E4", "F4", "G4"):
        m = ob.midi_of(note)
        octave = next(k for k, v in rf.OBOE.octaves.items() if m in v)
        seg = rf.notes("mf", octave, rf.OBOE).get(m)
        if seg is not None:
            n = seg.size
            s = seg[n // 4 : 3 * n // 4]
            lv = 20 * np.log10(float(np.sqrt(np.mean(s * s))))
            res["iowa_raw_mf"][note] = {"octave_file": octave, "level_db": lv}
    med = float(np.median([v["level_db"] for v in res["iowa_raw_mf"].values()]))
    for v in res["iowa_raw_mf"].values():
        v["level_db"] = round(v["level_db"] - med, 1)
    for k, rows in res["phrases"].items():
        print(f"\n{k}")
        for r in rows:
            print(
                f"  {r['note']:4s} level {r['level_db']:+6.1f} dB"
                f"  cents {r['cents']:+4d}  4-8k {r['top']:6.1f}"
            )
    print(
        "\nIowa raw mf (dB re median):",
        {k: (v["level_db"], v["octave_file"]) for k, v in res["iowa_raw_mf"].items()},
    )
    for k, rows in res["breath"].items():
        print(f"\nbreath in {k} (x the held note's):")
        for r in rows:
            print(
                f"  {r['note']:4s} median {r['median_x']:.3f}  min {r['min_x']:.3f}"
                f"  max {r['max_x']:.3f}  (held {r['held_pa']} Pa)"
            )
    return res


def main() -> None:
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("what", nargs="*", help="harmonics, phrases (default both)")
    a = p.parse_args()
    path = OUT / "profile.json"
    old = json.loads(path.read_text("utf-8")) if path.exists() else {}
    for w in a.what or ["harmonics", "phrases"]:
        old[w] = {"harmonics": harmonics, "phrases": phrases}[w](a)
    path.write_text(json.dumps(old, indent=1), encoding="utf-8", newline=NL)


if __name__ == "__main__":
    main()
