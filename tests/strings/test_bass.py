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
    assert abs(cents) < 5
