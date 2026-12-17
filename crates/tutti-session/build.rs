//! Embeds a hash of what makes a take's sound beside its request (the strings' player and
//! engine, the take's own glue and resampler) as `TUTTI_TAKE_HASH`, a wind's as
//! `TUTTI_WIND_HASH` and the harp's as `TUTTI_HARP_HASH`: a cached take is kept only while its family's holds (`render::key`).

use std::path::{Path, PathBuf};

fn files(dir: &Path, out: &mut Vec<PathBuf>) {
    let Ok(rd) = std::fs::read_dir(dir) else {
        return;
    };
    for e in rd.flatten() {
        let p = e.path();
        if p.is_dir() {
            files(&p, out);
        } else if p.extension().is_some_and(|x| x == "rs") {
            out.push(p);
        }
    }
}

/// FNV-1a, 64 bits, over each file's bytes without carriage returns (each file's end marked).
fn hash(paths: &mut [PathBuf]) -> u64 {
    paths.sort();
    let mut h: u64 = 0xcbf29ce484222325;
    for p in paths.iter() {
        println!("cargo:rerun-if-changed={}", p.display());
        let bytes = std::fs::read(p).unwrap_or_default();
        for b in bytes.into_iter().filter(|b| *b != b'\r') {
            h ^= b as u64;
            h = h.wrapping_mul(0x100000001b3);
        }
        h ^= 0xff;
        h = h.wrapping_mul(0x100000001b3);
    }
    h
}

fn main() {
    let here = PathBuf::from(std::env::var("CARGO_MANIFEST_DIR").expect("manifest dir"));
    let mut paths = vec![
        here.join("src").join("take.rs"),
        here.join("src").join("dsp.rs"),
    ];
    let strings = here.join("..").join("tutti-strings");
    paths.push(strings.join("Cargo.toml"));
    files(&strings.join("src"), &mut paths);
    // numpy's generator and arithmetic, the strings' since WR3 (docs/woodwind/WINDS_RUST_PLAN.md)
    let numpy = here.join("..").join("tutti-numpy");
    paths.push(numpy.join("Cargo.toml"));
    files(&numpy.join("src"), &mut paths);
    let h = hash(&mut paths);
    println!("cargo:rerun-if-changed={}", strings.join("src").display());
    println!("cargo:rerun-if-changed={}", numpy.join("src").display());
    println!("cargo:rustc-env=TUTTI_TAKE_HASH={h:016x}");

    // a wind's take (WINDS_RUST_PLAN.md WR4): its player and engine, the take's own glue and
    // the resampler; its own key, so neither family's pieces move with the other's edits
    let mut paths = vec![
        here.join("src").join("wind.rs"),
        here.join("src").join("dsp.rs"),
    ];
    let winds = here.join("..").join("tutti-woodwind");
    paths.push(winds.join("Cargo.toml"));
    files(&winds.join("src"), &mut paths);
    paths.push(numpy.join("Cargo.toml"));
    files(&numpy.join("src"), &mut paths);
    let h = hash(&mut paths);
    println!("cargo:rerun-if-changed={}", winds.join("src").display());
    println!("cargo:rustc-env=TUTTI_WIND_HASH={h:016x}");

    // the harp's take (docs/strings/HARP_RUST_PLAN.md HR4): its player and engine, the take's
    // glue; its own key
    let mut paths = vec![
        here.join("src").join("harp.rs"),
        here.join("src").join("dsp.rs"),
    ];
    let harp = here.join("..").join("tutti-harp");
    paths.push(harp.join("Cargo.toml"));
    files(&harp.join("src"), &mut paths);
    paths.push(numpy.join("Cargo.toml"));
    files(&numpy.join("src"), &mut paths);
    let h = hash(&mut paths);
    println!("cargo:rerun-if-changed={}", harp.join("src").display());
    println!("cargo:rustc-env=TUTTI_HARP_HASH={h:016x}");
}
