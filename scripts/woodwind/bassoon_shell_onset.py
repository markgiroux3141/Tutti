"""The deep reed's onset (docs/woodwind/BASSOON_DEEP_REED_PLAN.md; reports/woodwind/bassoon/
deep_reed/README.md "The onset"): does the seam reed have a quiet, non-beating regime above its
threshold (a direct Hopf bifurcation, the amplitude growing from zero with the breath), or does it
jump to a beating one (inverse)? The hand of God says the real pp is a non-beating reed; today's
reed's onset is inverse.

Each breath a separate run from rest (``bassoon_shell_play.one``), the note's pp lip force (b3
'paired'), the variant's embouchure; the reed pressure's rms at 35 mm, the opening's minimum, the
radiated brightness, against the breath.

    uv run python scripts/woodwind/bassoon_shell_onset.py --notes E2 G2 --jobs 12   # ~1 min a run

Writes reports/woodwind/bassoon/deep_reed/onset.json."""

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

OUT = ROOT / "reports/woodwind/bassoon/deep_reed"
# the converged seam (README "The contact on the tube"), the rig's lip or the player's
SEAM = {"k_lip": 1e9, "seam_m": 0.45e-3, "seam_slope": 0.09, "seam_power": 1.0, "band": True,
        "e_long_gpa": 1.671, "thick_scale": 1.1392, "k_contact": 1e6, "qs_hz": 2e4}  # fmt: skip
PLAYER = {"two_lips": True, "body": "human auto"}


def one(args: tuple) -> dict:
    note, pm_pa, player, lip_dyn, leak = args[:5]
    body = args[5] if len(args) > 5 else PLAYER["body"]
    body_mkc = args[6] if len(args) > 6 else None
    import bassoon_b3 as b3
    import bassoon_shell_play as sp

    b3.breath_pa = lambda _m, _d, _p=pm_pa: _p  # this worker's runs only
    var = dict(SEAM, tag="onset", **(dict(PLAYER, body=body) if player else {}))
    if player and body_mkc:
        var["body_mkc"] = tuple(body_mkc)
    if len(args) > 7 and args[7]:
        var["x_lip_mm"] = float(args[7])
    if len(args) > 8 and args[8]:
        var["lag_us"] = float(args[8])
    if leak:
        var["leak"] = (leak[0] * 1e-6, leak[1] * 1e-6)
    row = sp.one((note, lip_dyn, bool(player), tuple(var.items())))
    keep = (
        "note", "sounds", "whole", "regimes", "cents", "closed", "open_min", "open_mean",
        "prms_over_pm", "level_db", "pr_rms_probe_pa", "above_1k_db", "above_2k_db",
    )  # fmt: skip
    return {"pm_pa": pm_pa, "player": bool(player), "lip_dyn": lip_dyn,
            "lip_n": row.get("lip_n"), **{k: row.get(k) for k in keep}}  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--notes", nargs="+", default=["A#1", "E2", "G2", "C3"])
    ap.add_argument("--pm-kpa", type=float, nargs="+",
                    default=[0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.1, 2.5, 3.0])  # fmt: skip
    ap.add_argument("--player", action="store_true")
    ap.add_argument("--lip", default="pp", choices=["pp", "mf", "ff"],
                    help="this dynamic's lip force (b3 'paired': pp the tightest)")  # fmt: skip
    ap.add_argument("--tag", default="", help="the key in onset.json (default rig / player)")
    ap.add_argument("--leak", type=float, nargs=2, metavar=("A_MM2", "C_MM2"),
                    help="the lateral gaps' flow area (V2 fit: 0.453 0.128)")  # fmt: skip
    ap.add_argument("--body", default=PLAYER["body"],
                    help="the player's lips' body (Gazengel's, or 'human auto': pp's the stiff "
                    "one); reports/woodwind/bassoon/hb/: 'human small' at pp")  # fmt: skip
    ap.add_argument("--body-mkc", type=float, nargs=3, metavar=("M_G", "C_NS_M", "COMP_UM_N"),
                    help="the lips' body by numbers, in place of --body")  # fmt: skip
    ap.add_argument("--x-lip-mm", type=float, default=None,
                    help="the lips' place from the tip (default the rig's 10.75 mm)")  # fmt: skip
    ap.add_argument("--lag-us", type=float, default=None,
                    help="a magic lag on the reed's pressure (shell_play.Lagged)")  # fmt: skip
    ap.add_argument("--jobs", type=int, default=12)
    a = ap.parse_args()
    leak = tuple(a.leak) if a.leak else None
    tasks = [(n, p * 1e3, a.player, a.lip, leak, a.body, a.body_mkc, a.x_lip_mm, a.lag_us)
             for n in a.notes for p in a.pm_kpa]  # fmt: skip
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=a.jobs) as ex:
        rows = list(ex.map(one, tasks))
    print(f"[{time.perf_counter() - t0:.0f} s]")
    print("note pm kPa | regime | pr_rms kPa (/pm) | open min / mean | shut | level | >1k dB")
    for r in rows:
        reg = "note" if r["whole"] else ("silent" if not r["sounds"] else
                                         "/".join(dict.fromkeys(r["regimes"] or [])))  # fmt: skip
        print(
            f"{r['note']:4s} {r['pm_pa'] / 1e3:4.1f} | {reg[:12]:12s} | "
            f"{r['pr_rms_probe_pa'] / 1e3:5.2f} ({r['prms_over_pm']:4.2f}) | "
            f"{r['open_min']:5.2f} {r['open_mean']:5.2f} | {r['closed']:.2f} | "
            f"{r['level_db']:6.1f} | {r['above_1k_db'] if r['above_1k_db'] is not None else ''}"
        )
    path = OUT / "onset.json"
    d = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    d[a.tag or ("player" if a.player else "rig")] = rows
    path.write_text(json.dumps(d, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
