"""The rosin's grain by ear (docs/strings/CELLO_PLAN.md "The attacks": the 0.5-2 kHz floor between
the harmonics is mostly ``player.ROSIN_NOISE``, the violin's fit, 0.03): the Bach, the open
strings and four held mf notes (Iowa's listening notes: the open C / D / A and E3 on the G, the
natural player, no vibrato) at the grain's rms x 0 / 0.25 / 0.5 / 1, beside Iowa's own four notes.
All at -20 LUFS (``common.finish``), seed 7 as cello_listen.

    OPENBLAS_NUM_THREADS=1 uv run python scripts/strings/cello_rosin_ab.py [--workers 12]

-> reports/strings/cello/rosin_ab/ (<take>_rosin<pct>.wav, plate too; iowa_<note>.wav)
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
NAME = "rosin_ab"
SCALES = (0.0, 0.25, 0.5, 1.0)
NOTES = {  # take -> (string, midi), as cello_listen.IOWA
    "open_c": (0, 36),
    "open_d": (2, 50),
    "open_a": (3, 57),
    "e3_sulG": (1, 52),
}


def render(job: tuple[str, float]) -> str:
    import cello_listen as cl
    import cello_texture_ab as ab

    from tutti.core import common
    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import cello_reference as cr

    take, scale = job
    if take.startswith("iowa_"):
        from scipy import signal

        x = cr.held_notes("mf")[NOTES[take[5:]]]
        common.finish(NAME, take, signal.resample_poly(x, common.FS, 44100), root=OUT)
        return take
    ab.configure(0.0, scale, 1.0)  # rendered before the stop's force and the nearer bow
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
    name = f"{take}_rosin{round(100 * scale):03d}"
    common.finish(NAME, name, np.asarray(x), root=OUT)
    return name


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=12)
    a = ap.parse_args()
    jobs = [(t, k) for t in ("bach_1007", "open_strings", *NOTES) for k in SCALES]
    jobs += [(f"iowa_{t}", 1.0) for t in NOTES]
    with ProcessPoolExecutor(a.workers) as ex:
        for name in ex.map(render, jobs):
            print(name)


if __name__ == "__main__":
    main()
