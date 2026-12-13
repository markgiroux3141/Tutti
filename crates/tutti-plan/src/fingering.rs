//! The fingering planner: `tutti/strings/violin/fingering.py` (VN5c) ported, with pins and
//! reasons (docs/orchestration/SCORE_FORMAT.md "Pins and planners").
//!
//! Where a string player plays each note of a phrase, chosen over the whole phrase: a Viterbi path
//! over each note's places (string, hand position, finger: the instrument's `finger_of`) under a
//! style's costs per note and per change. The weights come from `config/strings/violin/fingering.json`
//! (fitted to the CNSM soloist's strings; Python's sources are in its docstrings and the file).
//!
//! What this adds to the Python:
//! - **pins:** a note's `finger` and `position` (the score's printed fingering, an edit) narrow its
//!   places as `only` (the string) does; a note no place satisfies is an error at its index;
//! - **reasons:** each planned place's costs (what the plan paid at the note) and the next best
//!   place, with what taking it would cost over the whole plan (the min-marginal: the forward
//!   Viterbi's cost plus a backward pass's);
//! - **the instrument's own hand:** `finger_of` and `trill_finger` from the instrument's player
//!   profile. Python's planner binds the violin's `finger_of` at import, so under `cello.playing()`
//!   it plans the cello with the violin's finger table (only `bass.playing()` patches it).
//!
//! The arithmetic is Python's, operation for operation, so a plan without pins is the same place
//! for place (`tests/strings/test_strings_rust_plan.py`). Python's Viterbi is vectorized
//! (`_move_costs`) and its repair scalar (`move_cost`); the two differ (the vectorized leap slide
//! has no direction test) and both are kept as they are.

use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::collections::BTreeMap;
use tutti_strings::player::hand::Place;
use tutti_strings::player::profile::PlayerProfile;

pub const PLANNER: &str = "fingering";
pub const VERSION: &str = "1";
/// the highest hand position considered (the first finger 17 semitones up)
pub const MAX_BASE: i32 = 16;
/// a gap longer than this between notes is a rest (the hand is free)
pub const REST_S: f64 = 0.05;
/// a leap: a third or more (Elman's slides are all a third or more)
pub const LEAP_SEMITONES: i32 = 3;
/// the cost of reaching a `port` note any way but by a shift on one string (a constraint)
pub const FORCE_SLIDE: f64 = 1e3;
/// a `port` note's slide: the cost per semitone the hand's travel misses the interval by
/// (provisional: model knowledge, `fingering.PORT_TRAVEL`)
pub const PORT_TRAVEL: f64 = 0.3;
/// a repair's hand positions stay at or under this (provisional, `fingering.REPAIR_MAX_BASE`)
pub const REPAIR_MAX_BASE: i32 = 10;

/// The costs a fingering pays (dimensionless; only their ratios matter). The defaults are
/// `fingering.Style`'s (provisional: model knowledge, Galamian 1962 / Flesch 1924 as commonly
/// taught, not read); a named style replaces some from `fingering.json`.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(default, deny_unknown_fields)]
pub struct Style {
    pub shift: f64,
    pub shift_dist: f64,
    pub shift_free: f64,
    pub cross: f64,
    pub cross_slur: f64,
    pub pos: f64,
    pub open: f64,
    pub open_long: f64,
    pub ext: f64,
    pub thin: f64,
    pub leap_slide: f64,
}

impl Default for Style {
    fn default() -> Self {
        Style {
            shift: 1.0,
            shift_dist: 0.1,
            shift_free: 0.25,
            cross: 0.5,
            cross_slur: 0.0,
            pos: 0.05,
            open: 0.3,
            open_long: 0.0,
            ext: 0.1,
            thin: 0.0,
            leap_slide: 0.0,
        }
    }
}

/// A style as `fingering.style(name)` and `slides_wanted(name)` resolve it.
#[derive(Clone, Debug, PartialEq, Serialize)]
pub struct NamedStyle {
    /// None: the provisional defaults (the file names no default)
    pub name: Option<String>,
    pub style: Style,
    /// the style slides at its shifts on one string a leap apart
    pub slides: bool,
    pub source: String,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Entry {
    #[serde(default)]
    source: String,
    weights: Style,
    #[serde(default)]
    slides: bool,
}

/// `config/strings/violin/fingering.json`: `"default"` (a name or null) and the named styles.
#[derive(Clone, Debug)]
pub struct Styles {
    default: Option<String>,
    named: BTreeMap<String, NamedStyle>,
}

impl Styles {
    pub fn parse(text: &str) -> Result<Styles, String> {
        let raw: BTreeMap<String, Value> =
            serde_json::from_str(text).map_err(|e| format!("fingering styles: {e}"))?;
        let mut default = None;
        let mut named = BTreeMap::new();
        for (k, v) in raw {
            if k == "default" {
                default = v.as_str().map(str::to_string);
                continue;
            }
            let e: Entry =
                serde_json::from_value(v).map_err(|e| format!("fingering style {k}: {e}"))?;
            named.insert(
                k.clone(),
                NamedStyle {
                    name: Some(k),
                    style: e.weights,
                    slides: e.slides,
                    source: e.source,
                },
            );
        }
        Ok(Styles { default, named })
    }

    /// `style(name)` with `slides_wanted(name)`: None the file's default, none there the
    /// provisional defaults.
    pub fn get(&self, name: Option<&str>) -> Result<NamedStyle, String> {
        let name = name.map(str::to_string).or_else(|| self.default.clone());
        match name.filter(|n| !n.is_empty()) {
            None => Ok(NamedStyle {
                name: None,
                style: Style::default(),
                slides: false,
                source: "fingering.Style's provisional defaults (model knowledge)".into(),
            }),
            Some(n) => self
                .named
                .get(&n)
                .cloned()
                .ok_or_else(|| format!("no fingering style {n:?}")),
        }
    }
}

/// The score's slide mark (`score.Schedule.slides`): `true` a `port`, `false` a `noport` (or an
/// "off" passage), `"auto"` an "on" passage.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(untagged)]
pub enum SlideMark {
    Flag(bool),
    Word(String),
}

/// A note as the planner reads it (`fingering.Note`), with the format's pins.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Note {
    pub midi: i32,
    pub t0: f64,
    pub t1: f64,
    /// notes sharing a stroke share a bow (a slur)
    #[serde(default)]
    pub stroke: Option<i64>,
    /// the score's string (a pin)
    #[serde(default)]
    pub only: Option<i32>,
    /// a trill's auxiliary (it needs a finger above on the same string)
    #[serde(default)]
    pub aux: Option<i32>,
    /// placed by the player's own logic (a chord, a harmonic)
    #[serde(default)]
    pub free: bool,
    #[serde(default)]
    pub slide: Option<SlideMark>,
    /// the score's finger (a pin; 0 open)
    #[serde(default)]
    pub finger: Option<i32>,
    /// the score's hand position (a pin)
    #[serde(default)]
    pub position: Option<i32>,
}

impl Note {
    /// `n.slide is True`
    pub fn port(&self) -> bool {
        matches!(self.slide, Some(SlideMark::Flag(true)))
    }

    /// `n.slide is False`
    pub fn noport(&self) -> bool {
        matches!(self.slide, Some(SlideMark::Flag(false)))
    }

    /// `n.slide == "auto"`
    pub fn auto(&self) -> bool {
        matches!(&self.slide, Some(SlideMark::Word(w)) if w == "auto")
    }

    fn rest_after(&self, prev: &Note) -> bool {
        self.t0 - prev.t1 > REST_S
    }

    fn slurred_to(&self, prev: &Note) -> bool {
        self.stroke.is_some() && self.stroke == prev.stroke
    }
}

/// `candidates(n)`: every place a single note can be played (open strings once per hand
/// position), then the pins.
pub fn candidates(prof: &PlayerProfile, n: &Note) -> Vec<Place> {
    let strings: Vec<i32> = match n.only {
        None => (0..4).collect(),
        Some(s) if (0..4).contains(&s) => vec![s],
        Some(_) => vec![],
    };
    let mut out = vec![];
    for s in strings {
        let d = n.midi - prof.constants.open_midi[s as usize];
        if d < 0 {
            continue;
        }
        for b in 1..=MAX_BASE {
            if d == 0 {
                out.push(Place::new(s, 0, 0, b));
                continue;
            }
            let Some(f) = prof.finger_of(d, b) else {
                continue;
            };
            let p = Place::new(s, f, d, b);
            if let Some(aux) = n.aux
                && prof.trill_finger(&p, aux).is_none()
            {
                continue;
            }
            out.push(p);
        }
    }
    out.retain(|p| {
        n.finger.is_none_or(|f| p.finger == f) && n.position.is_none_or(|b| p.position == b)
    });
    out
}

/// `note_cost` (and `_note_costs`, the same arithmetic), its terms named.
fn note_terms(p: &Place, n: &Note, st: &Style) -> (f64, [(&'static str, f64); 4]) {
    let dur = n.t1 - n.t0;
    let pos = st.pos * (p.position - 1) as f64;
    let thin = st.thin * p.string as f64 * dur;
    let mut c = pos + thin;
    let mut open = 0.0;
    let mut ext = 0.0;
    if p.finger == 0 {
        open = st.open + st.open_long * dur;
        c += open;
    } else if p.offset - p.position == 0 {
        ext = st.ext;
        c += ext;
    }
    (
        c,
        [
            ("position", pos),
            ("thin", thin),
            ("open", open),
            ("low_first", ext),
        ],
    )
}

pub fn note_cost(p: &Place, n: &Note, st: &Style) -> f64 {
    note_terms(p, n, st).0
}

/// `_move_costs` for one pair (the Viterbi's, vectorized in Python), its terms named.
fn move_terms(
    q: &Place,
    p: &Place,
    prev: &Note,
    n: &Note,
    st: &Style,
) -> (f64, [(&'static str, f64); 4]) {
    let rest = n.rest_after(prev);
    let db = (p.position - q.position).abs();
    let free = q.finger == 0 || rest;
    let shift = if db > 0 {
        (st.shift + st.shift_dist * db as f64) * if free { st.shift_free } else { 1.0 }
    } else {
        0.0
    };
    let ds = (p.string - q.string).abs();
    let cross = ds as f64
        * (st.cross
            + if n.slurred_to(prev) {
                st.cross_slur
            } else {
                0.0
            });
    let mut out = shift + cross;
    let mut port = 0.0;
    let iv = n.midi - prev.midi;
    if n.port() && !rest {
        let dpos = p.position - q.position;
        let slide = dpos * iv > 0 && ds == 0 && q.finger > 0 && p.finger > 0;
        port = if slide {
            PORT_TRAVEL * (iv - dpos).abs() as f64
        } else {
            FORCE_SLIDE
        };
        out += port;
    }
    let mut leap = 0.0;
    if st.leap_slide != 0.0 && !rest && iv.abs() >= LEAP_SEMITONES {
        let slide = db > 0 && ds == 0 && q.finger > 0 && p.finger > 0;
        leap = if slide { st.leap_slide } else { 0.0 };
        out += leap;
    }
    (
        out,
        [
            ("shift", shift),
            ("cross", cross),
            ("port", port),
            ("leap_slide", leap),
        ],
    )
}

/// `move_cost`: the scalar version the repair uses (its leap slide tests the direction).
pub fn move_cost(q: &Place, p: &Place, prev: &Note, n: &Note, st: &Style) -> f64 {
    let mut c = 0.0;
    if q.position != p.position {
        let k = st.shift + st.shift_dist * (p.position - q.position).abs() as f64;
        let free = q.finger == 0 || n.rest_after(prev);
        c += k * if free { st.shift_free } else { 1.0 };
    }
    let ds = (p.string - q.string).abs();
    if ds != 0 {
        c += ds as f64
            * (st.cross
                + if n.slurred_to(prev) {
                    st.cross_slur
                } else {
                    0.0
                });
    }
    if is_slide(q, p, prev, n) && st.leap_slide != 0.0 {
        c += st.leap_slide;
    }
    c
}

/// `can_slide`: a shift on one string between connected stopped notes, the hand moving the
/// interval's way.
pub fn can_slide(q: &Place, p: &Place, prev: &Note, n: &Note) -> bool {
    q.string == p.string
        && (p.position - q.position) * (n.midi - prev.midi) > 0
        && q.finger > 0
        && p.finger > 0
        && n.t0 - prev.t1 <= REST_S
}

/// `is_slide`: `can_slide` a leap apart.
pub fn is_slide(q: &Place, p: &Place, prev: &Note, n: &Note) -> bool {
    can_slide(q, p, prev, n) && (n.midi - prev.midi).abs() >= LEAP_SEMITONES
}

/// `wants_slide`: whether prev -> n is played as an expressive slide (`mode` "style", "all" or
/// "none"; `auto` the style slides).
pub fn wants_slide(
    q: Option<&Place>,
    p: Option<&Place>,
    prev: &Note,
    n: &Note,
    auto: bool,
    mode: &str,
) -> bool {
    let (Some(q), Some(p)) = (q, p) else {
        return false;
    };
    if mode == "none" || n.noport() || prev.free || n.free {
        return false;
    }
    if n.port() {
        return can_slide(q, p, prev, n);
    }
    if n.auto() || mode == "all" || auto {
        return is_slide(q, p, prev, n);
    }
    false
}

/// Why a note is where the plan put it.
#[derive(Clone, Debug, PartialEq, Serialize)]
pub struct Reason {
    /// the costs the plan paid at this note (its own and the change into it), non-zero only
    pub terms: BTreeMap<String, f64>,
    /// the cheapest place that differs in string, finger or (stopped) position, and what the
    /// whole plan would cost more through it
    pub alternative: Option<(Place, f64)>,
}

/// The places differ for a reader: another string, another finger, or a stopped note in
/// another position (an open string sounds the same from any).
fn differs(a: &Place, b: &Place) -> bool {
    a.string != b.string || a.finger != b.finger || (a.finger > 0 && a.position != b.position)
}

fn argmin_first(v: &[f64]) -> usize {
    let mut k = 0;
    for (i, x) in v.iter().enumerate() {
        if *x < v[k] {
            k = i;
        }
    }
    k
}

/// `_viterbi` with each note's reason. `base`: the first note's index in the whole part (for
/// the error).
fn viterbi(
    prof: &PlayerProfile,
    notes: &[Note],
    st: &Style,
    start: Option<&Place>,
    base: usize,
) -> Result<Vec<(Place, Reason)>, String> {
    let cand: Vec<Vec<Place>> = notes.iter().map(|n| candidates(prof, n)).collect();
    for (i, c) in cand.iter().enumerate() {
        if c.is_empty() {
            return Err(format!(
                "note {} (midi {}) has no place",
                base + i,
                notes[i].midi
            ));
        }
    }
    let nc = |i: usize| -> Vec<f64> {
        cand[i]
            .iter()
            .map(|p| note_cost(p, &notes[i], st))
            .collect()
    };
    let mut cost = nc(0);
    if let Some(s) = start {
        for (j, p) in cand[0].iter().enumerate() {
            cost[j] += move_terms(s, p, &notes[0], &notes[0], st).0;
        }
    }
    let mut fwd = vec![cost.clone()];
    let mut back: Vec<Vec<usize>> = vec![];
    for i in 1..notes.len() {
        let own = nc(i);
        let mut k_of = vec![0; cand[i].len()];
        let mut next = vec![0.0; cand[i].len()];
        for (j, p) in cand[i].iter().enumerate() {
            let tot: Vec<f64> = cand[i - 1]
                .iter()
                .enumerate()
                .map(|(k, q)| cost[k] + move_terms(q, p, &notes[i - 1], &notes[i], st).0)
                .collect();
            let k = argmin_first(&tot);
            k_of[j] = k;
            next[j] = tot[k] + own[j];
        }
        back.push(k_of);
        cost = next;
        fwd.push(cost.clone());
    }
    let mut k = argmin_first(&cost);
    let total = cost[k];
    let mut path = vec![k];
    for bk in back.iter().rev() {
        k = bk[k];
        path.push(k);
    }
    path.reverse();
    // the backward pass: the cheapest rest of the phrase from each place
    let n = notes.len();
    let mut bwd: Vec<Vec<f64>> = vec![vec![0.0; cand[n - 1].len()]];
    for i in (0..n - 1).rev() {
        let own = nc(i + 1);
        let later = bwd.last().expect("one row at least");
        let row: Vec<f64> = cand[i]
            .iter()
            .map(|q| {
                cand[i + 1]
                    .iter()
                    .enumerate()
                    .map(|(j, p)| {
                        move_terms(q, p, &notes[i], &notes[i + 1], st).0 + own[j] + later[j]
                    })
                    .fold(f64::INFINITY, f64::min)
            })
            .collect();
        bwd.push(row);
    }
    bwd.reverse();
    let mut out = vec![];
    for i in 0..n {
        let p = cand[i][path[i]];
        let mut terms = BTreeMap::new();
        for (name, v) in note_terms(&p, &notes[i], st).1 {
            if v != 0.0 {
                terms.insert(name.to_string(), v);
            }
        }
        let from = if i > 0 {
            Some((cand[i - 1][path[i - 1]], &notes[i - 1]))
        } else {
            start.map(|s| (*s, &notes[0]))
        };
        if let Some((q, prev)) = from {
            for (name, v) in move_terms(&q, &p, prev, &notes[i], st).1 {
                if v != 0.0 {
                    terms.insert(name.to_string(), v);
                }
            }
        }
        let alternative = cand[i]
            .iter()
            .enumerate()
            .filter(|(_, a)| differs(a, &p))
            .map(|(k, a)| (*a, fwd[i][k] + bwd[i][k] - total))
            .min_by(|a, b| a.1.total_cmp(&b.1));
        out.push((p, Reason { terms, alternative }));
    }
    Ok(out)
}

/// `plan(notes, st, start)` with reasons: the cheapest fingering, a `free` note (a chord, a
/// harmonic) breaking the path (the notes either side planned apart, each from `start`).
pub fn plan_explained(
    prof: &PlayerProfile,
    notes: &[Note],
    st: &Style,
    start: Option<&Place>,
) -> Result<Vec<Option<(Place, Reason)>>, String> {
    let mut out: Vec<Option<(Place, Reason)>> = vec![None; notes.len()];
    let mut seg: Vec<usize> = vec![];
    for i in 0..=notes.len() {
        if i == notes.len() || notes[i].free {
            if !seg.is_empty() {
                let part: Vec<Note> = seg.iter().map(|&j| notes[j].clone()).collect();
                for (j, pr) in seg.iter().zip(viterbi(prof, &part, st, start, seg[0])?) {
                    out[*j] = Some(pr);
                }
            }
            seg.clear();
        } else {
            seg.push(i);
        }
    }
    Ok(out)
}

/// `plan(notes, st, start)`.
pub fn plan(
    prof: &PlayerProfile,
    notes: &[Note],
    st: &Style,
    start: Option<&Place>,
) -> Result<Vec<Option<Place>>, String> {
    Ok(plan_explained(prof, notes, st, start)?
        .into_iter()
        .map(|x| x.map(|(p, _)| p))
        .collect())
}

/// The indices reached by an expressive slide (`slide_onsets`, by index).
pub fn slide_indices(
    notes: &[Note],
    places: &[Option<Place>],
    auto: bool,
    mode: &str,
) -> Vec<usize> {
    (1..notes.len())
        .filter(|&i| {
            wants_slide(
                places[i - 1].as_ref(),
                places[i].as_ref(),
                &notes[i - 1],
                &notes[i],
                auto,
                mode,
            )
        })
        .collect()
}

/// `slide_onsets(notes, places, auto, mode)`.
pub fn slide_onsets(notes: &[Note], places: &[Option<Place>], auto: bool, mode: &str) -> Vec<f64> {
    slide_indices(notes, places, auto, mode)
        .into_iter()
        .map(|i| notes[i].t0)
        .collect()
}

/// `repair(notes, places, k, st)`: places for notes k - 1 and k on one string at two hand
/// positions (a `port` note reached by a shift), the cheapest from note k - 2's place.
pub fn repair(
    prof: &PlayerProfile,
    notes: &[Note],
    places: &[Option<Place>],
    k: usize,
    st: &Style,
) -> Option<(Place, Place)> {
    if k < 1 {
        return None;
    }
    let (prev, n) = (&notes[k - 1], &notes[k]);
    if prev.free || n.free || n.t0 - prev.t1 > REST_S {
        return None;
    }
    let before = if k >= 2 { places[k - 2] } else { None };
    let keep = prev.port() && places[k - 1].is_some();
    let mut tries = vec![];
    if keep {
        tries.extend([(REPAIR_MAX_BASE, true), (MAX_BASE, true)]);
    }
    tries.extend([(REPAIR_MAX_BASE, false), (MAX_BASE, false)]);
    let after = candidates(prof, n);
    for (cap, kept) in tries {
        let mut best: Option<(Place, Place)> = None;
        let mut best_c = f64::INFINITY;
        let qs: Vec<Place> = if kept {
            vec![places[k - 1].expect("kept: a place")]
        } else {
            candidates(prof, prev)
        };
        for q in qs {
            if q.finger == 0 || (q.position > cap && !kept) {
                continue;
            }
            let mut c0 = note_cost(&q, prev, st);
            if let Some(b) = before {
                c0 += move_cost(&b, &q, &notes[k - 2], prev, st);
            }
            for p in &after {
                if p.position > cap || !can_slide(&q, p, prev, n) {
                    continue;
                }
                let mut c = c0 + move_cost(&q, p, prev, n, st) + note_cost(p, n, st);
                c += PORT_TRAVEL * ((n.midi - prev.midi) - (p.position - q.position)).abs() as f64;
                if c < best_c {
                    best = Some((q, *p));
                    best_c = c;
                }
            }
        }
        if best.is_some() {
            return best;
        }
    }
    None
}

/// What `greedy` returns: `perform`'s `fingering` (the repaired notes only), the slides'
/// onsets, the places, the repaired notes' indices.
#[derive(Clone, Debug, PartialEq, Serialize)]
pub struct Greedy {
    pub fixed: Vec<(f64, i32, Place)>,
    pub slides: Vec<f64>,
    pub places: Vec<Option<Place>>,
    pub repaired: Vec<usize>,
}

/// `greedy`: the note-by-note fingering (`run(fixed)` plays and returns each note's place) with
/// the score's `port` notes reached by a shift on one string, repaired one at a time.
pub fn greedy<F>(prof: &PlayerProfile, notes: &[Note], mut run: F, mode: &str, st: &Style) -> Greedy
where
    F: FnMut(&[(f64, i32, Place)]) -> Vec<Option<Place>>,
{
    let mut fixed: Vec<(f64, i32, Place)> = vec![];
    let mut places = run(&fixed);
    let mut tried = std::collections::BTreeSet::new();
    let mut repaired = std::collections::BTreeSet::new();
    // `while mode != "none"`: the mode never changes, so a loop that only runs when it isn't
    loop {
        if mode == "none" {
            break;
        }
        let unmet = |i: usize, places: &[Option<Place>]| -> bool {
            let ok = match (places[i - 1], places[i]) {
                (Some(q), Some(p)) => can_slide(&q, &p, &notes[i - 1], &notes[i]),
                _ => false,
            };
            notes[i].port() && !tried.contains(&i) && !ok
        };
        let Some(k) = (1..notes.len()).find(|&i| unmet(i, &places)) else {
            break;
        };
        tried.insert(k);
        let Some((q, p)) = repair(prof, notes, &places, k, st) else {
            continue;
        };
        fixed.retain(|f| f.0 < notes[k - 1].t0 - 1e-9);
        fixed.push((notes[k - 1].t0, notes[k - 1].midi, q));
        fixed.push((notes[k].t0, notes[k].midi, p));
        repaired.insert(k - 1);
        repaired.insert(k);
        places = run(&fixed);
    }
    let slides = slide_onsets(notes, &places, false, mode);
    Greedy {
        fixed,
        slides,
        places,
        repaired: repaired.into_iter().collect(),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn violin() -> PlayerProfile {
        let p = concat!(
            env!("CARGO_MANIFEST_DIR"),
            "/../../config/strings/violin/player.json"
        );
        serde_json::from_str(&std::fs::read_to_string(p).expect("player.json")).expect("profile")
    }

    fn note(midi: i32, t0: f64) -> Note {
        Note {
            midi,
            t0,
            t1: t0 + 0.25,
            stroke: Some(0),
            only: None,
            aux: None,
            free: false,
            slide: None,
            finger: None,
            position: None,
        }
    }

    #[test]
    fn pins_narrow_the_places_and_the_plan_goes_around_them() {
        let prof = violin();
        // A4 to E5, with D5 pinned to the A string's third finger
        let mut notes: Vec<Note> = [69, 71, 73, 74, 76]
            .iter()
            .enumerate()
            .map(|(i, m)| note(*m, i as f64 * 0.25))
            .collect();
        notes[3].only = Some(2);
        notes[3].finger = Some(3);
        let st = Style::default();
        let pl = plan_explained(&prof, &notes, &st, None).expect("a plan");
        let (p, r) = pl[3].clone().expect("planned");
        assert_eq!((p.string, p.finger), (2, 3));
        assert!(r.terms.values().all(|v| v.is_finite()));
        // a pin no place satisfies is an error at its note
        notes[3].finger = Some(1);
        notes[3].position = Some(1);
        let e = plan(&prof, &notes, &st, None).expect_err("no place");
        assert!(e.starts_with("note 3 "), "{e}");
    }

    #[test]
    fn the_reason_names_the_next_best_place_and_its_cost() {
        let prof = violin();
        let notes = vec![note(76, 0.0), note(81, 0.25)]; // E5 (open E or 4th finger), A5
        let pl = plan_explained(&prof, &notes, &Style::default(), None).expect("a plan");
        for x in &pl {
            let (p, r) = x.clone().expect("planned");
            let (alt, extra) = r.alternative.expect("an alternative");
            assert!(differs(&alt, &p));
            assert!(extra >= -1e-12, "the plan is the cheapest: {extra}");
        }
    }
}
