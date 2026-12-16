# ruff: noqa: E501  (the tables' prints and sources)
"""The clarinet's lip, the cheap check (step 2 of docs/woodwind/CLARINET_LIP_HANDOFF.md, 2026-12-16).

The model's own reach, no engine edit: a held note played by today's player (``cp.PLAIN``, the breath
law on the take's base p_M: the controls are made at the clarinet's embouchure), then simulated with
the embouchure moved for the whole take. Per note, dynamic and embouchure: the pitch held (cents re
equal temperament, A4 = 440), the level (dB re the same take at today's embouchure) and whether the
note holds (no death, no other regime).

The embouchures, as a lip firmer or looser than today's (H0 0.6 mm, p_M 6 kPa: Dalmont, Gilbert &
Ollivier 2003's middle, ``clarinet.EMBOUCHURE``):

- ``lay``: Gazengel et al. 2025 (Acta Acustica 9, 5): a lip force is a static pressure on the reed,
  the stiffness K = p_M / H0 fixed (1e7 Pa/m), so p_M = K H0; the lay fixed, so the roll starts at
  the same opening (0.415 x 0.6 mm) with the same curvature (``air.ROLL_START`` / ``ROLL_GAIN``
  rescaled per take).
- ``scaled``: K fixed, the roll scaled with H0 as ``air.simulate`` does today (the shape of the
  characteristic kept in H0's units).
- ``table``: Dalmont & Frappé 2007 (via Dalmont, Guillemain & Taillard 2012, Table 1): p_M
  interpolated in their h0, scaled so their 0.6 mm is our 6 kPa (design: their reed, mouthpiece and
  cylinder are not ours); K = p_M / H0 rises as the lip firms, the roll scaled as today.

Run: ``uv run python scripts/woodwind/clarinet_lip_reach.py run`` (writes
reports/woodwind/clarinet/lip/reach.json) then ``... show``.
"""

from __future__ import annotations

import argparse
import functools
import json
import math

import numpy as np

from tutti.core.common import REPO
from tutti.woodwind import air
from tutti.woodwind import clarinet as cl
from tutti.woodwind import clarinet_player as cp

FS = air.FS_SIM
OUT = REPO / "reports" / "woodwind" / "clarinet" / "lip"

# Concert Bb5, Ab5, G5, F5 (written C6, Bb5, A5, G5) and a chalumeau note, concert G3 (written A3).
NOTES = {82: "Bb5", 80: "Ab5", 79: "G5", 77: "F5", 55: "G3"}
DYNAMICS = {"p": 0.12, "f": 0.6}  # the clarinet's velocities (``cp.Note``)
H0_MM = (0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.80)
VARIANTS = ("lay", "scaled", "table")
SEEDS = (1, 2)
ONSET_S, DUR_S = 0.2, 2.0
JUDGE_FROM_S = 0.8  # s: the held note's window, to its key's release - 0.05 s
DEATH_DB = 10.0  # design, as clarinet_soft_probe.py: a dip this deep is heard as a break
FLIP_C = 50.0  # design, as clarinet_soft_probe.py

# Dalmont & Frappé 2007's Table 1 (h0 mm, pM hPa), via Dalmont, Guillemain & Taillard 2012
DF_H0_MM = (0.28, 0.41, 0.49, 0.68, 0.73, 0.86, 1.10)
DF_PM_HPA = (51.7, 60.3, 61.1, 66.7, 71.0, 74.4, 73.8)

P_M0, H00 = cl.EMBOUCHURE[0], cl.EMBOUCHURE[1]
K0 = P_M0 / H00


def embouchure(variant: str, h0_mm: float) -> tuple[float, float, float, float]:
    """(p_M Pa, H0 m, ROLL_START, ROLL_GAIN) for a take."""
    h0 = h0_mm * 1e-3
    rs, rg = air.ROLL_START, air.ROLL_GAIN
    if variant == "lay":
        # h_roll = ROLL_START H0 and the roll's pressure p_M ROLL_GAIN ((h_c - h) / H0)^2 kept at
        # today's absolute place and curvature: ROLL_START' H0 = ROLL_START H00 and
        # K H0 ROLL_GAIN' / H0^2 = K H00 ROLL_GAIN / H00^2
        return K0 * h0, h0, rs * H00 / h0, rg * h0 / H00
    if variant == "scaled":
        return K0 * h0, h0, rs, rg
    if variant == "table":
        pm = np.interp(h0_mm, DF_H0_MM, DF_PM_HPA) / np.interp(H00 * 1e3, DF_H0_MM, DF_PM_HPA)
        return P_M0 * float(pm), h0, rs, rg
    raise ValueError(variant)


@functools.lru_cache(maxsize=64)
def _controls(midi: int, vel: float, seed: int):
    return cp.controls([cp.Note(midi, ONSET_S, DUR_S, vel=vel)], cp.PLAIN, seed=seed)


def _hz(x: np.ndarray, f0: float) -> tuple[float, float]:
    """(the low-passed pitch, the frame's strongest spectral peak) in Hz."""
    f = air.pitch_hz(x, FS, f0)
    spec = np.abs(np.fft.rfft((x - x.mean()) * np.hanning(x.size), 8 * x.size))
    fr = np.fft.rfftfreq(8 * x.size, 1 / FS)
    band = fr > 0.4 * f0
    return f, float(fr[band][np.argmax(spec[band])])


def take(job: tuple) -> dict:
    variant, midi, dyn, h0_mm, seed = job
    perf = _controls(midi, DYNAMICS[dyn], seed)
    geo = _geo()
    pm, h0, rs, rg = embouchure(variant, h0_mm)
    keep = cl.REED_P_M_PA, cl.REED_H0_M, air.ROLL_START, air.ROLL_GAIN
    try:
        cl.REED_P_M_PA, cl.REED_H0_M, air.ROLL_START, air.ROLL_GAIN = pm, h0, rs, rg
        out = cl.simulate(geo, perf.ctl)
    finally:
        cl.REED_P_M_PA, cl.REED_H0_M, air.ROLL_START, air.ROLL_GAIN = keep
    x = np.asarray(out["mouthpiece"], float)
    r = np.asarray(out["radiated"], float)
    f0 = 440 * 2 ** ((midi - 69) / 12)
    a, b = int(JUDGE_FROM_S * FS), int((perf.keys[0][1] - 0.05) * FS)
    w = int(0.1 * FS)
    hz, peak = zip(*(_hz(x[i : i + w], f0) for i in range(a, b - w + 1, w)), strict=True)
    k = int(0.02 * FS)
    seg = r[int(0.5 * FS) : b]
    fr_db = 10 * np.log10(np.mean(seg[: seg.size // k * k].reshape(-1, k) ** 2, axis=1) + 1e-30)
    return {
        "job": list(job),
        "p_m_pa": pm,
        "breath_pa": float(np.median(perf.ctl.mouth_pa[a:b])),
        "level_db": float(10 * np.log10(np.mean(r[a:b] ** 2) + 1e-30)),
        "min_frame_db": float(fr_db.min() - np.median(fr_db)),
        "hz": [float(h) for h in hz],
        "peak_hz": list(peak),
    }


@functools.lru_cache(maxsize=1)
def _geo():
    return cl.tune(verbose=False)


def judge(t: dict, base: dict | None) -> dict:
    midi = t["job"][1]
    f0 = 440 * 2 ** ((midi - 69) / 12)
    hz = np.array(t["hz"], float)
    c = 1200 * np.log2(hz / f0)
    pk = 1200 * np.log2(np.array(t["peak_hz"]) / hz)
    med = float(np.nanmedian(c)) if np.any(np.isfinite(c)) else float("nan")
    flip = bool(
        np.any(~np.isfinite(c))
        or np.any(np.abs(c - med) > FLIP_C)
        or np.any(np.abs(pk) > FLIP_C)  # the strongest peak is not the note's: another regime
    )
    dead = t["min_frame_db"] < -DEATH_DB or (
        base is not None and t["level_db"] < base["level_db"] - 40
    )
    return {
        "cents": round(med, 1),
        "spread_c": round(float(np.nanmax(c) - np.nanmin(c)), 1)
        if np.any(np.isfinite(c))
        else None,
        "level_db": None if base is None else round(t["level_db"] - base["level_db"], 2),
        "dead": bool(dead),
        "flip": flip,
    }


def run(workers: int) -> None:
    from concurrent.futures import ProcessPoolExecutor

    _geo()  # the cached tuning, once, before the pool (today's embouchure: no re-fit)
    jobs = [
        (v, m, d, h, s)
        for v in VARIANTS
        for m in NOTES
        for d in DYNAMICS
        for h in H0_MM
        for s in SEEDS
    ]
    jobs = [j for j in jobs if not (j[0] != "lay" and j[3] == 0.60)]  # one base take a cell
    res = []
    with ProcessPoolExecutor(workers) as pool:
        for k, r in enumerate(pool.map(take, jobs, chunksize=1)):
            res.append(r)
            if (k + 1) % 50 == 0:
                print(f"  {k + 1} / {len(jobs)}", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "reach.json").write_text(json.dumps(res, indent=0), encoding="utf-8")
    show()


def show() -> None:
    res = json.loads((OUT / "reach.json").read_text(encoding="utf-8"))
    by = {tuple(r["job"]): r for r in res}
    for v in VARIANTS:
        print(
            f"\n== {v}: H0 (mm) -> cents re ET / dB re today's embouchure (x dead, ~ flip); seeds {SEEDS}"
        )
        print("note dyn  " + "".join(f"{h:>12.2f}" for h in H0_MM))
        pm_row = "".join(f"{embouchure(v, h)[0] / 1e3:>12.2f}" for h in H0_MM)
        print(f"p_M kPa   {pm_row}")
        for m, name in NOTES.items():
            for d in DYNAMICS:
                cells = []
                for h in H0_MM:
                    js = []
                    for s in SEEDS:
                        key = (v if h != 0.60 else "lay", m, d, h, s)
                        base = by[("lay", m, d, 0.60, s)]
                        js.append(judge(by[key], base))
                    c = np.nanmedian([j["cents"] for j in js])
                    lv = np.median([j["level_db"] for j in js])
                    mark = (
                        "x"
                        if any(j["dead"] for j in js)
                        else "~"
                        if any(j["flip"] for j in js)
                        else " "
                    )
                    cells.append(
                        f"{c:+6.0f}{lv:+5.1f}{mark}" if math.isfinite(c) else f"{'--':>11} "
                    )
                br = by[("lay", m, d, 0.60, SEEDS[0])]["breath_pa"] / 1e3
                print(f"{name:4} {d} {br:4.2f}kPa" + "".join(f"{c:>12}" for c in cells))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--workers", type=int, default=12)
    sub.add_parser("show")
    a = ap.parse_args()
    run(a.workers) if a.cmd == "run" else show()
