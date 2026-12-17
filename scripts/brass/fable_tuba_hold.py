"""How far a sounding partial holds as the lips rise, on any variant of the lip or the gesture
(docs/fable/TUBA_SLURS_FABLE.md; ``tuba_hold.py``'s method, with the variant as data).

A note held at its own tension through the player (``tuba_player.controls``, ``PLAIN``), the
lips glided up ``up_c`` cents over ``up_s`` and back, the cup's pitch by ``tuba_lab.pitch_hz`` in
50 ms windows. A variant is a dict:

    lip      overrides on ``tuba_horn.LIP`` (fields of ``lips.Lip``)
    floor    the mass floor, kg/m^2 (default ``tuba_horn.MU_FLOOR_KG_M2``; 0: T3's law)
    breath   x the breath as played
    nl       the bore's steepening (default 0: the linear bore, 3 s a take)

    .venv/Scripts/python.exe scripts/brass/fable_tuba_hold.py SET [--notes D3,A#3] [--workers 10]

-> reports/brass/tuba2/fable_slurs/hold_<SET>.json
"""

from __future__ import annotations

import argparse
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

from tutti.brass import tuba  # noqa: E402
from tutti.brass import tuba_horn as th  # noqa: E402
from tutti.brass import tuba_lab as lab  # noqa: E402
from tutti.brass import tuba_player as tp  # noqa: E402
from tutti.brass.brass import FS_SIM, hz  # noqa: E402
from tutti.brass.trumpet_player import LineNote  # noqa: E402

OUT = ROOT / "reports" / "brass" / "tuba2" / "fable_slurs"
WIN_S = 0.05
BASE_LIP = th.LIP
BASE_FLOOR = th.MU_FLOOR_KG_M2


def apply(variant: dict) -> None:
    """The variant's lip and floor set on ``tuba_horn`` (in this process: call in every job)."""
    th.LIP = replace(BASE_LIP, **variant.get("lip", {}))
    th.MU_FLOOR_KG_M2 = float(variant.get("floor", BASE_FLOOR))


def track(y: np.ndarray, midi: int, t0: float, t1: float, win: float = WIN_S) -> list:
    """[t, pitch in cents re the note (None: silent or unreadable), the cup's rms in Pa] per
    window."""
    rows = []
    for a_s in np.arange(t0, t1, win):
        a, b = int(a_s * FS_SIM), int((a_s + win) * FS_SIM)
        x = y[a:b]
        rms = float(np.sqrt(np.mean((x - x.mean()) ** 2)))
        if rms < 50:
            rows.append([round(float(a_s), 3), None, round(rms)])
            continue
        f = lab.pitch_hz(x, FS_SIM)
        p = round(float(1200 * np.log2(f / hz(midi)))) if np.isfinite(f) and f > 0 else None
        rows.append([round(float(a_s), 3), p, round(rms)])
    return rows


def _job(args):
    name, vel, key, variant, up_c, up_s = args
    apply(variant)
    m = tuba.midi_of(name)
    end = 0.6 + 2 * up_s
    line = [LineNote(m, 0.1, end, False, vel)]
    ctl = tp.controls(line, None, tp.PLAIN, 1)
    ctl.mouth_pa = ctl.mouth_pa * float(variant.get("breath", 1.0))
    t = np.arange(ctl.lip_hz.size) / FS_SIM
    c = np.interp(t, [0.6, 0.6 + up_s, end], [0.0, up_c, 0.0], left=0.0, right=0.0)
    ctl.lip_hz = ctl.lip_hz * 2 ** (c / 1200)
    tt, horn, rad = tp.played()
    out = th.simulate(tt, ctl, nl=float(variant.get("nl", 0.0)), radiation=rad, horn=horn)
    y = np.asarray(out["mouthpiece"])
    rows = track(y, m, 0.4, end - 0.05)
    for r in rows:
        r.insert(1, round(float(np.interp(r[0] + 0.5 * WIN_S, t, c))))
    base = [r for r in rows if r[0] < 0.6]
    up = [r for r in rows if 0.6 <= r[0] < 0.6 + up_s]
    held = [r[1] for r in up if r[2] is not None and abs(r[2]) < 100]
    gone = [r for r in up if r[2] is None or abs(r[2]) >= 100]
    after = [r[2] for r in gone[3:8] if r[2] is not None]
    a_max = float(np.max(out["h"][int(0.45 * FS_SIM) : int(0.6 * FS_SIM)]))
    return {
        "note": name, "vel": vel, "variant": key, "spec": variant,
        "base_c": base[-1][2] if base else None,
        "base_rms": base[-1][3] if base else None,
        "a_max_mm": round(a_max * 1e3, 3),
        "holds_to_c": max(held) if held else None,
        "goes_to_c": round(float(np.median(after))) if after else None,
        "ends_c": rows[-1][2],
        "rows": rows,
    }  # fmt: skip


def run(name: str, variants: dict, notes, vel: float = 0.5, workers: int = 10,
        up_c: float = 900.0, up_s: float = 1.5) -> list[dict]:  # fmt: skip
    jobs = [(n, vel, k, v, up_c, up_s) for k, v in variants.items() for n in notes]
    with ProcessPoolExecutor(workers) as ex:
        got = list(ex.map(_job, jobs, chunksize=1))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"hold_{name}.json").write_text(json.dumps(got, indent=0), encoding="utf-8",
                                           newline="\n")  # fmt: skip
    print(f"{'variant':28s} {'note':4s} base c  rms Pa  a mm   holds to   goes to   ends")
    for r in got:
        print(f"{r['variant']:28s} {r['note']:4s} {r['base_c']!s:>6} {r['base_rms']!s:>7} "
              f"{r['a_max_mm']:5.2f} {r['holds_to_c']!s:>8} {r['goes_to_c']!s:>9} "
              f"{r['ends_c']!s:>6}", flush=True)  # fmt: skip
    return got


SETS = {
    # one dial at a time around the lip as played
    "dials": {
        "as played": {},
        "no floor": {"floor": 0.0},
        "floor 9": {"floor": 9.0},
        "q 8": {"lip": {"q": 8.0}},
        "q 16": {"lip": {"q": 16.0}},
        "q 2": {"lip": {"q": 2.0}},
        "q_swing 4": {"lip": {"q_swing": 4.0}},
        "q_swing 8": {"lip": {"q_swing": 8.0}},
        "q_swing 1": {"lip": {"q_swing": 1.0}},
        "swing 0.68": {"lip": {"swing_ratio": 0.682}},
        "swing 0.8": {"lip": {"swing_ratio": 0.8}},
        "swing 0.9": {"lip": {"swing_ratio": 0.9}},
        "swing 0.45": {"lip": {"swing_ratio": 0.45}},
        "lever 0": {"lip": {"lever": 0.0}},
        "lever 1": {"lip": {"lever": 1.0}},
        "swing_open 0.5": {"lip": {"swing_open": 0.5}},
        "swing_open 1.5": {"lip": {"swing_open": 1.5}},
        "thick 1 mm": {"lip": {"thick_m": 1e-3}},
        "thick 4 mm": {"lip": {"thick_m": 4e-3}},
        "sweep 0": {"lip": {"swing_sweep_m": 0.0}},
        "sweep 8 mm": {"lip": {"swing_sweep_m": 8e-3}},
        "width 20 mm": {"lip": {"width_m": 20e-3}},
        "width 12 mm": {"lip": {"width_m": 12e-3}},
        "smooth 0.3 mm": {"lip": {"smooth_m": 0.3e-3}},
        "smooth 1.5 mm": {"lip": {"smooth_m": 1.5e-3}},
        "offset -0.2 mm": {"lip": {"h_offset_m": -0.2e-3}},
        "offset -0.5 mm": {"lip": {"h_offset_m": -0.5e-3}},
        "offset +0.2 mm": {"lip": {"h_offset_m": 0.2e-3}},
        "breath 0.5": {"breath": 0.5},
        "breath 0.25": {"breath": 0.25},
        "breath 2": {"breath": 2.0},
        "q_closed 0": {"lip": {"q_closed": 0.0}},
        "contact 10": {"lip": {"contact_k": 10.0}},
    },
}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("set", choices=sorted(SETS))
    ap.add_argument("--notes", default="D3,A#3")
    ap.add_argument("--vel", type=float, default=0.5)
    ap.add_argument("--workers", type=int, default=10)
    a = ap.parse_args()
    run(a.set, SETS[a.set], a.notes.split(","), a.vel, a.workers)


if __name__ == "__main__":
    main()
