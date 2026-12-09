"""The bassoon's human items (docs/woodwind/BASSOON_HUMAN_PP_HANDOFF.md; scripts/woodwind/
bassoon_human.py, bassoon_human_loop.py): the vocal tract's stepping against its impedance and its
sources' resonances, the player's limits, the chromatic runs' segmenter."""

import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "woodwind"))

from tutti.woodwind import bassoon_reed as br  # noqa: E402

_SAVED = br.simulate


@pytest.fixture(scope="module")
def hl():
    import bassoon_human_loop as mod  # patches bassoon_reed.simulate in this process

    yield mod
    br.simulate = _SAVED  # the other tests' simulate back


def test_tract_stepping_matches_its_impedance(hl) -> None:
    t = hl.Tract(15e-6)
    fs = hl.FS_SIM
    n = int(0.8 * fs)
    tt = np.arange(n) / fs
    p_l = t.a_g * 1e-4**2  # the lungs' pressure for a 0.1 L/s mean flow
    for fq in (60.0, 700.0):
        t.reset()
        q = 1e-4 * np.minimum(tt / 0.1, 1.0) + 1e-6 * np.sin(2 * math.pi * fq * tt) * (tt > 0.3)
        out = np.array([t.step(p_l, q[i]) for i in range(n)])
        seg = slice(int(0.5 * fs), n)
        x = out[seg] - out[seg].mean()
        amp = 2 * np.mean(x * np.exp(-2j * math.pi * fq * tt[seg]))
        z_time = abs(amp) / 1e-6
        z_freq = abs(t.impedance(np.array([fq]))[0])
        assert z_time == pytest.approx(z_freq, rel=0.05)


def test_tract_resonances_as_measured(hl) -> None:
    """Nearly closed glottis: the walls' maximum near 200 Hz and the duct's near c / 2L ~ 1 kHz, a
    few MPa s m^-3 each (Wolfe et al. SMAC Sec. 3.5; Chen, Smith & Wolfe 2011: 2.5 at 240 Hz, 6.0 at
    1020 Hz)."""
    t = hl.Tract(5e-6)
    f = np.geomspace(50, 1500, 1500)
    z = np.abs(t.impedance(f))
    lo, hi = f < 400, f > 600
    f_wall, z_wall = f[lo][np.argmax(z[lo])], z[lo].max()
    f_duct, z_duct = f[hi][np.argmax(z[hi])], z[hi].max()
    assert 170 < f_wall < 260 and 1e6 < z_wall < 1e7
    assert 900 < f_duct < 1150 and 1e6 < z_duct < 1e7


def test_tract_holds_the_breath_target(hl) -> None:
    """A steady reed flow from a breath start: the mouth's mean settles on the target, the glottis
    passes the reed's flow, the lungs sit at the target plus the glottis's drop (the walls held by
    the muscles take no flow at rest)."""
    t = hl.Tract(5e-6)
    fs = hl.FS_SIM
    q, target = 1.5e-4, 2000.0
    t.q_out = q
    n = int(0.6 * fs)
    out = np.array([t.pm(i, target * min(i / (0.03 * fs), 1.0)) for i in range(n)])
    tail = out[int(0.5 * fs) :]
    assert tail.mean() == pytest.approx(target, rel=0.02)
    assert t.ug == pytest.approx(q, rel=0.05)
    assert target + t.p_lung == pytest.approx(target + t.a_g * q * q, rel=0.05)


def test_player_stays_in_range_and_clips(hl) -> None:
    pl = hl.Player(-60.0, 1000.0, 2500.0, 0.0, "radiated", 30.0, 150.0)
    assert pl.pm(0, 2000.0) == 2000.0  # the handover
    fs = hl.FS_SIM
    flow = 0.0
    for i in range(int(1.5 * fs)):  # a loud tone: the player blows less, down to p_lo
        flow = 1e-2 * math.sin(2 * math.pi * 100 * i / fs)
        pl.pm(i, 2000.0)
        pl.after(i, 0.0, 0.0, flow)
    assert pl.p_act == pytest.approx(1000.0, abs=1.0)
    lp = hl.Player(-30.0, 1000.0, 2500.0, 0.0, "radiated", 30.0, 150.0, listen_only=True)
    assert lp.pm(10, 1234.0) == 1234.0
    assert hl.E_CLIP_DB > 0


def test_segments_finds_the_notes() -> None:
    import bassoon_human as hu

    fs = 8000.0
    parts = []
    for k in range(5):
        tt = np.arange(int(0.6 * fs)) / fs
        parts.append(0.1 * (k + 1) * np.sin(2 * math.pi * 100 * (k + 1) * tt))
        parts.append(np.zeros(int(0.3 * fs)))
    x = np.concatenate(parts)
    segs = hu.segments(x, fs, 5)
    assert segs is not None and len(segs) == 5
    assert all(0.5 < (b - a) / fs < 0.7 for a, b in segs)
