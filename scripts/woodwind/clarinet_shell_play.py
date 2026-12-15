# ruff: noqa: E501  (the tables' prints)
"""The clarinet's shell reed on today's clarinet: the same tube, fingers, tongue and breath, the
reed swapped (docs/woodwind/CLARINET_DEEP_REED_PLAN.md, the quick test: C-010 on).

``simulate(geo, ctl)`` stands in for ``clarinet.simulate``: the clarinet's bore and the controls
its player writes (``clarinet.perform``: the holes' areas, the tongue, the breath in pascals) go to
``tutti.woodwind.depth.shell_rust`` with ``clarinet_reed_shell``'s reed under one embouchure for
the take (as today's clarinet has), the lip's tissue as ``bassoon_lip_follow.TissueReed``'s viscous
pad. Nothing in the package changes; today's clarinet stays the clarinet.

The embouchure (``EMB``): the lip's line from the tip, the tip's opening at rest under it, the
pad over Avanzini & van Walstijn's 9 mm segment. The reed: ``clarinet_reed_shell`` with the
thickness x ``SCALE`` and the edges at ``EDGE`` of the centre line (design: fitted to Dalmont,
Gilbert & Ollivier 2003 Fig. 8's flow, 13 cm^3/s rms over 0.5-6 kPa, with the flow's coefficient;
fitted to the opening at the centre instead, the flow fell twice too fast above 3 kPa).

    uv run python scripts/woodwind/clarinet_shell_play.py reed                  # the build's facts
    uv run python scripts/woodwind/clarinet_shell_play.py notes [--notes G3 C5] [--vels 0.25]
    uv run python scripts/woodwind/clarinet_shell_play.py tune                  # the mouthpiece's length

Writes reports/woodwind/clarinet/deep_reed/shell/; built reeds in cache/woodwind/clarinet_shell_reed/.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import bassoon_lip_follow as lf  # noqa: E402  (TissueReed: the pad)
import clarinet_reed_shell as crs  # noqa: E402

from tutti.core import common  # noqa: E402
from tutti.woodwind import air, audit  # noqa: E402
from tutti.woodwind import bassoon_reed as br  # noqa: E402
from tutti.woodwind import clarinet as cl  # noqa: E402
from tutti.woodwind.depth import shell_rust  # noqa: E402

OUT = ROOT / "reports/woodwind/clarinet/deep_reed/shell"
CACHE = ROOT / "cache/woodwind/clarinet_shell_reed"
FS = air.FS_SIM
# The reed and the embouchure it was fitted under. design: fitted to Dalmont 2003 Fig. 8's flow
# (the thickness x SCALE, the edges at EDGE of the centre line, the lip's line; ``H0_REF_MM`` is
# that figure's opening at rest): 7 cm^3/s rms over 0.5-6 kPa with a flow coefficient of 0.61, a
# sharp slit's vena contracta. Fitted to the opening at the centre instead, the flow fell twice
# too fast above 3 kPa (the reed was silent at forte).
SCALE = 1.3
EDGE = 0.6
H0_REF_MM = 0.64
ETA = 0.05  # the wet cane's loss factor (provisional: model knowledge, as the oboe's)
SUBSTEPS = 4
K_CONTACT = 1e6  # the bassoon's converged contact
QS_HZ = 1.4e4  # modes above follow without inertia (the oboe's: the flow answers a step late)
N_MODES = 16
PAD_HALF_MM = 4.5  # the side slits are open to the mouth up to the lip's line less this
# (Avanzini & van Walstijn 2004 Table I: the lip's segment 9 mm)
# The lip's tissue: a viscous pad on the reed (``bassoon_lip_follow.TissueReed``). Gazengel et
# al. 2007 Table 1's medium human lip is 13 N s/m; as a pad of that strength under the lip's line
# (1.1e5 Pa s/m over 9 mm x 13 mm) it pins the reed and no note sounds (pad_search.json: every
# cell silent or 10-15 dB down). Behind the lip's line, at a quarter of it, every note sounds from
# mf up. design: chosen on 4 notes x 3 dynamics (the place and the strength are the player's).
PAD = "pad12-20_c3e4"
TONGUE_SHARE = 1.5  # the tongue's force at tongue = 1 over what shuts the tip at rest (design)
EMB = {"lip_mm": 12.0, "h0_mm": 0.5}  # the lip's line (Avanzini & van Walstijn: 12 mm from
# the tip, measured) and the tip's opening at rest under it (a dial: the lip's force)
LUMP_M3 = 0.0
TONGUE_ON_S = 0.008  # the oboe's (oboe_shell_play.TONGUE_ON_S)
# The mouthpiece's volume deficit as bore length for this reed (``tune``; today's clarinet's own
# is fitted with its lumped reed, which sweeps no air)
MP_SHORT_M: float | None = None
BODY_S = 0.35


def _key(emb: dict) -> str:
    head = [sorted(emb.items()), SCALE, EDGE, H0_REF_MM, ETA, SUBSTEPS, K_CONTACT, QS_HZ, N_MODES, PAD_HALF_MM,
            TONGUE_SHARE, list(crs.GRID), crs.LIP_R_M, crs.LIP_K_PA_M]  # fmt: skip
    h = hashlib.sha256(json.dumps(head).encode())
    for f in ("scripts/woodwind/clarinet_reed_shell.py", "tutti/woodwind/depth/reed_shell.py",
              "tutti/woodwind/depth/shell_reed.py"):  # fmt: skip
        h.update((ROOT / f).read_bytes())
    return h.hexdigest()[:16]


def build(emb: dict | None = None) -> tuple:
    """(the reed, the blade's Gauss points for the pad, the build's facts). Cached."""
    emb = dict(EMB if emb is None else emb)
    emb.pop("pad", None)  # the pad is the wrapper's, not the build's
    path = CACHE / f"{_key(emb)}.pkl"
    if path.exists():
        with path.open("rb") as fh:
            return pickle.load(fh)  # noqa: S301 (our own cache)
    lip_m, h0_m = emb["lip_mm"] * 1e-3, emb["h0_mm"] * 1e-3
    side_to = lip_m - PAD_HALF_MM * 1e-3
    pr = crs.pair(crs.blade(emb.get("scale", SCALE), emb.get("lay", 1.0),
                            edge_share=emb.get("edge", EDGE)))  # fmt: skip
    s = pr.sym
    # the flow's coefficient: Dalmont's flow under his embouchure (the lip at this line)
    z_ref, st_ref = crs.set_opening(pr, lip_m, H0_REF_MM * 1e-3)
    ref = crs.static_curve(pr, crs.lips_at(lip_m, z_ref), crs.P_LADDER, side_to, st_ref)
    cmp_ = crs.compare(ref)
    z, st = crs.set_opening(pr, lip_m, h0_m)
    lips = crs.lips_at(lip_m, z)
    rows = crs.static_curve(pr, lips, crs.P_LADDER, side_to, st)
    f = np.zeros(s.ndof)
    f[s.tip_row] = -0.1 / s.tip_row.size
    st_t = pr.solve(f, lips, st)
    tc = s.tip_centre
    give = float(st["ds"][tc] - st_t["ds"][tc]) / 0.1  # m per N on the tip row
    tongue_n = TONGUE_SHARE * h0_m / give
    crs.LayReed.side_to_m = side_to
    sr = crs.LayReed(pr, lips, 1.0 / FS, eta=ETA, n_modes=N_MODES, substeps=SUBSTEPS,
                     k_contact_n_m=K_CONTACT, quasi_static_hz=QS_HZ, tongue_n=tongue_n,
                     band_contact=True)  # fmt: skip
    g, bl = s._w_gp, s.blade
    gp = {"idx": g["idx"], "n": g["n"], "wt": g["wt"], "x": g["x"], "y": g["y"],
          "z_out": g["z_out"], "thick": bl.thickness(g["x"], g["y"]),
          "rho": np.array(bl.rho), "length": np.array(bl.length_m)}  # fmt: skip
    info = {"emb": emb, "lip_n": float(st["lip_n"][0]), "lip_area_mm2": float(st["lip_area_m2"][0] * 1e6),
            "coef": cmp_["coef"], "h_rms_um": cmp_["h_rms_um"], "u_rms_cm3_s": cmp_["u_rms_cm3_s"],
            "tongue_n": tongue_n, "area_rest_mm2": sr.area_rest * 1e6, "nr": int(sr.nr),
            "n_contact": int(sr.c_vert.size), "n_dyn": int((~sr._qs).sum()),
            "modes_hz": [float(v) for v in sr.omega[:10] / (2 * math.pi)],
            "side_to_mm": side_to * 1e3,
            "static": {k: rows[k] for k in ("dp_pa", "h_m", "tip_m2", "side_m2")}}  # fmt: skip
    CACHE.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as fh:
        pickle.dump((sr, gp, info), fh)
    return sr, gp, info


def pad_name(emb: dict) -> str:
    if "pad" in emb:  # the pad's own name (``bassoon_lip_follow.parse``), a dial
        return emb["pad"]
    return PAD


def geometry(geo=None):
    """Today's tuned clarinet with the mouthpiece's length this reed was tuned to."""
    geo = cl.tune(verbose=False) if geo is None else geo
    return geo if MP_SHORT_M is None else replace(geo, mp_short_m=MP_SHORT_M)


def simulate(geo, ctl, emb: dict | None = None, draw: int = 0) -> dict:
    """``clarinet.simulate``'s outputs ("radiated", "mouthpiece", "reed") with the shell reed."""
    emb = dict(EMB if emb is None else emb)
    sr, gp, info = build(emb)
    sr.reset()
    t = lf.TissueReed(sr, lf.parse(pad_name(emb)), gp)
    reed = br.BassoonReed(s0_m2=sr.flow_area_rest, smooth_s=0.0, inv_sc2=0.0, volume_m3=LUMP_M3,
                          flow_coef=info["coef"])  # fmt: skip
    if draw:
        ctl = replace(ctl, mouth_pa=ctl.mouth_pa * (1 + draw * 1e-13))
    # the take begins with the tongue being laid on the reed (today's player has it there from
    # the first sample: a step of force on this reed, a click 5-25 dB over the note)
    n = int(TONGUE_ON_S * FS)
    tg = np.array(ctl.tongue, float)
    tg[:n] *= 0.5 * (1 - np.cos(math.pi * np.arange(n) / n))
    ctl = replace(ctl, tongue=tg)
    out = shell_rust.simulate(geo.bore(), ctl, reed, t)
    out["rest_area_m2"] = sr.area_rest
    return out


def to48(x: np.ndarray) -> np.ndarray:
    from scipy import signal

    return signal.resample_poly(x, common.FS, FS)


def held(midi: int, vel: float, dur_s: float = 1.0, seed: int = 1):
    ev = [air.Event(0.02, midi, True, vel), air.Event(dur_s, midi, False)]
    return cl.perform(ev, dur_s + 0.01, seed=seed, ideal=True)


def judge(out: dict, midi: int, dur_s: float) -> dict:
    rad = to48(np.asarray(out["radiated"], float))
    fs = common.FS
    body = rad[int(BODY_S * fs) : int((dur_s - 0.02) * fs)]
    half = body.size // 2
    row = {"level_db": float(20 * math.log10(np.std(body) + 1e-12)),
           "grow_db": float(20 * math.log10((np.std(body[half:]) + 1e-12) / (np.std(body[:half]) + 1e-12)))}  # fmt: skip
    mp = np.asarray(out["mouthpiece"], float)[int(BODY_S * FS) : int((dur_s - 0.02) * FS)]
    row["mp_pa"] = float(np.std(mp))
    if row["mp_pa"] < 20.0:
        return row | {"state": "silent", "cents": None}
    tr = audit.track(rad, fs, midi, BODY_S, dur_s - 0.02)
    labels = list(tr.label)
    cents = tr.cents[np.isfinite(tr.cents)]
    p = np.abs(np.fft.rfft(np.hanning(body.size) * body)) ** 2
    f = np.fft.rfftfreq(body.size, 1 / fs)
    tot = float(p[f > 50].sum()) + 1e-30
    bands = [round(10 * math.log10(float(p[(f >= a) & (f < b)].sum()) / tot + 1e-30), 1)
             for a, b in ((50, 1000), (1000, 2000), (2000, 4000), (4000, 8000), (8000, 16000))]  # fmt: skip
    # the attack: the radiated envelope's time from the tongue's release to half the body's level
    env = np.abs(rad)
    k = int(0.004 * fs)
    env = np.convolve(env, np.ones(k) / k, mode="same")
    lvl = float(np.mean(env[int(BODY_S * fs) : int((dur_s - 0.02) * fs)]))
    i0 = int((0.02 + air.TONGUE_DELAY_S) * fs)
    above = np.flatnonzero(env[i0:] > 0.5 * lvl)
    return row | {"state": max(set(labels), key=labels.count) if labels else "none",
                  "note_share": round(labels.count("note") / max(len(labels), 1), 3),
                  "cents": float(np.median(cents)) if cents.size else None, "bands_db": bands,
                  "speak_ms": float(above[0] / fs * 1e3) if above.size else None}  # fmt: skip


def _note_job(args: tuple) -> dict:
    written, vel, which, emb, dur_s, mp_short, draw = args
    global MP_SHORT_M
    MP_SHORT_M = mp_short
    m = cl.midi_of(written) - cl.WRITTEN_SHIFT
    ctl = held(m, vel, dur_s)
    t0 = time.perf_counter()
    try:
        if which == "today":
            out = cl.simulate(cl.tune(verbose=False), ctl)
        else:
            out = simulate(geometry(), ctl, emb, draw)
    except Exception as exc:  # noqa: BLE001 (a row, not a dead batch)
        return {"note": written, "vel": vel, "reed": which, "error": repr(exc)[:200]}
    row = judge(out, m, dur_s)
    return row | {"note": written, "vel": vel, "reed": which, "emb": emb, "draw": draw,
                  "pm_pa": float(np.median(ctl.mouth_pa[int(0.3 * FS) : int(0.9 * FS)])),
                  "elapsed_s": time.perf_counter() - t0}  # fmt: skip


def show(rows: list[dict]) -> None:
    print(
        "note  vel   reed   | kPa  | state    cents | level dB grow | speak ms | <1k  1-2k  2-4k  4-8k 8-16k | s"
    )
    for r in rows:
        head = f"{r['note']:4s} {r['vel']:.2f}  {r['reed']:6s} {(r.get('emb') or {}).get('pad', ''):16s}"
        if "error" in r:
            print(head, "|", r["error"])
            continue
        c, sp = r.get("cents"), r.get("speak_ms")
        bands = " ".join(f"{v:5.1f}" for v in r.get("bands_db", []))
        print(f"{head} | {r['pm_pa'] / 1e3:4.2f} | {r['state']:8s} {'' if c is None else f'{c:+5.0f}':>5s} | "
              f"{r['level_db']:6.1f} {r['grow_db']:+5.1f} | {'' if sp is None else f'{sp:6.0f}':>6s}   | "
              f"{bands} | {r['elapsed_s']:.0f}")  # fmt: skip


def run(jobs_: list[tuple], jobs: int) -> list[dict]:
    if jobs <= 1:
        return [_note_job(j) for j in jobs_]
    with ProcessPoolExecutor(jobs) as ex:
        return list(ex.map(_note_job, jobs_))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("reed", "notes", "tune"))
    ap.add_argument("--notes", nargs="+", default=["G3", "C5"])
    ap.add_argument("--vels", nargs="+", type=float, default=[0.25])
    ap.add_argument("--lip", type=float, default=EMB["lip_mm"])
    ap.add_argument("--h0", type=float, default=EMB["h0_mm"])
    ap.add_argument("--dur", type=float, default=1.0)
    ap.add_argument("--mp", type=float, default=None, help="the mouthpiece's deficit, mm")
    ap.add_argument("--mps", nargs="+", type=float, default=None)
    ap.add_argument("--draws", type=int, default=1)
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--no-today", action="store_true")
    ap.add_argument("--out", default="notes")
    ap.add_argument("--scale", type=float, default=None)
    ap.add_argument("--edge", type=float, default=None)
    ap.add_argument("--pads", nargs="+", default=None, help="pad names (bare, pad12-20_c3e4)")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    emb = {"lip_mm": a.lip, "h0_mm": a.h0}
    if a.scale is not None:
        emb["scale"] = a.scale
    if a.edge is not None:
        emb["edge"] = a.edge
    mp = None if a.mp is None else a.mp * 1e-3
    if a.cmd == "reed":
        t0 = time.perf_counter()
        _, _, info = build(emb)
        print(json.dumps({k: v for k, v in info.items() if k != "static"}, indent=1))
        print(f"{time.perf_counter() - t0:.0f} s")
        return
    build(emb)  # once, before the pool
    if a.cmd == "notes":
        jobs_ = []
        for n in a.notes:
            for v in a.vels:
                if not a.no_today:
                    jobs_.append((n, v, "today", emb, a.dur, None, 0))
                for pad in a.pads or [None]:
                    e = emb if pad is None else emb | {"pad": pad}
                    jobs_ += [(n, v, "shell", e, a.dur, mp, k) for k in range(a.draws)]
        rows = run(jobs_, a.jobs)
        show(rows)
        path = OUT / f"{a.out}.json"
        old = json.loads(path.read_text(encoding="utf-8"))["rows"] if path.exists() else []
        path.write_text(json.dumps({"rows": old + rows}, indent=1), encoding="utf-8", newline="\n")
    else:
        base = cl.tune(verbose=False).mp_short_m
        mps = [base + d * 1e-3 for d in (a.mps or [0.0, 4.0, 8.0, 12.0])]
        jobs_ = [(n, v, "shell", emb, a.dur, m, 0) for m in mps for n in a.notes for v in a.vels]
        rows = run(jobs_, a.jobs)
        print(f"today's mouthpiece deficit {base * 1e3:.2f} mm")
        k = len(a.notes) * len(a.vels)
        for i, m in enumerate(mps):
            part = rows[i * k : (i + 1) * k]
            cs = [r.get("cents") for r in part]
            ok = [c for c in cs if c is not None]
            print(f"deficit {m * 1e3:6.2f} mm: " + " ".join("  -- " if c is None else f"{c:+5.0f}" for c in cs)
                  + (f" | mean {np.mean(ok):+5.1f} rms about it {np.std(ok):4.1f}" if ok else ""))  # fmt: skip
        (OUT / "tune.json").write_text(
            json.dumps({"rows": rows}, indent=1), encoding="utf-8", newline="\n"
        )


if __name__ == "__main__":
    main()
