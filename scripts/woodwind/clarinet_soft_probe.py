# ruff: noqa: E501  (the tables' prints and sources)
"""The clarinet's soft end, probed (2026-12-16; docs/woodwind/CLARINET_RANGE_HANDOFF.md).

Three cheap checks on today's clarinet and player (``cp.UNEVEN``: the written dynamic, not evened),
no engine change:

- ``table``: per note, the loudness table's softest steady point against the breath law's pp / mf /
  ff / fff (radiated level, dB; ``config/woodwind/clarinet_loudness.json``).
- ``ramp``: a pp note, then the breath backed off slowly (to ``--end`` of pp's over 4 s): how soft
  it goes before it stops.
- ``hold``: a pp start, then the breath stepped down to a share of pp's over 0.5 s and held 3 s: the
  settled level (dB re pp's) and pitch (cents re pp's), or the note's death.

Found on 2026-12-16: a pp start backed off 2-4 % settles 5-10 dB under pp, within 2 c; 6 % dies.
"""

from __future__ import annotations

import argparse

import numpy as np

from tutti.woodwind import air, loudness
from tutti.woodwind import clarinet as cl
from tutti.woodwind import clarinet_player as cp

FS = air.FS_SIM


def table() -> None:
    t = loudness.clarinet_table()
    rows = []
    for midi in sorted(t):
        g, lv = np.asarray(t[midi][0]), np.asarray(t[midi][1])
        at = {
            v: float(np.interp(loudness.clarinet_players_gamma(midi, v), g, lv))
            for v in (0, 0.25, 0.85, 1.0)
        }
        pp_kpa = loudness.clarinet_players_gamma(midi, 0) * air.REED_CLOSING_PA / 1e3
        lo_kpa = g[0] * air.REED_CLOSING_PA / 1e3
        rows.append((midi, lv[0], lo_kpa, at[0], pp_kpa, at[0.25], at[0.85], at[1.0]))
    print("midi  softest(dB @kPa)  pp(dB @kPa)   mf    ff   fff | pp-ff  softest-ff  pp-softest")
    for m, lo, lok, pp, ppk, mf, ff, fff in rows:
        print(
            f"{m:4} {lo:6.1f} @{lok:4.2f}   {pp:6.1f} @{ppk:4.2f} {mf:6.1f} {ff:5.1f} {fff:5.1f}"
            f" | {ff - pp:5.1f} {ff - lo:7.1f} {pp - lo:9.1f}"
        )
    a, b, c = np.median([[r[6] - r[3], r[6] - r[1], r[3] - r[1]] for r in rows], axis=0)
    print(f"median pp-ff {a:.1f}  softest-ff {b:.1f}  pp-softest {c:.1f}")


def _pp_take(midi: int, seconds: float):
    perf = cp.controls([cp.Note(midi, 0.2, seconds, vel=0.0)], cp.UNEVEN, seed=1)
    mouth = perf.ctl.mouth_pa.copy()
    p0 = float(np.median(mouth[int(1.0 * FS) : int(1.5 * FS)]))
    return perf, mouth, p0


def ramp(notes: list[int], end: float) -> None:
    hold, span = 1.6, 4.0  # s at pp, s of the ramp
    geo = cl.tune(verbose=False)
    for midi in notes:
        perf, mouth, p0 = _pp_take(midi, 7.0)
        t = np.arange(len(mouth)) / FS
        f = np.clip((t - hold) / span, 0, 1)
        a = int(hold * FS)
        mouth[a:] = np.minimum(mouth[a:], (p0 * (1 - (1 - end) * f))[a:])
        out = cl.simulate(geo, cl.Controls(mouth, perf.ctl.tongue, perf.ctl.hole_area_m2))
        x = np.asarray(out["radiated"], float)
        w = int(0.1 * FS)
        rms = np.sqrt(np.convolve(x**2, np.ones(w) / w, "same"))
        ref = float(np.median(rms[int(1.0 * FS) : int(1.5 * FS)]))
        cells = []
        for ts in np.arange(1.5, hold + span + 0.01, 0.5):
            k = int(ts * FS)
            cells.append(f"{mouth[k] / 1e3:4.2f}kPa {20 * np.log10(rms[k] / ref + 1e-9):6.1f}")
        print(f"{midi:4} pp {p0 / 1e3:.2f} kPa | " + " | ".join(cells), flush=True)


def _period_hz(x: np.ndarray, midi: int) -> float:
    f0 = 440 * 2 ** ((midi - 69) / 12)
    z = np.flatnonzero((x[:-1] <= 0) & (x[1:] > 0))
    if len(z) < 10:
        return float("nan")
    fr = z + (-x[z]) / (x[z + 1] - x[z])  # sub-sample crossings
    hz = FS / np.median(np.diff(fr))
    return hz if 0.7 * f0 < hz < 1.4 * f0 else float("nan")


def hold(notes: list[int], shares: list[float]) -> None:
    geo = cl.tune(verbose=False)
    for midi in notes:
        cells = []
        for share in shares:
            perf, mouth, p0 = _pp_take(midi, 5.6)
            t = np.arange(len(mouth)) / FS
            f = np.clip((t - 1.6) / 0.5, 0, 1)
            mouth = np.where(t > 1.6, np.minimum(mouth, p0 * (1 - (1 - share) * f)), mouth)
            out = cl.simulate(geo, cl.Controls(mouth, perf.ctl.tongue, perf.ctl.hole_area_m2))
            x = np.asarray(out["mouthpiece"], float)
            r = np.asarray(out["radiated"], float)
            a0, a1 = int(1.0 * FS), int(1.5 * FS)  # pp
            b0, b1 = int(4.6 * FS), int(5.4 * FS)  # settled, 2.5 s after the step
            lv = 20 * np.log10(np.std(r[b0:b1]) / np.std(r[a0:a1]) + 1e-12)
            c = 1200 * np.log2(_period_hz(x[b0:b1], midi) / _period_hz(x[a0:a1], midi))
            cells.append(f"x{share:.2f} {share * p0 / 1e3:4.2f}kPa {lv:6.1f} dB {c:+5.0f} c")
        print(f"{midi:4} pp {p0 / 1e3:.2f} kPa | " + " | ".join(cells), flush=True)


# --- the settle, measured for the player (step 1 of the handoff) --------------------------------
#
# A take: a tongued pp note (``cp.UNEVEN``, velocity 0) from ``ONSET_S``, ``length_s`` long; from
# ``hold_s`` after its beat the breath eases (a raised cosine, ``settle_s``) to ``share`` of its own
# and stays there to the note's end. Judged against the same seed's plain pp take over the same
# window (from the settle's end + ``JUDGE_AFTER_S`` to the key's release - 0.05 s), as a whole
# note: its level (dB re pp), death (a 20 ms frame more than ``DEATH_DB`` under the window's
# median, anywhere from the settle's start), its pitch per 0.1 s frame (cents re the pp take's;
# a frame out of the note's register, or more than ``FLIP_C`` off, is a flip).

ONSET_S = 0.2
JUDGE_AFTER_S = 0.15  # design: the settle's own transient let pass
DEATH_DB = 10.0  # design: a dip this deep inside a held note is heard as a break
FLIP_C = 50.0  # design: off the note by a quarter tone is another regime, not a wobble


def _out():
    from tutti.core.common import REPO

    return REPO / "reports" / "woodwind" / "clarinet" / "settle"


def _frames_db(x: np.ndarray, a: int, b: int, w: int) -> np.ndarray:
    seg = x[a:b]
    k = seg.size // w
    return 10 * np.log10(np.mean(seg[: k * w].reshape(k, w) ** 2, axis=1) + 1e-30)


def _pitch_frames(x: np.ndarray, midi: int, a: int, b: int) -> np.ndarray:
    w = int(0.1 * FS)
    return np.array([_period_hz(x[i : i + w], midi) for i in range(a, b - w + 1, w)])


def settle_take(job: tuple) -> dict:
    """One take (``job``: midi, share, seed, length_s, hold_s, settle_s); share 1 is pp itself."""
    midi, share, seed, length_s, hold_s, settle_s = job
    geo = cl.tune(verbose=False)
    perf = cp.controls([cp.Note(midi, ONSET_S, length_s, vel=0.0)], cp.UNEVEN, seed=seed)
    mouth = perf.ctl.mouth_pa
    t0 = ONSET_S + hold_s
    if share != 1.0:
        g = air._Track(mouth.size, 1.0)
        g.ramp(t0, settle_s, share)
        mouth = mouth * g.a
    out = cl.simulate(geo, cl.Controls(mouth, perf.ctl.tongue, perf.ctl.hole_area_m2))
    x = np.asarray(out["mouthpiece"], float)
    r = np.asarray(out["radiated"], float)
    off = perf.keys[0][1]
    a = int((t0 + settle_s + JUDGE_AFTER_S) * FS)
    b = int((off - 0.05) * FS)
    lv = _frames_db(r, int(t0 * FS), b, int(0.02 * FS))
    held = _frames_db(r, a, b, int(0.02 * FS))
    hz = _pitch_frames(x, midi, a, b)
    return {
        "job": list(job),
        "level_db": float(10 * np.log10(np.mean(r[a:b] ** 2) + 1e-30)),
        "min_frame_db": float(lv.min() - np.median(held)),
        "hz": [None if not np.isfinite(h) else float(h) for h in hz],
    }


def _judge(take: dict, ref: dict, midi: int) -> dict:
    f_ref = np.nanmedian(np.array([np.nan if h is None else h for h in ref["hz"]], float))
    hz = np.array([np.nan if h is None else h for h in take["hz"]], float)
    c = 1200 * np.log2(hz / f_ref)
    et = 1200 * np.log2(f_ref / (440 * 2 ** ((midi - 69) / 12)))
    dead = take["min_frame_db"] < -DEATH_DB or take["level_db"] < ref["level_db"] - 40
    flip = bool(np.any(~np.isfinite(c)) or np.any(np.abs(c) > FLIP_C))
    med = float(np.nanmedian(c)) if np.any(np.isfinite(c)) else float("nan")
    return {
        "level_db": round(take["level_db"] - ref["level_db"], 2),
        "cents": round(med, 1),
        "spread_c": round(float(np.nanmax(c) - np.nanmin(c)), 1)
        if np.any(np.isfinite(c))
        else None,
        "pp_cents_et": round(float(et), 1),
        "dead": bool(dead),
        "flip": flip,
    }


def _run(jobs: list[tuple], workers: int) -> dict[tuple, dict]:
    from concurrent.futures import ProcessPoolExecutor

    cl.tune(verbose=False)  # the cached tuning, once, before the pool
    out = {}
    with ProcessPoolExecutor(workers) as pool:
        for k, res in enumerate(pool.map(settle_take, jobs, chunksize=1)):
            out[tuple(res["job"])] = res
            if (k + 1) % 50 == 0:
                print(f"  {k + 1} / {len(jobs)}", flush=True)
    return out


def _judged(jobs: list[tuple], got: dict[tuple, dict]) -> list[dict]:
    rows = []
    for j in jobs:
        if j[1] == 1.0:
            continue
        ref = got[(j[0], 1.0, *j[2:])]
        rows.append({"job": list(j), **_judge(got[j], ref, j[0])})
    return rows


def timing(notes: list[int], shares: list[float], workers: int) -> None:
    """How quickly a pp start can settle: three timings, one seed."""
    plans = [(0.1, 0.15), (0.2, 0.3), (0.4, 0.5)]
    jobs = [(m, s, 1, 2.5, h, st) for m in notes for h, st in plans for s in [1.0, *shares]]
    rows = _judged(jobs, _run(jobs, workers))
    for r in rows:
        m, s, _seed, _l, h, st = r["job"]
        print(f"{m:3} x{s:.3f} hold {h:.2f} settle {st:.2f} | {r['level_db']:6.1f} dB "
              f"{r['cents']:+6.1f} c spread {r['spread_c']} {'DEAD' if r['dead'] else ''}"
              f"{'FLIP' if r['flip'] else ''}")  # fmt: skip


# 0.5 % steps: the reach is a cliff (the timing pilot: 3 % under pp's breath is 4-14 dB, 5 % dies
# on most notes above the chalumeau)
SWEEP_SHARES = tuple(round(1 - 0.005 * k, 3) for k in range(1, 13)) + (0.93,)
SWEEP_SEEDS = (1, 2, 3)
SWEEP_LENGTHS_S = (1.5, 4.0)


def sweep(notes: list[int], hold_s: float, settle_s: float, workers: int) -> None:
    """Every note x ``SWEEP_SHARES`` x seeds x lengths -> reports/.../settle/sweep.json."""
    import json

    jobs = [
        (m, s, seed, ln, hold_s, settle_s)
        for m in notes
        for seed in SWEEP_SEEDS
        for ln in SWEEP_LENGTHS_S
        for s in (1.0, *SWEEP_SHARES)
    ]
    print(f"{len(jobs)} takes", flush=True)
    rows = _judged(jobs, _run(jobs, workers))
    out = _out()
    out.mkdir(parents=True, exist_ok=True)
    d = {
        "lower_vent": cl.lower_vent_tag(),
        "hold_s": hold_s,
        "settle_s": settle_s,
        "shares": list(SWEEP_SHARES),
        "seeds": list(SWEEP_SEEDS),
        "lengths_s": list(SWEEP_LENGTHS_S),
        "rows": rows,
    }
    (out / "sweep.json").write_text(json.dumps(d, indent=0) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {out / 'sweep.json'}")


IN_TUNE_C = 5.0  # the handoff's "within ~5 c" of the note's own pp pitch, every take
# design: the floor this many grid steps (0.5 % of the breath each) above the lowest held
MARGIN_STEPS = 1


def settle_table() -> None:
    """``sweep.json`` -> ``config/woodwind/clarinet_settle.json``: per note, the breath shares
    from pp's down to its floor (the lowest share at which it and every share above it held on
    every take: no death, no flip, within ``IN_TUNE_C`` of pp's pitch; then ``MARGIN_STEPS``
    above it), each with its settled level (dB re pp, the takes' median) and pitch (c re pp)."""
    import json

    d = json.loads((_out() / "sweep.json").read_text(encoding="utf-8"))
    if d["lower_vent"] != cl.lower_vent_tag():
        raise SystemExit("swept on another lower vent: sweep again")
    by: dict[int, dict[float, list[dict]]] = {}
    for r in d["rows"]:
        m, s = int(r["job"][0]), float(r["job"][1])
        by.setdefault(m, {}).setdefault(s, []).append(r)
    notes = {}
    print("midi  held to   floor  level  cents | lost at (dead/flip/out of tune of the takes)")
    for m in sorted(by):
        shares = sorted(by[m], reverse=True)
        ok = []
        lost = ""
        for s in shares:
            rs = by[m][s]
            bad = [r for r in rs if r["dead"] or r["flip"] or not abs(r["cents"]) <= IN_TUNE_C]
            if bad:
                lost = (f"x{s:.3f} {sum(r['dead'] for r in rs)}/{sum(r['flip'] for r in rs)}/"
                        f"{sum(not abs(r['cents']) <= IN_TUNE_C for r in rs)} of {len(rs)}")  # fmt: skip
                break
            ok.append(s)
        keep = ok[: max(len(ok) - MARGIN_STEPS, 0)]
        rows = [(1.0, 0.0, 0.0)] + [
            (s, float(np.median([r["level_db"] for r in by[m][s]])),
             float(np.median([r["cents"] for r in by[m][s]])))
            for s in keep
        ]  # fmt: skip
        lv = np.minimum.accumulate([r[1] for r in rows])  # softer with less breath
        notes[str(m)] = {
            "share": [r[0] for r in rows],
            "level_db": [round(float(x), 2) for x in lv],
            "cents": [round(r[2], 1) for r in rows],
        }
        low = ok[-1] if ok else 1.0
        print(f"{m:4}  x{low:.3f}  x{rows[-1][0]:.3f} {lv[-1]:6.1f} {rows[-1][2]:+6.1f} | {lost}")
    reach = np.array([v["level_db"][-1] for v in notes.values()])
    print(
        f"reach under pp: median {np.median(reach):.1f} dB, least {reach.max():.1f}, most {reach.min():.1f}"
    )
    path = loudness.CONFIG / "clarinet_settle.json"
    path.write_text(
        json.dumps(
            {
                "lower_vent": d["lower_vent"],
                "hold_s": d["hold_s"],
                "settle_s": d["settle_s"],
                "notes": notes,
                "source": "scripts/woodwind/clarinet_soft_probe.py sweep + settle-table: per note, a "
                "tongued pp start (clarinet_player.UNEVEN) whose breath eases to a share of pp's "
                f"{d['hold_s']:g} s after the beat over {d['settle_s']:g} s, on seeds "
                f"{d['seeds']} held {d['lengths_s']} s (reports/woodwind/clarinet/settle/sweep.json); "
                f"each share's settled level (dB re pp, median) and pitch (c re pp), down to the "
                f"floor: the lowest share held on every take (no death, no flip, within "
                f"{IN_TUNE_C:g} c), {MARGIN_STEPS} step of 0.5 % above it (design)",
            },
            indent=1,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"wrote {path}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("table")
    sub.add_parser("settle-table")
    ti = sub.add_parser("timing")
    ti.add_argument("--notes", type=int, nargs="+", default=[50, 57, 64, 67, 70, 74, 79, 82])
    ti.add_argument("--shares", type=float, nargs="+", default=[0.97, 0.95, 0.93])
    ti.add_argument("--workers", type=int, default=14)
    sw = sub.add_parser("sweep")
    sw.add_argument("--notes", type=int, nargs="+", default=list(range(50, 83)))
    sw.add_argument("--hold", type=float, default=0.12)
    sw.add_argument("--settle", type=float, default=0.2)
    sw.add_argument("--workers", type=int, default=14)
    r = sub.add_parser("ramp")
    r.add_argument("--notes", type=int, nargs="+", default=[50, 57, 64, 67, 70, 74, 79])
    r.add_argument("--end", type=float, default=0.6, help="the breath's end, a share of pp's")
    h = sub.add_parser("hold")
    h.add_argument("--notes", type=int, nargs="+", default=[50, 64, 70, 79])
    h.add_argument("--shares", type=float, nargs="+", default=[0.98, 0.96, 0.94, 0.92])
    a = ap.parse_args()
    if a.cmd == "table":
        table()
    elif a.cmd == "settle-table":
        settle_table()
    elif a.cmd == "timing":
        timing(a.notes, a.shares, a.workers)
    elif a.cmd == "sweep":
        sweep(a.notes, a.hold, a.settle, a.workers)
    elif a.cmd == "ramp":
        ramp(a.notes, a.end)
    else:
        hold(a.notes, a.shares)


if __name__ == "__main__":
    main()
