"""Partial by partial, the model against the three real harps (the atlas: harp_reference_atlas.py):
for each register and partial n, per string, the model's value minus the references' median, and
whether the model is outside every reference (all on one side, by more than ``MARGIN_DB``).

- onset: partial n's level re the note's strongest partial at its onset (dB);
- 0.5-1 s: the same in the analyser's 0.5-1 s slice (the sustained spectrum);
- decay: log2 of the model's decay rate over the references' (sigma, the partial's fit);
- B: the inharmonicity, log2 model / references.

The pairs: f against TU Berlin ff, RWC F, VCSL f; p against TU Berlin pp, RWC P, VCSL mf. RWC
and VCSL are rooms (their decays and late slices carry the room); TU Berlin is anechoic, its pp
at a noise floor ~30 dB under the peak (partials under ``FLOOR_DB`` above it are dropped).

    python scripts/strings/harp_partials_compare.py [ATLAS_MODEL_JSON]   -> tone3/partials.json
"""

from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_reference_reverse as rv  # noqa: E402

from tutti.core.common import REPO  # noqa: E402

ATLAS = REPO / "reports" / "strings" / "harp" / "reference" / "atlas"
OUT = REPO / "reports" / "strings" / "harp" / "tone3"
PAIRS = {
    "f": (("tub_front", "ff"), ("rwc", "F"), ("vcsl", "f")),
    "p": (("tub_front", "pp"), ("rwc", "P"), ("vcsl", "mf")),
}
N_MAX = 12
MARGIN_DB = 3.0
FLOOR_DB = 10.0
LABELS = ["00", "0"] + [str(i) for i in range(1, 46)]


def load(name: str, path: Path | None = None) -> dict:
    d = json.loads((path or ATLAS / f"{name}.json").read_text(encoding="utf-8"))
    out = {}
    for e in d["notes"]:
        out.setdefault((e["string"], e["dyn"]), e["note"])
    return out


def features(note: dict) -> dict:
    """Per partial n: onset level re the strongest, 0.5-1 s level re that slice's strongest, and
    sigma; plus B."""
    ps = [p for p in note["partials"] if p["n"] <= N_MAX]
    on = {
        p["n"]: p["onset_db"]
        for p in ps
        if p["onset_db"] is not None
        and (p["floor_db"] is None or p["onset_db"] - p["floor_db"] > FLOOR_DB)
    }
    late = {}
    for p in ps:
        v = p["slices_db"][3] if p["slices_db"] and len(p["slices_db"]) > 3 else None
        if v is not None and (p["floor_db"] is None or v - p["floor_db"] > FLOOR_DB):
            late[p["n"]] = v
    sig = {p["n"]: p["sigma"] for p in ps if p["sigma"] and p["sigma"] > 0}
    top_on = max(on.values()) if on else None
    top_late = max(late.values()) if late else None
    return {
        "onset": {n: v - top_on for n, v in on.items()} if on else {},
        "late": {n: v - top_late for n, v in late.items()} if late else {},
        "decay": {n: math.log2(v) for n, v in sig.items()},
        "B": {0: math.log2(note["b"])} if note.get("b") and note["b"] > 0 else {},
    }


def main() -> None:
    model = load("model", Path(sys.argv[1]) if len(sys.argv) > 1 else None)
    refs = {src: load(src) for src in ("tub_front", "rwc", "vcsl")}
    res = {}
    for dyn, pairs in PAIRS.items():
        acc = defaultdict(lambda: defaultdict(list))  # (register, measure) -> n -> [(diff, out)]
        for i, lab in enumerate(LABELS):
            m = model.get((lab, dyn))
            if m is None:
                continue
            fm = features(m)
            fr = [features(refs[src][(lab, d)]) for src, d in pairs if (lab, d) in refs[src]]
            if not fr:
                continue
            reg = rv.register_of(i)
            for meas in ("onset", "late", "decay", "B"):
                for n, v in fm[meas].items():
                    rr = [f[meas][n] for f in fr if n in f[meas]]
                    if not rr:
                        continue
                    if meas in ("decay", "B"):
                        diff = v - float(np.median(rr))
                        out = (v > max(rr) + 0.5) - (v < min(rr) - 0.5)  # 0.5 = x1.41
                    else:
                        diff = v - float(np.median(rr))
                        out = (v > max(rr) + MARGIN_DB) - (v < min(rr) - MARGIN_DB)
                    acc[(reg, meas)][n].append((diff, int(out)))
        res[dyn] = {}
        for (reg, meas), by_n in acc.items():
            res[dyn].setdefault(reg, {})[meas] = {
                str(n): {
                    "median_diff": round(float(np.median([d for d, _ in v])), 2),
                    "strings": len(v),
                    "above_all": sum(o > 0 for _, o in v),
                    "below_all": sum(o < 0 for _, o in v),
                }
                for n, v in sorted(by_n.items())
            }
    for dyn in res:
        print(
            f"\n=== {dyn}: model minus the references' median "
            "(strings above / below every reference)"
        )
        for reg, *_ in rv.REGISTERS:
            r = res[dyn].get(reg)
            if not r:
                continue
            print(f"  {reg}")
            for meas, unit in (("onset", "dB"), ("late", "dB"), ("decay", "log2"), ("B", "log2")):
                row = r.get(meas, {})
                cells = " ".join(
                    f"{n}:{c['median_diff']:+.1f}({c['above_all']}/{c['below_all']})"
                    for n, c in row.items()
                )
                print(f"    {meas:6s}[{unit}] {cells}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "partials.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
