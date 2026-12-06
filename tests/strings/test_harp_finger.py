"""The harpist's fingertip (``tutti.strings.harp.finger``) against Chadefaux's measured plucks,
and its window inside ``coupled.perform`` (docs/strings/HARP_STRING_DEPTH_BUILD_HANDOFF.md
"Checks before calling it done").

Sources: Chadefaux et al., JASA 131, 844 (2012): Fig. 8's release states on string 30 (D_tr
0.5-8 mm, V_tr 0.2-5 m/s, correlated), Table III's slipping times (1.2-6 ms), the kinetic share
(15-37 %); Chadefaux et al., JASA 133, 2444 (2013): the release is sudden (the string leaves the
pad's edge: the acceleration jumps)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from tutti.strings.harp import coupled as hc
from tutti.strings.harp import finger as hf
from tutti.strings.harp import strings as hs

TIP_5MM = (
    "the fingertip end at 5 mm from string 14 down (finger.TIP_POINTS, the user's choice by ear,"
    " 2026-12-05) takes string 30's soft plucks outside Chadefaux's measured release: p kinetic"
    " share 0.63 / angle 65 deg, mf 0.50 / 52 deg (1 mm: 0.36 / 42); f stays inside (0.38 / 43)."
    " The position (0.453 there) is not the cause. Open: an end that grows with the press (the"
    " pulp flattening), docs/strings/HARP_TONE_HANDOFF.md"
)


@pytest.fixture(scope="module")
def string30():
    return hs.string("30").modes()


@pytest.fixture(scope="module")
def windows(string30):
    return {dyn: hf.play(string30, g) for dyn, g in hf.DYNAMICS.items()}


def test_release_inside_chadefaux_cloud(windows):
    for dyn, w in windows.items():
        r = w.release
        assert 0.5e-3 <= r["displacement_m"] <= 8e-3, (dyn, r["displacement_m"])
        assert 0.2 <= r["speed_m_s"] <= 5.0, (dyn, r["speed_m_s"])


@pytest.mark.xfail(strict=True, reason=TIP_5MM)
def test_release_displacement_and_speed_correlated(windows):
    d = [windows[k].release["displacement_m"] for k in ("p", "mf", "f")]
    v = [windows[k].release["speed_m_s"] for k in ("p", "mf", "f")]
    assert d[0] < d[1] < d[2] and v[0] < v[1] < v[2]
    ratio = [vi / di for vi, di in zip(v, d, strict=True)]
    assert max(ratio) / min(ratio) < 1.5  # Fig. 8's cloud lies along a line through 0


def test_slip_time_within_table_iii(windows):
    for dyn, w in windows.items():
        assert 1.2e-3 <= w.release["slip_s"] <= 6e-3, (dyn, w.release["slip_s"])


@pytest.mark.xfail(strict=True, reason=TIP_5MM)
def test_kinetic_share_within_chadefaux(windows):
    """His share is D_tr and V_tr read as triangles over the string (2013 Eqs. 21-22). His range
    is two example points' shares, "~15 %" and "~37 %" (2012 Sec. IV.B.1), so the bound is what
    rounds to them (p with the rounded end gives 0.374)."""
    for dyn, w in windows.items():
        share = w.release["kinetic_share_triangles"]
        assert 0.145 <= share < 0.375, (dyn, share)


def _fall_s(w) -> float:
    """The release's last fall: the time from the force's last step at 90 % of its value 0.5 ms
    before the release, to the release (one step for a sharp edge)."""
    f = np.hypot(w.trace["f_n"], w.trace["f_t"])
    ref = f[-1 - int(0.5e-3 * hf.FS_SIM)]
    above = np.nonzero(f >= 0.9 * ref)[0]
    return (len(f) - 1 - int(above.max())) / hf.FS_SIM


def test_release_is_sudden_on_string_30(string30):
    """Chadefaux 2012 found the release where "the string acceleration suddenly jumps", on film
    with ~0.58 ms of uncertainty (three frames), on string 30 (a 7 ms period): the rounded end's
    fall from half the slip's force to the release is inside that."""
    for dyn in ("p", "mf", "f"):
        w = hf.play(string30, hf.DYNAMICS[dyn], trace=True)
        assert w.trace["phase"][-1] == 3
        assert _fall_s(w) < 0.58e-3, (dyn, _fall_s(w))


def test_treble_release_fades_over_its_period():
    """The rounded end's point: the same geometry is a fade against a treble string's period
    (B5, 1 ms): at p the last fall takes over a sixth of the period (the depth pass's sharp edge:
    one step); a stronger pluck runs off the end faster (f: ~0.1 ms, still not a step), so p is
    darker than f (the bridge force's share above 2 kHz)."""
    m = hs.string("10").modes()
    shares, falls = {}, {}
    for dyn in ("p", "f"):
        w = hf.play(m, hf.DYNAMICS[dyn], trace=True)
        falls[dyn] = _fall_s(w)
        z = w.q - 1j * (w.v + m.sigma * w.q) / m.omega_d
        amp2 = np.sum(np.abs(m.bridge_force_gain()[None, :] * z) ** 2, axis=0)
        shares[dyn] = float(amp2[m.f_hz > 2000].sum() / amp2.sum())
    assert falls["p"] > (1 / 6) / hs.string("10").frequency_hz, falls
    assert falls["p"] > falls["f"] > 5.0 / hf.FS_SIM, falls
    assert shares["p"] < shares["f"], shares


def test_sharp_edge_is_the_step():
    """R = 0 is the depth pass's release: the force on the step before is most of the slip's."""
    import dataclasses

    w = hf.play(
        hs.string("10").modes(),
        hf.DYNAMICS["mf"],
        pad=dataclasses.replace(hf.Pad(), tip_radius_m=0.0),
        trace=True,
    )
    assert w.release["force_before_n"] > 0.5 * w.release["force_at_slip_n"], w.release
    assert _fall_s(w) < 2.0 / hf.FS_SIM


@pytest.mark.xfail(strict=True, reason=TIP_5MM)
def test_release_polarization_between_the_pull_and_the_slip(windows):
    """The string leaves at an angle between the pull's (25 deg) and the turned pad's: Chadefaux
    2013 Sec. IV.B.1 reads the slip's orientation at ~45 deg."""
    for dyn, w in windows.items():
        assert 25.0 <= w.release["angle_deg"] <= 55.0, (dyn, w.release["angle_deg"])


def test_finger_on_a_ringing_string_damps_it(string30, windows):
    """A repeated note: the landing finger takes up the old vibration, so the new release is
    nearly the one from rest (what is left of the old ring is under 15 % of its energy)."""
    m = string30
    w1 = windows["mf"]
    lam = -m.sigma + 1j * m.omega_d
    z = (w1.q - 1j * (w1.v + m.sigma * w1.q) / m.omega_d) * np.exp(lam * 0.3)
    q0, v0 = z.real, (lam * z).real
    mass = m.modal_mass_kg
    e_ring = 0.5 * mass * float(np.sum(v0**2 + m.omega[None, :] ** 2 * q0**2))
    w2 = hf.play(m, hf.DYNAMICS["mf"], q0=q0, v0=v0)
    dq, dv = w2.q - w1.q, w2.v - w1.v
    e_left = 0.5 * mass * float(np.sum(dv**2 + m.omega[None, :] ** 2 * dq**2))
    assert e_left < 0.15 * e_ring, (e_left, e_ring)


def test_cost_per_pluck(string30):
    """The handoff's estimate was 1-4 s per pluck; measured ~0.8 s (52 us a step)."""
    import time

    t0 = time.perf_counter()
    hf.play(string30, hf.DYNAMICS["f"])
    assert time.perf_counter() - t0 < 4.0


@pytest.fixture(scope="module")
def performed():
    return hc.perform([hc.FingerAt(0.05, "30", hf.DYNAMICS["f"])], 0.6, axial=False, loud=None)


def test_perform_seam_is_continuous(performed):
    """The window's end force runs on into the coupled modes' at the release."""
    ts, lab, w = performed.windows[0]
    i = hs.string(lab).index
    ir = int(round((ts + w.seconds) * performed.fs))
    for row in (2 * i, 2 * i + 1):
        f = performed.forces[row]
        typical = np.median(np.abs(np.diff(f[ir + 5 : ir + 200])))
        assert np.max(np.abs(np.diff(f[ir - 5 : ir + 5]))) < 5 * typical + 1e-3 * np.max(np.abs(f))


def test_rigid_end_is_a_small_error(performed):
    """The window runs the string on rigid ends: the board under string 30 moves (the body
    driven by the window's end forces) far less than the string at the finger."""
    ts, lab, w = performed.windows[0]
    s = hs.string(lab)
    c = performed.segments[0][2]
    b = c.body
    n = int(round((ts + w.seconds) * performed.fs))
    vel = hc.body_drive(b, hc.ports(b), performed.forces[:, :n], performed.fs, "velocity", s.index)
    disp = np.cumsum(vel) / performed.fs
    end = np.max(np.abs(disp)) * math.cos(math.radians(s.angle_deg))
    assert end < 0.01 * w.release["displacement_m"], (end, w.release["displacement_m"])


def test_perform_keeps_the_released_energy(performed):
    """The string's state goes back into the coupled modes at the release: the first coupled
    piece after it holds the window's energy (the body's share is small)."""
    ts, lab, w = performed.windows[0]
    t_rel = ts + w.seconds
    seg = next(s for s in performed.segments if abs(s[0] - t_rel) < 1e-9)
    c, amp = seg[2], seg[3]
    z = c.right @ amp
    q, v = hc.take_string(c, z.copy(), lab)
    # the coupled basis mixes a few partials with near neighbours: the state, not each mode
    assert np.linalg.norm(q - w.q) < 0.02 * np.linalg.norm(w.q)
    assert np.linalg.norm(v - w.v) < 0.02 * np.linalg.norm(w.v)
