//! `air.perform` (tutti/woodwind/air.py): the player's breath, tongue and controls for the key
//! events (monophonic, last-note priority), the breath's noise, and the keywork's holes
//! (`hole_heights`, `hole_area`); with the fingers' order at a crossing slur
//! (`clarinet_player.pressed_tracks`, the same draws) as an option of the same loop.

use super::{Controls, Event, PlayerSpec, sorted_playable, without};
use std::collections::HashMap;
use std::f64::consts::PI;
use tutti_numpy::np::{maximum, mean, minimum, py_max, py_min, round_int, sosfilt};
use tutti_numpy::random::player_rng;

/// A track's ramp shape (`_Track.ramp`): "press" / "release" accelerate (s^2), else a raised
/// cosine.
#[derive(Clone, Copy, PartialEq)]
pub enum Shape {
    Accel,
    Cos,
}

/// `air._Track`: a per-sample control whose future is rewritten from each event on.
pub struct Track {
    pub a: Vec<f64>,
}

impl Track {
    pub fn new(n: usize, value: f64) -> Track {
        Track { a: vec![value; n] }
    }

    pub fn ramp(&mut self, fs: f64, t_s: f64, dur_s: f64, target: f64, shape: Shape) {
        let size = self.a.len() as i64;
        let i0 = round_int(t_s * fs).max(0).min(size - 1) as usize;
        let start = self.a[i0];
        let nd = round_int(dur_s * fs).max(1);
        let end = (i0 as i64 + nd).min(size) as usize;
        for (j, v) in self.a[i0..end].iter_mut().enumerate() {
            let s = (j + 1) as f64 / nd as f64;
            let w = match shape {
                Shape::Accel => s * s,
                Shape::Cos => 0.5 - 0.5 * (PI * s).cos(),
            };
            *v = start + (target - start) * w;
        }
        for v in self.a[end..].iter_mut() {
            *v = target;
        }
    }
}

/// How the fingers move from one note to the next (`clarinet_player._order`): whether they
/// start together, and each control's lead over the others (s; negative: later).
pub type Order<'a> = &'a dyn Fn(i64, i64) -> (bool, HashMap<usize, f64>);

/// The controls' tracks (n x controls as one track a control, 0 up .. 1 down) from the playable
/// events, with numpy's draws in `air.perform`'s order. `order`: None, `air.perform`'s own;
/// else `pressed_tracks`' (the fingers ordered at a slur from one note to another).
pub fn finger_tracks(
    p: &PlayerSpec,
    events: &[Event],
    n: usize,
    seed: u64,
    order: Option<Order>,
) -> Vec<Track> {
    let s = &p.air;
    let nc = p.n_controls();
    let first = events
        .iter()
        .filter(|e| p.fingering(e.midi).is_some())
        .find(|e| e.on)
        .map(|e| e.midi);
    let rest: Vec<f64> = match first {
        Some(m) if m != 0 => p.fingering(m).expect("playable").to_vec(),
        _ => vec![0.0; nc],
    };
    let mut tracks: Vec<Track> = rest.iter().map(|&v| Track::new(n, v)).collect();
    let mut g = player_rng(seed, &p.keywork.rng_name);
    let bias = g
        .uniforms(0.0, s.finger_bias_s, nc)
        .expect("the bias's range");
    let mut target = rest;
    let mut held: Vec<i64> = vec![];
    let mut move_to = |t: f64, midi: i64, came_from: Option<i64>, target: &mut Vec<f64>| {
        let (tight, leads) = match (order, came_from) {
            (Some(f), Some(a)) => f(a, midi),
            _ => (false, HashMap::new()),
        };
        let new = p.fingering(midi).expect("playable").to_vec();
        for k in 0..nc {
            if new[k] == target[k] {
                continue;
            }
            let press = new[k] > 0.0;
            let late = if tight { 0.0 } else { bias[k] };
            let delay = py_max(0.0, late + s.finger_jitter_s * g.standard_normal());
            let base = if press {
                s.finger_close_s
            } else {
                s.finger_open_s
            };
            let dur = base * py_max(0.3, 1.0 + s.finger_speed_spread * g.standard_normal());
            let t0 = match order {
                Some(_) => t + delay - leads.get(&k).copied().unwrap_or(0.0),
                None => t + delay,
            };
            tracks[k].ramp(p.fs, t0, dur, new[k], Shape::Accel);
        }
        *target = new;
    };
    for e in sorted_playable(p, events) {
        if e.on {
            let came_from = match held.last() {
                Some(&h) if h != e.midi => Some(h),
                _ => None,
            };
            held = without(&held, e.midi);
            held.push(e.midi);
            move_to(e.t_s, e.midi, came_from, &mut target);
        } else {
            let was = held.last().copied();
            held = without(&held, e.midi);
            if Some(e.midi) != was {
                continue;
            }
            if let Some(&h) = held.last() {
                move_to(e.t_s, h, Some(e.midi), &mut target);
            }
        }
    }
    tracks
}

/// `air.perform`'s breath (Pa, before its noise) and tongue tracks.
pub fn breath_and_tongue(p: &PlayerSpec, events: &[Event], n: usize) -> (Vec<f64>, Vec<f64>) {
    let s = &p.air;
    let fs = p.fs;
    let mut breath = Track::new(n, 0.0);
    let mut tongue = Track::new(n, 1.0);
    let gamma = |vel: f64| {
        let (lo, hi) = (s.breath_gamma[0], s.breath_gamma[1]);
        (lo + (hi - lo) * py_min(py_max(vel, 0.0), 1.0)) * s.p_m_pa
    };
    let mut held: Vec<i64> = vec![];
    let mut sounding = false;
    let mut vel_of: HashMap<i64, f64> = HashMap::new();
    for e in sorted_playable(p, events) {
        if e.on {
            vel_of.insert(e.midi, e.vel);
            held = without(&held, e.midi);
            held.push(e.midi);
            if sounding {
                breath.ramp(fs, e.t_s, s.legato_breath_s, gamma(e.vel), Shape::Cos);
            } else {
                breath.ramp(fs, e.t_s, s.breath_on_s, gamma(e.vel), Shape::Cos);
                tongue.ramp(
                    fs,
                    e.t_s + s.tongue_delay_s,
                    s.tongue_move_s,
                    0.0,
                    Shape::Cos,
                );
                sounding = true;
            }
        } else {
            let was = held.last().copied();
            held = without(&held, e.midi);
            if Some(e.midi) != was {
                continue;
            }
            if let Some(&h) = held.last() {
                breath.ramp(fs, e.t_s, s.legato_breath_s, gamma(vel_of[&h]), Shape::Cos);
            } else {
                tongue.ramp(fs, e.t_s, s.tongue_move_s, 1.0, Shape::Cos);
                breath.ramp(fs, e.t_s + s.breath_hold_s, s.breath_off_s, 0.0, Shape::Cos);
                sounding = false;
            }
        }
    }
    (breath.a, tongue.a)
}

/// The breath's noise: numpy's normals through the frozen Butterworth, made unit rms.
pub fn breath_noise(p: &PlayerSpec, n: usize, seed: u64) -> Vec<f64> {
    let z = player_rng(seed, &p.keywork.breath_rng_name).standard_normals(n);
    let mut noise = sosfilt(&p.air.noise_sos, &z);
    let sq: Vec<f64> = noise.iter().map(|x| x * x).collect();
    let den = py_max(mean(&sq).sqrt(), 1e-30);
    for v in noise.iter_mut() {
        *v /= den;
    }
    noise
}

/// `air.hole_heights`: each hole's cover height (columns) from the controls' tracks.
pub fn hole_heights(p: &PlayerSpec, pressed: &[Track]) -> Vec<Vec<f64>> {
    let k = &p.keywork;
    let n = pressed.first().map_or(0, |t| t.a.len());
    let most_of = |idx: &[usize], i: usize| {
        let mut m = pressed[idx[0]].a[i];
        for &c in &idx[1..] {
            m = maximum(m, pressed[c].a[i]);
        }
        m
    };
    (0..p.holes())
        .map(|h| {
            let links = &k.links[h];
            if links.is_empty() {
                return vec![0.0; n];
            }
            let lift = k.lift_m[h];
            let open = k.standing[h] == "O";
            (0..n)
                .map(|i| {
                    let mut most = most_of(links, i);
                    if !k.requires[h].is_empty() {
                        most = minimum(most, most_of(&k.requires[h], i));
                    }
                    if !k.blocked_by[h].is_empty() {
                        most *= 1.0 - most_of(&k.blocked_by[h], i);
                    }
                    if open {
                        lift * (1.0 - most)
                    } else {
                        lift * most
                    }
                })
                .collect()
        })
        .collect()
}

/// `air.hole_area`: the curtain 2 pi b h over each hole, at most its own area.
pub fn hole_area(p: &PlayerSpec, heights: &[Vec<f64>]) -> Vec<Vec<f64>> {
    heights
        .iter()
        .zip(&p.hole_b_m)
        .map(|(col, &b)| {
            let full = PI * b * b;
            let curtain = 2.0 * PI * b;
            col.iter()
                .map(|&h| minimum(full, curtain * maximum(h, 0.0)))
                .collect()
        })
        .collect()
}

/// `air.perform(kw, hole_b, events, seconds, seed)` (not `ideal`, no `start_midi`).
pub fn perform(p: &PlayerSpec, events: &[Event], seconds: f64, seed: u64) -> Controls {
    let n = round_int(seconds * p.fs) as usize;
    let tracks = finger_tracks(p, events, n, seed, None);
    let (breath, tongue) = breath_and_tongue(p, events, n);
    let noise = breath_noise(p, n, seed);
    let mouth = breath
        .iter()
        .zip(&noise)
        .map(|(b, z)| b * (1.0 + p.air.breath_noise * z))
        .collect();
    let area = hole_area(p, &hole_heights(p, &tracks));
    Controls {
        mouth,
        tongue,
        area,
        lip: None,
    }
}
