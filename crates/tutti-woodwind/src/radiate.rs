//! A wind's sound from the tube's own sources (docs/woodwind/WINDS_RUST_PLAN.md WR1; the Python
//! reference is `tutti/woodwind/directions.py`, whose doc gives the physics): each tone hole's and
//! the bell's outward flow a monopole on the bore's axis.
//!
//! - [`abeam`]: the sound 1 m abeam of the bore's middle, `reed_rust._radiate`'s (numpy's
//!   `gradient` and `interp` followed operation for operation, so the samples are the same);
//! - [`axial`]: the sources' dipole along the axis, the channel X of the instrument's frame (x
//!   along the bore toward the bell); [`order0`]: their mean over the sphere (W of a room
//!   source); [`order2`]: their order-2 part;
//! - [`bell_channels`]: the bell as a room source at its mouth through its own pattern's
//!   filters ([`BellFilters`], from the BEM; docs/rooms/SECOND_ORDER_PLAN.md SO2b).
//!
//! A [`Radiation`] may name the flows its points are (`index`): the holes' room source is the
//! holes alone, about their mean place.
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
    /// the flows these points are (0 to nh - 1 the holes, nh the bell), in order; absent: every
    /// hole then the bell (`directions._flows`)
    #[serde(default)]
    pub index: Option<Vec<usize>>,
}

impl Radiation {
    /// `nh`: the model's holes (the points are those and the bell, or those `index` names).
    pub fn check(&self, nh: usize) -> Result<(), String> {
        let np = match &self.index {
            Some(ix) if ix.iter().all(|&k| k <= nh) => ix.len(),
            Some(_) => return Err("winds: a radiating point names no hole or bell".into()),
            None => nh + 1,
        };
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

    /// The flows the points are, in order (`directions._flows`).
    fn points(&self) -> Vec<usize> {
        match &self.index {
            Some(ix) => ix.clone(),
            None => (0..self.tau_s.len()).collect(),
        }
    }
}

/// The holes in a take's row-major `holes` (n x nh) beside its bell (n).
fn holes_of(holes: &[f64], bell: &[f64], r: &Radiation) -> usize {
    match (&r.index, bell.len()) {
        (None, _) => r.tau_s.len() - 1,
        (Some(_), 0) => 0,
        (Some(_), n) => holes.len() / n,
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
    let nh = holes_of(holes, bell, r);
    let dt = r.dt;
    let t: Vec<f64> = (0..n).map(|i| i as f64 * dt).collect();
    let mut out = vec![0.0; n];
    if n == 0 {
        return out;
    }
    for (p, k) in r.points().into_iter().enumerate() {
        let dk = gradient(&flow(holes, bell, nh, k), dt);
        let g = r.gain[p];
        for (o, v) in out.iter_mut().zip(delayed(&dk, &t, r.delay_s[p])) {
            *o += v * g;
        }
    }
    for o in &mut out {
        *o *= r.scale;
    }
    out
}

/// numpy's `interp(t - d, t, y, left=0)` on the sample times `t` (operation for operation).
fn delayed(y: &[f64], t: &[f64], d: f64) -> Vec<f64> {
    let n = y.len();
    // numpy precomputes the slopes when there are no more points than queries
    let slopes: Vec<f64> = (0..n.saturating_sub(1))
        .map(|j| (y[j + 1] - y[j]) / (t[j + 1] - t[j]))
        .collect();
    let mut j = 0usize;
    (0..n)
        .map(|i| {
            let x = t[i] - d;
            if x.is_nan() {
                x
            } else if x < t[0] {
                0.0
            } else if x >= t[n - 1] {
                y[n - 1]
            } else {
                while t[j + 1] <= x {
                    j += 1;
                }
                if t[j] == x {
                    y[j]
                } else {
                    let s = slopes[j];
                    let mut v = s * (x - t[j]) + y[j];
                    if v.is_nan() {
                        v = s * (x - t[j + 1]) + y[j + 1];
                        if v.is_nan() && y[j] == y[j + 1] {
                            v = y[j];
                        }
                    }
                    v
                }
            }
        })
        .collect()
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
    let nh = holes_of(holes, bell, r);
    let dt = r.dt;
    let mut out = vec![0.0; n];
    if n < 2 {
        return out;
    }
    let half = 0.5 * dt;
    for (p, k) in r.points().into_iter().enumerate() {
        let tau = r.tau_s[p];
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

/// A window under two samples wide makes no order-2 part (`directions.ORDER2_MIN_TAU_DT`: there
/// the linear flow's kinks, not the flow, make the term).
pub const ORDER2_MIN_TAU_DT: f64 = 1.0;
/// R's share of the order-2 part c (P2(x) = -R / 2 + (sqrt(3) / 2) U).
pub const ORDER2_R: f64 = -0.5;

/// U's share of the order-2 part c (`directions.ORDER2_U`, Python's `math.sqrt(3.0) / 2.0`).
pub fn order2_u() -> f64 {
    3.0f64.sqrt() / 2.0
}

/// One source's order-2 kernel as taps on its flow's samples (`directions.order2_taps`):
/// c_i = sum_k h_k q_{i + k0 + k}, exact for the flow linear between samples. Returns (k0, h).
pub fn order2_taps(tau: f64, dt: f64, align: f64) -> (i64, Vec<f64>) {
    let t = tau.abs();
    let tt = t * t;
    let big_g = |s: f64| (s * s * s / tt - s) / 2.0;
    let m0 = ((-t - align) / dt).floor() as i64 - 1;
    let m1 = ((t - align) / dt).ceil() as i64 + 1;
    let ints: Vec<f64> = (m0..=m1)
        .map(|m| {
            let b = m as f64 * dt + align;
            let lo = b.max(-t);
            let hi = (b + dt).min(t);
            if hi > lo { big_g(hi) - big_g(lo) } else { 0.0 }
        })
        .collect();
    let w = 2.5 / (t * dt);
    let h = (0..=ints.len())
        .map(|j| {
            let before = if j > 0 { ints[j - 1] } else { 0.0 };
            let here = if j < ints.len() { ints[j] } else { 0.0 };
            w * (before - here)
        })
        .collect();
    (m0, h)
}

/// The sources' order-2 part along the axis, c with the pattern c P2(u . axis), Pa at 1 m
/// (`directions.order2`): per source (|tau| at least `ORDER2_MIN_TAU_DT` samples) its taps on
/// the flow (nought before the first sample, held after the last), summed tap by tap, the
/// sources summed in order, times rho / (4 pi).
pub fn order2(r: &Radiation, holes: &[f64], bell: &[f64]) -> Vec<f64> {
    let n = bell.len();
    let nh = holes_of(holes, bell, r);
    let dt = r.dt;
    let mut out = vec![0.0; n];
    if n < 2 {
        return out;
    }
    let mut acc = vec![0.0; n];
    for (p, k) in r.points().into_iter().enumerate() {
        let tau = r.tau_s[p];
        if tau.abs() < ORDER2_MIN_TAU_DT * dt {
            continue;
        }
        let (k0, h) = order2_taps(tau, dt, r.align_s);
        let q = flow(holes, bell, nh, k);
        let left = (-k0).max(0) as usize;
        let right = (k0 + h.len() as i64 - 1).max(0) as usize;
        let mut qp = vec![0.0; left];
        qp.extend_from_slice(&q);
        qp.extend(std::iter::repeat_n(q[n - 1], right));
        acc.iter_mut().for_each(|a| *a = 0.0);
        for (j, &hk) in h.iter().enumerate() {
            let s = (left as i64 + k0 + j as i64) as usize;
            for (a, &v) in acc.iter_mut().zip(&qp[s..s + n]) {
                *a += hk * v;
            }
        }
        for (o, a) in out.iter_mut().zip(&acc) {
            *o += a;
        }
    }
    for o in &mut out {
        *o *= r.scale;
    }
    out
}

/// A flow at time `x`: linear between samples, nought before the first, held after the last
/// (`directions._value`).
fn value_at(q: &[f64], x: f64, dt: f64) -> f64 {
    let n = q.len();
    let u = x / dt;
    let j = u.floor();
    let a = u - j;
    let ji = j as i64;
    if ji < 0 {
        0.0
    } else if ji >= n as i64 - 1 {
        q[n - 1]
    } else {
        let jc = ji as usize;
        q[jc] + a * (q[jc + 1] - q[jc])
    }
}

/// A window under two samples wide is a source at the middle (`directions.
/// ORDER0_MIN_TAU_DT`): there the linear flow's slope sits up to half a sample off the window.
pub const ORDER0_MIN_TAU_DT: f64 = 1.0;

/// The sources' mean over the sphere, Pa at 1 m (`directions.order0`): per source
/// (q(t0 + T) - q(t0 - T)) / (2 T), T = |tau|, t0 the time less the alignment, or under
/// `ORDER0_MIN_TAU_DT` samples its gradient delayed by the alignment (`abeam`'s operations),
/// summed in order, times rho / (4 pi).
pub fn order0(r: &Radiation, holes: &[f64], bell: &[f64]) -> Vec<f64> {
    let n = bell.len();
    let nh = holes_of(holes, bell, r);
    let dt = r.dt;
    let mut out = vec![0.0; n];
    if n < 2 {
        return out;
    }
    let ts: Vec<f64> = (0..n).map(|i| i as f64 * dt).collect();
    for (p, k) in r.points().into_iter().enumerate() {
        let t = r.tau_s[p].abs();
        let q = flow(holes, bell, nh, k);
        if t < ORDER0_MIN_TAU_DT * dt {
            let v = delayed(&gradient(&q, dt), &ts, r.align_s);
            for (o, x) in out.iter_mut().zip(v) {
                *o += x;
            }
            continue;
        }
        for (i, o) in out.iter_mut().enumerate() {
            let t0 = i as f64 * dt - r.align_s;
            let hi = value_at(&q, t0 + t, dt);
            let lo = value_at(&q, t0 - t, dt);
            *o += (hi - lo) / (2.0 * t);
        }
    }
    for o in &mut out {
        *o *= r.scale;
    }
    out
}

/// The bell as a room source at its mouth (`directions.bell_source`): its pattern's orders 0-2
/// as FIRs on its monopole's signal (`directions.bell_filters`, from the trumpet's BEM on the
/// instrument's own bell; frozen by Python).
#[derive(Clone, Debug, Deserialize)]
pub struct BellFilters {
    /// its place from the bore's middle, m (for the room)
    pub centre_m: f64,
    /// rho / (4 pi)
    pub scale: f64,
    /// the sample time, s
    pub dt: f64,
    /// W's alignment in whole samples
    pub k: usize,
    /// the taps run j = -m .. m
    pub m: usize,
    /// the order-0 part's taps
    pub w: Vec<f64>,
    /// the order-1 part's (along the bore)
    pub x: Vec<f64>,
    /// the order-2 part's (c, with the pattern c P2(u . axis))
    pub c: Vec<f64>,
}

impl BellFilters {
    pub fn check(&self) -> Result<(), String> {
        let len = 2 * self.m + 1;
        if [self.w.len(), self.x.len(), self.c.len()] != [len; 3] || self.m > self.k {
            return Err("winds: the bell's filters don't match their span".into());
        }
        if self.dt <= 0.0 {
            return Err("winds: the bell's sample time".into());
        }
        Ok(())
    }
}

/// The bell's nine channels about its mouth, one after the other (9 n; `directions.
/// bell_channels`): s = rho / (4 pi) q_b' (numpy's gradient), then y[i] = sum_j h[j]
/// s[i - k - j] (s nought before the first sample), tap by tap, for W, X and c; R = -c / 2,
/// U = (sqrt(3) / 2) c, the rest nought.
pub fn bell_channels(b: &BellFilters, bell: &[f64]) -> Vec<f64> {
    let n = bell.len();
    let s: Vec<f64> = gradient(bell, b.dt).iter().map(|v| v * b.scale).collect();
    let (k, m) = (b.k, b.m);
    let mut sp = vec![0.0; k + m];
    sp.extend_from_slice(&s);
    let run = |h: &[f64]| {
        let mut acc = vec![0.0; n];
        for (jj, &hj) in h.iter().enumerate() {
            let st = 2 * m - jj;
            for (a, &v) in acc.iter_mut().zip(&sp[st..st + n]) {
                *a += hj * v;
            }
        }
        acc
    };
    let (w, x, c) = (run(&b.w), run(&b.x), run(&b.c));
    let u = order2_u();
    let mut out = Vec::with_capacity(9 * n);
    out.extend_from_slice(&w);
    out.extend_from_slice(&x);
    out.extend(std::iter::repeat_n(0.0, 4 * n));
    out.extend(c.iter().map(|v| ORDER2_R * v));
    out.extend(std::iter::repeat_n(0.0, n));
    out.extend(c.iter().map(|v| u * v));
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
            index: None,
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

    /// At low frequencies the order-2 part of one source is tau^2 q''' / 3 (the module's
    /// derivation: q'(t + s) = q' + s q'' + s^2 q''' / 2 + ..., int P2 mu^2 = 4 / 15), and for
    /// a sinusoid -5 j2(omega tau) q' exactly.
    #[test]
    fn the_order2_part_is_tau_squared_q_triple_prime_over_three() {
        let n = 96_000;
        for (tau, f) in [(9.536e-4, 60.0), (3.0e-4, 200.0), (-7.1e-4, 80.0)] {
            let r = one(tau);
            let w = 2.0 * std::f64::consts::PI * f;
            let bell: Vec<f64> = (0..n).map(|i| (w * i as f64 * r.dt).sin()).collect();
            let c = order2(&r, &[], &bell);
            let i = n / 2;
            let t0 = i as f64 * r.dt - r.align_s;
            // q''' of sin(w t) is -w^3 cos(w t)
            let want = -tau * tau * w * w * w * (w * t0).cos() / 3.0;
            let size = tau * tau * w * w * w / 3.0;
            assert!((c[i] - want).abs() < 0.02 * size, "{tau} {} {want}", c[i]);
            // the exact value: -5 j2(z) q', j2(z) = (3 / z^3 - 1 / z) sin z - 3 cos z / z^2
            let z = w * tau.abs();
            let j2 = (3.0 / (z * z * z) - 1.0 / z) * z.sin() - 3.0 * z.cos() / (z * z);
            let exact = -5.0 * j2 * w * (w * t0).cos();
            // within the linear flow's kinks at the samples (7e-4 at 0.3 ms and 200 Hz)
            assert!((c[i] - exact).abs() < 2e-3 * size, "{tau} {} {exact}", c[i]);
        }
    }

    /// A flow quadratic in time (a breath swelling) makes no order-2 part.
    #[test]
    fn a_quadratic_flow_makes_no_order2_part() {
        let r = one(9.0e-4);
        let n = 4800;
        let bell: Vec<f64> = (0..n)
            .map(|i| {
                let t = i as f64 * r.dt;
                3e-4 + 2e-3 * t - 5e-3 * t * t
            })
            .collect();
        let c = order2(&r, &[], &bell);
        assert!(c[1000..3000].iter().all(|v| v.abs() < 1e-9), "{}", c[2000]);
    }

    /// A window under two samples wide is left out.
    #[test]
    fn a_source_at_the_middle_makes_no_order2_part() {
        let r = one(2.7e-6);
        let bell: Vec<f64> = (0..4800).map(|i| (i as f64 * 0.1).sin()).collect();
        assert!(order2(&r, &[], &bell).iter().all(|v| *v == 0.0));
    }

    /// The mean over the sphere of a displaced source is j0(omega T) q' (for a sinusoid), and
    /// a flow held constant makes none.
    #[test]
    fn the_order0_part_is_j0_times_the_slope() {
        let n = 96_000;
        for (tau, f) in [
            (7.1e-4, 1000.0),
            (-2.0e-4, 3000.0),
            (3.0e-5, 200.0),
            (0.0, 500.0),
        ] {
            let r = one(tau);
            let w = 2.0 * std::f64::consts::PI * f;
            let bell: Vec<f64> = (0..n).map(|i| (w * i as f64 * r.dt).sin()).collect();
            let a = order0(&r, &[], &bell);
            let z = w * f64::abs(tau);
            let j0 = if z == 0.0 { 1.0 } else { z.sin() / z };
            for i in [n / 3, n / 2, 2 * n / 3] {
                let t0 = i as f64 * r.dt - r.align_s;
                let want = j0 * w * (w * t0).cos();
                // the linear flow's error: (omega dt)^2 / 8 at most
                assert!((a[i] - want).abs() < 2e-3 * w, "{tau} {f} {} {want}", a[i]);
            }
        }
        let steady = order0(&one(4e-4), &[], &vec![3e-4; 4800]);
        assert!(steady[1000..3000].iter().all(|v| v.abs() < 1e-9));
    }

    /// A bell of one tap is its monopole delayed by the whole samples, on W alone.
    #[test]
    fn a_bell_of_one_tap_is_the_monopole_delayed() {
        let b = BellFilters {
            centre_m: 0.3,
            scale: 2.0,
            dt: 1.0 / 96_000.0,
            k: 5,
            m: 1,
            w: vec![0.0, 1.0, 0.0],
            x: vec![0.0; 3],
            c: vec![0.0; 3],
        };
        b.check().unwrap();
        let bell: Vec<f64> = (0..200).map(|i| (i as f64 * 0.05).sin()).collect();
        let n = bell.len();
        let ch = bell_channels(&b, &bell);
        let s = gradient(&bell, b.dt);
        for i in 0..n {
            let want = if i >= 5 { 2.0 * s[i - 5] } else { 0.0 };
            assert_eq!(ch[i], want);
        }
        assert!(ch[n..].iter().all(|v| *v == 0.0));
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
