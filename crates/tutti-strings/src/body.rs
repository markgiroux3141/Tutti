//! The body seen from the bridge, as the loop steps it: a linear system diagonalized and stepped
//! exactly over a sample with the strings' force held (`engine._discretize`): q+ = lam q + beta F,
//! the bridge's displacement Re(cw . q), the sound Re(cp . q) + dp F. Optionally its own answer to
//! a vertical force at the bridge's top (`Body.bv` / `cv`), in the same eigenbasis.

use serde::{Deserialize, Serialize};

/// The body's exact diagonal step (complex parts split) and the bridge's ends.
#[derive(Deserialize, Serialize, Clone, Debug)]
pub struct Body {
    pub lam_re: Vec<f64>,
    pub lam_im: Vec<f64>,
    pub beta_re: Vec<f64>,
    pub beta_im: Vec<f64>,
    pub cw_re: Vec<f64>,
    pub cw_im: Vec<f64>,
    pub cp_re: Vec<f64>,
    pub cp_im: Vec<f64>,
    /// the force's direct part in the sound (Pa / N)
    pub dp: f64,
    /// the bridge's displacement per force held over a step, Re(cw . beta)
    pub y0: f64,
    /// the body's own answer to a vertical force at the bridge's top (`Body.bv` / `cv`; None:
    /// a vertical polarization drives the body as c times the horizontal)
    #[serde(default)]
    pub vertical: Option<Vertical>,
    /// the sound's channels W, X, Y, Z (`modal::BodySpec::leans`): toward the unit vector u the
    /// sound is W + u . (X, Y, Z); None: the body heard toward u0 only
    #[serde(default)]
    pub channels: Option<Channels>,
}

/// The channels' output rows in the step's eigenbasis, channel after channel (each `modes` long):
/// channel c is Re(cp_c . q) + dp_c F, as the sound's.
#[derive(Deserialize, Serialize, Clone, Debug)]
pub struct Channels {
    pub cp_re: Vec<f64>,
    pub cp_im: Vec<f64>,
    pub dp: Vec<f64>,
}

/// The body's answer to a vertical force at the bridge's top, in the step's eigenbasis: its drive
/// (q+ = lam q + beta F + beta_v F_v), the top's vertical displacement Re(cwv . q), and the bridge's
/// two displacements per the two forces held over a step (`y_hv`: the horizontal one per the
/// vertical force, Re(cw . beta_v); `y_vh`: the vertical one per the horizontal, Re(cwv . beta)).
#[derive(Deserialize, Serialize, Clone, Debug)]
pub struct Vertical {
    pub beta_re: Vec<f64>,
    pub beta_im: Vec<f64>,
    pub cw_re: Vec<f64>,
    pub cw_im: Vec<f64>,
    pub y_hh: f64,
    pub y_hv: f64,
    pub y_vh: f64,
    pub y_vv: f64,
}

impl Body {
    pub fn modes(&self) -> usize {
        self.lam_re.len()
    }

    pub fn check(&self) -> Result<(), String> {
        let m = self.lam_re.len();
        let mut parts = vec![
            &self.lam_im,
            &self.beta_re,
            &self.beta_im,
            &self.cw_re,
            &self.cw_im,
            &self.cp_re,
            &self.cp_im,
        ];
        if let Some(v) = &self.vertical {
            parts.extend([&v.beta_re, &v.beta_im, &v.cw_re, &v.cw_im]);
        }
        if parts.iter().any(|v| v.len() != m) {
            return Err("bowed: the body's parts differ in size".into());
        }
        if let Some(c) = &self.channels {
            let k = c.dp.len();
            if k == 0 || c.cp_re.len() != k * m || c.cp_im.len() != k * m {
                return Err("bowed: the body's channels differ in size".into());
            }
        }
        Ok(())
    }

    /// The channels' count (0: none).
    pub fn channels(&self) -> usize {
        self.channels.as_ref().map_or(0, |c| c.dp.len())
    }
}

/// The body's state as it runs.
pub struct BodyState<'a> {
    pub body: &'a Body,
    q_re: Vec<f64>,
    q_im: Vec<f64>,
}

impl<'a> BodyState<'a> {
    pub fn new(body: &'a Body) -> Self {
        let nb = body.modes();
        BodyState {
            body,
            q_re: vec![0.0; nb],
            q_im: vec![0.0; nb],
        }
    }

    /// The free step q <- lam q; returns the bridge's free displacement Re(cw . q).
    pub fn rotate(&mut self) -> f64 {
        let b = self.body;
        rotate(
            &b.lam_re,
            &b.lam_im,
            &b.cw_re,
            &b.cw_im,
            &mut self.q_re,
            &mut self.q_im,
        )
    }

    /// The bridge's force pushes the modes, q += beta f; returns Re(cp . q).
    pub fn push(&mut self, f: f64) -> f64 {
        let b = self.body;
        push(
            &b.beta_re,
            &b.beta_im,
            &b.cp_re,
            &b.cp_im,
            f,
            &mut self.q_re,
            &mut self.q_im,
        )
    }

    /// The channels after the step's push, Re(cp_c . q) + dp_c f into `out` (one per channel;
    /// nothing without channels). `f` the bridge's horizontal force the step held.
    pub fn channels(&self, f: f64, out: &mut [f64]) {
        let Some(c) = &self.body.channels else {
            return;
        };
        let n = self.q_re.len();
        for (k, o) in out.iter_mut().enumerate() {
            let (cr, ci) = (&c.cp_re[k * n..(k + 1) * n], &c.cp_im[k * n..(k + 1) * n]);
            *o = project(cr, ci, &self.q_re, &self.q_im) + c.dp[k] * f;
        }
    }

    /// The top's vertical displacement now, Re(cwv . q).
    pub fn vertical_w(&self, v: &Vertical) -> f64 {
        let mut s = 0.0;
        for b in 0..self.q_re.len() {
            s += v.cw_re[b] * self.q_re[b] - v.cw_im[b] * self.q_im[b];
        }
        s
    }

    /// Both forces push the modes, q += (beta f + beta_v fv) (numpy sums the two products
    /// first); returns Re(cp . q).
    pub fn push2(&mut self, v: &Vertical, f: f64, fv: f64) -> f64 {
        let b = self.body;
        let mut s = 0.0;
        for j in 0..self.q_re.len() {
            self.q_re[j] += b.beta_re[j] * f + v.beta_re[j] * fv;
            self.q_im[j] += b.beta_im[j] * f + v.beta_im[j] * fv;
            s += b.cp_re[j] * self.q_re[j] - b.cp_im[j] * self.q_im[j];
        }
        s
    }
}

/// q <- lam q, and Re(cw . q) (four lanes, so it vectorizes; the reference's BLAS sums in its own
/// order too).
fn rotate(lr: &[f64], li: &[f64], cr: &[f64], ci: &[f64], qr: &mut [f64], qi: &mut [f64]) -> f64 {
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

/// Re(c . q) (four lanes, as `push`'s sum).
fn project(cr: &[f64], ci: &[f64], qr: &[f64], qi: &[f64]) -> f64 {
    let n = qr.len();
    let (cr, ci, qi) = (&cr[..n], &ci[..n], &qi[..n]);
    let mut acc = [0.0f64; 4];
    let full = n - n % 4;
    for j in (0..full).step_by(4) {
        for (l, a) in acc.iter_mut().enumerate() {
            let b = j + l;
            *a += cr[b] * qr[b] - ci[b] * qi[b];
        }
    }
    for b in full..n {
        acc[0] += cr[b] * qr[b] - ci[b] * qi[b];
    }
    (acc[0] + acc[1]) + (acc[2] + acc[3])
}

/// q += beta f, and Re(cp . q) (four lanes).
fn push(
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
