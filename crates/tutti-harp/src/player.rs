//! The harpist (`tutti/strings/harp/player.py`, docs/strings/HARP_RUST_PLAN.md HR3): a line of
//! notes made into the fingers' gestures on the harp's strings, with the player's drift. Every
//! rule, amount and source is the Python module's; read its docstrings for them.

use std::collections::HashMap;

use faer::c64;
use serde::{Deserialize, Serialize};
use tutti_numpy::np::round_int;
use tutti_numpy::random::player_rng;

use crate::finger::{
    self, Gesture, LAND_TOL_FRAC, LAND_TOL_M, Levels, Pad, Window, max_firm, settle_time,
};
use crate::perform::{FingerAt, PedalAt};
use crate::strings::{F_MAX_HZ, Harp, Modes, Tuning};

pub const GRIP_MIN_N: f64 = 1.3;
pub const GRIP_MAX_N: f64 = 15.0;
pub const SLIDE_PER_N: f64 = 0.133e-3;
pub const DRIFT_CUT_SD: f64 = 2.0;
pub const LEAD_S: f64 = 0.3;
pub const TAIL_S: f64 = 3.0;
/// `player.PEDAL_CLEAR_S`: a pedal change's distance from a finger on its letter (s).
pub const PEDAL_CLEAR_S: f64 = 0.02;

/// How a gesture's draw acts: a factor (the sd of its log) or added.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum How {
    Times,
    Plus,
}

/// `player.DRIFT`: (name, how, the amount at drift 1, the range).
pub const DRIFT: [(&str, How, f64, f64, f64); 4] = [
    ("stick_s", How::Times, 0.069, 0.02, 0.6),
    ("turn_deg", How::Times, 0.156, 10.0, 90.0),
    ("angle_deg", How::Plus, 4.0, 2.0, 60.0),
    ("position", How::Plus, 0.005, 0.15, 0.5),
];

/// The harpist's habits (`player.Habits`).
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct Habits {
    pub ring_min_frac: f64,
    pub handover_ring_s: f64,
    pub flick_lowest: i64,
    pub place_min_s: f64,
    pub repluck: String,
    pub drift: f64,
    pub drift_sd: Vec<(String, f64)>,
    pub onset_drift: f64,
    pub onset_drift_max_s: f64,
    pub level_drift_db: f64,
    pub level_slow_db: f64,
    pub slow_drift_s: f64,
}

impl Default for Habits {
    fn default() -> Habits {
        Habits {
            ring_min_frac: 0.5,
            handover_ring_s: 0.015,
            flick_lowest: 14,
            place_min_s: 0.02,
            repluck: "place".into(),
            drift: 1.0,
            drift_sd: Vec::new(),
            onset_drift: 0.022,
            onset_drift_max_s: 0.030,
            level_drift_db: 1.35,
            level_slow_db: 1.35,
            slow_drift_s: 4.0,
        }
    }
}

impl Habits {
    /// `player.EXACT`: the rules without the drift.
    pub fn exact() -> Habits {
        Habits {
            drift: 0.0,
            ..Habits::default()
        }
    }
}

/// A written note (`player.Note`).
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Note {
    pub t_s: f64,
    pub midi: i64,
    #[serde(default)]
    pub hand: String,
    #[serde(default = "mf", rename = "dyn")]
    pub dyn_: String,
    #[serde(default)]
    pub level_db: f64,
    #[serde(default)]
    pub own: Vec<(String, f64)>,
}

fn mf() -> String {
    "mf".into()
}

impl Note {
    fn own(&self, key: &str) -> Option<f64> {
        self.own.iter().find(|(k, _)| k == key).map(|(_, v)| *v)
    }
}

/// A played note's record (`player.plan`'s).
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Record {
    pub t_s: f64,
    pub written_s: f64,
    pub midi: i64,
    pub string: String,
    pub hand: String,
    pub level_db: f64,
    pub place_ms: f64,
    pub place_firm: f64,
    pub ring_ms: Option<f64>,
    pub tier: String,
    pub stick_ms: f64,
    pub grip_n: f64,
    pub turn_deg: f64,
    pub angle_deg: f64,
    pub position: Option<f64>,
    pub flick_m_s: Option<f64>,
}

/// A note the ringing string stands for.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Merged {
    pub t_s: f64,
    pub midi: i64,
    pub string: String,
    pub gap_ms: f64,
}

/// A pedal change as played (`player.Plan.pedals`' records).
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct PedalRecord {
    pub t_s: f64,
    pub written_s: f64,
    pub letter: String,
    pub notch: i8,
}

/// What the player does (`player.Plan`): the fingers' events and the pedals' (the reference's
/// one list of events, split).
#[derive(Clone, Debug, Serialize)]
pub struct Plan {
    pub events: Vec<FingerAt>,
    pub notes: Vec<Record>,
    pub merged: Vec<Merged>,
    pub seconds: f64,
    pub lead_s: f64,
    pub pedals: Vec<PedalRecord>,
    pub pedal_events: Vec<PedalAt>,
}

/// Python's `round(x, nd)` (correctly rounded, ties to even on the exact value).
pub fn round_to(x: f64, nd: usize) -> f64 {
    format!("{x:.nd$}").parse().expect("a float")
}

fn draw(seed: u64, name: &str, note: &Note) -> f64 {
    let ms = round_int(note.t_s * 1e3);
    let z = player_rng(
        seed,
        &format!("harp player drift {name} {ms} {}", note.midi),
    )
    .standard_normal();
    z.clamp(-DRIFT_CUT_SD, DRIFT_CUT_SD)
}

fn slow(seed: u64, name: &str, notes: &[Note], span_s: f64) -> Vec<f64> {
    let raw: Vec<f64> = notes.iter().map(|n| draw(seed, name, n)).collect();
    notes
        .iter()
        .map(|a| {
            let kern: Vec<f64> = notes
                .iter()
                .map(|b| (-0.5 * ((a.t_s - b.t_s) / span_s).powi(2)).exp())
                .collect();
            let num: f64 = kern.iter().zip(&raw).map(|(k, r)| k * r).sum();
            let sq: Vec<f64> = kern.iter().map(|k| k * k).collect();
            num / tutti_numpy::np::np_sum(&sq).sqrt()
        })
        .collect()
}

/// The notes as the player times them (`player.timed`).
pub fn timed(notes: &[Note], h: &Habits, seed: u64) -> Vec<Note> {
    if h.drift == 0.0 || h.onset_drift == 0.0 || notes.is_empty() {
        return notes.to_vec();
    }
    let mut ons: Vec<f64> = notes.iter().map(|n| n.t_s).collect();
    ons.sort_by(|a, b| a.partial_cmp(b).expect("finite"));
    ons.dedup();
    notes
        .iter()
        .map(|n| {
            if let Some(t) = n.own("onset_s") {
                return Note {
                    t_s: t,
                    ..n.clone()
                };
            }
            let i = ons.iter().position(|x| *x == n.t_s).expect("its onset");
            let mut near = Vec::new();
            if i >= 1 {
                near.push(ons[i] - ons[i - 1]);
            }
            if i + 1 < ons.len() {
                near.push(ons[i + 1] - ons[i]);
            }
            let spacing = near.iter().copied().fold(f64::INFINITY, f64::min);
            let spacing = if near.is_empty() { 0.0 } else { spacing };
            let sd = (h.onset_drift * spacing).min(h.onset_drift_max_s);
            Note {
                t_s: n.t_s + h.drift * sd * draw(seed, "onset", n),
                ..n.clone()
            }
        })
        .collect()
}

/// Each note's level re its dynamic (dB): the shading, its draw and the slow wander.
pub fn levels(notes: &[Note], h: &Habits, seed: u64) -> Vec<f64> {
    let mut lv: Vec<f64> = notes.iter().map(|n| n.level_db).collect();
    if h.drift != 0.0 && (h.level_drift_db != 0.0 || h.level_slow_db != 0.0) {
        let s = slow(seed, "level slow", notes, h.slow_drift_s);
        for (i, n) in notes.iter().enumerate() {
            lv[i] += h.drift * (h.level_drift_db * draw(seed, "level", n) + h.level_slow_db * s[i]);
        }
    }
    notes
        .iter()
        .zip(lv)
        .map(|(n, x)| n.own("level_db").unwrap_or(x))
        .collect()
}

fn get(g: &Gesture, name: &str) -> Option<f64> {
    match name {
        "stick_s" => Some(g.stick_s),
        "turn_deg" => Some(g.turn_deg),
        "angle_deg" => Some(g.angle_deg),
        "position" => g.position,
        _ => None,
    }
}

fn set(g: &mut Gesture, name: &str, v: f64) {
    match name {
        "stick_s" => g.stick_s = v,
        "turn_deg" => g.turn_deg = v,
        "angle_deg" => g.angle_deg = v,
        "position" => g.position = Some(v),
        _ => {}
    }
}

/// Gesture `g` at `level_db` re its own, with the drift's values (`player.shaped`).
pub fn shaped(g: &Gesture, label: &str, level_db: f64, factors: &[(usize, f64)]) -> Gesture {
    let mut out = g.clone();
    if level_db != 0.0 {
        let r = 10f64.powf(level_db / 20.0);
        if g.flick {
            out.land_speed_m_s = g.land_speed_m_s * r;
        } else {
            let grip = (g.grip_n * r).clamp(GRIP_MIN_N, GRIP_MAX_N);
            out.grip_n = grip;
            out.slide_m = g.slide_m + SLIDE_PER_N * (grip - g.grip_n);
        }
    }
    for &(k, val) in factors {
        let (name, how, _, lo, hi) = DRIFT[k];
        let base = get(g, name).unwrap_or_else(|| finger::plucking_position(label));
        let v = match how {
            How::Times => base * val,
            How::Plus => base + val,
        };
        set(&mut out, name, v.clamp(lo, hi));
    }
    out
}

/// The note's drawn gestures (`player.drifted`): per `DRIFT` row, the factor or the offset.
pub fn drifted(note: &Note, h: &Habits, seed: u64) -> Vec<(usize, f64)> {
    if h.drift == 0.0 {
        return Vec::new();
    }
    DRIFT
        .iter()
        .enumerate()
        .map(|(k, &(name, how, sd, _, _))| {
            let sd = h
                .drift_sd
                .iter()
                .find(|(n, _)| n == name)
                .map(|(_, v)| *v)
                .unwrap_or(sd);
            let a = h.drift * sd * draw(seed, name, note);
            (k, if how == How::Times { a.exp() } else { a })
        })
        .collect()
}

fn own_set(g: &Gesture, note: &Note) -> Gesture {
    let mut out = g.clone();
    for (k, v) in &note.own {
        if DRIFT.iter().any(|d| d.0 == k) {
            set(&mut out, k, *v);
        }
    }
    out
}

/// The placing for a string played again `gap_s` after its last release (`player.plan_repeat`).
#[allow(clippy::too_many_arguments)]
fn plan_repeat(
    m: &Modes,
    gap_s: f64,
    prev: &Window,
    gestures: &[Gesture],
    windows: &[f64],
    h: &Habits,
    tol_m: f64,
    levels: &mut Levels,
) -> Option<(Gesture, &'static str)> {
    let wd = m.omega_d();
    let pad = Pad::default();
    let top = max_firm(m, &pad);
    let mut firms = Vec::new();
    let mut f = 1.0;
    loop {
        firms.push(f);
        if f >= top {
            break;
        }
        f = (2.0 * f).min(top);
    }
    for (tier, ring_min) in [
        ("ring", h.ring_min_frac * gap_s),
        ("handover", h.handover_ring_s),
    ] {
        let mut q = [Vec::new(), Vec::new()];
        let mut v = [Vec::new(), Vec::new()];
        for p in 0..2 {
            for j in 0..m.len() {
                let lam = c64::new(-m.sigma[j], wd[j]);
                let z0 = c64::new(
                    prev.q[p][j],
                    -(prev.v[p][j] + m.sigma[j] * prev.q[p][j]) / wd[j],
                );
                let z = z0 * (lam * ring_min).exp();
                q[p].push(z.re);
                v[p].push((lam * z).re);
            }
        }
        for &firm in &firms {
            for (gest, win) in gestures.iter().zip(windows) {
                let avail = gap_s - ring_min - win;
                if avail < h.place_min_s {
                    continue;
                }
                let gf = Gesture {
                    place_firm: firm,
                    ..gest.clone()
                };
                if let Some(t_set) = settle_time(m, &q, &v, &gf, &pad, avail, tol_m, levels) {
                    return Some((
                        Gesture {
                            place_s: t_set.max(h.place_min_s),
                            ..gf
                        },
                        tier,
                    ));
                }
            }
        }
    }
    None
}

fn key(lab: usize, g: &Gesture) -> String {
    format!("{lab} {}", serde_json::to_string(g).expect("a gesture"))
}

/// The strings' modes and the gestures' windows from rest, built once (`player._Strings`).
struct Strings<'a> {
    harp: &'a Harp,
    tuning: Tuning,
    fs: f64,
    modes: HashMap<usize, Modes>,
    windows: HashMap<String, Window>,
    quick: HashMap<String, Gesture>,
    flicks: HashMap<String, Gesture>,
    levels: Levels,
}

impl Strings<'_> {
    fn m(&mut self, s: usize) -> &Modes {
        let (harp, tuning) = (self.harp, &self.tuning);
        self.modes
            .entry(s)
            .or_insert_with(|| tuning.string(harp, s).modes(&harp.air, F_MAX_HZ))
    }

    fn pad(g: &Gesture) -> Pad {
        if g.flick { Pad::soft() } else { Pad::default() }
    }

    fn solo(&mut self, s: usize, g: &Gesture) -> Result<&Window, String> {
        let k = key(s, g);
        if !self.windows.contains_key(&k) {
            let fs = self.fs;
            self.m(s);
            let m = &self.modes[&s];
            let w = finger::play(
                m,
                g,
                &Strings::pad(g),
                None,
                None,
                fs,
                1.5,
                &mut self.levels,
            )?;
            self.windows.insert(k.clone(), w);
        }
        Ok(&self.windows[&k])
    }

    fn window(&mut self, s: usize, g: &Gesture) -> Result<f64, String> {
        Ok(self.solo(s, g)?.seconds())
    }

    fn energy(&mut self, s: usize, g: &Gesture, pad: &Pad, max_s: f64) -> Result<f64, String> {
        self.m(s);
        let m = &self.modes[&s];
        Ok(finger::play(m, g, pad, None, None, 48_000.0, max_s, &mut self.levels)?.energy_j)
    }

    /// `finger.quick_gesture`: the quick pull, its grip bisected to keep `g`'s release energy.
    fn quick_of(&mut self, s: usize, g: &Gesture) -> Result<Gesture, String> {
        let k = key(s, g);
        if let Some(x) = self.quick.get(&k) {
            return Ok(x.clone());
        }
        let pad = Pad::default();
        let e0 = self.energy(s, g, &pad, 1.5)?;
        let at = |grip: f64| Gesture {
            grip_n: grip,
            slide_m: 0.4e-3 + 0.133e-3 * (grip - 2.0),
            ..finger::quick(g)
        };
        let (mut lo, mut hi) = (0.2, g.grip_n);
        for _ in 0..14 {
            let mid = 0.5 * (lo + hi);
            if self.energy(s, &at(mid), &pad, 1.5)? > e0 {
                hi = mid;
            } else {
                lo = mid;
            }
        }
        let out = at(0.5 * (lo + hi));
        self.quick.insert(k, out.clone());
        Ok(out)
    }

    /// `finger.flick_gesture`: a flick with the soft pad at the speed that releases `g`'s energy.
    fn flick_of(&mut self, s: usize, g: &Gesture) -> Result<Gesture, String> {
        let k = key(s, g);
        if let Some(x) = self.flicks.get(&k) {
            return Ok(x.clone());
        }
        let e0 = self.energy(s, g, &Pad::default(), 1.5)?;
        let soft = Pad::soft();
        let (mut lo, mut hi) = (0.05, 3.0);
        for _ in 0..16 {
            let mid = 0.5 * (lo + hi);
            let e = self
                .energy(s, &finger::flicked(g, mid), &soft, 0.5)
                .unwrap_or(0.0);
            if e > e0 {
                hi = mid;
            } else {
                lo = mid;
            }
        }
        let out = finger::flicked(g, 0.5 * (lo + hi));
        self.flicks.insert(k, out.clone());
        Ok(out)
    }
}

/// `int(label)` of a string by index (labels "00", "0", "1", ...).
fn label_number(harp: &Harp, s: usize) -> i64 {
    harp.strings[s].label.parse().expect("a numeric label")
}

/// The player's gestures for `notes` on the harp tuned `tuning` (its pedals set at the start),
/// with the pedal changes `pedals` at the notes' written times (`player.plan`).
pub fn plan(
    harp: &Harp,
    notes: &[Note],
    tuning: &Tuning,
    h: &Habits,
    seed: u64,
    fs: f64,
    pedals: &[PedalAt],
) -> Result<Plan, String> {
    let mut changes = pedals.to_vec();
    changes.sort_by(|a, b| a.t_s.partial_cmp(&b.t_s).expect("finite"));
    // the tuning after the first k changes, and its strings by pitch
    let mut tunings = vec![tuning.clone()];
    for x in &changes {
        let t = tunings
            .last()
            .expect("a tuning")
            .with_pedal(harp, &x.letter, x.notch)?;
        tunings.push(t);
    }
    let at = |t_s: f64| changes.iter().filter(|x| x.t_s <= t_s).count();
    let by_pitch: Vec<HashMap<i64, usize>> = tunings
        .iter()
        .map(|tu| {
            (0..harp.strings.len())
                .map(|s| (tu.midi(harp, s), s))
                .collect()
        })
        .collect();
    let mut missing: Vec<i64> = notes
        .iter()
        .filter(|n| !by_pitch[at(n.t_s)].contains_key(&n.midi))
        .map(|n| n.midi)
        .collect();
    missing.sort_unstable();
    missing.dedup();
    if !missing.is_empty() {
        return Err(format!(
            "no string plays MIDI {missing:?} in the pedal setting of its time"
        ));
    }
    let mut written = notes.to_vec();
    written.sort_by(|a, b| {
        a.t_s
            .partial_cmp(&b.t_s)
            .expect("finite")
            .then(a.midi.cmp(&b.midi))
            .then(a.hand.cmp(&b.hand))
    });
    let lv = levels(&written, h, seed);
    let tm = timed(&written, h, seed);
    let mut played: Vec<usize> = (0..written.len()).collect();
    played.sort_by(|&a, &b| {
        tm[a]
            .t_s
            .partial_cmp(&tm[b].t_s)
            .expect("finite")
            .then(tm[a].midi.cmp(&tm[b].midi))
    });
    let mut sts: Vec<Strings> = tunings
        .iter()
        .map(|tu| Strings {
            harp,
            tuning: tu.clone(),
            fs,
            modes: HashMap::new(),
            windows: HashMap::new(),
            quick: HashMap::new(),
            flicks: HashMap::new(),
            levels: Levels::default(),
        })
        .collect();
    // (the played time, the string, the gesture, its tuning's index, the written time)
    let mut chosen: Vec<(f64, usize, Gesture, usize, f64)> = Vec::new();
    let mut records: Vec<Record> = Vec::new();
    let mut merged = Vec::new();
    let mut last: HashMap<usize, (f64, Gesture)> = HashMap::new();
    for &i in &played {
        let (n, w) = (&tm[i], &written[i]);
        let k = at(w.t_s);
        let st = &mut sts[k];
        let s = by_pitch[k][&n.midi];
        let lab = harp.strings[s].label.clone();
        let t = n.t_s;
        let base = finger::dynamic(&n.dyn_)?;
        let fac = drifted(w, h, seed);
        let made = |g: &Gesture| own_set(&shaped(g, &lab, lv[i], &fac), w);
        let mut g = made(&base);
        let mut tier = "";
        let mut ring: Option<f64> = None;
        let num = label_number(harp, s);
        if last.contains_key(&s) && h.repluck == "flick" && num <= h.flick_lowest {
            g = made(&st.flick_of(s, &base)?);
            tier = "flick";
            ring = Some(t - last[&s].0 - st.window(s, &g)?);
        } else if let Some((t_prev, g_prev)) = last.get(&s).cloned() {
            let gap = t - t_prev;
            let prev = st
                .solo(
                    s,
                    &Gesture {
                        place_s: 0.0,
                        ..g_prev
                    },
                )?
                .clone();
            let disp = st.solo(s, &g)?.displacement_m;
            let tol = LAND_TOL_M.max(LAND_TOL_FRAC * disp);
            let quick = made(&st.quick_of(s, &base)?);
            let placed: Vec<Gesture> = [g.clone(), quick]
                .into_iter()
                .map(|x| Gesture { gap_m: tol, ..x })
                .collect();
            let wins = placed
                .iter()
                .map(|x| st.window(s, x))
                .collect::<Result<Vec<_>, _>>()?;
            st.m(s);
            let m = st.modes[&s].clone();
            let mut got = plan_repeat(&m, gap, &prev, &placed, &wins, h, tol, &mut st.levels);
            if got.as_ref().is_none_or(|x| x.1 == "handover") && num <= h.flick_lowest {
                got = Some((made(&st.flick_of(s, &base)?), "flick"));
            }
            let Some((gg, tt)) = got else {
                merged.push(Merged {
                    t_s: round_to(t, 4),
                    midi: n.midi,
                    string: lab.clone(),
                    gap_ms: round_to(gap * 1e3, 1),
                });
                continue;
            };
            g = gg;
            tier = tt;
            ring = Some(gap - st.window(s, &g)?);
        }
        last.insert(s, (t, g.clone()));
        chosen.push((t, s, g.clone(), k, w.t_s));
        records.push(Record {
            t_s: round_to(t, 4),
            written_s: round_to(w.t_s, 4),
            midi: n.midi,
            string: lab.clone(),
            hand: n.hand.clone(),
            level_db: round_to(lv[i], 2),
            place_ms: round_to(g.place_s * 1e3, 1),
            place_firm: round_to(g.place_firm, 2),
            ring_ms: ring.map(|r| round_to(r * 1e3, 1)),
            tier: tier.into(),
            stick_ms: round_int(g.stick_s * 1e3) as f64,
            grip_n: round_to(g.grip_n, 2),
            turn_deg: round_to(g.turn_deg, 1),
            angle_deg: round_to(g.angle_deg, 1),
            position: g.position.map(|p| round_to(p, 4)),
            flick_m_s: g.flick.then(|| round_to(g.land_speed_m_s, 3)),
        });
    }
    if chosen.is_empty() {
        return Ok(Plan {
            events: Vec::new(),
            notes: Vec::new(),
            merged,
            seconds: 0.0,
            lead_s: 0.0,
            pedals: Vec::new(),
            pedal_events: Vec::new(),
        });
    }
    let mut widest = f64::NEG_INFINITY;
    for (_, s, g, k, _) in &chosen {
        widest = widest.max(sts[*k].window(*s, g)?);
    }
    let lead = LEAD_S + widest;
    let mut events = Vec::with_capacity(chosen.len());
    for (t, s, g, k, _) in &chosen {
        events.push(FingerAt {
            t_s: lead + t - sts[*k].window(*s, g)?,
            string: *s,
            gesture: g.clone(),
            pad: Strings::pad(g),
        });
    }
    // each change at its written time, kept clear of the fingers on its letter
    let mut pedal_events = Vec::with_capacity(changes.len());
    let mut pedal_records = Vec::with_capacity(changes.len());
    for x in &changes {
        let mut lo = f64::NEG_INFINITY;
        let mut hi = f64::INFINITY;
        for (t, s, g, k, wt) in &chosen {
            if Tuning::letter_name(harp, *s) != x.letter {
                continue;
            }
            if *wt < x.t_s {
                lo = lo.max(*t);
            } else {
                hi = hi.min(t - sts[*k].window(*s, g)?);
            }
        }
        let (lo, hi) = (lo + PEDAL_CLEAR_S, hi - PEDAL_CLEAR_S);
        if lo > hi {
            return Err(format!(
                "pedal {} to {} at {} s: its letter's fingers leave it no time ({:.3} s to {:.3} s)",
                x.letter,
                x.notch,
                x.t_s,
                lo - PEDAL_CLEAR_S,
                hi + PEDAL_CLEAR_S
            ));
        }
        let t_p = x.t_s.max(lo).min(hi).max(-lead);
        pedal_events.push(PedalAt {
            t_s: lead + t_p,
            letter: x.letter.clone(),
            notch: x.notch,
        });
        pedal_records.push(PedalRecord {
            t_s: round_to(lead + t_p, 4),
            written_s: round_to(x.t_s, 4),
            letter: x.letter.clone(),
            notch: x.notch,
        });
    }
    for x in &mut records {
        x.t_s = round_to(x.t_s + lead, 4);
    }
    let seconds = records
        .iter()
        .map(|x| x.t_s)
        .fold(f64::NEG_INFINITY, f64::max)
        + TAIL_S;
    Ok(Plan {
        events,
        notes: records,
        merged,
        seconds,
        lead_s: lead,
        pedals: pedal_records,
        pedal_events,
    })
}
