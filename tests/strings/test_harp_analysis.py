"""The harp analyser (tutti/strings/harp/analysis.py) on synthetic notes with known values, dry and
through a synthetic room: the accuracy reports/strings/harp/reference/README.md states."""

import math

import numpy as np
import pytest

from tutti.strings.harp import analysis as an

FS = 48_000.0


def _parts(f1, b, n_max, beta):
    out = []
    for n in range(1, n_max + 1):
        fn = n * f1 * math.sqrt(1 + b * n * n)
        lvl = 20 * math.log10(max(abs(math.sin(n * math.pi * beta)), 1e-3) / n)
        sigma = 0.15 + 0.6 * (fn / 1000) ** 0.7
        kw = {}
        if n == 1:
            kw = dict(beat_df_hz=1.3, beat_ratio=0.4)
        if n == 2:
            kw = dict(sigma2=sigma / 4, mix2=0.3)  # bends at ~1.1 / sigma
        out.append(an.SynthPartial(n, lvl, sigma, **kw))
    return out


@pytest.fixture(scope="module")
def e3():
    parts = _parts(164.8, 3e-5, 25, 0.385)
    x = an.synth_note(164.8, 3e-5, parts, FS, seconds=6.0, glide_cents=8.0, noise_db=-110)
    return parts, x


def test_dry_note(e3):
    parts, x = e3
    note = an.analyse(x, FS, 166.0)
    got = note.by_n()
    assert abs(1200 * math.log2(note.f1_hz / 164.8)) < 1.0
    assert len(got) == len(parts)
    assert note.beta == pytest.approx(0.385, abs=0.01)
    for p in parts[2:]:
        q = got[p.n]
        assert q.sigma == pytest.approx(p.sigma, rel=0.01)
        assert q.level0_db == pytest.approx(p.level_db, abs=0.5)
    # the beat on partial 1: 1.3 Hz, 20 log(1.4 / 0.6) = 7.4 dB peak to peak
    assert got[1].beat_hz == pytest.approx(1.3, abs=0.05)
    assert got[1].beat_db == pytest.approx(7.4, abs=1.5)
    assert got[2].double
    assert not any(got[n].double for n in range(3, 10))
    # the glide: 8 c exp(-t / 0.15 s), read over 30-130 ms against late: 8 x 0.6 = 4.8 c
    for n in (2, 3, 4):
        assert got[n].glide_cents == pytest.approx(4.8, abs=0.5)


def test_bass_inharmonicity():
    f1, b = 30.9, 4e-4
    parts = _parts(f1, b, 30, 0.33)
    x = an.synth_note(f1, b, parts, FS, seconds=6.0, noise_db=-110)
    note = an.analyse(x, FS, f1 * 1.02)
    assert note.b == pytest.approx(b, rel=0.05)
    assert len(note.partials) >= 24  # the comb's nulls (n = 3, 6, 9 at beta 0.33) may drop out


def test_room_bias(e3):
    """Through a room (T60 0.6 s): decays and the plucking position hold, onset levels scatter."""
    parts, x = e3
    y = an.convolve(x, an.synth_room(0.6, FS, seed=1))
    note = an.analyse(y, FS, 166.0)
    got = note.by_n()
    sig = np.array([got[p.n].sigma / p.sigma - 1 for p in parts[2:] if p.n in got])
    assert np.percentile(np.abs(sig), 90) < 0.08
    assert note.beta == pytest.approx(0.385, abs=0.01)
    err = np.array([got[p.n].onset_db - p.level_db for p in parts if p.n in got])
    assert np.percentile(np.abs(err - np.median(err)), 90) > 3.0  # the room's ripple is real


def test_channels_in_energy():
    """Two microphones in antiphase on a partial: an energy average keeps it, a sum would not."""
    parts = [an.SynthPartial(1, 0.0, 1.0), an.SynthPartial(2, -6.0, 1.5)]
    x = an.synth_note(220.0, 0.0, parts, FS, seconds=2.0, noise_db=-120)
    note = an.analyse(np.stack([x, -x]), FS, 220.0)
    assert note.by_n()[1].level0_db == pytest.approx(0.0, abs=0.5)
