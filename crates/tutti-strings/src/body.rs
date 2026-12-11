//! The body seen from the bridge, as the loop steps it: a linear system diagonalized and stepped
//! exactly over a sample with the strings' force held (`engine._discretize`): q+ = lam q + beta F,
//! the bridge's displacement Re(cw . q), the sound Re(cp . q) + dp F.

use serde::Deserialize;

/// The body's exact diagonal step (complex parts split) and the bridge's ends.
#[derive(Deserialize, Clone, Debug)]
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
}

impl Body {
    pub fn modes(&self) -> usize {
        self.lam_re.len()
    }

    pub fn check(&self) -> Result<(), String> {
        let m = self.lam_re.len();
        if [
            &self.lam_im,
            &self.beta_re,
            &self.beta_im,
            &self.cw_re,
            &self.cw_im,
            &self.cp_re,
            &self.cp_im,
        ]
        .iter()
        .any(|v| v.len() != m)
        {
            return Err("bowed: the body's parts differ in size".into());
        }
        Ok(())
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
