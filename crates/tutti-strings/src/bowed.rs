//! The violin family's time loop: the port of `tutti/strings/violin/engine.py`'s `simulate` (its
//! docstring has the physics). `tutti/strings/violin/engine_rust.py` builds [`Model`] from the
//! same grids, body and contacts as the Python reference and passes the per-sample controls;
//! every branch of the reference is here (the point bow and the ribbon, hair springs and hair
//! waves, the thermal laws, the rosin's fluctuation, torsion, stopping fingers with their pulp,
//! plucking fingers, the second polarization, the stick's modes, the hairs landing one by one,
//! the state-scaling study, the bow's bounce).
//!
//! Sums follow numpy's order where numpy sums (pairwise, `np_sum`) and the arithmetic keeps the
//! reference's association; the dot products numpy hands to BLAS can't be matched bit for bit,
//! so the two engines agree to rounding, not exactly (the tests' tolerance).

use serde::Deserialize;

/// A CSR matrix (scipy's layout).
#[derive(Deserialize)]
pub struct Csr {
    pub indptr: Vec<usize>,
    pub indices: Vec<usize>,
    pub data: Vec<f64>,
}

impl Csr {
    /// y += A x, row by row as scipy's `csr_matvec` (the row's sum starts from y).
    fn matvec_add(&self, x: &[f64], y: &mut [f64]) {
        for (yr, w) in y.iter_mut().zip(self.indptr.windows(2)) {
            let mut s = *yr;
            for jj in w[0]..w[1] {
                s += self.data[jj] * x[self.indices[jj]];
            }
            *yr = s;
        }
    }

    /// The operator by diagonals, when it is square with at most `max_diags` of them and no
    /// repeated entry (else None: the CSR loop stays).
    fn band(&self, max_diags: usize) -> Option<Band> {
        let n = self.indptr.len() - 1;
        let mut offs: Vec<isize> = Vec::new();
        for (r, w) in self.indptr.windows(2).enumerate() {
            for &c in &self.indices[w[0]..w[1]] {
                if c >= n {
                    return None;
                }
                let o = c as isize - r as isize;
                if !offs.contains(&o) {
                    if offs.len() == max_diags {
                        return None;
                    }
                    offs.push(o);
                }
            }
        }
        offs.sort_unstable();
        let mut diag = vec![vec![0.0; n]; offs.len()];
        let mut seen = vec![vec![false; n]; offs.len()];
        for (r, w) in self.indptr.windows(2).enumerate() {
            let mut last: Option<usize> = None;
            for jj in w[0]..w[1] {
                let c = self.indices[jj];
                // the row's columns ascending, as scipy's sorted indices: the sums' order
                if last.is_some_and(|l| c <= l) {
                    return None;
                }
                last = Some(c);
                let k = offs.binary_search(&(c as isize - r as isize)).ok()?;
                if seen[k][r] {
                    return None;
                }
                seen[k][r] = true;
                diag[k][r] = self.data[jj];
            }
        }
        Some(Band { offs, diag })
    }
}

/// A square operator by its diagonals (ascending offsets). `matvec_add` adds each row's terms
/// in ascending column order, as the CSR loop does, so the sums are the same; an absent entry
/// is 0.0 and adds 0 x, which leaves the row's sum as it was. It runs over whole diagonals,
/// so it vectorizes.
pub struct Band {
    offs: Vec<isize>,
    diag: Vec<Vec<f64>>,
}

impl Band {
    fn matvec_add(&self, x: &[f64], y: &mut [f64]) {
        let n = y.len() as isize;
        for (&o, d) in self.offs.iter().zip(&self.diag) {
            // rows r with r + o in [0, n)
            let lo = (-o).max(0);
            let hi = (n - o).min(n);
            if hi <= lo {
                continue;
            }
            let (lo, hi) = (lo as usize, hi as usize);
            let xs = &x[(lo as isize + o) as usize..(hi as isize + o) as usize];
            for ((yr, dr), xr) in y[lo..hi].iter_mut().zip(&d[lo..hi]).zip(xs) {
                *yr += dr * xr;
            }
        }
    }
}

/// An operator as the loop applies it: by diagonals where it is banded, else CSR.
enum Op<'a> {
    Band(Band),
    Csr(&'a Csr),
}

impl<'a> Op<'a> {
    fn of(m: &'a Csr) -> Self {
        m.band(9).map_or(Op::Csr(m), Op::Band)
    }

    fn matvec_add(&self, x: &[f64], y: &mut [f64]) {
        match self {
            Op::Band(b) => b.matvec_add(x, y),
            Op::Csr(m) => m.matvec_add(x, y),
        }
    }
}

/// A string's (or a torsion's) grid geometry: intervals and spacing.
#[derive(Deserialize, Clone, Copy)]
pub struct Geo {
    pub n: usize,
    pub h: f64,
}

/// A block of grids stepped together: offsets of each grid's block in the state vector, the
/// operators onto that layout, each grid's geometry and force gain `b`.
#[derive(Deserialize)]
pub struct Grids {
    pub off: Vec<usize>,
    pub a1: Csr,
    pub a0: Csr,
    pub geo: Vec<Geo>,
    pub b: Vec<f64>,
}

#[derive(Deserialize)]
pub struct Friction {
    pub mu_s: f64,
    pub mu_d: f64,
    pub v0: f64,
}

#[derive(Deserialize)]
pub struct FingerSpec {
    pub k: f64,
    pub r: f64,
    pub width: f64,
    pub clamp_from: f64,
    pub pulp_r: f64,
    pub pulp_offset: f64,
    pub pulp_width: f64,
}

/// The thermal law mu(T): `kind` "softplus" (W03's family: "w03", "w03_s08", "g04") or "steady".
#[derive(Deserialize)]
pub struct Law {
    pub kind: String,
    pub mu_d: f64,
    pub d_mu: f64,
    #[serde(default)]
    pub fall_k: f64,
    #[serde(default)]
    pub knee: f64,
    #[serde(default)]
    pub norm: f64,
    #[serde(default)]
    pub scale: f64,
}

impl Law {
    fn mu(&self, t_k: f64) -> f64 {
        if self.kind == "steady" {
            let theta = t_k / self.scale;
            let b = theta - self.d_mu - self.mu_d;
            return 0.5 * (-b + (b * b + 4.0 * theta * self.mu_d).sqrt());
        }
        let x = (1.0 - t_k / self.fall_k) / self.knee;
        let sp = if x > 0.0 {
            x + (-x).exp().ln_1p()
        } else {
            x.exp().ln_1p()
        };
        self.mu_d + self.d_mu * self.knee * sp / self.norm
    }
}

#[derive(Deserialize)]
pub struct Thermal {
    pub e: Vec<f64>,
    pub w: Vec<f64>,
    pub k_per: f64,
    pub law: Law,
}

#[derive(Deserialize)]
pub struct HairWaves {
    pub z: f64,
    pub delays: [usize; 2],
    pub loss_a: f64,
}

/// The ribbon bow (`BowModel`); `hair_k` None for rigid hair; `flight_cool` None for inf.
#[derive(Deserialize)]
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

#[derive(Deserialize)]
pub struct Pluck {
    pub k: f64,
    pub r: f64,
    pub width: f64,
    pub slip_n: usize,
    /// the samples into the slipping phase after which the string leaves the pad (the grip
    /// left then falls at once; `Pluck.snap`); `slip_n` when the fade runs out
    pub snap_n: usize,
    pub cos_a: f64,
    pub sin_a: f64,
}

/// The stick's modes: each an `iirpeak` biquad (b, a), and the gain per newton.
#[derive(Deserialize)]
pub struct Stick {
    pub b: Vec<[f64; 3]>,
    pub a: Vec<[f64; 3]>,
    pub gain: f64,
}

/// The bow's bounce (`engine.Bounce`): the stick's mass at the contact on the hair's transverse
/// spring `k` and loss `r`, the hand's damper as `a` (half a step's worth, k D / 2 M), the
/// contact's width, and each string's tension and length (its static yield under the bow).
#[derive(Deserialize)]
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
#[derive(Deserialize)]
pub struct Hand {
    pub mass: f64,
    pub k: f64,
    pub r: f64,
}

/// The body's exact diagonal step (complex parts split) and the bridge's ends.
#[derive(Deserialize)]
pub struct Body {
    pub lam_re: Vec<f64>,
    pub lam_im: Vec<f64>,
    pub beta_re: Vec<f64>,
    pub beta_im: Vec<f64>,
    pub cw_re: Vec<f64>,
    pub cw_im: Vec<f64>,
    pub cp_re: Vec<f64>,
    pub cp_im: Vec<f64>,
    pub dp: f64,
    pub y0: f64,
}

#[derive(Deserialize)]
pub struct Model {
    pub k: f64,
    /// strings (their horizontal polarization)
    pub nh: usize,
    /// the second polarization's coupling (None: one polarization)
    pub vertical: Option<f64>,
    /// the strings' grids (with the vertical twins: 2 nh of them)
    pub strings: Grids,
    pub torsion: Option<Grids>,
    pub t_h: Vec<f64>,
    pub body: Body,
    pub friction: Friction,
    pub fingers: Vec<FingerSpec>,
    pub bow_width: f64,
    pub bow: Option<BowModel>,
    pub pluck: Option<Pluck>,
    pub stick: Option<Stick>,
    #[serde(default)]
    pub bounce: Option<Bounce>,
    #[serde(default)]
    pub hand: Option<Hand>,
    pub probes: Vec<usize>,
    /// (sample, string, factor)
    pub scales: Vec<(usize, usize, f64)>,
    pub nf: usize,
    pub nr: usize,
    pub npk: usize,
}

impl Model {
    pub fn check(&self) -> Result<(), String> {
        let ns = if self.vertical.is_some() {
            2 * self.nh
        } else {
            self.nh
        };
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
        let b = &self.body;
        let m = b.lam_re.len();
        if [
            &b.lam_im, &b.beta_re, &b.beta_im, &b.cw_re, &b.cw_im, &b.cp_re, &b.cp_im,
        ]
        .iter()
        .any(|v| v.len() != m)
        {
            return Err("bowed: the body's parts differ in size".into());
        }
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

pub struct Outputs {
    pub radiated: Vec<f64>,
    pub bridge: Vec<f64>,
    pub slip: Vec<f64>,
    pub bow: Vec<f64>,
    pub probe: Vec<f64>,
    pub temperature: Vec<f64>,
    pub hair: Vec<f64>,
    pub stick: Vec<f64>,
    pub pluck: Vec<f64>,
    pub releases: Vec<i64>,
    /// the hair's normal force per string (the bow's bounce)
    pub normal: Vec<f64>,
}

/// numpy's sum of a contiguous float64 array (its pairwise summation, 8 accumulators per block of
/// up to 128, halves above), plus the reduction's initial 0.
pub fn np_sum(a: &[f64]) -> f64 {
    0.0 + pairwise(a)
}

fn pairwise(a: &[f64]) -> f64 {
    let n = a.len();
    if n < 8 {
        let mut res = -0.0;
        for &x in a {
            res += x;
        }
        res
    } else if n <= 128 {
        let mut r = [a[0], a[1], a[2], a[3], a[4], a[5], a[6], a[7]];
        let end = n - n % 8;
        let mut i = 8;
        while i < end {
            for (k, rk) in r.iter_mut().enumerate() {
                *rk += a[i + k];
            }
            i += 8;
        }
        let mut res = ((r[0] + r[1]) + (r[2] + r[3])) + ((r[4] + r[5]) + (r[6] + r[7]));
        while i < n {
            res += a[i];
            i += 1;
        }
        res
    } else {
        let mut n2 = n / 2;
        n2 -= n2 % 8;
        pairwise(&a[..n2]) + pairwise(&a[n2..])
    }
}

/// The body's free step: q <- lam q, and Re(cw . q) (four lanes, so it vectorizes; the
/// reference's BLAS sums in its own order too).
fn body_rotate(
    lr: &[f64],
    li: &[f64],
    cr: &[f64],
    ci: &[f64],
    qr: &mut [f64],
    qi: &mut [f64],
) -> f64 {
    let n = qr.len();
    let (lr, li, cr, ci, qi) = (&lr[..n], &li[..n], &cr[..n], &ci[..n], &mut qi[..n]);
    let mut acc = [0.0f64; 4];
    let full = n - n % 4;
    for j in (0..full).step_by(4) {
        for (l, a) in acc.iter_mut().enumerate() {
            let b = j + l;
            let (re, im) = (qr[b], qi[b]);
            let r = re * lr[b] - im * li[b];
            let m = re * li[b] + im * lr[b];
            qr[b] = r;
            qi[b] = m;
            *a += cr[b] * r - ci[b] * m;
        }
    }
    for b in full..n {
        let (re, im) = (qr[b], qi[b]);
        let r = re * lr[b] - im * li[b];
        let m = re * li[b] + im * lr[b];
        qr[b] = r;
        qi[b] = m;
        acc[0] += cr[b] * r - ci[b] * m;
    }
    (acc[0] + acc[1]) + (acc[2] + acc[3])
}

/// The bridge force's push on the modes, q += beta f, and Re(cp . q) (four lanes).
fn body_push(
    br: &[f64],
    bi: &[f64],
    cr: &[f64],
    ci: &[f64],
    f: f64,
    qr: &mut [f64],
    qi: &mut [f64],
) -> f64 {
    let n = qr.len();
    let (br, bi, cr, ci, qi) = (&br[..n], &bi[..n], &cr[..n], &ci[..n], &mut qi[..n]);
    let mut acc = [0.0f64; 4];
    let full = n - n % 4;
    for j in (0..full).step_by(4) {
        for (l, a) in acc.iter_mut().enumerate() {
            let b = j + l;
            qr[b] += br[b] * f;
            qi[b] += bi[b] * f;
            *a += cr[b] * qr[b] - ci[b] * qi[b];
        }
    }
    for b in full..n {
        qr[b] += br[b] * f;
        qi[b] += bi[b] * f;
        acc[0] += cr[b] * qr[b] - ci[b] * qi[b];
    }
    (acc[0] + acc[1]) + (acc[2] + acc[3])
}

fn dot(a: &[f64], b: &[f64]) -> f64 {
    let mut s = 0.0;
    for (x, y) in a.iter().zip(b) {
        s += x * y;
    }
    s
}

fn smooth(x: f64) -> f64 {
    if x <= 0.0 {
        0.0
    } else if x >= 1.0 {
        1.0
    } else {
        x * x * (3.0 - 2.0 * x)
    }
}

/// A spreading vector cached for its position: nodes [i0, i1) of its grid's interior.
#[derive(Clone)]
struct Contact {
    x: f64,
    i0: usize,
    i1: usize,
    j: Vec<f64>,
    jj: f64,
}

impl Contact {
    fn new() -> Self {
        Contact {
            x: -1.0,
            i0: 0,
            i1: 0,
            j: Vec::new(),
            jj: 0.0,
        }
    }
}

/// `fd.Grid.spread`: a raised cosine of `width_m` at `x_m` on the interior nodes, h sum = 1.
fn spread(g: Geo, x_m: f64, width_m: f64) -> Vec<f64> {
    let half = (0.5 * width_m).max(1.01 * g.h);
    let mut j: Vec<f64> = (1..g.n)
        .map(|i| {
            let d = ((i as f64) * g.h - x_m).abs() / half;
            if d < 1.0 {
                0.5 + 0.5 * (std::f64::consts::PI * d).cos()
            } else {
                0.0
            }
        })
        .collect();
    let s = np_sum(&j) * g.h;
    if s > 0.0 {
        for v in &mut j {
            *v /= s;
        }
    }
    j
}

/// `engine._place`: the contact moved to `x_m` unless it is within `tol_m` of it already.
fn place(c: &mut Contact, g: Geo, x_m: f64, width_m: f64, tol_m: f64) {
    if (x_m - c.x).abs() < tol_m {
        return;
    }
    let j = spread(g, x_m, width_m);
    let i0 = j.iter().position(|&v| v != 0.0).unwrap_or(0);
    let i1 = j.iter().rposition(|&v| v != 0.0).map_or(0, |p| p + 1);
    let sq: Vec<f64> = j[i0..i1].iter().map(|v| v * v).collect();
    *c = Contact {
        x: x_m,
        i0,
        i1,
        jj: np_sum(&sq) * g.h,
        j: j[i0..i1].to_vec(),
    };
}

fn fresh(g: Geo, x_m: f64, width_m: f64) -> Contact {
    let mut c = Contact::new();
    place(&mut c, g, x_m, width_m, 0.0);
    c
}

/// `engine.friction_force`: the rosin curve's force with stick and the slipping branch's
/// hysteresis; dv = dv_free + c F. Returns (F, dv, stuck).
fn friction_force(
    dv_free: f64,
    c: f64,
    fn_: f64,
    fr: &Friction,
    prev_dv: f64,
    stuck: bool,
) -> (f64, f64, bool) {
    if fn_ <= 0.0 {
        return (0.0, dv_free, false);
    }
    let f_stick = -dv_free / c;
    let can_stick = f_stick.abs() <= fr.mu_s * fn_;
    if stuck && can_stick {
        return (f_stick, 0.0, true);
    }
    // roots per side (+1 at 0, -1 at 1), in the reference's order
    let mut roots: [Vec<f64>; 2] = [Vec::new(), Vec::new()];
    let a = c * fn_;
    for (idx, side) in [1.0f64, -1.0].into_iter().enumerate() {
        let s = side * dv_free - a * fr.mu_d;
        let bq = fr.v0 - s;
        let cq = -s * fr.v0 + a * (fr.mu_s - fr.mu_d) * fr.v0;
        let disc = bq * bq - 4.0 * cq;
        if disc < 0.0 {
            continue;
        }
        let sq = disc.sqrt();
        for y in [(-bq + sq) / 2.0, (-bq - sq) / 2.0] {
            if y > 0.0 {
                roots[idx].push(y);
            }
        }
    }
    let at = |side: f64| if side > 0.0 { 0 } else { 1 };
    if !stuck {
        let side = if prev_dv > 0.0 { 1.0 } else { -1.0 };
        let rs = &roots[at(side)];
        if !rs.is_empty() {
            // the first of the nearest (Python's min keeps the first)
            let mut y = rs[0];
            for &r in &rs[1..] {
                if (r - side * prev_dv).abs() < (y - side * prev_dv).abs() {
                    y = r;
                }
            }
            let dv = side * y;
            return ((dv - dv_free) / c, dv, false);
        }
    }
    if can_stick {
        return (f_stick, 0.0, true);
    }
    let mut side = if dv_free > 0.0 { 1.0 } else { -1.0 };
    if roots[at(side)].is_empty() {
        side = -side;
    }
    if roots[at(side)].is_empty() {
        let f = -(fr.mu_s * fn_).copysign(dv_free);
        return (f, dv_free + c * f, false);
    }
    // Python's max keeps the first of equals
    let rs = &roots[at(side)];
    let mut y = rs[0];
    for &r in &rs[1..] {
        if r > y {
            y = r;
        }
    }
    let dv = side * y;
    ((dv - dv_free) / c, dv, false)
}

/// `thermal.coulomb`: Coulomb's friction at mu. Returns (F, dv, stuck).
fn coulomb(dv_free: f64, c: f64, fn_: f64, mu: f64) -> (f64, f64, bool) {
    let lim = mu * fn_;
    if dv_free.abs() <= c * lim {
        return (-dv_free / c, 0.0, true);
    }
    let f = -lim.copysign(dv_free);
    (f, dv_free + c * f, false)
}

/// One string's contact points across the ribbon (`engine._Points`).
struct Points {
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
        self.c = offsets.iter().map(|o| fresh(g, x_m + o, 0.0)).collect();
        self.ct = match gt {
            Some(gt) => offsets.iter().map(|o| fresh(gt, x_m + o, 0.0)).collect(),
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

/// `engine.simulate`'s loop.
pub fn run(m: &Model, ctl: &Controls, n: usize) -> Outputs {
    let k = m.k;
    let k2 = 2.0 * k;
    let nh = m.nh;
    let vert = m.vertical.is_some();
    let sg = &m.strings;
    let (op_a1, op_a0) = (Op::of(&sg.a1), Op::of(&sg.a0));
    let op_t = m.torsion.as_ref().map(|t| (Op::of(&t.a1), Op::of(&t.a0)));
    let ns = sg.geo.len();
    let zoff = &sg.off;
    let nz = zoff[ns];
    let (hk, bk): (Vec<f64>, &Vec<f64>) = (sg.geo.iter().map(|g| g.h).collect(), &sg.b);
    let mut z = vec![0.0; nz];
    let mut zp = vec![0.0; nz];
    let mut zn = vec![0.0; nz];
    let body = &m.body;
    let nb = body.lam_re.len();
    let mut q_re = vec![0.0; nb];
    let mut q_im = vec![0.0; nb];
    let nf = m.nf;
    let mut bowc: Vec<Contact> = vec![Contact::new(); nh];
    let mut fing: Vec<Contact> = vec![Contact::new(); nf];
    let mut pulp: Vec<Contact> = vec![Contact::new(); nf];
    let mut fing_string = vec![-1i64; nf];
    let mut stuck = vec![true; nh];
    let mut prev_dv = vec![0.0; nh];
    let mut o = Outputs {
        radiated: vec![0.0; n],
        bridge: vec![0.0; n],
        slip: vec![0.0; n * nh],
        bow: vec![0.0; n * nh],
        probe: vec![0.0; n * m.probes.len()],
        temperature: Vec::new(),
        hair: Vec::new(),
        stick: Vec::new(),
        pluck: Vec::new(),
        releases: Vec::new(),
        normal: Vec::new(),
    };
    // the bow's bounce: per string its contact on the vertical twin, the stick's place and speed
    let bnc = m.bounce.as_ref();
    let mut bn_c: Vec<Contact> = vec![Contact::new(); nh];
    let mut bn_on = vec![false; nh];
    let mut bn_y = vec![0.0; nh];
    let mut bn_v = vec![0.0; nh];
    if bnc.is_some() {
        o.normal = vec![0.0; n * nh];
    }
    // the bow's inertia: its own speed, the plan's lead on it
    let hand = m.hand.as_ref();
    let mut hd_v: f64 = if n > 0 { ctl.bow_v[0] } else { 0.0 };
    let mut hd_x: f64 = 0.0;
    // the stick's modes
    let st_on = m.stick.as_ref().is_some_and(|s| s.gain != 0.0);
    let mut st_x: Vec<[f64; 4]> = m
        .stick
        .as_ref()
        .map_or(Vec::new(), |s| vec![[0.0; 4]; s.b.len()]);
    let mut st_m: f64 = 0.0;
    if st_on {
        o.stick = vec![0.0; n];
    }
    let k_end: f64 = np_sum(&m.t_h);
    let cvec: Vec<f64> = (0..ns)
        .map(|s| {
            if s < nh {
                1.0
            } else {
                m.vertical.unwrap_or(1.0)
            }
        })
        .collect();
    let ct_h: Vec<f64> = cvec.iter().zip(&m.t_h).map(|(c, t)| c * t).collect();
    let k_end_c: f64 = {
        let p: Vec<f64> = cvec.iter().zip(&ct_h).map(|(c, t)| c * t).collect();
        np_sum(&p)
    };
    let y0 = body.y0;
    // torsion
    let tor = m.torsion.as_ref();
    let nt = tor.map_or(0, |t| t.off[ns]);
    let mut y_t = vec![0.0; nt];
    let mut yp_t = vec![0.0; nt];
    let mut yn_t = vec![0.0; nt];
    let mut tbow: Vec<Contact> = vec![Contact::new(); ns];
    let mut tfing: Vec<Contact> = vec![Contact::new(); nf];
    // the ribbon
    let bm = m.bow.as_ref();
    let mut pts: Vec<Points> = (0..nh).map(|_| Points::new()).collect();
    let thermal = bm.and_then(|b| b.thermal.as_ref());
    let hw = bm.and_then(|b| b.hair_waves.as_ref());
    let npl = thermal.map_or(0, |t| t.e.len());
    if thermal.is_some() {
        o.temperature = vec![0.0; n * nh];
    }
    if hw.is_some() {
        o.hair = vec![0.0; n * nh];
    }
    let (hw_a, hw_b) = hw.map_or((0.0, 1.0), |h| (h.loss_a, 1.0 - h.loss_a));
    // the flight's cooling factor per lag (None: no cooling; Some(None): gone)
    let flight: Option<Option<Vec<f64>>> = match (bm, thermal) {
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
    // plucking
    let npk = m.npk;
    let plucking = npk > 0;
    let mut pk: Vec<Contact> = vec![Contact::new(); npk];
    let mut pk_string = vec![-1i64; npk];
    let mut pk_state = vec![0u8; npk];
    let mut pk_slip = vec![0usize; npk];
    let mut pk_y = vec![0.0; npk];
    if plucking {
        o.pluck = vec![0.0; n * npk];
    }
    let pols: Vec<(usize, f64)> = match &m.pluck {
        Some(p) if vert => vec![(0, p.cos_a), (nh, p.sin_a)],
        _ => vec![(0, 1.0)],
    };
    let mut scales = m.scales.clone();
    scales.sort_by_key(|e| e.0); // a stable sort: the reference's order within a sample
    let mut si = 0;
    let nprobe = m.probes.len();
    let mut u1 = vec![0.0; ns];
    for i in 0..n {
        while si < scales.len() && scales[si].0 < i {
            si += 1;
        }
        while si < scales.len() && scales[si].0 == i {
            let (_, s0, f_) = scales[si];
            let ss: Vec<usize> = if vert { vec![s0, s0 + nh] } else { vec![s0] };
            for s_ in ss {
                for v in &mut z[zoff[s_] + 1..zoff[s_ + 1]] {
                    *v *= f_;
                }
                for v in &mut zp[zoff[s_] + 1..zoff[s_ + 1]] {
                    *v *= f_;
                }
                if let Some(t) = tor {
                    for v in &mut y_t[t.off[s_] + 1..t.off[s_ + 1]] {
                        *v *= f_;
                    }
                    for v in &mut yp_t[t.off[s_] + 1..t.off[s_ + 1]] {
                        *v *= f_;
                    }
                }
            }
            si += 1;
        }
        zn.fill(0.0);
        op_a1.matvec_add(&z, &mut zn);
        op_a0.matvec_add(&zp, &mut zn);
        if let Some((t1, t0)) = &op_t {
            yn_t.fill(0.0);
            t1.matvec_add(&y_t, &mut yn_t);
            t0.matvec_add(&yp_t, &mut yn_t);
        }
        // the bow on each string it touches
        let vb = if hand.is_some() { hd_v } else { ctl.bow_v[i] };
        for s in 0..nh {
            let mut fn_ = ctl.bow_f[i * nh + s];
            if let Some(bn) = bnc {
                if fn_ <= 0.0 {
                    bn_on[s] = false;
                } else {
                    // the hair's force on the vertical polarization: the normal force
                    place(
                        &mut bn_c[s],
                        sg.geo[s],
                        ctl.bow_x[i],
                        bn.width,
                        0.05 * hk[s],
                    );
                    let cb = &bn_c[s];
                    let (a, b) = (zoff[s + nh] + 1 + cb.i0, zoff[s + nh] + 1 + cb.i1);
                    let phi_free = hk[s] * dot(&cb.j, &zn[a..b]);
                    let phi_m = hk[s] * dot(&cb.j, &zp[a..b]);
                    // the string's static yield under the player's force
                    let mut xf = bn.length[s];
                    for mf in 0..nf {
                        if ctl.finger_string[i * nf + mf] == s as i64
                            && ctl.finger_press[i * nf + mf] > 0.5
                            && ctl.finger_x[i * nf + mf] < xf
                        {
                            xf = ctl.finger_x[i * nf + mf];
                        }
                    }
                    let xb = ctl.bow_x[i];
                    let y_s = if xb < xf {
                        fn_ * xb * (xf - xb) / (bn.tension[s] * xf)
                    } else {
                        0.0
                    };
                    if !bn_on[s] {
                        bn_y[s] = hk[s] * dot(&cb.j, &z[a..b]) - y_s;
                        bn_v[s] = 0.0;
                        bn_on[s] = true;
                    }
                    let gg = bk[s] * cb.jj;
                    let num = phi_free
                        + gg * (fn_
                            + bn.k * (bn_y[s] + y_s - phi_m / 2.0)
                            + bn.r * (bn_v[s] + phi_m / k2));
                    let phi_n = num / (1.0 + gg * bn.k / 2.0 + gg * bn.r / k2);
                    let mut nrm = if gg > 0.0 {
                        (phi_n - phi_free) / gg
                    } else {
                        fn_
                    };
                    if nrm > 0.0 {
                        let w = (phi_n - phi_free) / cb.jj;
                        for (x, jv) in (a..b).zip(&cb.j) {
                            zn[x] += w * jv;
                        }
                    } else {
                        nrm = 0.0;
                    }
                    bn_v[s] = ((1.0 - bn.a) * bn_v[s] + k * (fn_ - nrm) / bn.mass) / (1.0 + bn.a);
                    bn_y[s] += k * bn_v[s];
                    o.normal[i * nh + s] = nrm;
                    fn_ = nrm;
                }
            }
            if fn_ <= 0.0 {
                stuck[s] = false;
                prev_dv[s] = 0.0;
                if bm.is_some() {
                    let ps = &mut pts[s];
                    ps.lift();
                    match &flight {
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
                    if hw.is_some() {
                        ps.hair_reset();
                    }
                }
                continue;
            }
            if !ctl.noise.is_empty() {
                fn_ *= 1.0 + ctl.noise[i];
            }
            if st_on {
                fn_ *= (1.0 + st_m).max(0.0);
            }
            let zs0 = zoff[s] + 1;
            if let Some(b) = bm {
                let ps = &mut pts[s];
                let g = sg.geo[s];
                if (ctl.bow_x[i] - ps.x).abs() >= 0.05 * hk[s] {
                    let npt = if b.width <= 0.0 {
                        1
                    } else {
                        b.max_points.min((b.width / (2.0 * hk[s])) as usize + 1)
                    };
                    ps.place(
                        npt,
                        ctl.bow_x[i],
                        b.width,
                        g,
                        tor.map(|t| t.geo[s]),
                        npl,
                        hw.map(|h| h.delays),
                    );
                }
                let npt = ps.n;
                let mut m0 = 0;
                if !ctl.contact.is_empty() && ctl.contact[i] < 1.0 {
                    // npt - max(1, min(npt, round(contact npt))), Python's round to even
                    let on = (ctl.contact[i] * npt as f64).round_ties_even() as usize;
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
                    let a = zs0 + c_.i0;
                    let diff: Vec<f64> = (a..zs0 + c_.i1).map(|x| zn[x] - zp[x]).collect();
                    let mut v_free = hk[s] * dot(&c_.j, &diff) / k2;
                    let mut comp = bk[s] * c_.jj / k2 + c_hair;
                    if let Some(t) = tor {
                        let ct = &ps.ct[m_];
                        let ta = t.off[s] + 1 + ct.i0;
                        let dt: Vec<f64> = (ta..t.off[s] + 1 + ct.i1)
                            .map(|x| yn_t[x] - yp_t[x])
                            .collect();
                        v_free += t.geo[s].h * dot(&ct.j, &dt) / k2;
                        comp += t.b[s] * ct.jj / k2;
                    }
                    let mut v_in = 0.0;
                    let dvf = if hw.is_some() {
                        let p0 = ps.hpos[0];
                        let p1 = ps.hpos[1];
                        let hb0 = ps.hbuf[m_][0][p0];
                        let hb1 = ps.hbuf[m_][1][p1];
                        ps.hlp[m_][0] = hw_b * -hb0 + hw_a * ps.hlp[m_][0];
                        ps.hlp[m_][1] = hw_b * -hb1 + hw_a * ps.hlp[m_][1];
                        v_in = ps.hlp[m_][0] + ps.hlp[m_][1];
                        v_free - vb - v_in
                    } else {
                        v_free - vb - c_hair * ps.f_prev[m_]
                    };
                    let jitter = if ctl.rosin.is_empty() {
                        1.0
                    } else if b.rosin_slip_v > 0.0 {
                        let g_ = ((ps.prev_dv[m_].abs() / b.rosin_slip_v).powf(b.rosin_slip_exp))
                            .min(b.rosin_slip_cap);
                        (1.0 + ctl.rosin[i * m.nr + m_] * g_).max(0.05)
                    } else {
                        1.0 + ctl.rosin[i * m.nr + m_]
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
                            &m.friction,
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
                    let c_ = &ps.c[m_];
                    let g_f = bk[s] * f;
                    for (x, jv) in (zs0 + c_.i0..zs0 + c_.i1).zip(&c_.j) {
                        zn[x] += g_f * jv;
                    }
                    if let Some(t) = tor {
                        let ct = &ps.ct[m_];
                        let gt = t.b[s] * f;
                        for (x, jv) in (t.off[s] + 1 + ct.i0..t.off[s] + 1 + ct.i1).zip(&ct.j) {
                            yn_t[x] += gt * jv;
                        }
                    }
                    dv_sum += dv;
                    f_sum += f;
                }
                o.slip[i * nh + s] = dv_sum / n_on;
                o.bow[i * nh + s] = f_sum;
                if let Some(h) = hw {
                    o.hair[i * nh + s] = vh_sum / n_on;
                    ps.hpos[0] = (ps.hpos[0] + 1) % h.delays[0];
                    ps.hpos[1] = (ps.hpos[1] + 1) % h.delays[1];
                }
                if thermal.is_some() {
                    o.temperature[i * nh + s] = t_sum / n_on;
                }
                continue;
            }
            // the point bow
            let g = sg.geo[s];
            place(&mut bowc[s], g, ctl.bow_x[i], m.bow_width, 0.05 * hk[s]);
            let c_ = &bowc[s];
            let diff: Vec<f64> = (zs0 + c_.i0..zs0 + c_.i1).map(|x| zn[x] - zp[x]).collect();
            let mut v_free = hk[s] * dot(&c_.j, &diff) / k2;
            let mut comp = bk[s] * c_.jj / k2;
            if let Some(t) = tor {
                place(
                    &mut tbow[s],
                    t.geo[s],
                    ctl.bow_x[i],
                    m.bow_width,
                    0.05 * t.geo[s].h,
                );
                let ct = &tbow[s];
                let ta = t.off[s] + 1;
                let dt: Vec<f64> = (ta + ct.i0..ta + ct.i1)
                    .map(|x| yn_t[x] - yp_t[x])
                    .collect();
                v_free += t.geo[s].h * dot(&ct.j, &dt) / k2;
                comp += t.b[s] * ct.jj / k2;
            }
            let (f, dv, st) =
                friction_force(v_free - vb, comp, fn_, &m.friction, prev_dv[s], stuck[s]);
            stuck[s] = st;
            prev_dv[s] = dv;
            let g_f = bk[s] * f;
            for (x, jv) in (zs0 + c_.i0..zs0 + c_.i1).zip(&c_.j) {
                zn[x] += g_f * jv;
            }
            if let Some(t) = tor {
                let ct = &tbow[s];
                let gt = t.b[s] * f;
                let ta = t.off[s] + 1;
                for (x, jv) in (ta + ct.i0..ta + ct.i1).zip(&ct.j) {
                    yn_t[x] += gt * jv;
                }
            }
            o.slip[i * nh + s] = dv;
            o.bow[i * nh + s] = f;
        }
        if st_on {
            let st = m.stick.as_ref().expect("stick");
            let f_tot = np_sum(&o.bow[i * nh..(i + 1) * nh]);
            st_m = 0.0;
            for ((b_, a_), xs) in st.b.iter().zip(&st.a).zip(&mut st_x) {
                let y_ =
                    b_[0] * f_tot + b_[1] * xs[0] + b_[2] * xs[1] - a_[1] * xs[2] - a_[2] * xs[3];
                *xs = [f_tot, xs[0], y_, xs[2]];
                st_m += y_;
            }
            st_m *= st.gain;
            o.stick[i] = st_m;
        }
        if let Some(hd) = hand {
            // the friction pushes back on the bow: the next sample's speed
            let f_tot = np_sum(&o.bow[i * nh..(i + 1) * nh]);
            let vp = ctl.bow_v[i];
            hd_x += m.k * (vp - hd_v);
            let ff = if i + 1 < n {
                ctl.bow_v[i + 1] - vp
            } else {
                0.0
            };
            hd_v += ff + m.k * (hd.k * hd_x + hd.r * (vp - hd_v) - f_tot) / hd.mass;
        }
        // the fingers
        for mf in 0..nf {
            let s = ctl.finger_string[i * nf + mf];
            let p = ctl.finger_press[i * nf + mf];
            if s < 0 || p <= 0.0 {
                fing_string[mf] = -1;
                continue;
            }
            let su = s as usize;
            let g = sg.geo[su];
            let fg = &m.fingers[su];
            if fing_string[mf] != s {
                fing[mf] = Contact::new();
                pulp[mf] = Contact::new();
                tfing[mf] = Contact::new();
                fing_string[mf] = s;
            }
            let fx = ctl.finger_x[i * nf + mf];
            place(&mut fing[mf], g, fx, fg.width, 0.002 * hk[su]);
            let c_ = &fing[mf];
            let r = fg.r * smooth(p / fg.clamp_from);
            let kk = fg.k * smooth((p - fg.clamp_from) / (1.0 - fg.clamp_from));
            let gg = bk[su] * c_.jj;
            let sps: Vec<usize> = if vert { vec![su, su + nh] } else { vec![su] };
            for &sp in &sps {
                let a = zoff[sp] + 1 + c_.i0;
                let b = zoff[sp] + 1 + c_.i1;
                let phi_free = hk[su] * dot(&c_.j, &zn[a..b]);
                let phi_m = hk[su] * dot(&c_.j, &zp[a..b]);
                let num = phi_free - gg * kk * phi_m / 2.0 + gg * r * phi_m / k2;
                let phi_n = num / (1.0 + gg * kk / 2.0 + gg * r / k2);
                let gain = (phi_n - phi_free) / c_.jj;
                for (x, jv) in (a..b).zip(&c_.j) {
                    zn[x] += gain * jv;
                }
            }
            if fg.pulp_r > 0.0 {
                let x_p = fx - fg.pulp_offset;
                place(&mut pulp[mf], g, x_p, fg.pulp_width, 0.002 * hk[su]);
                let cp_ = &pulp[mf];
                let rp = fg.pulp_r * smooth(p / fg.clamp_from);
                let ggp = bk[su] * cp_.jj;
                for &sp in &sps {
                    let a = zoff[sp] + 1 + cp_.i0;
                    let b = zoff[sp] + 1 + cp_.i1;
                    let phi_free = hk[su] * dot(&cp_.j, &zn[a..b]);
                    let phi_m = hk[su] * dot(&cp_.j, &zp[a..b]);
                    let phi_n = (phi_free + ggp * rp * phi_m / k2) / (1.0 + ggp * rp / k2);
                    let gain = (phi_n - phi_free) / cp_.jj;
                    for (x, jv) in (a..b).zip(&cp_.j) {
                        zn[x] += gain * jv;
                    }
                }
            }
            if let Some(t) = tor {
                let gt = t.geo[su];
                place(&mut tfing[mf], gt, fx, fg.width, 0.002 * gt.h);
                let ct = &tfing[mf];
                let a = t.off[su] + 1 + ct.i0;
                let b = t.off[su] + 1 + ct.i1;
                let gg = t.b[su] * ct.jj;
                let phi_free = gt.h * dot(&ct.j, &yn_t[a..b]);
                let phi_m = gt.h * dot(&ct.j, &yp_t[a..b]);
                let num = phi_free - gg * kk * phi_m / 2.0 + gg * r * phi_m / k2;
                let phi_n = num / (1.0 + gg * kk / 2.0 + gg * r / k2);
                let gain = (phi_n - phi_free) / ct.jj;
                for (x, jv) in (a..b).zip(&ct.j) {
                    yn_t[x] += gain * jv;
                }
            }
        }
        // the plucking fingers (after the stopping ones)
        if plucking {
            let pl = m.pluck.as_ref().expect("pluck");
            for mp in 0..npk {
                let idx = i * npk + mp;
                let s = ctl.pluck_string[idx];
                let press = ctl.pluck_press[idx];
                if s < 0 || press <= 0.0 {
                    pk_state[mp] = 0;
                    pk_string[mp] = -1;
                    pk_y[mp] = ctl.pluck_y[idx];
                    continue;
                }
                if pk_state[mp] == 3 {
                    pk_y[mp] = ctl.pluck_y[idx];
                    continue;
                }
                if pk_state[mp] == 0 {
                    pk_state[mp] = 1;
                }
                let su = s as usize;
                let g = sg.geo[su];
                if pk_string[mp] != s {
                    pk[mp] = Contact::new();
                    pk_string[mp] = s;
                }
                place(&mut pk[mp], g, ctl.pluck_x[idx], pl.width, 0.002 * hk[su]);
                let c_ = &pk[mp];
                let mut grip = smooth(press);
                if pk_state[mp] == 2 {
                    grip *= 1.0 - smooth(pk_slip[mp] as f64 / pl.slip_n as f64);
                }
                let kk = pl.k * grip;
                let r = pl.r * grip;
                let y1 = ctl.pluck_y[idx];
                let ym0 = 0.5 * (y1 + pk_y[mp]);
                let yv0 = (y1 - pk_y[mp]) / k;
                pk_y[mp] = y1;
                let gg = bk[su] * c_.jj;
                let mut f2 = 0.0;
                let mut f_pk = 0.0;
                for &(off, share) in &pols {
                    let a = zoff[su + off] + 1 + c_.i0;
                    let b = zoff[su + off] + 1 + c_.i1;
                    let (ym, yv) = (share * ym0, share * yv0);
                    let phi_free = hk[su] * dot(&c_.j, &zn[a..b]);
                    let phi_m = hk[su] * dot(&c_.j, &zp[a..b]);
                    let num = phi_free + gg * kk * (ym - phi_m / 2.0) + gg * r * (yv + phi_m / k2);
                    let phi_n = num / (1.0 + gg * kk / 2.0 + gg * r / k2);
                    let f_pol = if gg > 0.0 {
                        (phi_n - phi_free) / gg
                    } else {
                        0.0
                    };
                    let gain = (phi_n - phi_free) / c_.jj;
                    for (x, jv) in (a..b).zip(&c_.j) {
                        zn[x] += gain * jv;
                    }
                    f2 += f_pol * f_pol;
                    if off == 0 {
                        f_pk = f_pol;
                    }
                }
                if vert {
                    f_pk = f2.sqrt().copysign(if f_pk != 0.0 { f_pk } else { 1.0 });
                }
                o.pluck[idx] = f_pk;
                if pk_state[mp] == 1 && f_pk.abs() >= ctl.pluck_release[idx] {
                    pk_state[mp] = 2;
                    pk_slip[mp] = 0;
                    o.releases.push(i as i64);
                    o.releases.push(mp as i64);
                } else if pk_state[mp] == 2 {
                    pk_slip[mp] += 1;
                    if pk_slip[mp] >= pl.snap_n {
                        pk_state[mp] = 3;
                    }
                }
            }
        }
        // the strings' pull on the bridge and the bridge's step together
        let w_free = body_rotate(
            &body.lam_re,
            &body.lam_im,
            &body.cw_re,
            &body.cw_im,
            &mut q_re,
            &mut q_im,
        );
        for (s, u) in u1.iter_mut().enumerate() {
            *u = zn[zoff[s] + 1];
        }
        let (pull, kend) = if vert {
            (dot(&ct_h, &u1), k_end_c)
        } else {
            (dot(&m.t_h, &u1), k_end)
        };
        let w_next = (w_free + y0 * pull) / (1.0 + y0 * kend);
        let f_br = pull - kend * w_next;
        let p_out = body_push(
            &body.beta_re,
            &body.beta_im,
            &body.cp_re,
            &body.cp_im,
            f_br,
            &mut q_re,
            &mut q_im,
        );
        for s in 0..ns {
            zn[zoff[s]] = cvec[s] * w_next;
        }
        std::mem::swap(&mut zp, &mut z); // zp = z
        std::mem::swap(&mut z, &mut zn); // z = zn, zn = the old zp
        if tor.is_some() {
            std::mem::swap(&mut yp_t, &mut y_t);
            std::mem::swap(&mut y_t, &mut yn_t);
        }
        o.radiated[i] = p_out + body.dp * f_br;
        o.bridge[i] = f_br;
        for (j, &node) in m.probes.iter().enumerate() {
            o.probe[i * nprobe + j] = z[node];
        }
    }
    o
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A pentadiagonal 9 x 9 operator with an absent entry and an empty row (the bridge's), its
    /// values awkward in binary.
    fn csr() -> Csr {
        let n: usize = 9;
        let (mut indptr, mut indices, mut data) = (vec![0], vec![], vec![]);
        for r in 0..n {
            if r != 4 {
                for c in r.saturating_sub(2)..(r + 3).min(n) {
                    if (r, c) != (6, 5) {
                        indices.push(c);
                        data.push(
                            0.1 * (r * n + c) as f64 + 1.0 / 3.0 - 0.7 * (c as f64 - r as f64),
                        );
                    }
                }
            }
            indptr.push(indices.len());
        }
        Csr {
            indptr,
            indices,
            data,
        }
    }

    #[test]
    fn the_band_sums_as_the_csr_loop_bit_for_bit() {
        let m = csr();
        let band = m.band(9).expect("banded");
        assert_eq!(band.offs, vec![-2, -1, 0, 1, 2]);
        let x: Vec<f64> = (0..9).map(|i| (i as f64 * 0.37).sin() * 1e-3).collect();
        let mut y0: Vec<f64> = (0..9).map(|i| 1e-4 / (i as f64 + 1.0)).collect();
        let mut y1 = y0.clone();
        m.matvec_add(&x, &mut y0);
        band.matvec_add(&x, &mut y1);
        for (a, b) in y0.iter().zip(&y1) {
            assert_eq!(a.to_bits(), b.to_bits());
        }
        assert!(m.band(3).is_none()); // too many diagonals: the CSR loop stays
    }
}
