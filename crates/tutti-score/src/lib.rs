//! Tutti's score format (docs/orchestration/SCORE_FORMAT.md): the contract between the
//! composition app, the planners and the players.
//!
//! - `ast`: the stored model (the written layer and the edits), serde for the JSON interchange;
//! - `parse` / `format`: the text form (today's LilyPond subset plus the extended layer), a
//!   round trip;
//! - `unfold`: the played view (positions, bars, addresses, edits on their notes);
//! - `vocab`: the terms, their layers and print forms;
//! - `manifest`: what an instrument plays, bounding the extended layer;
//! - `fill`: the defaults step (a style's rules where the score is silent), no planners;
//! - `print`: the printable projection (what a conventional score can show).

pub mod ast;
pub mod fill;
pub mod format;
pub mod manifest;
pub mod parse;
pub mod pitch;
pub mod print;
pub mod rational;
pub mod unfold;
pub mod vocab;

pub use ast::{Doc, FORMAT};
pub use format::format;
pub use parse::{ParseError, parse};
pub use rational::Q;
