"""The bassoon's reed (docs/woodwind/BASSOON_PLAN.md B2)."""

import math

import numpy as np

from tutti.woodwind import bassoon_reed as br
from tutti.woodwind import double_reed as dr
from tutti.woodwind.air import FS_SIM, Bore, Controls


def test_linear_reed_is_double_reeds():
    """gamma 1 with the oboe's recovery, smoothing and damping: double_reed.simulate's output."""
    bore = Bore(0.30, (0.0, 0.30), (0.0015, 0.008), (0.12, 0.2), (0.002, 0.003), (0.004, 0.003))
    n = 3000
    mouth = np.full(n, 8e3)
    mouth[:200] = np.linspace(0, 8e3, 200)
    area = np.tile([0.0, math.pi * 0.003**2], (n, 1))
    ctl = Controls(mouth_pa=mouth, tongue=np.zeros(n), hole_area_m2=area)
    oboe = dr.Reed(p_m_pa=20e3, volume_m3=0.2e-6)
    ref = dr.simulate(bore, ctl, oboe)
    f = dr.REED_F_HZ
    reed = br.BassoonReed(
        s0_m2=oboe.s0_m2, p_m_pa=oboe.p_m_pa, gamma=1.0, f_hz=f,
        q=2 * math.pi * f / dr.REED_DAMPING_S, swept_length_m=dr.SWEPT_LENGTH_M,
        smooth_s=dr.SMOOTH_S, inv_sc2=dr.C_P / dr.S_C_M2**2, volume_m3=oboe.volume_m3,
    )  # fmt: skip
    got = br.simulate(bore, ctl, reed)
    for k in ("mouthpiece", "reed", "flow", "radiated"):
        scale = np.abs(ref[k]).max()
        assert scale > 0
        assert np.abs(got[k] - ref[k]).max() < 1e-9 * scale, k
    assert FS_SIM > 0


def test_static_law_is_grothes():
    """Grothe Table 3.2's flow readings follow from Fig. 4.13's opening: the saturation pressure
    2.4 kPa and the maximum flow 0.35 l/s; the reed shut at pM 9.5 kPa."""
    reed = br.BassoonReed()
    dp = np.linspace(0.0, 12e3, 120001)
    q = reed.static_flow(dp)
    assert abs(dp[np.argmax(q)] - 2.4e3) < 0.05e3
    assert abs(q.max() - 0.35e-3) < 0.01e-3
    assert reed.static_area(np.array([9.5e3]))[0] == 0.0
    assert np.isclose(reed.static_area(np.array([0.0]))[0], 8.44e-6)


def test_embouchure_is_grothes_tables():
    """Tables 4.1-4.2 at the lip 10.75 mm, Fl 2 N, dp 0: qA 0.922 l/s, pM 9.47 kPa; Fig. 4's
    resonance for the slit that leaves."""
    reed = br.embouchure(2.0)
    assert np.isclose(reed.p_m_pa, (12.284 - 1.483 * 2 + 0.037 * 4) * 1e3)
    qa = (1.588 - 0.383 * 2 + 0.025 * 4) * 1e-3
    assert np.isclose(reed.s0_m2 * np.sqrt(2 * reed.p_m_pa / 1.2), qa, rtol=0.01)
    assert 1.75e3 < reed.f_hz < 1.85e3 and 5.4 < reed.q < 5.8
    assert reed.gamma == 1.5
    # a tighter lip closes the reed sooner and leaves it smaller
    tight = br.embouchure(4.0)
    assert tight.s0_m2 < reed.s0_m2 and tight.p_m_pa < reed.p_m_pa
