//! The body built from its modes (the port of `tutti/strings/violin/body.py`'s `state_space`,
//! `direct_state_space`, `with_mute` / `with_top_mass`, and `engine._discretize`): a linear system
//! x' = A x + b F driven by the strings' horizontal force F at the bridge's top, the top's
//! displacement w = cw . x, the sound p = cp . x + dp F (Pa at `distance_m`), and its exact step
//! over a sample ([`Body`]), diagonalized with faer's general eigendecomposition.
//!
//! Two constructions, one per kind of source:
//! - **modes behind a rocking bridge** (`bridge` set; violin-family bodies drawn from published
//!   averages: the cello's, the bass's): the bridge's top a mass on the rocking stiffness of its
//!   feet, the modes driven at the feet (Woodhouse 2005's bridge hill);
//! - **modes driven directly at the bridge's top** (`bridge` None; a measured admittance, bridge
//!   included: the violin's CNSM bodies, the viola's).
//!
//! Either may add the body's answer to a vertical force (`vertical`: two states, the bridge top's
//! vertical bounce) and a mute on the bridge's top (`mute`).

use faer::linalg::solvers::Solve;
use faer::{Mat, c64};
use serde::{Deserialize, Serialize};

use crate::body::{Body, Channels, Vertical as StepVertical};

/// The air's density (`body.RHO_AIR`).
pub const RHO_AIR: f64 = 1.2;

#[derive(Deserialize, Serialize, Clone, Debug, PartialEq)]
pub struct Mode {
    pub name: String,
    pub f_hz: f64,
    pub q: f64,
    /// effective mass at the drive (the bridge's foot, or its top for a direct body)
    pub mass_kg: f64,
    /// effective radiating area (signed: its phase against the others)
    pub area_m2: f64,
}

/// The rocking bridge between the strings and the modes: its top's mass and its rocking
/// resonance on a rigid foot.
#[derive(Deserialize, Serialize, Clone, Debug, PartialEq)]
pub struct Bridge {
    pub mass_kg: f64,
    pub f_hz: f64,
    pub q: f64,
}

/// The body's answer to a vertical force at the bridge's top (`body.Vertical`): each mode's drive
/// by it over the horizontal one's, and the bridge's own bounce between the strings and the feet.
#[derive(Deserialize, Serialize, Clone, Debug, PartialEq)]
pub struct Vertical {
    pub gains: Vec<f64>,
    pub bounce_kg: f64,
    pub bounce_hz: f64,
    pub bounce_q: f64,
}

/// A mute on the bridge's top (`body.with_mute`): a rigid mass (`f_hz` None) or a mass on a
/// compliant clip resonating at `f_hz` with `q`.
#[derive(Deserialize, Serialize, Clone, Debug, PartialEq)]
pub struct Mute {
    pub mass_kg: f64,
    pub f_hz: Option<f64>,
    #[serde(default = "default_mute_q")]
    pub q: f64,
}

fn default_mute_q() -> f64 {
    2.0
}

fn default_distance() -> f64 {
    1.0
}

/// A body as data: what an instrument's spec holds.
#[derive(Deserialize, Serialize, Clone, Debug, PartialEq)]
pub struct BodySpec {
    pub modes: Vec<Mode>,
    /// None: the modes are driven directly at the bridge's top
    pub bridge: Option<Bridge>,
    pub vertical: Option<Vertical>,
    pub mute: Option<Mute>,
    #[serde(default = "default_distance")]
    pub distance_m: f64,
    /// each mode's lean b (m^2, the instrument's frame x y z; `directivity.leans`, docs/strings/
    /// VIOLIN_DIRECTIVITY_PLAN.md): its area toward a unit vector u is A + b . (u - u0), u0 = +z
    /// out of the top. Empty: the body heard toward u0 only (no channels)
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub leans: Vec<[f64; 3]>,
    /// each mode's order-2 lean c (m^2 on V, T, R, S, U: `directivity.leans2`, docs/rooms/
    /// SECOND_ORDER_PLAN.md SO3): its area toward u gains c . (Y2(u) - Y2(u0)). Empty: four
    /// channels (today's); else nine, and W is A - b . u0 - c . Y2(u0), the pattern's mean
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub leans2: Vec<[f64; 5]>,
}

/// The direction the sound `p` is heard toward (`directivity.U0`): out of the top.
pub const U0: [f64; 3] = [0.0, 0.0, 1.0];

/// The order-2 functions V, T, R, S, U toward the unit vector `u` (the room's convention,
/// `tutti.rooms.directivity.order2`: SN3D, docs/rooms/SECOND_ORDER_PLAN.md).
pub fn order2(u: [f64; 3]) -> [f64; 5] {
    let s3 = 3f64.sqrt();
    let [x, y, z] = u;
    [
        s3 * x * y,
        s3 * y * z,
        0.5 * (3.0 * z * z - 1.0),
        s3 * x * z,
        0.5 * s3 * (x * x - y * y),
    ]
}

/// The continuous system (`engine.Body`): A dense row-major `dim` x `dim`; `bv` / `cv` the
/// vertical drive and the top's vertical displacement (empty without `vertical`); `channels` the
/// output rows (cp, dp) of W, X, Y, Z, and V, T, R, S, U with `leans2` (empty without leans).
#[derive(Clone, Debug)]
pub struct StateSpace {
    pub dim: usize,
    pub a: Vec<f64>,
    pub b: Vec<f64>,
    pub cw: Vec<f64>,
    pub cp: Vec<f64>,
    pub dp: f64,
    pub bv: Vec<f64>,
    pub cv: Vec<f64>,
    pub channels: Vec<(Vec<f64>, f64)>,
}

impl StateSpace {
    fn zeros(dim: usize, vertical: bool) -> Self {
        let v = |on: bool| if on { vec![0.0; dim] } else { Vec::new() };
        StateSpace {
            dim,
            a: vec![0.0; dim * dim],
            b: vec![0.0; dim],
            cw: vec![0.0; dim],
            cp: vec![0.0; dim],
            dp: 0.0,
            bv: v(vertical),
            cv: v(vertical),
            channels: Vec::new(),
        }
    }

    fn row(&mut self, r: usize) -> &mut [f64] {
        &mut self.a[r * self.dim..(r + 1) * self.dim]
    }
}

impl BodySpec {
    pub fn check(&self) -> Result<(), String> {
        if self.modes.is_empty() {
            return Err("body: no modes".into());
        }
        let pos = |x: f64| x > 0.0 && x.is_finite();
        if !self
            .modes
            .iter()
            .all(|m| pos(m.f_hz) && pos(m.q) && pos(m.mass_kg) && m.area_m2.is_finite())
        {
            return Err("body: a mode's frequency, Q or mass <= 0".into());
        }
        if let Some(b) = &self.bridge
            && !(pos(b.mass_kg) && pos(b.f_hz) && pos(b.q))
        {
            return Err("body: the bridge's mass, frequency or Q <= 0".into());
        }
        if let Some(v) = &self.vertical {
            if v.gains.len() != self.modes.len() {
                return Err("body: one vertical gain per mode".into());
            }
            if !(pos(v.bounce_kg) && pos(v.bounce_hz) && pos(v.bounce_q)) {
                return Err("body: the bounce's mass, frequency or Q <= 0".into());
            }
        }
        if let Some(m) = &self.mute
            && (m.mass_kg < 0.0 || m.f_hz.is_some_and(|f| !pos(f)) || !pos(m.q))
        {
            return Err("body: the mute's mass < 0, or its frequency or Q <= 0".into());
        }
        if !pos(self.distance_m) {
            return Err("body: the listening distance <= 0".into());
        }
        if !self.leans.is_empty()
            && (self.leans.len() != self.modes.len()
                || !self.leans.iter().flatten().all(|x| x.is_finite()))
        {
            return Err("body: one finite lean per mode".into());
        }
        if !self.leans2.is_empty()
            && (self.leans.is_empty()
                || self.leans2.len() != self.modes.len()
                || !self.leans2.iter().flatten().all(|x| x.is_finite()))
        {
            return Err("body: one finite order-2 lean per mode, beside the leans".into());
        }
        Ok(())
    }

    /// The continuous system: the construction, then the mute; with leans, the four (nine with
    /// `leans2`) channels' output rows (`directivity.channels`: the same construction and mute on
    /// each channel's areas, so only the output row differs).
    pub fn state_space(&self) -> StateSpace {
        let mut ss = self.construct(&self.modes);
        if !self.leans.is_empty() {
            ss.channels = self
                .channel_areas()
                .iter()
                .map(|areas| {
                    let modes: Vec<Mode> = self
                        .modes
                        .iter()
                        .zip(areas)
                        .map(|(m, &a)| Mode {
                            area_m2: a,
                            ..m.clone()
                        })
                        .collect();
                    let c = self.construct(&modes);
                    (c.cp, c.dp)
                })
                .collect();
        }
        ss
    }

    /// The channels' areas per mode (`directivity.channel_areas`): W's A - b . u0, then b along
    /// x, y, z; toward u the sound is W + u . (X, Y, Z). With `leans2` nine: W's A - b . u0 -
    /// c . Y2(u0), b, then c's V, T, R, S, U; toward u, + Y2(u) . (V, T, R, S, U).
    pub fn channel_areas(&self) -> Vec<Vec<f64>> {
        let y0 = order2(U0);
        let w = self
            .modes
            .iter()
            .zip(&self.leans)
            .enumerate()
            .map(|(i, (m, b))| {
                let a = m.area_m2 - (b[0] * U0[0] + b[1] * U0[1] + b[2] * U0[2]);
                match self.leans2.get(i) {
                    Some(c) => a - c.iter().zip(&y0).map(|(c, y)| c * y).sum::<f64>(),
                    None => a,
                }
            })
            .collect();
        let mut out = vec![w];
        out.extend((0..3).map(|c| self.leans.iter().map(|b| b[c]).collect()));
        out.extend(
            (0..5)
                .filter(|_| !self.leans2.is_empty())
                .map(|c| self.leans2.iter().map(|b| b[c]).collect()),
        );
        out
    }

    /// The construction on `modes` (this body's otherwise), then the mute.
    fn construct(&self, modes: &[Mode]) -> StateSpace {
        let ss = match &self.bridge {
            Some(b) => behind_bridge(modes, b, self.vertical.as_ref(), self.distance_m),
            None => direct(modes, self.vertical.as_ref(), self.distance_m),
        };
        match &self.mute {
            Some(m) if m.mass_kg > 0.0 => match m.f_hz {
                None => with_top_mass(&ss, m.mass_kg),
                Some(f) => with_mute(&ss, m.mass_kg, f, m.q),
            },
            _ => ss,
        }
    }

    /// The exact step over `k` seconds.
    pub fn step(&self, k: f64) -> Result<Body, String> {
        self.check()?;
        discretize(&self.state_space(), k)
    }
}

/// The bounce's force on the feet, k_v (w_v - sum g x) + c_v (v_v - sum g v), over the state
/// (`iwv`, `ivv` the bounce's states).
fn bounce_row(v: &Vertical, dim: usize, iwv: usize, ivv: usize) -> Vec<f64> {
    let mut fv = vec![0.0; dim];
    let wv = 2.0 * std::f64::consts::PI * v.bounce_hz;
    let k_v = v.bounce_kg * wv * wv;
    let c_v = v.bounce_kg * wv / v.bounce_q;
    fv[iwv] = k_v;
    fv[ivv] = c_v;
    for (i, g) in v.gains.iter().enumerate() {
        fv[2 * i] -= k_v * g;
        fv[2 * i + 1] -= c_v * g;
    }
    fv
}

/// The mode's row of A: x'' = -w^2 x - (w / Q) x'.
fn mode_rows(ss: &mut StateSpace, i: usize, m: &Mode) {
    let w = 2.0 * std::f64::consts::PI * m.f_hz;
    let dim = ss.dim;
    ss.a[2 * i * dim + 2 * i + 1] = 1.0;
    let r = ss.row(2 * i + 1);
    r[2 * i] = -w * w;
    r[2 * i + 1] = -w / m.q;
}

/// The bounce's two states: w_v' = v_v, v_v' = -fv / m.
fn bounce_rows(ss: &mut StateSpace, v: &Vertical, fv: &[f64], iwv: usize, ivv: usize) {
    let dim = ss.dim;
    ss.a[iwv * dim + ivv] = 1.0;
    for (x, f) in ss.row(ivv).iter_mut().zip(fv) {
        *x -= f / v.bounce_kg;
    }
    ss.bv[ivv] = 1.0 / v.bounce_kg;
    ss.cv[iwv] = 1.0;
}

/// `body.state_space`: state [x_1, v_1, ..., x_n, v_n, w_t, v_t] (with `vertical` also w_v, v_v).
fn behind_bridge(
    modes: &[Mode],
    br: &Bridge,
    vt: Option<&Vertical>,
    distance_m: f64,
) -> StateSpace {
    let n = modes.len();
    let dim = 2 * n + 2 + if vt.is_some() { 2 } else { 0 };
    let mut ss = StateSpace::zeros(dim, vt.is_some());
    let wb = 2.0 * std::f64::consts::PI * br.f_hz;
    let k_r = br.mass_kg * wb * wb;
    let c_r = br.mass_kg * wb / br.q;
    let (it, ivt) = (2 * n, 2 * n + 1);
    // F_b = k_r (w_t - sum x) + c_r (v_t - sum v): its row over the state
    let mut fb = vec![0.0; dim];
    fb[it] = k_r;
    fb[ivt] = c_r;
    for i in 0..n {
        fb[2 * i] -= k_r;
        fb[2 * i + 1] -= c_r;
    }
    let fv = vt.map(|v| bounce_row(v, dim, 2 * n + 2, 2 * n + 3));
    for (i, m) in modes.iter().enumerate() {
        mode_rows(&mut ss, i, m);
        let r = ss.row(2 * i + 1);
        for (x, f) in r.iter_mut().zip(&fb) {
            *x += f / m.mass_kg;
        }
        if let (Some(v), Some(fv)) = (vt, &fv) {
            let g = v.gains[i];
            for (x, f) in r.iter_mut().zip(fv) {
                *x += g * f / m.mass_kg;
            }
        }
        let coef = RHO_AIR * m.area_m2 / (4.0 * std::f64::consts::PI * distance_m);
        let r = &ss.a[(2 * i + 1) * dim..(2 * i + 2) * dim];
        for (c, x) in ss.cp.iter_mut().zip(r) {
            *c += coef * x;
        }
    }
    ss.a[it * dim + ivt] = 1.0;
    for (x, f) in ss.row(ivt).iter_mut().zip(&fb) {
        *x -= f / br.mass_kg;
    }
    ss.b[ivt] = 1.0 / br.mass_kg;
    ss.cw[it] = 1.0;
    if let (Some(v), Some(fv)) = (vt, &fv) {
        bounce_rows(&mut ss, v, fv, 2 * n + 2, 2 * n + 3);
    }
    ss
}

/// `body.direct_state_space`: state [x_1, v_1, ...] (with `vertical` also w_v, v_v), w = sum x_i.
fn direct(modes: &[Mode], vt: Option<&Vertical>, distance_m: f64) -> StateSpace {
    let n = modes.len();
    let dim = 2 * n + if vt.is_some() { 2 } else { 0 };
    let mut ss = StateSpace::zeros(dim, vt.is_some());
    let fv = vt.map(|v| bounce_row(v, dim, 2 * n, 2 * n + 1));
    for (i, m) in modes.iter().enumerate() {
        mode_rows(&mut ss, i, m);
        if let (Some(v), Some(fv)) = (vt, &fv) {
            let g = v.gains[i];
            for (x, f) in ss.row(2 * i + 1).iter_mut().zip(fv) {
                *x += g * f / m.mass_kg;
            }
        }
        ss.b[2 * i + 1] = 1.0 / m.mass_kg;
        ss.cw[2 * i] = 1.0;
        // p = rho A x'' / (4 pi r), x'' = a-row . x + F / m: the force's part is the direct term
        let g = RHO_AIR * m.area_m2 / (4.0 * std::f64::consts::PI * distance_m);
        let r = &ss.a[(2 * i + 1) * dim..(2 * i + 2) * dim];
        for (c, x) in ss.cp.iter_mut().zip(r) {
            *c += g * x;
        }
        ss.dp += g / m.mass_kg;
    }
    if let (Some(v), Some(fv)) = (vt, &fv) {
        bounce_rows(&mut ss, v, fv, 2 * n, 2 * n + 1);
    }
    ss
}

/// x A (a row vector times the matrix).
fn row_times(x: &[f64], ss: &StateSpace) -> Vec<f64> {
    let dim = ss.dim;
    let mut out = vec![0.0; dim];
    for (r, &xr) in x.iter().enumerate() {
        if xr != 0.0 {
            for (o, a) in out.iter_mut().zip(&ss.a[r * dim..(r + 1) * dim]) {
                *o += xr * a;
            }
        }
    }
    out
}

fn dot(a: &[f64], b: &[f64]) -> f64 {
    a.iter().zip(b).map(|(x, y)| x * y).sum()
}

/// `body.with_top_mass`: a rigid mass on the bridge's top; F_body = (F - m cw A^2 x) / (1 + m cw A
/// b): a rank-one change of A, b, cp and dp (a vertical force doesn't rock it: bv, cv kept).
fn with_top_mass(ss: &StateSpace, mass_kg: f64) -> StateSpace {
    let cwa = row_times(&ss.cw, ss);
    let g = row_times(&cwa, ss);
    let alpha = dot(&cwa, &ss.b);
    let d = 1.0 + mass_kg * alpha;
    let mut out = ss.clone();
    let dim = ss.dim;
    for (r, br) in ss.b.iter().enumerate() {
        let row = &mut out.a[r * dim..(r + 1) * dim];
        for ((o, a), gc) in row.iter_mut().zip(&ss.a[r * dim..(r + 1) * dim]).zip(&g) {
            *o = a - br * (mass_kg * gc / d);
        }
    }
    for (c, gc) in out.cp.iter_mut().zip(&g) {
        *c -= ss.dp * mass_kg * gc / d;
    }
    for b in &mut out.b {
        *b /= d;
    }
    out.dp = ss.dp / d;
    out
}

/// `body.with_mute`: a mass on a compliant clip on the bridge's top, two states more (the mute's
/// displacement u and velocity): m u'' = k (w - u) + c (w' - u'), the top feeling
/// F - k (w - u) - c (w' - u').
fn with_mute(ss: &StateSpace, mass_kg: f64, f_hz: f64, q: f64) -> StateSpace {
    let n = ss.dim;
    let wr = 2.0 * std::f64::consts::PI * f_hz;
    let k = mass_kg * wr * wr;
    let c = mass_kg * wr / q;
    let cwa = row_times(&ss.cw, ss);
    // the clip's force on the top, per body state (u, u' with - signs)
    let gx: Vec<f64> = ss.cw.iter().zip(&cwa).map(|(w, v)| k * w + c * v).collect();
    let dim = n + 2;
    let mut out = StateSpace::zeros(dim, !ss.bv.is_empty());
    for (r, br) in ss.b.iter().enumerate() {
        let row = &mut out.a[r * dim..(r + 1) * dim];
        for ((o, a), g) in row.iter_mut().zip(&ss.a[r * n..(r + 1) * n]).zip(&gx) {
            *o = a - br * g;
        }
        row[n] = br * k;
        row[n + 1] = br * c;
    }
    out.a[n * dim + n + 1] = 1.0;
    for (o, g) in out.a[(n + 1) * dim..(n + 1) * dim + n].iter_mut().zip(&gx) {
        *o = g / mass_kg;
    }
    out.a[(n + 1) * dim + n] = -k / mass_kg;
    out.a[(n + 1) * dim + n + 1] = -c / mass_kg;
    out.b[..n].copy_from_slice(&ss.b);
    out.cw[..n].copy_from_slice(&ss.cw);
    for ((o, p), g) in out.cp.iter_mut().zip(&ss.cp).zip(&gx) {
        *o = p - ss.dp * g;
    }
    out.cp[n] = ss.dp * k;
    out.cp[n + 1] = ss.dp * c;
    out.dp = ss.dp;
    if !ss.bv.is_empty() {
        out.bv[..n].copy_from_slice(&ss.bv);
        out.cv[..n].copy_from_slice(&ss.cv);
    }
    out
}

/// The diagonal similarity D (powers of 2, so exact) that balances A's rows against its columns
/// (LAPACK's `dgebal`, scaling only; Parlett & Reinsch 1969): the eigenvectors of D^-1 A D are far
/// more accurate when A's entries span many decades (a body's: 1 beside w^2 ~ 1e9). numpy's `eig`
/// (`dgeev`) balances; faer's doesn't, and unbalanced its steps' responses were off by 1e-7 to
/// 2e-4 of the exact ones (LAPACK's 1e-12 to 1e-9).
fn balance(a: &mut [f64], n: usize) -> Vec<f64> {
    const RADIX: f64 = 2.0;
    const FACTOR: f64 = 0.95;
    let mut d = vec![1.0; n];
    for _sweep in 0..100 {
        let mut changed = false;
        for i in 0..n {
            let c = (0..n).map(|j| a[j * n + i].powi(2)).sum::<f64>().sqrt();
            let r = a[i * n..(i + 1) * n]
                .iter()
                .map(|x| x * x)
                .sum::<f64>()
                .sqrt();
            if c == 0.0 || r == 0.0 {
                continue;
            }
            let (mut c2, mut r2, mut f) = (c, r, 1.0);
            let s = c + r;
            let mut g = r / RADIX;
            while c2 < g {
                f *= RADIX;
                c2 *= RADIX;
                r2 /= RADIX;
                g /= RADIX;
            }
            g = c2 / RADIX;
            while g >= r2 {
                f /= RADIX;
                c2 /= RADIX;
                g /= RADIX;
                r2 *= RADIX;
            }
            if c2 + r2 >= FACTOR * s {
                continue;
            }
            d[i] *= f;
            changed = true;
            // row i / f, column i * f
            for x in &mut a[i * n..(i + 1) * n] {
                *x /= f;
            }
            for j in 0..n {
                a[j * n + i] *= f;
            }
        }
        if !changed {
            break;
        }
    }
    d
}

/// `engine._discretize`: the zero-order-hold step diagonalized, q+ = lam q + beta F,
/// lam = exp(s k), beta = (lam - 1) / s (V^-1 b), w = Re(cw V . q), p = Re(cp V . q) + dp F.
/// The eigenvectors' order and scaling differ from LAPACK's; the step's products don't. With a
/// vertical answer (`bv` / `cv`) its drive and the bridge's vertical displacement in the same
/// eigenbasis (`body::Vertical`, as `engine.simulate` builds them); with channels their output
/// rows too (`body::Channels`, as `directivity.channels`).
pub fn discretize(ss: &StateSpace, k: f64) -> Result<Body, String> {
    let n = ss.dim;
    // A = D B D^-1: B's eigenvectors U give A's as D U, so V^-1 b = U^-1 (D^-1 b), cw V = (cw D) U
    let mut ab = ss.a.clone();
    let d = balance(&mut ab, n);
    let a = Mat::<f64>::from_fn(n, n, |i, j| ab[i * n + j]);
    let evd = a
        .eigen()
        .map_err(|e| format!("body: the eigendecomposition failed ({e:?})"))?;
    let (u, s) = (evd.U(), evd.S().column_vector());
    let cw_d: Vec<f64> = ss.cw.iter().zip(&d).map(|(c, d)| c * d).collect();
    let cp_d: Vec<f64> = ss.cp.iter().zip(&d).map(|(c, d)| c * d).collect();
    let chan_d: Vec<Vec<f64>> = ss
        .channels
        .iter()
        .map(|(c, _)| c.iter().zip(&d).map(|(c, d)| c * d).collect())
        .collect();
    let mut chan = Channels {
        cp_re: vec![0.0; chan_d.len() * n],
        cp_im: vec![0.0; chan_d.len() * n],
        dp: ss.channels.iter().map(|(_, dp)| *dp).collect(),
    };
    let lu = u.partial_piv_lu();
    let rhs = Mat::<c64>::from_fn(n, 1, |i, _| c64::new(ss.b[i] / d[i], 0.0));
    let x = lu.solve(&rhs);
    let vert = !ss.bv.is_empty();
    let (xv, cv_d) = if vert {
        let rhs = Mat::<c64>::from_fn(n, 1, |i, _| c64::new(ss.bv[i] / d[i], 0.0));
        let cv_d: Vec<f64> = ss.cv.iter().zip(&d).map(|(c, d)| c * d).collect();
        (Some(lu.solve(&rhs)), cv_d)
    } else {
        (None, Vec::new())
    };
    let mut v = StepVertical {
        beta_re: Vec::new(),
        beta_im: Vec::new(),
        cw_re: Vec::new(),
        cw_im: Vec::new(),
        y_hh: 0.0,
        y_hv: 0.0,
        y_vh: 0.0,
        y_vv: 0.0,
    };
    let mut body = Body {
        lam_re: Vec::with_capacity(n),
        lam_im: Vec::with_capacity(n),
        beta_re: Vec::with_capacity(n),
        beta_im: Vec::with_capacity(n),
        cw_re: Vec::with_capacity(n),
        cw_im: Vec::with_capacity(n),
        cp_re: Vec::with_capacity(n),
        cp_im: Vec::with_capacity(n),
        dp: ss.dp,
        y0: 0.0,
        vertical: None,
        channels: None,
    };
    let mut y0 = 0.0;
    for j in 0..n {
        let ev = s[j];
        if ev.re >= 0.0 {
            return Err(format!("body: an undamped or unstable pole ({ev})"));
        }
        let lam = (ev * k).exp();
        let beta = (lam - c64::new(1.0, 0.0)) / ev * x[(j, 0)];
        let (mut cw, mut cp) = (c64::new(0.0, 0.0), c64::new(0.0, 0.0));
        for i in 0..n {
            let v = u[(i, j)];
            if cw_d[i] != 0.0 {
                cw += v * cw_d[i];
            }
            if cp_d[i] != 0.0 {
                cp += v * cp_d[i];
            }
        }
        y0 += (cw * beta).re;
        for (c, row) in chan_d.iter().enumerate() {
            let mut cc = c64::new(0.0, 0.0);
            for (i, &r) in row.iter().enumerate() {
                if r != 0.0 {
                    cc += u[(i, j)] * r;
                }
            }
            chan.cp_re[c * n + j] = cc.re;
            chan.cp_im[c * n + j] = cc.im;
        }
        if let Some(xv) = &xv {
            let beta_v = (lam - c64::new(1.0, 0.0)) / ev * xv[(j, 0)];
            let mut cwv = c64::new(0.0, 0.0);
            for (i, &c) in cv_d.iter().enumerate() {
                if c != 0.0 {
                    cwv += u[(i, j)] * c;
                }
            }
            v.y_hv += (cw * beta_v).re;
            v.y_vh += (cwv * beta).re;
            v.y_vv += (cwv * beta_v).re;
            v.beta_re.push(beta_v.re);
            v.beta_im.push(beta_v.im);
            v.cw_re.push(cwv.re);
            v.cw_im.push(cwv.im);
        }
        body.lam_re.push(lam.re);
        body.lam_im.push(lam.im);
        body.beta_re.push(beta.re);
        body.beta_im.push(beta.im);
        body.cw_re.push(cw.re);
        body.cw_im.push(cw.im);
        body.cp_re.push(cp.re);
        body.cp_im.push(cp.im);
    }
    body.y0 = y0;
    if vert {
        v.y_hh = y0;
        body.vertical = Some(v);
    }
    if !chan.dp.is_empty() {
        body.channels = Some(chan);
    }
    Ok(body)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn mode(f: f64, q: f64, m: f64, a: f64) -> Mode {
        Mode {
            name: format!("{f}"),
            f_hz: f,
            q,
            mass_kg: m,
            area_m2: a,
        }
    }

    /// The bridge top's admittance from the step: Y(z) = sum cw_j beta_j / (z - lam_j) is the
    /// displacement per held force; at low frequency and one mode it is the mode's compliance.
    #[test]
    fn a_single_direct_mode_has_its_static_compliance() {
        let (f, m) = (300.0, 0.1);
        let spec = BodySpec {
            modes: vec![mode(f, 30.0, m, 1e-3)],
            bridge: None,
            vertical: None,
            mute: None,
            distance_m: 1.0,
            leans: Vec::new(),
            leans2: Vec::new(),
        };
        let k = 1.0 / 96_000.0;
        let body = spec.step(k).expect("step");
        assert_eq!(body.modes(), 2);
        // DC: z = 1, Y = sum cw beta / (1 - lam) = 1 / (m w^2)
        let mut y = c64::new(0.0, 0.0);
        for j in 0..2 {
            let cw = c64::new(body.cw_re[j], body.cw_im[j]);
            let beta = c64::new(body.beta_re[j], body.beta_im[j]);
            let lam = c64::new(body.lam_re[j], body.lam_im[j]);
            y += cw * beta / (c64::new(1.0, 0.0) - lam);
        }
        let w = 2.0 * std::f64::consts::PI * f;
        let want = 1.0 / (m * w * w);
        assert!(
            (y.re - want).abs() < 1e-9 * want && y.im.abs() < 1e-9 * want,
            "{y} vs {want}"
        );
    }

    #[test]
    fn the_constructions_have_their_states_and_the_mute_adds_two() {
        let modes = vec![mode(280.0, 15.0, 0.08, 4e-3), mode(540.0, 25.0, 0.12, 3e-3)];
        let vt = Vertical {
            gains: vec![0.5, 1.2],
            bounce_kg: 2e-3,
            bounce_hz: 4800.0,
            bounce_q: 20.0,
        };
        let br = Bridge {
            mass_kg: 2e-3,
            f_hz: 3000.0,
            q: 5.0,
        };
        let mut spec = BodySpec {
            modes,
            bridge: Some(br),
            vertical: Some(vt),
            mute: Some(Mute {
                mass_kg: 2e-3,
                f_hz: Some(2800.0),
                q: 6.0,
            }),
            distance_m: 1.0,
            leans: Vec::new(),
            leans2: Vec::new(),
        };
        spec.check().expect("valid");
        let ss = spec.state_space();
        assert_eq!(ss.dim, 2 * 2 + 2 + 2 + 2);
        assert_eq!(ss.bv.len(), ss.dim);
        let body = spec.step(1.0 / 96_000.0).expect("step");
        assert_eq!(body.modes(), ss.dim);
        assert!(body.y0 > 0.0, "a passive top yields to a held force");
        spec.mute = Some(Mute {
            mass_kg: 2e-3,
            f_hz: None,
            q: 2.0,
        });
        assert_eq!(spec.state_space().dim, 8);
        spec.vertical.as_mut().unwrap().gains.pop();
        assert!(spec.check().is_err());
    }

    /// Toward u0 the channels are the body's own output: W + Z is the sound's row in the step's
    /// eigenbasis (the construction, the vertical answer and the mute all linear in the areas).
    #[test]
    fn toward_u0_the_channels_are_the_bodys_own_sound() {
        let modes = vec![
            mode(280.0, 15.0, 0.08, 4e-3),
            mode(540.0, 25.0, 0.12, -3e-3),
            mode(1900.0, 40.0, 0.05, 1e-3),
        ];
        for bridge in [
            None,
            Some(Bridge {
                mass_kg: 2e-3,
                f_hz: 3000.0,
                q: 5.0,
            }),
        ] {
            let mut spec = BodySpec {
                modes: modes.clone(),
                bridge,
                vertical: Some(Vertical {
                    gains: vec![0.5, 1.2, 0.8],
                    bounce_kg: 2e-3,
                    bounce_hz: 4800.0,
                    bounce_q: 20.0,
                }),
                mute: Some(Mute {
                    mass_kg: 2e-3,
                    f_hz: Some(2800.0),
                    q: 6.0,
                }),
                distance_m: 1.0,
                leans: vec![
                    [1e-3, -2e-3, 3e-3],
                    [-1e-3, 0.5e-3, 2e-3],
                    [0.0, 1e-3, -1e-3],
                ],
                leans2: Vec::new(),
            };
            let four = toward_u0(&spec, 4);
            // nine: toward u0 (Y2(u0) = R's 1) W + Z + R is still the body's own sound, and the
            // first-order rows X, Y, Z are the four's
            spec.leans2 = vec![
                [0.5e-3, -1e-3, 2e-3, 0.3e-3, -0.7e-3],
                [-0.2e-3, 0.4e-3, -1.5e-3, 1e-3, 0.1e-3],
                [1e-3, 0.0, 0.6e-3, -0.4e-3, 0.9e-3],
            ];
            let nine = toward_u0(&spec, 9);
            let n = four.modes();
            let (c4, c9) = (four.channels.unwrap(), nine.channels.unwrap());
            for c in 1..4 {
                for j in 0..n {
                    assert_eq!(c4.cp_re[c * n + j], c9.cp_re[c * n + j]);
                    assert_eq!(c4.cp_im[c * n + j], c9.cp_im[c * n + j]);
                }
                assert_eq!(c4.dp[c], c9.dp[c]);
            }
            // order 2 without order 1 is refused; one per mode
            spec.leans2.pop();
            assert!(spec.check().is_err(), "one order-2 lean per mode");
            spec.leans2 = vec![[0.0; 5]; 3];
            spec.leans.clear();
            assert!(spec.check().is_err(), "order 2 beside order 1 only");
            spec.leans2.clear();
            // no leans, no channels
            assert!(spec.step(1.0 / 96_000.0).unwrap().channels.is_none());
            spec.leans = vec![[0.0; 3]; 2];
            assert!(spec.check().is_err(), "one lean per mode");
        }
    }

    /// The body's step with its channels, checked: toward u0 (W + Z, + R with nine) they are
    /// the body's own sound row.
    fn toward_u0(spec: &BodySpec, rows: usize) -> Body {
        spec.check().expect("valid");
        let body = spec.step(1.0 / 96_000.0).expect("step");
        let ch = body.channels.as_ref().expect("the channels");
        body.check().expect("sizes");
        let n = body.modes();
        assert_eq!(ch.dp.len(), rows);
        let y0 = order2(U0);
        let weight = |c: usize| match c {
            0 => 1.0,
            1..=3 => U0[c - 1],
            _ => y0[c - 4],
        };
        let scale = body
            .cp_re
            .iter()
            .chain(&body.cp_im)
            .fold(0.0f64, |a, x| a.max(x.abs()));
        for j in 0..n {
            for (re, own) in [(true, body.cp_re[j]), (false, body.cp_im[j])] {
                let part = if re { &ch.cp_re } else { &ch.cp_im };
                let toward: f64 = (0..rows).map(|c| weight(c) * part[c * n + j]).sum();
                assert!((toward - own).abs() <= 1e-9 * scale, "{toward} vs {own}");
            }
        }
        let dp: f64 = (0..rows).map(|c| weight(c) * ch.dp[c]).sum();
        assert!((dp - body.dp).abs() <= 1e-12 * body.dp.abs().max(1e-30));
        body
    }

    /// The order-2 functions: SN3D (each's mean square over the sphere 1 / 5, mutually
    /// orthogonal), the addition theorem's sum of squares 1 at every direction.
    #[test]
    fn the_order2_functions_are_sn3d() {
        let (nt, np) = (60, 120);
        let mut gram = [[0.0f64; 5]; 5];
        let mut wsum = 0.0;
        for i in 0..nt {
            let th = std::f64::consts::PI * (i as f64 + 0.5) / nt as f64;
            for k in 0..np {
                let ph = 2.0 * std::f64::consts::PI * k as f64 / np as f64;
                let u = [th.sin() * ph.cos(), th.sin() * ph.sin(), th.cos()];
                let y = order2(u);
                let w = th.sin();
                wsum += w;
                for a in 0..5 {
                    for b in 0..5 {
                        gram[a][b] += w * y[a] * y[b];
                    }
                }
                assert!((y.iter().map(|v| v * v).sum::<f64>() - 1.0).abs() < 1e-12);
            }
        }
        for (a, row) in gram.iter().enumerate() {
            for (b, g) in row.iter().enumerate() {
                let want = if a == b { 0.2 } else { 0.0 };
                assert!((g / wsum - want).abs() < 2e-3, "{a} {b}: {}", g / wsum);
            }
        }
    }
}
