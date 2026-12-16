//! The woodwinds' engines, each the port of a Python reference in `tutti/woodwind/` checked
//! against it by the Python tests (`tests/woodwind/test_reed_rust.py`, `test_flute_rust.py`).
//!
//! - [`reeds`]: the single reed on `air.py`'s bore (with its optional vocal tract) and the
//!   double reed on `double_reed.py`'s;
//! - [`flute`]: the air jet on `jet.py`'s bore;
//! - [`shell`]: the bassoon's deep reed (`depth/shell_reed.py`'s reduced blades, with the lip's
//!   pad) on `bassoon_reed.py`'s tube, checked by `tests/woodwind/test_shell_rust.py`;
//! - [`spec`]: a wind as frozen data and its take, [`radiate`]: its sound from the tube's
//!   sources, abeam and toward every side (docs/woodwind/WINDS_RUST_PLAN.md; checked by
//!   `tests/woodwind/test_winds_rust.py`);
//! - [`player`]: the clarinet's player (`clarinet_player.controls` over `clarinet.perform` over
//!   `air.perform`) as frozen data, to the bit (docs/woodwind/WINDS_RUST_PLAN.md WR3; checked by
//!   `tests/woodwind/test_clarinet_player_rust.py`).

pub mod flute;
pub mod player;
pub mod radiate;
pub mod reeds;
pub mod shell;
pub mod spec;
