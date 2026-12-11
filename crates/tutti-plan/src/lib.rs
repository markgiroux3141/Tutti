//! The players' planners as note-based services (docs/strings/STRINGS_RUST_PLAN.md SR7,
//! docs/orchestration/SCORE_FORMAT.md "Pins and planners").
//!
//! - [`fingering`]: where each note is played (`fingering.py`'s Viterbi), pins, reasons;
//! - [`bowing`]: the bow's direction per stroke and the slurs divided (`bowing.py`);
//! - [`service`]: both over fill's interpreted part, writing `planned` fields.
//!
//! Vibrato and timing follow. The crate stays out of `tutti_engines` (the user's call for the
//! score crate, 2026-12-11), so its edits move no engine-hash cache; Python's agreement tests
//! reach it through the `tutti-plan` command line.

pub mod bowing;
pub mod fingering;
pub mod service;
