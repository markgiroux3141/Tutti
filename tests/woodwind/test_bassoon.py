"""The bassoon's body and key map (docs/woodwind/BASSOON_PLAN.md B1)."""

import csv
from pathlib import Path

import numpy as np

from tutti.woodwind import bassoon as bn

ROOT = Path(__file__).resolve().parents[2]


def test_chart_matches_petersen_fig7():
    """The key map opens exactly the holes Petersen's Fig. 7 shows open in Bb1, Bb2 and F3."""
    want = {"A#1": set(), "A#2": set(), "F3": set()}
    with open(ROOT / "data/datasheets/petersen_2021_fig7_holes.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            for col, name in (("bb1", "A#1"), ("bb2", "A#2"), ("f3", "F3")):
                if row[col] == "open":
                    want[name].add(bn.hole_index(float(row["x_m"]) * 1e3))
    for name, holes in want.items():
        assert bn.open_holes(name) == holes, name


def test_each_semitone_opens_a_lower_first_hole():
    """Up the chart, the first open hole (from the reed) never moves down the bore (A#1: none)."""
    first = [min(bn.open_holes(n)) for n in bn.FIRST_REGISTER[1:]]
    assert all(b <= a for a, b in zip(first, first[1:], strict=False))


def test_upper_chart_is_wfgs():
    """CHART_UPPER is WFG's chart (data/datasheets/wfg_bassoon_chart.csv) in Petersen's key names,
    and the first register's rows there are CHART's."""
    import csv

    # WFG's keys before the digits, per hand (LH thumb's Bb is low Bb, RH thumb's its Bb key)
    thumbs = ({"C#": "Ct"}, {"F#": "Fs", "Bb": "Bbt"})
    pinky = {"C#": "Cs", "G#": "Gs"}  # and after them
    with open(ROOT / "data/datasheets/wfg_bassoon_chart.csv", encoding="utf-8") as f:
        wfg = {r["note"]: r["fingering"] for r in csv.DictReader(f)}
    assert set(wfg) == set(bn.FULL_RANGE)

    def ours(fing: str) -> str:
        sides = []
        for side, thumb in zip(fing.split("|"), thumbs, strict=True):
            toks = []
            for t in side.split():
                if t[0] in "123-¼½¾":
                    d = next((k for k, ch in enumerate(t) if ch not in "123-¼½¾"), len(t))
                    toks.append(t[:d] + pinky.get(t[d:], t[d:]))
                else:
                    toks.append(thumb.get(t, t))
            sides.append(" ".join(toks))
        return "|".join(sides)

    for n, fing in wfg.items():
        assert bn._pressed(ours(fing)) == bn._pressed(bn.fingering(n)), n


def test_half_holes_and_the_whisper_key():
    """The half-hole notes open LH 1 by their share; the whisper pip stays shut to G#3 (the lock in
    the first register, W held above it) and opens from A3, where the chart releases it."""
    l1, pip = bn.hole_index(552.0), bn.hole_index(300.5)
    for n, share in (("F#3", 0.75), ("G3", 0.5), ("G#3", 0.25), ("G4", 0.5), ("G#4", 0.25)):
        assert bn.hole_fractions(n)[l1] == share, n
    for n in bn.FULL_RANGE:
        up = bn.FULL_RANGE.index(n) >= bn.FULL_RANGE.index("A3")
        assert (pip in bn.open_holes(n)) == (up and n not in ("G4", "G#4")), n
    assert all(v == 1.0 for n in bn.FIRST_REGISTER for v in bn.hole_fractions(n).values())


def test_reed_channel_in_front():
    body = bn.Body()
    plain, reed = body.bore(reed=False), body.bore(reed=True)
    shift = reed.length_m - plain.length_m
    assert 0.04 < shift < 0.05
    assert np.allclose(np.asarray(reed.hole_x_m) - shift, plain.hole_x_m)
    # Grothe Fig. 4.4: the tip's lens 2/3 x 14.4 x 1.6 mm^2
    assert np.isclose(np.pi * reed.radius(np.array([0.0]))[0] ** 2, 2 / 3 * 14.4e-3 * 1.6e-3)
    assert np.isclose(reed.radius(np.array([shift + 0.1]))[0], plain.radius(np.array([0.1]))[0])


def test_design_fit_against_petersen():
    """The saved design fit stays within its measured rms of Petersen's peaks under 480 Hz."""
    from tutti.woodwind import bassoon_design as bd

    res, _ = bd.cents_residuals(bd.main_bassoon(), bd.measured())
    assert res.size == 95
    assert np.sqrt(np.mean(res**2)) < 47.0
