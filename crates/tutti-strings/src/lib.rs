//! The bowed strings (violin, viola, cello, bass) in Rust: docs/strings/STRINGS_RUST_PLAN.md.
//!
//! The four instruments share every mechanism and differ in data, so the crate is organised by
//! component, not by instrument:
//!
//! - [`num`]: numpy's summation order, sparse operators;
//! - [`grid`]: the stiff lossy string's grid (Bilbao), its state, the contacts' spreading vectors;
//! - [`body`]: the body's exact diagonal step; [`modal`]: the body built from its modes and
//!   diagonalized (faer);
//! - [`friction`]: the rosin's curve, Coulomb's, the thermal law;
//! - [`bow`]: the point bow, the ribbon, the bow's bounce, inertia and modes;
//! - [`finger`]: the stopping fingers; [`pluck`]: the plucking fingers;
//! - [`pad`]: the stopping finger as a body (the pulp, the board under it, the grip) and the
//!   strings' stretch (docs/strings/FINGER_PLAN.md);
//! - [`strike`]: struck sticks (col legno battuto); [`board`]: the fingerboard (snap pizzicato);
//! - [`engine`]: the time loop over them (the port of `tutti/strings/violin/engine.py`'s
//!   `simulate`, checked against it by `tests/strings/test_bowed_rust.py`);
//! - [`spec`]: an instrument as data, and the engine's model built from it for a take;
//! - [`take`]: a take's glue between the player and the engine (the bodies' steps kept, the
//!   pads' controls, the run), shared by the Python binding and the Rust-only render;
//! - [`random`]: numpy's `default_rng` (SeedSequence, PCG64, the ziggurat normal) ported
//!   exactly, for the player's draws ([`ziggurat`]: numpy's tables); since WR3 the shared
//!   crate `tutti-numpy`'s, re-exported (docs/woodwind/WINDS_RUST_PLAN.md decision 4).
//! - [`player`]: the player (`player.perform` and the instruments' `perform_plan`), its
//!   instrument as data (`config/strings/<instrument>/player.json`).

pub mod board;
pub mod body;
pub mod bow;
pub mod engine;
pub mod finger;
pub mod friction;
pub mod grid;
pub mod modal;
pub mod num;
pub mod pad;
pub mod player;
pub mod pluck;
pub use tutti_numpy::random;
pub mod spec;
pub mod strike;
pub mod take;
pub use tutti_numpy::ziggurat;
