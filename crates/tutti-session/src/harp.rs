//! The harp's take (docs/strings/HARP_RUST_PLAN.md HR4): the lowered notes to sound, in Rust
//! alone. The harpist (`tutti_harp::player`, `tutti/strings/harp/player.py`) plans each finger,
//! the harp plays them (`tutti_harp::perform`: the strings and the body coupled, the fingertip's
//! contact, the loud window, the axial force), the body sounds at the listening microphone
//! (`tutti_harp::sound`), and the take goes to -20 LUFS as the others' do (`dsp`). The engine
//! runs at 48 kHz already: no resampler.
//!
//! The take starts `lower::LEAD_S` before its first written note, as every take does: the
//! player's own lead (its `LEAD_S` and the widest finger's window before its release) is cut
//! off the front. Its cache key is the harp's own (`TUTTI_HARP_HASH`: this file, `dsp.rs`,
//! `tutti-harp`, `tutti-numpy`).
//!
//! The frozen data: the harp `config/strings/harp/atlantide.json`, the player
//! `config/strings/harp/player.json`, and the body, its listening transfer and its leans in
//! `config/strings/harp/frozen/` (`python -m tutti.strings.harp.spec --freeze --directions`).

use crate::dsp;
use crate::lower::LEAD_S;
use crate::take::Audio;
use serde::Deserialize;
use serde_json::Value;
use tutti_harp::perform::PedalAt;
use tutti_harp::player::{Habits, Note};
use tutti_harp::strings::Tuning;
use tutti_harp::take::{Instrument, Opts, played};

/// The harp's channels in a room: one source, nine (SN3D, the player's frame, Pa at 1 m).
pub const CHANNELS: usize = 9;

/// The frozen player (`config/strings/harp/player.json`).
#[derive(Deserialize, Debug, Clone)]
pub struct HarpPlayer {
    /// the harpist's habits (`player.Habits`: the drift's degree among them)
    pub habits: Habits,
    /// the harp as tuned: each string's scatter about the config's tuning
    /// (`coupled.HARP_TUNING`: seed 0, `TUNING_SCATTER_CENTS`)
    pub tuning_seed: u64,
    pub tuning_scatter_cents: f64,
}

impl HarpPlayer {
    pub fn from_json(text: &str) -> Result<HarpPlayer, String> {
        serde_json::from_str(text).map_err(|e| e.to_string())
    }
}

/// The lowered take (`lower_harp::lower`'s request).
#[derive(Deserialize, Debug, Clone)]
pub struct Request {
    /// the written notes, the first at 0 s (`player.Note`)
    pub notes: Vec<Note>,
    /// the pedals at the start: each letter's notch (-1 flat, 0 natural, 1 sharp)
    pub pedals: Vec<(String, i8)>,
    /// the pedal changes, at the notes' times (the player keeps them clear of the fingers)
    #[serde(default)]
    pub changes: Vec<PedalAt>,
    pub seed: u64,
    /// the player's own variation (the drift at the player's degree); off: the rules alone
    pub natural: bool,
    /// the take's length from its first written note's `LEAD_S` before, seconds
    pub seconds: f64,
    /// the drift's degree (None: the player's)
    #[serde(default)]
    pub drift: Option<f64>,
}

impl Request {
    pub fn parse(v: &Value) -> Result<Request, String> {
        serde_json::from_value(v.clone()).map_err(|e| format!("a harp's request: {e}"))
    }
}

/// The harp's tuning for a request: the frozen scatter with the request's pedals.
pub fn tuning(inst: &Instrument, player: &HarpPlayer, r: &Request) -> Result<Tuning, String> {
    let t = Tuning::scattered(&inst.harp, player.tuning_seed, player.tuning_scatter_cents);
    let pedals: Vec<(&str, i8)> = r.pedals.iter().map(|(l, n)| (l.as_str(), *n)).collect();
    t.with_pedals(&inst.harp, &pedals)
}

/// Plan, play and sound a request at 48 kHz, Pa: the listening microphone's, then (with
/// `directions`) the nine channels at 1 m. `hold_s`: the seconds played past the request's end
/// (a ring-out's).
pub fn sounded(
    inst: &Instrument,
    player: &HarpPlayer,
    request: &Value,
    directions: bool,
    hold_s: f64,
) -> Result<Vec<Vec<f64>>, String> {
    let r = Request::parse(request)?;
    let fs = dsp::FS_OUT as f64;
    let tuning = tuning(inst, player, &r)?;
    let habits = if r.natural {
        Habits {
            drift: r.drift.unwrap_or(player.habits.drift),
            ..player.habits.clone()
        }
    } else {
        Habits {
            drift: 0.0,
            ..player.habits.clone()
        }
    };
    let o = Opts {
        habits,
        seed: r.seed,
        fs,
        directions,
        ..Opts::default()
    };
    // the plan's draws don't depend on the take's length: the take is played from the plan's
    // own lead to the request's end
    let pl = tutti_harp::player::plan(
        &inst.harp, &r.notes, &tuning, &o.habits, o.seed, fs, &r.changes,
    )?;
    if pl.events.is_empty() {
        return Err("nothing to play: no note has a string".into());
    }
    let trim_s = pl.lead_s - LEAD_S;
    let seconds = trim_s + r.seconds + hold_s.max(0.0);
    let take = played(inst, pl, &tuning, &o, seconds)?;
    let from = (trim_s * fs).round().max(0.0) as usize;
    let n = ((r.seconds + hold_s.max(0.0)) * fs).round() as usize;
    let cut = |x: Vec<f64>| -> Vec<f64> {
        let mut y: Vec<f64> = x.into_iter().skip(from).take(n).collect();
        y.resize(n, 0.0);
        y
    };
    let mut rows = vec![cut(take.sound)];
    if let Some(ch) = take.channels {
        rows.extend(ch.into_iter().map(cut));
    }
    for x in &rows {
        if let Some(i) = x.iter().position(|v| !v.is_finite()) {
            return Err(format!(
                "the harp's output is not finite from {:.3} s",
                i as f64 / fs
            ));
        }
    }
    Ok(rows)
}

/// Perform and render a request. `normalize`: bring it to -20 LUFS (off for pieces joined
/// before the take's loudness is set). `directions`: the room's nine channels too
/// ([`Audio::channels`]); the sound is the same to the bit without them.
pub fn render(
    inst: &Instrument,
    player: &HarpPlayer,
    request: &Value,
    normalize: bool,
    directions: bool,
    hold_s: f64,
) -> Result<Audio, String> {
    let rows = sounded(inst, player, request, directions, hold_s)?;
    let y = &rows[0];
    let channels = rows[1..]
        .iter()
        .map(|x| x.iter().map(|v| *v as f32).collect())
        .collect();
    let (y, gain) = match normalize.then(|| dsp::normalize(y, dsp::FS_OUT, dsp::LUFS)) {
        Some(Some((y, g))) => (y, Some(g)),
        _ => (y.clone(), None),
    };
    Ok(Audio {
        samples: y.iter().map(|v| *v as f32).collect(),
        channels,
        fs: dsp::FS_OUT,
        gain,
        places: vec![],
    })
}
