//! The brass time loop (docs/brass/TRUMPET_PLAN.md, TP1; the Python reference is
//! `tutti/brass/lips.py`'s `_run_python`, which builds everything here from the horn's network
//! and checks this port against its own loop: `tests/brass/test_trumpet_lips.py`).
//!
//! Per sample, as the reference: the cells' flows (trapezoidal wall loss on the constant part,
//! explicit high-passed loss states), the valves' port cells (their orifice mass and
//! Borda-Carnot's loss, implicit; shut ports carry nothing), the lips' displacement (a centred
//! step, the contact's spring and damping when they overlap), the nodes' pressures, the bell's
//! radiation load (L || R, trapezoidal), the cup with the lips' Bernoulli flow solved implicitly
//! (p0' = base + kp0 U) and the flow the lips' motion sweeps.

use serde::Deserialize;

#[derive(Deserialize, Clone)]
pub struct Lip {
    pub mu: f64,
    pub q: f64,
    pub width_m: f64,
    pub k_m_hz: f64,
    pub h_max_m: f64,
    pub smooth_m: f64,
    pub h_offset_m: f64,
    pub area_exp: f64,
    pub contact_k: f64,
    pub contact_q: f64,
    pub swept_m: f64,
    #[serde(default)]
    pub stiff_m: f64,
    // The two-dimensional lip (swing_len_m > 0).
    #[serde(default)]
    pub mu_hz: f64,
    #[serde(default)]
    pub swing_len_m: f64,
    #[serde(default)]
    pub thick_m: f64,
    #[serde(default)]
    pub x_rest_m: f64,
    #[serde(default = "one")]
    pub swing_ratio: f64,
    #[serde(default)]
    pub q_swing: f64,
    #[serde(default)]
    pub q_closed: f64,
    #[serde(default = "one")]
    pub chan_closed: f64,
    #[serde(default)]
    pub swing_sweep_m: f64,
    // The air in the lip channel (lips.py's Lip: both 0, the quasi-static jet bit for bit).
    #[serde(default)]
    pub chan_inert_m: f64,
    #[serde(default)]
    pub chan_viscous: f64,
    // The swing opens the aperture, a = h + swing_open (x - x_rest) (0: the opening alone, bit
    // for bit), and the share kept of the lever (p_m - p) x on the opening (1: Adachi & Sato's).
    #[serde(default)]
    pub swing_open: f64,
    #[serde(default = "one")]
    pub lever: f64,
    // The contact's switches timed inside the step (lips.py's Lip.contact_timed; 0: on whole
    // samples, bit for bit).
    #[serde(default)]
    pub contact_timed: f64,
}

/// Air's dynamic viscosity, Pa s (air.py's AIR_VISCOSITY).
const AIR_VISCOSITY: f64 = 1.8e-5;

fn one() -> f64 {
    1.0
}

fn max_substeps() -> usize {
    64
}

fn w_max() -> f64 {
    30_000.0
}

#[derive(Deserialize)]
pub struct BrassModel {
    pub dt: f64,
    pub nn: usize,
    pub left: Vec<usize>,
    pub right: Vec<usize>,
    pub kp: Vec<f64>,
    pub c0: Vec<f64>,
    pub c1: Vec<f64>,
    /// nk x nc, row-major.
    pub c2: Vec<f64>,
    pub km: Vec<f64>,
    /// The ports' cells.
    pub pc: Vec<usize>,
    pub end: usize,
    pub r_bell: f64,
    pub beta: f64,
    pub kpn: f64,
    pub den_n: f64,
    pub lip: Lip,
    /// Nonlinear propagation's scale (0: the linear horn) and the steepening's layout
    /// (`tutti/brass/steepen.py`).
    #[serde(default)]
    pub nl: f64,
    #[serde(default)]
    pub steep: Option<SteepModel>,
    /// The bell's fitted admittance in place of the L || R (`tutti/brass/radiation.py`).
    #[serde(default)]
    pub load: Option<EndLoad>,
    /// A slide: cells and nodes whose coefficients follow a per-sample extension
    /// (`tutti/brass/trombone_slide.py`, whose Python loop is the reference). None: the horn's
    /// own coefficients, bit for bit.
    #[serde(default)]
    pub slide: Option<SlideModel>,
}

/// The slide's coefficients tabulated over its extension (a uniform grid `ext0 + k dext`,
/// k < `nk_ext`), linearly interpolated per sample: the slide's cells' c0, c1, c2 and its
/// nodes' kp (the stretched cells' masses, volumes and loss scales at each extension).
#[derive(Deserialize)]
pub struct SlideModel {
    pub cells: Vec<usize>,
    pub nodes: Vec<usize>,
    pub ext0: f64,
    pub dext: f64,
    pub nk_ext: usize,
    /// nk_ext x cells, row-major.
    pub c0: Vec<f64>,
    pub c1: Vec<f64>,
    /// nk_ext x nk x cells, row-major.
    pub c2: Vec<f64>,
    /// nk_ext x nodes, row-major.
    pub kp: Vec<f64>,
    /// The slide's cell length (m) per extension (nk_ext), for the steepening's lengths
    /// (`SteepModel::slide_n`); empty: the steepening's layout is held.
    #[serde(default)]
    pub lens: Vec<f64>,
}

impl SlideModel {
    fn check(&self, nn: usize, nc: usize, nk: usize, end: usize) -> Result<(), String> {
        let ncs = self.cells.len();
        let nns = self.nodes.len();
        let k = self.nk_ext;
        if k < 2 || self.dext.is_nan() || self.dext <= 0.0 {
            return Err("brass_run: the slide's grid needs two extensions and a step".into());
        }
        if self.c0.len() != k * ncs
            || self.c1.len() != k * ncs
            || self.c2.len() != k * nk * ncs
            || self.kp.len() != k * nns
            || (!self.lens.is_empty() && self.lens.len() != k)
        {
            return Err("brass_run: the slide's tables don't match".into());
        }
        if self.cells.iter().any(|&c| c >= nc)
            || self.nodes.iter().any(|&j| j >= nn || j == 0 || j == end)
        {
            return Err(
                "brass_run: a slide index past the network (or the cup's, the end's)".into(),
            );
        }
        Ok(())
    }
}

/// The end node's load as a trapezoidal state space (`radiation.Load.discrete`):
/// U^{n+1/2} = cm . x + g (p^n + p^{n+1}), x <- m x + n (p^n + p^{n+1}).
#[derive(Deserialize)]
pub struct EndLoad {
    /// m's nonzeros (block diagonal: a block per branch), as (row, column, value).
    pub mi: Vec<usize>,
    pub mj: Vec<usize>,
    pub mv: Vec<f64>,
    pub n: Vec<f64>,
    pub cm: Vec<f64>,
    pub g: f64,
}

impl BrassModel {
    pub fn check(&self) -> Result<(), String> {
        let nc = self.left.len();
        let nk = self.km.len();
        if self.right.len() != nc || self.c0.len() != nc || self.c1.len() != nc {
            return Err("brass_run: cell arrays differ in length".into());
        }
        if nk > NK {
            return Err(format!("brass_run: at most {NK} loss states"));
        }
        if self.c2.len() != nk * nc || self.kp.len() != self.nn || self.end >= self.nn {
            return Err("brass_run: node / loss arrays don't match".into());
        }
        if self.nl != 0.0 {
            match &self.steep {
                Some(st) => st.check(self.nn, nc)?,
                None => return Err("brass_run: nl without the steepening's layout".into()),
            }
        }
        if let Some(ld) = &self.load {
            let ns = ld.n.len();
            if ld.cm.len() != ns
                || ld.mj.len() != ld.mi.len()
                || ld.mv.len() != ld.mi.len()
                || ld.mi.iter().chain(&ld.mj).any(|&k| k >= ns)
            {
                return Err("brass_run: the end load's arrays don't match".into());
            }
        }
        if self.left.iter().chain(&self.right).any(|&j| j >= self.nn)
            || self.pc.iter().any(|&c| c >= nc)
        {
            return Err("brass_run: an index past the network".into());
        }
        if let Some(sl) = &self.slide {
            sl.check(self.nn, nc, nk, self.end)?;
        }
        Ok(())
    }
}

pub struct BrassInputs<'a> {
    pub pm: &'a [f64],
    pub tongue: &'a [f64],
    pub lip_hz: &'a [f64],
    /// n x ports, row-major.
    pub port_mass: &'a [f64],
    pub port_k: &'a [f64],
    pub shut: &'a [u8],
    /// The lips' width (m) and mass law (`Lip.mu_hz`) per sample, in place of the lip's own:
    /// an embouchure that changes inside a take (the horn's low register,
    /// `tutti/brass/horn_embouchure.py`, whose Python loop is the reference). None: the
    /// lip's own, bit for bit.
    pub embouchure: Option<(&'a [f64], &'a [f64])>,
    /// The slide's extension (m) per sample, with the model's `slide` (None: no slide).
    pub slide: Option<&'a [f64]>,
}

pub struct BrassOutputs {
    pub bell: Vec<f64>,
    pub mouthpiece: Vec<f64>,
    pub lips: Vec<f64>,
    pub h: Vec<f64>,
    pub flow: Vec<f64>,
    pub swing: Vec<f64>,
}

pub fn run(m: &BrassModel, inp: &BrassInputs) -> BrassOutputs {
    let n = inp.pm.len();
    let nn = m.nn;
    let nc = m.left.len();
    let nk = m.km.len();
    let np = m.pc.len();
    let dt = m.dt;
    let lip = &m.lip;
    // The lips' width and mass law: the lip's own, or the take's per sample (`embouchure`).
    let g0 = (2.0 / RHO).sqrt();
    let mut width = lip.width_m;
    let mut mu_hz = lip.mu_hz;
    let mut gflow = width * g0;
    let kp0 = m.kp[0];
    let exp2 = lip.area_exp == 2.0;
    let ex1 = lip.area_exp - 1.0;
    let hs = lip.smooth_m;
    let mut sw = width * lip.swept_m / dt;
    let two = lip.swing_len_m > 0.0;
    let mut swx = width * lip.swing_sweep_m / dt;
    let qx = if lip.q_swing > 0.0 {
        lip.q_swing
    } else {
        lip.q
    };
    let g_open = if two { lip.swing_open } else { 0.0 };
    let mut x = lip.x_rest_m;
    let mut x_prev = lip.x_rest_m;
    let unsteady = lip.chan_inert_m > 0.0 || lip.chan_viscous > 0.0;
    let inert = RHO * lip.chan_inert_m / dt;
    let visc = lip.chan_viscous * 12.0 * AIR_VISCOSITY * lip.thick_m;
    let mut v_jet = 0.0_f64;
    let timed = lip.contact_timed != 0.0;
    let mut ap_last = f64::NAN;
    let mut mu = lip.mu;
    let e = m.end;

    // Per cell, packed: its nodes, coefficients and loss states side by side (the reference's
    // rows padded with zeros to NK: + 0 * dq leaves the sums unchanged).
    let mut cells: Vec<Cell> = (0..nc)
        .map(|c| {
            let mut c2 = [0.0; NK];
            for (k, v) in c2.iter_mut().enumerate().take(nk) {
                *v = m.c2[k * nc + c];
            }
            Cell {
                l: m.left[c],
                r: m.right[c],
                c0: m.c0[c],
                c1: m.c1[c],
                c2,
            }
        })
        .collect();
    let mut km = [0.0; NK];
    km[..nk].copy_from_slice(&m.km);
    // The nodes' kp (the slide's follow its extension).
    let mut kpv = m.kp.clone();
    let slide = match (&m.slide, inp.slide) {
        (Some(sm), Some(tr)) => Some((sm, tr)),
        _ => None,
    };
    let mut ext_now = f64::NAN;
    let mut p = vec![0.0f64; nn];
    let mut q = vec![0.0f64; nc];
    let mut q_new = vec![0.0f64; nc];
    let mut dp = vec![0.0f64; nc];
    let mut ms = vec![[0.0f64; NK]; nc];
    let mut div = vec![0.0f64; nn];
    let mut dl = vec![0.0f64; nn];
    // Nonlinear propagation: the travelling waves' steepening.
    let mut steep = match (&m.steep, m.nl != 0.0) {
        (Some(st), true) => Some(Steep::new(st, dt)),
        _ => None,
    };
    let mut u_bell = 0.0f64;
    let ns = m.load.as_ref().map_or(0, |ld| ld.n.len());
    let mut xl = vec![0.0f64; ns];
    let mut xl_new = vec![0.0f64; ns];
    let mut h = f64::NAN;
    let mut h_prev = f64::NAN;
    let mut out = BrassOutputs {
        bell: vec![0.0; n],
        mouthpiece: vec![0.0; n],
        lips: vec![0.0; n],
        h: vec![0.0; n],
        flow: vec![0.0; n],
        swing: vec![0.0; n],
    };
    let tau = 2.0 * std::f64::consts::PI;
    for i in 0..n {
        let fl = inp.lip_hz[i];
        let w = tau * fl;
        if let Some((ws, ms)) = inp.embouchure {
            width = ws[i];
            mu_hz = ms[i];
            gflow = width * g0;
            sw = width * lip.swept_m / dt;
            swx = width * lip.swing_sweep_m / dt;
        }
        let mut hrest = (lip.k_m_hz / fl.max(1.0)).min(lip.h_max_m);
        if lip.h_offset_m != 0.0 {
            hrest += lip.h_offset_m;
        }
        if h.is_nan() {
            h = hrest;
            h_prev = hrest;
        }
        // The slide at this step: its cells' and nodes' coefficients at the extension.
        if let Some((sm, tr)) = slide {
            let ext = tr[i];
            if ext != ext_now {
                ext_now = ext;
                let t = ((ext - sm.ext0) / sm.dext).clamp(0.0, (sm.nk_ext - 1) as f64);
                let k = (t.floor() as usize).min(sm.nk_ext - 2);
                let f = t - k as f64;
                let ncs = sm.cells.len();
                let nns = sm.nodes.len();
                for (a, &c) in sm.cells.iter().enumerate() {
                    let (i0, i1) = (k * ncs + a, (k + 1) * ncs + a);
                    let cl = &mut cells[c];
                    cl.c0 = sm.c0[i0] + f * (sm.c0[i1] - sm.c0[i0]);
                    cl.c1 = sm.c1[i0] + f * (sm.c1[i1] - sm.c1[i0]);
                    for j in 0..nk {
                        let (j0, j1) = ((k * nk + j) * ncs + a, ((k + 1) * nk + j) * ncs + a);
                        cl.c2[j] = sm.c2[j0] + f * (sm.c2[j1] - sm.c2[j0]);
                    }
                }
                for (a, &jn) in sm.nodes.iter().enumerate() {
                    let (i0, i1) = (k * nns + a, (k + 1) * nns + a);
                    kpv[jn] = sm.kp[i0] + f * (sm.kp[i1] - sm.kp[i0]);
                }
                if let (false, Some(st)) = (sm.lens.is_empty(), steep.as_mut()) {
                    st.slide_len(sm.lens[k] + f * (sm.lens[k + 1] - sm.lens[k]));
                }
            }
        }
        // Flows from the pressures at step i.
        for (((cl, s), (qn, dpc)), &qc) in cells
            .iter()
            .zip(ms.iter_mut())
            .zip(q_new.iter_mut().zip(dp.iter_mut()))
            .zip(q.iter())
        {
            let d = p[cl.r] - p[cl.l];
            *dpc = d;
            let mut loss = 0.0;
            for k in 0..NK {
                let dq = qc - s[k];
                s[k] += km[k] * dq;
                loss += cl.c2[k] * dq;
            }
            *qn = cl.c0 * qc - cl.c1 * d - loss;
        }
        let row = i * np;
        for j in 0..np {
            let c = m.pc[j];
            if inp.shut[row + j] != 0 {
                q_new[c] = 0.0;
            } else {
                let qp = q[c];
                let pmj = inp.port_mass[row + j];
                q_new[c] = (pmj * qp - dt * dp[c]) / (pmj + dt * inp.port_k[row + j] * qp.abs());
            }
        }
        if let Some(st) = steep.as_mut() {
            // The waves' steepening (p at step i, q_new at i + 1/2).
            st.apply(&mut p, &mut q_new);
        }
        std::mem::swap(&mut q, &mut q_new);
        // The lips, from the pressure difference at step i.
        let p0 = p[0];
        let pm = inp.pm[i] * (1.0 - inp.tongue[i]);
        if mu_hz > 0.0 {
            mu = mu_hz / fl.max(1.0);
        }
        let mut force;
        // The aperture at step i: the opening, and what the swing opens (swing_open).
        let mut ap = if g_open == 0.0 {
            h
        } else {
            h + g_open * (x - lip.x_rest_m)
        };
        // Timed: the share of the step the lips touch (the crossing on the line through the
        // aperture's last two samples) and the overlap's mean over the step.
        let (mut c_on, mut ap_on) = (0.0, 0.0);
        if timed {
            let dv = if ap_last.is_nan() {
                0.0
            } else {
                (ap - ap_last).abs()
            };
            c_on = if dv > 0.0 {
                (0.5 - ap / dv).clamp(0.0, 1.0)
            } else if ap < 0.0 {
                1.0
            } else {
                0.0
            };
            ap_on = if c_on >= 1.0 {
                ap
            } else {
                -0.5 * dv * c_on * c_on
            };
            ap_last = ap;
        }
        if two {
            // The swing, then the opening from the swing's position at step i.
            let wx = w * lip.swing_ratio;
            let mut gx = 0.5 * (wx / qx) * dt;
            let mut fx = (pm - p0) / mu - wx * wx * (x - lip.x_rest_m);
            if timed {
                if g_open != 0.0 && lip.contact_k > 0.0 && c_on > 0.0 {
                    fx -= g_open * lip.contact_k * w * w * ap_on;
                    gx += c_on
                        * 0.5
                        * g_open
                        * g_open
                        * (w * lip.contact_k.sqrt() / lip.contact_q)
                        * dt;
                }
            } else if g_open != 0.0 && lip.contact_k > 0.0 && ap < 0.0 {
                // The contact through the same geometry (damping on each coordinate's own
                // velocity: the cross terms are left out).
                fx -= g_open * lip.contact_k * w * w * ap;
                gx += 0.5 * g_open * g_open * (w * lip.contact_k.sqrt() / lip.contact_q) * dt;
            }
            let x_new = (2.0 * x - (1.0 - gx) * x_prev + dt * dt * fx) / (1.0 + gx);
            let pch = if timed {
                p0 * (1.0 - c_on * (1.0 - lip.chan_closed))
            } else if ap > 0.0 {
                p0
            } else {
                lip.chan_closed * p0
            };
            force = 2.0 * ((pm - p0) * x * lip.lever + lip.thick_m * pch) / (lip.swing_len_m * mu);
            force -= w * w * (h - hrest);
            x_prev = x;
            x = x_new;
        } else {
            force = (pm - p0) / mu - w * w * (h - hrest);
        }
        let mut hg = 0.5 * (w / lip.q) * dt;
        if timed {
            if lip.q_closed > 0.0 {
                hg += c_on * (0.5 * (w / lip.q_closed) * dt - hg);
            }
        } else if lip.q_closed > 0.0 && ap < 0.0 {
            hg = 0.5 * (w / lip.q_closed) * dt;
        }
        if lip.stiff_m > 0.0 {
            let xs = (h - hrest) / lip.stiff_m;
            force -= w * w * (h - hrest) * xs * xs;
        }
        if timed {
            if lip.contact_k > 0.0 && c_on > 0.0 {
                force -= lip.contact_k * w * w * ap_on;
                hg += c_on * 0.5 * (w * lip.contact_k.sqrt() / lip.contact_q) * dt;
            }
        } else if lip.contact_k > 0.0 && ap < 0.0 {
            force -= lip.contact_k * w * w * ap;
            hg += 0.5 * (w * lip.contact_k.sqrt() / lip.contact_q) * dt;
        }
        let h_new = (2.0 * h - (1.0 - hg) * h_prev + dt * dt * force) / (1.0 + hg);
        h_prev = h;
        h = h_new;
        // ... and at step i + 1, for the flow.
        ap = if g_open == 0.0 {
            h
        } else {
            h + g_open * (x - lip.x_rest_m)
        };
        // Pressures to step i + 1.
        let pn0 = p[e];
        // bincount(right) - bincount(left), as the reference sums them.
        div.iter_mut().for_each(|d| *d = 0.0);
        dl.iter_mut().for_each(|d| *d = 0.0);
        for (cl, &qc) in cells.iter().zip(q.iter()) {
            div[cl.r] += qc;
            dl[cl.l] += qc;
        }
        for ((pj, &kpj), (&a, &b)) in p.iter_mut().zip(&kpv).zip(div.iter().zip(&dl)) {
            *pj += kpj * (a - b);
        }
        let pn1 = if let Some(ld) = &m.load {
            let u0 = ld.cm.iter().zip(&xl).map(|(a, b)| a * b).sum::<f64>() + ld.g * pn0;
            let pn1 = (p[e] - m.kpn * u0) / (1.0 + m.kpn * ld.g);
            out.bell[i] = u0 + ld.g * pn1;
            let sp = pn0 + pn1;
            for (xr, &nr) in xl_new.iter_mut().zip(&ld.n) {
                *xr = nr * sp;
            }
            for ((&r, &c), &v) in ld.mi.iter().zip(&ld.mj).zip(&ld.mv) {
                xl_new[r] += v * xl[c];
            }
            std::mem::swap(&mut xl, &mut xl_new);
            pn1
        } else {
            let pn1 = (p[e] - m.kpn * (u_bell + m.beta * pn0 / 2.0)) / m.den_n;
            let u_bell_new = u_bell + m.beta * (pn0 + pn1);
            out.bell[i] = 0.5 * (u_bell + u_bell_new) + pn1 / m.r_bell;
            u_bell = u_bell_new;
            pn1
        };
        p[e] = pn1;
        // The cup with the lips' flow, implicit.
        let mut base = p[0];
        if sw != 0.0 {
            base += kp0 * sw * (h - h_prev);
        }
        if swx != 0.0 {
            base += kp0 * swx * (x - x_prev);
        }
        let d = pm - base;
        let mut hh = if ap > 0.0 { ap } else { 0.0 };
        if exp2 {
            if hs > 0.0 {
                hh = hh * hh / (hh + hs);
            }
        } else if hh > 0.0 {
            hh *= (hh / (hh + hs)).powf(ex1);
        }
        let u_lip = if unsteady {
            // a v|v| + b v = c for the jet's velocity (a = rho / 2), implicit
            if hh > 1e-9 {
                let sa = width * hh;
                let b = kp0 * sa + inert + visc / (hh * hh);
                let c = d + inert * v_jet;
                v_jet = (2.0 * c.abs() / (b + (b * b + 2.0 * RHO * c.abs()).sqrt())).copysign(c);
                sa * v_jet
            } else {
                v_jet = 0.0;
                0.0
            }
        } else if hh > 1e-9 && d != 0.0 {
            let gg = gflow * hh;
            (2.0 * d.abs() / (kp0 + (kp0 * kp0 + 4.0 * d.abs() / (gg * gg)).sqrt())).copysign(d)
        } else {
            0.0
        };
        p[0] = base + kp0 * u_lip;
        out.mouthpiece[i] = p[0];
        out.lips[i] = hh;
        out.h[i] = ap;
        out.flow[i] = u_lip;
        out.swing[i] = x;
    }
    out
}

/// `steepen.tube`'s straight lossless tube (the steepening's checks): cells `left` j -> j + 1,
/// node 0 driven, the last node ended by `r_end`; the pressure at `probes` per step.
#[derive(Deserialize)]
pub struct TubeModel {
    pub n: usize,
    pub kp: Vec<f64>,
    /// dt / the cells' acoustic mass.
    pub c1: f64,
    pub r_end: f64,
    pub probes: Vec<usize>,
    pub steep: Option<SteepModel>,
}

pub fn tube_run(m: &TubeModel, drive: &[f64]) -> Vec<f64> {
    let n = m.n;
    let mut p = vec![0.0f64; n + 1];
    let mut q = vec![0.0f64; n];
    let mut q_new = vec![0.0f64; n];
    let mut div = vec![0.0f64; n + 1];
    let mut steep = m.steep.as_ref().map(|st| Steep::new(st, st.dt_tube));
    let np = m.probes.len();
    let mut out = vec![0.0f64; np * drive.len()];
    for (i, &d) in drive.iter().enumerate() {
        p[0] = d;
        for j in 0..n {
            q_new[j] = q[j] - m.c1 * (p[j + 1] - p[j]);
        }
        if let Some(st) = steep.as_mut() {
            st.apply(&mut p, &mut q_new);
        }
        std::mem::swap(&mut q, &mut q_new);
        // bincount(right) - bincount(left), as the reference sums them.
        for (j, dv) in div.iter_mut().enumerate() {
            let inflow = if j > 0 { q[j - 1] } else { 0.0 };
            let outflow = if j < n { q[j] } else { 0.0 };
            *dv = inflow - outflow;
        }
        let p_end = p[n];
        for j in 0..=n {
            p[j] += m.kp[j] * div[j];
        }
        p[n] = (p_end + m.kp[n] * div[n]) / (1.0 + m.kp[n] / m.r_end);
        for (k, &j) in m.probes.iter().enumerate() {
            out[k * drive.len() + i] = p[j];
        }
    }
    out
}

const RHO: f64 = 1.2;
/// The wall loss's high-passed states per cell (the reference's LOSS_CORNERS_HZ: 3).
const NK: usize = 4;

/// The steepening's layout and constants (`steepen.py`'s `Layout` and `Steepener`).
#[derive(Deserialize)]
pub struct SteepModel {
    pub node: Vec<usize>,
    pub lo: Vec<usize>,
    pub hi: Vec<usize>,
    pub interior: Vec<u8>,
    pub inv_len: Vec<f64>,
    pub zc: Vec<f64>,
    pub ua: Vec<usize>,
    pub ub: Vec<i64>,
    pub cells: Vec<usize>,
    pub ck: Vec<usize>,
    pub face: Vec<u8>,
    pub dx_min: f64,
    pub a: f64,
    pub mean_a: f64,
    pub cfl_max: f64,
    pub mp_alpha: f64,
    pub mp_eps: f64,
    #[serde(default = "max_substeps")]
    pub max_substeps: usize,
    /// The guard on the w the flux sees (`steepen.W_MAX_PA`).
    #[serde(default = "w_max")]
    pub w_max: f64,
    /// The step, for `tube_run` only (`run` takes the model's).
    #[serde(default)]
    pub dt_tube: f64,
    /// A slide's entries (`trombone_slide.steep_slide`): how many of each entry's two cells
    /// are the slide's, and the other's length, so its 1 / length follows the slide's cell
    /// length per sample (`Steep::slide_len`). Empty: the lengths are held.
    #[serde(default)]
    pub slide_n: Vec<f64>,
    #[serde(default)]
    pub fixed_len: Vec<f64>,
}

impl SteepModel {
    pub fn check(&self, nn: usize, nc: usize) -> Result<(), String> {
        let k = self.node.len();
        let same = [
            self.lo.len(),
            self.hi.len(),
            self.interior.len(),
            self.inv_len.len(),
            self.zc.len(),
            self.ua.len(),
            self.ub.len(),
            self.face.len(),
        ];
        if same.iter().any(|&n| n != k)
            || self.ck.len() != self.cells.len()
            || self.slide_n.len() != self.fixed_len.len()
            || (!self.slide_n.is_empty() && self.slide_n.len() != k)
        {
            return Err("brass_run: the steepening's arrays differ in length".into());
        }
        let bad = self.node.iter().any(|&j| j >= nn)
            || self.ua.iter().any(|&c| c >= nc)
            || self.ub.iter().any(|&c| c >= nc as i64)
            || self.cells.iter().any(|&c| c >= nc)
            || self.ck.iter().any(|&j| j + 1 >= k)
            || (0..k).any(|j| self.lo[j] > j || self.hi[j] < j || self.hi[j] >= k)
            || self.zc.iter().any(|&z| z.is_nan() || z <= 0.0)
            || self.dx_min.is_nan()
            || self.dx_min <= 0.0
            || self.cfl_max.is_nan()
            || self.cfl_max <= 0.0;
        if bad {
            return Err("brass_run: the steepening's layout is inconsistent".into());
        }
        Ok(())
    }
}

/// The steepening's state and step (`steepen.Steepener.apply`, step for step).
struct Steep<'a> {
    m: &'a SteepModel,
    dt: f64,
    /// Each entry's 1 / length: the model's, or following a slide (`slide_len`).
    inv_len: Vec<f64>,
    wbar: [Vec<f64>; 2],
    w: Vec<f64>,
    w1: Vec<f64>,
    wc: Vec<f64>,
    r: Vec<f64>,
    fp: Vec<f64>,
    fm: Vec<f64>,
    fc: Vec<f64>,
    d: [Vec<f64>; 2],
    du: Vec<f64>,
    /// Per face (between entries k and k + 1): k and its stencil, entries k-2 .. k+3 clamped
    /// to the chain.
    faces: Vec<(usize, [usize; 6])>,
}

/// numpy's sign (0 at 0), branchless (the signs of differences change unpredictably).
#[inline(always)]
fn sgn(x: f64) -> f64 {
    ((x > 0.0) as u8 as f64) - ((x < 0.0) as u8 as f64)
}

#[inline(always)]
fn minmod(a: f64, b: f64) -> f64 {
    0.5 * (sgn(a) + sgn(b)) * a.abs().min(b.abs())
}

#[inline(always)]
fn minmod4(a: f64, b: f64, c: f64, d: f64) -> f64 {
    let sa = sgn(a);
    0.125
        * (sa + sgn(b))
        * ((sa + sgn(c)) * (sa + sgn(d))).abs()
        * (a.abs().min(b.abs())).min(c.abs().min(d.abs()))
}

/// Suresh & Huynh's MP5 value at the face between v3 and v4 (`steepen.mp5`).
#[inline(always)]
fn mp5(v: [f64; 5], alpha: f64, eps: f64) -> f64 {
    let [v1, v2, v3, v4, v5] = v;
    let vor = (2.0 * v1 - 13.0 * v2 + 47.0 * v3 + 27.0 * v4 - 3.0 * v5) / 60.0;
    let vmp = v3 + minmod(v4 - v3, alpha * (v3 - v2));
    if (vor - v3) * (vor - vmp) <= eps {
        return vor;
    }
    let djm1 = v1 - 2.0 * v2 + v3;
    let dj = v2 - 2.0 * v3 + v4;
    let djp1 = v3 - 2.0 * v4 + v5;
    let dm4p = minmod4(4.0 * dj - djp1, 4.0 * djp1 - dj, dj, djp1);
    let dm4m = minmod4(4.0 * dj - djm1, 4.0 * djm1 - dj, dj, djm1);
    let vul = v3 + alpha * (v3 - v2);
    let vav = 0.5 * (v3 + v4);
    let vmd = vav - 0.5 * dm4p;
    let vlc = v3 + 0.5 * (v3 - v2) + 4.0 / 3.0 * dm4m;
    let vmin = (v3.min(v4).min(vmd)).max(v3.min(vul).min(vlc));
    let vmax = (v3.max(v4).max(vmd)).min(v3.max(vul).max(vlc));
    vor + minmod(vmin - vor, vmax - vor)
}

impl<'a> Steep<'a> {
    fn new(m: &'a SteepModel, dt: f64) -> Self {
        let k = m.node.len();
        let z = || vec![0.0f64; k];
        Steep {
            m,
            dt,
            inv_len: m.inv_len.clone(),
            wbar: [z(), z()],
            w: z(),
            w1: z(),
            wc: z(),
            r: z(),
            fp: z(),
            fm: z(),
            fc: z(),
            d: [z(), z()],
            du: z(),
            faces: (0..k)
                .filter(|&j| m.face[j] != 0)
                .map(|j| {
                    let (lo, hi) = (m.lo[j] as i64, m.hi[j] as i64);
                    let at = |o: i64| (j as i64 + o).clamp(lo, hi) as usize;
                    (j, [at(-2), at(-1), at(0), at(1), at(2), at(3)])
                })
                .collect(),
        }
    }

    /// -(F_k - F_{k-1}) / L_k of one wave (`w`, or `w1` when `stage`) into `r` (s +1 left to
    /// right, -1 back).
    fn rhs(&mut self, stage: bool, s: f64) {
        let m = self.m;
        let k = m.node.len();
        let src = if stage { &self.w1 } else { &self.w };
        for (dst, &x) in self.wc.iter_mut().zip(src.iter()) {
            *dst = x.clamp(-m.w_max, m.w_max);
        }
        let w = &self.wc;
        let wmax = w.iter().fold(0.0f64, |a, &x| a.max(x.abs()));
        let alpha = m.a * wmax;
        for ((&x, fp), fm) in w.iter().zip(self.fp.iter_mut()).zip(self.fm.iter_mut()) {
            let f = s * 0.5 * m.a * x * x;
            *fp = 0.5 * (f + alpha * x);
            *fm = 0.5 * (f - alpha * x);
        }
        let (fp, fm) = (&self.fp, &self.fm);
        for &(j, [a, b, c, d, e, f]) in &self.faces {
            self.fc[j] = mp5([fp[a], fp[b], fp[c], fp[d], fp[e]], m.mp_alpha, m.mp_eps)
                + mp5([fm[f], fm[e], fm[d], fm[c], fm[b]], m.mp_alpha, m.mp_eps);
        }
        for j in 0..k {
            self.r[j] = if m.interior[j] != 0 {
                let prev = if j > 0 { self.fc[j - 1] } else { 0.0 };
                -self.inv_len[j] * (self.fc[j] - prev)
            } else {
                0.0
            };
        }
    }

    /// The slide's entries at a slide cell length `ls` (m): 2 / (n ls + the other's length).
    fn slide_len(&mut self, ls: f64) {
        let m = self.m;
        for (j, &n) in m.slide_n.iter().enumerate() {
            if n > 0.0 {
                self.inv_len[j] = 2.0 / (n * ls + m.fixed_len[j]);
            }
        }
    }

    /// `w` advanced over dt by its own steepening (SSP-RK3 substeps).
    fn burgers(&mut self, s: f64) {
        let m = self.m;
        let wmax = self
            .w
            .iter()
            .fold(0.0f64, |a, &x| a.max(x.abs()))
            .min(m.w_max);
        let n = if wmax.is_finite() {
            ((m.a * wmax * self.dt / (m.dx_min * m.cfl_max)).ceil() as usize)
                .clamp(1, m.max_substeps)
        } else {
            1
        };
        let h = self.dt / n as f64;
        for _ in 0..n {
            self.rhs(false, s);
            for j in 0..self.w.len() {
                self.w1[j] = self.w[j] + h * self.r[j];
            }
            self.rhs(true, s);
            for j in 0..self.w.len() {
                self.w1[j] = 0.75 * self.w[j] + 0.25 * (self.w1[j] + h * self.r[j]);
            }
            self.rhs(true, s);
            for j in 0..self.w.len() {
                self.w[j] = self.w[j] / 3.0 + 2.0 / 3.0 * (self.w1[j] + h * self.r[j]);
            }
        }
    }

    /// Corrects the nodes' p (at step n) and the cells' q_new (n + 1/2) in place.
    fn apply(&mut self, p: &mut [f64], q_new: &mut [f64]) {
        let m = self.m;
        let k = m.node.len();
        for (wi, s) in [(0usize, 1.0f64), (1, -1.0)] {
            for j in 0..k {
                let qa = q_new[m.ua[j]];
                let u = if m.ub[j] >= 0 {
                    let b = m.ub[j] as usize;
                    0.5 * (qa + q_new[b])
                } else {
                    qa
                };
                let w = 0.5 * (p[m.node[j]] + s * (m.zc[j] * u));
                let wac = w - self.wbar[wi][j];
                self.w[j] = wac;
                self.d[wi][j] = wac;
                self.wbar[wi][j] += m.mean_a * (w - self.wbar[wi][j]);
            }
            self.burgers(s);
            for j in 0..k {
                self.d[wi][j] = self.w[j] - self.d[wi][j];
            }
        }
        for j in 0..k {
            p[m.node[j]] += self.d[0][j] + self.d[1][j];
            self.du[j] = (self.d[0][j] - self.d[1][j]) / m.zc[j];
        }
        for (&c, &j) in m.cells.iter().zip(&m.ck) {
            q_new[c] += 0.5 * (self.du[j] + self.du[j + 1]);
        }
    }
}

struct Cell {
    l: usize,
    r: usize,
    c0: f64,
    c1: f64,
    c2: [f64; NK],
}
