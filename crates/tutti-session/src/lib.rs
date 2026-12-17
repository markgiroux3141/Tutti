//! The composer's session (docs/orchestration/COMPOSER_APP.md): a score opened, viewed, edited
//! and rendered, in Rust with no window and no Python.
//!
//! - [`library`]: what a session reads from `config/` (manifests, frozen players and engines,
//!   styles);
//! - [`session`]: the score held, its undo, the take's knobs, and the view the window draws;
//! - [`lower`]: a planned part to the player's `Request` (STRINGS_RUST_PLAN.md SR8);
//! - [`take`]: a `Request` to sound (the player, the engine, 48 kHz at -20 LUFS);
//! - [`lower_wind`], [`wind`]: the same for a wind (its player's line; WINDS_RUST_PLAN.md WR4);
//! - [`lower_harp`], [`harp`]: the same for the harp (the harpist's notes and pedals;
//!   docs/strings/HARP_RUST_PLAN.md HR4);
//! - [`dsp`]: the resampler, the loudness meter and the WAV writer the take needs;
//! - [`rehearse`]: a passage's starts from rest tried a few ways and the best kept as pins
//!   (docs/strings/BOWING_RANGE_PLAN.md "The rehearsal").
//!
//! Like the score and planner crates it stays out of `tutti_engines`: its edits move no
//! engine-hash cache.

pub mod dsp;
pub mod edit;
pub mod harp;
pub mod library;
pub mod lower;
pub mod lower_harp;
pub mod lower_wind;
pub mod rehearse;
pub mod render;
pub mod session;
pub mod take;
pub mod wind;

pub use library::Library;
pub use session::{Knobs, Session, View};
