"""The lopsided reed (the user, 2026-12-10, after the oboe's stroboscopic frames, X-204: "let's do
the asymmetric reed"). Does a blade thicker on one side make the slit shut across the width over
time (a zipper), rounding the area's edge without the loop lag that the area low-pass had (B-183)?

The shell's thickness is Ewell & Williams 2002's (five columns across, 1 and 5 the edges). Their
reeds are lopsided: within 12 mm of the tip a blade's (col 1 - col 5) / mean is -0.40..+0.11, (col
2 - col 4) / mean -0.18..+0.01. ``ewell_fields`` averages the blades column by column (the columns
read on the same side for both blades; Fig. 1 draws only the upper blade, the convention is not
printed), so today's blade carries the eight reeds' mean lopsidedness, -0.13 / -0.08. A mirrored
reading (each blade drawn from its own outside) would make the reeds twisted, the two blades thick
on opposite sides: the symmetric pair can't hold that (unequal blades couple the slit to the
assembly's bending), not run here.

Variants (the slit's pair stays symmetric: both blades lopsided the same way):
    s0      today's thickness made symmetric (the field's left-right odd part x 0)
    s1      today's (x 1)
    s2.5    its odd part x 2.5 (about the most lopsided single reeds)
    r46     Ewell's reed #46 alone, as measured (-0.31 / -0.09)
    r46s0   reed #46 made symmetric (its control)
E along and the thickness scale stay the onset rig's (so.SEAM): a variant's static law moves with
its field (the comparisons are within a pair: s0 / s1 / s2.5, r46s0 / r46).

Per run (bassoon_soft_seal.one's bare reed, bassoon_mesh's tip log): whole notes, level, the
radiated top re TinySOL, the flow's bands, the area's 90-10 % closing time, and per tip vertex its
touching share and first touch re the centre's closing (the zipper: left vs right).

    uv run python scripts/woodwind/bassoon_asym.py run --jobs 14
    uv run python scripts/woodwind/bassoon_asym.py show

Writes reports/woodwind/bassoon/asym/asym.json.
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

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

OUT = ROOT / "reports/woodwind/bassoon/asym"
NOTES = ("C2", "E2", "G2", "C3", "D3")
DYNS = ("pp", "ff")
# name -> (Ewell's reeds or None for all eight, the odd part's scale)
VARIANTS: dict[str, tuple[tuple[int, ...] | None, float]] = {
    "s0": (None, 0.0),
    "s1": (None, 1.0),
    "s2.5": (None, 2.5),
    "r46": ((46,), 1.0),
    "r46s0": ((46,), 0.0),
}


def patch_fields(scale: float) -> None:
    """reed_shell.ewell_fields with the thickness' left-right odd part scaled (this worker only)."""
    from tutti.woodwind.depth import reed_shell

    orig = reed_shell.ewell_fields
    if getattr(orig, "_asym", None) is not None:
        orig = orig._orig

    def fields(reeds=None):
        out = dict(orig(reeds))
        t = np.asarray(out["thick_m"], float)
        even = 0.5 * (t + t[:, ::-1])
        out["thick_m"] = even + scale * (t - even)
        return out

    fields._asym, fields._orig = scale, orig
    reed_shell.ewell_fields = fields


def lopsided(reeds, scale) -> dict:
    """The field's (col 1 - col 5) and (col 2 - col 4) over their mean within 12 mm of the tip."""
    from tutti.woodwind.depth import reed_shell

    patch_fields(scale)
    e = reed_shell.ewell_fields(reeds)
    t, x = np.asarray(e["thick_m"]), np.asarray(e["x_m"])
    s = x <= 12e-3
    a = (t[s, 0] - t[s, 4]) / (0.5 * (t[s, 0] + t[s, 4]))
    b = (t[s, 1] - t[s, 3]) / (0.5 * (t[s, 1] + t[s, 3]))
    return {"edge": float(np.median(a)), "inner": float(np.median(b))}


def one(args: tuple) -> dict:
    note, dyn, name = args
    import bassoon_mesh as bm
    import bassoon_shell_onset as so
    import bassoon_shell_play as sp
    import bassoon_soft_seal as ss

    from tutti.woodwind.air import FS_SIM

    reeds, scale = VARIANTS[name]
    patch_fields(scale)
    seam = dict(so.SEAM, asym=name)  # the name enters build()'s cache key
    if reeds is not None:
        seam["reeds"] = list(reeds)
    so.SEAM = seam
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
    row["lopsided"] = lopsided(reeds, scale)
    w = got.get("w")
    if w is not None and w.gaps:
        row["profile"] = bm.profile(w, FS_SIM)
    return row


def show(rows: list[dict]) -> None:
    import bassoon_mesh as bm
    import bassoon_soft_seal as ss

    ss.show(rows)
    print("\nthe tip's closing: lopsided edge / inner | area 90-10 % ms | first touch re the "
          "centre's closing (ms) at y mm (left -> right); touching share")  # fmt: skip
    for r in rows:
        p = r.get("profile")
        if not p:
            continue
        lo = r["lopsided"]
        cl = p["close_90_10_ms"]
        vs = p["vertices"][:: max(len(p["vertices"]) // 8, 1)]
        lags = " ".join(f"{v['y_mm']:+.1f}:{bm._ms(v['lag_ms'])}" for v in vs)
        touch = " ".join(f"{v['touch']:.2f}" for v in vs)
        print(f"{r['note']:4} {r['dyn']} {r['variant']:6} | {lo['edge']:+.2f} {lo['inner']:+.2f} | "
              f"{'-' if cl is None else f'{cl:.3f}'} | {lags} | {touch}")  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["run", "show"])
    ap.add_argument("--notes", nargs="+", default=list(NOTES))
    ap.add_argument("--dyns", nargs="+", default=list(DYNS))
    ap.add_argument("--variants", nargs="+", default=list(VARIANTS))
    ap.add_argument("--jobs", type=int, default=14)
    a = ap.parse_args()
    path = OUT / "asym.json"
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
