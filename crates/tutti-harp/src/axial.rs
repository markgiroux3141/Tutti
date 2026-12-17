//! The axial force at the board end of a sounding string (`coupled.axial_force`, Woodhouse 2023
//! Eqs. 14-15 with his clamped end): the uniform stretch plus the longitudinal modes' dynamic part,
//! driven by the transverse slopes k_n x_n(t), solved by FFT as the Python reference does.

use std::collections::HashMap;
use std::f64::consts::PI;
use std::sync::{Arc, Mutex};

use faer::c64;
use rustfft::{Fft, FftPlanner};

use crate::strings::HarpString;

/// Slopes per polarization: rows of k_n x_n(t) per mode, each of the same length.
pub type Rows = [Vec<Vec<f64>>; 2];

/// FFT plans by size, shared.
type Planned = (FftPlanner<f64>, HashMap<(usize, bool), Arc<dyn Fft<f64>>>);

#[derive(Clone)]
pub struct Plans {
    inner: Arc<Mutex<Planned>>,
}

impl Default for Plans {
    fn default() -> Plans {
        Plans {
            inner: Arc::new(Mutex::new((FftPlanner::new(), HashMap::new()))),
        }
    }
}

impl Plans {
    pub fn get(&self, n: usize, inverse: bool) -> Arc<dyn Fft<f64>> {
        let mut g = self.inner.lock().expect("fft plans");
        if let Some(f) = g.1.get(&(n, inverse)) {
            return f.clone();
        }
        let f = if inverse {
            g.0.plan_fft_inverse(n)
        } else {
            g.0.plan_fft_forward(n)
        };
        g.1.insert((n, inverse), f.clone());
        f
    }
}

/// The real FFTs of two real signals (zero-padded to `n_pad`) by one complex FFT: their half
/// spectra (n_pad / 2 + 1 each).
pub fn rfft2(a: &[f64], b: &[f64], n_pad: usize, plans: &Plans) -> (Vec<c64>, Vec<c64>) {
    let mut buf: Vec<c64> = (0..n_pad)
        .map(|i| {
            c64::new(
                a.get(i).copied().unwrap_or(0.0),
                b.get(i).copied().unwrap_or(0.0),
            )
        })
        .collect();
    plans.get(n_pad, false).process(&mut buf);
    let half = n_pad / 2 + 1;
    let mut fa = Vec::with_capacity(half);
    let mut fb = Vec::with_capacity(half);
    for k in 0..half {
        let x = buf[k];
        let y = buf[(n_pad - k) % n_pad].conj();
        fa.push((x + y) * 0.5);
        fb.push((x - y) * c64::new(0.0, -0.5));
    }
    (fa, fb)
}

/// numpy's `irfft(spec, n_pad)` (the first `n` samples).
pub fn irfft(spec: &[c64], n_pad: usize, n: usize, plans: &Plans) -> Vec<f64> {
    let half = n_pad / 2 + 1;
    let mut buf = vec![c64::new(0.0, 0.0); n_pad];
    buf[..half].copy_from_slice(&spec[..half]);
    // numpy ignores the imaginary parts of the DC and Nyquist bins
    buf[0].im = 0.0;
    if n_pad.is_multiple_of(2) {
        buf[n_pad / 2].im = 0.0;
    }
    for k in half..n_pad {
        buf[k] = buf[n_pad - k].conj();
    }
    plans.get(n_pad, true).process(&mut buf);
    let scale = 1.0 / n_pad as f64;
    buf[..n].iter().map(|c| c.re * scale).collect()
}

/// The samples of a string's past slopes its axial force starts from (`coupled.pre_roll_n`).
pub fn pre_roll_n(s: &HarpString, fs: f64) -> usize {
    let d = s.stiff_diameter_m();
    let w1 = PI * (s.youngs_modulus_pa * PI * d * d / 4.0 / s.mu).sqrt() / s.length_m;
    ((0.4f64).min(9.2 / (0.5 * w1 * s.eta_long())) * fs) as usize
}

/// The past slopes `pre` and the piece's `rows` end to end in time, the mode counts padded.
pub fn join(pre: &Rows, rows: &Rows) -> Rows {
    let mut out: Rows = [Vec::new(), Vec::new()];
    for p in 0..2 {
        let top = pre[p].len().max(rows[p].len());
        let n_pre = pre[p].first().map(|r| r.len()).unwrap_or(pre_len(pre));
        let n_now = rows[p].first().map(|r| r.len()).unwrap_or(rows_len(rows));
        for j in 0..top {
            let mut r = Vec::with_capacity(n_pre + n_now);
            match pre[p].get(j) {
                Some(x) => r.extend_from_slice(x),
                None => r.resize(n_pre, 0.0),
            }
            match rows[p].get(j) {
                Some(x) => r.extend_from_slice(x),
                None => r.resize(n_pre + n_now, 0.0),
            }
            out[p].push(r);
        }
    }
    out
}

fn pre_len(r: &Rows) -> usize {
    r.iter()
        .find_map(|p| p.first().map(|x| x.len()))
        .unwrap_or(0)
}

fn rows_len(r: &Rows) -> usize {
    pre_len(r)
}

/// The last `pre_roll_n` samples of a string's slopes (`coupled._history`).
pub fn history(s: &HarpString, rows: &Rows, fs: f64) -> Rows {
    let n = pre_roll_n(s, fs);
    let mut out: Rows = [Vec::new(), Vec::new()];
    for p in 0..2 {
        for r in &rows[p] {
            let lo = r.len().saturating_sub(n);
            out[p].push(r[lo..].to_vec());
        }
    }
    out
}

/// String `s`'s axial force at the board (`n` samples at `fs`) from its slopes `rows`; `pre` the
/// slopes just before (the longitudinal modes then enter the piece in the motion its past drove).
/// `n_pre`: `pre`'s length in samples, which a polarization with no modes doesn't carry.
pub fn axial_force(
    s: &HarpString,
    rows: &Rows,
    fs: f64,
    n: usize,
    pre: Option<(&Rows, usize)>,
    plans: &Plans,
) -> Vec<f64> {
    if let Some((pr, n_pre)) = pre
        && n_pre > 0
    {
        let joined = join_n(pr, n_pre, rows, n);
        return axial_force(s, &joined, fs, n_pre + n, None, plans)[n_pre..].to_vec();
    }
    let n_pad = 1usize << ((n + (0.2 * fs) as usize) as f64).log2().ceil() as u32;
    let val = 1.0 / (n_pad as f64 * (1.0 / fs));
    let half = n_pad / 2 + 1;
    let om: Vec<f64> = (0..half).map(|k| 2.0 * PI * (k as f64 * val)).collect();
    let ea = s.ea();
    let t = s.tension_n();
    let (cl2, ct2) = (ea / s.mu, t / s.mu);
    let mut stretch = vec![0.0; n];
    for p in 0..2 {
        for r in &rows[p] {
            for (a, x) in stretch.iter_mut().zip(r) {
                *a += x * x;
            }
        }
    }
    let drive: Vec<f64> = stretch.iter().map(|x| (ea - t) / 4.0 * x).collect();
    let fade: Vec<f64> = (0..n_pad - n)
        .map(|i| 0.5 * (1.0 + (PI * i as f64 / (n_pad - n) as f64).cos()))
        .collect();
    // the longitudinal modes' drives, j = 1, 2, ... below Nyquist
    let mut gs: Vec<(f64, Vec<f64>)> = Vec::new();
    let mut j = 1usize;
    loop {
        let wj = j as f64 * PI * cl2.sqrt() / s.length_m;
        if wj > PI * fs {
            break;
        }
        let mut sj = vec![0.0; n];
        for p in 0..2 {
            let kx = &rows[p];
            let nm = kx.len();
            if j < nm {
                for a in 0..nm - j {
                    let (x, y) = (&kx[a], &kx[a + j]);
                    for (o, (u, v)) in sj.iter_mut().zip(x.iter().zip(y)) {
                        *o += 2.0 * u * v;
                    }
                }
            }
            if 2 <= j && j <= 2 * nm {
                let lo = 1.max(j.saturating_sub(nm));
                let hi = (j - 1).min(nm);
                for a in lo..=hi {
                    let (x, y) = (&kx[a - 1], &kx[j - a - 1]);
                    for (o, (u, v)) in sj.iter_mut().zip(x.iter().zip(y)) {
                        *o += u * v;
                    }
                }
            }
        }
        let c = -(j as f64 * PI / (4.0 * s.length_m)) * (cl2 - ct2);
        let g0 = c * sj[0];
        let mut g: Vec<f64> = sj.iter().map(|x| c * x - g0).collect();
        let last = *g.last().unwrap_or(&0.0);
        g.extend(fade.iter().map(|f| last * f));
        gs.push((wj, g));
        j += 1;
    }
    let (mut f3, _) = rfft2(&drive, &[], n_pad, plans);
    let eta = s.eta_long();
    let add = |wj: f64, jj: usize, spec: &[c64], f3: &mut [c64]| {
        let sigma_j = 0.5 * wj * eta;
        let coef = ea * (jj as f64 * PI / s.length_m);
        for k in 0..half {
            let h = c64::new(1.0, 0.0) / c64::new(wj * wj - om[k] * om[k], 2.0 * sigma_j * om[k])
                - 1.0 / (wj * wj);
            f3[k] += coef * h * spec[k];
        }
    };
    let mut k = 0;
    while k < gs.len() {
        if k + 1 < gs.len() {
            let (fa, fb) = rfft2(&gs[k].1, &gs[k + 1].1, n_pad, plans);
            add(gs[k].0, k + 1, &fa, &mut f3);
            add(gs[k + 1].0, k + 2, &fb, &mut f3);
            k += 2;
        } else {
            let (fa, _) = rfft2(&gs[k].1, &[], n_pad, plans);
            add(gs[k].0, k + 1, &fa, &mut f3);
            k += 1;
        }
    }
    irfft(&f3, n_pad, n, plans)
}

/// `join` with the lengths given (a polarization without modes has no rows to read them from).
fn join_n(pre: &Rows, n_pre: usize, rows: &Rows, n: usize) -> Rows {
    let mut out: Rows = [Vec::new(), Vec::new()];
    for p in 0..2 {
        let top = pre[p].len().max(rows[p].len());
        for j in 0..top {
            let mut r = Vec::with_capacity(n_pre + n);
            match pre[p].get(j) {
                Some(x) => r.extend_from_slice(x),
                None => r.resize(n_pre, 0.0),
            }
            match rows[p].get(j) {
                Some(x) => r.extend_from_slice(x),
                None => r.resize(n_pre + n, 0.0),
            }
            out[p].push(r);
        }
    }
    out
}
