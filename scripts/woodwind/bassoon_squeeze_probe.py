"""The squeeze film as a magic damper: does lag by damping turn the deep reed's onset direct?
(LEDGER B-173; the user, 2026-12-09: "let's just try the experiment for completeness".)

B-172 read the film's squeeze lag without playing: at air's or a wet gap's viscosity no more than
H4's loss x 4 (falsified); the onset's 24-27 deg at 2 f1 (B-126) only at ~x1000 air's viscosity near
closure. This plays that magic value on the tube.

The squeeze alone, not B-113's film: the reed's flow law stays Bernoulli's at the tip (a static law
can't reorder the onset's thresholds, hb section 2), and over the first ``ROWS`` element rows from
the tip the air between the blades obeys Reynolds' squeeze per strip across the width: the gap's
nodes exchange flow through conductances w h^3 / (12 mu dx), the tip row open to the mouth and the
last row to the reed (both at zero excess pressure), each interior node's closing speed expelling
its plan area's air. The excess pressure pushes the blades apart: a damping matrix B (force +B v on
the reduced coordinates), set from the current gap every tube step and applied implicitly within
the reed's step (``ShellReed._film_B``, the film's own path). Strips with a node shut (the rails'
strips touch at rest) carry no squeeze: their air has nowhere to go in this 1D picture
(B-172's NaN: the old film forced it through 1 um channels).

The reed is built with ``film_rows`` (the film's geometry) but its flow law is never called (the
plain ``bassoon_shell_play`` simulate keeps Bernoulli's): the squeeze is the only change.

    uv run python scripts/woodwind/bassoon_squeeze_probe.py check            # its lag (as B-172)
    uv run python scripts/woodwind/bassoon_squeeze_probe.py onset --jobs 15  # the onset sweep

Writes reports/woodwind/bassoon/film/squeeze_probe.json.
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

OUT = ROOT / "reports/woodwind/bassoon/film"
ROWS = 4  # as B-113 / B-172: ~4 mm from the tip
MU_AIR = 1.8e-5  # Pa s, air at ~20 C
NOTES = ["A#1", "E2", "G2", "C3", "D3"]
PM_KPA = [0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.1, 2.5, 3.0]  # B-072's sweep
MU_X = [1, 100, 1000]
SQ = {"mu": 0.0}  # this worker's squeeze viscosity (Pa s); 0: off


def squeeze_b(sr, mu: float) -> np.ndarray:
    """The squeeze's damping matrix at the reed's present shape (force = B v)."""
    r_ = sr.film_rows
    sh = sr.f_g0.shape  # (r_ + 1, ny)
    ny = sh[1]
    h = 2.0 * (sr.f_g0 + (sr.f_P @ sr.q).reshape(sh))
    floor = sr.film_h_floor_m
    hf = np.maximum(h, floor)
    hseg = 0.5 * (hf[:-1] + hf[1:])
    g = sr.f_wseg * hseg**3 / (12.0 * mu * sr.f_dx)  # (r_, ny) conductances, m^3 / (Pa s)
    ni = r_ - 1  # interior nodes: rows 1 .. r_ - 1
    lap = np.zeros((ny, ni, ni))
    for i in range(ni):
        lap[:, i, i] = g[i] + g[i + 1]
        if i > 0:
            lap[:, i, i - 1] = -g[i]
        if i < ni - 1:
            lap[:, i, i + 1] = -g[i + 1]
    open_strip = (h > 2 * floor).all(axis=0)
    area = sr.f_vol[1:r_] * open_strip[None, :]  # (ni, ny)
    linv = np.linalg.inv(lap)  # (ny, ni, ni)
    # p = -L^-1 (A hd) per strip, hd = d(gap)/dt = 2 P v; nodes ordered row-major (row, strip)
    k = np.zeros((ni * ny, ni * ny))
    for j in range(ny):
        idx = np.arange(ni) * ny + j
        k[np.ix_(idx, idx)] = -linv[j] * area[None, :, j]
    flat = (np.arange(1, r_)[:, None] * ny + np.arange(ny)[None, :]).ravel()
    b = sr.f_F_r[:, flat] @ k @ (2.0 * sr.f_P[flat])
    b[:, sr._qs] = 0.0
    return b


def _install() -> None:
    """ShellReed.step with the squeeze updated once per tube step (this process only)."""
    from tutti.woodwind.depth.shell_reed import ShellReed

    if getattr(ShellReed, "_squeeze_installed", False):
        return
    orig = ShellReed.step

    def step(self, dp_pa, tongue=0.0):
        if SQ["mu"] > 0 and self.film_rows:
            self._film_B = squeeze_b(self, SQ["mu"])
        return orig(self, dp_pa, tongue)

    ShellReed.step = step
    ShellReed._squeeze_installed = True


def _var() -> dict:
    import bassoon_shell_onset as so

    return dict(so.SEAM, tag="squeeze", film_rows=ROWS)


# ---- the lag, as B-172 ---------------------------------------------------------------------------


def check_one(args: tuple) -> dict:
    note, mu_x = args
    import bassoon_b3 as b3
    import bassoon_film_response as fr
    import bassoon_shell_play as sp

    var = _var()
    k_lip = var.pop("k_lip")
    var.pop("tag")
    m = b3.midi(note)
    sr = sp.build(b3.lip_force_n(m, "pp", "paired"), False, k_lip=k_lip, var=var)
    f1 = b3.hz(m)
    out = {"note": note, "mu_x": mu_x}
    for tag, q in (("rest", np.zeros(sr.nr)), ("pm", sr.fp_r * fr.PM_PA / sr.omega**2)):
        sr.reset()
        sr.q = q
        b = squeeze_b(sr, MU_AIR * mu_x)
        d0 = fr.response(sr, [1.0], b)[0]
        d = fr.response(sr, [f1, 2 * f1], b)
        out[tag] = {"lag_deg": [float(-np.degrees(np.angle(x / d0))) for x in d],
                    "gain": [float(abs(x / d0)) for x in d]}  # fmt: skip
    return out


# ---- the onset sweep ---------------------------------------------------------------------------


def onset_one(args: tuple) -> dict:
    note, pm_pa, mu_x = args
    import bassoon_b3 as b3
    import bassoon_shell_play as sp

    _install()
    SQ["mu"] = MU_AIR * mu_x
    b3.breath_pa = lambda _m, _d, _p=pm_pa: _p  # this worker's runs only
    t0 = time.perf_counter()
    try:
        row = sp.one((note, "pp", False, tuple(_var().items())))
    except Exception as exc:  # noqa: BLE001 (reported per task: a blow-up is a result)
        return {"note": note, "pm_pa": pm_pa, "mu_x": mu_x, "error": repr(exc)}
    keep = (
        "sounds", "whole", "regimes", "cents", "closed", "open_min", "open_mean", "prms_over_pm",
        "level_db", "pr_rms_probe_pa", "above_1k_db", "above_2k_db",
    )  # fmt: skip
    out = {"note": note, "pm_pa": pm_pa, "mu_x": mu_x, "elapsed_s": time.perf_counter() - t0}
    out.update({k: row.get(k) for k in keep})
    vals = [row.get("level_db"), row.get("prms_over_pm")]
    out["finite"] = bool(all(np.isfinite(v) for v in vals if v is not None))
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
    print("note  pm kPa |" + "".join(f" x{x:<5} regime  pr/pm open_min level  |" for x in MU_X))
    by = {(r["note"], round(r["pm_pa"]), r["mu_x"]): r for r in rows}
    for n in dict.fromkeys(r["note"] for r in rows):
        for p in sorted({r["pm_pa"] for r in rows if r["note"] == n}):
            line = f"{n:4}  {p / 1e3:5.1f}  |"
            for x in MU_X:
                r = by.get((n, round(p), x))
                if r is None:
                    line += " " * 38 + "|"
                elif "error" in r:
                    line += f" {'ERROR':>36} |"
                else:
                    pr, om = r["prms_over_pm"] or 0, r["open_min"] or 0
                    line += f" {_reg(r):12} {pr:5.2f} {om:5.2f} {r['level_db']:7.1f} |"
            print(line)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["check", "onset", "report"])
    ap.add_argument("--notes", nargs="+", default=NOTES)
    ap.add_argument("--pm-kpa", type=float, nargs="+", default=PM_KPA)
    ap.add_argument("--mu-x", type=int, nargs="+", default=MU_X)
    ap.add_argument("--jobs", type=int, default=12)
    ap.add_argument("--tag", default="sweep", help="the key in squeeze_probe.json")
    a = ap.parse_args()
    path = OUT / "squeeze_probe.json"
    d = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if a.cmd == "check":
        tasks = [(n, x) for n in a.notes for x in a.mu_x]
        with ProcessPoolExecutor(max_workers=a.jobs) as ex:
            rows = list(ex.map(check_one, tasks))
        for r in rows:
            print(f"{r['note']:4} x{r['mu_x']:<5} lag f1 / 2f1 rest "
                  + " / ".join(f"{v:5.1f}" for v in r["rest"]["lag_deg"]) + ", under the breath "
                  + " / ".join(f"{v:5.1f}" for v in r["pm"]["lag_deg"])
                  + f"; gain at 2f1 {r['pm']['gain'][1]:.3f}")  # fmt: skip
        d["check"] = rows
    elif a.cmd == "onset":
        tasks = [(n, p * 1e3, x) for x in a.mu_x for n in a.notes for p in a.pm_kpa]
        t0 = time.perf_counter()
        with ProcessPoolExecutor(max_workers=a.jobs) as ex:
            rows = list(ex.map(onset_one, tasks))
        print(f"[{time.perf_counter() - t0:.0f} s]")
        d[a.tag] = rows
        report(rows)
    else:
        report(d[a.tag])
        return
    OUT.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(d, indent=1, default=float), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
