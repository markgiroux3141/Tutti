"""DM3 of docs/strings/VIOLIN_DIRECTIVITY_PLAN.md: any saved violin take heard from any side.

A take written by ``violin_meditation.play`` (the repertoire scripts, ``violin_ensemble.py take``)
keeps its bridge force in ``<take>_signals.npz``; from it the four channels W, X, Y, Z
(``directivity.take_channels``: the take's own body and unit, that unit's leans under the fitted
law), checked toward the reference direction against the take's saved sound, then:

- ``toward``: the listener in one direction, the room's frame (``--az`` counter-clockwise from
  straight ahead of the player, ``--el`` up), the player holding the violin as TU Berlin's did
  (``directivity.hold``), or ``--violin X Y Z`` in the violin's own frame;
- ``walk``: a listener moving round the player at ``--el``, from ``--start-az`` to ``--end-az``
  over the take (a full turn by default);
- ``pair``: a spaced pair of omnidirectional microphones ``--distance`` m ahead, ``--spacing`` m
  apart (the pair heard in DM2: 2 m, 1.2 m).

Each file at -20 LUFS (the level before matching in ``<take>_directions.json``) with the take's
reference direction beside it (``<take>_top``: the take's own sound, as today).

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. uv run python scripts/strings/violin_directivity_take.py \\
        toward reports/strings/section/air_violin1/takes/I_p0 --az 30
    ... walk STEM [--start-az 0 --end-az 360 --el 0]
    ... pair STEM [--distance 2 --spacing 1.2]

-> <take's folder>/directions/<take>_<what>.wav, <take>_directions.json
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "strings"))


def _stem(p: str) -> Path:
    s = Path(p)
    for suffix in ("_signals.npz", ".json", ".wav"):
        if s.name.endswith(suffix):
            s = s.with_name(s.name[: -len(suffix)])
    return s


def main() -> None:
    import violin_directivity_listen as dl

    from tutti.core import common
    from tutti.strings.violin import directivity as dv
    from tutti.strings.violin import violin as vn

    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("toward", "walk", "pair"):
        a = sub.add_parser(name)
        a.add_argument("take", help="the take's stem (or its _signals.npz / .json / .wav)")
        a.add_argument("--lean-unit", type=int, default=None, help="the leans' draw (the body's)")
        a.add_argument("--name", default=None, help="the file's tag (default from the direction)")
        if name == "toward":
            a.add_argument("--az", type=float, default=0.0)
            a.add_argument("--el", type=float, default=0.0)
            a.add_argument("--violin", type=float, nargs=3, default=None, metavar=("X", "Y", "Z"))
        elif name == "walk":
            a.add_argument("--start-az", type=float, default=0.0)
            a.add_argument("--end-az", type=float, default=360.0)
            a.add_argument("--el", type=float, default=0.0)
        else:
            a.add_argument("--distance", type=float, default=2.0)
            a.add_argument("--spacing", type=float, default=1.2)
    args = ap.parse_args()

    stem = _stem(args.take)
    tk = dv.load_take(stem)
    ch = dv.take_channels(tk, args.lean_unit)
    out = stem.parent / "directions"
    summary_path = out / f"{stem.name}_directions.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.exists() else {}
    files = summary.setdefault("files", {})
    summary.update(
        {
            "take": str(stem.relative_to(ROOT)) if stem.is_relative_to(ROOT) else str(stem),
            "body": tk.body,
            "unit": tk.unit,
            "lean_unit": tk.unit if args.lean_unit is None else args.lean_unit,
            "law": dv.law().source,
        }
    )
    ref = dv.toward(ch, dv.U0)
    ref_ms = float(np.mean(ref**2))
    to48 = vn.to_wav
    dl.finish(f"{stem.name}_top", to48(ref, common.FS), files, out)

    if args.cmd == "toward":
        if args.violin is not None:
            u = np.asarray(args.violin, dtype=float)
            u = u / np.linalg.norm(u)
            tag = args.name or "violin_{:+.2f}_{:+.2f}_{:+.2f}".format(*u)
        else:
            u = dv.room_to_violin(dv.room_direction(args.az, args.el))
            tag = args.name or f"az{args.az:+.0f}_el{args.el:+.0f}"
        p = dv.toward(ch, u)
        how = {"violin_frame": [round(float(x), 4) for x in u]}
    elif args.cmd == "walk":
        n = ch.shape[1]
        az = np.radians(args.start_az + (args.end_az - args.start_az) * np.arange(n) / n)
        el = math.radians(args.el)
        u_room = np.stack(
            [np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.full(n, math.sin(el))], axis=1
        )
        p = dv.walk(ch, dv.room_to_violin(u_room))
        tag = args.name or f"walk{args.start_az:+.0f}to{args.end_az:+.0f}_el{args.el:+.0f}"
        how = {"start_az": args.start_az, "end_az": args.end_az, "el": args.el}
    else:
        # equal paths to the two microphones: no delay between them, only the direction differs
        half = math.degrees(math.atan2(args.spacing / 2, args.distance))
        pair = [
            to48(dv.toward(ch, dv.room_to_violin(dv.room_direction(side * half))), common.FS)
            for side in (1.0, -1.0)  # the player's left (+Y) first
        ]
        tag = args.name or f"pair{args.distance:g}m_{args.spacing:g}m"
        dl.finish(f"{stem.name}_{tag}", np.stack(pair, axis=1), files, out)
        files[f"{stem.name}_{tag}"]["lr_correlation"] = float(np.corrcoef(*pair)[0, 1])
        files[f"{stem.name}_{tag}"]["how"] = {
            "distance_m": args.distance,
            "spacing_m": args.spacing,
        }
        p = None
    if p is not None:
        dl.finish(f"{stem.name}_{tag}", to48(p, common.FS), files, out)
        files[f"{stem.name}_{tag}"]["level_re_top_db"] = 10 * math.log10(
            float(np.mean(p**2)) / ref_ms
        )
        files[f"{stem.name}_{tag}"]["how"] = how
    summary_path.write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(files, indent=1))


if __name__ == "__main__":
    main()
