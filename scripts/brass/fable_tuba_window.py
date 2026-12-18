"""Each partial's window in the lips' tension, by the small-signal loop gain
(docs/fable/TUBA_SLURS_FABLE.md, the diagnosis and the candidates' screen).

For a lip (overrides on ``tuba_horn.LIP``, a mass floor) and a breath, per partial n of the open
tuba: the lips' resonance at which its loop mode sits on the tube's peak (the lip's phase 0: the
note's own tension, "own"), the tensions where its gain falls to 1 (the window's edges), and the
gain at own. A slur up from n to m is free where n's upper edge lies under m's own tension
("margin" < 0), and needs the lips to overshoot by the margin otherwise.

    .venv/Scripts/python.exe scripts/brass/fable_tuba_window.py [--gain 2.5]

The breath per partial is set so the gain at own is ``--gain`` (as played at mf: 2.3-2.5).
-> prints; reports/brass/tuba2/fable_slurs/window.json
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "brass"))

import fable_tuba_linear as fl  # noqa: E402

from tutti.brass import lip_soft as ls  # noqa: E402
from tutti.brass import tuba_horn as th  # noqa: E402

OUT = fl.OUT
PAIRS = ((2, 3), (3, 4), (4, 5), (5, 6), (6, 7), (6, 8), (8, 9), (9, 10), (10, 12))
CENTS = np.arange(-700.0, 1500.0, 10.0)  # the lips re the partial's peak


def mode_of(base, floor, f_lip, pm, z, f_pk):
    """The loop mode nearest the peak ``f_pk`` (within 9 %): (gain, lip phase in deg) or None."""
    ms, _s = ls.modes(fl.lip_at(base, f_lip, floor), f_lip, pm, z, fl.F)
    best = None
    for m in ms or []:
        if abs(math.log(m.f_hz / f_pk)) < 0.09 and (best is None or m.gain > best.gain):
            best = m
    return best


def scan(base, floor, pm, z, f_pk):
    g = np.full(CENTS.size, np.nan)
    ph = np.full(CENTS.size, np.nan)
    for k, c in enumerate(CENTS):
        m = mode_of(base, floor, f_pk * 2 ** (c / 1200), pm, z, f_pk)
        if m is not None:
            g[k], ph[k] = m.gain, m.lip_deg
    return g, ph


def own_of(ph):
    """The tension (c re the peak) where the lip's phase crosses 0 going up."""
    for k in range(CENTS.size - 1):
        if np.isfinite(ph[k]) and np.isfinite(ph[k + 1]) and ph[k] <= 0.0 < ph[k + 1]:
            return float(CENTS[k] + (0 - ph[k]) / (ph[k + 1] - ph[k]) * 10.0)
    return None


def window(base, floor, z, f_pk, gain):
    """own, lower edge, upper edge (c re the peak) and the breath, with the gain at own set to
    ``gain`` by the breath (bisection)."""
    lo, hi = 20.0, 40_000.0
    own = None
    for _ in range(18):
        pm = math.sqrt(lo * hi)
        g, ph = scan(base, floor, pm, z, f_pk)
        own = own_of(ph)
        if own is None:
            lo = pm
            continue
        g_own = float(np.interp(own, CENTS, np.nan_to_num(g, nan=0.0)))
        if g_own > gain:
            hi = pm
        else:
            lo = pm
        if hi / lo < 1.03:
            break
    if own is None:
        return None
    over = np.nan_to_num(g, nan=0.0) >= 1.0
    k0 = int(np.argmin(np.abs(CENTS - own)))
    if not over[k0]:
        return None
    a = b = k0
    while a > 0 and over[a - 1]:
        a -= 1
    while b < CENTS.size - 1 and over[b + 1]:
        b += 1
    return {"own": round(own), "lo": float(CENTS[a]), "hi": float(CENTS[b]),
            "pm": round(pm), "f_pk": round(f_pk, 1)}  # fmt: skip


VARIANTS = {
    "as played": ({}, 3.0),
    "no floor": ({}, 0.0),
    "swing 0.60": ({"swing_ratio": 0.60}, 3.0),
    "swing 0.68": ({"swing_ratio": 0.682}, 3.0),
    "swing 0.75": ({"swing_ratio": 0.75}, 3.0),
    "swing 0.82": ({"swing_ratio": 0.82}, 3.0),
    "swing 0.68, Qx 2.4": ({"swing_ratio": 0.682, "q_swing": 2.4}, 3.0),
    "swing 0.75, Qx 2.4": ({"swing_ratio": 0.75, "q_swing": 2.4}, 3.0),
    "swing 0.75, Qx 4": ({"swing_ratio": 0.75, "q_swing": 4.0}, 3.0),
    "swing 0.82, Qx 2.4": ({"swing_ratio": 0.82, "q_swing": 2.4}, 3.0),
    "Q 8": ({"q": 8.0}, 3.0),
    "swing 0.75, Qx 2.4, Q 8": ({"swing_ratio": 0.75, "q_swing": 2.4, "q": 8.0}, 3.0),
}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--gain", type=float, default=2.5)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    z = fl.z_open()
    pk = fl.peaks(z)
    res = {}
    for name, (over, floor) in VARIANTS.items():
        if a.only and a.only not in name:
            continue
        base = replace(th.LIP, **over)
        win = {n: window(base, floor, z, pk[n - 1][0], a.gain) for n in range(2, 13)}
        res[name] = win
        print(f"== {name} (gain {a.gain} at own)")
        print("   partial  peak Hz  own (x peak)  window c re own     breath Pa")
        for n, w in win.items():
            if w is None:
                print(f"   {n:5d}    none")
                continue
            print(
                f"   {n:5d}  {w['f_pk']:7.1f}   {2 ** (w['own'] / 1200):5.3f}       "
                f"{w['lo'] - w['own']:+6.0f} to {w['hi'] - w['own']:+5.0f}   {w['pm']:8d}"
            )
        txt = []
        for n, m in PAIRS:
            if win.get(n) and win.get(m):
                up = 1200 * math.log2(win[m]["f_pk"] / win[n]["f_pk"])
                # both in cents re partial n's peak
                margin = (win[n]["hi"]) - (up + win[m]["own"])
                down = (up + win[m]["lo"]) - win[n]["own"]
                txt.append(f"{n}-{m}: up {margin:+.0f}, down {down:+.0f}")
        print(
            "   margins (the lips past the next note's own before the old lets go; down: the "
            "upper note's lower edge re the lower note's own): " + " | ".join(txt),
            flush=True,
        )
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"window_g{a.gain}.json").write_text(json.dumps(res, indent=1), encoding="utf-8",
                                                newline="\n")  # fmt: skip


if __name__ == "__main__":
    main()
