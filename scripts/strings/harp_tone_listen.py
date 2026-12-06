"""The pluck's tone candidates by ear (reports/strings/harp/timbre/listen/, -28 LUFS, each excerpt
matched). One file per string (10, 17, 25) and dynamic, in order:

1. the model as it is (the loud window on);
2. plucked at 0.47 of the string (the references' upper / upper-middle / middle);
3. at 0.47 with the fingertip's rounded end at 3 mm;
4. at 0.47 with the end at 5 mm;
5. TU Berlin's anechoic Horngacher (ff / pp, microphone 2);
6. RWC's Horngacher (F / P, a room).

2.5 s each. Listen for "twangy, plucked near the end" (1) against "round, resonant, an oo" (5-6).

    python scripts/strings/harp_tone_listen.py     (~20 s; the renders come from
    scripts/strings/harp_tone_candidates.py)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from tutti.core.common import REPO

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_attacks as ha  # noqa: E402
import harp_depth_listen as hd  # noqa: E402
import harp_radiation_listen as h4  # noqa: E402
import harp_reference_listen as rl  # noqa: E402
import harp_string_listen as h1  # noqa: E402
import harp_tone_candidates as tc  # noqa: E402

OUT = REPO / "reports" / "strings" / "harp" / "timbre" / "listen"
SECONDS = 2.5
REAL = {"f": ("ff", "F"), "p": ("pp", "P")}


def main() -> None:
    h1.OUT = OUT
    OUT.mkdir(parents=True, exist_ok=True)
    files = []
    for lab in tc.STRINGS:
        s = next(x for x in rl.at.STRINGS if x["label"] == lab)
        for dyn in ("f", "p"):
            tu, rwc = REAL[dyn]
            parts, order = [], []
            items = [
                (f"model {name}", np.load(tc.CACHE / name / f"{lab}_{dyn}.npy"))
                for name in tc.CANDIDATES
            ]
            items += [
                (f"TU Berlin {tu} (anechoic, mic 2)", rl.tub(lab, tu)),
                (f"RWC {rwc} (a room)", ha.rwc(lab, rwc)),
            ]
            for what, y in items:
                if y is None:
                    continue
                parts.append(h1.matched(h4.cut(np.asarray(y, dtype=float), SECONDS)))
                order.append(what)
            x = np.concatenate([p for y in parts for p in (y, hd.gap())])
            files.append(
                h1.write(
                    f"string{lab}_{s['name']}_{dyn}_tone",
                    x,
                    {"string": lab, "note": s["name"], "dyn": dyn, "order": order},
                )
            )
    (OUT / "manifest.json").write_text(
        json.dumps({"lufs": h1.LUFS, "files": files}, indent=1, default=str),
        encoding="utf-8",
        newline="\n",
    )
    for f in files:
        print(f["file"], "|", " / ".join(f["order"]))


if __name__ == "__main__":
    main()
