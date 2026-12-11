//! `tutti-plan`: the planners from the command line, JSON out.
//!
//! ```text
//! tutti-plan part FILLED.json --profile PLAYER.json --fingering-styles F.json
//!     [--style STYLE.json] [--fingering NAME|default|player] [--bowing plan|player]
//!     [--slides style|all|none] [--silent]
//! tutti-plan batch < requests.json          the agreement tests' requests, one answer each
//! ```
//!
//! `FILLED.json` is `tutti-score fill`'s output. The planners to run default to the style's
//! `planners` setting ("player": nothing planned here, the player decides at render).
//!
//! A batch request is `{"op": ..., ...}`; each answer `{"ok": ...}` or `{"err": "..."}`:
//! - `fingering`: `profile`, `styles`, `style` (null: the file's default), `mode`, `notes`,
//!   `start` -> `{places, slides}` (`fingering.for_schedule`'s plan and slides);
//! - `repair`: `profile`, `styles`, `style`, `notes`, `places`, `k` -> a pair of places or null;
//! - `divide`: `profile`, `notes` (stroke notes), `need` -> `bowing.divide_slurs`';
//! - `bowing`: `notes` -> `{strokes, of_note, dirs}` (`schedule_strokes`, then `plan`).

use serde_json::{Value, json};
use std::collections::BTreeMap;
use std::io::Read;
use std::process::ExitCode;
use tutti_plan::bowing::{self, SNote};
use tutti_plan::fingering::{self, Note, Styles};
use tutti_plan::service::{self, Options};
use tutti_score::fill::Interpreted;
use tutti_strings::player::hand::Place;
use tutti_strings::player::profile::PlayerProfile;

fn read(path: &str) -> Result<String, String> {
    std::fs::read_to_string(path).map_err(|e| format!("{path}: {e}"))
}

fn flag(args: &[String], name: &str) -> Option<String> {
    args.iter()
        .position(|a| a == name)
        .and_then(|i| args.get(i + 1).cloned())
}

#[derive(Default)]
struct Loaded {
    profiles: BTreeMap<String, PlayerProfile>,
    styles: BTreeMap<String, Styles>,
}

impl Loaded {
    fn profile(&mut self, path: &str) -> Result<&PlayerProfile, String> {
        if !self.profiles.contains_key(path) {
            let p: PlayerProfile =
                serde_json::from_str(&read(path)?).map_err(|e| format!("{path}: {e}"))?;
            self.profiles.insert(path.into(), p);
        }
        Ok(&self.profiles[path])
    }

    fn styles(&mut self, path: &str) -> Result<&Styles, String> {
        if !self.styles.contains_key(path) {
            let s = Styles::parse(&read(path)?)?;
            self.styles.insert(path.into(), s);
        }
        Ok(&self.styles[path])
    }
}

fn field<T: serde::de::DeserializeOwned>(r: &Value, key: &str) -> Result<T, String> {
    serde_json::from_value(r.get(key).cloned().unwrap_or(Value::Null))
        .map_err(|e| format!("{key}: {e}"))
}

fn text(r: &Value, key: &str) -> Result<String, String> {
    r.get(key)
        .and_then(Value::as_str)
        .map(str::to_string)
        .ok_or_else(|| format!("no {key}"))
}

fn answer(r: &Value, ld: &mut Loaded) -> Result<Value, String> {
    let op = text(r, "op")?;
    match op.as_str() {
        "fingering" => {
            let style: Option<String> = field(r, "style")?;
            let named = ld.styles(&text(r, "styles")?)?.get(style.as_deref())?;
            let notes: Vec<Note> = field(r, "notes")?;
            let start: Option<Place> = field(r, "start")?;
            let mode = r
                .get("mode")
                .and_then(Value::as_str)
                .unwrap_or("style")
                .to_string();
            let prof = ld.profile(&text(r, "profile")?)?;
            let places = fingering::plan(prof, &notes, &named.style, start.as_ref())?;
            let slides = fingering::slide_onsets(&notes, &places, named.slides, &mode);
            Ok(json!({"places": places, "slides": slides}))
        }
        "repair" => {
            let style: Option<String> = field(r, "style")?;
            let named = ld.styles(&text(r, "styles")?)?.get(style.as_deref())?;
            let notes: Vec<Note> = field(r, "notes")?;
            let places: Vec<Option<Place>> = field(r, "places")?;
            let k: usize = field(r, "k")?;
            let prof = ld.profile(&text(r, "profile")?)?;
            Ok(json!(fingering::repair(
                prof,
                &notes,
                &places,
                k,
                &named.style
            )))
        }
        "divide" => {
            let notes: Vec<SNote> = field(r, "notes")?;
            let need: f64 = field::<Option<f64>>(r, "need")?.unwrap_or(bowing::DIVIDE_NEED);
            let prof = ld.profile(&text(r, "profile")?)?;
            Ok(json!(bowing::divide_slurs(prof, &notes, need)))
        }
        "bowing" => {
            let notes: Vec<SNote> = field(r, "notes")?;
            let (strokes, of_note) = bowing::schedule_strokes(&notes);
            let dirs = bowing::plan(&strokes);
            Ok(json!({"strokes": strokes, "of_note": of_note, "dirs": dirs}))
        }
        _ => Err(format!("no op {op:?}")),
    }
}

fn batch() -> Result<String, String> {
    let mut input = String::new();
    std::io::stdin()
        .read_to_string(&mut input)
        .map_err(|e| e.to_string())?;
    let reqs: Vec<Value> = serde_json::from_str(&input).map_err(|e| format!("requests: {e}"))?;
    let mut ld = Loaded::default();
    let out: Vec<Value> = reqs
        .iter()
        .map(|r| match answer(r, &mut ld) {
            Ok(v) => json!({"ok": v}),
            Err(e) => json!({"err": e}),
        })
        .collect();
    serde_json::to_string(&out).map_err(|e| e.to_string())
}

fn part(args: &[String]) -> Result<String, String> {
    let file = args
        .get(1)
        .ok_or("part FILLED.json --profile P --fingering-styles F")?;
    let it: Interpreted = serde_json::from_str(&read(file)?).map_err(|e| format!("{file}: {e}"))?;
    let mut ld = Loaded::default();
    let pp = flag(args, "--profile").ok_or("part needs --profile")?;
    let fs = flag(args, "--fingering-styles").ok_or("part needs --fingering-styles")?;
    // the style's planners setting, overridden by the flags
    let mut fingering: String = "player".into();
    let mut bowing: String = "player".into();
    if let Some(sp) = flag(args, "--style") {
        let s: Value = serde_json::from_str(&read(&sp)?).map_err(|e| format!("{sp}: {e}"))?;
        let pl = &s["planners"]["value"];
        if let Some(f) = pl["fingering"].as_str() {
            fingering = f.into();
        }
        if let Some(b) = pl["bowing"].as_str() {
            bowing = b.into();
        }
    }
    if let Some(f) = flag(args, "--fingering") {
        fingering = f;
    }
    if let Some(b) = flag(args, "--bowing") {
        bowing = b;
    }
    let fingering = match fingering.as_str() {
        "player" => None,
        "default" => Some(ld.styles(&fs)?.get(None)?),
        name => Some(ld.styles(&fs)?.get(Some(name))?),
    };
    let bowing = match bowing.as_str() {
        "player" => false,
        "plan" => true,
        b => return Err(format!("--bowing {b}: plan or player")),
    };
    let slides = flag(args, "--slides").unwrap_or_else(|| "style".into());
    if !["style", "all", "none"].contains(&slides.as_str()) {
        return Err(format!("--slides {slides}: style, all or none"));
    }
    let opts = Options {
        fingering,
        bowing,
        slides,
        tell: !args.iter().any(|a| a == "--silent"),
    };
    let prof = ld.profile(&pp)?;
    let out = service::plan_part(&it, prof, &opts, None)?;
    serde_json::to_string(&out).map_err(|e| e.to_string())
}

fn run(args: &[String]) -> Result<String, String> {
    match args.first().map(String::as_str) {
        Some("batch") => batch(),
        Some("part") => part(args),
        _ => {
            Err("usage: tutti-plan part FILLED.json ... | tutti-plan batch < requests.json".into())
        }
    }
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    match run(&args) {
        Ok(out) => {
            println!("{out}");
            ExitCode::SUCCESS
        }
        Err(e) => {
            eprintln!("tutti-plan: {e}");
            ExitCode::FAILURE
        }
    }
}
