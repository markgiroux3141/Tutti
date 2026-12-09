"""The reed walk (the user's idea, 2026-12-08): the practising player's random walk taken to the
reed itself. An outer (1 + lambda) evolution strategy changes how the reed is made (its stiffness,
the grain's anisotropy, the scrape's thickness, the tip opening, the seam band, its own loss, the
lips' tissue loss and their place); on each reed the practising player
(``bassoon_practice_live``) walks its embouchure live, in the note, as before (the embouchure
walks too: each reed needs its own). A reed is scored on a few notes by:

- the pp the player holds at the walk's end (the live ear's score of the held state: H0's level
  band re that reed's own ff, the bands re < 500 Hz against the players', never shut, in tune);
- that reed's ff tone: its radiated bands re < 500 Hz against the players' ff (TinySOL, Iowa),
  every dB beyond 3 costing 0.5 (the ff's fizz, hb/README.md section 10), and an ff at all.

Nothing here is a default: the reeds found are candidates for the ear.

    uv run python scripts/woodwind/bassoon_reed_walk.py --notes C2 G2 D3 --gens 10 --lam 4
    # a generation: lam x notes walks at once (~25 min at 12 jobs with walk-s 12)

-> reports/woodwind/bassoon/reed_walk/<name>.json (every reed tried, the parent, the step; resumes),
<name>_best_<note>.wav (the best reed's sessions, -20 LUFS)."""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import bassoon_practice_live as pl  # noqa: E402
import numpy as np  # noqa: E402

from tutti.core.common import rng  # noqa: E402

OUT = ROOT / "reports/woodwind/bassoon/reed_walk"
TARGET = ROOT / "reports/woodwind/bassoon/human/target.json"
# name: (low, high, log scale, today's reed, source). Today's: the seam reed (pl.SEAM, the rig's
# fit), Grothe's bare loss (eta x 1), no lip loss, the lips at Grothe's rig place.
# fmt: off
STRUCT = {
    "e_long_gpa": (1.0, 5.0, True, 1.671,
                   "Ukshini & Dirckx 2020: wet cane 3.1 +- 0.4, dry 5.0 GPa; the rig's synthetic "
                   "fit 1.67; below 1.5 provisional (a soft reed)"),
    "e_ratio": (0.03, 0.30, True, 0.2533,  # today's: rig2.json's row (the prior, rounded)
                "Ukshini & Dirckx 2020 Table 2: wet cane 0.1 / 3.1 = 0.03, synthetic 1.9 / 7.5"),
    "thick_scale": (0.8, 1.5, False, 1.1392,
                    "provisional: the scrape +-30 % around the rig's fit (1.14 x Ewell's mean)"),
    "a_tip_mm": (0.5, 0.9, False, 0.69277,  # today's: bassoon_reed_shell.A_TIP_BARE
                 "provisional: model knowledge (tip openings ~1.0-1.8 mm; the rig's 1.39)"),
    "seam_m": (0.2e-3, 0.8e-3, False, 0.45e-3,
               "provisional: the seam band (unsourced, fit 0.45 mm)"),
    "eta_x": (0.5, 4.0, True, 1.0,
              "the reed's loss x Grothe's Qr 4.3 (H4 swept 2-4 x); below 1 provisional"),
    "lip_loss": (0.0, 3.0, False, 0.0, "Gazengel 2007: the lips' zeta 0.64-1.08 -> 1.3-2.2"),
    "x_lip_mm": (6.0, 13.0, False, 10.75, "provisional: the lips' place from the tip (rig 10.75)"),
}
# fmt: on
NAMES = list(STRUCT)
FF_SLACK_DB, FF_COST = 3.0, 0.5
NO_FF, NO_PP = 60.0, 50.0  # a note with no ff on this reed; a walk that broke
# the ff's bites, tried in turn: (session mode, the lip force x b3's paired forces); provisional
FF_LADDER = (("ff", 1.0), ("ff_mf", 1.0), ("ff", 0.6), ("ff", 1.6))


def to_struct(z: np.ndarray) -> dict:
    out = {}
    for k, zi in zip(NAMES, np.clip(z, 0, 1), strict=True):
        lo, hi, lg, _, _ = STRUCT[k]
        out[k] = math.exp(math.log(lo) + zi * math.log(hi / lo)) if lg else lo + zi * (hi - lo)
    return out


def to_z(s: dict) -> np.ndarray:
    z = []
    for k in NAMES:
        lo, hi, lg, _, _ = STRUCT[k]
        z.append(math.log(s[k] / lo) / math.log(hi / lo) if lg else (s[k] - lo) / (hi - lo))
    return np.clip(np.array(z), 0, 1)


TODAY = {k: v[3] for k, v in STRUCT.items()}


def split(s: dict) -> tuple[dict, float]:
    """The session's structure dict (build keys) and the lips' place (a session argument)."""
    st = {k: float(v) for k, v in s.items() if k != "x_lip_mm"}
    return st, float(s["x_lip_mm"])


def ff_miss(note: str, live: dict) -> tuple[float, list]:
    """The ff's radiated bands re < 500 Hz minus the players' ff (mean of TinySOL, Iowa): dB beyond
    FF_SLACK_DB, summed over the four bands."""
    per = json.loads(TARGET.read_text(encoding="utf-8"))["per_note"]
    bd = live["rad_bands_db"]
    ours = np.array(bd[1:]) - bd[0]
    ref = [per[s][f"{note} ff"]["tilt"] for s in pl.REAL_SETS[:2] if f"{note} ff" in per.get(s, {})]
    if not ref:
        return 0.0, []
    d = ours - np.mean(ref, axis=0)
    return float(np.sum(np.maximum(0.0, np.abs(d) - FF_SLACK_DB))), [round(float(x), 1) for x in d]


def is_note(lv: dict) -> bool:
    return lv["level_db"] > 20 and lv["harm_share"] > 0.5 and lv["odd_share"] > 0.1


def safe(args: tuple) -> dict:
    try:
        return pl.session(args)
    except Exception as e:  # noqa: BLE001 (a reed the shell can't build or play)
        return {"note": args[0], "error": repr(e)[:300]}


def evaluate(ex, reeds: list[dict], notes: list[str], walk_s: float, seed: int) -> list[dict]:
    """Every reed on every note: its ff, the first of FF_LADDER that plays the note (a player bites
    a new reed as it needs: today's ff lips, the mf lips at the ff breath, lighter, harder), then
    the practising player's walk to pp from that bite's mf, on the notes that have an ff. Returns
    per reed its score and parts."""
    pairs = [(i, n) for i in range(len(reeds)) for n in notes]
    ffs: dict = {}
    todo = pairs
    for step, (kind, lip_x) in enumerate(FF_LADDER):
        jobs = []
        for i, n in todo:
            st, x = split(reeds[i])
            jobs.append((n, kind, None, 0, 0.0, x, None, "pp", st | {"lip_x": lip_x}))
        for (i, n), r in zip(todo, ex.map(safe, jobs), strict=True):
            ok = "error" not in r and is_note(r["live"])
            if ok or step == len(FF_LADDER) - 1:
                ffs[(i, n)] = {"ok": ok, "kind": kind, "lip_x": lip_x, **({"live": r["live"],
                               "level_db": r["level_db"]} if ok else {})}  # fmt: skip
        todo = [p for p in todo if p not in ffs]
    walk = [p for p in pairs if ffs[p]["ok"]]
    jobs = []
    for i, n in walk:
        st, x = split(reeds[i])
        st |= {"lip_x": ffs[(i, n)]["lip_x"]}
        jobs.append((n, "walk", ffs[(i, n)]["live"], seed, walk_s, x, None, "pp", st))
    sessions = dict(zip(walk, ex.map(safe, jobs), strict=True))
    out = []
    for i, s in enumerate(reeds):
        per = {}
        for n in notes:
            f = ffs[(i, n)]
            if not f["ok"]:
                per[n] = {"score": NO_FF, "why": "no ff"}
                continue
            miss, d = ff_miss(n, f["live"])
            r = sessions[(i, n)]
            if "error" in r:
                per[n] = {"score": NO_PP + FF_COST * miss, "why": r["error"], "ff_d": d}
                continue
            held = [e for e in r["log"] if e.get("held")]
            kept = [e for e in r["log"] if e.get("kept")]
            pp = held[-1]["score"] if held else (min(e["score"] for e in kept) + 5 if kept
                                                 else NO_PP)  # fmt: skip
            end = held[-1] if held else {}
            per[n] = {"score": pp + FF_COST * miss, "pp": pp, "ff_miss": miss, "ff_d": d,
                      "ff_kind": f["kind"], "lip_x": f["lip_x"], "held": bool(held),
                      "re_ff_db": end.get("rad_re_ff_db"), "tilt": end.get("rad_tilt_db"),
                      "cents": end.get("cents"), "shut": end.get("shut"),
                      "params": end.get("params"), "rad": r["rad"],
                      "fs_rad": r["fs_rad"]}  # fmt: skip
        out.append({"struct": s, "score": float(np.mean([p["score"] for p in per.values()])),
                    "per": per})  # fmt: skip
    return out


def strip(rec: dict) -> dict:
    return {**rec, "per": {n: {k: v for k, v in p.items() if k not in ("rad", "fs_rad")}
                           for n, p in rec["per"].items()}}  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--notes", nargs="+", default=["C2", "G2", "D3"])
    ap.add_argument("--gens", type=int, default=10)
    ap.add_argument("--lam", type=int, default=4)
    ap.add_argument("--sigma", type=float, default=0.15, help="the first step (normalized)")
    ap.add_argument("--walk-s", type=float, default=12.0)
    ap.add_argument("--seed", type=int, default=1, help="the inner walks' seed (common to reeds)")
    ap.add_argument("--name", default="walk1")
    ap.add_argument("--jobs", type=int, default=12)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{a.name}.json"
    st = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {
        "notes": a.notes, "walk_s": a.walk_s, "seed": a.seed, "sigma": a.sigma, "gen": 0,
        "parent": None, "tried": [], "sources": {k: v[4] for k, v in STRUCT.items()}}  # fmt: skip
    g = rng(a.seed, f"reed walk {a.name}")
    for _ in range(st["gen"] * a.lam * len(NAMES)):  # resume: the same draws
        g.standard_normal()
    with ProcessPoolExecutor(max_workers=a.jobs) as ex:
        while st["gen"] < a.gens:
            t0 = time.perf_counter()
            par = st["parent"]
            zp = to_z(par["struct"] if par else TODAY)
            kids = [zp + st["sigma"] * g.standard_normal(len(NAMES)) for _ in range(a.lam)]
            reeds = [to_struct(np.clip(z, 0, 1)) for z in kids]
            if par is None:  # the first generation: today's reed is the parent, played too
                reeds = [dict(TODAY)] + reeds[1:]
            res = evaluate(ex, reeds, st["notes"], st["walk_s"], st["seed"])
            won = False
            if par is None:
                st["parent"], won = strip(res[0]), True  # its sessions written below
                st["today"] = strip(res[0])  # kept: the walk's yardstick (walk2 lost it)
                best_rads = {n: p for n, p in res[0]["per"].items() if "rad" in p}
                res = res[1:]
            grew = False
            for r in res:
                st["tried"].append({"gen": st["gen"], **strip(r)})
                if r["score"] < st["parent"]["score"]:
                    st["parent"], won, grew = strip(r), True, True
                    best_rads = {n: p for n, p in r["per"].items() if "rad" in p}
            st["sigma"] = float(np.clip(st["sigma"] * (1.3 if grew else 0.85), 0.03, 0.4))
            st["gen"] += 1
            path.write_text(json.dumps(st, indent=1, default=float), encoding="utf-8",
                            newline="\n")  # fmt: skip
            if won:
                for n, q in best_rads.items():
                    pl.write_wav(OUT / f"{a.name}_best_{n}.wav", q["rad"], q["fs_rad"])
            p = st["parent"]
            print(f"gen {st['gen']}: best {p['score']:.1f} "
                  f"{ {k: round(v, 4) for k, v in p['struct'].items()} } | tried "
                  f"{[round(r['score'], 1) for r in res]} sigma {st['sigma']:.3f} "
                  f"[{time.perf_counter() - t0:.0f} s]", flush=True)  # fmt: skip
            for n, q in p["per"].items():
                print(f"   {n}: { ({k: v for k, v in q.items() if k != 'params'}) }", flush=True)


if __name__ == "__main__":
    main()
