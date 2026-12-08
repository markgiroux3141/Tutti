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


def test_slit_operating_point():
    """The viscous slit (off by default): without it the operating point is Grothe's static law;
    with it the flow satisfies dp = rho q^2 / (2 S^2) + R(S) q, and the blades feeling the whole
    drop (share 1) leave the law's area, feeling half of it hold the reed more open."""
    from dataclasses import replace

    from tutti.woodwind.air import RHO

    reed = br.BassoonReed()
    dp = 7.0e3
    s, q = reed.operating_point(dp)
    assert np.isclose(s, reed.static_area(dp)) and np.isclose(q, reed.static_flow(dp))
    slit = replace(reed, slit_l_m=1e-3)
    s1, q1 = slit.operating_point(dp)
    assert np.isclose(0.5 * RHO * q1**2 / s1**2 + slit.slit_k / s1**3 * q1, dp, rtol=1e-6)
    assert s1 > s
    s2, _ = replace(slit, slit_share=1.0).operating_point(dp)
    assert np.isclose(s2, s, rtol=1e-9)


def test_residual_flow_is_grothes():
    """Grothe's residual flow (Eq. 4.29, off by default): the reed held shut passes 1.138e-9 dp +
    2.89e-6 m^3/s at the drop it sees; held open it adds that to Bernoulli's flow; off, the flow
    through the shut reed is zero."""
    from dataclasses import replace

    from tutti.woodwind.air import RHO

    bore = Bore(0.30, (0.0, 0.30), (0.0015, 0.008), (), (), ())
    n = 4000
    mouth = np.full(n, 3e3)
    mouth[:400] = np.linspace(0, 3e3, 400)
    ctl = Controls(mouth_pa=mouth, tongue=np.zeros(n), hole_area_m2=np.zeros((1, 0)))
    reed = br.BassoonReed(leak_scale=1.0)
    for area in (0.0, 2e-6):
        out = br.simulate(bore, ctl, reed, forced_area_m2=np.full(n, area))
        dp = mouth - out["mouthpiece"]
        k = np.arange(1000, n)
        bern = area * np.sqrt(2 * np.clip(dp[k], 0, None) / RHO)
        want = bern + br.GROTHE_QRES_SLOPE * dp[k] + br.GROTHE_QRES_0
        assert np.allclose(out["flow"][k], want, rtol=1e-9, atol=1e-12), area
    off = br.simulate(bore, ctl, replace(reed, leak_scale=0.0), forced_area_m2=np.zeros(n))
    assert np.all(off["flow"] == 0.0)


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


def test_chimney_resonance_is_petersens():
    """The closed chimney's first mode, c / (4 (t + HOLE_INNER_CORR b)), against Petersen 2021
    Table II's resonance for each of his ten measured holes (within 3 %)."""
    import csv
    from pathlib import Path

    from tutti.woodwind.air import HOLE_INNER_CORR, C

    path = Path(__file__).resolve().parents[2] / "data/datasheets/petersen_2021_table2.csv"
    with open(path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 10
    for r in rows:
        t, b = float(r["chimney_m"]), float(r["hole_radius_m"])
        f0 = C / (4 * (t + HOLE_INNER_CORR * b))
        assert abs(f0 / float(r["f_res_hz"]) - 1) < 0.03, r["hole"]


def _measured_peak(wall) -> tuple[float, float]:
    """The loop's own input impedance, P / Q at the first node under a noisy breath through a
    stiff reed (its opening steady): the first peak's (Hz, Q)."""
    from scipy import signal

    from tutti.core.common import rng

    bore = Bore(0.60, (0.0, 0.60), (0.002, 0.015), (), (), ())
    n = 4 * FS_SIM
    mouth = 3e3 + 1e3 * rng(0, "wall_loss_test").standard_normal(n)
    ctl = Controls(mouth_pa=mouth, tongue=np.zeros(n), hole_area_m2=np.zeros((1, 0)))
    reed = br.BassoonReed(p_m_pa=1e9, s0_m2=2e-6, swept_length_m=0.0)
    out = br.simulate(bore, ctl, reed, wall=wall)
    f, s_qp = signal.csd(out["flow"], out["mouthpiece"], FS_SIM, nperseg=1 << 16)
    _, s_qq = signal.welch(out["flow"], FS_SIM, nperseg=1 << 16)
    m = (f > 150) & (f < 450)
    return _peak_q(f[m], np.abs(s_qp / s_qq)[m])


def _peak_q(f: np.ndarray, z: np.ndarray) -> tuple[float, float]:
    """The largest peak's (Hz, Q), its -3 dB points interpolated between samples."""
    k = int(np.argmax(z))
    h = z[k] / math.sqrt(2)
    lo = k - int(np.argmax(z[k::-1] < h))
    hi = k + int(np.argmax(z[k:] < h))
    f_lo = np.interp(h, [z[lo], z[lo + 1]], [f[lo], f[lo + 1]])
    f_hi = np.interp(h, [z[hi], z[hi - 1]], [f[hi], f[hi - 1]])
    return float(f[k]), float(f[k] / (f_hi - f_lo))


def test_wall_loss_loop_matches_impedance():
    """The loop's wall loss (series cells, thermal and extra shunts at the nodes) gives
    bore_impedance's first peak, the engine's and Grothe's fitted (GROTHE_WALL), on a cone."""
    from tutti.woodwind import bore_impedance as bi

    bore = Bore(0.60, (0.0, 0.60), (0.002, 0.015), (), (), ())
    f = np.linspace(150, 450, 30001)
    qs = []
    for wall in (None, br.GROTHE_WALL):
        z = bi.input_impedance(bore, np.zeros((1, 0)), f, wall=wall)[0]
        f_ref, q_ref = _peak_q(f, np.abs(z))
        f_got, q_got = _measured_peak(wall)
        assert abs(f_got / f_ref - 1) < 0.01
        assert abs(q_got / q_ref - 1) < 0.1, (q_got, q_ref)
        qs.append(q_ref)
    assert qs[1] < 0.8 * qs[0]


def _chimney_case(closed: bool, chimneys: bool) -> dict[str, np.ndarray]:
    bore = Bore(0.40, (0.0, 0.40), (0.0015, 0.010), (0.15, 0.25), (0.003, 0.003), (0.025, 0.004))
    n = 12000
    mouth = np.full(n, 8e3)
    mouth[:200] = np.linspace(0, 8e3, 200)
    area = np.array([[0.0 if closed else math.pi * 0.003**2, math.pi * 0.003**2]])
    ctl = Controls(mouth_pa=mouth, tongue=np.zeros(n), hole_area_m2=area)
    return br.simulate(bore, ctl, br.BassoonReed(p_m_pa=20e3), chimneys=chimneys)


def test_chimneys_leave_open_holes_and_the_pitch():
    """chimneys=True changes nothing when every hole is open; with a closed 25 mm chimney the
    note's pitch stays within 5 cents (the low-frequency volume is the same), the sound does not."""
    a, b = _chimney_case(False, False), _chimney_case(False, True)
    assert np.array_equal(a["radiated"], b["radiated"])
    off, on = _chimney_case(True, False), _chimney_case(True, True)
    assert not np.allclose(off["radiated"], on["radiated"])

    def f0(x):
        x = x[6000:] - x[6000:].mean()
        spec = np.abs(np.fft.rfft(x * np.hanning(x.size), 1 << 20))
        f = np.fft.rfftfreq(1 << 20, 1 / FS_SIM)
        m = (f > 100) & (f < 1500)
        return f[m][np.argmax(spec[m])]

    assert abs(1200 * math.log2(f0(on["mouthpiece"]) / f0(off["mouthpiece"]))) < 5
