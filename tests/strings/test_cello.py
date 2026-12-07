"""The cello (docs/strings/CELLO_PLAN.md): its strings against their source, the cellist's hand, the
body's wolf mode where it was measured, the violin untouched by the cellist's profile, and an open
string bowed at mf in Helmholtz motion and in tune."""

from __future__ import annotations

import math

import numpy as np
import pytest
from scipy import signal

from tutti.strings.violin import body as bd
from tutti.strings.violin import cello as ce
from tutti.strings.violin import engine as en
from tutti.strings.violin import player
from tutti.strings.violin import violin as vn
from tutti.woodwind.air import Event


def test_strings_match_mansour_table_2_1() -> None:
    # M16 Table 2.1: tensions 131.5 / 135.5 / 135.9 / 171 N, Z0 1.46 / 1.00 / 0.67 / 0.56 kg/s,
    # B 97.8 / 28.7 / 37.9 / 39.5 x 1e-6
    for t, want in zip(ce.nominal_tensions_n(), (131.5, 135.5, 135.9, 171.0), strict=True):
        assert t == pytest.approx(want, rel=0.005)
    for s, t, b in zip(ce.STRINGS, ce.nominal_tensions_n(), (97.8, 28.7, 37.9, 39.5), strict=True):
        assert s.ei * math.pi**2 / (t * ce.LENGTH_M**2) * 1e6 == pytest.approx(b, rel=0.02)
    # tuned on the instrument: within 3 % of the rigid bridge's
    for t, t0 in zip(ce.tensions_n(), ce.nominal_tensions_n(), strict=True):
        assert abs(t / t0 - 1) < 0.03


def test_valette_q_peaks_at_the_second_or_third_mode() -> None:
    # M16: "the highest Q factor occurs at the second or the third mode"
    for s, t, f0 in zip(ce.STRINGS, ce.nominal_tensions_n(), ce.OPEN_HZ, strict=True):
        qs = [ce.valette_q(s, t, n * f0) for n in range(1, 8)]
        assert int(np.argmax(qs)) + 1 in (2, 3)


def test_wolf_mode_peaks_where_measured() -> None:
    bare = ce._spec(ce.WOLF_TRIM)  # the body without the eliminator, as the sources measured it
    assert ce._wolf_peak_hz(bare) == pytest.approx(ce.WOLF_HZ, abs=0.3)
    f = np.geomspace(60, 3000, 600)
    y = np.abs(bd.admittance(bd.state_space(bare, bd.unit_modes(bare, ce.BODY_UNIT)), f))
    assert 165 < f[np.argmax(y)] < 185  # the strongest peak is the wolf's (ZW14)


def test_eliminator_is_clamped_where_it_tunes() -> None:
    e = ce.ELIMINATOR_FITTED
    assert e is not None and 0.003 <= e.mass_kg <= 0.013  # the cellos' 3-13 g
    a = ce.eliminator_place_m(e)
    assert 0.005 < a < ce.AFTERLENGTH_M / 2  # near the bridge, on the afterlength
    t = ce.nominal_tensions_n()[e.string]
    k = t / a + t / (ce.AFTERLENGTH_M - a)
    assert math.sqrt(k / e.mass_kg) / (2 * math.pi) == pytest.approx(e.tuned_hz, rel=1e-6)


def test_eliminator_splits_and_lowers_the_wolf() -> None:
    f = np.linspace(140, 230, 901)

    def adm(spec: bd.BodySpec) -> np.ndarray:
        return np.abs(bd.admittance(bd.state_space(spec, bd.unit_modes(spec, ce.BODY_UNIT)), f))

    bare, fitted = adm(ce._spec(ce.WOLF_TRIM)), adm(ce._spec(ce.WOLF_TRIM, ce.ELIMINATOR_FITTED))
    assert fitted.max() < 0.45 * bare.max()
    near = (f > 165) & (f < 185)
    assert fitted[near].max() < 0.5 * bare[near].max()  # the wolf's own notes freed


def test_f3_on_the_d_is_helmholtz_with_the_eliminator(monkeypatch: pytest.MonkeyPatch) -> None:
    # bare, the D's F3 at mf broke to the octave (a second slip every period, CE3)
    monkeypatch.setattr(ce, "BODY", ce._spec(ce.WOLF_TRIM, ce.ELIMINATOR_FITTED))
    ctl, _ = ce.perform_plan(
        [Event(0.05, 53, True, 0.5), Event(2.1, 53, False)],
        2.3,
        seed=5,
        natural=False,
        vibrato=False,
        only_string=2,
    )
    out = ce.simulate(ctl)
    fs = en.FS_SIM
    seg = slice(int(0.6 * fs), int(2.0 * fs))
    vb = float(np.median(np.abs(ctl.bow_v_m_s[seg])))
    st = ce.slip_starts(out["slip"][seg, 2] * np.sign(ctl.bow_v_m_s[seg]), vb)
    iv = np.diff(st) / (fs / (440 * 2 ** ((53 - 69) / 12)))
    assert np.mean(np.abs(iv - 1) < 0.1) > 0.95  # one slip a period


@pytest.mark.parametrize(
    "midi, string, finger",
    [
        (36, 0, 0),
        (38, 0, 1),
        (39, 0, 2),
        (40, 0, 3),
        (41, 0, 4),
        (42, 0, 4),
        (43, 1, 0),
        (47, 1, 3),
        (57, 3, 0),
        (59, 3, 1),
    ],
)
def test_cellist_hand_in_first_position(midi: int, string: int, finger: int) -> None:
    with ce.playing():
        p = player.choose(midi, 1)
    assert (p.string, p.finger) == (string, finger)


def test_profile_leaves_the_violin_as_it_was() -> None:
    ev = [
        Event(0.05, 62, True, 0.5),
        Event(0.5, 66, True, 0.5),
        Event(0.49, 62, False),
        Event(0.9, 66, False),
    ]
    before = vn.perform(ev, 1.0, seed=3)
    ce.perform(ev[:1] + [Event(0.9, 62, False)], 1.0, seed=3)
    after = vn.perform(ev, 1.0, seed=3)
    for k in ("bow_v_m_s", "bow_force_n", "bow_x_m", "finger_x_m", "finger_press"):
        np.testing.assert_array_equal(getattr(before, k), getattr(after, k))
    assert player.OPEN_MIDI == (55, 62, 69, 76) and player.finger_of(0, 1) is None
    assert vn.tensions_n()[0] < 60  # the violin's G


def test_open_d_bowed_at_mf_is_helmholtz_and_in_tune() -> None:
    ev = [Event(0.05, 50, True, 0.5), Event(1.2, 50, False)]
    ctl = ce.perform(ev, 1.3, seed=1, natural=False, vibrato=False)
    out = ce.simulate(ctl)
    fs = en.FS_SIM
    seg = slice(int(0.5 * fs), int(1.1 * fs))
    vb = float(np.median(np.abs(ctl.bow_v_m_s[seg])))
    st = ce.slip_starts(out["slip"][seg, 2] * np.sign(ctl.bow_v_m_s[seg]), vb)
    period = fs / ce.OPEN_HZ[2]
    iv = np.diff(st) / period
    assert np.mean(np.abs(iv - 1) < 0.1) > 0.95  # one slip a period
    f = fs * (st.size - 1) / float(st[-1] - st[0])
    assert abs(1200 * math.log2(f / ce.OPEN_HZ[2])) < 3.0


def test_bow_place_is_the_cellists() -> None:
    # W18: 70 +- 9 mm from the bridge over 1297 notes (18.8-102 mm); the map's pp / mf within 2 sd
    # of it, f / ff nearer (session 4, the loud forces); the player at ``BOW_PLACE`` of the map
    # (session 6, the user's ear: 43 mm at mf), inside W18's range
    mm = [x * 1000 for *_, x in ce.DYNAMICS_POINTS]
    assert all(70 - 18 <= x / ce.BOW_PLACE <= 70 + 18 for x in mm[:2])
    assert all(18.8 <= x <= 102 for x in mm)
    assert mm == sorted(mm, reverse=True)  # louder nearer the bridge (Schelleng)


def test_a_rounded_slip_counts_once() -> None:
    # one period: stick at 0, a broad slip whose shoulder crosses -2 v_b twice
    v_b = 0.3
    one = np.r_[np.zeros(80), -2.5 * v_b, -1.9 * v_b, -2.6 * v_b, -3 * v_b, -1 * v_b, np.zeros(15)]
    dv = np.tile(one, 10)
    assert ce.slip_starts(dv, v_b).size == 10
    assert ce.classify_motion(dv, 1.0 / one.size, v_b, fs=1.0) == "helmholtz"


def test_bow_keeps_its_distance_down_to_the_knee() -> None:
    ev = [Event(0.05, 43, True, 0.5), Event(0.6, 43, False), Event(0.6, 50, True, 0.5)]
    ev += [Event(1.2, 50, False), Event(1.2, 66, True, 0.5), Event(1.8, 66, False)]
    ctl, _plan = ce.perform_plan(ev, 1.9, seed=1, natural=False, vibrato=False, only_string=1)
    fs = en.FS_SIM

    def x_at(a: float, b: float) -> float:
        return float(np.median(ctl.bow_x_m[int(a * fs) : int(b * fs)]))

    assert x_at(0.3, 0.55) == pytest.approx(ce.BOW_X_M[1] * ce.BOW_PLACE, rel=0.1)  # the open G
    assert x_at(0.9, 1.15) == pytest.approx(x_at(0.3, 0.55), rel=0.05)  # a fifth up: the same
    stop = ce.LENGTH_M * 2 ** (-(66 - 43) / 12)  # F#4 on the G: a 0.18 m stop, under the knee
    assert x_at(1.5, 1.75) / stop < player.BETA_RANGE[1] * 1.05


def test_force_leans_on_heavy_strings_when_soft() -> None:
    # Schelleng: the minimum force as Z0 ** 2, the maximum as Z0; soft Z0 ** 1.25, loud Z0
    zr = np.array(ce.force_scale())
    for vel, power in ((0.5, ce.FORCE_Z_POWER[0]), (0.8, ce.FORCE_Z_POWER[1])):
        ev = [Event(0.05, 36, True, vel), Event(0.5, 36, False)]
        ctl, _ = ce.perform_plan(ev, 0.6, seed=1, natural=False, vibrato=False)
        i = int(0.3 * en.FS_SIM)
        f_a = ctl.bow_force_n[i, 0] / zr[0] ** power  # the A-referred force
        pts = ce.DYNAMICS_POINTS
        a_force = np.interp(vel, [p[0] for p in pts], [p[2] for p in pts])
        assert f_a == pytest.approx(a_force, rel=0.05)


def _off_harmonic_share(x: np.ndarray, fs: float, f0: float) -> float:
    """The share of a held note's energy between its harmonics, 60 Hz-6 kHz (its pitch by a
    harmonic comb near ``f0``; the mask +-max(4 % f0, 1.2 % k f0)): Iowa's held cello notes
    0.1-0.7 % (CELLO_PLAN.md "Smoothness")."""
    f, p = signal.welch(x, fs, nperseg=1 << 14)
    df = f[1] - f[0]

    def comb(g: float) -> float:
        ks = np.arange(1, int(3000 / g) + 1)
        return float(p[np.clip(np.round(ks * g / df).astype(int), 0, p.size - 1)].sum())

    f0 = max((f0 * 2 ** (c / 1200) for c in range(-60, 61, 2)), key=comb)
    band = (f > 60) & (f < 6000)
    k = np.maximum(np.round(f / f0), 1)
    harm = np.abs(f - k * f0) < np.maximum(np.maximum(0.04 * f0, 0.012 * k * f0), 1.5 * df)
    return float(p[band & ~harm].sum() / p[band].sum())


def test_loud_c_string_is_smooth() -> None:
    # G2 on the C at the tone set's ff: 22 % between the harmonics at the old force (8.4 N)
    ev = [Event(0.05, 43, True, 0.8), Event(2.0, 43, False)]
    ctl, _ = ce.perform_plan(ev, 2.3, seed=1143, natural=False, vibrato=False, only_string=0)
    assert float(np.median(ctl.bow_force_n[int(1.0 * en.FS_SIM) :, 0][:1000])) < 6.0
    out = ce.simulate(ctl)
    fs = en.FS_SIM
    seg = out["radiated"][int(0.8 * fs) : int(1.9 * fs)]
    assert _off_harmonic_share(seg, fs, 440 * 2 ** ((43 - 69) / 12)) < 0.02


def test_a_window_opening_mid_slip_does_not_count_it() -> None:
    v_b = 0.3
    one = np.r_[np.zeros(80), -3 * np.ones(10) * v_b, np.zeros(10)]
    dv = np.tile(one, 5)[85:]  # opens inside the first slip
    assert ce.slip_starts(dv, v_b).size == 4


def _crossing_onset_s(seed: int) -> float:
    """Open G slurred to open D at mf: the D's time to Helmholtz (ten slips a period apart)."""
    t1 = 0.6
    ev = [Event(0.05, 43, True, 0.5), Event(t1, 50, True, 0.5), Event(t1 + 0.005, 43, False)]
    ev.append(Event(1.3, 50, False))
    ctl, plan = ce.perform_plan(
        ev, 1.4, seed=seed, natural=True, vibrato=False, strokes=[(0.05, 1.3)]
    )
    assert [p.string for _t, _m, p, _s in plan.notes] == [1, 2]
    out = ce.simulate(ctl)
    fs = en.FS_SIM
    seg = slice(int(t1 * fs), int(1.25 * fs))
    vb = float(np.median(np.abs(ctl.bow_v_m_s[seg])))
    st = ce.slip_starts(out["slip"][seg, 2] * np.sign(ctl.bow_v_m_s[seg]), vb)
    ok = np.abs(np.diff(st) / (fs / ce.OPEN_HZ[2]) - 1) < 0.1
    first = next((i for i in range(ok.size - 9) if ok[i : i + 10].all()), None)
    return math.inf if first is None else st[first] / fs


def test_slurred_crossing_reaches_helmholtz_quickly() -> None:
    # CELLO_PLAN.md CE5: 30 crossings' median 0.04 s; the violinist's speed through it, 0.26 s.
    # Six seeds (session 4: seed 1 is the slow one, 0.29 s before the loud forces, 0.56 s after,
    # the others unchanged; median 0.081 -> 0.089 s)
    on = np.array([_crossing_onset_s(seed) for seed in range(1, 7)])
    assert np.median(on) < 0.12 and np.all(np.isfinite(on)) and np.sum(on > 0.3) <= 1
