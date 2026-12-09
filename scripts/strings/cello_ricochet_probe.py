"""Why the cello's ricochet is raucous (docs/strings/CELLO_ARTICULATIONS_HANDOFF_2.md C): the
articulations' ricochet take (four notes a throw at 4 a beat, 60 bpm), per throw the solved peak
(``player.ricochet_throw``, capped at ``RICOCHET_PEAK_RANGE_N``) and its landings against the notes'
starts, per bounce its peak force against Schelleng's maximum at the bow's speed and beta (F_max =
2 Z0 v / (beta (mu_s - mu_d))), and each note's motion. ``--set NAME=VALUE`` sets ``cello.PROFILE``
entries or player constants (RICOCHET_HAIR_M, RICOCHET_SPEED, ...).

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe
        scripts/strings/cello_ricochet_probe.py [--set RICOCHET_HAIR_M=0.35]
"""

from __future__ import annotations

import argparse
import ast
import math
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", nargs="*", default=[])
    ap.add_argument("--tempo", type=float, default=None, help="the take's bpm (60)")
    ap.add_argument("--spicc", action="store_true", help="the same notes in spiccato")
    a = ap.parse_args()
    import cello_articulations as ca
    import violin_meditation as vm

    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en
    from tutti.strings.violin import player as pl

    for kv in a.set:
        k, v = kv.split("=", 1)
        ce.PROFILE[k] = ast.literal_eval(v)
    pc, _what, _opts = ca.takes()["ricochet"]
    if a.tempo or a.spicc:
        notes = ["D3", "E3", "F3", "G3", "A3", "G3", "F3", "E3"] * 2
        flags, slur = ("spicc", 1) if a.spicc else ("ric", 4)
        pc = ca.each(notes, 0.25, flags, tempo=a.tempo or 60.0, slur=slur)
    with tempfile.TemporaryDirectory() as tmp:
        res = vm.play(pc, (1, 99), "ricochet_probe", Path(tmp), seed=ca.SEED, instrument="cello")
    ctl, plan = res["_ctl"], res["_plan"]
    fs = en.FS_SIM
    starts = sorted(n["t"] for n in res["note_times"])
    ts = ce.tensions_n()
    fr = ce.FRICTION
    motions = [f"{n['midi']}{n.get('string', '')}:{n['motion']}" for n in res["notes"]]
    print("notes:", " ".join(motions))
    sound(res, fs)
    for g in plan.bounces or []:
        t0 = g["t"]
        notes = [t for t in starts if t0 - 1e-3 <= t][:4]
        lands = [t0 + x for x in g["landings_s"]]
        print(
            f"throw at {t0:.3f} s: peak {g['throw_peak_n']} N (cap {pl.RICOCHET_PEAK_RANGE_N}),"
            f" bounce {g['bounce_hz']:.1f} Hz"
        )
        print("  notes   ", " ".join(f"{t - t0:.3f}" for t in notes))
        print("  landings", " ".join(f"{t - t0:.3f}" for t in lands))
        for t, pk in zip(lands, g["peaks_n"], strict=False):
            i = int(round(t * fs))
            fn = ctl.bow_force_n[i : i + int(0.05 * fs)]
            s = int(np.argmax(fn.max(axis=0)))
            v = float(np.abs(ctl.bow_v_m_s[i]))
            x = float(ctl.bow_x_m[i])
            spk = ce.STRINGS[s]
            z0 = math.sqrt(ts[s] * spk.rho_l)
            # the speaking length: the string's open length (a bound; stopped is shorter)
            beta = x / ce.LENGTH_M
            fmax = 2 * z0 * v / (beta * (fr.mu_s - fr.mu_d)) if beta > 0 else math.inf
            print(
                f"    bounce peak {pk:5.2f} N  v {v:.3f} m/s  x {x * 1e3:.0f} mm"
                f"  F_max(open) {fmax:.2f} N"
            )


def sound(res: dict, fs: float) -> None:
    """The take's roughness by its sound (the slip classes misread bounced notes: VIOLIN_PLAN.md
    "The 8 a second spiccato"): the share of 40 ms frames under 0.95 periodicity
    (``cello_texture.periodicity``) and each note's floor between harmonics re them
    (``philharmonia.spectrum``'s bands over the note's whole span, one Hann window: the notes are
    too short for its Welch; compare takes with each other, not with the held notes' figures)."""
    import cello_texture as tx
    from scipy import signal

    x = res["_out"]["radiated"]
    per = tx.periodicity(x, fs)
    floors = []
    for nt in res["note_times"]:
        seg = x[int(nt["t"] * fs) : int(nt["end"] * fs)]
        if seg.size < int(0.05 * fs):
            continue
        f, pw = signal.periodogram(seg, fs, window="hann", nfft=8 * seg.size)
        f0 = 440.0 * 2 ** ((nt["midi"] - 69) / 12)

        def band(fc: float, f=f, pw=pw) -> float:
            m = (f > fc * 0.97) & (f < fc * 1.03)
            return float(pw[m].sum()) if np.any(m) else 1e-30

        mid = np.mean([band((k + 0.5) * f0) for k in range(1, 9)])
        harm = np.mean([band(k * f0) for k in range(1, 10)])
        floors.append(float(10 * np.log10(mid / harm)))
    print(
        f"sound: rough frames {float(np.mean(per < 0.95)):.3f}, floor median"
        f" {float(np.median(floors)):.1f} dB (quartiles {np.percentile(floors, 25):.1f}"
        f" / {np.percentile(floors, 75):.1f}, {len(floors)} notes)"
    )


if __name__ == "__main__":
    main()
