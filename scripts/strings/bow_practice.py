"""A weighted start on the low strings: the start's force set from the bow's acceleration
(docs/strings/BOWING_RANGE_PLAN.md "Starts").

``bow_starts.py``'s diagrams show a band of clean starts in the model where the start's force
rises with the bow's acceleration, string by string as Guettler's rule says (the force for an
acceleration ~ Z / (f0 beta); Guettler 2002; on the cello's G the band lies where Lampis et al.
2024 measured it on a real cello's G, Acta Acustica 8, 44, Figs. 6 and 9). The player starts a
note at the note's own force, which on the low strings is under the band (several slips a
period). Here the start is a player's from the string with weight: the bow set on the string at

    F_start = max(F_note, k F_note + c a Z / (f0 beta))

then moved off at an even acceleration ``a`` and the force eased to the note's once the bow is
at speed (Guettler's "soft tones with short buildup": a high force first, quickly reduced).
``c`` and ``k`` are design, scanned here; ``a`` is the player's own times a factor.

    uv run python scripts/strings/bow_practice.py grid --inst cello
    uv run python scripts/strings/bow_practice.py report --inst cello
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from contextlib import contextmanager
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bow_starts as st  # noqa: E402
import bow_study as bs  # noqa: E402

FS = 96_000
OUT = bs.OUT / "starts"


def impedance(inst: str, string: int) -> float:
    return float(bs.module(inst).impedances()[string])


@contextmanager
def plain_starts(inst: str, plain: bool):
    """The instrument's player without its start per string (the bass's ``START_STRING``: a light,
    fast start on the E and A): every string starts at the note's force and ``ATTACK_ACCEL``."""
    m = bs.module(inst)
    prof = getattr(m, "PROFILE", None)
    if not plain or prof is None or prof.get("START_STRING") is None:
        yield
        return
    saved = prof["START_STRING"]
    prof["START_STRING"] = None
    try:
        yield
    finally:
        prof["START_STRING"] = saved


def has_start_string(inst: str) -> bool:
    prof = getattr(bs.module(inst), "PROFILE", None)
    return prof is not None and prof.get("START_STRING") is not None


def own_start(
    inst: str, string: int, midi: int, vel: float, seed: int, seconds: float, plain: bool = False
) -> dict:
    """The player's own start: the note's force as the bow moves off, its acceleration over the
    ramp's first half, its place at speed, the note's Z / (f0 beta)."""
    job = st.Start(inst, string, midi, vel, seed, seconds=seconds)
    with plain_starts(inst, plain):
        ctl, f0, info = st.controls(job)
    v = np.abs(ctl.bow_v_m_s)
    i_on = int(info["t_on"] * FS)
    i_half = i_on + int(np.argmax(v[i_on:] >= 0.5 * info["v_hold"]))
    a = 0.5 * info["v_hold"] / max((i_half - i_on) / FS, 1e-4)
    hold = slice(int((seconds - 1.0) * FS), int((seconds - 0.4) * FS))
    x = float(np.median(ctl.bow_x_m[hold]))
    m = bs.module(inst)
    speaking = m.LENGTH_M * 2 ** (-(midi - bs.open_midi(inst)[string]) / 12)
    beta = x / speaking
    return {
        "force_n": float(ctl.bow_force_n[i_on + 1, string]),
        "accel": a,
        "beta": beta,
        "zr": impedance(inst, string) / (f0 * beta),
    }


def weighted(base: st.Start, own: dict, a_x: float, c: float, k: float) -> tuple[st.Start, dict]:
    """``base`` with the weighted start: the acceleration ``a_x`` times the player's own, the
    start's force from the rule."""
    a = a_x * own["accel"]
    f_start = max(own["force_n"], k * own["force_n"] + c * a * own["zr"])
    fx = f_start / own["force_n"]
    return replace(base, accel=round(a, 4), force0_x=round(fx, 4)), {"f_start": f_start, "a": a}


def _run(job_meta: tuple[st.Start, dict]) -> dict:
    job, meta = job_meta
    with plain_starts(job.inst, bool(meta.get("plain"))):
        ctl, f0, info = st.controls(job)
    out = st.simulate(job, ctl)
    r = {k: (repr(v) if k == "patch" else v) for k, v in asdict(job).items()}
    r["accel_m_s2"] = round(info["accel"], 3)
    r.update(st.read_start(out, ctl, job.string, f0, info["t_on"], job.seconds))
    r.update(meta)
    return r


NOTES = (0, 3, 7)  # semitones above each open string
VELS = (0.2, 0.5, 0.7)
SEEDS = (1, 2)
A_X = (1.0, 2.0)
# where the player has a start per string (the bass: 4 m/s^2 without it): 1, 2, 4, 8 m/s^2
A_X_PLAIN = (0.25, 0.5, 1.0, 2.0)
C = (6.0, 11.0, 16.0, 24.0)
K = 0.7


def grid(args) -> None:
    from concurrent.futures import ProcessPoolExecutor

    om = bs.open_midi(args.inst)
    plain = has_start_string(args.inst)
    a_xs = A_X_PLAIN if plain else A_X
    jobs = []
    for s in range(4):
        for d in NOTES:
            for vel in VELS:
                for seed in SEEDS:
                    base = st.Start(args.inst, s, om[s] + d, vel, seed, seconds=2.0)
                    own = own_start(args.inst, s, om[s] + d, vel, seed, 2.0, plain)
                    meta = {"variant": "today", "a_x": None, "c": None,
                            "own_accel": own["accel"], "own_force": own["force_n"],
                            "zr": own["zr"], "beta": own["beta"]}  # fmt: skip
                    jobs.append((base, meta))
                    for a_x in a_xs:
                        for c in args.c:
                            job, w = weighted(base, own, a_x, c, K)
                            jobs.append((job, {**meta, "variant": f"a{a_x}_c{c:g}", "a_x": a_x,
                                               "c": c, "plain": plain, **w}))  # fmt: skip
    rows = []
    with ProcessPoolExecutor(args.workers) as ex:
        for i, r in enumerate(ex.map(_run, jobs, chunksize=1)):
            rows.append(r)
            if i % 200 == 0:
                print(i, len(jobs), r["string"], r["midi"], r["variant"], r["kind"], flush=True)
    path = OUT / f"practice_{args.inst}.json"
    path.write_text(json.dumps(rows), encoding="utf-8", newline="\n")


def report(args) -> None:
    rows = json.loads((OUT / f"practice_{args.inst}.json").read_text(encoding="utf-8"))
    by = defaultdict(list)
    for r in rows:
        by[(r["string"], r["vel"], r["variant"])].append(r)
    a_xs = sorted({r["a_x"] for r in rows if r["a_x"] is not None})
    cs = sorted({r["c"] for r in rows if r["c"] is not None})
    variants = ["today"] + [f"a{a}_c{c:g}" for a in a_xs for c in cs]

    def med(rs, key, bad=99.0):
        v = [bad if r.get(key) is None else r[key] for r in rs]
        return float(np.median(v))

    for s in range(4):
        for vel in VELS:
            t = by[(s, vel, "today")]
            print(f"\n{args.inst} string {s} vel {vel}: the player's own {med(t, 'own_accel'):.2f} "
                  f"m/s2 at {med(t, 'own_force'):.2f} N (median of {len(t)} starts)")  # fmt: skip
            print("  variant      start N  periods before  ok<=5  speak ms  over dB  early harm"
                  "  held off %  held ok")  # fmt: skip
            for v in variants:
                rs = by[(s, vel, v)]
                if not rs:
                    continue
                ok = sum(r["pre_periods"] is not None and r["pre_periods"] <= 5 for r in rs)
                held = sum(bs.clean(r) for r in rs)
                fs_ = med(rs, "f_start") if v != "today" else med(rs, "own_force")
                print(f"  {v:11s} {fs_:7.2f} {med(rs, 'pre_periods'):12.1f}   {ok:2d}/{len(rs):2d} "
                      f"{med(rs, 'speak_ms', 999):8.0f} {med(rs, 'over_db'):7.1f} "
                      f"{med(rs, 'early_harm', 0):10.2f} {100 * med(rs, 'off_sound'):9.2f} "
                      f"  {held:2d}/{len(rs):2d}")  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("study", choices=("grid", "report"))
    ap.add_argument("--inst", required=True, choices=("violin", "viola", "cello", "bass"))
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--c", default=",".join(f"{c:g}" for c in C), help="the rule's c values")
    args = ap.parse_args()
    args.c = tuple(float(x) for x in args.c.split(","))
    {"grid": grid, "report": report}[args.study](args)


if __name__ == "__main__":
    sys.exit(main())
