//! A take: the player's `Request` to sound, in Rust alone (STRINGS_RUST_PLAN.md SR8). The
//! frozen player performs the request (the bow's and the hands' controls), the frozen
//! instrument is built for the take and the engine runs it; the radiated sound goes through
//! the instrument's output stage, to 48 kHz and to -20 LUFS.
//!
//! This is `tutti.strings.spec.simulate` (the frozen instrument's take) after
//! `tutti.strings.player_spec.perform`, without Python between them. What lies between the
//! player and the engine (the controls' layout, the pads' forces, the body's cached step) is
//! `tutti_strings::take`, which the Python binding uses too.

use crate::dsp;
use crate::lower::{Dynamic, Wear};
use serde_json::Value;
use tutti_strings::player::perform::{Performance, Request, perform};
use tutti_strings::player::profile::PlayerProfile;
use tutti_strings::spec::InstrumentSpec;

/// The engine's sound for a performance: Pa at 1 m at the engine's rate, after the
/// instrument's output stage (`strings_run`'s "radiated").
pub fn radiate(s: &InstrumentSpec, perf: &Performance) -> Result<Vec<f64>, String> {
    radiate_worn(s, perf, false, false)
}

/// [`radiate`] with the mute on the bridge (the instrument's fitted one) or the bow turned to
/// its wood, for the whole take (`<instrument>.simulate(mute_kg=, tratto=)`).
pub fn radiate_worn(
    s: &InstrumentSpec,
    perf: &Performance,
    mute: bool,
    tratto: bool,
) -> Result<Vec<f64>, String> {
    Ok(tutti_strings::take::play(s, perf, mute, tratto)?.radiated)
}

/// A rendered take.
#[derive(Clone, Debug)]
pub struct Audio {
    /// 48 kHz, at -20 LUFS (as rendered when the take is silent)
    pub samples: Vec<f32>,
    pub fs: u32,
    /// the gain that brought it to -20 LUFS (None: silence, not normalized)
    pub gain: Option<f64>,
    /// the player's plan
    pub places: Vec<Place>,
}

/// A note in the player's plan: (onset, MIDI note, string, finger, offset, position, legato).
pub type Place = (f64, i32, i32, i32, i32, i32, bool);

/// The frozen player on a request, with the level's curve where the take has one. Everything
/// else a note shapes inside itself is in the request (the player's own inputs).
fn performed(
    profile: &PlayerProfile,
    request: &Value,
    dynamic: Option<&Dynamic>,
) -> Result<Performance, String> {
    let req: Request =
        serde_json::from_value(request.clone()).map_err(|e| format!("the request: {e}"))?;
    let fs = profile.fs;
    let n = (req.seconds * fs).round() as usize + 2;
    let curve = dynamic.map(|d| d.samples(n, fs));
    perform(profile, &req, curve.as_deref())
}

/// The mute's or the wood's share of the sound per sample over `spans` (a raised-cosine
/// crossfade of [`WEAR_XFADE_S`] centred on each span's edge; `_splice_muted`'s). None: no
/// span.
fn worn(spans: &[(f64, f64)], n: usize, fs: f64) -> Option<Vec<f64>> {
    if spans.is_empty() {
        return None;
    }
    let (h, end) = (0.5 * WEAR_XFADE_S, n as f64 / fs);
    let mut w = vec![0.0f64; n];
    for &(a, b) in spans {
        for (i, o) in w.iter_mut().enumerate() {
            let t = i as f64 / fs;
            let on = if a > 0.0 {
                ((t - (a - h)) / WEAR_XFADE_S).clamp(0.0, 1.0)
            } else {
                1.0
            };
            let off = if b < end {
                (((b + h) - t) / WEAR_XFADE_S).clamp(0.0, 1.0)
            } else {
                1.0
            };
            *o = o.max(on.min(off));
        }
    }
    for o in &mut w {
        *o = 0.5 - 0.5 * (std::f64::consts::PI * *o).cos();
    }
    Some(w)
}

/// The crossfade where a take's mute goes on or comes off, or its bow turns to the wood,
/// seconds (`violin_meditation.MUTE_XFADE_S`).
pub const WEAR_XFADE_S: f64 = 0.03;

/// The engine's sound for a performance with what the instrument wears over its passages: the
/// take run each way it is worn and the sound spliced.
pub fn radiate_spliced(
    s: &InstrumentSpec,
    perf: &Performance,
    wear: &Wear,
) -> Result<Vec<f64>, String> {
    let (wm, wt) = (
        worn(&wear.mute, perf.n, s.fs),
        worn(&wear.tratto, perf.n, s.fs),
    );
    let ways = |w: &Option<Vec<f64>>| match w {
        None => vec![false],
        Some(w) if w.iter().all(|v| *v >= 1.0) => vec![true],
        Some(_) => vec![false, true],
    };
    let share = |w: &Option<Vec<f64>>, on: bool, i: usize| match (w, on) {
        (None, _) => 1.0,
        (Some(w), true) => w[i],
        (Some(w), false) => 1.0 - w[i],
    };
    let (ms, ts) = (ways(&wm), ways(&wt));
    if ms.len() * ts.len() == 1 {
        return radiate_worn(s, perf, ms[0], ts[0]);
    }
    let mut out: Vec<f64> = vec![];
    for &m in &ms {
        for &t in &ts {
            let x = radiate_worn(s, perf, m, t)?;
            out.resize(x.len(), 0.0);
            for (i, (o, v)) in out.iter_mut().zip(&x).enumerate() {
                let k = i.min(perf.n.saturating_sub(1));
                *o += share(&wm, m, k) * share(&wt, t, k) * v;
            }
        }
    }
    Ok(out)
}

/// The player's plan for a request, without the engine.
pub fn places(
    profile: &PlayerProfile,
    request: &Value,
    dynamic: Option<&Dynamic>,
) -> Result<Vec<Place>, String> {
    let perf = performed(profile, request, dynamic)?;
    Ok(perf
        .plan
        .notes
        .iter()
        .map(|(t, m, p, legato)| (*t, *m, p.string, p.finger, p.offset, p.position, *legato))
        .collect())
}

/// Perform and render a request: the frozen player, the frozen instrument, 48 kHz.
/// `normalize`: bring it to -20 LUFS (off for pieces of a take that are joined before the
/// take's loudness is set).
pub fn render(
    profile: &PlayerProfile,
    s: &InstrumentSpec,
    request: &Value,
    dynamic: Option<&Dynamic>,
    wear: &Wear,
    normalize: bool,
) -> Result<Audio, String> {
    let perf = performed(profile, request, dynamic)?;
    let x = radiate_spliced(s, &perf, wear)?;
    if let Some(i) = x.iter().position(|v| !v.is_finite()) {
        return Err(format!(
            "the engine's output is not finite from {:.3} s",
            i as f64 / s.fs
        ));
    }
    let y = dsp::resample(&x, s.fs.round() as u32, dsp::FS_OUT);
    let (y, gain) = match normalize.then(|| dsp::normalize(&y, dsp::FS_OUT, dsp::LUFS)) {
        Some(Some((y, g))) => (y, Some(g)),
        _ => (y, None),
    };
    Ok(Audio {
        samples: y.iter().map(|v| *v as f32).collect(),
        fs: dsp::FS_OUT,
        gain,
        places: perf
            .plan
            .notes
            .iter()
            .map(|(t, m, p, legato)| (*t, *m, p.string, p.finger, p.offset, p.position, *legato))
            .collect(),
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::Library;
    use serde_json::json;

    #[test]
    fn a_note_s_vibrato_shape_is_the_player_s_own() {
        let lib = Library::new(Library::default_root()).unwrap();
        let inst = lib.instrument("violin").unwrap();
        let p = &inst.profile;
        let request = json!({
            "events": [
                {"t_s": 0.3, "midi": 72, "on": true, "vel": 0.6},
                {"t_s": 1.8, "midi": 72, "on": false, "vel": 0.6},
            ],
            "seconds": 2.2, "seed": 3, "natural": true, "vibrato": true,
            "strokes": [[0.3, 1.8]],
        });
        let with = |key: &str, v: Value| {
            let mut r = request.clone();
            r[key] = v;
            performed(p, &r, None).unwrap()
        };
        let own = performed(p, &request, None).unwrap();
        let still = with("vibrato", json!(false));
        // a depth of 0 through the note is the take without the vibrato, to the bit, and the
        // shape moves the fingers' places and nothing else
        let none = with("vibrato_shapes", json!([[0.3, 1.8, [[0.0, 0.0]]]]));
        assert!(none.finger_x_m == still.finger_x_m);
        let grown = with(
            "vibrato_shapes",
            json!([[0.3, 1.8, [[0.0, 0.0], [1.0, 2.0]]]]),
        );
        assert!(grown.finger_x_m != own.finger_x_m);
        assert!(grown.bow_v_m_s == own.bow_v_m_s);
        assert!(grown.bow_force_n == own.bow_force_n);
        assert!(grown.bow_x_m == own.bow_x_m);
        assert!(grown.finger_press == own.finger_press);
        assert!(grown.noise == own.noise);
        // from 0 to 2 across the note: no swing at its start, 2 x 1.4 / 1.5 of the player's
        // settled swing at 1.7 s
        let i = (1.7 * p.fs) as usize;
        let k = (0..own.finger_x_m.len())
            .max_by(|&a, &b| {
                let d = |j: usize| (own.finger_x_m[j][i] - still.finger_x_m[j][i]).abs();
                d(a).total_cmp(&d(b))
            })
            .unwrap();
        let swing = |perf: &Performance, i: usize| perf.finger_x_m[k][i] - still.finger_x_m[k][i];
        let x = (i as f64 / p.fs - 0.3) / 1.5 * 2.0;
        assert!((swing(&grown, i) - x * swing(&own, i)).abs() < 1e-6 * swing(&own, i).abs());
        assert_eq!(swing(&grown, (0.3 * p.fs) as usize), 0.0);
    }
}
