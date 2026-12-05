"""The fair comparison for "richer" (reports/strings/harp/shell/README.md): the model's A3 (string
25; anechoic, HP4's listening microphone) at p / mf / f, then TU Berlin's anechoic A3 (pp / ff),
then the room recordings' A3 (VCSL mf / f, RWC P / M / F). Every excerpt at -28 LUFS, matched.

    uv run python scripts/strings/harp_anechoic_listen.py     (~1 min)
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")

import json  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

from tutti.core.common import REPO  # noqa: E402
from tutti.strings.harp import coupled as hc  # noqa: E402
from tutti.strings.harp import finger as hf  # noqa: E402
from tutti.strings.harp import strings as hs  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_attacks as ha  # noqa: E402
import harp_depth_listen as hd  # noqa: E402
import harp_radiation_listen as h4  # noqa: E402
import harp_string_listen as h1  # noqa: E402

OUT = REPO / "reports" / "strings" / "harp" / "shell" / "listen"
h1.OUT = OUT
STRING, NAME, SECONDS = "25", "A3", 3.0


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    f0 = hs.string(STRING).frequency_hz
    parts, steps = [], []

    def add(what: str, y: np.ndarray | None) -> None:
        if y is None:
            return
        parts.append(h1.matched(y))
        steps.append({"what": what, **hd.measures(y, f0)})

    for dyn in ("p", "mf", "f"):
        perf = hc.perform([hc.FingerAt(0.05, STRING, hf.DYNAMICS[dyn])], SECONDS + 0.4)
        add(f"model {NAME} {dyn} (anechoic, 2.1 m)", h4.cut(hc.sound(perf), SECONDS))
    for dyn in ("pp", "ff"):
        add(f"TU Berlin {NAME} {dyn} (anechoic)", h4.cut(ha.tu_berlin(dyn), SECONDS))
    for dyn in ("mf", "f"):
        y = ha.vcsl(NAME, dyn)
        add(f"VCSL {NAME} {dyn} (room)", None if y is None else h4.cut(y, SECONDS))
    for dyn in ("P", "M", "F"):
        y = ha.rwc(STRING, dyn)
        add(f"RWC {NAME} {dyn} (room)", None if y is None else h4.cut(y, SECONDS))
    x = np.concatenate([p for y in parts for p in (y, hd.gap())])
    entry = h1.write(
        f"anechoic_{STRING}_{NAME}",
        x,
        {"string": STRING, "note": NAME, "order": [s["what"] for s in steps], "steps": steps},
    )
    (OUT / "manifest.json").write_text(
        json.dumps({"lufs": h1.LUFS, "files": [entry]}, indent=1, default=str),
        encoding="utf-8",
        newline="\n",
    )


if __name__ == "__main__":
    main()
