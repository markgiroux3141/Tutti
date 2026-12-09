"""The stopped notes' lean for the ear (docs/strings/CELLO_PLAN.md "The stopped notes' lean"): the
Bach, the scale and the tenor legato at seed 7 per mode (``cello_stop_force.set_mode``: a number,
that lean on every stopped note; ``law<power>``, the loss ratio per string and semitone), -20 LUFS,
dry.

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe
        scripts/strings/cello_lean_listen.py [--modes 1.0 1.3 law0.5]

-> reports/strings/cello/ring/lean/<take>_lean<mode>.wav
"""

from __future__ import annotations

import argparse
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "reports" / "strings" / "cello" / "ring" / "lean"
TAKES = ("bach_1007", "scale_c", "legato_tenor")


def job(j: tuple) -> str:
    take, mode = j
    import cello_stop_force as sf
    import fable_cello_listen as li
    import fable_cello_onsets as fo

    sf.set_mode(mode)  # every job sets it: a pool's worker keeps the last one
    tmp = OUT / f"_{take}_{mode}.npy"
    fo.one("defaults", 7, keep=tmp, take=take)
    li.OUT = OUT
    name = f"{take}_lean{mode}"
    li.write(name, np.load(tmp).astype(float))
    tmp.unlink()
    return name


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--modes", nargs="*", default=["1.0", "1.3", "law0.5"])
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(6) as ex:
        for n in ex.map(job, [(t, m) for t in TAKES for m in a.modes]):
            print(n)


if __name__ == "__main__":
    main()
