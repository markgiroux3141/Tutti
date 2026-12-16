"""The winds as data (docs/woodwind/WINDS_RUST_PLAN.md WR1): each instrument frozen as the Rust loop
plays it, for the Rust-only take (``crates/tutti-woodwind``'s ``spec``, the composer's session).

A take changes nothing but its controls (the breath, the tongue, the holes' open areas), so the
instrument is built once, here, from the module as it plays today, and written to
``config/woodwind/<instrument>/instrument.json``:

- ``model``: the time loop's model (``reeds.rs``'s ``SingleReed``), as ``reed_rust.
  simulate_single`` builds it for the take (``reed_rust.single_model``);
- ``radiation``: the radiating points (``tutti.woodwind.directions.sources``), for the sound abeam;
- ``rooms``: the wind as two room sources (docs/rooms/SECOND_ORDER_PLAN.md SO2b): the holes about
  their mean place (``directions.holes_source``) and the bell at its mouth through its own BEM
  pattern as filters (``directions.bell_source``; the BEM cached in cache/brass/bell/, minutes
  once);
- ``geometry``: what the model was built from, for reading (the tuned deficit, the bore's length,
  the holes' places).

    uv run python -m tutti.woodwind.spec --freeze clarinet
    uv run python -m tutti.woodwind.spec --check clarinet

``simulate`` plays a frozen instrument through the binding (``tutti_engines.winds_run``); its
first output is ``clarinet.simulate``'s "radiated" to the bit (tests/woodwind/test_winds_rust.py).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from tutti.core.common import REPO

CONFIG = REPO / "config" / "woodwind"
INSTRUMENTS = ("clarinet",)


def path(name: str) -> Path:
    return CONFIG / name / "instrument.json"


def build(name: str) -> dict:
    """The instrument as the Python route plays it now."""
    if name != "clarinet":
        raise ValueError(f"{name!r}: frozen so far: {', '.join(INSTRUMENTS)}")
    from tutti.woodwind import air, directions, reed_rust
    from tutti.woodwind import clarinet as cl

    geo = cl.tune(verbose=False)
    bore = geo.bore()
    with cl.air_reed():
        model = reed_rust.single_model(bore)
        src = directions.sources(bore, air)
        rooms = {
            "holes": directions.holes_source(bore, air),
            "bell": directions.bell_source(bore, air),
        }
        fs = float(air.FS_SIM)
    return {
        "name": "clarinet",
        "family": "woodwind",
        "fs": fs,
        "model": model,
        "radiation": src,
        "rooms": rooms,
        "geometry": {
            "mp_short_m": geo.mp_short_m,
            "length_m": bore.length_m,
            "hole_x_m": list(bore.hole_x_m),
            "hole_b_m": list(bore.hole_b_m),
        },
        "sources": {
            "model": "tutti.woodwind.reed_rust.single_model(clarinet.tune().bore()) inside "
            "clarinet.air_reed() (the bore: Moers & Kergomard 2011 with the designed vents, "
            "clarinet.py; the reed: clarinet.REED, EMBOUCHURE, REED_ROLL)",
            "radiation": "tutti.woodwind.directions.sources(bore, air)",
            "rooms": "tutti.woodwind.directions.holes_source(bore, air) and bell_source(bore, "
            "air): the bell's pattern by tutti.brass.bell's BEM on the bore's last 0.30 m, cut "
            "at r 9 mm, a 4 mm wall (the wall and the cut provisional: model knowledge), "
            "projected on orders 0-2 about the mouth",
            "geometry": "tutti.woodwind.clarinet.tune (the mouthpiece's deficit, fitted)",
        },
    }


def _text(spec: dict) -> str:
    return json.dumps(spec, indent=1) + "\n"


def freeze(name: str) -> Path:
    p = path(name)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(_text(build(name)), encoding="utf-8", newline="\n")
    return p


def frozen_text(name: str) -> str:
    return path(name).read_text(encoding="utf-8")


def stale(name: str) -> bool:
    """The frozen file differs from a fresh build."""
    p = path(name)
    return not p.exists() or p.read_text(encoding="utf-8") != _text(build(name))


def simulate(name: str, ctl, directions: bool = False) -> dict[str, np.ndarray]:
    """The frozen instrument's take on ``ctl`` (``air.Controls``) in Rust: "radiated" (Pa 1 m
    abeam, ``clarinet.simulate``'s), "mouthpiece", "reed", and with ``directions`` "channels"
    (2, 9, n): the room sources ``directions.ROOM_SOURCES`` (the holes', the bell's), each W, X,
    Y, Z, V, T, R, S, U about its own centre (``directions.room_channels``; the centres
    ``places``)."""
    import tutti_engines

    n = ctl.mouth_pa.size

    def col(x) -> np.ndarray:
        return np.ascontiguousarray(np.broadcast_to(np.asarray(x, dtype=float), (n,)))

    area = np.ascontiguousarray(np.asarray(ctl.hole_area_m2, dtype=float)).ravel()
    lip = getattr(ctl, "lip_pa", None)
    rad, ch, mp, reed = tutti_engines.winds_run(
        frozen_text(name),
        col(ctl.mouth_pa),
        col(ctl.tongue),
        area,
        directions,
        None if lip is None else col(lip),
    )
    out = {"radiated": rad, "mouthpiece": mp, "reed": reed}
    if directions:
        out["channels"] = ch.reshape(2, 9, n)
    return out


def places(name: str) -> dict[str, float]:
    """Each room source's centre along the bore from its middle, m (x toward the bell), in
    ``directions.ROOM_SOURCES``' order."""
    from tutti.woodwind.directions import ROOM_SOURCES

    rooms = json.loads(frozen_text(name))["rooms"]
    return {k: float(rooms[k]["centre_m"]) for k in ROOM_SOURCES}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--freeze", nargs="*", metavar="INSTRUMENT")
    ap.add_argument("--check", nargs="*", metavar="INSTRUMENT")
    a = ap.parse_args()
    for name in INSTRUMENTS if a.freeze == [] else a.freeze or []:
        print(f"{name}: {freeze(name)}")
    for name in INSTRUMENTS if a.check == [] else a.check or []:
        print(f"{name}: {'stale' if stale(name) else 'fresh'}")


if __name__ == "__main__":
    main()
