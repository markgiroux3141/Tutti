//! `tutti-plan`: the planners from the command line, JSON out.
//!
//! ```text
//! tutti-plan part FILLED.json --profile PLAYER.json --fingering-styles F.json
//!     [--style STYLE.json] [--fingering NAME|default|player] [--bowing plan|player]
//!     [--vibrato NAME|player --vibrato-rules R.json[,R.json]] [--vibrato-depth D]
//!     [--slides style|all|none] [--silent]
//!     [--timing NAME|player --timing-rules T.json] [--timing-amount A]
//!     [--timing-noise style|white|none] [--seed N]
//!     [--gestures NAME|default|player --gestures-file G.json] [--gestures-degree D]
//!     [--landing-degree D]
//! tutti-plan batch < requests.json          the agreement tests' requests, one answer each
//! ```
//!
//! `FILLED.json` is `tutti-score fill`'s output. The planners to run default to the style's
//! `planners` setting ("player": nothing planned here, the player decides at render). The vibrato
//! rules files are searched in order for the style's name (the violin's, then the cellists').
//!
//! A batch request is `{"op": ..., ...}`; each answer `{"ok": ...}` or `{"err": "..."}`:
//! - `fingering`: `profile`, `styles`, `style` (null: the file's default), `mode`, `notes`,
//!   `start` -> `{places, slides}` (`fingering.for_schedule`'s plan and slides);
//! - `repair`: `profile`, `styles`, `style`, `notes`, `places`, `k` -> a pair of places or null;
//! - `divide`: `profile`, `notes` (stroke notes), `need` -> `bowing.divide_slurs`';
//! - `bowing`: `notes` -> `{strokes, of_note, dirs}` (`schedule_strokes`, then `plan`);
//! - `vibrato`: `profile`, `rules` (paths), `style`, `depth` (null: the file's), `notes`, `gaps`
//!   (phrase starts or null), `marks` and `articulations` ((t0, t1, kind) each) -> `{plan, stops,
//!   marked}` (`plan(schedule_features(...))`, `stopped_open_notes` less the non-vibrato notes,
//!   `apply_marks` at the style's level);
//! - `timing`: `rules` (the path), `style`, `amount` (null: the file's), `notes` (`notes_of`'s),
//!   `tempo_bpm`, `rall` (bars), `seed`, `noise` -> `{times, deviation, random, features}`
//!   (`timing`'s times and info).

use serde_json::{Value, json};
use std::collections::BTreeMap;
use std::io::Read;
use std::process::ExitCode;
use tutti_plan::bowing::{self, SNote};
use tutti_plan::fingering::{self, Note, Styles};
use tutti_plan::service::{self, GestureChoice, Options, TimingChoice, VibratoChoice};
use tutti_plan::{gestures, timing, vibrato};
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
    vibrato: BTreeMap<Vec<String>, vibrato::Styles>,
    timing: BTreeMap<String, timing::Styles>,
}

impl Loaded {
    fn timing(&mut self, path: &str) -> Result<&timing::Styles, String> {
        if !self.timing.contains_key(path) {
            let s = timing::Styles::parse(&read(path)?).map_err(|e| format!("{path}: {e}"))?;
            self.timing.insert(path.into(), s);
        }
        Ok(&self.timing[path])
    }

    fn vibrato(&mut self, paths: &[String]) -> Result<&vibrato::Styles, String> {
        if !self.vibrato.contains_key(paths) {
            let mut s = vibrato::Styles::default();
            for p in paths {
                s.add(&read(p)?).map_err(|e| format!("{p}: {e}"))?;
            }
            self.vibrato.insert(paths.to_vec(), s);
        }
        Ok(&self.vibrato[paths])
    }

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
        "vibrato" => {
            let rules: Vec<String> = field(r, "rules")?;
            let depth: Option<f64> = field(r, "depth")?;
            let (st, _) = ld.vibrato(&rules)?.get(&text(r, "style")?, depth)?;
            let notes: Vec<vibrato::Note> = field(r, "notes")?;
            let gaps: Option<Vec<f64>> = field(r, "gaps")?;
            let marks: Vec<(f64, f64, String)> = field(r, "marks")?;
            let arts: Vec<(f64, f64, String)> = field(r, "articulations")?;
            let prof = ld.profile(&text(r, "profile")?)?;
            let plan = vibrato::plan(&notes, gaps.as_deref(), &st);
            let lower = vibrato::lower_of(prof);
            let non: Vec<u64> = marks
                .iter()
                .filter(|m| m.2 == "non")
                .map(|m| {
                    tutti_strings::player::npy::fkey(tutti_strings::player::npy::py_round(m.0, 6))
                })
                .collect();
            let stops: Vec<(f64, f64, String)> =
                vibrato::stopped_open_notes(&notes, vibrato::OPEN_STOP_S, &arts, &lower)
                    .into_iter()
                    .filter(|s| {
                        let k = tutti_strings::player::npy::fkey(
                            tutti_strings::player::npy::py_round(s.0, 6),
                        );
                        !non.contains(&k)
                    })
                    .collect();
            let molto = vibrato::molto(&prof.instrument).ok_or("no molto for the instrument")?;
            let marked = vibrato::apply_marks(&plan, &marks, Some(st.level_c), molto);
            Ok(json!({"plan": plan, "stops": stops, "marked": marked}))
        }
        "timing_notes" => {
            let it: Interpreted = field(r, "part")?;
            let (notes, bpm) = service::timing_notes(&it)?;
            Ok(json!({"notes": notes, "tempo_bpm": bpm}))
        }
        "timing" => {
            let amount: Option<f64> = field(r, "amount")?;
            let st = ld
                .timing(&text(r, "rules")?)?
                .get(&text(r, "style")?, amount)?;
            let notes: Vec<timing::Note> = field(r, "notes")?;
            let rall: Vec<i64> = field(r, "rall")?;
            let seed: Option<u64> = field(r, "seed")?;
            let t = timing::timing(
                &notes,
                field(r, "tempo_bpm")?,
                &rall,
                &st,
                seed.unwrap_or(0),
                &text(r, "noise")?,
            )?;
            let feats: serde_json::Map<String, Value> = t
                .features
                .iter()
                .map(|(k, v)| (k.to_string(), json!(v)))
                .collect();
            Ok(json!({
                "times": t.times,
                "deviation": t.deviation,
                "random": t.random,
                "features": feats,
            }))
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
    let mut vib: String = "player".into();
    let mut tim: String = "player".into();
    let mut gest: String = "player".into();
    if let Some(sp) = flag(args, "--style") {
        let s: Value = serde_json::from_str(&read(&sp)?).map_err(|e| format!("{sp}: {e}"))?;
        let pl = &s["planners"]["value"];
        if let Some(f) = pl["fingering"].as_str() {
            fingering = f.into();
        }
        if let Some(b) = pl["bowing"].as_str() {
            bowing = b.into();
        }
        if let Some(v) = pl["vibrato"].as_str() {
            vib = v.into();
        }
        if let Some(t) = pl["timing"].as_str() {
            tim = t.into();
        }
        if let Some(g) = pl["gestures"].as_str() {
            gest = g.into();
        }
    }
    if let Some(t) = flag(args, "--timing") {
        tim = t;
    }
    let number = |name: &str| -> Result<Option<f64>, String> {
        flag(args, name)
            .map(|d| d.parse::<f64>().map_err(|e| format!("{name}: {e}")))
            .transpose()
    };
    let seed = flag(args, "--seed")
        .map(|s| s.parse::<u64>().map_err(|e| format!("--seed: {e}")))
        .transpose()?
        .unwrap_or(0);
    let timing = match tim.as_str() {
        "player" => None,
        name => {
            let path = flag(args, "--timing-rules").ok_or("a timing style needs --timing-rules")?;
            let style = ld.timing(&path)?.get(name, number("--timing-amount")?)?;
            let noise = flag(args, "--timing-noise").unwrap_or_else(|| "style".into());
            Some(TimingChoice { style, noise, seed })
        }
    };
    if let Some(g) = flag(args, "--gestures") {
        gest = g;
    }
    let gestures = match gest.as_str() {
        "player" => None,
        name => {
            let path =
                flag(args, "--gestures-file").ok_or("a gestures style needs --gestures-file")?;
            let text = read(&path)?;
            let styles = gestures::Styles::parse(&text).map_err(|e| format!("{path}: {e}"))?;
            let mut style = styles.get(name, number("--gestures-degree")?)?;
            if let Some(d) = number("--landing-degree")? {
                if d.is_nan() || d < 0.0 {
                    return Err(format!("a landing degree of {d}: 0 or more"));
                }
                style.landing_degree = Some(d);
            }
            Some(GestureChoice { style, seed })
        }
    };
    if let Some(f) = flag(args, "--fingering") {
        fingering = f;
    }
    if let Some(b) = flag(args, "--bowing") {
        bowing = b;
    }
    if let Some(v) = flag(args, "--vibrato") {
        vib = v;
    }
    let vibrato = match vib.as_str() {
        "player" => None,
        name => {
            let paths: Vec<String> = flag(args, "--vibrato-rules")
                .ok_or("a vibrato style needs --vibrato-rules")?
                .split(',')
                .map(str::to_string)
                .collect();
            let depth = flag(args, "--vibrato-depth")
                .map(|d| {
                    d.parse::<f64>()
                        .map_err(|e| format!("--vibrato-depth: {e}"))
                })
                .transpose()?;
            let (style, source) = ld.vibrato(&paths)?.get(name, depth)?;
            Some(VibratoChoice { style, source })
        }
    };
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
        vibrato,
        timing,
        gestures,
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
