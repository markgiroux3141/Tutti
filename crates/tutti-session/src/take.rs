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

/// The engine's sound for a performance, Pa at 1 m at the engine's rate after the instrument's
/// output stage: the sound toward the top (`strings_run`'s "radiated"), then, where
/// `directions` asks and the body has leans, the sound's channels W, X, Y, Z (toward the unit
/// vector u in the instrument's frame the sound is W + u . (X, Y, Z);
/// docs/strings/VIOLIN_DIRECTIVITY_PLAN.md), and V, T, R, S, U where it has order-2 leans
/// (+ Y2(u) . (V, T, R, S, U); docs/rooms/SECOND_ORDER_PLAN.md SO3). The first row is the
/// same to the bit either way.
pub fn radiate(
    s: &InstrumentSpec,
    perf: &Performance,
    directions: bool,
) -> Result<Vec<Vec<f64>>, String> {
    radiate_worn(s, perf, false, false, directions)
}

/// [`radiate`] with the mute on the bridge (the instrument's fitted one) or the bow turned to
/// its wood, for the whole take (`<instrument>.simulate(mute_kg=, tratto=)`).
pub fn radiate_worn(
    s: &InstrumentSpec,
    perf: &Performance,
    mute: bool,
    tratto: bool,
    directions: bool,
) -> Result<Vec<Vec<f64>>, String> {
    let toward = directions && !s.body.leans.is_empty();
    let o = tutti_strings::take::play_toward(s, perf, mute, tratto, toward)?;
    let n = o.radiated.len();
    let mut rows = vec![o.radiated];
    if n > 0 {
        rows.extend(o.channels.chunks(n).map(<[f64]>::to_vec));
    }
    Ok(rows)
}

/// A rendered take.
#[derive(Clone, Debug)]
pub struct Audio {
    /// 48 kHz, at -20 LUFS (as rendered when the take is silent)
    pub samples: Vec<f32>,
    /// the sound's channels W, X, Y, Z (and V, T, R, S, U at second order) at 48 kHz, Pa at
    /// 1 m (never brought to a loudness: a room places the instrument by them); empty where
    /// they were not asked for or the body has no leans
    pub channels: Vec<Vec<f32>>,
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
pub fn performed(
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

/// The engine's sound for a performance ([`radiate`]'s rows) with what the instrument wears
/// over its passages: the take run each way it is worn and the sound spliced.
pub fn radiate_spliced(
    s: &InstrumentSpec,
    perf: &Performance,
    wear: &Wear,
    directions: bool,
) -> Result<Vec<Vec<f64>>, String> {
    radiate_held(s, perf, wear, directions, 0)
}

/// A performance with its last moment held for `extra` more samples: the bow, the fingers
/// and the plucking hand stay as the request left them, and the engine runs on (what the
/// strings and the body still hold rings). The samples before are the same: the engine and
/// the output stage only look back.
pub fn held(perf: &Performance, extra: usize) -> Performance {
    let mut p = perf.clone();
    let n = perf.n;
    if n == 0 || extra == 0 {
        return p;
    }
    // row-major (n, w)
    let flat = |v: &mut Vec<f64>| {
        let w = v.len() / n;
        if w > 0 {
            let last = v[(n - 1) * w..n * w].to_vec();
            v.reserve(extra * w);
            for _ in 0..extra {
                v.extend_from_slice(&last);
            }
        }
    };
    let cols = |c: &mut Vec<Vec<f64>>| {
        for col in c {
            if let Some(&last) = col.last() {
                col.resize(n + extra, last);
            }
        }
    };
    flat(&mut p.bow_v_m_s);
    flat(&mut p.bow_force_n);
    flat(&mut p.bow_x_m);
    flat(&mut p.noise);
    for v in [&mut p.rosin, &mut p.bow_contact].into_iter().flatten() {
        flat(v);
    }
    cols(&mut p.finger_string);
    cols(&mut p.finger_x_m);
    cols(&mut p.finger_press);
    if let Some(k) = &mut p.pluck {
        for c in [
            &mut k.string,
            &mut k.x_m,
            &mut k.y_m,
            &mut k.press,
            &mut k.release_n,
        ] {
            cols(c);
        }
        if let Some(a) = &mut k.angle {
            cols(a);
        }
    }
    p.n = n + extra;
    p
}

/// [`radiate_spliced`] with the performance's last moment held for `hold` more samples
/// ([`held`]); what the instrument wears at the end it wears through them.
pub fn radiate_held(
    s: &InstrumentSpec,
    perf: &Performance,
    wear: &Wear,
    directions: bool,
    hold: usize,
) -> Result<Vec<Vec<f64>>, String> {
    let through = |w: Option<Vec<f64>>| {
        w.map(|mut w| {
            let last = w.last().copied().unwrap_or(0.0);
            w.resize(w.len() + hold, last);
            w
        })
    };
    let (wm, wt) = (
        through(worn(&wear.mute, perf.n, s.fs)),
        through(worn(&wear.tratto, perf.n, s.fs)),
    );
    let longer;
    let perf = if hold > 0 {
        longer = held(perf, hold);
        &longer
    } else {
        perf
    };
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
        return radiate_worn(s, perf, ms[0], ts[0], directions);
    }
    let mut out: Vec<Vec<f64>> = vec![];
    for &m in &ms {
        for &t in &ts {
            let rows = radiate_worn(s, perf, m, t, directions)?;
            out.resize(rows.len(), vec![]);
            for (out, x) in out.iter_mut().zip(&rows) {
                out.resize(x.len(), 0.0);
                for (i, (o, v)) in out.iter_mut().zip(x).enumerate() {
                    let k = i.min(perf.n.saturating_sub(1));
                    *o += share(&wm, m, k) * share(&wt, t, k) * v;
                }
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
/// take's loudness is set). `directions`: the sound's channels too ([`Audio::channels`]), for
/// a take going into a room; the samples are the same to the bit without them.
pub fn render(
    profile: &PlayerProfile,
    s: &InstrumentSpec,
    request: &Value,
    dynamic: Option<&Dynamic>,
    wear: &Wear,
    normalize: bool,
    directions: bool,
) -> Result<Audio, String> {
    render_ringing(
        profile, s, request, dynamic, wear, normalize, directions, 0.0,
    )
}

/// [`render`] with the engine run on for `ring_s` past the request's end, the player held as
/// the request left them ([`held`]): the same take, then what still rings.
#[allow(clippy::too_many_arguments)]
pub fn render_ringing(
    profile: &PlayerProfile,
    s: &InstrumentSpec,
    request: &Value,
    dynamic: Option<&Dynamic>,
    wear: &Wear,
    normalize: bool,
    directions: bool,
    ring_s: f64,
) -> Result<Audio, String> {
    let perf = performed(profile, request, dynamic)?;
    let hold = (ring_s.max(0.0) * s.fs).round() as usize;
    let rows = radiate_held(s, &perf, wear, directions, hold)?;
    for x in &rows {
        if let Some(i) = x.iter().position(|v| !v.is_finite()) {
            return Err(format!(
                "the engine's output is not finite from {:.3} s",
                i as f64 / s.fs
            ));
        }
    }
    let out = |x: &Vec<f64>| dsp::resample(x, s.fs.round() as u32, dsp::FS_OUT);
    let y = out(&rows[0]);
    let channels = rows[1..]
        .iter()
        .map(|x| out(x).iter().map(|v| *v as f32).collect())
        .collect();
    let (y, gain) = match normalize.then(|| dsp::normalize(&y, dsp::FS_OUT, dsp::LUFS)) {
        Some(Some((y, g))) => (y, Some(g)),
        _ => (y, None),
    };
    Ok(Audio {
        samples: y.iter().map(|v| *v as f32).collect(),
        channels,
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
    fn a_take_carries_its_directions_beside_the_sound_it_had() {
        let lib = Library::new(Library::default_root()).unwrap();
        let inst = lib.instrument("violin").unwrap();
        let spec = inst.spec().unwrap();
        let request = json!({
            "events": [
                {"t_s": 0.05, "midi": 67, "on": true, "vel": 0.6},
                {"t_s": 0.3, "midi": 67, "on": false, "vel": 0.6},
            ],
            "seconds": 0.4, "seed": 12, "natural": true,
            "strokes": [[0.05, 0.3]],
        });
        let perf = performed(&inst.profile, &request, None).unwrap();
        let with = tutti_strings::take::play_toward(&spec, &perf, false, false, true).unwrap();
        let bare = tutti_strings::take::play(&spec, &perf, false, false).unwrap();
        let n = with.radiated.len();
        let peak = with.radiated.iter().fold(0.0f64, |a, v| a.max(v.abs()));
        assert!(peak > 0.0 && bare.channels.is_empty());
        let k = if spec.body.leans2.is_empty() { 4 } else { 9 };
        assert_eq!(with.channels.len(), k * n);
        // the channels are output rows beside the sound's own: it is the take without them
        assert!(with.radiated == bare.radiated);
        // toward the top (u = +z) the channels are that sound: W + Z (+ R, whose function is
        // 1 there, with nine)
        let row = |c: usize| &with.channels[c * n..(c + 1) * n];
        for i in 0..n {
            let r = if k == 9 { row(6)[i] } else { 0.0 };
            assert!((row(0)[i] + row(3)[i] + r - with.radiated[i]).abs() < 1e-9 * peak);
        }
        // and the rendered take carries them at 48 kHz, in pascals, when it is asked to: a
        // listening take has none, and is the same sound
        let wear = Wear::default();
        let a = render(&inst.profile, &spec, &request, None, &wear, true, true).unwrap();
        let b = render(&inst.profile, &spec, &request, None, &wear, true, false).unwrap();
        assert!(b.channels.is_empty() && b.samples == a.samples);
        assert_eq!(a.channels.len(), k);
        assert!(a.channels.iter().all(|c| c.len() == a.samples.len()));
        let g = a.gain.unwrap();
        for (i, v) in a.samples.iter().enumerate() {
            let r = if k == 9 { a.channels[6][i] } else { 0.0 };
            let top = (a.channels[0][i] + a.channels[3][i] + r) as f64 * g;
            assert!((top - *v as f64).abs() < 1e-4 * peak * g);
        }
    }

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
