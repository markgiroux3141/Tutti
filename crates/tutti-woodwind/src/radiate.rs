//! A wind's sound from the tube's own sources (docs/woodwind/WINDS_RUST_PLAN.md WR1; the Python
//! reference is `tutti/woodwind/directions.py`, whose doc gives the physics): each tone hole's and
//! the bell's outward flow a monopole on the bore's axis.
//!
//! - [`abeam`]: the sound 1 m abeam of the bore's middle, `reed_rust._radiate`'s (numpy's
//!   `gradient` and `interp` followed operation for operation, so the samples are the same);
//! - [`axial`]: the sources' dipole along the axis, the channel X of the instrument's frame (x
//!   along the bore toward the bell).
//!
//! The per-source numbers (the delays and weights to the listener, the leads along the axis) are
//! frozen by Python (`directions.sources`), so nothing here reproduces Python's `math.hypot`.

use serde::Deserialize;

/// The radiating points, the holes then the bell (`directions.sources`).
#[derive(Clone, Debug, Deserialize)]
pub struct Radiation {
    /// each point's place from the bore's middle, m (for reading)
    pub x_m: Vec<f64>,
    /// its delay to the listener abeam, s
    pub delay_s: Vec<f64>,
    /// its weight there (1 m / its distance)
    pub gain: Vec<f64>,
    /// its lead toward the bell's end of the axis, s (x / c)
    pub tau_s: Vec<f64>,
    /// rho / (4 pi)
    pub scale: f64,
    /// the sample time, s
    pub dt: f64,
    /// the dipole's alignment with the sound abeam, s (1 m / c)
    pub align_s: f64,
}

impl Radiation {
    /// `nh`: the model's holes (the points are those and the bell).
    pub fn check(&self, nh: usize) -> Result<(), String> {
        let np = nh + 1;
        let ok = [
            self.x_m.len(),
            self.delay_s.len(),
            self.gain.len(),
            self.tau_s.len(),
        ] == [np; 4]
            && self.dt > 0.0;
        if ok {
            Ok(())
        } else {
            Err("winds: the radiating points don't match the model's holes".into())
        }
    }
}

/// numpy's `gradient(f, dt)` (uniform spacing, first-order edges).
fn gradient(f: &[f64], dt: f64) -> Vec<f64> {
    let n = f.len();
    let mut out = vec![0.0; n];
    if n < 2 {
        return out;
    }
    let two = 2.0 * dt;
    for i in 1..n - 1 {
        out[i] = (f[i + 1] - f[i - 1]) / two;
    }
    out[0] = (f[1] - f[0]) / dt;
    out[n - 1] = (f[n - 1] - f[n - 2]) / dt;
    out
}

/// One source's flow: hole `k`'s column of the row-major `holes` (n x nh), or the bell.
fn flow(holes: &[f64], bell: &[f64], nh: usize, k: usize) -> Vec<f64> {
    if k == nh {
        bell.to_vec()
    } else {
        (0..bell.len()).map(|i| holes[i * nh + k]).collect()
    }
}

/// The sound 1 m abeam (`reed_rust._radiate`): per source numpy's
/// `interp(t - delay, t, gradient(q), left=0)` times its weight, summed in order, times
/// rho / (4 pi). `holes`: n x nh row-major.
pub fn abeam(r: &Radiation, holes: &[f64], bell: &[f64]) -> Vec<f64> {
    let n = bell.len();
    let nh = r.delay_s.len() - 1;
    let dt = r.dt;
    let t: Vec<f64> = (0..n).map(|i| i as f64 * dt).collect();
    let mut out = vec![0.0; n];
    if n == 0 {
        return out;
    }
    for k in 0..=nh {
        let dk = gradient(&flow(holes, bell, nh, k), dt);
        // numpy precomputes the slopes when there are no more points than queries
        let slopes: Vec<f64> = (0..n.saturating_sub(1))
            .map(|j| (dk[j + 1] - dk[j]) / (t[j + 1] - t[j]))
            .collect();
        let (d, g) = (r.delay_s[k], r.gain[k]);
        let mut j = 0usize;
        for i in 0..n {
            let x = t[i] - d;
            let v = if x.is_nan() {
                x
            } else if x < t[0] {
                0.0
            } else if x >= t[n - 1] {
                dk[n - 1]
            } else {
                while t[j + 1] <= x {
                    j += 1;
                }
                if t[j] == x {
                    dk[j]
                } else {
                    let s = slopes[j];
                    let mut y = s * (x - t[j]) + dk[j];
                    if y.is_nan() {
                        y = s * (x - t[j + 1]) + dk[j + 1];
                        if y.is_nan() && dk[j] == dk[j + 1] {
                            y = dk[j];
                        }
                    }
                    y
                }
            };
            out[i] += v * g;
        }
    }
    for o in &mut out {
        *o *= r.scale;
    }
    out
}

/// A flow at time `x` (linear between samples, nought before the first, held after the last)
/// and its integral from time 0, given its prefix of trapezoids (`directions._at`).
fn at(q: &[f64], pre: &[f64], x: f64, dt: f64) -> (f64, f64) {
    let n = q.len();
    let u = x / dt;
    let j = u.floor();
    let a = u - j;
    let ji = j as i64;
    if ji < 0 {
        (0.0, 0.0)
    } else if ji >= n as i64 - 1 {
        let past = pre[n - 1] + (x - (n - 1) as f64 * dt) * q[n - 1];
        (q[n - 1], past)
    } else {
        let jc = ji as usize;
        let (q0, q1) = (q[jc], q[jc + 1]);
        let val = q0 + a * (q1 - q0);
        let part = pre[jc] + dt * (a * q0 + 0.5 * a * a * (q1 - q0));
        (val, part)
    }
}

/// The sources' dipole along the axis, Pa at 1 m (`directions.axial`): per source
/// (3 / (2 tau^2)) [tau (q(t0 + tau) + q(t0 - tau)) - int_{t0 - tau}^{t0 + tau} q], t0 the
/// time less the alignment, summed in order, times rho / (4 pi).
pub fn axial(r: &Radiation, holes: &[f64], bell: &[f64]) -> Vec<f64> {
    let n = bell.len();
    let nh = r.tau_s.len() - 1;
    let dt = r.dt;
    let mut out = vec![0.0; n];
    if n < 2 {
        return out;
    }
    let half = 0.5 * dt;
    for k in 0..=nh {
        let tau = r.tau_s[k];
        if tau == 0.0 {
            continue;
        }
        let q = flow(holes, bell, nh, k);
        let mut pre = vec![0.0; n];
        for i in 1..n {
            pre[i] = pre[i - 1] + half * (q[i - 1] + q[i]);
        }
        let w = 1.5 / (tau * tau);
        for (i, o) in out.iter_mut().enumerate() {
            let t0 = i as f64 * dt - r.align_s;
            let (hv, hc) = at(&q, &pre, t0 + tau, dt);
            let (lv, lc) = at(&q, &pre, t0 - tau, dt);
            *o += w * (tau * (hv + lv) - (hc - lc));
        }
    }
    for o in &mut out {
        *o *= r.scale;
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    fn one(tau: f64) -> Radiation {
        Radiation {
            x_m: vec![0.0],
            delay_s: vec![0.0],
            gain: vec![1.0],
            tau_s: vec![tau],
            scale: 1.0,
            dt: 1.0 / 96_000.0,
            align_s: 1.0 / 343.0,
        }
    }

    /// At low frequencies the dipole of one source is tau q''.
    #[test]
    fn the_dipole_is_the_lead_times_the_second_derivative() {
        let r = one(2e-4);
        let n = 96_000;
        let w = 2.0 * std::f64::consts::PI * 200.0;
        let bell: Vec<f64> = (0..n).map(|i| (w * i as f64 * r.dt).sin()).collect();
        let d = axial(&r, &[], &bell);
        let i = n / 2;
        let t0 = i as f64 * r.dt - r.align_s;
        let want = -r.tau_s[0] * w * w * (w * t0).sin();
        assert!(
            (d[i] - want).abs() < 0.01 * r.tau_s[0] * w * w,
            "{} {want}",
            d[i]
        );
    }

    /// A flow held constant (the breath's mean) makes no dipole.
    #[test]
    fn a_steady_flow_makes_no_dipole() {
        let r = one(-7e-4);
        let bell = vec![3e-4; 4800];
        let d = axial(&r, &[], &bell);
        assert!(d[1000..3000].iter().all(|v| v.abs() < 1e-12));
    }
}
