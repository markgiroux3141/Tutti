"""The double bass (docs/strings/BASS_PLAN.md): its strings against their sources, the body against
the one bass measured in absolute units, the bassist's hand, the cellist's and violinist's players
untouched by the bassist's profile, and the open strings bowed at mf in Helmholtz motion, in tune."""

from __future__ import annotations

import numpy as np
import pytest

from tutti.strings.bass import bass as db
from tutti.strings.violin import body as bd
from tutti.strings.violin import cello as ce
from tutti.strings.violin import engine as en
from tutti.strings.violin import player
from tutti.strings.violin import violin as vn
from tutti.woodwind.air import Event


def test_strings_inside_guettlers_table() -> None:
    # Guettler's "Typical properties": E 37.32-44.12, A 20.45-23.88, D 10.96-13.12, G 5.98-7.25 g/m
    lo = (37.32e-3, 20.45e-3, 10.96e-3, 5.98e-3)
    hi = (44.12e-3, 23.88e-3, 13.12e-3, 7.25e-3)
    for r, a, b in zip(db.rho_l(), lo, hi, strict=True):
        assert a <= r <= b
    # tuned on the instrument: within 3 % of the maker's tension
    for t, t0 in zip(db.tensions_n(), db.nominal_tensions_n(), strict=True):
        assert abs(t / t0 - 1) < 0.03


def test_body_matches_gba08_below_500_hz() -> None:
    # GBA08 Fig. 7's band peaks (10 log10 re 1 s/kg), 63-500 Hz: within 3 dB rms
    real = {63: -21.6, 80: -19.9, 100: -17.9, 125: -21.8, 160: -22.5, 200: -20.5, 250: -19.8,
            315: -21.8, 400: -20.9, 500: -20.9}  # fmt: skip
    f = np.geomspace(50, 600, 3000)
    y = np.abs(bd.admittance(db.body(), f))
    d = []
    for c, ref in real.items():
        m = (f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))
        d.append(10 * np.log10(y[m].max()) - ref)
    assert float(np.sqrt(np.mean(np.square(d)))) < 3.0


def test_simandl_hand() -> None:
    # 1-2-4: a whole tone per position
    assert [db.finger_of(o, 1) for o in (2, 3, 4)] == [1, 2, 4]
    assert db.finger_of(5, 1) is None
    with db.playing():
        # in first position A1 is the open A, not the E's fourth
        p = player.choose(33, 1)
        assert (p.string, p.finger) == (1, 0)
        # first position on the E: F#1 the 1st finger, G1 the 2nd, G#1 the 4th
        got = [player.choose(m, 1) for m in (30, 31, 32)]
        assert [(p.string, p.finger, p.offset) for p in got] == [(0, 1, 2), (0, 2, 3), (0, 4, 4)]


def test_playing_restores_the_cellist_and_violinist() -> None:
    before = {k: getattr(player, k) for k in db.PROFILE}
    vn_before = {k: getattr(vn, k) for k in db.VIOLIN_PROFILE}
    with db.playing():
        assert player.OPEN_MIDI == db.OPEN_MIDI
    assert {k: getattr(player, k) for k in db.PROFILE} == before
    assert {k: getattr(vn, k) for k in db.VIOLIN_PROFILE} == vn_before
    # the cello's own profile still works after the bass's
    with ce.playing():
        assert player.OPEN_MIDI == ce.OPEN_MIDI


@pytest.mark.parametrize("s", range(4))
def test_open_string_bowed_mf_in_helmholtz_and_in_tune(s: int) -> None:
    fs = en.FS_SIM
    m = db.OPEN_MIDI[s]
    ev = [Event(0.05, m, True, 0.5), Event(1.8, m, False)]
    ctl, _ = db.perform_plan(ev, 2.0, seed=1, natural=False, vibrato=False, only_string=s)
    out = db.simulate(ctl)
    seg = slice(int(0.7 * fs), int(1.7 * fs))
    vb = float(np.median(np.abs(ctl.bow_v_m_s[seg])))
    dv = out["slip"][seg, s] * np.sign(ctl.bow_v_m_s[seg])
    assert db.classify_motion(dv, db.OPEN_HZ[s], vb) == "helmholtz"
    st = db.slip_starts(dv, vb)
    cents = 1200 * np.log2(fs / float(np.median(np.diff(st))) / db.OPEN_HZ[s])
    # the C extension's gate stops the open E as a padded finger: +6.6 c (BASS_PLAN.md "The C
    # extension": ours +6..+7 c on three seeds, the Philharmonia bassist's E1 +15 c)
    assert abs(cents) < (10 if db.EXTENSION and s == 0 else 5)


def test_picks_are_the_bass_defaults() -> None:
    # the user's bowed-tone picks (docs/strings/BASS_PLAN.md "Step 0"): the tick, the hair's waves
    # at Q 2, the bow's inertia; the player's rules off for the violinist and the cellist
    bm = db.bow_model()
    assert bm.rosin_slip_v_m_s == 1.0 and bm.rosin_slip_exp == 2.0
    assert bm.hair_waves is not None
    assert db.HAND.mass_kg == 0.6 and db.HAND.k_n_m == 300.0
    assert player.DAMP_OPEN == 0.0 and db.PROFILE["DAMP_OPEN"] == 0.4
    assert db.PROFILE["ATTACK_STRING"] is None


def test_the_hand_damps_an_open_string_left_behind() -> None:
    # the open D, then the G string's A2: the D is touched while the A2 sounds (one more finger
    # column, pressed on the D only)
    ev = [Event(0.1, 38, True, 0.5), Event(0.705, 38, False), Event(0.7, 45, True, 0.5),
          Event(1.6, 45, False)]  # fmt: skip
    ev.sort(key=lambda e: (e.t_s, e.on))
    ctl, plan = db.perform_plan(ev, 2.0, seed=1)
    assert [int(n[2].string) for n in plan.notes] == [2, 3]
    # the C extension's gate, keys and damper (5 columns) come after the hand's
    ext = 5 if db.EXTENSION else 0
    pressed = ctl.finger_press[:, -1 - ext] > 0
    assert ctl.finger_press.shape[1] == 5 + ext and pressed.any()
    assert set(ctl.finger_string[pressed, -1 - ext].tolist()) == {2}


def test_the_bow_releases_a_detache_note_and_rings() -> None:
    # the player's release (BASS_PLAN.md "The release"; off for every instrument, the ring test's):
    # two separate détaché strokes on the open D (0.4 s each), the bow leaving the string after
    # DETACHE_SHARE of the first and landing for the second
    assert player.RELEASE_S is None and "RELEASE_S" not in db.PROFILE
    saved = dict(db.PROFILE)
    db.PROFILE.update({"RELEASE_S": 0.02, "RELEASE_SPEED": 0.1, "DETACHE_SHARE": 0.6})
    try:
        ev = [Event(0.1, 38, True, 0.5), Event(0.51, 38, False), Event(0.5, 38, True, 0.5),
              Event(0.91, 38, False)]  # fmt: skip
        ev.sort(key=lambda e: (e.t_s, e.on))
        ctl = db.perform(ev, 1.2, seed=1, strokes=[(0.1, 0.5), (0.5, 0.9)])
    finally:
        db.PROFILE.clear()
        db.PROFILE.update(saved)
    f = ctl.bow_force_n[:, 2]
    i = lambda t: int(t * en.FS_SIM)  # noqa: E731
    off = 0.1 + 0.6 * 0.41 + player.STOP_S + 0.03
    assert f[i(0.3)] > 0.1  # bowed
    assert f[i(off) : i(0.49)].max() == 0.0  # off the string before the next note
    assert f[i(0.6)] > 0.1  # the next stroke lands


def test_a_start_from_rest_is_the_strings_own() -> None:
    # the open E from rest: the bass starts at START_STRING's half force and eases to the note's
    # (BASS_PLAN.md "Clean starts per string"); the violin's and cello's player keeps BITE
    assert player.START_STRING is None
    b_e = db.PROFILE["START_STRING"][0][0]
    ev = [Event(0.1, 28, True, 0.5), Event(0.9, 28, False)]
    ctl = db.perform(ev, 1.2, seed=1)
    f = ctl.bow_force_n[:, 0]
    i = lambda t: int(t * en.FS_SIM)  # noqa: E731
    held = f[i(0.6)]
    assert f[i(0.1 + 0.012)] == pytest.approx(b_e * held, rel=0.15)


def test_the_c_extension_gates_the_e_string() -> None:
    # on by default: C1-D#1 are the E string's (no finger), the gate holds E1's place and
    # lifts for the extension's notes, the key stops D1 behind the old nut, the E grid is C1's
    assert db.EXTENSION is True
    assert db.grids()[0].n > db.grids()[1].n
    ev = [Event(0.1, 28, True, 0.5), Event(0.6, 28, False), Event(0.7, 26, True, 0.5),
          Event(1.2, 26, False), Event(1.3, 24, True, 0.5), Event(1.8, 24, False)]  # fmt: skip
    ev.sort(key=lambda e: (e.t_s, e.on))
    ctl, plan = db.perform_plan(ev, 2.0, seed=1)
    assert [(int(q.string), q.finger, q.offset) for _t, _m, q, *_r in plan.notes] == [
        (0, 0, 0),
        (0, 0, -2),
        (0, 0, -4),
    ]
    i = lambda t: int(t * en.FS_SIM)  # noqa: E731
    gate, key_d1 = ctl.finger_press[:, -5], ctl.finger_press[:, -3]
    assert gate[i(0.3)] == 1.0 and gate[i(0.9)] == 0.0 and gate[i(1.5)] == 0.0
    assert key_d1[i(0.9)] == 1.0 and key_d1[i(1.5)] == 0.0
    assert ctl.finger_x_m[i(0.9), -3] > db.LENGTH_M
