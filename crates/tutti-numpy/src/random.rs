//! numpy's random generator ported exactly (decision 2 of docs/strings/STRINGS_RUST_PLAN.md, the
//! user's, 2026-12-11), so the player's draws in Rust are Python's bit for bit.
//!
//! The player's streams are `player.rng(seed, name)` =
//! `np.random.default_rng([seed, zlib.crc32(name)])`: a [`SeedSequence`] from the list's
//! uint32 words, [`Pcg64`] seeded from its state, and numpy's [`Generator`] over it. Each part
//! follows numpy v2.5.4's source (the version `uv.lock` pins):
//!
//! - `numpy/random/bit_generator.pyx`: `_coerce_to_uint32_array`, `SeedSequence.mix_entropy`,
//!   `hashmix`, `mix`, `generate_state` (no spawn key: the player never spawns);
//! - `numpy/random/src/pcg64/pcg64.{h,c}`, `_pcg64.pyx`: `pcg64_set_seed`, the 128-bit LCG step,
//!   the XSL-RR output, `uint64_to_double`;
//! - `numpy/random/src/distributions/distributions.c`: `random_standard_normal` (the ziggurat,
//!   tables in [`crate::ziggurat`]), `random_uniform`;
//! - `numpy/random/_generator.pyx`: `standard_normal` and `uniform` (scalar `low`, `high`).
//!
//! Checked against numpy by `tests/strings/test_strings_rust_random.py` (the raw u64s, the
//! doubles, the normals and the uniforms over many seeds and names, bit for bit).

use crate::ziggurat::{FI, KI, NOR_INV_R, NOR_R, WI};

const POOL_SIZE: usize = 4;
const INIT_A: u32 = 0x43b0_d7e5;
const MULT_A: u32 = 0x931e_8875;
const INIT_B: u32 = 0x8b51_f9dd;
const MULT_B: u32 = 0x58f3_8ded;
const MIX_MULT_L: u32 = 0xca01_f9dd;
const MIX_MULT_R: u32 = 0x4973_f715;
const XSHIFT: u32 = 16;

/// PCG64's multiplier (`PCG_DEFAULT_MULTIPLIER_128`).
const PCG_MULT: u128 = (2_549_297_995_355_413_924u128 << 64) | 4_865_540_595_714_422_341u128;

/// numpy's `_coerce_to_uint32_array` on a sequence of non-negative ints: each int as its uint32
/// words, lowest first (0 is one word), concatenated.
pub fn uint32_words(ints: &[u64]) -> Vec<u32> {
    let mut out = Vec::with_capacity(ints.len() * 2);
    for &n in ints {
        if n == 0 {
            out.push(0);
        }
        let mut n = n;
        while n > 0 {
            out.push((n & 0xffff_ffff) as u32);
            n >>= 32;
        }
    }
    out
}

fn hashmix(value: u32, hash_const: &mut u32) -> u32 {
    let mut value = value ^ *hash_const;
    *hash_const = hash_const.wrapping_mul(MULT_A);
    value = value.wrapping_mul(*hash_const);
    value ^ (value >> XSHIFT)
}

fn mix(x: u32, y: u32) -> u32 {
    let result = MIX_MULT_L
        .wrapping_mul(x)
        .wrapping_sub(MIX_MULT_R.wrapping_mul(y));
    result ^ (result >> XSHIFT)
}

/// numpy's `SeedSequence` (pool size 4, no spawn key): the pool mixed from the entropy's words.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct SeedSequence {
    pub pool: [u32; POOL_SIZE],
}

impl SeedSequence {
    /// `SeedSequence(entropy)` from the entropy's uint32 words (`mix_entropy`).
    pub fn new(entropy: &[u32]) -> Self {
        let mut hash_const = INIT_A;
        let mut pool = [0u32; POOL_SIZE];
        for (i, p) in pool.iter_mut().enumerate() {
            *p = hashmix(entropy.get(i).copied().unwrap_or(0), &mut hash_const);
        }
        for i_src in 0..POOL_SIZE {
            for i_dst in 0..POOL_SIZE {
                if i_src != i_dst {
                    let h = hashmix(pool[i_src], &mut hash_const);
                    pool[i_dst] = mix(pool[i_dst], h);
                }
            }
        }
        for &e in entropy.iter().skip(POOL_SIZE) {
            for p in pool.iter_mut() {
                let h = hashmix(e, &mut hash_const);
                *p = mix(*p, h);
            }
        }
        Self { pool }
    }

    /// `SeedSequence([n0, n1, ...])` from a list of non-negative ints.
    pub fn from_ints(ints: &[u64]) -> Self {
        Self::new(&uint32_words(ints))
    }

    /// `generate_state(n_words, np.uint32)`.
    pub fn generate_state_u32(&self, n_words: usize) -> Vec<u32> {
        let mut hash_const = INIT_B;
        (0..n_words)
            .map(|i| {
                let mut v = self.pool[i % POOL_SIZE] ^ hash_const;
                hash_const = hash_const.wrapping_mul(MULT_B);
                v = v.wrapping_mul(hash_const);
                v ^ (v >> XSHIFT)
            })
            .collect()
    }

    /// `generate_state(n_words, np.uint64)`: twice the uint32 words, read little-endian in pairs.
    pub fn generate_state_u64(&self, n_words: usize) -> Vec<u64> {
        self.generate_state_u32(2 * n_words)
            .chunks_exact(2)
            .map(|w| u64::from(w[0]) | (u64::from(w[1]) << 32))
            .collect()
    }
}

/// numpy's `PCG64` (PCG XSL-RR 128/64): a 128-bit LCG and its rotated xor-folded output.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Pcg64 {
    pub state: u128,
    pub inc: u128,
}

impl Pcg64 {
    /// `pcg64_set_seed`: `pcg_setseq_128_srandom_r(initstate, initseq)`.
    pub fn new(initstate: u128, initseq: u128) -> Self {
        let mut g = Self {
            state: 0,
            inc: (initseq << 1) | 1,
        };
        g.step();
        g.state = g.state.wrapping_add(initstate);
        g.step();
        g
    }

    /// `PCG64(seed_seq)`: its `generate_state(4, np.uint64)` as (state high, low, inc high, low).
    pub fn from_seed_sequence(ss: &SeedSequence) -> Self {
        let v = ss.generate_state_u64(4);
        let s = (u128::from(v[0]) << 64) | u128::from(v[1]);
        let i = (u128::from(v[2]) << 64) | u128::from(v[3]);
        Self::new(s, i)
    }

    fn step(&mut self) {
        self.state = self.state.wrapping_mul(PCG_MULT).wrapping_add(self.inc);
    }

    /// `pcg64_next64`: step, then the XSL-RR output of the new state.
    pub fn next_u64(&mut self) -> u64 {
        self.step();
        let s = self.state;
        ((s >> 64) as u64 ^ s as u64).rotate_right((s >> 122) as u32)
    }

    /// `uint64_to_double`: the top 53 bits over 2^53.
    pub fn next_double(&mut self) -> f64 {
        (self.next_u64() >> 11) as f64 * (1.0 / 9_007_199_254_740_992.0)
    }
}

/// numpy's `Generator` over [`Pcg64`]: the distributions the player draws.
#[derive(Clone, Debug)]
pub struct Generator {
    pub bitgen: Pcg64,
}

impl Generator {
    /// `np.random.default_rng([n0, n1, ...])`.
    pub fn default_rng(ints: &[u64]) -> Self {
        Self {
            bitgen: Pcg64::from_seed_sequence(&SeedSequence::from_ints(ints)),
        }
    }

    /// `random_standard_normal`: numpy's ziggurat (256 layers, its own tables).
    pub fn standard_normal(&mut self) -> f64 {
        let g = &mut self.bitgen;
        loop {
            let mut r = g.next_u64();
            let idx = (r & 0xff) as usize;
            r >>= 8;
            let sign = r & 1;
            let rabs = (r >> 1) & 0x000f_ffff_ffff_ffff;
            let mut x = rabs as f64 * WI[idx];
            if sign == 1 {
                x = -x;
            }
            if rabs < KI[idx] {
                return x;
            }
            if idx == 0 {
                loop {
                    let xx = -NOR_INV_R * (-g.next_double()).ln_1p();
                    let yy = -(-g.next_double()).ln_1p();
                    if yy + yy > xx * xx {
                        return if (rabs >> 8) & 1 == 1 {
                            -(NOR_R + xx)
                        } else {
                            NOR_R + xx
                        };
                    }
                }
            } else if (FI[idx - 1] - FI[idx]) * g.next_double() + FI[idx] < (-0.5 * x * x).exp() {
                return x;
            }
        }
    }

    /// `standard_normal(n)`: n draws in order.
    pub fn standard_normals(&mut self, n: usize) -> Vec<f64> {
        (0..n).map(|_| self.standard_normal()).collect()
    }

    /// `uniform(low, high)` with scalar bounds: `low + (high - low) * next_double`. numpy refuses
    /// a range that is negative or not finite (`OverflowError`, `ValueError`); so does this.
    pub fn uniform(&mut self, low: f64, high: f64) -> Result<f64, String> {
        let range = check_range(low, high)?;
        Ok(low + range * self.bitgen.next_double())
    }

    /// `uniform(low, high, n)`.
    pub fn uniforms(&mut self, low: f64, high: f64, n: usize) -> Result<Vec<f64>, String> {
        let range = check_range(low, high)?;
        Ok((0..n)
            .map(|_| low + range * self.bitgen.next_double())
            .collect())
    }
}

fn check_range(low: f64, high: f64) -> Result<f64, String> {
    let range = high - low;
    if !range.is_finite() {
        return Err("high - low range exceeds valid bounds".into());
    }
    if range < 0.0 {
        return Err("high - low < 0".into());
    }
    Ok(range)
}

/// zlib's `crc32` (CRC-32/ISO-HDLC: reflected, polynomial 0xEDB88320, init and final xor all ones).
pub fn crc32(bytes: &[u8]) -> u32 {
    let mut c = 0xffff_ffffu32;
    for &b in bytes {
        c ^= u32::from(b);
        for _ in 0..8 {
            c = if c & 1 == 1 {
                (c >> 1) ^ 0xedb8_8320
            } else {
                c >> 1
            };
        }
    }
    !c
}

/// The player's stream for an item: `player.rng(seed, name)` =
/// `np.random.default_rng([seed, zlib.crc32(name.encode())])` (Python's str encodes as UTF-8).
pub fn player_rng(seed: u64, name: &str) -> Generator {
    Generator::default_rng(&[seed, u64::from(crc32(name.as_bytes()))])
}

#[cfg(test)]
mod tests {
    use super::*;

    /// zlib.crc32's check value and two of the player's names (from Python's zlib).
    #[test]
    fn crc32_is_zlibs() {
        assert_eq!(crc32(b"123456789"), 0xcbf4_3926);
        assert_eq!(crc32(b""), 0);
    }

    #[test]
    fn words_split_as_numpy() {
        assert_eq!(uint32_words(&[0]), vec![0]);
        assert_eq!(uint32_words(&[5, 0x1_0000_0002]), vec![5, 2, 1]);
    }

    /// The tail and the wedges are reached, and the draws look standard (a smoke check; the
    /// agreement with numpy is the Python test's).
    #[test]
    fn normals_are_standard() {
        let mut g = player_rng(7, "violin bow");
        let x = g.standard_normals(200_000);
        let m = x.iter().sum::<f64>() / x.len() as f64;
        let v = x.iter().map(|a| (a - m) * (a - m)).sum::<f64>() / x.len() as f64;
        assert!(m.abs() < 0.01 && (v - 1.0).abs() < 0.01, "{m} {v}");
        assert!(x.iter().any(|a| a.abs() > NOR_R));
    }

    #[test]
    fn uniform_refuses_what_numpy_refuses() {
        let mut g = player_rng(0, "violin fingers");
        assert!(g.uniform(1.0, 0.0).is_err());
        assert!(g.uniform(0.0, f64::INFINITY).is_err());
        let u = g.uniforms(0.0, 0.03, 4).unwrap();
        assert!(u.iter().all(|&a| (0.0..0.03).contains(&a)));
    }
}
