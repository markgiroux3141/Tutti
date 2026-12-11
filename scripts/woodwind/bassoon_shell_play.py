"""D3, the deep reed on the tube (docs/woodwind/BASSOON_DEEP_REED_PLAN.md): the shell blades
(``tutti.woodwind.depth.shell_reed.ShellReed``: rig2's reed, Grothe 2014's cushion lip) in place of
the one-number reed in ``bassoon_reed.simulate`` (a patched copy, as ``bassoon_reed_dyn.py``: the
reed's update replaced by the shell's step; the tube, the flow law and the first node's implicit
solve unchanged). Nothing here changes the bassoon.

The embouchure: Grothe's single lip at 10.75 mm (his artificial mouth's, Prototype II; Grothe 2012
/ 2015's lip place) pressed until its force at rest is the note's ``b3.lip_force_n(.., "paired")``
(his playing measurements, the same lip). dp over the whole outer face (his Prototype II doesn't
seal; ``--seal``: ahead of the lip only). The volume lump: Grothe's Veq less the channel and the
shell's own pumping (``bassoon_reed.with_grothe_veq``'s rule with the shell's compliance).

Judged as the reed lab: whole notes, cents, the shut share (the area under 1 % of today's S0), the
level re main's ff and the energy above 1 / 2 kHz against TinySOL; also the share of the lip's
rest contact force that let go (``lip_lost``: the linearised cushion's validity).

    uv run python scripts/woodwind/bassoon_shell_play.py one E2 pp
    uv run python scripts/woodwind/bassoon_shell_play.py run --dyns pp [--notes ...] [--jobs 4]

Writes reports/woodwind/bassoon/deep_reed/play.json; built reeds cached in cache/woodwind/
shell_reed/.
"""

from __future__ import annotations
import __future__ as _future

import argparse
import hashlib
import inspect
import json
import math
import os
import pickle
import sys
import textwrap
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import bassoon_b3 as b3  # noqa: E402
import bassoon_pp_probe as ppp  # noqa: E402
import bassoon_reed_dyn as rd  # noqa: E402  (patches br.simulate; replaced below)
import bassoon_reed_lab as lab  # noqa: E402
import bassoon_reed_player as pl  # noqa: E402
import bassoon_reed_shell as rs  # noqa: E402
import bassoon_reed_to_room as r2r  # noqa: E402
from bassoon_pp_god import refine_f0  # noqa: E402

from tutti.woodwind import bassoon as bn  # noqa: E402
from tutti.woodwind import bassoon_reed as br  # noqa: E402
from tutti.woodwind.air import FS_SIM, RHO, C  # noqa: E402
from tutti.woodwind.depth.reed_shell import Lip  # noqa: E402
from tutti.woodwind.depth.shell_reed import ShellReed  # noqa: E402

OUT = rs.OUT
CACHE = ROOT / "cache/woodwind/shell_reed"
X_LIP_M = br.GROTHE_LIP_POS_MM * 1e-3
_DEEP: dict = {"reed": None}
CACHE_BUILDS = True
# The reed's steps per tube step (ShellReed.substeps; ``var["dt_sub"]`` overrides): 2 since
# 2026-12-09, the user's call. At 1 the contact is unresolved and crackles (LEDGER B-169).
DT_SUB = 2


def _patched():
    src = textwrap.dedent(inspect.getsource(rd._ORIGINAL))
    start = "        force = -(w2 / k_r) * (dpc - pm_r * _elastic(s, s0, inv_gamma))\n"
    end = "        s_prev, s = s, s_new\n"
    if src.count(start) != 1 or src.count(end) != 1:
        raise RuntimeError("bassoon_reed.simulate changed: the reed's update not found once")
    i, j = src.index(start), src.index(end) + len(end)
    src = (
        src[:i]
        + "        s_new, u_swept = _DEEP['reed'].step(dpc, tg)\n"
        + "        s_prev, s = s, s_new\n"
        + src[j:]
    )
    ns = dict(vars(br))
    ns["_DEEP"] = _DEEP
    code = compile(src, "<shell simulate>", "exec", flags=_future.annotations.compiler_flag)
    exec(code, ns)  # noqa: S102 (our own source, the reed's update replaced)
    return ns["simulate"]


br.simulate = _patched()  # every process: b3.play calls br.simulate


def rig_reed(grid: tuple[int, int] = (27, 15), k_lip: float = 1e8, var: dict | None = None):
    """rig2's reed (fitted with the 1e8 cushion); ``var``: a seam (seam_m, seam_slope,
    seam_power) and / or a refitted e_long_gpa, thick_scale (scripts/woodwind/
    bassoon_reed_shell.py seam)."""
    import dataclasses

    var = var or {}
    rows = json.loads((OUT / "rig2.json").read_text(encoding="utf-8"))["rows"]
    r = next(
        x for x in rows
        if x["geom"] == "selmer" and abs(x["ratio"] - rs.RATIO_PRIOR) < 1e-3
        and x["k_lip_pa_m"] == 1e8 and x["grid"] == list(grid)
    )  # fmt: skip
    e = var.get("e_long_gpa", r["e_long_gpa"])
    sc = var.get("thick_scale", r["thick_scale"])
    # e_ratio: E across / along (the rig's fit is the synthetic prior; wet cane ~0.03, Ukshini &
    # Dirckx 2020 Table 2); a_tip_mm: the tip's half opening (the rig's bare slit / 2, 0.70 mm)
    bl = rs.rig_blade(e * 1e9, sc, var.get("e_ratio", r["ratio"]), "selmer")
    seam = {k: var[k] for k in ("seam_m", "seam_slope", "seam_power") if k in var}
    if seam:
        bl = dataclasses.replace(bl, **seam)
    if "a_tip_mm" in var:
        bl = dataclasses.replace(bl, a_tip_m=var["a_tip_mm"] * 1e-3)
    if "rho" in var:  # another material's density (H4: wet cane)
        bl = dataclasses.replace(bl, rho=var["rho"])
    if "reeds" in var:  # one of Ewell's measured reeds in place of their mean (H4: a player's reed)
        bl = dataclasses.replace(bl, reeds=tuple(var["reeds"]))
    return rs.rig_pair(bl, grid), r


def set_force(pair, lip: Lip, force_n: float) -> float:
    """The lip's height whose force at rest (dp = 0) is force_n: a bracketed secant on z."""
    f0 = np.zeros(pair.sym.ndof)
    z0 = pair.sym.lip_touch(lip)
    hi, f_hi = z0, 0.0  # force below the target at hi (higher z), above at lo
    lo, f_lo = None, None
    z, st = z0 - 0.2e-3, None
    for _ in range(60):
        st = pair.solve(f0, [(lip, z)], st)
        f = st["lip_n"][0]
        if abs(f - force_n) < 1e-3 * force_n:
            return z
        if f < force_n:
            hi, f_hi = z, f
        else:
            lo, f_lo = z, f
        if lo is None:
            z = hi - 2 * (z0 - hi) - 0.2e-3
            continue
        z = hi + (force_n - f_hi) * (lo - hi) / (f_lo - f_hi)
        if not (min(lo, hi) < z < max(lo, hi)):
            z = 0.5 * (lo + hi)
    raise RuntimeError("lip force not reached")


def overbite_lips(pair, f_lo: float, f_up: float, x_lo: float, x_up: float, k_lip: float):
    """A player's two lips with an overbite (Grothe 2012 Sec. 4: "Bassoonists usually have an
    overbite on the reed. The upper teeth and lip are used as a support against the action of jaw
    and lip ... a parallel offset which provides a finer control on the reed slit at the tip"):
    the lower lip on the lower blade at x_lo pressed to f_lo, the upper on the upper blade at x_up
    to f_up. Alternating bracketed secants on the two heights (each lip's force falls as its
    height rises; the two couple through the assembly's bending)."""
    lips = [[Lip(x_lo, rs.LIP_R_M, k_lip, 1), 0.0], [Lip(x_up, rs.LIP_R_M, k_lip, -1), 0.0]]
    targets = (f_lo, f_up)
    f0 = np.zeros(pair.sym.ndof)
    for lp in lips:
        lp[1] = pair.sym.lip_touch(lp[0]) - 0.1e-3

    def one(k: int, st):
        """lips[k]'s height for its force, the other held: bracketed secant as set_force."""
        z0 = pair.sym.lip_touch(lips[k][0]) + 1e-3  # surely clear of the blade
        hi, f_hi, lo, f_lo_ = z0, 0.0, None, None
        z = lips[k][1]
        for _ in range(60):
            lips[k][1] = z
            st = pair.solve(f0, [tuple(lp) for lp in lips], st)
            f = st["lip_n"][k]
            if abs(f - targets[k]) < 1e-3 * targets[k]:
                return st
            if f < targets[k]:
                hi, f_hi = z, f
            else:
                lo, f_lo_ = z, f
            if lo is None:
                z = z - 0.2e-3
                continue
            z = hi + (targets[k] - f_hi) * (lo - hi) / (f_lo_ - f_hi)
            if not (min(lo, hi) < z < max(lo, hi)):
                z = 0.5 * (lo + hi)
        raise RuntimeError("overbite: a lip's force not reached")

    st = None
    for _ in range(40):
        st = one(0, st)
        st = one(1, st)
        if all(abs(st["lip_n"][k] - targets[k]) < 3e-3 * targets[k] for k in (0, 1)):
            return [tuple(lp) for lp in lips]
    raise RuntimeError("overbite: the two lips did not settle")


def overbite_at_h(pair, h_m: float, f_guess: float, share: float, x_lo: float, x_up: float,
                  k_lip: float):  # fmt: skip
    """overbite_lips with the lower lip's force (the upper ``share`` of it) giving the rest slit
    h_m: a secant on the force (the slit falls as the lips press)."""
    f0 = np.zeros(pair.sym.ndof)

    def h_of(f):
        lips = overbite_lips(pair, f, share * f, x_lo, x_up, k_lip)
        return pair.solve(f0, lips)["h_m"], lips

    fa, fb = 0.6 * f_guess, f_guess
    ha, _ = h_of(fa)
    hb, lips = h_of(fb)
    for _ in range(20):
        if abs(hb - h_m) < 2e-6 or hb == ha:
            break
        fc = min(max(fb + (h_m - hb) * (fb - fa) / (hb - ha), 0.1 * f_guess), 6 * f_guess)
        fa, ha, fb = fb, hb, fc
        hb, lips = h_of(fb)
    return lips


class Lagged:
    """A magic lag (reports/woodwind/bassoon/hb/README.md sections 8-9: not physics, a check of the
    onset's three conditions): the reed feels the pressure difference's band under ``fc_hz``
    ``lag_s`` late, D(f) (1 + L(f) (exp(-i w lag_s) - 1)), L a 2nd-order Butterworth low-pass. A
    lag on the whole band blew the reed up at its own resonance (~2 kHz: 0.25 ms is half a cycle
    there). A linearly interpolated delay line. Everything else is the reed's."""

    def __init__(self, reed: ShellReed, lag_s: float, fc_hz: float = 800.0):
        from scipy import signal

        self.reed = reed
        self.n = lag_s / reed.dt
        self.buf = np.zeros(int(np.ceil(self.n)) + 2)
        self.i = 0
        b, a = signal.butter(2, fc_hz * 2 * reed.dt)
        self.bq = (b / a[0], a / a[0])
        self.z = np.zeros(2)

    def __getattr__(self, name):
        return getattr(self.reed, name)

    def reset(self) -> None:
        self.reed.reset()
        self.buf[:] = 0.0
        self.z[:] = 0.0

    def step(self, dp_pa: float, tongue: float = 0.0):
        (b0, b1, b2), (_, a1, a2) = self.bq
        z = self.z
        low = b0 * dp_pa + z[0]  # transposed direct form II
        z[0] = b1 * dp_pa - a1 * low + z[1]
        z[1] = b2 * dp_pa - a2 * low
        nb = self.buf.size
        self.i = (self.i + 1) % nb
        self.buf[self.i] = low
        k = int(self.n)
        fr = self.n - k
        late = (1 - fr) * self.buf[(self.i - k) % nb] + fr * self.buf[(self.i - k - 1) % nb]
        return self.reed.step(dp_pa - low + late, tongue)


def build(
    force_n: float, seal: bool, grid=(27, 15), k_lip: float = 1e8, var: dict | None = None
) -> ShellReed:
    var = var or {}
    sub = int(var.get("dt_sub", DT_SUB))
    head = [round(force_n, 4), seal, list(grid), k_lip, sorted(var.items()), sub]
    key = hashlib.sha256(
        json.dumps(head).encode()
        + (ROOT / "tutti/woodwind/depth/shell_reed.py").read_bytes()
        + (ROOT / "tutti/woodwind/depth/reed_shell.py").read_bytes()
        + (OUT / "rig2.json").read_bytes()
    ).hexdigest()[:16]
    path = CACHE / f"{key}.pkl"
    if path.exists():
        with path.open("rb") as fh:
            return pickle.load(fh)  # noqa: S301 (our own cache)
    pair, _ = rig_reed(grid, k_lip, var)
    lip = Lip(X_LIP_M, rs.LIP_R_M, k_lip)
    z = set_force(pair, lip, force_n)
    lips = [(lip, z)]
    x_l = var.get("x_lip_mm", X_LIP_M * 1e3) * 1e-3
    if var.get("overbite_mm") is not None:
        # the lower lip at the note's force, the upper ``upper_share`` of it, overbite_mm further
        # from the tip (the user's embouchure video, 2026-12-08: "the bottom lip ... the primary
        # support for the reed and the top lip is just simply covering the reed"; Grothe 2012),
        # both scaled to the rig's rest slit at this force (the embouchure's kind, not its opening)
        h = pair.solve(np.zeros(pair.sym.ndof), lips)["h_m"]
        lips = overbite_at_h(pair, h, force_n, var.get("upper_share", 0.5), x_l,
                             x_l + var["overbite_mm"] * 1e-3, k_lip)  # fmt: skip
    elif var.get("two_lips") or x_l != X_LIP_M:
        # a player's two lips (one on each blade, symmetric) and / or the lip elsewhere, pressed
        # to the rig's rest slit at this force (the embouchure's kind changed, not its opening)
        h = pair.solve(np.zeros(pair.sym.ndof), lips)["h_m"]
        lips = pl.lips_at_h(pair, h, bool(var.get("two_lips")), k_lip, x_l)
    body = pl.body(var["body"]) if var.get("body") else None
    if var.get("body_mkc"):  # a lip body by numbers: mass g, damping N s/m, compliance um/N
        m_g, c_ns, comp = var["body_mkc"]
        body = (m_g * 1e-3, 1e6 / comp, c_ns)
    sr = ShellReed(pair, lips, 1.0 / FS_SIM, substeps=int(var.get("dt_sub", DT_SUB)),
                   eta=var.get("eta", 1 / br.GROTHE_QR), seal=seal,
                   band_contact=bool(var.get("band", False)), lip_body=body,
                   k_contact_n_m=var.get("k_contact", 1e5),
                   quasi_static_hz=var.get("qs_hz"),
                   side_leak=tuple(var["leak"]) if var.get("leak") else None,
                   film_rows=int(var.get("film_rows", 0)),
                   film_mu_pa_s=1.8e-5 * var.get("film_mu_x", 1.0),
                   film_h_floor_m=var.get("film_floor_m", 1e-6),
                   film_squeeze=bool(var.get("film_squeeze", True)),
                   lip_loss=float(var.get("lip_loss", 0.0)))  # fmt: skip
    if CACHE_BUILDS:  # off in searches (bassoon_practice.py): ~10 MB a reed, each used once
        CACHE.mkdir(parents=True, exist_ok=True)
        with path.open("wb") as fh:
            pickle.dump(sr, fh)
    return sr


def one(args: tuple) -> dict:
    note, dyn, seal = args[:3]
    var = dict(args[3]) if len(args) > 3 else {}
    tag = var.pop("tag", "rig2")
    k_lip = var.pop("k_lip", 1e8)
    m = b3.midi(note)
    lip_n = b3.lip_force_n(m, dyn, "paired") if dyn in b3.LIP_STAT else None
    grothe_ref = {}
    if dyn in ("gsoft", "gloud"):
        # Grothe 2015 Figs. 3-4: his artificial mouth's softest (pm min at F_l max, the thesis'
        # Fig. 5.27) or loudest in-tune setting on this note, the five bassoons averaged; his
        # reed pressure's rms (30 mm from the tip) and mean flow at that end of the range
        soft = dyn == "gsoft"
        pm_g = b3.grothe("pm_pa")[m]["min" if soft else "max"]
        lip_n = b3.grothe("lip_n")[m]["max" if soft else "min"]
        b3.breath_pa = lambda _m, _d, _p=pm_g: _p  # this worker's notes only
        grothe_ref = {
            "pr_rms_pa": b3.grothe("pr_rms_pa")[m]["min" if soft else "max"],
            "flow_m3s": b3.grothe("flow_m3s")[m]["min" if soft else "max"],
        }
    if var.get("body") == "human auto":  # the lip's stiffness rises with its force (Gazengel)
        var["body"] = {"pp": "human high", "ff": "human small"}.get(dyn, "human medium")
    today = br.embouchure(lip_n)
    t0 = time.perf_counter()
    lag_us = var.pop("lag_us", None)
    sr = build(lip_n, seal, k_lip=k_lip, var=var)
    t_build = time.perf_counter() - t0
    sr.reset()
    _DEEP["reed"] = Lagged(sr, lag_us * 1e-6) if lag_us else sr
    channel = b3.main_bassoon().reed_channel_m3()
    pump = RHO * C * C * abs(sr.vol_compliance_m3_pa)
    lump = max(br.GROTHE_VEQ_M3 - channel - pump, 0.0)
    kw = {"s0_m2": sr.flow_area_rest, "volume_m3": lump}
    t0 = time.perf_counter()
    r = b3.play(note, dyn, lip_n=lip_n, full=True, reed_kw=kw, veq=False)
    a = b3.analyse(r)
    pm = b3.breath_pa(m, dyn)
    i0 = int(b3.BODY_S * FS_SIM)
    s = np.asarray(r["reed_s0_full"][i0:], float) * sr.flow_area_rest / today.s0_m2
    rad = np.asarray(r["radiated"][int(b3.BODY_S * lab.FS_RAD) :], float)
    row = {
        "note": note,
        "dyn": dyn,
        "seal": seal,
        "variant": tag,
        "lip_n": lip_n,
        "pm_kpa": pm / 1e3,
        "rest_area_mm2": sr.area_rest * 1e6,
        "today_s0_mm2": today.s0_m2 * 1e6,
        "pump_cm3": pump * 1e6,
        "lump_cm3": lump * 1e6,
        "regimes": a["regimes"],
        "whole": all(g == "note" for g in a["regimes"]),
        "sounds": a["pr_rms_pa"] > 0.02 * pm,
        "cents": a["cents"],
        "closed": float(np.mean(s < b3.CLOSED_REL)),
        "open_min": float(s.min()),
        "open_mean": float(s.mean()),
        "prms_over_pm": a["pr_rms_pa"] / a["pm_pa"],
        "level_db": 20 * math.log10(float(np.std(rad)) + 1e-12),
        "lip_lost": sr.lip_lost,
        "build_s": t_build,
        "elapsed_s": time.perf_counter() - t0,
    }
    import bassoon_corners as corners  # V6: Ishibashi & Idogawa's pulse edges on S / S0

    row["edges"] = corners.edges(s, FS_SIM)
    probe = np.asarray(r["probe_full"][i0:], float)
    row.update(pr_rms_probe_pa=float(np.std(probe)), flow_m3s=a["flow_m3s"],
               grothe=grothe_ref)  # fmt: skip
    if row["whole"]:  # Ishibashi's Fig. 12 measure: harmonics re the strongest, per band
        f0p = refine_f0(probe[: int(FS_SIM)] - probe.mean(), FS_SIM, b3.hz(m), span_c=100.0)
        row["opening_bands"] = corners.harmonic_bands(s, FS_SIM, f0p)
        row["pressure_bands"] = corners.harmonic_bands(probe, FS_SIM, f0p)
    if row["whole"]:
        f0 = r2r.f0_of(rad, lab.FS_RAD, b3.hz(m))
        f0r = refine_f0(rad, lab.FS_RAD, f0, span_c=20.0)
        row.update(ppp.hf_measures(rad, lab.FS_RAD, f0r))
        # the human target's tilt (reports/woodwind/bassoon/human/): harmonics per band re < 500 Hz
        row["tilt"] = r2r.band_tilt(rad, lab.FS_RAD, f0r)
    return row


def show(rows: list[dict]) -> None:
    ts = lab.tinysol_refs()
    ffl = lab.ff_levels()
    print(
        "note dyn seal | lip N | regime      c   | shut  min  mean (x today's S0) | prms/pm | "
        "re ff (TS) | >1k re TS  >2k re TS | lip lost"
    )
    for r in rows:
        ref = ts.get((r["note"], r["dyn"]), {})
        reg = "note" if r["whole"] else ("silent" if not r["sounds"] else
                                         "/".join(dict.fromkeys(r["regimes"])))  # fmt: skip
        c = r["cents"] if r["cents"] is not None else float("nan")
        line = (
            f"{r['note']:4s} {r['dyn']} {int(r['seal'])}    | {r['lip_n']:4.2f} | {reg[:10]:10s} "
            f"{c:+5.0f} | {r['closed']:.2f} {r['open_min']:5.2f} {r['open_mean']:5.2f}"
            f"              | {r['prms_over_pm']:5.2f}   | {r['level_db'] - ffl[r['note']]:+6.1f} "
            f"({ref.get('re_ff_db', float('nan')):+5.1f})"
        )
        if "above_1k_db" in r and ref:
            line += (f" | {r['above_1k_db'] - ref['above_1k_db']:+6.1f}    "
                     f"{r['above_2k_db'] - ref['above_2k_db']:+6.1f}  ")  # fmt: skip
        else:
            line += " |                     "
        print(line + f" | {r['lip_lost']:.2f}")


def _key(r: dict) -> tuple:
    return (r["note"], r["dyn"], r["seal"], r.get("variant", "rig2"))


def run(notes: list[str], dyns: list[str], seal: bool, jobs: int, var: dict | None = None) -> None:
    var = var or {}
    tasks = [(n, d, seal, tuple(var.items())) for n in notes for d in dyns]
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        rows = list(ex.map(one, tasks))
    print(f"[{time.perf_counter() - t0:.0f} s]")
    show(rows)
    path = OUT / "play.json"
    old = json.loads(path.read_text(encoding="utf-8"))["rows"] if path.exists() else []
    done = {_key(r) for r in rows}
    old = [r for r in old if _key(r) not in done]
    path.write_text(json.dumps({"rows": old + rows}, indent=1), encoding="utf-8", newline="\n")


def variant(a) -> dict:
    var: dict = {"tag": a.tag, "k_lip": a.k_lip}
    if a.seam:
        var.update(seam_m=a.seam[0] * 1e-3, seam_slope=a.seam[1], seam_power=a.seam[2],
                   band=True)  # fmt: skip
    if a.refit:
        var.update(e_long_gpa=a.refit[0], thick_scale=a.refit[1])
    if a.two_lips:
        var["two_lips"] = True
    if a.body:
        var["body"] = a.body
    if a.k_contact:
        var["k_contact"] = a.k_contact
    if a.qs_hz:
        var["qs_hz"] = a.qs_hz
    if a.x_lip:
        var["x_lip_mm"] = a.x_lip
    if a.leak:
        var["leak"] = (a.leak[0] * 1e-6, a.leak[1] * 1e-6)
    return var


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["one", "run"])
    ap.add_argument("note", nargs="?", default="E2")
    ap.add_argument("dyn", nargs="?", default="pp")
    ap.add_argument("--notes", nargs="+", default=list(bn.FIRST_REGISTER))
    ap.add_argument("--dyns", nargs="+", default=["pp"])
    ap.add_argument("--seal", action="store_true")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--tag", default="rig2", help="the variant's name in play.json")
    ap.add_argument("--k-lip", type=float, default=1e8)
    ap.add_argument("--seam", type=float, nargs=3, metavar=("E_MM", "SLOPE", "POWER"),
                    help="the seam band (and its contact on the tube)")  # fmt: skip
    ap.add_argument("--refit", type=float, nargs=2, metavar=("E_GPA", "SCALE"))
    ap.add_argument("--two-lips", action="store_true", help="a player's two lips (same rest slit)")
    ap.add_argument("--body", choices=[*sorted(pl.GAZENGEL), "human auto"],
                    help="Gazengel lip behind each cushion (auto: by dynamic)")  # fmt: skip
    ap.add_argument("--k-contact", type=float, help="the contact penalty per vertex (default 1e5)")
    ap.add_argument("--qs-hz", type=float, help="reduced modes above this held quasi-static")
    ap.add_argument("--x-lip", type=float, help="the lip's place from the tip, mm (rest slit kept)")
    ap.add_argument("--leak", type=float, nargs=2, metavar=("A_MM2", "C_MM2"),
                    help="the lateral gaps' flow area (V2 fit: 0.453 0.128)")  # fmt: skip
    a = ap.parse_args()
    var = variant(a)
    if a.cmd == "one":
        row = one((a.note, a.dyn, a.seal, tuple(var.items())))
        show([row])
        print(json.dumps({k: v for k, v in row.items() if not isinstance(v, list)}, indent=1))
        return
    run(a.notes, a.dyns, a.seal, a.jobs, var)


if __name__ == "__main__":
    main()
