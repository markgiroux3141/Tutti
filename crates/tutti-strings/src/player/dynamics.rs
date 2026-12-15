//! The bow's numbers from a velocity, and the bow's place along a stop: `dynamics`,
//! `_dynamic_ratios`, `attack_accel`, `pizz_force`, `sounding_end`, `_bow_length` (the violinist's
//! glide; the cellist's knee), the cellist's `STOP_FORCE`, `stop_m`, `string_stiffness_n_m`.

use super::npy::{clip, cpow, interp, maximum, minimum, py_max, py_min, round_int};
use super::profile::PlayerProfile;

/// `stop_m(length, offset)`: equal temperament on the open length.
pub fn stop_m(length_m: f64, offset: i32) -> f64 {
    length_m * cpow(2.0, -(offset as f64) / 12.0)
}

/// `string_stiffness_n_m(tension, length, x)`.
pub fn string_stiffness_n_m(tension_n: f64, length_m: f64, x_m: f64) -> f64 {
    let x = py_min(py_max(x_m, 1e-3), length_m - 1e-3);
    tension_n * length_m / (x * (length_m - x))
}

/// `math.exp(np.interp(v, xs, np.log(ys)))` over (x, y) pairs.
fn log_interp(v: f64, pts: &[(f64, f64)]) -> f64 {
    let xs: Vec<f64> = pts.iter().map(|p| p.0).collect();
    let ly: Vec<f64> = pts.iter().map(|p| p.1.ln()).collect();
    interp(v, &xs, &ly).exp()
}

/// `_between(v, nodes)`: log-linear between nodes (velocity, speed, force, beta), held beyond
/// the outer ones.
fn between(v: f64, nodes: &[[f64; 4]]) -> (f64, f64, f64) {
    let v = py_min(py_max(v, nodes[0][0]), nodes[nodes.len() - 1][0]);
    let mut k = nodes.len() - 2;
    for i in 0..nodes.len() - 1 {
        if nodes[i][0] <= v && v <= nodes[i + 1][0] {
            k = i;
            break;
        }
    }
    let (a, b) = (nodes[k], nodes[k + 1]);
    let w = (v - a[0]) / (b[0] - a[0]);
    let f = |j: usize| ((1.0 - w) * a[j].ln() + w * b[j].ln()).exp();
    (f(1), f(2), f(3))
}

/// `np.interp(v, xs, ys)` over (x, y) pairs.
pub fn lin_interp(v: f64, pts: &[(f64, f64)]) -> f64 {
    let xs: Vec<f64> = pts.iter().map(|p| p.0).collect();
    let ys: Vec<f64> = pts.iter().map(|p| p.1).collect();
    interp(v, &xs, &ys)
}

impl PlayerProfile {
    /// `past_map(vel)`: the map's nearest end's velocity when `vel` lies on a step past it.
    pub fn past_map(&self, vel: f64) -> Option<f64> {
        let c = &self.constants;
        let v = py_min(py_max(vel, 0.0), 1.0);
        let pts = &c.dynamics_points;
        let (first, last) = (pts[0][0], pts[pts.len() - 1][0]);
        if c.dynamics_soft.is_some() && v < first {
            return Some(first);
        }
        if c.dynamics_loud.is_some() && v > last {
            return Some(last);
        }
        None
    }

    /// `dynamics(vel)`: (speed m/s, force N, beta) on the map, and past its ends on the steps
    /// of `DYNAMICS_SOFT` / `DYNAMICS_LOUD`.
    pub fn dynamics(&self, vel: f64) -> (f64, f64, f64) {
        let c = &self.constants;
        let v = py_min(py_max(vel, 0.0), 1.0);
        let Some(end) = self.past_map(v) else {
            return self.map(v);
        };
        let node = |u: f64, r: (f64, f64, f64)| [u, r.0, r.1, r.2];
        let steps = |steps: &[[f64; 4]], r: (f64, f64, f64)| -> Vec<[f64; 4]> {
            steps
                .iter()
                .map(|s| [s[0], s[1] * r.0, s[2] * r.1, s[3] * r.2])
                .collect()
        };
        if v < end {
            let r = self.map(end);
            let mut nodes = steps(c.dynamics_soft.as_deref().expect("past_map"), r);
            nodes.push(node(end, r));
            return between(v, &nodes);
        }
        let r = self.map(c.dynamics_loud_ref);
        let mut nodes = vec![node(end, self.map(end))];
        nodes.extend(steps(c.dynamics_loud.as_deref().expect("past_map"), r));
        between(v, &nodes)
    }

    /// `_map(v)`: the measured map alone, log-linear between its points and beyond the end ones.
    fn map(&self, v: f64) -> (f64, f64, f64) {
        let c = &self.constants;
        let pts = &c.dynamics_points;
        let mut k = if v <= pts[0][0] { 0 } else { pts.len() - 2 };
        for i in 0..pts.len() - 1 {
            if pts[i][0] <= v && v <= pts[i + 1][0] {
                k = i;
                break;
            }
        }
        let (a, b) = (pts[k], pts[k + 1]);
        let w = (v - a[0]) / (b[0] - a[0]);
        let f = |j: usize| ((1.0 - w) * a[j].ln() + w * b[j].ln()).exp();
        let beta = py_min(py_max(f(3), c.beta_range.0), c.beta_range.1);
        (f(1), f(2), beta)
    }

    /// `attack_accel(vel)`.
    pub fn attack_accel(&self, vel: f64) -> f64 {
        log_interp(vel, &self.constants.attack_accel)
    }

    /// `pizz_force(vel)`.
    pub fn pizz_force(&self, vel: f64) -> f64 {
        log_interp(vel, &self.constants.pizz_force)
    }

    /// `sounding_end(a, b, articulations, strokes)`.
    pub fn sounding_end(
        &self,
        a: f64,
        b: f64,
        articulations: &[(f64, f64, String)],
        strokes: &[(f64, f64)],
    ) -> f64 {
        let c = &self.constants;
        let has = |kind: &str| {
            articulations
                .iter()
                .any(|(a2, _, k)| (a2 - a).abs() < 1e-6 && k == kind)
        };
        if has("martele") {
            return a + c.martele_share * (b - a);
        }
        if has("staccato") {
            if c.portato_min_speed > 0.0
                && strokes
                    .iter()
                    .any(|&(s0, s1)| s0 - 1e-6 <= a && b < s1 - 1e-6)
            {
                return b;
            }
            return a + c.staccato_share * (b - a);
        }
        b
    }

    /// The violinist's `_bow_length`: a new stop's length glides over `BOW_X_GLIDE_S` while the
    /// bow is on the string.
    pub fn glide(&self, speaking: &[f64], force: &[f64]) -> Vec<f64> {
        let c = &self.constants;
        let mut out = speaking.to_vec();
        if c.bow_x_glide_s <= 0.0 {
            return out;
        }
        let m = round_int(c.bow_x_glide_s * self.fs).max(1) as usize;
        for i in 1..speaking.len() {
            if (speaking[i] - speaking[i - 1]).abs() <= 1e-9 {
                continue;
            }
            if force[i - 1] <= 0.0 || force[i] <= 0.0 {
                continue;
            }
            let j = (i + m).min(out.len());
            let (a, b) = (out[i - 1], speaking[i]);
            for (k, v) in out[i..j].iter_mut().enumerate() {
                let w = (k + 1) as f64 / m as f64;
                *v = a + (b - a) * w;
            }
        }
        out
    }

    /// `_bow_length(speaking, force)` as the instrument sets it.
    pub fn bow_length(&self, speaking: &[f64], force: &[f64]) -> Vec<f64> {
        match self.bow_length.knee_m {
            None => self.glide(speaking, force),
            Some(knee) => {
                let share: Vec<f64> = speaking.iter().map(|&s| minimum(s / knee, 1.0)).collect();
                self.glide(&share, force)
            }
        }
    }

    /// `STOP_FORCE(speaking, force)` (the cellist's), or None.
    pub fn stop_force(&self, speaking: &[f64], force: &[f64]) -> Option<Vec<f64>> {
        let sf = self.stop_force.as_ref()?;
        let at_knee: Vec<f64> = speaking.iter().map(|&s| maximum(s, sf.knee_m)).collect();
        let s = self.glide(&at_knee, force);
        let span = sf.lean_to - sf.lean_from;
        Some(
            speaking
                .iter()
                .zip(&s)
                .map(|(&sp, &si)| {
                    let semis = 12.0 * (sf.length_m / maximum(sp, 1e-3)).log2();
                    let on = clip(semis, 0.0, 1.0);
                    let lean = match sf.gain {
                        Some(g) => 1.0 + (g - 1.0) * on,
                        None => {
                            let up = clip((semis - sf.lean_from) / span, 0.0, 1.0);
                            let lean = sf.lean_low + (sf.lean_high - sf.lean_low) * up;
                            1.0 + (lean - 1.0) * on
                        }
                    };
                    (si / sf.length_m).powf(sf.power) * lean
                })
                .collect(),
        )
    }

    /// `_dynamic_ratios(dyn, note_vel)`: per sample (speed, force, beta) at the score's dynamic
    /// over the note's own, on a 1 ms grid (`step` samples).
    pub fn dynamic_ratios(&self, dynamic: &[f64], note_vel: &[f64], step: usize) -> [Vec<f64>; 3] {
        let n = note_vel.len();
        let mut dyn_ = dynamic.to_vec();
        if self.constants.dyn_hold {
            let mut last: i64 = -1;
            for i in 0..dyn_.len() {
                if dynamic[i] > 0.0 {
                    last = i as i64;
                } else if last >= 0 {
                    dyn_[i] = dynamic[last as usize];
                }
            }
        }
        let idx: Vec<usize> = (0..n).step_by(step).collect();
        let idx_f: Vec<f64> = idx.iter().map(|&i| i as f64).collect();
        let at_idx: Vec<(f64, f64, f64)> = idx.iter().map(|&i| self.dynamics(dyn_[i])).collect();
        let mut cache: Vec<(u64, (f64, f64, f64))> = Vec::new();
        let mut own = |v: f64| -> (f64, f64, f64) {
            if let Some((_, d)) = cache.iter().find(|(b, _)| *b == v.to_bits()) {
                return *d;
            }
            let d = if v > 0.0 {
                self.dynamics(v)
            } else {
                (1.0, 1.0, 1.0)
            };
            cache.push((v.to_bits(), d));
            d
        };
        let own_all: Vec<(f64, f64, f64)> = note_vel.iter().map(|&v| own(v)).collect();
        let pick = |d: (f64, f64, f64), j: usize| match j {
            0 => d.0,
            1 => d.1,
            _ => d.2,
        };
        std::array::from_fn(|j| {
            let fp: Vec<f64> = at_idx.iter().map(|&d| pick(d, j)).collect();
            (0..n)
                .map(|i| {
                    if note_vel[i] > 0.0 {
                        interp(i as f64, &idx_f, &fp) / pick(own_all[i], j)
                    } else {
                        1.0
                    }
                })
                .collect()
        })
    }
}
