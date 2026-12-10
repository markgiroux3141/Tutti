"""The viola's first numbers and a held note's run time (docs/strings/VIOLA_PLAN.md VA0): the strings'
derived constants, the body's signature modes, then one held mf note per requested string from rest
(natural player, no vibrato), timed, with its held pitch, level and Helmholtz share.

    .venv/Scripts/python.exe scripts/strings/viola_smoke.py [--strings C] [--seconds 1.0]
"""

from __future__ import annotations

import argparse
import math
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tutti.strings.viola import viola as va  # noqa: E402
from tutti.woodwind.air import Event  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--strings", default="C")
    ap.add_argument("--seconds", type=float, default=1.0)
    ap.add_argument("--vel", type=float, default=0.5)
    a = ap.parse_args()
    t = va.tensions_n()
    print(
        "tensions N",
        [round(x, 2) for x in t],
        "nominal",
        [round(x, 2) for x in va.nominal_tensions_n()],
    )
    print("rho_l g/m", [round(1e3 * x, 3) for x in va.rho_l()])
    print("EI N m2", [f"{x:.2e}" for x in va.ei_n_m2()])
    print("T60 points", [tuple(round(v, 2) for v in p) for p in va.t60_points()])
    print(
        "Z0 kg/s",
        [round(x, 3) for x in va.impedances()],
        "force_scale",
        [round(x, 2) for x in va.force_scale()],
    )
    print("dynamics", [tuple(round(v, 3) for v in p) for p in va.DYNAMICS_POINTS])
    print("thermal force N", round(va.THERMAL_FORCE_N, 3))
    modes = va.radiating_modes()
    for name, i in va.signature(modes).items():
        m = modes[i]
        print(f"  {name}: {m.f_hz:.1f} Hz Q {m.q:.1f} m {m.mass_kg:.3f} kg area {m.area_m2:.2e}")
    for sname in a.strings:
        s = "CGDA".index(sname)
        midi = va.OPEN_MIDI[s]
        ev = [Event(0.05, midi, True, a.vel), Event(a.seconds - 0.05, midi, False)]
        t0 = time.perf_counter()
        ctl, _ = va.perform_plan(ev, a.seconds, seed=1, natural=True, vibrato=False, only_string=s)
        t1 = time.perf_counter()
        out = va.simulate(ctl)
        t2 = time.perf_counter()
        x = out["radiated"]
        fs = 96000
        seg = x[int(0.4 * fs) : int((a.seconds - 0.1) * fs)]
        from tutti.core import reference as wr

        tone = wr.tone(seg, fs, va.OPEN_HZ[s])
        cents = 1200 * math.log2(tone.f0_hz / va.OPEN_HZ[s])
        rms_db = 20 * np.log10(np.sqrt(np.mean(seg**2)) / 2e-5)
        v = (
            float(np.median(np.abs(ctl.bow_v_m_s[ctl.bow_v_m_s != 0])))
            if np.any(ctl.bow_v_m_s)
            else 0.2
        )
        dv = out["slip"][int(0.4 * fs) : int((a.seconds - 0.1) * fs), s]
        motion = va.classify_motion(
            dv * np.sign(ctl.bow_v_m_s[int(0.4 * fs) : int((a.seconds - 0.1) * fs)]),
            va.OPEN_HZ[s],
            v,
        )
        print(f"open {sname}: perform {t1 - t0:.1f} s, simulate {t2 - t1:.1f} s for {a.seconds} s "
              f"({(t2 - t1) / a.seconds:.1f} x real time); held {cents:+.1f} c, {rms_db:.1f} dB SPL, {motion}")  # fmt: skip


if __name__ == "__main__":
    main()
