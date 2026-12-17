"""The harp in the scoring stage (docs/strings/HARP_RUST_PLAN.md HR5): K. 299's entry, the
harp alone, recorded at the mid pair in the detailed room (`ensemble.PAIR_*`, `ensemble.FIELD`,
the user's defaults from the Serenade), at -20 LUFS.

The score is data/scores/mozart/k299/entry.ly (scripts/scores/mozart_k299_entry.py: Mozart's
K. 299, I, bars 58-64, both hands as one part), played by the Rust session (`tutti render`:
the harpist's plan, the harp's take, its nine channels, ringing out) at each drift degree asked
(`--drift`, the session's `drift_degree` knob; the player's own is 1, `player.json`):

- `k299_entry_drift<D>_mid_detailed.wav`: the recording;
- `k299_entry_drift<D>_dry.wav`: the take as the session writes it (-20 LUFS, the listening
  microphone's: 2.2 m in front of the board, 1.4 m up).

The harp is one room source (its nine channels about the box's middle, the player's frame:
`directivity_kinds.HarpKind`) at a player's level (config/rooms/source_levels.json,
scripts/rooms/harp_levels.py).

    uv run python scripts/rooms/k299_entry.py --drift 0.5 1      # takes (kept), recordings
    uv run python scripts/rooms/k299_entry.py --fresh            # play the takes again

-> reports/rooms/k299_entry/.

The seat: the quartet's middle (scripts/rooms/quartet.py, the Serenade's), the harpist facing
the pair (design: a soloist's place in front of the orchestra, alone here); the box's middle
0.70 m up (`tutti.strings.harp.radiation`'s placement: the box's middle above the floor).
"""

from __future__ import annotations

import argparse
import json
import shutil
import time

import numpy as np

from tutti.core.common import REPO
from tutti.rooms import ensemble as en
from tutti.rooms import scene as sc

SCORE = REPO / "data" / "scores" / "mozart" / "k299" / "entry.ly"
OUT = REPO / "reports" / "rooms" / "k299_entry"
ROOM = "scoring_stage"
ISM_S = 0.15  # as the quartet's and the Serenade's
SEED = 1

MIDDLE_M = np.array([9.0, 8.05])  # the quartet's middle (scripts/rooms/quartet.py)
BOX_HEIGHT_M = 0.70  # tutti.strings.harp.radiation: the box's middle 0.695 m up
SEATS = {"hp": en.Seat((float(MIDDLE_M[0]), float(MIDDLE_M[1]), BOX_HEIGHT_M), 0.0)}


def mics() -> list[sc.Mic]:
    """The mid pair (the recording's: `ensemble.PAIR_*` from the players' middle)."""
    mid = [MIDDLE_M[0] + en.PAIR_FROM_M, MIDDLE_M[1], en.PAIR_UP_M]
    return en.pair("mid", mid, 180.0, en.PAIR_APART_M, 0.0, "omni")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--drift", type=float, nargs="+", default=[1.0])
    ap.add_argument("--fresh", action="store_true", help="play the takes again")
    args = ap.parse_args()
    t0 = time.time()

    def log(line: str) -> None:
        print(f"[{time.time() - t0:6.0f} s] {line}", flush=True)

    OUT.mkdir(parents=True, exist_ok=True)
    summary: dict = {"seat": {"place_m": list(SEATS["hp"].place_m)}, "takes": {}}
    for d in args.drift:
        name = f"k299_entry_drift{d:g}"
        folder = OUT / "takes" / name
        parts = {"hp": ("harp", SEED)}
        placed = en.takes(SCORE, parts, folder, args.fresh, log, knobs={"drift_degree": d})
        shutil.copyfile(folder / "hp.wav", OUT / f"{name}_dry.wav")
        s = sc.Scene(
            name,
            {"preset": ROOM},
            en.sources(placed, parts, SEATS),
            mics(),
            ism_s=ISM_S,
            field=en.FIELD,
        )
        summary["takes"][name] = sc.render(
            s, OUT, mixes={f"{name}_mid_detailed": ["mid_L", "mid_R"]}, summary_file=False, log=log
        )
        (OUT / "render.json").write_text(
            json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
    log("done")


if __name__ == "__main__":
    main()
