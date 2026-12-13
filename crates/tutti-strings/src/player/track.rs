//! `player._Track`: a control's value per sample, set and ramped from a time on.

use super::npy::round_int;

/// A ramp's shape (`_Track.ramp`'s `shape`): a raised cosine (the default, also `"release"`),
/// `"press"` (s^2) or `"linear"`.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Shape {
    Cos,
    Press,
    Linear,
}

#[derive(Clone, Debug)]
pub struct Track {
    pub a: Vec<f64>,
    fs: f64,
}

impl Track {
    pub fn new(n: usize, value: f64, fs: f64) -> Self {
        Self {
            a: vec![value; n],
            fs,
        }
    }

    /// The index `int(round(t * FS_SIM))`.
    pub fn at(&self, t_s: f64) -> i64 {
        round_int(t_s * self.fs)
    }

    /// `ramp(t_s, dur_s, target, shape)`: from the value at t to `target` over `dur_s`, held after.
    pub fn ramp(&mut self, t_s: f64, dur_s: f64, target: f64, shape: Shape) {
        let size = self.a.len() as i64;
        let i0 = self.at(t_s).max(0).min(size - 1) as usize;
        let start = self.a[i0];
        let nd = round_int(dur_s * self.fs).max(1) as usize;
        let end = (i0 + nd).min(self.a.len());
        for (k, v) in self.a[i0..end].iter_mut().enumerate() {
            let s = (k + 1) as f64 / nd as f64;
            let w = match shape {
                Shape::Press => s * s,
                Shape::Linear => s,
                Shape::Cos => 0.5 - 0.5 * (std::f64::consts::PI * s).cos(),
            };
            *v = start + (target - start) * w;
        }
        for v in self.a[end..].iter_mut() {
            *v = target;
        }
    }

    /// `set_from(t_s, value)`.
    pub fn set_from(&mut self, t_s: f64, value: f64) {
        let i0 = self.at(t_s).max(0).min(self.a.len() as i64) as usize;
        for v in self.a[i0..].iter_mut() {
            *v = value;
        }
    }

    /// `a[int(round(t * FS_SIM)):] = value` (no clamp below: Python's negative index would count
    /// from the end; the player's times are >= 0).
    pub fn fill_from_index(&mut self, i: i64, value: f64) {
        let i0 = i.clamp(0, self.a.len() as i64) as usize;
        for v in self.a[i0..].iter_mut() {
            *v = value;
        }
    }

    /// The value at `min(int(t * FS_SIM), n - 1)` (Python's `int`, toward zero).
    pub fn at_trunc(&self, t_s: f64) -> f64 {
        let i = ((t_s * self.fs) as i64).min(self.a.len() as i64 - 1);
        self.a[i.max(0) as usize]
    }
}
