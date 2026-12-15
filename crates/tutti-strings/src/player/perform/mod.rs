//! `player.perform`: key events -> the bow's and the left hand's controls, as Python plays them,
//! and the instrument wrapper's after-steps (`<instrument>.perform_plan`: the force leaned by
//! dynamic, the bass's extension). `perform`'s closures are [`Performer`]'s methods: the left hand
//! ([`left`]), the bow ([`bow`]), the plucking hand ([`pluck`]); its `state` dict is the struct's
//! fields. Checked against `player.perform` / `<instrument>.perform_plan` by
//! `tests/strings/test_strings_rust_player.py`. The separate strokes (spiccato, ricochet, the
//! bowed tremolo) are [`super::strokes`]'s, written over the bow's tracks as `perform` does.

mod after;
mod bow;
mod left;
mod pluck;

use super::dynamics::stop_m;
use super::hand::Place;
use super::npy::{cpow, fkey, maximum, minimum, py_round, round_int};
use super::profile::{PlayerProfile, StringForce};
use super::shapes::{NoteShape, shape_samples, shape_track, shapes_at};
use super::strokes::{Bounce, StrokeNote};
use super::track::{Shape, Track};
use crate::random::{Generator, player_rng};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeSet, HashMap, HashSet};

/// A key event (`tutti.woodwind.air.Event`).
#[derive(Clone, Copy, Debug, Deserialize)]
pub struct Event {
    pub t_s: f64,
    pub midi: i32,
    pub on: bool,
    pub vel: f64,
}

/// A trill: (t0, t1, the auxiliary's MIDI note, notes a second or None, the Baroque "upper").
#[derive(Clone, Copy, Debug, Deserialize)]
pub struct Trill {
    pub t0: f64,
    pub t1: f64,
    pub aux: i32,
    pub rate: Option<f64>,
    #[serde(default)]
    pub upper: bool,
}

fn one() -> i32 {
    1
}

/// `perform`'s arguments (a take), as `<instrument>.perform_plan` receives them. Spans left empty
/// are Python's None.
#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Request {
    pub events: Vec<Event>,
    pub seconds: f64,
    #[serde(default = "seed_one")]
    pub seed: u64,
    #[serde(default)]
    pub ideal: bool,
    /// the vibrato (default: on through the instrument's `perform_plan`, off in `player.perform`)
    #[serde(default)]
    pub vibrato: Option<bool>,
    /// the bow's wander and each note's intonation (the same defaults)
    #[serde(default)]
    pub natural: Option<bool>,
    /// (string, offset, x from the bridge): a tuned table of stops
    #[serde(default)]
    pub stops: Vec<(i32, i32, f64)>,
    #[serde(default)]
    pub only_string: Option<i32>,
    #[serde(default)]
    pub strokes: Vec<(f64, f64)>,
    #[serde(default)]
    pub force_scale: Option<[f64; 4]>,
    #[serde(default = "one")]
    pub position: i32,
    #[serde(default)]
    pub pizz: Vec<(f64, f64)>,
    #[serde(default)]
    pub lh_pizz: Vec<(f64, f64)>,
    #[serde(default)]
    pub battuto: Vec<(f64, f64)>,
    #[serde(default)]
    pub snap: Vec<(f64, f64)>,
    #[serde(default)]
    pub tratto: Vec<(f64, f64)>,
    #[serde(default)]
    pub hgliss: Vec<(f64, f64, i32, i32)>,
    #[serde(default)]
    pub tensions_n: Option<[f64; 4]>,
    #[serde(default)]
    pub pad_k_n_m: Option<f64>,
    #[serde(default)]
    pub tremolo: Vec<(f64, f64, Option<f64>)>,
    #[serde(default)]
    pub trills: Vec<Trill>,
    #[serde(default)]
    pub articulations: Vec<(f64, f64, String)>,
    #[serde(default)]
    pub chords: Vec<(f64, f64, Vec<i32>)>,
    /// (onset, rate Hz, cents, rise s, end s or None)
    #[serde(default)]
    pub vibrato_notes: Vec<(f64, f64, f64, f64, Option<f64>)>,
    #[serde(default)]
    pub fingering: Vec<(f64, i32, Place)>,
    #[serde(default)]
    pub slides: Vec<f64>,
    #[serde(default)]
    pub bow_dirs: Vec<(f64, i32)>,
    #[serde(default)]
    pub gliss: Vec<(f64, f64)>,
    /// (onset, attack_x): a note's factor on its start's acceleration (`perform(gestures=)`)
    #[serde(default)]
    pub gestures: Vec<(f64, f64)>,
    /// (onset, start_x): a note's own weight at a start from rest, the start's force over
    /// the note's (`perform(starts=)`)
    #[serde(default)]
    pub starts: Vec<(f64, f64)>,
    /// (onset, landing_x): a bowed note's factor on its fingers' landing time
    /// (`perform(landings=)`)
    #[serde(default)]
    pub landings: Vec<(f64, f64)>,
    /// what moves inside a note, each (onset, end, [(share, x)]) per shaped note
    /// (`perform`'s shapes; [`super::shapes`]): the vibrato's depth against the hand's own
    #[serde(default)]
    pub vibrato_shapes: Vec<NoteShape>,
    /// a factor on the vibrato's rate
    #[serde(default)]
    pub vibrato_rate_shapes: Vec<NoteShape>,
    /// the bow's place: -1 sul ponticello, 0 the note's own, 1 sul tasto
    #[serde(default)]
    pub bow_place_shapes: Vec<NoteShape>,
    /// the bow's pressure against its speed: -1 flautando's, 0 the note's own, 1 pressed
    #[serde(default)]
    pub bow_press_shapes: Vec<NoteShape>,
    /// a factor on a bowed tremolo's stroke rate
    #[serde(default)]
    pub tremolo_rate_shapes: Vec<NoteShape>,
    /// each string's length (default: the instrument's, as its `perform_plan` passes them)
    #[serde(default)]
    pub lengths_m: Option<[f64; 4]>,
    /// the instrument's after-steps (`<instrument>.perform_plan`); false: `player.perform` alone
    #[serde(default = "yes")]
    pub wrapper: bool,
}

fn seed_one() -> u64 {
    1
}

fn yes() -> bool {
    true
}

impl Request {
    /// The bow's wander and the intonation: as asked, else on through the wrapper.
    pub fn natural(&self) -> bool {
        self.natural.unwrap_or(self.wrapper)
    }

    /// The vibrato: as asked, else on through the wrapper.
    pub fn vibrato(&self) -> bool {
        self.vibrato.unwrap_or(self.wrapper)
    }
}

/// What the player did (`player.Plan`).
#[derive(Clone, Debug, Default, Serialize)]
pub struct Plan {
    /// (t, midi, place, legato)
    pub notes: Vec<(f64, i32, Place, bool)>,
    /// (t, the chord's places low to high)
    pub chords: Vec<(f64, Vec<Place>)>,
    /// onset -> the expressive slide's start, in insertion order
    pub slides: Vec<(f64, f64)>,
    /// each ricochet throw's figures
    pub bounces: Vec<Bounce>,
}

/// The plucking hand's controls (`Controls.pluck_*`), columns of n.
#[derive(Clone, Debug)]
pub struct PluckControls {
    pub string: Vec<Vec<f64>>,
    pub x_m: Vec<Vec<f64>>,
    pub y_m: Vec<Vec<f64>>,
    pub press: Vec<Vec<f64>>,
    pub release_n: Vec<Vec<f64>>,
    pub angle: Option<Vec<Vec<f64>>>,
}

/// `perform`'s `Controls` and `Plan`. Per-finger values as columns of n samples.
#[derive(Clone, Debug)]
pub struct Performance {
    pub n: usize,
    pub bow_v_m_s: Vec<f64>,
    /// (n, 4) row-major
    pub bow_force_n: Vec<f64>,
    pub bow_x_m: Vec<f64>,
    pub finger_string: Vec<Vec<f64>>,
    pub finger_x_m: Vec<Vec<f64>>,
    pub finger_press: Vec<Vec<f64>>,
    pub noise: Vec<f64>,
    /// (n, points) row-major
    pub rosin: Option<Vec<f64>>,
    pub pluck: Option<PluckControls>,
    /// (sample, string, x from the bridge, the stick's speed)
    pub strikes: Vec<(i64, i32, f64, f64)>,
    /// spiccato's hairs landing one by one (`SPICC_ROLL`; `Controls.bow_contact`)
    pub bow_contact: Option<Vec<f64>>,
    /// (sample, string, factor): spiccato's landing study (`SPICC_LAND_SCALE`)
    pub state_scale: Option<Vec<(i64, i32, f64)>>,
    pub plan: Plan,
}

/// A ricochet group: its stroke's span (None: no slur) and its notes.
type StrokeGroup = (Option<(f64, f64)>, Vec<StrokeNote>);

/// `within(t, spans)`.
fn within(t: f64, spans: &[(f64, f64)]) -> bool {
    spans.iter().any(|&(a, b)| a - 1e-6 <= t && t < b - 1e-6)
}

/// `perform`'s locals and its `state` dict.
pub(crate) struct Performer<'a> {
    pub(crate) p: &'a PlayerProfile,
    pub(crate) r: &'a Request,
    pub(crate) n: usize,
    pub(crate) fs: f64,
    pub(crate) lengths: [f64; 4],
    pub(crate) tensions: [f64; 4],
    pub(crate) pad_k: f64,
    pub(crate) stops: HashMap<(i32, i32), f64>,
    pub(crate) planned: HashMap<(u64, i32), Place>,
    pub(crate) dir_at: HashMap<u64, f64>,
    pub(crate) attack_x_at: HashMap<u64, f64>,
    pub(crate) start_x_at: HashMap<u64, f64>,
    pub(crate) landing_x_at: HashMap<u64, f64>,
    /// the factor on the landings of the note being placed (`state["landing_x"]`)
    pub(crate) landing_x: f64,
    pub(crate) slide_at: HashSet<u64>,
    pub(crate) slide_len: HashMap<u64, f64>,
    pub(crate) g: Generator,
    pub(crate) bias: Vec<f64>,
    pub(crate) n_slots: usize,
    pub(crate) f_string: Vec<Track>,
    pub(crate) f_x: Vec<Track>,
    pub(crate) f_press: Vec<Track>,
    pub(crate) speed: Track,
    pub(crate) force: Track,
    pub(crate) tilt: Track,
    pub(crate) note_ons: Vec<f64>,
    pub(crate) note_off_at: HashMap<u64, f64>,
    pub(crate) beta: Track,
    pub(crate) x_place: Track,
    pub(crate) x_share: Track,
    pub(crate) vel_track: Track,
    pub(crate) speaking: Track,
    pub(crate) plan: Plan,
    pub(crate) strikes: Vec<(i64, i32, f64, f64)>,
    pub(crate) pk_string: Vec<Track>,
    pub(crate) pk_x: Vec<Track>,
    pub(crate) pk_y: Vec<Track>,
    pub(crate) pk_press: Vec<Track>,
    pub(crate) pk_release: Vec<Track>,
    pub(crate) pk_angle: Vec<Track>,
    pub(crate) g_int: Generator,
    pub(crate) note_cents: f64,
    pub(crate) finger_at: Vec<(i32, f64, bool)>,
    pub(crate) touching: BTreeSet<usize>,
    pub(crate) slide_press: f64,
    // the `state` dict
    pub(crate) dir: f64,
    pub(crate) used: f64,
    pub(crate) st_t: f64,
    pub(crate) st_speed: f64,
    pub(crate) place: Option<Place>,
    pub(crate) base: i32,
    pub(crate) vel_speed: HashMap<u64, f64>,
    pub(crate) chord_force: f64,
    pub(crate) chord_t: Option<f64>,
    pub(crate) sounding_places: Option<Vec<Place>>,
    pub(crate) flat_of: usize,
    pub(crate) released: Option<f64>,
    pub(crate) hand_damped: bool,
    pub(crate) pizz: bool,
    pub(crate) pizz_t: f64,
    pub(crate) battuto: bool,
    // the loop's
    pub(crate) sounding: bool,
    pub(crate) vib_env: Track,
    pub(crate) vib_rate: Option<Track>,
    pub(crate) vib_cents: Option<Track>,
    pub(crate) vib_end: HashMap<u64, Option<f64>>,
    /// the shaped notes by onset, as indices into the request's lists (`_shapes_at`)
    pub(crate) vib_shape_at: HashMap<u64, usize>,
    pub(crate) place_shape_at: HashMap<u64, usize>,
    pub(crate) press_shape_at: HashMap<u64, usize>,
    pub(crate) trem_shape_at: HashMap<u64, usize>,
    pub(crate) last_place: Option<Place>,
    pub(crate) last_on: Option<f64>,
    pub(crate) slid: Vec<(f64, f64)>,
    /// the spiccato and ricochet notes (t0, t1, velocity, string)
    pub(crate) spicc: Vec<StrokeNote>,
    pub(crate) ric: Vec<StrokeNote>,
    /// a stop outside the frozen correction table (reported at the end)
    pub(crate) err: Option<String>,
    /// `dynamic is not None`
    pub(crate) has_dynamic: bool,
}

/// Refuses a take with no samples, or a note's attack_x, start_x or landing_x not above 0.
fn refuse(_p: &PlayerProfile, r: &Request) -> Result<(), String> {
    if r.events.is_empty() && r.seconds <= 0.0 {
        return Err("perform: no samples".into());
    }
    if r.gestures.iter().any(|&(_, x)| x.is_nan() || x <= 0.0) {
        return Err("an attack_x must be above 0".into());
    }
    if r.starts.iter().any(|&(_, x)| x.is_nan() || x <= 0.0) {
        return Err("a start_x must be above 0".into());
    }
    if r.landings.iter().any(|&(_, x)| x.is_nan() || x <= 0.0) {
        return Err("a landing_x must be above 0".into());
    }
    let inf = f64::INFINITY;
    shapes_at(&r.vibrato_shapes, "vibrato_shapes", 0.0, inf, false)?;
    shapes_at(
        &r.vibrato_rate_shapes,
        "vibrato_rate_shapes",
        0.0,
        inf,
        true,
    )?;
    shapes_at(&r.bow_place_shapes, "bow_place_shapes", -1.0, 1.0, false)?;
    shapes_at(&r.bow_press_shapes, "bow_press_shapes", -1.0, 1.0, false)?;
    shapes_at(
        &r.tremolo_rate_shapes,
        "tremolo_rate_shapes",
        0.0,
        inf,
        true,
    )?;
    Ok(())
}

/// The shapes of one kind by onset (refused before where they say nothing: [`refuse`]).
fn by_onset(shapes: &[NoteShape]) -> HashMap<u64, usize> {
    shapes_at(shapes, "shapes", f64::NEG_INFINITY, f64::INFINITY, false).unwrap_or_default()
}

/// `<instrument>.perform_plan(events, seconds, ...)` (or `player.perform` alone with
/// `wrapper: false`).
pub fn perform(
    p: &PlayerProfile,
    r: &Request,
    dynamic: Option<&[f64]>,
) -> Result<Performance, String> {
    refuse(p, r)?;
    let mut r = r.clone();
    let by_dynamic = r.wrapper && r.force_scale.is_none() && p.wrapper.force_by_dynamic.is_some();
    if r.wrapper {
        if r.tensions_n.is_none() {
            r.tensions_n = Some(p.strings.tensions_n);
        }
        if r.pad_k_n_m.is_none() {
            r.pad_k_n_m = Some(p.strings.pad_k_n_m);
        }
        if r.force_scale.is_none() {
            r.force_scale = p.wrapper.force_scale;
        }
    }
    let mut perf = Performer::new(p, &r, dynamic.is_some()).play(dynamic)?;
    if by_dynamic && let Some(fd) = &p.wrapper.force_by_dynamic {
        after::force_by_dynamic(fd, &mut perf);
    }
    if r.wrapper
        && let Some(gate) = &p.wrapper.gate
    {
        after::gate(gate, p.fs, &mut perf);
    }
    Ok(perf)
}

impl<'a> Performer<'a> {
    fn new(p: &'a PlayerProfile, r: &'a Request, has_dynamic: bool) -> Self {
        let c = &p.constants;
        let fs = p.fs;
        let n = round_int(r.seconds * fs).max(0) as usize;
        let lengths = r.lengths_m.unwrap_or(p.strings.lengths_m);
        let mut g = player_rng(r.seed, "violin fingers");
        let bias = g
            .uniforms(0.0, c.finger_bias_s, c.n_fingers)
            .expect("FINGER_BIAS_S >= 0");
        let n_slots = c.n_fingers + usize::from(!r.chords.is_empty());
        let tracks = |k: usize, v: f64| (0..k).map(|_| Track::new(n, v, fs)).collect::<Vec<_>>();
        let mut note_ons: Vec<f64> = Vec::new();
        for e in r.events.iter().filter(|e| e.on) {
            let t = py_round(e.t_s, 9);
            if !note_ons.contains(&t) {
                note_ons.push(t);
            }
        }
        note_ons.sort_by(|a, b| a.partial_cmp(b).expect("finite onsets"));
        let mut vib_rate = None;
        let mut vib_cents = None;
        let mut vib_end = HashMap::new();
        if !r.vibrato_notes.is_empty() {
            let mut vr = Track::new(n, c.vibrato_hz, fs);
            let mut vc = Track::new(n, c.vibrato_cents, fs);
            let mut vn = r.vibrato_notes.clone();
            vn.sort_by(|a, b| {
                (a.0, a.1, a.2, a.3)
                    .partial_cmp(&(b.0, b.1, b.2, b.3))
                    .expect("finite vibrato notes")
            });
            for (t0, rate, cents, _rise, end) in vn {
                vr.set_from(t0, rate);
                vc.set_from(t0, cents);
                vib_end.insert(fkey(py_round(t0, 4)), end);
            }
            vib_rate = Some(vr);
            vib_cents = Some(vc);
        }
        Self {
            p,
            r,
            n,
            fs,
            lengths,
            tensions: r.tensions_n.unwrap_or(p.strings.tensions_n),
            pad_k: r.pad_k_n_m.unwrap_or(1.5e3),
            stops: r.stops.iter().map(|&(s, o, x)| ((s, o), x)).collect(),
            planned: r
                .fingering
                .iter()
                .map(|&(t, m, q)| ((fkey(py_round(t, 6)), m), q))
                .collect(),
            dir_at: r
                .bow_dirs
                .iter()
                .map(|&(t, d)| (fkey(py_round(t, 6)), d as f64))
                .collect(),
            attack_x_at: r
                .gestures
                .iter()
                .map(|&(t, x)| (fkey(py_round(t, 6)), x))
                .collect(),
            start_x_at: r
                .starts
                .iter()
                .map(|&(t, x)| (fkey(py_round(t, 6)), x))
                .collect(),
            landing_x_at: r
                .landings
                .iter()
                .map(|&(t, x)| (fkey(py_round(t, 6)), x))
                .collect(),
            landing_x: 1.0,
            slide_at: r.slides.iter().map(|&t| fkey(py_round(t, 6))).collect(),
            slide_len: r
                .gliss
                .iter()
                .map(|&(t, iv)| {
                    (
                        fkey(py_round(t, 6)),
                        c.gliss_s0 + c.gliss_s_per_semitone * iv.abs(),
                    )
                })
                .collect(),
            g,
            bias,
            n_slots,
            f_string: tracks(n_slots, -1.0),
            f_x: tracks(n_slots, 0.0),
            f_press: tracks(n_slots, 0.0),
            speed: Track::new(n, 0.0, fs),
            force: Track::new(n, 0.0, fs),
            tilt: Track::new(n, 0.0, fs),
            note_ons,
            note_off_at: HashMap::new(),
            beta: Track::new(n, 1.0 / 9.0, fs),
            x_place: Track::new(n, 0.0, fs),
            x_share: Track::new(n, 0.0, fs),
            vel_track: Track::new(n, 0.0, fs),
            speaking: Track::new(n, lengths[0], fs),
            plan: Plan::default(),
            strikes: Vec::new(),
            pk_string: tracks(3, -1.0),
            pk_x: tracks(3, c.pizz_x_m),
            pk_y: tracks(3, 0.0),
            pk_press: tracks(3, 0.0),
            pk_release: tracks(3, f64::INFINITY),
            pk_angle: tracks(3, 0.0),
            g_int: player_rng(r.seed, "violin intonation"),
            note_cents: 0.0,
            finger_at: vec![(-1, 0.0, false); n_slots],
            touching: BTreeSet::new(),
            slide_press: c.slide_press,
            dir: 1.0,
            used: 0.0,
            st_t: 0.0,
            st_speed: 0.0,
            place: None,
            base: r.position,
            vel_speed: HashMap::new(),
            chord_force: 1.0,
            chord_t: None,
            sounding_places: None,
            flat_of: 0,
            released: None,
            hand_damped: false,
            pizz: false,
            pizz_t: 0.0,
            battuto: false,
            sounding: false,
            vib_env: Track::new(n, 0.0, fs),
            vib_rate,
            vib_cents,
            vib_end,
            vib_shape_at: by_onset(&r.vibrato_shapes),
            place_shape_at: by_onset(&r.bow_place_shapes),
            press_shape_at: by_onset(&r.bow_press_shapes),
            trem_shape_at: by_onset(&r.tremolo_rate_shapes),
            last_place: None,
            last_on: None,
            slid: Vec::new(),
            spicc: Vec::new(),
            ric: Vec::new(),
            err: None,
            has_dynamic,
        }
    }

    pub(crate) fn within(&self, t: f64, spans: &[(f64, f64)]) -> bool {
        within(t, spans)
    }

    /// `is_pizz(t)`.
    pub(crate) fn is_pizz(&self, t: f64) -> bool {
        let r = self.r;
        within(t, &r.pizz) || within(t, &r.lh_pizz) || within(t, &r.battuto) || within(t, &r.snap)
    }

    /// The open or stopped length a pluck or a strike takes (`x_of(p) if p.finger else stop_m`).
    pub(crate) fn length_of(&mut self, q: &Place) -> f64 {
        if q.finger != 0 {
            self.x_of(q, false)
        } else {
            stop_m(self.lengths[q.string as usize], q.offset)
        }
    }

    /// `chord_at(t)`.
    fn chord_at(&self, t: f64) -> Option<(f64, f64, Vec<i32>)> {
        self.r
            .chords
            .iter()
            .find(|c| (c.0 - t).abs() < 1e-6)
            .cloned()
    }

    /// The event loop and the assembly into controls.
    fn play(mut self, dynamic: Option<&[f64]>) -> Result<Performance, String> {
        let c = &self.p.constants;
        let r = self.r;
        let n = self.n;
        if n == 0 {
            return Err("perform: no samples".into());
        }
        let mut events = r.events.clone();
        // sorted by (t, on): a release before a press at the same time; stable
        events.sort_by(|a, b| {
            a.t_s
                .partial_cmp(&b.t_s)
                .expect("finite event times")
                .then(a.on.cmp(&b.on))
        });
        let mut presses: HashMap<i32, i32> = HashMap::new();
        if c.release_s.is_some() {
            let mut pending: HashMap<i32, Vec<f64>> = HashMap::new();
            for e in &events {
                if e.on {
                    pending.entry(e.midi).or_default().push(e.t_s);
                } else if let Some(q) = pending.get_mut(&e.midi)
                    && !q.is_empty()
                {
                    let t_on = q.remove(0);
                    self.note_off_at.insert(fkey(py_round(t_on, 6)), e.t_s);
                }
            }
        }
        let mut held: Vec<i32> = Vec::new();
        let mut vel_of: HashMap<i32, f64> = HashMap::new();
        for e in &events {
            if !e.on {
                let k = presses.entry(e.midi).or_insert(0);
                *k -= 1;
                if *k > 0 {
                    continue;
                }
            }
            if e.on {
                *presses.entry(e.midi).or_insert(0) += 1;
                vel_of.insert(e.midi, e.vel);
                held.retain(|&h| h != e.midi);
                held.push(e.midi);
                let prev = self.place;
                self.chord_force = 1.0;
                let ch = self.chord_at(e.t_s);
                let mut places = None;
                if let Some(ch) = &ch {
                    if self.chord_t == Some(ch.0) {
                        continue;
                    }
                    self.chord_t = Some(ch.0);
                    places = self
                        .p
                        .chord_places(&ch.2, self.base, self.sounding_places.as_deref());
                }
                if let Some(places) = places {
                    self.chord(e, &places, prev);
                    continue;
                }
                self.note_on(e, prev)?;
            } else {
                let was = held.last().copied();
                held.retain(|&h| h != e.midi);
                if Some(e.midi) != was {
                    continue;
                }
                self.note_off(e, &held, &vel_of);
            }
        }
        // the bowed tremolos (a pizzicato one was plucked above)
        for &(t0, t1, rate) in &r.tremolo {
            if self.is_pizz(t0) {
                continue;
            }
            let shape = self
                .trem_shape_at
                .get(&fkey(py_round(t0, 4)))
                .map(|&k| &r.tremolo_rate_shapes[k]);
            self.p.bowed_tremolo(
                &mut self.speed.a,
                &mut self.force.a,
                &self.vel_track.a,
                t0,
                t1,
                rate,
                shape,
            );
            if c.tremolo_beta != 1.0 {
                // the tremolo's place, farther from the bridge (or nearer)
                let i0 = round_int(t0 * self.fs);
                let i1 = round_int(t1 * self.fs).min(n as i64);
                let len = i1 - i0;
                if len > 0 {
                    let ramp = ((0.02 * self.fs) as i64).min(len.max(1)) as usize;
                    let lin = super::npy::linspace(0.0, 1.0, ramp);
                    let (a, b) = py_slice(i0, i1, n);
                    for (j, x) in self.beta.a[a..b].iter_mut().enumerate() {
                        let w = if j < ramp { lin[j] } else { 1.0 };
                        *x *= 1.0 + (c.tremolo_beta - 1.0) * w;
                    }
                }
            }
        }
        self.assemble(dynamic)
    }

    /// A chord's notes placed together (the loop's chord branch).
    fn chord(&mut self, e: &Event, places: &[Place], prev: Option<Place>) {
        let c = &self.p.constants;
        let top = *places.last().expect("a chord has notes");
        let stopped = places
            .iter()
            .find(|q| q.finger != 0)
            .copied()
            .unwrap_or(top);
        self.base = top.position;
        self.new_note(e.t_s, &stopped);
        self.chord_hand(e.t_s, places, prev);
        self.chord_force = c.chord_force;
        let s_lo = places[0].string;
        self.bow_to(e.t_s, e.vel, s_lo as f64 + 0.5, self.sounding);
        if places.len() > 2 {
            let target = places[places.len() - 1].string as f64 - 0.5;
            self.tilt
                .ramp(e.t_s + c.roll_s, c.roll_cross_s, target, Shape::Cos);
        }
        let mut lengths: Vec<f64> = places.iter().map(|q| self.length_of(q)).collect();
        if c.chord_beta_on == "low" {
            lengths = if places.len() <= 2 {
                lengths[..1].to_vec()
            } else {
                lengths[lengths.len() - 2..lengths.len() - 1].to_vec()
            };
        } else if c.chord_beta_on == "high" {
            lengths = lengths[lengths.len() - 1..].to_vec();
        }
        let logs: Vec<f64> = lengths.iter().map(|l| l.ln()).collect();
        let g = super::npy::mean(&logs).exp();
        self.speaking.set_from(e.t_s, g);
        let midi = c.open_midi[top.string as usize] + top.offset;
        self.plan.notes.push((e.t_s, midi, top, self.sounding));
        self.plan.chords.push((e.t_s, places.to_vec()));
        self.place = Some(top);
        self.sounding_places = Some(places.to_vec());
        self.sounding = true;
    }

    /// A note's press (the loop's single-note branch).
    fn note_on(&mut self, e: &Event, prev: Option<Place>) -> Result<(), String> {
        let c = &self.p.constants;
        let r = self.r;
        let aux: Vec<i32> = r
            .trills
            .iter()
            .filter(|tr| (tr.t0 - e.t_s).abs() < 1e-6)
            .map(|tr| tr.aux)
            .collect();
        let mut only = r.only_string;
        let (kinds, _) = self.articulation_at(e.t_s);
        for k in &kinds {
            if let Some(name) = k.strip_prefix("sul_") {
                let ch = name.chars().next().unwrap_or(' ');
                only = c
                    .string_names
                    .chars()
                    .position(|s| s == ch)
                    .map(|i| i as i32);
                if only.is_none() {
                    return Err(format!("no string {name:?} in {:?}", c.string_names));
                }
            }
        }
        let planned = self
            .planned
            .get(&(fkey(py_round(e.t_s, 6)), e.midi))
            .copied();
        let p = match planned {
            Some(q) => Some(q),
            None if !aux.is_empty() => self.p.choose_trill(e.midi, aux[0], self.base, only),
            None => self.p.choose(e.midi, self.base, only),
        };
        let Some(mut p) = p else {
            return Ok(());
        };
        self.base = p.position;
        self.new_note(e.t_s, &p);
        if self.is_pizz(e.t_s) {
            self.plucked(e, p, prev);
            return Ok(());
        }
        self.pizz = false;
        if let Some(&(_, g1, m0, m1)) = r.hgliss.iter().find(|g| (g.0 - e.t_s).abs() < 1e-3) {
            self.harmonic_gliss(e, g1, m0, m1);
            return Ok(());
        }
        let hkind = kinds.iter().find_map(|k| match k.as_str() {
            "harmonic" => Some("natural"),
            "artificial" => Some("artificial"),
            _ => None,
        });
        if let Some(hk) = hkind
            && let Some((q, seg)) = self.harmonic_hand(e.t_s, e.midi, hk)
        {
            p = q;
            self.base = p.position;
            if p.finger == 0 {
                self.vib_env.set_from(e.t_s, 0.0);
            }
            self.bow_to(e.t_s, e.vel, p.string as f64, self.sounding);
            self.speaking.set_from(e.t_s, seg);
            self.plan.notes.push((e.t_s, e.midi, p, self.sounding));
            self.place = Some(p);
            self.sounding = true;
            return Ok(());
        }
        self.landing_x = self
            .landing_x_at
            .get(&fkey(py_round(e.t_s, 6)))
            .copied()
            .unwrap_or(1.0);
        self.left_hand(e.t_s, &p, prev);
        self.landing_x = 1.0;
        self.last_on = Some(e.t_s);
        self.bow_to(e.t_s, e.vel, p.string as f64, self.sounding);
        let (kinds_now, t_end_now) = self.articulation_at(e.t_s);
        if let Some(t_end) = t_end_now {
            let note = (e.t_s, t_end, e.vel, p.string);
            if kinds_now.iter().any(|k| k == "spiccato") {
                self.spicc.push(note);
            }
            if kinds_now.iter().any(|k| k == "ricochet") {
                self.ric.push(note);
            }
        }
        for tr in &r.trills {
            if (tr.t0 - e.t_s).abs() < 1e-6 {
                let b = self
                    .p
                    .sounding_end(tr.t0, tr.t1, &r.articulations, &r.strokes);
                self.trill(tr.t0, b, tr.aux, tr.rate, &p, tr.upper);
            }
        }
        let len = self.length_of(&p);
        self.speaking.set_from(e.t_s, len);
        self.plan.notes.push((e.t_s, e.midi, p, self.sounding));
        self.damp_released(e.t_s, Some(p));
        self.place = Some(p);
        self.sounding_places = Some(vec![p]);
        self.sounding = true;
        Ok(())
    }

    /// A plucked or struck note (the loop's pizzicato branch).
    fn plucked(&mut self, e: &Event, p: Place, prev: Option<Place>) {
        let c = &self.p.constants;
        let r = self.r;
        let gliss_in = self.pizz
            && !self.battuto
            && self.slide_at.contains(&fkey(py_round(e.t_s, 6)))
            && prev.is_some_and(|q| q.string == p.string);
        let t_pre = super::npy::py_max(e.t_s - c.pizz_stick_s, 0.0);
        if gliss_in {
            let held_on = self.last_on;
            self.last_on = Some(self.pizz_t);
            self.slide_press = c.pizz_gliss_press;
            self.left_hand(e.t_s, &p, prev);
            self.slide_press = c.slide_press;
            self.last_on = held_on;
        } else {
            self.left_hand(t_pre, &p, prev);
        }
        let i_pre = (round_int(t_pre * self.fs).min(self.n as i64 - 1)).max(0) as usize;
        if self.sounding || self.force.a[i_pre..].iter().any(|&f| f > 0.0) {
            self.speed.ramp(t_pre, c.stop_s / 2.0, 0.0, Shape::Cos);
            self.force.ramp(t_pre, c.lift_s, 0.0, Shape::Cos);
        }
        self.sounding = false;
        if within(e.t_s, &r.battuto) {
            let v_st = super::dynamics::lin_interp(e.vel, &c.battuto_speed);
            let length = self.length_of(&p);
            let x_st = super::npy::py_min(c.battuto_x_m, 0.6 * length);
            self.strikes
                .push((round_int(e.t_s * self.fs), p.string, x_st, v_st));
            self.battuto = true;
        } else if gliss_in {
            // the string rings on under the sliding finger
        } else {
            self.pluck(e.t_s, &p, e.vel, false);
            self.battuto = false;
            for &(a, b, rate) in &r.tremolo {
                if (a - e.t_s).abs() < 1e-6 && !within(e.t_s, &r.lh_pizz) {
                    let dt = 1.0 / rate.unwrap_or(c.pizz_tremolo_rate);
                    let mut k = 1;
                    while a + k as f64 * dt < b - 0.5 * dt {
                        self.pluck(a + k as f64 * dt, &p, e.vel, k % 2 == 1);
                        k += 1;
                    }
                }
            }
        }
        self.pizz = true;
        self.pizz_t = e.t_s;
        self.plan.notes.push((e.t_s, e.midi, p, false));
        self.place = Some(p);
    }

    /// A harmonic glissando (the loop's `hgliss` branch).
    fn harmonic_gliss(&mut self, e: &Event, g1: f64, m0: i32, m1: i32) {
        let c = &self.p.constants;
        let lo = m0.min(m1);
        let cand: Vec<i32> = (0..4).filter(|&k| c.open_midi[k as usize] <= lo).collect();
        let s_ = self
            .r
            .only_string
            .unwrap_or_else(|| cand.last().copied().unwrap_or(0));
        let ln = self.lengths[s_ as usize];
        let x0 = stop_m(ln, m0 - c.open_midi[s_ as usize]);
        let x1 = stop_m(ln, m1 - c.open_midi[s_ as usize]);
        let p = Place::new(s_, 0, 0, self.base);
        let press = self.p.touch_press(c.hgliss_touch_r);
        for k in 0..c.n_fingers {
            if k == c.hgliss_finger {
                self.put(e.t_s, k, s_, x0, false, true, press, None);
            } else {
                let gentle = self.finger_at[k].0 != s_;
                self.lift(e.t_s, k, gentle);
            }
        }
        let t_go = e.t_s + c.hgliss_lead_s;
        let dur = super::npy::py_max(g1 - t_go, 0.01);
        self.f_x[c.hgliss_finger].ramp(t_go, dur, x1, Shape::Linear);
        self.finger_at[c.hgliss_finger] = (s_, x1, true);
        self.vib_env.set_from(e.t_s, 0.0);
        self.bow_to(e.t_s, e.vel, s_ as f64, self.sounding);
        self.speaking.set_from(e.t_s, c.hgliss_speak * ln);
        self.plan.notes.push((e.t_s, e.midi, p, self.sounding));
        self.place = Some(p);
        self.sounding = true;
    }

    /// A key's release (the loop's else branch, past the checks).
    fn note_off(&mut self, e: &Event, held: &[i32], vel_of: &HashMap<i32, f64>) {
        let c = &self.p.constants;
        if !held.is_empty() && self.pizz {
            return;
        }
        if let Some(&h) = held.last() {
            let prev = self.place;
            self.chord_force = 1.0;
            let Some(p) = self.p.choose(h, self.base, self.r.only_string) else {
                return;
            };
            self.base = p.position;
            self.new_note(e.t_s, &p);
            self.left_hand(e.t_s, &p, prev);
            self.bow_to(e.t_s, vel_of[&h], p.string as f64, true);
            let len = self.length_of(&p);
            self.speaking.set_from(e.t_s, len);
            self.place = Some(p);
        } else if self.pizz && self.battuto {
            self.place = None;
        } else if self.pizz && self.place.is_some() {
            let q = self.place.expect("checked");
            self.damp(e.t_s, &q);
            for k in 0..c.n_fingers {
                self.lift(e.t_s + c.pizz_damp_s, k, false);
            }
            self.place = None;
        } else if c.release_s.is_some() {
            self.release(e.t_s, c.stop_s);
            self.damp_released(e.t_s, self.place);
            let nxt = self.next_onset(e.t_s);
            let t_lift = super::npy::py_max(
                e.t_s + c.stop_s + c.finger_hold_s,
                super::npy::py_min(e.t_s + c.release_ring_s, nxt),
            );
            for k in 0..c.n_fingers {
                self.lift(t_lift, k, false);
            }
            self.sounding = false;
            self.place = None;
        } else {
            self.speed.ramp(e.t_s, c.stop_s, 0.0, Shape::Cos);
            self.force.ramp(e.t_s + c.stop_s, c.lift_s, 0.0, Shape::Cos);
            for k in 0..c.n_fingers {
                self.lift(e.t_s + c.stop_s + c.finger_hold_s, k, false);
            }
            self.sounding = false;
            self.place = None;
        }
    }

    /// The next onset after `t` (`note_ons[bisect_right(note_ons, t + 1e-9)]`), or inf.
    pub(crate) fn next_onset(&self, t: f64) -> f64 {
        let k = self.note_ons.partition_point(|&u| u <= t + 1e-9);
        self.note_ons.get(k).copied().unwrap_or(f64::INFINITY)
    }

    /// The bow's force per string, its place, the noises and the vibrato: `Controls`.
    #[allow(clippy::needless_range_loop)]
    fn assemble(mut self, dynamic: Option<&[f64]>) -> Result<Performance, String> {
        let p = self.p;
        let c = &p.constants;
        let r = self.r;
        let n = self.n;
        let fs = self.fs;
        let width = c.string_angle * 2.0 * c.string_half_width;
        let mut share = vec![0.0; n * 4];
        for i in 0..n {
            for s in 0..4 {
                let v = maximum(1.0 - (self.tilt.a[i] - s as f64).abs() / width, 0.0);
                let v = if v > 0.5 { 1.0 } else { v / 0.5 };
                share[i * 4 + s] = v * v * (3.0 - 2.0 * v);
            }
        }
        let mut bow_speed = self.speed.a.clone();
        let mut bow_f = self.force.a.clone();
        if let Some(sf) = p.stop_force(&self.speaking.a, &self.force.a) {
            for (b, f) in bow_f.iter_mut().zip(&sf) {
                *b *= f;
            }
        }
        let bl = p.bow_length(&self.speaking.a, &self.force.a);
        let mut x_bow: Vec<f64> = self.beta.a.iter().zip(&bl).map(|(b, l)| b * l).collect();
        if let Some(d) = dynamic {
            if d.len() < n {
                return Err(format!("dynamic: {} samples, the take {n}", d.len()));
            }
            let [rs, rf, rb] = p.dynamic_ratios(&d[..n], &self.vel_track.a, 96);
            for i in 0..n {
                bow_speed[i] *= rs[i];
                bow_f[i] *= rf[i];
                x_bow[i] *= rb[i];
            }
        }
        // the notes' own shapes of the bow's place and of its pressure against its speed
        let mut place_u: Option<Vec<f64>> = None;
        if !r.bow_place_shapes.is_empty() {
            let u = shape_track(
                n,
                &r.bow_place_shapes,
                &self.place_shape_at,
                &self.note_ons,
                &self.force.a,
                fs,
            );
            for i in 0..n {
                bow_f[i] *= cpow(c.pont_force, maximum(-u[i], 0.0));
            }
            place_u = Some(u);
        }
        if !r.bow_press_shapes.is_empty() {
            let w = shape_track(
                n,
                &r.bow_press_shapes,
                &self.press_shape_at,
                &self.note_ons,
                &self.force.a,
                fs,
            );
            for i in 0..n {
                bow_f[i] *= cpow(c.flaut_force, -w[i]);
                bow_speed[i] *= cpow(c.flaut_speed, -w[i]);
            }
        }
        // the off-the-string strokes over the bow's speed and force: one caught bounce per
        // spiccato note (a flying staccato's notes under one slur keep its direction), each
        // ricochet stroke thrown and left to bounce
        let spicc = std::mem::take(&mut self.spicc);
        let mut nxt: Vec<f64> = Vec::new();
        if !spicc.is_empty() {
            let mut ons: Vec<f64> = r.events.iter().filter(|e| e.on).map(|e| e.t_s).collect();
            ons.sort_by(|a, b| a.partial_cmp(b).expect("finite onsets"));
            nxt = spicc
                .iter()
                .map(|&(a, ..)| {
                    ons.iter()
                        .copied()
                        .find(|&u| u > a + 1e-6)
                        .unwrap_or(f64::INFINITY)
                })
                .collect();
            let span_of: Vec<Option<usize>> = spicc
                .iter()
                .map(|&(a, ..)| {
                    r.strokes
                        .iter()
                        .position(|&(sa, sb)| sa - 1e-6 <= a && a < sb - 1e-6)
                })
                .collect();
            let keep: Vec<bool> = (0..spicc.len())
                .map(|j| j > 0 && span_of[j].is_some() && span_of[j] == span_of[j - 1])
                .collect();
            p.bounced_bow(
                &mut bow_speed,
                &mut bow_f,
                &spicc,
                &x_bow,
                self.tensions,
                &self.speaking.a,
                &nxt,
                &keep,
            );
        }
        if !self.ric.is_empty() {
            let mut ric = std::mem::take(&mut self.ric);
            ric.sort_by(|a, b| a.partial_cmp(b).expect("finite ricochet notes"));
            let mut groups: Vec<StrokeGroup> = Vec::new();
            for note in ric {
                let span = r
                    .strokes
                    .iter()
                    .copied()
                    .find(|&(sa, sb)| sa - 1e-6 <= note.0 && note.0 < sb - 1e-6);
                match groups.last_mut() {
                    Some(g) if span.is_some() && g.0 == span => g.1.push(note),
                    _ => groups.push((span, vec![note])),
                }
            }
            let groups: Vec<Vec<StrokeNote>> = groups.into_iter().map(|g| g.1).collect();
            self.plan.bounces = p.ricochet_bow(
                &mut bow_speed,
                &mut bow_f,
                &groups,
                &x_bow,
                self.tensions,
                &self.speaking.a,
            );
        }
        // the hairs landing one by one (``SPICC_ROLL``)
        let mut bow_contact = None;
        if !spicc.is_empty() && c.spicc_roll > 0.0 {
            let mut contact = vec![1.0; n];
            for (&(a, ..), &b) in spicc.iter().zip(&nxt) {
                let i0 = round_int(a * fs);
                let i1 = if b.is_finite() {
                    round_int(b * fs).min(n as i64)
                } else {
                    n as i64
                };
                let (lo, hi) = py_slice(i0, i1, n);
                let pk = bow_f[lo..hi].iter().fold(0.0, |m, &v| maximum(m, v));
                if pk > 0.0 {
                    for i in lo..hi {
                        contact[i] = super::npy::clip(bow_f[i] / (c.spicc_roll * pk), 0.0, 1.0);
                    }
                }
            }
            bow_contact = Some(contact);
        }
        if self.x_share.a.iter().any(|&v| v > 0.0) {
            for i in 0..n {
                let xs = self.x_share.a[i];
                let x_fix = minimum(self.x_place.a[i], 0.5 * self.speaking.a[i]);
                x_bow[i] = (1.0 - xs) * x_bow[i] + xs * x_fix;
            }
        }
        if let Some(u) = &place_u {
            for i in 0..n {
                let target = if u[i] < 0.0 { c.pont_x_m } else { c.tasto_x_m };
                let toward = minimum(target, 0.5 * self.speaking.a[i]);
                let s = u[i].abs();
                x_bow[i] = (1.0 - s) * x_bow[i] + s * toward;
            }
        }
        let seed = r.seed;
        if r.natural() {
            let ws = p.wander(n, seed, "violin bow speed", &p.filters.wander);
            let wf = p.wander(n, seed, "violin bow force", &p.filters.wander);
            let wx = p.wander(n, seed, "violin bow place", &p.filters.wander_x);
            for i in 0..n {
                bow_speed[i] *= 1.0 + c.wander_speed * ws[i];
                bow_f[i] *= 1.0 + c.wander_force * wf[i];
                x_bow[i] += c.wander_x_m * wx[i];
                x_bow[i] = maximum(x_bow[i], 0.02 * self.speaking.a[i]);
            }
        }
        for x in x_bow.iter_mut() {
            *x = maximum(*x, c.bow_min_x_m);
        }
        let mut bow_force: Vec<f64> = (0..n * 4).map(|k| bow_f[k / 4] * share[k]).collect();
        let fscale: Option<[f64; 4]> = match r.force_scale {
            Some(f) => Some(f),
            None => match &c.string_force {
                None => None,
                Some(StringForce::Named(s)) if s == "z0" => {
                    let z = p.strings.force_scale;
                    Some(z.map(|a| a / z[2]))
                }
                Some(StringForce::Named(s)) => {
                    return Err(format!("STRING_FORCE {s:?}: only \"z0\" or a tuple"));
                }
                Some(StringForce::Scale(v)) => Some(
                    v.as_slice()
                        .try_into()
                        .map_err(|_| "STRING_FORCE: 4 values")?,
                ),
            },
        };
        if let Some(f) = fscale {
            for (k, v) in bow_force.iter_mut().enumerate() {
                *v *= f[k % 4];
            }
        }
        let mut fx: Vec<Vec<f64>> = self.f_x.iter().map(|t| t.a.clone()).collect();
        if r.vibrato() {
            let mut rates = self.vib_rate.as_ref().map(|t| t.a.as_slice());
            // the notes' own shapes of the rate: a factor over each note's span
            let shaped: Vec<f64>;
            if !r.vibrato_rate_shapes.is_empty() {
                let mut x = vec![1.0; n];
                for (t0, t1, pts) in &r.vibrato_rate_shapes {
                    let i0 = round_int(t0 * fs).max(0).min(n as i64) as usize;
                    let i1 = round_int(t1 * fs).max(i0 as i64).min(n as i64) as usize;
                    x[i0..i1].copy_from_slice(&shape_samples(pts, *t0, *t1, i0, i1, fs));
                }
                shaped = (0..n)
                    .map(|i| rates.map_or(c.vibrato_hz, |a| a[i]) * x[i])
                    .collect();
                rates = Some(&shaped);
            }
            let cents = self.vib_cents.as_ref().map(|t| t.a.as_slice());
            let hand = !r.vibrato_notes.is_empty();
            let vib = p.vibrato(n, seed, rates, cents, hand);
            for col in fx.iter_mut() {
                for i in 0..n {
                    col[i] *= 1.0 + vib[i] * self.vib_env.a[i];
                }
            }
        }
        let mut noise = p.bow_noise(n, seed);
        if c.stick_noise > 0.0 {
            for (a, b) in noise.iter_mut().zip(&p.stick_noise(n, seed)?) {
                *a += b;
            }
        }
        if c.hair_noise > 0.0 {
            // the hair's longitudinal modes in the bow's speed at the contact
            for (v, h) in bow_speed.iter_mut().zip(&p.hair_noise(n, seed)?) {
                *v *= 1.0 + h;
            }
        }
        let mut rosin = if r.natural() && c.rosin_noise > 0.0 {
            Some(p.rosin(n, seed, c.rosin_noise, &p.filters.rosin, "violin rosin"))
        } else {
            None
        };
        if !r.tratto.is_empty() && c.tratto_grain > 0.0 {
            let grain = p.rosin(
                n,
                seed,
                c.tratto_grain,
                &p.filters.tratto_grain,
                "violin tratto grain",
            );
            let mut on = vec![false; n];
            for &(a, b) in &r.tratto {
                let (lo, hi) = py_slice(round_int(a * fs), round_int(b * fs), n);
                for v in on[lo..hi].iter_mut() {
                    *v = true;
                }
            }
            let pts = c.rosin_points;
            let mut base = rosin.take().unwrap_or_else(|| vec![0.0; n * pts]);
            for i in 0..n {
                let o = if on[i] { 1.0 } else { 0.0 };
                for m in 0..pts {
                    base[i * pts + m] += grain[i * pts + m] * o;
                }
            }
            rosin = Some(base);
        }
        let plucking =
            !r.pizz.is_empty() || !r.lh_pizz.is_empty() || !r.snap.is_empty() || self.hand_damped;
        let cols = |ts: &Vec<Track>| ts.iter().map(|t| t.a.clone()).collect::<Vec<_>>();
        let pluck = plucking.then(|| PluckControls {
            string: cols(&self.pk_string),
            x_m: cols(&self.pk_x),
            y_m: cols(&self.pk_y),
            press: cols(&self.pk_press),
            release_n: cols(&self.pk_release),
            angle: (!r.snap.is_empty()).then(|| cols(&self.pk_angle)),
        });
        // spiccato's landing study: each note's string scaled where its force first rises
        let state_scale = (!spicc.is_empty() && c.spicc_land_scale != 1.0).then(|| {
            let mut out = Vec::new();
            for &(a, _, _, s) in &spicc {
                let i0 = (round_int(a * fs) - (0.05 * fs) as i64).max(1);
                let on: Vec<bool> = (i0.min(n as i64) as usize..n)
                    .map(|i| bow_force[i * 4 + s as usize] > 0.0)
                    .collect();
                if let Some(k) = (1..on.len()).find(|&k| on[k] && !on[k - 1]) {
                    out.push((i0 + k as i64, s, c.spicc_land_scale));
                }
            }
            out
        });
        self.plan.slides = self.slid.clone();
        if let Some(e) = self.err.take() {
            return Err(e);
        }
        let mut perf = Performance {
            n,
            bow_v_m_s: bow_speed,
            bow_force_n: bow_force,
            bow_x_m: x_bow,
            finger_string: cols(&self.f_string),
            finger_x_m: fx,
            finger_press: cols(&self.f_press),
            noise,
            rosin,
            pluck,
            strikes: std::mem::take(&mut self.strikes),
            bow_contact,
            state_scale,
            plan: std::mem::take(&mut self.plan),
        };
        if c.damp_open > 0.0 {
            let end = r
                .events
                .iter()
                .filter(|e| !e.on)
                .map(|e| e.t_s)
                .fold(None, |m: Option<f64>, t| {
                    Some(m.map_or(t, |m| super::npy::py_max(m, t)))
                })
                .unwrap_or(r.seconds);
            after::damp_open(p, &mut perf, end, c.damp_open, &self.lengths);
        }
        Ok(perf)
    }
}

/// Python's slice bounds `[a:b]` on a length-n array (negative counts from the end).
pub(crate) fn py_slice(a: i64, b: i64, n: usize) -> (usize, usize) {
    let n = n as i64;
    let norm = |i: i64| if i < 0 { (i + n).max(0) } else { i.min(n) };
    let (lo, hi) = (norm(a), norm(b));
    (lo as usize, hi.max(lo) as usize)
}
