//! `clarinet_player` (tutti/woodwind/clarinet_player.py): a line of notes with marks played on
//! the clarinet: the lengths, the keys, the tongue, the breath, the practised crossing, and
//! `controls`, the whole player.

use super::air::{self, Track};
use super::clarinet::{self, Releases};
use super::dynamics::{self, Shaped};
use super::{Controls, Event, PlayerSpec, lead, sorted_playable, without};
use crate::spec::WindSpec;
use serde::Deserialize;
use std::collections::HashMap;
use std::f64::consts::PI;
use tutti_numpy::np::{clip, interp, maximum, py_max, py_min, round_int};

/// The marks a note can carry (`clarinet_player.MARKS`); `tr` also as `trN`.
pub const MARKS: [&str; 12] = [
    "ten", "leg", "nonleg", "stacc", "stmo", "acc", "sfz", "fp", "flz", "tr", "breath", "taper",
];

/// A note of a line (`clarinet_player.Note`; concert MIDI).
#[derive(Deserialize, Clone, Debug, PartialEq)]
pub struct Note {
    pub midi: i64,
    pub onset_s: f64,
    pub dur_s: f64,
    #[serde(default)]
    pub slurred: bool,
    #[serde(default = "mf")]
    pub vel: f64,
    #[serde(default)]
    pub art: String,
    /// (share of its length, velocity) points
    #[serde(default)]
    pub shape: Vec<(f64, f64)>,
    /// this note's own value for one of the player's sizes
    #[serde(default)]
    pub own: Vec<(String, f64)>,
}

fn mf() -> f64 {
    0.25
}

impl Note {
    pub fn new(midi: i64, onset_s: f64, dur_s: f64, slurred: bool, vel: f64) -> Note {
        Note {
            midi,
            onset_s,
            dur_s,
            slurred,
            vel,
            art: String::new(),
            shape: vec![],
            own: vec![],
        }
    }

    pub fn marks(&self) -> Vec<&str> {
        self.art.split_whitespace().collect()
    }

    pub fn has(&self, mark: &str) -> bool {
        self.marks().contains(&mark)
    }

    fn own_value(&self, name: &str) -> Option<f64> {
        self.own.iter().find(|(k, _)| k == name).map(|(_, v)| *v)
    }
}

/// The player's sizes (`clarinet_player.Habits`; each one's source there).
#[derive(Deserialize, Clone, Debug, PartialEq)]
pub struct Habits {
    pub detached: f64,
    pub slur_last: f64,
    pub nonleg: f64,
    pub nonleg_at_s: f64,
    pub nonleg_min: f64,
    pub stacc: f64,
    pub stmo_s: f64,
    pub stmo_max: f64,
    pub ten_contact_s: f64,
    pub attack_over: Option<f64>,
    pub clarion_attack_over: Option<f64>,
    pub attack_hold_s: Option<f64>,
    pub attack_fall_s: Option<f64>,
    pub leg_depth: f64,
    pub leg_contact_s: f64,
    pub acc_vel: f64,
    pub sfz_vel: f64,
    pub fp_piano: f64,
    pub flz_hz: f64,
    pub flz_depth: f64,
    pub trill_hz: f64,
    pub trill_start_s: f64,
    pub trill_upper_share: f64,
    pub breath_rise_s: f64,
    pub breath_lead_s: Option<f64>,
    pub break_tight: bool,
    pub break_rule_s: f64,
    pub vent_hand_s: f64,
    pub break_push: f64,
    pub break_push_s: f64,
    pub leap_dab: f64,
    pub leap_dab_s: f64,
    pub leap_dab_after_s: f64,
    pub leap_dab_semitones: i64,
    /// evening: the share of each note's measured difference from its neighbours taken out
    #[serde(default)]
    pub even: f64,
    /// a tongued note sounding shorter than this keeps its written velocity
    #[serde(default)]
    pub even_min_s: f64,
    /// the soft end: how far under the breath law's pp a written pp is played (dB; 0 off)
    #[serde(default)]
    pub soft_db: f64,
    /// a note under pp holds pp's breath this long after its beat, then eases over `settle_s`
    #[serde(default)]
    pub settle_hold_s: f64,
    #[serde(default)]
    pub settle_s: f64,
    /// a tongued note whose key is down for less than this keeps the law's pp
    #[serde(default)]
    pub settle_min_s: f64,
    /// the lip: the share of the practised lip played (0: the embouchure alone)
    #[serde(default)]
    pub lip: f64,
    /// a note started from the tongue or the breath holds the embouchure this long after its
    /// beat, then eases to its lip over `lip_ease_s`
    #[serde(default)]
    pub lip_hold_s: f64,
    #[serde(default)]
    pub lip_ease_s: f64,
    /// a tongued note whose key is down for less than this stays at the embouchure
    #[serde(default)]
    pub lip_min_s: f64,
}

impl Habits {
    /// A size by its name (None: an optional size unset).
    fn field(&self, name: &str) -> Option<f64> {
        let v = match name {
            "detached" => self.detached,
            "slur_last" => self.slur_last,
            "nonleg" => self.nonleg,
            "nonleg_at_s" => self.nonleg_at_s,
            "nonleg_min" => self.nonleg_min,
            "stacc" => self.stacc,
            "stmo_s" => self.stmo_s,
            "stmo_max" => self.stmo_max,
            "ten_contact_s" => self.ten_contact_s,
            "attack_over" => return self.attack_over,
            "clarion_attack_over" => return self.clarion_attack_over,
            "attack_hold_s" => return self.attack_hold_s,
            "attack_fall_s" => return self.attack_fall_s,
            "leg_depth" => self.leg_depth,
            "leg_contact_s" => self.leg_contact_s,
            "acc_vel" => self.acc_vel,
            "sfz_vel" => self.sfz_vel,
            "fp_piano" => self.fp_piano,
            "flz_hz" => self.flz_hz,
            "flz_depth" => self.flz_depth,
            "trill_hz" => self.trill_hz,
            "trill_start_s" => self.trill_start_s,
            "trill_upper_share" => self.trill_upper_share,
            "breath_rise_s" => self.breath_rise_s,
            "breath_lead_s" => return self.breath_lead_s,
            "even" => self.even,
            "even_min_s" => self.even_min_s,
            "soft_db" => self.soft_db,
            "settle_hold_s" => self.settle_hold_s,
            "settle_s" => self.settle_s,
            "settle_min_s" => self.settle_min_s,
            "lip" => self.lip,
            "lip_hold_s" => self.lip_hold_s,
            "lip_ease_s" => self.lip_ease_s,
            "lip_min_s" => self.lip_min_s,
            _ => panic!("no habit {name:?}"),
        };
        Some(v)
    }

    /// `Habits.of(note, name)` for an optional size: the note's own value where it has one.
    pub fn of_opt(&self, note: &Note, name: &str) -> Option<f64> {
        note.own_value(name).or_else(|| self.field(name))
    }

    /// `Habits.of(note, name)`.
    pub fn of(&self, note: &Note, name: &str) -> f64 {
        self.of_opt(note, name)
            .unwrap_or_else(|| panic!("the habit {name:?} is unset"))
    }
}

/// `controls`' result (`clarinet_player.Performance`).
#[derive(Clone, Debug)]
pub struct Performance {
    pub ctl: Controls,
    pub seconds: f64,
    /// the played line (trills written out)
    pub line: Vec<Note>,
    /// per note of the played line, its key's press and release
    pub keys: Vec<(f64, f64)>,
}

/// What the player needs beside its spec: the frozen instrument for a lead played on demand.
pub struct Ctx<'a> {
    pub p: &'a PlayerSpec,
    pub inst: Option<&'a WindSpec>,
}

// --- the line ---------------------------------------------------------------------------------

pub fn trill_interval(note: &Note) -> Option<i64> {
    for m in note.marks() {
        if m == "tr" {
            return Some(2);
        }
        if let Some(rest) = m.strip_prefix("tr")
            && !rest.is_empty()
            && rest.chars().all(|c| c.is_ascii_digit())
        {
            return rest.parse().ok();
        }
    }
    None
}

fn with_art(n: &Note, art: String) -> Note {
    Note { art, ..n.clone() }
}

/// `trilled`: the note written out as its trill.
pub fn trilled(p: &PlayerSpec, note: &Note, h: &Habits) -> Vec<Note> {
    let interval = trill_interval(note);
    let art: Vec<&str> = note
        .marks()
        .into_iter()
        .filter(|m| !m.starts_with("tr"))
        .collect();
    let plain = with_art(note, art.join(" "));
    let Some(interval) = interval else {
        return vec![note.clone()];
    };
    let period = 1.0 / h.of(note, "trill_hz");
    let start = h.of(note, "trill_start_s");
    let cycles = ((note.dur_s - start) / period) as i64;
    if cycles < 1 {
        return vec![plain];
    }
    let share = h.of(note, "trill_upper_share");
    let up = share * period;
    let mut v = if crossing(p, note.midi, note.midi + interval) == Crossing::Vents {
        h.vent_hand_s
    } else {
        0.0
    };
    v = if up - 2.0 * v > 0.02 { v } else { 0.0 };
    let mut out = vec![Note {
        dur_s: start + v,
        shape: vec![],
        ..plain.clone()
    }];
    let mut t = note.onset_s + start;
    for _ in 0..cycles {
        out.push(Note::new(
            note.midi + interval,
            t + v,
            up - 2.0 * v,
            true,
            note.vel,
        ));
        out.push(Note::new(
            note.midi,
            t + up - v,
            period - up + 2.0 * v,
            true,
            note.vel,
        ));
        t += period;
    }
    let keep: Vec<&str> = plain
        .marks()
        .into_iter()
        .filter(|m| *m == "taper")
        .collect();
    let last = out.last_mut().expect("a trill's notes");
    last.dur_s = note.onset_s + note.dur_s - last.onset_s;
    last.art = keep.join(" ");
    out
}

/// `written_out`: the line in time order, its trills written out.
/// `clarinet_player.evened_vel`: `vel` evened `even` of the way (the frozen table's velocity
/// added at `vel`, linear between its velocities, its ends held), within [0, 1].
pub fn evened_vel(p: &PlayerSpec, midi: i64, vel: f64, even: f64, lip: bool) -> f64 {
    if even == 0.0 {
        return vel;
    }
    // the lipped player's evening where it is measured (`clarinet_player.lip_evening`)
    let ev = if lip && !p.player.lip.evening.vels.is_empty() {
        &p.player.lip.evening
    } else {
        &p.player.evening
    };
    match ev.add.get(&midi.to_string()) {
        None => vel,
        Some(row) => py_min(py_max(vel + even * interp(vel, &ev.vels, row), 0.0), 1.0),
    }
}

/// `clarinet_player.evened`: each note's velocities evened (`Habits.even`): its own, its
/// shape's and a forte-piano's piano (as its own `fp_piano`); a note not joined to the one
/// before whose key is down for less than `even_min_s` after its beat is left as written.
pub fn evened(p: &PlayerSpec, line: &[Note], keys: &[(f64, f64)], h: &Habits) -> Vec<Note> {
    line.iter()
        .zip(keys)
        .map(|(n, &(_on, off))| {
            let even = h.of(n, "even");
            if even == 0.0 || (!joined(n) && off - n.onset_s < h.of(n, "even_min_s")) {
                return n.clone();
            }
            let mut own = n.own.clone();
            let lip = h.of(n, "lip") > 0.0;
            if n.has("fp") {
                let piano = evened_vel(p, n.midi, h.of(n, "fp_piano"), even, lip);
                own.retain(|(k, _)| k != "fp_piano");
                own.push(("fp_piano".to_string(), piano));
            }
            Note {
                vel: evened_vel(p, n.midi, n.vel, even, lip),
                shape: n
                    .shape
                    .iter()
                    .map(|&(s, v)| (s, evened_vel(p, n.midi, v, even, lip)))
                    .collect(),
                own,
                ..n.clone()
            }
        })
        .collect()
}

/// `clarinet_player.softened_vel`: `played` (the written `written` evened) with the soft end
/// stretched `soft_db` under the breath law's pp, linear in the written velocity to nothing at
/// mf; under 0 is under the law's pp.
pub fn softened_vel(p: &PlayerSpec, written: f64, played: f64, soft_db: f64) -> f64 {
    if soft_db == 0.0 {
        return played;
    }
    let mf = p.clarinet.mf_vel;
    let k = soft_db * mf / -p.clarinet.pp_db;
    played - k * py_max(1.0 - written / mf, 0.0)
}

/// `clarinet_player.settle_share`: the share of pp's breath at which `midi` settles at `vel`
/// (under 0: under pp; capped at the note's floor); 1 at pp and over, or for a note the frozen
/// table lacks.
pub fn settle_share(p: &PlayerSpec, midi: i64, vel: f64, lip: bool) -> f64 {
    if vel >= 0.0 {
        return 1.0;
    }
    let key = midi.to_string();
    let target = -p.clarinet.pp_db / p.clarinet.mf_vel * vel;
    if lip && let Some(row) = p.player.lip.settle.get(&key) {
        return interp(target, &row.level_db, &row.share);
    }
    match p.player.settle.get(&key) {
        None => 1.0,
        Some(row) => interp(target, &row.level_db, &row.share),
    }
}

/// `clarinet_player.softened`: the evened line (`played`; `written` before the evening) with
/// the soft end stretched `soft_db`: each velocity, its shape's and a forte-piano's piano; a
/// note not joined to the one before whose key is down for less than `settle_min_s` after its
/// beat stays at the law's pp or over.
pub fn softened(
    p: &PlayerSpec,
    written: &[Note],
    played: &[Note],
    keys: &[(f64, f64)],
    h: &Habits,
) -> Vec<Note> {
    written
        .iter()
        .zip(played)
        .zip(keys)
        .map(|((w, n), &(_on, off))| {
            let soft = h.of(n, "soft_db");
            if soft == 0.0 {
                return n.clone();
            }
            let short = !joined(n) && off - n.onset_s < h.of(n, "settle_min_s");
            let sv = |wv: f64, pv: f64| {
                let v = softened_vel(p, wv, pv, soft);
                if short { py_max(v, 0.0) } else { v }
            };
            let mut own = n.own.clone();
            if n.has("fp") {
                let piano = sv(h.of(w, "fp_piano"), h.of(n, "fp_piano"));
                own.retain(|(k, _)| k != "fp_piano");
                own.push(("fp_piano".to_string(), piano));
            }
            Note {
                vel: sv(w.vel, n.vel),
                shape: w
                    .shape
                    .iter()
                    .zip(&n.shape)
                    .map(|(&(_, wv), &(s, pv))| (s, sv(wv, pv)))
                    .collect(),
                own,
                ..n.clone()
            }
        })
        .collect()
}

fn rc(x: f64) -> f64 {
    0.5 - 0.5 * (PI * clip(x, 0.0, 1.0)).cos()
}

/// `clarinet_player.settled`: the breath of each note played under the law's pp settled to its
/// share of pp's: a note started from silence holds pp's breath `settle_hold_s` after its beat,
/// then eases there over `settle_s`; a joined note arrives there over the legato breath's time
/// from the note before's (a slur into the other register at pp's breath, back to it over
/// `settle_s` before the join, settled after); back
/// to pp's breath over the tongue's delay from a later note's key.
fn settled(p: &PlayerSpec, mouth: &mut [f64], line: &[Note], keys: &[(f64, f64)], h: &Habits) {
    let depth_under = |n: &Note| {
        n.vel < 0.0
            || n.shape.iter().any(|&(_, v)| v < 0.0)
            || (n.has("fp") && h.of(n, "fp_piano") < 0.0)
    };
    if !line.iter().any(depth_under) {
        return;
    }
    let fs = p.fs;
    let size = mouth.len();
    let mut gain = vec![1.0; size];
    let mut g_end = 1.0;
    for (k, (n, &(on, off))) in line.iter().zip(keys).enumerate() {
        let a = if joined(n) { n.onset_s } else { on };
        let b = match line.get(k + 1) {
            Some(nxt) if joined(nxt) => nxt.onset_s,
            Some(_) => keys[k + 1].0,
            None => size as f64 / fs,
        };
        // a slur out into the other register: back to pp's breath before it
        let rise = line
            .get(k + 1)
            .is_some_and(|nxt| joined(nxt) && crossing(p, n.midi, nxt.midi) == Crossing::Break);
        let i0 = round_int(a * fs).clamp(0, size as i64) as usize;
        let i1 = (round_int(b * fs).max(i0 as i64)).min(size as i64) as usize;
        if i1 <= i0 {
            continue;
        }
        let (kt, kv): (Vec<f64>, Vec<f64>) = if n.shape.is_empty() {
            (vec![], vec![])
        } else {
            let t1 = py_max(off, n.onset_s + 0.02);
            n.shape
                .iter()
                .map(|&(s, v)| (n.onset_s + s * (t1 - n.onset_s), v))
                .unzip()
        };
        let flat = if n.has("fp") {
            h.of(n, "fp_piano")
        } else {
            n.vel
        };
        let t0 = n.onset_s + h.of(n, "settle_hold_s");
        let settle_s = h.of(n, "settle_s");
        let lipped = h.of(n, "lip") > 0.0;
        // a slur into the other register: through the break at pp's breath, settled after
        let across = joined(n) && k > 0 && crossing(p, line[k - 1].midi, n.midi) == Crossing::Break;
        for (i, gi) in gain.iter_mut().enumerate().take(i1).skip(i0) {
            let t = i as f64 / fs;
            let v = if kt.is_empty() {
                flat
            } else {
                interp(t, &kt, &kv)
            };
            let g = settle_share(p, n.midi, v, lipped);
            *gi = if joined(n) && !across {
                g_end + (g - g_end) * rc((t - n.onset_s) / p.air.legato_breath_s)
            } else {
                let base = if across {
                    g_end + (1.0 - g_end) * rc((t - a) / p.air.legato_breath_s)
                } else {
                    g_end + (1.0 - g_end) * rc((t - a) / p.air.tongue_delay_s)
                };
                base + (g - 1.0) * rc((t - t0) / settle_s)
            };
            if rise {
                *gi = *gi + (1.0 - *gi) * rc((t - (b - settle_s)) / settle_s);
            }
        }
        g_end = gain[i1 - 1];
    }
    for (m, g) in mouth.iter_mut().zip(&gain) {
        *m *= g;
    }
}

/// `clarinet_player.lip_of`: the practised lip (Pa) of `midi` at the played velocity `vel`
/// (linear between the table's velocities, its ends held; 0 for a note the table lacks).
pub fn lip_of(p: &PlayerSpec, midi: i64, vel: f64) -> f64 {
    let key = midi.to_string();
    let Some(row) = p.player.lip.lip_pa.get(&key) else {
        return 0.0;
    };
    let lip = interp(vel, &p.player.lip.vels, row);
    match p.player.lip.settle.get(&key) {
        Some(s) if vel < 0.0 => {
            let target = -p.clarinet.pp_db / p.clarinet.mf_vel * vel;
            interp(target, &s.level_db, &s.lip_pa)
        }
        _ => lip,
    }
}

/// `clarinet_player.lipped`: the lip on the reed, each note's practised lip along its played
/// velocity, reached as the settle reaches its breath (a note started by the tongue or the
/// breath from the embouchure, `lip_hold_s` after its beat over `lip_ease_s`, back to the
/// embouchure from the note before's over the tongue's delay from its key; a joined note over
/// the legato breath's time from the note before's; a slur into the other register through the
/// embouchure); a tongued note whose key is down for less than `lip_min_s` at the embouchure.
/// None with no lip.
fn lipped(
    p: &PlayerSpec,
    size: usize,
    line: &[Note],
    keys: &[(f64, f64)],
    h: &Habits,
) -> Option<Vec<f64>> {
    if line.iter().all(|n| h.of(n, "lip") == 0.0) {
        return None;
    }
    let fs = p.fs;
    let mut lip = vec![0.0; size];
    let mut l_end = 0.0;
    for (k, (n, &(on, off))) in line.iter().zip(keys).enumerate() {
        let a = if joined(n) { n.onset_s } else { on };
        let b = match line.get(k + 1) {
            Some(nxt) if joined(nxt) => nxt.onset_s,
            Some(_) => keys[k + 1].0,
            None => size as f64 / fs,
        };
        // a slur out into the other register: back to the embouchure before it
        let rise = line
            .get(k + 1)
            .is_some_and(|nxt| joined(nxt) && crossing(p, n.midi, nxt.midi) == Crossing::Break);
        let i0 = round_int(a * fs).clamp(0, size as i64) as usize;
        let i1 = (round_int(b * fs).max(i0 as i64)).min(size as i64) as usize;
        if i1 <= i0 {
            continue;
        }
        let (kt, kv): (Vec<f64>, Vec<f64>) = if n.shape.is_empty() {
            (vec![], vec![])
        } else {
            let t1 = py_max(off, n.onset_s + 0.02);
            n.shape
                .iter()
                .map(|&(s, v)| (n.onset_s + s * (t1 - n.onset_s), v))
                .unzip()
        };
        let flat = if n.has("fp") {
            h.of(n, "fp_piano")
        } else {
            n.vel
        };
        let share = h.of(n, "lip");
        let short = !joined(n) && off - n.onset_s < h.of(n, "lip_min_s");
        let across = joined(n) && k > 0 && crossing(p, line[k - 1].midi, n.midi) == Crossing::Break;
        let t0 = n.onset_s + h.of(n, "lip_hold_s");
        let ease = h.of(n, "lip_ease_s");
        let t_back = if across {
            p.air.legato_breath_s
        } else {
            p.air.tongue_delay_s
        };
        for (i, li) in lip.iter_mut().enumerate().take(i1).skip(i0) {
            let t = i as f64 / fs;
            let target = if short {
                0.0
            } else {
                let v = if kt.is_empty() {
                    flat
                } else {
                    interp(t, &kt, &kv)
                };
                share * lip_of(p, n.midi, v)
            };
            *li = if joined(n) && !across {
                l_end + (target - l_end) * rc((t - n.onset_s) / p.air.legato_breath_s)
            } else {
                let base = l_end * (1.0 - rc((t - a) / t_back));
                base + target * rc((t - t0) / ease)
            };
            if rise {
                *li *= 1.0 - rc((t - (b - ease)) / ease);
            }
        }
        l_end = lip[i1 - 1];
    }
    Some(lip)
}

pub fn written_out(p: &PlayerSpec, line: &[Note], h: &Habits) -> Vec<Note> {
    let mut sorted = line.to_vec();
    sorted.sort_by(|a, b| {
        a.onset_s
            .partial_cmp(&b.onset_s)
            .expect("onsets are numbers")
    });
    sorted.iter().flat_map(|n| trilled(p, n, h)).collect()
}

fn joined(n: &Note) -> bool {
    n.slurred || n.has("leg")
}

fn breathed(n: &Note) -> bool {
    n.has("breath") && !joined(n)
}

/// How long before its beat a `breath` note's breath starts.
fn lead_of(cx: &Ctx, n: &Note, h: &Habits) -> Result<f64, String> {
    match h.of_opt(n, "breath_lead_s") {
        Some(v) => Ok(v),
        None => lead::breath_lead(cx, n.midi, n.vel, h.of(n, "breath_rise_s")),
    }
}

/// `nonleg_share`: the fitted gap held in time, at least `nonleg_min` of the note.
pub fn nonleg_share(dur_s: f64, nonleg: f64, h: &Habits) -> f64 {
    py_max(1.0 - (1.0 - nonleg) * h.nonleg_at_s / dur_s, h.nonleg_min)
}

/// `key_times`: per note of a written-out line, its key's press and release.
pub fn key_times(cx: &Ctx, line: &[Note], h: &Habits) -> Result<Vec<(f64, f64)>, String> {
    let td = cx.p.air.tongue_delay_s;
    let mut out = Vec::with_capacity(line.len());
    let mut last_off = 0.0;
    for (k, n) in line.iter().enumerate() {
        let nxt = line.get(k + 1);
        let off = if let Some(x) = nxt.filter(|x| joined(x)) {
            x.onset_s + cx.p.player.slur_overlap_s
        } else {
            let length = n.own.iter().rev().find(|(k, _)| k == "length");
            let share = if let Some((_, v)) = length {
                *v
            } else if n.has("stmo") {
                py_min(h.of(n, "stmo_s") / n.dur_s, h.of(n, "stmo_max"))
            } else if n.has("stacc") {
                h.of(n, "stacc")
            } else if n.has("nonleg") {
                nonleg_share(n.dur_s, h.of(n, "nonleg"), h)
            } else if n.has("ten") {
                let gap = h.of(n, "ten_contact_s") - td;
                py_max(1.0 - gap / n.dur_s, 0.5)
            } else if joined(n) && nxt.is_some() {
                h.of(n, "slur_last")
            } else {
                h.of(n, "detached")
            };
            n.onset_s + share * n.dur_s
        };
        let on = if joined(n) {
            n.onset_s
        } else if breathed(n) {
            py_max(
                n.onset_s - lead_of(cx, n, h)? - cx.p.player.breath_fingers_ahead_s,
                last_off + 1e-3,
            )
        } else {
            py_max(n.onset_s - td, last_off + 1e-3)
        };
        out.push((on, off));
        last_off = off;
    }
    Ok(out)
}

/// `events`: the keys of a written-out line (a note joined to one of the same pitch keeps its
/// key down).
pub fn events(line: &[Note], keys: &[(f64, f64)]) -> Vec<Event> {
    let mut ev = vec![];
    for (k, (n, &(on, off))) in line.iter().zip(keys).enumerate() {
        ev.push(Event {
            t_s: on,
            midi: n.midi,
            on: true,
            vel: n.vel,
        });
        let keep = line
            .get(k + 1)
            .is_some_and(|x| joined(x) && x.midi == n.midi);
        if !keep {
            ev.push(Event {
                t_s: off,
                midi: n.midi,
                on: false,
                vel: 0.7,
            });
        }
    }
    ev
}

pub fn seconds_of(line: &[Note], tail_s: f64) -> f64 {
    let mut m = f64::NEG_INFINITY;
    for n in line {
        m = py_max(m, n.onset_s + n.dur_s);
    }
    m + tail_s
}

// --- the gestures -----------------------------------------------------------------------------

/// `_window`: 0 outside [t0, t1], 1 inside, raised-cosine edges `edge_s` long inside the span.
fn window(fs: f64, i: usize, t0: f64, t1: f64, edge_s: f64) -> f64 {
    let t = i as f64 / fs;
    let e = py_max(edge_s, 1e-9);
    let up = clip((t - t0) / e, 0.0, 1.0);
    let down = clip((t1 - t) / e, 0.0, 1.0);
    (0.5 - 0.5 * (PI * up).cos()) * (0.5 - 0.5 * (PI * down).cos())
}

/// `shapes`: each note's dynamic inside it: its `shape`, or its accent.
pub fn shapes(p: &PlayerSpec, line: &[Note], keys: &[(f64, f64)], h: &Habits) -> Vec<Shaped> {
    let mut out = vec![];
    for (n, &(_on, off)) in line.iter().zip(keys) {
        let (t0, t1) = (n.onset_s, py_max(off, n.onset_s + 0.02));
        if !n.shape.is_empty() {
            out.push(Shaped {
                t0_s: t0,
                t1_s: t1,
                midi: n.midi,
                vel: n.vel,
                knots_t: n.shape.iter().map(|(s, _)| t0 + s * (t1 - t0)).collect(),
                knots_v: n.shape.iter().map(|(_, v)| clip(*v, 0.0, 1.0)).collect(),
            });
        } else if n.has("fp") {
            out.push(dynamics::curve_fp(
                p,
                t0,
                t1,
                n.midi,
                n.vel,
                h.of(n, "fp_piano"),
            ));
        } else if n.has("sfz") || n.has("acc") {
            let over = h.of(n, if n.has("sfz") { "sfz_vel" } else { "acc_vel" });
            let top = py_min(n.vel + over, 1.0);
            let c = dynamics::curve_fp(p, t0, t1, n.midi, top, n.vel);
            out.push(Shaped { vel: n.vel, ..c });
        }
    }
    out
}

fn clarion(p: &PlayerSpec, midi: i64) -> bool {
    midi >= p.player.clarion_midi
}

/// `attacks`: the tongued attacks' overshoot with the player's sizes, per note.
fn attacks(p: &PlayerSpec, mouth: &mut [f64], line: &[Note], keys: &[(f64, f64)], h: &Habits) {
    let c = &p.clarinet;
    let mut gain = vec![1.0; mouth.len()];
    for (n, &(on, _off)) in line.iter().zip(keys) {
        if joined(n) || breathed(n) {
            continue;
        }
        let over = if clarion(p, n.midi) {
            h.of_opt(n, "clarion_attack_over")
        } else {
            None
        };
        let over = over
            .or_else(|| h.of_opt(n, "attack_over"))
            .unwrap_or(c.attack_over);
        let hold = h.of_opt(n, "attack_hold_s").unwrap_or(c.attack_hold_s);
        let fall = h.of_opt(n, "attack_fall_s").unwrap_or(c.attack_fall_s);
        clarinet::overshoot(&mut gain, p.fs, on, p.air.tongue_delay_s, over, hold, fall);
    }
    for (m, g) in mouth.iter_mut().zip(&gain) {
        *m *= g;
    }
}

fn own_attacks(line: &[Note], h: &Habits) -> bool {
    let names = [
        "attack_over",
        "clarion_attack_over",
        "attack_hold_s",
        "attack_fall_s",
    ];
    names.iter().any(|k| h.field(k).is_some())
        || line
            .iter()
            .any(|n| n.own.iter().any(|(k, _)| names.contains(&k.as_str())))
}

/// `tongue_dabs`: on each `leg` note the tongue leans on the reed.
fn tongue_dabs(p: &PlayerSpec, tongue: &mut [f64], line: &[Note], h: &Habits) {
    for n in line.iter().filter(|n| n.has("leg")) {
        let t1 = n.onset_s;
        let t0 = t1 - h.of(n, "leg_contact_s");
        let depth = h.of(n, "leg_depth");
        for (i, v) in tongue.iter_mut().enumerate() {
            *v = maximum(*v, depth * window(p.fs, i, t0, t1, p.air.tongue_move_s));
        }
    }
}

/// `flutter`: the mouth's pressure swung by the tongue's roll.
fn flutter(p: &PlayerSpec, mouth: &mut [f64], line: &[Note], keys: &[(f64, f64)], h: &Habits) {
    for (n, &(_on, off)) in line.iter().zip(keys) {
        if !n.has("flz") {
            continue;
        }
        let w2 = 2.0 * PI * h.of(n, "flz_hz");
        let depth = h.of(n, "flz_depth");
        for (i, m) in mouth.iter_mut().enumerate() {
            let t = i as f64 / p.fs;
            let w = window(p.fs, i, n.onset_s, off + 0.1, 0.03);
            let swing = (w2 * (t - n.onset_s)).sin();
            *m *= 1.0 - depth * w * swing;
        }
    }
}

/// `breath_starts`: a `breath` note starts without the tongue, the breath rising from nothing.
fn breath_starts(
    cx: &Ctx,
    ctl: &mut Controls,
    line: &[Note],
    keys: &[(f64, f64)],
    h: &Habits,
) -> Result<(), String> {
    let fs = cx.p.fs;
    let n_s = ctl.mouth.len() as i64;
    for (k, n) in line.iter().enumerate() {
        if !breathed(n) {
            continue;
        }
        let rise = h.of(n, "breath_rise_s");
        let prev_off = if k > 0 { keys[k - 1].1 } else { 0.0 };
        let a = py_max(n.onset_s - lead_of(cx, n, h)?, keys[k].0 + 0.005);
        let ia = round_int(a * fs);
        let ib = round_int((a + rise) * fs).min(n_s);
        let i_prev = if k > 0 {
            round_int((prev_off + 0.06) * fs).min(ia)
        } else {
            0
        };
        let i_end = round_int(keys[k].1 * fs);
        for i in i_prev.max(0)..n_s {
            if i < i_end {
                ctl.tongue[i as usize] = 0.0;
            }
        }
        for i in i_prev.max(0)..ia.min(n_s) {
            ctl.mouth[i as usize] = 0.0;
        }
        let d = (ib - ia).max(1) as f64;
        for i in ia.max(0)..ib {
            let s = (i - ia + 1) as f64 / d;
            ctl.mouth[i as usize] *= 0.5 - 0.5 * (PI * s).cos();
        }
    }
    Ok(())
}

/// What a move of the fingers crosses (`crossing`).
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Crossing {
    None,
    Break,
    Vents,
}

pub fn crossing(p: &PlayerSpec, a: i64, b: i64) -> Crossing {
    let (Some(fa), Some(fb)) = (p.fingering(a), p.fingering(b)) else {
        return Crossing::None;
    };
    let reg = p.player.register;
    if fa[reg] != fb[reg] {
        return Crossing::Break;
    }
    let upper = p.player.upper_vent_midi;
    if fa[reg] != 0.0 && (a < upper) != (b < upper) {
        return Crossing::Vents;
    }
    Crossing::None
}

fn leap_down(p: &PlayerSpec, a: i64, b: i64, semitones: i64) -> bool {
    crossing(p, a, b) == Crossing::Break && a - b >= semitones.max(1)
}

/// `_order`: whether the fingers start together, and each control's lead.
fn order(p: &PlayerSpec, a: i64, b: i64, h: &Habits) -> (bool, HashMap<usize, f64>) {
    let kind = crossing(p, a, b);
    if kind == Crossing::None {
        return (false, HashMap::new());
    }
    let mut leads = HashMap::new();
    let up = b > a;
    if kind == Crossing::Break && h.break_rule_s != 0.0 {
        let r = if up { -h.break_rule_s } else { h.break_rule_s };
        leads.insert(p.player.register, r);
    }
    if kind == Crossing::Vents && h.vent_hand_s != 0.0 {
        let lead = if up { h.vent_hand_s } else { -h.vent_hand_s };
        for &c in &p.player.right_hand {
            leads.insert(c, lead);
        }
    }
    (h.break_tight, leads)
}

/// `slurs`: (time, from, to) of every move of the fingers while a note sounds.
fn slurs(p: &PlayerSpec, ev: &[Event]) -> Vec<(f64, i64, i64)> {
    let mut out = vec![];
    let mut held: Vec<i64> = vec![];
    for e in sorted_playable(p, ev) {
        if e.on {
            if let Some(&h) = held.last()
                && h != e.midi
            {
                out.push((e.t_s, h, e.midi));
            }
            held = without(&held, e.midi);
            held.push(e.midi);
        } else {
            let was = held.last().copied();
            held = without(&held, e.midi);
            if Some(e.midi) == was
                && let Some(&h) = held.last()
            {
                out.push((e.t_s, e.midi, h));
            }
        }
    }
    out
}

/// `pressed_tracks`: `air.perform`'s controls draw for draw, the fingers ordered at each
/// crossing slur.
pub fn pressed_tracks(
    p: &PlayerSpec,
    ev: &[Event],
    seconds: f64,
    seed: u64,
    h: &Habits,
) -> Vec<Track> {
    let n = round_int(seconds * p.fs) as usize;
    let f = |a: i64, b: i64| order(p, a, b, h);
    air::finger_tracks(p, ev, n, seed, Some(&f))
}

/// `crossings`: every slur into another register played as `h` says.
fn crossings(
    p: &PlayerSpec,
    ctl: &mut Controls,
    ev: &[Event],
    seconds: f64,
    seed: u64,
    h: &Habits,
) {
    let joins: Vec<(f64, i64, i64)> = slurs(p, ev)
        .into_iter()
        .filter(|&(_, a, b)| crossing(p, a, b) != Crossing::None)
        .collect();
    if joins.is_empty() {
        return;
    }
    if h.break_tight || h.break_rule_s != 0.0 || h.vent_hand_s != 0.0 {
        let hts = air::hole_heights(p, &pressed_tracks(p, ev, seconds, seed, h));
        let mut area = air::hole_area(p, &hts);
        clarinet::soft_landing(p, &mut area);
        ctl.area = area;
    }
    let fs = p.fs;
    if h.leap_dab != 0.0 {
        for &(t_join, a, b) in &joins {
            if !leap_down(p, a, b, h.leap_dab_semitones) {
                continue;
            }
            let t1 = t_join + h.leap_dab_after_s;
            for (i, v) in ctl.tongue.iter_mut().enumerate() {
                let w = window(fs, i, t1 - h.leap_dab_s, t1, p.air.tongue_move_s);
                *v = maximum(*v, h.leap_dab * w);
            }
        }
    }
    if h.break_push != 0.0 {
        for &(t_join, _a, _b) in &joins {
            let t0 = t_join - 0.02;
            for (i, m) in ctl.mouth.iter_mut().enumerate() {
                let t = i as f64 / fs;
                let x = clip((t - t0) / h.break_push_s, 0.0, 1.0);
                let s = if t >= t0 && x < 1.0 {
                    let v = (PI * x).sin();
                    v * v
                } else {
                    0.0
                };
                *m *= 1.0 + h.break_push * s;
            }
        }
    }
}

// --- the player -------------------------------------------------------------------------------

/// `clarinet_player.controls(line, habits, seed, tail_s)`: the engine's inputs for the line
/// (concert MIDI), played with `h`. `inst`: the frozen instrument, for a breath start's lead
/// the frozen table lacks (None: such a lead is an error).
pub fn controls(
    p: &PlayerSpec,
    inst: Option<&WindSpec>,
    line: &[Note],
    h: &Habits,
    seed: u64,
    tail_s: f64,
) -> Result<Performance, String> {
    let cx = Ctx { p, inst };
    for n in line {
        for m in n.marks() {
            if !MARKS.contains(&m) && trill_interval(&with_art(n, m.to_string())).is_none() {
                return Err(format!("unknown mark {m:?}"));
            }
        }
    }
    let written = written_out(p, line, h);
    // a breath start's lead: the written dynamic's
    let keys = key_times(&cx, &written, h)?;
    let played = softened(p, &written, &evened(p, &written, &keys, h), &keys, h);
    let ev = events(&played, &keys);
    let seconds = seconds_of(&played, tail_s);
    let tapers: Vec<f64> = played
        .iter()
        .zip(&keys)
        .filter(|(n, _)| n.has("taper"))
        .map(|(_, k)| k.1)
        .collect();
    let soft: Vec<f64> = played
        .iter()
        .zip(&keys)
        .filter(|(n, _)| breathed(n))
        .map(|(_, k)| k.0)
        .collect();
    let rel = || {
        if tapers.is_empty() {
            Releases::Tongue
        } else {
            Releases::Breath(&tapers)
        }
    };
    let mut ctl = if own_attacks(&played, h) {
        let mut c = clarinet::perform(p, &ev, seconds, seed, false, rel());
        attacks(p, &mut c.mouth, &played, &keys, h);
        c
    } else if !soft.is_empty() {
        let mut c = clarinet::perform(p, &ev, seconds, seed, false, rel());
        let hard: Vec<f64> = clarinet::tongued_onsets(p, &ev)
            .into_iter()
            .filter(|t| soft.iter().all(|s| (t - s).abs() > 1e-9))
            .collect();
        clarinet::attack_overshoot(p, &mut c.mouth, &hard);
        c
    } else {
        clarinet::perform(p, &ev, seconds, seed, true, rel())
    };
    let sh = shapes(p, &played, &keys, h);
    if !sh.is_empty() {
        let law = |m: i64, v: f64| clarinet::clarinet_players_gamma(p, m, v);
        dynamics::apply(p, &mut ctl.mouth, &sh, &law, p.air.legato_breath_s);
    }
    settled(p, &mut ctl.mouth, &played, &keys, h);
    ctl.lip = lipped(p, ctl.mouth.len(), &played, &keys, h);
    tongue_dabs(p, &mut ctl.tongue, &played, h);
    flutter(p, &mut ctl.mouth, &played, &keys, h);
    breath_starts(&cx, &mut ctl, &written, &keys, h)?;
    crossings(p, &mut ctl, &ev, seconds, seed, h);
    Ok(Performance {
        ctl,
        seconds,
        line: played,
        keys,
    })
}
