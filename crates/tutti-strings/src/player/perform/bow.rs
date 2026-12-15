//! The bow in `perform`: `articulation_at`, `stroke_at`, `bow_to` (with `rest_start`), `release`,
//! `damp_released`, `crossing`, `start`, `attack_force`, `bow_change`.

use super::Performer;
use crate::player::hand::Place;
use crate::player::npy::{fkey, py_max, py_min, py_round, round_int};
use crate::player::track::Shape;

/// Python's `x or default` for an optional bite (0 and None are falsy).
fn or(bite: Option<f64>, default: f64) -> f64 {
    match bite {
        Some(b) if b != 0.0 => b,
        _ => default,
    }
}

impl Performer<'_> {
    /// `articulation_at(t)`: the kinds of a note starting at t (a set) and its end.
    pub(crate) fn articulation_at(&self, t: f64) -> (Vec<String>, Option<f64>) {
        let mut kinds: Vec<String> = Vec::new();
        let mut end = None;
        for (a, b, k) in &self.r.articulations {
            if (a - t).abs() < 1e-6 {
                end.get_or_insert(*b);
                if !kinds.contains(k) {
                    kinds.push(k.clone());
                }
            }
        }
        (kinds, end)
    }

    /// `stroke_at(t)`: (does a stroke start at t, the speed factor of the stroke t is in).
    fn stroke_at(&self, t: f64) -> (bool, f64) {
        let c = &self.p.constants;
        for &(a, b) in &self.r.strokes {
            if a - 1e-6 <= t && t < b - 1e-6 {
                let sp0 = self.vel_speed.get(&fkey(py_round(a, 6)));
                let fit = c.bow_plan * c.bow_length_m / py_max(b - a, 1e-3);
                let factor = match sp0 {
                    None => 1.0,
                    Some(&s) => py_min(1.0, fit / s),
                };
                return ((t - a).abs() < 1e-6, factor);
            }
        }
        (false, 1.0)
    }

    /// `bow_used_until(t)`.
    fn bow_used_until(&self, t: f64) -> f64 {
        self.used + self.st_speed.abs() * (t - self.st_t)
    }

    /// `bow_to(t, vel, string, legato)`: the bow onto `string` (a double stop's tilt between two)
    /// for a note at t.
    pub(crate) fn bow_to(&mut self, t: f64, vel: f64, string: f64, legato: bool) {
        let p = self.p;
        let c = &p.constants;
        let r = self.r;
        let n = self.n;
        let i_on = (round_int(t * self.fs).max(0) as usize).min(n - 1);
        let v_prev = if i_on > 0 {
            self.vel_track.a[i_on - 1]
        } else {
            0.0
        };
        if self.has_dynamic && v_prev > 0.0 && (v_prev - vel).abs() > 1e-9 {
            let (a, b) = (p.dynamics(v_prev), p.dynamics(vel));
            self.speed.a[i_on] *= b.0 / a.0;
            self.force.a[i_on] *= b.1 / a.1;
            self.beta.a[i_on] *= b.2 / a.2;
        }
        self.vel_track.set_from(t, vel);
        let (mut sp, mut fo, mut be) = p.dynamics(vel);
        fo *= c.force_compensation * self.chord_force;
        let (mut new_stroke, mut factor) = self.stroke_at(t);
        if !r.strokes.is_empty() && new_stroke {
            self.vel_speed.insert(fkey(py_round(t, 6)), sp);
            (new_stroke, factor) = self.stroke_at(t);
        }
        let trem: Vec<(f64, f64)> = r.tremolo.iter().map(|&(a, b, _)| (a, b)).collect();
        if self.within(t, &trem) {
            factor = 1.0;
        }
        sp *= factor;
        // (the range's floor holds a slower stroke's place; a step already nearer stays)
        be = py_max(
            be * factor.powf(c.beta_per_speed),
            py_min(c.beta_range.0, be),
        );
        let cross = if r.ideal { 1e-3 } else { c.cross_s };
        let mut acc = p.attack_accel(vel);
        // a step past the map's ends: the start keeps the end's time to speed, and under pp it
        // leans (`SOFT_LEAN_EASE_S`)
        let mut lean = 1.0;
        if let Some(v_end) = p.past_map(vel) {
            let (sp_end, fo_end, _) = p.dynamics(v_end);
            let (sp_own, fo_own, _) = p.dynamics(vel);
            acc *= sp_own / sp_end;
            if fo_own < fo_end {
                lean = (fo_end / fo_own).sqrt();
            }
        }
        if let Some(a_s) = &c.attack_string {
            let lo_s = string.floor() as usize;
            let hi_s = (string.ceil() as usize).min(a_s.len() - 1);
            acc *= py_min(a_s[lo_s], a_s[hi_s]);
        }
        let (kinds, t_end) = self.articulation_at(t);
        let has = |k: &str| kinds.iter().any(|s| s == k);
        if has("harmonic") || has("artificial") {
            (fo, sp) = (fo * c.harmonic_force, sp * c.harmonic_speed);
            be = py_max(be * c.harmonic_beta, c.beta_range.0 * c.harmonic_beta);
        }
        if (has("spiccato") || has("ricochet")) && c.spicc_beta != 1.0 {
            // a study: the bow farther from the bridge
            be = py_min(be * c.spicc_beta, c.beta_range.1);
        }
        let mut place = None;
        if has("ponticello") {
            place = Some(c.pont_x_m);
            fo *= c.pont_force;
        } else if has("flautando") {
            place = Some(c.tasto_x_m);
            fo *= c.flaut_force;
            sp *= c.flaut_speed;
        } else if has("tasto") {
            place = Some(c.tasto_x_m);
        }
        match place {
            Some(x) => {
                self.x_place.set_from(t, x);
                self.x_share.ramp(t, 0.05, 1.0, Shape::Cos);
            }
            None => self.x_share.ramp(t, 0.05, 0.0, Shape::Cos),
        }
        let martele = has("martele");
        if martele {
            acc = py_max(acc, c.martele_accel);
        }
        // the note's own factor on its start (`gestures`), inside its strings' limits
        let mut ax_note = self
            .attack_x_at
            .get(&fkey(py_round(t, 6)))
            .copied()
            .unwrap_or(1.0);
        // the note's own weight at a start from rest (`starts`)
        let start_x = self.start_x_at.get(&fkey(py_round(t, 6))).copied();
        if let Some(lim) = &c.attack_x_range
            && start_x.is_none()
        {
            let lo_s = string.floor() as usize;
            let hi_s = (string.ceil() as usize).min(lim.len() - 1);
            for s_lim in [lo_s, hi_s] {
                let (x_lo, x_hi) = lim[s_lim];
                if let Some(v) = x_lo {
                    ax_note = py_max(ax_note, v);
                }
                if let Some(v) = x_hi {
                    ax_note = py_min(ax_note, v);
                }
            }
        }
        let mut bite_now = if martele { Some(c.martele_bite) } else { None };
        if bite_now.is_none() && has("accent") {
            bite_now = Some(c.accent_bite);
        }
        if legato {
            self.used = self.bow_used_until(t);
            let at_rest = self.speed.at_trunc(t).abs() < 1e-3;
            if c.rest_turn_attack && new_stroke && at_rest {
                self.dir = -self.dir;
                self.used = 0.0;
                self.rest_start(t, fo, sp, acc * ax_note, bite_now, string, lean, start_x);
            } else if new_stroke || self.used > c.bow_length_m - 0.05 {
                self.bow_change(t);
                self.force
                    .ramp(t, c.change_s / 2.0, c.change_force * fo, Shape::Cos);
                let bite = or(bite_now, if new_stroke { c.legato_bite } else { c.bite });
                self.start(
                    t + c.change_s / 2.0,
                    fo,
                    sp,
                    py_max(acc, c.change_accel) * ax_note,
                    bite,
                    None,
                );
            } else if c.portato_attack && self.speed.at_trunc(t).abs() < 0.3 * sp {
                self.rest_start(t, fo, sp, acc * ax_note, bite_now, string, lean, start_x);
            } else {
                self.speed.ramp(t, 0.03, self.dir * sp, Shape::Cos);
                self.force.ramp(t, 0.03, fo, Shape::Cos);
                if let Some(b) = bite_now
                    && b != 0.0
                {
                    self.force.ramp(t, c.settle_s, b * fo, Shape::Cos);
                    self.force
                        .ramp(t + c.settle_s, c.bite_ease_s, fo, Shape::Cos);
                }
            }
            if (self.tilt.at_trunc(t) - string).abs() > 1e-6 {
                self.crossing(t, cross, string, fo, sp, new_stroke);
            }
        } else if self.sounding {
            self.bow_change(t);
            let f_now = self.force.at_trunc(t);
            self.force
                .ramp(t, c.change_s / 2.0, c.change_force * f_now, Shape::Cos);
            self.start(
                t + c.change_s / 2.0,
                fo,
                sp,
                py_max(acc, c.change_accel) * ax_note,
                or(bite_now, c.bite),
                None,
            );
            self.tilt
                .ramp(t, py_min(cross, c.change_s), string, Shape::Cos);
        } else {
            self.dir = self
                .dir_at
                .get(&fkey(py_round(t, 6)))
                .copied()
                .unwrap_or(1.0);
            self.used = 0.0;
            self.tilt.set_from(t, string);
            self.rest_start(t, fo, sp, acc * ax_note, bite_now, string, lean, start_x);
        }
        let share = if martele {
            c.martele_share
        } else {
            c.staccato_share
        };
        let stop_s = if martele {
            c.martele_stop_s
        } else {
            c.staccato_stop_s
        };
        if let Some(te) = t_end
            && (has("staccato") || martele)
        {
            let strokes = &r.strokes;
            let mut slurred =
                !strokes.is_empty() && !self.stroke_at(te).0 && self.within(te, strokes);
            if c.loure_last_slows && c.portato_min_speed > 0.0 && !strokes.is_empty() {
                slurred = slurred
                    || strokes
                        .iter()
                        .any(|&(s0, s1)| s0 + 1e-6 < t && t < s1 - 1e-6);
            }
            let floor = if slurred && !martele {
                c.portato_min_speed * self.dir * sp
            } else {
                0.0
            };
            let t_stop = t + share * (te - t);
            if c.release_s.is_some() && floor == 0.0 && !martele {
                self.release(t_stop, stop_s);
            } else {
                self.speed.ramp(t_stop, stop_s, floor, Shape::Cos);
            }
        } else if c.release_s.is_some()
            && let Some(ds) = c.detache_share
            && kinds.iter().all(|k| k == "accent")
        {
            let t_off = self.note_off_at.get(&fkey(py_round(t, 6))).copied();
            if let Some(t_off) = t_off {
                let own = r
                    .strokes
                    .iter()
                    .any(|&(a, b)| (a - t).abs() < 1e-6 && b <= t_off + 0.02);
                if own && t_off - t <= c.detache_max_s {
                    self.release(t + ds * (t_off - t), c.stop_s);
                }
            }
        }
        self.beta.ramp(t, 0.05, be, Shape::Cos);
        self.st_t = t;
        self.st_speed = sp;
    }

    /// `rest_start`: a start from rest, the note's own weight (`start_x`), else the string's own
    /// (`START_STRING`) with a soft step's `lean`, unless a bite is asked.
    #[allow(clippy::too_many_arguments)]
    fn rest_start(
        &mut self,
        t: f64,
        fo: f64,
        sp: f64,
        acc: f64,
        bite: Option<f64>,
        string: f64,
        lean: f64,
        start_x: Option<f64>,
    ) {
        let c = &self.p.constants;
        if let Some(x) = start_x
            && bite.is_none()
        {
            self.start(t, fo, sp, acc, x, Some(c.start_ease_s));
        } else if let Some(ss) = &c.start_string
            && bite.is_none()
        {
            let i = (string.round_ties_even() as i64)
                .max(0)
                .min(ss.len() as i64 - 1) as usize;
            let (b, ax) = ss[i];
            let ease = if lean == 1.0 {
                c.start_ease_s
            } else {
                c.soft_lean_ease_s
            };
            self.start(t, fo, sp, acc * ax, b * lean, Some(ease));
        } else if lean != 1.0 && bite.is_none() {
            self.start(t, fo, sp, acc, c.bite * lean, Some(c.soft_lean_ease_s));
        } else {
            self.start(t, fo, sp, acc, or(bite, c.bite), None);
        }
    }

    /// `release(t, slow_s)`: the bow slowing to `RELEASE_SPEED`, leaving the string while it moves
    /// (`RELEASE_S`), stopping in the air.
    pub(crate) fn release(&mut self, t: f64, slow_s: f64) {
        let c = &self.p.constants;
        let rel = c.release_s.expect("RELEASE_S set");
        let mut slow_s = slow_s;
        if slow_s > 0.0 && c.release_speed != 1.0 {
            let i = (round_int(t * self.fs).max(0) as usize).min(self.n - 1);
            let v = self.speed.a[i];
            self.speed.ramp(t, slow_s, c.release_speed * v, Shape::Cos);
        } else {
            slow_s = 0.0;
        }
        self.force.ramp(t + slow_s, rel, 0.0, Shape::Cos);
        self.speed.ramp(t + slow_s + rel, c.stop_s, 0.0, Shape::Cos);
        self.released = Some(t + slow_s + rel);
    }

    /// `damp_released(t_on, p)`: the hand's damping after the release (`RELEASE_DAMP`).
    pub(crate) fn damp_released(&mut self, t_on: f64, p: Option<Place>) {
        let c = &self.p.constants;
        let t_l = self.released.take();
        let (Some(t_l), Some(kind), Some(p)) = (t_l, c.release_damp.as_deref(), p) else {
            return;
        };
        let nxt = self.next_onset(t_on);
        let mut t_d = match c.release_damp_s {
            Some(s) => t_l + s,
            None if nxt < f64::INFINITY => nxt - c.release_damp_hold_s,
            None => t_l + c.release_ring_s,
        };
        t_d = py_max(t_d, t_l);
        let t_end = py_min(t_d + c.pizz_damp_s, nxt - 0.005);
        if t_end <= t_d + 0.005 {
            return;
        }
        if kind == "finger" && p.finger != 0 {
            for k in 0..c.n_fingers {
                if self.finger_at[k].0 == p.string && self.finger_at[k].2 {
                    self.lift(t_d, k, true);
                }
            }
            return;
        }
        let length = self.length_of(&p);
        let fs = self.fs;
        self.pk_string[1].set_from(t_d, p.string as f64);
        self.pk_x[1].set_from(t_d, py_min(c.pizz_x_m, 0.6 * length));
        self.pk_y[1].set_from(t_d, 0.0);
        self.pk_release[1].set_from(t_d, f64::INFINITY);
        self.pk_press[1].fill_from_index(round_int(t_d * fs), 0.0);
        self.pk_press[1].ramp(t_d + 1.0 / fs, c.pizz_damp_touch_s, 1.0, Shape::Cos);
        self.pk_press[1].ramp(t_end, 0.005, 0.0, Shape::Cos);
        self.pk_string[1].set_from(t_end + 0.006, -1.0);
        self.hand_damped = true;
    }

    /// `crossing(t, cross, string, fo, sp, changed)`: the bow tilting to `string` within a stroke.
    fn crossing(&mut self, t: f64, cross: f64, string: f64, fo: f64, sp: f64, changed: bool) {
        let c = &self.p.constants;
        let mut lead = c.cross_lead_s;
        let mut cross = cross;
        if c.cross_fit && cross > 1e-3 {
            let ons = &self.note_ons;
            let k = ons.partition_point(|&u| u < t - 1e-9);
            let mut fit = cross;
            if 0 < k && k < ons.len() {
                fit = py_min(fit, t - ons[k - 1]);
            }
            if k + 1 < ons.len() {
                fit = py_min(fit, ons[k + 1] - t);
            }
            let fit = py_max(fit, 1e-3);
            (lead, cross) = (lead * fit / cross, fit);
        }
        let t0 = py_max(t - lead, 0.0);
        self.tilt.ramp(t0, cross, string, Shape::Cos);
        if c.cross_force != 1.0 {
            self.force.ramp(t0, cross, c.cross_force * fo, Shape::Cos);
            self.force.ramp(t0 + cross, c.cross_ease_s, fo, Shape::Cos);
        }
        if c.cross_speed != 1.0 && !changed {
            let d = self.dir;
            self.speed
                .ramp(t0, 0.5 * cross, d * sp * c.cross_speed, Shape::Cos);
            self.speed
                .ramp(t0 + cross, c.cross_ease_s, d * sp, Shape::Cos);
        }
    }

    /// `start(t, fo, sp, acc, bite, ease_s)`: the bow moving off at t (`ATTACK`).
    fn start(&mut self, t: f64, fo: f64, sp: f64, acc: f64, bite: f64, ease_s: Option<f64>) {
        let c = &self.p.constants;
        if c.attack == "bite" {
            self.attack_force(t, fo, bite);
            self.speed.ramp(t, c.attack_s, self.dir * sp, Shape::Cos);
            return;
        }
        self.force.ramp(t, c.settle_s, bite * fo, Shape::Cos);
        let ramp = py_min(sp / acc, c.attack_max_s);
        self.speed
            .ramp(t + c.settle_s, ramp, self.dir * sp, Shape::Linear);
        if bite != 1.0 {
            self.force.ramp(
                t + c.settle_s + ramp,
                ease_s.unwrap_or(c.bite_ease_s),
                fo,
                Shape::Cos,
            );
        }
    }

    /// `attack_force(t, fo, bite)`.
    fn attack_force(&mut self, t: f64, fo: f64, bite: f64) {
        let c = &self.p.constants;
        self.force.ramp(t, c.attack_s, bite * fo, Shape::Cos);
        if bite != 1.0 {
            self.force
                .ramp(t + c.attack_s, c.bite_ease_s, fo, Shape::Cos);
        }
    }

    /// `bow_change(t)`: the plan's direction (a hook when it's the same way), else the other way.
    fn bow_change(&mut self, t: f64) {
        let c = &self.p.constants;
        self.dir = self
            .dir_at
            .get(&fkey(py_round(t, 6)))
            .copied()
            .unwrap_or(-self.dir);
        self.used = 0.0;
        self.speed.ramp(t, c.change_s / 2.0, 0.0, Shape::Cos);
    }
}
