"""The low strings' brightness (docs/fable/CELLO_TONE_FABLE.md "The low strings' brightness"):
four of Iowa's mf notes on the corrected body (fable_cello_probe's v2: the wolf at ZW14's -25.0 dB,
no eliminator, a 4.5 g bridge top, its radiation refitted), each band's share of the note's energy
against Iowa's same note, for the candidates that depend on the string:

    base       v2 as it is
    loss4k     the strings' loss matched to Valette's at 4 kHz, not 2 (``cello.LOSS_F2_HZ``)
    loss8k     ... at 8 kHz
    wofford    Wofford 2018's bow: 72 mm at mf (``BOW_PLACE`` 1) and little lean on the low
               strings (force ~ Z0 ** 0.25: C 1.27 x the A's; W18's means C 1.8, A 1.6 N)
    wofford4k  both
    torsion    the strings' torsion on (``cello.TORSION_ON``)

Values are set on the modules in this process only; nothing is written but the cache below.

    export OPENBLAS_NUM_THREADS=1 PYTHONPATH=.
    .venv/Scripts/python.exe scripts/strings/fable_cello_bright.py

-> cache/strings/cello/fable/bright.json, bright_<cond>_<note>.npy (48 kHz)
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
CACHE = ROOT / "cache" / "strings" / "cello" / "fable"
NOTES = ((0, 36), (0, 45), (1, 43), (2, 50))
CONDS = ("base", "loss4k", "loss8k", "torsion", "wofford", "wofford4k")
BANDS = (200, 500, 1000, 2000, 4000)


def main() -> None:
    import cello_texture_ab as ab
    import fable_cello_ear as ear
    import fable_cello_probe as pr

    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import cello_reference as cr
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    print(json.dumps(pr.apply("v2")))
    held = cr.held_notes("mf")
    path = CACHE / "bright.json"
    rows = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    from tutti.strings.violin import player

    base = (ce.LOSS_F2_HZ, ce.FORCE_Z_POWER, ce.TORSION_ON)
    stop0, rosin0 = ce.STOP_FORCE_POWER, ce.PROFILE["ROSIN_NOISE"] / player.ROSIN_NOISE
    fs = en.FS_SIM
    a, b = int(0.9 * fs), int(2.5 * fs)
    for cond in CONDS:
        ce.LOSS_F2_HZ, ce.FORCE_Z_POWER, ce.TORSION_ON = base
        if cond.startswith("wofford"):  # the last conditions: the map stays moved after them
            ab.configure(stop0, rosin0, 1.0)
            ce.FORCE_Z_POWER = (0.25, 0.25)
        if cond.endswith("4k"):
            ce.LOSS_F2_HZ = 4000.0
        if cond == "loss8k":
            ce.LOSS_F2_HZ = 8000.0
        if cond == "torsion":
            ce.TORSION_ON = True
        for s, m in NOTES:
            key = f"{cond}:{'CGDA'[s]}{m}"
            if key in rows:
                continue
            t0 = time.time()
            f0 = 440 * 2 ** ((m - 69) / 12)
            ev = [Event(0.05, m, True, 0.5), Event(2.6, m, False)]
            ctl, _ = ce.perform_plan(ev, 3.0, seed=7, natural=True, vibrato=False, only_string=s)
            out = ce.simulate(ctl)
            vb = float(np.median(np.abs(ctl.bow_v_m_s[a:b])))
            motion = ce.classify_motion(
                out["slip"][a:b, s] * np.sign(ctl.bow_v_m_s[a:b]), f0, vb, fs
            )
            x = ce.to_wav(out["radiated"], 48000).astype(np.float32)
            np.save(CACHE / f"bright_{cond}_{'CGDA'[s]}{m}.npy", x)
            mm, mi = ear.measure(x, 48000.0, f0), ear.measure(held[(s, m)], 44100.0, f0)
            rows[key] = {
                "motion": motion,
                "force_n": round(float(np.median(ctl.bow_force_n[a:b, s])), 2),
                "x_mm": round(1e3 * float(np.median(ctl.bow_x_m[a:b])), 1),
                "off_pct": round(mm["off_pct"], 3),
                "cents": round(1200 * float(np.log2(mm["f0_hz"] / f0)), 1),
                "diff_db": {str(lo): round(mm[f"lev_{lo}"] - mi[f"lev_{lo}"], 1) for lo in BANDS},
                "seconds": round(time.time() - t0, 1),
            }
            print(key, json.dumps(rows[key]), flush=True)
            path.write_text(json.dumps(rows, indent=1), encoding="utf-8", newline="\n")
    ce.LOSS_F2_HZ, ce.FORCE_Z_POWER, ce.TORSION_ON = base
    print("\nmodel - Iowa, dB, bands from", BANDS, "Hz; the four notes' median")
    for cond in CONDS:
        d = np.array(
            [[rows[f"{cond}:{'CGDA'[s]}{m}"]["diff_db"][str(lo)] for lo in BANDS] for s, m in NOTES]
        )
        held = sum(rows[f"{cond}:{'CGDA'[s]}{m}"]["motion"] == "helmholtz" for s, m in NOTES)
        med = "  ".join(f"{v:+6.1f}" for v in np.median(d, axis=0))
        print(f"{cond:10s}", med, "  helmholtz", held)


if __name__ == "__main__":
    main()
