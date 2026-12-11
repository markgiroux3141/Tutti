//! The bow (`engine.simulate`'s docstring has the physics): the point bow on the rosin's curve, or
//! the ribbon (`BowModel`: contact points across the hair, the hair's compliance or its waves, the
//! thermal friction, the rosin's fluctuation); and the bow as a body: its bounce on the strings'
//! vertical motion (`Bounce`), its inertia along the stroke (`Hand`), its modes driven by the
//! friction (`Stick`).

use serde::Deserialize;

use crate::friction::{Friction, Thermal, coulomb, friction_force};
use crate::grid::{Contact, Field, Geo};
use crate::num::np_sum;

/// The hair's longitudinal waves: the bundle's wave impedance per point, each half's round trip in
/// samples (frog side, tip side), the loss filter's pole.
#[derive(Deserialize, Clone, Debug)]
pub struct HairWaves {
    pub z: f64,
    pub delays: [usize; 2],
    pub loss_a: f64,
}

/// The ribbon bow (`engine.BowModel`); `hair_k` None for rigid hair; `flight_cool` None for inf.
#[derive(Deserialize, Clone, Debug)]
pub struct BowModel {
    pub width: f64,
    pub max_points: usize,
    pub hair_k: Option<f64>,
    pub thermal: Option<Thermal>,
    pub rosin_slip_v: f64,
    pub rosin_slip_exp: f64,
    pub rosin_slip_cap: f64,
    pub hair_waves: Option<HairWaves>,
    pub flight_cool: Option<f64>,
}

/// The stick's modes: each an `iirpeak` biquad (b, a), and the gain per newton.
#[derive(Deserialize, Clone, Debug)]
pub struct Stick {
    pub b: Vec<[f64; 3]>,
    pub a: Vec<[f64; 3]>,
    pub gain: f64,
}

/// The bow's bounce (`engine.Bounce`): the stick's mass at the contact on the hair's transverse
/// spring `k` and loss `r`, the hand's damper as `a` (half a step's worth, k D / 2 M), the
/// contact's width, and each string's tension and length (its static yield under the bow).
#[derive(Deserialize, Clone, Debug)]
pub struct Bounce {
    pub mass: f64,
    pub k: f64,
    pub r: f64,
    pub a: f64,
    pub width: f64,
    pub tension: Vec<f64>,
    pub length: Vec<f64>,
}

/// The bow's inertia (`engine.Hand`): the mass the friction works against, the hand's
/// stiffness and damping holding it to the planned motion.
#[derive(Deserialize, Clone, Debug)]
pub struct Hand {
    pub mass: f64,
    pub k: f64,
    pub r: f64,
}

/// What the bow did on a string in a sample.
pub struct BowOut {
    /// the relative slip (the ribbon's points' mean)
    pub slip: f64,
    /// the friction force on the string (summed over the points)
    pub force: f64,
    /// the hair's mean speed at the contact (hair waves)
    pub hair: f64,
    /// the points' mean contact temperature (thermal)
    pub temp: f64,
}

/// The point bow on one string: its contact on the string and the torsion, and the friction's
/// branch.
struct Point {
    c: Contact,
    ct: Contact,
}

/// One string's contact points across the ribbon (`engine._Points`).
pub(crate) struct Points {
    x: f64,
    n: usize,
    c: Vec<Contact>,
    ct: Vec<Contact>,
    stuck: Vec<bool>,
    prev_dv: Vec<f64>,
    f_prev: Vec<f64>,
    temp: Vec<Vec<f64>>,
    hbuf: Vec<[Vec<f64>; 2]>,
    hlp: Vec<[f64; 2]>,
    hpos: [usize; 2],
}

impl Points {
    fn new() -> Self {
        Points {
            x: -1.0,
            n: 0,
            c: Vec::new(),
            ct: Vec::new(),
            stuck: Vec::new(),
            prev_dv: Vec::new(),
            f_prev: Vec::new(),
            temp: Vec::new(),
            hbuf: Vec::new(),
            hlp: Vec::new(),
            hpos: [0, 0],
        }
    }

    #[allow(clippy::too_many_arguments)]
    fn place(
        &mut self,
        npt: usize,
        x_m: f64,
        width_m: f64,
        g: Geo,
        gt: Option<Geo>,
        npl: usize,
        delays: Option<[usize; 2]>,
    ) {
        let offsets: Vec<f64> = if npt == 1 {
            vec![0.0]
        } else {
            // np.linspace(-w / 2, w / 2, npt): i step + start, the last the stop exactly
            let (start, stop) = (-width_m / 2.0, width_m / 2.0);
            let step = (stop - start) / (npt - 1) as f64;
            let mut o: Vec<f64> = (0..npt).map(|i| (i as f64) * step + start).collect();
            o[npt - 1] = stop;
            o
        };
        self.c = offsets
            .iter()
            .map(|o| Contact::at(g, x_m + o, 0.0))
            .collect();
        self.ct = match gt {
            Some(gt) => offsets
                .iter()
                .map(|o| Contact::at(gt, x_m + o, 0.0))
                .collect(),
            None => Vec::new(),
        };
        if npt != self.n {
            self.stuck = vec![true; npt];
            self.prev_dv = vec![0.0; npt];
            self.f_prev = vec![0.0; npt];
            self.temp = vec![vec![0.0; npl]; npt];
            if let Some(d) = delays {
                self.hbuf = (0..npt)
                    .map(|_| [vec![0.0; d[0]], vec![0.0; d[1]]])
                    .collect();
                self.hlp = vec![[0.0, 0.0]; npt];
                self.hpos = [0, 0];
            }
        }
        self.n = npt;
        self.x = x_m;
    }

    fn lift(&mut self) {
        self.stuck = vec![false; self.n];
        self.prev_dv = vec![0.0; self.n];
        self.f_prev = vec![0.0; self.n];
    }

    fn hair_reset(&mut self) {
        for [a, b] in &mut self.hbuf {
            a.fill(0.0);
            b.fill(0.0);
        }
        for h in &mut self.hlp {
            *h = [0.0, 0.0];
        }
    }
}

/// The ribbon's heat while the bow is off the string: None keeps it, Some(None) loses it,
/// Some(Some(f)) decays each lag by f.
type Flight = Option<Option<Vec<f64>>>;

/// The bow on every string: the point bow's or the ribbon's contacts and friction state.
pub struct Bow<'a> {
    k: f64,
    friction: &'a Friction,
    /// the point bow's contact width
    point_width: f64,
    model: Option<&'a BowModel>,
    point: Vec<Point>,
    stuck: Vec<bool>,
    prev_dv: Vec<f64>,
    pts: Vec<Points>,
    npl: usize,
    flight: Flight,
    /// the hair waves' loss filter (a, 1 - a)
    hw_ab: (f64, f64),
}

impl<'a> Bow<'a> {
    pub fn new(
        k: f64,
        nh: usize,
        friction: &'a Friction,
        point_width: f64,
        model: Option<&'a BowModel>,
    ) -> Self {
        let thermal = model.and_then(|b| b.thermal.as_ref());
        let hw = model.and_then(|b| b.hair_waves.as_ref());
        let flight: Flight = match (model, thermal) {
            (Some(b), Some(t)) => match b.flight_cool {
                None => Some(None),
                Some(fc) if fc > 0.0 => Some(Some(if fc == 1.0 {
                    t.e.clone()
                } else {
                    t.e.iter().map(|e| e.powf(fc)).collect()
                })),
                _ => None,
            },
            _ => None,
        };
        Bow {
            k,
            friction,
            point_width,
            model,
            point: (0..nh)
                .map(|_| Point {
                    c: Contact::default(),
                    ct: Contact::default(),
                })
                .collect(),
            stuck: vec![true; nh],
            prev_dv: vec![0.0; nh],
            pts: (0..nh).map(|_| Points::new()).collect(),
            npl: thermal.map_or(0, |t| t.e.len()),
            flight,
            hw_ab: hw.map_or((0.0, 1.0), |h| (h.loss_a, 1.0 - h.loss_a)),
        }
    }

    pub fn thermal(&self) -> bool {
        self.model.is_some_and(|b| b.thermal.is_some())
    }

    pub fn hair_waves(&self) -> bool {
        self.model.is_some_and(|b| b.hair_waves.is_some())
    }

    /// The bow off string `s`: the friction's state forgotten, the ribbon's heat as the flight
    /// keeps it, the hair's waves stilled.
    pub fn lift(&mut self, s: usize) {
        self.stuck[s] = false;
        self.prev_dv[s] = 0.0;
        if let Some(b) = self.model {
            let ps = &mut self.pts[s];
            ps.lift();
            match &self.flight {
                Some(None) => {
                    for xs in &mut ps.temp {
                        xs.fill(0.0);
                    }
                }
                Some(Some(f)) => {
                    for xs in &mut ps.temp {
                        for (x, e) in xs.iter_mut().zip(f) {
                            *x *= e;
                        }
                    }
                }
                None => {}
            }
            if b.hair_waves.is_some() {
                ps.hair_reset();
            }
        }
    }

    /// One sample's friction on string `s`, pushed onto the strings' (and the torsion's) next
    /// step.
    #[allow(clippy::too_many_arguments)]
    pub fn bow(
        &mut self,
        s: usize,
        fn_: f64,
        vb: f64,
        x: f64,
        contact: Option<f64>,
        rosin: &[f64],
        strings: &mut Field,
        torsion: Option<&mut Field>,
    ) -> BowOut {
        match self.model {
            Some(b) => self.ribbon(b, s, fn_, vb, x, contact, rosin, strings, torsion),
            None => self.point(s, fn_, vb, x, strings, torsion),
        }
    }

    fn point(
        &mut self,
        s: usize,
        fn_: f64,
        vb: f64,
        x: f64,
        strings: &mut Field,
        mut torsion: Option<&mut Field>,
    ) -> BowOut {
        let k2 = 2.0 * self.k;
        let (g, hs, bs, zs0) = (
            strings.geo(s),
            strings.geo(s).h,
            strings.gain(s),
            strings.base(s),
        );
        let p = &mut self.point[s];
        p.c.place(g, x, self.point_width, 0.05 * hs);
        let mut v_free = p.c.read_diff(hs, &strings.zn, &strings.zp, zs0) / k2;
        let mut comp = bs * p.c.jj / k2;
        if let Some(t) = torsion.as_deref_mut() {
            let gt = t.geo(s);
            p.ct.place(gt, x, self.point_width, 0.05 * gt.h);
            v_free += p.ct.read_diff(gt.h, &t.zn, &t.zp, t.base(s)) / k2;
            comp += t.gain(s) * p.ct.jj / k2;
        }
        let (f, dv, st) = friction_force(
            v_free - vb,
            comp,
            fn_,
            self.friction,
            self.prev_dv[s],
            self.stuck[s],
        );
        self.stuck[s] = st;
        self.prev_dv[s] = dv;
        p.c.add(&mut strings.zn, zs0, bs * f);
        if let Some(t) = torsion {
            let (tb, tg) = (t.base(s), t.gain(s));
            p.ct.add(&mut t.zn, tb, tg * f);
        }
        BowOut {
            slip: dv,
            force: f,
            hair: 0.0,
            temp: 0.0,
        }
    }

    #[allow(clippy::too_many_arguments)]
    fn ribbon(
        &mut self,
        b: &BowModel,
        s: usize,
        fn_: f64,
        vb: f64,
        x: f64,
        contact: Option<f64>,
        rosin: &[f64],
        strings: &mut Field,
        mut torsion: Option<&mut Field>,
    ) -> BowOut {
        let k = self.k;
        let k2 = 2.0 * k;
        let thermal = b.thermal.as_ref();
        let hw = b.hair_waves.as_ref();
        let (hw_a, hw_b) = self.hw_ab;
        let (g, hs, bs, zs0) = (
            strings.geo(s),
            strings.geo(s).h,
            strings.gain(s),
            strings.base(s),
        );
        let ps = &mut self.pts[s];
        if (x - ps.x).abs() >= 0.05 * hs {
            let npt = if b.width <= 0.0 {
                1
            } else {
                b.max_points.min((b.width / (2.0 * hs)) as usize + 1)
            };
            ps.place(
                npt,
                x,
                b.width,
                g,
                torsion.as_deref().map(|t| t.geo(s)),
                self.npl,
                hw.map(|h| h.delays),
            );
        }
        let npt = ps.n;
        let mut m0 = 0;
        if let Some(cs) = contact
            && cs < 1.0
        {
            // npt - max(1, min(npt, round(contact npt))), Python's round to even; the points
            // nearest the fingerboard touch first
            let on = (cs * npt as f64).round_ties_even() as usize;
            m0 = npt - on.min(npt).max(1);
            for m_ in 0..m0 {
                ps.stuck[m_] = false;
                ps.prev_dv[m_] = 0.0;
                ps.f_prev[m_] = 0.0;
            }
        }
        let n_on = (npt - m0) as f64;
        let fp = fn_ / n_on;
        let c_hair = if let Some(h) = hw {
            n_on / (2.0 * h.z)
        } else if let Some(kh) = b.hair_k {
            n_on / (kh * k)
        } else {
            0.0
        };
        let (mut dv_sum, mut vh_sum, mut f_sum, mut t_sum) = (0.0, 0.0, 0.0, 0.0);
        for m_ in m0..npt {
            let c_ = &ps.c[m_];
            let mut v_free = c_.read_diff(hs, &strings.zn, &strings.zp, zs0) / k2;
            let mut comp = bs * c_.jj / k2 + c_hair;
            if let Some(t) = torsion.as_deref() {
                let ct = &ps.ct[m_];
                v_free += ct.read_diff(t.geo(s).h, &t.zn, &t.zp, t.base(s)) / k2;
                comp += t.gain(s) * ct.jj / k2;
            }
            let mut v_in = 0.0;
            let dvf = if hw.is_some() {
                let (p0, p1) = (ps.hpos[0], ps.hpos[1]);
                let hb0 = ps.hbuf[m_][0][p0];
                let hb1 = ps.hbuf[m_][1][p1];
                ps.hlp[m_][0] = hw_b * -hb0 + hw_a * ps.hlp[m_][0];
                ps.hlp[m_][1] = hw_b * -hb1 + hw_a * ps.hlp[m_][1];
                v_in = ps.hlp[m_][0] + ps.hlp[m_][1];
                v_free - vb - v_in
            } else {
                v_free - vb - c_hair * ps.f_prev[m_]
            };
            let jitter = if rosin.is_empty() {
                1.0
            } else if b.rosin_slip_v > 0.0 {
                let g_ = ((ps.prev_dv[m_].abs() / b.rosin_slip_v).powf(b.rosin_slip_exp))
                    .min(b.rosin_slip_cap);
                (1.0 + rosin[m_] * g_).max(0.05)
            } else {
                1.0 + rosin[m_]
            };
            let (f, dv) = if let Some(th) = thermal {
                let xs = &mut ps.temp[m_];
                let temp = np_sum(xs);
                let mu = th.law.mu(temp) * jitter;
                let (f, dv, st) = coulomb(dvf, comp, fp, mu);
                ps.prev_dv[m_] = dv;
                let u = if st { 0.0 } else { mu * dv.abs() * th.k_per };
                for (x, e) in xs.iter_mut().zip(&th.e) {
                    *x *= e;
                }
                if u != 0.0 {
                    for (x, w) in xs.iter_mut().zip(&th.w) {
                        *x += w * u;
                    }
                }
                t_sum += temp;
                (f, dv)
            } else {
                let (f, dv, st) = friction_force(
                    dvf,
                    comp,
                    fp * jitter,
                    self.friction,
                    ps.prev_dv[m_],
                    ps.stuck[m_],
                );
                ps.stuck[m_] = st;
                ps.prev_dv[m_] = dv;
                (f, dv)
            };
            ps.f_prev[m_] = f;
            if hw.is_some() {
                let v_h = v_in - c_hair * f;
                let (p0, p1) = (ps.hpos[0], ps.hpos[1]);
                ps.hbuf[m_][0][p0] = v_h - ps.hlp[m_][0];
                ps.hbuf[m_][1][p1] = v_h - ps.hlp[m_][1];
                vh_sum += v_h;
            }
            ps.c[m_].add(&mut strings.zn, zs0, bs * f);
            if let Some(t) = torsion.as_deref_mut() {
                let (tb, tg) = (t.base(s), t.gain(s));
                ps.ct[m_].add(&mut t.zn, tb, tg * f);
            }
            dv_sum += dv;
            f_sum += f;
        }
        if let Some(h) = hw {
            ps.hpos[0] = (ps.hpos[0] + 1) % h.delays[0];
            ps.hpos[1] = (ps.hpos[1] + 1) % h.delays[1];
        }
        BowOut {
            slip: dv_sum / n_on,
            force: f_sum,
            hair: vh_sum / n_on,
            temp: t_sum / n_on,
        }
    }
}

/// The bow's bounce as it runs: per string the hair's contact on the vertical twin, the stick's
/// place (re the place that holds the player's force) and speed (half a step behind).
pub struct BounceState<'a> {
    bn: &'a Bounce,
    k: f64,
    nh: usize,
    c: Vec<Contact>,
    on: Vec<bool>,
    y: Vec<f64>,
    v: Vec<f64>,
}

/// A sample's stopping fingers (string, distance from the bridge, press), each a row.
pub struct FingerRow<'c> {
    pub string: &'c [i64],
    pub x: &'c [f64],
    pub press: &'c [f64],
}

impl<'a> BounceState<'a> {
    pub fn new(bn: &'a Bounce, k: f64, nh: usize) -> Self {
        BounceState {
            bn,
            k,
            nh,
            c: vec![Contact::default(); nh],
            on: vec![false; nh],
            y: vec![0.0; nh],
            v: vec![0.0; nh],
        }
    }

    /// The hair's normal force on string `s` (None off the string), the player holding `fn_`:
    /// the hair presses the string's vertical twin, the stick's mass on the hair's spring.
    pub fn normal(
        &mut self,
        s: usize,
        fn_: f64,
        x_bow: f64,
        fingers: &FingerRow,
        strings: &mut Field,
    ) -> Option<f64> {
        let bn = self.bn;
        let k = self.k;
        let k2 = 2.0 * k;
        if fn_ <= 0.0 {
            self.on[s] = false;
            return None;
        }
        let g = strings.geo(s);
        let hs = g.h;
        let cb = &mut self.c[s];
        cb.place(g, x_bow, bn.width, 0.05 * hs);
        let base = strings.base(s + self.nh);
        let phi_free = cb.read(hs, &strings.zn, base);
        let phi_m = cb.read(hs, &strings.zp, base);
        // the string's static yield under the player's force
        let mut xf = bn.length[s];
        for ((&fs, &fp), &fx) in fingers.string.iter().zip(fingers.press).zip(fingers.x) {
            if fs == s as i64 && fp > 0.5 && fx < xf {
                xf = fx;
            }
        }
        let y_s = if x_bow < xf {
            fn_ * x_bow * (xf - x_bow) / (bn.tension[s] * xf)
        } else {
            0.0
        };
        if !self.on[s] {
            self.y[s] = cb.read(hs, &strings.z, base) - y_s;
            self.v[s] = 0.0;
            self.on[s] = true;
        }
        let gg = strings.gain(s) * cb.jj;
        let num = phi_free
            + gg * (fn_ + bn.k * (self.y[s] + y_s - phi_m / 2.0) + bn.r * (self.v[s] + phi_m / k2));
        let phi_n = num / (1.0 + gg * bn.k / 2.0 + gg * bn.r / k2);
        let mut nrm = if gg > 0.0 {
            (phi_n - phi_free) / gg
        } else {
            fn_
        };
        if nrm > 0.0 {
            cb.add(&mut strings.zn, base, (phi_n - phi_free) / cb.jj);
        } else {
            nrm = 0.0;
        }
        self.v[s] = ((1.0 - bn.a) * self.v[s] + k * (fn_ - nrm) / bn.mass) / (1.0 + bn.a);
        self.y[s] += k * self.v[s];
        Some(nrm)
    }
}

/// The stick's modes as they run: each biquad's (x1, x2, y1, y2), and their sum times the gain,
/// the bow force's relative change on the next sample.
pub struct StickState<'a> {
    st: &'a Stick,
    x: Vec<[f64; 4]>,
    /// the modulation now
    pub m: f64,
}

impl<'a> StickState<'a> {
    /// None when the stick is off (no model or a zero gain).
    pub fn new(st: Option<&'a Stick>) -> Option<Self> {
        let st = st.filter(|s| s.gain != 0.0)?;
        Some(StickState {
            st,
            x: vec![[0.0; 4]; st.b.len()],
            m: 0.0,
        })
    }

    /// The modes driven by the friction summed over the strings; returns the modulation.
    pub fn drive(&mut self, f_tot: f64) -> f64 {
        self.m = 0.0;
        for ((b_, a_), xs) in self.st.b.iter().zip(&self.st.a).zip(&mut self.x) {
            let y_ = b_[0] * f_tot + b_[1] * xs[0] + b_[2] * xs[1] - a_[1] * xs[2] - a_[2] * xs[3];
            *xs = [f_tot, xs[0], y_, xs[2]];
            self.m += y_;
        }
        self.m *= self.st.gain;
        self.m
    }
}

/// The bow's inertia as it runs: its own speed `v` (what every contact sees) and the plan's lead
/// `x` on it.
pub struct HandState<'a> {
    hd: &'a Hand,
    k: f64,
    pub v: f64,
    x: f64,
}

impl<'a> HandState<'a> {
    pub fn new(hd: &'a Hand, k: f64, v0: f64) -> Self {
        HandState {
            hd,
            k,
            v: v0,
            x: 0.0,
        }
    }

    /// The friction `f_tot` pushes back on the bow, the plan at `vp` now and `vp_next` next: the
    /// next sample's speed.
    pub fn step(&mut self, vp: f64, vp_next: Option<f64>, f_tot: f64) {
        let (hd, k) = (self.hd, self.k);
        self.x += k * (vp - self.v);
        let ff = vp_next.map_or(0.0, |n| n - vp);
        self.v += ff + k * (hd.k * self.x + hd.r * (vp - self.v) - f_tot) / hd.mass;
    }
}
