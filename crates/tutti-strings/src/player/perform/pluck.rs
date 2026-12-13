//! The plucking hands in `perform`: `pluck` (the right hand's finger, the left hand's pull-off, the
//! snap) and `damp` (a touch at the plucking point).

use super::Performer;
use crate::player::dynamics::{lin_interp, stop_m, string_stiffness_n_m};
use crate::player::hand::Place;
use crate::player::npy::{py_max, py_min, round_int};
use crate::player::track::Shape;

impl Performer<'_> {
    /// `pluck(t, p, vel, second)`: a finger plucks `p`'s string so it lets go at t.
    pub(crate) fn pluck(&mut self, t: f64, p: &Place, vel: f64, second: bool) {
        let c = &self.p.constants;
        let fs = self.fs;
        let mut off = p.position + self.p.tetra(c.lh_pizz_finger);
        if p.finger != 0 {
            off = off.max(p.offset + c.lh_pull_min_semitones);
        }
        let pull_off = c.lh_pull_off && 0 < p.finger && p.finger < c.lh_pizz_finger;
        let left = self.within(t, &self.r.lh_pizz) && (p.finger == 0 || pull_off);
        let slot = if left || second { 2 } else { 0 };
        let f_rel = self.p.pizz_force(vel) * if left { c.lh_pizz_force } else { 1.0 };
        let length = self.length_of(p);
        let s = p.string as usize;
        let x = if left {
            stop_m(self.lengths[s], off)
        } else {
            py_min(c.pizz_x_m, 0.6 * length)
        };
        let k_eff =
            1.0 / (1.0 / self.pad_k + 1.0 / string_stiffness_n_m(self.tensions[s], length, x));
        let y_rel = f_rel / k_eff;
        let t0 = py_max(t - c.pizz_stick_s, 0.0);
        self.pk_string[slot].set_from(t0, p.string as f64);
        self.pk_x[slot].set_from(t0, x);
        if self.within(t, &self.r.snap) && !left {
            self.pk_angle[slot].set_from(t0, c.snap_angle_rad);
            self.pk_release[slot].set_from(t0, f64::INFINITY);
            self.pk_press[slot].fill_from_index(round_int(t0 * fs), 0.0);
            self.pk_press[slot].ramp(t0 + 1.0 / fs, c.pizz_touch_s, 1.0, Shape::Cos);
            self.pk_y[slot].set_from(t0, 0.0);
            let y = lin_interp(vel, &c.snap_pull);
            self.pk_y[slot].ramp(
                t0 + c.pizz_touch_s,
                py_max(t - t0 - c.pizz_touch_s, 1e-3),
                y,
                Shape::Linear,
            );
            if c.snap_release_s > 0.0 {
                self.pk_press[slot].ramp(t, c.snap_release_s, 0.0, Shape::Linear);
            } else {
                self.pk_press[slot].set_from(t, 0.0);
            }
            let t_off = t + py_max(c.pizz_lift_s, c.snap_release_s + 1e-3);
            self.pk_string[slot].set_from(t_off, -1.0);
            self.pk_angle[slot].set_from(t_off, 0.0);
            return;
        }
        self.pk_release[slot].set_from(t0, f_rel);
        self.pk_press[slot].fill_from_index(round_int(t0 * fs), 0.0);
        self.pk_press[slot].ramp(t0 + 1.0 / fs, c.pizz_touch_s, 1.0, Shape::Cos);
        self.pk_y[slot].set_from(t0, 0.0);
        let pull = py_max(t - t0 - c.pizz_touch_s, 1e-3);
        // (the pluck's direction, `pk_dir`, is always +1)
        self.pk_y[slot].ramp(
            t0 + c.pizz_touch_s,
            2.0 * pull,
            2.0 * y_rel * 1.0,
            Shape::Linear,
        );
        self.pk_press[slot].ramp(t + c.pizz_lift_s, 0.5 * c.pizz_lift_s, 0.0, Shape::Cos);
        self.pk_string[slot].set_from(t + 1.6 * c.pizz_lift_s, -1.0);
    }

    /// `damp(t, p)`: a touch at the plucking point stops a pizzicato note.
    pub(crate) fn damp(&mut self, t: f64, p: &Place) {
        let c = &self.p.constants;
        let fs = self.fs;
        let length = self.length_of(p);
        self.pk_string[1].set_from(t, p.string as f64);
        self.pk_x[1].set_from(t, py_min(c.pizz_x_m, 0.6 * length));
        self.pk_y[1].set_from(t, 0.0);
        self.pk_release[1].set_from(t, f64::INFINITY);
        self.pk_press[1].fill_from_index(round_int(t * fs), 0.0);
        self.pk_press[1].ramp(t + 1.0 / fs, c.pizz_damp_touch_s, 1.0, Shape::Cos);
        self.pk_press[1].ramp(t + c.pizz_damp_s, 0.01, 0.0, Shape::Cos);
        self.pk_string[1].set_from(t + c.pizz_damp_s + 0.011, -1.0);
    }
}
