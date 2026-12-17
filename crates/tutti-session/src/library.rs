//! What a session reads from the repository's `config/`: each instrument's manifest, frozen
//! player and frozen engine spec, the styles that fill a score, and the planners' styles. All
//! of it is data frozen from the Python references (`python -m tutti.strings.spec --freeze`,
//! `python -m tutti.strings.player_spec --freeze`; a wind's `python -m tutti.woodwind.spec
//! --freeze`, `python -m tutti.woodwind.player_spec --freeze`); nothing here calls Python.
//!
//! An instrument is a bowed string, a wind or the harp ([`Kind`]: by its manifest's family,
//! `strings` or `woodwind`, docs/woodwind/WR4_HANDOFF.md; the harp is a `strings` instrument whose
//! `player.json` names its player `harp`, docs/strings/HARP_RUST_PLAN.md HR4): each has its own
//! player, engine, lowering and take, and the bowed strings' path is as it was.

use serde_json::Value;
use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};
use tutti_plan::{fingering, gestures, timing, vibrato};
use tutti_score::fill::Style;
use tutti_score::manifest::Manifest;
use tutti_strings::player::profile::PlayerProfile;
use tutti_strings::spec::InstrumentSpec;
use tutti_woodwind::player::PlayerSpec;
use tutti_woodwind::spec::WindSpec;

use crate::harp::HarpPlayer;

/// The player and engine an instrument is played by.
pub enum Kind {
    /// a bowed string: `tutti_strings`' player ([`Instrument::profile`]) and engine
    Strings {
        spec: Mutex<Option<Arc<InstrumentSpec>>>,
    },
    /// a wind: `tutti_woodwind`'s player (`player.json`) and engine (`instrument.json`)
    Wind {
        player: Arc<PlayerSpec>,
        spec: Mutex<Option<Arc<WindSpec>>>,
    },
    /// the harp: `tutti_harp`'s player (`player.json`) and engine (`atlantide.json` and the body
    /// frozen in `config/strings/harp/frozen/`)
    Harp {
        player: Arc<HarpPlayer>,
        engine: Mutex<Option<Arc<tutti_harp::take::Instrument>>>,
    },
}

/// The harp's frozen engine files beside its config (`python -m tutti.strings.harp.spec
/// --freeze --directions`): the body, the listening microphone's transfer (its head and its
/// numbers), the room's leans.
pub const HARP_FROZEN: [&str; 4] = [
    "config/strings/harp/frozen/body.json",
    "config/strings/harp/frozen/transfer_listening.json",
    "config/strings/harp/frozen/transfer_listening.bin",
    "config/strings/harp/frozen/leans.json",
];

/// A bowed string's frozen player, as the strings' code reads it (`inst.profile.fs`); a wind
/// has none (reading it is a fault: the session asks [`Instrument::profile`] first).
pub struct Profile(Option<PlayerProfile>);

impl std::ops::Deref for Profile {
    type Target = PlayerProfile;
    fn deref(&self) -> &PlayerProfile {
        self.0
            .as_ref()
            .expect("a wind has no strings player (Instrument::profile says so)")
    }
}

/// One instrument's frozen data.
pub struct Instrument {
    pub name: String,
    pub family: String,
    pub manifest: Manifest,
    /// a bowed string's player (none for a wind)
    pub profile: Profile,
    pub kind: Kind,
    /// the player's numeric constants (`player.json`'s "constants"), for fill's rules (none for
    /// a wind)
    pub constants: BTreeMap<String, f64>,
    /// sounding range (a string's: the lowest open string to the highest stop the frozen table
    /// holds; a wind's: its fingering chart's lowest and highest notes)
    pub range: (i32, i32),
    /// a hash of the frozen player and engine spec (a cached take holds while it does)
    pub frozen_hash: String,
    dir: PathBuf,
}

/// A frozen spec read on first use (it is large).
fn lazy<T>(
    slot: &Mutex<Option<Arc<T>>>,
    path: &Path,
    parse: impl Fn(&str) -> Result<T, String>,
) -> Result<Arc<T>, String> {
    let mut slot = slot.lock().unwrap_or_else(|e| e.into_inner());
    if let Some(s) = slot.as_ref() {
        return Ok(s.clone());
    }
    let s = Arc::new(parse(&read(path)?).map_err(|e| format!("{}: {e}", path.display()))?);
    *slot = Some(s.clone());
    Ok(s)
}

impl Instrument {
    /// A wind (the woodwinds' player and engine), not a bowed string.
    pub fn is_wind(&self) -> bool {
        matches!(self.kind, Kind::Wind { .. })
    }

    /// The harp (its own player and engine), not a bowed string.
    pub fn is_harp(&self) -> bool {
        matches!(self.kind, Kind::Harp { .. })
    }

    /// The bowed string's frozen player.
    pub fn profile(&self) -> Result<&PlayerProfile, String> {
        self.profile
            .0
            .as_ref()
            .ok_or_else(|| format!("the {} has no bowed strings' player", self.name))
    }

    /// The bowed string's frozen engine spec (`instrument.json`), read on first use.
    pub fn spec(&self) -> Result<Arc<InstrumentSpec>, String> {
        match &self.kind {
            Kind::Strings { spec, .. } => lazy(spec, &self.dir.join("instrument.json"), |t| {
                let s: InstrumentSpec = serde_json::from_str(t).map_err(|e| e.to_string())?;
                s.check()?;
                Ok(s)
            }),
            Kind::Wind { .. } | Kind::Harp { .. } => {
                Err(format!("the {} has no bowed strings' engine", self.name))
            }
        }
    }

    /// The wind's frozen player (`player.json`).
    pub fn wind_player(&self) -> Result<Arc<PlayerSpec>, String> {
        match &self.kind {
            Kind::Wind { player, .. } => Ok(player.clone()),
            _ => Err(format!("the {} is not a wind", self.name)),
        }
    }

    /// The wind's frozen instrument (`instrument.json`), read on first use.
    pub fn wind_spec(&self) -> Result<Arc<WindSpec>, String> {
        match &self.kind {
            Kind::Wind { spec, .. } => {
                lazy(spec, &self.dir.join("instrument.json"), WindSpec::from_json)
            }
            _ => Err(format!("the {} is not a wind", self.name)),
        }
    }

    /// The harp's frozen player (`player.json`).
    pub fn harp_player(&self) -> Result<Arc<HarpPlayer>, String> {
        match &self.kind {
            Kind::Harp { player, .. } => Ok(player.clone()),
            _ => Err(format!("the {} is not the harp", self.name)),
        }
    }

    /// The harp's frozen engine, read on first use (the body's transfer is 10 MB).
    pub fn harp_engine(&self) -> Result<Arc<tutti_harp::take::Instrument>, String> {
        let Kind::Harp { engine, .. } = &self.kind else {
            return Err(format!("the {} is not the harp", self.name));
        };
        let mut slot = engine.lock().unwrap_or_else(|e| e.into_inner());
        if let Some(e) = slot.as_ref() {
            return Ok(e.clone());
        }
        let root = self.dir.join("..").join("..").join("..");
        let text = |rel: &str| -> Result<String, String> {
            read(&root.join(rel)).map_err(|e| {
                format!("{e} (the harp's frozen engine: python -m tutti.strings.harp.spec --freeze --directions)")
            })
        };
        let raw = std::fs::read(root.join(HARP_FROZEN[2]))
            .map_err(|e| format!("{}: {e}", HARP_FROZEN[2]))?;
        let leans = text(HARP_FROZEN[3]).ok();
        let e = Arc::new(tutti_harp::take::Instrument::from_parts(
            &read(&self.dir.join("atlantide.json"))?,
            &text(HARP_FROZEN[0])?,
            &text(HARP_FROZEN[1])?,
            &raw,
            leans.as_deref(),
        )?);
        *slot = Some(e.clone());
        Ok(e)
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
        let frozen_hash = |ptext: &str| -> Result<String, String> {
            let mut h: u64 = 0xcbf29ce484222325;
            let spec_bytes = std::fs::read(dir.join("instrument.json"))
                .map_err(|e| format!("{}: {e}", dir.join("instrument.json").display()))?;
            for b in ptext.bytes().chain(spec_bytes).filter(|b| *b != b'\r') {
                h ^= b as u64;
                h = h.wrapping_mul(0x100000001b3);
            }
            Ok(format!("{h:016x}"))
        };
        let pv: Value =
            serde_json::from_str(&ptext).map_err(|e| format!("{}: {e}", ppath.display()))?;
        if pv["player"] == "harp" {
            let player =
                HarpPlayer::from_json(&ptext).map_err(|e| format!("{}: {e}", ppath.display()))?;
            let htext = read(&dir.join("atlantide.json"))?;
            let harp = tutti_harp::strings::Harp::from_json(&htext)?;
            let n = harp.strings.len();
            // the lowest string flat to the highest sharp
            let range = (
                (harp.natural_midi(0) - 1) as i32,
                (harp.natural_midi(n - 1) + 1) as i32,
            );
            // the player, the harp and every frozen file of its engine
            let mut h: u64 = 0xcbf29ce484222325;
            let root = dir.join("..").join("..").join("..");
            let mut bytes: Vec<u8> = ptext.bytes().chain(htext.bytes()).collect();
            for f in HARP_FROZEN {
                bytes.extend(std::fs::read(root.join(f)).unwrap_or_default());
            }
            for b in bytes.into_iter().filter(|b| *b != b'\r') {
                h ^= b as u64;
                h = h.wrapping_mul(0x100000001b3);
            }
            let inst = Arc::new(Instrument {
                name: name.to_string(),
                family,
                manifest,
                profile: Profile(None),
                kind: Kind::Harp {
                    player: Arc::new(player),
                    engine: Mutex::new(None),
                },
                constants: BTreeMap::new(),
                range,
                frozen_hash: format!("{h:016x}"),
                dir,
            });
            self.instruments
                .lock()
                .unwrap_or_else(|e| e.into_inner())
                .insert(name.to_string(), inst.clone());
            return Ok(inst);
        }
        if manifest.family == "woodwind" {
            let player =
                PlayerSpec::from_json(&ptext).map_err(|e| format!("{}: {e}", ppath.display()))?;
            let midis: Vec<i32> = player.chart.keys().filter_map(|k| k.parse().ok()).collect();
            let range = (
                midis.iter().copied().min().unwrap_or(0),
                midis.iter().copied().max().unwrap_or(0),
            );
            let inst = Arc::new(Instrument {
                name: name.to_string(),
                family,
                manifest,
                profile: Profile(None),
                kind: Kind::Wind {
                    player: Arc::new(player),
                    spec: Mutex::new(None),
                },
                constants: BTreeMap::new(),
                range,
                frozen_hash: frozen_hash(&ptext)?,
                dir,
            });
            self.instruments
                .lock()
                .unwrap_or_else(|e| e.into_inner())
                .insert(name.to_string(), inst.clone());
            return Ok(inst);
        }
        let profile: PlayerProfile =
            serde_json::from_str(&ptext).map_err(|e| format!("{}: {e}", ppath.display()))?;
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
        let frozen_hash = frozen_hash(&ptext)?;
        let inst = Arc::new(Instrument {
            name: name.to_string(),
            family,
            manifest,
            profile: Profile(Some(profile)),
            kind: Kind::Strings {
                spec: Mutex::new(None),
            },
            constants,
            range: (low, top),
            frozen_hash,
            dir,
        });
        self.instruments
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .insert(name.to_string(), inst.clone());
        Ok(inst)
    }

    /// The style a part plays with when it names none: the instrument's own where there is one
    /// (`woodwind.clarinet`: the winds' dynamics are each player's own scale), else the
    /// family's `default`.
    pub fn default_style(&self, family: &str, instrument: &str) -> String {
        let own = self
            .root
            .join("config")
            .join("styles")
            .join(family)
            .join(format!("{instrument}.json"));
        if own.is_file() {
            format!("{family}.{instrument}")
        } else {
            format!("{family}.default")
        }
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
        // a wind's only planner is the timing, whose rules are the players' (the violin's
        // file holds them): it reads the same files, and its other styles go unused
        if family != "strings" && family != "woodwind" {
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
