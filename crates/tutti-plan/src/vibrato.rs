//! The vibrato planner: `tutti/strings/violin/vibrato_rules.py`'s rules (VN5a) ported, with
//! reasons. Where a player vibrates and how much: each stopped note's rate and half swing from its
//! features alone (its length, the notes around it, its level, its place in the phrase), by a
//! style fitted to a player (Elman's 1919 Méditation, the CNSM soloist, URMP's cellists:
//! `config/strings/violin/vibrato_rules.json`, `config/strings/cello/vibrato_rules.json`, each
//! value's source there). A note at an open string's pitch that a player stops (to vibrate it) is
//! given the string below. The score's molto / non vibrato marks are applied last.
//!
//! The measurement half of `vibrato_rules.py` (pitch curves, the note tracker, the fits) stays in
//! Python: it reads recordings, it plans nothing.
//!
//! The arithmetic is Python's, operation for operation (`numpy`'s `exp` is the C runtime's here,
//! powers go through C's `pow`), so the plans are the same bit for bit
//! (`tests/strings/test_strings_rust_plan.py`).

use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::collections::BTreeMap;
use tutti_strings::player::npy::cpow;
use tutti_strings::player::profile::PlayerProfile;

pub const PLANNER: &str = "vibrato";
pub const VERSION: &str = "1";
/// a silence this long ends a phrase (provisional: model knowledge, `PHRASE_GAP_S`)
pub const PHRASE_GAP_S: f64 = 0.25;
/// the local note rate: onsets within +- this / 2 (`FAST_WINDOW_S`)
pub const FAST_WINDOW_S: f64 = 1.0;
/// the dynamic the level is quoted at (between p 0.3 and f 0.7, `VEL_REF`)
pub const VEL_REF: f64 = 0.4;
/// an open string's pitch held this long is stopped on the string below (provisional: model
/// knowledge, a violinist's habit checked on Elman's bars 3-21: `OPEN_STOP_S`)
pub const OPEN_STOP_S: f64 = 0.8;

/// Molto vibrato: (swing x, rate x) against the player's median, the 90th percentile of long
/// stopped notes (`vibrato_rules.MOLTO` and `viola.py`'s registration): the cello URMP's
/// cellists (151 notes), the violin the CNSM soloist and Elman pooled (257 notes), the bass the
/// Philharmonia bassist's marked phrases, the viola the Philharmonia violist's 21 molto notes.
pub fn molto(instrument: &str) -> Option<(f64, f64)> {
    match instrument {
        "cello" => Some((1.43, 1.14)),
        "violin" => Some((1.62, 1.32)),
        "bass" => Some((1.73, 1.31)),
        "viola" => Some((1.32, 1.02)),
        _ => None,
    }
}

/// A player's vibrato as rules (`VibratoStyle`).
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Style {
    pub level_c: f64,
    pub rate_hz: f64,
    #[serde(default, rename = "dyn")]
    pub dyn_: f64,
    #[serde(default)]
    pub phrase_end_db: f64,
    #[serde(default = "f99")]
    pub fast_half_hz: f64,
    #[serde(default = "f1")]
    pub depth: f64,
    #[serde(default)]
    pub name: String,
    /// passagework (provisional: model knowledge, string pedagogy)
    #[serde(default = "f6")]
    pub fast_none_hz: f64,
    #[serde(default = "f02")]
    pub fast_none_s: f64,
}

fn f99() -> f64 {
    99.0
}
fn f1() -> f64 {
    1.0
}
fn f6() -> f64 {
    6.0
}
fn f02() -> f64 {
    0.2
}

/// One rules file: its styles, each style's default depth, its source.
#[derive(Clone, Debug)]
struct RulesFile {
    styles: BTreeMap<String, Style>,
    default_depth: BTreeMap<String, f64>,
    source: String,
}

/// The rules files: the violin's, then the cellists'.
#[derive(Clone, Debug, Default)]
pub struct Styles {
    files: Vec<RulesFile>,
}

impl Styles {
    /// Add a rules file (`styles`, `default_depth`, `source`).
    pub fn add(&mut self, text: &str) -> Result<(), String> {
        let v: Value = serde_json::from_str(text).map_err(|e| format!("vibrato rules: {e}"))?;
        let styles = serde_json::from_value(v["styles"].clone())
            .map_err(|e| format!("vibrato rules' styles: {e}"))?;
        let default_depth = serde_json::from_value(v["default_depth"].clone()).unwrap_or_default();
        let source = v["source"].as_str().unwrap_or_default().to_string();
        self.files.push(RulesFile {
            styles,
            default_depth,
            source,
        });
        Ok(())
    }

    /// `style(name, depth)`: the first file naming it, at `depth` (None: the file's default
    /// depth for it, else 1).
    pub fn get(&self, name: &str, depth: Option<f64>) -> Result<(Style, String), String> {
        for f in &self.files {
            if let Some(s) = f.styles.get(name) {
                let mut s = s.clone();
                s.depth =
                    depth.unwrap_or_else(|| f.default_depth.get(name).copied().unwrap_or(1.0));
                return Ok((s, f.source.clone()));
            }
        }
        Err(format!("no vibrato style {name:?}"))
    }
}

/// A note as the rules read it (`schedule_features`' input).
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Note {
    pub t0: f64,
    pub t1: f64,
    pub midi: i32,
    /// the score's velocity at the onset (`schedule_features`: 0.5 where none)
    pub velocity: f64,
    /// its bow stroke (a slur), for the open strings' rule
    #[serde(default)]
    pub stroke: Option<i64>,
}

/// The features the rules read (`note_features`' that `target_swing` uses, and the phrase's for
/// the reasons).
#[derive(Clone, Debug, PartialEq, Serialize)]
pub struct Features {
    pub length_s: f64,
    pub note_rate_hz: f64,
    pub phrase_pos: f64,
    pub phrase_peak: bool,
    pub phrase_last: bool,
}

/// numpy's `searchsorted(a, v)` (side left): the first index with a[i] >= v.
fn searchsorted(a: &[f64], v: f64) -> usize {
    a.partition_point(|x| *x < v)
}

/// `note_features(notes, gaps)`: phrases end at a silence of `PHRASE_GAP_S`, or (with `gaps`)
/// at those times.
pub fn note_features(notes: &[Note], gaps: Option<&[f64]>) -> Vec<Features> {
    let n = notes.len();
    let on: Vec<f64> = notes.iter().map(|x| x.t0).collect();
    let mut ph: Vec<(usize, usize)> = vec![];
    let mut start = 0;
    for k in 1..=n {
        if k == n || notes[k].t0 - notes[k - 1].t1 >= PHRASE_GAP_S {
            ph.push((start, k));
            start = k;
        }
    }
    if let Some(g) = gaps.filter(|g| !g.is_empty()) {
        let mut cut: Vec<usize> = g.iter().map(|&x| searchsorted(&on, x)).collect();
        cut.push(0);
        cut.push(n);
        cut.sort_unstable();
        cut.dedup();
        ph = cut.windows(2).map(|w| (w[0], w[1])).collect();
    }
    let mut out = vec![];
    for (a, b) in ph {
        let top = (a..b).map(|k| notes[k].midi).max().unwrap_or(0);
        let span = notes[b - 1].t1 - notes[a].t0;
        for k in a..b {
            let x = &notes[k];
            let length = x.t1 - x.t0;
            let mid = x.t0 + 0.5 * length;
            let near = on
                .iter()
                .filter(|o| (*o - mid).abs() <= FAST_WINDOW_S / 2.0)
                .count();
            out.push(Features {
                length_s: length,
                note_rate_hz: near as f64 / FAST_WINDOW_S,
                phrase_pos: (mid - notes[a].t0) / span.max(1e-9),
                phrase_peak: x.midi == top,
                phrase_last: k == b - 1,
            });
        }
    }
    out
}

/// Why a note's swing is what it is.
#[derive(Clone, Debug, PartialEq, Serialize)]
pub struct Reason {
    /// "passagework" (none), "rules"
    pub rule: String,
    /// the factors multiplied (the style's level and depth, the dynamic, the phrase's end, the
    /// note rate), those not 1
    pub factors: BTreeMap<String, f64>,
}

/// `target_swing(style, f)` and its factors.
pub fn target_swing(st: &Style, f: &Features, velocity: f64) -> (f64, Reason) {
    if f.note_rate_hz >= st.fast_none_hz && f.length_s < st.fast_none_s {
        return (
            0.0,
            Reason {
                rule: "passagework".into(),
                factors: BTreeMap::new(),
            },
        );
    }
    let mut fast = 1.0;
    if st.fast_half_hz < 99.0 {
        fast = 1.0 / (1.0 + cpow(f.note_rate_hz / st.fast_half_hz, 2.0));
    }
    let end = if f.phrase_last {
        cpow(10.0, st.phrase_end_db / 20.0)
    } else {
        1.0
    };
    let dynf = (st.dyn_ * (velocity - VEL_REF)).exp();
    let swing = st.depth * st.level_c * fast * end * dynf;
    let mut factors = BTreeMap::new();
    factors.insert("level_c".to_string(), st.level_c);
    for (k, v) in [
        ("depth", st.depth),
        ("dynamic", dynf),
        ("phrase_end", end),
        ("note_rate", fast),
    ] {
        if v != 1.0 {
            factors.insert(k.to_string(), v);
        }
    }
    (
        swing,
        Reason {
            rule: "rules".into(),
            factors,
        },
    )
}

/// One note's vibrato: `player.perform(vibrato_notes=)`'s (onset, rate, half swing, rise, end).
pub type VNote = (f64, f64, f64, f64, f64);

/// `plan(schedule_features(...), style)`, with each note's reason.
pub fn plan_explained(notes: &[Note], gaps: Option<&[f64]>, st: &Style) -> Vec<(VNote, Reason)> {
    note_features(notes, gaps)
        .iter()
        .zip(notes)
        .map(|(f, n)| {
            let (c, r) = target_swing(st, f, n.velocity);
            ((n.t0, st.rate_hz, c, 0.0, n.t1), r)
        })
        .collect()
}

pub fn plan(notes: &[Note], gaps: Option<&[f64]>, st: &Style) -> Vec<VNote> {
    plan_explained(notes, gaps, st)
        .into_iter()
        .map(|x| x.0)
        .collect()
}

/// The instrument's open pitches -> the string below (name, its open pitch): the violin's
/// `OPEN_MIDI_LOWER`, the cello's `CELLO_OPEN_MIDI_LOWER`, the bass's (`violin_meditation.py`'s
/// `BASS_OPEN_MIDI_LOWER`) all follow from the open strings.
pub fn lower_of(prof: &PlayerProfile) -> BTreeMap<i32, (String, i32)> {
    let open = prof.constants.open_midi;
    let names: Vec<char> = prof.constants.string_names.chars().collect();
    (1..4)
        .map(|i| (open[i], (names[i - 1].to_string(), open[i - 1])))
        .collect()
}

/// Python's `round(x, 6)` as a dict key.
fn key6(x: f64) -> u64 {
    use tutti_strings::player::npy::{fkey, py_round};
    fkey(py_round(x, 6))
}

/// `stopped_open_notes(notes, min_s, marked, lower)`: string marks (t0, t1, "sul_X") for the
/// notes at an open string's pitch a player stops (held `min_s` or longer, or slurred from a
/// note on the string below), unless the score marks a string there (`marked`).
pub fn stopped_open_notes(
    notes: &[Note],
    min_s: f64,
    marked: &[(f64, f64, String)],
    lower: &BTreeMap<i32, (String, i32)>,
) -> Vec<(f64, f64, String)> {
    let have: Vec<u64> = marked
        .iter()
        .filter(|m| m.2.starts_with("sul_"))
        .map(|m| key6(m.0))
        .collect();
    let mut out = vec![];
    for (i, n) in notes.iter().enumerate() {
        let Some((name, low)) = lower.get(&n.midi) else {
            continue;
        };
        if have.contains(&key6(n.t0)) {
            continue;
        }
        let mut slurred = false;
        if i > 0
            && let (Some(s), Some(ps)) = (n.stroke, notes[i - 1].stroke)
        {
            let pm = notes[i - 1].midi;
            slurred = ps == s && *low < pm && pm < n.midi;
        }
        if n.t1 - n.t0 >= min_s || slurred {
            out.push((n.t0, n.t1, format!("sul_{name}")));
        }
    }
    out
}

/// `np.median` of a non-empty slice.
fn median(v: &[f64]) -> f64 {
    let mut s = v.to_vec();
    s.sort_by(f64::total_cmp);
    let n = s.len();
    if n % 2 == 1 {
        s[n / 2]
    } else {
        (s[n / 2 - 1] + s[n / 2]) / 2.0
    }
}

/// `apply_marks(vib_notes, marks, level_c, instrument)`: a "non" note's swing 0; a "molto"
/// note's swing x the instrument's factor (from at least `level_c`, or the take's median
/// vibrated swing) and its rate x its factor.
pub fn apply_marks(
    vib: &[VNote],
    marks: &[(f64, f64, String)],
    level_c: Option<f64>,
    molto: (f64, f64),
) -> Vec<VNote> {
    if marks.is_empty() {
        return vib.to_vec();
    }
    let kind = |t0: f64| -> Option<&str> {
        // a dict: the last mark at an onset wins
        marks
            .iter()
            .rev()
            .find(|m| key6(m.0) == key6(t0))
            .map(|m| m.2.as_str())
    };
    let swings: Vec<f64> = vib.iter().map(|v| v.2).filter(|c| *c > 0.0).collect();
    let base = level_c.unwrap_or_else(|| {
        if swings.is_empty() {
            0.0
        } else {
            median(&swings)
        }
    });
    vib.iter()
        .map(|&(t0, r, c, rise, t1)| match kind(t0) {
            Some("non") => (t0, r, 0.0, rise, t1),
            Some("molto") => {
                let m = if base > c { base } else { c };
                (t0, r * molto.1, m * molto.0, rise, t1)
            }
            _ => (t0, r, c, rise, t1),
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn style() -> Style {
        Style {
            level_c: 20.0,
            rate_hz: 6.0,
            dyn_: 1.0,
            phrase_end_db: 6.0,
            fast_half_hz: 99.0,
            depth: 0.5,
            name: "test".into(),
            fast_none_hz: 6.0,
            fast_none_s: 0.2,
        }
    }

    fn note(t0: f64, len: f64, midi: i32) -> Note {
        Note {
            t0,
            t1: t0 + len,
            midi,
            velocity: VEL_REF,
            stroke: Some(0),
        }
    }

    #[test]
    fn passagework_is_still_and_a_phrase_s_end_widens() {
        // eight fast notes, a rest, one long note
        let mut notes: Vec<Note> = (0..8).map(|i| note(i as f64 * 0.125, 0.12, 67)).collect();
        notes.push(note(1.5, 1.0, 67));
        let p = plan_explained(&notes, None, &style());
        assert_eq!(p[3].0.2, 0.0);
        assert_eq!(p[3].1.rule, "passagework");
        // the last note ends its phrase: depth x level x 10^(6/20)
        let want = 0.5 * 20.0 * cpow(10.0, 0.3);
        assert_eq!(p[8].0.2, want);
        assert!(p[8].1.factors.contains_key("phrase_end"));
    }

    #[test]
    fn marks_silence_or_widen_and_the_open_pitch_is_stopped() {
        let vib = vec![(0.0, 6.0, 10.0, 0.0, 1.0), (1.0, 6.0, 0.0, 0.0, 2.0)];
        let marks = vec![
            (0.0, 1.0, "non".to_string()),
            (1.0, 2.0, "molto".to_string()),
        ];
        let out = apply_marks(&vib, &marks, Some(12.0), (1.5, 1.25));
        assert_eq!(out[0].2, 0.0);
        assert_eq!((out[1].1, out[1].2), (7.5, 18.0));
        // a held open A4 on the violin goes to the D string; a marked string keeps it
        let lower: BTreeMap<i32, (String, i32)> =
            [(69, ("D".to_string(), 62))].into_iter().collect();
        let notes = vec![note(0.0, 1.0, 69), note(1.0, 0.3, 69)];
        let s = stopped_open_notes(&notes, OPEN_STOP_S, &[], &lower);
        assert_eq!(s, vec![(0.0, 1.0, "sul_D".to_string())]);
        let s = stopped_open_notes(&notes, OPEN_STOP_S, &[(0.0, 1.0, "sul_A".into())], &lower);
        assert!(s.is_empty());
    }
}
