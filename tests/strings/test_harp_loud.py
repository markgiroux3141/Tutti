"""The loud window (tutti/strings/harp/loud.py): its linear limit, its energy, the tension's
pitch rise against the Duffing estimate, and the drag's amplitude dependence."""

from __future__ import annotations

import math

import numpy as np
import pytest
from scipy.signal import butter, sosfiltfilt

from tutti.strings.harp import coupled as hc
from tutti.strings.harp import finger as hf
from tutti.strings.harp import loud as hl

FS = 48_000.0


def _modes(label: str = "17"):
    return hc._string_modes(hc.HARP_TUNING, label)


def _lossless(m) -> np.ndarray:
    return np.stack([1j * m.omega, 1j * m.omega])


def _lossy(m) -> np.ndarray:
    lam = -m.sigma + 1j * m.omega_d
    return np.stack([lam, lam])


def _energy(m, q, v, ea, with_stretch=True):
    mass = m.modal_mass_kg
    e = 0.5 * mass * float(np.sum(v * v + (m.omega**2)[None, :] * q * q))
    if with_stretch:
        kn = m.n * math.pi / m.string.length_m
        s = float(np.sum((kn**2)[None, :] * q * q))
        e += ea * m.string.length_m * s * s / 32.0
    return e


def _pluck(m, a=1e-3):
    """A triangle at 0.35 L of height a in-plane, a / 2 sideways, at rest."""
    x0 = 0.35
    n = m.n
    shape = 2 * np.sin(n * math.pi * x0) / ((n * math.pi) ** 2 * x0 * (1 - x0))
    q = np.stack([a * shape, 0.5 * a * shape])
    return q, np.zeros_like(q)


def _fixed(**kw) -> hl.Loud:
    return hl.Loud(end_share=-1.0, end_rise=-1.0, **kw)


def test_linear_limit():
    """No drag, no tension: the window is the linear modes, exactly."""
    m = _modes()
    lam = _lossy(m)
    q0, v0 = _pluck(m)
    r = hl.ring(m, lam, q0, v0, _fixed(c_d=0.0, tension_modulation=False, max_s=0.05), FS)
    sig, wd = -lam.real, lam.imag
    z0 = q0 - 1j * (v0 + sig * q0) / wd
    z1 = z0 * np.exp(lam * r.n_steps / FS)
    assert np.allclose(r.q, z1.real, rtol=1e-9, atol=1e-15)
    assert np.allclose(r.v, (lam * z1).real, rtol=1e-9, atol=1e-12)


def test_tension_keeps_energy():
    """Lossless, tension only: the transverse plus the stretch's energy is kept (the split's
    error oscillates, it does not drift)."""
    m = _modes()
    s = m.string
    d = s.core_diameter_m or s.diameter_m
    ea = s.youngs_modulus_pa * math.pi * d * d / 4
    q0, v0 = _pluck(m, a=3e-3)
    e0 = _energy(m, q0, v0, ea)
    assert m.n.size <= hl.Loud().k_max  # every mode nonlinear (f_max 20 kHz below)
    r = hl.ring(m, _lossless(m), q0, v0, _fixed(c_d=0.0, max_s=0.3, f_max_hz=20_000.0), FS)
    e1 = _energy(m, r.q, r.v, ea)
    assert abs(e1 / e0 - 1) < 2e-3


def test_tension_pitch_rise_is_duffing():
    """One mode, lossless: the frequency rises by 3 E A k^2 a^2 / (32 mu w0^2) of itself (the
    Kirchhoff-Carrier string's Duffing estimate, small amplitude)."""
    m = _modes()
    s = m.string
    d = s.core_diameter_m or s.diameter_m
    ea = s.youngs_modulus_pa * math.pi * d * d / 4
    a = 1.5e-3
    q0 = np.zeros((2, m.n.size))
    q0[0, 0] = a
    v0 = np.zeros_like(q0)
    lam = _lossless(m)
    r = hl.ring(m, lam, q0, v0, _fixed(c_d=0.0, max_s=0.25), FS)
    y = r.end_force[0]
    # the period from the zero crossings (linear interpolation)
    i = np.nonzero((y[:-1] < 0) & (y[1:] >= 0))[0]
    t = (i + y[i] / (y[i] - y[i + 1])) / FS
    f = (t.size - 1) / (t[-1] - t[0])
    k = math.pi / s.length_m
    w0 = float(m.omega[0])
    expected = 3 * ea * k**4 * a * a / (32 * s.mu * w0 * w0)
    assert abs((f / (w0 / (2 * math.pi)) - 1) / expected - 1) < 0.05


def test_drag_grows_with_amplitude():
    """Drag only: the extra loss over 0.2 s grows with the amplitude (quadratic drag), and a
    pluck 10 x smaller is nearly linear."""
    m = _modes()
    lam = _lossy(m)
    out = {}
    for a in (0.2e-3, 2e-3):
        q0, v0 = _pluck(m, a)
        lin = hl.ring(m, lam, q0, v0, _fixed(c_d=0.0, tension_modulation=False, max_s=0.2), FS)
        drg = hl.ring(m, lam, q0, v0, _fixed(c_d=1.5, tension_modulation=False, max_s=0.2), FS)
        e_lin = _energy(m, lin.q, lin.v, 0.0, with_stretch=False)
        e_drg = _energy(m, drg.q, drg.v, 0.0, with_stretch=False)
        out[a] = 10 * math.log10(e_lin / e_drg)
    assert out[2e-3] > 3 * out[0.2e-3]
    assert out[0.2e-3] < 1.5
    assert out[2e-3] > 1.0


def test_window_ends():
    """At f the window ends by itself, and the string comes back with less energy than linear."""
    m = _modes("10")
    lam = _lossy(m)
    q0, v0 = _pluck(m, 2e-3)
    r = hl.ring(m, lam, q0, v0, hl.Loud(), FS)
    assert r.seconds < hl.Loud().max_s
    assert r.drag_share[-1] < hl.Loud().end_share
    assert np.all(np.isfinite(r.end_force))


@pytest.fixture(scope="module")
def performed_loud():
    return hc.perform([hc.FingerAt(0.05, "17", hf.DYNAMICS["f"])], 2.6, axial=False)


def test_loud_seam_is_continuous(performed_loud):
    """At the loud window's end the string's end force runs on into the coupled modes'."""
    t_s, lab, r = performed_loud.rings[0]
    i = hc.HARP_TUNING.string(lab).index
    ir = hc.sample_at(t_s, performed_loud.fs) + r.n_steps
    for row in (2 * i, 2 * i + 1):
        f = performed_loud.forces[row]
        d2 = np.abs(np.diff(f, 2))
        at = np.max(d2[ir - 4 : ir + 3])
        near = max(np.max(d2[ir - 40 : ir - 6]), np.max(d2[ir + 6 : ir + 40]))
        assert at < 2 * near + 1e-4 * np.max(np.abs(f)), (row, at, near)


@pytest.mark.parametrize("loud", [hl.Loud(), None], ids=["loud", "linear"])
def test_axial_force_has_no_step_at_the_release(loud):
    """E1 (string 42) at f: the axial force builds over the finger's window and runs on through
    the release (``coupled.window_axial``, the longitudinal modes starting each piece in
    equilibrium). Its jump over one sample there is small against its range over the window (the
    old step: the whole stretch in one sample, which rang the core's longitudinal modes)."""
    perf = hc.perform([hc.FingerAt(0.02, "42", hf.DYNAMICS["f"])], 0.8, loud=loud)
    t_s, lab, w = perf.windows[0]
    i = hc.HARP_TUNING.string(lab).index
    i_rel = hc.sample_at(t_s + w.seconds, perf.fs)
    a = perf.axial[i]
    i0 = hc.sample_at(t_s, perf.fs)
    rng_win = np.ptp(a[i0:i_rel])
    assert rng_win > 0
    jump = np.max(np.abs(np.diff(a[i_rel - 3 : i_rel + 3])))
    typical = np.median(np.abs(np.diff(a[i_rel + 3 : i_rel + 200])))
    assert jump < 0.05 * rng_win + 5 * typical, (jump, rng_win, typical)


def test_loud_window_end_has_no_click():
    """C#3 (string 30) at p, its loud window cut at 0.5 s: at the window's end the string's own
    end forces and axial force run on with no step in value or slope, and the sound has no burst
    above 2 kHz. Three faults made a click there (reports/strings/harp/tone2/README.md): the
    coupled basis' left shapes off R's inverse by 0.2 % (the string's own force stepped), the
    longitudinal modes restarted at rest (the axial force rang) and the other strings'
    sympathetic motion restarted from zero (+45 dB above 2 kHz from their ports)."""
    perf = hc.perform([hc.FingerAt(0.05, "30", hf.DYNAMICS["p"])], 1.0, loud=hl.Loud(max_s=0.5))
    t_s, lab, r = perf.rings[0]
    i_end = hc.sample_at(t_s + r.seconds, perf.fs)
    i = hc.HARP_TUNING.string(lab).index
    for name, f in (
        ("in-plane", perf.forces[2 * i]),
        ("sideways", perf.forces[2 * i + 1]),
        ("axial", perf.axial[i]),
    ):
        d2 = np.abs(np.diff(f, 2))
        at = np.max(d2[i_end - 3 : i_end + 1])
        near = max(np.max(d2[i_end - 60 : i_end - 6]), np.max(d2[i_end + 6 : i_end + 60]))
        assert at < 3 * near, (name, at, near)
    y = hc.sound(perf)
    y = y[0] if y.ndim == 2 else y
    hp = sosfiltfilt(butter(4, 2000, "highpass", fs=perf.fs, output="sos"), y)
    w = int(0.005 * perf.fs)
    e = np.array([np.mean(hp[i_end + k * w : i_end + (k + 1) * w] ** 2) for k in range(-8, 8)])
    ref = np.median(np.r_[e[:6], e[10:]])
    assert np.max(e[6:10]) < 10**0.6 * ref, 10 * np.log10(e[6:10] / ref)  # < +6 dB


def test_loud_hands_back_its_state(performed_loud):
    """The first coupled piece after the window holds the string's state at its end."""
    t_s, lab, r = performed_loud.rings[0]
    t_end = t_s + r.seconds
    seg = next(s for s in performed_loud.segments if abs(s[0] - t_end) < 1e-6)
    c, amp = seg[2], seg[3]
    q, v = hc.take_string(c, (c.right @ amp).copy(), lab)
    assert np.linalg.norm(q - r.q) < 0.02 * np.linalg.norm(r.q)
    assert np.linalg.norm(v - r.v) < 0.02 * np.linalg.norm(r.v)
