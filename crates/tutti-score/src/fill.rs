//! The defaults step (docs/orchestration/SCORE_FORMAT.md "Fill"): a part and a style in, the
//! interpreted part out: every field the score and its edits settle, and the style's defaults
//! where the score is silent, each with its provenance. No planner runs here (fingering, bowing,
//! vibrato, timing are SR7's services) and nothing is played.
//!
//! The rules port today's glue, each citing it: `scripts/strings/violin_tchaikovsky.py`'s
//! `build()` and `dynamics()` (levels, hairpins, the dots, marcato, trills), and
//! `tutti/strings/violin/score.py` (tenuto, accent: read at lowering from the note's marks).
//!
//! Interpreted fields are vocabulary terms (`vocab::TERMS`), values typed: numbers as numbers,
//! pitches as written MIDI numbers, words and text as strings, flags as `true`.

use crate::ast::{Attr, Doc};
use crate::manifest::Manifest;
use crate::pitch::Pitch;
use crate::rational::Q;
use crate::unfold::{Field, Finding, Origin, Played, unfold};
use crate::vocab;
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::collections::{BTreeMap, BTreeSet};

/// A style's value with its source.
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Sourced<T> {
    pub value: T,
    pub source: String,
}

/// A technique word's reading: from the text on, `set`'s keys hold until another word changes
/// them.
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct LexEntry {
    /// "contains" | "starts" (the text lower-cased)
    #[serde(rename = "match")]
    pub how: String,
    pub words: Vec<String>,
    /// key -> value; "" ends the key's passage
    pub set: BTreeMap<String, String>,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Chords {
    /// a solo part's chords: "double_stop"
    pub solo: String,
    /// a section's: "divisi" or "double_stop"
    pub section: String,
    /// a double stop of this many notes or more is rolled
    pub rolled_from: usize,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Trill {
    /// the upper note from the key signature (and the trill's accidental)
    pub from_key: bool,
    /// without a key: this many semitones up
    pub fallback_semitones: i32,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ShortDots {
    /// a dot too short for the staccato's stop: "detache" (the dot dropped), "spiccato",
    /// "staccato" (kept)
    pub policy: String,
    /// the player's constants that time the staccato's stop: the shortest dotted note kept is
    /// stop_s / (1 - share)
    pub stop_s: String,
    pub share: String,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Style {
    pub style: String,
    pub family: String,
    #[serde(default)]
    pub note: String,
    pub levels: Sourced<BTreeMap<String, f64>>,
    pub first_level: Sourced<String>,
    pub hairpin_step: Sourced<f64>,
    pub level_clamp: Sourced<[f64; 2]>,
    pub grace_s: Sourced<f64>,
    pub tenuto_vel: Sourced<f64>,
    pub accent_vel: Sourced<f64>,
    pub accent_s: Sourced<f64>,
    pub short_dots: Sourced<ShortDots>,
    pub marcato: Sourced<String>,
    pub dots_under_slur: Sourced<String>,
    pub chords: Sourced<Chords>,
    pub trill: Sourced<Trill>,
    pub tempo_words: Sourced<BTreeMap<String, f64>>,
    pub lexicon: Sourced<Vec<LexEntry>>,
    pub planners: Sourced<Value>,
    /// A wind's tongued note with no length mark and not slurred into the next: the player's
    /// mark it is played with (the woodwinds' styles: K. 622's `nonleg`; the user, 2026-12-15,
    /// docs/woodwind/WR4_HANDOFF.md). None for the bowed strings.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub unmarked: Option<Sourced<String>>,
}

/// Where a value came from.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case")]
pub enum Provenance {
    /// the notation itself (the mark it read)
    Written { mark: String },
    /// a style's rule (from nothing, or reading a written mark: `read`)
    Default {
        style: String,
        version: String,
        rule: String,
        #[serde(default, skip_serializing_if = "String::is_empty")]
        read: String,
    },
    /// the user's
    Edit { origin: Origin },
    /// a planner's, inside the pins (`tutti-plan`): the rule (its style), why, the costs it
    /// weighed and the next best choice; never stored unless accepted (then an edit)
    Planned {
        planner: String,
        version: String,
        rule: String,
        why: String,
        #[serde(default, skip_serializing_if = "BTreeMap::is_empty")]
        terms: BTreeMap<String, f64>,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        alternative: Option<Alternative>,
    },
}

/// A planner's next best choice for a field, and what it would cost over the plan's.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Alternative {
    pub value: Value,
    pub extra_cost: f64,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Resolved {
    pub value: Value,
    pub from: Provenance,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct INote {
    pub address: String,
    /// played quarters from the start
    pub onset: Q,
    pub beats: Q,
    /// written quarters from the start
    pub wpos: Q,
    /// the played bar (repeats unfolded, as `Played.bar`) and the quarters into it
    pub bar: i64,
    pub beat: Q,
    /// the written place: the printed bar (the number the score's bar marks use: `phrase=`,
    /// `rall=`, `tonic=`) and the quarters into it, by the meter (a bar of any length)
    #[serde(default)]
    pub wbar: i64,
    #[serde(default)]
    pub wbeat: Q,
    /// slurred to the note before (one bow stroke with it)
    pub slurred: bool,
    pub midi: i32,
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub chord: Vec<i32>,
    /// the written marks as read (edits' added marks in, suppressed ones out): what lowering
    /// reads with the style's constants (`accent`, `tenuto`, `fermata`, ...)
    pub marks: Vec<String>,
    pub fields: BTreeMap<String, Resolved>,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Point {
    /// quarters from the start (played for levels, written for tempo marks)
    pub at: f64,
    pub value: f64,
    pub from: Provenance,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Interpreted {
    pub part: String,
    pub instrument: String,
    /// "solo" | "section"
    pub kind: String,
    pub style: String,
    pub style_version: String,
    pub notes: Vec<INote>,
    /// the level's breakpoints, linear between (the score's dynamics as the style reads them)
    pub levels: Vec<Point>,
    /// the tempo, quarters a minute, from each mark on
    pub tempo: Vec<Point>,
    pub whole_part: BTreeMap<String, Resolved>,
    /// the phrases marked (`B@0 phrase=LAST`: `Piece.phrases`), by printed bar, in bar order
    #[serde(default)]
    pub phrases: Vec<Phrase>,
    /// the bars with a rall. (`B@0 rall=FACTOR`: `Piece.rall`), in bar order
    #[serde(default)]
    pub ralls: Vec<Rall>,
    /// the key signatures, sounding (the timing rules' tonic where no `tonic=` edit holds)
    #[serde(default)]
    pub keys: Vec<KeyAt>,
    /// the passage's tonic from a bar on (`B@0 tonic=d`: the harmony a key signature doesn't
    /// show; the scripts' `KEYS` tables), in bar order
    #[serde(default)]
    pub tonics: Vec<TonicAt>,
    /// the bar lengths: (written quarters from the start, the bar's length in quarters) from
    /// each time signature on
    #[serde(default)]
    pub meter: Vec<(f64, f64)>,
    pub findings: Vec<Finding>,
}

/// A rall. through a bar (printed number), to `factor` x the tempo at its end.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Rall {
    pub bar: i64,
    pub factor: f64,
    pub from: Provenance,
}

/// A key signature from a written position (quarters): its sounding tonic (a pitch class) and
/// mode.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct KeyAt {
    pub at: f64,
    pub tonic: i32,
    pub mode: String,
    pub from: Provenance,
}

/// The passage's tonic (a sounding pitch class) from a bar (printed number) on.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct TonicAt {
    pub bar: i64,
    pub tonic: i32,
    pub from: Provenance,
}

/// A phrase from its first bar to its last (both printed numbers, as `INote.bar`).
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Phrase {
    pub first: i64,
    pub last: i64,
    pub from: Provenance,
}

const MAJOR: [i32; 7] = [0, 2, 4, 5, 7, 9, 11];
const MINOR: [i32; 7] = [0, 2, 3, 5, 7, 8, 10];

/// The pitch classes of a key signature (written), or None for a mode we don't read.
fn scale_of(tonic: &Pitch, mode: &str) -> Option<BTreeSet<i32>> {
    let steps = match mode {
        "major" | "ionian" => MAJOR,
        "minor" | "aeolian" => MINOR,
        _ => return None,
    };
    let t = tonic.midi().rem_euclid(12);
    Some(steps.iter().map(|s| (t + s) % 12).collect())
}

/// `violin_tchaikovsky.trill_aux`: the scale's next note above, moved by the trill's accidental.
fn trill_aux(m: i32, marks: &BTreeSet<String>, scale: &BTreeSet<i32>) -> i32 {
    let mut aux = [1, 2]
        .iter()
        .map(|k| m + k)
        .find(|a| scale.contains(&a.rem_euclid(12)))
        .unwrap_or(m + 2);
    let step = aux - m;
    if marks.contains("trillflat") && step == 2 {
        aux -= 1;
    } else if step == 1
        && (marks.contains("trillsharp")
            || (marks.contains("trillnatural") && !scale.contains(&(m + 2).rem_euclid(12))))
    {
        aux += 1;
    }
    aux
}

struct Ctx<'a> {
    style: &'a Style,
    version: &'a str,
}

impl Ctx<'_> {
    fn def(&self, rule: &str, read: &str) -> Provenance {
        Provenance::Default {
            style: self.style.style.clone(),
            version: self.version.to_string(),
            rule: rule.into(),
            read: read.into(),
        }
    }
}

/// The marks a note's edits add (`accent`, `dyn=p`, `hairpin=<`) or suppress (`-accent`).
fn effective_marks(n: &Played) -> (BTreeSet<String>, BTreeMap<String, Origin>) {
    let mut marks = n.marks.clone();
    let mut by_edit = BTreeMap::new();
    for f in &n.fields {
        let Attr { key, value } = &f.attr;
        if let Some(m) = key.strip_prefix('-') {
            marks.remove(m);
            marks.remove(&format!("dyn:{m}"));
            if m == "dyn" {
                marks.retain(|x| !x.starts_with("dyn:"));
            }
            if m == "hairpin" {
                marks.retain(|x| !x.starts_with("hairpin:"));
            }
            continue;
        }
        let add = match (key.as_str(), value) {
            ("dyn", Some(v)) => Some(format!("dyn:{v}")),
            ("hairpin", Some(v)) => Some(match v.as_str() {
                "<" => "hairpin:<".to_string(),
                ">" => "hairpin:>".to_string(),
                _ => "hairpin:end".to_string(),
            }),
            (k, None) if vocab::is_mark(k) => Some(k.to_string()),
            _ => None,
        };
        if let Some(m) = add {
            marks.insert(m.clone());
            by_edit.insert(m, f.origin.clone());
        }
    }
    (marks, by_edit)
}

/// Interpolate sorted breakpoints, as numpy's `interp` (held past the ends).
fn interp(points: &[Point], x: f64) -> Option<(f64, Provenance)> {
    let first = points.first()?;
    if x <= first.at {
        return Some((first.value, first.from.clone()));
    }
    for w in points.windows(2) {
        let (a, b) = (&w[0], &w[1]);
        if x < b.at {
            let u = if b.at > a.at {
                (x - a.at) / (b.at - a.at)
            } else {
                1.0
            };
            return Some((a.value + u * (b.value - a.value), a.from.clone()));
        }
    }
    let last = points.last()?;
    Some((last.value, last.from.clone()))
}

fn is_trill(marks: &BTreeSet<String>) -> bool {
    ["trill", "trillflat", "trillsharp", "trillnatural"]
        .iter()
        .any(|m| marks.contains(*m))
}

/// Fill one part. `constants`: the instrument's player constants (`player.json`'s), for the rules
/// that read them (the staccato's stop).
pub fn fill(
    doc: &Doc,
    part: &str,
    style: &Style,
    style_version: &str,
    manifest: Option<&Manifest>,
    constants: Option<&BTreeMap<String, f64>>,
) -> Result<Interpreted, String> {
    let mv = unfold(doc, part, false, None)?;
    let cx = Ctx {
        style,
        version: style_version,
    };
    let mut findings = mv.findings.clone();
    let mut warn = |level: &str, addr: Option<String>, msg: String| {
        findings.push(Finding::new(level, part, addr, msg));
    };
    let header = doc.header_parts();
    let me = header.iter().find(|(id, _, _)| *id == part);
    let instrument = me.map_or(String::new(), |p| p.1.to_string());
    let kind = me
        .and_then(|p| {
            p.2.iter()
                .find(|a| a.value.is_none() && (a.key == "solo" || a.key == "section"))
                .map(|a| a.key.clone())
        })
        .unwrap_or_else(|| "solo".into());
    if let Some(m) = manifest
        && m.family != style.family
    {
        warn(
            "error",
            None,
            format!(
                "the style {} is for {}, the {} is {}",
                style.style, style.family, m.instrument, m.family
            ),
        );
    }

    // ---- the whole part's edits ----
    let mut whole: BTreeMap<String, Resolved> = BTreeMap::new();
    for f in &mv.whole_part {
        if let Err(e) = vocab::check(&f.attr.key, f.attr.value.as_deref()) {
            warn("error", Some("*".into()), e);
            continue;
        }
        whole.insert(
            f.attr.key.clone(),
            Resolved {
                value: attr_value(&f.attr),
                from: Provenance::Edit {
                    origin: f.origin.clone(),
                },
            },
        );
    }

    // ---- tempo: printed metronome marks, else the style's words; edits win ----
    let mut tempo: Vec<Point> = vec![];
    for (at, unit, bpm, words) in &mv.tempi {
        let x = at.to_f64();
        if let (Some(u), Some(b)) = (unit, bpm) {
            tempo.push(Point {
                at: x,
                value: *b as f64 * u.to_f64(),
                from: Provenance::Written {
                    mark: format!("\\tempo {u}={b}"),
                },
            });
            continue;
        }
        let key = words.trim().trim_end_matches('.').to_lowercase();
        match style.tempo_words.value.get(&key) {
            Some(v) => tempo.push(Point {
                at: x,
                value: *v,
                from: cx.def("tempo_words", words),
            }),
            None => warn(
                "warning",
                None,
                format!(
                    "no tempo for \"{words}\" in {} (no metronome mark printed)",
                    style.style
                ),
            ),
        }
    }
    for a in &mv.at_edits {
        for f in &a.fields {
            if f.attr.key == "tempo_bpm"
                && let Some(v) = f.attr.value.as_deref().and_then(vocab::number)
            {
                tempo.push(Point {
                    at: a.at.to_f64(),
                    value: v,
                    from: Provenance::Edit {
                        origin: f.origin.clone(),
                    },
                });
            }
        }
    }
    let mut phrases = vec![];
    for a in &mv.at_edits {
        for f in a.fields.iter().filter(|f| f.attr.key == "phrase") {
            match f.attr.value.as_deref().and_then(vocab::number) {
                Some(v) if v.fract() == 0.0 && v as i64 >= a.bar => phrases.push(Phrase {
                    first: a.bar,
                    last: v as i64,
                    from: Provenance::Edit {
                        origin: f.origin.clone(),
                    },
                }),
                _ => warn(
                    "warning",
                    None,
                    format!(
                        "bar {}: phrase= wants its last bar, from this one on",
                        a.bar
                    ),
                ),
            }
        }
    }
    phrases.sort_by_key(|p| (p.first, p.last));
    let mut ralls = vec![];
    let mut tonics = vec![];
    for a in &mv.at_edits {
        for f in &a.fields {
            let from = Provenance::Edit {
                origin: f.origin.clone(),
            };
            let v = f.attr.value.as_deref();
            match f.attr.key.as_str() {
                "rall" => match v.and_then(vocab::number) {
                    Some(factor) if factor > 0.0 => ralls.push(Rall {
                        bar: a.bar,
                        factor,
                        from,
                    }),
                    _ => warn(
                        "warning",
                        None,
                        format!("bar {}: rall= wants the tempo factor at its end", a.bar),
                    ),
                },
                "tonic" => match v.and_then(vocab::pitch) {
                    Some(p) => tonics.push(TonicAt {
                        bar: a.bar,
                        tonic: (p.midi() + mv.transposition).rem_euclid(12),
                        from,
                    }),
                    None => warn(
                        "warning",
                        None,
                        format!("bar {}: tonic= wants a pitch name (d, fis, bes)", a.bar),
                    ),
                },
                _ => {}
            }
        }
    }
    ralls.sort_by_key(|r| r.bar);
    tonics.sort_by_key(|t| t.bar);
    let keys: Vec<KeyAt> = mv
        .keys
        .iter()
        .map(|(at, tonic, mode)| KeyAt {
            at: at.to_f64(),
            tonic: (tonic.midi() + mv.transposition).rem_euclid(12),
            mode: mode.clone(),
            from: Provenance::Written {
                mark: format!("\\key {} \\{mode}", crate::format::pitch_ly(tonic)),
            },
        })
        .collect();
    let meter: Vec<(f64, f64)> = mv
        .meter
        .iter()
        .map(|(at, len, _)| (at.to_f64(), len.to_f64()))
        .collect();
    if let Some(r) = whole.get("tempo_bpm")
        && let Some(v) = r.value.as_f64()
    {
        tempo = vec![Point {
            at: 0.0,
            value: v,
            from: r.from.clone(),
        }];
    }
    tempo.sort_by(|a, b| a.at.total_cmp(&b.at));
    if tempo.is_empty() {
        warn(
            "warning",
            None,
            "no tempo: the rules that time notes (the short dots) are not applied".into(),
        );
    }
    let tempo_at = |x: f64| -> Option<f64> {
        tempo
            .iter()
            .rev()
            .find(|p| p.at <= x + 1e-12)
            .or(tempo.first())
            .map(|p| p.value)
    };

    // ---- the levels: violin_tchaikovsky.dynamics() ----
    let eff: Vec<(BTreeSet<String>, BTreeMap<String, Origin>)> =
        mv.notes.iter().map(effective_marks).collect();
    let lv = &style.levels.value;
    let [lo, hi] = style.level_clamp.value;
    let clamp = |x: f64| x.max(lo).min(hi);
    let from_dyn = |d: &str, by: &BTreeMap<String, Origin>| -> Provenance {
        match by.get(&format!("dyn:{d}")) {
            Some(o) => Provenance::Edit { origin: o.clone() },
            None => cx.def("levels", &format!("\\{d}")),
        }
    };
    let dyn_of = |marks: &BTreeSet<String>| -> Vec<String> {
        marks
            .iter()
            .filter_map(|m| m.strip_prefix("dyn:"))
            .map(str::to_string)
            .collect()
    };
    let mut levels: Vec<Point> = vec![];
    let mut unknown_dyn = BTreeSet::new();
    if let (Some(first_note), Some(last)) = (mv.notes.first(), mv.notes.last()) {
        let main = mv.notes.iter().position(|n| n.grace.is_none()).unwrap_or(0);
        let first = dyn_of(&eff[main].0)
            .into_iter()
            .find(|d| lv.contains_key(d));
        let x0 = first_note.onset.to_f64();
        let mut level = match first {
            Some(d) => {
                levels.push(Point {
                    at: x0,
                    value: lv[&d],
                    from: from_dyn(&d, &eff[main].1),
                });
                lv[&d]
            }
            None => {
                let d = &style.first_level.value;
                let v = *lv
                    .get(d)
                    .ok_or("the style's first level is not in its levels")?;
                levels.push(Point {
                    at: x0,
                    value: v,
                    from: cx.def("first_level", ""),
                });
                v
            }
        };
        // (start, level, direction) of a hairpin or a "cresc." / "dim." waiting for its end
        let mut ramp: Option<(f64, f64, f64)> = None;
        for (n, (marks, by)) in mv.notes.iter().zip(&eff) {
            let on = n.onset.to_f64();
            let all = dyn_of(marks);
            for d in &all {
                if !lv.contains_key(d) {
                    unknown_dyn.insert(d.clone());
                }
            }
            let dy = all.iter().find(|d| lv.contains_key(*d));
            let texts: Vec<String> = marks
                .iter()
                .filter_map(|m| m.strip_prefix("text:"))
                .map(|t| t.to_lowercase())
                .collect();
            let ends = marks.contains("hairpin:end")
                || dy.is_some()
                || marks.contains("hairpin:<")
                || marks.contains("hairpin:>");
            if let Some((r_on, r_level, r_dir)) = ramp
                && ends
                && on > r_on
            {
                let (target, from) = match dy {
                    Some(d) => (lv[d], from_dyn(d, by)),
                    None => (
                        clamp(r_level + r_dir * style.hairpin_step.value),
                        cx.def("hairpin_step", "a hairpin with no dynamic after it"),
                    ),
                };
                levels.push(Point {
                    at: r_on,
                    value: r_level,
                    from: cx.def("hairpin", "the hairpin's start"),
                });
                levels.push(Point {
                    at: on,
                    value: target,
                    from,
                });
                level = target;
                ramp = None;
            }
            if let Some(d) = dy {
                let new = lv[d];
                if new != level {
                    levels.push(Point {
                        at: on - 1e-3,
                        value: level,
                        from: cx.def("levels", "held to the next dynamic"),
                    });
                }
                levels.push(Point {
                    at: on,
                    value: new,
                    from: from_dyn(d, by),
                });
                level = new;
            }
            let up = marks.contains("hairpin:<") || texts.iter().any(|t| t.starts_with("cresc"));
            let down = marks.contains("hairpin:>") || texts.iter().any(|t| t.starts_with("dim"));
            if up || down {
                ramp = Some((on, level, if up { 1.0 } else { -1.0 }));
            }
        }
        let end = (last.onset + last.beats).to_f64();
        if let Some((r_on, r_level, r_dir)) = ramp {
            levels.push(Point {
                at: r_on,
                value: r_level,
                from: cx.def("hairpin", "the hairpin's start"),
            });
            level = clamp(r_level + r_dir * style.hairpin_step.value);
        }
        levels.push(Point {
            at: end,
            value: level,
            from: cx.def("levels", "held to the end"),
        });
    }
    for d in &unknown_dyn {
        warn(
            "warning",
            None,
            format!(
                "{} has no level for \\{d}: the level holds there",
                style.style
            ),
        );
    }
    // the level edits, a note's and a position's: the edit's level from there
    let mut level_edits: Vec<(f64, &Field)> = vec![];
    for n in &mv.notes {
        for f in n.fields.iter().filter(|f| f.attr.key == "level") {
            level_edits.push((n.onset.to_f64(), f));
        }
    }
    for a in &mv.at_edits {
        for f in a.fields.iter().filter(|f| f.attr.key == "level") {
            level_edits.push((a.at.to_f64(), f));
        }
    }
    for (at, f) in level_edits {
        if let Some(v) = f.attr.value.as_deref().and_then(vocab::number) {
            // it replaces the written or default level there, not another edit: two edits at
            // one place are a step (the ramp to the first, then the second: `np.interp`'s)
            levels
                .retain(|p| (p.at - at).abs() > 1e-9 || matches!(p.from, Provenance::Edit { .. }));
            levels.push(Point {
                at,
                value: v,
                from: Provenance::Edit {
                    origin: f.origin.clone(),
                },
            });
        }
    }
    levels.sort_by(|a, b| a.at.total_cmp(&b.at));
    // an edit's level holds until the next written dynamic: the style's held points after it
    // (held to the next dynamic, held to the end, a hairpin's start) take its level, as
    // `score.velocity` holds a Piece's breakpoints (before: they kept the written level, so a
    // part levelled by edits fell back to the style's first level at its end)
    // A written dynamic's own point is the style's too (rule "levels", reading the mark): it
    // ends the hold (before 2026-12-12 it was taken for a held point, so every dynamic written
    // after a level edit played at the edit's level).
    let mut held: Option<f64> = None;
    for p in levels.iter_mut() {
        match &p.from {
            Provenance::Edit { .. } => held = Some(p.value),
            Provenance::Default { rule, read, .. }
                if (rule == "levels" || rule == "hairpin") && !read.starts_with('\\') =>
            {
                if let Some(v) = held {
                    p.value = v;
                }
            }
            _ => held = None,
        }
    }

    // ---- the notes ----
    let short_s = constants.and_then(|c| {
        let sd = &style.short_dots.value;
        match (c.get(&sd.stop_s), c.get(&sd.share)) {
            (Some(stop), Some(share)) if *share < 1.0 => Some(stop / (1.0 - share)),
            _ => None,
        }
    });
    // the bow's stroke is the bowed strings' reading of the marks (a style that plans the
    // bowing); a wind's lowering and the harp's read the marks themselves
    // (docs/woodwind/WR4_HANDOFF.md, docs/strings/HARP_RUST_PLAN.md HR4)
    let bowed = style.family == "strings" && style.planners.value.get("bowing").is_some();
    if bowed && short_s.is_none() && eff.iter().any(|(m, _)| m.contains("staccato")) {
        warn(
            "info",
            None,
            "no player constants for the staccato's stop: every dot read as written".into(),
        );
    }
    let scale_at = |wpos: Q| -> Option<BTreeSet<i32>> {
        let (_, tonic, mode) = mv.keys.iter().rev().find(|k| k.0 <= wpos)?;
        scale_of(tonic, mode).map(|s| {
            s.iter()
                .map(|p| (p + mv.transposition).rem_euclid(12))
                .collect()
        })
    };
    let in_slur: Vec<bool> = (0..mv.notes.len())
        .map(|i| mv.notes[i].slurred || mv.notes.get(i + 1).is_some_and(|n| n.slurred))
        .collect();
    let mut lex: BTreeMap<String, (String, String)> = BTreeMap::new();
    let mut notes = vec![];
    let mut gliss_from: Option<Provenance> = None;
    for (i, (n, (marks, by))) in mv.notes.iter().zip(&eff).enumerate() {
        let addr = format!("{}.{}", n.address.0, n.address.1);
        let mut f: BTreeMap<String, Resolved> = BTreeMap::new();
        let written = |m: &str| -> Provenance {
            match by.get(m) {
                Some(o) => Provenance::Edit { origin: o.clone() },
                None => Provenance::Written { mark: m.into() },
            }
        };
        let put = |f: &mut BTreeMap<String, Resolved>, k: &str, value: Value, from| {
            f.insert(k.into(), Resolved { value, from });
        };
        // the technique words: a passage from the word on
        for t in marks.iter().filter_map(|m| m.strip_prefix("text:")) {
            let low = t.to_lowercase();
            let mut set_here = BTreeSet::new();
            for e in &style.lexicon.value {
                let hit = e.words.iter().any(|w| match e.how.as_str() {
                    "starts" => low.trim_start().starts_with(w.as_str()),
                    _ => low.contains(w.as_str()),
                });
                if !hit {
                    continue;
                }
                for (k, v) in &e.set {
                    if !set_here.insert(k.clone()) {
                        continue; // the first entry that sets a key wins
                    }
                    if v.is_empty() {
                        lex.remove(k);
                    } else {
                        lex.insert(k.clone(), (v.clone(), t.to_string()));
                    }
                }
            }
        }
        for (k, (v, read)) in &lex {
            put(&mut f, k, json!(v), cx.def("lexicon", read));
        }
        if let Some((v, from)) = interp(&levels, n.onset.to_f64()) {
            put(&mut f, "level", json!(v), from);
        }
        if let Some(from) = gliss_from.take() {
            put(&mut f, "slide", json!("gliss"), from);
        }
        // the stroke: the words' passage (pizz., col legno) unless a mark says more
        let slur = in_slur[i];
        if bowed && !f.contains_key("stroke") {
            let (v, from) = if marks.contains("staccato") {
                let secs = tempo_at(n.wpos.to_f64()).map(|b| n.beats.to_f64() * 60.0 / b);
                let short = matches!((secs, short_s), (Some(s), Some(lim)) if s < lim);
                let policy = style.short_dots.value.policy.as_str();
                if short && policy != "staccato" {
                    let v = match policy {
                        "spiccato" => "spiccato",
                        _ if slur => "legato",
                        _ => "detache",
                    };
                    (v.to_string(), cx.def("short_dots", "staccato"))
                } else if slur {
                    (
                        style.dots_under_slur.value.clone(),
                        cx.def("dots_under_slur", "staccato"),
                    )
                } else {
                    ("staccato".into(), written("staccato"))
                }
            } else if marks.contains("marcato") {
                (style.marcato.value.clone(), cx.def("marcato", "marcato"))
            } else if marks.contains("snappizzicato") {
                ("snap".into(), written("snappizzicato"))
            } else if marks.contains("stopped") {
                ("lh_pizz".into(), written("stopped"))
            } else if slur {
                ("legato".into(), written("slur"))
            } else {
                ("detache".into(), cx.def("detache", ""))
            };
            put(&mut f, "stroke", json!(v), from);
        }
        if is_trill(marks) {
            let (aux, from) = match (style.trill.value.from_key, scale_at(n.wpos)) {
                (true, Some(scale)) => (
                    trill_aux(n.midi, marks, &scale),
                    cx.def("trill_from_key", "trill"),
                ),
                _ => (
                    n.midi + style.trill.value.fallback_semitones,
                    cx.def("trill_fallback", "trill"),
                ),
            };
            put(&mut f, "trill_aux", json!(aux), from);
        }
        if let Some(t) = marks.iter().find_map(|m| m.strip_prefix("trem:")) {
            // `:32`: 32nds, 8 strokes a quarter (violin_tchaikovsky.build: int(N) // 4)
            let per_beat = t.parse::<i64>().unwrap_or(0) / 4;
            let from = written(&format!("trem:{t}"));
            put(&mut f, "trem", json!("measured"), from.clone());
            put(&mut f, "trem_per_beat", json!(per_beat), from);
        }
        if n.chord.len() < 2 {
            f.remove("chord"); // a passage's "div." reads on its chords only
        } else if !f.contains_key("chord") {
            let st = &style.chords.value;
            let mut how = if kind == "section" {
                &st.section
            } else {
                &st.solo
            }
            .clone();
            if how == "double_stop" && n.chord.len() >= st.rolled_from {
                how = "rolled".into();
            }
            put(&mut f, "chord", json!(how), cx.def("chords", &kind));
        }
        if marks.contains("flageolet") {
            put(&mut f, "harmonic", json!("natural"), written("flageolet"));
        }
        if marks.contains("harmonic") {
            put(&mut f, "harmonic", json!("artificial"), written("harmonic"));
        }
        for (m, v) in [("downbow", "down"), ("upbow", "up")] {
            if marks.contains(m) {
                put(&mut f, "bow", json!(v), written(m));
            }
        }
        if let Some(d) = marks.iter().find_map(|m| m.strip_prefix("finger:")) {
            put(&mut f, "finger", json!(d), written(&format!("finger:{d}")));
        }
        if marks.contains("open") {
            match manifest.and_then(|m| m.strings.iter().find(|s| s.open_midi == n.midi)) {
                Some(s) => put(&mut f, "string", json!(s.name), written("open")),
                None => warn(
                    "warning",
                    Some(addr.clone()),
                    "an open string's mark on a note no open string sounds (or no manifest)".into(),
                ),
            }
        }
        if let Some(g) = n.grace {
            put(
                &mut f,
                "grace_s",
                json!(style.grace_s.value),
                cx.def("grace_s", g.name()),
            );
        }
        if marks.contains("glissando") {
            gliss_from = Some(written("glissando"));
        }
        // the extended edits, last: they win
        for fl in &n.fields {
            apply_edit(fl, &mut f, &addr, &mut warn);
        }
        let (wbar, wbeat) = if mv.meter.is_empty() {
            (n.bar, n.beat)
        } else {
            let (b, q) = crate::unfold::place_in(&mv.meter, n.wpos);
            (b + mv.bar_offset, q)
        };
        notes.push(INote {
            address: addr,
            onset: n.onset,
            beats: n.beats,
            wpos: n.wpos,
            bar: n.bar,
            beat: n.beat,
            wbar,
            wbeat,
            slurred: n.slurred,
            midi: n.midi,
            chord: if n.chord.len() > 1 {
                n.chord.clone()
            } else {
                vec![]
            },
            marks: marks.iter().cloned().collect(),
            fields: f,
        });
    }
    Ok(Interpreted {
        part: part.to_string(),
        instrument,
        kind,
        style: style.style.clone(),
        style_version: style_version.to_string(),
        notes,
        levels,
        tempo,
        whole_part: whole,
        phrases,
        ralls,
        keys,
        tonics,
        meter,
        findings,
    })
}

/// A field's typed value.
pub fn attr_value(a: &Attr) -> Value {
    let Some(v) = &a.value else {
        return json!(true);
    };
    match vocab::term(&a.key).map(|t| t.kind) {
        Some(vocab::Kind::Number(_)) => vocab::number(v).map_or(json!(v), |x| json!(x)),
        Some(vocab::Kind::Pitch) => vocab::pitch(v).map_or(json!(v), |p| json!(p.midi())),
        Some(vocab::Kind::Flag) => json!(v != "false"),
        _ => json!(v),
    }
}

fn apply_edit(
    fl: &Field,
    f: &mut BTreeMap<String, Resolved>,
    addr: &str,
    warn: &mut impl FnMut(&str, Option<String>, String),
) {
    let Attr { key, value } = &fl.attr;
    match vocab::check(key, value.as_deref()) {
        Err(e) => warn("error", Some(addr.into()), e),
        // a written mark added or suppressed: read with the marks
        Ok(None) => {}
        // read with the marks and the levels
        Ok(Some(_)) if matches!(key.as_str(), "dyn" | "hairpin" | "level") => {}
        Ok(Some(_)) => {
            f.insert(
                key.clone(),
                Resolved {
                    value: attr_value(&fl.attr),
                    from: Provenance::Edit {
                        origin: fl.origin.clone(),
                    },
                },
            );
        }
    }
}

#[cfg(test)]
pub(crate) mod tests {
    use super::*;
    use crate::parse::parse;

    pub(crate) fn style() -> Style {
        let text = std::fs::read_to_string(concat!(
            env!("CARGO_MANIFEST_DIR"),
            "/../../config/styles/strings/default.json"
        ))
        .expect("config/styles/strings/default.json");
        serde_json::from_str(&text).unwrap()
    }

    fn consts() -> BTreeMap<String, f64> {
        // the violinist's (config/strings/violin/player.json): STACCATO_STOP_S, STACCATO_SHARE
        [
            ("STACCATO_STOP_S".to_string(), 0.1),
            ("STACCATO_SHARE".to_string(), 0.4),
        ]
        .into_iter()
        .collect()
    }

    #[test]
    fn the_danse_arabe_s_theme_fills() {
        let d = parse(
            "\\tutti {\n  part vnI violin section\n}\n\
             vnI = { \\clef treble \\key g \\minor \\time 3/8 \\tempo \"Commodo\" 8 = 144\n  \
             R4.^\"con sord.\" | bes'4\\p^\"molto espress.\"( c''8 | d''8) d''4( | d''8. c''16 d''8 | c''8) bes'4->_\"più f\" | }\n",
        )
        .unwrap();
        let st = style();
        let it = fill(&d, "vnI", &st, "test", None, Some(&consts())).unwrap();
        let n = &it.notes[0];
        assert_eq!(n.address, "2.1");
        assert_eq!(n.fields["mute"].value, json!("on"));
        assert!(
            matches!(&n.fields["mute"].from, Provenance::Default { rule, .. } if rule == "lexicon")
        );
        assert_eq!(n.fields["level"].value, json!(st.levels.value["p"]));
        assert_eq!(n.fields["stroke"].value, json!("legato"));
        assert_eq!(it.tempo[0].value, 72.0);
        let last = it.notes.last().unwrap();
        assert!(last.marks.contains(&"accent".to_string()));
        assert_eq!(it.kind, "section");
    }

    #[test]
    fn short_dots_trills_and_pins() {
        let d = parse(
            "\\tutti {\n  part vn violin solo\n}\n\
             vn = { \\key g \\major \\time 2/4 \\tempo \"Tempo I.\" 4 = 155 \
             g'16-. d'16-. <c'' e''>16-. d'16-. a'4-. | a'2\\trill | b'2\\trill\\trillflat | }\n\
             \\edits vn {\n  1.2 d' string=D\n  1.5 a' -staccato vib_hz=5.8\n  2.1 a' level=0.9\n}\n",
        )
        .unwrap();
        let it = fill(&d, "vn", &style(), "test", None, Some(&consts())).unwrap();
        // a 16th at 155 (0.097 s) is under the stop's 0.1 / 0.6 = 0.17 s: the dot dropped (the user's ear)
        assert_eq!(it.notes[0].fields["stroke"].value, json!("detache"));
        assert!(
            matches!(&it.notes[0].fields["stroke"].from, Provenance::Default { rule, .. } if rule == "short_dots")
        );
        assert_eq!(it.notes[1].fields["string"].value, json!("D"));
        assert!(matches!(
            it.notes[1].fields["string"].from,
            Provenance::Edit { .. }
        ));
        assert_eq!(it.notes[2].fields["chord"].value, json!("double_stop"));
        // the quarter's dot suppressed by an edit: détaché, the rule's default
        assert_eq!(it.notes[4].fields["stroke"].value, json!("detache"));
        assert!(!it.notes[4].marks.contains(&"staccato".to_string()));
        assert_eq!(it.notes[4].fields["vib_hz"].value, json!(5.8));
        // G major: A's trill to B; B's \trillflat: to C, a semitone (the key's own)
        assert_eq!(it.notes[5].fields["trill_aux"].value, json!(71));
        assert_eq!(it.notes[6].fields["trill_aux"].value, json!(72));
        // the level edit holds from its note
        assert_eq!(it.notes[5].fields["level"].value, json!(0.9));
        assert!(it.findings.is_empty(), "{:?}", it.findings);
    }

    #[test]
    fn a_kept_dot_and_a_hairpin() {
        let d = parse(
            "vn = { \\time 2/4 \\tempo 4 = 60 a'4-.\\p\\< b'4 | c''2\\f | d''2\\> | e''2 | }\n",
        )
        .unwrap();
        let st = style();
        let it = fill(&d, "vn", &st, "test", None, Some(&consts())).unwrap();
        // a quarter at 60 (1 s): the dot kept, as written
        assert!(matches!(
            it.notes[0].fields["stroke"].from,
            Provenance::Written { .. }
        ));
        let lv = |i: usize| it.notes[i].fields["level"].value.as_f64().unwrap();
        let (p, f) = (st.levels.value["p"], st.levels.value["f"]);
        assert!((lv(0) - p).abs() < 1e-9);
        assert!((lv(1) - (p + f) / 2.0).abs() < 1e-9);
        assert!((lv(2) - f).abs() < 1e-9);
        // a diminuendo with no dynamic after it: down by the step
        let end = it.levels.last().unwrap().value;
        assert!((end - (f - st.hairpin_step.value)).abs() < 1e-9);
    }

    #[test]
    fn a_level_point_holds_until_the_next_written_dynamic() {
        let d = parse(
            "vn = { \\time 2/4 \\tempo 4 = 60 a'2\\mf | b'2 | c''2 | d''2\\p | e''2 | }\n\
             \\edits vn {\n  2@0 level=0.8\n}\n",
        )
        .unwrap();
        let st = style();
        let it = fill(&d, "vn", &st, "test", None, Some(&consts())).unwrap();
        let lv = |i: usize| it.notes[i].fields["level"].value.as_f64().unwrap();
        let (mf, p) = (st.levels.value["mf"], st.levels.value["p"]);
        // straight from the written mf to the point, held there, and the written p is the p
        assert!((lv(0) - mf).abs() < 1e-9);
        assert!((lv(1) - 0.8).abs() < 1e-9);
        assert!((lv(2) - 0.8).abs() < 1e-9);
        assert!((lv(3) - p).abs() < 1e-9, "{}", lv(3));
        assert!((lv(4) - p).abs() < 1e-9);
        assert!((it.levels.last().unwrap().value - p).abs() < 1e-9);
    }

    #[test]
    fn a_vibrato_s_shape_is_its_note_s_own() {
        let d = parse(
            "vn = { \\time 2/4 \\tempo 4 = 60 a'2 | b'2@{ vib_shape=\"0.3:0 0.7:1\" } | c''2 | }\n\
             \\edits vn {\n  3.1 vib_shape=\"0:0\"\n}\n",
        )
        .unwrap();
        let it = fill(&d, "vn", &style(), "test", None, Some(&consts())).unwrap();
        assert!(!it.notes[0].fields.contains_key("vib_shape"));
        assert_eq!(it.notes[1].fields["vib_shape"].value, json!("0.3:0 0.7:1"));
        assert_eq!(it.notes[2].fields["vib_shape"].value, json!("0:0"));
        assert!(it.findings.is_empty(), "{:?}", it.findings);
        // a shape that doesn't read is told, not played
        let d = parse("vn = { \\time 2/4 \\tempo 4 = 60 a'2@{ vib_shape=\"0.7:1 0.3:0\" } | }\n")
            .unwrap();
        let it = fill(&d, "vn", &style(), "test", None, Some(&consts())).unwrap();
        assert!(!it.notes[0].fields.contains_key("vib_shape"));
        assert!(it.findings.iter().any(|f| f.level == "error"));
    }
}
