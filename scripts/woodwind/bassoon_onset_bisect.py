"""The onset's boundary by bisection (OPEN A10; the user, 2026-12-10: "Find the boundary and keep
splitting the difference until you get something soft").

Every earlier deep-reed onset sweep stepped the breath 0.2 kPa (0.02 kPa on main's E2 / A#1 in
B-072, 0.05 in B-173), each run 1.5 s from a tongued attack. Here, per case (a test tube's spec or
main, and a note):

- the breath rises gently (``bassoon_b3.attack``'s 'breath': 30 ms, no tongue: the tongue's kick
  can throw a bistable reed onto its loud branch) and is held ``dur`` s;
- the swing's envelope is kept (the mouthpiece pressure high-passed at f0 / 2, its rms per 20 ms
  re the breath), so a run reads as decaying, growing or settled, and the growth rate in the
  small-swing (linear) regime crosses zero at the threshold;
- k-section: each round runs ``n`` breaths evenly inside the bracket [the highest that decays,
  the lowest that grows or sounds], one per core, so a round shrinks it n + 1 times;
- optionally a slow falling ramp from the loud side through the bracket (``--ramp``): a direct
  (supercritical) onset shrinks its swing to zero at the threshold, an inverse one falls off a
  cliff below it.

Soft means a settled swing small against the breath: the jumps so far land at pr_rms / pm
0.52-1.7.

    uv run python scripts/woodwind/bassoon_onset_bisect.py --case t0:C3 --lo 0.95 --hi 1.25 \
        --n 13 --rounds 3 --ramp 1.4,0.9,5 --jobs 14

Writes reports/woodwind/bassoon/onset_bisect/bisect.json (key the case).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

OUT = ROOT / "reports/woodwind/bassoon/onset_bisect"
WIN_S = 0.02  # the envelope's window
END_WINDOWS = 6  # dropped at the end: the trace's last ~0.1 s carries an edge artifact (+660 dB/s)
SETTLE_DB_S = 1.0  # |slope| under this over the last 0.5 s: settled (settled runs: +-0.2)
QUIET_DB = -60.0  # re the breath: under this the swing is the linear regime's
SOFT = 0.2  # pr_rms / pm under this, settled: soft


def envelope(x: np.ndarray, fs: float, f0: float) -> np.ndarray:
    """The swing's rms per WIN_S window (high-passed at f0 / 2: the breath's own settling out)."""
    from scipy import signal

    sos = signal.butter(2, 0.5 * f0, "highpass", fs=fs, output="sos")
    y = signal.sosfiltfilt(sos, np.asarray(x, float))
    n = int(WIN_S * fs)
    k = y.size // n
    return np.sqrt(np.mean(y[: k * n].reshape(k, n) ** 2, axis=1))


def _slope(t: np.ndarray, db: np.ndarray) -> float | None:
    return float(np.polyfit(t, db, 1)[0]) if t.size >= 5 else None


def run_one(args: tuple) -> dict:
    """One run: ('step', case, pm_pa, dur_s) or ('ramp', case, p_hi_pa, p_lo_pa, fall_s)."""
    kind, case = args[0], args[1]
    tube, note = case.split(":")
    import bassoon_b3 as b3
    import bassoon_shell_onset as so
    import bassoon_shell_play as sp

    from tutti.woodwind import bassoon as bn

    opts = args[-1] if isinstance(args[-1], dict) else {}  # {"audio": True}: keep the radiated
    if kind == "step":
        pm_pa, dur_s = args[2], args[3]
        pts = [(0.0, pm_pa), (dur_s, pm_pa)]
    elif kind == "ramp":
        p_hi, p_lo, fall_s = args[2], args[3], args[4]
        pm_pa, dur_s = p_hi, 0.4 + fall_s + 0.3
        pts = [(0.0, p_hi), (0.4, p_hi), (0.4 + fall_s, p_lo), (dur_s, p_lo)]
    else:  # 'path': (t s, breath Pa) points, linear between
        pts = [(float(a), float(b)) for a, b in args[2]]
        pm_pa, dur_s = max(b for _, b in pts), pts[-1][0]
    ts_, ps_ = np.array(pts, float).T

    def mouth(t: np.ndarray) -> np.ndarray:
        return np.clip(t / b3.RISE_S, 0.0, 1.0) * np.interp(t, ts_, ps_)

    from tutti.woodwind import bassoon_reed as br

    saved = (b3.main_bassoon, bn.hole_fractions, b3.breath_pa, b3.play, b3.attack)
    saved_veq = br.GROTHE_VEQ_M3
    play_kw = {}
    if tube.startswith("design-"):  # a designed bore (bassoon_bore_design.py), main's holes
        import bassoon_bore_design as bd

        designed = bd.designed_body(tube[len("design-") :])
        b3.main_bassoon = lambda: designed
    elif tube == "tuned" or tube.startswith("lip-"):
        # the tuned instrument's passive side (config/woodwind/bassoon_tuned.json, B-164 / B-170):
        # its tube, key map, fingerings and covers, its reed seat (Veq) and the closed chimneys it
        # was fitted with. The reed and the embouchure stay the caller's. 'lip-<name>': the same
        # with the spec of reports/woodwind/bassoon/lip_follow/tubes/lip-<name>.json (the tube
        # refitted to the damped lip's played pitch, bassoon_lip_tune.py).
        from tutti.woodwind import bassoon_tuned as btd

        if tube == "tuned":
            spec = btd.load()["spec"]
        else:
            path = ROOT / "reports/woodwind/bassoon/lip_follow/tubes" / f"{tube}.json"
            spec = json.loads(path.read_text(encoding="utf-8"))["spec"]
        tuned = btd.body_from_spec(spec)
        b3.main_bassoon = lambda: tuned

        def tuned_fractions(n, *_a, **_k):
            bn.hole_fractions = saved[1]  # btd.fractions calls it for an unchanged fingering
            try:
                return btd.fractions(n, spec)
            finally:
                bn.hole_fractions = tuned_fractions

        bn.hole_fractions = tuned_fractions
        if tuned.veq_m3 is not None:
            br.GROTHE_VEQ_M3 = tuned.veq_m3  # sp.one's lump reads it (this worker, restored below)
        play_kw["chimneys"] = True
    elif tube != "main":
        import bassoon_test_tubes as tt

        from tutti.woodwind.bassoon_design import main_bassoon

        lengths = json.loads((tt.OUT / "test_tubes.json").read_text(encoding="utf-8"))["tubes"]
        length = next(r["length_m"] for r in lengths if r["spec"] == tube and r["note"] == note)
        body = tt._Body(tt.bore_of(tube, length), main_bassoon().reed_channel_m3())
        b3.main_bassoon = lambda: body
        bn.hole_fractions = lambda *_a, **_k: {}
    b3.breath_pa = lambda _m, _d, _p=pm_pa: _p
    if opts.get("tongue"):  # the tongue's kick (b3's tongued attack's tongue) under this breath
        b3.attack = lambda t, pm, _kind="breath": (mouth(t), saved[4](t, pm, "tongued")[1])
    else:
        b3.attack = lambda t, _pm, _kind="breath": (mouth(t), np.zeros(t.size))
    got = {}
    orig_play = saved[3]

    def play(*a, **k):
        k.update(dur_s=dur_s, **play_kw)
        got["r"] = orig_play(*a, **k)
        return got["r"]

    b3.play = play
    t0 = time.perf_counter()
    err = None
    row = {}
    try:
        row = sp.one((note, "pp", False, tuple(dict(so.SEAM, tag="bisect").items())))
    except Exception as exc:  # noqa: BLE001 (the analysis may fail on a silent run)
        err = repr(exc)
    finally:
        b3.main_bassoon, bn.hole_fractions, b3.breath_pa, b3.play, b3.attack = saved
        br.GROTHE_VEQ_M3 = saved_veq
    out = {"kind": kind, "case": case, "pm_pa": pm_pa, "dur_s": dur_s,
           "elapsed_s": time.perf_counter() - t0}  # fmt: skip
    if kind == "ramp":
        out.update(p_hi_pa=p_hi, p_lo_pa=p_lo, fall_s=fall_s)
    if kind == "path":
        out["path"] = pts
    if "r" not in got:
        out["error"] = err or "no run"
        return out
    r = got["r"]
    if opts.get("audio"):
        out["radiated"] = np.asarray(r["radiated"], np.float32)
        out["fs_rad"] = float(r["fs_trace"]) * b3.DEC / 2  # play's radiated: FS_SIM / 2
    fs = float(r["fs_trace"])
    env = envelope(r["mouthpiece"], fs, b3.hz(b3.midi(note)))[:-END_WINDOWS]
    t = (np.arange(env.size) + 0.5) * WIN_S
    breath = mouth(t)
    db = 20 * np.log10(env / np.maximum(breath, 1.0) + 1e-12)
    out["env_db"] = [round(float(v), 2) for v in db]
    out["breath_pa"] = [round(float(v), 2) for v in breath]
    if err:
        out["analysis_error"] = err
    for k in ("whole", "regimes", "cents", "open_min", "closed", "prms_over_pm", "above_1k_db"):
        out[k] = row.get(k)
    if kind == "step":
        t_end = t[-1] + 0.5 * WIN_S
        last = t > t_end - 0.5
        out["final_rel"] = float(np.mean(env[t > t_end - 0.3]) / pm_pa)
        out["slope_end_db_s"] = _slope(t[last], db[last])
        lin = (t > 0.15) & (db < QUIET_DB) & (db > -200.0)  # -240: exactly still
        out["slope_lin_db_s"] = _slope(t[lin], db[lin])
        # the slope per 0.25 s: accelerating growth (inverse) or slowing (direct)
        seg = [(a, a + 0.25) for a in np.arange(0.25, t_end - 0.24, 0.25)]
        out["slopes_db_s"] = [_slope(t[(t >= a) & (t < b)], db[(t >= a) & (t < b)]) for a, b in seg]
        out["state"] = state_of(out)
    return out


def state_of(r: dict) -> str:
    s, f = r["slope_end_db_s"], 20 * np.log10(r["final_rel"] + 1e-12)
    if f > QUIET_DB and s is not None and abs(s) < SETTLE_DB_S:
        return "settled"
    if f > -200.0 and s is not None and s > SETTLE_DB_S:  # -240: exactly still
        return "grows"
    return "decays"


def bracket(rows: list[dict], lo: float, hi: float) -> tuple[float, float, bool]:
    """[the highest decaying breath under the lowest growing / settled one, that one]; whether a
    decaying breath lies above a growing one (bistable, or the run too short)."""
    up = sorted(r["pm_pa"] for r in rows if r.get("state") in ("grows", "settled"))
    down = sorted(r["pm_pa"] for r in rows if r.get("state") == "decays")
    new_hi = up[0] if up else hi
    under = [p for p in down if p < new_hi]
    new_lo = under[-1] if under else lo
    return new_lo, new_hi, any(p > new_hi for p in down)


def show(rows: list[dict]) -> None:
    print("  pm Pa      state    final pr/pm  open_min  >1k dB  cents | slope lin / end dB/s"
          " | slopes per 0.25 s")  # fmt: skip

    def f(v, fmt):
        return format(v, fmt) if v is not None else " " * len(format(0.0, fmt))

    for r in sorted(rows, key=lambda r: r["pm_pa"]):
        if "error" in r:
            print(f"  {r['pm_pa']:8.2f}  ERROR {r['error'][:70]}")
            continue
        sl = " ".join("   -" if v is None else f"{v:+4.0f}" for v in r["slopes_db_s"])
        head = f"  {r['pm_pa']:8.2f}  {r['state']:8} {r['final_rel']:9.4f}"
        tone = f"{f(r['open_min'], '8.3f')}  {f(r['above_1k_db'], '+6.1f')}"
        tone += f" {f(r['cents'], '+6.0f')}"
        rate = f"{f(r['slope_lin_db_s'], '+6.1f')} / {f(r['slope_end_db_s'], '+6.1f')}"
        print(f"{head}  {tone} | {rate} | {sl}")


def show_ramp(r: dict) -> None:
    if "error" in r:
        print(f"  ramp ERROR {r['error'][:70]}")
        return
    print(f"  ramp {r['p_hi_pa']:.0f} -> {r['p_lo_pa']:.0f} Pa over {r['fall_s']:g} s: "
          "breath Pa, swing dB re breath (every 0.1 s)")  # fmt: skip
    db, br = r["env_db"], r["breath_pa"]
    for i in range(0, len(db), 5):
        print(f"    {i * WIN_S:5.2f} s  {br[i]:8.1f}  {db[i]:+7.1f}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--case", required=True,
                    help="tube:note; tube: a test tube, main, tuned or design-<name>")  # fmt: skip
    ap.add_argument("--lo", type=float, required=True, help="kPa, below the threshold")
    ap.add_argument("--hi", type=float, required=True, help="kPa, above it")
    ap.add_argument("--n", type=int, default=13, help="breaths per round")
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--dur", type=float, default=3.0, help="s, each step's run")
    ap.add_argument("--ramp", default=None, help="hi,lo,fall_s (kPa, kPa, s): with round 1")
    ap.add_argument(
        "--tongue",
        choices=["none", "ramp", "all"],
        default="none",
        help="start with the tongue's kick (to a bistable reed's loud branch)",
    )
    ap.add_argument("--key", default=None, help="bisect.json's key (default: the case)")
    ap.add_argument("--jobs", type=int, default=14)
    a = ap.parse_args()
    path = OUT / "bisect.json"
    lo, hi = a.lo * 1e3, a.hi * 1e3
    rounds = []
    t_all = time.perf_counter()
    step_opts = {"tongue": a.tongue == "all"}
    with ProcessPoolExecutor(max_workers=a.jobs) as ex:
        for k in range(a.rounds):
            pts = np.linspace(lo, hi, a.n + 2)[1:-1] if k else np.linspace(lo, hi, a.n)
            tasks = [("step", a.case, float(p), a.dur, step_opts) for p in pts if a.n > 0]
            if k == 0 and a.ramp:
                h, lw, fall = (float(v) for v in a.ramp.split(","))
                ramp_opts = {"tongue": a.tongue != "none"}
                tasks.append(("ramp", a.case, h * 1e3, lw * 1e3, fall, ramp_opts))
            t0 = time.perf_counter()
            rows = list(ex.map(run_one, tasks))
            steps = [r for r in rows if r["kind"] == "step"]
            print(f"{a.case} round {k + 1}: {lo:.2f}-{hi:.2f} Pa "
                  f"[{time.perf_counter() - t0:.0f} s]")  # fmt: skip
            show(steps)
            for r in rows:
                if r["kind"] == "ramp":
                    show_ramp(r)
            lo2, hi2, mixed = bracket([r for r in steps if "error" not in r], lo, hi)
            soft = [r for r in steps if r.get("state") == "settled" and r["final_rel"] < SOFT]
            rounds.append({"lo_pa": lo, "hi_pa": hi, "rows": rows, "next": [lo2, hi2],
                           "mixed": mixed, "soft": [r["pm_pa"] for r in soft]})  # fmt: skip
            note = "  (a decaying breath above it)" if mixed else ""
            if soft:
                note += "  SOFT at " + ", ".join(f"{r['pm_pa']:.2f}" for r in soft)
            print(f"  -> bracket {lo2:.3f}-{hi2:.3f} Pa{note}", flush=True)
            d = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
            d[a.key or a.case] = rounds
            OUT.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(d, default=float), encoding="utf-8", newline="\n")
            if (lo2, hi2) == (lo, hi) or hi2 - lo2 < 0.05:
                break
            lo, hi = lo2, hi2
    print(f"[{time.perf_counter() - t_all:.0f} s]")


if __name__ == "__main__":
    main()
