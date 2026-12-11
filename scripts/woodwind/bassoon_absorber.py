"""The absorber bank: a hand-of-God, passive, frequency-selective loss at the reed's end of the tube
(the user, 2026-12-10: "Are there any frequency dependant loss values we could implement to test
things out? It might be artificial but at least we could stop undesirable frequencies from
dominating").

The atlas (``bassoon_atlas.py absorber``, B-177) found that a bank of broad resonant absorbers
across the tube's input, one at each of 2..6 f1 (series mass-spring-resistance branches to the
outside, each an admittance G0 / (1 + j Q (f / f_k - f_k / f)), passive and causal), puts the note's
resonance first on every first-register note while leaving the note's own peak nearly whole (Q 2, G0
3e-9..3e-8 m^3 / (Pa s)). A 4th-order Butterworth high-pass as an admittance is not passive (its
real part goes negative near the corner) and made every note worse.

Here the bank is played: the deep reed's simulate (as ``bassoon_shell_play`` patches it), each
branch's flow i_k (L di/dt = p0 - R i - v, C dv/dt = i; R = 1 / G0, L = Q R / w_k, C = 1 / (w_k^2
L), stepped semi-implicitly) leaving the first node with the reed's flow. Tuned to each note's f1
(an artificial per-note absorber). The onset rig of B-171 / B-173 (main's fingered notes, the pp
lip, the breath held) over a breath ladder.

    uv run python scripts/woodwind/bassoon_absorber.py play --abs 2,1e-8 --jobs 14

Writes reports/woodwind/bassoon/absorber/absorber.json.
"""

from __future__ import annotations

import argparse
import inspect
import json
import math
import os
import sys
import textwrap
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import __future__ as _future  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

OUT = ROOT / "reports/woodwind/bassoon/absorber"
NOTES = ["A#1", "E2", "G2", "C3", "D3"]
PM_KPA = [0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.1, 2.5, 3.0, 3.6, 4.3, 5.0]
HARMONICS = (2, 3, 4, 5, 6)


class Bank:
    """The absorbers' state: per branch the flow i and the spring's pressure v."""

    def __init__(self, f1_hz: float, q: float, g0: float, dt: float) -> None:
        self.r = 1.0 / g0
        self.l = [q * self.r / (2 * math.pi * k * f1_hz) for k in HARMONICS]
        self.c = [
            1.0 / ((2 * math.pi * k * f1_hz) ** 2 * lk)
            for k, lk in zip(HARMONICS, self.l, strict=True)
        ]
        self.dt = dt
        self.i = [0.0] * len(HARMONICS)
        self.v = [0.0] * len(HARMONICS)

    def step(self, p0: float) -> float:
        """Advances one step at the node's pressure p0; returns the flow out (m^3/s)."""
        out = 0.0
        dt, r = self.dt, self.r
        for k in range(len(HARMONICS)):
            lk, ck = self.l[k], self.c[k]
            a = r * dt / (2 * lk)
            ik = (self.i[k] * (1 - a) + dt / lk * (p0 - self.v[k])) / (1 + a)
            self.v[k] += dt / ck * ik
            self.i[k] = ik
            out += ik
        return out


def install(bank: Bank | None) -> None:
    """br.simulate replaced by the deep reed's copy with the bank's flow leaving the first node."""
    import bassoon_shell_play as sp

    from tutti.woodwind import bassoon_reed as br

    src = textwrap.dedent(inspect.getsource(sp.rd._ORIGINAL))
    start = "        force = -(w2 / k_r) * (dpc - pm_r * _elastic(s, s0, inv_gamma))\n"
    end = "        s_prev, s = s, s_new\n"
    base = "        base = p[0] + kp0 * (u_swept - q[0])\n"
    for k in (start, end, base):
        if src.count(k) != 1:
            raise RuntimeError(f"bassoon_reed.simulate changed: {k.strip()!r} not found once")
    i, j = src.index(start), src.index(end) + len(end)
    src = (
        src[:i]
        + "        s_new, u_swept = _DEEP['reed'].step(dpc, tg)\n"
        + "        s_prev, s = s, s_new\n"
        + src[j:]
    )
    src = src.replace(
        base,
        "        _ua = _BANK.step(p[0]) if _BANK is not None else 0.0\n"
        "        base = p[0] + kp0 * (u_swept - q[0] - _ua)\n",
    )
    ns = dict(vars(br))
    ns["_DEEP"] = sp._DEEP
    ns["_BANK"] = bank
    code = compile(src, "<absorber simulate>", "exec", flags=_future.annotations.compiler_flag)
    exec(code, ns)  # noqa: S102 (our own source, edited)
    br.simulate = ns["simulate"]


def play_one(args: tuple) -> dict:
    note, pm_pa, q, g0 = args
    import bassoon_b3 as b3
    import bassoon_shell_onset as so
    import bassoon_shell_play as sp

    from tutti.woodwind.air import FS_SIM

    saved = b3.breath_pa
    b3.breath_pa = lambda _m, _d, _p=pm_pa: _p
    install(Bank(b3.hz(b3.midi(note)), q, g0, 1.0 / FS_SIM) if g0 > 0 else None)
    t0 = time.perf_counter()
    try:
        row = sp.one((note, "pp", False, tuple(dict(so.SEAM, tag="absorber").items())))
    except Exception as exc:  # noqa: BLE001 (reported per task: a blow-up is a result)
        return {"note": note, "pm_pa": pm_pa, "q": q, "g0": g0, "error": repr(exc)}
    finally:
        b3.breath_pa = saved
    keep = (
        "sounds", "whole", "regimes", "cents", "closed", "open_min", "open_mean", "prms_over_pm",
        "level_db", "pr_rms_probe_pa", "above_1k_db", "above_2k_db", "pressure_bands", "tilt",
    )  # fmt: skip
    out = {"note": note, "pm_pa": pm_pa, "q": q, "g0": g0, "elapsed_s": time.perf_counter() - t0}
    out.update({k: row.get(k) for k in keep})
    return out


def _reg(r: dict) -> str:
    if "error" in r:
        return "ERROR"
    if r["whole"]:
        return "note"
    if not r["sounds"]:
        return "silent"
    return "/".join(dict.fromkeys(r["regimes"] or []))[:12]


def report(rows: list[dict]) -> None:
    def f(v):
        return f"{v:6.1f}" if v is not None else "      "

    print("note  Q   G0      | pm kPa  regime        pr/pm open_min level   >1k    >2k")
    for r in sorted(rows, key=lambda r: (r["note"], r["q"], r["g0"], r["pm_pa"])):
        head = f"{r['note']:4} {r['q']:3g} {r['g0']:7.1e} |"
        if "error" in r:
            print(f"{head} {r['pm_pa'] / 1e3:5.2f}   ERROR {r['error'][:60]}")
            continue
        print(f"{head} {r['pm_pa'] / 1e3:5.2f}   {_reg(r):12} {r['prms_over_pm'] or 0:6.2f} "
              f"{r['open_min'] or 0:6.2f} {r['level_db']:6.1f} {f(r['above_1k_db'])} "
              f"{f(r['above_2k_db'])}")  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["play", "report"])
    ap.add_argument("--notes", nargs="+", default=NOTES)
    ap.add_argument("--abs", nargs="+", default=["2,1e-8"], help="Q,G0 pairs (G0 0: none)")
    ap.add_argument("--pm-kpa", type=float, nargs="+", default=PM_KPA)
    ap.add_argument("--jobs", type=int, default=12)
    ap.add_argument("--tag", default="play")
    a = ap.parse_args()
    path = OUT / "absorber.json"
    d = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if a.cmd == "report":
        report(d[a.tag])
        return
    pairs = [tuple(float(v) for v in s.split(",")) for s in a.abs]
    tasks = [(n, p * 1e3, q, g) for q, g in pairs for n in a.notes for p in a.pm_kpa]
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=a.jobs) as ex:
        rows = list(ex.map(play_one, tasks))
    d[a.tag] = d.get(a.tag, []) + rows
    report(rows)
    print(f"[{time.perf_counter() - t0:.0f} s]")
    OUT.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(d, indent=1, default=float), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
