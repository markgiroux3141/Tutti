"""How far a sounding partial holds as the lips rise (docs/brass/TUBA_PLAN.md "T7", stop point 2):
a note held at its own tension, the lips glided up 900 c over 1.5 s and back, the pitch read by
``tuba_lab.pitch_hz`` in 50 ms windows; on the lip as played (``fable``), without its mass floor
(``nofloor``: T3's mass law), and T3's lip (``t3``: also its contact spring).

    .venv/Scripts/python.exe scripts/brass/tuba_hold.py [--notes D3,A#2,A#3,F3] [--lips fable]

-> reports/brass/tuba2/t7/hold.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tutti.brass import tuba  # noqa: E402
from tutti.brass import tuba_horn as th  # noqa: E402
from tutti.brass import tuba_lab as lab  # noqa: E402
from tutti.brass import tuba_player as tp  # noqa: E402
from tutti.brass.brass import FS_SIM, hz  # noqa: E402
from tutti.brass.trumpet_player import LineNote  # noqa: E402

OUT = ROOT / "reports" / "brass" / "tuba2" / "t7"
UP_C = 900.0
WIN_S = 0.05


def _job(args):
    name, vel, var = args
    if var in ("nofloor", "t3"):
        th.mass_track = lambda lip_hz: np.full(np.asarray(lip_hz).size, th.LIP.mu_hz)
    if var == "t3":
        th.LIP = th.LIP_T3
    m = tuba.midi_of(name)
    line = [LineNote(m, 0.1, 3.6, False, vel)]
    ctl = tp.controls(line, None, tp.PLAIN, 1)
    t = np.arange(ctl.lip_hz.size) / FS_SIM
    c = np.interp(t, [0.6, 2.1, 3.6], [0.0, UP_C, 0.0], left=0.0, right=0.0)
    ctl.lip_hz = ctl.lip_hz * 2 ** (c / 1200)
    tt, horn, rad = tp.played()
    y = np.asarray(th.simulate(tt, ctl, nl=1.0, radiation=rad, horn=horn)["mouthpiece"])
    rows = []
    for t0 in np.arange(0.4, 3.55, WIN_S):
        a, b = int(t0 * FS_SIM), int((t0 + WIN_S) * FS_SIM)
        x = y[a:b]
        cc = round(float(np.interp(t0 + 0.5 * WIN_S, t, c)))
        if np.sqrt(np.mean((x - x.mean()) ** 2)) < 50:
            rows.append([round(float(t0), 2), cc, None])
            continue
        f = lab.pitch_hz(x, FS_SIM)
        p = round(float(1200 * np.log2(f / hz(m)))) if np.isfinite(f) and f > 0 else None
        rows.append([round(float(t0), 2), cc, p])
    up = [r for r in rows if 0.6 <= r[0] < 2.1]
    held = [r[1] for r in up if r[2] is not None and abs(r[2]) < 100]
    return {"note": name, "vel": vel, "lip": var, "holds_to_c": max(held) if held else None,
            "rows": rows}  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--notes", default="D3,A#2,A#3,F3")
    ap.add_argument("--lips", default="fable,nofloor,t3")
    ap.add_argument("--vel", type=float, default=0.5)
    ap.add_argument("--workers", type=int, default=12)
    a = ap.parse_args()
    jobs = [(n, a.vel, v) for n in a.notes.split(",") for v in a.lips.split(",")]
    with ProcessPoolExecutor(a.workers) as ex:
        got = list(ex.map(_job, jobs, chunksize=1))
    for r in got:
        print(
            f"  {r['note']:4s} {r['lip']:8s}: the partial holds with the lips to "
            f"{r['holds_to_c']} c over its own tension (pitch within 100 c)"
        )
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "hold.json").write_text(json.dumps(got, indent=0), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
