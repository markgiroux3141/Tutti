"""After ``horn_chart.py pick``: B1 to B2 take the wide lip's chart as it was fitted (C2 set by
hand to F23 there), and the pick is shown against the one-width chart.

    python adopt_chart.py <repo root>
"""

import json
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
N = ROOT / "reports/brass/horn/notes"


def read(p):
    return json.loads(p.read_text(encoding="utf-8"))


new, wide, old = (read(N / f"chart_normal_{k}.json") for k in ("horn", "wide", "horn_narrow"))
for m in range(35, 48):
    a, b = new["notes"][str(m)], wide["notes"][str(m)]
    if a["valves"] != b["valves"]:
        print(f"{m}: the pick {a['valves']} -> the wide lip's chart {b['valves']}")
    new["notes"][str(m)] = b
new["rule"] = (
    "played (scripts/brass/horn_chart.py); B1 to B2 as the wide lip's chart "
    "(chart_normal_wide.json: C2 set by hand to F23, the resonance 4 c under the "
    "note, over the pick's F12, C sharp 2's fingering 111 c over it)"
)
for m, v in new["notes"].items():
    o = old["notes"].get(m)
    tag = "" if o is None or o["valves"] == v["valves"] else f"   (one width: {o['valves']})"
    if int(m) < 56 or tag:
        print(m, v["valves"], "partial", v["partial"], f"{v['cents']:+.0f} c", v["played"], tag)
same = all(
    new["notes"][m]["valves"] == old["notes"][m]["valves"] for m in new["notes"] if int(m) >= 52
)
print("E3 and up as before:", same)
(N / "chart_normal_horn.json").write_text(
    json.dumps(new, indent=1, default=float), encoding="utf-8", newline="\n"
)
