//! The bowed strings' time loop: the port of `tutti/strings/violin/engine.py`'s `simulate` (its
//! docstring has the physics), as components stepped in the reference's order each sample:
//!
//! 1. the strings' (and the torsion's) free step ([`Field`]);
//! 2. the bow on each string: its bounce gives the normal force ([`BounceState`]), then the point
//!    bow or the ribbon's friction ([`Bow`]);
//! 3. the bow as a body: the stick's modes ([`StickState`]) and its inertia ([`HandState`]),
//!    both felt one sample later;
//! 4. the stopping fingers ([`Stops`]), then the plucking ones ([`Plucks`]);
//! 5. the strings' pull on the bridge and the body's step together ([`Bridge`], [`BodyState`]).
//!
//! The model ([`Model`]) is what `tutti/strings/violin/engine_rust.py` builds from the Python
//! reference's grids, body and contacts. Sums follow numpy's order where numpy sums
//! ([`np_sum`]); the dot products numpy hands to BLAS can't be matched bit for bit, so the
//! engines agree to rounding (`tests/strings/test_bowed_rust.py`).

use serde::Deserialize;

use crate::body::{Body, BodyState};
use crate::bow::{
    Bounce, BounceState, Bow, BowModel, FingerRow, Hand, HandState, Stick, StickState,
};
use crate::finger::{FingerSpec, Stops};
use crate::friction::Friction;
use crate::grid::{Field, Grids};
use crate::num::{dot, np_sum};
use crate::pluck::{Pluck, PluckRow, Plucks};

#[derive(Deserialize, Clone, Debug)]
pub struct Model {
    /// the time step, 1 / FS_SIM
    pub k: f64,
    /// strings (their horizontal polarization)
    pub nh: usize,
    /// the second polarization's coupling (None: one polarization)
    pub vertical: Option<f64>,
    /// the strings' grids (with the vertical twins: 2 nh of them)
    pub strings: Grids,
    pub torsion: Option<Grids>,
    /// each grid's end spring on the bridge, T / h
    pub t_h: Vec<f64>,
    pub body: Body,
    pub friction: Friction,
    /// one stop per string
    pub fingers: Vec<FingerSpec>,
    /// the point bow's contact width
    pub bow_width: f64,
    pub bow: Option<BowModel>,
    pub pluck: Option<Pluck>,
    pub stick: Option<Stick>,
    #[serde(default)]
    pub bounce: Option<Bounce>,
    #[serde(default)]
    pub hand: Option<Hand>,
    /// state indices recorded each sample
    pub probes: Vec<usize>,
    /// (sample, string, factor): the state-scaling study
    pub scales: Vec<(usize, usize, f64)>,
    /// the controls' widths: stopping fingers, rosin points, plucking fingers
    pub nf: usize,
    pub nr: usize,
    pub npk: usize,
}

impl Model {
    /// The grids' count: the strings, and their vertical twins.
    pub fn grids(&self) -> usize {
        if self.vertical.is_some() {
            2 * self.nh
        } else {
            self.nh
        }
    }

    pub fn check(&self) -> Result<(), String> {
        let ns = self.grids();
        let g = &self.strings;
        if g.geo.len() != ns || g.b.len() != ns || g.off.len() != ns + 1 || self.t_h.len() != ns {
            return Err("bowed: the strings' grids don't match nh".into());
        }
        if g.a1.indptr.len() != g.off[ns] + 1 || g.a0.indptr.len() != g.off[ns] + 1 {
            return Err("bowed: the operators don't match the layout".into());
        }
        if let Some(t) = &self.torsion {
            if self.vertical.is_some() {
                return Err("bowed: torsion with the second polarization".into());
            }
            if t.geo.len() != ns || t.off.len() != ns + 1 || t.a1.indptr.len() != t.off[ns] + 1 {
                return Err("bowed: the torsion's grids don't match".into());
            }
        }
        if self.fingers.len() != self.nh {
            return Err("bowed: one stop per string".into());
        }
        if let Some(bn) = &self.bounce {
            if self.vertical.is_none() {
                return Err("the bow's bounce needs the vertical polarization".into());
            }
            if bn.tension.len() != self.nh || bn.length.len() != self.nh {
                return Err("bowed: the bounce's strings don't match nh".into());
            }
        }
        self.body.check()?;
        if let Some(bm) = &self.bow {
            if let Some(th) = &bm.thermal
                && th.e.len() != th.w.len()
            {
                return Err("bowed: the thermal kernel's parts differ".into());
            }
            if let Some(hw) = &bm.hair_waves
                && (hw.delays[0] == 0 || hw.delays[1] == 0)
            {
                return Err("bowed: a hair wave's delay of 0".into());
            }
        }
        if self.probes.iter().any(|&p| p >= g.off[ns]) {
            return Err("bowed: a probe past the state".into());
        }
        Ok(())
    }
}

/// Per-sample controls (row-major where 2-D); empty slices for the optional ones.
pub struct Controls<'a> {
    pub bow_v: &'a [f64],
    pub bow_f: &'a [f64],
    pub bow_x: &'a [f64],
    pub finger_string: &'a [i64],
    pub finger_x: &'a [f64],
    pub finger_press: &'a [f64],
    pub noise: &'a [f64],
    pub rosin: &'a [f64],
    pub contact: &'a [f64],
    pub pluck_string: &'a [i64],
    pub pluck_x: &'a [f64],
    pub pluck_y: &'a [f64],
    pub pluck_press: &'a [f64],
    pub pluck_release: &'a [f64],
}

impl Controls<'_> {
    pub fn check(&self, m: &Model) -> Result<usize, String> {
        let n = self.bow_v.len();
        let ok = |v: &[f64], w: usize| v.len() == n * w;
        let opt = |v: &[f64], w: usize| v.is_empty() || v.len() == n * w;
        if !ok(self.bow_f, m.nh) || !ok(self.bow_x, 1) {
            return Err("bowed: the bow's controls don't match".into());
        }
        if self.finger_string.len() != n * m.nf
            || !ok(self.finger_x, m.nf)
            || !ok(self.finger_press, m.nf)
        {
            return Err("bowed: the fingers' controls don't match".into());
        }
        if !opt(self.noise, 1) || !opt(self.contact, 1) || !opt(self.rosin, m.nr) {
            return Err("bowed: the noise, contact or rosin don't match".into());
        }
        if let Some(bm) = &m.bow
            && !self.rosin.is_empty()
            && m.nr < bm.max_points
        {
            return Err("bowed: fewer rosin columns than contact points".into());
        }
        if m.npk > 0 {
            if m.pluck.is_none() {
                return Err("plucking controls need a Pluck".into());
            }
            if self.pluck_string.len() != n * m.npk
                || ![
                    self.pluck_x,
                    self.pluck_y,
                    self.pluck_press,
                    self.pluck_release,
                ]
                .iter()
                .all(|v| v.len() == n * m.npk)
            {
                return Err("bowed: the plucks' controls don't match".into());
            }
        }
        let ns = m.strings.geo.len();
        let fs_ok = self.finger_string.iter().all(|&s| s < m.nh as i64);
        let ps_ok = self.pluck_string.iter().all(|&s| s < m.nh as i64);
        if !fs_ok || !ps_ok || ns == 0 {
            return Err("bowed: a finger on no such string".into());
        }
        Ok(n)
    }
}

/// A run's outputs (row-major where 2-D; the absent ones empty).
#[derive(Debug, Default)]
pub struct Outputs {
    /// the sound, Pa at 1 m
    pub radiated: Vec<f64>,
    /// the bridge's horizontal force
    pub bridge: Vec<f64>,
    /// per string: the bow's relative slip, its friction force
    pub slip: Vec<f64>,
    pub bow: Vec<f64>,
    pub probe: Vec<f64>,
    /// per string: the contact's mean temperature (thermal), the hair's speed (hair waves)
    pub temperature: Vec<f64>,
    pub hair: Vec<f64>,
    /// the stick's modulation of the bow force
    pub stick: Vec<f64>,
    /// per plucking finger: its force on the string
    pub pluck: Vec<f64>,
    /// (sample, finger) pairs, flat: where each pluck let go
    pub releases: Vec<i64>,
    /// the hair's normal force per string (the bow's bounce)
    pub normal: Vec<f64>,
}

/// The strings' ends on the bridge: their end springs T / h (each polarization weighted by its
/// coupling to the body), solved with the body's step (implicit: explicit, the light bridge and
/// the lightest body modes went unstable).
pub struct Bridge {
    /// each grid's coupling to the body (1 horizontal, c vertical)
    c: Vec<f64>,
    /// c T / h
    ct_h: Vec<f64>,
    /// sum c^2 T / h
    k_end: f64,
    y0: f64,
    dp: f64,
    /// each grid's node 1, now
    u1: Vec<f64>,
}

impl Bridge {
    pub fn new(m: &Model) -> Self {
        let ns = m.grids();
        let nh = m.nh;
        let c: Vec<f64> = (0..ns)
            .map(|s| {
                if s < nh {
                    1.0
                } else {
                    m.vertical.unwrap_or(1.0)
                }
            })
            .collect();
        let (ct_h, k_end) = if m.vertical.is_some() {
            let ct_h: Vec<f64> = c.iter().zip(&m.t_h).map(|(c, t)| c * t).collect();
            let p: Vec<f64> = c.iter().zip(&ct_h).map(|(c, t)| c * t).collect();
            (ct_h, np_sum(&p))
        } else {
            (m.t_h.clone(), np_sum(&m.t_h))
        };
        Bridge {
            c,
            ct_h,
            k_end,
            y0: m.body.y0,
            dp: m.body.dp,
            u1: vec![0.0; ns],
        }
    }

    /// The strings' pull and the body's step together: sets every grid's bridge entry of the next
    /// step; returns (the sound, the bridge's force).
    pub fn step(&mut self, body: &mut BodyState, strings: &mut Field) -> (f64, f64) {
        let w_free = body.rotate();
        for (s, u) in self.u1.iter_mut().enumerate() {
            *u = strings.zn[strings.base(s)];
        }
        let pull = dot(&self.ct_h, &self.u1);
        let w_next = (w_free + self.y0 * pull) / (1.0 + self.y0 * self.k_end);
        let f_br = pull - self.k_end * w_next;
        let p_out = body.push(f_br);
        for (s, c) in self.c.iter().enumerate() {
            let w = strings.grids.off[s];
            strings.zn[w] = c * w_next;
        }
        (p_out + self.dp * f_br, f_br)
    }
}

/// `engine.simulate`'s loop over `n` samples.
pub fn run(m: &Model, ctl: &Controls, n: usize) -> Outputs {
    let k = m.k;
    let nh = m.nh;
    let vert = m.vertical.is_some();
    let (nf, nr, npk) = (m.nf, m.nr, m.npk);
    let mut strings = Field::new(&m.strings);
    let mut torsion = m.torsion.as_ref().map(Field::new);
    let mut body = BodyState::new(&m.body);
    let mut bridge = Bridge::new(m);
    let mut bow = Bow::new(k, nh, &m.friction, m.bow_width, m.bow.as_ref());
    let mut bounce = m.bounce.as_ref().map(|b| BounceState::new(b, k, nh));
    let mut stick = StickState::new(m.stick.as_ref());
    let v0 = if n > 0 { ctl.bow_v[0] } else { 0.0 };
    let mut hand = m.hand.as_ref().map(|h| HandState::new(h, k, v0));
    let mut stops = Stops::new(k, &m.fingers, nh, vert, nf);
    let mut plucks = (npk > 0).then(|| {
        let pl = m.pluck.as_ref().expect("plucking controls need a Pluck");
        Plucks::new(pl, k, nh, vert, npk)
    });
    let (thermal, hair) = (bow.thermal(), bow.hair_waves());
    let per_string = |on: bool| if on { vec![0.0; n * nh] } else { Vec::new() };
    let mut o = Outputs {
        radiated: vec![0.0; n],
        bridge: vec![0.0; n],
        slip: vec![0.0; n * nh],
        bow: vec![0.0; n * nh],
        probe: vec![0.0; n * m.probes.len()],
        temperature: per_string(thermal),
        hair: per_string(hair),
        stick: if stick.is_some() {
            vec![0.0; n]
        } else {
            Vec::new()
        },
        pluck: vec![0.0; n * npk],
        releases: Vec::new(),
        normal: per_string(bounce.is_some()),
    };
    let mut scales = m.scales.clone();
    scales.sort_by_key(|e| e.0); // a stable sort: the reference's order within a sample
    let mut si = 0;
    let nprobe = m.probes.len();
    for i in 0..n {
        // the state-scaling study: a string's motion scaled before the sample's step
        while si < scales.len() && scales[si].0 < i {
            si += 1;
        }
        while si < scales.len() && scales[si].0 == i {
            let (_, s0, f_) = scales[si];
            let twins: &[usize] = if vert { &[s0, s0 + nh] } else { &[s0] };
            for &s_ in twins {
                strings.scale(s_, f_);
                if let Some(t) = &mut torsion {
                    t.scale(s_, f_);
                }
            }
            si += 1;
        }
        strings.free_step();
        if let Some(t) = &mut torsion {
            t.free_step();
        }
        // the bow on each string it touches
        let vb = hand.as_ref().map_or(ctl.bow_v[i], |h| h.v);
        let fingers = FingerRow {
            string: &ctl.finger_string[i * nf..(i + 1) * nf],
            x: &ctl.finger_x[i * nf..(i + 1) * nf],
            press: &ctl.finger_press[i * nf..(i + 1) * nf],
        };
        let rosin = if ctl.rosin.is_empty() {
            &ctl.rosin[..0]
        } else {
            &ctl.rosin[i * nr..(i + 1) * nr]
        };
        let contact = (!ctl.contact.is_empty()).then(|| ctl.contact[i]);
        for s in 0..nh {
            let mut fn_ = ctl.bow_f[i * nh + s];
            if let Some(bn) = &mut bounce
                && let Some(nrm) = bn.normal(s, fn_, ctl.bow_x[i], &fingers, &mut strings)
            {
                o.normal[i * nh + s] = nrm;
                fn_ = nrm;
            }
            if fn_ <= 0.0 {
                bow.lift(s);
                continue;
            }
            if !ctl.noise.is_empty() {
                fn_ *= 1.0 + ctl.noise[i];
            }
            if let Some(st) = &stick {
                fn_ *= (1.0 + st.m).max(0.0);
            }
            let r = bow.bow(
                s,
                fn_,
                vb,
                ctl.bow_x[i],
                contact,
                rosin,
                &mut strings,
                torsion.as_mut(),
            );
            o.slip[i * nh + s] = r.slip;
            o.bow[i * nh + s] = r.force;
            if hair {
                o.hair[i * nh + s] = r.hair;
            }
            if thermal {
                o.temperature[i * nh + s] = r.temp;
            }
        }
        // the bow as a body: felt from the next sample
        if let Some(st) = &mut stick {
            o.stick[i] = st.drive(np_sum(&o.bow[i * nh..(i + 1) * nh]));
        }
        if let Some(h) = &mut hand {
            let next = (i + 1 < n).then(|| ctl.bow_v[i + 1]);
            h.step(ctl.bow_v[i], next, np_sum(&o.bow[i * nh..(i + 1) * nh]));
        }
        // the stopping fingers, then the plucking ones
        for mf in 0..nf {
            let j = i * nf + mf;
            stops.press(
                mf,
                ctl.finger_string[j],
                ctl.finger_x[j],
                ctl.finger_press[j],
                &mut strings,
                torsion.as_mut(),
            );
        }
        if let Some(p) = &mut plucks {
            for mp in 0..npk {
                let j = i * npk + mp;
                let row = PluckRow {
                    string: ctl.pluck_string[j],
                    x: ctl.pluck_x[j],
                    y: ctl.pluck_y[j],
                    press: ctl.pluck_press[j],
                    release: ctl.pluck_release[j],
                };
                let (f, released) = p.pluck(mp, &row, &mut strings);
                o.pluck[j] = f;
                if released {
                    o.releases.push(i as i64);
                    o.releases.push(mp as i64);
                }
            }
        }
        // the strings' pull on the bridge and the body's step together
        let (p, f_br) = bridge.step(&mut body, &mut strings);
        strings.advance();
        if let Some(t) = &mut torsion {
            t.advance();
        }
        o.radiated[i] = p;
        o.bridge[i] = f_br;
        for (j, &node) in m.probes.iter().enumerate() {
            o.probe[i * nprobe + j] = strings.z[node];
        }
    }
    o
}
