"""A big room's field in a shoebox (tutti/rooms/field.py): late reflections exact by their
order, walls that scatter, the late field by direction and time, nine octave bands."""

from __future__ import annotations

import numpy as np
import pytest

from tutti.rooms import entries, field, measures, presets
from tutti.rooms.air import BANDS_HZ, air_absorption_db_per_m
from tutti.rooms.scene import room_from
from tutti.rooms.shoebox import (
    Mic,
    Shoebox,
    aim_vector,
    band_weights_at,
    fibonacci_sphere,
    images,
    responses,
)

FS = 48000
C = 343.2
HALL = Shoebox((14.0, 9.0, 6.0), ("furnished_wall",) * 4 + ("wood_floor", "plaster"))
SRC = np.array([4.0, 3.5, 1.2])
EAR = np.array([8.5, 5.0, 1.8])


def _omni(p=EAR):
    return Mic(np.asarray(p, float), aim_vector(0.0), entries.ideal_table("omni", FS))


def test_the_switches_off_are_the_engine_as_it_was():
    """No field and a field with nothing on are one computation, to the bit."""
    kw = dict(ism_s=0.05, length_s=0.3, seeds=[3])
    a = responses(HALL, [SRC], [_omni()], FS, **kw)
    b = responses(HALL, [SRC], [_omni()], FS, field=field.Field(), **kw)
    assert np.array_equal(a, b)
    assert not field.Field().traced and field.Field(scatter=True).traced
    assert len(field.Field(wide=True).bands_hz()) == 9


def test_the_rays_count_what_the_image_lattice_holds_in_a_mirror_box():
    """With walls that only mirror, the rays crossing a sphere are the image sources' energy
    there: per band and per window, the lattice's sum of 1 / r^2 with the walls' and the air's
    losses, against 4 pi c w integrated over the window."""
    t_max = 0.5
    pos, hits = images(HALL, SRC, C * t_max)
    r = np.linalg.norm(pos - EAR, axis=1)
    air = air_absorption_db_per_m(BANDS_HZ)
    e = np.exp(hits @ np.log(1 - HALL.alphas())) / r[:, None] ** 2
    e *= 10 ** (-air[None, :] * r[:, None] / 10)
    tb, rem, w = field.trace(
        HALL, SRC, EAR[None, :], 1.0, t_max, bands_hz=BANDS_HZ, scatter=False, n_rays=150_000,
        smooth=False,
    )  # fmt: skip
    total = w[0, 0].sum(0)  # (bands, T)
    for a, b in ((0.02, 0.15), (0.15, 0.3), (0.3, 0.45)):
        lattice = e[(r / C >= a) & (r / C < b)].sum(0)
        rays = 4 * np.pi * C * total[:, (tb >= a) & (tb < b)].sum(1) * field.BIN_S
        assert np.all(np.abs(10 * np.log10(rays / lattice)) < 0.3), (a, b)
    # and the energy still travelling falls as the walls take it: nearly all of it in the
    # first 5 ms (the floor is 1.2 m under the source)
    assert rem[:, 0] == pytest.approx(1.0, abs=0.05)
    assert np.all(np.diff(rem[3]) <= 1e-12)
    # smoothing over directions and time moves the energy, makes none
    _, _, ws = field.trace(
        HALL, SRC, EAR[None, :], 1.0, t_max, bands_hz=BANDS_HZ, scatter=False, n_rays=150_000
    )
    assert ws.sum() == pytest.approx(w.sum(), rel=1e-9)


def test_what_the_images_carry_is_left_out_of_the_count():
    """A ray only mirrored so far is the images' before the hand-over and, of the exact
    orders, always; with walls that scatter the scattered part counts from the first
    reflection on."""
    kw = dict(bands_hz=BANDS_HZ, n_rays=80_000, smooth=False)
    tb, _, w = field.trace(HALL, SRC, EAR[None, :], 1.0, 0.4, scatter=False, ism_s=0.15, **kw)
    assert w[..., tb < 0.13].sum() == 0.0
    assert w[..., tb > 0.15].sum() > 0.0
    _, _, all_of_it = field.trace(HALL, SRC, EAR[None, :], 1.0, 0.4, scatter=False, **kw)
    _, _, past_2 = field.trace(
        HALL, SRC, EAR[None, :], 1.0, 0.4, scatter=False, exact_orders=2, **kw
    )
    early = tb < 0.03  # only the direct sound and first reflections arrive this soon here
    assert past_2[..., early].sum() == 0.0 and all_of_it[..., early].sum() > 0.0
    assert 0.0 < past_2.sum() < all_of_it.sum()
    _, _, s = field.trace(HALL, SRC, EAR[None, :], 1.0, 0.4, scatter=True, ism_s=0.15, **kw)
    assert s[..., tb < 0.1].sum() > 0.0


def test_a_late_reflection_of_the_first_orders_stays_exact():
    """With `exact_orders` 2 the response holds every image of two reflections or fewer, also
    those arriving after `ism_s`: the response with them, less the one without, is those
    images (no tail in either)."""
    mic = _omni()
    kw = dict(ism_s=0.04, length_s=0.2, tail=False)
    base = responses(HALL, [SRC], [mic], FS, **kw)[0, 0, 0]
    more = responses(HALL, [SRC], [mic], FS, field=field.Field(exact_orders=2), **kw)[0, 0, 0]
    pos, hits = images(HALL, SRC, C * 0.2)
    tau = np.linalg.norm(pos - EAR, axis=1) / C
    late = (hits.sum(1) <= 2) & (tau > 0.045) & (tau < 0.19)
    assert late.sum() >= 4
    diff = more - base
    # (before them only the band-limited impulses' skirts: 1e-5 of the direct sound)
    assert np.max(np.abs(diff[: int(0.02 * FS)])) < 1e-4 * np.max(np.abs(base))
    for t in tau[late]:
        k = int(round(t * FS))
        assert np.max(np.abs(diff[k - 3 : k + 4])) > 0.3 * np.max(np.abs(diff)) * 0.05
    # and nothing else: the difference's energy is those images' (a little less, the top
    # octaves lost to the air and the walls' bands)
    e = np.exp(hits[late] @ np.log(1 - HALL.alphas()[:, 3])) / (C * tau[late]) ** 2
    assert 0.4 * e.sum() < np.sum(diff[int(0.045 * FS) :] ** 2) < 1.3 * e.sum()


def test_nine_bands_and_a_material_on_them():
    """The bands' weights sum to 1 on any frequency; a tabulated material's 63 Hz and 16 kHz
    are its own or its end values again; a treatment's come from its physics; scattering is
    the material's number at 707 Hz and grows with frequency."""
    f = np.geomspace(20.0, 20000.0, 200)
    w = band_weights_at(f, field.WIDE_BANDS_HZ)
    assert w.shape == (9, 200) and np.allclose(w.sum(0), 1.0)
    ends = band_weights_at(np.array([63.0, 16000.0]), field.WIDE_BANDS_HZ)
    assert np.allclose(ends[[0, 8], [0, 1]], 1)
    a = field.wide_alpha("plaster")
    assert len(a) == 9 and a[0] == a[1] and a[-1] == a[-2]
    assert field.wide_alpha("scoring_stage_wall")[0] != field.wide_alpha("scoring_stage_wall")[1]
    wool = field.wide_alpha("mineral_wool_100mm")
    assert len(wool) == 9 and wool[0] < wool[2] < wool[4]
    s = field.scattering("scoring_stage_wall", field.WIDE_BANDS_HZ)
    assert np.all(np.diff(s) > 0) and s[3] < 0.5 < s[4]
    assert np.interp(np.log(707.0), np.log(field.WIDE_BANDS_HZ), s) == pytest.approx(0.5, abs=0.01)
    assert np.all(field.scattering("rigid", BANDS_HZ) == 0.0)
    assert field.scatters(HALL, BANDS_HZ, False).sum() == 0.0
    # the top band has its own air: Eyring's time at 16 kHz is well under 8 kHz's
    rt = field.eyring_s(HALL, field.WIDE_BANDS_HZ)
    assert rt[8] < 0.6 * rt[7]
    assert np.allclose(field.eyring_s(HALL, BANDS_HZ), HALL.rt60_s())


def test_the_scoring_stage_with_walls_that_scatter_keeps_its_published_time():
    """Abbey Road Studio One's about 2.2 s at mid frequencies (config/rooms/
    scoring_stage.yaml's source): the traced decay with the walls scattering is within 8 % of
    it at 500 Hz - 2 kHz; as a box of mirrors the same room rings a third longer."""
    room = room_from(presets.room("scoring_stage"))
    src = np.array([9.0, 8.05, 1.1])
    rt = field.rt60_s(room, src, bands_hz=BANDS_HZ, scatter=True, n_rays=40_000)
    assert np.all(np.abs(rt[2:5] / 2.2 - 1) < 0.08), rt
    mirrors = field.rt60_s(room, src, bands_hz=BANDS_HZ, scatter=False, n_rays=40_000)
    assert np.all(mirrors[2:5] > 1.25 * rt[2:5]), mirrors


def test_the_late_field_comes_from_where_the_room_is():
    """A room with one dead end: the late sound reaches a sphere from the live end's side far
    more than from the dead one's, and a cardioid aimed at the dead end hears less tail than
    one aimed away from it; with the directions off both hear the same field."""
    room = Shoebox((16.0, 7.0, 5.0), ("furnished_wall", "anechoic") + ("furnished_wall",) * 4)
    src, ear = np.array([6.0, 3.0, 1.5]), np.array([9.0, 4.0, 2.0])
    tb, _, w = field.trace(
        room, src, ear[None, :], 1.0, 0.6, bands_hz=BANDS_HZ, scatter=True, ism_s=0.05,
        n_rays=150_000,
    )  # fmt: skip
    u = fibonacci_sphere(96)
    late = w[0, 0][:, 3, tb > 0.1].sum(1)  # per plane wave, 1 kHz
    assert late[u[:, 0] > 0.7].mean() < 0.35 * late[u[:, 0] < -0.7].mean()
    card = entries.ideal_table("cardioid", FS)
    mics = [Mic(ear, aim_vector(0.0), card), Mic(ear, aim_vector(180.0), card)]

    def tails(f):
        h = responses(room, [src], mics, FS, ism_s=0.05, length_s=0.6, seeds=[5], field=f)
        return (h[0, :, 0, int(0.15 * FS) :] ** 2).sum(1)

    at_dead, at_live = tails(field.Field(scatter=True, directions=True, rays=150_000))
    assert at_dead < 0.6 * at_live
    at_dead, at_live = tails(field.Field(scatter=True, rays=150_000))
    assert at_dead == pytest.approx(at_live, rel=0.2)


def test_a_traced_response_measures_as_the_room():
    """The whole response with every switch on: the direct sound is the engine's own (nothing
    of the room before it), and the decay is the traced room's (no matching: the tail and the
    images meet by their energies)."""
    f = field.Field(exact_orders=2, scatter=True, directions=True, wide=True, rays=120_000)
    h = responses(HALL, [SRC], [_omni()], FS, ism_s=0.08, seeds=[1], field=f)[0, 0, 0]
    base = responses(HALL, [SRC], [_omni()], FS, ism_s=0.08, length_s=0.2, tail=False)[0, 0, 0]
    k = int(round(float(np.linalg.norm(SRC - EAR)) / C * FS))
    top = np.max(np.abs(base))
    assert np.max(np.abs(h[k - 2 : k + 3])) == pytest.approx(top, rel=0.05)
    assert np.max(np.abs(h[: k - 60])) < 0.01 * top
    rt = field.rt60_s(HALL, SRC, bands_hz=field.WIDE_BANDS_HZ, scatter=True, n_rays=40_000)
    m = measures.measures(h, FS, field.WIDE_BANDS_HZ)
    assert m["t30_s"][3:7] == pytest.approx(rt[3:7], rel=0.15)
    # 16 kHz dies faster than 8 kHz, as the air has it
    assert m["t30_s"][8] < 0.75 * m["t30_s"][7]


def _roomsim():
    from tutti.rooms import gpu

    if gpu.module() is None:
        pytest.skip("roomsim is not installed")


@pytest.mark.parametrize(
    "kw",
    [
        dict(scatter=False),  # a box of mirrors: no draw's normals used
        dict(scatter=True, exact_orders=2, ism_s=0.15),
        dict(scatter=True, ism_s=0.05, smooth=False, channels=4),
    ],
)
def test_the_rays_in_rust_are_the_reference_s_to_the_bit(kw):
    """crates/roomsim/src/field.rs against `field._bounces_numpy`: the same draws from numpy's
    generator in the same order and the same arithmetic, so the time grid, the energy still
    travelling and the count at every sphere, channel, plane wave, band and bin are equal,
    not close. Two spheres of two sizes, on eight threads' chunks as on one."""
    _roomsim()
    kw = dict(kw)
    n_rays = 30_000
    weights = None
    if channels := kw.pop("channels", 0):
        weights = np.random.default_rng(7).random((channels, n_rays, 9)) + 0.1
    ears = np.array([EAR, [3.0, 6.5, 2.4]])
    got = {
        e: field.trace(
            HALL, SRC, ears, np.array([1.0, 0.6]), 0.6, bands_hz=field.WIDE_BANDS_HZ,
            weights=weights, n_rays=n_rays, seed=11, engine=e, **kw,
        )
        for e in ("rust", "numpy")
    }  # fmt: skip
    for name, a, b in zip(("t", "remaining", "w"), got["rust"], got["numpy"], strict=True):
        assert a.shape == b.shape and np.array_equal(a, b), name
    assert got["rust"][2].sum() > 0.0


def test_the_tail_in_rust_is_the_reference_s_to_round_off(monkeypatch):
    """crates/roomsim/src/tail.rs against `shoebox._traced_tail`'s loop: the same white noise
    (numpy's draw), the same envelopes, another FFT and another order of sums. The whole
    response (images and tail) agrees within 1e-10 of its peak at every sample; measured,
    about 1e-15. Two groups of microphones (a pair and one far off), a cardioid's front and
    rear entries, two sources of one seed with one of them offset, the directions on and
    off."""
    _roomsim()
    card = entries.ideal_table("cardioid", FS)
    mics = [
        _omni(),
        Mic(EAR + [0.0, 0.3, 0.0], aim_vector(120.0), card),
        Mic(np.array([2.5, 6.0, 2.2]), aim_vector(-40.0, 20.0), card),
    ]
    for directions in (True, False):
        f = field.Field(exact_orders=2, scatter=True, directions=directions, wide=True, rays=20_000)
        got = {}
        for e in ("rust", "numpy"):
            monkeypatch.setattr(field, "ENGINE", e)
            got[e] = responses(
                HALL, [SRC, SRC], mics, FS, ism_s=0.06, length_s=0.5, seeds=[4, 4],
                tail_offsets=[None, np.array([0.0, 0.25, 0.0])], field=f,
            )  # fmt: skip
        a, b = got["rust"], got["numpy"]
        assert a.shape == b.shape
        tail = slice(int(0.1 * FS), None)
        assert np.max(np.abs(b[..., tail])) > 1e-4 * np.max(np.abs(b))  # there is a tail
        assert np.max(np.abs(a - b)) < 1e-10 * np.max(np.abs(b)), directions
        # the offset source's tail is another field at these microphones, not a copy
        assert not np.allclose(a[0][..., tail], a[1][..., tail])


def test_the_diffuse_tail_in_rust_is_the_reference_s_to_round_off(monkeypatch):
    """The engine's own tail (no traced field) by crates/roomsim/src/tail.rs against
    `shoebox.responses`' numpy loops: the same noise and envelopes, another FFT and another
    order of sums. Within 1e-10 of the response's peak at every sample (measured: about
    1e-15). A shoebox with two sources of one seed, one of them offset, and a floor-plan room,
    whose tail has each microphone's own gain over time."""
    from tutti.rooms.polyroom import PolyRoom

    _roomsim()
    card = entries.ideal_table("cardioid", FS)
    mics = [_omni(), Mic(np.array([2.5, 6.0, 2.2]), aim_vector(-40.0, 20.0), card)]
    plan = [[0, 0], [8, 0], [8, 3], [3, 3], [3, 8], [0, 8]]
    cases = [
        (HALL, [SRC, SRC], mics, dict(
            ism_s=0.06, length_s=0.5, seeds=[4, 4],
            tail_offsets=[None, np.array([0.0, 0.25, 0.0])],
        )),
        (PolyRoom(plan, "gable", 2.8, 4.5), [np.array([1.5, 1.5, 1.2])],
         [Mic(np.array([1.5, 6.0, 1.5]), aim_vector(0.0), card)], dict(length_s=0.4)),
    ]  # fmt: skip
    for room, srcs, mm, kw in cases:
        got = {}
        for e in ("rust", "numpy"):
            monkeypatch.setattr(field, "ENGINE", e)
            got[e] = responses(room, srcs, mm, FS, **kw)
        a, b = got["rust"], got["numpy"]
        assert a.shape == b.shape
        tail = slice(int(0.1 * FS), None)
        assert np.max(np.abs(b[..., tail])) > 1e-4 * np.max(np.abs(b))  # there is a tail
        assert np.max(np.abs(a - b)) < 1e-10 * np.max(np.abs(b)), type(room).__name__
