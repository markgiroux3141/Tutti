//! What a session reads from the repository's `config/`: each instrument's manifest, frozen
//! player and frozen engine spec, the styles that fill a score, and the planners' styles. All
//! of it is data frozen from the Python references (`python -m tutti.strings.spec --freeze`,
//! `python -m tutti.strings.player_spec --freeze`); nothing here calls Python.

use serde_json::Value;
use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};
use tutti_plan::{fingering, gestures, timing, vibrato};
use tutti_score::fill::Style;
use tutti_score::manifest::Manifest;
use tutti_strings::player::profile::PlayerProfile;
use tutti_strings::spec::InstrumentSpec;

/// One instrument's frozen data.
pub struct Instrument {
    pub name: String,
    pub family: String,
    pub manifest: Manifest,
    pub profile: PlayerProfile,
    /// the player's numeric constants (`player.json`'s "constants"), for fill's rules
    pub constants: BTreeMap<String, f64>,
    /// sounding range (lowest open string, the highest stop the frozen table holds)
    pub range: (i32, i32),
    /// a hash of the frozen player and engine spec (a cached take holds while it does)
    pub frozen_hash: String,
    dir: PathBuf,
    spec: Mutex<Option<Arc<InstrumentSpec>>>,
}

impl Instrument {
    /// The frozen engine spec (`instrument.json`), read on first use (it is large).
    pub fn spec(&self) -> Result<Arc<InstrumentSpec>, String> {
        let mut slot = self.spec.lock().unwrap_or_else(|e| e.into_inner());
        if let Some(s) = slot.as_ref() {
            return Ok(s.clone());
        }
        let path = self.dir.join("instrument.json");
        let s: InstrumentSpec =
            serde_json::from_str(&read(&path)?).map_err(|e| format!("{}: {e}", path.display()))?;
        s.check()?;
        let s = Arc::new(s);
        *slot = Some(s.clone());
        Ok(s)
    }
}

/// The planners' styles a part can choose from (the bowed strings share the violin's files,
/// as `tutti.score.plan` does).
pub struct Planners {
    pub fingering: fingering::Styles,
    pub fingering_names: Vec<String>,
    pub vibrato: vibrato::Styles,
    pub vibrato_names: Vec<String>,
    pub timing: timing::Styles,
    pub gestures: gestures::Styles,
}

pub struct Library {
    pub root: PathBuf,
    instruments: Mutex<BTreeMap<String, Arc<Instrument>>>,
    styles: Mutex<BTreeMap<String, Arc<Style>>>,
    planners: Mutex<BTreeMap<String, Arc<Planners>>>,
}

pub fn read(path: &Path) -> Result<String, String> {
    std::fs::read_to_string(path).map_err(|e| format!("{}: {e}", path.display()))
}

fn json(path: &Path) -> Result<Value, String> {
    serde_json::from_str(&read(path)?).map_err(|e| format!("{}: {e}", path.display()))
}

fn keys(v: &Value) -> Vec<String> {
    v.as_object()
        .map(|o| o.keys().cloned().collect())
        .unwrap_or_default()
}

impl Library {
    /// `root`: the repository's folder (the one holding `config/`).
    pub fn new(root: impl Into<PathBuf>) -> Result<Library, String> {
        let root = root.into();
        if !root.join("config").is_dir() {
            return Err(format!("{}: no config/ folder here", root.display()));
        }
        Ok(Library {
            root,
            instruments: Mutex::default(),
            styles: Mutex::default(),
            planners: Mutex::default(),
        })
    }

    /// The repository this binary was built in (a development tool: the data lives beside the
    /// sources), or `$TUTTI_ROOT`.
    pub fn default_root() -> PathBuf {
        if let Ok(r) = std::env::var("TUTTI_ROOT") {
            return PathBuf::from(r);
        }
        Path::new(env!("CARGO_MANIFEST_DIR"))
            .join("..")
            .join("..")
            .components()
            .collect()
    }

    /// The instruments with a manifest, by family.
    pub fn instruments(&self) -> Vec<(String, String)> {
        let mut out = vec![];
        let Ok(families) = std::fs::read_dir(self.root.join("config")) else {
            return out;
        };
        for fam in families.flatten() {
            let Ok(dirs) = std::fs::read_dir(fam.path()) else {
                continue;
            };
            for d in dirs.flatten() {
                if d.path().join("manifest.json").is_file() {
                    out.push((
                        fam.file_name().to_string_lossy().to_string(),
                        d.file_name().to_string_lossy().to_string(),
                    ));
                }
            }
        }
        out.sort();
        out
    }

    pub fn instrument(&self, name: &str) -> Result<Arc<Instrument>, String> {
        if let Some(i) = self
            .instruments
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .get(name)
        {
            return Ok(i.clone());
        }
        let (family, _) = self
            .instruments()
            .into_iter()
            .find(|(_, n)| n == name)
            .ok_or_else(|| format!("no instrument {name:?} with a manifest under config/"))?;
        let dir = self.root.join("config").join(&family).join(name);
        let mpath = dir.join("manifest.json");
        let manifest: Manifest = serde_json::from_str(&read(&mpath)?)
            .map_err(|e| format!("{}: {e}", mpath.display()))?;
        let ppath = dir.join("player.json");
        let ptext = read(&ppath)?;
        let profile: PlayerProfile =
            serde_json::from_str(&ptext).map_err(|e| format!("{}: {e}", ppath.display()))?;
        let pv: Value = serde_json::from_str(&ptext).map_err(|e| e.to_string())?;
        let constants: BTreeMap<String, f64> = pv["constants"]
            .as_object()
            .map(|c| {
                c.iter()
                    .filter_map(|(k, x)| x.as_f64().map(|f| (k.clone(), f)))
                    .collect()
            })
            .unwrap_or_default();
        let low = manifest
            .strings
            .iter()
            .map(|s| s.open_midi)
            .min()
            .unwrap_or(0);
        // the highest stopped note the player's hand has a place for (the fingering planner's
        // candidates: the hand's own answer, harmonics apart)
        let has_place = |midi: i32| {
            let n = fingering::Note {
                midi,
                t0: 0.0,
                t1: 1.0,
                stroke: None,
                only: None,
                aux: None,
                free: false,
                slide: None,
                finger: None,
                position: None,
            };
            !fingering::candidates(&profile, &n).is_empty()
        };
        let top = (low..low + 96).rev().find(|&m| has_place(m)).unwrap_or(low);
        let mut h: u64 = 0xcbf29ce484222325;
        let spec_bytes = std::fs::read(dir.join("instrument.json"))
            .map_err(|e| format!("{}: {e}", dir.join("instrument.json").display()))?;
        for b in ptext.bytes().chain(spec_bytes).filter(|b| *b != b'\r') {
            h ^= b as u64;
            h = h.wrapping_mul(0x100000001b3);
        }
        let inst = Arc::new(Instrument {
            name: name.to_string(),
            family,
            manifest,
            profile,
            constants,
            range: (low, top),
            frozen_hash: format!("{h:016x}"),
            dir,
            spec: Mutex::new(None),
        });
        self.instruments
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .insert(name.to_string(), inst.clone());
        Ok(inst)
    }

    /// A style by its dotted name (`strings.default` is `config/styles/strings/default.json`).
    pub fn style(&self, name: &str) -> Result<Arc<Style>, String> {
        if let Some(s) = self
            .styles
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .get(name)
        {
            return Ok(s.clone());
        }
        let (family, file) = name
            .split_once('.')
            .ok_or_else(|| format!("a style is FAMILY.NAME, not {name:?}"))?;
        let path = self
            .root
            .join("config")
            .join("styles")
            .join(family)
            .join(format!("{file}.json"));
        let s: Style =
            serde_json::from_str(&read(&path)?).map_err(|e| format!("{}: {e}", path.display()))?;
        let s = Arc::new(s);
        self.styles
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .insert(name.to_string(), s.clone());
        Ok(s)
    }

    /// A family's rehearsal settings (`config/<family>/rehearse.json`: the gestures a start
    /// from rest is tried with and how a start is scored).
    pub fn rehearsal(&self, family: &str) -> Result<crate::rehearse::Settings, String> {
        let path = self.root.join("config").join(family).join("rehearse.json");
        serde_json::from_str(&read(&path)?).map_err(|e| format!("{}: {e}", path.display()))
    }

    /// The planners' styles for a family (the strings': the violin's files, then the cellists'
    /// vibrato rules).
    pub fn planners(&self, family: &str) -> Result<Arc<Planners>, String> {
        if let Some(p) = self
            .planners
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .get(family)
        {
            return Ok(p.clone());
        }
        if family != "strings" {
            return Err(format!("no planners for the {family} yet"));
        }
        let vn = self.root.join("config").join("strings").join("violin");
        let vc = self.root.join("config").join("strings").join("cello");
        let fpath = vn.join("fingering.json");
        let fingering = fingering::Styles::parse(&read(&fpath)?)?;
        let mut fingering_names = keys(&json(&fpath)?);
        fingering_names.retain(|k| k != "default");
        let mut vibrato = vibrato::Styles::default();
        let mut vibrato_names = vec![];
        for p in [vn.join("vibrato_rules.json"), vc.join("vibrato_rules.json")] {
            vibrato
                .add(&read(&p)?)
                .map_err(|e| format!("{}: {e}", p.display()))?;
            for k in keys(&json(&p)?["styles"]) {
                if !vibrato_names.contains(&k) {
                    vibrato_names.push(k);
                }
            }
        }
        let tpath = vn.join("timing_rules.json");
        let timing = timing::Styles::parse(&read(&tpath)?)
            .map_err(|e| format!("{}: {e}", tpath.display()))?;
        let gpath = vn.join("gestures.json");
        let gestures = gestures::Styles::parse(&read(&gpath)?)
            .map_err(|e| format!("{}: {e}", gpath.display()))?;
        let p = Arc::new(Planners {
            fingering,
            fingering_names,
            vibrato,
            vibrato_names,
            timing,
            gestures,
        });
        self.planners
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .insert(family.to_string(), p.clone());
        Ok(p)
    }
}
