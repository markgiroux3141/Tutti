//! The player (`tutti.strings.violin.player`) in Rust: key events -> the bow's and the left hand's
//! controls, bit for bit with Python's (STRINGS_RUST_PLAN.md SR6). The player is data
//! ([`profile::PlayerProfile`], one resolved `player.json` per instrument); its parts follow
//! `player.py`'s: the hand's places ([`hand`]), the bow's numbers ([`dynamics`]), the controls'
//! tracks ([`track`]), the random parts ([`noise`]) and `perform` ([`perform`]). [`npy`] is the
//! numpy arithmetic they need, to the bit.

pub mod dynamics;
pub mod hand;
pub mod noise;
pub mod npy;
pub mod perform;
pub mod profile;
pub mod shapes;
pub mod strokes;
pub mod track;
