"""The practising player (the user's idea, 2026-12-08; reports/woodwind/bassoon/hb/README.md
section 9): a player looking for a pp the way a human does while practising, by trying embouchures
and keeping what sounds better. The deep shell reed on the tube; each try a full run
(``bassoon_shell_play.one``); a (1 + lambda) evolution strategy over the degrees of freedom a human
moves, inside physical ranges.

The ear (lower is better), against the human target (reports/woodwind/bassoon/human/README.md H0):
- a whole note (no octave, squeak, silence): else a large penalty;
- its level re our own ff of the same note (the shell, Bn1's ff breath, the ff lips) inside the
  humans' -17..-11 dB;
- its energy above 1 kHz within 3 dB of TinySOL's pp of the note (the target's same measure);
- in tune within 25 c; never shut (a real pp doesn't beat: the hand of God).

The degrees of freedom (normalized to [0, 1]; ranges and their sources in DOF): the breath, the
lower lip's force, the upper lip's share of it, the lips' place from the tip, the overbite, the
lips' mass, compliance and damping (their tension). Optionally the magic lag (--lag-us, fixed).

    uv run python scripts/woodwind/bassoon_practice.py --notes C3 --gens 12 --lam 12 --seed 1
    # ~3 min a generation with 12 jobs (each try ~2-3 min under load)

-> reports/woodwind/bassoon/practice/<note>_s<seed>.json (every try), <note>_s<seed>_best.wav (the
best try at -20 LUFS) and ff_ref.json (our ff per note)."""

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

import numpy as np  # noqa: E402

from tutti.core.common import FS, rng  # noqa: E402

OUT = ROOT / "reports/woodwind/bassoon/practice"
TARGET = ROOT / "reports/woodwind/bassoon/human/target.json"
SEAM = {"k_lip": 1e9, "seam_m": 0.45e-3, "seam_slope": 0.09, "seam_power": 1.0, "band": True,
        "e_long_gpa": 1.671, "thick_scale": 1.1392, "k_contact": 1e6, "qs_hz": 2e4}  # fmt: skip
# name: (low, high, log scale, source)
DOF = {
    "pm_kpa": (1.0, 2.8, False, "Fuks & Sundberg 1999 Bn1: pp 1.3-2.2, ff 2.5-3.7 kPa"),
    "lip_n": (0.4, 8.0, True, "Grothe 2015 lip forces, ff 0.58 .. pp 6 N (b3.lip_force_n)"),
    "upper_share": (0.25, 1.5, False, "provisional: the upper lip's force re the lower's"),
    "x_lip_mm": (5.0, 14.0, False, "provisional: the lips' place from the tip (rig 10.75)"),
    "overbite_mm": (-2.0, 4.0, False, "provisional: the upper lip further from the tip"),
    "m_g": (2.0, 6.3, False, "Gazengel 2007 human lips: 2.0-6.3 g"),
    "comp_um_n": (11.0, 300.0, True, "Gazengel 2007: 11-300 um/N"),
    "c_ns_m": (2.0, 29.0, True, "Gazengel 2007: 5.8-29 N s/m; down to 2 provisional"),
}
NAMES = list(DOF)


def to_params(z: np.ndarray) -> dict:
    out = {}
    for k, zi in zip(NAMES, np.clip(z, 0, 1), strict=True):
        lo, hi, lg, _ = DOF[k]
        out[k] = math.exp(math.log(lo) + zi * math.log(hi / lo)) if lg else lo + zi * (hi - lo)
    return out


def to_z(p: dict) -> np.ndarray:
    z = []
    for k in NAMES:
        lo, hi, lg, _ = DOF[k]
        z.append(math.log(p[k] / lo) / math.log(hi / lo) if lg else (p[k] - lo) / (hi - lo))
    return np.clip(np.array(z), 0, 1)


def run(args: tuple) -> dict:
    """One try: the note, the dynamic's name for the reed's setup, params (or None: our ff),
    lag_us. Returns the shell's row and its radiated sound (48 kHz, after the attack)."""
    note, params, lag_us = args
    import bassoon_b3 as b3
    import bassoon_reed_lab as lab
    import bassoon_shell_play as sp

    sp.CACHE_BUILDS = False
    if not hasattr(b3, "_practice0"):  # this process' originals, patched per try below
        b3._practice0 = (b3.play, b3.breath_pa, b3.lip_force_n)
    play0, b3.breath_pa, b3.lip_force_n = b3._practice0
    stash = {}

    def play(*a, **k):
        stash["r"] = play0(*a, **k)
        return stash["r"]

    b3.play = play
    if params is None:  # our ff: Bn1's breath, the ff lip force, the player's ff lips
        var = dict(SEAM, tag="ff", two_lips=True, body="human auto")
        row = sp.one((note, "ff", True, tuple(var.items())))
    else:
        m = b3.midi(note)
        b3.breath_pa = lambda _m, _d, _p=params["pm_kpa"] * 1e3: _p
        b3.lip_force_n = lambda _m, _d="mf", _l="mean", _f=params["lip_n"]: _f
        var = dict(SEAM, tag="practice", two_lips=True, x_lip_mm=params["x_lip_mm"],
                   overbite_mm=params["overbite_mm"], upper_share=params["upper_share"],
                   body_mkc=(params["m_g"], params["c_ns_m"], params["comp_um_n"]))  # fmt: skip
        if lag_us:
            var["lag_us"] = lag_us
        try:
            row = sp.one((note, "pp", True, tuple(var.items())))
        except Exception as e:  # noqa: BLE001 (a lip that can't be set, a reed that blows up)
            return {"failed": repr(e)[:200], "params": params, "midi": m}
    rad = np.asarray(stash["r"]["radiated"][int(b3.BODY_S * lab.FS_RAD) :], np.float32)
    keep = ("whole", "sounds", "regimes", "cents", "closed", "level_db", "above_1k_db",
            "above_2k_db", "prms_over_pm", "lip_n", "open_min", "tilt")  # fmt: skip
    return {"params": params, **{k: row.get(k) for k in keep}, "rad": rad}


def ear(row: dict, ff_db: float, ts_1k: float) -> tuple[float, dict]:
    """The practising ear: a score (lower better) and its parts."""
    if row.get("failed") or not row.get("sounds"):
        return 100.0, {"why": row.get("failed", "silent")}
    if not row.get("whole"):
        return 50.0, {"why": "/".join(dict.fromkeys(row.get("regimes") or []))}
    lv = row["level_db"] - ff_db
    br = row["above_1k_db"] - ts_1k
    c = row["cents"] if row["cents"] is not None else 0.0
    parts = {
        "level": max(0.0, lv + 11.0) + max(0.0, -17.0 - lv),
        "bright": max(0.0, abs(br) - 3.0),
        "tune": max(0.0, abs(c) - 25.0) / 10.0,
        "shut": 20.0 * row["closed"],
    }
    return sum(parts.values()), {**parts, "re_ff_db": lv, "re_tinysol_1k_db": br, "cents": c}


def write_wav(path: Path, rad: np.ndarray) -> None:
    import soundfile as sf
    from scipy import signal

    from tutti.core.common import loudness_gain

    x = signal.resample_poly(np.asarray(rad, float), FS, 48000) if FS != 48000 else rad
    x = np.asarray(x, float)
    f = int(0.02 * FS)
    x[:f] *= np.linspace(0, 1, f)
    x[-f:] *= np.linspace(1, 0, f)
    sf.write(path, (x * loudness_gain(x)).astype(np.float32), FS)


def start_params(note: str) -> dict:
    """Today's pp player: Bn1's pp breath, the pp lip force, two lips at the rig's place, equal,
    Gazengel's 'human high' (the stiff lip 'human auto' gives pp)."""
    import bassoon_b3 as b3

    m = b3.midi(note)
    return {"pm_kpa": b3.breath_pa(m, "pp") / 1e3, "lip_n": b3.lip_force_n(m, "pp", "paired"),
            "upper_share": 1.0, "x_lip_mm": 10.75, "overbite_mm": 0.0, "m_g": 2.0,
            "comp_um_n": 11.0, "c_ns_m": 29.0}  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--notes", nargs="+", default=["C3"])
    ap.add_argument("--gens", type=int, default=12)
    ap.add_argument("--lam", type=int, default=12, help="tries a generation (run in parallel)")
    ap.add_argument("--sigma", type=float, default=0.15, help="the first step, in [0, 1] units")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--lag-us", type=float, default=None, help="the magic lag (not physics)")
    ap.add_argument("--jobs", type=int, default=12)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    ts = json.loads(TARGET.read_text(encoding="utf-8"))["per_note"]["TinySOL"]
    ref_path = OUT / "ff_ref.json"
    refs = json.loads(ref_path.read_text(encoding="utf-8")) if ref_path.exists() else {}
    with ProcessPoolExecutor(max_workers=a.jobs) as ex:
        need = [n for n in a.notes if n not in refs]
        for n, r in zip(need, ex.map(run, [(n, None, None) for n in need]), strict=True):
            refs[n] = {"level_db": r.get("level_db"), "whole": r.get("whole")}
            print(f"{n} our ff: {refs[n]}", flush=True)
        ref_path.write_text(json.dumps(refs, indent=1), encoding="utf-8", newline="\n")
        for note in a.notes:
            ff_db, ts_1k = refs[note]["level_db"], ts[f"{note} pp"]["above_1k_db"]
            g = rng(a.seed, f"practice {note}")
            tag = f"{note}_s{a.seed}" + (f"_lag{a.lag_us:g}" if a.lag_us else "")
            parent = to_z(start_params(note))
            first = run((note, to_params(parent), a.lag_us))
            best, parts = ear(first, ff_db, ts_1k)
            best_rad, log, sigma = first.get("rad"), [], a.sigma
            log.append({"gen": 0, "score": best, "parts": parts, "params": to_params(parent)})
            print(f"{note} start {best:6.2f} {parts}", flush=True)
            for gen in range(1, a.gens + 1):
                t0 = time.perf_counter()
                kids = [np.clip(parent + sigma * g.standard_normal(len(NAMES)), 0, 1)
                        for _ in range(a.lam)]  # fmt: skip
                rows = list(ex.map(run, [(note, to_params(z), a.lag_us) for z in kids]))
                scored = [(*ear(r, ff_db, ts_1k), z, r) for z, r in zip(kids, rows, strict=True)]
                for s, p, z, _ in scored:
                    log.append({"gen": gen, "score": s, "parts": p, "params": to_params(z)})
                s, p, z, r = min(scored, key=lambda t: t[0])
                wins = sum(t[0] < best for t in scored)
                if s < best:
                    best, parent, best_rad = s, z, r.get("rad")
                sigma = float(np.clip(sigma * (1.25 if wins / a.lam > 0.2 else 0.85), 0.02, 0.4))
                print(f"{note} gen {gen:2d} best {best:6.2f} (this gen {s:6.2f} {p}) "
                      f"wins {wins} sigma {sigma:.3f} [{time.perf_counter() - t0:.0f} s]",
                      flush=True)  # fmt: skip
                (OUT / f"{tag}.json").write_text(
                    json.dumps({"note": note, "ff_db": ff_db, "tinysol_pp_1k_db": ts_1k,
                                "dof": DOF, "best": best, "best_params": to_params(parent),
                                "log": log}, indent=1), encoding="utf-8", newline="\n")  # fmt: skip
                if best_rad is not None:
                    write_wav(OUT / f"{tag}_best.wav", best_rad)
                if best < 0.5:
                    break
            print(f"{note} best {best:.2f}: {to_params(parent)}", flush=True)


if __name__ == "__main__":
    main()
