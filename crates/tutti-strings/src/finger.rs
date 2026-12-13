//! The stopping fingers (`engine.Finger`): a spring and a damper from the string to the
//! fingerboard, both growing as the finger presses (a light touch damps, a pressed finger clamps),
//! solved implicitly inside the step (the spring averaged over it: energy-conserving); the pulp's
//! damper beside the stop; the same grip on the string's surface (torsion). A stop holds both
//! polarizations.

use serde::{Deserialize, Serialize};

use crate::grid::{Contact, Field};
use crate::num::smooth;

/// A string's stop when fully pressed, and how pressing reaches it.
#[derive(Deserialize, Serialize, Clone, Debug)]
pub struct FingerSpec {
    pub k: f64,
    pub r: f64,
    pub width: f64,
    /// the press from which the spring grows (the string pushed onto the board)
    pub clamp_from: f64,
    /// the pulp's damper (0: none), its offset toward the bridge and its width
    pub pulp_r: f64,
    pub pulp_offset: f64,
    pub pulp_width: f64,
}

/// A sample's stopping fingers (string, distance from the bridge, press), each a row.
pub struct FingerRow<'c> {
    pub string: &'c [i64],
    pub x: &'c [f64],
    pub press: &'c [f64],
    /// the pads' forces (empty: no pads, every finger a clamp); NaN: a clamp beside the pads
    pub force: &'c [f64],
}

impl FingerRow<'_> {
    /// String `s`'s stop: the finger on it pressed past half nearest the bridge (`length`, the
    /// open string's, if none).
    pub fn stop(&self, s: usize, length: f64) -> f64 {
        let mut xf = length;
        for ((&fs, &fp), &fx) in self.string.iter().zip(self.press).zip(self.x) {
            if fs == s as i64 && fp > 0.5 && fx < xf {
                xf = fx;
            }
        }
        xf
    }

    /// String `s`'s stop for the fingerboard: `stop`'s, the clamps only (a pad pushes the string
    /// down itself: under the pads the board's line is the open string's).
    pub fn clamp_stop(&self, s: usize, length: f64) -> f64 {
        let mut xf = length;
        for (m, ((&fs, &fp), &fx)) in self.string.iter().zip(self.press).zip(self.x).enumerate() {
            let clamp = self.force.is_empty() || self.force[m].is_nan();
            if clamp && fs == s as i64 && fp > 0.5 && fx < xf {
                xf = fx;
            }
        }
        xf
    }
}

/// One finger's contacts: the stop, the pulp beside it, the stop's grip on the torsion.
#[derive(Clone, Default)]
struct Finger {
    string: Option<usize>,
    stop: Contact,
    pulp: Contact,
    twist: Contact,
}

/// The stopping fingers as they run.
pub struct Stops<'a> {
    k: f64,
    /// one spec per string
    specs: &'a [FingerSpec],
    /// the strings' count (the vertical twins follow them)
    nh: usize,
    vertical: bool,
    fingers: Vec<Finger>,
}

impl<'a> Stops<'a> {
    pub fn new(k: f64, specs: &'a [FingerSpec], nh: usize, vertical: bool, nf: usize) -> Self {
        Stops {
            k,
            specs,
            nh,
            vertical,
            fingers: vec![Finger::default(); nf],
        }
    }

    /// Finger `mf` on `string` (< 0 off) at `x` with `press`: its pushes onto the next step.
    pub fn press(
        &mut self,
        mf: usize,
        string: i64,
        x: f64,
        press: f64,
        strings: &mut Field,
        torsion: Option<&mut Field>,
    ) {
        let k2 = 2.0 * self.k;
        let fi = &mut self.fingers[mf];
        if string < 0 || press <= 0.0 {
            fi.string = None;
            return;
        }
        let su = string as usize;
        let (g, hs, bs) = (strings.geo(su), strings.geo(su).h, strings.gain(su));
        let fg = &self.specs[su];
        if fi.string != Some(su) {
            *fi = Finger {
                string: Some(su),
                ..Finger::default()
            };
        }
        fi.stop.place(g, x, fg.width, 0.002 * hs);
        let c_ = &fi.stop;
        let r = fg.r * smooth(press / fg.clamp_from);
        let kk = fg.k * smooth((press - fg.clamp_from) / (1.0 - fg.clamp_from));
        let gg = bs * c_.jj;
        let twins: &[usize] = if self.vertical {
            &[su, su + self.nh]
        } else {
            &[su]
        };
        for &sp in twins {
            let base = strings.base(sp);
            let phi_free = c_.read(hs, &strings.zn, base);
            let phi_m = c_.read(hs, &strings.zp, base);
            let num = phi_free - gg * kk * phi_m / 2.0 + gg * r * phi_m / k2;
            let phi_n = num / (1.0 + gg * kk / 2.0 + gg * r / k2);
            c_.add(&mut strings.zn, base, (phi_n - phi_free) / c_.jj);
        }
        if fg.pulp_r > 0.0 {
            fi.pulp
                .place(g, x - fg.pulp_offset, fg.pulp_width, 0.002 * hs);
            let cp_ = &fi.pulp;
            let rp = fg.pulp_r * smooth(press / fg.clamp_from);
            let ggp = bs * cp_.jj;
            for &sp in twins {
                let base = strings.base(sp);
                let phi_free = cp_.read(hs, &strings.zn, base);
                let phi_m = cp_.read(hs, &strings.zp, base);
                let phi_n = (phi_free + ggp * rp * phi_m / k2) / (1.0 + ggp * rp / k2);
                cp_.add(&mut strings.zn, base, (phi_n - phi_free) / cp_.jj);
            }
        }
        if let Some(t) = torsion {
            let gt = t.geo(su);
            fi.twist.place(gt, x, fg.width, 0.002 * gt.h);
            let ct = &fi.twist;
            let base = t.base(su);
            let gg = t.gain(su) * ct.jj;
            let phi_free = ct.read(gt.h, &t.zn, base);
            let phi_m = ct.read(gt.h, &t.zp, base);
            let num = phi_free - gg * kk * phi_m / 2.0 + gg * r * phi_m / k2;
            let phi_n = num / (1.0 + gg * kk / 2.0 + gg * r / k2);
            ct.add(&mut t.zn, base, (phi_n - phi_free) / ct.jj);
        }
    }
}
