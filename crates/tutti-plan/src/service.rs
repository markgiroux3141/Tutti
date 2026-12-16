//! The planners as a service over the score format (docs/orchestration/SCORE_FORMAT.md "Pins and
//! planners"): fill's interpreted part in, the same part with the planners' fields out, each with
//! its provenance (`planned`: the planner, its version, its style, why, the costs, the next best).
//!
//! - **Pins:** a field the score or an edit set (`string`, `finger`, `position`, `bow`, `slide`,
//!   `divide`) is a constraint; the planners plan around it and never write over it. A style's
//!   constant (a `default` that read no mark) is not a pin.
//! - **The stance:** plan and tell (the default: every planned field says why), or plan silently
//!   (the reasons dropped). Asking first is not built.
//! - **What runs:** the style's `planners` setting ("player": the player decides at render, as
//!   today's defaults; a fingering or vibrato style's name; "plan" for the bowing), overridable
//!   per call. The order: timing (the seconds the rest read), bowing (its strokes feed the rest),
//!   gestures (each stroke's start), vibrato (its stopped open pitches are kept by the
//!   fingering), fingering.
//! - **Time:** the planners read seconds: the timing planner's (`on_s` / `end_s` planned per
//!   note), the score's own when every note pins them (a recording's), else the notes timed
//!   nominally: the printed tempo, no rubato, no grace notes before the beat (`nominal_times`).

use crate::bowing::{self, SNote};
use crate::fingering::{self, NamedStyle, Note, SlideMark};
use crate::{gestures, timing, vibrato};
use serde::Serialize;
use serde_json::{Value, json};
use std::collections::BTreeMap;
use tutti_score::fill::{Alternative, INote, Interpreted, Provenance, Resolved};
use tutti_score::unfold::Finding;
use tutti_strings::player::hand::Place;
use tutti_strings::player::profile::PlayerProfile;

/// What to plan.
#[derive(Clone, Debug)]
pub struct Options {
    /// None: the player's own fingering at render (nothing planned here)
    pub fingering: Option<NamedStyle>,
    /// plan the bow's directions and divide slurs longer than the bow
    pub bowing: bool,
    /// the slides: "style", "all" or "none" (`fingering.SLIDE_MODES`)
    pub slides: String,
    /// None: the player's own vibrato at render (its profile's rate and swing on every note)
    pub vibrato: Option<VibratoChoice>,
    /// None: the notes at the printed tempo (the player's own timing at render)
    pub timing: Option<TimingChoice>,
    /// None: the player's own gestures (its rules, no drift)
    pub gestures: Option<GestureChoice>,
    /// plan and tell (true) or plan silently
    pub tell: bool,
}

/// The gestures planner's style (its spreads and degree) and the take's seed.
#[derive(Clone, Debug)]
pub struct GestureChoice {
    pub style: gestures::Style,
    pub seed: u64,
}

/// The timing planner's style and its random part.
#[derive(Clone, Debug)]
pub struct TimingChoice {
    pub style: timing::Style,
    /// "style" (the style's random part), "white" or "none"
    pub noise: String,
    /// the take's seed (the random part's)
    pub seed: u64,
}

#[derive(Clone, Debug, Serialize)]
pub struct PlannedPart {
    /// the part, its notes' fields with the planned ones in
    pub part: Interpreted,
    /// the seconds the planners read, per note
    pub times_s: Vec<(f64, f64)>,
    /// how they were timed
    pub timing: String,
}

/// The notes timed at the printed tempo (each note at the tempo in force at its written
/// position), from the first onset; an error when the part has no tempo.
///
/// The time from one note to the next (and from the start to the first) follows every tempo
/// mark between them, a mark on a rest included, where the written positions run on as the
/// played ones do; across a repeat's jump it is the earlier note's tempo, as before 2026-12-16
/// (when a mark on a rest was lost: K. 622's clarinet, resting through a tutti, came back 1.7 s
/// late).
pub fn nominal_times(it: &Interpreted) -> Result<Vec<(f64, f64)>, String> {
    if it.tempo.is_empty() {
        return Err(
            "no tempo: the planners need seconds (print a metronome mark, or an edit `tempo_bpm=`)"
                .into(),
        );
    }
    let bpm = |wpos: f64| -> f64 {
        it.tempo
            .iter()
            .rev()
            .find(|p| p.at <= wpos + 1e-9)
            .unwrap_or(&it.tempo[0])
            .value
    };
    // seconds over the written positions [a, b), each stretch at the tempo in force there
    let span = |a: f64, b: f64| -> f64 {
        let mut cuts: Vec<f64> = it
            .tempo
            .iter()
            .map(|p| p.at)
            .filter(|&x| x > a + 1e-9 && x < b - 1e-9)
            .collect();
        cuts.sort_by(f64::total_cmp);
        let mut s = 0.0;
        let mut x = a;
        for c in cuts.into_iter().chain(std::iter::once(b)) {
            s += (c - x) * 60.0 / bpm(x);
            x = c;
        }
        s
    };
    let mut out = vec![];
    let mut t = 0.0;
    let mut last: Option<(f64, f64, f64)> = None; // (onset, written position, its bpm)
    for n in &it.notes {
        let (on, w) = (n.onset.to_f64(), n.wpos.to_f64());
        let b = bpm(w);
        if let Some((o, ow, ob)) = last {
            t += if ((on - o) - (w - ow)).abs() < 1e-9 {
                span(ow, w)
            } else {
                (on - o) * 60.0 / ob
            };
        } else {
            t = if (on - w).abs() < 1e-9 {
                span(0.0, w)
            } else {
                on * 60.0 / b
            };
        }
        out.push((t, t + n.beats.to_f64() * 60.0 / b));
        last = Some((on, w, b));
    }
    Ok(out)
}

/// A field the planners must keep: anything but a style's constant or a planner's own.
fn pin<'a>(n: &'a INote, key: &str) -> Option<&'a Value> {
    let r = n.fields.get(key)?;
    match &r.from {
        Provenance::Planned { .. } => None,
        Provenance::Default { read, .. } if read.is_empty() => None,
        _ => Some(&r.value),
    }
}

fn as_int(v: &Value) -> Option<i64> {
    v.as_i64()
        .or_else(|| v.as_f64().filter(|f| f.fract() == 0.0).map(|f| f as i64))
        .or_else(|| v.as_str().and_then(|s| s.trim().parse().ok()))
}

fn string_index(prof: &PlayerProfile, name: &str) -> Option<i32> {
    let name = name.trim();
    let name = name.strip_prefix("sul ").unwrap_or(name).trim();
    prof.constants
        .string_names
        .chars()
        .position(|c| c.to_string().eq_ignore_ascii_case(name))
        .map(|i| i as i32)
}

fn string_name(prof: &PlayerProfile, s: i32) -> String {
    prof.constants
        .string_names
        .chars()
        .nth(s as usize)
        .map(String::from)
        .unwrap_or_else(|| s.to_string())
}

fn describe(prof: &PlayerProfile, p: &Place) -> String {
    if p.finger == 0 {
        format!("the open {}", string_name(prof, p.string))
    } else {
        format!(
            "{} string, finger {}, hand at {}",
            string_name(prof, p.string),
            p.finger,
            p.position
        )
    }
}

fn round3(x: f64) -> f64 {
    (x * 1000.0).round() / 1000.0
}

struct Writer<'a> {
    tell: bool,
    findings: &'a mut Vec<Finding>,
    part: String,
}

impl Writer<'_> {
    fn finding(&mut self, level: &str, n: &INote, msg: String) {
        self.findings.push(Finding::new(
            level,
            &self.part,
            Some(n.address.clone()),
            msg,
        ));
    }

    fn part_finding(&mut self, level: &str, msg: String) {
        self.findings
            .push(Finding::new(level, &self.part, None, msg));
    }
}

/// Run the planners on a filled part.
pub fn plan_part(
    it: &Interpreted,
    prof: &PlayerProfile,
    opts: &Options,
    times: Option<Vec<(f64, f64)>>,
) -> Result<PlannedPart, String> {
    let mut out = it.clone();
    let mut findings = vec![];
    let mut w = Writer {
        tell: opts.tell,
        findings: &mut findings,
        part: it.part.clone(),
    };
    let (times, timing) = timed(it, opts, times, &mut out.notes, &mut w)?;
    // the strokes: slurs, then any division
    let mut stroke: Vec<i64> = vec![];
    for (i, n) in it.notes.iter().enumerate() {
        let s = match stroke.last() {
            Some(&s) if i > 0 && !n.slurred => s + 1,
            Some(&s) => s,
            None => 0,
        };
        stroke.push(s);
    }
    if opts.bowing {
        plan_bowing(it, prof, &times, &mut stroke, &mut out.notes, &mut w);
    }
    if let Some(g) = &opts.gestures {
        plan_gestures(it, prof, g, &times, &stroke, &mut out.notes, &mut w);
    }
    let mut stops = BTreeMap::new();
    if let Some(v) = &opts.vibrato {
        let write_strings = opts.fingering.is_none();
        stops = plan_vibrato(
            it,
            prof,
            v,
            &times,
            &stroke,
            write_strings,
            &mut out.notes,
            &mut w,
        );
    }
    if let Some(st) = &opts.fingering {
        plan_fingering(
            it,
            prof,
            st,
            &opts.slides,
            &times,
            &stroke,
            &stops,
            &mut out.notes,
            &mut w,
        );
    }
    out.findings.extend(findings);
    Ok(PlannedPart {
        part: out,
        times_s: times,
        timing,
    })
}

/// A part whose only planner is the timing (a wind's: docs/woodwind/WR4_HANDOFF.md): the notes'
/// seconds as [`plan_part`] times them, nothing else planned. The bowed strings' planners are
/// refused here (they need a strings player).
pub fn plan_timed(
    it: &Interpreted,
    opts: &Options,
    times: Option<Vec<(f64, f64)>>,
) -> Result<PlannedPart, String> {
    if opts.bowing || opts.gestures.is_some() || opts.vibrato.is_some() || opts.fingering.is_some()
    {
        return Err(
            "only the timing planner plans this part (the others are the bowed strings')".into(),
        );
    }
    let mut out = it.clone();
    let mut findings = vec![];
    let mut w = Writer {
        tell: opts.tell,
        findings: &mut findings,
        part: it.part.clone(),
    };
    let (times, timing) = timed(it, opts, times, &mut out.notes, &mut w)?;
    out.findings.extend(findings);
    Ok(PlannedPart {
        part: out,
        times_s: times,
        timing,
    })
}

/// The notes' seconds: given, pinned by every note, the timing planner's, or nominal.
fn timed(
    it: &Interpreted,
    opts: &Options,
    times: Option<Vec<(f64, f64)>>,
    notes: &mut [INote],
    w: &mut Writer,
) -> Result<(Vec<(f64, f64)>, String), String> {
    let pinned: Vec<Option<(f64, f64)>> = it
        .notes
        .iter()
        .map(|n| match (pin(n, "on_s"), pin(n, "end_s")) {
            (Some(a), Some(b)) => Some((a.as_f64()?, b.as_f64()?)),
            _ => None,
        })
        .collect();
    let all_pinned = !pinned.is_empty() && pinned.iter().all(Option::is_some);
    let (times, timing) = match times {
        Some(t) => (t, "given".to_string()),
        None if all_pinned => (
            pinned.into_iter().flatten().collect(),
            "the score's: every note's on_s / end_s (a recording's timing, kept)".into(),
        ),
        None => match &opts.timing {
            Some(_) if pinned.iter().any(Option::is_some) => {
                w.part_finding(
                    "warning",
                    "some notes pin on_s / end_s, not all: not timed (pins are never written \
                     over; pin every note or none), the printed tempo used"
                        .into(),
                );
                (
                    nominal_times(it)?,
                    "nominal: some notes pin their seconds, not all".into(),
                )
            }
            Some(tc) => plan_timing(it, tc, notes, w)?,
            None => (
                nominal_times(it)?,
                "nominal: the printed tempo, no rubato (the player times it at render)".into(),
            ),
        },
    };
    if times.len() != it.notes.len() {
        return Err(format!(
            "{} times for {} notes",
            times.len(),
            it.notes.len()
        ));
    }
    Ok((times, timing))
}

/// A note's printed bar, the number the score's bar marks use (`phrase=`, `rall=`, `tonic=`);
/// `INote.bar` counts the played bars from 1 (repeats unfolded, the old reader's numbering).
pub fn printed_bar(n: &INote) -> i64 {
    n.wbar
}

/// The part's notes as `timing_rules.notes_of` reads a Piece, and its tempo (quarters a
/// minute). A rest joins the note before it (its IOI; the last note's to its bar's end); a
/// chord is its highest pitch; the strokes are the slurs (before any division); a note's phrase
/// is the first marked one holding its bar, its place there its middle's (bars from the meter);
/// its tonic the `tonic=` edit in force, else the key signature's, else C (`notes_of`'s
/// default). The rules read one tempo (`Piece.tempo_bpm`): a part that changes tempo is refused.
pub fn timing_notes(it: &Interpreted) -> Result<(Vec<timing::Note>, f64), String> {
    let Some(t0) = it.tempo.first() else {
        return Err(
            "no tempo: the timing rules need one (a metronome mark or `tempo_bpm=`)".into(),
        );
    };
    if let Some(p) = it.tempo.iter().find(|p| p.value != t0.value) {
        return Err(format!(
            "the tempo changes ({} to {} at quarter {}): the timing rules read one tempo (not built)",
            t0.value, p.value, p.at
        ));
    }
    let bar_q = |wpos: f64| -> f64 {
        it.meter
            .iter()
            .rev()
            .find(|m| m.0 <= wpos + 1e-9)
            .map_or(4.0, |m| m.1)
    };
    let tonic = |n: &INote| -> i64 {
        let pb = printed_bar(n);
        if let Some(t) = it.tonics.iter().rev().find(|t| t.bar <= pb) {
            return t.tonic as i64;
        }
        let w = n.wpos.to_f64();
        it.keys
            .iter()
            .rev()
            .find(|k| k.at <= w + 1e-9)
            .map_or(0, |k| k.tonic as i64)
    };
    let mut out: Vec<timing::Note> = vec![];
    let mut index = 0;
    let mut stroke = 0;
    for (i, n) in it.notes.iter().enumerate() {
        let on = n.onset.to_f64();
        let beats = n.beats.to_f64();
        let beat = n.wbeat.to_f64();
        let bq = bar_q(n.wpos.to_f64());
        let rest = match it.notes.get(i + 1) {
            Some(nx) => nx.onset.to_f64() - (on + beats),
            None => (on - beat + bq) - (on + beats),
        };
        let rest = if rest > 1e-9 { rest } else { 0.0 };
        if i > 0 {
            index = if n.wbar == it.notes[i - 1].wbar {
                index + 1
            } else {
                0
            };
            if !n.slurred {
                stroke += 1;
            }
        }
        let pb = printed_bar(n);
        let mid = pb as f64 + (beat + 0.5 * beats) / bq;
        let (phrase, x) = it
            .phrases
            .iter()
            .enumerate()
            .find(|(_, p)| p.first <= pb && pb <= p.last)
            .map_or((-1, 0.5), |(k, p)| {
                (
                    k as i64,
                    (mid - p.first as f64) / (p.last - p.first + 1) as f64,
                )
            });
        out.push(timing::Note {
            bar: pb,
            index,
            beat,
            beats: beats + rest,
            midi: n.chord.iter().copied().max().unwrap_or(n.midi).max(n.midi) as i64,
            stroke,
            vel: n
                .fields
                .get("level")
                .and_then(|r| r.value.as_f64())
                .unwrap_or(0.5),
            phrase,
            x,
            tonic: tonic(n),
            shift_next: false,
            rest_beats: rest,
        });
    }
    Ok((out, t0.value))
}

/// The timing planner on the part: each note's onset and end (`on_s`, `end_s`) by the style's
/// rules and its random part, from the first note's nominal onset; the reason each note's IOI
/// ratio and the rules that made it. No hand shifts are read (the `shift` rule: the scripts pass
/// none).
fn plan_timing(
    it: &Interpreted,
    tc: &TimingChoice,
    notes: &mut [INote],
    w: &mut Writer,
) -> Result<(Vec<(f64, f64)>, String), String> {
    let (tn, bpm) = timing_notes(it)?;
    let rall: Vec<i64> = it.ralls.iter().map(|r| r.bar).collect();
    let st = &tc.style;
    let t = timing::timing(&tn, bpm, &rall, st, tc.seed, &tc.noise)?;
    let start = nominal_times(it)?.first().map_or(0.0, |x| x.0);
    let times: Vec<(f64, f64)> = t
        .times
        .iter()
        .map(|(a, b)| (a + start, b + start))
        .collect();
    let feat = |k: &str, i: usize| -> f64 {
        t.features
            .iter()
            .find(|(n, _)| *n == k)
            .map_or(0.0, |(_, v)| v[i])
    };
    for (i, &(a, b)) in times.iter().enumerate() {
        let mut terms: BTreeMap<String, f64> = BTreeMap::new();
        let mut parts = vec![];
        let mut add = |k: &str, v: f64| {
            let v = st.amount * v;
            if v.abs() >= 5e-4 {
                parts.push(format!("{k} {v:+.3}"));
                terms.insert(k.to_string(), round3(v));
            }
        };
        for (k, wt) in &st.weights.0 {
            if k != "rall" && k != "final" {
                add(k, wt * feat(k, i));
            }
        }
        // the rall. and the final ritardando: the larger where both reach the note (`predict`)
        let r = st
            .weights
            .get("rall")
            .map_or(0.0, |wt| wt * feat("rall", i));
        let f = st
            .weights
            .get("final")
            .map_or(0.0, |wt| wt * feat("final", i));
        if r != 0.0 && f != 0.0 {
            if r.abs() >= f.abs() {
                add("rall", r);
            } else {
                add("final", f);
            }
        } else {
            add("rall", r);
            add("final", f);
        }
        let rules = if parts.is_empty() {
            "no rule reaches it".to_string()
        } else {
            parts.join(", ")
        };
        let rnd = t.random[i];
        if rnd != 0.0 {
            terms.insert("random".into(), round3(rnd));
        }
        terms.insert("keep".into(), round3(t.keep));
        let ratio = (t.deviation[i] + rnd).exp() * t.keep;
        let why = format!(
            "{}: the IOI x {ratio:.3} (in log: {rules}; random {rnd:+.3}; the mean tempo kept x {:.3})",
            st.name, t.keep
        );
        for (key, value) in [("on_s", a), ("end_s", b)] {
            let from = planned(
                w,
                timing::PLANNER,
                timing::VERSION,
                &st.name,
                why.clone(),
                terms.clone(),
                None,
            );
            notes[i].fields.insert(
                key.into(),
                Resolved {
                    value: json!(value),
                    from,
                },
            );
        }
    }
    let label = format!(
        "the timing rules: {} at {} (random part {}, seed {})",
        st.name, st.amount, tc.noise, tc.seed
    );
    Ok((times, label))
}

/// The strokes with a start of their own (`gestures`): not plucked, struck, bounced or
/// tremolo'd (those have their own models).
const BOWLESS: [&str; 6] = ["pizz", "lh_pizz", "snap", "battuto", "spiccato", "ricochet"];

/// What a finger doesn't land for as an ordinary bowed note does (`landing_x`): the plucked
/// and struck strokes (the hand is down before the pluck), and notes carrying these (a
/// trill's and a fingered tremolo's alternation, a harmonic's touch, a chord's hand).
const UNLANDED_STROKES: [&str; 4] = ["pizz", "lh_pizz", "snap", "battuto"];
const UNLANDED_FIELDS: [&str; 5] = ["trill_aux", "ftrem", "harmonic", "hgliss", "chord"];

fn stroke_word(n: &INote) -> Option<&str> {
    n.fields.get("stroke").and_then(|r| r.value.as_str())
}

/// The gestures planner on the part: each note's `landing_x` (how long its fingers take to land:
/// a drift around the player's own time, held under the player's longest landing and a share
/// of the note's length), and each bow start's `attack_x` (the first note of each stroke,
/// after the bowing's divisions), a start from rest (the take's first, after a gap, a stopped or
/// lifted stroke) or a bow change (the bow moving), with that start's measured spread; pins kept.
fn plan_gestures(
    it: &Interpreted,
    prof: &PlayerProfile,
    g: &GestureChoice,
    times: &[(f64, f64)],
    stroke: &[i64],
    notes: &mut [INote],
    w: &mut Writer,
) {
    let st = &g.style;
    for (i, n) in it.notes.iter().enumerate() {
        let lands = !stroke_word(n).is_some_and(|s| UNLANDED_STROKES.contains(&s))
            && !UNLANDED_FIELDS.iter().any(|k| n.fields.contains_key(*k))
            && pin(n, "finger").and_then(as_int) != Some(0)
            && pin(n, "landing_x").is_none();
        if lands {
            let z = gestures::draw_landing(g.seed, &n.address);
            let (drawn, sd, zc, degree) = gestures::landing(st, z);
            // the landing's time: the player's x the factor, at most the player's longest
            // and a share of the note (never under the player's own)
            let own = prof.constants.finger_close_s;
            let len = times[i].1 - times[i].0;
            let most_s = prof
                .constants
                .finger_close_max_s
                .min(st.landing_note_share * len)
                .max(own);
            let x = drawn.min(most_s / own);
            let held = if x < drawn {
                format!(
                    ", held to {:.0} ms (the player's longest {:.0} ms, {} of the note)",
                    1e3 * most_s,
                    1e3 * prof.constants.finger_close_max_s,
                    st.landing_note_share
                )
            } else {
                String::new()
            };
            let why = format!(
                "the fingers' landing: the player's {:.0} ms x {x:.3} ({} at degree {degree}: \
                 {sd} sd in log x z {zc:+.2}){held}",
                1e3 * own,
                st.name
            );
            let terms: BTreeMap<String, f64> = [
                ("z".to_string(), round3(zc)),
                ("sd".to_string(), sd),
                ("degree".to_string(), degree),
                ("landing_s".to_string(), round3(own * x)),
            ]
            .into_iter()
            .collect();
            let from = planned(
                w,
                gestures::PLANNER,
                gestures::VERSION,
                &st.name,
                why,
                terms,
                None,
            );
            notes[i].fields.insert(
                "landing_x".into(),
                Resolved {
                    value: json!(x),
                    from,
                },
            );
        }
        if i > 0 && stroke[i] == stroke[i - 1] {
            continue; // slurred: no start of its own
        }
        let bowless = |m: &INote| {
            m.fields.contains_key("trem") || stroke_word(m).is_some_and(|s| BOWLESS.contains(&s))
        };
        if bowless(n) || pin(n, "attack_x").is_some() {
            continue;
        }
        let start = match i.checked_sub(1).map(|k| &it.notes[k]) {
            None => gestures::Start::Rest,
            Some(p) => {
                let gap = times[i].0 - times[i - 1].1 > 1e-3;
                let stopped = stroke_word(p).is_some_and(|s| s == "staccato" || s == "martele");
                if gap || stopped || bowless(p) {
                    gestures::Start::Rest
                } else {
                    gestures::Start::Change
                }
            }
        };
        let z = gestures::draw(g.seed, &n.address);
        let (x, sd, zc) = gestures::factor(st, start, z);
        let why = format!(
            "{}: the player's acceleration x {x:.3} ({} at degree {}: {sd} sd in log x z {zc:+.2})",
            start.name(),
            st.name,
            st.degree
        );
        let terms: BTreeMap<String, f64> = [
            ("z".to_string(), round3(zc)),
            ("sd".to_string(), sd),
            ("degree".to_string(), st.degree),
        ]
        .into_iter()
        .collect();
        let from = planned(
            w,
            gestures::PLANNER,
            gestures::VERSION,
            &st.name,
            why,
            terms,
            None,
        );
        notes[i].fields.insert(
            "attack_x".into(),
            Resolved {
                value: json!(x),
                from,
            },
        );
    }
}

fn planned(
    w: &Writer,
    planner: &str,
    version: &str,
    rule: &str,
    why: String,
    terms: BTreeMap<String, f64>,
    alternative: Option<Alternative>,
) -> Provenance {
    if w.tell {
        Provenance::Planned {
            planner: planner.into(),
            version: version.into(),
            rule: rule.into(),
            why,
            terms,
            alternative,
        }
    } else {
        Provenance::Planned {
            planner: planner.into(),
            version: version.into(),
            rule: rule.into(),
            why: String::new(),
            terms: BTreeMap::new(),
            alternative: None,
        }
    }
}

fn plan_bowing(
    it: &Interpreted,
    prof: &PlayerProfile,
    times: &[(f64, f64)],
    stroke: &mut [i64],
    notes: &mut [INote],
    w: &mut Writer,
) {
    let sn: Vec<SNote> = it
        .notes
        .iter()
        .zip(times)
        .zip(stroke.iter())
        .map(|((n, t), s)| SNote {
            t0: t.0,
            t1: t.1,
            bar: n.bar,
            beat: n.beat.to_f64(),
            stroke: *s,
            vel: n.fields.get("level").and_then(|r| r.value.as_f64()),
            divide: pin(n, "divide").is_some_and(|v| v.as_bool().unwrap_or(true)),
        })
        .collect();
    let div = bowing::divide_slurs(prof, &sn, bowing::DIVIDE_NEED);
    stroke.copy_from_slice(&div.strokes);
    for (i, why) in &div.why {
        if pin(&it.notes[*i], "divide").is_none() {
            let from = planned(
                w,
                bowing::PLANNER,
                bowing::VERSION,
                "divide_slurs",
                why.clone(),
                BTreeMap::new(),
                None,
            );
            notes[*i].fields.insert(
                "divide".into(),
                Resolved {
                    value: json!(true),
                    from,
                },
            );
        }
    }
    let sn: Vec<SNote> = sn
        .into_iter()
        .zip(stroke.iter())
        .map(|(n, s)| SNote { stroke: *s, ..n })
        .collect();
    let (strokes, of_note) = bowing::schedule_strokes(&sn);
    // the pins: the first marked note of each stroke; a stroke marked both ways is a finding
    let mut pins: Vec<Option<i32>> = vec![None; strokes.len()];
    let mut first: Vec<Option<usize>> = vec![None; strokes.len()];
    for (i, n) in it.notes.iter().enumerate() {
        let k = of_note[i];
        first[k].get_or_insert(i);
        let Some(v) = pin(n, "bow") else { continue };
        let d = match v.as_str() {
            Some("down") => 1,
            Some("up") => -1,
            _ => {
                w.finding("warning", n, format!("bow={v}: not a direction (down, up)"));
                continue;
            }
        };
        match pins[k] {
            Some(p) if p != d => w.finding(
                "error",
                n,
                "a stroke marked both down-bow and up-bow: the first mark kept".into(),
            ),
            Some(_) => {}
            None => pins[k] = Some(d),
        }
    }
    let plan = bowing::plan_explained(&strokes, &pins);
    for (k, (d, r)) in plan.into_iter().enumerate() {
        let Some(i) = first[k] else { continue };
        if pins[k].is_some() {
            continue;
        }
        let alt = r.other_extra.is_finite().then(|| Alternative {
            value: json!(if d > 0 { "up" } else { "down" }),
            extra_cost: round3(r.other_extra),
        });
        let mut terms = BTreeMap::new();
        if r.cost != 0.0 {
            terms.insert(r.rule.clone(), r.cost);
        }
        let from = planned(
            w,
            bowing::PLANNER,
            bowing::VERSION,
            &r.rule,
            r.why,
            terms,
            alt,
        );
        notes[i].fields.insert(
            "bow".into(),
            Resolved {
                value: json!(if d > 0 { "down" } else { "up" }),
                from,
            },
        );
    }
}

#[allow(clippy::too_many_arguments)]
fn plan_fingering(
    it: &Interpreted,
    prof: &PlayerProfile,
    st: &NamedStyle,
    mode: &str,
    times: &[(f64, f64)],
    stroke: &[i64],
    stops: &BTreeMap<usize, i32>,
    notes: &mut [INote],
    w: &mut Writer,
) {
    let rule = st.name.clone().unwrap_or_else(|| "provisional".into());
    let mut fnotes = vec![];
    for (i, ((n, t), s)) in it.notes.iter().zip(times).zip(stroke).enumerate() {
        let only = match pin(n, "string") {
            // the vibrato planner's stopped open pitch: the string below, kept
            None => stops.get(&i).copied(),
            Some(v) => match v.as_str().and_then(|x| string_index(prof, x)) {
                Some(s) => Some(s),
                None => {
                    w.finding(
                        "error",
                        n,
                        format!(
                            "string={v}: not one of the {}'s strings ({})",
                            prof.instrument, prof.constants.string_names
                        ),
                    );
                    None
                }
            },
        };
        let finger = match pin(n, "finger") {
            None => None,
            Some(v) => match as_int(v) {
                Some(f) if (0..=4).contains(&f) => Some(f as i32),
                _ => {
                    w.finding(
                        "warning",
                        n,
                        format!(
                            "finger={v}: not planned around yet (0-4 only); left to the planner"
                        ),
                    );
                    None
                }
            },
        };
        let position = pin(n, "position").and_then(as_int).map(|b| b as i32);
        let slide = pin(n, "slide").and_then(|v| match v.as_str() {
            Some("port" | "B" | "L") => Some(SlideMark::Flag(true)),
            Some("none" | "plain") => Some(SlideMark::Flag(false)),
            Some("auto") => Some(SlideMark::Word("auto".into())),
            _ => None,
        });
        fnotes.push(Note {
            midi: n.midi,
            t0: t.0,
            t1: t.1,
            stroke: Some(*s),
            only,
            aux: n
                .fields
                .get("trill_aux")
                .and_then(|r| as_int(&r.value))
                .map(|a| a as i32),
            free: !n.chord.is_empty() || n.fields.contains_key("harmonic"),
            slide,
            finger,
            position,
        });
    }
    let plan = match fingering::plan_explained(prof, &fnotes, &st.style, None) {
        Ok(p) => p,
        Err(e) => {
            let at = e
                .strip_prefix("note ")
                .and_then(|x| x.split(' ').next())
                .and_then(|x| x.parse::<usize>().ok());
            let n = &it.notes[at.unwrap_or(0)];
            w.finding(
                "error",
                n,
                format!("fingering: {e} (under its pins): the part is not fingered"),
            );
            return;
        }
    };
    // a costly pin: the plan without the score's places, compared
    let pinned = fnotes
        .iter()
        .any(|n| n.only.is_some() || n.finger.is_some() || n.position.is_some());
    if pinned {
        let free: Vec<Note> = fnotes
            .iter()
            .map(|n| Note {
                only: None,
                finger: None,
                position: None,
                ..n.clone()
            })
            .collect();
        if let Ok(fp) = fingering::plan_explained(prof, &free, &st.style, None) {
            let cost = |p: &[Option<(Place, fingering::Reason)>]| -> f64 {
                p.iter()
                    .flatten()
                    .map(|(_, r)| r.terms.values().sum::<f64>())
                    .sum()
            };
            let extra = cost(&plan) - cost(&fp);
            if extra > 1e-9 {
                for (i, n) in fnotes.iter().enumerate() {
                    let pinned_here =
                        n.only.is_some() || n.finger.is_some() || n.position.is_some();
                    if let (true, Some((a, _)), Some((b, _))) = (pinned_here, &plan[i], &fp[i])
                        && a != b
                    {
                        w.finding(
                            "info",
                            &it.notes[i],
                            format!(
                                "the score's places cost the phrase {:.2} more than the planner's own, which plays this note on {}",
                                extra,
                                describe(prof, b)
                            ),
                        );
                    }
                }
            }
        }
    }
    let places: Vec<Option<Place>> = plan.iter().map(|x| x.as_ref().map(|(p, _)| *p)).collect();
    for (i, x) in plan.into_iter().enumerate() {
        let Some((p, r)) = x else { continue };
        let n = &it.notes[i];
        if r.terms
            .get("port")
            .is_some_and(|c| *c >= fingering::FORCE_SLIDE)
        {
            w.finding(
                "warning",
                n,
                "a marked slide the hand can't make by a shift on one string".into(),
            );
        }
        let alt = r.alternative.map(|(a, extra)| Alternative {
            value: json!(describe(prof, &a)),
            extra_cost: round3(extra),
        });
        let paid: Vec<String> = r
            .terms
            .iter()
            .map(|(k, v)| format!("{k} {:.2}", v))
            .collect();
        let why = format!(
            "{}: {}{}",
            describe(prof, &p),
            if paid.is_empty() {
                "costs nothing".to_string()
            } else {
                paid.join(" + ")
            },
            match &alt {
                Some(a) => format!(
                    "; next best {} at +{:.2}",
                    a.value.as_str().unwrap_or(""),
                    a.extra_cost
                ),
                None => String::new(),
            }
        );
        let terms: BTreeMap<String, f64> = r
            .terms
            .iter()
            .map(|(k, v)| (k.clone(), round3(*v)))
            .collect();
        let fields = [
            ("string", json!(string_name(prof, p.string))),
            ("finger", json!(p.finger.to_string())),
            ("position", json!(p.position)),
        ];
        for (k, (key, value)) in fields.into_iter().enumerate() {
            if pin(n, key).is_some() {
                continue;
            }
            // the reason once, on the string; the finger and the position point to it
            let (why, terms, alt) = if k == 0 {
                (why.clone(), terms.clone(), alt.clone())
            } else {
                ("as the string's plan".to_string(), BTreeMap::new(), None)
            };
            let from = planned(
                w,
                fingering::PLANNER,
                fingering::VERSION,
                &rule,
                why,
                terms,
                alt,
            );
            notes[i].fields.insert(key.into(), Resolved { value, from });
        }
    }
    for i in fingering::slide_indices(&fnotes, &places, st.slides, mode) {
        if pin(&it.notes[i], "slide").is_some() {
            continue;
        }
        let why = if fnotes[i].auto() {
            "an expressive slide: a shift a leap apart on one string, in a passage marked for them"
        } else if mode == "all" {
            "an expressive slide: every shift a leap apart on one string (mode all)"
        } else {
            "an expressive slide: the style slides at its shifts a leap apart on one string"
        };
        let from = planned(
            w,
            fingering::PLANNER,
            fingering::VERSION,
            &rule,
            why.into(),
            BTreeMap::new(),
            None,
        );
        notes[i].fields.insert(
            "slide".into(),
            Resolved {
                value: json!("port"),
                from,
            },
        );
    }
}

/// The vibrato planner's style.
#[derive(Clone, Debug)]
pub struct VibratoChoice {
    pub style: vibrato::Style,
    /// the rules file's source
    pub source: String,
}

fn factors_text(f: &BTreeMap<String, f64>) -> String {
    let mut parts = vec![];
    if let Some(l) = f.get("level_c") {
        parts.push(format!("level {l:.2} c"));
    }
    for (k, v) in f.iter().filter(|(k, _)| *k != "level_c") {
        parts.push(format!("{k} x {v:.3}"));
    }
    parts.join(", ")
}

/// The vibrato planner on the part: each note's rate and half swing (`vib_hz`, `vib_cents`) by
/// the style's rules, the score's molto / non marks applied, and the open pitches a player stops
/// to vibrate (the string below) returned for the fingering (and written as `string` when no
/// fingering is planned). As `violin_meditation.py` runs them: the phrases' starts from the
/// marked phrases, the level at each onset (0.5 where none), the stops left off a note marked
/// non vibrato or with a string of its own.
#[allow(clippy::too_many_arguments)]
fn plan_vibrato(
    it: &Interpreted,
    prof: &PlayerProfile,
    v: &VibratoChoice,
    times: &[(f64, f64)],
    stroke: &[i64],
    write_strings: bool,
    notes: &mut [INote],
    w: &mut Writer,
) -> BTreeMap<usize, i32> {
    let st = &v.style;
    let vnotes: Vec<vibrato::Note> = it
        .notes
        .iter()
        .zip(times)
        .zip(stroke)
        .map(|((n, t), s)| vibrato::Note {
            t0: t.0,
            t1: t.1,
            midi: n.midi,
            velocity: n
                .fields
                .get("level")
                .and_then(|r| r.value.as_f64())
                .unwrap_or(0.5),
            stroke: Some(*s),
        })
        .collect();
    let mut gaps = vec![];
    for p in &it.phrases {
        if let Some(k) = it.notes.iter().position(|n| printed_bar(n) >= p.first)
            && k > 0
        {
            gaps.push(times[k].0);
        }
    }
    let plan = vibrato::plan_explained(&vnotes, (!gaps.is_empty()).then_some(&gaps[..]), st);
    let mut marks = vec![];
    let mut kind_at = vec![None; it.notes.len()];
    for (i, n) in it.notes.iter().enumerate() {
        if let Some(k) = pin(n, "vib").and_then(Value::as_str)
            && (k == "molto" || k == "non")
        {
            marks.push((times[i].0, times[i].1, k.to_string()));
            kind_at[i] = Some(k.to_string());
        }
    }
    let molto = vibrato::molto(&prof.instrument);
    if molto.is_none() && !marks.is_empty() {
        w.finding(
            "warning",
            &it.notes[0],
            format!(
                "no molto vibrato measured for the {}: its marks are not applied",
                prof.instrument
            ),
        );
    }
    let vib: Vec<vibrato::VNote> = plan.iter().map(|x| x.0).collect();
    let marked = match molto {
        Some(m) => vibrato::apply_marks(&vib, &marks, Some(st.level_c), m),
        None => vib,
    };
    let rule = st.name.clone();
    for (i, ((_, r), m)) in plan.iter().zip(&marked).enumerate() {
        let rule_why = if r.rule == "passagework" {
            format!(
                "passagework: none (shorter than {} s at {} notes a second or more)",
                st.fast_none_s, st.fast_none_hz
            )
        } else {
            format!("{}: {}", st.name, factors_text(&r.factors))
        };
        let why = match kind_at[i].as_deref() {
            Some("non") => format!("senza vibrato, as marked (unmarked, {rule_why})"),
            Some("molto") => {
                let (sx, rx) = molto.unwrap_or((1.0, 1.0));
                format!(
                    "molto vibrato, as marked: the swing x {sx} (from at least the style's level), the rate x {rx}; unmarked, {rule_why}"
                )
            }
            _ => rule_why,
        };
        let terms: BTreeMap<String, f64> = r
            .factors
            .iter()
            .map(|(k, v)| (k.clone(), round3(*v)))
            .collect();
        for (key, value) in [("vib_hz", m.1), ("vib_cents", m.2)] {
            if pin(&it.notes[i], key).is_some() {
                continue;
            }
            let from = planned(
                w,
                vibrato::PLANNER,
                vibrato::VERSION,
                &rule,
                why.clone(),
                terms.clone(),
                None,
            );
            notes[i].fields.insert(
                key.into(),
                Resolved {
                    value: json!(value),
                    from,
                },
            );
        }
    }
    // the open pitches stopped to vibrate
    let lower = vibrato::lower_of(prof);
    let marked_strings: Vec<(f64, f64, String)> = it
        .notes
        .iter()
        .enumerate()
        .filter(|(_, n)| pin(n, "string").is_some())
        .map(|(i, _)| (times[i].0, times[i].1, "sul_".to_string()))
        .collect();
    let stops = vibrato::stopped_open_notes(&vnotes, vibrato::OPEN_STOP_S, &marked_strings, &lower);
    let mut out = BTreeMap::new();
    for (a, b, sul) in stops {
        let Some(i) = vnotes
            .iter()
            .position(|n| n.t0 == a && n.t1 == b && lower.contains_key(&n.midi))
        else {
            continue;
        };
        if kind_at[i].as_deref() == Some("non") {
            continue; // nothing to vibrate for: it stays open
        }
        let name = sul.trim_start_matches("sul_");
        let Some(s) = string_index(prof, name) else {
            continue;
        };
        out.insert(i, s);
        if write_strings {
            let why = format!(
                "an open string's pitch held {:.2} s (or slurred from the string below): stopped on the {name} string to vibrate",
                b - a
            );
            let from = planned(
                w,
                vibrato::PLANNER,
                vibrato::VERSION,
                "open_stop",
                why,
                BTreeMap::new(),
                None,
            );
            notes[i].fields.insert(
                "string".into(),
                Resolved {
                    value: json!(name),
                    from,
                },
            );
        }
    }
    out
}
