"""What rounds the cello's Helmholtz corner? (docs/strings/CELLO_PLAN.md "The body and its
radiation, session 7"; ``cello_source_check.py`` found the model's bridge force 11 dB under a
sawtooth at 2-4 kHz, 20 dB on the C, where Iowa over Wofford's radiativity is within 2-3 dB.)

Held mf notes (the steady player, no vibrato, 2.3 s) under variants set at runtime, each note's
bridge force over 0.8-1.9 s: its harmonics' power x n^2 in bands of harmonic number, dB re
harmonics 2-6 (a sawtooth: 0), and the bow's motion.

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_corner_probe.py \
        [--variants base w03 ...] [--workers 12]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "cache" / "strings" / "cello" / "corner_probe.json"
NOTES = ((0, 36), (0, 45), (1, 43), (1, 50), (2, 50), (2, 57), (3, 57), (3, 64))
NBANDS = ((1, 5), (6, 10), (11, 20), (21, 40), (41, 80))
VARIANTS = {
    "base": {},
    "w03": {"law": "w03"},
    "steady": {"law": "steady"},
    "ribbon": {"bow": "ribbon"},  # the ribbon, the plain hyperbolic friction (no heat)
    "point": {"bow": "point"},  # one contact point, the plain hyperbolic friction
    "narrow": {"width": 0.005},  # the ribbon half as wide
    "wide": {"width": 0.015},
    "lossless": {"t60_hi": 3.0},  # the string's T60 at 2 kHz x 3
    "lossy": {"t60_hi": 1 / 3},
    "f0_loss": {"t60_lo": 3.0},
    "lossless10": {"t60_hi": 10.0},
    "hair4": {"hair": 4.0},  # the hair's stiffness x 4
    "hair025": {"hair": 0.25},
    "rigid": {"rigid": 100.0},  # every body mass and the bridge's x 100: a near-rigid end
    "ribbon_hair4": {"bow": "ribbon", "hair": 4.0},
}


def _apply(v: dict) -> None:
    from tutti.strings.violin import cello as ce

    if "law" in v:
        ce.THERMAL_LAW = v["law"]
    if "bow" in v:
        ce.BOW = v["bow"]
    if "width" in v:
        ce.RIBBON_WIDTH_M = v["width"]
    if "hair" in v:
        ce.HAIR_K_N_M = ce.HAIR_K_N_M * v["hair"]
    if "rigid" in v:
        import dataclasses

        from tutti.strings.violin import body as bd

        k = v["rigid"]
        sig = tuple(
            bd.Mode(m.name, m.f_hz, m.q, m.mass_kg * k, m.area_m2) for m in ce.BODY.signature
        )
        ce.BODY = dataclasses.replace(ce.BODY, signature=sig, mass_stat_kg=ce.BODY.mass_stat_kg * k,
                                      bridge_mass_kg=ce.BODY.bridge_mass_kg * k)  # fmt: skip
    if "t60_hi" in v or "t60_lo" in v:
        from tutti.strings.violin import fd

        hi, lo = v.get("t60_hi", 1.0), v.get("t60_lo", 1.0)

        def grids(fs=None):
            from tutti.strings.violin import engine as en

            fs = en.FS_SIM if fs is None else fs
            out = []
            for s, f0, t in zip(ce.STRINGS, ce.OPEN_HZ, ce.tensions_n(), strict=True):
                t60 = (f0, lo * ce.t60_s(s, t, f0), ce.LOSS_F2_HZ,
                       hi * ce.t60_s(s, t, ce.LOSS_F2_HZ))  # fmt: skip
                out.append(fd.build(ce.LENGTH_M, t, s.rho_l, s.ei, t60, fs))
            return out

        ce.grids = grids


def _one(job: tuple[str, int, int]) -> dict:
    name, s, midi = job
    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    _apply(VARIANTS[name])
    fs = en.FS_SIM
    ev = [Event(0.05, midi, True, 0.5), Event(2.0, midi, False)]
    ctl, _ = ce.perform_plan(ev, 2.3, seed=1, natural=False, vibrato=False, only_string=s)
    out = ce.simulate(ctl)
    a, b = int(0.8 * fs), int(1.9 * fs)
    f, p = signal.welch(out["bridge_n"][a:b], fs, nperseg=1 << 15)
    f0 = 440 * 2 ** ((midi - 69) / 12)
    df = f[1] - f[0]
    n = np.arange(1, 81)
    w = max(int(0.03 * f0 / df), 2)
    h = np.array([p[max(int(round(k * f0 / df)) - w, 0) : int(round(k * f0 / df)) + w + 1].sum()
                  for k in n])  # fmt: skip
    lev = 10 * np.log10(np.maximum(h * n**2, 1e-30))
    ref = lev[1:6].mean()
    vb = float(np.median(np.abs(ctl.bow_v_m_s[a:b])))
    dv = out["slip"][a:b, s] * np.sign(ctl.bow_v_m_s[a:b])
    return {"v": name, "s": s, "midi": midi,
            "bands": [round(float(lev[lo - 1 : hi].mean() - ref), 1) for lo, hi in NBANDS],
            "motion": ce.classify_motion(dv, f0, vb, fs)}  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variants", nargs="+", default=list(VARIANTS))
    ap.add_argument("--workers", type=int, default=int(os.environ.get("CELLO_WORKERS", "12")))
    ap.add_argument("--redo", action="store_true")
    a = ap.parse_args()
    have = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    jobs = [(v, s, m) for v in a.variants for s, m in NOTES
            if a.redo or f"{v}:{s}:{m}" not in have]  # fmt: skip
    if jobs:
        with ProcessPoolExecutor(a.workers, max_tasks_per_child=1) as ex:  # variants stick
            for r in ex.map(_one, jobs):
                have[f"{r['v']}:{r['s']}:{r['midi']}"] = r
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(have), encoding="utf-8", newline="\n")
    print("harmonic bands", NBANDS, "(dB re harmonics 2-6, power x n^2; a sawtooth 0)")
    for v in a.variants:
        rows = [have[f"{v}:{s}:{m}"] for s, m in NOTES]
        med = np.median([r["bands"] for r in rows], axis=0)
        mot = sum(r["motion"] == "helmholtz" for r in rows)
        print(f"{v:9s} median", " ".join(f"{x:6.1f}" for x in med), f"| Helmholtz {mot}/8")
        for r in rows:
            print(f"   {'CGDA'[r['s']]}{r['midi']}", " ".join(f"{x:6.1f}" for x in r["bands"]),
                  r["motion"])  # fmt: skip


if __name__ == "__main__":
    main()
