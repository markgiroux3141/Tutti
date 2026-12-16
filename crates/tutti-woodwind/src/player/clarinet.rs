//! `clarinet.perform` (tutti/woodwind/clarinet.py) as the player calls it: `air.perform` on the
//! clarinet's keywork, the players' breath law (`loudness.clarinet_players_gamma` by
//! `reshape_breath`), the tongued attack's overshoot (`attack_overshoot`), the breath's release
//! on the notes asked (`breath_release`), the soft landing (`fingers.land_softly`).

use super::air::{self, Shape, Track};
use super::{Controls, Event, PlayerSpec, sorted_playable, without};
use std::collections::HashMap;
use std::f64::consts::PI;
use tutti_numpy::np::{clip, interp, lfilter, maximum, py_max, py_min, round_int};

/// `loudness.linear_gamma`: p_mouth / p_M for a velocity (`air.BREATH_GAMMA`).
pub fn linear_gamma(p: &PlayerSpec, vel: f64) -> f64 {
    let (lo, hi) = (p.air.breath_gamma[0], p.air.breath_gamma[1]);
    lo + (hi - lo) * py_min(py_max(vel, 0.0), 1.0)
}

/// `loudness.players_gamma`: p_mouth / p_M for a velocity on `PLAYERS_KPA`.
pub fn players_gamma(p: &PlayerSpec, vel: f64) -> f64 {
    let v: Vec<f64> = p.clarinet.players_kpa.iter().map(|r| r[0]).collect();
    let kpa: Vec<f64> = p.clarinet.players_kpa.iter().map(|r| r[1]).collect();
    interp(py_min(py_max(vel, 0.0), 1.0), &v, &kpa) * 1e3 / p.air.p_m_pa
}

/// `loudness.clarinet_players_gamma`: `players_gamma` from mf up; below mf each note's level
/// curve (`_below_mf`), its mf at the players' mf.
pub fn clarinet_players_gamma(p: &PlayerSpec, midi: i64, vel: f64) -> f64 {
    let c = &p.clarinet;
    if vel >= c.mf_vel {
        return players_gamma(p, vel);
    }
    let Some(curve) = p.curve(midi) else {
        return players_gamma(p, vel);
    };
    let g_mf = players_gamma(p, c.mf_vel);
    let (g, lv) = (&curve.gamma, &curve.level_db);
    if g_mf <= g[0] {
        return players_gamma(p, vel);
    }
    let target = interp(g_mf, g, lv) + c.pp_db * (1.0 - py_max(vel, 0.0) / c.mf_vel);
    if target <= lv[0] {
        return g[0];
    }
    // np.searchsorted(lv, target): the first level >= target
    let k = lv.partition_point(|&x| x < target);
    assert!(
        k < lv.len(),
        "the breath law: {midi} at {vel} past its level curve"
    );
    if lv[k] == lv[k - 1] {
        return g[k];
    }
    let w = (target - lv[k - 1]) / (lv[k] - lv[k - 1]);
    g[k - 1] + w * (g[k] - g[k - 1])
}

/// `loudness.breath_track`: `air.perform`'s breath (no noise) with `gamma(midi, vel)` (x p_M).
pub fn breath_track(
    p: &PlayerSpec,
    events: &[Event],
    n: usize,
    gamma: &dyn Fn(i64, f64) -> f64,
) -> Vec<f64> {
    let s = &p.air;
    let pm = s.p_m_pa;
    let mut breath = Track::new(n, 0.0);
    let mut held: Vec<i64> = vec![];
    let mut sounding = false;
    let mut vel_of: HashMap<i64, f64> = HashMap::new();
    for e in sorted_playable(p, events) {
        if e.on {
            vel_of.insert(e.midi, e.vel);
            held = without(&held, e.midi);
            held.push(e.midi);
            let dur = if sounding {
                s.legato_breath_s
            } else {
                s.breath_on_s
            };
            breath.ramp(p.fs, e.t_s, dur, gamma(e.midi, e.vel) * pm, Shape::Cos);
            sounding = true;
        } else {
            let was = held.last().copied();
            held = without(&held, e.midi);
            if Some(e.midi) != was {
                continue;
            }
            if let Some(&h) = held.last() {
                let g = gamma(h, vel_of[&h]) * pm;
                breath.ramp(p.fs, e.t_s, s.legato_breath_s, g, Shape::Cos);
            } else {
                breath.ramp(
                    p.fs,
                    e.t_s + s.breath_hold_s,
                    s.breath_off_s,
                    0.0,
                    Shape::Cos,
                );
                sounding = false;
            }
        }
    }
    breath.a
}

/// `loudness.reshape_breath` with the players' law: the mouth's pressure x new / old.
pub fn reshape_breath(p: &PlayerSpec, mouth: &mut [f64], events: &[Event]) {
    let n = mouth.len();
    let old = breath_track(p, events, n, &|_m, v| linear_gamma(p, v));
    let new = breath_track(p, events, n, &|m, v| clarinet_players_gamma(p, m, v));
    if old == new {
        return;
    }
    for ((m, o), w) in mouth.iter_mut().zip(&old).zip(&new) {
        let ratio = if *o > 0.0 { w / o } else { 1.0 };
        *m *= ratio;
    }
}

/// `clarinet.tongued_onsets`: the key times of the notes tongued from silence.
pub fn tongued_onsets(p: &PlayerSpec, events: &[Event]) -> Vec<f64> {
    let mut out = vec![];
    let mut held: Vec<i64> = vec![];
    for e in sorted_playable(p, events) {
        if e.on {
            if held.is_empty() {
                out.push(e.t_s);
            }
            held = without(&held, e.midi);
            held.push(e.midi);
        } else {
            held = without(&held, e.midi);
        }
    }
    out
}

/// The overshoot's gain on the breath: `over` from each key `t0` until `hold` after the tongue
/// leaves, back over `fall` (a raised cosine); `clarinet.attack_overshoot`'s and
/// `clarinet_player.attacks`' shape, the onsets multiplied in turn.
pub(crate) fn overshoot(
    gain: &mut [f64],
    fs: f64,
    t0: f64,
    tongue_delay_s: f64,
    over: f64,
    hold_s: f64,
    fall_s: f64,
) {
    for (i, g) in gain.iter_mut().enumerate() {
        let t = i as f64 / fs;
        let x = (t - (t0 + tongue_delay_s + hold_s)) / fall_s;
        let bump = if t < t0 {
            0.0
        } else if x < 0.0 {
            1.0
        } else {
            0.5 + 0.5 * (PI * clip(x, 0.0, 1.0)).cos()
        };
        *g *= 1.0 + over * bump;
    }
}

/// `clarinet.attack_overshoot` with the clarinet's sizes.
pub fn attack_overshoot(p: &PlayerSpec, mouth: &mut [f64], onsets: &[f64]) {
    let c = &p.clarinet;
    if onsets.is_empty() || c.attack_over == 0.0 {
        return;
    }
    let mut gain = vec![1.0; mouth.len()];
    for &t0 in onsets {
        overshoot(
            &mut gain,
            p.fs,
            t0,
            p.air.tongue_delay_s,
            c.attack_over,
            c.attack_hold_s,
            c.attack_fall_s,
        );
    }
    for (m, g) in mouth.iter_mut().zip(&gain) {
        *m *= g;
    }
}

/// `clarinet.breath_release(ctl, events, seconds, only)`: the notes released at a time in `only`
/// (within 1 ms) ended by the breath.
pub fn breath_release(
    p: &PlayerSpec,
    mouth: &mut [f64],
    events: &[Event],
    seconds: f64,
    only: &[f64],
) {
    let fs = p.fs;
    let playable = sorted_playable(p, events);
    let n = mouth.len() as i64;
    let mut held: Vec<i64> = vec![];
    let mut note_on = 0.0;
    let mut ends: Vec<(f64, f64)> = vec![];
    for e in &playable {
        if e.on {
            note_on = e.t_s;
            held = without(&held, e.midi);
            held.push(e.midi);
        } else {
            let was = held.last().copied();
            held = without(&held, e.midi);
            if Some(e.midi) == was && held.is_empty() {
                ends.push((note_on, e.t_s));
            }
        }
    }
    let onsets: Vec<f64> = playable.iter().filter(|e| e.on).map(|e| e.t_s).collect();
    for (start, off) in ends {
        let nxt = onsets.iter().copied().find(|&t| t > off).unwrap_or(seconds);
        if !only.iter().any(|&t| (off - t).abs() < 1e-3) {
            continue;
        }
        let r = py_min(p.clarinet.breath_release_s, 0.5 * (off - start));
        let i0 = round_int((off - r) * fs);
        let i1 = round_int(off * fs).min(n);
        let i2 = round_int(nxt * fs).min(n);
        let d = (i1 - i0).max(1) as f64;
        for x in i0.max(0)..i1 {
            mouth[x as usize] *= 0.5 + 0.5 * (PI * (x - i0) as f64 / d).cos();
        }
        for x in i1.max(0)..i2 {
            mouth[x as usize] = 0.0;
        }
        let j = (i2 + round_int(p.air.breath_on_s * fs)).min(n);
        if j > i2 {
            let m = (j - i2) as f64;
            for (k, x) in (i2..j).enumerate() {
                let w = (k + 1) as f64 / m;
                mouth[x as usize] *= 0.5 - 0.5 * (PI * w).cos();
            }
        }
    }
}

/// `fingers.soft_landing`: each hole's area through the seal's filter, started at rest on its
/// first sample (a constant column kept), then clipped at 0.
pub fn soft_landing(p: &PlayerSpec, area: &mut [Vec<f64>]) {
    let c = &p.clarinet;
    for col in area.iter_mut() {
        if !col.is_empty() && col.iter().any(|&v| v != col[0]) {
            let zi: Vec<f64> = c.seal_zi.iter().map(|z| z * col[0]).collect();
            *col = lfilter(&c.seal_b, &c.seal_a, col, &zi);
        }
        for v in col.iter_mut() {
            *v = maximum(*v, 0.0);
        }
    }
}

/// How the notes before a silence end (`clarinet.perform`'s `releases`).
pub enum Releases<'a> {
    Tongue,
    /// the key release times of the notes the breath ends
    Breath(&'a [f64]),
}

/// `clarinet.perform(events, seconds, seed, law="players", attack, releases=...)` (gestures
/// "smooth", not `ideal`).
pub fn perform(
    p: &PlayerSpec,
    events: &[Event],
    seconds: f64,
    seed: u64,
    attack: bool,
    releases: Releases,
) -> Controls {
    let onsets = tongued_onsets(p, events);
    let mut ctl = air::perform(p, events, seconds, seed);
    reshape_breath(p, &mut ctl.mouth, events);
    if attack {
        attack_overshoot(p, &mut ctl.mouth, &onsets);
    }
    if let Releases::Breath(only) = releases {
        breath_release(p, &mut ctl.mouth, events, seconds, only);
    }
    soft_landing(p, &mut ctl.area);
    ctl
}
