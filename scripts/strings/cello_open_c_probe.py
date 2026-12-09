"""The open C's start from rest (the user: "a bit slow to speak"; docs/strings/CELLO_PLAN.md "The body
and its radiation, session 7").

On the new body the open C starts in multiple slipping (1.4-1.6 slips a period) for 0.35-0.41 s, the
other open strings settle in 0.05-0.08 s (``fable_cello_onsets.py v0 --take open_strings``): too
little force for the bow's acceleration (Guettler). W18's cellist: C 1.8 N on average (W18 sec.
7.1.2), the player's map gives the open C 1.58 N at mf.

The open C alone (1.5 s, from rest, natural, no vibrato), seeds 1-6, pp / mf / f, under variants: the
C's force scaled after the plan (``force``), the attack's acceleration scaled (``accel``). Per note:
the time to Helmholtz (six slips a period apart within 10 %, as ``fable_cello_onsets``), the slips
per period before it, the pitch held after 0.35 s (cents re the open C).

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_open_c_probe.py \
        [--variants base f115 ...] [--workers 12]
-> cache/strings/cello/open_c_probe.json
"""

from __future__ import annotations

import argparse
import json
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "cache" / "strings" / "cello" / "open_c_probe.json"
VARIANTS = {
    "base": {},
    "f115": {"force": 1.15},  # W18's C: 1.8 / 1.58
    "f13": {"force": 1.3},
    "f15": {"force": 1.5},
    "acc05": {"accel": 0.5},
    "acc2": {"accel": 2.0},
    "f115_acc05": {"force": 1.15, "accel": 0.5},
}
VELS = {"pp": 0.2, "mf": 0.5, "f": 0.8}
SEEDS = range(1, 7)


def _one(job: tuple[str, str, int]) -> dict:
    name, dyn, seed = job
    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    v = VARIANTS[name]
    if "accel" in v:
        ce.PROFILE["ATTACK_ACCEL"] = tuple(
            (x, a * v["accel"]) for x, a in ce.PROFILE["ATTACK_ACCEL"]
        )
    fs = en.FS_SIM
    t0, t1, f0 = 0.2, 1.7, 440 * 2 ** ((36 - 69) / 12)
    ev = [Event(t0, 36, True, VELS[dyn]), Event(t1, 36, False)]
    ctl, _ = ce.perform_plan(ev, 1.9, seed=seed, natural=True, vibrato=False, only_string=0)
    if "force" in v:
        ctl.bow_force_n[:, 0] *= v["force"]
    out = ce.simulate(ctl)
    i0, i1 = int(t0 * fs), int(t1 * fs)
    sgn = np.sign(ctl.bow_v_m_s[i0:i1])
    vb0 = float(np.median(np.abs(ctl.bow_v_m_s[i0:i1])))
    st = ce.slip_starts(out["slip"][i0:i1, 0] * sgn, vb0)
    ok = np.abs(np.diff(st) / (fs / f0) - 1) < 0.1 if st.size > 7 else np.zeros(0, bool)
    first = next((i for i in range(ok.size - 5) if ok[i : i + 6].all()), None)
    on = st[first] / fs if first is not None else None
    end = (t1 - t0) if on is None else on
    per = float(np.sum(st < end * fs) / max(end * f0, 1e-9)) if end > 1.5 / f0 else float("nan")
    a = int((t0 + 0.35) * fs)
    dv = out["slip"][a:i1, 0] * np.sign(ctl.bow_v_m_s[a:i1])
    sl = ce.slip_starts(dv, float(np.median(np.abs(ctl.bow_v_m_s[a:i1]))))
    cents = 1200 * float(np.log2(fs / np.median(np.diff(sl)) / f0)) if sl.size > 4 else float("nan")
    return {"v": name, "dyn": dyn, "seed": seed, "onset_s": None if on is None else round(on, 3),
            "slips_per_period_before": None if not np.isfinite(per) else round(per, 2),
            "cents": None if not np.isfinite(cents) else round(cents, 1),
            "force_n": round(float(np.median(ctl.bow_force_n[i0:i1, 0])), 2),
            "motion": ce.classify_motion(dv, f0, float(np.median(np.abs(ctl.bow_v_m_s[a:i1]))), fs)}  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variants", nargs="+", default=list(VARIANTS))
    ap.add_argument("--workers", type=int, default=int(os.environ.get("CELLO_WORKERS", "12")))
    ap.add_argument("--redo", action="store_true")
    a = ap.parse_args()
    have = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() and not a.redo else {}
    jobs = [
        (v, d, s) for v in a.variants for d in VELS for s in SEEDS if f"{v}:{d}:{s}" not in have
    ]
    if jobs:
        with ProcessPoolExecutor(a.workers, max_tasks_per_child=1) as ex:  # variants stick
            for r in ex.map(_one, jobs):
                have[f"{r['v']}:{r['dyn']}:{r['seed']}"] = r
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(have, indent=1), encoding="utf-8", newline="\n")
    for v in a.variants:
        for d in VELS:
            rs = [have[f"{v}:{d}:{s}"] for s in SEEDS]
            on = [r["onset_s"] if r["onset_s"] is not None else 1.5 for r in rs]
            print(f"{v:11s} {d:2s} onset median {np.median(on):.3f} s max {max(on):.3f} | slips/period "
                  f"{np.nanmedian([r['slips_per_period_before'] or np.nan for r in rs]):.2f} | cents "
                  f"{[r['cents'] for r in rs]} | {rs[0]['force_n']} N | "
                  f"{sum(r['motion'] == 'helmholtz' for r in rs)}/6 Helmholtz")  # fmt: skip


if __name__ == "__main__":
    main()
