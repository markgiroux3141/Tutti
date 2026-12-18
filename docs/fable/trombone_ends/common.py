"""Shared helpers of the trombone ends' checks (docs/fable/TROMBONE_ENDS_FABLE.md).

Nothing here changes the instrument: each check builds the player's own controls
(``trombone_player.controls``), may rewrite them, and plays them through
``trombone_slide.simulate`` (the Rust loop).
"""

from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from tutti.brass import trombone as tb  # noqa: E402
from tutti.brass import trombone_lab as lab  # noqa: E402
from tutti.brass import trombone_player as P  # noqa: E402
from tutti.brass import trombone_slide as ts  # noqa: E402
from tutti.brass.brass import FS_SIM, hz  # noqa: E402
from tutti.brass.trumpet_player import LineNote  # noqa: E402

V = {"pp": 0.0, "p": 0.2, "mp": 0.35, "mf": 0.5, "f": 0.75, "ff": 1.0}


def line(notes, t0: float = 0.15) -> list[LineNote]:
    """(name, seconds, dynamic, how) notes: how "t" tongued, "s" slurred; "-" a rest."""
    out, t = [], t0
    for name, d, dyn, how in notes:
        if name != "-":
            out.append(LineNote(tb.midi_of(name), t, d, how == "s", V[dyn]))
        t += d
    return out


def controls(ln, habits=None, seed: int = 1):
    """The player's controls, slide and embouchure for a line (nothing random by default)."""
    h = habits or P.PLAIN
    ctl, ext = P.controls(ln, None, h, seed)
    emb = P.embouchure(ln, h, seed, ctl.lip_hz.size)
    return ctl, ext, emb


def run(ctl, ext, emb, nl: float = 1.0, point: str = "power", lip=None) -> dict:
    prep = lab.ready(lab.GEO, point)
    return ts.simulate(prep, ctl, lip or lab.LIP, ext, nl=nl, embouchure=emb)


def pitch_cents(out: dict, midi: int, t0: float, t1: float) -> float | None:
    """The mouthpiece pressure's period by autocorrelation over t0..t1, cents re the note
    (lags of 0.45-2.5 x the note's period: a partial below or above reads as itself)."""
    x = np.asarray(out["mouthpiece"], float)[int(t0 * FS_SIM) : int(t1 * FS_SIM)]
    x = x - x.mean()
    if x.size < 2000 or float(np.sqrt(np.mean(x * x))) < 5.0:
        return None
    n = 1 << (2 * x.size - 1).bit_length()
    acf = np.fft.irfft(np.abs(np.fft.rfft(x, n)) ** 2, n)[: x.size]
    f_note = hz(midi)
    lo = int(FS_SIM / (2.5 * f_note))
    hi = min(int(FS_SIM / (0.45 * f_note)), acf.size - 2)
    k = lo + int(np.argmax(acf[lo:hi]))
    a, b, c = acf[k - 1], acf[k], acf[k + 1]
    d = 0.5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) != 0 else 0.0
    return round(1200 * math.log2(FS_SIM / (k + d) / f_note), 1)


def rms(x, t0: float, t1: float) -> float:
    y = np.asarray(x, float)[int(t0 * FS_SIM) : int(t1 * FS_SIM)]
    y = y - y.mean()
    return float(np.sqrt(np.mean(y * y))) if y.size else 0.0


def save(name: str, obj) -> None:
    (HERE / f"{name}.json").write_text(
        json.dumps(obj, indent=1, default=float), encoding="utf-8", newline="\n"
    )
