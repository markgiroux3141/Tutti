"""The bow's bounce (``engine.Bounce``): a bow at rest on a string holds the player's force, and
its stick rings at Askenfelt & Guettler's bounce mode, the hair's spring in series with the
string's (Guettler's CISM lecture, pp. 6-9: his bow at 0.35 m of hair bounces at 14.7 Hz on a
rigid string, 13.7 on a violin's E, 13.0 on its G)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from tutti.strings.violin import engine as en
from tutti.strings.violin import player as pl
from tutti.strings.violin import violin as vn

HAIR_M = 0.35  # Guettler's example
BOW_X_M = 0.036  # the bow's distance from the bridge that gives his 13.7 / 13.0 with his bow
STEP_S = 0.05
BLOCK_S = 0.005  # the string's own vertical vibration averaged out


def _bounce(q: float) -> en.Bounce:
    k = pl.HAIR_TENSION_N * pl.HAIR_LENGTH_M / (HAIR_M * (pl.HAIR_LENGTH_M - HAIR_M))
    return en.Bounce(pl.BOW_J_KG_M2 / HAIR_M**2, k, q)


def _rest(string: int, dur_s: float, bounce: en.Bounce, engine: str) -> np.ndarray:
    """The hair's force per block: a bow at rest on ``string``, its force 0.5 N stepped to 1."""
    n = int(dur_s * en.FS_SIM)
    force = np.zeros((n, 4))
    force[:, string] = np.where(np.arange(n) < int(STEP_S * en.FS_SIM), 0.5, 1.0)
    ctl = en.Controls(
        np.zeros(n), force, np.full(n, BOW_X_M), np.full((n, 1), -1), np.zeros((n, 1)),
        np.zeros((n, 1)),
    )  # fmt: skip
    out = en.simulate(
        vn.grids(), vn.body(), vn.FRICTION, vn.fingers(), 0.0, ctl, vertical=0.3, bounce=bounce,
        engine=engine,
    )  # fmt: skip
    nrm = out["normal_n"][int(STEP_S * en.FS_SIM) :, string]
    blk = int(BLOCK_S * en.FS_SIM)
    return nrm[: nrm.size // blk * blk].reshape(-1, blk).mean(1)


def _ring_hz(x: np.ndarray, fs: float) -> float:
    x = x - x.mean()
    t = np.arange(x.size) / fs
    best = (0.0, 0.0)
    for f in np.arange(8.0, 20.0, 0.02):
        b = np.stack([np.cos(2 * np.pi * f * t), np.sin(2 * np.pi * f * t)], 1)
        c, *_ = np.linalg.lstsq(b, x, rcond=None)
        best = max(best, (float(np.sum((b @ c) ** 2)), float(f)))
    return best[1]


@pytest.mark.parametrize("engine", ["python", "rust"])
@pytest.mark.parametrize(("string", "guettler_hz"), [(0, 13.0), (3, 13.7)])
def test_the_stick_rings_at_guettlers_bounce(engine: str, string: int, guettler_hz: float) -> None:
    bounce = _bounce(math.inf)
    g = vn.grids()[string]
    k_string = pl.string_stiffness_n_m(g.tension_n, g.length_m, BOW_X_M)
    series = 1.0 / (1.0 / bounce.k_n_m + 1.0 / k_string)
    f_series = math.sqrt(series / bounce.mass_kg) / (2 * math.pi)
    f = _ring_hz(_rest(string, 0.6, bounce, engine), 1.0 / BLOCK_S)
    assert abs(f - f_series) < 0.15
    assert abs(f - guettler_hz) < 0.3


@pytest.mark.parametrize("engine", ["python", "rust"])
def test_a_bow_at_rest_holds_the_players_force(engine: str) -> None:
    m = _rest(0, 0.5, _bounce(2.0), engine)
    assert abs(m[-40:].mean() - 1.0) < 0.005
