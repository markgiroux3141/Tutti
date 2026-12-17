//! A passage's rehearsal (docs/strings/BOWING_RANGE_PLAN.md "The rehearsal"): what a player
//! does with a passage whose starts don't speak. Each note that starts from rest is tried with
//! a few bow gestures (the player's own, then `config/strings/rehearse.json`'s: a weighted
//! start at two forces and two accelerations, the bass's light fast start), each gesture in a
//! whole take of the note's piece; the string's slips are read in every try, and the note
//! keeps the gesture whose start was cleanest, written into the score as its `start_x` and
//! `attack_x`.
//!
//! It costs a take of the passage per gesture, so it is never on by itself (the user's call,
//! 2026-12-14): the window and `tutti rehearse` run it on the notes asked for. What it finds
//! is stored as ordinary pins, so it is paid once: every later render plays them in one take.
//!
//! A start is a draw (on a real cello too), so:
//! - the tries play the pieces a render of the whole part plays (the same cuts, seeds and
//!   lead-in), whatever notes were asked for: a piece cut elsewhere is another performance;
//! - the take with every note's chosen gesture was never one of the tries (a start depends on
//!   what the string still holds from the note before), so it is played once more and
//!   measured ([`verify`]): the report says what each note's start became, not what its try
//!   promised.
//!
//! The measure is the string's, not the sound's (a clean start is one slip a period from the
//! first periods on): `scripts/strings/bow_listen.py`'s `note_measures` and `start_score`,
//! without its spectra.

use crate::library::Instrument;
use crate::lower::{Dynamic, Opts, Wear};
use crate::render::{self, Piece, Progress, TakeCache};
use crate::session::Pin;
use crate::{dsp, take};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::collections::BTreeMap;
use std::sync::atomic::{AtomicBool, Ordering};
use tutti_plan::service::PlannedPart;
use tutti_score::fill::Provenance;
use tutti_strings::engine::Outputs;
use tutti_strings::player::perform::Performance;
use tutti_strings::spec::InstrumentSpec;

/// The bow stands this long before a start from rest, seconds (`bow_listen.bow_starts_from_rest`).
const REST_S: f64 = 0.04;
/// A bow slower than this stands, m/s.
const STILL_M_S: f64 = 1e-7;
/// The shortest note rehearsed, seconds: under it there is no held half to read the start
/// against.
const MIN_NOTE_S: f64 = 0.15;
/// The start weight that shows whether a note's start can be weighed at all, and how the
/// instrument's lean per string answers it.
const PROBE_X: f64 = 2.0;

/// How a start's score is made (`config/strings/rehearse.json` "score").
#[derive(Clone, Debug, Deserialize)]
pub struct Score {
    pub cents_free: f64,
    pub ms_per_cent: f64,
    pub over_free_db: f64,
    pub ms_per_db: f64,
    pub rough_free_pct: f64,
    pub ms_per_rough_pct: f64,
}

/// A gesture to try: the weighted start (`c`: the start's force is
/// max(F, keep F + c a T / (2 x f0^2)), a the bow's acceleration, x its distance from the
/// bridge) or the start's force as a factor of the note's (`force_x`), with the bow's
/// acceleration `accel_x` times the player's.
#[derive(Clone, Copy, Debug, Deserialize, Serialize, PartialEq)]
pub struct Gesture {
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub c: Option<f64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub force_x: Option<f64>,
    pub accel_x: f64,
}

impl Gesture {
    pub fn name(&self) -> String {
        match (self.c, self.force_x) {
            (Some(c), _) => format!("weighted c {c}, acceleration x {}", self.accel_x),
            (None, Some(f)) => format!("force x {f}, acceleration x {}", self.accel_x),
            (None, None) => format!("acceleration x {}", self.accel_x),
        }
    }
}

/// `config/<family>/rehearse.json`.
#[derive(Clone, Debug, Deserialize)]
pub struct Settings {
    pub keep: f64,
    pub min_gain_ms: f64,
    pub score: Score,
    pub candidates: BTreeMap<String, Vec<Gesture>>,
}

impl Settings {
    pub fn gestures(&self, instrument: &str) -> Result<&[Gesture], String> {
        self.candidates
            .get(instrument)
            .map(Vec::as_slice)
            .filter(|g| !g.is_empty())
            .ok_or_else(|| format!("no gestures to rehearse the {instrument} with"))
    }
}

/// A note's start as the string played it.
#[derive(Clone, Debug, Serialize, PartialEq)]
pub struct Start {
    /// "clean" (one slip a period within 1.5 periods) | "slips" | "never" (no 8 periods of one
    /// slip each in the note) | "silent" (under 10 slips)
    pub kind: String,
    /// the slipping before one slip a period holds for 8 periods, ms
    pub pre_ms: Option<f64>,
    /// the sound's time to 3 dB under the held level, ms
    pub speak_ms: Option<f64>,
    /// the level's highest 20 ms over the held level, dB
    pub over_db: f64,
    /// the pitch of the first 150 ms of regular periods against the held note's, cents
    pub start_cents: f64,
    /// the held half's periods that are not one slip a period, %
    pub rough_pct: f64,
    /// lower the better, ms ([`Score`])
    pub score: f64,
}

/// A rehearsed note.
#[derive(Clone, Debug, Serialize)]
pub struct NoteReport {
    /// its index in the part
    pub index: usize,
    pub address: String,
    pub midi: i32,
    /// the string its start was read on, from 0
    pub string: usize,
    /// the player's own start (or the start as pinned before)
    pub before: Start,
    /// each try's score: the gesture's name, the start_x it came to, its score
    pub tries: Vec<(String, f64, f64)>,
    /// the gesture kept (None: the player's own)
    pub chosen: Option<String>,
    pub start_x: Option<f64>,
    pub attack_x: Option<f64>,
    /// the start in the take with every chosen gesture ([`verify`])
    pub after: Option<Start>,
}

/// What a rehearsal did.
#[derive(Clone, Debug, Default, Serialize)]
pub struct Report {
    pub instrument: String,
    pub notes: Vec<NoteReport>,
    /// the notes asked for that have no start from rest to rehearse, and those left alone
    /// because their `attack_x` or `start_x` is pinned
    pub no_start: usize,
    pub pinned: usize,
    /// the pieces played and the takes of them, with the seconds of sound computed
    pub pieces: usize,
    pub takes: usize,
    pub music_s: f64,
    pub cost_s: f64,
}

impl Report {
    /// The starts' scores before and after, as (median, worst); after: None until verified.
    pub fn summary(&self) -> ((f64, f64), Option<(f64, f64)>) {
        let stats = |mut v: Vec<f64>| {
            if v.is_empty() {
                return (0.0, 0.0);
            }
            let worst = v.iter().cloned().fold(f64::MIN, f64::max);
            (median(&mut v), worst)
        };
        let before = stats(self.notes.iter().map(|n| n.before.score).collect());
        let after: Vec<f64> = self
            .notes
            .iter()
            .filter_map(|n| n.after.as_ref().map(|a| a.score))
            .collect();
        (
            before,
            (after.len() == self.notes.len() && !after.is_empty()).then(|| stats(after)),
        )
    }
}

fn median(v: &mut [f64]) -> f64 {
    if v.is_empty() {
        return 0.0;
    }
    v.sort_by(f64::total_cmp);
    let k = v.len() / 2;
    if v.len() % 2 == 1 {
        v[k]
    } else {
        0.5 * (v[k - 1] + v[k])
    }
}

fn hz(midi: i32) -> f64 {
    440.0 * 2f64.powf((midi - 69) as f64 / 12.0)
}

fn round3(x: f64) -> f64 {
    (x * 1000.0).round() / 1000.0
}

/// The sample where the bow sets off for a note from rest (it stood [`REST_S`] before), None
/// when the note has no such start: its bow was moving already, or it is plucked or struck.
fn bow_start(perf: &Performance, fs: f64, t0: f64, t1: f64) -> Option<usize> {
    let v = &perf.bow_v_m_s;
    let n = v.len();
    let (i0, i1) = (((t0 * fs) as usize).min(n), ((t1 * fs) as usize).min(n));
    let from = i0.saturating_sub((0.05 * fs) as usize);
    let i_on = (from..i1).find(|&i| v[i].abs() > STILL_M_S)?;
    let rest = (REST_S * fs) as usize;
    let late = i_on > i0 + (0.1 * fs) as usize;
    let stood = i_on >= rest && v[i_on - rest..i_on].iter().all(|x| x.abs() <= STILL_M_S);
    (stood && !late).then_some(i_on)
}

/// The string under the bow at a sample (the one with the most force).
fn string_at(perf: &Performance, i: usize) -> usize {
    let row = &perf.bow_force_n[i * 4..i * 4 + 4];
    (0..4)
        .max_by(|&a, &b| row[a].total_cmp(&row[b]))
        .unwrap_or(0)
}

/// `cello.slip_starts` on the slip over the bow's speed: a slip starts below -2 and ends back
/// above -0.5.
fn slip_starts(dv: impl Iterator<Item = f64>) -> Vec<usize> {
    let mut starts = vec![];
    let mut slipping = None;
    for (i, d) in dv.enumerate() {
        let now = slipping.get_or_insert(d < -0.5);
        if d < -2.0 && !*now {
            starts.push(i);
            *now = true;
        } else if d > -0.5 {
            *now = false;
        }
    }
    starts
}

/// A note's start read from the string (`bow_listen.note_measures`, the spectra left out: the
/// start's pitch is the regular periods' own length, the held note's roughness the share of
/// its periods that are not one slip).
fn measure(
    perf: &Performance,
    o: &Outputs,
    fs: f64,
    (t0, t1, midi): (f64, f64, i32),
    i_on: usize,
    sc: &Score,
) -> Start {
    let v = &perf.bow_v_m_s;
    let n = perf.n.min(o.radiated.len());
    let (i0, i1) = (((t0 * fs) as usize).min(n), ((t1 * fs) as usize).min(n));
    let nh = o.slip.len() / perf.n.max(1);
    let s = string_at(perf, (i_on + (0.1 * fs) as usize).min(i1 - 1)).min(nh.max(1) - 1);
    let h0 = i0 + (i1 - i0) / 2;
    let h1 = i1.saturating_sub((0.03 * fs) as usize).max(h0 + 1).min(i1);
    let vb = median(&mut v[h0..h1].iter().map(|x| x.abs()).collect::<Vec<_>>());
    let sg = match median(&mut v[h0..h1].to_vec()) {
        m if m < 0.0 => -1.0,
        _ => 1.0,
    };
    let st: Vec<usize> = slip_starts(
        (i_on..i1).map(|i| o.slip[i * nh + s] * sg / v[i].abs().max(0.05 * vb).max(1e-12)),
    )
    .into_iter()
    .map(|k| k + i_on)
    .collect();
    let period = fs / hz(midi);
    let iv: Vec<f64> = st
        .windows(2)
        .map(|w| (w[1] - w[0]) as f64 / period)
        .collect();
    let ok: Vec<bool> = iv.iter().map(|x| (x - 1.0).abs() < 0.1).collect();
    let k_h = if st.len() < 10 {
        None
    } else {
        (0..iv.len().saturating_sub(7)).find(|&k| ok[k..k + 8].iter().all(|b| *b))
    };
    let (kind, pre_ms) = match k_h {
        None if st.len() < 10 => ("silent", None),
        None => ("never", None),
        Some(k) => {
            let pre = (st[k] - st[0]) as f64;
            (
                if pre / period <= 1.5 {
                    "clean"
                } else {
                    "slips"
                },
                Some((1000.0 * pre / fs).round()),
            )
        }
    };
    // the regular periods' mean length in a span of samples
    let mean_iv = |a: usize, b: usize| {
        let x: Vec<f64> = (0..iv.len())
            .filter(|&j| ok[j] && (a..b).contains(&st[j]))
            .map(|j| iv[j])
            .collect();
        (!x.is_empty()).then(|| x.iter().sum::<f64>() / x.len() as f64)
    };
    let start_cents = k_h
        .and_then(|k| {
            let early = mean_iv(st[k], st[k] + (0.15 * fs) as usize)?;
            let held = mean_iv(h0, h1)?;
            Some(1200.0 * (held / early).log2())
        })
        .unwrap_or(0.0);
    let held_iv: Vec<usize> = (0..iv.len())
        .filter(|&j| (h0..h1).contains(&st[j]))
        .collect();
    let rough_pct = if held_iv.is_empty() {
        0.0
    } else {
        100.0 * held_iv.iter().filter(|&&j| !ok[j]).count() as f64 / held_iv.len() as f64
    };
    // the sound's level in 20 ms windows every 2 ms
    let (w, hop) = (
        ((0.02 * fs) as usize).max(1),
        ((0.002 * fs) as usize).max(1),
    );
    let x = &o.radiated;
    let mut sums = Vec::with_capacity(i1 - i_on + 1);
    sums.push(0.0);
    for i in i_on..i1 {
        sums.push(sums[i - i_on] + x[i] * x[i]);
    }
    let idx: Vec<usize> = (i_on..i1.saturating_sub(w)).step_by(hop).collect();
    let lv: Vec<f64> = idx
        .iter()
        .map(|&i| 10.0 * ((sums[i + w - i_on] - sums[i - i_on]) / w as f64 + 1e-30).log10())
        .collect();
    let mut late: Vec<f64> = idx
        .iter()
        .zip(&lv)
        .filter(|(i, _)| **i > h0)
        .map(|(_, l)| *l)
        .collect();
    let (speak_ms, over_db) = if lv.is_empty() {
        (None, 0.0)
    } else {
        let held = if late.is_empty() {
            median(&mut lv.clone())
        } else {
            median(&mut late)
        };
        let up = lv.iter().position(|l| *l >= held - 3.0);
        let top = lv.iter().cloned().fold(f64::MIN, f64::max);
        (
            up.map(|k| (1000.0 * (idx[k] - i_on) as f64 / fs).round()),
            top - held,
        )
    };
    let score = pre_ms.unwrap_or(1000.0 * (t1 - t0))
        + sc.ms_per_cent * (start_cents.abs() - sc.cents_free).max(0.0)
        + sc.ms_per_db * (over_db - sc.over_free_db).max(0.0)
        + sc.ms_per_rough_pct * (rough_pct - sc.rough_free_pct).max(0.0);
    Start {
        kind: kind.to_string(),
        pre_ms,
        speak_ms,
        over_db: (over_db * 10.0).round() / 10.0,
        start_cents: (start_cents * 10.0).round() / 10.0,
        rough_pct: (rough_pct * 10.0).round() / 10.0,
        score: score.round(),
    }
}

/// A request with notes' starts pinned: per (onset, start_x, attack_x), the note's `starts`
/// and `gestures` entries set (as the lowering writes a note's `start_x` and `attack_x`).
fn pinned(request: &Value, pins: &[(f64, f64, f64)]) -> Value {
    let mut r = request.clone();
    for (key, k) in [("starts", 1), ("gestures", 2)] {
        let mut list = r[key].as_array().cloned().unwrap_or_default();
        for pin in pins {
            let (t0, x) = (pin.0, if k == 1 { pin.1 } else { pin.2 });
            match list.iter_mut().find(|e| e[0].as_f64() == Some(t0)) {
                Some(e) => *e = json!([t0, x]),
                None => list.push(json!([t0, x])),
            }
        }
        list.sort_by(|a, b| {
            a[0].as_f64()
                .unwrap_or(0.0)
                .total_cmp(&b[0].as_f64().unwrap_or(0.0))
        });
        if !list.is_empty() {
            r[key] = Value::Array(list);
        }
    }
    r
}

/// The run of a piece that a note is heard from: muted when most of its rehearsed notes are
/// (a piece partly muted is played each way and spliced; one way is tried).
fn muted(wear: &Wear, onsets: &[f64]) -> bool {
    let on = onsets
        .iter()
        .filter(|t| wear.mute.iter().any(|(a, b)| a <= *t && *t < b))
        .count();
    on * 2 > onsets.len()
}

/// A note of a piece to rehearse.
#[derive(Clone, Debug)]
struct Note {
    index: usize,
    t0: f64,
    t1: f64,
    midi: i32,
    /// the string its start is on, and what the weighted start reads there: the player's own
    /// acceleration m/s^2, the note's force N, the bow's distance from the bridge m, the
    /// string's tension N, and the power the instrument's lean answers a start weight with
    string: usize,
    accel: f64,
    force_n: f64,
    x_m: f64,
    tension_n: f64,
    power: f64,
}

impl Note {
    /// The start's force over the note's for a gesture (`bow_listen.weigh_starts`:
    /// c a Z0 / (f0 beta) is c a T / (2 x f0^2)).
    fn weight(&self, g: &Gesture, keep: f64) -> f64 {
        match (g.c, g.force_x) {
            (Some(c), _) => {
                let f0 = hz(self.midi);
                let lift = c * g.accel_x * self.accel * self.tension_n / (2.0 * self.x_m * f0 * f0);
                (keep + lift / self.force_n).max(1.0)
            }
            (None, Some(f)) => f,
            (None, None) => 1.0,
        }
    }
}

/// A try: its gesture's name, the piece's request with every rehearsed note's start pinned to
/// it, and per note the (start_x, attack_x) it came to (None: the player's own).
struct Try {
    name: String,
    request: Value,
    pins: Vec<Option<(f64, f64)>>,
}

/// A piece ready to be tried.
struct Prepared {
    notes: Vec<Note>,
    tries: Vec<Try>,
    mute: bool,
    no_start: usize,
    pinned: usize,
}

/// The bow's acceleration over a start's first 20 ms and the sample where its ramp ends
/// (`bow_listen.ramp_of`).
fn ramp(v: &[f64], i_on: usize, fs: f64) -> (f64, usize) {
    let step = ((0.005 * fs) as usize).max(1);
    let at = |i: usize| v[i.min(v.len() - 1)].abs();
    let a0 = at(i_on + 4 * step) / (4.0 * step as f64 / fs);
    let mut j = i_on + 4 * step;
    while j + step < v.len() && (at(j + step) - at(j)) / (step as f64 / fs) > 0.3 * a0 {
        j += step;
    }
    (a0, j.min(v.len() - 1))
}

/// Read a piece's starts from rest and make its tries: the player alone, no engine.
fn prepare(
    piece: &Piece,
    p: &PlannedPart,
    inst: &Instrument,
    set: &Settings,
    window: (usize, usize),
) -> Result<Prepared, String> {
    let low = &piece.lowered;
    let profile = inst.profile()?;
    let fs = profile.fs;
    let gestures = set.gestures(&inst.name)?;
    let perform = |r: &Value| take::performed(profile, r, low.dynamic.as_ref());
    let own = perform(&low.request)?;
    let (mut no_start, mut pinned_n) = (0, 0);
    let mut asked = vec![];
    for &(i, t0, t1) in &low.notes {
        if !(window.0..window.1).contains(&i) {
            continue;
        }
        let n = &p.part.notes[i];
        let user = |k: &str| {
            n.fields.get(k).is_some_and(|r| {
                matches!(r.from, Provenance::Written { .. } | Provenance::Edit { .. })
            })
        };
        if user("attack_x") || user("start_x") {
            pinned_n += 1;
        } else if n.chord.len() > 1 || t1 - t0 < MIN_NOTE_S || bow_start(&own, fs, t0, t1).is_none()
        {
            no_start += 1;
        } else {
            asked.push((i, t0, t1, n.midi));
        }
    }
    // the notes' own forces and accelerations: every start weighed by 1 (no start per string,
    // no lean under pp, no drift of the acceleration), then by [`PROBE_X`]
    let all = |x: f64| -> Vec<(f64, f64, f64)> { asked.iter().map(|a| (a.1, x, 1.0)).collect() };
    let plain = perform(&pinned(&low.request, &all(1.0)))?;
    let probe = perform(&pinned(&low.request, &all(PROBE_X)))?;
    let start_force = |perf: &Performance, t0: f64, t1: f64, s: usize| {
        bow_start(perf, fs, t0, t1).map(|i| perf.bow_force_n[(i + 1).min(perf.n - 1) * 4 + s])
    };
    let mut notes = vec![];
    for &(index, t0, t1, midi) in &asked {
        let Some(i_on) = bow_start(&plain, fs, t0, t1) else {
            no_start += 1;
            continue;
        };
        let string = string_at(&plain, (i_on + 1).min(plain.n - 1));
        let force_n = plain.bow_force_n[(i_on + 1).min(plain.n - 1) * 4 + string];
        let (accel, i_sp) = ramp(&plain.bow_v_m_s, i_on, fs);
        let x_m = plain.bow_x_m[i_sp];
        let answer = start_force(&probe, t0, t1, string).map_or(1.0, |f| f / force_n.max(1e-12));
        // a start no weight moves has its own gesture (a martelé's bite, an accent's)
        if force_n <= 0.0 || accel <= 0.0 || x_m <= 0.0 || (answer - 1.0).abs() < 1e-3 {
            no_start += 1;
            continue;
        }
        notes.push(Note {
            index,
            t0,
            t1,
            midi,
            string,
            accel,
            force_n,
            x_m,
            tension_n: profile.strings.tensions_n[string],
            power: (answer.ln() / PROBE_X.ln()).clamp(0.3, 3.0),
        });
    }
    let mut tries = vec![Try {
        name: "own".into(),
        request: low.request.clone(),
        pins: vec![None; notes.len()],
    }];
    if notes.is_empty() {
        tries.clear();
    }
    for g in gestures.iter().filter(|_| !notes.is_empty()) {
        let want: Vec<f64> = notes.iter().map(|n| n.weight(g, set.keep)).collect();
        // the start_x that gives the weight after the instrument's lean per string: the lean's
        // power, then one correction on what the player made of it
        let mut xs: Vec<f64> = notes
            .iter()
            .zip(&want)
            .map(|(n, w)| round3(w.powf(1.0 / n.power)))
            .collect();
        let request = |xs: &[f64]| {
            let pins: Vec<_> = notes
                .iter()
                .zip(xs)
                .map(|(n, x)| (n.t0, *x, g.accel_x))
                .collect();
            pinned(&low.request, &pins)
        };
        if want.iter().any(|w| (w - 1.0).abs() > 1e-9) {
            let made = perform(&request(&xs))?;
            for ((n, w), x) in notes.iter().zip(&want).zip(xs.iter_mut()) {
                if let Some(f) = start_force(&made, n.t0, n.t1, n.string) {
                    let got = f / n.force_n;
                    if got > 0.0 {
                        *x = round3((*x * (w / got).powf(1.0 / n.power)).clamp(0.05, 20.0));
                    }
                }
            }
        }
        let request = request(&xs);
        if tries.iter().any(|t| t.request == request) {
            continue;
        }
        tries.push(Try {
            name: g.name(),
            request,
            pins: xs.iter().map(|x| Some((*x, g.accel_x))).collect(),
        });
    }
    let onsets: Vec<f64> = notes.iter().map(|n| n.t0).collect();
    Ok(Prepared {
        mute: muted(&low.wear, &onsets),
        notes,
        tries,
        no_start,
        pinned: pinned_n,
    })
}

/// A piece's take, measured: each rehearsed note's start (None: no start from rest found in
/// this take), and the sound at 48 kHz where it is kept.
type Made = (Vec<Option<Start>>, Option<Vec<f32>>);

/// A job for [`batches`]: the seconds of sound it computes, and the work.
type Job<'a, T> = (f64, Box<dyn Fn() -> Result<T, String> + Sync + 'a>);

/// A take of a piece with its notes' starts measured: the player, the engine, the string's
/// slips read. `keep`: the sound at 48 kHz too (a plain piece's, for the cache).
#[allow(clippy::too_many_arguments)]
fn tried(
    inst: &Instrument,
    spec: &InstrumentSpec,
    request: &Value,
    dynamic: Option<&Dynamic>,
    mute: bool,
    notes: &[(f64, f64, i32)],
    sc: &Score,
    keep: bool,
) -> Result<Made, String> {
    let fs = inst.profile()?.fs;
    let perf = take::performed(inst.profile()?, request, dynamic)?;
    let o = tutti_strings::take::play(spec, &perf, mute, false)?;
    if let Some(i) = o.radiated.iter().position(|v| !v.is_finite()) {
        return Err(format!(
            "the engine's output is not finite from {:.3} s",
            i as f64 / fs
        ));
    }
    let starts = notes
        .iter()
        .map(|&(t0, t1, midi)| {
            bow_start(&perf, fs, t0, t1).map(|i| measure(&perf, &o, fs, (t0, t1, midi), i, sc))
        })
        .collect();
    let sound = keep.then(|| {
        dsp::resample(&o.radiated, fs.round() as u32, dsp::FS_OUT)
            .iter()
            .map(|v| *v as f32)
            .collect()
    });
    Ok((starts, sound))
}

/// Run jobs side by side, `jobs` at a time, telling the progress between batches.
fn batches<T: Send>(
    work: &[Job<'_, T>],
    jobs: usize,
    prog: &mut Progress,
    progress: &dyn Fn(&Progress),
    cancel: &AtomicBool,
) -> Result<Vec<T>, String> {
    let mut out = Vec::with_capacity(work.len());
    for batch in work.chunks(jobs.max(1)) {
        if cancel.load(Ordering::Relaxed) {
            return Err("cancelled".into());
        }
        let batch_s: f64 = batch.iter().map(|w| w.0).sum();
        prog.current_s = batch_s;
        progress(prog);
        let done: Vec<Result<T, String>> = if let [(_, one)] = batch {
            vec![one()]
        } else {
            std::thread::scope(|s| {
                let running: Vec<_> = batch.iter().map(|(_, f)| s.spawn(f)).collect();
                running
                    .into_iter()
                    .map(|h| {
                        h.join()
                            .unwrap_or_else(|_| Err("a rehearsal's take panicked".into()))
                    })
                    .collect()
            })
        };
        for d in done {
            out.push(d?);
        }
        prog.done += batch.len();
        prog.done_s += batch_s;
    }
    prog.current_s = 0.0;
    progress(prog);
    Ok(out)
}

/// The pieces a render of the whole part plays that hold any of the notes `window`.
fn touched(
    p: &PlannedPart,
    inst: &Instrument,
    window: (usize, usize),
    opts: &Opts,
    cache: &TakeCache,
) -> Result<Vec<Piece>, String> {
    Ok(render::pieces(p, inst, None, opts, cache)?
        .into_iter()
        .filter(|x| x.first < window.1 && window.0 < x.last)
        .collect())
}

/// A rehearsal tries bow starts: a wind and the harp have none to try.
fn bowed(inst: &Instrument) -> Result<(), String> {
    if inst.is_wind() || inst.is_harp() {
        return Err(format!(
            "the rehearsal tries bow starts: the {} has none",
            inst.name
        ));
    }
    Ok(())
}

/// What a rehearsal of the notes `window` computes at most: (pieces, takes, seconds of sound),
/// the last take of each piece being the one that is kept ([`verify`]).
pub fn estimate(
    p: &PlannedPart,
    inst: &Instrument,
    set: &Settings,
    window: Option<(usize, usize)>,
    opts: &Opts,
    cache: &TakeCache,
) -> Result<(usize, usize, f64), String> {
    bowed(inst)?;
    let window = window.unwrap_or((0, p.part.notes.len()));
    let pieces = touched(p, inst, window, opts, cache)?;
    let takes = set.gestures(&inst.name)?.len() + 2;
    let music_s: f64 = pieces.iter().map(|x| x.lowered.seconds).sum();
    Ok((pieces.len(), pieces.len() * takes, music_s * takes as f64))
}

/// Rehearse the notes `window` of a planned part (None: all of it): try each start from rest
/// with each gesture and choose. Nothing is written: [`Report`] says what was found and the
/// pins are the score's edits to make (`Session::pin`), after which [`verify`] plays the
/// passage as chosen.
#[allow(clippy::too_many_arguments)]
pub fn rehearse(
    p: &PlannedPart,
    inst: &Instrument,
    set: &Settings,
    window: Option<(usize, usize)>,
    opts: &Opts,
    cache: &TakeCache,
    progress: &dyn Fn(&Progress),
    cancel: &AtomicBool,
    jobs: usize,
) -> Result<(Report, Vec<Pin>), String> {
    bowed(inst)?;
    let started = std::time::Instant::now();
    let window = window.unwrap_or((0, p.part.notes.len()));
    let spec = inst.spec()?;
    let pieces = touched(p, inst, window, opts, cache)?;
    let mut ready = vec![];
    for piece in &pieces {
        ready.push(prepare(piece, p, inst, set, window)?);
    }
    let mut work: Vec<Job<'_, Vec<Option<Start>>>> = vec![];
    let mut whose = vec![];
    for (k, (piece, r)) in pieces.iter().zip(&ready).enumerate() {
        let notes: Vec<(f64, f64, i32)> = r.notes.iter().map(|n| (n.t0, n.t1, n.midi)).collect();
        for (j, t) in r.tries.iter().enumerate() {
            let (notes, spec, mute) = (notes.clone(), &spec, r.mute);
            let dynamic = piece.lowered.dynamic.as_ref();
            whose.push((k, j));
            work.push((
                piece.lowered.seconds,
                Box::new(move || {
                    tried(
                        inst, spec, &t.request, dynamic, mute, &notes, &set.score, false,
                    )
                    .map(|x| x.0)
                }),
            ));
        }
    }
    let mut prog = Progress {
        pieces: work.len(),
        music_s: work.iter().map(|w| w.0).sum(),
        ..Progress::default()
    };
    let got = batches(&work, jobs, &mut prog, progress, cancel)?;
    let mut report = Report {
        instrument: inst.name.clone(),
        pieces: ready.iter().filter(|r| !r.tries.is_empty()).count(),
        takes: work.len(),
        music_s: prog.music_s,
        no_start: ready.iter().map(|r| r.no_start).sum(),
        pinned: ready.iter().map(|r| r.pinned).sum(),
        ..Report::default()
    };
    let mut pins = vec![];
    for (k, r) in ready.iter().enumerate() {
        let of: Vec<&Vec<Option<Start>>> = whose
            .iter()
            .zip(&got)
            .filter(|(w, _)| w.0 == k)
            .map(|(_, g)| g)
            .collect();
        for (m, note) in r.notes.iter().enumerate() {
            let Some(before) = of[0][m].clone() else {
                report.no_start += 1;
                continue;
            };
            let mut best = (0, before.score);
            let mut tries = vec![];
            for (j, t) in r.tries.iter().enumerate().skip(1) {
                let Some(s) = &of[j][m] else { continue };
                let x = t.pins[m].map_or(1.0, |pin| pin.0);
                tries.push((t.name.clone(), x, s.score));
                if s.score < best.1 && before.score - s.score >= set.min_gain_ms {
                    best = (j, s.score);
                }
            }
            let n = &p.part.notes[note.index];
            let chosen = r.tries[best.0].pins[m];
            if let Some((x, a)) = chosen {
                for (key, value) in [("start_x", x), ("attack_x", a)] {
                    pins.push(Pin {
                        wpos: n.wpos,
                        address: n.address.clone(),
                        key: key.to_string(),
                        value: Some(value),
                    });
                }
            }
            report.notes.push(NoteReport {
                index: note.index,
                address: n.address.clone(),
                midi: note.midi,
                string: note.string,
                before,
                tries,
                chosen: chosen.map(|_| r.tries[best.0].name.clone()),
                start_x: chosen.map(|c| c.0),
                attack_x: chosen.map(|c| c.1),
                after: None,
            });
        }
    }
    report.notes.sort_by_key(|n| n.index);
    report.cost_s = started.elapsed().as_secs_f64();
    Ok((report, pins))
}

/// Play the rehearsed notes' pieces as the score now has them (`p`: the part planned again,
/// the pins in) and measure each rehearsed note's start: [`NoteReport::after`]. A piece that
/// wears nothing is kept in the cache: the render that follows has it. Returns the notes of
/// those pieces, first to last: the passage a render plays as it was rehearsed (None: no
/// note was rehearsed). Where no note keeps a gesture the passage is the tries' own take:
/// nothing is played.
#[allow(clippy::too_many_arguments)]
pub fn verify(
    report: &mut Report,
    p: &PlannedPart,
    inst: &Instrument,
    set: &Settings,
    opts: &Opts,
    cache: &TakeCache,
    progress: &dyn Fn(&Progress),
    cancel: &AtomicBool,
    jobs: usize,
) -> Result<Option<(usize, usize)>, String> {
    let started = std::time::Instant::now();
    let spec = inst.spec()?;
    let fs = dsp::FS_OUT as f64;
    let pieces: Vec<Piece> = render::pieces(p, inst, None, opts, cache)?
        .into_iter()
        .filter(|x| {
            report
                .notes
                .iter()
                .any(|n| (x.first..x.last).contains(&n.index))
        })
        .collect();
    let passage = pieces
        .first()
        .zip(pieces.last())
        .map(|(a, b)| (a.first, b.last));
    if report.notes.iter().all(|n| n.chosen.is_none()) {
        for n in &mut report.notes {
            n.after = Some(n.before.clone());
        }
        return Ok(passage);
    }
    let mut work: Vec<Job<'_, Made>> = vec![];
    let mut which = vec![];
    for piece in &pieces {
        let low = &piece.lowered;
        let mine: Vec<(usize, f64, f64, i32)> = low
            .notes
            .iter()
            .filter(|n| report.notes.iter().any(|r| r.index == n.0))
            .map(|&(i, t0, t1)| (i, t0, t1, p.part.notes[i].midi))
            .collect();
        let notes: Vec<(f64, f64, i32)> = mine.iter().map(|m| (m.1, m.2, m.3)).collect();
        let onsets: Vec<f64> = notes.iter().map(|n| n.0).collect();
        let plain = low.wear == Wear::default() && piece.hold_s == 0.0;
        let (mute, spec) = (muted(&low.wear, &onsets), &spec);
        which.push(mine.iter().map(|m| m.0).collect::<Vec<_>>());
        work.push((
            low.seconds,
            Box::new(move || {
                tried(
                    inst,
                    spec,
                    &low.request,
                    low.dynamic.as_ref(),
                    mute,
                    &notes,
                    &set.score,
                    plain,
                )
            }),
        ));
    }
    let mut prog = Progress {
        pieces: work.len(),
        music_s: work.iter().map(|w| w.0).sum(),
        ..Progress::default()
    };
    let got = batches(&work, jobs, &mut prog, progress, cancel)?;
    for ((piece, idx), (starts, sound)) in pieces.iter().zip(&which).zip(got) {
        for (i, s) in idx.iter().zip(starts) {
            if let Some(r) = report.notes.iter_mut().find(|r| r.index == *i) {
                r.after = s;
            }
        }
        if let Some(samples) = sound {
            let end_s = piece.lowered.notes.last().map_or(0.0, |n| n.2);
            let ring = render::ring_s(&samples, fs, end_s);
            cache.put(&piece.key, samples, ring);
        }
    }
    report.takes += work.len();
    report.music_s += prog.music_s;
    report.cost_s += started.elapsed().as_secs_f64();
    Ok(passage)
}

/// The report as a table (the command line's).
pub fn table(r: &Report) -> String {
    let mut out = format!(
        "{}: {} start{} from rest rehearsed in {} piece{} ({} takes, {:.0} s of sound, {:.0} s)",
        r.instrument,
        r.notes.len(),
        if r.notes.len() == 1 { "" } else { "s" },
        r.pieces,
        if r.pieces == 1 { "" } else { "s" },
        r.takes,
        r.music_s,
        r.cost_s
    );
    if r.pinned > 0 {
        out.push_str(&format!(
            "\n  {} left alone: their attack_x or start_x is pinned",
            r.pinned
        ));
    }
    let show = |s: &Start| {
        format!(
            "{:>6} {:>5} ms, score {:>4.0}",
            s.kind,
            s.pre_ms.map_or("-".to_string(), |v| format!("{v:.0}")),
            s.score
        )
    };
    for n in &r.notes {
        out.push_str(&format!(
            "\n  note {:>3} {:<10} midi {:>3}: {}  ->  {}  {}",
            n.index,
            n.address,
            n.midi,
            show(&n.before),
            n.after.as_ref().map_or("(not played yet)".into(), show),
            match (&n.chosen, n.start_x, n.attack_x) {
                (Some(g), Some(x), Some(a)) => format!("start_x={x} attack_x={a} ({g})"),
                _ => "the player's own".into(),
            }
        ));
    }
    let (before, after) = r.summary();
    out.push_str(&format!(
        "\n  the starts' score, median / worst: {:.0} / {:.0} ms",
        before.0, before.1
    ));
    if let Some(a) = after {
        out.push_str(&format!(" before, {:.0} / {:.0} ms rehearsed", a.0, a.1));
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn slips_are_counted_as_the_study_counts_them() {
        // stick, slip, back above -0.5, slip again; a dip that stays above -2 is no slip
        let dv = [0.0, -3.0, -3.0, -0.2, -1.0, -2.5, 0.1, -1.9, -0.6, -2.1];
        assert_eq!(slip_starts(dv.into_iter()), vec![1, 5, 9]);
        // a take that begins inside a slip counts none until it has stuck
        assert_eq!(slip_starts([-3.0, -3.0, 0.0, -3.0].into_iter()), vec![3]);
    }

    #[test]
    fn a_weighted_start_reads_the_bow_and_the_string() {
        let n = Note {
            index: 0,
            t0: 0.3,
            t1: 1.2,
            midi: 36,
            string: 0,
            accel: 1.0,
            force_n: 1.0,
            x_m: 0.072,
            tension_n: 130.0,
            power: 1.0,
        };
        let g = |c: f64, a: f64| Gesture {
            c: Some(c),
            force_x: None,
            accel_x: a,
        };
        let f0 = hz(36);
        let lift = 6.0 * 130.0 / (2.0 * 0.072 * f0 * f0);
        assert!((n.weight(&g(6.0, 1.0), 0.7) - (0.7 + lift)).abs() < 1e-12);
        // twice the acceleration asks twice the lift; a high note asks none (never under 1)
        assert!((n.weight(&g(6.0, 2.0), 0.7) - (0.7 + 2.0 * lift)).abs() < 1e-12);
        let high = Note {
            midi: 72,
            ..n.clone()
        };
        assert_eq!(high.weight(&g(6.0, 1.0), 0.7), 1.0);
        let light = Gesture {
            c: None,
            force_x: Some(0.5),
            accel_x: 2.0,
        };
        assert_eq!(n.weight(&light, 0.7), 0.5);
    }

    #[test]
    fn pins_replace_a_note_s_planned_gesture() {
        let r = json!({"seconds": 2.0, "gestures": [[0.3, 1.1], [1.0, 0.9]]});
        let p = pinned(&r, &[(1.0, 1.8, 2.0), (1.5, 1.2, 1.0)]);
        assert_eq!(p["gestures"], json!([[0.3, 1.1], [1.0, 2.0], [1.5, 1.0]]));
        assert_eq!(p["starts"], json!([[1.0, 1.8], [1.5, 1.2]]));
        assert_eq!(pinned(&r, &[]), r);
    }

    const SCORE: &str = "\\tutti {\n  format = \"tutti-score 1.0\"\n  part vc cello solo\n}\n\n\
        vc = {\n  \\time 4/4 \\tempo 4 = 150\n  c,4\\mf r8 g,4 r8 d4@{ attack_x=1.2 } |\n}\n";

    #[test]
    fn a_rehearsal_tries_each_start_and_keeps_what_the_string_played_best() {
        use crate::{Library, Session};
        use std::sync::Arc;
        let lib = Arc::new(Library::new(Library::default_root()).unwrap());
        let mut s = Session::from_text(lib.clone(), SCORE).unwrap();
        let p = s.plan("vc").unwrap();
        let set = lib.rehearsal("strings").unwrap();
        let cache = TakeCache::new(None);
        let cancel = AtomicBool::new(false);
        let est = estimate(&p.planned, &p.instrument, &set, None, &p.opts, &cache).unwrap();
        assert_eq!((est.0, est.1), (1, 6));
        let (mut report, pins) = rehearse(
            &p.planned,
            &p.instrument,
            &set,
            None,
            &p.opts,
            &cache,
            &|_| {},
            &cancel,
            render::jobs(),
        )
        .unwrap();
        // the two notes that start from rest with no gesture of the user's; the third's
        // attack_x is pinned: left alone
        assert_eq!(report.pinned, 1);
        let idx: Vec<usize> = report.notes.iter().map(|n| n.index).collect();
        assert_eq!(idx, vec![0, 1]);
        for n in &report.notes {
            // every gesture was tried, each weighed for the note (a start_x of its own)
            assert_eq!(n.tries.len(), 4, "{:?}", n.tries);
            assert!(n.tries.iter().all(|t| t.1 > 0.9 && t.2 >= 0.0));
            // a kept gesture beat the player's own by the margin, in its try
            match (&n.chosen, n.start_x, n.attack_x) {
                (Some(name), Some(x), Some(_)) => {
                    let t = n.tries.iter().find(|t| &t.0 == name && t.1 == x).unwrap();
                    assert!(n.before.score - t.2 >= set.min_gain_ms);
                    assert!(n.tries.iter().all(|o| o.2 >= t.2));
                }
                (None, None, None) => {
                    let gain = |t: &(String, f64, f64)| n.before.score - t.2;
                    assert!(n.tries.iter().all(|t| gain(t) < set.min_gain_ms));
                }
                other => panic!("{other:?}"),
            }
        }
        let kept = report.notes.iter().filter(|n| n.chosen.is_some()).count();
        assert_eq!(pins.len(), 2 * kept);
        if !pins.is_empty() {
            s.pin("vc", &pins).unwrap();
        }
        let now = s.plan("vc").unwrap();
        let passage = verify(
            &mut report,
            &now.planned,
            &now.instrument,
            &set,
            &now.opts,
            &cache,
            &|_| {},
            &cancel,
            render::jobs(),
        )
        .unwrap();
        assert_eq!(passage, Some((0, 3)));
        assert!(report.notes.iter().all(|n| n.after.is_some()));
        assert!(report.summary().1.is_some());
        // the passage as rehearsed is in the cache: the render that follows computes
        // nothing (where a gesture was kept; else the tries played the score as it is)
        if kept > 0 {
            let t = render::render(
                &now.planned,
                &now.instrument,
                None,
                &now.opts,
                &cache,
                &|_| {},
                &cancel,
                false,
            )
            .unwrap();
            assert_eq!(t.computed, 0);
        }
        // rehearsed again, the kept gestures are the user's now: left alone
        let (again, _) = rehearse(
            &now.planned,
            &now.instrument,
            &set,
            Some((0, 1)),
            &now.opts,
            &cache,
            &|_| {},
            &cancel,
            render::jobs(),
        )
        .unwrap();
        let first_kept = report.notes[0].chosen.is_some();
        assert_eq!(again.pinned, usize::from(first_kept));
        assert_eq!(again.notes.len(), usize::from(!first_kept));
    }
}
