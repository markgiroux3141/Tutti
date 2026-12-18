"""Check 2: do the model's lips buzz on their own?

The trombone's mouthpiece and leadpipe on a tube so long that no reflection returns inside the
run (60 m of the slide's bore: the round trip 0.35 s), the lips at a note's tension and breath.
A player's lips buzz on a mouthpiece alone, and at a note's start they sound for the first
round trip of the tube (16 ms on a trombone) before any reflection reaches them.

    .venv/Scripts/python.exe docs/fable/trombone_ends/e2_free_buzz.py
"""

from __future__ import annotations

import math

import numpy as np
from common import FS_SIM, hz, lab, save, tb

from tutti.brass import brass, lips

LONG_M = 60.0
SECONDS = 0.30


def long_horn() -> brass.Horn:
    f = tb.GEO.front()
    x0 = f[-1][0]
    pts = list(f) + [(x0 + LONG_M, tb.INNER_R_M)]
    return brass.Horn(brass.Profile(tuple(p[0] for p in pts), tuple(p[1] for p in pts)), ())


def buzz(net, horn, midi: int, ratio: float, mouth_pa: float) -> dict:
    ctl = lab.controls(midi, ratio, mouth_pa, SECONDS)
    out = lips.simulate(horn, ctl, lab.lip_for(midi), net, nl=0.0)
    a, b = int(0.10 * FS_SIM), int(0.29 * FS_SIM)
    p = out["mouthpiece"][a:b]
    ac = p - p.mean()
    r = float(np.sqrt(np.mean(ac * ac)))
    early = out["mouthpiece"][int(0.03 * FS_SIM) : int(0.06 * FS_SIM)]
    r_early = float(np.std(early))
    f = float("nan")
    if r > 1.0:
        w = np.hanning(ac.size)
        sp = np.abs(np.fft.rfft(ac * w, 1 << 18))
        k = int(np.argmax(sp[20:])) + 20
        f = k * FS_SIM / (1 << 18)
    return {
        "note": tb.name_of(midi), "ratio": ratio, "mouth_pa": round(mouth_pa, 0),
        "cup_dc_pa": round(float(p.mean()), 1), "cup_ac_rms_pa": round(r, 2),
        "early_ac_rms_pa": round(r_early, 2),
        "hz": None if not math.isfinite(f) else round(f, 1),
        "re_note": None if not math.isfinite(f) else round(f / hz(midi), 3),
        "h_mean_um": round(1e6 * float(np.mean(out["h"][a:b])), 1),
    }  # fmt: skip


def main() -> None:
    horn = long_horn()
    net = brass.build(horn)
    print("cells", net.left.size)
    rows = []
    for name in ("A#2", "F4", "G4", "A#4"):
        m = tb.midi_of(name)
        mf = lab.breath_mf_pa(m)
        for bx in (0.45, 1.0, 2.2, 4.5):
            for ry in (1.0, 1.2, 1.4):
                r = buzz(net, horn, m, ry, bx * mf)
                r["breath_x"] = bx
                rows.append(r)
                print(r)
    save("e2_free_buzz", rows)


if __name__ == "__main__":
    main()
