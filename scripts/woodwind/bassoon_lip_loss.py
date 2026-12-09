"""The lips' tissue loss on the deep shell reed, small signal (reports/woodwind/bassoon/hb/README.md
section 10): the reed the practising player plays (two lips, Gazengel's 'human small' bodies, the
seam band), its slit area per pascal against frequency with ShellReed.lip_loss 0 (today) and up.
The question: does a viscoelastic lip take down the reed's own ~2 kHz rise (our fizz above 1.4
kHz) and leave the response flat below 1 kHz (the mids)?

    uv run python scripts/woodwind/bassoon_lip_loss.py [NOTE] [K_LIP C_LIP]   # ~30 s a reed
    LIP_X_MM=7 uv run python scripts/woodwind/bassoon_lip_loss.py D3   # the lips nearer the tip
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import numpy as np  # noqa: E402

LOSSES = (0.0, 0.3, 1.0, 3.0, 10.0)
F_HZ = np.array([100, 200, 300, 500, 700, 1000, 1400, 2000, 2500, 3000, 4000], float)


def main() -> None:
    import bassoon_b3 as b3
    import bassoon_practice_live as pl
    import bassoon_shell_play as sp

    note = sys.argv[1] if len(sys.argv) > 1 else "D3"
    k_b = float(sys.argv[2]) if len(sys.argv) > 2 else None
    c_b = float(sys.argv[3]) if len(sys.argv) > 3 else None
    x_mm = float(os.environ.get("LIP_X_MM", "10.75"))  # the lips' place from the tip
    sp.CACHE_BUILDS = False
    m = b3.midi(note)
    lip_n = b3.lip_force_n(m, "mf", "paired")
    out = {"note": note, "x_lip_mm": x_mm, "f_hz": F_HZ.tolist(), "k_lip": k_b, "c_lip": c_b,
           "rows": {}}  # fmt: skip
    print(f"{note}: |D| re 100 Hz (dB) / phase (deg), lip body k {k_b} c {c_b}, lips {x_mm:g} mm")
    print("loss  " + " ".join(f"{f:>9.0f}" for f in F_HZ))
    for loss in LOSSES:
        var = dict(pl.SEAM, tag="live", two_lips=True, x_lip_mm=x_mm, body="human small")
        var["lip_loss"] = loss
        sr = sp.build(lip_n, True, k_lip=var.pop("k_lip"), var=var)
        if k_b is not None or c_b is not None:
            sr.set_lip_body(k_b, c_b)
        d = sr.area_response(F_HZ)
        rel = 20 * np.log10(np.abs(d) / abs(d[0]))
        ph = np.degrees(np.angle(d / d[0]))
        out["rows"][f"{loss:g}"] = {"db": rel.round(2).tolist(), "deg": ph.round(1).tolist()}
        cells = [f"{a:+5.1f}/{p:+4.0f}" for a, p in zip(rel, ph, strict=True)]
        print(f"{loss:<5g} " + " ".join(cells))
    path = ROOT / f"reports/woodwind/bassoon/hb/lip_loss_{note}_x{x_mm:g}.json"
    path.write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
