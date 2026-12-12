//! A stiff, lossy string on a finite-difference grid (the port of `tutti/strings/violin/fd.py`; its
//! docstring has the scheme, Bilbao 2009 ch. 7), the grids stacked into one state, and the contacts
//! that read and push a grid through a spreading vector.
//!
//! A string's block of the state is z = [w, u_1, ..., u_{N-1}]: w the bridge's displacement (set
//! by the body each step), u the interior nodes; node N is the nut (fixed).

use serde::{Deserialize, Serialize};

use crate::num::{Csr, Op, dot, np_sum};

/// A string's (or a torsion's) grid geometry: intervals and spacing.
#[derive(Deserialize, Serialize, Clone, Copy, Debug, PartialEq)]
pub struct Geo {
    pub n: usize,
    pub h: f64,
}

/// A block of grids stepped together: offsets of each grid's block in the state vector, the
/// operators onto that layout, each grid's geometry and force gain `b`.
#[derive(Deserialize, Serialize, Clone, Debug)]
pub struct Grids {
    pub off: Vec<usize>,
    pub a1: Csr,
    pub a0: Csr,
    pub geo: Vec<Geo>,
    pub b: Vec<f64>,
}

impl Grids {
    /// The grids stacked on one state (`engine_rust._block`): each block's bridge row empty (the
    /// body sets it), its interior rows the string's operators shifted to the block.
    pub fn stack(gs: &[&StringGrid]) -> Grids {
        let mut off = vec![0usize];
        for g in gs {
            off.push(off.last().unwrap() + g.n);
        }
        let stacked = |pick: fn(&StringGrid) -> &Csr| {
            let mut indptr = vec![0usize];
            let (mut indices, mut data) = (Vec::new(), Vec::new());
            for (s, g) in gs.iter().enumerate() {
                indptr.push(indices.len()); // the bridge's row: empty
                let m = pick(g);
                for w in m.indptr.windows(2) {
                    for jj in w[0]..w[1] {
                        indices.push(m.indices[jj] + off[s]);
                        data.push(m.data[jj]);
                    }
                    indptr.push(indices.len());
                }
            }
            Csr {
                indptr,
                indices,
                data,
            }
        };
        Grids {
            a1: stacked(|g| &g.a1),
            a0: stacked(|g| &g.a0),
            geo: gs.iter().map(|g| Geo { n: g.n, h: g.h }).collect(),
            b: gs.iter().map(|g| g.b).collect(),
            off,
        }
    }
}

/// The stability bound on h (Bilbao 2009, eq. 7.27, with the sigma1 term).
pub fn grid_spacing(c: f64, kappa: f64, sigma1: f64, k: f64) -> f64 {
    let a = c * c * k * k + 4.0 * sigma1 * k;
    (0.5 * (a + (a * a + 16.0 * kappa * kappa * k * k).sqrt())).sqrt()
}

/// 60 dB of a displacement in nepers (`fd.DECAY_NEPERS`: 3 ln 10, not Bilbao's 6 ln 10).
pub const DECAY_NEPERS: f64 = 3.0 * std::f64::consts::LN_10;

/// sigma0, sigma1 giving T60 `t1_s` at `f1_hz` and `t2_s` at `f2_hz` (`fd.losses`; its powers as
/// Python's, the C library's `pow`, not repeated products).
pub fn losses(f1_hz: f64, t1_s: f64, f2_hz: f64, t2_s: f64, c: f64, kappa: f64) -> (f64, f64) {
    let xi = |f: f64| {
        let w = 2.0 * std::f64::consts::PI * f;
        if kappa == 0.0 {
            // no stiffness (a torsional wave): the wavenumber squared
            (w / c).powf(2.0)
        } else {
            (-(c * c) + (c.powf(4.0) + 4.0 * kappa * kappa * w * w).sqrt()) / (2.0 * kappa * kappa)
        }
    };
    let (x1, x2) = (xi(f1_hz), xi(f2_hz));
    let ln = DECAY_NEPERS;
    let sigma0 = ln / (x2 - x1) * (x2 / t1_s - x1 / t2_s);
    let sigma1 = ln / (x2 - x1) * (-1.0 / t1_s + 1.0 / t2_s);
    (sigma0, sigma1)
}

/// The physical string a grid is built from (`fd.build`'s arguments).
#[derive(Deserialize, Serialize, Clone, Copy, Debug, PartialEq)]
pub struct StringSpec {
    pub length_m: f64,
    pub tension_n: f64,
    /// mass per length, kg/m
    pub rho_l: f64,
    /// bending stiffness E I, N m^2 (0: none, a torsional wave)
    pub ei: f64,
    /// (f1 Hz, T60 at f1 s, f2 Hz, T60 at f2 s)
    pub t60: [f64; 4],
}

/// One string's grid and update operators, z = [w, u_1..u_{N-1}] -> u_1..u_{N-1} (`fd.Grid`):
/// u+ = a1 z + a0 z- + b J F.
#[derive(Serialize, Clone, Debug)]
pub struct StringGrid {
    /// intervals
    pub n: usize,
    pub h: f64,
    pub length_m: f64,
    pub rho_l: f64,
    pub a1: Csr,
    pub a0: Csr,
    /// k^2 / (rho A (1 + sigma0 k))
    pub b: f64,
    pub tension_n: f64,
}

/// A sparse matrix being assembled by rows (columns ascending, as scipy's canonical CSR).
struct Rows {
    rows: Vec<Vec<(usize, f64)>>,
}

impl Rows {
    fn new(m: usize) -> Self {
        Rows {
            rows: vec![Vec::new(); m],
        }
    }

    /// Entry-wise op over the union of two matrices' structures (scipy's `csr_binop_csr`: an
    /// entry absent from one side is 0 there, an exact zero result isn't stored).
    fn binop(a: &Rows, b: &Rows, op: impl Fn(f64, f64) -> f64) -> Rows {
        let rows = a
            .rows
            .iter()
            .zip(&b.rows)
            .map(|(ra, rb)| {
                let (mut i, mut j) = (0, 0);
                let mut out = Vec::with_capacity(ra.len().max(rb.len()));
                while i < ra.len() || j < rb.len() {
                    let (c, v) = match (ra.get(i), rb.get(j)) {
                        (Some(&(ca, va)), Some(&(cb, vb))) if ca == cb => {
                            i += 1;
                            j += 1;
                            (ca, op(va, vb))
                        }
                        (Some(&(ca, va)), Some(&(cb, _))) if ca < cb => {
                            i += 1;
                            (ca, op(va, 0.0))
                        }
                        (Some(&(ca, va)), None) => {
                            i += 1;
                            (ca, op(va, 0.0))
                        }
                        (_, Some(&(cb, vb))) => {
                            j += 1;
                            (cb, op(0.0, vb))
                        }
                        (None, None) => unreachable!(),
                    };
                    if v != 0.0 {
                        out.push((c, v));
                    }
                }
                out
            })
            .collect();
        Rows { rows }
    }

    fn map(&self, f: impl Fn(f64) -> f64) -> Rows {
        Rows {
            rows: self
                .rows
                .iter()
                .map(|r| r.iter().map(|&(c, v)| (c, f(v))).collect())
                .collect(),
        }
    }

    fn csr(&self) -> Csr {
        let mut indptr = vec![0usize];
        let (mut indices, mut data) = (Vec::new(), Vec::new());
        for r in &self.rows {
            for &(c, v) in r {
                indices.push(c);
                data.push(v);
            }
            indptr.push(indices.len());
        }
        Csr {
            indptr,
            indices,
            data,
        }
    }
}

/// The grid for a string (`fd.build`); `h_scale` >= 1 coarsens it.
pub fn build(s: &StringSpec, fs: f64, h_scale: f64) -> StringGrid {
    let k = 1.0 / fs;
    let c = (s.tension_n / s.rho_l).sqrt();
    let kappa = (s.ei / s.rho_l).sqrt();
    let [f1, t1, f2, t2] = s.t60;
    let (s0, s1) = losses(f1, t1, f2, t2, c, kappa);
    let h_min = grid_spacing(c, kappa, s1, k);
    let n = (s.length_m / (h_min * h_scale)).floor() as usize;
    let h = s.length_m / n as f64;
    let m = n - 1; // interior nodes
    let hh = h * h;
    // D2 on z (m x n): row r (node r+1) reads z[r] (node r), z[r+1], z[r+2]; column n would be
    // the nut (u_N = 0)
    let mut d2 = Rows::new(m);
    for (r, row) in d2.rows.iter_mut().enumerate() {
        for (dc, v) in [(0usize, 1.0f64), (1, -2.0), (2, 1.0)] {
            if r + dc < n {
                row.push((r + dc, v / hh));
            }
        }
    }
    // Dxx u is 0 at both ends (simply supported), so D4 = D2int @ D2, summed as scipy's
    // csr_matmat (by D2int's row entries in column order, each a row of D2)
    let (one, two) = (1.0 / hh, -2.0 / hh);
    let mut d4 = Rows::new(m);
    for r in 0..m {
        let mut acc: Vec<(usize, f64)> = Vec::new();
        let lo = r.saturating_sub(1);
        for kk in lo..(r + 2).min(m) {
            let w = if kk == r { two } else { one };
            for &(cc, v) in &d2.rows[kk] {
                let p = w * v;
                match acc.iter_mut().find(|e| e.0 == cc) {
                    Some(e) => e.1 += p,
                    None => acc.push((cc, 0.0 + p)),
                }
            }
        }
        acc.sort_by_key(|e| e.0);
        acc.retain(|e| e.1 != 0.0);
        d4.rows[r] = acc;
    }
    // E: z -> u (the interior's identity, the bridge's column 0)
    let mut e = Rows::new(m);
    for (r, row) in e.rows.iter_mut().enumerate() {
        row.push((r + 1, 1.0));
    }
    let den = 1.0 + s0 * k;
    let (cc, kk2, kk) = (c * c, kappa * kappa, k * k);
    let s1k = 2.0 * s1 * k;
    // scipy divides a sparse matrix by a scalar as a product with its reciprocal
    let inv_den = 1.0 / den;
    // a1 = (2 E + k^2 (c^2 D2 - kappa^2 D4) + 2 s1 k D2) / den, left to right as numpy's
    let stiff =
        Rows::binop(&d2.map(|v| cc * v), &d4.map(|v| kk2 * v), |a, b| a - b).map(|v| kk * v);
    let a1 = Rows::binop(
        &Rows::binop(&e.map(|v| 2.0 * v), &stiff, |a, b| a + b),
        &d2.map(|v| s1k * v),
        |a, b| a + b,
    )
    .map(|v| v * inv_den);
    // a0 = (-(1 - s0 k) E - 2 s1 k D2) / den
    let g0 = -(1.0 - s0 * k);
    let a0 =
        Rows::binop(&e.map(|v| g0 * v), &d2.map(|v| s1k * v), |a, b| a - b).map(|v| v * inv_den);
    StringGrid {
        n,
        h,
        length_m: s.length_m,
        rho_l: s.rho_l,
        a1: a1.csr(),
        a0: a0.csr(),
        b: k * k / (s.rho_l * den),
        tension_n: s.tension_n,
    }
}

/// A spreading vector cached for its position: nodes [i0, i1) of its grid's interior.
#[derive(Clone, Debug)]
pub struct Contact {
    pub x: f64,
    pub i0: usize,
    pub i1: usize,
    pub j: Vec<f64>,
    /// h sum J^2
    pub jj: f64,
}

impl Default for Contact {
    fn default() -> Self {
        Contact {
            x: -1.0,
            i0: 0,
            i1: 0,
            j: Vec::new(),
            jj: 0.0,
        }
    }
}

impl Contact {
    /// A contact placed at `x_m` (no tolerance).
    pub fn at(g: Geo, x_m: f64, width_m: f64) -> Self {
        let mut c = Contact::default();
        c.place(g, x_m, width_m, 0.0);
        c
    }

    /// `engine._place`: the contact moved to `x_m` unless it is within `tol_m` of it already.
    pub fn place(&mut self, g: Geo, x_m: f64, width_m: f64, tol_m: f64) {
        if (x_m - self.x).abs() < tol_m {
            return;
        }
        let j = spread(g, x_m, width_m);
        let i0 = j.iter().position(|&v| v != 0.0).unwrap_or(0);
        let i1 = j.iter().rposition(|&v| v != 0.0).map_or(0, |p| p + 1);
        let sq: Vec<f64> = j[i0..i1].iter().map(|v| v * v).collect();
        *self = Contact {
            x: x_m,
            i0,
            i1,
            jj: np_sum(&sq) * g.h,
            j: j[i0..i1].to_vec(),
        };
    }

    /// h J . v over the contact's nodes; `base` the grid's node 1 in `v`.
    #[inline]
    pub fn read(&self, h: f64, v: &[f64], base: usize) -> f64 {
        h * self.dot(v, base)
    }

    /// J . v over the contact's nodes.
    #[inline]
    pub fn dot(&self, v: &[f64], base: usize) -> f64 {
        dot(&self.j, &v[base + self.i0..base + self.i1])
    }

    /// h J . (a - b) (a velocity's numerator, a and b the state at two steps).
    #[inline]
    pub fn read_diff(&self, h: f64, a: &[f64], b: &[f64], base: usize) -> f64 {
        let (lo, hi) = (base + self.i0, base + self.i1);
        let mut s = 0.0;
        for ((jv, x), y) in self.j.iter().zip(&a[lo..hi]).zip(&b[lo..hi]) {
            s += jv * (x - y);
        }
        h * s
    }

    /// v += w J over the contact's nodes.
    #[inline]
    pub fn add(&self, v: &mut [f64], base: usize, w: f64) {
        for (x, jv) in v[base + self.i0..base + self.i1].iter_mut().zip(&self.j) {
            *x += w * jv;
        }
    }
}

/// `fd.Grid.spread`: a raised cosine of `width_m` at `x_m` on the interior nodes, h sum = 1 (at
/// least ~2 nodes wide, so a moving contact glides between nodes).
pub fn spread(g: Geo, x_m: f64, width_m: f64) -> Vec<f64> {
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

/// A block of grids and their state over three steps: `z` now, `zp` the last, `zn` the next
/// (the free step, then the contacts' pushes).
pub struct Field<'a> {
    pub grids: &'a Grids,
    a1: Op<'a>,
    a0: Op<'a>,
    pub z: Vec<f64>,
    pub zp: Vec<f64>,
    pub zn: Vec<f64>,
}

impl<'a> Field<'a> {
    pub fn new(grids: &'a Grids) -> Self {
        let nz = grids.off[grids.geo.len()];
        Field {
            grids,
            a1: Op::of(&grids.a1),
            a0: Op::of(&grids.a0),
            z: vec![0.0; nz],
            zp: vec![0.0; nz],
            zn: vec![0.0; nz],
        }
    }

    /// The grids' free step: zn = a1 z + a0 zp.
    pub fn free_step(&mut self) {
        self.zn.fill(0.0);
        self.a1.matvec_add(&self.z, &mut self.zn);
        self.a0.matvec_add(&self.zp, &mut self.zn);
    }

    /// The step taken: zp = z, z = zn.
    pub fn advance(&mut self) {
        std::mem::swap(&mut self.zp, &mut self.z);
        std::mem::swap(&mut self.z, &mut self.zn);
    }

    /// Grid `s`'s node 1 in the state (its bridge entry is `off[s]`).
    #[inline]
    pub fn base(&self, s: usize) -> usize {
        self.grids.off[s] + 1
    }

    #[inline]
    pub fn geo(&self, s: usize) -> Geo {
        self.grids.geo[s]
    }

    /// Grid `s`'s force gain b.
    #[inline]
    pub fn gain(&self, s: usize) -> f64 {
        self.grids.b[s]
    }

    /// Grid `s`'s string as it lies: the sum of its nodes' squared steps, the bridge to the nut
    /// (the stretch: h times the integral of u_x^2).
    pub fn span(&self, s: usize) -> f64 {
        let u = &self.z[self.grids.off[s]..self.grids.off[s + 1]];
        let mut e = 0.0;
        for w in u.windows(2) {
            let d = w[1] - w[0];
            e += d * d;
        }
        let last = u[u.len() - 1];
        e + last * last
    }

    /// The next step += `cf` (u_{l-1} - 2 u_l + u_{l+1}) on grid `s`'s interior nodes (the nut
    /// 0): a rise in tension's part of the step.
    pub fn curve(&mut self, s: usize, cf: f64) {
        let (a, b) = (self.grids.off[s], self.grids.off[s + 1]);
        for l in a + 1..b - 1 {
            self.zn[l] += cf * (self.z[l - 1] - 2.0 * self.z[l] + self.z[l + 1]);
        }
        self.zn[b - 1] += cf * (self.z[b - 2] - 2.0 * self.z[b - 1]);
    }

    /// Grid `s`'s motion (now and the last step) scaled by `f` (the state-scaling study).
    pub fn scale(&mut self, s: usize, f: f64) {
        let (a, b) = (self.grids.off[s] + 1, self.grids.off[s + 1]);
        for v in &mut self.z[a..b] {
            *v *= f;
        }
        for v in &mut self.zp[a..b] {
            *v *= f;
        }
    }
}
