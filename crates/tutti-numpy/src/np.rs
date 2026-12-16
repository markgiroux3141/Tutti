//! The numpy, scipy and Python arithmetic the players use, ported to give the same doubles (numpy
//! v2.5.4, scipy 1.18.1: the versions `uv.lock` pins):
//!
//! - numpy: the pairwise sum (`np_sum`), `interp` (`arr_interp`, `compiled_base.c`), `mean` /
//!   `std` (`_methods._mean` / `_var`: the pairwise sum, then a division), `cumsum` (sequential),
//!   `linspace` (`function_base.linspace`), `clip` / `maximum` / `minimum` (their scalar rules),
//!   `median` (the middle one or two of the sorted values, their mean);
//! - scipy: `sosfilt` (`_sosfilt`), `lfilter` (`_linear_filter`'s transposed direct form II, the
//!   coefficients over `a[0]`, with or without `zi`), `ndimage.maximum_filter1d` and
//!   `uniform_filter1d` (mode "reflect", origin 0; `NI_UniformFilter1D`'s running sum);
//! - Python: `round(x)` (ties to even), `round(x, n)` (the decimal nearest the exact binary
//!   value, ties to even), `max` / `min` of two floats.
//!
//! The transcendentals (`sin`, `cos`, `exp`, `log`, `pow`) are the C runtime's in numpy, Python
//! and Rust alike on this machine (docs/strings/STRINGS_RUST_PLAN.md SR6); the agreement tests
//! hold them to it. Moved here from `tutti-strings` (`num.rs`, `player/npy.rs`) for the winds'
//! players (docs/woodwind/WINDS_RUST_PLAN.md WR3); the strings re-export them.

/// numpy's sum of a contiguous float64 array (its pairwise summation, 8 accumulators per block of
/// up to 128, halves above), plus the reduction's initial 0.
pub fn np_sum(a: &[f64]) -> f64 {
    0.0 + pairwise(a)
}

fn pairwise(a: &[f64]) -> f64 {
    let n = a.len();
    if n < 8 {
        let mut res = -0.0;
        for &x in a {
            res += x;
        }
        res
    } else if n <= 128 {
        let mut r = [a[0], a[1], a[2], a[3], a[4], a[5], a[6], a[7]];
        let end = n - n % 8;
        let mut i = 8;
        while i < end {
            for (k, rk) in r.iter_mut().enumerate() {
                *rk += a[i + k];
            }
            i += 8;
        }
        let mut res = ((r[0] + r[1]) + (r[2] + r[3])) + ((r[4] + r[5]) + (r[6] + r[7]));
        while i < n {
            res += a[i];
            i += 1;
        }
        res
    } else {
        let mut n2 = n / 2;
        n2 -= n2 % 8;
        pairwise(&a[..n2]) + pairwise(&a[n2..])
    }
}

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

/// C's `pow(x, y)`, as Python's `x ** y` and numpy's power call it. The base goes through
/// `black_box`: with a literal base LLVM rewrites `pow` (`pow(2.0, y)` into `exp2(y)`, one ulp
/// off the C runtime's `pow` at y = -0.5).
pub fn cpow(x: f64, y: f64) -> f64 {
    std::hint::black_box(x).powf(y)
}

/// `np.median` of finite values: the middle value, or the mean of the middle two (numpy's
/// `mean` of the partitioned pair: their sum, over 2).
pub fn median(a: &[f64]) -> f64 {
    let mut s = a.to_vec();
    s.sort_by(|x, y| x.total_cmp(y));
    let n = s.len();
    if n % 2 == 1 {
        s[n / 2]
    } else {
        np_sum(&s[n / 2 - 1..=n / 2]) / 2.0
    }
}

/// scipy's `sosfilt(sos, x)` from rest (`_sosfilt`: per sample, the sections in turn).
pub fn sosfilt(sos: &[[f64; 6]], x: &[f64]) -> Vec<f64> {
    let mut zi = vec![[0.0f64; 2]; sos.len()];
    x.iter()
        .map(|&v| {
            let mut cur = v;
            for (s, z) in sos.iter().zip(zi.iter_mut()) {
                let new = s[0] * cur + z[0];
                z[0] = s[1] * cur - s[4] * new + z[1];
                z[1] = s[2] * cur - s[5] * new;
                cur = new;
            }
            cur
        })
        .collect()
}

/// scipy's `lfilter(b, a, x)` from rest for a second-order filter (`_linear_filter`: the
/// coefficients over `a[0]`, then the transposed direct form II, its sums in scipy's order).
pub fn lfilter2(b: &[f64; 3], a: &[f64; 3], x: &[f64]) -> Vec<f64> {
    lfilter(b, a, x, &[0.0, 0.0])
}

/// scipy's `lfilter(b, a, x, zi=zi)` for `b` and `a` of one length (`_linear_filter`'s
/// `DOUBLE_filt`: `b` and `a` divided by `a[0]` once, then per sample the output from the first
/// delay and each delay from the next), `zi` the delays' start (len(b) - 1 values).
pub fn lfilter(b: &[f64], a: &[f64], x: &[f64], zi: &[f64]) -> Vec<f64> {
    let nb = b.len();
    assert!(
        nb == a.len() && zi.len() + 1 == nb,
        "lfilter: b, a and zi's lengths"
    );
    let a0 = a[0];
    let bn: Vec<f64> = b.iter().map(|v| v / a0).collect();
    let an: Vec<f64> = a.iter().map(|v| v / a0).collect();
    let mut z = zi.to_vec();
    x.iter()
        .map(|&xn| {
            if nb == 1 {
                return xn * bn[0];
            }
            let yn = z[0] + bn[0] * xn;
            for k in 0..nb - 2 {
                z[k] = z[k + 1] + xn * bn[k + 1] - yn * an[k + 1];
            }
            z[nb - 2] = xn * bn[nb - 1] - yn * an[nb - 1];
            yn
        })
        .collect()
}

/// The sample at `i` (any integer) of `x` extended by scipy.ndimage's mode "reflect"
/// (d c b a | a b c d | d c b a).
fn reflect(x: &[f64], i: i64) -> f64 {
    let n = x.len() as i64;
    let period = 2 * n;
    let mut k = i.rem_euclid(period);
    if k >= n {
        k = period - 1 - k;
    }
    x[k as usize]
}

/// scipy's `ndimage.maximum_filter1d(x, size)` (mode "reflect", origin 0): the window
/// [i - size / 2, i + size - size / 2 - 1].
pub fn maximum_filter1d(x: &[f64], size: usize) -> Vec<f64> {
    let s1 = (size / 2) as i64;
    let s2 = size as i64 - s1 - 1;
    (0..x.len() as i64)
        .map(|i| {
            let mut m = f64::NEG_INFINITY;
            for j in i - s1..=i + s2 {
                let v = reflect(x, j);
                if v > m {
                    m = v;
                }
            }
            m
        })
        .collect()
}

/// scipy's `ndimage.uniform_filter1d(x, size)` (mode "reflect", origin 0), as scipy 1.18's
/// `NI_UniformFilter1D` computes it: a running sum (the first window summed, then the entering
/// sample added and the leaving one taken off), each output the sum over size (checked against
/// scipy by tests/woodwind/test_clarinet_player_rust.py).
pub fn uniform_filter1d(x: &[f64], size: usize) -> Vec<f64> {
    let s1 = (size / 2) as i64;
    let s2 = size as i64 - s1 - 1;
    let fs = size as f64;
    let mut out = Vec::with_capacity(x.len());
    let mut tmp = 0.0;
    for j in -s1..=s2 {
        tmp += reflect(x, j);
    }
    out.push(tmp / fs);
    for l in 1..x.len() as i64 {
        tmp += reflect(x, l + s2) - reflect(x, l - s1 - 1);
        out.push(tmp / fs);
    }
    out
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

    #[test]
    fn np_sum_is_numpys_pairwise_order() {
        // 0.1 summed 1000 times: numpy 2.5.4 gives 100.00000000000001 (a sequential sum
        // 99.9999999999986)
        let a = vec![0.1; 1000];
        assert_eq!(np_sum(&a), 100.00000000000001);
        assert_eq!(np_sum(&[]).to_bits(), 0.0f64.to_bits()); // numpy's empty sum is +0
    }

    #[test]
    fn the_filters_window_and_reflect() {
        let x = [1.0, 5.0, 2.0, 0.0];
        assert_eq!(maximum_filter1d(&x, 3), vec![5.0, 5.0, 5.0, 2.0]);
        assert_eq!(maximum_filter1d(&x, 2), vec![1.0, 5.0, 5.0, 2.0]);
        let u = uniform_filter1d(&x, 1);
        assert_eq!(u, x.to_vec());
        assert_eq!(median(&[3.0, 1.0, 2.0]), 2.0);
        assert_eq!(median(&[4.0, 1.0, 2.0, 3.0]), 2.5);
    }

    #[test]
    fn lfilter_from_rest_is_lfilter2() {
        let (b, a) = ([0.2, 0.4, 0.2], [1.1, -0.3, 0.15]);
        let x: Vec<f64> = (0..50).map(|i| ((i * 7) % 11) as f64 - 5.0).collect();
        assert_eq!(lfilter2(&b, &a, &x), lfilter(&b, &a, &x, &[0.0, 0.0]));
    }
}
