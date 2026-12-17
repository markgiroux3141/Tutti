//! The harp's 47 strings joined to its body: the coupled modes (`coupled.coupled`), from the
//! body's frozen modes and ports (`tutti/strings/harp/spec.py`).
//!
//! Every string mode of every string, both polarizations, is an item; items a, b within
//! `WINDOW_HZ` couple through the body's admittance between their ports. Pairs strong against
//! their detuning are clustered and solved exactly, weaker ones added to first order (tails) and
//! second order (shifts). The eigenvectors' order and scaling inside a cluster differ from
//! LAPACK's; the modes' products (R e^{lam t} L) don't.

use faer::linalg::solvers::Solve;
use faer::{Mat, c64};
use serde::Deserialize;
use std::f64::consts::PI;

use crate::strings::{Harp, Modes, Tuning};

pub const WINDOW_HZ: f64 = 10.0;
pub const STRONG: f64 = 0.1;
pub const WEAK: f64 = 1e-3;
pub const HAND_SIGMA: f64 = 30.0;
pub const IN_PLANE: usize = 0;
pub const SIDEWAYS: usize = 1;

/// The body as the engine needs it: its modes and each string's ports.
#[derive(Deserialize, Clone, Debug)]
pub struct Body {
    pub f_hz: Vec<f64>,
    pub zeta: Vec<f64>,
    /// (94, n_modes): row 2 i the in-plane end of string i, 2 i + 1 its sideways end.
    pub ports: Vec<Vec<f64>>,
    /// (47, n_modes): each string's axial force on the board's normal.
    pub axial_ports: Vec<Vec<f64>>,
    pub rho_air: f64,
    pub c_air: f64,
}

impl Body {
    pub fn from_json(text: &str) -> Result<Body, String> {
        serde_json::from_str(text).map_err(|e| format!("harp body: {e}"))
    }

    pub fn n_modes(&self) -> usize {
        self.f_hz.len()
    }

    /// s^2 + 2 zeta w s + w^2 at s = j 2 pi f, per body mode.
    pub fn den(&self, f_hz: f64) -> Vec<c64> {
        let s = c64::new(0.0, 2.0 * PI * f_hz);
        self.f_hz
            .iter()
            .zip(&self.zeta)
            .map(|(fm, z)| {
                let wm = 2.0 * PI * fm;
                c64::new(wm * wm, 0.0) + s * s + 2.0 * z * wm * s
            })
            .collect()
    }

    /// The admittance between port shapes `ua` and `ub` at `f_hz` (`coupled._y`).
    fn y(&self, f_hz: f64, ua: &[f64], ub: &[f64]) -> c64 {
        let s = c64::new(0.0, 2.0 * PI * f_hz);
        let den = self.den(f_hz);
        let mut acc = c64::new(0.0, 0.0);
        for m in 0..ua.len() {
            acc += (ua[m] * ub[m]) / den[m];
        }
        s * acc
    }
}

/// Every string mode of every polarization, in string order then polarization.
#[derive(Clone, Debug)]
pub struct Items {
    pub string: Vec<usize>,
    pub pol: Vec<usize>,
    pub omega: Vec<f64>,
    pub sigma: Vec<f64>,
    pub gain: Vec<f64>,
    pub mass: Vec<f64>,
    /// Each string's first item and its count per polarization.
    pub start: Vec<[usize; 2]>,
    pub count: Vec<usize>,
}

impl Items {
    pub fn len(&self) -> usize {
        self.string.len()
    }

    pub fn is_empty(&self) -> bool {
        self.string.is_empty()
    }

    pub fn port(&self, a: usize) -> usize {
        2 * self.string[a] + self.pol[a]
    }

    /// The items of string `s`, polarization `pol`.
    pub fn of(&self, s: usize, pol: usize) -> std::ops::Range<usize> {
        let a = self.start[s][pol];
        a..a + self.count[s]
    }
}

/// The coupled modes: `lam` (N,), `right` as columns (per mode: (item, value)), `left` as rows
/// (per mode: (item, value)).
#[derive(Clone, Debug)]
pub struct Coupled {
    pub items: Items,
    pub modes: Vec<Modes>,
    pub lam: Vec<c64>,
    pub s_items: Vec<c64>,
    pub right: Vec<Vec<(usize, c64)>>,
    pub left: Vec<Vec<(usize, c64)>>,
    pub cluster: Vec<usize>,
    /// (per mode: (port, value)): each port's end force per unit modal amplitude.
    pub end_force: Vec<Vec<(usize, c64)>>,
    pub n_ports: usize,
    pub info: Info,
}

#[derive(Clone, Debug, Default)]
pub struct Info {
    pub pairs_kept: usize,
    pub strong_pairs: usize,
    pub clusters: usize,
    pub largest_cluster: usize,
}

fn union_find(n: usize, edges: &[(usize, usize)]) -> Vec<usize> {
    let mut parent: Vec<usize> = (0..n).collect();
    fn find(p: &mut [usize], mut x: usize) -> usize {
        while p[x] != x {
            p[x] = p[p[x]];
            x = p[x];
        }
        x
    }
    for &(a, b) in edges {
        let (ra, rb) = (find(&mut parent, a), find(&mut parent, b));
        if ra != rb {
            parent[ra.max(rb)] = ra.min(rb);
        }
    }
    (0..n).map(|x| find(&mut parent, x)).collect()
}

/// numpy's argsort(kind='stable').
fn argsort(x: &[f64]) -> Vec<usize> {
    let mut idx: Vec<usize> = (0..x.len()).collect();
    idx.sort_by(|a, b| x[*a].partial_cmp(&x[*b]).expect("finite"));
    idx
}

impl Coupled {
    /// The coupled modes of every string on the body, with the strings in `damped` held by a hand.
    pub fn build(harp: &Harp, body: &Body, tuning: &Tuning, damped: &[bool]) -> Coupled {
        let n_str = harp.strings.len();
        let modes: Vec<Modes> = (0..n_str)
            .map(|i| {
                tuning
                    .string(harp, i)
                    .modes(&harp.air, crate::strings::F_MAX_HZ)
            })
            .collect();
        let mut it = Items {
            string: Vec::new(),
            pol: Vec::new(),
            omega: Vec::new(),
            sigma: Vec::new(),
            gain: Vec::new(),
            mass: Vec::new(),
            start: Vec::new(),
            count: Vec::new(),
        };
        for (i, m) in modes.iter().enumerate() {
            let hand = if damped.get(i).copied().unwrap_or(false) {
                HAND_SIGMA
            } else {
                0.0
            };
            let gain = m.bridge_force_gain();
            let omega = m.omega();
            let mut st = [0usize; 2];
            for pol in [IN_PLANE, SIDEWAYS] {
                st[pol] = it.string.len();
                for k in 0..m.len() {
                    it.string.push(i);
                    it.pol.push(pol);
                    it.omega.push(omega[k]);
                    it.sigma.push(m.sigma[k] + hand);
                    it.gain.push(gain[k]);
                    it.mass.push(m.modal_mass_kg());
                }
            }
            it.start.push(st);
            it.count.push(m.len());
        }
        let n = it.len();
        let scale: Vec<f64> = (0..n).map(|a| it.gain[a] / it.mass[a].sqrt()).collect();
        let u = |a: usize| &body.ports[it.port(a)];
        let mut s_t = vec![c64::new(0.0, 0.0); n];
        for a in 0..n {
            let w = it.omega[a];
            let sg = it.sigma[a];
            let s_own = c64::new(-sg, (w * w - sg * sg).max(0.0).sqrt());
            let y = body.y(w / (2.0 * PI), u(a), u(a));
            s_t[a] = s_own - scale[a] * scale[a] * y / (2.0 * w * w);
        }
        // the pairs within the window
        let order = argsort(&it.omega);
        let ws: Vec<f64> = order.iter().map(|&a| it.omega[a]).collect();
        let mut pairs: Vec<(usize, usize, c64)> = Vec::new();
        let mut strong_edges: Vec<(usize, usize)> = Vec::new();
        let mut strong_flags: Vec<bool> = Vec::new();
        for i in 0..n {
            let lim = ws[i] + 2.0 * PI * WINDOW_HZ;
            let mut j = i + 1;
            while j < n && ws[j] <= lim {
                let (a, c) = (order[i], order[j]);
                let wbar = 0.5 * (it.omega[a] + it.omega[c]);
                let y = body.y(wbar / (2.0 * PI), u(a), u(c));
                let delta = -scale[a] * scale[c] * y / (2.0 * wbar * wbar);
                let detune = (s_t[a] - s_t[c]).norm();
                let ratio = delta.norm() / detune.max(1e-12);
                if ratio > WEAK {
                    let strong = ratio > STRONG;
                    pairs.push((a, c, delta));
                    strong_flags.push(strong);
                    if strong {
                        strong_edges.push((a, c));
                    }
                }
                j += 1;
            }
        }
        let comp = union_find(n, &strong_edges);
        let mut size = vec![0usize; n];
        for &c in &comp {
            size[c] += 1;
        }
        let single = |a: usize| size[comp[a]] == 1;
        let mut lam = s_t.clone();
        let mut right: Vec<Vec<(usize, c64)>> = vec![Vec::new(); n];
        let mut left: Vec<Vec<(usize, c64)>> = vec![Vec::new(); n];
        // the weak links across clusters, both directions: (member a, outsider o, Delta)
        let mut links: Vec<(usize, usize, c64)> = Vec::new();
        let mut inside: Vec<(usize, usize, c64)> = Vec::new();
        for &(a, c, d) in &pairs {
            if comp[a] == comp[c] {
                inside.push((a, c, d));
            }
        }
        for &(a, c, d) in &pairs {
            if comp[a] != comp[c] {
                links.push((a, c, d));
            }
        }
        let n_out = links.len();
        for k in 0..n_out {
            let (a, c, d) = links[k];
            links.push((c, a, d));
        }
        // singletons: second-order shift, then first-order tails
        let mut shift = vec![c64::new(0.0, 0.0); n];
        for &(a, o, d) in &links {
            if single(a) {
                shift[a] += d * d / (s_t[a] - s_t[o]);
            }
        }
        for a in 0..n {
            if single(a) {
                lam[a] = s_t[a] + shift[a];
                right[a].push((a, c64::new(1.0, 0.0)));
                left[a].push((a, c64::new(1.0, 0.0)));
            }
        }
        for &(a, o, d) in &links {
            if single(a) {
                let tail = d / (lam[a] - s_t[o]);
                right[a].push((o, tail));
                left[a].push((o, tail));
            }
        }
        // the clusters
        let mut members: std::collections::BTreeMap<usize, Vec<usize>> = Default::default();
        for a in 0..n {
            if !single(a) {
                members.entry(comp[a]).or_default().push(a);
            }
        }
        let mut largest = 0;
        for (c, mem) in &members {
            largest = largest.max(mem.len());
            let pos = |a: usize| mem.iter().position(|&m| m == a).expect("member");
            let k = mem.len();
            let mut mat = vec![c64::new(0.0, 0.0); k * k];
            for (i, &a) in mem.iter().enumerate() {
                mat[i * k + i] = s_t[a];
            }
            for &(a, b, d) in &inside {
                if comp[a] == *c {
                    let (i, j) = (pos(a), pos(b));
                    mat[i * k + j] += d;
                    mat[j * k + i] += d;
                }
            }
            let my_links: Vec<(usize, usize, c64)> = links
                .iter()
                .copied()
                .filter(|(a, _, _)| comp[*a] == *c)
                .collect();
            let mut outs: Vec<usize> = my_links.iter().map(|l| l.1).collect();
            outs.sort_unstable();
            outs.dedup();
            let mut cpl = vec![c64::new(0.0, 0.0); k * outs.len()];
            let centre = mem.iter().map(|&a| s_t[a]).sum::<c64>() / k as f64;
            if !my_links.is_empty() {
                for &(a, o, d) in &my_links {
                    let oi = outs.binary_search(&o).expect("outsider");
                    cpl[pos(a) * outs.len() + oi] += d;
                }
                for i in 0..k {
                    for j in 0..k {
                        let mut acc = c64::new(0.0, 0.0);
                        for (oi, &o) in outs.iter().enumerate() {
                            acc += cpl[i * outs.len() + oi] / (centre - s_t[o])
                                * cpl[j * outs.len() + oi];
                        }
                        mat[i * k + j] += acc;
                    }
                }
            }
            let m = Mat::<c64>::from_fn(k, k, |i, j| mat[i * k + j]);
            let evd = m.eigen().expect("a cluster's eigendecomposition");
            let (vr, ev) = (evd.U(), evd.S().column_vector());
            let lu = vr.partial_piv_lu();
            let vl = lu.solve(Mat::<c64>::identity(k, k));
            for j in 0..k {
                let mode = mem[j];
                lam[mode] = ev[j];
                for i in 0..k {
                    right[mode].push((mem[i], vr[(i, j)]));
                    left[mode].push((mem[i], vl[(j, i)]));
                }
                for (oi, &o) in outs.iter().enumerate() {
                    let mut tr = c64::new(0.0, 0.0);
                    let mut tl = c64::new(0.0, 0.0);
                    for i in 0..k {
                        tr += cpl[i * outs.len() + oi] * vr[(i, j)];
                        tl += vl[(j, i)] * cpl[i * outs.len() + oi];
                    }
                    right[mode].push((o, tr / (ev[j] - s_t[o])));
                    left[mode].push((o, tl / (ev[j] - s_t[o])));
                }
            }
        }
        // normalise the left rows so that L R has a unit diagonal
        for k in 0..n {
            let mut nrm = c64::new(0.0, 0.0);
            for &(i, lv) in &left[k] {
                for &(ri, rv) in &right[k] {
                    if ri == i {
                        nrm += lv * rv;
                    }
                }
            }
            for e in &mut left[k] {
                e.1 /= nrm;
            }
        }
        let n_ports = body.ports.len();
        let end_force = (0..n)
            .map(|k| {
                let mut acc: Vec<(usize, c64)> = Vec::new();
                for &(i, rv) in &right[k] {
                    let p = it.port(i);
                    let v = rv * scale[i];
                    match acc.iter_mut().find(|e| e.0 == p) {
                        Some(e) => e.1 += v,
                        None => acc.push((p, v)),
                    }
                }
                acc
            })
            .collect();
        let info = Info {
            pairs_kept: pairs.len(),
            strong_pairs: strong_flags.iter().filter(|s| **s).count(),
            clusters: members.len(),
            largest_cluster: largest,
        };
        Coupled {
            items: it,
            modes,
            lam,
            s_items: s_t,
            right,
            left,
            cluster: comp,
            end_force,
            n_ports,
            info,
        }
    }

    /// R @ amp: the item-space state of modal amplitudes `amp`.
    pub fn r_times(&self, amp: &[c64]) -> Vec<c64> {
        let mut z = vec![c64::new(0.0, 0.0); self.items.len()];
        for (k, col) in self.right.iter().enumerate() {
            if amp[k] == c64::new(0.0, 0.0) {
                continue;
            }
            for &(i, v) in col {
                z[i] += v * amp[k];
            }
        }
        z
    }

    /// L @ z: the modal amplitudes of item-space state `z`.
    pub fn l_times(&self, z: &[c64]) -> Vec<c64> {
        self.left
            .iter()
            .map(|row| row.iter().map(|&(i, v)| v * z[i]).sum())
            .collect()
    }

    /// The modes of string `si` (its items' and its clusters' members), sorted, and the map
    /// (rows x 2 K) from its items' state to their amplitudes (`coupled._own`).
    pub fn own(&self, si: usize) -> (Vec<usize>, Mat<c64>) {
        let kk = self.items.count[si];
        let ids: Vec<usize> = self
            .items
            .of(si, IN_PLANE)
            .chain(self.items.of(si, SIDEWAYS))
            .collect();
        let mut clusters: Vec<usize> = ids.iter().map(|&a| self.cluster[a]).collect();
        clusters.sort_unstable();
        clusters.dedup();
        let rows: Vec<usize> = (0..self.items.len())
            .filter(|&a| clusters.binary_search(&self.cluster[a]).is_ok())
            .collect();
        let nr = rows.len();
        let mut r = Mat::<c64>::zeros(nr, nr);
        for (cj, &k) in rows.iter().enumerate() {
            for &(i, v) in &self.right[k] {
                if let Ok(ri) = rows.binary_search(&i) {
                    r[(ri, cj)] += v;
                }
            }
        }
        let inv = r.partial_piv_lu().solve(Mat::<c64>::identity(nr, nr));
        let cols: Vec<usize> = ids
            .iter()
            .map(|a| rows.binary_search(a).expect("own item"))
            .collect();
        let map = Mat::<c64>::from_fn(nr, 2 * kk, |i, j| inv[(i, cols[j])]);
        (rows, map)
    }
}
