"""numpy's random generator ported to Rust (crates/tutti-numpy/src/random.rs, shared since WR3;
docs/strings/STRINGS_RUST_PLAN.md SR6, the user's decision 2): ``np.random.default_rng(ints)`` and
the player's ``player.rng(seed, name)`` against numpy, bit for bit. The seed sequence's pool and
state, PCG64's seeded state, its raw u64s and doubles, the ziggurat's normals (its wedges and tail
included) and the uniforms, alone and interleaved as the player draws them."""

from __future__ import annotations

import zlib

import numpy as np
import pytest

from tutti.core import engines
from tutti.strings.violin import player

# The player's streams (player.py) and timing_rules' ([seed, 20261202]), and names that test the
# encoding (Python's str -> UTF-8 bytes for zlib.crc32).
NAMES = [
    "violin fingers",
    "violin intonation",
    "violin bow",
    "violin stick",
    "violin hair",
    "violin vibrato",
    "violin vibrato cycles",
    "violin bow 3",
    "",
    "café ♩",
]
SEEDS = [0, 1, 2, 7, 42, 1234, 20261202, 2**31 - 1, 2**32 - 1, 2**32, 2**40 + 5, 2**63, 2**64 - 1]
# Entropy lists: one int, two, empty, words of zero, longer than the pool (4 words).
LISTS = [
    [0],
    [5],
    [],
    [0, 0],
    [3, 20261202],
    [2**64 - 1, 0, 7],
    [1, 2, 3, 4],
    [1, 2, 3, 4, 5],
    [9, 8, 7, 6, 5, 4, 3, 2, 1, 0],
    [2**33, 2**60 + 11, 0, 1, 2**32 - 1],
]
CASES = (
    [[s, zlib.crc32(n.encode())] for s in (0, 1, 7, 2**32 + 3) for n in NAMES]
    + [[s] for s in SEEDS]
    + LISTS
)


def _te():
    engines.check_build()
    import tutti_engines

    return tutti_engines


def _same(a: np.ndarray, b: np.ndarray) -> bool:
    """Equal bit for bit (signed zeros, NaN payloads)."""
    a, b = np.asarray(a), np.asarray(b)
    return (
        a.shape == b.shape
        and a.dtype == b.dtype
        and np.array_equal(a.view(np.uint64), b.view(np.uint64))
    )


@pytest.mark.parametrize("ints", CASES, ids=str)
def test_the_seed_sequence_and_pcg64_state(ints) -> None:
    te = _te()
    ss = np.random.SeedSequence(ints)
    pool, words, state = te.strings_rng_seed(ints)
    assert pool == [int(w) for w in ss.pool]
    assert words == [int(w) for w in ss.generate_state(4, np.uint64)]
    st = np.random.PCG64(ss).state["state"]
    assert (state[0] << 64 | state[1], state[2] << 64 | state[3]) == (st["state"], st["inc"])


@pytest.mark.parametrize("ints", CASES, ids=str)
def test_the_raw_u64s_doubles_and_normals(ints) -> None:
    te = _te()
    raw = np.random.default_rng(ints).bit_generator.random_raw(2000)
    assert _same(te.strings_rng_u64(ints, 2000), raw)
    g = np.random.default_rng(ints)
    want = np.concatenate([g.random(1000), g.standard_normal(20_000), [g.standard_normal()]])
    got = te.strings_rng_draws(
        ints, [("double", 1000, 0.0, 0.0), ("normal", 20_000, 0.0, 0.0), ("normal", 1, 0.0, 0.0)]
    )
    assert _same(got, want)


def test_the_normals_tail_and_wedges() -> None:
    """Four million normals over 40 streams: every layer of the ziggurat, its wedges (the 0.7 % that
    draw a second double) and the tail beyond r = 3.654 (~1 in 4000)."""
    te = _te()
    tail = 0
    for s in range(40):
        want = np.random.default_rng([s, 99]).standard_normal(100_000)
        got = te.strings_rng_draws([s, 99], [("normal", 100_000, 0.0, 0.0)])
        assert _same(got, want), s
        tail += int(np.sum(np.abs(want) > 3.6541528853610088))
    assert tail > 500


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("seed", [0, 3, 2**32 + 1])
def test_the_players_streams(seed: int, name: str) -> None:
    """``player.rng(seed, name)`` as the player draws: the fingers' uniform biases then scalar
    normals, the vibrato's arrays, interleaved on one stream."""
    te = _te()
    g = player.rng(seed, name)
    want = np.concatenate(
        [
            g.uniform(0.0, 0.03, 4),
            [g.standard_normal() for _ in range(50)],
            g.uniform(-1.5, 2.25, 7),
            g.standard_normal(333),
            [g.uniform(0.25, 0.25)],
            g.random(3),
        ]
    )
    ops = [
        ("uniform", 4, 0.0, 0.03),
        *[("normal", 1, 0.0, 0.0)] * 50,
        ("uniform", 7, -1.5, 2.25),
        ("normal", 333, 0.0, 0.0),
        ("uniform", 1, 0.25, 0.25),
        ("double", 3, 0.0, 0.0),
    ]
    assert _same(te.strings_rng_draws([seed], ops, name=name), want)


def test_uniform_refuses_what_numpy_refuses() -> None:
    te = _te()
    with pytest.raises(ValueError):
        np.random.default_rng(0).uniform(1.0, 0.0)
    with pytest.raises(ValueError):
        te.strings_rng_draws([0], [("uniform", 1, 1.0, 0.0)])
    with pytest.raises(OverflowError):
        np.random.default_rng(0).uniform(-1e308, 1e308)
    with pytest.raises(ValueError):
        te.strings_rng_draws([0], [("uniform", 1, -1e308, 1e308)])
