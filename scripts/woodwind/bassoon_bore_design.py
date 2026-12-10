"""A bassoon bore whose octave resonance sits below the note's, kept at the octave (the user,
2026-12-10: "see if there's a geometry that puts the octave below the note, and if this allows us
to reach a pp state for that note. Then we can see what it sounds like").

The sensitivity map (bassoon_bore_sensitivity.py) found no local lever: a +-10 % bump anywhere
moves the octave's peak re the note's <= 0.6 dB; the taper as a whole makes it. The test tubes'
soft onsets came partly from a 2nd resonance off the octave (t25 C3: 2.63 f), which a real bassoon
can't have (its tone, its second register). So here the whole profile of main's bore is reshaped
(a smooth multiplier on its radius, PCHIP through ``--knots`` points from the bocal's input to the
bell; the reed's channel and the holes as main has them) for one fingering, minimizing the
octave's peak re the note's toward ``--target`` while holding

- the octave's peak within ``HARM_C`` cents of where it is today re twice the note's (today's C3:
  92 c flat; as harmonic as today),
- peaks 4-8's mean level within ``FORMANT_DB`` of today's (B-177: lose them, lose the mids),
- the note's peak within ``TUNE_C`` cents of today's (retunable later),
- the radius x 0.5 .. 2 of today's everywhere.

Powell's method from today's bore, linear impedance only (~0.5 s an evaluation).

    uv run python scripts/woodwind/bassoon_bore_design.py optimize --note C3 --target -3

Writes reports/woodwind/bassoon/bore_design/design_<note>.json (the profile in main's body
coordinates); ``designed_body(name)`` gives the Body (bassoon_onset_bisect.py's tube
'design:<note>').
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from dataclasses import replace
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import bassoon_b3 as b3  # noqa: E402
import bassoon_bore_sensitivity as bs  # noqa: E402

from tutti.woodwind.bassoon_design import main_bassoon  # noqa: E402

OUT = ROOT / "reports/woodwind/bassoon/bore_design"
DX_M = 0.005
HARM_C = 15.0
FORMANT_DB = 1.0
TUNE_C = 50.0
LOG_LIM = math.log(2.0)


def dense_body():
    body = main_bassoon()
    xs = np.unique(np.concatenate([np.arange(0.0, body.length_m, DX_M), body.profile_x_m,
                                   [body.length_m]]))  # fmt: skip
    r = np.interp(xs, body.profile_x_m, body.profile_r_m)
    return body, xs, r


def multiplier(p: np.ndarray, knots: np.ndarray, xs: np.ndarray) -> np.ndarray:
    from scipy.interpolate import PchipInterpolator

    return np.exp(PchipInterpolator(knots, np.clip(p, -LOG_LIM, LOG_LIM))(xs))


def body_of(p, knots, body, xs, r):
    return replace(body, profile_x_m=tuple(xs), profile_r_m=tuple(r * multiplier(p, knots, xs)))


def evaluate(body, note: str, vol: float) -> dict:
    """The note's peak, the peak nearest twice it, peaks nearest 4-8 times it: dB and Hz."""
    z = bs.z_of(body.bore(reed=True), note, body, vol)
    f, db = bs.FREQS, 20 * np.log10(z)
    f_note = b3.hz(b3.midi(note))
    near = np.flatnonzero(np.abs(1200 * np.log2(f / f_note)) < 700)
    dn = db[near]
    k = near[1:-1][(dn[1:-1] > dn[:-2]) & (dn[1:-1] > dn[2:])]
    i1 = int(max(k, key=lambda i: db[i])) if k.size else int(near[np.argmax(dn)])
    f1, d1 = float(f[i1]), float(db[i1])

    def at(mult: float, tol: float = 0.12) -> tuple[float, float]:
        j = np.flatnonzero(np.abs(f / (mult * f1) - 1) < tol)
        i = j[np.argmax(db[j])]
        return float(f[i]), float(db[i])

    f2, d2 = at(2.0)
    form = [at(float(m))[1] for m in range(4, 9)]
    return {"f1_hz": f1, "d1_db": d1, "f2_hz": f2, "oct_db": d2 - d1,
            "harm_c": 1200 * math.log2(f2 / (2 * f1)), "formant_abs_db": float(np.mean(form)),
            "z2f_db": float(np.interp(2 * f1, f, db)) - d1}  # fmt: skip


def cost(m: dict, base: dict, target: float) -> float:
    c = max(m["oct_db"] - target, 0.0) ** 2
    c += 4 * max(abs(m["harm_c"] - base["harm_c"]) - HARM_C, 0.0) ** 2 / HARM_C**2
    c += 4 * max(base["formant_abs_db"] - m["formant_abs_db"] - FORMANT_DB, 0.0) ** 2
    c += max(abs(1200 * math.log2(m["f1_hz"] / base["f1_hz"])) - TUNE_C, 0.0) ** 2 / 100
    return c


def designed_body(name: str):
    """The designed Body saved under reports/woodwind/bassoon/bore_design/design_<name>.json."""
    d = json.loads((OUT / f"design_{name}.json").read_text(encoding="utf-8"))
    return replace(main_bassoon(), profile_x_m=tuple(d["profile_x_m"]),
                   profile_r_m=tuple(d["profile_r_m"]))  # fmt: skip


def optimize(note: str, target: float, n_knots: int, maxfev: int) -> dict:
    from scipy.optimize import minimize

    body, xs, r = dense_body()
    vol = bs.reed_volume(note, body)
    base = evaluate(body, note, vol)
    knots = np.linspace(0.0, body.length_m, n_knots)
    seen = {"n": 0, "best": (math.inf, None, None)}
    t0 = time.perf_counter()

    def f(p):
        m = evaluate(body_of(p, knots, body, xs, r), note, vol)
        c = cost(m, base, target) + 1e-3 * float(np.sum(np.diff(p) ** 2))
        seen["n"] += 1
        if c < seen["best"][0]:
            seen["best"] = (c, np.array(p), m)
            dform = m["formant_abs_db"] - base["formant_abs_db"]
            dnote = 1200 * math.log2(m["f1_hz"] / base["f1_hz"])
            print(f"  {seen['n']:5d} [{time.perf_counter() - t0:5.0f} s] cost {c:7.3f}  octave "
                  f"{m['oct_db']:+5.1f} dB  Z(2f) {m['z2f_db']:+5.1f}  harm {m['harm_c']:+4.0f} c  "
                  f"formant {dform:+4.1f} dB  note {dnote:+4.0f} c", flush=True)  # fmt: skip
        return c

    print(f"{note} today: octave {base['oct_db']:+.1f} dB re the note, Z(2f) {base['z2f_db']:+.1f},"
          f" harm {base['harm_c']:+.0f} c, f1 {base['f1_hz']:.1f} Hz")  # fmt: skip
    minimize(f, np.zeros(n_knots), method="Powell",
             bounds=[(-LOG_LIM, LOG_LIM)] * n_knots,
             options={"maxfev": maxfev, "xtol": 1e-3, "ftol": 1e-4})  # fmt: skip
    c, p, m = seen["best"]
    mult = multiplier(p, knots, xs)
    return {"note": note, "target_db": target, "cost": c, "base": base, "design": m,
            "knots_m": knots.tolist(), "log_mult": p.tolist(), "evals": seen["n"],
            "profile_x_m": xs.tolist(), "profile_r_m": (r * mult).tolist(),
            "mult_min": float(mult.min()), "mult_max": float(mult.max()),
            "elapsed_s": time.perf_counter() - t0}  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["optimize"])
    ap.add_argument("--note", default="C3")
    ap.add_argument("--target", type=float, default=-3.0, help="the octave's peak re the note's")
    ap.add_argument("--knots", type=int, default=12)
    ap.add_argument("--maxfev", type=int, default=2500)
    ap.add_argument("--name", default=None, help="default: the note")
    a = ap.parse_args()
    d = optimize(a.note, a.target, a.knots, a.maxfev)
    OUT.mkdir(parents=True, exist_ok=True)
    name = a.name or a.note.replace("#", "s")
    (OUT / f"design_{name}.json").write_text(json.dumps(d, default=float), encoding="utf-8",
                                             newline="\n")  # fmt: skip
    print(f"-> design_{name}.json: multiplier x {d['mult_min']:.2f} .. {d['mult_max']:.2f}; "
          f"knots {[round(v, 2) for v in np.exp(d['log_mult'])]}")  # fmt: skip


if __name__ == "__main__":
    main()
