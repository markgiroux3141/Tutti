//! A take from notes (the session's and the room's): the player plans the fingers
//! (`player::plan`), the harp plays them (`perform`), the body sounds at the listening
//! microphone (`sound`), and with the leans the room's nine channels beside it.
//!
//! The channels are the player's frame (x forward, the audience; y left; z up), SN3D
//! (`tutti/rooms/directivity.py`), in pascals at 1 m: each body mode's sound at the microphone
//! times its lean (`spec.leans`: decoded toward the microphone the nine give its sound) times
//! the microphone's distance. Toward the listening microphone the channels are the mono sound
//! brought to 1 m.

use serde::Deserialize;

use crate::coupled::Body;
use crate::loud::Loud;
use crate::perform::{PedalAt, Performance, perform};
use crate::player::{Habits, Note, Plan, plan};
use crate::sound::{Transfer, sound_leaned};
use crate::strings::{Harp, Tuning};

/// The frozen instrument: the harp, its body, the listening microphone's transfer, the leans.
pub struct Instrument {
    pub harp: Harp,
    pub body: Body,
    pub listening: Transfer,
    /// Per body mode, the nine channels re its sound at the listening microphone.
    pub leans: Option<Vec<[f64; 9]>>,
}

#[derive(Deserialize)]
struct LeansFile {
    leans: Vec<Vec<f64>>,
}

impl Instrument {
    /// From the frozen files' text (`config/strings/harp/atlantide.json`, `config/strings/harp/frozen/`).
    pub fn from_parts(
        harp_json: &str,
        body_json: &str,
        head_json: &str,
        raw: &[u8],
        leans_json: Option<&str>,
    ) -> Result<Instrument, String> {
        let harp = Harp::from_json(harp_json)?;
        let body = Body::from_json(body_json)?;
        let listening = Transfer::from_parts(head_json, raw)?;
        if listening.n_modes != body.n_modes() {
            return Err(format!(
                "the transfer has {} modes, the body {}",
                listening.n_modes,
                body.n_modes()
            ));
        }
        let leans = match leans_json {
            None => None,
            Some(t) => {
                let f: LeansFile = serde_json::from_str(t).map_err(|e| e.to_string())?;
                if f.leans.len() != body.n_modes() {
                    return Err(format!(
                        "the leans have {} modes, the body {}",
                        f.leans.len(),
                        body.n_modes()
                    ));
                }
                let mut rows = Vec::with_capacity(f.leans.len());
                for r in &f.leans {
                    rows.push(
                        <[f64; 9]>::try_from(r.as_slice())
                            .map_err(|_| "a lean row is not nine".to_string())?,
                    );
                }
                Some(rows)
            }
        };
        Ok(Instrument {
            harp,
            body,
            listening,
            leans,
        })
    }
}

/// How a take is played.
#[derive(Clone, Debug)]
pub struct Opts {
    pub habits: Habits,
    pub seed: u64,
    pub fs: f64,
    /// Seconds played past the plan's own end (the ring-out's).
    pub extra_s: f64,
    /// The loud window (None: the linear harp).
    pub loud: Option<Loud>,
    pub axial: bool,
    /// The room's nine channels too.
    pub directions: bool,
}

impl Default for Opts {
    fn default() -> Opts {
        Opts {
            habits: Habits::default(),
            seed: 1,
            fs: 48_000.0,
            extra_s: 0.0,
            loud: Some(Loud::default()),
            axial: true,
            directions: false,
        }
    }
}

/// A take: the sound at the listening microphone (Pa), the channels at 1 m, the plan.
pub struct Take {
    pub sound: Vec<f64>,
    pub channels: Option<Vec<Vec<f64>>>,
    pub plan: Plan,
    pub performance: Performance,
}

/// Plan, play and sound `notes` on `tuning` (its pedals at the start) with the pedal changes
/// `pedals` (at the notes' written times).
pub fn play(
    inst: &Instrument,
    notes: &[Note],
    tuning: &Tuning,
    pedals: &[PedalAt],
    o: &Opts,
) -> Result<Take, String> {
    let p = plan(&inst.harp, notes, tuning, &o.habits, o.seed, o.fs, pedals)?;
    let seconds = p.seconds + o.extra_s.max(0.0);
    played(inst, p, tuning, o, seconds)
}

/// Play and sound a plan for `seconds` (`o.extra_s` unread).
pub fn played(
    inst: &Instrument,
    p: Plan,
    tuning: &Tuning,
    o: &Opts,
    seconds: f64,
) -> Result<Take, String> {
    if seconds <= 0.0 {
        return Err(format!("a take of {seconds} s"));
    }
    let perf = perform(
        &inst.harp,
        &inst.body,
        tuning,
        &p.events,
        &p.pedal_events,
        seconds,
        o.fs,
        o.loud.as_ref(),
        o.axial,
    )?;
    let leans = if o.directions {
        Some(
            inst.leans
                .as_deref()
                .ok_or("the harp's leans are not frozen (spec --directions)")?,
        )
    } else {
        None
    };
    let mut rows = sound_leaned(
        &inst.body,
        &inst.listening,
        &perf.forces,
        o.axial.then_some(perf.axial.as_slice()),
        o.fs,
        leans,
    );
    let sound = rows.remove(0);
    let channels = leans.map(|_| {
        let r = inst.listening.r_ref_m;
        rows.into_iter()
            .map(|c| c.into_iter().map(|v| v * r).collect())
            .collect()
    });
    Ok(Take {
        sound,
        channels,
        plan: p,
        performance: perf,
    })
}
