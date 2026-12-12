"""The twisted pair (the user, 2026-12-10: "we can try the twisted pair for completeness"; OPEN
A11). After the lopsided blade (B-185, both blades lopsided the same way): the other reading of
Ewell & Williams 2002's columns, each blade drawn from its own outside, makes the two blades thick
on opposite sides. Unequal blades couple the slit (the sym part) to the assembly's bending (the
anti part) through half their stiffness and mass difference (``reed_shell.unequal_pair``), so the
slit's closing can lean across the width as the reed swings. Does it round the area's edge
without the loop lag of the area low-pass (B-183)?

Variants (the upper blade today's field with its left-right odd part scaled, as
bassoon_asym.patch_fields; the lower blade the same field mirrored):
    t1      the odd part x 1 (the eight reeds' mean, -0.13 edge / -0.08 inner)
    t2.5    x 2.5 (about the most lopsided single reeds)
The controls are bassoon_asym's rows (s0 symmetric, s1 / s2.5 lopsided the same way), shown
alongside. E along and the thickness scale stay the onset rig's (so.SEAM), as there.

    uv run python scripts/woodwind/bassoon_twist.py run --jobs 10
    uv run python scripts/woodwind/bassoon_twist.py show

Writes reports/woodwind/bassoon/twist/twist.json.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

OUT = ROOT / "reports/woodwind/bassoon/twist"
ASYM = ROOT / "reports/woodwind/bassoon/asym/asym.json"
NOTES = ("C2", "E2", "G2", "C3", "D3")
DYNS = ("pp", "ff")
VARIANTS = {"t1": 1.0, "t2.5": 2.5}  # name -> the odd part's scale


def patch_pair() -> None:
    """bassoon_reed_shell.rig_pair (this worker only) as the twisted pair: the lower blade the
    upper one mirrored, the anti part's seams slipping as the rig's."""
    import dataclasses

    import bassoon_reed_shell as brs

    from tutti.woodwind.depth import reed_shell

    def rig_pair(bl, grid):
        return reed_shell.unequal_pair(
            dataclasses.replace(bl, mirror=True), bl, *grid, rails_tie=False
        )

    brs.rig_pair = rig_pair


def one(args: tuple) -> dict:
    note, dyn, name = args
    import bassoon_asym as ba
    import bassoon_mesh as bm
    import bassoon_shell_onset as so
    import bassoon_shell_play as sp
    import bassoon_soft_seal as ss

    from tutti.woodwind.air import FS_SIM

    scale = VARIANTS[name]
    ba.patch_fields(scale)
    patch_pair()
    so.SEAM = dict(so.SEAM, twist=name)  # the name enters build()'s cache key
    got = {}
    orig = sp.build

    def build(*a, **k):
        w = bm.Log(orig(*a, **k))
        got["w"] = w
        return w

    sp.build = build
    try:
        row = ss.one((note, dyn, "bare"))
    finally:
        sp.build = orig
    row["variant"] = name
    row["lopsided"] = ba.lopsided(None, scale)
    w = got.get("w")
    if w is not None and w.gaps:
        row["profile"] = bm.profile(w, FS_SIM)
    return row


def show(rows: list[dict]) -> None:
    import bassoon_asym as ba

    ctrl = json.loads(ASYM.read_text(encoding="utf-8"))["rows"] if ASYM.exists() else []
    keep = [r for r in ctrl if r["variant"] in ("s0", "s1", "s2.5")]
    order = {"s0": 0, "s1": 1, "t1": 2, "s2.5": 3, "t2.5": 4}
    both = sorted(keep + rows, key=lambda r: (r["note"], r["dyn"], order.get(r["variant"], 9)))
    ba.show(both)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["run", "show"])
    ap.add_argument("--notes", nargs="+", default=list(NOTES))
    ap.add_argument("--dyns", nargs="+", default=list(DYNS))
    ap.add_argument("--variants", nargs="+", default=list(VARIANTS))
    ap.add_argument("--jobs", type=int, default=10)
    a = ap.parse_args()
    path = OUT / "twist.json"
    old = json.loads(path.read_text(encoding="utf-8"))["rows"] if path.exists() else []
    if a.cmd == "show":
        show(old)
        return
    tasks = [(n, d, v) for v in a.variants for n in a.notes for d in a.dyns]
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=a.jobs) as ex:
        rows = list(ex.map(one, tasks))
    print(f"[{time.perf_counter() - t0:.0f} s]")
    done = {(r["note"], r["dyn"], r["variant"]) for r in rows}
    old = [r for r in old if (r["note"], r["dyn"], r["variant"]) not in done]
    OUT.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"rows": old + rows}, indent=1, default=float), encoding="utf-8",
                    newline="\n")  # fmt: skip
    show(old + rows)


if __name__ == "__main__":
    main()
