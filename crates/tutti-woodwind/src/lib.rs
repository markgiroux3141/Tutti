//! The woodwinds' engines, each the port of a Python reference in `tutti/woodwind/` checked
//! against it by the Python tests (`tests/woodwind/test_reed_rust.py`, `test_flute_rust.py`).
//!
//! - [`reeds`]: the single reed on `air.py`'s bore (with its optional vocal tract) and the
//!   double reed on `double_reed.py`'s;
//! - [`flute`]: the air jet on `jet.py`'s bore.

pub mod flute;
pub mod reeds;
