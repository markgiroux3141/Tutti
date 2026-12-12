"""The bassoon's fingers moving while a note sounds (docs/woodwind/BASSOON_TUNING_HANDOFF.md T6):
the chimneys following the covers (bassoon_reed.chimney_cells) and the tuned tube's switch."""

import importlib
import math
import sys
from pathlib import Path

import numpy as np

from tutti.woodwind import bassoon_reed as br
from tutti.woodwind import bore_impedance as bi
from tutti.woodwind.air import FS_SIM, HOLE_INNER_CORR, HOLE_OUTER_CORR, RHO, Bore, C, Controls

ROOT = Path(__file__).resolve().parents[2]

# a 25 mm chimney (Table II's order), hole 1 of a short cone, hole 2 always open
BORE = Bore(0.40, (0.0, 0.40), (0.0015, 0.010), (0.15, 0.25), (0.003, 0.003), (0.025, 0.004))
A_OPEN = math.pi * 0.003**2


def _run(area: np.ndarray, chimneys: bool = True, n: int = 12000) -> dict:
    mouth = np.full(n, 8e3)
    mouth[:200] = np.linspace(0, 8e3, 200)
    ctl = Controls(mouth_pa=mouth, tongue=np.zeros(n), hole_area_m2=area)
    return br.simulate(BORE, ctl, br.BassoonReed(p_m_pa=20e3), chimneys=chimneys)


def test_cells_shut_limit_is_the_fixed_branch_and_petersens():
    """Shut, the moving chimney is the fixed branch: its resonance pi c / (2 t_e), and Petersen 2021
    Table II's measured chimney resonances within 3 % (bassoon_reed's comment: 2913 / 2599 / 2747
    Hz for its holes at 544, 552, 1426 mm)."""
    from tutti.woodwind import bassoon as bn

    for x, f_meas in ((544.0, 2913.0), (552.0, 2599.0), (1426.0, 2747.0)):
        h = bn.HOLES[bn.hole_index(x)]
        m_a, c, r, m_b = br.chimney_cells(h.b_m, h.t_m)
        f = 1 / (2 * math.pi * math.sqrt(float(m_a * c)))
        assert abs(f / (C / (4 * (h.t_m + HOLE_INNER_CORR * h.b_m))) - 1) < 1e-9
        assert abs(f / f_meas - 1) < 0.03, (x, f, f_meas)
        c_br = br.CHIMNEY_BRANCH * math.pi * h.b_m**2 * h.t_m / (RHO * C * C)
        assert abs(float(c) / c_br - 1) < 1e-12


def test_cells_open_limit_is_todays_inertance():
    """Open, the chimney's masses add up to the open hole's inner mass l_in = rho t_e / S_h, so its
    low-frequency inertance (with the outer l_out) is today's open hole's."""
    for b, t in ((0.0024, 0.0278), (0.0035, 0.0308), (0.007, 0.008), (0.0074, 0.006)):
        m_a, _c, _r, m_b = br.chimney_cells(b, t)
        l_in = RHO * (t + HOLE_INNER_CORR * b) / (math.pi * b * b)
        assert abs(float(m_a + m_b) / l_in - 1) < 1e-12
        assert float(m_b) > 0
    assert HOLE_OUTER_CORR > 0  # the orifice's own mass stays today's


def test_fixed_fingerings_are_untouched():
    """A fingering held still, given per sample: the same output as given once, chimneys on
    (the fixed branch, not the moving one) and off."""
    n = 6000
    for closed in (False, True):
        row = np.array([[0.0 if closed else A_OPEN, A_OPEN]])
        for chim in (False, True):
            a = _run(row, chim, n)
            b = _run(np.repeat(row, n, axis=0), chim, n)
            assert np.array_equal(a["radiated"], b["radiated"]), (closed, chim)


def test_a_slowly_closing_hole_is_continuous():
    """A hole closing over 20 ms (the curtain) and then held shut, the note sounding: the
    mouthpiece pressure has no step (its sample-to-sample change stays within the note's own)."""
    n = 24000
    area = np.tile([A_OPEN, A_OPEN], (n, 1))
    i0, i1 = 6000, 6000 + int(0.02 * FS_SIM)
    area[i0:i1, 0] = np.linspace(A_OPEN, 0.0, i1 - i0)
    area[i1:, 0] = 0.0
    mov = _run(area, True, n)
    p = mov["mouthpiece"]
    d = np.abs(np.diff(p))
    assert d[i0 - 50 : i1 + 2000].max() < 1.5 * d[2000:i0].max()


def _impulse(area: np.ndarray, n: int, k0: int) -> np.ndarray:
    """The mouthpiece's answer to a flow impulse at sample k0 (the reed held: a linear source)."""
    drive = np.zeros(n)
    drive[k0] = 1e-4
    ctl = Controls(mouth_pa=np.zeros(n), tongue=np.zeros(n), hole_area_m2=area)
    r = br.simulate(BORE, ctl, br.BassoonReed(p_m_pa=20e3), chimneys=True, drive_flow_m3s=drive)
    return r["mouthpiece"][k0:]


def test_moved_shut_is_the_fixed_branch_and_moved_open_is_close():
    """The tube's linear answer after the hole has moved: moved shut, it is the fixed shut
    fingering's (the branch) to 1e-3; moved open, the fixed open fingering's (today's open hole,
    MOVING_OPEN_SHARE's blend) to 1e-6."""
    n, k0 = 30000, 3000
    for a_end, tol in ((0.0, 1e-3), (A_OPEN, 1e-6)):
        area = np.tile([A_OPEN - a_end, A_OPEN], (n, 1))
        area[: k0 // 2, 0] = np.linspace(A_OPEN - a_end, a_end, k0 // 2)
        area[k0 // 2 :, 0] = a_end
        got = _impulse(area, n, k0)
        ref = _impulse(np.array([[a_end, A_OPEN]]), n, k0)
        assert np.max(np.abs(got - ref)) < tol * np.max(np.abs(ref)), a_end


def test_impedance_chimneys_match_the_engines_branch():
    """bore_impedance's chimneys (for the tuning's fit) put the shut hole's branch where the
    engine does: the first peak moves under 1 c, and |Z| shows the chimney's resonance as a
    change near 3.3 kHz (25 mm + 0.7 b)."""
    f = np.geomspace(100, 5000, 8000)
    a = np.array([[0.0, A_OPEN]])
    z0 = bi.input_impedance(BORE, a, f)[0]
    z1 = bi.input_impedance(BORE, a, f, chimneys=True)[0]
    p0, p1 = bi.peaks(z0, f, 0.05), bi.peaks(z1, f, 0.05)
    assert abs(1200 * math.log2(p1[0][0] / p0[0][0])) < 1
    f_ch = C / (4 * (0.025 + HOLE_INNER_CORR * 0.003))
    near = np.abs(np.log(f / f_ch)) < 0.1
    assert np.max(np.abs(np.log(np.abs(z1[near]) / np.abs(z0[near])))) > 0.05
    # one reed volume per fingering equals the scalar
    zs = bi.input_impedance(BORE, np.vstack([a, a]), f, reed_volume_m3=0.5e-6)
    zv = bi.input_impedance(BORE, np.vstack([a, a]), f, reed_volume_m3=np.array([0.5e-6] * 2))
    assert np.allclose(zs, zv, rtol=1e-12)


def test_the_shell_path_still_builds():
    """The deep reed's patched copy of simulate (bassoon_shell_play._patched finds the reed's
    update by its text) still builds from today's source."""
    sys.path.insert(0, str(ROOT / "scripts/woodwind"))
    original = br.simulate
    had = "bassoon_shell_play" in sys.modules
    try:
        sp = importlib.import_module("bassoon_shell_play")
        sim = sp._patched()
        assert callable(sim)
    finally:
        br.simulate = original
        if not had:  # importing it patches br.simulate: leave the next importer a fresh import
            sys.modules.pop("bassoon_shell_play", None)
