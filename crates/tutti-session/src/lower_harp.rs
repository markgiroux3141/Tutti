//! The lowering of a harp's part (docs/strings/HARP_RUST_PLAN.md HR4): a planned part to the
//! harpist's notes, a list of `tutti_harp::player::Note` (`player.Note`: concert MIDI, the onset
//! in the take's seconds, the hand, the dynamic and a level re it), and the pedals.
//!
//! What is read, and how:
//!
//! - the notes' seconds, the planners' (the timing is the only planner the harp shares);
//! - the level at each onset, on the style's scale, which is the harp's: dB re mf, the
//!   finger's grip (`finger.DYNAMICS`: p 3.0 N, mf 4.5, f 10.0, so p -3.52 dB and f +6.94; the
//!   others design, `config/styles/strings/harp.json`); played as the nearest of the player's
//!   dynamics and the rest as its `level_db` (`player.shaped`: the grip scaled, or a flick's
//!   speed). A plucked note has no level inside it: a hairpin is read at the onsets;
//! - an accent or a marcato adds the style's `accent_vel` (dB), a sforzando
//!   (sfz, sf, fz, rfz) [`SFZ_DB`], a forte-piano is played at the style's forte;
//! - every note of a chord, together, or rolled from the lowest up (`\arpeggio`, a chord
//!   field `rolled`) a note every `roll_s` ([`ROLL_S`] where the score sets none);
//! - grace notes on the beat, as the winds play them: each the note's `grace_s` long from the
//!   main note's beat, the main note after them;
//! - the hand: the right from middle C up, the left below (design: the harpist's usual split;
//!   the player reads it only to order notes at one time);
//! - the pedals ([`pedal_plan`], on the whole part, so every piece of it is played on the same
//!   harp): one setting for the whole part where one gives every note (the most of them and, of
//!   those, the fewest pedals off natural: [`pedals`]); else the setting at the start is the one
//!   that lasts longest, and where a note needs another, the change of fewest pedals that gives
//!   it, of those the one that lasts longest, then the fewest off natural (a harpist's pedal
//!   diagram, the enharmonic strings counted). A pedal moves only if its letter's last note is
//!   [`PEDAL_GAP_S`] behind; the change goes to the player at the note that needs it, which
//!   plays it just before that note's finger (`player.PEDAL_CLEAR_S`), so a string of the letter
//!   still ringing goes on at the new pitch. A note no string gives is left out and named as not
//!   played.
//!
//! What a take doesn't play is named under it (as the other lowerings do), never silently lost.

use crate::lower::{LEAD_S, Lowered, Opts, TAIL_S, Wear};
use serde_json::{Value, json};
use std::collections::{BTreeMap, BTreeSet};
use tutti_harp::perform::PedalAt;
use tutti_harp::strings::{Harp, PEDAL_LETTERS, Tuning};
use tutti_plan::service::PlannedPart;
use tutti_score::fill::{INote, Provenance};

/// The vocabulary terms a harp's render hears today.
pub const LOWERED: &[&str] = &[
    // the level at each onset
    "dyn",
    "hairpin",
    "level",
    // the notes' seconds, pinned or from the printed tempo
    "on_s",
    "end_s",
    "tempo_bpm",
    // grace notes on the beat; chords, together or rolled
    "grace_s",
    "chord",
    "roll_s",
];

/// The written marks a harp's render hears today.
pub const LOWERED_MARKS: &[&str] = &[
    // a slur on the harp is the strings left to ring, which they are
    "slur",
    "accent",
    "marcato",
    "arpeggio",
    "grace",
    "acciaccatura",
    "appoggiatura",
];

/// The written marks the format reads that a harp's take doesn't play yet.
const UNPLAYED_MARKS: &[&str] = &[
    "staccato",
    "staccatissimo",
    "tenuto",
    "portato",
    "fermata",
    "glissando",
    "trill",
    "trillflat",
    "trillsharp",
    "trillnatural",
    "prall",
    "mordent",
    "turn",
    "breathe",
    "espressivo",
    "flageolet",
    "stopped",
];

/// A rolled chord's step from one note to the next up, seconds, where the score sets no
/// `roll_s`. Provisional: model knowledge (a harpist's ordinary arpeggiated chord, about
/// 40-50 ms a string at a moderate tempo; no measurement found).
pub const ROLL_S: f64 = 0.045;

/// A sforzando's level over its note, dB. design: about a written dynamic up (the style's mf to
/// f is +6.94 dB, the grip's).
pub const SFZ_DB: f64 = 6.0;

/// The player's dynamics and their level re mf, dB (`finger.DYNAMICS`' grips: 3.0, 4.5, 10.0 N).
pub const DYNAMICS_DB: [(&str, f64); 3] = [("p", -3.5218), ("mf", 0.0), ("f", 6.9357)];

/// A pedal's change needs its letter's last note this far behind, seconds. design: the player
/// keeps the change clear of both fingers (`player.PEDAL_CLEAR_S` each side) and a repeat on
/// the same string is placed in the gap's second half (`Habits.ring_min_frac` 0.5), so a quarter
/// second leaves room; a harpist would re-spell a quicker change (the plan looks for that first).
pub const PEDAL_GAP_S: f64 = 0.25;

/// The grace note's length where the style sets none, seconds (as a wind's lowering).
const GRACE_S: f64 = 0.07;

const SFZ: &[&str] = &["sfz", "sf", "fz", "rfz"];
const FP: &[&str] = &["fp", "sfp"];

fn grace(n: &INote) -> bool {
    ["grace", "acciaccatura", "appoggiatura"]
        .iter()
        .any(|g| n.marks.iter().any(|m| m == g))
}

fn has_dyn(n: &INote, words: &[&str]) -> bool {
    n.marks
        .iter()
        .filter_map(|m| m.strip_prefix("dyn:"))
        .any(|d| words.contains(&d))
}

/// The pitches a note sounds (a chord's, lowest first, each once).
fn pitches(n: &INote) -> Vec<i32> {
    let mut ps: Vec<i32> = if n.chord.len() > 1 {
        n.chord.clone()
    } else {
        vec![n.midi]
    };
    ps.sort();
    ps.dedup();
    ps
}

/// Each pedal letter's notch.
pub type Pedals = Vec<(String, i8)>;
type Score = (usize, i32, i32);

/// The pedal setting for `midis` (each written note's pitches, with repeats): the one whose
/// strings give the most of them and, of those, the fewest pedals off natural, then the most
/// flats (the harp's rest). Each letter's notch: -1 flat, 0 natural, 1 sharp.
pub fn pedals(harp: &Harp, midis: &[i32]) -> Pedals {
    let n = harp.strings.len();
    let mut best: Option<(Score, Pedals)> = None;
    for code in 0..3usize.pow(PEDAL_LETTERS.len() as u32) {
        let mut c = code;
        let set: Vec<(String, i8)> = PEDAL_LETTERS
            .iter()
            .map(|l| {
                let notch = (c % 3) as i8 - 1;
                c /= 3;
                (l.to_string(), notch)
            })
            .collect();
        let named: Vec<(&str, i8)> = set.iter().map(|(l, k)| (l.as_str(), *k)).collect();
        let t = Tuning {
            cents: vec![0.0; n],
            discs: vec![0; n],
        }
        .with_pedals(harp, &named)
        .expect("the pedal letters");
        let given: BTreeSet<i64> = (0..n).map(|i| t.midi(harp, i)).collect();
        let got = midis
            .iter()
            .filter(|m| given.contains(&(**m as i64)))
            .count();
        let off = set.iter().filter(|(_, k)| *k != 0).count() as i32;
        let flats = set.iter().filter(|(_, k)| *k == -1).count() as i32;
        let score = (got, -off, flats);
        if best.as_ref().is_none_or(|(b, _)| score > *b) {
            best = Some((score, set));
        }
    }
    best.expect("a pedal setting").1
}

const N_SETTINGS: usize = 2187; // 3^7

/// Setting `code`'s notch for letter `j` of `PEDAL_LETTERS` (the base-3 digits `pedals` counts).
fn notch_of(code: usize, j: usize) -> i8 {
    ((code / 3usize.pow(j as u32)) % 3) as i8 - 1
}

/// Setting `code` by letter.
fn setting(code: usize) -> Pedals {
    PEDAL_LETTERS
        .iter()
        .enumerate()
        .map(|(j, l)| (l.to_string(), notch_of(code, j)))
        .collect()
}

fn code_of(set: &Pedals) -> usize {
    PEDAL_LETTERS
        .iter()
        .enumerate()
        .map(|(j, l)| {
            let k = set.iter().find(|(x, _)| x == l).map(|x| x.1).unwrap_or(-1);
            (k + 1) as usize * 3usize.pow(j as u32)
        })
        .sum()
}

/// Setting `code`'s strings, by the pitch each sounds (a pitch two strings give: the lower
/// string's, as the player picks it).
fn strings_of(harp: &Harp, code: usize) -> BTreeMap<i32, usize> {
    let set = setting(code);
    let named: Vec<(&str, i8)> = set.iter().map(|(l, k)| (l.as_str(), *k)).collect();
    let nh = harp.strings.len();
    let t = Tuning {
        cents: vec![0.0; nh],
        discs: vec![0; nh],
    }
    .with_pedals(harp, &named)
    .expect("the pedal letters");
    (0..nh).map(|s| (t.midi(harp, s) as i32, s)).collect()
}

fn mask(ps: &[i32]) -> u128 {
    ps.iter()
        .filter(|m| (0..128).contains(*m))
        .fold(0u128, |a, m| a | (1u128 << *m))
}

/// The pedal setting (a code, [`setting`]) each written note of `notes` is played on (the
/// module's doc): `times_s` their onsets.
pub fn pedal_plan(harp: &Harp, notes: &[INote], times_s: &[(f64, f64)]) -> Vec<usize> {
    let n = notes.len();
    let masks: Vec<u128> = notes.iter().map(|x| mask(&pitches(x))).collect();
    let every: Vec<i32> = notes.iter().flat_map(pitches).collect();
    let whole = code_of(&pedals(harp, &every));
    let strings: Vec<BTreeMap<i32, usize>> = (0..N_SETTINGS).map(|c| strings_of(harp, c)).collect();
    let given: Vec<u128> = strings
        .iter()
        .map(|m| m.keys().fold(0u128, |a, p| a | (1u128 << *p)))
        .collect();
    if masks.iter().all(|m| m & !given[whole] == 0) {
        return vec![whole; n];
    }
    let off = |c: usize| (0..7).filter(|&j| notch_of(c, j) != 0).count() as i32;
    let flats = |c: usize| (0..7).filter(|&j| notch_of(c, j) == -1).count() as i32;
    let run = |c: usize, from: usize| {
        masks[from..]
            .iter()
            .take(256)
            .take_while(|m| *m & !given[c] == 0)
            .count()
    };
    let covered = |c: usize| -> u32 { masks.iter().map(|m| (m & given[c]).count_ones()).sum() };
    let mut cur = (0..N_SETTINGS)
        .max_by_key(|&c| (run(c, 0), covered(c), -off(c), flats(c), usize::MAX - c))
        .expect("a setting");
    let mut last_use = [f64::NEG_INFINITY; 7];
    let mut per = Vec::with_capacity(n);
    for i in 0..n {
        let t = times_s[i].0;
        if masks[i] & !given[cur] != 0 {
            let changed = |c: usize| (0..7).filter(move |&j| notch_of(c, j) != notch_of(cur, j));
            cur = (0..N_SETTINGS)
                .filter(|&c| changed(c).all(|j| last_use[j] <= t - PEDAL_GAP_S))
                .max_by_key(|&c| {
                    (
                        (masks[i] & given[c]).count_ones(),
                        -(changed(c).count() as i32),
                        run(c, i),
                        -off(c),
                        flats(c),
                        usize::MAX - c,
                    )
                })
                .expect("the setting itself");
        }
        per.push(cur);
        for p in pitches(&notes[i]) {
            if let Some(&s) = strings[cur].get(&p) {
                let name = Tuning::letter_name(harp, s);
                let j = PEDAL_LETTERS
                    .iter()
                    .position(|l| *l == name)
                    .expect("a letter");
                last_use[j] = t;
            }
        }
    }
    per
}

/// Lower the notes `first..last` of a harp's planned part (None: all of it) to a take that starts
/// `LEAD_S` before the first of them and ends where the last has rung (the request's
/// `seconds`): the request is the harpist's notes (`harp::Request`).
pub fn lower(
    p: &PlannedPart,
    window: Option<(usize, usize)>,
    o: &Opts,
    harp: &Harp,
    ring_s: f64,
) -> Result<Lowered, String> {
    let all = &p.part.notes;
    let (first, last) = window.unwrap_or((0, all.len()));
    if first >= last || last > all.len() {
        return Err(format!(
            "nothing to play: notes {first}..{last} of {}",
            all.len()
        ));
    }
    // the pedals: the whole part's plan (so every piece of it is played on the same harp)
    let per = pedal_plan(harp, all, &p.times_s);
    let mut given_of: BTreeMap<usize, BTreeSet<i64>> = BTreeMap::new();
    for c in &per[first..last] {
        given_of
            .entry(*c)
            .or_insert_with(|| strings_of(harp, *c).keys().map(|m| *m as i64).collect());
    }
    let set = setting(per[first]);
    let mut cur = per[first];
    let mut changes: Vec<PedalAt> = vec![];
    // note k's setting from its first pluck at `t_s` (the take's seconds) on
    let mut switch = |k: usize, t_s: f64| {
        let c = per[k];
        for (j, l) in PEDAL_LETTERS.iter().enumerate() {
            if notch_of(c, j) != notch_of(cur, j) {
                changes.push(PedalAt {
                    t_s: t_s - LEAD_S,
                    letter: l.to_string(),
                    notch: notch_of(c, j),
                });
            }
        }
        cur = c;
    };

    let t_first = p.times_s[first].0;
    let at = |t: f64| t - t_first + LEAD_S;
    let mut unheard: BTreeMap<String, usize> = BTreeMap::new();
    let mut miss = |what: &str| *unheard.entry(what.to_string()).or_default() += 1;
    for (k, r) in &p.part.whole_part {
        if !LOWERED.contains(&k.as_str()) && !matches!(r.value, Value::Null) {
            miss(&format!("{k} (the whole part's)"));
        }
    }
    let mut out: Vec<Value> = vec![];
    let mut notes: Vec<(usize, f64, f64)> = vec![];
    let mut skipped = vec![];
    let mut graces: Vec<usize> = vec![];
    let level_of = |n: &INote| -> Result<f64, String> {
        n.fields
            .get("level")
            .and_then(|r| r.value.as_f64())
            .ok_or_else(|| format!("{}: no level (the style fills one)", n.address))
    };
    let push = |out: &mut Vec<Value>, midi: i32, t_s: f64, level_db: f64| {
        let (name, base) = DYNAMICS_DB
            .iter()
            .min_by(|a, b| {
                (a.1 - level_db)
                    .abs()
                    .partial_cmp(&(b.1 - level_db).abs())
                    .expect("a level")
            })
            .copied()
            .expect("the dynamics");
        out.push(json!({
            "t_s": t_s - LEAD_S,
            "midi": midi,
            "hand": if midi >= 60 { "R" } else { "L" },
            "dyn": name,
            "level_db": level_db - base,
        }));
    };
    for i in first..last {
        let n = &all[i];
        let has = |m: &str| n.marks.iter().any(|x| x == m);
        for (k, r) in &n.fields {
            let asked = match &r.from {
                Provenance::Written { .. } | Provenance::Edit { .. } => true,
                Provenance::Default { read, .. } => !read.is_empty(),
                Provenance::Planned { .. } => true,
            };
            if asked && !LOWERED.contains(&k.as_str()) {
                miss(k);
            }
        }
        for m in UNPLAYED_MARKS {
            if has(m) {
                miss(m);
            }
        }
        let given = &given_of[&per[i]];
        let ps: Vec<i32> = pitches(n)
            .into_iter()
            .filter(|m| {
                let ok = given.contains(&(*m as i64));
                if !ok && n.chord.len() > 1 {
                    miss("a chord's note no string gives (the pedals)");
                }
                ok
            })
            .collect();
        if ps.is_empty() {
            skipped.push(i);
            continue;
        }
        let (t0, t1) = (at(p.times_s[i].0), at(p.times_s[i].1));
        if grace(n) && i + 1 < last {
            graces.push(i);
            continue;
        }
        let mut level = level_of(n)?;
        if has_dyn(n, SFZ) {
            level += SFZ_DB;
        } else if has_dyn(n, FP) {
            level = o.levels.get("f").copied().unwrap_or(level);
        } else if has("accent") || has("marcato") {
            level += o.accent_vel;
        }
        // grace notes on the beat, each `grace_s` from it, never more than half the note
        let mut on = t0;
        if !graces.is_empty() {
            let g_s: Vec<f64> = graces
                .iter()
                .map(|k| {
                    all[*k]
                        .fields
                        .get("grace_s")
                        .and_then(|r| r.value.as_f64())
                        .unwrap_or(GRACE_S)
                })
                .collect();
            let total: f64 = g_s.iter().sum();
            let scale = if total > 0.5 * (t1 - t0) {
                0.5 * (t1 - t0) / total
            } else {
                1.0
            };
            for (k, g) in graces.drain(..).zip(g_s) {
                let d = g * scale;
                switch(k, on);
                for m in pitches(&all[k])
                    .into_iter()
                    .filter(|m| given_of[&per[k]].contains(&(*m as i64)))
                {
                    push(&mut out, m, on, level);
                }
                notes.push((k, on, on + d));
                on += d;
            }
        }
        // a chord: together, or rolled from the lowest up
        let rolled = ps.len() > 1
            && (has("arpeggio")
                || n.fields.get("chord").and_then(|r| r.value.as_str()) == Some("rolled"));
        let step = if rolled {
            n.fields
                .get("roll_s")
                .and_then(|r| r.value.as_f64())
                .unwrap_or(ROLL_S)
        } else {
            0.0
        };
        switch(i, on);
        for (j, m) in ps.iter().enumerate() {
            push(&mut out, *m, on + step * j as f64, level);
        }
        notes.push((i, on, t1));
    }
    // a grace note with nothing after it in the window: a note of its own
    for k in graces {
        let (t0, t1) = (at(p.times_s[k].0), at(p.times_s[k].1));
        let level = level_of(&all[k]).unwrap_or(0.0);
        switch(k, t0);
        for m in pitches(&all[k])
            .into_iter()
            .filter(|m| given_of[&per[k]].contains(&(*m as i64)))
        {
            push(&mut out, m, t0, level);
        }
        notes.push((k, t0, t1));
    }
    if out.is_empty() {
        return Err("nothing to play: no note here has a string".into());
    }
    // the take ends where the written notes end and the last plucked one has rung `ring_s`
    let last_on = out
        .iter()
        .filter_map(|v| v["t_s"].as_f64())
        .fold(f64::NEG_INFINITY, f64::max)
        + LEAD_S;
    let last_end = notes.iter().map(|n| n.2).fold(f64::NEG_INFINITY, f64::max);
    let seconds = (last_end + TAIL_S).max(last_on + ring_s);
    let mut request = json!({
        "notes": out,
        "pedals": set,
        "changes": changes,
        "seed": o.seed,
        "natural": o.natural,
        "seconds": seconds,
    });
    if let Some(d) = o.drift_degree {
        request["drift"] = json!(d);
    }
    Ok(Lowered {
        request,
        dynamic: None,
        wear: Wear::default(),
        seconds,
        notes,
        unheard: unheard
            .into_iter()
            .map(|(k, n)| format!("{k} on {n} note{}", if n == 1 { "" } else { "s" }))
            .collect(),
        skipped,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::session::Session;
    use crate::{Library, render};
    use std::sync::Arc;

    /// A harp part at 60 to the quarter: the take's seconds are the quarters + the lead.
    fn lowered(music: &str) -> Lowered {
        let text = format!(
            "\\tutti {{\n  format = \"tutti-score 1.0\"\n  part hp harp solo\n}}\n\n\
             hp = {{\n  \\time 4/4 \\tempo 4 = 60\n  {music}\n}}\n"
        );
        let lib = Arc::new(Library::new(Library::default_root()).unwrap());
        let s = Session::from_text(lib, &text).unwrap();
        let p = s.plan("hp").unwrap();
        assert!(p.instrument.is_harp());
        render::lowered(&p.planned, &p.instrument, None, &p.opts).unwrap()
    }

    fn notes(low: &Lowered) -> Vec<(i64, f64, String, f64)> {
        low.request["notes"]
            .as_array()
            .unwrap()
            .iter()
            .map(|n| {
                (
                    n["midi"].as_i64().unwrap(),
                    n["t_s"].as_f64().unwrap(),
                    n["dyn"].as_str().unwrap().to_string(),
                    n["level_db"].as_f64().unwrap(),
                )
            })
            .collect()
    }

    #[test]
    fn dynamics_are_the_player_s_and_chords_are_played_together_or_rolled() {
        let low = lowered("c'4\\p e'4\\mf g'4\\f c''4-> | <c e g>2 <c e g>2\\arpeggio |");
        let n = notes(&low);
        assert_eq!(n.len(), 10);
        // the first note at 0 s: the take's lead is the harp's own to cut
        assert_eq!((n[0].0, n[0].2.as_str()), (60, "p"));
        assert!(
            n[0].1.abs() < 1e-12 && (n[0].3 - 0.0018).abs() < 1e-9,
            "{n:?}"
        );
        assert_eq!((n[1].2.as_str(), n[2].2.as_str()), ("mf", "f"));
        // an accent: the style's 3 dB over the note's f
        assert!((n[3].3 - (n[2].3 + 3.0)).abs() < 1e-9, "{n:?}");
        // a chord together, then rolled from the lowest up
        assert!(n[4..7].iter().all(|x| (x.1 - 4.0).abs() < 1e-9), "{n:?}");
        assert_eq!([n[7].0, n[8].0, n[9].0], [48, 52, 55]);
        assert!((n[8].1 - n[7].1 - ROLL_S).abs() < 1e-12);
        assert!(low.unheard.is_empty(), "{:?}", low.unheard);
        assert!(low.skipped.is_empty());
        // C major: every pedal natural
        let pedals = low.request["pedals"].as_array().unwrap();
        assert!(pedals.iter().all(|p| p[1] == 0), "{pedals:?}");
        // what the take reads
        let r = crate::harp::Request::parse(&low.request).unwrap();
        assert_eq!(r.notes.len(), 10);
        assert!(r.natural && r.drift.is_none());
        assert!(low.seconds >= 6.0 + tutti_harp::player::TAIL_S);
    }

    #[test]
    fn the_pedals_give_the_most_notes_and_a_note_none_gives_is_named() {
        // B flat major: B and E flat; then an F sharp and an F natural, which one setting can't
        // both give (F sharp is also G flat: the G pedal flat gives it, the F pedal natural F)
        let low = lowered("bes4\\mf ees'4 f'4 fis'4 | d'4 bes4 r2 |");
        let n = notes(&low);
        assert_eq!(n.len(), 6, "{n:?}");
        let pedals: BTreeMap<String, i64> = low.request["pedals"]
            .as_array()
            .unwrap()
            .iter()
            .map(|p| (p[0].as_str().unwrap().to_string(), p[1].as_i64().unwrap()))
            .collect();
        assert_eq!((pedals["B"], pedals["E"], pedals["G"]), (-1, -1, -1));
        assert!(low.skipped.is_empty());
        // one setting: no change
        assert!(low.request["changes"].as_array().unwrap().is_empty());
    }

    #[test]
    fn a_pedal_changes_where_no_one_setting_gives_the_notes() {
        // six semitones in a row: seven letters give at most five of them in one setting, so a
        // pedal moves (once: the setting at the start lasts the longest) and every note plays
        let low = lowered("c'4\\mf cis'4 d'4 dis'4 | e'4 f'4 r2 |");
        assert!(low.skipped.is_empty(), "{:?}", low.skipped);
        assert_eq!(notes(&low).len(), 6);
        let changes = low.request["changes"].as_array().unwrap();
        assert_eq!(changes.len(), 1, "{changes:?}");
        // at the note that needs it (the take's seconds, the first note at 0)
        let t = changes[0]["t_s"].as_f64().unwrap();
        assert!(
            notes(&low).iter().any(|n| (n.1 - t).abs() < 1e-12),
            "{changes:?}"
        );
        // E, F, F sharp, G: three letters can't give four semitones (F, G, F sharp alone are E
        // sharp, F sharp, G); E natural, F natural, G flat, then the G pedal up for the G, which
        // also gives the second bar's E and F
        let low = lowered("e'4\\mf f'4 fis'4 g'4 | e'4 f'4 r2 |");
        assert!(low.skipped.is_empty());
        let changes = low.request["changes"].as_array().unwrap();
        assert_eq!(changes.len(), 1, "{changes:?}");
        assert_eq!(
            (&changes[0]["letter"], &changes[0]["notch"]),
            (&json!("G"), &json!(0))
        );
        assert!((changes[0]["t_s"].as_f64().unwrap() - 3.0).abs() < 1e-12);
        // too quick to move: a semitone on one letter a sixteenth apart at 240 to the quarter
        // (62 ms) can't change, so a note is named
        let low = lowered("\\tempo 4 = 240 e'16\\mf f'16 fis'16 g'16 r4 r2 |");
        assert_eq!(low.skipped.len(), 1, "{:?}", low.skipped);
    }
}
