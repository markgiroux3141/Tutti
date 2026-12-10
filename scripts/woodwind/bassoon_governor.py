"""The governor: a loss that grows with the swing, at the openings (OPEN A9; the user, 2026-12-09:
"we definitely want to try the 'Loss that grows with amplitude' idea ... seems almost like a steam
governor").

Szwarcberg, Colinot, Vergez & Jousserand 2024 (arXiv:2411.18185, B-149): vortex shedding where the
air leaves an opening, p = rho C_nl v |v| (C_nl 0.5 theory, ~0.7 measured: Atig 2004, Dalmont &
Frappe 2007), "significantly reduce[s] the amplitude ... without ... changing the nature of the
bifurcation" and "could help clarinetists to control the softest dynamics": the onset's condition 3,
a shallow branch. B-159 found the open holes already carry one (``air.HOLE_LOSS`` 1.0 x rho / (2
A^2) U|U|, i.e. C_nl 0.5) and tested it at ff only (the fizz); the onset was never asked, and the
bell has none.

Here, on a patched copy of the deep reed's simulate (as ``bassoon_shell_play`` patches the reed's
update; the engine's file untouched):

- ``hole``: the open holes' jet loss x this (1: today's);
- ``bell``: C_nl at the bell, in series with the radiation's mass branch (which carries nearly all
  the flow at ka << 1): l du/dt = p - rho C_nl (u / S) |u / S|, stepped semi-implicitly.

On main's fingered notes, or on a test tube (``bassoon_test_tubes.py``: no holes, the bell its only
opening), the onset rig of B-171 / B-173 (the pp lip, the breath held) over a breath ladder.

    uv run python scripts/woodwind/bassoon_governor.py play --tube main --gov 1,0 1,0.7 --jobs 14

Writes reports/woodwind/bassoon/governor/governor.json.
"""

from __future__ import annotations

import argparse
import inspect
import json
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

OUT = ROOT / "reports/woodwind/bassoon/governor"
NOTES = ["A#1", "E2", "G2", "C3", "D3"]
PM_KPA = [0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.1, 2.5, 3.0]  # B-072's sweep


def install(hole_x: float, bell_c_nl: float) -> None:
    """br.simulate replaced by the deep reed's copy (``bassoon_shell_play._patched``'s edit) with
    the holes' jet loss x hole_x and the bell's vortex loss C_nl."""
    import bassoon_shell_play as sp

    from tutti.woodwind import bassoon_reed as br

    src = textwrap.dedent(inspect.getsource(sp.rd._ORIGINAL))
    start = "        force = -(w2 / k_r) * (dpc - pm_r * _elastic(s, s0, inv_gamma))\n"
    end = "        s_prev, s = s, s_new\n"
    beta = "    beta = dt / (2 * l_bell)\n"
    bell = "        u_bell_new = u_bell + beta * (pn0 + pn1)\n"
    for k in (start, end, beta, bell):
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
        beta, beta + "    k_bell_nl = (dt / l_bell) * RHO * BELL_C_NL / (s_end * s_end)\n"
    )
    src = src.replace(
        bell, "        u_bell_new = (u_bell + beta * (pn0 + pn1)) / (1 + k_bell_nl * abs(u_bell))\n"
    )
    ns = dict(vars(br))
    ns["_DEEP"] = sp._DEEP
    ns["HOLE_LOSS"] = br.HOLE_LOSS * hole_x
    ns["BELL_C_NL"] = bell_c_nl
    code = compile(src, "<governor simulate>", "exec", flags=_future.annotations.compiler_flag)
    exec(code, ns)  # noqa: S102 (our own source, edited)
    br.simulate = ns["simulate"]


def play_one(args: tuple) -> dict:
    tube, note, pm_pa, hole_x, bell_c = args
    import bassoon_b3 as b3
    import bassoon_shell_onset as so
    import bassoon_shell_play as sp

    from tutti.woodwind import bassoon as bn

    saved = (b3.main_bassoon, bn.hole_fractions, b3.breath_pa)
    if tube != "main":
        import bassoon_test_tubes as tt

        from tutti.woodwind.bassoon_design import main_bassoon

        lengths = json.loads((tt.OUT / "test_tubes.json").read_text(encoding="utf-8"))["tubes"]
        length = next(r["length_m"] for r in lengths if r["spec"] == tube and r["note"] == note)
        body = tt._Body(tt.bore_of(tube, length), main_bassoon().reed_channel_m3())
        b3.main_bassoon = lambda: body
        bn.hole_fractions = lambda *_a, **_k: {}
    b3.breath_pa = lambda _m, _d, _p=pm_pa: _p
    install(hole_x, bell_c)
    t0 = time.perf_counter()
    try:
        row = sp.one((note, "pp", False, tuple(dict(so.SEAM, tag="governor").items())))
    except Exception as exc:  # noqa: BLE001 (reported per task: a blow-up is a result)
        return {"tube": tube, "note": note, "pm_pa": pm_pa, "hole_x": hole_x, "bell_c_nl": bell_c,
                "error": repr(exc)}  # fmt: skip
    finally:
        b3.main_bassoon, bn.hole_fractions, b3.breath_pa = saved
    keep = (
        "sounds", "whole", "regimes", "cents", "closed", "open_min", "open_mean", "prms_over_pm",
        "level_db", "pr_rms_probe_pa", "above_1k_db", "above_2k_db", "pressure_bands",
    )  # fmt: skip
    out = {"tube": tube, "note": note, "pm_pa": pm_pa, "hole_x": hole_x, "bell_c_nl": bell_c,
           "elapsed_s": time.perf_counter() - t0}  # fmt: skip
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
    print("tube  note  hole x bell C | pm kPa  regime        pr/pm open_min level")
    for r in sorted(
        rows, key=lambda r: (r["tube"], r["note"], r["hole_x"], r["bell_c_nl"], r["pm_pa"])
    ):
        head = f"{r['tube']:5} {r['note']:4} {r['hole_x']:5g} {r['bell_c_nl']:6g} |"
        if "error" in r:
            print(f"{head} {r['pm_pa'] / 1e3:5.2f}   ERROR {r['error'][:60]}")
            continue
        print(f"{head} {r['pm_pa'] / 1e3:5.2f}   {_reg(r):12} {r['prms_over_pm'] or 0:6.2f} "
              f"{r['open_min'] or 0:6.2f} {r['level_db']:6.1f}")  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["play", "report"])
    ap.add_argument("--tube", default="main", help="main (fingered) or a test tube's spec (t0 ..)")
    ap.add_argument("--notes", nargs="+", default=NOTES)
    ap.add_argument("--gov", nargs="+", default=["1,0", "1,0.7", "4,2.8"],
                    help="hole x,bell C_nl pairs")  # fmt: skip
    ap.add_argument("--pm-kpa", type=float, nargs="+", default=PM_KPA)
    ap.add_argument("--jobs", type=int, default=12)
    ap.add_argument("--tag", default="play")
    a = ap.parse_args()
    path = OUT / "governor.json"
    d = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if a.cmd == "report":
        report(d[a.tag])
        return
    govs = [tuple(float(v) for v in g.split(",")) for g in a.gov]
    tasks = [(a.tube, n, p * 1e3, h, b) for h, b in govs for n in a.notes for p in a.pm_kpa]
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
