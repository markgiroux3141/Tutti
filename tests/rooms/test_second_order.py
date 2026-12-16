"""Second-order sources in the room (docs/rooms/SECOND_ORDER_PLAN.md SO1): nine channels W, X,
Y, Z, V, T, R, S, U, the real spherical harmonics to order 2 (SN3D), turned with the player and
carried by every path of the room."""

from __future__ import annotations

import numpy as np
import pytest

from tutti.rooms import directivity as dv
from tutti.rooms import ensemble as en
from tutti.rooms import entries, field, levels
from tutti.rooms import scene as sc
from tutti.rooms.directivity import Dipole, Order2
from tutti.rooms.shoebox import Mic, Shoebox, aim_vector, responses

FS = 48000
C = 343.2


def _sphere(n_mu: int = 8, n_phi: int = 16) -> tuple[np.ndarray, np.ndarray]:
    """Gauss-Legendre in cos theta, even in phi: exact for the mean over the sphere of any
    polynomial in x, y, z of degree under 2 n_mu (and n_phi). Points (n, 3), weights summing
    to 1."""
    mu, wmu = np.polynomial.legendre.leggauss(n_mu)
    phi = 2 * np.pi * np.arange(n_phi) / n_phi
    m, p = np.meshgrid(mu, phi, indexing="ij")
    s = np.sqrt(1 - m**2)
    pts = np.stack([s * np.cos(p), s * np.sin(p), m], -1).reshape(-1, 3)
    w = np.repeat(wmu / 2, n_phi) / n_phi
    return pts, w


def _rotation(rng) -> np.ndarray:
    q, r = np.linalg.qr(rng.standard_normal((3, 3)))
    q = q * np.sign(np.diag(r))
    return q if np.linalg.det(q) > 0 else -q


def _units(rng, n: int) -> np.ndarray:
    u = rng.standard_normal((n, 3))
    return u / np.linalg.norm(u, axis=1)[:, None]


def test_the_functions_are_orthogonal_with_mean_squares_a_third_and_a_fifth():
    """The plan's convention: the mean over the sphere of each channel's function times
    another's is 0, its square's 1 (W), 1 / 3 (X-Z), 1 / 5 (V-U); and the projection rule,
    (2 l + 1) x the mean of a function times a pattern, gives back the pattern's channels."""
    pts, w = _sphere()
    y = dv.harmonics(pts)  # (n, 9)
    gram = (y * w[:, None]).T @ y
    want = np.diag([1.0, *(3 * [1 / 3]), *(5 * [1 / 5])])
    assert np.allclose(gram, want, atol=1e-14)
    assert dv.CHANNEL_ORDER == (0, 1, 1, 1, 2, 2, 2, 2, 2)
    c = np.random.default_rng(1).standard_normal(9)
    pattern = y @ c
    back = np.array([2 * order + 1 for order in dv.CHANNEL_ORDER]) * ((y * w[:, None]).T @ pattern)
    assert np.allclose(back, c, atol=1e-13)
    # the formulas themselves, toward the axes
    x, z = np.array([[1.0, 0, 0]]), np.array([[0, 0, 1.0]])
    assert np.allclose(dv.order2(z), [[0, 0, 1, 0, 0]])
    assert np.allclose(dv.order2(x), [[0, 0, -0.5, 0, np.sqrt(3) / 2]])
    diag = np.array([[1.0, 1.0, 0.0]]) / np.sqrt(2)
    assert np.allclose(dv.order2(diag), [[np.sqrt(3) / 2, 0, -0.5, 0, 0]])


def test_q_is_the_order_2_part_and_back():
    """Q (symmetric, traceless) gives u^T Q u = the order-2 channels' sound toward u, and the
    channels back from it."""
    rng = np.random.default_rng(2)
    ch2 = rng.standard_normal((5, 7))
    q = dv.q_matrix(ch2)  # (7, 3, 3)
    assert np.allclose(q, np.swapaxes(q, -1, -2))
    assert np.allclose(np.trace(q, axis1=-2, axis2=-1), 0.0, atol=1e-15)
    u = _units(rng, 11)
    quq = np.einsum("ui,nij,uj->un", u, q, u)
    assert np.allclose(quq, dv.order2(u) @ ch2, atol=1e-14)
    assert np.allclose(dv.from_q(q), ch2, atol=1e-15)


def test_a_turned_source_sends_toward_r_u_what_it_sent_toward_u():
    """`seated` with a frame R: the room's channels toward R u are the instrument's own toward
    u, for random rotations and random nine channels; four channels turn as before, and are
    the nine's first four to the bit."""
    rng = np.random.default_rng(3)
    for _ in range(20):
        f = _rotation(rng)
        ch = rng.standard_normal((9, 16))
        room = sc.seated(ch, f)
        u = _units(rng, 25)
        assert np.allclose(dv.toward(room, u @ f.T), dv.toward(ch, u), atol=1e-12)
        assert np.array_equal(room[0], ch[0])
        four = sc.seated(ch[:4], f)
        assert np.array_equal(four, room[:4])
        assert np.array_equal(four, np.vstack([ch[:1], f @ ch[1:4]]))
    # the player's own frame from `facing` and a held instrument's: the same identity
    frame = sc.facing(30.0, np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]))
    ch = rng.standard_normal((9, 4))
    u = _units(rng, 9)
    assert np.allclose(dv.toward(sc.seated(ch, frame), u @ frame.T), dv.toward(ch, u))
    with pytest.raises(ValueError):
        sc.seated(rng.standard_normal((5, 4)), frame)


def _direct(h: np.ndarray, r: float, f_hz: float = 1000.0) -> float:
    """The direct sound's amplitude in a free-field response, signed (test_scene's)."""
    t = np.arange(len(h)) / FS
    return float(np.real(np.sum(h * np.exp(-2j * np.pi * f_hz * (t - r / C)))) * r)


def test_nine_channels_in_a_free_field_are_the_order_2_pattern():
    """An omni, three dipoles and the five order-2 patterns in one place: toward u the direct
    sound is the nine channels' pattern / r, the order-2 lobes with their signs (R toward the
    poles 1, toward the equator -1 / 2)."""
    room = Shoebox((8.0, 8.0, 8.0), ("anechoic",) * 6)
    src = np.array([4.0, 4.0, 4.0])
    rng = np.random.default_rng(4)
    us = np.vstack([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, -1.0, 0.0], _units(rng, 5)])
    r = 2.0
    omni = entries.ideal_table("omni", FS)
    mics = [Mic(src + r * u, aim_vector(0), omni) for u in us]
    pats = [None, *(Dipole(a) for a in sc.AXES), *(Order2(c) for c in dv.ORDER2)]
    h = responses(room, [src] * 9, mics, FS, length_s=0.05, tail=False, directivity=pats)
    got = np.array([[_direct(h[ci, mi, 0], r) for ci in range(9)] for mi in range(len(us))])
    assert np.allclose(got, dv.harmonics(us), atol=0.005)
    w = rng.standard_normal(9)
    assert np.allclose(got @ w, dv.harmonics(us) @ w, atol=0.02)
    # R alone: 1 up, -1/2 sideways
    assert got[0, 6] == pytest.approx(1.0, abs=0.005)
    assert got[1, 6] == pytest.approx(-0.5, abs=0.005)


HALL = {"dims_m": [14.0, 9.0, 6.0], "materials": {"walls": "furnished_wall", "floor":
        "wood_floor", "ceiling": "plaster"}}  # fmt: skip


@pytest.mark.parametrize(
    "room_field",
    [None, field.Field(exact_orders=2, scatter=True, directions=True, wide=True, rays=20_000)],
    ids=["basic", "detailed"],
)
def test_four_channels_and_the_same_padded_to_nine_print_the_same(
    tmp_path, monkeypatch, room_field
):
    """Two players of four channels, and the same with V-U nought: the same prints to the bit
    (the four keep their patterns, their seeds, their tails and their rays), in the basic room
    and in the detailed one (the traced field, every switch on). (With threaded BLAS the traced
    field's smoothing, whose matrices grow with the channels, may move the four by ~1e-17 of
    the largest value, below the cache's float32: scripts/rooms/second_order_speed.py.)"""
    monkeypatch.setattr(sc, "RESPONSES", tmp_path / "responses")
    rng = np.random.default_rng(5)
    takes = [rng.standard_normal((4, 2400)) for _ in range(2)]
    places = [np.array([4.0, 3.5, 1.2]), np.array([5.5, 2.5, 1.1])]
    mics = [sc.Mic("L", [9.0, 4.0, 2.5], pan=-1.0), sc.Mic("R", [9.0, 5.0, 2.5], pan=1.0)]

    def scene(n):
        src = [
            sc.Source(f"p{i}", p, np.vstack([t, np.zeros((n - 4, t.shape[1]))]))
            for i, (p, t) in enumerate(zip(places, takes, strict=True))
        ]
        return sc.Scene("t", HALL, src, mics, ism_s=0.05, tail_s=0.4, field=room_field)

    four, nine = scene(4), scene(9)
    h4, rows4 = sc.responses(four)
    h9, rows9 = sc.responses(nine)
    first = [k for k, (_, ci) in enumerate(rows9) if ci < 4]
    assert [rows9[k] for k in first] == rows4
    assert np.array_equal(h9[first], h4)
    assert np.array_equal(sc.prints(nine), sc.prints(four))
    # the order-2 channels are rooms of their own: not silent, and not W's
    assert np.any(h9[4]) and not np.array_equal(h9[4], h9[0])
    _, _, seeds, _ = sc._parts(nine)
    assert len(set(seeds)) == len(seeds) == 18
    assert seeds[:4] == sc._parts(four)[2][:4]


def test_the_wave_solver_refuses_an_order_2_channel(tmp_path, monkeypatch):
    """The solver has no order-2 source: such a scene stops at once, saying so."""
    monkeypatch.setattr(sc, "RESPONSES", tmp_path / "responses")
    s = sc.Source("p", [4.0, 3.5, 1.2], np.zeros((9, 64)))
    scene = sc.Scene(
        "t", HALL, [s], [sc.Mic("m", [9.0, 4.0, 2.5])], tail_s=0.2, wave_crossover_hz=200.0
    )
    with pytest.raises(ValueError, match="order-2"):
        sc.responses(scene)


def test_two_sources_power_with_their_interference():
    """A wind's two sources (SO2b) as one sound power (WR5, `levels.sources_power_db`): two
    alike in one place are 3 dB over their powers summed; two omnis 0.38 m apart at 150 Hz
    1 + sinc(kd); a source sounding as if moved by a (X = a / c W') beside one moved there is
    coherent (+3 dB), the opposite sign less; nine random channels each, against the far field
    summed toward the points of another sphere (its own nodes, its poles on the sources' axis:
    e^{j k d u_x} at k d ~170 needs hundreds of steps about any other axis)."""
    rng = np.random.default_rng(11)
    z = np.zeros((8, FS))
    s = rng.standard_normal(FS)
    two = np.vstack([s, z, s, z])
    plain = levels.sources_power_db(two, [0.0, 0.0], FS, coherent=False)
    assert levels.sources_power_db(two, [0.0, 0.0], FS) - plain == pytest.approx(
        10 * np.log10(2), abs=1e-6
    )
    tone = np.sin(2 * np.pi * 150 * np.arange(FS) / FS)
    two = np.vstack([tone, z, tone, z])
    kd = 2 * np.pi * 150 * 0.382 / C
    moved = levels.sources_power_db(two, [-0.055, 0.327], FS)
    want = 10 * np.log10(1 + np.sin(kd) / kd)
    assert moved - levels.sources_power_db(two, [0, 0], FS, coherent=False) == pytest.approx(
        want, abs=0.01
    )
    a = 0.02
    low = np.convolve(rng.standard_normal(FS), np.ones(64) / 64, "same")
    d = np.gradient(low, 1 / FS)
    for sign, near in ((1, 3.0), (-1, 2.88)):
        here = np.vstack([low, sign * a / C * d, np.zeros((7, FS)), low, np.zeros((8, FS))])
        gain = levels.sources_power_db(here, [0.0, a], FS) - levels.sources_power_db(
            here, [0.0, a], FS, coherent=False
        )
        assert gain == pytest.approx(near, abs=0.04)
    # one Welch segment: the far field summed toward every point of another sphere
    n = 4096
    ch = rng.standard_normal((18, n))
    along = [-0.055, 0.327]
    X = np.fft.rfft(ch * np.hanning(n), axis=1)
    f = np.fft.rfftfreq(n, 1 / FS)
    pts, w = _sphere(220, 12)
    pts = pts[:, [2, 0, 1]]  # the poles on x
    Y = dv.harmonics(pts, 9)
    P = sum(
        (Y @ X[9 * k : 9 * k + 9]) * np.exp(2j * np.pi * f[None, :] * along[k] * pts[:, :1] / C)
        for k in range(2)
    )
    total = float(w @ (np.abs(P) ** 2).sum(axis=1))
    inside = float(sum(w @ (np.abs(Y @ X[9 * k : 9 * k + 9]) ** 2).sum(axis=1) for k in range(2)))
    got = levels.sources_power_db(ch, along, FS) - levels.sources_power_db(
        ch, along, FS, coherent=False
    )
    assert got == pytest.approx(10 * np.log10(total / inside), abs=1e-3)


def test_sound_power_and_the_top_of_nine_channels():
    """L_W counts an order-2 channel at a fifth of its square (1 Pa rms of R alone: 1 / 5 of
    an omni's power), the four as before; the top (u = z) of nine channels is W + Z + R."""
    w = np.sqrt(2) * np.sin(2 * np.pi * 440 * np.arange(FS) / FS)
    omni = levels.sound_power_db(w)
    nine = np.zeros((9, len(w)))
    nine[6] = w
    assert levels.sound_power_db(nine) - omni == pytest.approx(-10 * np.log10(5), abs=1e-9)
    rng = np.random.default_rng(6)
    four = rng.standard_normal((4, 256))
    padded = np.vstack([four, np.zeros((5, 256))])
    assert levels.sound_power_db(padded) == levels.sound_power_db(four)
    take = rng.standard_normal((9, 64))
    parts = {"vc": ("cello", 4)}
    seats = {"vc": en.arc([9.0, 8.05], 1.5, 114.0, 0.6)}
    (alike,) = en.sources({"vc": take}, parts, seats, alike=True)
    top = dv.toward(levels.gain("cello") * take, np.array([[0.0, 0.0, 1.0]]))[0]
    assert np.allclose(alike.signal[0], top)
    (src,) = en.sources({"vc": take}, parts, seats)
    assert src.signal.shape == (9, 64)
