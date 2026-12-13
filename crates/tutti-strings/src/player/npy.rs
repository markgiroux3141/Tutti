//! The numpy and Python arithmetic the player uses, ported to give the same doubles: numpy v2.5.4's
//! `interp` (`arr_interp`, `compiled_base.c`), `mean` / `std` (`_methods._mean` / `_var`: the
//! pairwise sum, then a division), `cumsum` (sequential), `linspace` (`function_base.linspace`),
//! `clip` / `maximum` / `minimum` (their scalar rules), scipy's `sosfilt` (SR4's
//! [`crate::spec::output_stage`]); Python's `round(x)` (ties to even) and `round(x, n)` (the
//! decimal nearest the exact binary value, ties to even), `int(x)` (toward zero). The
//! transcendentals (`sin`, `cos`, `exp`, `log`, `log2`, `pow`) are the C runtime's in numpy, Python
//! and Rust alike on this machine (STRINGS_RUST_PLAN.md SR6); the agreement tests hold them to it.

use crate::num::np_sum;

/// Python's `round(x, nd)`: the decimal with `nd` places nearest the exact binary value, ties to
/// even (Rust's formatting rounds the same way), read back as the nearest double.
pub fn py_round(x: f64, nd: usize) -> f64 {
    if !x.is_finite() {
        return x;
    }
    format!("{x:.nd$}")
        .parse()
        .expect("a formatted float parses")
}

/// Python's `int(round(x))`.
pub fn round_int(x: f64) -> i64 {
    x.round_ties_even() as i64
}

/// A dict key for a float as Python's dict sees it (0.0 and -0.0 are one key).
pub fn fkey(x: f64) -> u64 {
    if x == 0.0 { 0 } else { x.to_bits() }
}

/// numpy's `interp(x, xp, fp)` at one point (left and right: the end values).
pub fn interp(x: f64, xp: &[f64], fp: &[f64]) -> f64 {
    let len = xp.len();
    if x.is_nan() {
        return x;
    }
    if len == 1 {
        return fp[0]; // left, right and the point are all fp[0]
    }
    if x > xp[len - 1] {
        return fp[len - 1];
    }
    if x < xp[0] {
        return fp[0];
    }
    // numpy's binary search with a guess lands on the largest j with xp[j] <= x (xp sorted)
    let j = xp.partition_point(|&v| v <= x) - 1;
    if j == len - 1 || xp[j] == x {
        return fp[j];
    }
    let slope = (fp[j + 1] - fp[j]) / (xp[j + 1] - xp[j]);
    let mut r = slope * (x - xp[j]) + fp[j];
    if r.is_nan() {
        r = slope * (x - xp[j + 1]) + fp[j + 1];
        if r.is_nan() && fp[j] == fp[j + 1] {
            r = fp[j];
        }
    }
    r
}

/// `np.interp` over many points.
pub fn interp_many(xs: &[f64], xp: &[f64], fp: &[f64]) -> Vec<f64> {
    xs.iter().map(|&x| interp(x, xp, fp)).collect()
}

/// `np.mean` of a contiguous float64 array.
pub fn mean(a: &[f64]) -> f64 {
    np_sum(a) / a.len() as f64
}

/// `np.std` (ddof 0): the mean, the squared deviations summed, over n, its square root.
pub fn std(a: &[f64]) -> f64 {
    let n = a.len() as f64;
    let m = np_sum(a) / n;
    let sq: Vec<f64> = a
        .iter()
        .map(|&x| {
            let d = x - m;
            d * d
        })
        .collect();
    (np_sum(&sq) / n).sqrt()
}

/// `np.cumsum`.
pub fn cumsum(a: &[f64]) -> Vec<f64> {
    let mut s = 0.0;
    let mut out = Vec::with_capacity(a.len());
    for (i, &x) in a.iter().enumerate() {
        s = if i == 0 { x } else { s + x };
        out.push(s);
    }
    out
}

/// `np.linspace(start, stop, num)` (endpoint included).
pub fn linspace(start: f64, stop: f64, num: usize) -> Vec<f64> {
    if num == 0 {
        return Vec::new();
    }
    let div = num - 1;
    let delta = stop - start;
    let mut y: Vec<f64> = (0..num).map(|i| i as f64).collect();
    if div > 0 {
        let step = delta / div as f64;
        if step == 0.0 {
            for v in y.iter_mut() {
                *v = *v / div as f64 * delta;
            }
        } else {
            for v in y.iter_mut() {
                *v *= step;
            }
        }
    } else {
        for v in y.iter_mut() {
            *v *= delta;
        }
    }
    for v in y.iter_mut() {
        *v += start;
    }
    if num > 1 {
        y[num - 1] = stop;
    }
    y
}

/// `np.clip(x, lo, hi)` (numpy's `_NPY_CLIP`: max then min, a NaN kept).
pub fn clip(x: f64, lo: f64, hi: f64) -> f64 {
    let a = if x.is_nan() || x > lo { x } else { lo };
    if a.is_nan() || a < hi { a } else { hi }
}

/// `np.maximum(a, b)` for floats (NaN propagating).
pub fn maximum(a: f64, b: f64) -> f64 {
    if a >= b || a.is_nan() { a } else { b }
}

/// `np.minimum(a, b)` for floats (NaN propagating).
pub fn minimum(a: f64, b: f64) -> f64 {
    if a <= b || a.is_nan() { a } else { b }
}

/// Python's `max(a, b)` of two floats: `a` unless `b > a`.
pub fn py_max(a: f64, b: f64) -> f64 {
    if b > a { b } else { a }
}

/// Python's `min(a, b)` of two floats: `a` unless `b < a`.
pub fn py_min(a: f64, b: f64) -> f64 {
    if b < a { b } else { a }
}

/// scipy's `sosfilt(sos, x)` from rest.
pub fn sosfilt(sos: &[[f64; 6]], x: &[f64]) -> Vec<f64> {
    let mut y = x.to_vec();
    crate::spec::output_stage(sos, &mut y);
    y
}

/// scipy's `lfilter(b, a, x)` from rest for a second-order filter (`_linear_filter`: the
/// coefficients over `a[0]`, then the transposed direct form II, its sums in scipy's order).
pub fn lfilter2(b: &[f64; 3], a: &[f64; 3], x: &[f64]) -> Vec<f64> {
    let (b0, b1, b2) = (b[0] / a[0], b[1] / a[0], b[2] / a[0]);
    let (a1, a2) = (a[1] / a[0], a[2] / a[0]);
    let (mut z0, mut z1) = (0.0, 0.0);
    x.iter()
        .map(|&xn| {
            let yn = z0 + b0 * xn;
            z0 = z1 + xn * b1 - yn * a1;
            z1 = xn * b2 - yn * a2;
            yn
        })
        .collect()
}

/// scipy's `iirpeak(w0, Q, fs)`: (b, a) of the second-order peak (scipy 1.18's
/// `_design_notch_peak_filter`, its -3 dB band, `beta = tan(bw / 2)`).
pub fn iirpeak(w0_hz: f64, q: f64, fs: f64) -> Result<([f64; 3], [f64; 3]), String> {
    use std::f64::consts::PI;
    let w0 = 2.0 * w0_hz / fs;
    if !(0.0..=1.0).contains(&w0) {
        return Err(format!("iirpeak: {w0_hz} Hz outside (0, fs / 2)"));
    }
    let bw = w0 / q * PI;
    let w0 = w0 * PI;
    let beta = (bw / 2.0).tan();
    let gain = 1.0 / (1.0 + beta);
    let g = 1.0 - gain;
    Ok((
        [g, g * 0.0, -g],
        [1.0, -2.0 * gain * w0.cos(), 2.0 * gain - 1.0],
    ))
}

/// `np.geomspace(start, stop, num)` for positive ends (`logspace` of the ends' `log10`, C's `pow`
/// of 10, the ends set exactly).
pub fn geomspace(start: f64, stop: f64, num: usize) -> Vec<f64> {
    let y = linspace(start.log10(), stop.log10(), num);
    let mut out: Vec<f64> = y.iter().map(|&v| cpow(10.0, v)).collect();
    if num > 0 {
        out[0] = start;
        if num > 1 {
            out[num - 1] = stop;
        }
    }
    out
}

/// C's `pow(x, y)`, as Python's `x ** y` and numpy's power call it. The base goes through
/// `black_box`: with a literal base LLVM rewrites `pow` (`pow(2.0, y)` into `exp2(y)`, one ulp
/// off the C runtime's `pow` at y = -0.5, a tritone's stop).
pub fn cpow(x: f64, y: f64) -> f64 {
    std::hint::black_box(x).powf(y)
}

/// numpy's `a ** e` for an array and a Python scalar exponent: its fast paths (`fast_scalar_power`:
/// an int 2 squares, an int -1 is the reciprocal, a float 0.5 the square root), else C's `pow`.
pub fn pow_scalar(x: f64, e: f64, int_exponent: bool) -> f64 {
    if int_exponent && e == 2.0 {
        x * x
    } else if int_exponent && e == -1.0 {
        1.0 / x
    } else if !int_exponent && e == 0.5 {
        x.sqrt()
    } else {
        cpow(x, e)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rounds_as_python() {
        // Python: round(0.0390625, 6) 0.039062 (a tie, to even), round(2.5) 2, round(-0.5) -0
        assert_eq!(py_round(0.0390625, 6), 0.039062);
        assert_eq!(py_round(0.1171875, 6), 0.117188);
        assert_eq!(round_int(2.5), 2);
        assert_eq!(round_int(3.5), 4);
        assert_eq!(fkey(-0.0), fkey(0.0));
    }

    #[test]
    fn interp_holds_the_ends() {
        let xp = [0.0, 1.0, 2.0];
        let fp = [1.0, 3.0, 2.0];
        assert_eq!(interp(-1.0, &xp, &fp), 1.0);
        assert_eq!(interp(5.0, &xp, &fp), 2.0);
        assert_eq!(interp(0.5, &xp, &fp), 2.0);
        assert_eq!(interp(2.0, &xp, &fp), 2.0);
    }

    #[test]
    fn linspace_ends_on_stop() {
        let y = linspace(1.0, 0.65, 7);
        assert_eq!(y[0], 1.0);
        assert_eq!(y[6], 0.65);
        assert_eq!(linspace(2.0, 3.0, 1), vec![2.0]);
    }
}
