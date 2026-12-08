"""The bassoon's deep reed under a player's lips (docs/woodwind/BASSOON_DEEP_REED_PLAN.md step 7;
docs/fable/REED_LAB_DESIGN.md V8; reports/woodwind/bassoon/deep_reed/README.md "The player").

The shell that passes Grothe's rig (the seam, refitted: ``bassoon_reed_seam.py full 0.45 0.09
--refit``) with its lips given bodies (``ShellReed.lip_body``): Gazengel et al. 2007 Table 1's lips
(a mass, a damping and a compliance each, measured on a human lower lip and a glycerin-filled
balloon, at a small / medium / high lip force; under a plate, not a reed: their size is an order of
magnitude). Grothe's artificial lip is the glycerin balloon over 3 mm of cellular rubber and a rigid
rib (Grothe 2012 p. 2, citing Gazengel); a player's two lips are the human ones, over the teeth.

    uv run python scripts/woodwind/bassoon_reed_player.py v8     # ~1 min

V8: the slit's area per pascal against frequency (the small signal about the lipped rest), the
lips rigid (the rig's model) against the lips with bodies; the fast stiffness over the slow. Writes
reports/woodwind/bassoon/deep_reed/player.json."""

from __future__ import annotations

import argparse
import dataclasses
import json
import os
import sys
import time
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import bassoon_reed_seam as sm  # noqa: E402
import bassoon_reed_shell as rs  # noqa: E402

from tutti.woodwind import bassoon_reed as br  # noqa: E402
from tutti.woodwind.depth.reed_shell import Lip  # noqa: E402
from tutti.woodwind.depth.shell_reed import ShellReed  # noqa: E402

OUT = rs.OUT
# Gazengel et al. 2007 Table 1: mass (g), damping (N s/m), compliance (um/N); the same values as
# scripts/woodwind/reed_lip_bar.py's
GAZENGEL = {
    "human small": (6.3, 5.8, 300.0),
    "human medium": (2.0, 13.0, 55.0),
    "human high": (2.0, 29.0, 11.0),
    "glycerin small": (1.8, 0.7, 1400.0),
    "glycerin medium": (2.8, 1.15, 434.0),
    "glycerin high": (2.6, 2.7, 163.0),
}
# the refitted seam (README "The seam band": E from 1306 Hz, the scale from the rig's F(0.25 mm))
SEAM = {"seam_m": 0.45e-3, "seam_slope": 0.09, "seam_power": 1.0}
SEAM_FIT = (1.671e9, 1.1392)
FREQS = (0.0, 100.0, 300.0, 500.0, 1000.0, 1500.0)


def body(name: str) -> tuple[float, float, float]:
    m_g, c, comp = GAZENGEL[name]
    return (m_g * 1e-3, 1e6 / comp, c)


def seam_pair():
    bl = dataclasses.replace(sm.rig2_blade(), e_long_pa=SEAM_FIT[0], thick_scale=SEAM_FIT[1],
                             **SEAM)  # fmt: skip
    return sm.make_pair(bl)


def lips_at_h(
    pair, h_inf: float, two: bool, k_lip: float = sm.K_LIP, x_l: float = sm.X_FIT
) -> list[tuple[Lip, float]]:
    """One lip (Grothe's rig, lower blade) or two (a player's, one on each blade, symmetric) at
    x_l from the tip, pressed to the slit h_inf at rest."""
    if not two:
        lip = Lip(x_l, rs.LIP_R_M, k_lip)
        z, _ = sm.set_h(pair, lip, h_inf)
        return [(lip, z)]
    lo, up = Lip(x_l, rs.LIP_R_M, k_lip, 1), Lip(x_l, rs.LIP_R_M, k_lip, -1)
    f0 = np.zeros(pair.sym.ndof)
    z0 = pair.sym.lip_touch(lo)
    a, b = z0, z0 - 1.5e-3  # bisection on the common height
    st = None
    for _ in range(60):
        z = 0.5 * (a + b)
        st = pair.solve(f0, [(lo, z), (up, z)], st)
        if abs(st["h_m"] - h_inf) < 2e-6:
            break
        a, b = (z, b) if st["h_m"] > h_inf else (a, z)
    return [(lo, z), (up, z)]


def v8(h_list=(0.3e-3, 0.6e-3, 0.9e-3)) -> list[dict]:
    pair = seam_pair()
    rows = []
    for h in h_list:
        for two in (False, True):
            lips = lips_at_h(pair, h, two)
            names = ["rigid"] + [n for n in GAZENGEL if n.startswith("human" if two else "glyc")]
            for name in names:
                lb = None if name == "rigid" else body(name)
                sr = ShellReed(pair, lips, 1 / 96000, eta=1 / br.GROTHE_QR, lip_body=lb,
                               band_contact=True)  # fmt: skip
                a = np.abs(sr.area_response(np.array(FREQS)))
                fr = np.linspace(200, 4000, 761)
                af = np.abs(sr.area_response(fr))
                f_l = [float(np.sum(kw)) for _, _, kw in sr.lip_b]
                rows.append({"h_mm": h * 1e3, "lips": 2 if two else 1, "body": name,
                             "area_mm2_kpa": (a * 1e9).tolist(), "freqs_hz": list(FREQS),
                             "peak_hz": float(fr[np.argmax(af)]),
                             "lip_n": [round(x, 3) for x in sr.lip_force_n()],
                             "cushion_n_m": f_l})  # fmt: skip
    return rows


def show(rows: list[dict]) -> None:
    print("h mm lips body            | |dS/dp| mm^2/kPa at " + " / ".join(f"{f:.0f}" for f in FREQS)
          + " Hz | slow / fast(300, 500, 1000) | peak Hz | lip N | cushion N/m")  # fmt: skip
    for r in rows:
        a = r["area_mm2_kpa"]
        print(
            f"{r['h_mm']:.1f} {r['lips']}  {r['body']:15s} | "
            + " ".join(f"{x:5.2f}" for x in a)
            + f" | {a[0] / a[2]:4.2f} {a[0] / a[3]:4.2f} {a[0] / a[4]:4.2f} | "
            f"{r['peak_hz']:5.0f} | {r['lip_n']} | {[f'{x:.2e}' for x in r['cushion_n_m']]}"
        )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["v8"])
    a = ap.parse_args()
    t0 = time.perf_counter()
    if a.cmd == "v8":
        rows = v8()
        show(rows)
        path = OUT / "player.json"
        d = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        d["v8"] = rows
        path.write_text(json.dumps(d, indent=1), encoding="utf-8", newline="\n")
    print(f"[{time.perf_counter() - t0:.0f} s]")


if __name__ == "__main__":
    main()
