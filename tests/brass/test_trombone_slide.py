"""The trombone's slide: the stretched network, and the Rust loop against its Python reference
(tutti/brass/trombone_slide.py; docs/brass/TROMBONE_PLAN.md "The slide")."""

from __future__ import annotations

import numpy as np
import pytest

from tutti.brass import brass
from tutti.brass import trombone as tb
from tutti.brass import trombone_lab as lab
from tutti.brass import trombone_slide as ts
from tutti.brass.brass import FS_SIM


@pytest.fixture(scope="module")
def bare():
    return ts.bare(tb.Geometry())


def test_the_tables_are_the_bore_at_each_extension(bare):
    sn = bare.sn
    for k in (0, 17, len(sn.ext) - 1):
        e = float(sn.ext[k])
        net = sn.at(e)
        assert np.allclose(net.mass[sn.cells], sn.mass[k], rtol=1e-12)
        assert np.allclose(net.volume[sn.nodes], sn.volume[k], rtol=1e-12)
    # the slide's air and the whole bore's volume grow by the outer tubes' air
    v0 = sn.at(0.0).volume.sum()
    v1 = sn.at(0.3).volume.sum()
    assert v1 - v0 == pytest.approx(2 * 0.3 * np.pi * tb.OUTER_R_M**2, rel=2e-3)


def test_the_slide_cells_never_shorter_than_the_grid(bare):
    dx = brass.C / FS_SIM / brass.COURANT
    assert bare.sn.lens.min() >= dx - 1e-12


def _line(seconds: float, midi: int, ratio: float):
    return lab.controls(midi, ratio, lab.breath_mf_pa(midi), seconds)


@pytest.mark.parametrize("moving", [False, True])
def test_rust_loop_agrees_with_its_python_reference(bare, moving):
    pytest.importorskip("tutti_engines")
    seconds = 0.04
    ctl = _line(seconds, tb.midi_of("F3"), 1.15)
    n = ctl.mouth_pa.size
    if moving:  # a fast glissando out and back, 0 to 0.25 m (6 m/s: three times a player's)
        t = np.arange(n) / FS_SIM
        ext = 0.125 * (1 - np.cos(2 * np.pi * t / seconds))
    else:
        ext = np.full(n, 0.137)
    lip = lab.LIPS["horn"]
    a = ts.simulate(bare, ctl, lip, ext, engine="python")
    b = ts.simulate(bare, ctl, lip, ext, engine="rust")
    for key in ("mouthpiece", "bell", "flow"):
        scale = float(np.max(np.abs(a[key]))) or 1.0
        assert np.max(np.abs(a[key] - b[key])) / scale < 1e-9, key


def test_the_embouchure_track_agrees_and_is_bit_for_bit_without_it(bare):
    """The lips' width and mass law per sample (the pedals' embouchure inside a line): Rust
    against the Python reference with the slide moving; a track of the lip's own two values is
    the take without one, bit for bit."""
    pytest.importorskip("tutti_engines")
    seconds = 0.04
    ctl = _line(seconds, tb.midi_of("A#2"), 1.15)
    n = ctl.mouth_pa.size
    t = np.arange(n) / FS_SIM
    ext = 0.06 * (1 - np.cos(2 * np.pi * t / seconds))
    lip = lab.LIPS["trombone"]
    ramp = np.clip(t / seconds, 0.0, 1.0)
    width = lip.width_m + (25e-3 - lip.width_m) * ramp
    mass = lip.mu_hz * (1.0 - 0.75 * ramp)
    a = ts.simulate(bare, ctl, lip, ext, engine="python", embouchure=(width, mass))
    b = ts.simulate(bare, ctl, lip, ext, engine="rust", embouchure=(width, mass))
    for key in ("mouthpiece", "bell", "flow"):
        scale = float(np.max(np.abs(a[key]))) or 1.0
        assert np.max(np.abs(a[key] - b[key])) / scale < 1e-9, key
    for engine in ("rust", "python"):
        own = ts.simulate(bare, ctl, lip, ext, engine=engine)
        same = ts.simulate(bare, ctl, lip, ext, engine=engine,
                           embouchure=(lip.width_m, lip.mu_hz))  # fmt: skip
        assert np.array_equal(own["mouthpiece"], same["mouthpiece"]), engine


def test_the_steepening_lengths_follow_the_slide(bare):
    """TB3: a layout made at one extension, its slide entries' 1 / length moved to another
    (``steep_slide``), is the layout made at that other extension."""
    from tutti.brass import lips

    sn = bare.sn
    ctl = _line(0.01, tb.midi_of("F3"), 1.15)
    horn = brass.Horn(sn.geo.horn(0.0).main, ())
    lay0 = lips.setup(horn, ctl, sn.at(0.05))["nl_layout"]
    n, fixed = ts.steep_slide(sn, lay0, 0.05)
    assert n.max() == 2.0 and fixed[n == 2.0].max() == 0.0  # inside the slide: two slide cells
    for e in (0.05, 0.21, 0.5):
        lay = lips.setup(horn, ctl, sn.at(e))["nl_layout"]
        assert np.array_equal(lay.node, lay0.node)
        ls = float(ts.interp(sn, sn.lens, e))
        sel = n > 0
        got = 2.0 / (n[sel] * ls + fixed[sel])
        assert np.allclose(got, lay.inv_len[sel], rtol=1e-6), e
        assert np.array_equal(lay.inv_len[~sel], lay0.inv_len[~sel])


def test_rust_agrees_with_python_steepened_on_a_moving_slide(bare):
    """The steepening with the slide's lengths following it: Rust against the Python
    reference, loud, the slide moving out and back."""
    pytest.importorskip("tutti_engines")
    seconds = 0.04
    ctl = lab.controls(tb.midi_of("F3"), 1.15, 5.0 * lab.breath_mf_pa(tb.midi_of("F3")), seconds)
    n = ctl.mouth_pa.size
    t = np.arange(n) / FS_SIM
    ext = 0.02 + 0.125 * (1 - np.cos(2 * np.pi * t / seconds))
    lip = lab.LIPS["trombone"]
    a = ts.simulate(bare, ctl, lip, ext, nl=1.0, engine="python")
    b = ts.simulate(bare, ctl, lip, ext, nl=1.0, engine="rust")
    for key in ("mouthpiece", "bell", "flow"):
        scale = float(np.max(np.abs(a[key]))) or 1.0
        assert np.max(np.abs(a[key] - b[key])) / scale < 1e-9, key


def test_a_held_extension_is_its_own_bore(bare):
    """At a fixed extension the stretched loop plays the network at that extension: the slide's
    tables interpolated between two grid points are the bore's own integrals to 5e-5 (1 / V is
    not linear in the extension), but for the few nodes the four steps of the bore (inner tube,
    outer tube, crook) are crossing, whose volumes are piecewise in the extension (to 3 % of one
    node's volume, of about 690)."""
    sn = bare.sn
    t = ts.tables(sn)
    for e in (0.105, 0.2345, 0.333):
        got = ts.interp(sn, t["kp"], e)
        want = brass.FS_SIM**-1 * brass.RHO * brass.C**2 / sn.at(e).volume[sn.nodes]
        err = np.abs(got / want - 1)
        assert np.quantile(err, 0.9) < 5e-5
        assert np.sum(err > 1e-3) <= 8
        assert err.max() < 0.03


def test_the_pitch_follows_the_slide(bare):
    """Bb2 in first position, then the slide at its 2nd partial's fourth position: the note
    falls about three semitones (the lips retuned with it)."""
    pytest.importorskip("tutti_engines")
    lip = lab.LIPS["horn"]
    m1, m4 = tb.midi_of("A#2"), tb.midi_of("G2")
    out1 = ts.simulate(bare, lab.controls(m1, 1.15, lab.breath_mf_pa(m1), 0.6), lip, 0.0)
    out4 = ts.simulate(bare, lab.controls(m4, 1.15, lab.breath_mf_pa(m4), 0.6), lip, 0.27)
    f1 = lips_f(out1, m1)
    f4 = lips_f(out4, m4)
    drop = 1200 * np.log2(f1 / f4)
    assert 250 < drop < 350


def lips_f(out, midi):
    from tutti.brass import lip_soft as ls

    return ls.line_hz(out["mouthpiece"][int(0.3 * FS_SIM) :], FS_SIM)
