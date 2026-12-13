//! The separate stroke generators (SR7), as `player.py` writes them over the bow's tracks after
//! the event loop: the bowed tremolo (`bowed_tremolo`), spiccato's one caught bounce per note
//! (`bounced_bow`), ricochet's thrown groups bouncing freely (`ricochet_bow`), and the bounce's
//! mechanics they share (`bounce_contact`: the rigid bow turning about the frog on the hair and
//! the string in series; `bounce_pulse` / `ricochet_train`: the contact force through a landing,
//! with the hair's own mass when `BOUNCE_SLOPE` > 1).

use super::dynamics::{lin_interp, string_stiffness_n_m};
use super::npy::{cpow, cumsum, geomspace, mean, py_max, py_min, py_round, round_int};
use super::profile::PlayerProfile;
use super::shapes::{NoteShape, shape_samples};
use serde::Serialize;
use std::f64::consts::PI;

/// A spiccato or ricochet note: (t0, t1, velocity, string).
pub type StrokeNote = (f64, f64, f64, i32);

/// A ricochet throw's figures (`Plan.bounces`).
#[derive(Clone, Debug, Serialize)]
pub struct Bounce {
    pub t: f64,
    pub hair_m: f64,
    pub bounce_hz: f64,
    pub throw_peak_n: f64,
    pub landings_s: Vec<f64>,
    pub peaks_n: Vec<f64>,
}

/// `[a:b]` of a length-n array for non-negative indices.
fn span(a: i64, b: i64, n: usize) -> (usize, usize) {
    super::perform::py_slice(a, b, n)
}

/// `int(np.argmax(x))` (the first maximum; 0 for an empty array).
fn argmax(x: &[f64]) -> usize {
    let mut k = 0;
    for (i, &v) in x.iter().enumerate() {
        if v > x[k] {
            k = i;
        }
    }
    k
}

/// `landings(force)`: the samples where a contact starts (the force rising from zero).
pub fn landings(force: &[f64]) -> Vec<usize> {
    (0..force.len())
        .filter(|&i| force[i] > 0.0 && (i == 0 || force[i - 1] <= 0.0 || force[i - 1].is_nan()))
        .collect()
}

impl PlayerProfile {
    /// `tremolo_rate(vel)`: an unmeasured tremolo's strokes a second.
    pub fn tremolo_rate(&self, vel: f64) -> f64 {
        lin_interp(vel, &self.constants.tremolo_rate)
    }

    /// `bowed_tremolo(speed, force, vel, t0, t1, rate, shape)`, in place. `shape`: the note's
    /// own shape of the rate (`tremolo_rate_shapes`), a factor on it through the note.
    #[allow(clippy::needless_range_loop, clippy::too_many_arguments)]
    pub fn bowed_tremolo(
        &self,
        speed: &mut [f64],
        force: &mut [f64],
        vel: &[f64],
        t0: f64,
        t1: f64,
        rate: Option<f64>,
        shape: Option<&NoteShape>,
    ) {
        let c = &self.constants;
        let fs = self.fs;
        let n = speed.len();
        let i0 = round_int(t0 * fs);
        let i1 = round_int(t1 * fs).min(n as i64);
        if i1 - i0 < (0.02 * fs) as i64 {
            return;
        }
        let look = (0.05 * fs) as i64;
        let (lo, hi) = span(i0, i0 + look, n);
        let z = speed[lo..hi].iter().position(|v| v.abs() <= 1e-12);
        let j0 = i0 + z.map_or(0, |z| z as i64);
        let after = speed[((j0 + (0.03 * fs) as i64) as usize).min(n - 1)];
        let sign = if after >= 0.0 { 1.0 } else { -1.0 };
        let v = vel[((j0 + 1) as usize).min(n - 1)];
        let r = rate.unwrap_or_else(|| self.tremolo_rate(v));
        let span_s = (i1 - j0) as f64 / fs;
        let (a, b) = span(j0, i1, n);
        // each sample's rate and the stroke's turn there (a sine of the strokes done)
        let (rates, turn): (Vec<f64>, Vec<f64>) = match shape {
            None => {
                let n_strokes = (2 * round_int((span_s * r - 1.0) / 2.0) + 1).max(1);
                let r = n_strokes as f64 / span_s;
                let w = PI * r;
                let turn = (a..b).map(|i| (w * ((i - a) as f64 / fs)).sin()).collect();
                (vec![r; b - a], turn)
            }
            Some((s0, s1, pts)) => {
                // the rate per sample, the strokes done by each sample's end, and by its start
                let rr: Vec<f64> = shape_samples(pts, *s0, *s1, a, b, fs)
                    .iter()
                    .map(|x| r * x)
                    .collect();
                let done: Vec<f64> = cumsum(&rr).iter().map(|v| v / fs).collect();
                let total = done[done.len() - 1];
                let n_strokes = (2 * round_int((total - 1.0) / 2.0) + 1).max(1);
                let k = n_strokes as f64 / total;
                let turn = (0..rr.len())
                    .map(|i| {
                        let d = if i == 0 { 0.0 } else { done[i - 1] };
                        (PI * (d * k)).sin()
                    })
                    .collect();
                (rr.iter().map(|v| v * k).collect(), turn)
            }
        };
        let accel = c.tremolo_law == "accel";
        let acc = if accel {
            c.tremolo_accel * self.dynamics(v).0 / self.dynamics(c.tremolo_accel_ref_vel).0
        } else {
            0.0
        };
        let flat = 0.5 * PI * c.tremolo_speed * self.dynamics(v).0;
        for i in a..b {
            let peak = if accel {
                acc / (PI * rates[i - a])
            } else {
                flat
            };
            speed[i] = sign * peak * turn[i - a];
        }
        if c.tremolo_force != 1.0 {
            for f in force[a..b].iter_mut() {
                *f *= c.tremolo_force;
            }
        }
        if c.tremolo_turn_dip {
            for i in a..b {
                let s = turn[i - a].abs();
                force[i] *= c.change_force + (1.0 - c.change_force) * s;
            }
        }
        let (ra, rb) = span(i1, i1 + (0.1 * fs) as i64, n);
        if let Some(z) = speed[ra..rb].iter().position(|v| v.abs() <= 1e-12) {
            for s in speed[ra..ra + z].iter_mut() {
                *s = 0.0;
            }
        } else if rb > ra {
            let k = ((0.03 * fs) as usize).min(rb - ra);
            for j in 0..k {
                speed[ra + j] *= j as f64 / k as f64;
            }
        }
    }

    /// `bounce_contact(hair_m, x_bow_m, tension, length)`: (the mass at the contact, the contact's
    /// stiffness, the bow's weight there).
    pub fn bounce_contact(
        &self,
        hair_m: f64,
        x_bow_m: f64,
        tension_n: f64,
        length_m: f64,
    ) -> (f64, f64, f64) {
        let c = &self.constants;
        let hl = c.hair_length_m;
        let r = py_min(py_max(hair_m, 0.05), hl - 0.05);
        let k_hair = c.hair_tension_n * hl / (r * (hl - r));
        let k_str = string_stiffness_n_m(tension_n, length_m, x_bow_m);
        let k = 1.0 / (1.0 / k_hair + 1.0 / k_str);
        (
            c.bow_j_kg_m2 / cpow(r, 2.0),
            k,
            c.bow_mass_kg * 9.81 * c.bow_balance_m / r,
        )
    }

    /// The hair's mass between the string and the rigid bow (`_bounce_pulse_hair`'s constants):
    /// (kc, ks, m2, cs).
    fn hair_mass(&self, k: f64) -> (f64, f64, f64, f64) {
        let c = &self.constants;
        let kc = c.bounce_slope * k;
        let ks = 1.0 / (1.0 / k - 1.0 / kc);
        let w2 = 2.0 * PI * c.bounce_ripple_hz;
        let m2 = (kc + ks) / (w2 * w2);
        let cs = ((kc + ks) * m2).sqrt() / c.bounce_ripple_q;
        (kc, ks, m2, cs)
    }

    /// `bounce_pulse(m, k, f0, v_land)`: one landing's contact force until the bow leaves.
    pub fn bounce_pulse(&self, m: f64, k: f64, f0: f64, v_land: f64) -> Vec<f64> {
        let c = &self.constants;
        let dt = 1.0 / self.fs;
        let cd = (k * m).sqrt() / c.bounce_q;
        let steps = (0.5 * self.fs) as usize;
        let mut out = Vec::new();
        if c.bounce_slope > 1.0 {
            let (kc, ks, m2, cs) = self.hair_mass(k);
            let (mut y1, mut v1, mut y2, mut v2) = (0.0, -v_land, 0.0, -v_land);
            for _ in 0..steps {
                let fc = if y2 < 0.0 { -kc * y2 - cd * v2 } else { 0.0 };
                if !out.is_empty() && fc <= 0.0 {
                    break;
                }
                let fc = py_max(fc, 0.0);
                let fl = ks * (y1 - y2) + cs * (v1 - v2);
                v2 += (fc + fl) / m2 * dt;
                v1 += (-fl - f0) / m * dt;
                y2 += v2 * dt;
                y1 += v1 * dt;
                out.push(fc);
            }
            return out;
        }
        let (mut y, mut v) = (0.0, -v_land);
        for _ in 0..steps {
            let fc = if y < 0.0 { -k * y - cd * v } else { 0.0 };
            if !out.is_empty() && fc <= 0.0 {
                break;
            }
            let fc = py_max(fc, 0.0);
            v += (fc - f0) / m * dt;
            y += v * dt;
            out.push(fc);
        }
        out
    }

    /// `landing_speed(m, k, f0, peak)`: the landing whose undamped peak is `peak`.
    pub fn landing_speed(m: f64, k: f64, f0: f64, peak: f64) -> f64 {
        (py_max(cpow(peak - f0, 2.0) - f0 * f0, 0.0) / (k * m)).sqrt()
    }

    /// `spiccato_hair_m(rate_hz, x_bow_m, tension, length)`: the place on the hair.
    pub fn spiccato_hair_m(
        &self,
        rate_hz: f64,
        x_bow_m: f64,
        tension_n: f64,
        length_m: f64,
    ) -> f64 {
        let c = &self.constants;
        if let Some(h) = c.spicc_hair_m {
            return h;
        }
        let target = rate_hz + c.spicc_above_rate_hz;
        let (mut lo, mut hi) = c.spicc_hair_range_m;
        let f = |r: f64| {
            let (m, k, _w) = self.bounce_contact(r, x_bow_m, tension_n, length_m);
            (k / m).sqrt() / (2.0 * PI)
        };
        if f(lo) >= target {
            return lo;
        }
        if f(hi) <= target {
            return hi;
        }
        for _ in 0..40 {
            let mid = 0.5 * (lo + hi);
            if f(mid) < target {
                lo = mid;
            } else {
                hi = mid;
            }
        }
        0.5 * (lo + hi)
    }

    /// `spiccato_speed(vel)`: the stroke's peak speed.
    pub fn spiccato_speed(&self, vel: f64) -> f64 {
        lin_interp(vel, &self.constants.spicc_speed)
    }

    /// `bounced_bow(speed, force, notes, x_bow, tensions, lengths, next_on, keep_dir)`, in place.
    #[allow(clippy::too_many_arguments)]
    pub fn bounced_bow(
        &self,
        speed: &mut [f64],
        force: &mut [f64],
        notes: &[StrokeNote],
        x_bow: &[f64],
        tensions_n: [f64; 4],
        lengths: &[f64],
        next_on: &[f64],
        keep_dir: &[bool],
    ) {
        let c = &self.constants;
        let fs = self.fs;
        let n = speed.len();
        let mut sign = 1.0;
        for (j, &(t0, t1, vel, s)) in notes.iter().enumerate() {
            let i0 = round_int(t0 * fs);
            if i0 >= n as i64 {
                break;
            }
            let i0u = i0.max(0) as usize;
            if j > 0 && !keep_dir[j] {
                sign = -sign;
            }
            let ten = tensions_n[s as usize];
            let (xb, ln) = (x_bow[i0u], lengths[i0u]);
            let r_h = self.spiccato_hair_m(1.0 / py_max(t1 - t0, 1e-3), xb, ten, ln);
            let (m, k, w) = self.bounce_contact(r_h, xb, ten, ln);
            let peak = c.spicc_peak * self.dynamics(vel).1;
            let f0 = py_min(w, c.spicc_static_share * peak);
            let pulse = self.bounce_pulse(m, k, f0, Self::landing_speed(m, k, f0, peak));
            let kp = argmax(&pulse);
            let lag = c.spicc_lag_deg / 360.0 * 2.0 * pulse.len() as f64 / fs;
            let tc = t0 + kp as f64 / fs - lag;
            let dur = t1 - t0;
            let half = tc - dur / 2.0;
            let a = round_int(half * fs).max(0);
            let b = round_int((tc + dur / 2.0) * fs).min(n as i64);
            let amp = sign * self.spiccato_speed(vel);
            for i in a..b {
                let tau = (i as f64 / fs - half) / dur;
                speed[i as usize] = amp * (PI * tau).sin();
            }
            let j1 = (i0u + pulse.len()).min(n);
            let t_off = py_max(t1, next_on[j]);
            let e = if t_off.is_finite() {
                round_int(t_off * fs).min(n as i64)
            } else {
                n as i64
            };
            let (fa, fb) = span(i0, e, n);
            for f in force[fa..fb].iter_mut() {
                *f = 0.0;
            }
            if j1 > i0u {
                force[i0u..j1].copy_from_slice(&pulse[..j1 - i0u]);
            }
        }
    }

    /// `ricochet_train(m, k, f0, v_land, seconds)`: a landing's free bounces, not caught.
    pub fn ricochet_train(&self, m: f64, k: f64, f0: f64, v_land: f64, seconds: f64) -> Vec<f64> {
        let c = &self.constants;
        let dt = 1.0 / self.fs;
        let cd = (k * m).sqrt() / c.bounce_q;
        let n = (seconds * self.fs) as usize;
        let mut out = vec![0.0; n];
        if c.bounce_slope > 1.0 {
            let (kc, ks, m2, cs) = self.hair_mass(k);
            let (mut y1, mut v1, mut y2, mut v2) = (0.0, -v_land, 0.0, -v_land);
            for o in out.iter_mut() {
                let fc = if y2 < 0.0 {
                    py_max(-kc * y2 - cd * v2, 0.0)
                } else {
                    0.0
                };
                let fl = ks * (y1 - y2) + cs * (v1 - v2);
                v2 += (fc + fl) / m2 * dt;
                v1 += (-fl - f0) / m * dt;
                y2 += v2 * dt;
                y1 += v1 * dt;
                *o = fc;
            }
            return out;
        }
        let (mut y, mut v) = (0.0, -v_land);
        for o in out.iter_mut() {
            let fc = if y < 0.0 {
                py_max(-k * y - cd * v, 0.0)
            } else {
                0.0
            };
            v += (fc - f0) / m * dt;
            y += v * dt;
            *o = fc;
        }
        out
    }

    /// `ricochet_throw(rate_hz, n_notes, m, k, f0)`'s peak: the throw whose free bounces come at
    /// `rate_hz` over `n_notes`.
    pub fn ricochet_throw(&self, rate_hz: f64, n_notes: usize, m: f64, k: f64, f0: f64) -> f64 {
        let c = &self.constants;
        let seconds = (n_notes + 1) as f64 / rate_hz;
        let interval = |peak: f64| {
            let tr = self.ricochet_train(m, k, f0, Self::landing_speed(m, k, f0, peak), seconds);
            let ls = landings(&tr);
            let ls = &ls[..ls.len().min(n_notes)];
            if ls.len() > 1 {
                let d: Vec<f64> = ls.windows(2).map(|w| (w[1] - w[0]) as f64).collect();
                mean(&d) / self.fs
            } else {
                f64::INFINITY
            }
        };
        let target = 1.0 / rate_hz;
        let grid = geomspace(c.ricochet_peak_range_n.0, c.ricochet_peak_range_n.1, 14);
        let gaps: Vec<f64> = grid.iter().map(|&pk| interval(pk)).collect();
        let mut j = 0;
        let mut best = f64::INFINITY;
        for (i, &g) in gaps.iter().enumerate() {
            let d = if g.is_finite() {
                (g - target).abs()
            } else {
                f64::INFINITY
            };
            if d < best {
                best = d;
                j = i;
            }
        }
        if !gaps[j].is_finite() {
            return grid[grid.len() - 1];
        }
        let mut lo = grid[j.saturating_sub(1)];
        let mut hi = grid[(j + 1).min(grid.len() - 1)];
        for _ in 0..8 {
            let mid = 0.5 * (lo + hi);
            let g = interval(mid);
            if g.is_finite() && g < target {
                lo = mid;
            } else {
                hi = mid;
            }
        }
        0.5 * (lo + hi)
    }

    /// `ricochet_bow(speed, force, groups, x_bow, tensions, lengths)`, in place; each group's
    /// figures.
    pub fn ricochet_bow(
        &self,
        speed: &mut [f64],
        force: &mut [f64],
        groups: &[Vec<StrokeNote>],
        x_bow: &[f64],
        tensions_n: [f64; 4],
        lengths: &[f64],
    ) -> Vec<Bounce> {
        let c = &self.constants;
        let fs = self.fs;
        let n = speed.len();
        let mut info = Vec::new();
        let mut sign = 1.0;
        for grp in groups {
            let (t0, t_end) = (grp[0].0, grp[grp.len() - 1].1);
            let (vel, s) = (grp[0].2, grp[0].3);
            let i0 = round_int(t0 * fs);
            if i0 >= n as i64 {
                break;
            }
            let i0u = i0.max(0) as usize;
            let ten = tensions_n[s as usize];
            let rate = grp.len() as f64 / py_max(t_end - t0, 1e-3);
            let r_h = c.ricochet_hair_m;
            let (m, k, w) = self.bounce_contact(r_h, x_bow[i0u], ten, lengths[i0u]);
            let f0 = c.ricochet_press * w;
            let peak = self.ricochet_throw(rate, grp.len(), m, k, f0);
            let e = round_int(t_end * fs).min(n as i64);
            let tr = self.ricochet_train(
                m,
                k,
                f0,
                Self::landing_speed(m, k, f0, peak),
                (e - i0) as f64 / fs,
            );
            let ls = landings(&tr);
            let mut cut = tr.len();
            if let Some(&last) = ls.last()
                && last > 0
            {
                let off = tr[last..].iter().position(|&f| f <= 0.0);
                cut = last + off.unwrap_or(tr.len() - last);
            }
            let (fa, fb) = span(i0, e, n);
            for f in force[fa..fb].iter_mut() {
                *f = 0.0;
            }
            force[i0u..i0u + cut].copy_from_slice(&tr[..cut]);
            let (a, b) = span((i0 - (0.02 * fs) as i64).max(0), e, n);
            let v = sign * c.ricochet_speed * self.spiccato_speed(vel);
            for x in speed[a..b].iter_mut() {
                *x = v;
            }
            sign = -sign;
            let peaks_n = ls
                .iter()
                .enumerate()
                .map(|(j, &x)| {
                    let end = if j + 1 < ls.len() { ls[j + 1] } else { cut };
                    let pk = tr[x..end].iter().copied().fold(f64::NEG_INFINITY, f64::max);
                    py_round(pk, 3)
                })
                .collect();
            info.push(Bounce {
                t: t0,
                hair_m: r_h,
                bounce_hz: (k / m).sqrt() / (2.0 * PI),
                throw_peak_n: py_round(peak, 3),
                landings_s: ls.iter().map(|&x| py_round(x as f64 / fs, 4)).collect(),
                peaks_n,
            });
        }
        info
    }
}
