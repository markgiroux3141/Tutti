//! The deep reed's time loop: the bassoon's shell blades, reduced, stepped on its tube
//! (docs/woodwind/double_reed/, LEDGER B-215). The Python references:
//!
//! - the reed's step: `tutti/woodwind/depth/shell_reed.py`'s `ShellReed._step_once` (Newmark's
//!   average acceleration, the slit's contacts a damped penalty solved implicitly within the
//!   active set), in its dense form with the lip's pad of tissue on the blade,
//!   `scripts/woodwind/bassoon_lip_follow.py`'s `TissueReed._once` (the pad's damping and mass are
//!   full matrices over the reduced modes; without a pad it is the engine's own step);
//! - the tube: `tutti/woodwind/bassoon_reed.py`'s `simulate` (the bore, the holes, the closed
//!   chimneys' branches, the moving chimneys, the bell, the first node's implicit flow), with the
//!   reed's update replaced by the shell's step as `scripts/woodwind/bassoon_shell_play.py` does.
//!
//! `tutti/woodwind/depth/shell_rust.py` builds the tube's model; the reed's arrays come from the
//! Python reed. `tests/woodwind/test_shell_rust.py` checks both loops against the references.
//!
//! What differs from the references is the order of the sums only: the modes held quasi-static
//! (massless) carry no velocity, so the step runs on the stepped modes' state and the outputs'
//! products are folded into one matrix each (`ycat`); the references' products go through BLAS.
//! The two agree to round-off per step, not bit for bit.
//!
//! The lip at run time (`Live`; `scripts/woodwind/bassoon_lip_live.py`'s `LiveReed` is the
//! reference): the lips push only, their height an input per tube step (`press`), and the
//! pad's place another: when it has moved the pad's viscous layer is re-assembled from a
//! table along the blade and the step's matrices are re-factored.

#![allow(clippy::needless_range_loop)] // indexed as the Python references are

use crate::reeds::Tube;
use serde::Deserialize;

/// A dot product on four accumulators (the reduced products are most of a run).
#[inline]
fn dot(a: &[f64], b: &[f64]) -> f64 {
    let n = a.len().min(b.len());
    let (a, b) = (&a[..n], &b[..n]);
    let mut s = [0.0f64; 4];
    let (ca, cb) = (a.chunks_exact(4), b.chunks_exact(4));
    let (ra, rb) = (ca.remainder(), cb.remainder());
    for (x, y) in ca.zip(cb) {
        s[0] += x[0] * y[0];
        s[1] += x[1] * y[1];
        s[2] += x[2] * y[2];
        s[3] += x[3] * y[3];
    }
    let mut t = (s[0] + s[1]) + (s[2] + s[3]);
    for (x, y) in ra.iter().zip(rb) {
        t += x * y;
    }
    t
}

/// y += a x.
#[inline]
fn axpy(y: &mut [f64], a: f64, x: &[f64]) {
    for (yi, xi) in y.iter_mut().zip(x) {
        *yi += a * xi;
    }
}

/// A lip's contact patch in reduced coordinates: its compression is `c0 + b q` per Gauss point
/// (`b`: points x nr, row-major), its spring `kw` (N/m per point), and `on` (1 where the point
/// touches at rest; all ones where the patch is the rest's).
#[derive(Clone, Default)]
pub struct Lip {
    pub b: Vec<f64>,
    pub c0: Vec<f64>,
    pub kw: Vec<f64>,
    pub on: Vec<f64>,
}

/// The lips pushing only (`TissueReed`'s `uni`): the force of every point within reach in place
/// of the glued patch's, through `kinv` (nr x nr, the step's inverse).
pub struct Uni {
    pub kinv: Vec<f64>,
    pub lips: Vec<Lip>,
}

/// The lip at run time (`LiveReed`): what the step's matrices are re-made from when the pad
/// moves, and the inputs' tracks. Needs `uni` (the lips push only).
pub struct Live {
    /// The pad's place is read every `every`-th tube step, re-factored past `eps` (mm).
    pub every: usize,
    pub eps: f64,
    /// The pad: its length and its edges' taper (mm), its viscous layer (Pa s/m) and mass
    /// (kg/m^2), its front edge now (mm from the tip).
    pub pad_len: f64,
    pub taper: f64,
    pub pad_c: f64,
    pub pad_m: f64,
    pub pad_a: f64,
    /// The places along the blade (mm) and at each the pad's form on the stepped modes
    /// (nd x nd, row-major).
    pub pad_x: Vec<f64>,
    pub pad_g: Vec<f64>,
    /// Every mode's omega^2, the stepped modes' own damping, the reduced loads (pressure,
    /// tongue, the rest's contact reactions).
    pub omega2: Vec<f64>,
    pub c_d: Vec<f64>,
    pub fp_r: Vec<f64>,
    pub tg_r: Vec<f64>,
    pub lam0_r: Vec<f64>,
    /// Per tube step from `i0`: the lip's press (m) and the pad's front edge (mm); the last
    /// value holds past their ends.
    pub press_t: Vec<f64>,
    pub pad_t: Vec<f64>,
    pub i0: usize,
}

/// What the lip saw, kept every `every`-th tube step (`TissueReed._log`).
pub struct Log {
    pub every: usize,
    /// The first lip (its points at rest only, unless the lips push only).
    pub lip: Lip,
    /// The pad's speed form over the stepped modes: sum over the pad of w (b v)^2 = v' p2 v.
    pub pad_p2: Vec<f64>,
    /// The pad's mean deflection per unit q (nr).
    pub pad_wq: Vec<f64>,
    /// The stepped modes' own damping.
    pub c_d: Vec<f64>,
}

/// The reduced reed as the Python reed built it. Sizes: `nr` reduced coordinates, of which
/// `dyn_idx` are stepped (the rest massless), `nc` contact vertices, `nt` tip vertices; the
/// outputs' rows are the tip row's deflections, the swept volume, the contacts' deflections.
pub struct ShellModel {
    pub nr: usize,
    pub nc: usize,
    pub nt: usize,
    /// The reed's steps per tube step, and its own step (s).
    pub sub: usize,
    pub h: f64,
    pub dyn_idx: Vec<usize>,
    /// nr x 3 nd, row-major: the step's gains on the stepped modes' q, v and acceleration.
    pub gcat: Vec<f64>,
    pub fp_k: Vec<f64>,
    pub tg_k: Vec<f64>,
    /// The rest's contact reactions as a constant load (empty: none).
    pub lam0_k: Vec<f64>,
    /// (nt + 1 + nc) x nr.
    pub out: Vec<f64>,
    /// nr x nc: a unit contact force's deflection.
    pub kp: Vec<f64>,
    pub rest_c: Vec<f64>,
    pub kappa: Vec<f64>,
    pub c_contact: Vec<f64>,
    pub near: f64,
    pub tip_rest: Vec<f64>,
    pub tip_w: Vec<f64>,
    pub side_leak: Option<(f64, f64)>,
    /// The lips' rest patches (`ShellReed.lip_b`), for the share that let go.
    pub margin: Vec<Lip>,
    pub uni: Option<Uni>,
    pub log: Option<Log>,
    pub live: Option<Live>,
}

impl ShellModel {
    pub fn check(&self) -> Result<(), String> {
        let (nr, nc, nt, nd) = (self.nr, self.nc, self.nt, self.dyn_idx.len());
        let ny = nt + 1 + nc;
        let lip_ok = |l: &Lip| {
            let g = l.c0.len();
            l.b.len() == g * nr && l.kw.len() == g && l.on.len() == g
        };
        let ok = nr > 0
            && self.sub >= 1
            && self.h > 0.0
            && self.dyn_idx.iter().all(|&i| i < nr)
            && self.gcat.len() == nr * 3 * nd
            && self.fp_k.len() == nr
            && self.tg_k.len() == nr
            && (self.lam0_k.is_empty() || self.lam0_k.len() == nr)
            && self.out.len() == ny * nr
            && self.kp.len() == nr * nc
            && self.rest_c.len() == nc
            && self.kappa.len() == nc
            && self.c_contact.len() == nc
            && self.tip_rest.len() == nt
            && self.tip_w.len() == nt
            && self.margin.iter().all(lip_ok)
            && self
                .uni
                .as_ref()
                .is_none_or(|u| u.kinv.len() == nr * nr && u.lips.iter().all(lip_ok))
            && self.log.as_ref().is_none_or(|l| {
                l.every >= 1
                    && lip_ok(&l.lip)
                    && l.pad_p2.len() == nd * nd
                    && l.pad_wq.len() == nr
                    && l.c_d.len() == nd
            })
            && self.live.as_ref().is_none_or(|l| {
                self.uni.is_some()
                    && l.every >= 1
                    && l.pad_g.len() == l.pad_x.len() * nd * nd
                    && l.omega2.len() == nr
                    && l.c_d.len() == nd
                    && l.fp_r.len() == nr
                    && l.tg_r.len() == nr
                    && l.lam0_r.len() == nr
                    && !l.press_t.is_empty()
                    && !l.pad_t.is_empty()
            });
        if ok {
            Ok(())
        } else {
            Err("shell reed: the model's arrays don't match its sizes".into())
        }
    }
}

/// The reed's state between runs (`ShellReed`'s q, v, acc, active, vol, steps, lip_lost; the
/// wrapper's tube-step count). `v` and `acc` on the stepped modes only.
#[derive(Clone, Default)]
pub struct ShellState {
    pub q: Vec<f64>,
    pub v: Vec<f64>,
    pub acc: Vec<f64>,
    pub active: Vec<bool>,
    pub vol: f64,
    pub steps: u64,
    pub n_step: u64,
    pub lip_lost: f64,
    /// The tip row's half gaps after the last step.
    pub tip_gap: Vec<f64>,
}

/// The log's columns (`TissueReed.log`).
#[derive(Default)]
pub struct LogOut {
    pub f_lip: Vec<f64>,
    pub letgo: Vec<f64>,
    pub pad_v2: Vec<f64>,
    pub pad_w: Vec<f64>,
    pub mode_p: Vec<f64>,
    pub mode_t: Vec<f64>,
    pub area: Vec<f64>,
}

/// The active sets whose factors are kept (the least lately used one gives way).
const LU_SLOTS: usize = 64;

/// LU with partial pivoting of one active set's matrix.
#[derive(Default)]
struct Lu {
    key: Vec<usize>,
    a: Vec<f64>,
    piv: Vec<usize>,
}

impl Lu {
    /// I + diag(kappa[ia]) g_del[ia, ia]; `gdel_col(k)` is g_del's column k.
    fn factor<'a>(&mut self, ia: &[usize], kappa: &[f64], gdel_col: impl Fn(usize) -> &'a [f64]) {
        let n = ia.len();
        self.a.clear();
        self.a.resize(n * n, 0.0);
        for (jj, &j) in ia.iter().enumerate() {
            let col = gdel_col(j);
            for (ii, &i) in ia.iter().enumerate() {
                self.a[ii * n + jj] = kappa[i] * col[i];
            }
        }
        for i in 0..n {
            self.a[i * n + i] += 1.0;
        }
        self.piv.clear();
        self.piv.resize(n, 0);
        let a = &mut self.a;
        for k in 0..n {
            let mut best = k;
            let mut big = a[k * n + k].abs();
            for i in k + 1..n {
                let v = a[i * n + k].abs();
                if v > big {
                    big = v;
                    best = i;
                }
            }
            self.piv[k] = best;
            if best != k {
                for j in 0..n {
                    a.swap(k * n + j, best * n + j);
                }
            }
            let d = a[k * n + k];
            for i in k + 1..n {
                let f = a[i * n + k] / d;
                a[i * n + k] = f;
                if f != 0.0 {
                    let (top, bot) = a.split_at_mut(i * n);
                    axpy(&mut bot[k + 1..n], -f, &top[k * n + k + 1..k * n + n]);
                }
            }
        }
        self.key.clear();
        self.key.extend_from_slice(ia);
    }

    fn solve(&self, b: &mut [f64]) {
        let n = b.len();
        let a = &self.a;
        for k in 0..n {
            b.swap(k, self.piv[k]);
        }
        for i in 1..n {
            b[i] -= dot(&a[i * n..i * n + i], &b[..i]);
        }
        for i in (0..n).rev() {
            let s = dot(&a[i * n + i + 1..i * n + n], &b[i + 1..n]);
            b[i] = (b[i] - s) / a[i * n + i];
        }
    }
}

/// The reed ready to step: the model, what is derived from it, the state.
pub struct Shell {
    m: ShellModel,
    nd: usize,
    ny: usize,
    /// ny x 3 nd: the outputs straight from the stepped modes' state.
    ycat: Vec<f64>,
    y_fp: Vec<f64>,
    y_tg: Vec<f64>,
    y_lam0: Vec<f64>,
    /// nd x 3 nd: `gcat`'s stepped rows; with their loads.
    qcat: Vec<f64>,
    q_fp: Vec<f64>,
    q_tg: Vec<f64>,
    q_lam0: Vec<f64>,
    /// By contact, each a contiguous column: the outputs, the stepped modes and every mode per
    /// unit contact force (nc x ny, nc x nd, nc x nr).
    ykp_t: Vec<f64>,
    kpd_t: Vec<f64>,
    kp_t: Vec<f64>,
    /// nc x nd: the contacts' deflections per stepped mode (for their speed).
    pcd: Vec<f64>,
    has_lam0: bool,
    // state
    x: Vec<f64>,
    q_full: Vec<f64>,
    active: Vec<bool>,
    n_active: usize,
    yc: Vec<f64>,
    vol: f64,
    steps: u64,
    n_step: u64,
    lip_lost: f64,
    tip_gap: Vec<f64>,
    lus: Vec<Lu>,
    lu_used: Vec<u64>,
    lu_clock: u64,
    pub log: LogOut,
    /// The contacts' work: reed steps with contact, solves, the active vertices summed over
    /// the solves, factorizations.
    pub stats: [u64; 4],
    // scratch
    y: Vec<f64>,
    qn: Vec<f64>,
    g_free: Vec<f64>,
    b_damp: Vec<f64>,
    g: Vec<f64>,
    ia: Vec<usize>,
    lam: Vec<f64>,
    act_new: Vec<bool>,
    f_uni: Vec<f64>,
    dq_uni: Vec<f64>,
    // the lip at run time: its press now, the tube steps run, the re-factorings, and the
    // massless modes' share of `ykp_t` (made at the first one)
    press: f64,
    i_run: usize,
    refactors: u64,
    ykp_q: Vec<f64>,
}

/// The inverse of an n x n matrix (row-major), Gauss-Jordan with partial pivoting.
fn invert(a: &mut [f64], n: usize) -> Vec<f64> {
    let mut inv = vec![0.0; n * n];
    for i in 0..n {
        inv[i * n + i] = 1.0;
    }
    for k in 0..n {
        let mut best = k;
        for i in k + 1..n {
            if a[i * n + k].abs() > a[best * n + k].abs() {
                best = i;
            }
        }
        if best != k {
            for j in 0..n {
                a.swap(k * n + j, best * n + j);
                inv.swap(k * n + j, best * n + j);
            }
        }
        let d = 1.0 / a[k * n + k];
        for j in 0..n {
            a[k * n + j] *= d;
            inv[k * n + j] *= d;
        }
        for i in 0..n {
            let f = a[i * n + k];
            if i != k && f != 0.0 {
                for j in 0..n {
                    a[i * n + j] -= f * a[k * n + j];
                    inv[i * n + j] -= f * inv[k * n + j];
                }
            }
        }
    }
    inv
}

impl Shell {
    pub fn new(m: ShellModel, st: &ShellState) -> Result<Self, String> {
        m.check()?;
        let (nr, nc, nt) = (m.nr, m.nc, m.nt);
        let nd = m.dyn_idx.len();
        let ny = nt + 1 + nc;
        if st.q.len() != nr || st.v.len() != nd || st.acc.len() != nd || st.active.len() != nc {
            return Err("shell reed: the state doesn't match the model".into());
        }
        let w = 3 * nd;
        let row = |a: &[f64], i: usize, n: usize| a[i * n..(i + 1) * n].to_vec();
        // gcat by column, to fold the outputs' product
        let mut gcat_t = vec![0.0; w * nr];
        for r in 0..nr {
            for c in 0..w {
                gcat_t[c * nr + r] = m.gcat[r * w + c];
            }
        }
        let mut ycat = vec![0.0; ny * w];
        for i in 0..ny {
            let o = &m.out[i * nr..(i + 1) * nr];
            for c in 0..w {
                ycat[i * w + c] = dot(o, &gcat_t[c * nr..(c + 1) * nr]);
            }
        }
        let outv = |v: &[f64]| -> Vec<f64> {
            (0..ny)
                .map(|i| dot(&m.out[i * nr..(i + 1) * nr], v))
                .collect()
        };
        let has_lam0 = !m.lam0_k.is_empty();
        let zeros = vec![0.0; nr];
        let lam0 = if has_lam0 { &m.lam0_k } else { &zeros };
        let (y_fp, y_tg, y_lam0) = (outv(&m.fp_k), outv(&m.tg_k), outv(lam0));
        let mut qcat = Vec::with_capacity(nd * w);
        for &r in &m.dyn_idx {
            qcat.extend_from_slice(&row(&m.gcat, r, w));
        }
        let pick = |v: &[f64]| -> Vec<f64> { m.dyn_idx.iter().map(|&r| v[r]).collect() };
        let (q_fp, q_tg, q_lam0) = (pick(&m.fp_k), pick(&m.tg_k), pick(lam0));
        let mut kp_t = vec![0.0; nc * nr];
        for r in 0..nr {
            for k in 0..nc {
                kp_t[k * nr + r] = m.kp[r * nc + k];
            }
        }
        let mut ykp_t = vec![0.0; nc * ny];
        let mut kpd_t = vec![0.0; nc * nd];
        for k in 0..nc {
            let col = &kp_t[k * nr..(k + 1) * nr];
            for i in 0..ny {
                ykp_t[k * ny + i] = dot(&m.out[i * nr..(i + 1) * nr], col);
            }
            for (d, &r) in m.dyn_idx.iter().enumerate() {
                kpd_t[k * nd + d] = col[r];
            }
        }
        let mut pcd = vec![0.0; nc * nd];
        for k in 0..nc {
            let o = &m.out[(nt + 1 + k) * nr..(nt + 2 + k) * nr];
            for (d, &r) in m.dyn_idx.iter().enumerate() {
                pcd[k * nd + d] = o[r];
            }
        }
        let mut x = vec![0.0; w];
        for (d, &r) in m.dyn_idx.iter().enumerate() {
            x[d] = st.q[r];
        }
        x[nd..2 * nd].copy_from_slice(&st.v);
        x[2 * nd..].copy_from_slice(&st.acc);
        let yc = (0..nc)
            .map(|k| dot(&m.out[(nt + 1 + k) * nr..(nt + 2 + k) * nr], &st.q))
            .collect();
        let tip_gap = if st.tip_gap.len() == nt {
            st.tip_gap.clone()
        } else {
            m.tip_rest.clone()
        };
        Ok(Shell {
            nd,
            ny,
            ycat,
            y_fp,
            y_tg,
            y_lam0,
            qcat,
            q_fp,
            q_tg,
            q_lam0,
            ykp_t,
            kpd_t,
            kp_t,
            pcd,
            has_lam0,
            x,
            q_full: st.q.clone(),
            n_active: st.active.iter().filter(|&&a| a).count(),
            active: st.active.clone(),
            yc,
            vol: st.vol,
            steps: st.steps,
            n_step: st.n_step,
            lip_lost: st.lip_lost,
            tip_gap,
            lus: Vec::with_capacity(LU_SLOTS),
            lu_used: Vec::with_capacity(LU_SLOTS),
            lu_clock: 0,
            log: LogOut::default(),
            stats: [0; 4],
            y: vec![0.0; ny],
            qn: vec![0.0; nd],
            g_free: vec![0.0; nc],
            b_damp: vec![0.0; nc],
            g: vec![0.0; nc],
            ia: Vec::with_capacity(nc),
            lam: Vec::with_capacity(nc),
            act_new: vec![false; nc],
            f_uni: vec![0.0; nr],
            dq_uni: vec![0.0; nr],
            press: 0.0,
            i_run: 0,
            refactors: 0,
            ykp_q: Vec::new(),
            m,
        })
    }

    /// The lip at run time after a run: its press (m), the pad's front edge (mm), how many
    /// times the step was re-factored.
    pub fn live_out(&self) -> (f64, f64, u64) {
        let a = self.m.live.as_ref().map_or(0.0, |l| l.pad_a);
        (self.press, a, self.refactors)
    }

    /// The step's matrices with the pad's front edge at `a` mm (`LiveReed._refactor`): the
    /// pad's damping and mass on the stepped modes from the places' table, the stepped
    /// block's inverse, then everything `new` derives from them. The massless modes' rows
    /// don't change.
    fn refactor(&mut self, a: f64) {
        let Some(mut l) = self.m.live.take() else {
            return;
        };
        let (nr, nc, nt, nd, ny) = (self.m.nr, self.m.nc, self.m.nt, self.nd, self.ny);
        let w = 3 * nd;
        let h = self.m.h;
        let dyn_idx = self.m.dyn_idx.clone();
        // the pad's form at this place
        let b = a + l.pad_len;
        let mut gram = vec![0.0; nd * nd];
        for (j, &x) in l.pad_x.iter().enumerate() {
            let win = if l.taper <= 0.0 {
                if x >= a && x <= b { 1.0 } else { 0.0 }
            } else {
                ((x - a) / l.taper + 0.5).clamp(0.0, 1.0)
                    * ((b - x) / l.taper + 0.5).clamp(0.0, 1.0)
            };
            if win != 0.0 {
                axpy(&mut gram, win, &l.pad_g[j * nd * nd..(j + 1) * nd * nd]);
            }
        }
        let mut m_dd = vec![0.0; nd * nd];
        let mut c_dd = vec![0.0; nd * nd];
        let mut k_dd = vec![0.0; nd * nd];
        for i in 0..nd * nd {
            m_dd[i] = l.pad_m * gram[i];
            c_dd[i] = l.pad_c * gram[i];
        }
        for d in 0..nd {
            m_dd[d * nd + d] += 1.0;
            c_dd[d * nd + d] += l.c_d[d];
        }
        for i in 0..nd * nd {
            k_dd[i] = (2.0 / h) * c_dd[i] + (4.0 / (h * h)) * m_dd[i];
        }
        for (d, &r) in dyn_idx.iter().enumerate() {
            k_dd[d * nd + d] += l.omega2[r];
        }
        let kinv = invert(&mut k_dd, nd);
        // the gains on q, v and the acceleration, the loads, a unit contact force
        let mut col = vec![0.0; nd];
        for (d, &r) in dyn_idx.iter().enumerate() {
            let kr = &kinv[d * nd..(d + 1) * nd];
            for j in 0..nd {
                let (mut g1, mut g2, mut g3) = (0.0, 0.0, 0.0);
                for (i, &kv) in kr.iter().enumerate() {
                    let (mv, cv) = (m_dd[i * nd + j], c_dd[i * nd + j]);
                    g1 += kv * ((4.0 / (h * h)) * mv + (2.0 / h) * cv);
                    g2 += kv * ((4.0 / h) * mv + cv);
                    g3 += kv * mv;
                }
                self.m.gcat[r * w + j] = g1;
                self.m.gcat[r * w + nd + j] = g2;
                self.m.gcat[r * w + 2 * nd + j] = g3;
            }
            let pick =
                |v: &[f64]| -> f64 { kr.iter().zip(&dyn_idx).map(|(&kv, &rj)| kv * v[rj]).sum() };
            self.m.fp_k[r] = pick(&l.fp_r);
            self.m.tg_k[r] = pick(&l.tg_r);
            if self.has_lam0 {
                self.m.lam0_k[r] = pick(&l.lam0_r);
            }
            for k in 0..nc {
                let pc = &self.m.out[(nt + 1 + k) * nr..(nt + 2 + k) * nr];
                self.m.kp[r * nc + k] = pick(pc);
            }
            if let Some(u) = self.m.uni.as_mut() {
                for (j, &rj) in dyn_idx.iter().enumerate() {
                    u.kinv[r * nr + rj] = kr[j];
                }
            }
            col[d] = 0.0;
        }
        // what `new` derives: the outputs and the stepped modes straight from the state
        let m = &self.m;
        for i in 0..ny {
            let o = &m.out[i * nr..(i + 1) * nr];
            let row = &mut self.ycat[i * w..(i + 1) * w];
            row.iter_mut().for_each(|v| *v = 0.0);
            for &r in &dyn_idx {
                axpy(row, o[r], &m.gcat[r * w..(r + 1) * w]);
            }
            self.y_fp[i] = dot(o, &m.fp_k);
            self.y_tg[i] = dot(o, &m.tg_k);
            if self.has_lam0 {
                self.y_lam0[i] = dot(o, &m.lam0_k);
            }
        }
        for (d, &r) in dyn_idx.iter().enumerate() {
            self.qcat[d * w..(d + 1) * w].copy_from_slice(&m.gcat[r * w..(r + 1) * w]);
            self.q_fp[d] = m.fp_k[r];
            self.q_tg[d] = m.tg_k[r];
            if self.has_lam0 {
                self.q_lam0[d] = m.lam0_k[r];
            }
        }
        // by contact: the massless modes' share of the outputs is kept from the first time
        if self.ykp_q.is_empty() {
            self.ykp_q = self.ykp_t.clone();
            for k in 0..nc {
                for (d, &r) in dyn_idx.iter().enumerate() {
                    col[d] = self.kp_t[k * nr + r];
                }
                for i in 0..ny {
                    let o = &m.out[i * nr..(i + 1) * nr];
                    let s: f64 = dyn_idx.iter().zip(&col).map(|(&r, &c)| o[r] * c).sum();
                    self.ykp_q[k * ny + i] -= s;
                }
            }
        }
        for k in 0..nc {
            for (d, &r) in dyn_idx.iter().enumerate() {
                let v = m.kp[r * nc + k];
                self.kp_t[k * nr + r] = v;
                self.kpd_t[k * nd + d] = v;
                col[d] = v;
            }
            for i in 0..ny {
                let o = &m.out[i * nr..(i + 1) * nr];
                let s: f64 = dyn_idx.iter().zip(&col).map(|(&r, &c)| o[r] * c).sum();
                self.ykp_t[k * ny + i] = self.ykp_q[k * ny + i] + s;
            }
        }
        // the contacts' factors were the old matrices'
        self.lus.clear();
        self.lu_used.clear();
        self.refactors += 1;
        l.pad_a = a;
        self.m.live = Some(l);
    }

    pub fn state(&self) -> ShellState {
        let nd = self.nd;
        ShellState {
            q: self.q_full.clone(),
            v: self.x[nd..2 * nd].to_vec(),
            acc: self.x[2 * nd..].to_vec(),
            active: self.active.clone(),
            vol: self.vol,
            steps: self.steps,
            n_step: self.n_step,
            lip_lost: self.lip_lost,
            tip_gap: self.tip_gap.clone(),
        }
    }

    /// One tube step under the pressure difference dp (mouth minus the slit's): (the slit's
    /// area m^2, the pumped flow m^3/s), `sub` reed steps with dp held. `last`: the run's last
    /// step (every mode's q is kept for the state).
    pub fn step(&mut self, dp: f64, tongue: f64, last: bool) -> (f64, f64) {
        // the lip at run time: its press now; the pad's place, every so many steps
        let mut moved = None;
        if let Some(l) = &self.m.live {
            let i = l.i0 + self.i_run;
            self.press = l.press_t[i.min(l.press_t.len() - 1)];
            if i.is_multiple_of(l.every) {
                let a = l.pad_t[i.min(l.pad_t.len() - 1)];
                if (a - l.pad_a).abs() > l.eps {
                    moved = Some(a);
                }
            }
        }
        if let Some(a) = moved {
            self.refactor(a);
        }
        self.i_run += 1;
        let sub = self.m.sub;
        let log_now = self
            .m
            .log
            .as_ref()
            .is_some_and(|l| self.n_step.is_multiple_of(l.every as u64));
        let mut area = 0.0;
        let mut swept = 0.0;
        for s in 0..sub {
            let full = self.m.uni.is_some()
                || (self.steps + 1).is_multiple_of(16)
                || (s + 1 == sub && (log_now || last));
            let (a, u) = self.once(dp, tongue, full);
            area = a;
            swept += u;
        }
        if log_now {
            self.log_row(area);
        }
        self.n_step += 1;
        (area, swept / sub as f64)
    }

    /// One reed step. `full`: every mode's q is wanted after it (the massless ones' too).
    fn once(&mut self, dp: f64, tongue: f64, full: bool) -> (f64, f64) {
        let (nr, nc, nt, nd, ny) = (self.m.nr, self.m.nc, self.m.nt, self.nd, self.ny);
        let w = 3 * nd;
        let h = self.m.h;
        let tg = tongue > 0.0;
        // the outputs and the stepped modes, free of new contact forces
        for i in 0..ny {
            let mut v = dp * self.y_fp[i] + dot(&self.ycat[i * w..(i + 1) * w], &self.x);
            if tg {
                v += tongue * self.y_tg[i];
            }
            if self.has_lam0 {
                v += self.y_lam0[i];
            }
            self.y[i] = v;
        }
        for d in 0..nd {
            let mut v = dp * self.q_fp[d] + dot(&self.qcat[d * w..(d + 1) * w], &self.x);
            if tg {
                v += tongue * self.q_tg[d];
            }
            if self.has_lam0 {
                v += self.q_lam0[d];
            }
            self.qn[d] = v;
        }
        // the lips pushing only (at their press now): the force less the glued spring's,
        // from the last q
        let uni_on = self.m.uni.is_some();
        let press = self.press;
        if let Some(u) = &self.m.uni {
            self.f_uni.iter_mut().for_each(|v| *v = 0.0);
            for lip in &u.lips {
                for (gi, ((&c0, &kw), &on)) in lip.c0.iter().zip(&lip.kw).zip(&lip.on).enumerate() {
                    let b = &lip.b[gi * nr..(gi + 1) * nr];
                    let c = c0 + dot(b, &self.q_full);
                    let f = -0.5 * kw * ((c + press).max(0.0) - on * c);
                    if f != 0.0 {
                        axpy(&mut self.f_uni, f, b);
                    }
                }
            }
            for r in 0..nr {
                self.dq_uni[r] = dot(&u.kinv[r * nr..(r + 1) * nr], &self.f_uni);
            }
            for i in 0..ny {
                self.y[i] += dot(&self.m.out[i * nr..(i + 1) * nr], &self.dq_uni);
            }
            for (d, &r) in self.m.dyn_idx.iter().enumerate() {
                self.qn[d] += self.dq_uni[r];
            }
        }
        // the contacts: a damped penalty, implicit within the active set
        let mut gmin = f64::INFINITY;
        for k in 0..nc {
            let v = self.m.rest_c[k] + self.y[nt + 1 + k];
            self.g_free[k] = v;
            gmin = gmin.min(v);
        }
        if self.n_active > 0 || gmin < self.m.near {
            for k in 0..nc {
                if self.g_free[k] < 0.0 {
                    self.active[k] = true;
                }
            }
            self.n_active = self.active.iter().filter(|&&a| a).count();
        }
        self.ia.clear();
        self.lam.clear();
        if self.n_active > 0 {
            let v = &self.x[nd..2 * nd];
            for k in 0..nc {
                let gc = self.m.rest_c[k] + self.yc[k];
                let pv = dot(&self.pcd[k * nd..(k + 1) * nd], v);
                self.b_damp[k] = self.m.c_contact[k] * ((2.0 / h) * gc + pv);
            }
            self.stats[0] += 1;
            for _ in 0..20 {
                self.ia.clear();
                self.ia.extend((0..nc).filter(|&k| self.active[k]));
                self.lam.clear();
                if self.ia.is_empty() {
                    break;
                }
                self.stats[1] += 1;
                self.stats[2] += self.ia.len() as u64;
                // the factors of the sets met lately are kept: the band's vertices flicker, and
                // a step's solves walk the same few sets as the last step's
                self.lu_clock += 1;
                let slot = match self.lus.iter().position(|l| l.key == self.ia) {
                    Some(s) => s,
                    None => {
                        self.stats[3] += 1;
                        let s = if self.lus.len() < LU_SLOTS {
                            self.lus.push(Lu::default());
                            self.lu_used.push(0);
                            self.lus.len() - 1
                        } else {
                            let oldest = self.lu_used.iter().enumerate().min_by_key(|&(_, &u)| u);
                            oldest.map_or(0, |(i, _)| i)
                        };
                        let ykp_t = &self.ykp_t;
                        self.lus[s].factor(&self.ia, &self.m.kappa, |k| {
                            &ykp_t[k * ny + nt + 1..(k + 1) * ny]
                        });
                        s
                    }
                };
                self.lu_used[slot] = self.lu_clock;
                for &k in &self.ia {
                    self.lam
                        .push(-self.m.kappa[k] * self.g_free[k] + self.b_damp[k]);
                }
                self.lus[slot].solve(&mut self.lam);
                self.g.copy_from_slice(&self.g_free);
                for (&k, &l) in self.ia.iter().zip(&self.lam) {
                    axpy(&mut self.g, l, &self.ykp_t[k * ny + nt + 1..(k + 1) * ny]);
                }
                self.act_new.copy_from_slice(&self.active);
                for (&k, &l) in self.ia.iter().zip(&self.lam) {
                    if l < 0.0 {
                        self.act_new[k] = false;
                    }
                }
                for k in 0..nc {
                    if !self.active[k] && self.g[k] < 0.0 {
                        self.act_new[k] = true;
                    }
                }
                if self.act_new == self.active {
                    break;
                }
                self.active.copy_from_slice(&self.act_new);
            }
            // (ia, lam) are one solve's: the set it was solved on
            self.active.iter_mut().for_each(|a| *a = false);
            for (j, &k) in self.ia.iter().enumerate() {
                let l = self.lam[j].max(0.0);
                self.lam[j] = l;
                if l > 0.0 {
                    axpy(&mut self.y, l, &self.ykp_t[k * ny..(k + 1) * ny]);
                    axpy(&mut self.qn, l, &self.kpd_t[k * nd..(k + 1) * nd]);
                    self.active[k] = true;
                }
            }
            self.n_active = self.active.iter().filter(|&&a| a).count();
        }
        // every mode's new q, from the old state (before it moves on)
        if full {
            for r in 0..nr {
                let mut v = dp * self.m.fp_k[r] + dot(&self.m.gcat[r * w..(r + 1) * w], &self.x);
                if tg {
                    v += tongue * self.m.tg_k[r];
                }
                if self.has_lam0 {
                    v += self.m.lam0_k[r];
                }
                if uni_on {
                    v += self.dq_uni[r];
                }
                self.q_full[r] = v;
            }
            for (&k, &l) in self.ia.iter().zip(&self.lam) {
                if l > 0.0 {
                    axpy(&mut self.q_full, l, &self.kp_t[k * nr..(k + 1) * nr]);
                }
            }
            for (d, &r) in self.m.dyn_idx.iter().enumerate() {
                self.q_full[r] = self.qn[d];
            }
        }
        // Newmark's update of the stepped modes
        let (xq, rest) = self.x.split_at_mut(nd);
        let (xv, xa) = rest.split_at_mut(nd);
        for d in 0..nd {
            let dq = self.qn[d] - xq[d];
            let vn = (2.0 / h) * dq - xv[d];
            let an = (4.0 / (h * h)) * dq - (4.0 / h) * xv[d] - xa[d];
            xq[d] = self.qn[d];
            xv[d] = vn;
            xa[d] = an;
        }
        self.yc.copy_from_slice(&self.y[nt + 1..]);
        let vol = self.y[nt];
        let u_swept = -(vol - self.vol) / h;
        self.vol = vol;
        self.steps += 1;
        if self.steps.is_multiple_of(16) {
            self.lip_lost = self.lip_lost.max(self.lip_margin());
        }
        let mut area = 0.0;
        for i in 0..nt {
            let gap = self.m.tip_rest[i] + self.y[i];
            self.tip_gap[i] = gap;
            area += self.m.tip_w[i] * gap.max(0.0);
        }
        area *= 2.0;
        if let Some((a, c)) = self.m.side_leak {
            area += a * area / (area + c);
        }
        (area, u_swept)
    }

    /// The share of the lips' rest contact force whose patch has let go (`ShellReed.lip_margin`).
    fn lip_margin(&self) -> f64 {
        let nr = self.m.nr;
        let mut out = 0.0f64;
        for lip in &self.m.margin {
            if lip.c0.is_empty() {
                continue;
            }
            let (mut num, mut den) = (0.0, 0.0);
            for (gi, (&c0, &kw)) in lip.c0.iter().zip(&lip.kw).enumerate() {
                let c = c0 + dot(&lip.b[gi * nr..(gi + 1) * nr], &self.q_full);
                num += kw * (-c).max(0.0);
                den += kw * c0;
            }
            out = out.max(num / den);
        }
        out
    }

    fn log_row(&mut self, area: f64) {
        let Some(l) = &self.m.log else { return };
        let (nr, nd) = (self.m.nr, self.nd);
        let uni = self.m.uni.is_some();
        let (mut f, mut gone, mut total, mut rest) = (0.0, 0.0, 0.0, 0.0);
        for (gi, ((&c0, &kw), &on)) in l.lip.c0.iter().zip(&l.lip.kw).zip(&l.lip.on).enumerate() {
            let c = c0 + self.press + dot(&l.lip.b[gi * nr..(gi + 1) * nr], &self.q_full);
            total += kw * on;
            rest += kw * on * c0;
            if uni {
                f += kw * c.max(0.0);
                if c <= 0.0 {
                    gone += kw * on;
                }
            } else {
                f += kw * on * c;
                gone += kw * on * (-c).max(0.0);
            }
        }
        let v = &self.x[nd..2 * nd];
        let mut pv2 = 0.0;
        let (mut mp, mut mt) = (0.0, 0.0);
        for d in 0..nd {
            pv2 += v[d] * dot(&l.pad_p2[d * nd..(d + 1) * nd], v);
            mp += l.c_d[d] * v[d] * v[d];
            mt += v[d] * v[d];
        }
        let lg = &mut self.log;
        lg.f_lip.push(f);
        lg.letgo.push(gone / if uni { total } else { rest });
        lg.pad_v2.push(pv2);
        lg.pad_w.push(dot(&l.pad_wq, &self.q_full));
        lg.mode_p.push(mp);
        lg.mode_t.push(mt);
        lg.area.push(area);
    }
}

/// The reed alone under a given pressure difference per tube step: (area, pumped flow) per step.
pub fn run_reed(sh: &mut Shell, dp: &[f64], tongue: &[f64]) -> (Vec<f64>, Vec<f64>) {
    let n = dp.len();
    let (mut area, mut swept) = (vec![0.0; n], vec![0.0; n]);
    for i in 0..n {
        let (a, u) = sh.step(dp[i], tongue[i], i + 1 == n);
        area[i] = a;
        swept[i] = u;
    }
    (area, swept)
}

/// The bassoon's tube around the reed (`bassoon_reed.simulate`'s constants).
#[derive(Deserialize)]
pub struct Bassoon {
    /// The bore, the holes (always radiating) and the bell; `hole_inj0/1` are not read (the
    /// nodes' kp can move with a chimney's volume).
    pub tube: Tube,
    /// The closed chimneys' branches: their holes, masses, compliances, resistances.
    pub br_hole: Vec<usize>,
    pub br_m: Vec<f64>,
    pub br_c: Vec<f64>,
    pub br_r: Vec<f64>,
    /// The moving chimneys (`chimney_cells`): their holes, the inner mass, the volume's
    /// compliance, the wall's resistance, the outer mass; the open area past which the hole is
    /// today's open hole; the branch's volume (blended onto the bore as the cover opens).
    pub mv_hole: Vec<usize>,
    pub mv_ma: Vec<f64>,
    pub mv_c: Vec<f64>,
    pub mv_r: Vec<f64>,
    pub mv_mb: Vec<f64>,
    pub mv_open_m2: Vec<f64>,
    pub mv_dv_m3: Vec<f64>,
    /// The nodes' volumes with the moving chimneys shut (read only with moving chimneys), and
    /// dt rho c^2: kp = kp_num / vol.
    pub vol: Vec<f64>,
    pub kp_num: f64,
    /// The flow law (`BassoonReed`'s): rho, the flow coefficient, the recovery, the closure
    /// smoothing (x s0), the rest area, the slit's Poiseuille term and the blades' share of its
    /// drop, Grothe's residual flow.
    pub rho: f64,
    pub cf: f64,
    pub inv_sc2: f64,
    pub recovery_floor: f64,
    pub smooth: f64,
    pub s0: f64,
    pub slit_k: f64,
    pub slit_share: f64,
    pub leak_a: f64,
    pub leak_b: f64,
    pub leak_ramp_pa: f64,
    /// The probe's node and its weight on the next one.
    pub probe: Option<(usize, f64)>,
}

impl Bassoon {
    pub fn check(&self) -> Result<(), String> {
        self.tube.check()?;
        let (nn, nh) = (self.tube.nn, self.tube.nh);
        let (nb, nm) = (self.br_hole.len(), self.mv_hole.len());
        let ok = self.tube.radiation
            && [self.br_m.len(), self.br_c.len(), self.br_r.len()] == [nb; 3]
            && [
                self.mv_ma.len(),
                self.mv_c.len(),
                self.mv_r.len(),
                self.mv_mb.len(),
                self.mv_open_m2.len(),
                self.mv_dv_m3.len(),
            ] == [nm; 6]
            && self.br_hole.iter().chain(&self.mv_hole).all(|&h| h < nh)
            && (nm == 0 || self.vol.len() == nn)
            && self.probe.is_none_or(|(j, _)| j + 1 < nn);
        if ok {
            Ok(())
        } else {
            Err("bassoon: the model's arrays don't match its sizes".into())
        }
    }
}

pub struct BassoonOut {
    /// n x nh, row-major: each hole's outward flow (a moving chimney's: what leaves its orifice).
    pub holes: Vec<f64>,
    pub bell: Vec<f64>,
    pub mouthpiece: Vec<f64>,
    /// The intake's flow area (m^2) and its flow (m^3/s).
    pub reed: Vec<f64>,
    pub flow: Vec<f64>,
    pub probe: Vec<f64>,
}

/// `bassoon_reed.simulate`'s loop with the shell reed. ``mouth``, ``tongue``: n; ``area``: nh
/// (the fingering held) or n x nh, row-major.
pub fn run(b: &Bassoon, sh: &mut Shell, mouth: &[f64], tongue: &[f64], area: &[f64]) -> BassoonOut {
    let t = &b.tube;
    let (nn, nh, nk, dt) = (t.nn, t.nh, t.nk, t.dt);
    let nc = nn - 1;
    let n = mouth.len();
    let one_row = area.len() == nh;
    let mut kp = t.kp.clone();
    let kp0 = kp[0];
    let mut p = vec![0.0; nn];
    let mut q = vec![0.0; nc];
    let mut m = vec![0.0; nk * nc];
    let mut u = vec![0.0; nh];
    let mut phi_o = vec![0.0; nh];
    let mut mh = vec![0.0; nk * nh];
    let (mut ph, mut lo, mut gr, mut kh) =
        (vec![0.0; nh], vec![0.0; nh], vec![0.0; nh], vec![0.0; nh]);
    let nb = b.br_hole.len();
    let (mut u_br, mut v_br) = (vec![0.0; nb], vec![0.0; nb]);
    let nm = b.mv_hole.len();
    let (mut ua, mut px, mut ub) = (vec![0.0; nm], vec![0.0; nm], vec![0.0; nm]);
    let (mut uo, mut phi_m, mut wm) = (vec![0.0; nm], vec![0.0; nm], vec![0.0; nm]);
    let mut mh_m = vec![0.0; nk * nm];
    let mut w_last = vec![-1.0; nm];
    let mut inj = vec![0.0; nn];
    let mut u_bell = 0.0f64;
    let mut dpc = 0.0f64;
    let mut out = BassoonOut {
        holes: vec![0.0; n * nh],
        bell: vec![0.0; n],
        mouthpiece: vec![0.0; n],
        reed: vec![0.0; n],
        flow: vec![0.0; n],
        probe: if b.probe.is_some() {
            vec![0.0; n]
        } else {
            Vec::new()
        },
    };
    for i in 0..n {
        let ar = if one_row {
            &area[..nh]
        } else {
            &area[i * nh..(i + 1) * nh]
        };
        // The bore's flows.
        let mut dq = [0.0f64; 8];
        for c in 0..nc {
            let qc = q[c];
            for (k, d) in dq.iter_mut().enumerate().take(nk) {
                let mi = &mut m[k * nc + c];
                *d = qc - *mi;
                *mi += t.km[k] * *d;
            }
            let mut v = qc * t.c0[c];
            v -= t.c1[c] * (p[c + 1] - p[c]);
            let mut sum = t.c2[c] * dq[0];
            for (k, d) in dq.iter().enumerate().take(nk).skip(1) {
                sum += t.c2[k * nc + c] * d;
            }
            v -= sum;
            q[c] = v;
        }
        // The holes.
        if nm > 0 {
            let mut changed = false;
            for k in 0..nm {
                let hh = b.mv_hole[k];
                u[hh] = uo[k]; // today's open hole steps on its own state
                wm[k] = (ar[hh].max(1e-14) / b.mv_open_m2[k]).clamp(0.0, 1.0);
                changed |= wm[k] != w_last[k];
            }
            if changed {
                // the blended share's chimney volume on the bore
                for k in 0..nm {
                    let j = t.hole_j[b.mv_hole[k]];
                    for node in [j, j + 1] {
                        let mut vol = b.vol[node];
                        for k2 in 0..nm {
                            let h2 = b.mv_hole[k2];
                            let j2 = t.hole_j[h2];
                            if j2 == node {
                                vol += t.hole_w0[h2] * b.mv_dv_m3[k2] * wm[k2];
                            } else if j2 + 1 == node {
                                vol += t.hole_w1[h2] * b.mv_dv_m3[k2] * wm[k2];
                            }
                        }
                        kp[node] = b.kp_num / vol;
                    }
                }
                w_last.copy_from_slice(&wm);
            }
        }
        for hh in 0..nh {
            let j = t.hole_j[hh];
            let phh = t.hole_w0[hh] * p[j] + t.hole_w1[hh] * p[j + 1];
            let ah = ar[hh].max(1e-14);
            let l = t.rho_outer * t.hole_b[hh] / ah;
            let k_h = t.loss_rho / (2.0 * ah * ah);
            let g = 1.0 / (ah / t.rho_c + dt / l);
            let li = t.l_in[hh];
            let uh = u[hh];
            let un = if t.viscous {
                let mut sum = t.rk_h[hh] * mh[hh];
                for k in 1..nk {
                    sum += t.rk_h[k * nh + hh] * mh[k * nh + hh];
                }
                let un = (li * uh / dt + phh + g * phi_o[hh] / l + sum)
                    / (li / dt + k_h * uh.abs() + g + t.r_visc[hh]);
                for k in 0..nk {
                    let x = &mut mh[k * nh + hh];
                    *x += t.km_h[k] * (un - *x);
                }
                un
            } else {
                (li * uh / dt + phh + g * phi_o[hh] / l) / (li / dt + k_h * uh.abs() + g)
            };
            phi_o[hh] += dt * g * (un - phi_o[hh] / l);
            u[hh] = un;
            ph[hh] = phh;
            lo[hh] = l;
            gr[hh] = g;
            kh[hh] = k_h;
        }
        // The closed chimneys' mode, symplectic Euler.
        for k in 0..nb {
            let hh = b.br_hole[k];
            u_br[k] = (b.br_m[k] * u_br[k] / dt + ph[hh] - v_br[k] / b.br_c[k])
                / (b.br_m[k] / dt + b.br_r[k]);
            v_br[k] += dt * u_br[k];
        }
        // The moving chimneys: the inner mass, the outer, then the volume.
        for k in 0..nm {
            let hh = b.mv_hole[k];
            uo[k] = u[hh];
            ua[k] = (b.mv_ma[k] * ua[k] / dt + ph[hh] - px[k]) / (b.mv_ma[k] / dt + b.mv_r[k]);
            let (l, g) = (lo[hh], gr[hh]);
            if t.viscous {
                let mut sum = t.rk_h[hh] * mh_m[k];
                for c in 1..nk {
                    sum += t.rk_h[c * nh + hh] * mh_m[c * nm + k];
                }
                ub[k] = (b.mv_mb[k] * ub[k] / dt + px[k] + g * phi_m[k] / l + sum)
                    / (b.mv_mb[k] / dt + kh[hh] * ub[k].abs() + g + t.r_visc[hh]);
                for c in 0..nk {
                    let x = &mut mh_m[c * nm + k];
                    *x += t.km_h[c] * (ub[k] - *x);
                }
            } else {
                ub[k] = (b.mv_mb[k] * ub[k] / dt + px[k] + g * phi_m[k] / l)
                    / (b.mv_mb[k] / dt + kh[hh] * ub[k].abs() + g);
            }
            phi_m[k] += dt * g * (ub[k] - phi_m[k] / l);
            px[k] += dt * (ua[k] - ub[k]) / b.mv_c[k];
            u[hh] = (1.0 - wm[k]) * ua[k] + wm[k] * uo[k]; // the bore feels the blend
        }
        // The reed, from the constriction's pressure difference at step i.
        let pm = mouth[i];
        let (s, u_swept) = sh.step(dpc, tongue[i], i + 1 == n);
        // Pressures to step i + 1.
        for k in 1..nn - 1 {
            p[k] -= kp[k] * (q[k] - q[k - 1]);
        }
        if nh > 0 {
            inj.iter_mut().for_each(|x| *x = 0.0);
            for hh in 0..nh {
                let j = t.hole_j[hh];
                inj[j] += kp[j] * t.hole_w0[hh] * u[hh];
                inj[j + 1] += kp[j + 1] * t.hole_w1[hh] * u[hh];
            }
            for k in 0..nn {
                p[k] -= inj[k];
            }
            if nb > 0 {
                inj.iter_mut().for_each(|x| *x = 0.0);
                for k in 0..nb {
                    let hh = b.br_hole[k];
                    let j = t.hole_j[hh];
                    inj[j] += kp[j] * t.hole_w0[hh] * u_br[k];
                    inj[j + 1] += kp[j + 1] * t.hole_w1[hh] * u_br[k];
                }
                for k in 0..nn {
                    p[k] -= inj[k];
                }
            }
        }
        let pn0 = p[nn - 1];
        let pn1 = (pn0 + t.kpn * (q[nn - 2] - u_bell - t.beta * pn0 / 2.0)) / t.den_n;
        let u_bell_new = u_bell + t.beta * (pn0 + pn1);
        let bell_out = 0.5 * (u_bell + u_bell_new) + pn1 / t.r_bell;
        u_bell = u_bell_new;
        p[nn - 1] = pn1;
        // The first node with the reed's flow, implicit: p0' = base + kp0 q.
        let base = p[0] + kp0 * (u_swept - q[0]);
        let d = pm - base;
        let se = if s > 0.0 {
            s * s / (s + b.smooth * b.s0)
        } else {
            0.0
        };
        // Grothe's residual flow in parallel: the intake's solve with the node's gain kq and
        // drop dq in place of kp0 and d.
        let (mut kq, mut dd) = (kp0, d);
        let leaky = b.leak_a > 0.0 && d > 0.0;
        let mut ql = 0.0;
        if leaky {
            ql = b.leak_b * (d / b.leak_ramp_pa).min(1.0);
            kq = kp0 / (1.0 + kp0 * b.leak_a);
            dd = (d - kp0 * ql) / (1.0 + kp0 * b.leak_a);
        }
        let mut qr;
        if se > 1e-13 && dd != 0.0 {
            let inv_s2 = 1.0 / (b.cf * b.cf * se * se);
            let gq = if dd > 0.0 {
                (inv_s2 - b.inv_sc2).max(b.recovery_floor * inv_s2)
            } else {
                inv_s2
            };
            let aa = 0.5 * b.rho * gq;
            if b.slit_k > 0.0 {
                // Poiseuille's R in series, implicit with the node
                let rv = b.slit_k / (se * se * se);
                let kk = kp0 + rv;
                qr = (2.0 * d.abs() / (kk + (kk * kk + 4.0 * aa * d.abs()).sqrt())).copysign(d);
                dpc = 0.5 * b.rho * qr * qr.abs() * inv_s2 + b.slit_share * rv * qr;
            } else {
                qr = (2.0 * dd.abs() / (kq + (kq * kq + 4.0 * aa * dd.abs()).sqrt())).copysign(dd);
                dpc = 0.5 * b.rho * qr * qr.abs() * inv_s2;
            }
        } else {
            qr = 0.0;
            dpc = dd;
        }
        if leaky {
            qr += b.leak_a * dpc + ql;
        }
        p[0] = base + kp0 * qr;
        let row = &mut out.holes[i * nh..(i + 1) * nh];
        row.copy_from_slice(&u);
        for k in 0..nm {
            // a moving chimney radiates what leaves its orifice
            row[b.mv_hole[k]] = (1.0 - wm[k]) * ub[k] + wm[k] * uo[k];
        }
        out.bell[i] = bell_out;
        out.mouthpiece[i] = p[0];
        out.reed[i] = se.max(0.0);
        out.flow[i] = qr;
        if let Some((jp, ap)) = b.probe {
            out.probe[i] = (1.0 - ap) * p[jp] + ap * p[jp + 1];
        }
    }
    out
}
