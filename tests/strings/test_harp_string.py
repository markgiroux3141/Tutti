"""HP1 of docs/strings/HARP_PLAN.md: the modal harp string against its references.

Targeted tests (CLAUDE.md): nothing here fits or renders for long.
"""

from __future__ import annotations

import csv
import math

import numpy as np
import pytest

from tutti.core.common import REPO
from tutti.strings.harp import strings as hs
from tutti.strings.violin import fd

FS_FD = 96_000


def _modal_free_decay(
    s: hs.HarpString,
    sigma0: float,
    sigma1: float,
    shape: np.ndarray,
    x: np.ndarray,
    x_obs: float,
    t: np.ndarray,
    n_max: int,
) -> np.ndarray:
    """The modal string on the FD scheme's own loss law (sigma_n = sigma0 + sigma1 k^2), released
    from rest in ``shape`` (sampled at ``x``); displacement at ``x_obs``."""
    n = np.arange(1, n_max + 1, dtype=float)
    k = n * math.pi / s.length_m
    sig = sigma0 + sigma1 * k**2
    f = s.mode_hz(n)
    m = hs.Modes(s, n, f, sig)
    phi = np.sin(np.outer(n, x) * math.pi / s.length_m)
    q = 2.0 / s.length_m * np.trapezoid(shape * phi, x, axis=1)
    a = q - 1j * sig * q / m.omega_d
    z = np.exp(np.outer(-sig + 1j * m.omega_d, t))
    return np.real((a * m.shape(x_obs)) @ z)


def _fd_free_decay(s: hs.HarpString, t60, shape_fn, x_obs: float, n_steps: int):
    g = fd.build(s.length_m, s.tension_n, s.mu, s.ei, t60, FS_FD)
    x = g.x()
    u0 = shape_fn(x)
    z1 = np.zeros(g.n)  # z = [w = 0, u_1 .. u_{N-1}]
    z1[1:] = u0
    z0 = z1.copy()  # released from rest: u^{-1} = u^0
    i = int(round(x_obs / g.h)) - 1
    out = np.empty(n_steps)
    for j in range(n_steps):
        u_new = g.a1 @ z1 + g.a0 @ z0
        out[j] = z1[1 + i]
        z0, z1 = z1, np.concatenate(([0.0], u_new))
    return g, i, out


@pytest.mark.parametrize(
    ("label", "bound"),
    # measured 0.0016, (30 inside), 0.088 at 0.5 s. String 16 was 0.063 with the gut at 2.86 GPa;
    # at 6 GPa (2026-12-05) its FD grid is coarser (70 nodes against 76), so it drifts more
    [("45", 0.01), ("30", 0.02), ("16", 0.10)],
)
def test_the_modal_string_is_the_fd_string(label, bound):
    """Same PDE, same loss law: the modal string and Bilbao's FD string agree on a release.

    Not to round-off: the FD scheme's numerical dispersion drifts from the exact modes' as the
    partials climb to its grid's limit, so the coarser the grid (string 16 has 76 nodes at
    96 kHz) the larger the drift: it is the FD reference's limit, not the modal string's. The
    modal side keeps only the modes the FD grid can hold."""
    s = hs.string(label)
    c = math.sqrt(s.tension_n / s.mu)
    kappa = math.sqrt(s.ei / s.mu)
    t60 = (s.frequency_hz, 20.0, 8 * s.frequency_hz, 3.0)
    sigma0, sigma1 = fd.losses(*t60, c, kappa)
    x_p, h0 = 0.35 * s.length_m, 2e-3

    def shape(x):
        return np.where(x < x_p, h0 * x / x_p, h0 * (s.length_m - x) / (s.length_m - x_p))

    n_steps = int(0.5 * FS_FD)
    g, i, ref = _fd_free_decay(s, t60, shape, 0.3 * s.length_m, n_steps)
    t = np.arange(n_steps) / FS_FD
    mod = _modal_free_decay(s, sigma0, sigma1, shape(g.x()), g.x(), (i + 1) * g.h, t, g.n - 1)
    rel = np.sqrt(np.mean((mod - ref) ** 2) / np.mean(ref**2))
    assert rel < bound, rel


def test_the_fundamental_is_the_tuned_pitch_and_the_partials_are_inharmonic():
    for lab in ("00", "16", "30", "45"):
        s = hs.string(lab)
        assert s.mode_hz(1)[()] == pytest.approx(s.frequency_hz, rel=1e-9)
        b = s.inharmonicity()
        f = s.mode_hz(np.arange(1, 9))
        want = s.frequency_hz * np.arange(1, 9) * np.sqrt(1 + b * np.arange(1, 9) ** 2)
        # B uses the fundamental's own stiffness ratio: equal up to the pinned string's exact law
        assert np.allclose(f, want, rtol=2e-3)
        assert b > 0


def test_tensions_against_the_sources():
    # the gut at Lynch-Aird's measured 1320 kg/m3 (the depth pass): Chadefaux et al. 2012 Table I
    # computed strings 16 and 30 from Le Carrou's densities (1340, 1180): 129 and 260 N, so ours
    # are those times 1320 / rho
    assert hs.string("16").tension_n == pytest.approx(129.0 * 1320 / 1340, rel=0.02)
    assert hs.string("30").tension_n == pytest.approx(260.0 * 1320 / 1180, rel=0.02)
    # Bell's measured tensions (Fig. 2.10, digitized, +-15 N; a Salvi): the gut strings within
    # 20 N on average (14.3 N at 1320; 29.4 N with Le Carrou's Tab. 7.1 densities)
    bell = {}
    path = REPO / "data" / "datasheets" / "bell_1988_fig2_10.csv"
    with path.open(encoding="utf-8") as f:
        for r in csv.DictReader(line for line in f if not line.startswith("#")):
            bell[r["string_no"]] = float(r["tension_n"])
    gut = [s for s in hs.load()["strings"] if s["material"] == "gut" and s["label"] in bell]
    assert len(gut) == 27
    assert np.mean([abs(s["tension_n"] - bell[s["label"]]) for s in gut]) < 20.0
    # nothing is near a string's breaking tension or absurd: nylon 40-60 N, wires 360-600 N
    # (Galli's published concert wires: 37-72 kg, i.e. 360-705 N)
    for lab in ("00", "5"):
        assert 35.0 < hs.string(lab).tension_n < 80.0
    for i in range(34, 46):
        assert 360.0 < hs.string(str(i)).tension_n < 705.0
    labels = ["00", *(str(i) for i in range(46))]
    total = sum(hs.string(lab).tension_n for lab in labels)
    assert 9_000.0 < total < 13_000.0  # Bell 9350 N (Salvi), Waltham ~12 kN


def test_the_loss_law_has_the_right_shape():
    """eta_air falls with frequency, eta_bend rises as n^2: decay times fall with the partial
    number, and a thinner string's bending loss weighs less (Woodhouse & Lynch-Aird 2019)."""
    s = hs.string("30")
    m = s.modes()
    t60 = m.t60_s()
    assert np.all(np.diff(t60[:20]) < 0)
    assert 1.0 < t60[0] < 100.0  # a bare string on a rigid end: the body will shorten it
    assert m.f_hz[-1] < hs.F_MAX_HZ


def test_the_pluck_is_linear_in_force_and_deterministic():
    s = hs.string("30")
    m = s.modes()
    y1, r1 = hs.pluck(s, hs.Pluck(force_n=2.0), seconds=0.3, modes=m)
    y2, r2 = hs.pluck(s, hs.Pluck(force_n=4.0, speed_m_s=4.0), seconds=0.3, modes=m)
    assert np.allclose(y2, 2.0 * y1, rtol=1e-9, atol=1e-12)
    y3, _ = hs.pluck(s, hs.Pluck(force_n=2.0), seconds=0.3, modes=m)
    assert np.array_equal(y1, y3)
    assert r2.displacement_m == pytest.approx(2.0 * r1.displacement_m)


def test_the_release_lands_in_chadefauxs_ranges():
    """String 30 (JASA 131, 2012): musical-context peak forces 1.3-8.2 N give releases of 1-7 mm,
    the mean 4 mm sits at ~5 N, and at the mean finger speed 2 m/s the kinetic share is 15-37 %
    of the energy. (With the gut at 1320 kg/m3 the string is at 291 N: his largest release, 8 mm,
    needs ~10.6 N.)

    His 15 N peak force and 8 mm largest release don't both follow from the string's static
    stiffness (15 N pulls it 11 mm): the larger forces include the finger's own dynamic part.
    So the forces to render are <= ~10 N; the ladder's 15 N end is a stress, not a mezzo."""
    s = hs.string("30")
    m = s.modes()
    d = {
        f: hs.pluck(s, hs.Pluck(force_n=f), seconds=0.01, modes=m)[1] for f in (1.3, 5.0, 8.2, 15.0)
    }
    assert 3.0e-3 < d[5.0].displacement_m < 5.5e-3
    assert 0.8e-3 < d[1.3].displacement_m < 1.5e-3
    assert 6.0e-3 < d[8.2].displacement_m < 8.0e-3
    for r in d.values():
        assert r.speed_m_s == pytest.approx(2.0)
    assert 0.15 < d[5.0].kinetic_share < 0.37
    assert d[15.0].displacement_m > 8.0e-3  # beyond anything he measured: noted above


def test_the_bridge_force_is_the_string_s_own_partials():
    s = hs.string("30")
    y, _ = hs.pluck(s, seconds=1.0)
    spec = np.abs(np.fft.rfft(y * np.hanning(len(y))))
    f = np.fft.rfftfreq(len(y), 1 / 48_000.0)
    peak = f[np.argmax(spec[: int(600 / (f[1]))])]
    assert any(abs(peak - s.mode_hz(n)[()]) < 1.5 for n in range(1, 5))
