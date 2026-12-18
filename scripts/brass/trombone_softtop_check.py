"""The soft top through the player (docs/fable/TROMBONE_GAPS_FABLE.md gap B): lines over C5 to F5
at pp, p and mp, tongued and slurred, with nothing random (seed 0) and the player's random part
(seeds 1-3), on the fit named by ``$TUTTI_TROMBONE_FIT`` (run once per fit). Each note is read
by its period (``trombone_play.acf_cents``: a period-doubled note reads -1200 c, which
``lip_soft.measure`` does not see) and by ``lip_soft.measure``.

    TUTTI_TROMBONE_FIT=margin .venv/Scripts/python.exe scripts/brass/trombone_softtop_check.py
    .venv/Scripts/python.exe scripts/brass/trombone_softtop_check.py

-> reports/brass/trombone/player/softtop_check_<fit>.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "brass"))

import trombone_play as tpy  # noqa: E402

from tutti.brass import trombone_lab as lab  # noqa: E402
from tutti.brass import trombone_player as P  # noqa: E402
from tutti.brass.brass import hz  # noqa: E402

UP_DOWN = ("C5", "D5", "E5", "F5", "E5", "D5", "C5")
LINES = {
    f"{how}_{dyn}": (0.6, tpy._run(UP_DOWN, dyn, "t" if how == "tongued" else "s"))
    for how in ("tongued", "slurred")
    for dyn in ("pp", "p", "mp")
}
OFF_C = 25.0  # trombone_play.report's


def take(args) -> dict:
    name, seed = args
    notes = tpy.line(LINES[name])
    h = P.PLAIN if seed == 0 else P.Habits()
    out = P.play(notes, h, seed=max(seed, 1), point="power")
    rows = []
    for r, nt in zip(tpy.screen(out, notes), notes, strict=True):
        a = nt.onset_s + 0.3 * nt.dur_s
        b = nt.onset_s + 0.9 * nt.dur_s
        r["period_c"] = tpy.acf_cents(out["mouthpiece"], hz(nt.midi), a, b)
        rows.append(r)
    return {"line": name, "seed": seed, "notes": rows}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--seeds", type=int, default=3)
    a = ap.parse_args()
    lab.ready(lab.GEO, "power")
    jobs = [(n, s) for n in LINES for s in range(a.seeds + 1)]
    with ProcessPoolExecutor(a.workers) as ex:
        got = list(ex.map(take, jobs, chunksize=1))
    off = 0
    for g in got:
        cs = [r["period_c"] for r in g["notes"]]
        bad = sum(1 for c in cs if c is None or abs(c) > OFF_C)
        off += bad
        txt = " ".join("  -  " if c is None else f"{c:+5.0f}" for c in cs)
        print(f"{g['line']:12s} seed {g['seed']}: {txt}   off {bad}")
    print(f"fit {P.FIT or 'today'}: {off} of {sum(len(g['notes']) for g in got)} notes off")
    f = tpy.OUT / f"softtop_check_{P.FIT or 'today'}.json"
    f.write_text(json.dumps(got, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
