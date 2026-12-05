//! Resolved physics behind the instruments' lumped models, for studies, never in an instrument's
//! loop (docs/woodwind/REED_MOUTH_DEEP_PLAN.md). Each kernel is the port of a Python reference,
//! checked against it by the Python tests (`tests/woodwind/test_reed_deep.py`).
//!
//! - [`flow2d`]: 2D compressible Navier-Stokes through the double reed's slit
//!   (`tutti/woodwind/depth/flow2d.py`).

pub mod flow2d;
