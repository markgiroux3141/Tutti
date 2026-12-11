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
//! - [`strike`]: struck sticks (col legno battuto); [`board`]: the fingerboard (snap pizzicato);
//! - [`engine`]: the time loop over them (the port of `tutti/strings/violin/engine.py`'s
//!   `simulate`, checked against it by `tests/strings/test_bowed_rust.py`);
//! - [`spec`]: an instrument as data, and the engine's model built from it for a take.

pub mod board;
pub mod body;
pub mod bow;
pub mod engine;
pub mod finger;
pub mod friction;
pub mod grid;
pub mod modal;
pub mod num;
pub mod pluck;
pub mod spec;
pub mod strike;
