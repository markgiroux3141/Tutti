"""The tuned bassoon's switch (docs/woodwind/BASSOON_TUNING_HANDOFF.md T5): off is the replica,
an empty spec changes nothing, the spec's levers do what they say, and on loads the config."""

import pytest

from tutti.woodwind import bassoon as bn
from tutti.woodwind import bassoon_tuned as bt
from tutti.woodwind.bassoon_design import main_bassoon


def _same_body(a, b) -> bool:
    return (
        tuple(a.profile_x_m) == tuple(b.profile_x_m)
        and tuple(a.profile_r_m) == tuple(b.profile_r_m)
        and a.length_m == b.length_m
        and tuple(a.holes) == tuple(b.holes)
    )


def test_off_is_the_replica():
    assert _same_body(main_bassoon(), main_bassoon(tuned=False))


def test_empty_spec_changes_nothing():
    assert _same_body(bt.body_from_spec({}), main_bassoon())
    assert bt.body_from_spec({}).veq_m3 is None
    for n in bn.FULL_RANGE:
        assert bt.fractions(n, {}) == bn.hole_fractions(n), n


def test_bocal_moves_the_bore_and_holes():
    base = main_bassoon()
    b = bt.body_from_spec({"bocal_dl_m": -0.01})
    assert b.length_m == pytest.approx(base.length_m - 0.01)
    # past the bocal every hole shifts by dl; in it (the pip) they stretch with it
    for h0, h1 in zip(base.holes, b.holes, strict=True):
        if h0.x_m > bt.BOCAL_END_M:
            assert h1.x_m == pytest.approx(h0.x_m - 0.01)
        else:
            assert h1.x_m == pytest.approx(h0.x_m * (bt.BOCAL_END_M - 0.01) / bt.BOCAL_END_M)


def test_bell_moves_only_the_end():
    base = main_bassoon()
    b = bt.body_from_spec({"bell_dl_m": -0.03})
    assert b.length_m == pytest.approx(base.length_m - 0.03)
    assert b.profile_x_m[-1] == pytest.approx(b.length_m)
    assert b.profile_r_m == base.profile_r_m
    assert [h.x_m for h in b.holes] == [h.x_m for h in base.holes]
    # the bore up to the last hole stays where it was
    x_last = max(h.x_m for h in base.holes)
    for x0, x1 in zip(base.profile_x_m, b.profile_x_m, strict=True):
        if x0 <= x_last:
            assert x1 == x0


def test_covers_and_fingerings():
    fr = bt.fractions("G4", {"covers": {"G4": {"L1": 0.3}}})
    ref = bn.hole_fractions("G4")
    (half,) = [h for h, s in ref.items() if 0 < s < 1]
    assert fr[half] == pytest.approx(0.7)
    assert {h: s for h, s in fr.items() if h != half} == {h: s for h, s in ref.items() if h != half}
    # a fingering from another note gives that note's holes
    assert bt.fractions("C3", {"fingerings": {"C3": bn.fingering("B2")}}) == bn.hole_fractions("B2")


@pytest.mark.skipif(not bt.CONFIG.exists(), reason="the tuned bassoon is not saved")
def test_on_loads_the_config():
    doc = bt.load()
    assert doc["source"].startswith("design: optimized")
    body = main_bassoon(tuned=True)
    assert body.length_m == pytest.approx(
        main_bassoon().length_m + doc["spec"].get("bocal_dl_m", 0.0)
    )
    assert body.veq_m3 == doc["spec"].get("veq_m3")
