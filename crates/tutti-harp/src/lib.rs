//! The concert pedal harp (docs/strings/HARP_RUST_PLAN.md HR2): the Python reference is
//! `tutti/strings/harp/` (`coupled.perform`, `finger.play`, `loud.ring`, `coupled.sound`).

// the loops follow the reference's indices (polarizations, modes, ports), which keeps them
// checkable line by line against it
#![allow(clippy::needless_range_loop)]

pub mod axial;
pub mod coupled;
pub mod expm;
pub mod finger;
pub mod loud;
pub mod perform;
pub mod player;
pub mod sound;
pub mod strings;
pub mod take;
