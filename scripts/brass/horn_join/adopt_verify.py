"""The written config against what it was merged from: E3 and up as the one-width fit's rows,
B1 to B2 as the wide lip's rows with their embouchure, C3 to D sharp 3 new.

    python adopt_verify.py <repo root>
"""

import json
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])


def read(p):
    return json.loads((ROOT / p).read_text(encoding="utf-8"))


new = read("config/brass/horn_horn.json")
old = read("reports/brass/horn/dynamics/config_horn_narrow.json")
wide = read("config/brass/horn_wide.json")
assert new["hands"]["stopped"] == old["hands"]["stopped"], "the stopped hand moved"
n, o, w = (d["hands"]["normal"] for d in (new, old, wide))
assert {k: v for k, v in n.items() if k != "notes"} == {k: v for k, v in o.items() if k != "notes"}
assert sorted(n["notes"], key=int) == sorted(o["notes"], key=int), "the notes differ"
bad = [m for m in n["notes"] if int(m) >= 52 and n["notes"][m] != o["notes"][m]]
print("E3 and up as the one-width fit:", not bad, bad)
low = []
for m in map(str, range(35, 48)):
    row = dict(n["notes"][m])
    emb = row.pop("embouchure", None)
    if row != w["notes"][m] or emb != [0.0175, 339.0]:
        low.append((m, emb, [k for k in row if row[k] != w["notes"][m].get(k)]))
print("B1 to B2 as the wide lip's fit:", not low, low)
for m in map(str, range(46, 54)):
    r, q = n["notes"][m], o["notes"][m]
    lip = [round(x * r["ratio"], 3) for x in r["lip"]]
    print(
        m,
        "valves",
        r["valves"],
        "(one width",
        q["valves"],
        ") partial",
        r["partial"],
        "embouchure",
        r.get("embouchure"),
        "lw",
        r["target_lw"],
        "(one width",
        q["target_lw"],
        ") tension",
        min(lip),
        max(lip),
        "breaths",
        len(r["over"]),
    )
if bad or low:
    raise SystemExit("the config is not what it was merged from")
