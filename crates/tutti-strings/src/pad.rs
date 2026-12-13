//! The stopping finger as a body (`engine.Pad`, docs/strings/FINGER_PLAN.md) and the strings'
//! stretch (`engine.simulate(stretch=)`): the ports of the reference's pad branch and its
//! Kirchhoff-Carrier step.
//!
//! The fingertip is a mass under the player's force, its pulp pushing the string's vertical
//! polarization down toward the board under it (both push only, solved together inside the
//! step), then the grip on the bowed polarization: the pulp in shear and, as the board takes the
//! finger's force, the clamp (the string's `FingerSpec`), the whole held by the skin's friction.

use serde::{Deserialize, Serialize};

use crate::finger::FingerSpec;
use crate::grid::{Contact, Field};
use crate::num::smooth;

/// `engine.Pad` (its docstring has each part), with the board's heights it reads.
#[derive(Deserialize, Serialize, Clone, Debug)]
pub struct Pad {
    pub mass: f64,
    pub hand_r: f64,
    /// the pulp's law N = (b / m)(exp(m c) - 1)
    pub pulp_b: f64,
    pub pulp_m: f64,
    pub pulp_tau: f64,
    pub shear_ratio: f64,
    pub mu: f64,
    pub seat: f64,
    /// the board: its end from the bridge, each string's height over it at its end and at the
    /// nut (the open string's line), each string's length
    pub end: f64,
    pub end_height: Vec<f64>,
    pub nut_height: Vec<f64>,
    pub length: Vec<f64>,
    /// the board's contact under the finger
    pub board_k: f64,
    pub board_r: f64,
    /// the time in which a string held aside returns to its line under the finger (0: it stays)
    #[serde(default)]
    pub return_s: f64,
}

impl Pad {
    pub fn check(&self, nh: usize) -> Result<(), String> {
        if self.end_height.len() != nh || self.nut_height.len() != nh || self.length.len() != nh {
            return Err("bowed: the pad's strings don't match nh".into());
        }
        Ok(())
    }

    /// `engine.open_height`: the open string's height over the board's plane at `x`.
    pub fn height(&self, s: usize, x: f64) -> f64 {
        let (he, hn, len) = (self.end_height[s], self.nut_height[s], self.length[s]);
        let hb = (he - hn * self.end / len) / (1.0 - self.end / len);
        hb + (hn - hb) * x / len
    }
}

/// How the player's press tracks (0..1, `player.perform`'s) are read as the fingers' forces
/// (`tutti/strings/violin/pad.py`'s `forces`, whose comments carry each value's source).
#[derive(Deserialize, Serialize, Clone, Debug)]
pub struct Touch {
    /// the force on the board at a full press (N)
    pub hold: f64,
    /// the press from which the string is held on the board, and a lighter touch's exponent
    pub press_seat: f64,
    pub touch_exp: f64,
    /// a landing: the finger's last travel (m) over the press's rise, at least `tap_min_s`
    pub tap: f64,
    pub tap_min_s: f64,
    /// a pressed finger moved farther along the string in one sample has lifted and landed
    /// again (m: the fingertip's own width; a smaller step is the finger re-placed, still down)
    pub jump: f64,
    /// each string's tension (N)
    pub tension: Vec<f64>,
    /// each string's E A where a stop is placed by its own sharpening (the strings stretch)
    pub ea: Option<Vec<f64>>,
    /// (string, x): the fingers on it farther from the bridge are clamps, not fingertips (the
    /// bass's C extension: its gate and keys); their force is NaN
    pub clamps: Option<(usize, f64)>,
}

impl Touch {
    pub fn check(&self, nh: usize) -> Result<(), String> {
        if self.tension.len() != nh || self.ea.as_ref().is_some_and(|e| e.len() != nh) {
            return Err("bowed: the touch's strings don't match nh".into());
        }
        if !(self.press_seat > 0.0 && self.press_seat < 1.0) {
            return Err("bowed: the touch's seat press isn't inside 0..1".into());
        }
        Ok(())
    }
}

/// `pad.forces`: the fingers' places, forces and landing speeds (each n x `nf`, row-major) read
/// from their strings, places and press tracks at the rate `fs`. A press of 1 is the full stop's
/// force (what holds the string on the board there plus `hold`), a touch its share of the seat
/// force; a finger that reaches the board is placed farther from the bridge by its stop's own
/// sharpening (where the strings stretch); a landing's speed is `tap` x the press it rises to
/// over the rise's time; a pressed finger that jumps along the string lifts and lands anew.
pub fn forces(
    pad: &Pad,
    t: &Touch,
    fs: f64,
    nf: usize,
    string: &[i64],
    x: &[f64],
    press: &[f64],
) -> (Vec<f64>, Vec<f64>, Vec<f64>) {
    let n = if nf == 0 { 0 } else { string.len() / nf };
    let mut xo = x.to_vec();
    let mut f = vec![0.0; n * nf];
    let mut v = vec![0.0; n * nf];
    let second = fs as usize;
    for m in 0..nf {
        let at = |i: usize| i * nf + m;
        let clamp = |i: usize| {
            t.clamps
                .is_some_and(|(s, cx)| string[at(i)] == s as i64 && x[at(i)] > cx)
        };
        let live = |i: usize| string[at(i)] >= 0 && press[at(i)] > 0.0 && !clamp(i);
        let jump = |i: usize| i > 0 && (x[at(i)] - x[at(i - 1)]).abs() > t.jump;
        let change = |i: usize| i == 0 || string[at(i)] != string[at(i - 1)] || jump(i);
        let mut i0 = 0;
        while i0 < n {
            if !live(i0) {
                if clamp(i0) {
                    f[at(i0)] = f64::NAN;
                }
                i0 += 1;
                continue;
            }
            // a run: the finger down on one string, sliding at most
            let mut i1 = i0 + 1;
            while i1 < n && live(i1) && !change(i1) {
                i1 += 1;
            }
            let s = string[at(i0)] as usize;
            let len = pad.length[s];
            let lim = len - 1e-3;
            let seated = (i0..i1).any(|i| press[at(i)] >= t.press_seat);
            for i in i0..i1 {
                let p = press[at(i)];
                let mut xs = x[at(i)].min(lim);
                if seated && let Some(ea) = &t.ea {
                    let h = pad.height(s, xs);
                    let dl = 0.5 * h * h * (1.0 / xs + 1.0 / (len - xs));
                    xs = (xs * (1.0 + ea[s] * dl / len / t.tension[s]).sqrt()).min(lim);
                }
                let h = pad.height(s, xs);
                let seat = t.tension[s] * h * (1.0 / xs + 1.0 / (len - xs));
                xo[at(i)] = xs;
                f[at(i)] = seat * (p / t.press_seat).min(1.0).powf(t.touch_exp)
                    + t.hold * (p - t.press_seat).max(0.0) / (1.0 - t.press_seat);
            }
            // the landing: from the press leaving 0 (or the finger changing string) to where
            // its rise ends
            let span = (i1 - i0).min(second);
            let mut kk = 0;
            for j in 0..span.saturating_sub(1) {
                if press[at(i0 + j + 1)] - press[at(i0 + j)] <= 0.0 {
                    kk = j;
                    break;
                }
            }
            let dur = ((kk + 1) as f64 / fs).max(t.tap_min_s);
            let mut land = i0;
            if jump(i0) && live(i0 - 1) && i1 - i0 > 1 {
                f[at(i0)] = 0.0; // off the string for a sample: the engine lands it anew
                land = i0 + 1;
            }
            v[at(land)] = t.tap * press[at(i0 + kk)].min(1.0) / dur;
            i0 = i1;
        }
    }
    (xo, f, v)
}

/// The strings' stretch: per string E A (N), the largest rise its grid holds (N), its length (m).
#[derive(Deserialize, Serialize, Clone, Debug)]
pub struct Stretch {
    pub ea: Vec<f64>,
    pub cap: Vec<f64>,
    pub length: Vec<f64>,
}

impl Stretch {
    pub fn check(&self, nh: usize) -> Result<(), String> {
        if self.ea.len() != nh || self.cap.len() != nh || self.length.len() != nh {
            return Err("bowed: the stretch's strings don't match nh".into());
        }
        Ok(())
    }

    /// The tension's rise on each string from the strings as they lie, its part of the step
    /// (b dT Dxx u on both polarizations) added, and each grid's end spring `t_h` set from
    /// `t_h0`; `rise` gets the rises.
    pub fn step(
        &self,
        strings: &mut Field,
        nh: usize,
        vert: bool,
        t_h0: &[f64],
        t_h: &mut [f64],
        rise: &mut [f64],
    ) {
        for s in 0..nh {
            let hs = strings.geo(s).h;
            let mut e = 0.0;
            e += strings.span(s);
            if vert {
                e += strings.span(s + nh);
            }
            let dt = (self.ea[s] / (2.0 * self.length[s] * hs) * e).min(self.cap[s]);
            rise[s] = dt;
            let cf = strings.gain(s) * dt / (hs * hs);
            strings.curve(s, cf);
            t_h[s] = t_h0[s] + dt / hs;
            if vert {
                strings.curve(s + nh, cf);
                t_h[s + nh] = t_h0[s + nh] + dt / strings.geo(s + nh).h;
            }
        }
    }
}

#[derive(Clone, Default)]
struct Tip {
    string: Option<usize>,
    stop: Contact,
    /// the pulp's free surface, its depth under the string's rest line, and its speed toward the
    /// board (half a step behind)
    q: f64,
    v: f64,
    /// where the skin, and the clamp, hold the string across the board
    a_s: f64,
    a_c: f64,
}

/// The pads as they run.
pub struct Pads<'a> {
    k: f64,
    /// a step's share left of the holds' offsets (`Pad::return_s`)
    ret: f64,
    pad: &'a Pad,
    specs: &'a [FingerSpec],
    nh: usize,
    tips: Vec<Tip>,
    /// this sample's footprints per string (interior node ranges), for the board's barrier
    pub footprints: Vec<Vec<(usize, usize)>>,
}

impl<'a> Pads<'a> {
    pub fn new(k: f64, pad: &'a Pad, specs: &'a [FingerSpec], nh: usize, nf: usize) -> Self {
        Pads {
            k,
            ret: if pad.return_s > 0.0 {
                1.0 / (1.0 + k / pad.return_s)
            } else {
                1.0
            },
            pad,
            specs,
            nh,
            tips: vec![Tip::default(); nf],
            footprints: vec![Vec::new(); nh],
        }
    }

    /// A new sample: no footprints yet.
    pub fn begin(&mut self) {
        for f in &mut self.footprints {
            f.clear();
        }
    }

    /// Finger `mf` on `string` (< 0 off) at `x` under the player's `force` (not above 0: off),
    /// arriving at `v_land`: its pushes onto the next step. Returns (the pulp's force, the
    /// board's, the grip's).
    pub fn press(
        &mut self,
        mf: usize,
        string: i64,
        x: f64,
        force: f64,
        v_land: f64,
        strings: &mut Field,
    ) -> [f64; 3] {
        let (k, k2, pad, nh, ret) = (self.k, 2.0 * self.k, self.pad, self.nh, self.ret);
        let tip = &mut self.tips[mf];
        if string < 0 || force <= 0.0 {
            tip.string = None;
            return [0.0; 3];
        }
        let su = string as usize;
        let (g, hs, bs) = (strings.geo(su), strings.geo(su).h, strings.gain(su));
        let fg = &self.specs[su];
        let landing = tip.string != Some(su);
        if landing {
            *tip = Tip {
                string: Some(su),
                ..Tip::default()
            };
        }
        tip.stop.place(g, x, fg.width, 0.002 * hs);
        let (bv, bh) = (strings.base(su + nh), strings.base(su));
        self.footprints[su].push((tip.stop.i0, tip.stop.i1));
        if landing {
            // the pulp on the string as it lies, arriving at its speed
            tip.q = -tip.stop.read(hs, &strings.z, bv);
            tip.v = v_land;
            tip.a_s = tip.stop.read(hs, &strings.z, bh);
            tip.a_c = tip.a_s;
        }
        let c_ = &tip.stop;
        let gg = bs * c_.jj;
        let s_free = -c_.read(hs, &strings.zn, bv);
        let s_m = -c_.read(hs, &strings.zp, bv);
        let hgt = pad.height(su, x);
        let (s_n, n_p, n_b) = normal(s_free, s_m, gg, tip.q, tip.v, hgt, pad, k2);
        c_.add(&mut strings.zn, bv, (s_free - s_n) / c_.jj);
        let a = k * pad.hand_r / (2.0 * pad.mass);
        let vq = ((1.0 - a) * tip.v + k * (force - n_p) / pad.mass) / (1.0 + a);
        tip.v = vq;
        tip.q += k * vq;
        let phi_free = c_.read(hs, &strings.zn, bh);
        let phi_m = c_.read(hs, &strings.zp, bh);
        let mut f_h = 0.0;
        if n_p > 0.0 {
            let ks = pad.shear_ratio * (pad.pulp_m * n_p + pad.pulp_b);
            let rs = pad.pulp_tau * ks;
            let gs = smooth(n_b / pad.seat);
            let kc = (fg.k - ks).max(0.0) * gs;
            let rc = (fg.r - rs).max(0.0) * gs;
            let (kt, rt) = (ks + kc, rs + rc);
            let (a_s, a_c) = (tip.a_s, tip.a_c);
            // F = -ks (phi - a_s) - kc (phi - a_c) - rt phi', phi+ = phi_free + gg F
            let num = phi_free + gg * (-kt * phi_m / 2.0 + ks * a_s + kc * a_c + rt * phi_m / k2);
            let mut phi_n = num / (1.0 + gg * kt / 2.0 + gg * rt / k2);
            f_h = (phi_n - phi_free) / gg;
            let lim = pad.mu * n_p;
            if f_h.abs() > lim {
                // the string slides under the skin: the holds move with it
                f_h = lim.copysign(f_h);
                phi_n = phi_free + gg * f_h;
                let avg = 0.5 * (phi_n + phi_m);
                let f_lin = -ks * (avg - a_s) - kc * (avg - a_c) - rt * (phi_n - phi_m) / k2;
                let d = (f_h - f_lin) / kt;
                tip.a_s = a_s + d;
                tip.a_c = a_c + d;
            }
            c_.add(&mut strings.zn, bh, (phi_n - phi_free) / c_.jj);
            if gs <= 0.0 {
                // not on the board yet: the clamp will take the string as it lies
                tip.a_c = 0.5 * (phi_n + phi_m);
            }
        } else {
            tip.a_s = 0.5 * (phi_free + phi_m);
            tip.a_c = tip.a_s;
        }
        tip.a_s *= ret;
        tip.a_c *= ret;
        [n_p, n_b, f_h]
    }
}

/// `engine._pad_normal`: the string's depth under the finger after the step, s+ = s_free +
/// gg (N_pulp - N_board), both forces pushing only; one root, Newton's steps kept inside a
/// bracket. Returns (s+, N_pulp, N_board).
#[allow(clippy::too_many_arguments)]
fn normal(
    s_free: f64,
    s_m: f64,
    gg: f64,
    q: f64,
    vq: f64,
    hgt: f64,
    pad: &Pad,
    k2: f64,
) -> (f64, f64, f64) {
    let (b, m, tau, kb, rb) = (
        pad.pulp_b,
        pad.pulp_m,
        pad.pulp_tau,
        pad.board_k,
        pad.board_r,
    );
    let forces = |sp: f64| -> (f64, f64, f64, f64) {
        let mid = 0.5 * (sp + s_m);
        let rate = (sp - s_m) / k2;
        let (mut n_p, mut dn_p) = (0.0, 0.0);
        let c = q - mid;
        if c > 0.0 {
            let ex = (m * c.min(0.01)).exp();
            let el = b * (ex - 1.0) / m;
            let damp = 1.0 + tau * m * (vq - rate);
            if damp > 0.0 {
                n_p = el * damp;
                dn_p = -0.5 * b * ex * damp - el * tau * m / k2;
            }
        }
        let (mut n_b, mut dn_b) = (0.0, 0.0);
        let e = mid - hgt;
        if e > 0.0 {
            n_b = kb * e + rb * rate;
            if n_b > 0.0 {
                dn_b = 0.5 * kb + rb / k2;
            } else {
                n_b = 0.0;
            }
        }
        (n_p, n_b, dn_p, dn_b)
    };
    let (mut n_p, mut n_b, mut dn_p, mut dn_b) = forces(s_free);
    if n_p == 0.0 && n_b == 0.0 {
        return (s_free, 0.0, 0.0);
    }
    let (mut lo, mut hi) = (s_free - gg * n_b, s_free + gg * n_p);
    let mut sp = s_free;
    for _ in 0..100 {
        let f = sp - s_free - gg * (n_p - n_b);
        if f > 0.0 {
            hi = sp;
        } else if f < 0.0 {
            lo = sp;
        } else {
            break;
        }
        let mut new = sp - f / (1.0 - gg * (dn_p - dn_b));
        if !(lo < new && new < hi) {
            new = 0.5 * (lo + hi);
        }
        let done = (new - sp).abs() < 1e-15;
        sp = new;
        (n_p, n_b, dn_p, dn_b) = forces(sp);
        if done {
            break;
        }
    }
    (sp, n_p, n_b)
}
