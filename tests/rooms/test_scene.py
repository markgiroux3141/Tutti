"""The clean recording (tutti/rooms/scene.py): ideal microphones, sources with a direction as
four channels, the scene's mixes, the room's measures."""

from __future__ import annotations

import json

import numpy as np
import pytest

from tutti.rooms import entries, measures
from tutti.rooms import scene as sc
from tutti.rooms.directivity import Dipole
from tutti.rooms.shoebox import Mic, Shoebox, aim_vector, responses

FS = 48000
C = 343.2


def test_ideal_patterns_are_the_textbooks():
    """a + (1 - a) cos theta for a plane wave, flat over frequency; a gradient microphone near
    a point source gains |1 + 1 / (j k r)| on its axis (the proximity effect), an omni none."""
    th = np.radians([0.0, 90.0, 180.0])
    far = np.full(3, np.inf)
    for name, a in entries.PATTERNS.items():
        t = entries.ideal_table(name, FS)
        front, rear = t.at(th, far)
        # (the table's first column is 0 Hz, 1 by its convention: `EntryTable.at`)
        assert np.allclose(front[:, 1:], (a + (1 - a) * np.cos(th))[:, None], atol=1e-6), name
        assert np.array_equal(front, rear)
    fig8 = entries.ideal_table("figure8", FS)
    near, _ = fig8.at(np.array([0.0]), np.array([0.1]))
    k = 2 * np.pi * fig8.f_hz / C
    assert np.allclose(near[0, 1:], 1 + 1 / (1j * k * 0.1))
    omni, _ = entries.ideal_table("omni", FS).at(np.array([0.0]), np.array([0.1]))
    assert np.allclose(omni, 1.0)
    with pytest.raises(ValueError):
        entries.ideal_table(1.5, FS)


def _direct(h: np.ndarray, r: float, f_hz: float = 1000.0) -> float:
    """The direct sound's amplitude in a free-field response, with its sign: the response's
    spectrum at `f_hz` with the travel over r taken out, times r (the air's loss over a few
    metres at 1 kHz is under 0.2 %)."""
    t = np.arange(len(h)) / FS
    return float(np.real(np.sum(h * np.exp(-2j * np.pi * f_hz * (t - r / C)))) * r)


def test_four_channels_in_a_free_field_are_the_pattern():
    """An omni fed W and a dipole along each axis fed X, Y, Z: toward u the direct sound is
    (W + u . (X, Y, Z)) / r, and behind a dipole its negative lobe."""
    room = Shoebox((8.0, 8.0, 8.0), ("anechoic",) * 6)
    src = np.array([4.0, 4.0, 4.0])
    us = np.array([[1.0, 0.0, 0.0], [-1.0, 0.0, 0.0], [0.0, 0.6, 0.8], [0.48, -0.64, -0.6]])
    r = 2.0
    omni = entries.ideal_table("omni", FS)
    mics = [Mic(src + r * u, aim_vector(0), omni) for u in us]
    pats = [None, Dipole((1.0, 0.0, 0.0)), Dipole((0.0, 1.0, 0.0)), Dipole((0.0, 0.0, 1.0))]
    h = responses(room, [src] * 4, mics, FS, length_s=0.05, tail=False, directivity=pats)
    w = np.array([1.0, 0.5, -0.3, 0.2])
    for mi, u in enumerate(us):
        got = sum(w[ci] * _direct(h[ci, mi, 0], r) for ci in range(4))
        assert got == pytest.approx(w[0] + u @ w[1:], abs=0.005), u
    # a dipole alone: a figure of eight, its back the front's mirror
    assert _direct(h[1, 0, 0], r) == pytest.approx(-_direct(h[1, 1, 0], r), rel=1e-6)
    assert abs(_direct(h[1, 2, 0], r)) < 1e-9


def test_seated_turns_the_channels_with_the_player():
    """`facing` puts the player's forward along the azimuth; `seated` channels toward a room
    direction are the instrument's own toward that direction seen from the instrument."""
    f = sc.facing(90.0)
    assert np.allclose(f @ [1.0, 0.0, 0.0], [0.0, 1.0, 0.0])
    hold = np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])  # the cello's, about
    frame = sc.facing(30.0, hold)
    assert np.allclose(frame.T @ frame, np.eye(3))
    rng = np.random.default_rng(0)
    ch = rng.standard_normal((4, 16))
    room = sc.seated(ch, frame)
    assert np.array_equal(room[0], ch[0])
    u = np.array([0.36, 0.48, 0.8])
    want = ch[0] + (frame.T @ u) @ ch[1:]
    assert np.allclose(room[0] + u @ room[1:], want)
    # the instrument's top (its +z) faces where the player does
    top = frame @ [0.0, 0.0, 1.0]
    assert np.allclose(top, [np.cos(np.radians(30)), np.sin(np.radians(30)), 0.0])


def _scene(tmp_path, monkeypatch, sources, mics, **kw):
    monkeypatch.setattr(sc, "RESPONSES", tmp_path / "responses")
    return sc.Scene("t", {"preset": "anechoic"}, sources, mics, **kw)


def test_a_turned_instrument_is_heard_by_its_direction(tmp_path, monkeypatch):
    """A source louder toward its front (W + X in its own frame): a microphone in front of the
    player prints W + X, the same microphone with the player turned away W - X; a cardioid
    aimed at the player prints what an omni does there, aimed away nothing."""
    n = 256
    click = np.zeros(n)
    click[0] = 1.0
    own = np.vstack([click, 0.5 * click, 0 * click, 0 * click])
    place, r = np.array([4.0, 4.0, 2.0]), 2.0
    mics = [
        sc.Mic("omni", place + [r, 0, 0]),
        sc.Mic("toward", place + [r, 0, 0], azimuth_deg=180.0, pattern="cardioid"),
        sc.Mic("away", place + [r, 0, 0], azimuth_deg=0.0, pattern="cardioid"),
    ]
    peaks = {}
    for turn in (0.0, 180.0):
        src = sc.Source("s", place, sc.seated(own, sc.facing(turn)))
        s = _scene(tmp_path, monkeypatch, [src], mics, tail_s=0.05)
        p = sc.prints(s)[0]
        peaks[turn] = [_direct(x, r) for x in p]
    assert peaks[0.0][0] == pytest.approx(1.5, abs=0.01)
    assert peaks[180.0][0] == pytest.approx(0.5, abs=0.01)
    # at 2 m and 1 kHz a gradient microphone's proximity lift is nothing (it is the bass's)
    assert peaks[0.0][1] == pytest.approx(peaks[0.0][0], rel=0.01)
    assert abs(peaks[0.0][2]) < 0.01 * peaks[0.0][0]


def test_render_writes_each_mix_and_the_solos_sum_to_it(tmp_path, monkeypatch):
    import soundfile as sf

    rng = np.random.default_rng(1)
    a = sc.Source("a", [3.0, 3.0, 1.5], rng.standard_normal(FS // 2))
    b = sc.Source("b", [5.0, 5.0, 1.5], rng.standard_normal((4, FS // 2)))
    mics = [
        sc.Mic("l", [4.0, 3.0, 1.5], pan=-1.0),
        sc.Mic("r", [4.0, 5.0, 1.5], pan=1.0),
        sc.Mic("c", [6.0, 4.0, 1.5], pan=0.0),
    ]
    s = _scene(tmp_path, monkeypatch, [a, b], mics, tail_s=0.05)
    out = tmp_path / "out"
    summary = sc.render(s, out, mixes={"pair": ["l", "r"], "all": ["l", "r", "c"]}, solo=["pair"])
    assert json.loads((out / "t.json").read_text(encoding="utf-8")) == summary
    pair, fs = sf.read(out / "pair.wav")
    assert fs == FS and pair.shape[1] == 2
    solos = sum(sf.read(out / f"pair__{k}.wav")[0] for k in "ab")
    assert np.allclose(solos, pair, atol=1e-6)
    # a hard pan is its microphone alone: the left channel is the print of `l` at the gain
    g = summary["mixes"]["pair"]["gain"]
    p = sc.prints(s)
    assert np.allclose(pair[:, 0], g * p[:, 0].sum(0), atol=1e-6)
    assert np.allclose(pair[:, 1], g * p[:, 1].sum(0), atol=1e-6)
    import pyloudnorm

    for name in ("pair", "all"):
        x, _ = sf.read(out / f"{name}.wav")
        assert pyloudnorm.Meter(FS).integrated_loudness(x) == pytest.approx(-20.0, abs=0.1)
    # the responses came from the cache the second time
    said = []
    sc.responses(s, said.append)
    assert said and "cache" in said[0]


def test_measures_read_a_known_decay():
    """Noise decaying 60 dB in 1.2 s: T30 and EDT are 1.2 s in every band; C80 is the
    exponential's own, 10 log10(e^(13.8 * 0.08 / T) - 1)."""
    rng = np.random.default_rng(2)
    t = np.arange(int(2.5 * FS)) / FS
    rt = 1.2
    h = rng.standard_normal(len(t)) * 10 ** (-3 * t / rt)
    m = measures.measures(h, FS)
    assert np.allclose(m["t30_s"], rt, rtol=0.06)
    assert np.allclose(m["edt_s"], rt, rtol=0.25)
    want = 10 * np.log10(np.exp(6 * np.log(10) * 0.08 / rt) - 1)
    # from 1 kHz up: under it one noise's 80 ms in an octave is too few samples to say
    assert np.allclose(m["c80_db"][3:], want, atol=1.0)


def test_the_scoring_stage_is_the_published_room():
    """The preset's reverberation time (Eyring with air) is Abbey Road Studio One's published
    ~2.2 s at 500 Hz to 2 kHz, a little longer in the bass (config/rooms/scoring_stage.yaml)."""
    room = sc.room_from("scoring_stage")
    rt = room.rt60_s()
    assert np.allclose(rt[2:5], 2.2, atol=0.05)
    assert 2.3 < rt[1] < rt[0] < 2.7
    assert np.prod(room.dims_m) == pytest.approx(5539, rel=1e-3)


def test_the_wave_solvers_dipole_is_the_image_sources():
    """A dipole source below the crossover (two opposite points a cell either side, the
    spacing's sin(k dx) divided out): the wave solver's response in a rigid shoebox is the
    image sources' with the dipole's pattern over 100-340 Hz and the first 60 ms (the omni's
    own agreement is -30 dB: tests/rooms/test_rooms.py)."""
    from tutti.rooms import gpu, wave

    if gpu.module() is None:
        pytest.skip("roomsim isn't installed")
    b = "gpu" if gpu.gpu_info() is not None else "cpu"
    fs = 96000
    dx = C / (wave.PPW * 500)
    sb = Shoebox((117 * dx, 90 * dx, 73 * dx), ("rigid",) * 6)
    mics = [Mic(np.array([2.9, 2.1, 1.4]), aim_vector(200), entries.entry_table({}, fs))]
    src = [np.array([1.1, 1.3, 1.2])]
    n_fft = 1 << 16
    for axis in ((1.0, 0.0, 0.0), (0.0, 0.0, 1.0)):
        pats = [Dipole(axis)]
        geo = responses(
            sb, src, mics, fs, length_s=0.12, tail=False, ism_s=0.11, backend=b, directivity=pats
        )
        low, xw = wave.responses(
            sb, src, mics, fs, n_fft, crossover_hz=500, rt_s=np.full(7, 10.0), length_s=0.12,
            backend=b, directivity=pats,
        )  # fmt: skip
        f = np.fft.rfftfreq(n_fft, 1 / fs)[: len(xw)]
        with np.errstate(invalid="ignore", divide="ignore"):
            shape = np.sin(np.pi * np.log(f / 100) / np.log(3.4)) ** 2
        bp = np.where((f > 100) & (f < 340), shape, 0)
        pad = np.zeros(n_fft // 2 + 1 - len(f))
        g = np.fft.irfft(np.r_[np.fft.rfft(geo[0, 0, 0], n_fft)[: len(f)] * bp, pad], n_fft)
        w = np.fft.irfft(np.r_[low[0, 0, 0] * bp, pad], n_fft)
        nd = int(0.06 * fs)
        err = np.sqrt(np.sum((g[:nd] - w[:nd]) ** 2) / np.sum(g[:nd] ** 2))
        # -25.5 and under: the images carry the dipole's far pattern alone, the solver its
        # near field too (1 / (j k r) of it at the first arrivals)
        assert 20 * np.log10(err) < -24, (axis, 20 * np.log10(err))


def test_sound_power_from_channels_and_the_instruments_gains():
    """1 Pa rms the same every way at 1 m is 94 dB SPL + 10 log10(4 pi) of sound power; a
    dipole of the same pressure on its axis a third of it. Each bowed string's gain is the
    players' ff (Weinzierl et al. 2018, Table I) less ours (config/rooms/source_levels.json);
    the pp beside it is ours with that gain, a check that the gain leaves alone."""
    from tutti.rooms import levels

    w = np.sqrt(2) * np.sin(2 * np.pi * 440 * np.arange(FS) / FS)
    omni = levels.sound_power_db(w)
    assert omni == pytest.approx(20 * np.log10(1 / 20e-6) + 10 * np.log10(4 * np.pi), abs=1e-6)
    dipole = levels.sound_power_db(np.vstack([0 * w, w, 0 * w, 0 * w]))
    assert dipole - omni == pytest.approx(-10 * np.log10(3), abs=1e-6)
    data = json.loads(levels.LEVELS.read_text(encoding="utf-8"))["instruments"]
    assert set(data) == set(levels.FF_LW_DB) == set(levels.STRINGS)
    # the table's four numbers per instrument: the loudest ff note, the softest pp note, the
    # two averages between them
    for ff_max, pp_min, ff_av, pp_av in levels.WEINZIERL_2018.values():
        assert pp_min < ff_max
        assert ff_av is None or pp_min <= pp_av < ff_av <= ff_max
    assert levels.FF_LW_DB == {"violin": 91.0, "viola": 93.0, "cello": 93.0, "bass": 96.0}
    for name, row in data.items():
        assert row["target_lw_db"] == levels.FF_LW_DB[name]
        assert row["players_pp_db"] == levels.PP_LW_DB[name]
        assert row["gain_db"] == pytest.approx(
            row["target_lw_db"] - row["measured_lw_db"], abs=0.02
        )
        assert row["pp_db"] == pytest.approx(row["target_lw_db"] - row["range_db"], abs=0.03)
        assert levels.gain(name) == pytest.approx(10 ** (row["gain_db"] / 20))
