//! Struck sticks (col legno battuto, `Controls.strikes`), each strike an event (sample, string,
//! distance from the bridge, speed toward the string), on a contact that only pushes, solved
//! implicitly after the fingers:
//!
//! - [`Strike`]: a lumped stick (`engine.Strike`), its mass arriving at its speed along the bowing
//!   direction on the wood's linearized contact (spring and damper); it leaves when it has turned
//!   away and the contact has opened;
//! - [`StruckBow`]: the bow striking with its stick (`engine.StruckBow`, `struck_bow.py`): the
//!   bow's modes stepped exactly over a sample with the contact's force held (x+ = phi x + gam f),
//!   a swing about the hand at the strike's speed, a Hertz contact on each string with Hunt and
//!   Crossley's damping (the overlap bisected), along `angle` from the bowing plane (pi / 2 normal
//!   to the top: the vertical polarization); optionally the hand holding it down for `hold_s`, the
//!   stick sliding across the string with the wood's friction, and its skew riding the winding's
//!   turns.

use serde::{Deserialize, Serialize};

use crate::friction::{Friction, friction_force};
use crate::grid::{Contact, Field};
use crate::num::dot;

/// A lumped stick: the mass taking part at the contact, the contact's stiffness and damping, its
/// width along the string.
#[derive(Deserialize, Serialize, Clone, Debug)]
pub struct Strike {
    pub mass: f64,
    pub k: f64,
    pub r: f64,
    pub width: f64,
}

/// The struck bow (`engine.StruckBow`'s fields, `phi` row-major).
#[derive(Deserialize, Serialize, Clone, Debug)]
pub struct StruckBow {
    /// the beam's step over a sample (m x m), the held force's, the contact point's travel along
    /// the strike, the swing at unit speed at the contact
    pub phi: Vec<f64>,
    pub gam: Vec<f64>,
    pub c: Vec<f64>,
    pub x_unit: Vec<f64>,
    /// the wood's Hertz constant on each string (N / m^1.5)
    pub hertz_k: Vec<f64>,
    pub restitution: f64,
    /// the strike's direction from the bowing plane (rad)
    pub angle: f64,
    /// the bow starts this many seconds of its speed short of the string
    pub gap_s: f64,
    pub width: f64,
    /// the wood's friction across the string while it is down (None: no slide)
    pub friction: Option<Friction>,
    pub lateral_ratio: f64,
    pub skew: f64,
    /// per string: the winding's pitch and wire radius; the stick's radius; the ridges' depth
    pub ridge_pitch: Vec<f64>,
    pub ridge_wire_r: Vec<f64>,
    pub stick_r: f64,
    pub ridge_depth: f64,
    /// the hand pressing the stick on the string (N) for `hold_s` after the strike (0: off)
    pub hold_n: f64,
    pub hold_s: f64,
}

#[derive(Deserialize, Serialize, Clone, Debug)]
#[serde(tag = "kind", rename_all = "snake_case")]
pub enum Striker {
    Stick(Strike),
    Bow(Box<StruckBow>),
}

/// The strikes of a run.
#[derive(Deserialize, Serialize, Clone, Debug)]
pub struct StrikeModel {
    /// the sample rate (a strike lasts at most a second; the Hertz damping's rate)
    pub fs: f64,
    pub striker: Striker,
    /// (sample, string, distance from the bridge m, the stick's speed m/s at the string)
    pub events: Vec<(usize, usize, f64, f64)>,
}

impl StrikeModel {
    pub fn check(&self, nh: usize, vertical: bool) -> Result<(), String> {
        if self.events.iter().any(|e| e.1 >= nh) {
            return Err("bowed: a strike on no such string".into());
        }
        if let Striker::Bow(b) = &self.striker {
            let m = b.gam.len();
            if b.phi.len() != m * m || b.c.len() != m || b.x_unit.len() != m {
                return Err("bowed: the struck bow's parts differ in size".into());
            }
            if b.hertz_k.len() != nh {
                return Err("bowed: the struck bow's contacts don't match nh".into());
            }
            if b.ridge_depth > 0.0
                && b.skew.abs() > 0.0
                && (b.ridge_pitch.len() != nh || b.ridge_wire_r.len() != nh)
            {
                return Err("bowed: the struck bow's ridges don't match nh".into());
            }
            if b.angle.sin().abs() > 1e-12 && !vertical {
                return Err(
                    "a struck bow off the bowing plane needs the vertical polarization".into(),
                );
            }
        }
        Ok(())
    }
}

/// A lumped stick on the string: its place and speed (its own leapfrog: y at this step, v half a
/// step behind).
struct StickHit {
    s: usize,
    c: Contact,
    y: f64,
    v: f64,
    touched: bool,
    i_on: usize,
    side: f64,
}

/// A struck bow on the string.
struct BowHit {
    s: usize,
    c: Contact,
    side: f64,
    /// the beam's state
    xb: Vec<f64>,
    /// the travel's origin, the strike's speed
    y0: f64,
    va: f64,
    /// the overlap a step and two steps back
    d_prev: f64,
    d_pp: f64,
    touched: bool,
    i_on: usize,
    /// the slide: the place along the string, stuck, the last slip
    u_ax: f64,
    s_stuck: bool,
    s_dv: f64,
}

/// The strikes as they run.
pub struct Strikes<'a> {
    m: &'a StrikeModel,
    k: f64,
    /// the events in time order (a stable sort: the reference's order within a sample)
    events: Vec<(usize, usize, f64, f64)>,
    next: usize,
    sticks: Vec<StickHit>,
    bows: Vec<BowHit>,
    /// the struck bow's polarizations (block offset, share), its travel per newton over a step
    pols: Vec<(usize, f64)>,
    cg: f64,
    slide: bool,
    ridges: bool,
    xf: Vec<f64>,
}

/// A sample's strikes: their force on the strings, and the struck bow's travel (the last active
/// one's, None if none).
pub struct Struck {
    pub force: f64,
    pub travel: Option<f64>,
}

impl<'a> Strikes<'a> {
    pub fn new(m: &'a StrikeModel, k: f64, nh: usize, vertical: bool) -> Self {
        let mut events = m.events.clone();
        events.sort_by_key(|e| e.0);
        let (pols, cg, slide, ridges, dim) = match &m.striker {
            Striker::Bow(b) => {
                let (ca, sa) = (b.angle.cos(), b.angle.sin());
                let pols = if vertical {
                    vec![(0, ca), (nh, sa)]
                } else {
                    vec![(0, 1.0)]
                };
                (
                    pols,
                    dot(&b.c, &b.gam),
                    b.friction.is_some() && sa.abs() > 0.999,
                    b.ridge_depth > 0.0 && b.skew.abs() > 0.0,
                    b.gam.len(),
                )
            }
            Striker::Stick(_) => (Vec::new(), 0.0, false, false, 0),
        };
        Strikes {
            m,
            k,
            events,
            next: 0,
            sticks: Vec::new(),
            bows: Vec::new(),
            pols,
            cg,
            slide,
            ridges,
            xf: vec![0.0; dim],
        }
    }

    /// Sample `i`'s strikes: the new ones start, every active one pushes onto the next step.
    pub fn step(&mut self, i: usize, strings: &mut Field) -> Struck {
        while self.next < self.events.len() && self.events[self.next].0 < i {
            self.next += 1;
        }
        let start = self.next;
        while self.next < self.events.len() && self.events[self.next].0 == i {
            self.next += 1;
        }
        let (lo, hi) = (start, self.next);
        let m = self.m;
        match &m.striker {
            Striker::Stick(st) => Struck {
                force: self.sticks(st, i, lo, hi, strings),
                travel: None,
            },
            Striker::Bow(b) => self.bows(b, i, lo, hi, strings),
        }
    }

    fn sticks(&mut self, st: &Strike, i: usize, lo: usize, hi: usize, strings: &mut Field) -> f64 {
        let (k, fs) = (self.k, self.m.fs);
        let k2 = 2.0 * k;
        for &(_, s, x, v) in &self.events[lo..hi] {
            let g = strings.geo(s);
            let c = Contact::at(g, x, st.width);
            let y = c.read(g.h, &strings.z, strings.base(s));
            let side = if v >= 0.0 { 1.0 } else { -1.0 };
            self.sticks.push(StickHit {
                s,
                c,
                y,
                v,
                touched: false,
                i_on: i,
                side,
            });
        }
        let mut total = 0.0;
        self.sticks.retain_mut(|h| {
            let (hs, base) = (strings.geo(h.s).h, strings.base(h.s));
            let c = &h.c;
            let gg = strings.gain(h.s) * c.jj;
            let phi_free = c.read(hs, &strings.zn, base);
            let phi_m = c.read(hs, &strings.zp, base);
            let (kk, r) = (st.k, st.r);
            let num = phi_free + gg * kk * (h.y - phi_m / 2.0) + gg * r * (h.v + phi_m / k2);
            let phi_n = num / (1.0 + gg * kk / 2.0 + gg * r / k2);
            let mut f = if gg > 0.0 {
                (phi_n - phi_free) / gg
            } else {
                0.0
            };
            if f * h.side > 0.0 {
                c.add(&mut strings.zn, base, (phi_n - phi_free) / c.jj);
                h.touched = true;
            } else {
                f = 0.0;
            }
            total += f;
            h.v -= f / st.mass * k;
            h.y += h.v * k;
            let gone = h.touched && f == 0.0 && h.v * h.side < 0.0;
            !gone && ((i - h.i_on) as f64) < fs
        });
        total
    }

    fn bows(
        &mut self,
        b: &StruckBow,
        i: usize,
        lo: usize,
        hi: usize,
        strings: &mut Field,
    ) -> Struck {
        let (k, fs) = (self.k, self.m.fs);
        let k2 = 2.0 * k;
        let m = b.gam.len();
        for &(_, s, x, v) in &self.events[lo..hi] {
            let g = strings.geo(s);
            let c = Contact::at(g, x, b.width);
            let side = if v >= 0.0 { 1.0 } else { -1.0 };
            let mut u0 = 0.0;
            for &(off, sh) in &self.pols {
                u0 += sh * g.h * c.dot(&strings.z, strings.base(s + off));
            }
            let u0 = side * u0;
            let va = v.abs();
            self.bows.push(BowHit {
                s,
                c,
                side,
                xb: b.x_unit.iter().map(|x| va * x).collect(),
                y0: u0 - va * b.gap_s,
                va,
                d_prev: -1.0,
                d_pp: -1.0,
                touched: false,
                i_on: i,
                u_ax: 0.0,
                s_stuck: false,
                s_dv: 0.0,
            });
        }
        let mut total = 0.0;
        let mut travel = None;
        let (pols, cg, slide, ridges) = (&self.pols, self.cg, self.slide, self.ridges);
        let xf = &mut self.xf;
        self.bows.retain_mut(|h| {
            let s = h.s;
            let (hs, bs) = (strings.geo(s).h, strings.gain(s));
            let c = &h.c;
            let gg = bs * c.jj;
            let mut u_free = 0.0;
            for &(off, sh) in pols {
                u_free += sh * c.read(hs, &strings.zn, strings.base(s + off));
            }
            let u_free = h.side * u_free;
            let held = b.hold_n > 0.0 && ((i - h.i_on) as f64) < b.hold_s * fs;
            for (r, x) in xf.iter_mut().enumerate() {
                *x = dot(&b.phi[r * m..(r + 1) * m], &h.xb);
            }
            if held {
                // the hand's push toward the string over the step
                for (x, g) in xf.iter_mut().zip(&b.gam) {
                    *x += g * b.hold_n;
                }
            }
            let y_free = h.y0 + dot(&b.c, xf);
            let mut d_free = y_free - u_free; // the overlap with no force
            if ridges {
                // the stick over the winding's turns, sliding along the string
                h.u_ax += b.lateral_ratio * h.va * b.skew.sin() * k;
                d_free += b.ridge_depth
                    * ridge_height(h.u_ax, b.ridge_pitch[s], b.ridge_wire_r[s], b.stick_r);
            }
            let mut pf = 0.0;
            let mut d_new = d_free;
            if d_free > 0.0 {
                let kh = b.hertz_k[s];
                let hc = 1.5 * (1.0 - b.restitution) / py_max(h.va, 1e-3);
                let cc = gg + cg;
                let d0 = py_max(h.d_pp, 0.0);
                // Hunt and Crossley's damping on the overlap's rate, centred (d+ - d-) / 2k
                let hertz =
                    |d: f64| py_max(kh * d.powf(1.5) * (1.0 + hc * (d - d0) * fs / 2.0), 0.0);
                let (mut lo, mut hi) = (0.0, d_free); // (d_free - d) / cc = hertz(d): one root
                for _ in 0..60 {
                    let mid = 0.5 * (lo + hi);
                    if (d_free - mid) / cc > hertz(mid) {
                        lo = mid;
                    } else {
                        hi = mid;
                    }
                }
                d_new = 0.5 * (lo + hi);
                pf = (d_free - d_new) / cc;
            }
            if pf > 0.0 {
                h.touched = true;
                for &(off, sh) in pols {
                    let base = strings.base(s + off);
                    c.add(&mut strings.zn, base, (gg * h.side * sh * pf) / c.jj);
                }
                for ((x, f), g) in h.xb.iter_mut().zip(xf.iter()).zip(&b.gam) {
                    *x = f - g * pf;
                }
            } else {
                h.xb.copy_from_slice(xf);
            }
            if slide && pf > 0.0 {
                // the wood's friction across the string
                let base = strings.base(s);
                let v_h = c.read_diff(hs, &strings.zn, &strings.zp, base) / k2;
                let comp_h = bs * c.jj / k2;
                let vb = b.lateral_ratio * h.va;
                let fr = b
                    .friction
                    .as_ref()
                    .expect("a slide has the wood's friction");
                let (f_t, dv, st) = friction_force(v_h - vb, comp_h, pf, fr, h.s_dv, h.s_stuck);
                h.s_dv = dv;
                h.s_stuck = st;
                c.add(&mut strings.zn, base, bs * f_t);
            } else if slide {
                h.s_stuck = false;
                h.s_dv = 0.0;
            }
            total += pf;
            travel = Some(dot(&b.c, &h.xb));
            // the bow gone: having touched, off the string and moving away, or a second
            let away = h.touched && !held && pf == 0.0 && d_new < h.d_prev && d_new < -2e-4;
            h.d_pp = h.d_prev;
            h.d_prev = d_new;
            !away && ((i - h.i_on) as f64) < fs
        });
        Struck {
            force: total,
            travel,
        }
    }
}

/// Python's `max(a, b)`: `a` unless `b` is greater.
#[inline]
fn py_max(a: f64, b: f64) -> f64 {
    if b > a { b } else { a }
}

/// `engine.ridge_height`: the stick's height over a wound string's surface (<= 0, 0 on a crown)
/// at `u` along the string, a cylinder of `stick_r` resting on round wires of `wire_r` every
/// `pitch` (Python's `round`: half to even).
pub fn ridge_height(u: f64, pitch: f64, wire_r: f64, stick_r: f64) -> f64 {
    let d = (u - pitch * (u / pitch).round_ties_even()).abs();
    let rr = stick_r + wire_r;
    (rr * rr - d * d).max(0.0).sqrt() - rr
}
