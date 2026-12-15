//! Room acoustics on the GPU, each kernel with an f64 CPU reference (docs/rooms/ROOM_LOOP_PLAN.md
//! R9-R11; the project's first GPU code, wgpu, so it runs on any vendor and in the native
//! app later):
//!
//! - `rays`: ray tracing for the room's energy decay and the energy at each mic (the port of
//!   `tutti.rooms.polyroom.ray_decay`);
//! - `spectra`: the image sources' spectra (the early part of
//!   `tutti.rooms.shoebox.responses`);
//! - `fdtd`: the wave solver below a crossover (R10).
//!
//! And, on the CPU's cores alone, the big room's field (`tutti.rooms.field`, Tutti's own:
//! docs/rooms/ROOM_PLAN.md), each with its Python loop kept as the reference and fed numpy's
//! own random draws, so the two agree by their arithmetic, not by their statistics:
//!
//! - `field`: its rays (the bounce loop of `tutti.rooms.field.trace`);
//! - `tail`: its tail at the microphones (the loop of `tutti.rooms.shoebox._traced_tail`).
//!
//! Python reaches it as the module `roomsim` (feature "python", built by maturin like
//! circuitsim) through `tutti.rooms.gpu`, which picks the GPU or the CPU reference.

pub mod fdtd;
pub mod field;
pub mod gpu;
pub mod rays;
pub mod spectra;
pub mod tail;

#[cfg(feature = "python")]
mod python;

pub const VERSION: &str = env!("CARGO_PKG_VERSION");
/// A hash of the crate's sources and shaders at build time (build.rs).
pub const SOURCE_HASH: &str = env!("ROOMSIM_SOURCE_HASH");
