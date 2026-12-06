"""The harpist's fingertip (``tutti.strings.harp.finger``) against Chadefaux's measured plucks,
and its window inside ``coupled.perform`` (docs/strings/HARP_STRING_DEPTH_BUILD_HANDOFF.md
"Checks before calling it done").

Sources: Chadefaux et al., JASA 131, 844 (2012): Fig. 8's release states on string 30 (D_tr
0.5-8 mm, V_tr 0.2-5 m/s, correlated), Table III's slipping times (1.2-6 ms), the kinetic share
(15-37 %); Chadefaux et al., JASA 133, 2444 (2013): the release is sudden (the string leaves the
pad's edge: the acceleration jumps)."""

from __future__ import annotations

import dataclasses
import math

import numpy as np
import pytest

from tutti.strings.harp import coupled as hc
from tutti.strings.harp import finger as hf
from tutti.strings.harp import strings as hs

TIP_LOW = (
    "the low end at p 1 / mf 1.5 / f 2 mm from string 28 down (finger.TIP_LOW_GRIP_POINTS, the"
    " user's choice, 2026-12-05, tone2 call 7) leaves string 30 at Chadefaux's position just past"
    " his '~37 %': p 0.379, mf 0.379, f 0.352 (the bound < 0.375; p needs 0.8 mm, mf 1.2 mm;"
    " 3 / 4 / 5 mm gave p 0.51 / mf 0.48 / f 0.40)"
)
CHADEFAUX_POSITION = 0.36
"""String 30's plucking position in Chadefaux et al. 2012 Fig. 7 (0.33-0.385, his ten harpists):
the release tests replay his condition, not the default's 0.25 (finger.POSITION_POINTS)."""


@pytest.fixture(scope="module")
def string30():
    return hs.string("30").modes()


@pytest.fixture(scope="module")
def windows(string30):
    return {
        dyn: hf.play(string30, dataclasses.replace(g, position=CHADEFAUX_POSITION))
        for dyn, g in hf.DYNAMICS.items()
    }


def test_tip_grows_with_the_press():
    """Strings 14-27: the end is p 3 / mf 4 / f 5 mm at the dynamics' grips, interpolated in the
    grip; from string 28 down p 1 / mf 1.5 / f 2 mm (the snap, tone2 call 7); the treble keeps
    1 mm at every grip through string 10."""
    grips = {dyn: g.grip_n for dyn, g in hf.DYNAMICS.items()}
    for lab in ("14", "25", "27"):
        got = {dyn: round(hf.tip_radius(lab, gn) * 1e3, 6) for dyn, gn in grips.items()}
        assert got == {"p": 3.0, "mf": 4.0, "f": 5.0}, (lab, got)
    for lab in ("28", "30", "44", "45"):
        got = {dyn: round(hf.tip_radius(lab, gn) * 1e3, 6) for dyn, gn in grips.items()}
        assert got == {"p": 1.0, "mf": 1.5, "f": 2.0}, (lab, got)
    assert 4.0e-3 < hf.tip_radius("25", 7.0) < 5.0e-3
    for lab in ("00", "5", "10"):
        assert all(hf.tip_radius(lab, gn) == 1.0e-3 for gn in grips.values()), lab
    assert 1.0e-3 < hf.tip_radius("12", grips["p"]) < hf.tip_radius("12", grips["f"]) < 5.0e-3


def test_low_middle_plucked_at_a_quarter():
    """Strings 28-33 at 0.25 (the references' combs), their neighbours unchanged."""
    assert hf.plucking_position("27") == 0.47
    for lab in range(28, 34):
        assert hf.plucking_position(str(lab)) == 0.25, lab
    assert hf.plucking_position("34") == 0.43


def test_release_inside_chadefaux_cloud(windows):
    for dyn, w in windows.items():
        r = w.release
        assert 0.5e-3 <= r["displacement_m"] <= 8e-3, (dyn, r["displacement_m"])
        assert 0.2 <= r["speed_m_s"] <= 5.0, (dyn, r["speed_m_s"])


def test_release_displacement_and_speed_correlated(windows):
    d = [windows[k].release["displacement_m"] for k in ("p", "mf", "f")]
    v = [windows[k].release["speed_m_s"] for k in ("p", "mf", "f")]
    assert d[0] < d[1] < d[2] and v[0] < v[1] < v[2]
    ratio = [vi / di for vi, di in zip(v, d, strict=True)]
    assert max(ratio) / min(ratio) < 1.5  # Fig. 8's cloud lies along a line through 0


def test_slip_time_within_table_iii(windows):
    for dyn, w in windows.items():
        assert 1.2e-3 <= w.release["slip_s"] <= 6e-3, (dyn, w.release["slip_s"])


@pytest.mark.xfail(strict=True, reason=TIP_LOW)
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
    w = hf.play(
        hs.string("10").modes(),
        hf.DYNAMICS["mf"],
        pad=dataclasses.replace(hf.Pad(), tip_radius_m=0.0),
        trace=True,
    )
    assert w.release["force_before_n"] > 0.5 * w.release["force_at_slip_n"], w.release
    assert _fall_s(w) < 2.0 / hf.FS_SIM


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
    g = dataclasses.replace(hf.DYNAMICS["mf"], position=CHADEFAUX_POSITION)
    w2 = hf.play(m, g, q0=q0, v0=v0)
    dq, dv = w2.q - w1.q, w2.v - w1.v
    e_left = 0.5 * mass * float(np.sum(dv**2 + m.omega[None, :] ** 2 * dq**2))
    assert e_left < 0.15 * e_ring, (e_left, e_ring)


def _ringing(m, ring_s: float) -> tuple[hf.Window, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """String ``m`` plucked mf from rest: the window, its end force on to 15 ms after the release
    (the attack), the state ``ring_s`` after the release and the end force over the 20 ms before
    it (rigid ends)."""
    w1 = hf.play(m, hf.DYNAMICS["mf"])
    lam = -m.sigma + 1j * m.omega_d
    z0 = w1.q - 1j * (w1.v + m.sigma * w1.q) / m.omega_d
    gain = m.bridge_force_gain()

    def free(t: np.ndarray) -> np.ndarray:
        return sum(
            (gain * (z0[p][None, :] * np.exp(lam[None, :] * t[:, None])).real).sum(1)
            for p in (0, 1)
        )

    fs = w1.fs_out
    attack = np.concatenate([w1.end_force.sum(0), free(np.arange(1, int(0.015 * fs) + 1) / fs)])
    before = free(ring_s - np.arange(int(0.02 * fs), 0, -1) / fs)
    z = z0 * np.exp(lam * ring_s)
    return w1, attack, z.real, (lam * z).real, before


def _hf_db(x: np.ndarray, fs: float) -> np.ndarray:
    """The level above 4 kHz in 5 ms bins (dB), causal (the bins' order is time's)."""
    from scipy.signal import butter, sosfilt

    y = sosfilt(butter(4, 4000, "high", fs=fs, output="sos"), x)
    n = int(0.005 * fs)
    k = y.size // n
    return 10 * np.log10(np.mean(y[: k * n].reshape(k, n) ** 2, axis=1) + 1e-30)


def test_placing_leaves_a_string_at_rest_unchanged():
    """Placing on a silent string only starts the window earlier: the release is bit for bit the
    one without it, and the placing's own end force is zero."""
    m = hs.string("20").modes()
    g = hf.DYNAMICS["mf"]
    w0 = hf.play(m, g)
    wp = hf.play(m, dataclasses.replace(g, place_s=0.05))
    assert np.array_equal(w0.q, wp.q) and np.array_equal(w0.v, wp.v)
    n_place = round(0.05 * w0.fs_out)
    assert wp.end_force.shape[1] == w0.end_force.shape[1] + n_place
    assert not np.any(wp.end_force[:, :n_place])
    assert math.isclose(wp.landed_s - w0.landed_s, n_place / w0.fs_out, abs_tol=1e-12)


def test_placing_without_loss_is_the_free_string():
    """The placing's stepping is exact: with no loss it is the free ringing (z e^(lambda t))."""
    m = hs.string("20").modes()
    _, _, q0, v0, _ = _ringing(m, 0.3)
    sw = m.spread_weights(hf.plucking_position("20") * m.string.length_m, hf.Pad().width_m)
    n = 960  # 10 ms at FS_SIM
    q, v, _ = hf._place(m, sw, q0, v0, 0.0, 0.02, n, 2)
    lam = -m.sigma + 1j * m.omega_d
    z = (q0 - 1j * (v0 + m.sigma * q0) / m.omega_d) * np.exp(lam * n / hf.FS_SIM)
    assert np.allclose(q, z.real, rtol=0, atol=1e-9 * np.abs(q0).max())
    assert np.allclose(v, (lam * z).real, rtol=0, atol=1e-9 * np.abs(v0).max())


@pytest.mark.parametrize(
    "label, ring_s, firm, re_attack_db",
    [
        # RWC's staccato damps (reports/strings/harp/damp/reference.json, the damp's level above
        # 4 kHz re the attack): upper-middle median -20 (IQR -25..-15), middle -8.6 (-15..-3),
        # wound -10.3 (-15..0); the wound string placed firmer, as the score does when short of
        # time
        ("20", 0.316, 1.0, -15.0),
        ("24", 0.5, 1.0, -8.0),
        ("35", 0.32, 2.0, 0.0),
    ],
)
def test_placing_stops_a_ringing_string_quietly(label, ring_s, firm, re_attack_db):
    """A string played again while it rings, the finger placed until it settles
    (``settle_time``), its pull from the string: nothing above 4 kHz over the whole window
    (placing, landing, pull) louder than RWC's real damps re the note's attack, and the new
    release nearly the one from rest. Without placing the finger lands on the swinging string and
    the bounces click (G4: +26 dB re the attack)."""
    m = hs.string(label).modes()
    w1, attack, q0, v0, before = _ringing(m, ring_s)
    att = _hf_db(attack, w1.fs_out)[-3:].max()
    g = dataclasses.replace(hf.DYNAMICS["mf"], place_firm=firm, gap_m=hf.LAND_TOL_M)
    t_set = hf.settle_time(m, q0, v0, g)
    assert t_set is not None
    w2 = hf.play(m, dataclasses.replace(g, place_s=t_set), q0=q0, v0=v0)
    w1 = hf.play(m, g)
    # the ringing before it runs into the filter (a causal high-pass started on the window's
    # first sample would ring by itself)
    x = np.concatenate([before, w2.end_force.sum(0)])
    assert _hf_db(x, w2.fs_out)[4:].max() - att < re_attack_db
    mass = m.modal_mass_kg
    dq, dv = w2.q - w1.q, w2.v - w1.v
    e_left = 0.5 * mass * float(np.sum(dv**2 + m.omega[None, :] ** 2 * dq**2))
    e1 = w1.release["energy_j"]
    assert e_left < 0.01 * e1, (e_left, e1)


def _fall_10db_ms(m, before: np.ndarray, ef: np.ndarray) -> float:
    """From -3 dB to -10 dB re the 20 ms before the finger, on 2 ms frames (the RWC measure,
    scratch damp_shape2.py)."""
    x = np.concatenate([before, ef])
    n = int(0.002 * 48_000)
    k = x.size // n
    lv = 10 * np.log10(np.mean(x[: k * n].reshape(k, n) ** 2, axis=1) + 1e-30)
    i0 = before.size // n
    ref = float(np.median(lv[i0 - 10 : i0]))
    after = lv[i0:]
    i3 = int(np.flatnonzero(after < ref - 3)[0])
    return float(np.flatnonzero(after[i3:] < ref - 10)[0]) * 2.0


@pytest.mark.parametrize(
    "label, iqr_ms",
    # RWC's staccato damps, the fall from -3 to -10 dB, IQR (reports/strings/harp/damp/README.md
    # "The fall"): upper-middle 12-34, middle 8-31, low middle 22-151, wound 36-300
    [("17", (12, 34)), ("24", (8, 31)), ("30", (22, 151)), ("38", (36, 300))],
)
def test_placing_falls_like_rwc(label, iqr_ms):
    """The gentle placing (``Pad.place_z_frac``, ``Gesture.place_ramp_s``) lets a ringing string
    die as fast as real harpists' damps, not in the 2-12 ms of the skin's whole loss."""
    m = hs.string(label).modes()
    w1, _, q0, v0, _ = _ringing(m, 0.3)
    lam = -m.sigma + 1j * m.omega_d
    z0 = q0 - 1j * (v0 + m.sigma * q0) / m.omega_d
    t = -np.arange(int(0.04 * w1.fs_out), 0, -1) / w1.fs_out
    gain = m.bridge_force_gain()
    before = sum(
        (gain * (z0[p][None, :] * np.exp(lam[None, :] * t[:, None])).real).sum(1) for p in (0, 1)
    )
    sw = m.spread_weights(hf.plucking_position(label) * m.string.length_m, hf.Pad().width_m)
    r = hf.place_loss(m, hf.Gesture())
    _, _, ef = hf._place(m, sw, q0, v0, r, hf.Gesture().place_ramp_s, int(0.4 * hf.FS_SIM), 2)
    fall = _fall_10db_ms(m, before, ef.sum(0))
    assert iqr_ms[0] <= fall <= iqr_ms[1], fall


def test_firmer_placing_settles_sooner():
    """The score's lever when time is short: pressing the placing finger firmer (up to the
    skin's whole loss) settles the string sooner."""
    m = hs.string("20").modes()
    _, _, q0, v0, _ = _ringing(m, 0.3)
    g = hf.DYNAMICS["mf"]
    t1 = hf.settle_time(m, q0, v0, g)
    t4 = hf.settle_time(m, q0, v0, dataclasses.replace(g, place_firm=4.0))
    assert t1 is not None and t4 is not None and t4 < 0.7 * t1, (t1, t4)
    assert hf.place_loss(m, dataclasses.replace(g, place_firm=1e3)) == hf.Pad().skin_r_n_s_m


def test_quick_gesture_keeps_the_release():
    """The quick pull: the whole contact about Chadefaux's shortest (56 ms), the grip inside his
    1.3-8.2 N, and the release the full pull's (energy by construction; displacement and kinetic
    share close)."""
    m = hs.string("10").modes()
    g = hf.DYNAMICS["mf"]
    w0 = hf.play(m, g)
    q = hf.quick_gesture(m, g)
    w = hf.play(m, q)
    assert 0.045 <= w.seconds - w.landed_s <= 0.065, w.seconds - w.landed_s
    assert 1.3 <= q.grip_n <= 8.2, q.grip_n
    assert math.isclose(w.release["energy_j"], w0.release["energy_j"], rel_tol=0.01)
    assert math.isclose(w.release["displacement_m"], w0.release["displacement_m"], rel_tol=0.08), (
        w.release["displacement_m"],
        w0.release["displacement_m"],
    )
    assert abs(w.release["kinetic_share"] - w0.release["kinetic_share"]) < 0.05


def test_flick_through_a_ringing_string():
    """The flick (``Gesture.flick``): a finger moving through the string at a steady speed, curling
    from the touch. From rest, 0.3 m/s over a 10 ms turn is about the mf pull's level with a
    ~15 ms touch, and a faster finger is louder; on a ringing string it still lets go."""
    m = hs.string("10").modes()
    e_mf = hf.play(m, hf.DYNAMICS["mf"]).release["energy_j"]

    def flick(v: float) -> hf.Gesture:
        return dataclasses.replace(
            hf.DYNAMICS["mf"],
            flick=True,
            land_speed_m_s=v,
            gap_m=3e-3,
            turn_s=0.01,
            flick_depth_m=1e-3,
        )

    w3, w6 = hf.play(m, flick(0.3)), hf.play(m, flick(0.6))
    assert abs(10 * math.log10(w3.release["energy_j"] / e_mf)) < 3.0
    assert 0.008 < w3.seconds - w3.landed_s < 0.025
    assert w6.release["energy_j"] > 2.0 * w3.release["energy_j"]
    # wherever the string is in its swing when the finger comes, the pluck is nearly the same
    # (with no push before the curl, a third of the phases threw the string off: -25 dB)
    per = 1.0 / hs.string("10").frequency_hz
    for k in range(4):
        _, _, q0, v0, _ = _ringing(m, 1.0 + k * per / 4)
        e = hf.play(m, flick(0.3), q0=q0, v0=v0).release["energy_j"]
        assert abs(10 * math.log10(e / w3.release["energy_j"])) < 3.0, k


def test_cost_per_pluck(string30):
    """The handoff's estimate was 1-4 s per pluck; measured ~0.8 s (52 us a step)."""
    import time

    t0 = time.perf_counter()
    hf.play(string30, hf.DYNAMICS["f"])
    assert time.perf_counter() - t0 < 4.0


@pytest.fixture(scope="module")
def performed():
    return hc.perform([hc.FingerAt(0.05, "30", hf.DYNAMICS["f"])], 0.6, axial=False, loud=None)


def seam_is_smooth(f: np.ndarray, ir: int) -> tuple[float, float]:
    """The end force's curvature (second difference) at a seam ``ir`` and its largest nearby
    (6-40 samples either side): a step, a doubled or a dropped sample shows at the seam alone."""
    d2 = np.abs(np.diff(f, 2))
    at = float(np.max(d2[ir - 4 : ir + 3]))
    near = float(max(np.max(d2[ir - 40 : ir - 6]), np.max(d2[ir + 6 : ir + 40])))
    return at, near


def test_perform_seam_is_continuous(performed):
    """The window's end force runs on into the coupled modes' at the release (string 30 f at the
    default's 0.25, released on a half sample: the window and the piece share one sample rule)."""
    ts, lab, w = performed.windows[0]
    i = hs.string(lab).index
    ir = hc.sample_at(ts + w.seconds, performed.fs)
    for row in (2 * i, 2 * i + 1):
        f = performed.forces[row]
        at, near = seam_is_smooth(f, ir)
        assert at < 2 * near + 1e-4 * np.max(np.abs(f)), (row, at, near)


@pytest.mark.parametrize("label,dyn", [("30", "f"), ("25", "p"), ("17", "f")])
def test_loud_release_seam_is_continuous(label, dyn):
    """The default path, the finger's window into the loud window: no sample counted twice or
    left out (before the one sample rule, a release on a half sample rounded down doubled the end
    force for a sample: string 30 f 7.48 N against 3.75, a click)."""
    perf = hc.perform([hc.FingerAt(0.05, label, hf.DYNAMICS[dyn])], 0.25, axial=False)
    ts, lab, w = perf.windows[0]
    i = hs.string(lab).index
    ir = hc.sample_at(ts + w.seconds, perf.fs)
    for row in (2 * i, 2 * i + 1):
        f = perf.forces[row]
        at, near = seam_is_smooth(f, ir)
        assert at < 2 * near + 1e-4 * np.max(np.abs(f)), (label, dyn, row, at, near)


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
