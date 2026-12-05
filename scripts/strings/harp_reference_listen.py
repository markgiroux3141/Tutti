"""The reference analysis's listening set (reports/strings/harp/reference/listen/, -28 LUFS, each
excerpt matched): what the analysis found audible, the loud note's early decay. Per string
(10, 17, 25: upper, upper-middle, middle), in order:

1. the model at f (anechoic, 2.1 m, the cached render of scripts/strings/harp_reference_render.py);
2. TU Berlin's anechoic Horngacher at ff, microphone 2 (on the board's normal, 2.1 m);
3. the model at p;
4. RWC's Horngacher at P (a room).

Single notes, 2.5 s each. Listen for how fast the f notes fall in their first half second
(the real one drops ~2-3x faster), and for the p notes agreeing.

    python scripts/strings/harp_reference_listen.py     (~20 s)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

from tutti.core.common import REPO

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_attacks as ha  # noqa: E402
import harp_depth_listen as hd  # noqa: E402
import harp_radiation_listen as h4  # noqa: E402
import harp_reference_atlas as at  # noqa: E402
import harp_reference_render as rr  # noqa: E402
import harp_string_listen as h1  # noqa: E402

OUT = REPO / "reports" / "strings" / "harp" / "reference" / "listen"
h1.OUT = OUT
SECONDS = 2.5
STRINGS = ("10", "17", "25")


def tub(label: str, dyn: str) -> np.ndarray | None:
    s = next(x for x in at.STRINGS if x["label"] == label)
    name = at.NAMES[s["midi"] % 12] + str(s["midi"] // 12 - 1)
    p = (
        at.TUB
        / f"Double_action_harp_modern_et_{dyn}"
        / f"Double_action_harp_modern_et_{dyn}_{name}.wav"
    )
    if not p.is_file():
        return None
    x, fs = sf.read(p, always_2d=True)
    return ha.resample(x[:, at.TUB_FRONT_CH], fs)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    files = []
    for lab in STRINGS:
        s = next(x for x in at.STRINGS if x["label"] == lab)
        parts, order = [], []
        for what, y in (
            ("model f (anechoic, 2.1 m)", np.load(rr.path(lab, "f")).astype(float)),
            ("TU Berlin ff (anechoic, mic 2, 2.1 m)", tub(lab, "ff")),
            ("model p (anechoic, 2.1 m)", np.load(rr.path(lab, "p")).astype(float)),
            ("RWC P (a room)", ha.rwc(lab, "P")),
        ):
            if y is None:
                continue
            parts.append(h1.matched(h4.cut(y, SECONDS)))
            order.append(what)
        x = np.concatenate([p for y in parts for p in (y, hd.gap())])
        files.append(
            h1.write(
                f"string{lab}_{s['name']}_loud_early_decay",
                x,
                {"string": lab, "note": s["name"], "order": order},
            )
        )
    (OUT / "manifest.json").write_text(
        json.dumps({"lufs": h1.LUFS, "files": files}, indent=1, default=str),
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(files, indent=1, default=str))


if __name__ == "__main__":
    main()
