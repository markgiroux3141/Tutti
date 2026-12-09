"""Col legno battuto struck with the bow (docs/strings/CELLO_PLAN.md "Col legno"; ``struck_bow``,
``engine.StruckBow``): the user (2026-12-08), "the stick is obviously the bow ... if we just do what
actually happens in reality, the sound will naturally fall out of the physics". The cello bow
(~80 g, Woolhouse's taper, G12's wood, held at the frog) strikes the string normal to the top (the
vertical polarization) through a Hertz contact of wood on the string. The push reaches the body
through the bridge's bounce and each mode's own vertical drive (``cello.vertical_gains``: the top
as stiff as Paupy et al. 2025's cello, A0's breathing ``VERTICAL_A0_RATIO`` times the rest's), the
boom (the user, 2026-12-09: "it's just a boom", estimate it and tune it by ear).

The boom (A0 x 3) and the touch (``struck_bow.CONTACT_SOFTNESS`` 0.07) chosen by ear, 2026-12-09.
Takes (-20 LUFS, seed 7): ``battuto_notes`` (A2, C3, E3, A3, E4, 0.6 s apart) and
``battuto_ostinato`` (cello_col_legno_listen's)

with ``real_battuto_notes`` (the Philharmonia cellist's same five).

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe
        scripts/strings/cello_battuto_bow.py

-> reports/strings/cello/articulations/col_legno/bow/
"""

from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "reports" / "strings" / "cello" / "articulations" / "col_legno" / "bow"


def _take(take: str) -> tuple[str, np.ndarray]:
    import cello_col_legno_listen as cl

    from tutti.strings.violin import cello as ce
    from tutti.woodwind.air import Event

    if take == "battuto_ostinato":
        step = 60 / 132 / 2
        ev = []
        for k, m in enumerate(cl.OSTINATO):
            ev += [Event(0.2 + k * step, m, True, 0.5), Event(0.2 + (k + 0.9) * step, m, False)]
        dur = 0.2 + len(cl.OSTINATO) * step + 1.0
    else:
        ev = []
        for k, m in enumerate(cl.NOTES):
            ev += [
                Event(0.2 + k * cl.GAP_S, m, True, 0.5),
                Event(0.2 + (k + 0.95) * cl.GAP_S, m, False),
            ]
        dur = 0.2 + len(cl.NOTES) * cl.GAP_S + 0.6
    ctl = ce.perform(ev, dur, seed=7, battuto=[(0.0, dur + 1.0)])
    return take, ce.to_wav(np.asarray(ce.simulate(ctl)["radiated"], float), 48000)


def main() -> None:
    import cello_col_legno_listen as cl
    import fable_cello_listen as li

    OUT.mkdir(parents=True, exist_ok=True)
    li.OUT = OUT
    jobs = ["battuto_notes", "battuto_ostinato"]
    with ProcessPoolExecutor(6) as ex:
        for name, x in ex.map(_take, jobs):
            li.write(name, x)
            print(name)
    li.write("real_battuto_notes", cl.real_notes())


if __name__ == "__main__":
    main()
