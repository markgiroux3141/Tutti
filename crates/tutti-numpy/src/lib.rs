//! numpy in Rust for the players, shared by the strings and the winds (docs/woodwind/
//! WINDS_RUST_PLAN.md decision 4: one copy, moved here from `tutti-strings` for WR3):
//!
//! - [`random`]: numpy's `default_rng` (SeedSequence, PCG64, the ziggurat normal) ported exactly,
//!   for the players' draws ([`ziggurat`]: numpy's tables);
//! - [`np`]: the numpy, scipy and Python arithmetic the players use, giving the same doubles.

pub mod np;
pub mod random;
pub mod ziggurat;
