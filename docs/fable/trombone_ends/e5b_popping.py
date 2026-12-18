"""Check: our mouthpiece's Helmholtz ("popping") frequency against a measured tenor mouthpiece's.

The reference: a Denis Wick 7AL, cup 12 cm^3, 535 Hz with a Q of 23 measured alone and 460 Hz as
it fits the trombone's impedance (Campbell, Gilbert & Myers 2021, The Science of Brass
Instruments, as given in Woodhouse, Euphonics 11.5.2, web:
https://euphonics.org/11-5-2-modelling-a-brass-mouthpiece/). Ours (trombone.MOUTHPIECE_MM, a
provisional 5.65 cm^3 cup) alone, its end radiating, through the transfer-matrix model: the first
peak of the impedance seen from the rim. Then the same with the cup deeper (e5's stretch).

    .venv/Scripts/python.exe docs/fable/trombone_ends/e5b_popping.py
"""

from __future__ import annotations

import sys

import numpy as np
from common import ROOT, save
from e5_mouthpiece import cup_cm3, mouthpiece

sys.path.insert(0, str(ROOT / "scripts" / "brass"))
import trombone_bore as bore  # noqa: E402

F = np.arange(200.0, 1500.0, 0.5)


def main() -> None:
    rows = []
    for depth_x in (1.0, 1.25, 1.5, 1.75, 2.0, 2.25):
        for throat in (3.2, 3.5):
            mp = mouthpiece(depth_x, throat)
            pts = [(x * 1e-3, r * 1e-3) for x, r in mp]
            z = np.abs(bore.tmm(pts, F, bore.lr_end(pts[-1][1])))
            k = int(np.argmax(z))
            half = z[k] / np.sqrt(2)
            lo = k
            while lo > 0 and z[lo] > half:
                lo -= 1
            hi = k
            while hi < z.size - 1 and z[hi] > half:
                hi += 1
            q = F[k] / max(F[hi] - F[lo], 1e-9)
            rows.append({"depth_x": depth_x, "throat_mm": throat, "cup_cm3": round(cup_cm3(mp), 2),
                         "pop_hz": float(F[k]), "q": round(float(q), 1)})  # fmt: skip
            print(rows[-1])
    save("e5b_popping", rows)


if __name__ == "__main__":
    main()
