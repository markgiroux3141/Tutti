"""How long a tongued note takes to speak on the tuba as it stands, for the slur's scale
(docs/fable/TUBA_SLURS_FABLE.md): a note tongued from silence through the player (PLAIN), the
time from its onset to the pitch within 40 c and staying (``tuba_phrases.landing``) and to the
radiated level within 3 dB of its held level.

    .venv/Scripts/python.exe scripts/brass/fable_tuba_attack.py [--nl 0] [--workers 4]

-> reports/brass/tuba2/fable_slurs/attack[_nl].json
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
sys.path.insert(0, str(ROOT / "scripts" / "brass"))

from tutti.brass import tuba  # noqa: E402
from tutti.brass import tuba_player as tp  # noqa: E402
from tutti.brass.brass import FS_SIM  # noqa: E402
from tutti.brass.trumpet_player import LineNote  # noqa: E402

OUT = ROOT / "reports" / "brass" / "tuba2" / "fable_slurs"
NOTES = ("A#1", "F2", "A#2", "D3", "F3", "A#3", "C4", "D4")
VELS = {"p": 0.2, "mf": 0.5, "f": 0.75}
ON = 0.1
DUR = 0.9


def _job(args):
    from tuba_phrases import landing

    name, dyn, nl = args
    m = tuba.midi_of(name)
    sim = tp.play([LineNote(m, ON, DUR, False, VELS[dyn])], tp.PLAIN, 1, nl=nl)
    r = landing(np.asarray(sim["mouthpiece"]), m, ON, ON + DUR)
    rad = np.asarray(sim["radiated"])
    w = int(0.02 * FS_SIM)
    ts = np.arange(ON, ON + DUR - 0.05, 0.005)
    env = np.array([20 * np.log10(max(float(np.std(rad[int(a * FS_SIM) : int(a * FS_SIM) + w])),
                                      1e-9)) for a in ts])  # fmt: skip
    held = float(np.median(env[-40:]))
    low = np.flatnonzero(env < held - 3.0)
    lvl = round(float(ts[low[-1]] + 0.005 - ON), 3) if low.size else 0.0
    return {"note": name, "dyn": dyn, "nl": nl, "pitch_s": r["lands_s"], "cents": r["cents"],
            "level_s": lvl}  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--nl", type=float, default=0.0)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    jobs = [(n, d, a.nl) for n in NOTES for d in VELS]
    with ProcessPoolExecutor(a.workers) as ex:
        got = list(ex.map(_job, jobs, chunksize=1))
    OUT.mkdir(parents=True, exist_ok=True)
    name = "attack" + ("" if a.nl == 0 else "_nl")
    (OUT / f"{name}.json").write_text(json.dumps(got, indent=0), encoding="utf-8", newline="\n")
    print("note  dyn  pitch within 40 c after  level within 3 dB after")
    for r in got:
        print(
            f"{r['note']:4s}  {r['dyn']:2s}   {r['pitch_s']!s:>6} s ({r['cents']} c)      "
            f"{r['level_s']:.3f} s",
            flush=True,
        )


if __name__ == "__main__":
    main()
