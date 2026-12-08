"""Side probe (docs/woodwind/REED_LAB_HANDOFF.md Step 1, row 5 "the player as a controller"): does
the oboe's listening player (``feedback.Player``: the muscles' wander and tremor,
``feedback.humanize``, plus the pitch hold and the rescue) keep the register at the nearly-shut
operating point that the open loop loses on E4-A5 (docs/woodwind/OBOE_REED_RESPONSE_PLAN.md R2,
"Overnight")? Numbers only.

Operating points (``oboe_reed_response.pm_for_mean``: p_M set so the static opening at the held
breath is x today's S0, the compliance kept):
- 'today': p_M as is;
- 'm0.15': R2's nearly-shut point (Bernoulli's flow, R0's original target);
- 'm0.3vs1': the corrected target (the re-inversion with the slit's viscous flow: 0.16-0.46 S0,
  never shut), the engine with the same slit (the hook ``vs:1``, l 1 mm, provisional).
Strategies: 'open' (the held note as R2 ran it), 'human' (the muscles' motion, open loop),
'player' (the muscles plus the listening player: pitch hold and rescue).

Per run: plays (speaks, within ob_b.IN_TUNE_C, the describer's words only 'note'), h1 and the top
vs Iowa mf, the opening over the read window (x today's S0: mean, shut share), the player's rescues
and its bite (the rest opening x (1 - bite)).

    uv run python scripts/woodwind/oboe_shut_player.py run [--workers 6]
    uv run python scripts/woodwind/oboe_shut_player.py summary

Writes reports/woodwind/oboe/reed_response/shut_player.json.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "woodwind"))
sys.path.insert(0, str(ROOT))

import oboe_behaviour as ob_b  # noqa: E402

OUT = ROOT / "reports" / "woodwind" / "oboe" / "reed_response"
NOTES = ("E4", "G4", "A4", "C5", "E5", "A5")
POINTS = {"today": (None, ""), "m0.15": (0.15, ""), "m0.3vs1": (0.3, "vs:1")}
STRATEGIES = ("open", "human", "player")
SEEDS = (1, 2)
READ = (0.86, 1.94)  # s: measure_run's window


def job(args) -> dict:
    note, point, strategy, seed = args
    import oboe_god as god
    import oboe_reed_edge as ore
    import oboe_reed_response as rr

    from tutti.woodwind import double_reed as dr
    from tutti.woodwind import feedback as fb
    from tutti.woodwind import oboe as ob
    from tutti.woodwind import oboe_design as od

    geo = od.main_oboe()
    m = ob.midi_of(note)
    base = ore.held(geo, m, seed, ob_b.VELS["mf"], ob_b.HELD_S)
    mean, spec = POINTS[point]
    hooks, _fac = ore.parse_variant(spec or "today")
    i0, i1 = int(READ[0] * ob_b.FS_SIM), int(READ[1] * ob_b.FS_SIM)
    s0_today = float(np.median(base.p_m_pa[i0:i1] / base.k_s_pa_m2[i0:i1]))
    pm_x = 1.0 if mean is None else rr.pm_for_mean(base, mean, 1.0)
    ctl = rr.variant_ctl(base, pm_x, 1.0, None)
    if strategy != "open":
        ctl = fb.humanize(ctl, seed)
    player = None
    if strategy == "player":
        player = fb.Player([(m, 0.05, ob_b.HELD_S - 0.1)])
    keep = dr.SMOOTH_S, dr.HOLE_VISCOUS
    if geo.smooth_s is not None:
        dr.SMOOTH_S = geo.smooth_s
    if geo.hole_viscous is not None:
        dr.HOLE_VISCOUS = geo.hole_viscous
    try:
        out = ore.edge_simulate(geo.bore(), ctl, geo.reed(), hooks, player)
    finally:
        dr.SMOOTH_S, dr.HOLE_VISCOUS = keep
    meas = ob_b.measure_model(out["radiated"], m)
    row = {"note": note, "point": point, "strategy": strategy, "seed": seed, "pm_x": pm_x,
           "meas": meas}  # fmt: skip
    s = np.asarray(out["reed"][i0:i1], float)
    row["mean_s0"] = float(s.mean() / s0_today)
    row["shut"] = float(np.mean(s < ob_b.SHUT * s0_today))
    row["level_db"] = 20 * math.log10(float(np.sqrt(np.mean(out["radiated"][i0:i1] ** 2))) + 1e-30)
    if meas.get("speaks"):
        row["score"] = ob_b.score_note(meas, note, "mf")
        ph = ob_b.clock_phase_q(out["mouthpiece"], ob_b.hz(m))
        sf = god.fold_clock(np.asarray(out["reed"], float), ph)
        row["peak_over_mean"] = float(sf.max() / max(sf.mean(), 1e-12))
    if player is not None:
        row["rescues"] = player.rescues
        bites = [x[3] for x in player.log if READ[0] <= x[0] <= READ[1]]
        row["bite_mean"] = float(np.mean(bites)) if bites else None
        felt = [x[1] for x in player.log if READ[0] <= x[0] <= READ[1]]
        row["felt_note_share"] = float(np.mean([f == "note" for f in felt])) if felt else None
    return row


def plays(r: dict) -> bool:
    mm = r["meas"]
    return (
        bool(mm.get("speaks"))
        and abs(mm["cents"]) <= ob_b.IN_TUNE_C
        and set(mm["words"]) <= {"note"}
    )


def summary(rows: list[dict]) -> None:
    spec = ob_b.load_spec()["notes"]
    print("point     strategy  plays | h1-Iowa top-Iowa | mean/S0 shut | rescues bite  felt-note")
    for point in POINTS:
        for st in STRATEGIES:
            rs = [r for r in rows if r["point"] == point and r["strategy"] == st]
            if not rs:
                continue
            ok = [r for r in rs if plays(r)]

            def med(xs, fmt="+6.1f"):
                xs = [x for x in xs if x is not None]
                return format(float(np.median(xs)), fmt) if xs else "   -  "

            dh1 = [r["meas"]["h1_db"] - spec[r["note"]]["iowa"]["mf"]["h1_db"] for r in ok]
            dtop = [r["meas"]["top_db"] - spec[r["note"]]["iowa"]["mf"]["top_db"] for r in ok]
            print(f"{point:9s} {st:8s} {len(ok):2d}/{len(rs):<2d} | {med(dh1)} {med(dtop)}   | "
                  f"{med([r['mean_s0'] for r in rs], '5.2f')} "
                  f"{med([r['shut'] for r in rs], '5.2f')} | "
                  f"{med([r.get('rescues') for r in rs], '4.0f')} "
                  f"{med([r.get('bite_mean') for r in rs], '+5.2f')} "
                  f"{med([r.get('felt_note_share') for r in rs], '5.2f')}")  # fmt: skip
    print("\nper note (seed 1 / 2): c / words / h1-Iowa / mean/S0")
    for point in POINTS:
        for st in STRATEGIES:
            cells = []
            for n in NOTES:
                for sd in SEEDS:
                    r = next((x for x in rows if (x["note"], x["point"], x["strategy"],
                              x["seed"]) == (n, point, st, sd)), None)  # fmt: skip
                    if r is None:
                        continue
                    mm = r["meas"]
                    if not mm.get("speaks"):
                        cells.append(f"{n} sil")
                        continue
                    dh1 = mm["h1_db"] - spec[n]["iowa"]["mf"]["h1_db"]
                    cells.append(f"{n} {mm['cents']:+.0f}/{','.join(mm['words'])}/{dh1:+.0f}/"
                                 f"{r['mean_s0']:.2f}")  # fmt: skip
            print(f"{point} {st}: " + "  ".join(cells))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=("run", "summary"))
    ap.add_argument("--notes", nargs="+", default=list(NOTES))
    ap.add_argument("--points", nargs="+", default=list(POINTS))
    ap.add_argument("--strategies", nargs="+", default=list(STRATEGIES))
    ap.add_argument("--seeds", nargs="+", type=int, default=list(SEEDS))
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    path = OUT / "shut_player.json"
    if a.cmd == "summary":
        summary(json.loads(path.read_text(encoding="utf-8")))
        return
    from multiprocessing import get_context

    jobs = [(n, p, s, sd) for n in a.notes for p in a.points for s in a.strategies
            for sd in a.seeds]  # fmt: skip
    with get_context("spawn").Pool(a.workers) as pool:
        rows = list(pool.imap_unordered(job, jobs))
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    key = {(r["note"], r["point"], r["strategy"], r["seed"]): r for r in old + rows}
    rows = list(key.values())
    path.write_text(json.dumps(rows, indent=1, default=float), encoding="utf-8", newline="\n")
    summary(rows)


if __name__ == "__main__":
    main()
