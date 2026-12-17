//! Embeds a hash of the engine crates' sources as `TUTTI_SOURCE_HASH`, so a build can say which
//! sources it was built from (`tutti_engines.SOURCE_HASH`); `tutti/core/engines.py` computes the
//! same from the working tree and refuses a stale build.
//!
//! FNV-1a 64 over, for each file in sorted order of its name `<crate>/<path relative to the
//! crate>` (`/` separators): the name, a 0 byte, the file's bytes, a 0 byte. Files: each crate's
//! `Cargo.toml` and `src/**/*.rs`, for the crates in `CRATES`.

use std::fs;
use std::path::{Path, PathBuf};

const CRATES: [&str; 7] = [
    "tutti-brass",
    "tutti-deep",
    "tutti-harp",
    "tutti-numpy",
    "tutti-py",
    "tutti-strings",
    "tutti-woodwind",
];

fn rust_files(dir: &Path, out: &mut Vec<PathBuf>) {
    for entry in fs::read_dir(dir).expect("read src") {
        let path = entry.expect("dir entry").path();
        if path.is_dir() {
            rust_files(&path, out);
        } else if path.extension().is_some_and(|e| e == "rs") {
            out.push(path);
        }
    }
}

fn main() {
    let here = PathBuf::from(std::env::var("CARGO_MANIFEST_DIR").expect("manifest dir"));
    let crates = here.parent().expect("crates dir").to_path_buf();
    let mut named: Vec<(String, PathBuf)> = Vec::new();
    for c in CRATES {
        let root = crates.join(c);
        let mut files = vec![root.join("Cargo.toml")];
        rust_files(&root.join("src"), &mut files);
        println!("cargo:rerun-if-changed={}", root.join("src").display());
        println!(
            "cargo:rerun-if-changed={}",
            root.join("Cargo.toml").display()
        );
        for p in files {
            let rel = p.strip_prefix(&root).expect("under the crate");
            let name = rel
                .components()
                .map(|x| x.as_os_str().to_string_lossy().into_owned())
                .collect::<Vec<_>>()
                .join("/");
            named.push((format!("{c}/{name}"), p));
        }
    }
    named.sort();
    let mut h: u64 = 0xcbf2_9ce4_8422_2325;
    let mut feed = |bytes: &[u8]| {
        for &b in bytes {
            h ^= u64::from(b);
            h = h.wrapping_mul(0x0000_0100_0000_01b3);
        }
    };
    for (name, path) in &named {
        feed(name.as_bytes());
        feed(&[0]);
        feed(&fs::read(path).expect("read source"));
        feed(&[0]);
    }
    println!("cargo:rustc-env=TUTTI_SOURCE_HASH={h:016x}");
}
