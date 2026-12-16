//! Embeds a hash of what makes a take's sound beside its request (the strings' player and
//! engine, the take's own glue and resampler) as `TUTTI_TAKE_HASH`: a cached take is kept only
//! while this holds (`render::key`).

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
    paths.sort();
    // FNV-1a, 64 bits, over each file's bytes without carriage returns
    let mut h: u64 = 0xcbf29ce484222325;
    for p in &paths {
        println!("cargo:rerun-if-changed={}", p.display());
        let bytes = std::fs::read(p).unwrap_or_default();
        for b in bytes.into_iter().filter(|b| *b != b'\r') {
            h ^= b as u64;
            h = h.wrapping_mul(0x100000001b3);
        }
        h ^= 0xff;
        h = h.wrapping_mul(0x100000001b3);
    }
    println!("cargo:rerun-if-changed={}", strings.join("src").display());
    println!("cargo:rerun-if-changed={}", numpy.join("src").display());
    println!("cargo:rustc-env=TUTTI_TAKE_HASH={h:016x}");
}
