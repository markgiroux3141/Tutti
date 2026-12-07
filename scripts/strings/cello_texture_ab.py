"""The texture by ear (docs/strings/CELLO_PLAN.md "The stopped notes' force"): the cello as it is
against the force following the stop (``cello.STOP_FORCE_POWER`` 1) and the rosin's grain
(``player.ROSIN_NOISE``, the violin's fit) at x 1 / 0.5 / 0; the Bach, the scale, the legato and
held mf notes (natural player, no vibrato) beside Iowa's same notes. All at -20 LUFS
(``common.finish``), seed 7 as cello_listen.

    OPENBLAS_NUM_THREADS=1 uv run python scripts/strings/cello_texture_ab.py [--workers 12]

-> reports/strings/cello/texture_ab/ (<take>_<cond>.wav, plate too; iowa_<note>.wav)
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
NAME = "texture_ab"
# name -> (the stop's force power, the rosin's grain factor)
CONDS = {
    "now": (0.0, 1.0),
    "stop_rosin100": (1.0, 1.0),
    "stop_rosin050": (1.0, 0.5),
    "stop_rosin000": (1.0, 0.0),
}
NOTES = {  # take -> (string, midi): Iowa's held mf notes
    "a2_sulC": (0, 45),
    "e3_sulG": (1, 52),
    "b3_sulD": (2, 59),
    "open_d": (2, 50),
}
PHRASES = ("bach_1007", "scale_c", "legato_tenor")


def configure(
    stop_power: float | None, rosin: float, place: float, map_place: float | None = None
) -> None:
    """The session 6 A / B's three choices set explicitly, whatever the defaults since: the stop's
    force power (None: no stop factor), the rosin's grain x the violin's (``player.ROSIN_NOISE``,
    0.03), the bow's distance and force x ``place`` against W18's 72 mm at mf (``BOW_PLACE`` 1)
    in the profile's map; the module's map (``_force_by_dynamic`` reads it) at ``map_place``
    (default ``place``; bowplace_ab rendered with it at 1). A worker serves several conditions, so
    the profile is reset first."""
    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import player

    if "_ab_base" not in ce.__dict__:
        ce._ab_base = (dict(ce.PROFILE), ce.DYNAMICS_POINTS, ce.BOW_PLACE)
    prof, pts, bp = ce._ab_base
    ce.PROFILE.clear()
    ce.PROFILE.update(prof)
    ce.STOP_FORCE_POWER = 0.0 if stop_power is None else stop_power
    if stop_power is None:
        ce.PROFILE["STOP_FORCE"] = None
    ce.PROFILE["ROSIN_NOISE"] = rosin * player.ROSIN_NOISE

    def scaled(p: float) -> tuple:
        k = p / bp
        return tuple((v, s, f / k, x * k) for v, s, f, x in pts)

    ce.PROFILE["DYNAMICS_POINTS"] = scaled(place)
    ce.DYNAMICS_POINTS = scaled(place if map_place is None else map_place)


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
    power, rosin = CONDS[cond]
    # rendered before the bow moved nearer the bridge (place 1: W18's 72 mm at mf)
    configure(power, rosin, 1.0)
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
