//! The lowering: a planned part to the Rust player's `Request` (STRINGS_RUST_PLAN.md SR8,
//! docs/orchestration/SCORE_FORMAT.md "Lower").
//!
//! What a take carries is the Python path's, term for term (`tutti.strings.violin.score`'s
//! `schedule`, `dynamic_curve`, `pizz_spans`, `mark_spans`, `hgliss_spans`, as
//! `scripts/strings/violin_meditation.py`'s `play` passes them to the player): the notes' keys,
//! the bow strokes (one per slur), the strokes' kinds and the other articulations, the plucked
//! and struck passages, tremolos and trills, chords, harmonic glissandos, the two gestures, and
//! the level's curve inside each note (the player's per-sample `dynamic`). What a note
//! shapes inside itself (its vibrato's depth and rate, the bow's place and pressure, a
//! tremolo's rate) goes to the player as its own inputs (`vibrato_shapes` ...), in the take's
//! seconds. Each term added here is checked against that path (`scripts/strings/composer_check.py`) before it is listed in
//! [`LOWERED`].

use crate::session::Knobs;
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::collections::BTreeMap;
use tutti_plan::service::PlannedPart;
use tutti_score::fill::{INote, Point, Provenance, Style};

/// Silence before the first note and the ring after the last, seconds (the listening
/// scripts' `LEAD_S`, `TAIL_S`).
pub const LEAD_S: f64 = 0.3;
pub const TAIL_S: f64 = 1.2;

/// The longest a take's last note is left to ring when the take rings out
/// ([`Opts::ring_out`]), seconds, the first [`TAIL_S`] of it counted. design: a cello's open
/// strings after a loud chord are 60 dB down in about 12 s (the Serenade's bar 15, measured on
/// the model, whose open strings are fitted to Iowa's decays); provisional.
pub const RING_OUT_MAX_S: f64 = 14.0;

/// A note's key is held this long into the next note's when they join
/// (`tutti.strings.violin.score`'s): the player reads joined notes from keys that overlap. A
/// key that goes up exactly as the next goes down is read as the bow leaving the string, and a
/// falling note's finger then lifts 0.23 s late through a damping touch
/// (reports/strings/gestures/finger/pad/README.md "The lift's pull-off").
pub const KEY_OVERLAP_S: f64 = 0.01;

/// Notes this close are one plucked or struck passage (`score.pizz_spans`' 0.02 s), which
/// starts this long before its first note (its 0.001 s).
const SPAN_JOIN_S: f64 = 0.02;
const SPAN_LEAD_S: f64 = 0.001;

/// A note's level is read up to this long before its end, quarters: the fill holds a level to
/// 1e-3 quarters before the next written dynamic (its "held to the next dynamic" point), and
/// that step belongs to the next note.
pub const LEVEL_EDGE_Q: f64 = 2e-3;

/// The vocabulary terms a render hears today. A term the instrument plays but the lowering
/// doesn't send yet is shown in the window as "not lowered yet".
pub const LOWERED: &[&str] = &[
    // the level: at each onset and, where it moves inside a note, through it
    "dyn",
    "hairpin",
    "level",
    "swell_vel",
    "swell_min_s",
    // the notes' seconds, pinned or from the printed tempo
    "on_s",
    "end_s",
    "tempo_bpm",
    // the gestures
    "attack_x",
    "start_x",
    "landing_x",
    // the bow and the plucks
    "bow",
    "divide",
    "stroke",
    "contact",
    "trem",
    "trem_per_beat",
    "trem_hz",
    "chord",
    "mute",
    // the left hand
    "string",
    "harmonic",
    "hgliss",
    "trill_aux",
    "trill_per_beat",
    "trill_start",
    "ftrem",
    "ftrem_per_beat",
    // the vibrato: a style's rate and swing per note with the molto / non marks (heard when a
    // vibrato style plans the part: Planners), and a note's own shapes of its depth and rate
    "vib",
    "vib_hz",
    "vib_cents",
    "vib_shape",
    "vib_rate_shape",
    // what the bow does inside a note: its place, its pressure, a tremolo's rate
    "bow_place_shape",
    "bow_press_shape",
    "trem_rate_shape",
];

/// The shape terms and the player's input each goes to (`perform`'s arguments).
pub const SHAPE_INPUTS: &[(&str, &str)] = &[
    ("vib_shape", "vibrato_shapes"),
    ("vib_rate_shape", "vibrato_rate_shapes"),
    ("bow_place_shape", "bow_place_shapes"),
    ("bow_press_shape", "bow_press_shapes"),
    ("trem_rate_shape", "tremolo_rate_shapes"),
];

/// The written marks a render hears today (beside the notes and rests themselves).
pub const LOWERED_MARKS: &[&str] = &[
    "slur",
    "staccato",
    "accent",
    "tenuto",
    "marcato",
    "portato",
    "trill",
    "flageolet",
    "open",
    "downbow",
    "upbow",
];

/// The written marks the format reads that no take plays yet (reported, never silently lost).
const UNPLAYED_MARKS: &[&str] = &[
    "staccatissimo",
    "fermata",
    "glissando",
    "prall",
    "mordent",
    "turn",
    "breathe",
    "stopped",
    "snappizzicato",
    "arpeggio",
    "espressivo",
];

/// What the lowering reads beside the part: the take's knobs and the style's constants.
#[derive(Clone, Debug)]
pub struct Opts {
    pub seed: u64,
    /// the player's own variation (the bow's wander, each note's intonation)
    pub natural: bool,
    /// the player's own vibrato
    pub vibrato: bool,
    /// a tenuto's level over its note (`score.py`'s +0.05)
    pub tenuto_vel: f64,
    /// an accent's level over its note's start, dying away over `accent_s` (`ACCENT_VEL`,
    /// `ACCENT_S`)
    pub accent_vel: f64,
    pub accent_s: f64,
    /// The take ends where its last note has rung down, not [`TAIL_S`] after it: the engine
    /// runs on past the request's end with the player held as the request left them (the
    /// bow, the fingers), up to [`RING_OUT_MAX_S`] after the last note, and the take keeps
    /// what sounds (`render::render_by`). The request is the same, so the take is the same
    /// to the sample up to where it used to end. For a take that goes into a room, where a
    /// ring cut short is a step the room answers (a cello's open strings are 24 dB under
    /// the chord at [`TAIL_S`]); off while composing, where it costs every render the
    /// longer ring.
    pub ring_out: bool,
    /// With the take's channels (a room's render), the four W, X, Y, Z alone where the body
    /// has order-2 leans too (`tutti_strings::spec::Take::first_order`: today's four to the
    /// bit, docs/rooms/SECOND_ORDER_PLAN.md SO3), not the nine. The sound is the same either
    /// way, so it is in no piece's key; the cache keeps each order's channels apart.
    pub first_order: bool,
    /// A wind's unmarked tongued note: the player's mark it is played with (the style's
    /// `unmarked`; None: the player's own length)
    pub unmarked: Option<String>,
    /// the style's levels, by the dynamic's name (a wind's forte-piano is played from its
    /// forte)
    pub levels: BTreeMap<String, f64>,
    /// the harpist's drift's degree (None: the frozen player's)
    pub drift_degree: Option<f64>,
}

impl Opts {
    pub fn new(knobs: &Knobs, style: &Style) -> Opts {
        Opts {
            seed: knobs.seed,
            natural: knobs.natural,
            vibrato: knobs.player_vibrato,
            tenuto_vel: style.tenuto_vel.value,
            accent_vel: style.accent_vel.value,
            accent_s: style.accent_s.value,
            ring_out: false,
            first_order: false,
            unmarked: style.unmarked.as_ref().map(|u| u.value.clone()),
            levels: style.levels.value.clone(),
            drift_degree: knobs.drift_degree,
        }
    }

    /// The same take with another seed.
    pub fn seeded(&self, seed: u64) -> Opts {
        Opts {
            seed,
            ..self.clone()
        }
    }
}

/// The level through one note while it sounds (`score.dynamic_curve`'s per note).
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Seg {
    /// the note's start and end in the take, seconds
    pub a: f64,
    pub b: f64,
    /// (seconds, level) from `a` to `b`, linear between
    pub pts: Vec<(f64, f64)>,
    /// a tenuto's level over the whole note
    pub lift: f64,
    /// an accent's bump at the start: (level, time constant s)
    pub accent: Option<(f64, f64)>,
    /// a swell's level at the note's middle (a half sine over it)
    pub swell: f64,
}

/// The level's curve of a take: the player's `dynamic` (`perform(dynamic=)`), a level per
/// sample while each note sounds and 0 between.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Dynamic {
    pub segs: Vec<Seg>,
}

impl Dynamic {
    /// The curve sampled: `n` samples at `fs` (`score.dynamic_curve`).
    pub fn samples(&self, n: usize, fs: f64) -> Vec<f64> {
        let mut out = vec![0.0; n];
        for s in &self.segs {
            let (i0, i1) = ((s.a * fs) as usize, ((s.b * fs) as usize).min(n));
            let mut k = 0;
            for (i, o) in out.iter_mut().enumerate().take(i1).skip(i0) {
                let t = i as f64 / fs;
                while k + 2 < s.pts.len() && t >= s.pts[k + 1].0 {
                    k += 1;
                }
                let v = match (s.pts.get(k), s.pts.get(k + 1)) {
                    (Some(&(t0, v0)), Some(&(t1, v1))) if t1 > t0 => {
                        v0 + (v1 - v0) * ((t - t0) / (t1 - t0)).clamp(0.0, 1.0)
                    }
                    (Some(&(_, v0)), Some(&(_, v1))) => {
                        if t >= s.pts[k + 1].0 {
                            v1
                        } else {
                            v0
                        }
                    }
                    (Some(&(_, v0)), None) => v0,
                    _ => 0.0,
                };
                let mut v = v + s.lift;
                if s.swell != 0.0 {
                    let u = (t - s.a) / (s.b - s.a);
                    v += s.swell * (std::f64::consts::PI * u).sin();
                }
                if let Some((vel, tau)) = s.accent {
                    v += vel * (-(t - s.a) / tau).exp();
                }
                *o = v.min(1.0);
            }
        }
        out
    }

    /// The level moves inside some note (a hairpin through it, a point, a swell, an accent):
    /// what a key's one level at its onset can't say.
    pub fn moves(&self) -> bool {
        self.segs.iter().any(|s| {
            s.accent.is_some()
                || s.swell != 0.0
                || s.pts.windows(2).any(|w| (w[0].1 - w[1].1).abs() > 1e-12)
        })
    }
}

/// What the instrument wears over passages of a take, which the engine can only wear for a
/// whole take: the take is rendered each way and the sound spliced at the rests' middles
/// (`scripts/strings/violin_meditation.py`'s `_splice_muted`). Spans in the take's seconds; one
/// from 0 to the take's end is the whole take (rendered once).
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Wear {
    /// con sordino: the mute on the bridge
    pub mute: Vec<(f64, f64)>,
    /// col legno tratto: the bow turned to its wood
    pub tratto: Vec<(f64, f64)>,
}

impl Wear {
    /// How many times the engine runs the take.
    pub fn runs(&self, seconds: f64) -> usize {
        let ways = |v: &[(f64, f64)]| {
            if v.is_empty() || v.iter().any(|s| s.0 <= 0.0 && s.1 >= seconds) {
                1
            } else {
                2
            }
        };
        ways(&self.mute) * ways(&self.tratto)
    }
}

/// The runs of marked notes as spans, each from the middle of the rest before it (the take's
/// start for the first note) to the middle of the rest after it (the take's end for the last):
/// where the player puts the mute on and takes it off (`score.muted_spans`).
fn wear_spans(on: &[bool], notes: &[(usize, f64, f64)], seconds: f64) -> Vec<(f64, f64)> {
    let mut out = vec![];
    let mut i = 0;
    while i < on.len() {
        if !on[i] {
            i += 1;
            continue;
        }
        let mut j = i;
        while j + 1 < on.len() && on[j + 1] {
            j += 1;
        }
        let a = if i == 0 {
            0.0
        } else {
            0.5 * (notes[i - 1].2 + notes[i].1)
        };
        let b = if j + 1 == on.len() {
            seconds
        } else {
            0.5 * (notes[j].2 + notes[j + 1].1)
        };
        out.push((a, b));
        i = j + 1;
    }
    out
}

/// A take's request and where its notes are in it.
#[derive(Clone, Debug, Default)]
pub struct Lowered {
    /// the player's `Request`, as JSON
    pub request: Value,
    /// the level's curve, where it moves inside a note (None: each key's level says it all, and
    /// the player is called as the listening scripts call it)
    pub dynamic: Option<Dynamic>,
    /// the mute's and the wood's passages
    pub wear: Wear,
    /// the take's length, seconds
    pub seconds: f64,
    /// each lowered note: (its index in the part, onset, end), seconds in the take
    pub notes: Vec<(usize, f64, f64)>,
    /// what the score asks that this take doesn't play yet
    pub unheard: Vec<String>,
    /// the notes (indices in the part) the player has no fingering for, left out (a wind's;
    /// a string's are its player's plan's, `take::places`)
    pub skipped: Vec<usize>,
}

impl Lowered {
    /// Everything that makes the take's sound, as one value (what a cached take is keyed on).
    pub fn content(&self) -> Value {
        let mut v = json!({ "request": self.request, "dynamic": self.dynamic });
        if self.wear != Wear::default() {
            v["wear"] = json!(self.wear);
        }
        v
    }

    /// The seconds of sound the engine computes for it (the cost's measure).
    pub fn work_s(&self) -> f64 {
        self.seconds * self.wear.runs(self.seconds) as f64
    }
}

fn number(n: &INote, key: &str) -> Option<f64> {
    n.fields.get(key).and_then(|r| r.value.as_f64())
}

fn int(n: &INote, key: &str) -> Option<i64> {
    n.fields.get(key).and_then(|r| r.value.as_i64())
}

fn word<'a>(n: &'a INote, key: &str) -> Option<&'a str> {
    n.fields.get(key).and_then(|r| r.value.as_str())
}

/// The level at `x` quarters: the breakpoints, linear between; at a step (two points at one
/// place) the later one (`np.interp`'s).
pub fn level_at(levels: &[Point], x: f64) -> Option<f64> {
    let k = levels.iter().rposition(|p| p.at <= x)?;
    let (a, b) = (&levels[k], levels.get(k + 1));
    Some(match b {
        Some(b) if b.at > a.at => a.value + (b.value - a.value) * (x - a.at) / (b.at - a.at),
        _ => a.value,
    })
}

/// Lower the notes `first..last` of a planned part (None: all of it) to a take that starts
/// `LEAD_S` before the first of them and rings `TAIL_S` after the last.
pub fn lower(p: &PlannedPart, window: Option<(usize, usize)>, o: &Opts) -> Result<Lowered, String> {
    let all = &p.part.notes;
    let (first, last) = window.unwrap_or((0, all.len()));
    if first >= last || last > all.len() {
        return Err(format!(
            "nothing to play: notes {first}..{last} of {}",
            all.len()
        ));
    }
    let t_first = p.times_s[first].0;
    let at = |t: f64| t - t_first + LEAD_S;
    let whole = |k: &str| p.part.whole_part.get(k).and_then(|r| r.value.as_f64());
    let swell_vel = whole("swell_vel").unwrap_or(0.0);
    let swell_min_s = whole("swell_min_s").unwrap_or(0.9);
    let mut events = vec![];
    let mut strokes: Vec<(f64, f64)> = vec![];
    let mut gestures = vec![];
    let mut starts = vec![];
    let mut landings = vec![];
    let mut bow_dirs = vec![];
    let mut notes = vec![];
    let mut arts = vec![];
    let mut tremolo = vec![];
    let mut trills = vec![];
    let mut chords = vec![];
    let mut hgliss = vec![];
    let mut spans: BTreeMap<&str, Vec<(f64, f64)>> = BTreeMap::new();
    let mut segs = vec![];
    let mut vib_notes = vec![];
    let mut shapes: BTreeMap<&str, Vec<Value>> = BTreeMap::new();
    // the vibrato style's level, where one planned the part (each planned swing's reason holds
    // it): what a note the style leaves still vibrates at when it carries a shape of its own
    let style_level = all
        .iter()
        .find_map(|n| match &n.fields.get("vib_cents")?.from {
            Provenance::Planned { terms, .. } => terms.get("level_c").copied(),
            _ => None,
        });
    let (mut muted, mut wood) = (vec![], vec![]);
    let mut unheard: BTreeMap<String, usize> = BTreeMap::new();
    let mut miss = |what: &str| *unheard.entry(what.to_string()).or_default() += 1;
    for (i, n) in all.iter().enumerate().take(last).skip(first) {
        let (t0, t1) = (at(p.times_s[i].0), at(p.times_s[i].1));
        let level = number(n, "level")
            .ok_or_else(|| format!("{}: no level (the style fills one)", n.address))?;
        let has = |m: &str| n.marks.iter().any(|x| x == m);
        let stroke = word(n, "stroke").unwrap_or("detache");
        let lift = if has("tenuto") { o.tenuto_vel } else { 0.0 };
        let vel = (level + lift).min(1.0);
        let joined = i + 1 < last && (p.times_s[i + 1].0 - p.times_s[i].1).abs() < 1e-9;
        let off = t1 + if joined { KEY_OVERLAP_S } else { 0.0 };

        // what the score asks that no take plays yet
        let mut vib_asked = false;
        for (k, r) in &n.fields {
            let asked = match &r.from {
                Provenance::Written { .. } | Provenance::Edit { .. } => true,
                Provenance::Default { read, .. } => !read.is_empty(),
                // a planner's choice the take doesn't follow yet (its fingering, its vibrato)
                Provenance::Planned { .. } => true,
            };
            if asked && !LOWERED.contains(&k.as_str()) {
                miss(k);
            }
            vib_asked |= asked
                && matches!(k.as_str(), "vib" | "vib_hz" | "vib_cents")
                && r.value.as_str() != Some("ord");
        }
        for m in UNPLAYED_MARKS {
            if has(m) {
                miss(m);
            }
        }
        muted.push(word(n, "mute") == Some("on"));
        wood.push(stroke == "tratto");

        // the keys: a chord's notes one by one, the lowest first
        let mut ms: Vec<i32> = if n.chord.len() > 1 {
            n.chord.clone()
        } else {
            vec![n.midi]
        };
        ms.sort_unstable();
        for &m in &ms {
            events.push((
                t0,
                true,
                json!({"t_s": t0, "midi": m, "on": true, "vel": vel}),
            ));
            events.push((
                off,
                false,
                json!({"t_s": off, "midi": m, "on": false, "vel": vel}),
            ));
        }
        if ms.len() > 1 {
            chords.push(json!([t0, t1, ms]));
        }
        // a bow stroke per slur, as the bowing divides it; its direction where one is set
        let divide = n
            .fields
            .get("divide")
            .is_some_and(|r| r.value.as_bool().unwrap_or(true));
        match strokes.last_mut() {
            Some(s) if n.slurred && i > first && !divide => s.1 = t1,
            _ => {
                strokes.push((t0, t1));
                if let Some(d) = word(n, "bow") {
                    bow_dirs.push(json!([t0, if d == "up" { -1 } else { 1 }]));
                }
            }
        }
        if let Some(x) = number(n, "attack_x") {
            gestures.push(json!([t0, x]));
        }
        if let Some(x) = number(n, "start_x") {
            starts.push(json!([t0, x]));
        }
        if let Some(x) = number(n, "landing_x") {
            landings.push(json!([t0, x]));
        }

        // the articulations, in `score.MARK_KINDS`' order, then the string
        let kinds = [
            (
                matches!(stroke, "staccato" | "portato"),
                "staccato".to_string(),
            ),
            (stroke == "martele", "martele".into()),
            (has("accent"), "accent".into()),
            (word(n, "harmonic") == Some("natural"), "harmonic".into()),
            (
                word(n, "harmonic") == Some("artificial"),
                "artificial".into(),
            ),
            (
                word(n, "contact") == Some("ponticello"),
                "ponticello".into(),
            ),
            (word(n, "contact") == Some("tasto"), "tasto".into()),
            (word(n, "contact") == Some("flautando"), "flautando".into()),
            (stroke == "spiccato", "spiccato".into()),
            (stroke == "ricochet", "ricochet".into()),
        ];
        for (on, kind) in kinds {
            if on {
                arts.push(json!([t0, t1, kind]));
            }
        }
        // a string the score or an edit names, or an open pitch the vibrato planner stops (the
        // fingering planner's string goes with its places, which no take follows yet)
        if let Some(r) = n.fields.get("string")
            && let Some(s) = r.value.as_str()
        {
            let fingered = matches!(&r.from, Provenance::Planned { planner, .. }
                if planner == tutti_plan::fingering::PLANNER);
            if fingered {
                miss("string (the fingering planner's)");
            } else {
                arts.push(json!([t0, t1, format!("sul_{s}")]));
            }
        }

        // the plucked and the struck passages: notes that follow each other are one
        if let Some(kind) = ["pizz", "lh_pizz", "snap", "battuto", "tratto"]
            .into_iter()
            .find(|k| *k == stroke)
        {
            let v = spans.entry(kind).or_default();
            match v.last_mut() {
                Some(s) if (s.1 - t0).abs() < SPAN_JOIN_S => s.1 = t1,
                _ => v.push((t0 - SPAN_LEAD_S, t1)),
            }
        }

        // tremolos and trills: a measured one's rate from the note's own seconds
        let per_beat = n.beats.to_f64() / (t1 - t0).max(1e-9);
        match word(n, "trem") {
            Some("measured") => {
                tremolo.push(json!([
                    t0,
                    t1,
                    number(n, "trem_per_beat").map(|k| k * per_beat)
                ]));
            }
            Some("unmeasured") => tremolo.push(json!([t0, t1, number(n, "trem_hz")])),
            _ => {}
        }
        let upper = word(n, "trill_start") == Some("upper");
        for (aux, rate) in [("trill_aux", "trill_per_beat"), ("ftrem", "ftrem_per_beat")] {
            if let Some(a) = int(n, aux) {
                trills.push(json!({
                    "t0": t0,
                    "t1": t1,
                    "aux": a,
                    "rate": number(n, rate).map(|k| k * per_beat),
                    "upper": upper,
                }));
            }
        }
        if let Some(to) = int(n, "hgliss") {
            hgliss.push(json!([t0, t1, n.midi, to]));
        }

        // the vibrato a style planned for the note (the molto / non marks are in its numbers):
        // `vibrato_rules.plan`'s (onset, rate, half swing, rise 0, end)
        let shaped = o.vibrato && word(n, "vib_shape").is_some();
        match (number(n, "vib_hz"), number(n, "vib_cents")) {
            (Some(hz), Some(mut cents)) => {
                // a shape on a note the style leaves still (passagework: a swing of 0) is the
                // style's level shaped, as a molto mark there starts from it; a note marked
                // senza vibrato, or with a swing of 0 pinned, has nothing to shape
                if shaped && cents == 0.0 {
                    let ruled = matches!(
                        n.fields.get("vib_cents").map(|r| &r.from),
                        Some(Provenance::Planned { .. })
                    );
                    match style_level.filter(|_| ruled && word(n, "vib") != Some("non")) {
                        Some(level) => cents = level,
                        None => miss("vib_shape (the note's vibrato is none: nothing to shape)"),
                    }
                }
                vib_notes.push(json!([t0, hz, cents, 0.0, t1]));
            }
            // a mark or a pinned number alone: the player's own vibrato has no place for it
            _ if vib_asked => miss("vib (a vibrato style reads it: Planners)"),
            _ => {}
        }
        // what the note shapes inside itself, as the player's inputs: (onset, end, the SHARE:X
        // points), the note's own seconds in the take. The player holds each from the note's
        // start to its first point and from its last to the note's end.
        let plucked = matches!(stroke, "pizz" | "lh_pizz" | "snap" | "battuto");
        for &(key, input) in SHAPE_INPUTS {
            let Some(text) = word(n, key) else {
                continue;
            };
            let term = tutti_score::vocab::shape_term(key).expect("a shape term");
            let pts = tutti_score::vocab::shape_of(term, text)
                .map_err(|e| format!("{}: {key}: {e}", n.address))?;
            let unheard = match key {
                "vib_shape" | "vib_rate_shape" if !o.vibrato => {
                    Some(format!("{key} (the player's vibrato is off)"))
                }
                "bow_place_shape" | "bow_press_shape" if plucked => Some(format!(
                    "{key} (the note is plucked or struck: no bow on the string)"
                )),
                "trem_rate_shape" if plucked || word(n, "trem").is_none() => {
                    Some(format!("{key} (the note has no bowed tremolo)"))
                }
                _ => None,
            };
            match unheard {
                Some(why) => miss(&why),
                None => shapes.entry(input).or_default().push(json!([t0, t1, pts])),
            }
        }

        // the level through the note: the curve's points inside it, in its own seconds
        // (up to just before its end: a new dynamic at the next note is that note's, and the
        // fill's held point 1e-3 quarters before it is not a jump in this note's last moment)
        let (q0, q1) = (n.onset.to_f64(), (n.onset + n.beats).to_f64());
        let q_end = q1 - LEVEL_EDGE_Q;
        let mut pts = vec![(t0, level)];
        if q_end > q0 {
            for pt in p
                .part
                .levels
                .iter()
                .filter(|pt| pt.at > q0 && pt.at < q_end)
            {
                pts.push((t0 + (pt.at - q0) / (q1 - q0) * (t1 - t0), pt.value));
            }
            pts.push((t1, level_at(&p.part.levels, q_end).unwrap_or(level)));
        }
        segs.push(Seg {
            a: t0,
            b: t1,
            pts,
            lift,
            accent: has("accent").then_some((o.accent_vel, o.accent_s)),
            swell: if t1 - t0 >= swell_min_s {
                swell_vel
            } else {
                0.0
            },
        });
        notes.push((i, t0, t1));
    }
    // by time, a key up before a key down at the same instant (`ev.sort(key=(t_s, on))`)
    events.sort_by(|a, b| a.0.total_cmp(&b.0).then(a.1.cmp(&b.1)));
    let seconds = at(p.times_s[last - 1].1) + TAIL_S;
    let pairs = |v: &[(f64, f64)]| Value::Array(v.iter().map(|s| json!([s.0, s.1])).collect());
    let mut request = json!({
        "events": events.into_iter().map(|e| e.2).collect::<Vec<_>>(),
        "seconds": seconds,
        "seed": o.seed,
        "natural": o.natural,
        "vibrato": o.vibrato,
        "strokes": pairs(&strokes),
    });
    for (key, list) in [
        ("gestures", gestures),
        ("starts", starts),
        ("landings", landings),
        ("bow_dirs", bow_dirs),
        ("articulations", arts),
        ("tremolo", tremolo),
        ("trills", trills),
        ("chords", chords),
        ("hgliss", hgliss),
    ] {
        if !list.is_empty() {
            request[key] = Value::Array(list);
        }
    }
    for (kind, v) in &spans {
        request[*kind] = pairs(v);
    }
    // a style's vibrato is the whole take's or nobody's: the player holds a note's rate and
    // swing until the next one's (a note without its own would take the note before's)
    if vib_notes.len() == notes.len() {
        request["vibrato_notes"] = Value::Array(vib_notes);
    } else if !vib_notes.is_empty() {
        miss("vib_hz / vib_cents on some notes only (a vibrato style gives every note's)");
    }
    for (input, list) in shapes {
        request[input] = Value::Array(list);
    }
    let dynamic = Dynamic { segs };
    let wear = Wear {
        mute: wear_spans(&muted, &notes, seconds),
        tratto: wear_spans(&wood, &notes, seconds),
    };
    Ok(Lowered {
        request,
        dynamic: dynamic.moves().then_some(dynamic),
        wear,
        seconds,
        notes,
        unheard: unheard
            .into_iter()
            .map(|(k, n)| format!("{k} on {n} note{}", if n == 1 { "" } else { "s" }))
            .collect(),
        skipped: vec![],
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn seg(a: f64, b: f64, pts: &[(f64, f64)]) -> Seg {
        Seg {
            a,
            b,
            pts: pts.to_vec(),
            lift: 0.0,
            accent: None,
            swell: 0.0,
        }
    }

    #[test]
    fn the_curve_is_the_points_inside_each_note_and_nothing_between() {
        let fs = 100.0;
        let mut d = Dynamic {
            segs: vec![
                seg(0.1, 0.5, &[(0.1, 0.4), (0.5, 0.4)]),
                seg(1.0, 2.0, &[(1.0, 0.2), (1.5, 0.8), (2.0, 0.6)]),
            ],
        };
        assert!(d.moves());
        let y = d.samples(250, fs);
        assert_eq!(y[5], 0.0);
        assert!((y[30] - 0.4).abs() < 1e-12);
        assert_eq!(y[70], 0.0);
        assert!((y[125] - 0.5).abs() < 1e-9, "{}", y[125]);
        assert!((y[150] - 0.8).abs() < 1e-9);
        assert!((y[175] - 0.7).abs() < 1e-9);
        assert_eq!(y[220], 0.0);
        // a tenuto lifts the whole note, an accent its start, and nothing passes 1
        d.segs[0].lift = 0.05;
        d.segs[0].accent = Some((0.8, 0.15));
        let y = d.samples(250, fs);
        assert_eq!(y[10], 1.0);
        assert!(y[49] > 0.45 && y[49] < 0.55);
        // a flat take needs no curve
        let flat = Dynamic {
            segs: vec![seg(0.1, 0.5, &[(0.1, 0.4), (0.5, 0.4)])],
        };
        assert!(!flat.moves());
    }

    const PHRASE: &str = "\\tutti {\n  format = \"tutti-score 1.0\"\n  part vn violin solo\n}\n\n\
        vn = {\n  \\time 4/4 \\tempo 4 = 60\n  e'2\\mf fis'2 |\n  g'1 |\n}\n";

    fn lowered(text: &str, knobs: Value) -> Lowered {
        use crate::session::{Session, merge_knobs};
        use crate::{Library, session::Knobs};
        let lib = std::sync::Arc::new(Library::new(Library::default_root()).unwrap());
        let mut s = Session::from_text(lib, text).unwrap();
        s.set_knobs(merge_knobs(&Knobs::default(), &knobs).unwrap());
        let p = s.plan("vn").unwrap();
        lower(&p.planned, None, &p.opts).unwrap()
    }

    #[test]
    fn a_tempo_mark_on_a_rest_times_the_rest() {
        // a bar at 60 (4 s), a bar's rest at 120 (2 s): the next note 6 s after the first
        let text = "\\tutti {\n  format = \"tutti-score 1.0\"\n  part vn violin solo\n}\n\n\
            vn = {\n  \\time 4/4 \\tempo 4 = 60\n  e'4\\mf r2. |\n  \\tempo 4 = 120 r1 |\n  \
            g'1 |\n}\n";
        let low = lowered(text, json!({}));
        let on = |midi: i64| -> f64 {
            low.request["events"]
                .as_array()
                .unwrap()
                .iter()
                .find(|e| e["on"] == json!(true) && e["midi"] == json!(midi))
                .unwrap()["t_s"]
                .as_f64()
                .unwrap()
        };
        assert!((on(67) - on(64) - 6.0).abs() < 1e-9, "{}", on(67) - on(64));
    }

    #[test]
    fn a_note_s_shapes_go_to_the_player_in_the_take_s_seconds() {
        // no shape: nothing beside what the request had
        let low = lowered(PHRASE, json!({}));
        for (_, input) in SHAPE_INPUTS {
            assert!(low.request.get(*input).is_none(), "{input}");
        }
        // the second note still; the last still for its first quarter, grown to 1.5 x by its
        // third (at 60 the take's seconds are the quarters + the lead: notes at 0, 2 and 4 s)
        let text = PHRASE
            .replace("fis'2", "fis'2@{ vib_shape=\"0:0\" }")
            .replace(
                "g'1",
                "g'1@{ vib_shape=\"0.25:0 0.75:1.5\" vib_rate_shape=\"0:0.8 1:1.2\" \
                 bow_place_shape=\"0:0 1:-1\" bow_press_shape=\"1/2:1\" }",
            );
        let low = lowered(&text, json!({}));
        let r = &low.request;
        assert_eq!(
            r["vibrato_shapes"],
            json!([
                [LEAD_S + 2.0, LEAD_S + 4.0, [[0.0, 0.0]]],
                [LEAD_S + 4.0, LEAD_S + 8.0, [[0.25, 0.0], [0.75, 1.5]]],
            ])
        );
        assert_eq!(
            r["vibrato_rate_shapes"],
            json!([[LEAD_S + 4.0, LEAD_S + 8.0, [[0.0, 0.8], [1.0, 1.2]]]])
        );
        assert_eq!(
            r["bow_place_shapes"],
            json!([[LEAD_S + 4.0, LEAD_S + 8.0, [[0.0, 0.0], [1.0, -1.0]]]])
        );
        assert_eq!(
            r["bow_press_shapes"],
            json!([[LEAD_S + 4.0, LEAD_S + 8.0, [[0.5, 1.0]]]])
        );
        assert!(low.unheard.is_empty(), "{:?}", low.unheard);
        // the request is what the take is keyed on, and the player reads it
        let plain = lowered(PHRASE, json!({}));
        assert_ne!(low.content(), plain.content());
        let req: tutti_strings::player::perform::Request =
            serde_json::from_value(r.clone()).expect("the player's Request");
        assert_eq!(req.vibrato_shapes.len(), 2);
        // with the player's vibrato off there is nothing to shape, and the take says so; the
        // bow's shapes are still played
        let low = lowered(&text, json!({"player_vibrato": false}));
        assert!(low.request.get("vibrato_shapes").is_none());
        assert!(low.request.get("vibrato_rate_shapes").is_none());
        assert!(low.request.get("bow_place_shapes").is_some());
        assert!(low.unheard.iter().any(|u| u.starts_with("vib_shape")));
        assert!(low.unheard.iter().any(|u| u.starts_with("vib_rate_shape")));
        // a tremolo's rate needs a bowed tremolo; the bow's shapes a bow on the string
        let text = PHRASE
            .replace(
                "e'2",
                "e'2@{ trem=unmeasured trem_rate_shape=\"0:0.4 1:1.1\" }",
            )
            .replace("fis'2", "fis'2@{ trem_rate_shape=\"0:1\" }")
            .replace("g'1", "g'1@{ stroke=pizz bow_place_shape=\"0:1\" }");
        let low = lowered(&text, json!({}));
        assert_eq!(
            low.request["tremolo_rate_shapes"],
            json!([[LEAD_S, LEAD_S + 2.0, [[0.0, 0.4], [1.0, 1.1]]]])
        );
        assert!(low.request.get("bow_place_shapes").is_none());
        assert_eq!(low.unheard.len(), 2, "{:?}", low.unheard);
    }

    #[test]
    fn a_shape_vibrates_a_note_the_style_leaves_still() {
        // sixteenths at 120 are passagework to the style: no vibrato of its own
        let fast = "\\tutti {\n  format = \"tutti-score 1.0\"\n  part vn violin solo\n}\n\n\
            vn = {\n  \\time 4/4 \\tempo 4 = 120\n  e'16\\mf fis' g' a' b' a' g' fis' e'2 |\n}\n";
        let cents = |low: &Lowered, k: usize| low.request["vibrato_notes"][k][2].as_f64().unwrap();
        let low = lowered(fast, json!({"vibrato": "elman_1919"}));
        assert_eq!(cents(&low, 2), 0.0);
        let level = cents(&low, 8);
        assert!(level > 0.0);
        // with a shape of its own it vibrates at the style's level, shaped
        let text = fast.replace("g' a' b'", "g'@{ vib_shape=\"0:1\" } a' b'");
        let low = lowered(&text, json!({"vibrato": "elman_1919"}));
        assert!(cents(&low, 2) > 0.0);
        assert_eq!(cents(&low, 3), 0.0);
        assert!(low.unheard.is_empty(), "{:?}", low.unheard);
        // marked senza vibrato there is nothing to shape, and the take says so
        let text = fast.replace("g' a' b'", "g'@{ vib=non vib_shape=\"0:1\" } a' b'");
        let low = lowered(&text, json!({"vibrato": "elman_1919"}));
        assert_eq!(cents(&low, 2), 0.0);
        assert!(low.unheard.iter().any(|u| u.starts_with("vib_shape")));
    }

    #[test]
    fn a_style_s_vibrato_goes_to_the_player_note_by_note() {
        let low = lowered(PHRASE, json!({}));
        assert!(low.request.get("vibrato_notes").is_none());
        let low = lowered(PHRASE, json!({"vibrato": "elman_1919"}));
        let v = low.request["vibrato_notes"].as_array().expect("its notes");
        assert_eq!(v.len(), 3);
        // (onset, rate, half swing, rise 0, end), in the take's seconds
        assert!((v[0][0].as_f64().unwrap() - LEAD_S).abs() < 1e-9);
        assert!(v[0][1].as_f64().unwrap() > 3.0 && v[0][2].as_f64().unwrap() >= 0.0);
        assert_eq!(v[0][3], json!(0.0));
        assert!((v[2][4].as_f64().unwrap() - (LEAD_S + 8.0)).abs() < 1e-9);
        assert!(low.unheard.is_empty(), "{:?}", low.unheard);
        // a molto mark with no style to read it is not heard, and the take says so
        let text = PHRASE.replace("g'1", "g'1@{ vib=molto }");
        let low = lowered(&text, json!({}));
        assert!(
            low.unheard.iter().any(|u| u.starts_with("vib ")),
            "{:?}",
            low.unheard
        );
    }

    #[test]
    fn the_mute_goes_on_and_off_at_the_rests_middles() {
        let notes = [(0, 0.3, 1.0), (1, 2.0, 3.0), (2, 3.0, 4.0), (3, 5.0, 6.0)];
        let on = [false, true, true, false];
        assert_eq!(wear_spans(&on, &notes, 7.2), vec![(1.5, 4.5)]);
        let all = wear_spans(&[true; 4], &notes, 7.2);
        assert_eq!(all, vec![(0.0, 7.2)]);
        let wear = |mute: Vec<(f64, f64)>| Wear {
            mute,
            tratto: vec![],
        };
        assert_eq!(wear(all).runs(7.2), 1);
        assert_eq!(wear(vec![(1.5, 4.5)]).runs(7.2), 2);
        assert_eq!(Wear::default().runs(7.2), 1);
    }
}
