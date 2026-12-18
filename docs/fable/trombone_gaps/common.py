"""Shared helpers of the trombone gaps' checks (docs/fable/TROMBONE_GAPS_FABLE.md).

Nothing here changes the instrument: each check builds the player's own controls
(``trombone_player.controls``), may rewrite them in memory, and plays them through
``trombone_slide.simulate`` (the Rust loop). The first answer's helpers
(docs/fable/trombone_ends/common.py) are used as they are.
"""

from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "brass"))

from tutti.brass import trombone as tb  # noqa: E402
from tutti.brass import trombone_lab as lab  # noqa: E402
from tutti.brass import trombone_player as P  # noqa: E402
from tutti.brass import trombone_slide as ts  # noqa: E402
from tutti.brass.brass import FS_SIM, hz  # noqa: E402
from tutti.brass.trumpet_player import LineNote  # noqa: E402

V = {"pp": 0.0, "p": 0.2, "mp": 0.35, "mf": 0.5, "f": 0.75, "ff": 1.0}
LAND_C = 30.0  # a join lands: the note's period within this of the note (e1c_slot.py's)
_PREP: dict = {}


def prep(point: str = "power"):
    if point not in _PREP:
        _PREP[point] = lab.ready(lab.GEO, point)
    return _PREP[point]


def controls(ln, habits=None, seed: int = 1):
    """The player's controls, slide and embouchure for a line (nothing random by default)."""
    h = habits or P.PLAIN
    ctl, ext = P.controls(ln, None, h, seed)
    emb = P.embouchure(ln, h, seed, ctl.lip_hz.size)
    return ctl, ext, emb


def run(ctl, ext, emb, nl: float = 1.0, lip=None) -> dict:
    return ts.simulate(prep(), ctl, lip or lab.LIP, ext, nl=nl, embouchure=emb)


def acf_cents(x, f_note: float, t0: float, t1: float) -> float | None:
    """The period by autocorrelation over t0..t1 s (lags of 0.45-2.5 x the note's period: a
    partial below or above reads as itself), cents re the note."""
    x = np.asarray(x, float)[int(t0 * FS_SIM) : int(t1 * FS_SIM)]
    x = x - x.mean()
    if x.size < 2000 or float(np.sqrt(np.mean(x * x))) < 5.0:
        return None
    n = 1 << (2 * x.size - 1).bit_length()
    acf = np.fft.irfft(np.abs(np.fft.rfft(x, n)) ** 2, n)[: x.size]
    lo = int(FS_SIM / (2.5 * f_note))
    hi = min(int(FS_SIM / (0.45 * f_note)), acf.size - 2)
    k = lo + int(np.argmax(acf[lo:hi]))
    a, b, c = acf[k - 1], acf[k], acf[k + 1]
    d = 0.5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) != 0 else 0.0
    return round(1200 * math.log2(FS_SIM / (k + d) / f_note), 1)


def lines_db(x, f_note: float, t0: float, t1: float, ks=(0.5, 1.0, 1.5, 2.0)) -> dict:
    """The level (dB re 1 Pa rms) of the strongest spectral line within 6 % of each multiple
    ``ks`` of the note, over t0..t1 s (a Hann window): what a period reading alone hides (a note
    with a line at half its frequency reads an octave down)."""
    y = np.asarray(x, float)[int(t0 * FS_SIM) : int(t1 * FS_SIM)]
    y = (y - y.mean()) * np.hanning(y.size)
    sp = np.abs(np.fft.rfft(y)) * 2 / np.hanning(y.size).sum() / math.sqrt(2)
    f = np.fft.rfftfreq(y.size, 1 / FS_SIM)
    out = {}
    for k in ks:
        m = (f > 0.94 * k * f_note) & (f < 1.06 * k * f_note)
        i = int(np.argmax(np.where(m, sp, 0.0)))
        out[str(k)] = [round(float(f[i]), 1), round(20 * math.log10(max(float(sp[i]), 1e-9)), 1)]
    return out


def rms(x, t0: float, t1: float) -> float:
    y = np.asarray(x, float)[int(t0 * FS_SIM) : int(t1 * FS_SIM)]
    y = y - y.mean()
    return float(np.sqrt(np.mean(y * y))) if y.size else 0.0


def save(name: str, obj) -> None:
    (HERE / f"{name}.json").write_text(
        json.dumps(obj, indent=1, default=float), encoding="utf-8", newline="\n"
    )


def load(name: str):
    return json.loads((HERE / f"{name}.json").read_text(encoding="utf-8"))


__all__ = ["FS_SIM", "HERE", "LAND_C", "ROOT", "V", "LineNote", "P", "acf_cents", "controls",
           "hz", "lab", "lines_db", "load", "prep", "rms", "run", "save", "tb", "ts"]  # fmt: skip
