"""After the lipped evening (2026-12-16): today's player (PLAIN, the soft end on) evened, measured
as clarinet_evening.py measures, for a fair comparison with the lipped player's evened levels
(reports/woodwind/clarinet/evening/levels.json predates the soft end); then K. 622's Adagio with
the lip (player.json frozen with PLAIN = LIPPED for the run, frozen back after).

    uv run python reports/woodwind/clarinet/lip/after_evening_job.py
"""

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "scripts/woodwind"))

import clarinet_evening as ev  # noqa: E402
import clarinet_lip as cl  # noqa: E402

from tutti.woodwind import clarinet_player as cp  # noqa: E402

OUT = REPO / "reports/woodwind/clarinet/lip"

# As run on 2026-12-16, when PLAIN had no lip (LIPPED was PLAIN with lip 1).
with cl.frozen(cl.BEFORE):
    plain = ev.measure("today (PLAIN), evened")
res = json.loads((OUT / "evening_levels.json").read_text(encoding="utf-8"))
res["plain_evened_lw_db"] = plain
res["plain_evened_stats"] = ev.stats(ev.ints(plain))
(OUT / "evening_levels.json").write_text(
    json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n"
)
for dyn, b in res["evened_stats"].items():
    a = res["plain_evened_stats"][dyn]
    print(
        f"{dyn:4} today (soft end) evened: rms {a['off_line_rms_db']:.2f} "
        f"max {a['off_line_max_db']:.2f} "
        f"mean {a['mean_db']:.1f} | lipped evened: rms {b['off_line_rms_db']:.2f} "
        f"max {b['off_line_max_db']:.2f} mean {b['mean_db']:.1f}",
        flush=True,
    )

with cl.frozen(cp.PLAIN):
    subprocess.run(
        [
            sys.executable,
            str(REPO / "scripts/rooms/k622_adagio.py"),
            "--score",
            "adagio_1-24_alive.ly",
            "--tag",
            "lip",
        ],
        check=True,
        cwd=REPO,
    )
print("done", flush=True)
