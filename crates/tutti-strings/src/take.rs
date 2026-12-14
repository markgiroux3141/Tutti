//! A take's glue between the player and the engine, shared by the Python binding
//! (`crates/tutti-py`: `strings_run`, `strings_model`, `strings_perform`) and the Rust-only
//! render (`crates/tutti-session`): the process's cache of the bodies' steps, the pads' controls
//! read from the fingers' press tracks, the take's model and its run through the instrument's
//! output stage, and a player's `Performance` laid out as the engine's controls.

use crate::body::Body;
use crate::engine::{self, Controls, Model, Outputs};
use crate::modal::BodySpec;
use crate::pad;
use crate::player::perform::Performance;
use crate::spec::{self, InstrumentSpec, StepCache, Take};
use std::sync::{Mutex, MutexGuard};

/// The bodies' steps built in this process (`spec::StepCache`): a take of the same body skips
/// the eig.
static BODY_STEPS: Mutex<StepCache> = Mutex::new(StepCache::new(8));

fn body_steps() -> MutexGuard<'static, StepCache> {
    BODY_STEPS.lock().unwrap_or_else(|e| e.into_inner())
}

/// The bodies' steps kept by this process's cache; `clear` empties it first (for measuring).
pub fn body_cache(clear: bool) -> usize {
    let mut c = body_steps();
    if clear {
        *c = StepCache::new(8);
    }
    c.len()
}

/// The body's step from the cache, built (outside the lock: the eig is the slow part) on a miss.
pub fn cached_step(bs: &BodySpec, k: f64) -> Result<Body, String> {
    let key = StepCache::key(bs, k);
    let kept = body_steps().get(&key);
    if let Some(b) = kept {
        return Ok(b);
    }
    let b = bs.step(k)?;
    body_steps().insert(key, b.clone());
    Ok(b)
}

/// A take's pads' controls: the fingers' places, forces and landing speeds read from the press
/// tracks (`pad::forces`, which also places the stops). None: the take plays the clamp.
pub fn touch(
    s: &InstrumentSpec,
    t: &Take,
    ctl: &Controls,
) -> Option<(Vec<f64>, Vec<f64>, Vec<f64>)> {
    let p = s.pad_for(t, ctl)?;
    let n = ctl.bow_v.len();
    let nf = if n == 0 {
        0
    } else {
        ctl.finger_string.len() / n
    };
    Some(pad::forces(
        &p.tip,
        &p.touch,
        s.fs,
        nf,
        ctl.finger_string,
        ctl.finger_x,
        ctl.finger_press,
    ))
}

/// The take's model: the body's step the one given (checked against the take's body) or the
/// cache's.
pub fn model(
    s: &InstrumentSpec,
    t: &Take,
    ctl: &Controls,
    body: Option<Body>,
) -> Result<Model, String> {
    let mut body = body;
    spec::build_with(s, t, ctl, &mut |bs, k| match body.take() {
        Some(b) => spec::prebuilt(b, bs),
        None => cached_step(bs, k),
    })
}

/// A take run: the model built, checked against the controls, run, and the radiated sound put
/// through the instrument's output stage (each channel too: it is linear, the same toward every
/// direction).
pub fn run(
    s: &InstrumentSpec,
    t: &Take,
    ctl: &Controls,
    body: Option<Body>,
) -> Result<Outputs, String> {
    let m = model(s, t, ctl, body)?;
    m.check()?;
    let n = ctl.check(&m)?;
    let mut o = engine::run(&m, ctl, n);
    spec::output_stage(&s.output, &mut o.radiated);
    if n > 0 {
        for c in o.channels.chunks_mut(n) {
            spec::output_stage(&s.output, c);
        }
    }
    Ok(o)
}

/// Columns (each n long) as one row-major (n, k) buffer.
pub fn rows(cols: &[Vec<f64>], n: usize) -> Vec<f64> {
    let k = cols.len();
    let mut out = vec![0.0; n * k];
    for (j, c) in cols.iter().enumerate() {
        for (i, v) in c.iter().enumerate() {
            out[i * k + j] = *v;
        }
    }
    out
}

fn whole(v: Vec<f64>) -> Vec<i64> {
    v.into_iter().map(|x| x as i64).collect()
}

/// The engine's outputs for a player's performance on the frozen instrument
/// (`tutti.strings.spec.simulate` after `player_spec.perform`): with the mute on the bridge
/// (the instrument's fitted one) or the bow turned to its wood for the whole take
/// (`<instrument>.simulate(mute_kg=, tratto=)`). The sound toward the top alone: what a
/// listening take needs ([`play_toward`] for the sound's channels, which a room asks for).
pub fn play(
    s: &InstrumentSpec,
    perf: &Performance,
    mute: bool,
    tratto: bool,
) -> Result<Outputs, String> {
    play_toward(s, perf, mute, tratto, false)
}

/// [`play`] with the sound's channels W, X, Y, Z asked for (`directions`: the body's leans,
/// docs/strings/VIOLIN_DIRECTIVITY_PLAN.md) beside the sound toward the top, which they leave
/// as it is to the bit. They cost the body four more output rows a step, so only a take that
/// is going into a room asks (the user's call, 2026-12-14: off while composing).
pub fn play_toward(
    s: &InstrumentSpec,
    perf: &Performance,
    mute: bool,
    tratto: bool,
    directions: bool,
) -> Result<Outputs, String> {
    let n = perf.n;
    let finger_string = whole(rows(&perf.finger_string, n));
    let finger_x = rows(&perf.finger_x_m, n);
    let finger_press = rows(&perf.finger_press, n);
    let empty: Vec<f64> = vec![];
    let none: Vec<i64> = vec![];
    let pl = perf.pluck.as_ref();
    let pluck_string = pl.map(|k| whole(rows(&k.string, n)));
    let pluck_x = pl.map(|k| rows(&k.x_m, n));
    let pluck_y = pl.map(|k| rows(&k.y_m, n));
    let pluck_press = pl.map(|k| rows(&k.press, n));
    let pluck_release = pl.map(|k| rows(&k.release_n, n));
    let pluck_angle = pl.and_then(|k| k.angle.as_ref().map(|a| rows(a, n)));
    let take = Take {
        strikes: perf
            .strikes
            .iter()
            .filter(|e| e.0 >= 0)
            .map(|&(i, st, x, v)| (i as usize, st as usize, x, v))
            .collect(),
        scales: perf
            .state_scale
            .iter()
            .flatten()
            .map(|&(i, st, f)| (i as usize, st as usize, f))
            .collect(),
        mute_kg: if mute { s.mute.mass_kg } else { 0.0 },
        tratto,
        directions,
        ..Take::default()
    };
    let mut ctl = Controls {
        bow_v: &perf.bow_v_m_s,
        bow_f: &perf.bow_force_n,
        bow_x: &perf.bow_x_m,
        finger_string: &finger_string,
        finger_x: &finger_x,
        finger_press: &finger_press,
        noise: &perf.noise,
        rosin: perf.rosin.as_deref().unwrap_or(&empty),
        contact: perf.bow_contact.as_deref().unwrap_or(&empty),
        pluck_string: pluck_string.as_deref().unwrap_or(&none),
        pluck_x: pluck_x.as_deref().unwrap_or(&empty),
        pluck_y: pluck_y.as_deref().unwrap_or(&empty),
        pluck_press: pluck_press.as_deref().unwrap_or(&empty),
        pluck_release: pluck_release.as_deref().unwrap_or(&empty),
        pluck_angle: pluck_angle.as_deref().unwrap_or(&empty),
        finger_force: &[],
        finger_v: &[],
    };
    let made = touch(s, &take, &ctl);
    if let Some((x, f, v)) = &made {
        ctl.finger_x = x;
        ctl.finger_force = f;
        ctl.finger_v = v;
    }
    run(s, &take, &ctl, None)
}
