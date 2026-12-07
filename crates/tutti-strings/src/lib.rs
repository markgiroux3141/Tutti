//! The strings' engines, each the port of a Python reference in `tutti/strings/` checked
//! against it by the Python tests (`tests/strings/test_bowed_rust.py`).
//!
//! - [`bowed`]: the violin family's coupled strings, bow, fingers and body
//!   (`tutti/strings/violin/engine.py`'s `simulate`).

pub mod bowed;
