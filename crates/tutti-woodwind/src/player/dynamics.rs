//! `dynamics.curve` (an fp's shape, the player's accents) and `dynamics.apply` with the breath
//! alone (tutti/woodwind/dynamics.py): a note's velocity over its span followed by the mouth's
//! pressure, as the breath law's ratio to the note's own.

use super::PlayerSpec;
use std::f64::consts::PI;
use tutti_numpy::np::{clip, interp, linspace, round_int};

/// One note's dynamic (`dynamics.Shaped`): its span (s), MIDI note, the velocity its controls
/// were set at, and its velocity over the span as knots (linear between).
#[derive(Clone, Debug)]
pub struct Shaped {
    pub t0_s: f64,
    pub t1_s: f64,
    pub midi: i64,
    pub vel: f64,
    pub knots_t: Vec<f64>,
    pub knots_v: Vec<f64>,
}

impl Shaped {
    pub fn flat(&self) -> bool {
        self.knots_v.iter().all(|&v| v == self.vel)
    }
}

/// `dynamics.curve(t0, t1, midi, vel, fp=True, piano=piano)` (no arc, no hairpin): `vel` held
/// `fp_hold_s`, then down to `piano` over `fp_fall_s`.
pub fn curve_fp(p: &PlayerSpec, t0: f64, t1: f64, midi: i64, vel: f64, piano: f64) -> Shaped {
    let s = &p.player;
    let n = 2usize.max(((t1 - t0) / s.curve_points_s).ceil() as i64 as usize + 1);
    let t = linspace(t0, t1, n);
    // `base - start + piano` with no arc: (vel - vel) + piano, i.e. 0 + piano
    let pv = 0.0 + piano;
    let mut v: Vec<f64> = t
        .iter()
        .map(|&ti| {
            let fall = clip((ti - t0 - s.fp_hold_s) / s.fp_fall_s, 0.0, 1.0);
            clip(vel + (pv - vel) * (0.5 - 0.5 * (PI * fall).cos()), 0.0, 1.0)
        })
        .collect();
    v[0] = vel;
    if v.iter().all(|&x| (x - vel).abs() <= 1e-12) {
        v = vec![vel; n];
    }
    Shaped {
        t0_s: t0,
        t1_s: t1,
        midi,
        vel,
        knots_t: t,
        knots_v: v,
    }
}

/// `dynamics.apply(ctl, notes, breath, None, fade_s)`: the mouth's pressure x breath(midi, v(t))
/// / breath(midi, the note's velocity) over each note, handed back over `fade_s` after it.
pub fn apply(
    p: &PlayerSpec,
    mouth: &mut [f64],
    notes: &[Shaped],
    breath: &dyn Fn(i64, f64) -> f64,
    fade_s: f64,
) {
    if notes.iter().all(|s| s.flat()) {
        return;
    }
    let fs = p.fs;
    let n = mouth.len() as i64;
    let mut mult = vec![1.0; mouth.len()];
    let nf = round_int(fade_s * fs);
    let tail: Vec<f64> = (1..=nf)
        .map(|k| 0.5 + 0.5 * (PI * (k as f64 / nf.max(1) as f64)).cos())
        .collect();
    for s in notes {
        if s.flat() {
            continue;
        }
        let i0 = round_int(s.t0_s * fs).max(0).min(n);
        let i1 = round_int(s.t1_s * fs).max(i0).min(n);
        if i1 <= i0 {
            continue;
        }
        let mut grid: Vec<f64> = (i0..i1)
            .step_by(p.player.apply_step)
            .map(|i| i as f64)
            .collect();
        grid.push(i1 as f64);
        let v: Vec<f64> = grid
            .iter()
            .map(|g| interp(g / fs, &s.knots_t, &s.knots_v))
            .collect();
        let own = breath(s.midi, s.vel);
        let d: Vec<f64> = v.iter().map(|&x| breath(s.midi, x) / own).collect();
        for i in i0..i1 {
            mult[i as usize] *= interp(i as f64, &grid, &d);
        }
        let nt = nf.min(n - i1);
        let last = d[d.len() - 1];
        for k in 0..nt.max(0) {
            mult[(i1 + k) as usize] *= 1.0 + (last - 1.0) * tail[k as usize];
        }
    }
    for (m, x) in mouth.iter_mut().zip(&mult) {
        *m *= x;
    }
}
