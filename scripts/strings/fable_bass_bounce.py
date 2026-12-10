"""The bow's bounce (``engine.Bounce``, docs/fable/BASS_TONE_FABLE.md "Round 5"): checks of the
mechanism against its source, and the bass's numbers.

    mode    a violin bow at rest on the E and the G string, its force stepped: the stick's
            ring against Guettler's bounce on those strings (CISM lecture pp. 6-9: 14.7 Hz on a
            rigid string at 0.35 m of hair, 13.7 on the E, 13.0 on the G) and against the
            series formula with our strings
    bass    the bass bow's numbers (mass, stiffness, bounce) along the hair

    OPENBLAS_NUM_THREADS=1 .venv/Scripts/python.exe scripts/strings/fable_bass_bounce.py mode
"""

from __future__ import annotations

import argparse
import math
import time

import numpy as np

from tutti.strings.bass import bass as db
from tutti.strings.violin import engine as en
from tutti.strings.violin import player as pl
from tutti.strings.violin import violin as vn

# Guettler's bow (``player.BOW_*``, ``HAIR_*``) at his 0.35 m of hair
HAIR_M = 0.35
GUETTLER_HZ = {"rigid": 14.7, "E": 13.7, "G": 13.0}


def violin_bounce(hair_m: float = HAIR_M, q: float = math.inf) -> en.Bounce:
    k = pl.HAIR_TENSION_N * pl.HAIR_LENGTH_M / (hair_m * (pl.HAIR_LENGTH_M - hair_m))
    return en.Bounce(pl.BOW_J_KG_M2 / hair_m**2, k, q)


def bass_bounce(hair_m: float | None = None, q: float = pl.BOUNCE_Q, r: float = 0.0) -> en.Bounce:
    """The bass bow at ``hair_m`` from the frog (None: the hair's middle, provisional: a stroke
    travels the hair, the engine holds one place)."""
    p = db.PROFILE
    length = p["HAIR_LENGTH_M"]
    hair_m = length / 2 if hair_m is None else hair_m
    k = p["HAIR_TENSION_N"] * length / (hair_m * (length - hair_m))
    return en.Bounce(p["BOW_J_KG_M2"] / hair_m**2, k, q, r)


# Askenfelt & Guettler 1998: the bounce's Q hand-held 15-20 (``player.BOUNCE_Q``), 30-50 on a
# steel axis: the axis' Q is the bow's own loss, all of it given to the hair's transverse loss
# here (an upper bound: provisional), the hand's damper the rest
Q_AXIS = 40.0
# the second polarization's coupling at the bridge (``engine.simulate(vertical=)``): provisional,
# the violin's study value (no measured bass)
COUPLING = 0.3


def bounce_of(spec: dict | None):
    """(the second polarization's coupling c, the ``engine.Bounce``) of a study's spec, (None,
    None) without one: {"c", "hair_m" (None: the hair's middle), "q" (hand-held), "q_axis" (None:
    no loss in the hair), "k_scale" (the hair's stiffness, a study), "bounce": False for the second
    polarization alone}."""
    if spec is None:
        return None, None
    c = float(spec.get("c", COUPLING))
    if spec.get("bounce", True) is False:
        return c, None
    b = bass_bounce(spec.get("hair_m"))
    k = b.k_n_m * spec.get("k_scale", 1.0)
    q, q_axis = spec.get("q", pl.BOUNCE_Q), spec.get("q_axis", Q_AXIS)
    if q_axis is None:
        return c, en.Bounce(b.mass_kg, k, q, 0.0)
    q_hand = math.inf if q >= q_axis else 1.0 / (1.0 / q - 1.0 / q_axis)
    return c, en.Bounce(b.mass_kg, k, q_hand, math.sqrt(k * b.mass_kg) / q_axis)


def normal_stats(normal: np.ndarray, force: np.ndarray) -> dict:
    """The hair's force against the player's where the bow presses: its range and rms departure
    (of the player's force), the share of the time off the string."""
    on = force > 0.05
    if not on.any():
        return {"lo": 1.0, "hi": 1.0, "rms": 0.0, "off": 0.0}
    r = normal[on] / force[on]
    return {
        "lo": float(np.percentile(r, 1)),
        "hi": float(np.percentile(r, 99)),
        "rms": float(np.sqrt(np.mean((r - 1.0) ** 2))),
        "off": float(np.mean(r == 0.0)),
    }


def rest_controls(n: int, string: int, force: np.ndarray, x_m: float, strings: int = 4):
    f = np.zeros((n, strings))
    f[:, string] = force
    return en.Controls(
        np.zeros(n),
        f,
        np.full(n, x_m),
        np.full((n, 1), -1, dtype=int),
        np.zeros((n, 1)),
        np.zeros((n, 1)),
    )


def ring_hz(x: np.ndarray, fs: float, lo: float = 5.0, hi: float = 30.0) -> float:
    """The strongest sinusoid in [lo, hi] Hz of ``x`` less its mean (least squares on a grid,
    then refined)."""
    x = x - x.mean()
    t = np.arange(x.size) / fs

    def power(f: float) -> float:
        b = np.stack([np.cos(2 * np.pi * f * t), np.sin(2 * np.pi * f * t), np.ones_like(t)], 1)
        c, *_ = np.linalg.lstsq(b, x, rcond=None)
        return float(np.sum((b @ c) ** 2))

    fs_ = np.arange(lo, hi, 0.1)
    f0 = fs_[int(np.argmax([power(f) for f in fs_]))]
    fine = np.arange(f0 - 0.1, f0 + 0.1, 0.005)
    return float(fine[int(np.argmax([power(f) for f in fine]))])


def mode(args) -> None:
    dur = args.dur
    n = int(dur * en.FS_SIM)
    step = int(0.05 * en.FS_SIM)
    force = np.where(np.arange(n) < step, 0.5, 1.0)
    grids = vn.grids()
    bnc = violin_bounce()
    f_rigid = math.sqrt(bnc.k_n_m / bnc.mass_kg) / (2 * math.pi)
    print(f"the bow: {bnc.mass_kg * 1e3:.1f} g on {bnc.k_n_m:.0f} N/m, rigid string "
          f"{f_rigid:.2f} Hz (Guettler {GUETTLER_HZ['rigid']})")  # fmt: skip
    for name, s in (("G", 0), ("E", 3)):
        g = grids[s]
        k_s = pl.string_stiffness_n_m(g.tension_n, g.length_m, args.x)
        f_series = math.sqrt(1 / (1 / bnc.k_n_m + 1 / k_s) / bnc.mass_kg) / (2 * math.pi)
        t0 = time.time()
        out = en.simulate(
            grids, vn.body(), vn.FRICTION, vn.fingers(), 0.0, rest_controls(n, s, force, args.x),
            vertical=args.c, bounce=bnc, engine=args.engine,
        )  # fmt: skip
        nrm = out["normal_n"][step:, s]
        blk = int(0.005 * en.FS_SIM)  # the string's own vertical vibration averaged out
        m = nrm[: nrm.size // blk * blk].reshape(-1, blk).mean(1)
        f = ring_hz(m, en.FS_SIM / blk)
        print(f"{name}: T {g.tension_n:.1f} N, bow at {args.x * 1e3:.0f} mm: ring {f:.2f} Hz, "
              f"series formula {f_series:.2f}, Guettler {GUETTLER_HZ[name]}; normal force "
              f"{m.min():.3f}..{m.max():.3f} N around {m.mean():.4f} ({time.time() - t0:.0f} s)")  # fmt: skip


def bass(args) -> None:
    p = db.PROFILE
    print(f"J {p['BOW_J_KG_M2']:.4f} kg m^2, hair {p['HAIR_TENSION_N']:.0f} N over "
          f"{p['HAIR_LENGTH_M']} m")  # fmt: skip
    grids = db.grids()
    for r in (0.10, 0.20, 0.28, 0.36, 0.46):
        b = bass_bounce(r)
        f = math.sqrt(b.k_n_m / b.mass_kg) / (2 * math.pi)
        row = [f"{r:.2f} m: {b.mass_kg * 1e3:6.0f} g, {b.k_n_m:5.0f} N/m, rigid {f:5.1f} Hz;"]
        for name, g in zip("EADG", grids, strict=True):
            k_s = pl.string_stiffness_n_m(g.tension_n, g.length_m, 0.10)
            fs_ = math.sqrt(1 / (1 / b.k_n_m + 1 / k_s) / b.mass_kg) / (2 * math.pi)
            row.append(f"{name} {fs_:4.1f}")
        print(" ".join(row), "Hz (bow at 100 mm)")
    for name, g in zip("EADG", grids, strict=True):
        k_s = pl.string_stiffness_n_m(g.tension_n, g.length_m, 0.10)
        print(f"{name}: T {g.tension_n:.0f} N, L {g.length_m:.3f} m, static stiffness at 100 mm "
              f"{k_s:.0f} N/m")  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("mode")
    a.add_argument("--engine", default="python")
    a.add_argument("--dur", type=float, default=0.6)
    a.add_argument("--x", type=float, default=0.036)
    a.add_argument("--c", type=float, default=0.3)
    sub.add_parser("bass")
    args = ap.parse_args()
    {"mode": mode, "bass": bass}[args.cmd](args)


if __name__ == "__main__":
    main()
