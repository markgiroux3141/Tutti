"""The release's breath push against the accent it leaves (docs/fable/TUBA_SLURS_FABLE.md):
the seven two-note lip slurs up through ``fable_tuba_release``'s player with ``Release``'s
plain sizes and each row of ``GRIDS`` over them, on the linear bore (``--nl 1``: steepened).
Per row: each slur's landing (s), the dip and the accent after landing (dB, 20 ms windows).

    .venv/Scripts/python.exe scripts/brass/fable_tuba_push.py [--nl 0] > .../fable_slurs/push.txt
"""

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "brass"))

import fable_tuba_release as fr  # noqa: E402
import fable_tuba_slur as fs  # noqa: E402
import tuba_phrases as ph  # noqa: E402

from tutti.brass import tuba  # noqa: E402
from tutti.brass import tuba_player as tp  # noqa: E402
from tutti.brass.trumpet_player import LineNote  # noqa: E402

NOTE_S = 0.7
SOFT = [{"push": 0.3, "dwell_s": 0.05, "settle_s": 0.08},
        {"push": 0.6, "dwell_s": 0.05, "settle_s": 0.08},
        {"push": 1.0, "dwell_s": 0.05, "settle_s": 0.08, "push_s": 0.15},
        {"push": 0.6, "dwell_s": 0.05, "settle_s": 0.08, "push_s": 0.15},
        {"push": 0.6, "dwell_s": 0.05, "settle_s": 0.12, "push_s": 0.15}]  # fmt: skip
GRIDS = {"pp": SOFT, "p": SOFT,
         "mf": [{"push": 0.0}, {"push": 0.15}, {"push": 0.3, "push_s": 0.15}],
         "f": [{"push": 0.0}, {"push": 0.15}]}  # fmt: skip


def job(args):
    a, b, dyn, kw, nl = args
    rel = replace(fr.Release(), **kw)
    line = [
        LineNote(tuba.midi_of(n), 0.1 + NOTE_S * k, NOTE_S, k > 0, fr.VELS[dyn])
        for k, n in enumerate((a, b))
    ]
    sim = fr.play(line, tp.PLAIN, 1, nl=nl, rel=rel)
    t0 = 0.1 + NOTE_S
    r = ph.landing(np.asarray(sim["mouthpiece"]), line[1].midi, t0, t0 + NOTE_S)
    env = fs.envelope_db(np.asarray(sim["radiated"]), t0 - 0.25, t0 + NOTE_S - 0.05)
    before, after = float(np.median(env[:20])), float(np.median(env[-30:]))
    k = 50 + int(round((r["lands_s"] or 0.0) / 0.005))
    return {
        "a": a,
        "b": b,
        "dyn": dyn,
        "kw": kw,
        "lands_s": r["lands_s"],
        "cents": r["cents"],
        "dip_db": round(min(before, after) - float(env[30:110].min()), 1),
        "over_db": round(float(env[k : k + 40].max()) - after, 1),
    }


def main():
    nl = float(sys.argv[sys.argv.index("--nl") + 1]) if "--nl" in sys.argv else 0.0
    grids = GRIDS
    jobs = [(a, b, d, kw, nl) for d, kws in grids.items() for kw in kws for a, b in fr.PAIRS]
    with ProcessPoolExecutor(10) as ex:
        got = list(ex.map(job, jobs, chunksize=1))
    by = {}
    for r in got:
        by.setdefault((r["dyn"], json.dumps(r["kw"], sort_keys=True)), []).append(r)
    for (d, k), rs in by.items():
        ok = [r for r in rs if r["lands_s"] is not None and abs(r["cents"]) < 40]
        print(f"{d:2s} {k}")
        print(
            "     "
            + "  ".join(
                f"{r['a']}-{r['b']} {r['lands_s']!s:>4} dip {r['dip_db']:4.1f} "
                f"over {r['over_db']:4.1f}"
                for r in rs
            )
        )
        slowest = max((r["lands_s"] for r in ok), default=None)
        print(
            f"     lands {len(ok)} of {len(rs)}; slowest {slowest}"
            f"; worst accent {max(r['over_db'] for r in rs)} dB",
            flush=True,
        )


if __name__ == "__main__":
    main()
