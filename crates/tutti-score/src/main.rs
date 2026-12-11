//! `tutti-score`: the score crate from the command line, JSON out (for Python's experiments and
//! the importers' proofs; the binding into `tutti_engines` is a separate step).
//!
//! ```text
//! tutti-score parts FILE
//! tutti-score parse FILE                       the stored model (JSON)
//! tutti-score format FILE                      the canonical text (FILE: .ly or .json)
//! tutti-score unfold FILE PART [--compat] [--repeats 1,0,..]
//! tutti-score fill FILE PART --style S.json [--manifest M.json] [--player P.json] [--version V]
//! tutti-score print FILE                       {"text": ..., "dropped": [...]}
//! tutti-score check FILE M.json [M.json ...]   the findings against the manifests
//! tutti-score manifest M.json                  the manifest's own problems (none: [])
//! ```
//!
//! A score `x.ly` reads its sidecar `x.edits.ly` when there is one.

use std::collections::BTreeMap;
use std::path::Path;
use std::process::ExitCode;
use tutti_score::ast::Doc;
use tutti_score::manifest::Manifest;
use tutti_score::{fill, format, manifest, parse, print, unfold};

fn read(path: &str) -> Result<String, String> {
    std::fs::read_to_string(path).map_err(|e| format!("{path}: {e}"))
}

fn load(path: &str) -> Result<Doc, String> {
    let text = read(path)?;
    if path.ends_with(".json") {
        return serde_json::from_str(&text).map_err(|e| format!("{path}: {e}"));
    }
    let mut doc = parse(&text).map_err(|e| format!("{path}:{e}"))?;
    let p = Path::new(path);
    if let Some(stem) = p.file_stem().and_then(|s| s.to_str())
        && !stem.ends_with(".edits")
    {
        let side = p.with_file_name(format!("{stem}.edits.ly"));
        if side.exists() {
            let s = side.to_string_lossy().to_string();
            let sd = parse(&read(&s)?).map_err(|e| format!("{s}:{e}"))?;
            doc.merge_sidecar(sd)?;
        }
    }
    Ok(doc)
}

fn json<T: serde::Serialize>(v: &T) -> Result<String, String> {
    serde_json::to_string(v).map_err(|e| e.to_string())
}

fn flag(args: &[String], name: &str) -> Option<String> {
    args.iter()
        .position(|a| a == name)
        .and_then(|i| args.get(i + 1).cloned())
}

/// The player's numeric constants (`player.json`'s "constants").
fn constants(path: &str) -> Result<BTreeMap<String, f64>, String> {
    let v: serde_json::Value =
        serde_json::from_str(&read(path)?).map_err(|e| format!("{path}: {e}"))?;
    let c = v
        .get("constants")
        .and_then(|c| c.as_object())
        .ok_or_else(|| format!("{path}: no constants"))?;
    Ok(c.iter()
        .filter_map(|(k, x)| x.as_f64().map(|f| (k.clone(), f)))
        .collect())
}

fn manifest_of(path: &str) -> Result<Manifest, String> {
    serde_json::from_str(&read(path)?).map_err(|e| format!("{path}: {e}"))
}

fn run(args: &[String]) -> Result<String, String> {
    let usage = "usage: tutti-score parts|parse|format|unfold|fill|print|check|manifest FILE ...";
    let cmd = args.first().ok_or(usage)?;
    let file = args.get(1).ok_or(usage)?;
    if cmd == "manifest" {
        // a manifest's own problems (terms outside the vocabulary, values the terms don't allow)
        return json(&manifest_of(file)?.validate());
    }
    let doc = load(file)?;
    match cmd.as_str() {
        "parts" => json(&doc.music().map(|(n, _)| n).collect::<Vec<_>>()),
        "parse" => json(&doc),
        "format" => Ok(format(&doc)),
        "unfold" => {
            let part = args.get(2).ok_or("unfold FILE PART")?;
            let compat = args.iter().any(|a| a == "--compat");
            let repeats: Option<Vec<bool>> =
                flag(args, "--repeats").map(|r| r.split(',').map(|x| x.trim() == "1").collect());
            json(&unfold::unfold(&doc, part, compat, repeats.as_deref())?)
        }
        "fill" => {
            let part = args.get(2).ok_or("fill FILE PART --style S.json")?;
            let sp = flag(args, "--style").ok_or("fill needs --style")?;
            let style: fill::Style =
                serde_json::from_str(&read(&sp)?).map_err(|e| format!("{sp}: {e}"))?;
            let m = flag(args, "--manifest")
                .map(|p| manifest_of(&p))
                .transpose()?;
            let c = flag(args, "--player").map(|p| constants(&p)).transpose()?;
            let version = flag(args, "--version").unwrap_or_default();
            json(&fill::fill(
                &doc,
                part,
                &style,
                &version,
                m.as_ref(),
                c.as_ref(),
            )?)
        }
        "print" => {
            let p = print::print(&doc)?;
            json(&serde_json::json!({"text": format(&p.doc), "dropped": p.dropped}))
        }
        "check" => {
            let mut ms = BTreeMap::new();
            for p in &args[2..] {
                let m = manifest_of(p)?;
                ms.insert(m.instrument.clone(), m);
            }
            json(&manifest::check(&doc, &ms))
        }
        _ => Err(usage.into()),
    }
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    match run(&args) {
        Ok(out) if out.ends_with('\n') => {
            print!("{out}");
            ExitCode::SUCCESS
        }
        Ok(out) => {
            println!("{out}");
            ExitCode::SUCCESS
        }
        Err(e) => {
            eprintln!("tutti-score: {e}");
            ExitCode::FAILURE
        }
    }
}
