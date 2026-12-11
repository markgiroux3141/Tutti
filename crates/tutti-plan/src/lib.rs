//! The players' planners as note-based services (docs/strings/STRINGS_RUST_PLAN.md SR7,
//! docs/orchestration/SCORE_FORMAT.md "Pins and planners").
//!
//! - [`fingering`]: where each note is played (`fingering.py`'s Viterbi), pins, reasons;
//! - [`bowing`]: the bow's direction per stroke and the slurs divided (`bowing.py`);
//! - [`vibrato`]: each note's rate and swing by a player's rules, the open pitches stopped to
//!   vibrate, the molto / non marks (`vibrato_rules.py`'s rules);
//! - [`timing`]: each note's onset and end by a player's rubato rules and a random part
//!   (`timing_rules.py`'s rules);
//! - [`gestures`]: each bow start's `attack_x`, a drift of a measured spread around the
//!   player's own rule (docs/strings/GESTURES_PLAN.md);
//! - [`service`]: them over fill's interpreted part, writing `planned` fields.
//!
//! The crate stays out of `tutti_engines` (the user's call for the
//! score crate, 2026-12-11), so its edits move no engine-hash cache; Python's agreement tests
//! reach it through the `tutti-plan` command line.

pub mod bowing;
pub mod fingering;
pub mod gestures;
pub mod service;
pub mod timing;
pub mod vibrato;
