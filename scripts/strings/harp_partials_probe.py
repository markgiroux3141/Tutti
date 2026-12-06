"""One note at a time, harp_tone_probe.py's variants partial by partial against the same string's
references (``harp_partials_compare.features``): each partial's onset level re the strongest and
its decay rate, with the references' range.

    python scripts/strings/harp_partials_probe.py NAME VARIANT,VARIANT,... LABEL:DYN ...
        -> tone3/probes/<NAME>.json
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")

import json  # noqa: E402
import math  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_partials_compare as pc  # noqa: E402
import harp_reference_atlas as at  # noqa: E402
import harp_tone_probe as tp  # noqa: E402

from tutti.strings.harp import analysis as an  # noqa: E402

FS = 48_000.0
OUT = pc.OUT / "probes"


def main() -> None:
    name = sys.argv[1]
    variants = sys.argv[2].split(",")
    refs = {src: pc.load(src) for src in ("tub_front", "rwc", "vcsl")}
    res = {}
    for spec in sys.argv[3:]:
        label, dyn = spec.split(":")
        s = next(e for e in at.STRINGS if e["label"] == label)
        fr = [
            pc.features(refs[src][(label, d)])
            for src, d in pc.PAIRS[dyn]
            if (label, d) in refs[src]
        ]
        rows = {}
        for v in variants:
            p = tp.path(v, label, dyn, 3.0)
            if p.is_file():
                note = at.trim(an.analyse(np.load(p).astype(float), FS, s["f_hz"]).to_dict())
                rows[v] = pc.features(note)
        print(
            f"\nstring {label} ({s['name']}) {dyn}: "
            "onset dB re the strongest / decay x the refs' median"
        )
        print("   n  " + "".join(f"{v[:12]:>14s}" for v in rows) + "      refs (min..max)")
        out = {}
        for n in range(1, pc.N_MAX + 1):
            rr = [f["onset"][n] for f in fr if n in f["onset"]]
            rd = [f["decay"][n] for f in fr if n in f["decay"]]
            cells = []
            for f in rows.values():
                o = f["onset"].get(n)
                d = f["decay"].get(n)
                dd = (
                    f"x{2 ** (d - float(np.median(rd))):.2f}" if (d is not None and rd) else "  -  "
                )
                cells.append(f"{o:+6.1f} {dd:>6s}" if o is not None else f"{'-':>6s} {dd:>6s}")
            ref = f"{min(rr):+6.1f}..{max(rr):+6.1f}" if rr else "-"
            print(f"  {n:2d}  " + "".join(f"{c:>14s}" for c in cells) + f"   {ref}")
            out[n] = {
                "refs_onset": [round(x, 1) for x in rr],
                "refs_decay_per_s": [round(2**x, 3) for x in rd],
                **{
                    v: {
                        "onset": f["onset"].get(n),
                        "decay_per_s": (2 ** f["decay"][n] if n in f["decay"] else None),
                    }
                    for v, f in rows.items()
                },
            }
        res[spec] = out
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(
        json.dumps(
            res,
            indent=1,
            default=lambda x: None if isinstance(x, float) and not math.isfinite(x) else x,
        ),
        encoding="utf-8",
        newline="\n",
    )


if __name__ == "__main__":
    main()
