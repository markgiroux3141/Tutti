"""The bassoon's passive path checks (docs/woodwind/BASSOON_PASSIVE_PATH_HANDOFF.md;
scripts/woodwind/bassoon_reed_to_room.py --notes / apply, bassoon_passive_path.py): the notes'
mapping keeps the paper's files, the band measure, the openings' sum against simulate's radiated,
and the sound power's sum over directions."""

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "woodwind"))

import bassoon_passive_path as pp  # noqa: E402
import bassoon_reed_to_room as r2r  # noqa: E402

from tutti.woodwind import bassoon as bn  # noqa: E402
from tutti.woodwind.air import C  # noqa: E402


def test_note_map_keeps_the_papers_notes() -> None:
    assert r2r.note_map(None) == r2r.NOTES
    assert r2r.note_map(["Bb1", "F3"]) == r2r.NOTES
    assert r2r.note_map(["A#1", "D3", "G3"]) == {"Bb1": "A#1", "D3": "D3", "G3": "G3"}


def test_played_fingering_is_the_old_one_on_the_papers_notes() -> None:
    # run_one now opens the holes as played (half-holes); on Bb1 and F3 that is every hole full,
    # so the 2026-12-07 transfers are unchanged
    for ours in r2r.NOTES.values():
        assert set(bn.hole_fractions(ours).values()) <= {1.0}
        assert set(bn.hole_fractions(ours)) == bn.open_holes(ours)


def test_bands_re() -> None:
    fk = np.array([100.0, 200.0, 700.0, 1200.0, 1500.0, 3000.0, 4500.0])
    pk = np.array([1.0, 1.0, 0.2, 0.02, 0.01, 0.002, 0.0002])
    b = r2r.bands_re(fk, pk)
    want = [0.1, 0.01, 0.005, 0.001, 0.0001]
    assert np.allclose(b, 10 * np.log10(want), atol=1e-6)


def test_sphere_power_limits() -> None:
    f = np.array([100.0, 1000.0, 3000.0])
    s1 = np.array([1.0 + 0.5j, 0.3 - 1j, 2.0 + 0j])
    s2 = np.array([0.5 + 0j, -1.0 + 0.2j, 0.1 + 1j])
    one = pp.sphere_power(s1[None, :], np.array([0.0]), f)
    assert np.allclose(one, np.abs(s1) ** 2)
    same = pp.sphere_power(np.array([s1, s2]), np.array([0.3, 0.3]), f)
    assert np.allclose(same, np.abs(s1 + s2) ** 2)
    d = 0.7
    two = pp.sphere_power(np.array([s1, s2]), np.array([0.0, d]), f)
    k = 2 * math.pi * f / C
    want = np.abs(s1) ** 2 + np.abs(s2) ** 2 + 2 * np.real(s1 * s2.conj()) * np.sin(k * d) / (k * d)
    assert np.allclose(two, want)


def test_openings_sum_to_simulates_radiated() -> None:
    # the openings radiated one by one in the frequency domain add up to simulate's own radiated
    # (its time-domain gradient and delays), within 1 dB to 5 kHz: C2, two holes and the bell
    d = pp.drive("C2")
    m = d["f"] >= 50
    tot = d["per"].sum(axis=0)[m]
    err = 20 * np.log10(np.abs(tot) / np.abs(d["hsr"][m]))
    # band powers (as the analyses use them), not single bins near the transfer's nulls
    for lo, hi in pp.BANDS:
        b = (d["f"][m] >= lo) & (d["f"][m] < hi)
        pt = np.sum(np.abs(tot[b]) ** 2)
        ps = np.sum(np.abs(d["hsr"][m][b]) ** 2)
        assert abs(10 * np.log10(pt / ps)) < 1.0, (lo, hi)
    assert np.median(np.abs(err)) < 0.5


def test_hole_loss_switch_reaches_the_deep_reeds_simulate(monkeypatch) -> None:
    # bassoon_fizz_split's 'hole_loss' (OPEN A9): the deep reed plays through bassoon_shell_play's
    # copy of simulate, whose namespace was copied from bassoon_reed at import; the switch sets it
    # there (bassoon_reed.HOLE_LOSS alone wouldn't reach it)
    from tutti.woodwind import bassoon_reed as br

    monkeypatch.setattr(br, "simulate", br.simulate)  # importing the shell play replaces it
    import bassoon_shell_play  # noqa: F401

    g = br.simulate.__globals__
    assert g is not vars(br) and g["HOLE_LOSS"] == br.HOLE_LOSS == 1.0
    monkeypatch.setitem(g, "HOLE_LOSS", 2.0)
    assert br.simulate.__globals__["HOLE_LOSS"] == 2.0 and br.HOLE_LOSS == 1.0


def test_closed_variants_tags_and_drive() -> None:
    # the closed-loop files' tags are the fizz split's ("_".join(k + str(v)) of its struct)
    for tag, chim, wall in pp.VARIANTS.values():
        struct = {"chimneys": chim} | ({"wall": wall} if wall != "engine" else {})
        if not chim and wall != "engine":
            struct.pop("chimneys")
        assert "_".join(f"{k}{v}" for k, v in struct.items()) == tag
    assert pp.fall([0.0, -3.0, -15.0, -20.0, -30.0]) == 12.0
    # the variants' drive: today's by default, and the chimneys' still the openings' sum
    base = pp.drive("C2")
    same = pp.drive("C2", None, False, "engine")
    assert np.array_equal(base["hsr"], same["hsr"])
    d = pp.drive("C2", None, True, "grothe")
    m = d["f"] >= 1000
    assert not np.allclose(d["hsr"][m], base["hsr"][m])
    tot = d["per"].sum(axis=0)[m]
    assert abs(10 * np.log10(np.sum(np.abs(tot) ** 2) / np.sum(np.abs(d["hsr"][m]) ** 2))) < 1.0
