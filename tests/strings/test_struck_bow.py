"""The struck bow (col legno battuto, ``struck_bow``, ``engine.StruckBow``)."""

import numpy as np

from tutti.strings.violin import struck_bow as sb


def test_the_free_violin_bow_replicates_g12():
    """G12 Table I's finite-element bow, with and without its frog: the first seven in-plane modes
    within 2 %, the stick and head ~49 g with the frog."""
    out = sb.check_g12()
    for v in out.values():
        assert max(abs(e) for e in v["error_pct"]) < 2.0
    assert abs(out["with frog"]["mass_g"] - 49.0) < 1.0


def test_the_cello_bow_weighs_and_rings_as_a_bow():
    md = sb.fe(sb.cello_bow())
    assert abs(md.mass_kg - 0.080) < 1e-6
    assert 0.20 < md.balance_m < 0.26
    bending = md.f_hz[md.f_hz > 70.0]
    assert 40.0 < md.f_hz[md.f_hz > 5.0][0] < 70.0
    assert 100.0 < bending[0] < 200.0


def test_a_struck_note_stays_finite_and_the_bow_leaves():
    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    ev = [Event(0.05, 57, True, 0.5), Event(0.25, 57, False)]
    ctl = ce.perform(ev, 0.12, seed=7, battuto=[(0.0, 1.0)])
    keep = ce.BATTUTO_BOW
    ce.BATTUTO_BOW = True
    try:
        out = ce.simulate(ctl)
    finally:
        ce.BATTUTO_BOW = keep
    r, f = out["radiated"], out["strike_n"]
    assert np.isfinite(r).all() and np.abs(r).max() < 1.0
    on = np.flatnonzero(f > 0)
    assert on.size and (on[-1] - on[0]) / en.FS_SIM < 0.06  # it bounced off
