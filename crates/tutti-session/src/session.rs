//! A session: one score held as its stored model, and what the window asks of it
//! (docs/orchestration/COMPOSER_APP.md "The shape proposed"): open and save (score text), view
//! (a part filled and planned, each field with where it came from), and the take's knobs.
//! Nothing the session knows lives anywhere but the score's text and the knobs.

use crate::library::{self as lib, Instrument, Library, Planners};
use crate::lower;
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::sync::Arc;
use tutti_plan::service::{self, GestureChoice, Options, PlannedPart, TimingChoice, VibratoChoice};
use tutti_score::ast::{Doc, HeaderEntry, Top};
use tutti_score::fill::{self, Interpreted, Provenance};
use tutti_score::unfold::{self, Finding};
use tutti_score::vocab::{self, Kind, Layer};
use tutti_score::{Q, format as format_doc, parse};

/// A take's settings beside the score: the seed and what each planner does. "player": the
/// planner is off and the player decides at render, as the instruments' scripts play today.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(default, deny_unknown_fields)]
pub struct Knobs {
    pub seed: u64,
    /// a fingering style's name, "default" (the file's) or "player"
    pub fingering: String,
    /// "plan" or "player"
    pub bowing: String,
    /// "style", "all" or "none"
    pub slides: String,
    /// a vibrato style's name or "player"
    pub vibrato: String,
    /// the vibrato style's depth (None: the rules file's)
    pub vibrato_depth: Option<f64>,
    /// a timing style's name or "player" (the printed tempo, no rubato)
    pub timing: String,
    /// the timing style's amount (None: the file's)
    pub timing_amount: Option<f64>,
    /// the timing's random part: "style", "white" or "none"
    pub timing_noise: String,
    /// a gestures style's name, "default" or "player"
    pub gestures: String,
    /// the bow starts' degree (0 the player's rule alone, 1 the measured spread)
    pub attack_degree: f64,
    /// the fingers' landings' degree
    pub landing_degree: f64,
    /// the player's own variation (the bow's wander, each note's intonation)
    pub natural: bool,
    /// the player's vibrato
    pub player_vibrato: bool,
    /// the harpist's drift's degree (0 the rules alone, 1 the measured amounts; None: the
    /// frozen player's, `config/strings/harp/player.json`)
    pub drift_degree: Option<f64>,
}

impl Default for Knobs {
    /// Today's instruments as their scripts play them: every planner the player's own, the
    /// gestures drawn at degree 0 (the player's rule on every note).
    fn default() -> Knobs {
        Knobs {
            seed: 1,
            fingering: "player".into(),
            bowing: "player".into(),
            slides: "style".into(),
            vibrato: "player".into(),
            vibrato_depth: None,
            timing: "player".into(),
            timing_amount: None,
            timing_noise: "style".into(),
            gestures: "default".into(),
            attack_degree: 0.0,
            landing_degree: 0.0,
            natural: true,
            player_vibrato: true,
            drift_degree: None,
        }
    }
}

impl Knobs {
    /// The planners' options (`tutti-plan part`'s flags).
    pub fn options(&self, pl: &Planners) -> Result<Options, String> {
        let fingering = match self.fingering.as_str() {
            "player" => None,
            "default" => Some(pl.fingering.get(None)?),
            name => Some(pl.fingering.get(Some(name))?),
        };
        let bowing = match self.bowing.as_str() {
            "player" => false,
            "plan" => true,
            b => return Err(format!("bowing {b:?}: plan or player")),
        };
        if !["style", "all", "none"].contains(&self.slides.as_str()) {
            return Err(format!("slides {:?}: style, all or none", self.slides));
        }
        let vibrato = match self.vibrato.as_str() {
            "player" => None,
            name => {
                let (style, source) = pl.vibrato.get(name, self.vibrato_depth)?;
                Some(VibratoChoice { style, source })
            }
        };
        let timing = match self.timing.as_str() {
            "player" => None,
            name => Some(TimingChoice {
                style: pl.timing.get(name, self.timing_amount)?,
                noise: self.timing_noise.clone(),
                seed: self.seed,
            }),
        };
        let gestures = match self.gestures.as_str() {
            "player" => None,
            name => {
                let mut style = pl.gestures.get(name, Some(self.attack_degree))?;
                if self.landing_degree.is_nan() || self.landing_degree < 0.0 {
                    return Err(format!(
                        "a landing degree of {}: 0 or more",
                        self.landing_degree
                    ));
                }
                style.landing_degree = Some(self.landing_degree);
                Some(GestureChoice {
                    style,
                    seed: self.seed,
                })
            }
        };
        Ok(Options {
            fingering,
            bowing,
            slides: self.slides.clone(),
            vibrato,
            timing,
            gestures,
            tell: true,
        })
    }

    /// A wind's planners' options: the timing alone (the fingering, bowing, vibrato and
    /// gestures knobs are the bowed strings' and are not read).
    pub fn wind_options(&self, pl: &Planners) -> Result<Options, String> {
        let timing = match self.timing.as_str() {
            "player" => None,
            name => Some(TimingChoice {
                style: pl.timing.get(name, self.timing_amount)?,
                noise: self.timing_noise.clone(),
                seed: self.seed,
            }),
        };
        Ok(Options {
            fingering: None,
            bowing: false,
            slides: self.slides.clone(),
            vibrato: None,
            timing,
            gestures: None,
            tell: true,
        })
    }
}

/// A part of the score, as the header names it.
#[derive(Clone, Debug, Serialize)]
pub struct PartInfo {
    pub id: String,
    pub instrument: String,
    /// "solo" | "section"
    pub kind: String,
    pub style: String,
}

/// A printed bar: its number, where it starts (written quarters) and its length.
#[derive(Clone, Debug, Serialize)]
pub struct Bar {
    pub number: i64,
    pub start_q: f64,
    pub len_q: f64,
}

/// A vocabulary term as the instrument plays it.
#[derive(Clone, Debug, Serialize)]
pub struct TermInfo {
    pub key: String,
    /// "written" | "extended"
    pub layer: String,
    /// "flag" | "words" | "number" | "pitch" | "text"
    pub kind: String,
    pub words: Vec<String>,
    pub unit: String,
    pub meaning: String,
    pub print: Option<String>,
    /// the manifest's: "built" | "partly" | "not_built"
    pub status: String,
    /// the values the instrument plays (a subset of `words`)
    pub values: Option<Vec<String>>,
    pub range: Option<[f64; 2]>,
    pub fallback: Option<Value>,
    /// the lowering sends it to the player (a render hears it)
    pub lowered: bool,
}

#[derive(Clone, Debug, Serialize)]
pub struct InstrumentInfo {
    pub name: String,
    pub family: String,
    /// low to high: (name, open MIDI note)
    pub strings: Vec<(String, i32)>,
    /// sounding MIDI range of stopped notes
    pub range: (i32, i32),
    pub terms: Vec<TermInfo>,
}

/// The planners' styles to choose from.
#[derive(Clone, Debug, Serialize)]
pub struct Choices {
    pub fingering: Vec<String>,
    pub vibrato: Vec<String>,
    pub timing: Vec<String>,
    pub gestures: Vec<String>,
}

/// What the window draws: the part filled and planned, and what it may set.
#[derive(Clone, Debug, Serialize)]
pub struct View {
    pub revision: u64,
    pub file: Option<String>,
    pub title: String,
    /// the score differs from the file
    pub modified: bool,
    pub parts: Vec<PartInfo>,
    /// the part viewed: every note's fields with their provenance (the planned ones in)
    pub part: Interpreted,
    /// each note's onset and end in the take, seconds from the first onset
    pub times_s: Vec<(f64, f64)>,
    /// how the notes were timed
    pub timing: String,
    /// the bars through the part's written length
    pub bars: Vec<Bar>,
    /// None: the window can edit the part's notes; else what the part holds that it can't yet
    pub locked: Option<String>,
    pub instrument: InstrumentInfo,
    pub knobs: Knobs,
    pub choices: Choices,
    pub can_undo: bool,
    pub can_redo: bool,
    /// the score's text as it would be saved
    pub text: String,
    /// the style's dynamics: each mark's level
    pub dynamics: BTreeMap<String, f64>,
    /// the written marks a take plays
    pub lowered_marks: Vec<String>,
}

/// A part planned for a take, with what the take needs beside it.
pub struct Planned {
    pub info: PartInfo,
    pub instrument: Arc<Instrument>,
    pub planned: PlannedPart,
    /// what the lowering reads beside the part: the take's knobs, the style's constants
    pub opts: lower::Opts,
    /// the style's dynamics: each mark's level (the lane's guide lines)
    pub levels: BTreeMap<String, f64>,
}

/// A field to set on a note ([`Session::pin`]): the note's written place (quarters from the
/// start), its address (`BAR.N`) and the value (None: give it back).
#[derive(Clone, Debug, PartialEq)]
pub struct Pin {
    pub wpos: tutti_score::Q,
    pub address: String,
    pub key: String,
    pub value: Option<f64>,
}

pub struct Session {
    pub lib: Arc<Library>,
    pub path: Option<PathBuf>,
    doc: Doc,
    saved: String,
    pub knobs: Knobs,
    undo: Vec<Doc>,
    redo: Vec<Doc>,
    revision: u64,
}

fn load(path: &Path) -> Result<Doc, String> {
    let text = crate::library::read(path)?;
    if path.extension().is_some_and(|e| e == "json") {
        return serde_json::from_str(&text).map_err(|e| format!("{}: {e}", path.display()));
    }
    let mut doc = parse(&text).map_err(|e| format!("{}:{e}", path.display()))?;
    if let Some(stem) = path.file_stem().and_then(|s| s.to_str())
        && !stem.ends_with(".edits")
    {
        let side = path.with_file_name(format!("{stem}.edits.ly"));
        if side.exists() {
            let sd = parse(&crate::library::read(&side)?)
                .map_err(|e| format!("{}:{e}", side.display()))?;
            doc.merge_sidecar(sd)?;
        }
    }
    Ok(doc)
}

impl Session {
    /// Open a score file (`x.ly`, with its sidecar `x.edits.ly` when there is one).
    pub fn open(lib: Arc<Library>, path: impl Into<PathBuf>) -> Result<Session, String> {
        let path = path.into();
        let doc = load(&path)?;
        let saved = format_doc(&doc);
        Ok(Session {
            lib,
            path: Some(path),
            doc,
            saved,
            knobs: Knobs::default(),
            undo: vec![],
            redo: vec![],
            revision: 1,
        })
    }

    /// A session on score text with no file yet.
    pub fn from_text(lib: Arc<Library>, text: &str) -> Result<Session, String> {
        let doc = parse(text).map_err(|e| e.to_string())?;
        Ok(Session {
            lib,
            path: None,
            doc,
            saved: String::new(),
            knobs: Knobs::default(),
            undo: vec![],
            redo: vec![],
            revision: 1,
        })
    }

    pub fn doc(&self) -> &Doc {
        &self.doc
    }

    /// Counts every change to the score or the knobs.
    pub fn revision(&self) -> u64 {
        self.revision
    }

    /// The score as text (the canonical layout).
    pub fn text(&self) -> String {
        format_doc(&self.doc)
    }

    pub fn modified(&self) -> bool {
        self.text() != self.saved
    }

    /// Write the score to its file (or `path`, which becomes its file).
    pub fn save(&mut self, path: Option<PathBuf>) -> Result<PathBuf, String> {
        let path = path
            .or_else(|| self.path.clone())
            .ok_or("the score has no file yet: save needs a path")?;
        let text = self.text();
        if let Some(dir) = path.parent() {
            std::fs::create_dir_all(dir).map_err(|e| format!("{}: {e}", dir.display()))?;
        }
        std::fs::write(&path, &text).map_err(|e| format!("{}: {e}", path.display()))?;
        self.saved = text;
        self.path = Some(path.clone());
        Ok(path)
    }

    /// Replace the score (an edit): the old one goes on the undo stack.
    pub fn replace(&mut self, doc: Doc) {
        if doc == self.doc {
            return;
        }
        let old = std::mem::replace(&mut self.doc, doc);
        self.undo.push(old);
        if self.undo.len() > 200 {
            self.undo.remove(0);
        }
        self.redo.clear();
        self.revision += 1;
    }

    /// Apply an edit operation (`edit::apply`'s) to a part. The score is kept only if it still
    /// reads (an edit never leaves a score the part's view can't be made from).
    pub fn edit(&mut self, part: &str, op: &Value) -> Result<(), String> {
        // a number outside what the instrument plays (its manifest's range) is refused here:
        // the vocabulary knows the term, only the instrument knows its limits
        let key = match op["op"].as_str() {
            Some("set") => op["key"].as_str(),
            _ => crate::edit::point_key(op),
        };
        if let (Some(key), Some(x)) = (key, op["value"].as_f64())
            && let Some(info) = self.parts().into_iter().find(|p| p.id == part)
            && let Ok(inst) = self.lib.instrument(&info.instrument)
            && let Some([lo, hi]) = inst.manifest.terms.get(key).and_then(|t| t.range)
            && !(lo..=hi).contains(&x)
        {
            return Err(format!(
                "{key}={x}: the {} plays {lo} to {hi}",
                info.instrument
            ));
        }
        let doc = crate::edit::edit(&self.doc, part, op)?;
        let old = std::mem::replace(&mut self.doc, doc);
        let check = self.parts().first().map(|p| p.id.clone());
        let part_ok = match (op["op"].as_str(), check) {
            (Some("text"), Some(first)) => self.plan(&first).map(|_| ()),
            (Some("text"), None) => {
                Err("the score has no part with music (a \\tutti header's part line)".into())
            }
            (Some("set"), _) if op["key"] == "string" => {
                self.plan(part).and_then(|p| strings_reach(&p))
            }
            _ => self.plan(part).map(|_| ()),
        };
        let new = std::mem::replace(&mut self.doc, old);
        part_ok?;
        self.replace(new);
        Ok(())
    }

    /// Set fields on notes as one edit (one undo step): a rehearsal's pins. Each goes on its
    /// note (`@{ }`, as the window's "set"), or, in a part the line of notes can't hold, on
    /// the part's `\edits` line for the note. None is kept unless the part
    /// still reads with all of them.
    pub fn pin(&mut self, part: &str, pins: &[Pin]) -> Result<(), String> {
        let mut doc = self.doc.clone();
        for p in pins {
            let op = serde_json::json!({
                "op": "set", "at": [p.wpos.to_string()], "key": p.key, "value": p.value,
            });
            doc = match crate::edit::edit(&doc, part, &op) {
                Ok(d) => d,
                Err(_) => crate::edit::field_line(&doc, part, &p.address, &p.key, p.value)?,
            };
        }
        let old = std::mem::replace(&mut self.doc, doc);
        let ok = self.plan(part).map(|_| ());
        let new = std::mem::replace(&mut self.doc, old);
        ok?;
        self.replace(new);
        Ok(())
    }

    pub fn undo(&mut self) -> bool {
        let Some(d) = self.undo.pop() else {
            return false;
        };
        self.redo.push(std::mem::replace(&mut self.doc, d));
        self.revision += 1;
        true
    }

    pub fn redo(&mut self) -> bool {
        let Some(d) = self.redo.pop() else {
            return false;
        };
        self.undo.push(std::mem::replace(&mut self.doc, d));
        self.revision += 1;
        true
    }

    pub fn set_knobs(&mut self, knobs: Knobs) {
        if knobs != self.knobs {
            self.knobs = knobs;
            self.revision += 1;
        }
    }

    /// The header's parts that have music.
    pub fn parts(&self) -> Vec<PartInfo> {
        let with_music: Vec<&str> = self.doc.music().map(|(n, _)| n).collect();
        self.doc
            .header_parts()
            .into_iter()
            .filter(|(id, _, _)| with_music.contains(id))
            .map(|(id, instrument, attrs)| PartInfo {
                id: id.to_string(),
                instrument: instrument.to_string(),
                kind: attrs
                    .iter()
                    .find(|a| a.value.is_none() && (a.key == "solo" || a.key == "section"))
                    .map_or("solo".to_string(), |a| a.key.clone()),
                style: attrs
                    .iter()
                    .find(|a| a.key == "style")
                    .and_then(|a| a.value.clone())
                    .unwrap_or_default(),
            })
            .collect()
    }

    fn part_info(&self, part: &str) -> Result<PartInfo, String> {
        self.parts()
            .into_iter()
            .find(|p| p.id == part)
            .ok_or_else(|| format!("no part {part:?} in the score's header with music"))
    }

    /// The part filled (the style's defaults) and planned (the knobs' planners).
    pub fn plan(&self, part: &str) -> Result<Planned, String> {
        let mut info = self.part_info(part)?;
        let instrument = self.lib.instrument(&info.instrument)?;
        if info.style.is_empty() {
            info.style = self.lib.default_style(&instrument.family, &instrument.name);
        }
        let style = self.lib.style(&info.style)?;
        let filled = fill::fill(
            &self.doc,
            part,
            &style,
            "",
            Some(&instrument.manifest),
            Some(&instrument.constants),
        )?;
        let planners = self.lib.planners(&instrument.family)?;
        let planned = match &instrument.kind {
            lib::Kind::Strings { .. } => {
                let opts = self.knobs.options(&planners)?;
                service::plan_part(&filled, instrument.profile()?, &opts, None)?
            }
            // a wind's and the harp's only planner is the timing (the strings' knobs are theirs)
            lib::Kind::Wind { .. } | lib::Kind::Harp { .. } => {
                service::plan_timed(&filled, &self.knobs.wind_options(&planners)?, None)?
            }
        };
        Ok(Planned {
            info,
            instrument,
            planned,
            opts: lower::Opts::new(&self.knobs, &style),
            levels: style.levels.value.clone(),
        })
    }

    /// The view of a part (None: the first).
    pub fn view(&self, part: Option<&str>) -> Result<View, String> {
        let parts = self.parts();
        let id = match part {
            Some(p) => p.to_string(),
            None => parts
                .first()
                .map(|p| p.id.clone())
                .ok_or("the score has no part with music (a \\tutti header's part line)")?,
        };
        let p = self.plan(&id)?;
        let mv = unfold::unfold(&self.doc, &id, false, None)?;
        let line = self.doc.part_items(&id).map(|i| crate::edit::Line::read(i));
        let (written, locked) = match line {
            Some(Ok(l)) => (l.end.to_f64(), None),
            Some(Err(what)) => (0.0, Some(what)),
            None => (0.0, Some("no music".to_string())),
        };
        let bars = bars_of(&mv, &p.planned.part, written);
        let planners = self.lib.planners(&p.instrument.family)?;
        let mut part = p.planned.part;
        dedup(&mut part.findings);
        Ok(View {
            revision: self.revision,
            file: self.path.as_ref().map(|p| p.display().to_string()),
            title: self
                .doc
                .header_field("title")
                .unwrap_or_default()
                .to_string(),
            modified: self.modified(),
            parts,
            part,
            times_s: p.planned.times_s,
            timing: p.planned.timing,
            bars,
            locked,
            instrument: instrument_info(&p.instrument),
            knobs: self.knobs.clone(),
            // a wind and the harp choose their timing alone
            choices: if p.instrument.is_wind() || p.instrument.is_harp() {
                Choices {
                    fingering: vec![],
                    vibrato: vec![],
                    timing: planners.timing.0.keys().cloned().collect(),
                    gestures: vec![],
                }
            } else {
                Choices {
                    fingering: planners.fingering_names.clone(),
                    vibrato: planners.vibrato_names.clone(),
                    timing: planners.timing.0.keys().cloned().collect(),
                    gestures: planners.gestures.styles.keys().cloned().collect(),
                }
            },
            can_undo: !self.undo.is_empty(),
            can_redo: !self.redo.is_empty(),
            text: self.text(),
            dynamics: p.levels,
            lowered_marks: if p.instrument.is_wind() {
                crate::lower_wind::LOWERED_MARKS
            } else if p.instrument.is_harp() {
                crate::lower_harp::LOWERED_MARKS
            } else {
                lower::LOWERED_MARKS
            }
            .iter()
            .map(|m| m.to_string())
            .collect(),
        })
    }

    /// The header's entries (for the edits that add a part or a title).
    pub fn header(&self) -> Vec<&HeaderEntry> {
        self.doc
            .items
            .iter()
            .filter_map(|t| match t {
                Top::Header { entries } => Some(entries.iter()),
                _ => None,
            })
            .flatten()
            .collect()
    }
}

/// The text of a new score: one part of empty bars.
pub fn new_score(
    title: &str,
    part: &str,
    instrument: &str,
    time: (u32, u32),
    bpm: u32,
    bars: u32,
) -> String {
    let len = Q::new(4 * time.0 as i64, time.1 as i64);
    let rest = [1u32, 2, 4, 8, 16]
        .iter()
        .find_map(|&base| {
            (0..2u8).find_map(|dots| {
                let d = tutti_score::ast::Dur { base, dots };
                (d.quarters() == len).then(|| format!("R{}", d.ly()))
            })
        })
        .unwrap_or_else(|| format!("R{}*{}", time.1, time.0));
    let mut out = format!(
        "\\tutti {{\n  format = \"{}\"\n  title = \"{}\"\n  part {part} {instrument} solo\n}}\n\n\
         {part} = {{\n  \\time {}/{} \\tempo 4 = {bpm}\n",
        tutti_score::FORMAT,
        title.replace('"', "'"),
        time.0,
        time.1
    );
    for _ in 0..bars.max(1) {
        out.push_str(&format!("  {rest} |\n"));
    }
    out.push_str("}\n");
    out
}

fn dedup(f: &mut Vec<Finding>) {
    let mut seen: Vec<Finding> = vec![];
    f.retain(|x| {
        if seen.contains(x) {
            false
        } else {
            seen.push(x.clone());
            true
        }
    });
}

/// The printed bars from the first through the last note's (by the meter; an upbeat is bar 0).
fn bars_of(mv: &unfold::Movement, part: &Interpreted, written: f64) -> Vec<Bar> {
    let end = part
        .notes
        .iter()
        .map(|n| (n.wpos + n.beats).to_f64())
        .fold(written, f64::max);
    let mut out: Vec<Bar> = vec![];
    for (i, (start, len, first)) in mv.meter.iter().enumerate() {
        let (start, len) = (start.to_f64(), len.to_f64());
        if len <= 0.0 {
            continue;
        }
        // a signature holds until the next one; the last through the last note's bar
        let next = mv.meter.get(i + 1).map(|m| m.0.to_f64());
        let until = next.unwrap_or(end);
        let mut k = 0;
        while start + k as f64 * len < until - 1e-9 || (next.is_none() && out.is_empty()) {
            let s = start + k as f64 * len;
            out.push(Bar {
                number: first + k + mv.bar_offset,
                start_q: s,
                len_q: next.map_or(len, |u| len.min(u - s)),
            });
            k += 1;
        }
    }
    out
}

/// Every note's own `string` is one of the instrument's and reaches the note: the player has no
/// place for a pitch below a string's open one, and plays nothing there.
fn strings_reach(p: &Planned) -> Result<(), String> {
    let strings = &p.instrument.manifest.strings;
    for n in &p.planned.part.notes {
        let Some(r) = n.fields.get("string") else {
            continue;
        };
        if matches!(r.from, Provenance::Planned { .. }) {
            continue;
        }
        let name = r.value.as_str().unwrap_or_default();
        let Some(s) = strings.iter().find(|s| s.name.eq_ignore_ascii_case(name)) else {
            let names: Vec<&str> = strings.iter().map(|s| s.name.as_str()).collect();
            return Err(format!(
                "{}: string={name:?}: the {}'s strings are {}",
                n.address,
                p.instrument.name,
                names.join(", ")
            ));
        };
        // (a chord's strings are the player's: one name can't place its notes)
        if n.chord.len() < 2 && n.midi < s.open_midi {
            return Err(format!(
                "{}: string={name}: the note lies below the open {} string",
                n.address, s.name
            ));
        }
    }
    Ok(())
}

fn instrument_info(inst: &Instrument) -> InstrumentInfo {
    let mut terms = vec![];
    for t in vocab::TERMS {
        let Some(st) = inst.manifest.terms.get(t.key) else {
            continue;
        };
        let (kind, words, unit) = match t.kind {
            Kind::Flag => ("flag", vec![], ""),
            Kind::Words(w) => ("words", w.iter().map(|s| s.to_string()).collect(), ""),
            Kind::Number(u) => ("number", vec![], u),
            Kind::Pitch => ("pitch", vec![], ""),
            Kind::Text => ("text", vec![], ""),
        };
        terms.push(TermInfo {
            key: t.key.to_string(),
            layer: match t.layer {
                Layer::Written => "written",
                Layer::Extended => "extended",
            }
            .to_string(),
            kind: kind.to_string(),
            words,
            unit: unit.to_string(),
            meaning: t.meaning.to_string(),
            print: t.print.map(str::to_string),
            status: st.status.clone(),
            values: st.values.clone(),
            range: st.range,
            fallback: st.fallback.clone(),
            lowered: if inst.is_wind() {
                crate::lower_wind::LOWERED.contains(&t.key)
            } else if inst.is_harp() {
                crate::lower_harp::LOWERED.contains(&t.key)
            } else {
                lower::LOWERED.contains(&t.key)
            },
        });
    }
    InstrumentInfo {
        name: inst.name.clone(),
        family: inst.family.clone(),
        strings: inst
            .manifest
            .strings
            .iter()
            .map(|s| (s.name.clone(), s.open_midi))
            .collect(),
        range: inst.range,
        terms,
    }
}

/// The knobs from a JSON object holding some of them (the rest stay).
pub fn merge_knobs(knobs: &Knobs, patch: &Value) -> Result<Knobs, String> {
    let mut v = serde_json::to_value(knobs).map_err(|e| e.to_string())?;
    let (Some(obj), Some(p)) = (v.as_object_mut(), patch.as_object()) else {
        return Err("the knobs are an object".into());
    };
    for (k, x) in p {
        if !obj.contains_key(k) {
            return Err(format!("no knob {k:?}"));
        }
        obj.insert(k.clone(), x.clone());
    }
    serde_json::from_value(v).map_err(|e| format!("the knobs: {e}"))
}

/// The settings a take's cache keys on beside the notes: every knob.
pub fn knobs_key(knobs: &Knobs) -> BTreeMap<String, Value> {
    serde_json::to_value(knobs)
        .ok()
        .and_then(|v| v.as_object().cloned())
        .map(|o| o.into_iter().collect())
        .unwrap_or_default()
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    const SCORE: &str = "\\tutti {\n  format = \"tutti-score 1.0\"\n  part vn violin solo\n}\n\n\
        vn = {\n  \\time 4/4 \\tempo 4 = 80\n  e''4\\mf d''4 a'4 g4 |\n}\n";

    #[test]
    fn a_string_that_cannot_reach_its_note_is_refused() {
        let lib = Arc::new(Library::new(Library::default_root()).unwrap());
        let mut s = Session::from_text(lib, SCORE).unwrap();
        let set = |at: &str, v: &str| json!({"op": "set", "at": [at], "key": "string", "value": v});
        // E5 on the A, D or G string, and back on its own
        for name in ["A", "D", "G", "E"] {
            s.edit("vn", &set("0", name)).unwrap();
        }
        // D5 lies below the open E; the player would play nothing there
        let e = s.edit("vn", &set("1", "E")).unwrap_err();
        assert!(e.contains("below the open E string"), "{e}");
        let e = s.edit("vn", &set("3", "D")).unwrap_err();
        assert!(e.contains("below the open D string"), "{e}");
        // a string the violin doesn't have
        let e = s.edit("vn", &set("2", "C")).unwrap_err();
        assert!(e.contains("G, D, A, E"), "{e}");
        // a refused edit leaves the score as it was
        let p = s.plan("vn").unwrap();
        assert!(!p.planned.part.notes[1].fields.contains_key("string"));
    }

    fn pins_of(s: &Session, part: &str, index: usize, x: f64, a: f64) -> Vec<Pin> {
        let p = s.plan(part).unwrap();
        let n = &p.planned.part.notes[index];
        [("start_x", x), ("attack_x", a)]
            .into_iter()
            .map(|(key, value)| Pin {
                wpos: n.wpos,
                address: n.address.clone(),
                key: key.to_string(),
                value: Some(value),
            })
            .collect()
    }

    #[test]
    fn pins_are_one_edit_on_the_notes() {
        let lib = Arc::new(Library::new(Library::default_root()).unwrap());
        let mut s = Session::from_text(lib, SCORE).unwrap();
        let before = s.text();
        let mut pins = pins_of(&s, "vn", 0, 1.449, 2.0);
        pins.extend(pins_of(&s, "vn", 3, 0.5, 1.0));
        s.pin("vn", &pins).unwrap();
        let text = s.text();
        assert!(
            text.contains("e''4\\mf@{ start_x=1.449 attack_x=2.0 }"),
            "{text}"
        );
        let p = s.plan("vn").unwrap();
        let f = |i: usize, k: &str| p.planned.part.notes[i].fields[k].value.as_f64();
        assert_eq!(
            (f(0, "start_x"), f(0, "attack_x")),
            (Some(1.449), Some(2.0))
        );
        assert_eq!((f(3, "start_x"), f(3, "attack_x")), (Some(0.5), Some(1.0)));
        // the take plays them: the lowering's `starts`, and the pinned `attack_x`
        let low = lower::lower(&p.planned, None, &p.opts).unwrap();
        let starts = low.request["starts"].as_array().unwrap();
        assert_eq!(starts.len(), 2);
        assert_eq!(starts[0][1], json!(1.449));
        let g = low.request["gestures"].as_array().unwrap();
        assert_eq!(g[0][1], json!(2.0));
        // one undo takes all of them back
        assert!(s.undo());
        assert_eq!(s.text(), before);
        // a value the vocabulary refuses keeps none of them
        let mut bad = pins.clone();
        bad[1].key = "vib".into();
        assert!(s.pin("vn", &bad).is_err());
        assert_eq!(s.text(), before);
    }

    #[test]
    fn a_part_the_line_cannot_hold_takes_its_pins_as_edit_lines() {
        const TRIPLET: &str = "\\tutti {\n  format = \"tutti-score 1.0\"\n  part vn violin solo\n}\n\n\
            vn = {\n  \\time 4/4 \\tempo 4 = 80\n  g4\\mf r4 \\tuplet 3/2 { a8 b8 c'8 } d'4 |\n}\n";
        let lib = Arc::new(Library::new(Library::default_root()).unwrap());
        let mut s = Session::from_text(lib, TRIPLET).unwrap();
        assert!(s.view(None).unwrap().locked.is_some());
        let pins = pins_of(&s, "vn", 0, 1.3, 2.0);
        s.pin("vn", &pins).unwrap();
        let text = s.text();
        assert!(text.contains("\\edits vn {"), "{text}");
        let p = s.plan("vn").unwrap();
        let n = &p.planned.part.notes[0];
        assert_eq!(n.fields["start_x"].value.as_f64(), Some(1.3));
        assert_eq!(n.fields["attack_x"].value.as_f64(), Some(2.0));
    }
}
