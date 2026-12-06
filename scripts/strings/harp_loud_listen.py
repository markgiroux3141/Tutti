"""The loud window's listening set (reports/strings/harp/loud/listen/, -28 LUFS, each excerpt
matched). Per string (10, 17, 25: upper, upper-middle, middle), in order:

1. the model at f as it was (linear);
2. the model at f with the loud window (the air's quadratic drag, tension modulation; C_D 1.5);
3. TU Berlin's anechoic Horngacher at ff (microphone 2, 2.1 m);
4. RWC's Horngacher at F (a room);
5. the model at p, linear;
6. the model at p with the loud window;
7. RWC at P.

Single notes, 2.5 s each. Listen for: the f note's first half second (2 should fall like 3-4,
where 1 hangs on), its start a little sharp settling down (2), and the p notes staying alike
(5 against 6).

    python scripts/strings/harp_loud_listen.py [--tag cd1.5]     (~20 s; the renders come from
    scripts/strings/harp_loud_probe.py)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

from tutti.core.common import REPO

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_attacks as ha  # noqa: E402
import harp_depth_listen as hd  # noqa: E402
import harp_loud_probe as lp  # noqa: E402
import harp_radiation_listen as h4  # noqa: E402
import harp_reference_listen as rl  # noqa: E402
import harp_reference_render as rr  # noqa: E402
import harp_string_listen as h1  # noqa: E402

OUT = REPO / "reports" / "strings" / "harp" / "loud" / "listen"
SECONDS = 2.5
STRINGS = ("10", "17", "25")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="cd1.5")
    a = ap.parse_args()
    h1.OUT = OUT
    OUT.mkdir(parents=True, exist_ok=True)
    files = []
    for lab in STRINGS:
        s = next(x for x in rl.at.STRINGS if x["label"] == lab)
        loud = lp.CACHE / a.tag
        parts, order = [], []
        for what, y in (
            ("model f, linear", np.load(rr.path(lab, "f"))),
            (f"model f, loud window ({a.tag})", np.load(loud / f"{lab}_f.npy")),
            ("TU Berlin ff (anechoic, mic 2)", rl.tub(lab, "ff")),
            ("RWC F (a room)", ha.rwc(lab, "F")),
            ("model p, linear", np.load(rr.path(lab, "p"))),
            (f"model p, loud window ({a.tag})", np.load(loud / f"{lab}_p.npy")),
            ("RWC P (a room)", ha.rwc(lab, "P")),
        ):
            if y is None:
                continue
            parts.append(h1.matched(h4.cut(np.asarray(y, dtype=float), SECONDS)))
            order.append(what)
        x = np.concatenate([p for y in parts for p in (y, hd.gap())])
        files.append(
            h1.write(
                f"string{lab}_{s['name']}_loud_window",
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
