"""The low register's embouchure adopted: the horn's lips' normal-hand files take the wide trial
lip's fit for B1 to B2, and C3 to D sharp 3 are cleared to be fitted with their own embouchure.

The one-width fit (the horn's lip on every note) is kept beside each file as ``*_narrow.json``.
Run once: it refuses to write over the kept files.

    python adopt_merge.py <repo root>
"""

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
R = ROOT / "reports" / "brass" / "horn"
WIDE = range(35, 48)  # B1 .. B2: the wide lip's fit
STEP = range(48, 52)  # C3 .. D sharp 3: to be fitted


def read(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def write(p: Path, obj, indent=1) -> None:
    p.write_text(json.dumps(obj, indent=indent, default=float), encoding="utf-8", newline="\n")


keep = [
    (ROOT / "config/brass/horn_horn.json", R / "dynamics/config_horn_narrow.json"),
    (ROOT / "config/brass/horn_slurs_horn.json", R / "dynamics/config_horn_slurs_narrow.json"),
    (R / "notes/chart_played_normal_horn.json", R / "notes/chart_played_normal_horn_narrow.json"),
    (R / "notes/chart_normal_horn.json", R / "notes/chart_normal_horn_narrow.json"),
    (R / "dynamics/grid_normal_horn.json", R / "dynamics/grid_normal_horn_narrow.json"),
    (R / "dynamics/cells_normal_horn.json", R / "dynamics/cells_normal_horn_narrow.json"),
    (R / "dynamics/path_normal_horn.json", R / "dynamics/path_normal_horn_narrow.json"),
    (R / "player/check_normal_horn.json", R / "player/check_normal_horn_narrow.json"),
    (R / "player/slurs_normal_horn.json", R / "player/slurs_normal_horn_narrow.json"),
    (
        R / "player/slur_practice_normal_horn.json",
        R / "player/slur_practice_normal_horn_narrow.json",
    ),
]
for _src, dst in keep:
    if dst.exists():
        raise SystemExit(f"{dst} exists: the merge was already run")
for src, dst in keep:
    shutil.copyfile(src, dst)
    print(f"kept {dst.relative_to(ROOT)}")

# the trials the chart is picked from
horn = read(R / "notes/chart_played_normal_horn.json")
wide = read(R / "notes/chart_played_normal_wide.json")
assert abs(horn["slide_m"] - wide["slide_m"]) < 1e-12
for m in WIDE:
    horn["notes"][str(m)] = wide["notes"][str(m)]
for m in STEP:
    horn["notes"].pop(str(m), None)
write(R / "notes/chart_played_normal_horn.json", horn)

# the grid, the steepened cells, the path
g, gw = read(R / "dynamics/grid_normal_horn.json"), read(R / "dynamics/grid_normal_wide.json")
assert g["xs"] == gw["xs"] and g["rys"] == gw["rys"] and g["slide_m"] == gw["slide_m"]
for m in WIDE:
    g["notes"][str(m)] = gw["notes"][str(m)]
for m in STEP:
    g["notes"].pop(str(m), None)
write(R / "dynamics/grid_normal_horn.json", g)

c, cw = read(R / "dynamics/cells_normal_horn.json"), read(R / "dynamics/cells_normal_wide.json")
moved = set(WIDE) | set(STEP)
c = {k: v for k, v in c.items() if int(k.split("|")[0]) not in moved}
n0 = len(c)
c.update({k: v for k, v in cw.items() if int(k.split("|")[0]) in WIDE})
print(f"cells: {n0} kept, {len(c) - n0} from the wide lip's")
write(R / "dynamics/cells_normal_horn.json", c)

p, pw = read(R / "dynamics/path_normal_horn.json"), read(R / "dynamics/path_normal_wide.json")
print("path horn:", {k: p[k] for k in p if k != "notes"})
print("path wide:", {k: pw[k] for k in pw if k != "notes"})
assert p["slide_m"] == pw["slide_m"] and p["guard"] == pw["guard"]
assert bool(p.get("refine")) == bool(pw.get("refine")) and p["xs"] == pw["xs"]
for m in WIDE:
    p["notes"][str(m)] = pw["notes"][str(m)]
for m in STEP:
    p["notes"].pop(str(m), None)
p["notes"] = dict(sorted(p["notes"].items(), key=lambda kv: int(kv[0])))
write(R / "dynamics/path_normal_horn.json", p)
print("done: the files hold B1-B2 as the wide lip fitted them; C3-D#3 are cleared")
