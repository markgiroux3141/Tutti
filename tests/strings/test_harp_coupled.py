"""HP3 of docs/strings/HARP_PLAN.md: the strings joined to the body (the coupled modes).

Targeted tests (CLAUDE.md): the whole harp's coupled modes build in ~1 s; the renders here are
one string for a few seconds. The checks that do not hold are xfail with their numbers
(reports/strings/harp/hp3/README.md).
"""

from __future__ import annotations

import dataclasses
import math
import sys

import numpy as np
import pytest
from scipy.signal import find_peaks

from tutti.core.common import REPO
from tutti.strings.harp import body as hb
from tutti.strings.harp import coupled as hc
from tutti.strings.harp import strings as hs

sys.path.insert(0, str(REPO / "scripts" / "strings"))
import harp_lecarrou_2009 as lc  # noqa: E402

LOW = hb.Options(stat_to_hz=0.0)


@pytest.fixture(scope="module")
def table() -> dict:
    return lc.table()


def test_cents_for_partial():
    for lab, n, f in (("31", 1, 123.49), ("38", 2, 123.08), ("42", 3, 123.34)):
        s = hc.Tuning(((lab, hc.cents_for_partial(lab, n, f)),)).string(lab)
        assert abs(float(s.mode_hz(n)) - f) < 1e-6


def test_engine_matches_the_exact_lagrangian():
    """Strings 31, 38, 42 (Le Carrou's) on the body: the weak-coupling engine against the same
    system joined exactly (Craig-Bampton strings, the constraint eliminated, full eig). Every
    string-like root near 123 Hz within 0.002 Hz and its decay within 5 %."""
    tun = lc.tuning()
    only = frozenset({"31", "38", "42"})
    c = hc.coupled(tun, frozenset(), only, LOW)
    ref = hc.lagrange_reference(["31", "38", "42"], tun, hb.modes(None, hb.Setup(), 0, LOW))
    near = ref[(np.abs(ref.imag / (2 * math.pi) - 123.3) < 1.0) & (-ref.real < 5.0)]
    assert near.size == 3  # 31, 38's second partial, 42's third (the body's mode 3 is excluded)
    eng = c.lam[c.items.pol == hc.IN_PLANE]
    for r in near:
        e = eng[np.argmin(np.abs(eng - r))]
        assert abs(e.imag - r.imag) / (2 * math.pi) < 0.002
        assert abs(e.real / r.real - 1) < 0.05


def test_a_lone_mode_loses_what_hp2_said():
    """Where no other string is near, a mode's body loss is HP2's one-way ``body_sigma``."""
    c = hc.coupled()
    s = c.tuning.string("20")
    m = s.modes()
    a = c.items.of(s.index, hc.IN_PLANE)[0]
    lost = -c.s_items[a].real - c.items.sigma[a]
    assert abs(lost / hb.body_sigma(s, m, c.body)[0] - 1) < 1e-9


def test_the_left_shapes_invert_the_right():
    """A string put into the coupled modes and read back is itself: L R has a unit diagonal (the
    first-order tails' second-order overlap normalised out), and ``perform``'s
    two refinements bring R L z back to z (string 32's fundamental came back as 1.0019 of
    itself, a step at
    every hand-back; reports/strings/harp/tone2/README.md)."""
    c = hc.coupled()
    d = np.asarray(c.left.multiply(c.right.T.tocsr()).sum(axis=1)).ravel()
    assert np.max(np.abs(d - 1.0)) < 1e-9
    for lab in ("17", "32", "42"):
        m = hc._string_modes(hc.HARP_TUNING, lab)
        q = np.zeros((2, m.n.size))
        q[0, :3] = 1e-3
        z = hc.put_string(c, lab, q, np.zeros_like(q))
        amp = c.left @ z
        for _ in range(2):
            amp = amp + c.left @ (z - c.right @ amp)
        assert np.max(np.abs(c.right @ amp - z)) < 2e-5 * np.max(np.abs(z)), lab  # L z: 2e-3


def test_every_mode_decays():
    c = hc.coupled()
    assert np.all(c.lam.real < 0)
    assert (
        c.info["max_self_coupling_per_s"] < 0.5 * c.info["smallest_body_bandwidth_per_s_below_2k5"]
    )


def test_tuning_scatter_breaks_the_octave_sympathy():
    """At exact equal temperament string 30's fundamental and 37's second partial (0.017 Hz
    apart) share their modes: 0.81 of the mode's energy on 30 (0.75 before the depth pass's air
    loss: 30's faster decay now detunes it a little in the complex plane). The harp's tuning
    scatter (seed 0, reproducible) leaves each its own (0.98)."""
    assert hc.Tuning.scattered(0) == hc.HARP_TUNING
    cents = np.array([c for _, c in hc.HARP_TUNING.cents])
    assert cents.size == 47 and 1.5 < cents.std() < 4.5

    def share(c: hc.Coupled) -> float:
        a = c.items.of(hs.string("30").index, hc.IN_PLANE)[0]
        k = int(np.argmax(np.abs(c.right.tocsr()[a].toarray().ravel())))
        col = np.abs(c.right[:, k].toarray().ravel()) ** 2
        return float(col[a] / col.sum())

    assert share(hc.coupled(hc.Tuning())) < 0.85
    assert share(hc.coupled()) > 0.95


def test_le_carrou_which_components_remain(table):
    """Le Carrou 2009 Table II, configurations 3-8: stopping strings removes exactly the
    components he saw go (31-38 near 123.08 Hz, 31-42 near 123.34 Hz)."""

    def kinds(rows):
        out = set()
        for r in rows:
            if abs(r["f_hz"] - 123.07) < 0.05:
                out.add("31-38")
            elif abs(r["f_hz"] - 123.34) < 0.05:
                out.add("31-42")
            else:
                out.add(f"{r['f_hz']:.2f}")
        return out

    want = {
        "3": {"31-38", "31-42"},
        "4": set(),
        "5": {"31-38", "31-42"},
        "6": {"31-38", "31-42"},
        "7": {"31-42"},
        "8": {"31-38"},
    }
    for k, w in want.items():
        assert kinds(table[k]["model"]) == w, k
    assert {"31-38", "31-42"} <= kinds(table["1"]["model"])


WOUND_AIR = (
    "the wound strings' air loss with W&LA's (d + 0.2) (the depth pass's decision): 38's "
    "second partial decays at 0.35 /s (measured 0.21-0.22), 42's third at 0.20 (measured "
    "0.10-0.11). W&LA fitted (d + 0.2) on monofilaments and put metal-wound strings 'outside the "
    "scope'; without it on the wound strings (option b): 0.26 / 0.11. The user's call: "
    "reports/strings/harp/depth/README.md."
)


@pytest.mark.xfail(strict=True, reason=WOUND_AIR)
def test_le_carrou_sympathetic_decays_within_2x(table):
    for k in ("1", "3", "5", "6", "7", "8"):
        for r in table[k]["model"]:
            for f_m, d_m in table[k]["measured"]:
                if abs(r["f_hz"] - f_m) < 0.05:
                    assert 0.5 < r["decay_per_s"] / d_m < 2.0, (k, r, f_m, d_m)


@pytest.mark.xfail(
    strict=True,
    reason="31-38 at -12.1 dB comes before 31-42 at -14.8 dB (measured the other way; HP3 had "
    "them at -26 / -25 dB): 42's mode loses too much, " + WOUND_AIR,
)
def test_le_carrou_strongest_order(table):
    """Configuration (1): string 31 strongest, then 31-42, then 31-38, as measured."""
    f = [r["f_hz"] for r in table["1"]["model"]]
    assert abs(f[0] - 123.43) < 0.05 and abs(f[1] - 123.34) < 0.05 and abs(f[2] - 123.06) < 0.05


def test_le_carrou_string_31_decay(table):
    """String 31's in-plane decay, all strings free: 0.68 /s measured. HP3 had 0.21 (an xfail);
    with W&LA's air loss as printed and their (d + 0.2) correction, and the gut at 1320 kg/m3
    (the depth pass), 0.75."""
    r = table["1"]["model"][0]
    assert 0.5 < r["decay_per_s"] / 0.68 < 2.0


def test_linear_and_the_axial_force_quadratic():
    """The transverse forces are linear in the pluck (force and finger speed together), the axial
    force quadratic (+12 dB for +6 dB)."""
    only = frozenset({"30"})
    i = hs.string("30").index
    out = []
    for f, v in ((2.5, 1.0), (5.0, 2.0)):
        perf = hc.perform([hc.PluckAt(0.0, "30", hs.Pluck(force_n=f, speed_m_s=v))], 0.5, only=only)
        out.append((perf.forces[2 * i], perf.axial[i]))
    np.testing.assert_allclose(
        out[1][0], 2 * out[0][0], rtol=1e-9, atol=1e-9 * np.max(np.abs(out[1][0]))
    )
    np.testing.assert_allclose(
        out[1][1], 4 * out[0][1], rtol=1e-9, atol=1e-9 * np.max(np.abs(out[1][1]))
    )


def test_phantoms_are_pair_sums():
    """Woodhouse 2023 / Conklin: the phantoms are the sums of pairs of transverse partials, a few
    Hz below the transverse partial n = a + b (inharmonicity parts them). On string 30's partials
    5, 7, 9 the strongest axial peak sits within 0.3 Hz of one pair's sum. Which pair depends on
    the pluck's slopes (at 0.35: 1+8 and 2+7 outweigh 4+5) and is resolved only when the gut is
    stiff enough: at 6 GPa the strongest are 1+4 (2+3 is 0.3 Hz away), 3+4 and 2+7; at the old
    2.5-3.5 GPa the pairs merged within ~1 Hz around the adjacent pair's sum."""
    s = hc.HARP_TUNING.string("30")
    perf = hc.perform([hc.PluckAt(0.0, "30")], 8.0, only=frozenset({"30"}))
    ax = perf.axial[s.index]
    fa = np.abs(np.fft.rfft(ax * np.hanning(ax.size)))
    fr = np.fft.rfftfreq(ax.size, 1 / perf.fs)
    for n in (5, 7, 9):
        sums = np.array([float(s.mode_hz(a) + s.mode_hz(n - a)) for a in range(1, (n + 1) // 2)])
        band = (fr > float(s.mode_hz(n)) - 8) & (fr < float(s.mode_hz(n)) + 1)
        pk, _ = find_peaks(fa[band])
        top = fr[band][pk[np.argmax(fa[band][pk])]]
        assert np.min(np.abs(top - sums)) < 0.3, (n, top, sums)
        assert float(s.mode_hz(n)) - sums.max() > 0.5, (n, sums)


def test_a_stopped_string_falls_silent():
    s = hs.string("30")
    perf = hc.perform(
        [hc.PluckAt(0.0, "30"), hc.DampAt(0.5, frozenset({"30"}))],
        1.0,
        only=frozenset({"30"}),
        axial=False,
    )
    f = perf.forces[2 * s.index]
    fs = int(perf.fs)
    before = np.sqrt(np.mean(f[int(0.4 * fs) : int(0.5 * fs)] ** 2))
    after = np.sqrt(np.mean(f[int(0.9 * fs) : fs] ** 2))
    assert 20 * math.log10(after / before) < -40.0


def test_the_sideways_polarization_turns_the_board():
    """The sideways ports see only the board's turn across the rib: the pitch mode (whole-body 5,
    the board turning about its centre line) and the antisymmetric Ritz modes; the in-plane ports
    do not see the pitch mode."""
    b = hb.modes()
    p = hc.ports(b)
    pitch = np.nonzero((b.kind == "whole") & np.isclose(b.f_hz, 161.9))[0][0]
    assert np.max(np.abs(p[0::2, pitch])) < 1e-12
    assert np.max(np.abs(p[1::2, pitch])) > 0


def test_pedal_discs_shorten_at_the_same_tension():
    """A disc stops the string at 2^(-n/12) of its length (natural 0.944, sharp 0.891) at the
    tension of its flat tuning (the pedals don't retune: HARP_PLAN "Pedals")."""
    flat = hc.Tuning()
    nat = flat.with_pedals({k: hc.NATURAL for k in hc.PEDAL_LETTERS})
    sharp = flat.with_pedals({"C": hc.SHARP})
    for lab in ("10", "24", "40"):
        s0, s1 = flat.string(lab), nat.string(lab)
        assert math.isclose(s1.length_m / s0.length_m, 2 ** (-1 / 12), rel_tol=1e-12)
        assert math.isclose(s1.frequency_hz / s0.frequency_hz, 2 ** (1 / 12), rel_tol=1e-12)
        assert math.isclose(s1.tension_n, s0.tension_n, rel_tol=5e-3)  # the stiffness term moves
        assert nat.midi(lab) == flat.midi(lab) + 1
    c = next(lab for lab in hc.labels() if hc.letter(lab) == "C")
    assert math.isclose(sharp.string(c).length_m / flat.string(c).length_m, 2 ** (-2 / 12))
    assert sharp.midi(c) == flat.midi(c) + 2
    assert nat.midi("24") == 60  # C4 with every pedal natural
    with pytest.raises(ValueError):
        flat.with_pedals({"H": hc.NATURAL})


def test_two_releases_inside_one_sample():
    """Two notes released less than a sample apart while another rings (the K. 299 render's
    crash: two notes on one beat, placed, released microseconds apart): the empty piece between
    them renders nothing, with the axial force on (it indexed the piece's first sample)."""
    from tutti.strings.harp import finger as hf

    g = hf.DYNAMICS["mf"]
    w = {
        lab: hf.play(hc._string_modes(hc.HARP_TUNING, lab), g, fs_out=48_000.0).seconds
        for lab in ("11", "12")
    }
    events = [
        hc.FingerAt(0.0, "10", g),
        hc.FingerAt(0.40001 - w["11"], "11", g),  # both release inside sample 19201
        hc.FingerAt(0.400015 - w["12"], "12", g),
    ]
    perf = hc.perform(events, 0.6, only=frozenset({"10", "11", "12"}), loud=None)
    assert np.all(np.isfinite(perf.forces))


def test_a_string_played_again_inside_its_loud_window():
    """The loud window ends before the string's next gesture starts (the finger takes the string),
    and a gesture that starts before the last one's release is refused."""
    from tutti.strings.harp import finger as hf

    g = hf.DYNAMICS["mf"]
    gp = dataclasses.replace(g, place_s=0.04)
    only = frozenset({"10"})
    perf = hc.perform(
        [hc.FingerAt(0.0, "10", g), hc.FingerAt(0.25, "10", gp)], 0.7, only=only, axial=False
    )
    (t_rel, _, r0), (t_rel2, _, _) = perf.rings
    assert t_rel + r0.seconds < 0.25
    assert t_rel2 > 0.25 + 0.04
    with pytest.raises(ValueError):
        hc.perform(
            [hc.FingerAt(0.0, "10", g), hc.FingerAt(0.1, "10", g)], 0.5, only=only, axial=False
        )
