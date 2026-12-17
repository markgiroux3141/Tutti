"""Screen the fingers' notes against the recorded harps (docs/strings/HARP_FINGERS_HANDOFF.md F1).

The listening set's single notes (``harp_fingers_listen.py``: one note five times, today's finger
then the thumb, forefinger, middle and ring finger) cut at each planned release and measured with
``harp_attacks.measure`` as the real notes were (reports/strings/harp/depth/attacks.json: VCSL,
RWC, TU Berlin). The recordings don't say which finger played, so the check is that every finger
stays inside the real players' spread on the same note and dynamic (B1 string 38, B5 string 10;
string 30 has no reference): the onset's brightness (the share above 2 kHz over 0-30 and 30-300
ms), the partials 2-8 re the first, and the level's step from p to f. Levels are the sound's own
(Pa, unnormalized).

    python scripts/strings/harp_fingers_screen.py -> reports/strings/harp/fingers/screen.json

Parked (the user heard no difference worth it, 2026-12-16): the fingers' code is
reports/strings/harp/fingers/fingers_f1.patch; ``git apply`` it before running this.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_attacks as ha  # noqa: E402
import harp_fingers_listen as hl  # noqa: E402

from tutti.core.common import FS, REPO  # noqa: E402
from tutti.strings.harp import strings as hs  # noqa: E402

REF = REPO / "reports" / "strings" / "harp" / "depth" / "attacks.json"
OUT = REPO / "reports" / "strings" / "harp" / "fingers" / "screen.json"
NOTES = {"38": "B1", "30": "C#3", "10": "B5"}
KEYS = ("hf_share_0_30ms", "hf_share_30_300ms", "level_dbfs_first_s")


def main() -> None:
    ref = json.loads(REF.read_text(encoding="utf-8"))
    out: dict = {}
    for lab, name in NOTES.items():
        f0 = hs.string(lab).frequency_hz
        for dyn in ("p", "mf", "f"):
            fn = f"note{lab}_{dyn}"
            y = np.load(hl.CACHE / f"{fn}.npy").astype(float)
            plan = json.loads((hl.OUT / f"{fn}.json").read_text(encoding="utf-8"))["notes"]
            rows = {}
            for x in plan:
                i0 = int((x["t_s"] - 0.3) * FS)
                seg = y[i0 : i0 + int(1.9 * FS)]
                m = ha.measure(seg, f0, FS)
                rows[hl.FINGER_NAMES[x.get("finger", "")]] = {
                    k: m[k] for k in (*KEYS, "partials_db_re_1")
                }
            reals = {
                src: v[f"{name} {dyn}"]
                for src, v in ref.items()
                if src != "model_hp4" and f"{name} {dyn}" in v
            }
            spread = (
                {
                    k: [min(r[k] for r in reals.values()), max(r[k] for r in reals.values())]
                    for k in KEYS[:2]
                }
                if reals
                else {}
            )
            out[f"{name} {dyn}"] = {"fingers": rows, "real": reals, "real_range": spread}
            print(name, dyn, "real", spread)
            for fk, r in rows.items():
                inside = {k: spread[k][0] <= r[k] <= spread[k][1] for k in spread} if spread else {}
                print(
                    f"  {fk:7s} hf {r['hf_share_0_30ms']:.4f} {r['hf_share_30_300ms']:.4f}"
                    f" level {r['level_dbfs_first_s']:6.1f} partials"
                    f" {[round(p, 1) for p in r['partials_db_re_1'][1:]]} {inside}"
                )
    OUT.write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
