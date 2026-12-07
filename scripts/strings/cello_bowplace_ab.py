"""The bow's place by ear (docs/strings/CELLO_PLAN.md "The bow's place"): the cello's distance from
the bridge (``cello.BOW_X_M``, W18's 72 mm at mf) x 1.25 / 1 / 0.8 / 0.6, the force x 1 / factor
with it (Schelleng's maximum ~ v / beta: each note kept at its share of the window, as a cellist
nearer the bridge "tends to use more force", W18 9.3); and "follow": the bow at a share of the
speaking length (beta held, the violinists' map), the force as the map's (no stop factor). The
Bach, the scale, the legato and held mf notes (natural player, no vibrato) beside Iowa's same
notes. All at -20 LUFS (``common.finish``), seed 7 as cello_listen.

    OPENBLAS_NUM_THREADS=1 uv run python scripts/strings/cello_bowplace_ab.py [--workers 12]

-> reports/strings/cello/bowplace_ab/ (<take>_<cond>.wav, plate too; iowa_<note>.wav)
"""

from __future__ import annotations

import argparse
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "reports" / "strings" / "cello"
NAME = "bowplace_ab"
# name -> the distance's factor (None: the bow follows the stop)
CONDS = {"x090mm": 1.25, "x072mm": 1.0, "x058mm": 0.8, "x043mm": 0.6, "follow": None}
NOTES = {  # take -> (string, midi): Iowa's held mf notes
    "a2_sulC": (0, 45),
    "e3_sulG": (1, 52),
    "b3_sulD": (2, 59),
    "open_d": (2, 50),
}
PHRASES = ("bach_1007", "scale_c", "legato_tenor")


def setup(cond: str) -> None:
    """``cond``'s bow on the A / B's base (the stop's force, the rosin x 0.25)."""
    import cello_texture_ab as ab

    from tutti.strings.violin import cello as ce

    d = CONDS[cond]
    if d is None:
        ab.configure(None, 0.25, 1.0, map_place=1.0)
        ce.PROFILE["_bow_length"] = lambda speaking, force: ce._VIOLIN_BOW_LENGTH(
            np.asarray(speaking) / ce.LENGTH_M, force
        )
    else:
        ab.configure(1.0, 0.25, d, map_place=1.0)


def render(job: tuple[str, str]) -> str:
    import cello_listen as cl

    from tutti.core import common
    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import cello_reference as cr

    take, cond = job
    if take.startswith("iowa_"):
        from scipy import signal

        x = cr.held_notes("mf")[NOTES[take[5:]]]
        common.finish(NAME, take, signal.resample_poly(x, common.FS, 44100), root=OUT)
        return take
    setup(cond)
    if take in NOTES:
        from tutti.woodwind.air import Event

        s, m = NOTES[take]
        ev, seconds, kw = [Event(0.05, m, True, 0.5), Event(2.6, m, False)], 3.0, {"only_string": s}
        vib = False
    else:
        ev, seconds, kw = cl.takes()[take]
        kw = dict(kw)
        vib = kw.pop("vibrato", True)
    ctl, _ = ce.perform_plan(ev, seconds, seed=7, natural=True, vibrato=vib, **kw)
    x = ce.to_wav(ce.simulate(ctl)["radiated"], common.FS)
    name = f"{take}_{cond}"
    common.finish(NAME, name, np.asarray(x), root=OUT)
    return name


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=12)
    a = ap.parse_args()
    jobs = [(t, c) for t in (*PHRASES, *NOTES) for c in CONDS]
    jobs += [(f"iowa_{t}", "") for t in NOTES]
    with ProcessPoolExecutor(a.workers) as ex:
        for name in ex.map(render, jobs):
            print(name)


if __name__ == "__main__":
    main()
