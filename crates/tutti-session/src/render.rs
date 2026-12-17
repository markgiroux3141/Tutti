//! Takes that don't start over (docs/orchestration/COMPOSER_APP.md C3): a part is cut where the
//! instrument has rested into silence, each piece is a take of its own keyed on everything that
//! makes its sound, and a piece already rendered is never rendered again. Only what an edit
//! changed is "dirty".
//!
//! A piece is lowered from its own first note (its request holds no time before it), so the
//! same bars keep the same key wherever they move; pieces are put back at their places and the
//! whole take is brought to -20 LUFS. A piece rendered alone starts from rest with the player's
//! state fresh (the hand's place, the bow's direction, the strings still), so a cut is kept only
//! where nothing would have carried over it: the rest is [`CUT_REST_S`] or longer **and** the
//! sound before it has rung down ([`RING_DB`]) by the time the next note starts. Where the ring
//! reaches the next note the passage is played through the rest as one piece (the user's call,
//! 2026-12-12: the texture first, longer passages recomputed).
//!
//! A piece's ring is only known once it has been rendered, so a render plans, computes the
//! first piece it lacks, measures its ring, and plans again: a piece whose ring crosses its
//! rest is joined to the next and played again as one.

use crate::dsp;
use crate::library::Instrument;
use crate::lower::{self, Lowered, Opts};
use crate::take;
use serde::Serialize;
use serde_json::json;
use std::collections::HashMap;
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};
use tutti_plan::service::PlannedPart;

/// The shortest rest a take may be cut at, seconds. design: under it the player carries the bow
/// and the hand over the rest anyway; provisional until heard.
pub const CUT_REST_S: f64 = 0.5;

/// A piece has rung down when its sound stays this far under its loudest [`RING_WINDOW_S`], dB
/// (design: the reverberation time's 60 dB, what "died away" means for a decay).
pub const RING_DB: f64 = -60.0;
pub const RING_WINDOW_S: f64 = 0.05;

/// The cost of a second of music, seconds, before any take has been timed in this process
/// (docs/orchestration/COMPOSER_APP_HANDOFF.md: "about 1-1.5 s per second of music a part").
pub const COST_PER_S: f64 = 1.3;

/// What a cached piece's sound depends on beside its content (the request, the level's curve,
/// what the instrument wears): the code (the build's hash: its family's, so neither family's
/// pieces move with the other's code) and the instrument's frozen data.
pub fn key(inst: &Instrument, content: &serde_json::Value) -> String {
    let code = if inst.is_wind() {
        env!("TUTTI_WIND_HASH")
    } else if inst.is_harp() {
        env!("TUTTI_HARP_HASH")
    } else {
        env!("TUTTI_TAKE_HASH")
    };
    let text = format!("{}|{}|{}|{}", code, inst.name, inst.frozen_hash, content);
    let fnv = |seed: u64| {
        let mut h = seed;
        for b in text.bytes() {
            h ^= b as u64;
            h = h.wrapping_mul(0x100000001b3);
        }
        h
    };
    format!(
        "{:016x}{:016x}",
        fnv(0xcbf29ce484222325),
        fnv(0x84222325cbf29ce4)
    )
}

/// How long a piece rings after its last note's end, seconds: the end of the last
/// [`RING_WINDOW_S`] at [`RING_DB`] or over, re the piece's loudest. Infinite when the piece
/// still sounds at its end (the tail was too short to hear it die).
pub fn ring_s(samples: &[f32], fs: f64, end_s: f64) -> f64 {
    let w = ((RING_WINDOW_S * fs) as usize).max(1);
    let power: Vec<f64> = samples
        .chunks(w)
        .map(|c| c.iter().map(|v| (*v as f64).powi(2)).sum::<f64>() / w as f64)
        .collect();
    let peak = power.iter().cloned().fold(0.0, f64::max);
    if peak <= 0.0 {
        return 0.0;
    }
    let floor = peak * 10f64.powf(RING_DB / 10.0);
    match power.iter().rposition(|p| *p >= floor) {
        Some(k) if k + 1 >= power.len() => f64::INFINITY,
        Some(k) => (((k + 1) * w) as f64 / fs - end_s).max(0.0),
        None => 0.0,
    }
}

/// The pieces' sound, raw (48 kHz, as the engine radiates it), with each piece's ring, in
/// memory and on disk; and each piece's channels (`take::Audio::channels`: W, X, Y, Z, and V,
/// T, R, S, U at second order), on disk where there is one (a room asks for them, the
/// listening take never does), else in memory. Four and nine are kept apart (`<key>.wxyz`,
/// `<key>.ch9`): the same piece's sound, two orders of its directions.
pub struct TakeCache {
    dir: Option<PathBuf>,
    mem: Mutex<HashMap<String, Arc<Vec<f32>>>>,
    rings: Mutex<HashMap<String, f64>>,
    channels: Mutex<HashMap<String, Arc<Vec<Vec<f32>>>>>,
}

impl TakeCache {
    /// `dir`: where pieces are kept between runs (None: memory only).
    pub fn new(dir: Option<PathBuf>) -> TakeCache {
        TakeCache {
            dir,
            mem: Mutex::default(),
            rings: Mutex::default(),
            channels: Mutex::default(),
        }
    }

    /// A piece's channels' name beside its key: `wxyz` for four (as before), `ch9` for nine.
    fn channels_ext(rows: usize) -> String {
        if rows == 4 {
            "wxyz".into()
        } else {
            format!("ch{rows}")
        }
    }

    /// Whether a piece's channels are kept, `rows` of them (4 or 9).
    pub fn has_channels(&self, key: &str, rows: usize) -> bool {
        let ext = Self::channels_ext(rows);
        match self.path(key, &ext) {
            Some(p) => p.is_file(),
            None => self
                .channels
                .lock()
                .unwrap_or_else(|e| e.into_inner())
                .contains_key(&format!("{key}.{ext}")),
        }
    }

    /// Keep a piece's channels (rows of one length; none: nothing kept). A piece's sound is
    /// the same with or without them, so they share its key: a piece composed without them
    /// is played once more, with them, when a room asks.
    pub fn put_channels(&self, key: &str, rows: Vec<Vec<f32>>) {
        if rows.is_empty() {
            return;
        }
        let ext = Self::channels_ext(rows.len());
        let Some(p) = self.path(key, &ext) else {
            self.channels
                .lock()
                .unwrap_or_else(|e| e.into_inner())
                .insert(format!("{key}.{ext}"), Arc::new(rows));
            return;
        };
        if let Some(d) = p.parent() {
            let _ = std::fs::create_dir_all(d);
        }
        // the number of rows, then row after row
        let mut bytes = Vec::with_capacity(4 + rows.iter().map(|r| r.len() * 4).sum::<usize>());
        bytes.extend_from_slice(&(rows.len() as u32).to_le_bytes());
        for v in rows.iter().flatten() {
            bytes.extend_from_slice(&v.to_le_bytes());
        }
        let _ = std::fs::write(p, bytes);
    }

    /// A rendered piece's `rows` channels (4: W, X, Y, Z; 9: and V, T, R, S, U; 48 kHz, Pa at
    /// 1 m). None: the instrument's body has no leans, or the piece isn't rendered with them.
    pub fn channels(&self, key: &str, rows: usize) -> Option<Arc<Vec<Vec<f32>>>> {
        let ext = Self::channels_ext(rows);
        let Some(p) = self.path(key, &ext) else {
            return self
                .channels
                .lock()
                .unwrap_or_else(|e| e.into_inner())
                .get(&format!("{key}.{ext}"))
                .cloned();
        };
        let bytes = std::fs::read(p).ok()?;
        let (head, body) = bytes.split_at_checked(4)?;
        let k = u32::from_le_bytes([head[0], head[1], head[2], head[3]]) as usize;
        if k != rows || body.len() % (4 * k) != 0 {
            return None;
        }
        let all: Vec<f32> = body
            .chunks_exact(4)
            .map(|c| f32::from_le_bytes([c[0], c[1], c[2], c[3]]))
            .collect();
        let n = all.len() / k;
        Some(Arc::new(
            all.chunks(n.max(1)).map(<[f32]>::to_vec).collect(),
        ))
    }

    fn path(&self, key: &str, ext: &str) -> Option<PathBuf> {
        self.dir.as_ref().map(|d| d.join(format!("{key}.{ext}")))
    }

    pub fn has(&self, key: &str) -> bool {
        self.mem
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .contains_key(key)
            || self.path(key, "f32").is_some_and(|p| p.is_file())
    }

    pub fn get(&self, key: &str) -> Option<Arc<Vec<f32>>> {
        if let Some(a) = self.mem.lock().unwrap_or_else(|e| e.into_inner()).get(key) {
            return Some(a.clone());
        }
        let bytes = std::fs::read(self.path(key, "f32")?).ok()?;
        let a: Arc<Vec<f32>> = Arc::new(
            bytes
                .chunks_exact(4)
                .map(|c| f32::from_le_bytes([c[0], c[1], c[2], c[3]]))
                .collect(),
        );
        self.mem
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .insert(key.to_string(), a.clone());
        Some(a)
    }

    /// A rendered piece's ring, seconds (infinite: it still sounds at its end). None: the piece
    /// isn't rendered, or was kept before rings were.
    pub fn ring(&self, key: &str) -> Option<f64> {
        if let Some(r) = self
            .rings
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .get(key)
        {
            return Some(*r);
        }
        let text = std::fs::read_to_string(self.path(key, "ring")?).ok()?;
        let r = match text.trim() {
            "inf" => f64::INFINITY,
            t => t.parse().ok()?,
        };
        self.rings
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .insert(key.to_string(), r);
        Some(r)
    }

    pub fn put(&self, key: &str, samples: Vec<f32>, ring_s: f64) -> Arc<Vec<f32>> {
        if let Some(p) = self.path(key, "f32") {
            if let Some(d) = p.parent() {
                let _ = std::fs::create_dir_all(d);
            }
            let mut bytes = Vec::with_capacity(samples.len() * 4);
            for v in &samples {
                bytes.extend_from_slice(&v.to_le_bytes());
            }
            let _ = std::fs::write(p, bytes);
        }
        if let Some(p) = self.path(key, "ring") {
            let text = if ring_s.is_finite() {
                format!("{ring_s}")
            } else {
                "inf".to_string()
            };
            let _ = std::fs::write(p, text);
        }
        self.rings
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .insert(key.to_string(), ring_s);
        let a = Arc::new(samples);
        self.mem
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .insert(key.to_string(), a.clone());
        a
    }
}

/// A piece of a take: the part's notes `first..last`, played as a take of its own.
#[derive(Clone, Debug, Serialize)]
pub struct Piece {
    pub first: usize,
    pub last: usize,
    /// where it starts in the part, seconds from the part's first onset (its first note's)
    pub start_s: f64,
    /// its first onset to its last note's end, seconds
    pub music_s: f64,
    /// what a render of it computes: the music with its lead-in and its ring, each way the
    /// instrument is worn in it, seconds (the cost's measure, `COST_PER_S`)
    pub take_s: f64,
    pub key: String,
    /// rendered before: nothing to compute
    pub cached: bool,
    /// the rests inside it a cut was tried at and given up, the sound ringing through them
    pub rung_through: usize,
    /// a ring-out's last piece: how long the engine runs on past the request's end with the
    /// player held (`take::held`), seconds; 0 for every other piece
    pub hold_s: f64,
    #[serde(skip)]
    pub lowered: Lowered,
}

/// Cut the notes `first..last` (None: the whole part) into pieces and lower each: at each rest
/// of [`CUT_REST_S`] or more, unless the piece before it is known to ring into the next note.
/// A piece that repeats an earlier one note for note plays with the next seed, so a repeated
/// bar is not the same performance twice.
pub fn pieces(
    p: &PlannedPart,
    inst: &Instrument,
    window: Option<(usize, usize)>,
    opts: &Opts,
    cache: &TakeCache,
) -> Result<Vec<Piece>, String> {
    let n = p.part.notes.len();
    let (first, last) = window.unwrap_or((0, n));
    if first >= last || last > n {
        return Err(if n == 0 {
            "nothing to play: the part has no notes".to_string()
        } else {
            format!("nothing to play: notes {first}..{last} of {n}")
        });
    }
    let rest = |i: usize| p.times_s[i].0 - p.times_s[i - 1].1;
    let mut ends: Vec<usize> = (first + 1..last)
        .filter(|&i| rest(i) >= CUT_REST_S)
        .collect();
    ends.push(last);
    let t_origin = p.times_s[0].0;
    let mut seen: HashMap<String, u64> = HashMap::new();
    let mut out = vec![];
    let (mut a, mut k) = (first, 0);
    while a < last {
        let mut rung_through = 0;
        let (b, lowered, key, plain, hold_s) = loop {
            let b = ends[k];
            // the piece's own content (seed apart) says which repeat it is
            let mut lowered = lowered(p, inst, Some((a, b)), &opts.seeded(0))?;
            let plain = lowered.content().to_string();
            let repeat = seen.get(&plain).copied().unwrap_or(0);
            lowered.request["seed"] = json!(opts.seed + repeat);
            // a take that rings out: its last piece is the same request, run on past its end
            // (another sound to keep, so another key); a wind's breath has stopped there and
            // its tube has rung down inside the take's tail: nothing to hold (`wind`)
            let hold_s = if opts.ring_out && b == last && !inst.is_wind() {
                lower::RING_OUT_MAX_S - lower::TAIL_S
            } else {
                0.0
            };
            let key = if hold_s > 0.0 {
                key(inst, &json!({"take": lowered.content(), "hold_s": hold_s}))
            } else {
                key(inst, &lowered.content())
            };
            // its ring reaches the next note: no cut here, the passage goes on through the rest
            if b < last && cache.ring(&key).is_some_and(|r| r > rest(b)) {
                k += 1;
                rung_through += 1;
                continue;
            }
            break (b, lowered, key, plain, hold_s);
        };
        *seen.entry(plain).or_default() += 1;
        out.push(Piece {
            first: a,
            last: b,
            start_s: p.times_s[a].0 - t_origin,
            music_s: p.times_s[b - 1].1 - p.times_s[a].0,
            take_s: lowered.work_s() + hold_s * lowered.wear.runs(lowered.seconds) as f64,
            cached: cache.has(&key),
            rung_through,
            hold_s,
            key,
            lowered,
        });
        a = b;
        k += 1;
    }
    Ok(out)
}

/// The notes `window` of a part lowered for its instrument: a bowed string's `Request`, a wind's
/// line.
pub fn lowered(
    p: &PlannedPart,
    inst: &Instrument,
    window: Option<(usize, usize)>,
    opts: &Opts,
) -> Result<Lowered, String> {
    if inst.is_wind() {
        let player = inst.wind_player()?;
        crate::lower_wind::lower(p, window, opts, &player)
    } else if inst.is_harp() {
        let engine = inst.harp_engine()?;
        crate::lower_harp::lower(p, window, opts, &engine.harp, tutti_harp::player::TAIL_S)
    } else {
        lower::lower(p, window, opts)
    }
}

/// Where a render is.
#[derive(Clone, Debug, Default, Serialize)]
pub struct Progress {
    /// the pieces to compute and how many are done
    pub pieces: usize,
    pub done: usize,
    /// seconds of sound to compute, and computed
    pub music_s: f64,
    pub done_s: f64,
    /// the piece being computed: its seconds of sound
    pub current_s: f64,
}

/// A finished take of a part (or of some of its notes).
#[derive(Clone, Debug, Serialize)]
pub struct Take {
    #[serde(skip)]
    pub samples: Arc<Vec<f32>>,
    pub fs: u32,
    pub seconds: f64,
    /// the part's time (seconds from its first onset) at the take's start
    pub origin_s: f64,
    /// each note played: (its index in the part, onset, end), seconds in the take
    pub notes: Vec<(usize, f64, f64)>,
    /// the player's own plan per note played: (index, string, finger, position), strings from 0
    pub places: Vec<Played>,
    /// what the score asks that the take doesn't play yet
    pub unheard: Vec<String>,
    /// the notes the player left out: (index in the part, the note's address). The player
    /// has no place for such a note (no string reaches it, or none inside the hand's reach
    /// with what else is held) and plays nothing there.
    pub skipped: Vec<(usize, String)>,
    pub pieces: Vec<Piece>,
    /// how many pieces were computed for it (the rest came from the cache)
    pub computed: usize,
    /// the time the computing took, and the sound it computed
    pub cost_s: f64,
    pub computed_music_s: f64,
    /// the gain that brought it to -20 LUFS (None: silence)
    pub gain: Option<f64>,
    /// a take that rings out (`lower::Opts::ring_out`): how long its last note rings before
    /// the take ends, seconds (infinite: it had not rung down in `lower::RING_OUT_MAX_S`)
    pub ring_out_s: Option<f64>,
    /// its pieces' channels, how many (0: not asked for, or the body has no leans; 4 or 9)
    pub channel_rows: usize,
}

/// A take that rings out ends on a fade this long, seconds: its end is [`RING_DB`] under the
/// piece's loudest, and the fade takes that last step to nothing.
pub const RING_OUT_FADE_S: f64 = RING_WINDOW_S;

/// The samples kept of a ring-out's last piece: to its last note's end, then what rings
/// (`ring_s`, at least `lower::TAIL_S`) and the fade.
fn rung_out(len: usize, fs: f64, end_s: f64, ring_s: f64) -> usize {
    if !ring_s.is_finite() {
        return len;
    }
    let keep_s = end_s + (ring_s + RING_OUT_FADE_S).max(lower::TAIL_S);
    len.min((keep_s * fs).ceil() as usize)
}

/// The fade that ends a ring-out: the gains of the last samples of `len` (a raised cosine
/// down to nothing), from the sample they start at.
fn fade_out(len: usize, fs: f64) -> (usize, Vec<f64>) {
    let n = ((RING_OUT_FADE_S * fs) as usize).min(len);
    let gains = (0..n)
        .map(|i| 0.5 * (1.0 + (std::f64::consts::PI * (i + 1) as f64 / n as f64).cos()))
        .collect();
    (len - n, gains)
}

/// How many pieces a render computes side by side: `$TUTTI_JOBS`, else the machine's cores
/// (half its threads, where each core has two), at least one. A piece is one core's work.
pub fn jobs() -> usize {
    std::env::var("TUTTI_JOBS")
        .ok()
        .and_then(|v| v.trim().parse::<usize>().ok())
        .filter(|n| *n > 0)
        .unwrap_or_else(|| std::thread::available_parallelism().map_or(1, |n| n.get() / 2))
        .max(1)
}

/// Render the notes `window` of a planned part (None: all), computing only the pieces the
/// cache doesn't hold, [`jobs`] of them side by side. `progress` is called before each batch
/// of computed pieces and at the end; `cancel` stops it between batches. `directions`: the
/// take is going into a room, so every piece's channels are computed too ([`channels`]: W, X,
/// Y, Z, and V, T, R, S, U where the body has order-2 leans and `opts.first_order` is off);
/// off while composing (the user's call, 2026-12-14: they cost compute and
/// the listening take is the same sound). A piece the cache holds without its channels is
/// played again for them.
#[allow(clippy::too_many_arguments)]
pub fn render(
    p: &PlannedPart,
    inst: &Instrument,
    window: Option<(usize, usize)>,
    opts: &Opts,
    cache: &TakeCache,
    progress: &dyn Fn(&Progress),
    cancel: &AtomicBool,
    directions: bool,
) -> Result<Take, String> {
    render_by(
        p,
        inst,
        window,
        opts,
        cache,
        progress,
        cancel,
        directions,
        jobs(),
    )
}

/// [`render`] with `jobs` pieces computed side by side.
///
/// The take is the same to the sample whatever `jobs` is. A piece's sound depends on its key
/// alone (its content and seed), and the plan that ends a render is the one plan in which
/// every piece is rendered and none rings into the next: at each start the first rest the
/// passage before it does not ring across, whichever pieces were computed on the way. Side
/// by side, a piece may be computed that a neighbour's ring then joins to it (one at a time
/// it would not have been): its cores' time is lost, not the take's.
#[allow(clippy::too_many_arguments)]
pub fn render_by(
    p: &PlannedPart,
    inst: &Instrument,
    window: Option<(usize, usize)>,
    opts: &Opts,
    cache: &TakeCache,
    progress: &dyn Fn(&Progress),
    cancel: &AtomicBool,
    directions: bool,
    jobs: usize,
) -> Result<Take, String> {
    let fs = dsp::FS_OUT as f64;
    let mut prog = Progress::default();
    let started = std::time::Instant::now();
    // the instrument's player and engine: a bowed string's, or a wind's
    enum Engine<'a> {
        Strings(
            Arc<tutti_strings::spec::InstrumentSpec>,
            &'a tutti_strings::player::profile::PlayerProfile,
        ),
        Wind(
            Arc<tutti_woodwind::player::PlayerSpec>,
            Arc<tutti_woodwind::spec::WindSpec>,
        ),
        Harp(
            Arc<crate::harp::HarpPlayer>,
            Arc<tutti_harp::take::Instrument>,
        ),
    }
    let (engine, toward, rows) = if inst.is_harp() {
        if directions && opts.first_order {
            return Err("the harp's channels are second order (9): no --order 1".into());
        }
        let rows = if directions { crate::harp::CHANNELS } else { 0 };
        (
            Engine::Harp(inst.harp_player()?, inst.harp_engine()?),
            directions,
            rows,
        )
    } else if inst.is_wind() {
        if directions && opts.first_order {
            return Err(
                "a wind's channels are its two sources at second order (18): no --order 1".into(),
            );
        }
        let rows = if directions { crate::wind::CHANNELS } else { 0 };
        (
            Engine::Wind(inst.wind_player()?, inst.wind_spec()?),
            directions,
            rows,
        )
    } else {
        let mut spec = inst.spec()?;
        let toward = directions && !spec.body.leans.is_empty();
        if toward && opts.first_order && !spec.body.leans2.is_empty() {
            // today's four (`tutti_strings::spec::Take::first_order`): the sound is the same
            let mut s = (*spec).clone();
            s.body.leans2.clear();
            spec = std::sync::Arc::new(s);
        }
        let rows = match (toward, spec.body.leans2.is_empty()) {
            (false, _) => 0,
            (true, true) => 4,
            (true, false) => 9,
        };
        (Engine::Strings(spec, inst.profile()?), toward, rows)
    };
    let play = |piece: &Piece| -> Result<(), String> {
        let low = &piece.lowered;
        let a = match &engine {
            Engine::Strings(spec, profile) => take::render_ringing(
                profile,
                spec,
                &low.request,
                low.dynamic.as_ref(),
                &low.wear,
                false,
                toward,
                piece.hold_s,
            )?,
            Engine::Wind(player, spec) => {
                crate::wind::render(player, spec, &low.request, false, toward)?
            }
            Engine::Harp(player, engine) => {
                crate::harp::render(engine, player, &low.request, false, toward, piece.hold_s)?
            }
        };
        let end_s = low.notes.last().map_or(0.0, |n| n.2);
        let ring = ring_s(&a.samples, fs, end_s);
        cache.put_channels(&piece.key, a.channels);
        cache.put(&piece.key, a.samples, ring);
        Ok(())
    };
    // compute what is missing, a batch at a time: a new piece's ring may join it to the next
    let pieces = loop {
        let ps = pieces(p, inst, window, opts, cache)?;
        let mut todo: Vec<&Piece> = vec![];
        for x in &ps {
            let lacks = !x.cached || (toward && !cache.has_channels(&x.key, rows));
            if lacks && !todo.iter().any(|t| t.key == x.key) {
                todo.push(x);
            }
        }
        prog.pieces = prog.done + todo.len();
        prog.music_s = prog.done_s + todo.iter().map(|x| x.take_s).sum::<f64>();
        if todo.is_empty() {
            break ps;
        }
        if cancel.load(Ordering::Relaxed) {
            return Err("cancelled".into());
        }
        let batch = &todo[..todo.len().min(jobs.max(1))];
        let batch_s: f64 = batch.iter().map(|x| x.take_s).sum();
        prog.current_s = batch_s;
        progress(&prog);
        if let [piece] = batch {
            play(piece)?;
        } else {
            let done: Vec<Result<(), String>> = std::thread::scope(|s| {
                let playing: Vec<_> = batch
                    .iter()
                    .map(|piece| {
                        let play = &play;
                        s.spawn(move || play(piece))
                    })
                    .collect();
                playing
                    .into_iter()
                    .map(|h| {
                        h.join()
                            .unwrap_or_else(|_| Err("a piece's render panicked".into()))
                    })
                    .collect()
            });
            for d in done {
                d?;
            }
        }
        prog.done += batch.len();
        prog.done_s += batch_s;
    };
    let origin_s = pieces[0].start_s - lower::LEAD_S;
    let mut mix: Vec<f64> = vec![];
    let mut notes = vec![];
    let mut places = vec![];
    let mut unheard: Vec<String> = vec![];
    let mut skipped = vec![];
    let mut ring_out_s = None;
    for (k, piece) in pieces.iter().enumerate() {
        let audio = cache
            .get(&piece.key)
            .ok_or("a rendered piece is gone from the cache")?;
        // the piece's own lead-in sits before its first note: put its first sample there
        let offset_s = piece.start_s - lower::LEAD_S - origin_s;
        let at = (offset_s * fs).round() as usize;
        let mut keep = audio.len();
        if opts.ring_out && k + 1 == pieces.len() {
            let end_s = piece.lowered.notes.last().map_or(0.0, |n| n.2);
            let ring = cache.ring(&piece.key).unwrap_or(f64::INFINITY);
            keep = rung_out(audio.len(), fs, end_s, ring);
            ring_out_s = Some(ring);
        }
        if mix.len() < at + keep {
            mix.resize(at + keep, 0.0);
        }
        for (i, v) in audio[..keep].iter().enumerate() {
            mix[at + i] += *v as f64;
        }
        for (i, t0, t1) in &piece.lowered.notes {
            notes.push((*i, t0 + offset_s, t1 + offset_s));
        }
        for u in &piece.lowered.unheard {
            if !unheard.contains(u) {
                unheard.push(u.clone());
            }
        }
        // the player's plan, asked again from the player alone (no engine), which is cheap;
        // a note it holds no place for was not played (a wind's: no fingering, the lowering's)
        let low = &piece.lowered;
        skipped.extend(
            low.skipped
                .iter()
                .map(|&i| (i, p.part.notes[i].address.clone())),
        );
        if let Engine::Strings(_, profile) = &engine
            && let Ok(pl) = take::places(profile, &low.request, low.dynamic.as_ref())
        {
            let (played, left) = played(&low.notes, &pl);
            places.extend(played);
            skipped.extend(
                left.into_iter()
                    .map(|i| (i, p.part.notes[i].address.clone())),
            );
        }
    }
    prog.current_s = 0.0;
    progress(&prog);
    if ring_out_s.is_some() {
        let (from, gains) = fade_out(mix.len(), fs);
        for (v, g) in mix[from..].iter_mut().zip(gains) {
            *v *= g;
        }
    }
    let (samples, gain) = match dsp::normalize(&mix, dsp::FS_OUT, dsp::LUFS) {
        Some((y, g)) => (y, Some(g)),
        None => (mix, None),
    };
    Ok(Take {
        seconds: samples.len() as f64 / fs,
        samples: Arc::new(samples.iter().map(|v| *v as f32).collect()),
        fs: dsp::FS_OUT,
        origin_s,
        notes,
        places,
        unheard,
        skipped,
        pieces,
        computed: prog.done,
        cost_s: started.elapsed().as_secs_f64(),
        computed_music_s: prog.done_s,
        gain,
        ring_out_s,
        channel_rows: rows,
    })
}

/// A finished take's channels from its pieces' (48 kHz, Pa at 1 m: as the engine radiates
/// them, never brought to a loudness), laid out as the take's own samples are: W, X, Y, Z, and
/// V, T, R, S, U at second order (`Take::channel_rows`). Toward the unit vector u in the
/// instrument's frame the take sounds as W + u . (X, Y, Z) (+ Y2(u) . (V, T, R, S, U),
/// `tutti_strings::modal::order2`); toward the top, W + Z (+ R), it is the take's own sound
/// before its gain. For a room, which places the instrument and turns it (`tutti.rooms.scene`).
pub fn channels(t: &Take, cache: &TakeCache) -> Result<Vec<Vec<f32>>, String> {
    let fs = t.fs as f64;
    let origin_s = t.pieces.first().map_or(0.0, |p| p.start_s) - lower::LEAD_S;
    let mut mix: Vec<Vec<f32>> = vec![];
    for piece in &t.pieces {
        let rows = cache.channels(&piece.key, t.channel_rows).ok_or(
            "a piece has no channels: the take was not asked for them, or the body has no leans",
        )?;
        let at = ((piece.start_s - lower::LEAD_S - origin_s) * fs).round() as usize;
        mix.resize(rows.len().max(mix.len()), vec![]);
        for (out, x) in mix.iter_mut().zip(rows.iter()) {
            if out.len() < at + x.len() {
                out.resize(at + x.len(), 0.0);
            }
            for (o, v) in out[at..].iter_mut().zip(x) {
                *o += *v;
            }
        }
    }
    // the take's own length (a ring-out's last piece is cut back to what sounds), and its end
    let n = t.samples.len();
    for out in &mut mix {
        out.resize(n, 0.0);
        if t.ring_out_s.is_some() {
            let (from, gains) = fade_out(n, fs);
            for (v, g) in out[from..].iter_mut().zip(gains) {
                *v = (*v as f64 * g) as f32;
            }
        }
    }
    Ok(mix)
}

/// A played note's place: (the note's index, string, finger, position).
pub type Played = (usize, i32, i32, i32);

/// A piece's notes against the player's plan for it: each played note's place, and the notes
/// the plan has nothing for.
pub fn played(notes: &[(usize, f64, f64)], plan: &[take::Place]) -> (Vec<Played>, Vec<usize>) {
    let (mut places, mut left) = (vec![], vec![]);
    for (i, t0, _t1) in notes {
        match plan.iter().find(|q| (q.0 - t0).abs() < 1e-6) {
            Some(q) => places.push((*i, q.2, q.3, q.5)),
            None => left.push(*i),
        }
    }
    (places, left)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_sketch_s_notes_are_in_the_player_s_plan() {
        // each sketch lowered and performed by the player alone (no engine): a note the plan
        // leaves out would be told under the take as not played, and none is
        use crate::session::Session;
        let lib = Arc::new(crate::Library::new(crate::Library::default_root()).unwrap());
        let dir = crate::Library::default_root().join("data/scores/sketches");
        let mut seen = 0;
        for f in std::fs::read_dir(dir).unwrap().flatten() {
            let path = f.path();
            let name = path.to_string_lossy().to_string();
            if !name.ends_with(".ly") || name.ends_with(".edits.ly") {
                continue;
            }
            let s = Session::open(lib.clone(), &name).unwrap();
            for part in s.parts() {
                let p = s.plan(&part.id).unwrap();
                if p.instrument.is_wind() || p.instrument.is_harp() {
                    // a wind's: every note has a fingering; the harp's: a string, the pedals
                    // set
                    let low = lowered(&p.planned, &p.instrument, None, &p.opts).unwrap();
                    assert!(low.skipped.is_empty(), "{name} {}", part.id);
                    seen += low.notes.len();
                    continue;
                }
                let low = lower::lower(&p.planned, None, &p.opts).unwrap();
                let plan = take::places(&p.instrument.profile, &low.request, low.dynamic.as_ref())
                    .unwrap();
                let (_, left) = played(&low.notes, &plan);
                assert!(left.is_empty(), "{name} {}: {left:?}", part.id);
                seen += low.notes.len();
            }
        }
        assert!(seen > 50, "{seen} notes");
    }

    #[test]
    fn a_room_asks_for_the_channels_a_composed_piece_lacks() {
        // composing: no channels, the cache holds the sound alone. A room's render of the same
        // notes plays the piece once more for its channels, the sound the same to the bit, and
        // after that nothing is computed either way
        use crate::session::Session;
        let lib = Arc::new(crate::Library::new(crate::Library::default_root()).unwrap());
        let file = crate::Library::default_root().join("data/scores/sketches/level_scales.ly");
        let s = Session::open(lib, file).unwrap();
        let p = s.plan("violin").unwrap();
        let cache = TakeCache::new(None);
        let go_by = |directions: bool, first_order: bool| {
            let mut opts = p.opts.clone();
            opts.first_order = first_order;
            render(
                &p.planned,
                &p.instrument,
                Some((0, 2)),
                &opts,
                &cache,
                &|_| {},
                &AtomicBool::new(false),
                directions,
            )
            .unwrap()
        };
        let go = |directions: bool| go_by(directions, false);
        let composed = go(false);
        assert_eq!(composed.computed, 1);
        assert!(channels(&composed, &cache).is_err());
        let for_a_room = go(true);
        assert_eq!(for_a_room.computed, 1);
        assert!(for_a_room.samples == composed.samples);
        let rows = channels(&for_a_room, &cache).unwrap();
        let nine = !p.instrument.spec().unwrap().body.leans2.is_empty();
        assert_eq!(rows.len(), if nine { 9 } else { 4 });
        assert_eq!(rows.len(), for_a_room.channel_rows);
        assert!(rows.iter().all(|r| r.len() == for_a_room.samples.len()));
        // toward the top, W + Z (+ R with nine), the channels are the take before its gain
        let g = for_a_room.gain.unwrap() as f32;
        let peak = composed.samples.iter().fold(0.0f32, |a, v| a.max(v.abs()));
        let top = |rows: &[Vec<f32>], i: usize| {
            rows[0][i] + rows[3][i] + if rows.len() == 9 { rows[6][i] } else { 0.0 }
        };
        for (i, v) in for_a_room.samples.iter().enumerate() {
            assert!((top(&rows, i) * g - v).abs() < 1e-4 * peak);
        }
        assert_eq!(go(true).computed, 0);
        assert_eq!(go(false).computed, 0);
        // today's four beside the nine: the piece is played once more for them (its own
        // channels file), the same sound; X, Y, Z are the nine's, toward the top again the take
        if nine {
            let four = go_by(true, true);
            assert_eq!((four.computed, four.channel_rows), (1, 4));
            assert!(four.samples == composed.samples);
            let r4 = channels(&four, &cache).unwrap();
            assert_eq!(r4.len(), 4);
            for c in 1..4 {
                assert!(r4[c] == rows[c], "{c}");
            }
            for (i, v) in four.samples.iter().enumerate() {
                assert!((top(&r4, i) * g - v).abs() < 1e-4 * peak);
            }
            assert_eq!(go_by(true, true).computed, 0);
            assert_eq!(go(true).computed, 0);
        }
    }

    #[test]
    fn pieces_side_by_side_are_the_take_one_at_a_time() {
        // a part cut at its rests, its pieces computed one after another and then four at a
        // time (each from an empty cache): the same pieces, the same take and the same
        // channels, to the sample
        use crate::session::Session;
        let lib = Arc::new(crate::Library::new(crate::Library::default_root()).unwrap());
        let file = crate::Library::default_root().join("data/scores/sketches/violin_rests.ly");
        let s = Session::open(lib, file).unwrap();
        let id = s.parts()[0].id.clone();
        let p = s.plan(&id).unwrap();
        let go = |jobs: usize| {
            let cache = TakeCache::new(None);
            let t = render_by(
                &p.planned,
                &p.instrument,
                None,
                &p.opts,
                &cache,
                &|_| {},
                &AtomicBool::new(false),
                true,
                jobs,
            )
            .unwrap();
            let rows = channels(&t, &cache).unwrap();
            (t, rows)
        };
        let (one, one_rows) = go(1);
        let (four, four_rows) = go(4);
        assert!(one.pieces.len() >= 2, "{} piece", one.pieces.len());
        let keys = |t: &Take| t.pieces.iter().map(|x| x.key.clone()).collect::<Vec<_>>();
        assert_eq!(keys(&one), keys(&four));
        assert!(one.samples == four.samples);
        assert!(one_rows == four_rows);
        assert_eq!(one.gain, four.gain);
        // side by side, no fewer pieces were computed (one joined to its neighbour is lost)
        assert!(four.computed >= one.computed);
    }

    #[test]
    fn a_take_that_rings_out_is_the_take_and_then_its_ring() {
        // the same part plain and rung out: the pieces before the last are the same pieces,
        // the sound is the same to the sample up to where the plain take ends (the request
        // is the same: the engine runs on with the player held), and the take ends rung
        // down, on nothing
        use crate::session::Session;
        let lib = Arc::new(crate::Library::new(crate::Library::default_root()).unwrap());
        let file = crate::Library::default_root().join("data/scores/sketches/violin_rests.ly");
        let s = Session::open(lib, file).unwrap();
        let id = s.parts()[0].id.clone();
        let p = s.plan(&id).unwrap();
        let go = |ring_out: bool| {
            let cache = TakeCache::new(None);
            let mut opts = p.opts.clone();
            opts.ring_out = ring_out;
            let t = render_by(
                &p.planned,
                &p.instrument,
                None,
                &opts,
                &cache,
                &|_| {},
                &AtomicBool::new(false),
                true,
                4,
            )
            .unwrap();
            let rows = channels(&t, &cache).unwrap();
            (t, rows)
        };
        let (plain, plain_rows) = go(false);
        let (rung, rung_rows) = go(true);
        let keys = |t: &Take| t.pieces.iter().map(|x| x.key.clone()).collect::<Vec<_>>();
        let (a, b) = (keys(&plain), keys(&rung));
        assert!(a.len() >= 2 && a.len() == b.len());
        assert_eq!(a[..a.len() - 1], b[..b.len() - 1]);
        assert_ne!(a.last(), b.last());
        assert!(plain.ring_out_s.is_none());
        let ring = rung.ring_out_s.unwrap();
        assert!(ring.is_finite() && ring > 0.0, "{ring}");
        // the channels are pascals (no take's gain): equal until the plain take's last 0.1 s,
        // where its own end is (the resampler's edge) and the rung take's fade may be
        let fs = plain.fs as usize;
        let n = plain.samples.len().min(rung.samples.len()) - fs / 10;
        assert!(n > fs);
        for (x, y) in plain_rows.iter().zip(&rung_rows) {
            assert!(x[..n] == y[..n]);
        }
        // it ends on nothing, and no sooner than the plain take's ring
        assert!(rung.samples.len() + fs / 10 >= plain.samples.len());
        assert_eq!(*rung.samples.last().unwrap(), 0.0);
        assert!(rung_rows.iter().all(|x| *x.last().unwrap() == 0.0));
        let keep = rung_out(10 * fs, fs as f64, 2.0, 0.5);
        assert_eq!(keep, ((2.0 + lower::TAIL_S) * fs as f64).ceil() as usize);
        assert_eq!(rung_out(10 * fs, fs as f64, 2.0, f64::INFINITY), 10 * fs);
        assert_eq!(rung_out(3 * fs, fs as f64, 2.0, 4.0), 3 * fs);
    }

    #[test]
    fn a_note_the_plan_leaves_out_is_named() {
        let notes = [(4, 0.3, 0.8), (5, 0.8, 1.3), (6, 1.3, 2.0)];
        let plan = [(0.3, 60, 1, 2, 0, 1, false), (1.3, 64, 2, 1, 0, 1, true)];
        let (places, left) = played(&notes, &plan);
        assert_eq!(places, vec![(4, 1, 2, 1), (6, 2, 1, 1)]);
        assert_eq!(left, vec![5]);
    }

    /// A tone that decays 60 dB every `t60` seconds from `end_s` on.
    fn decaying(seconds: f64, end_s: f64, t60: f64) -> Vec<f32> {
        let fs = 48_000.0;
        (0..(seconds * fs) as usize)
            .map(|i| {
                let t = i as f64 / fs;
                let env = if t < end_s {
                    1.0
                } else {
                    10f64.powf(-3.0 * (t - end_s) / t60)
                };
                (env * (2.0 * std::f64::consts::PI * 440.0 * t).sin()) as f32
            })
            .collect()
    }

    #[test]
    fn the_ring_is_the_time_to_fall_60_db_and_endless_when_cut_off() {
        let r = ring_s(&decaying(3.0, 1.0, 0.8), 48_000.0, 1.0);
        assert!((r - 0.8).abs() < 2.0 * RING_WINDOW_S, "{r}");
        // still sounding at the end: the tail was too short to say
        assert!(ring_s(&decaying(3.0, 1.0, 4.0), 48_000.0, 1.0).is_infinite());
        assert_eq!(ring_s(&[0.0; 4800], 48_000.0, 0.05), 0.0);
    }

    #[test]
    fn a_ring_is_kept_with_its_piece() {
        let c = TakeCache::new(None);
        assert_eq!(c.ring("k"), None);
        c.put("k", vec![0.0; 8], f64::INFINITY);
        assert_eq!(c.ring("k"), Some(f64::INFINITY));
        assert!(c.has("k"));
    }
}
