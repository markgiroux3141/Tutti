//! The numpy and Python arithmetic the player uses, ported to give the same doubles (the shared
//! ones are `tutti_numpy::np`'s since WR3, re-exported here): numpy v2.5.4's
//! `interp` (`arr_interp`, `compiled_base.c`), `mean` / `std` (`_methods._mean` / `_var`: the
//! pairwise sum, then a division), `cumsum` (sequential), `linspace` (`function_base.linspace`),
//! `clip` / `maximum` / `minimum` (their scalar rules), scipy's `sosfilt` (SR4's
//! [`crate::spec::output_stage`]); Python's `round(x)` (ties to even) and `round(x, n)` (the
//! decimal nearest the exact binary value, ties to even), `int(x)` (toward zero). The
//! transcendentals (`sin`, `cos`, `exp`, `log`, `log2`, `pow`) are the C runtime's in numpy, Python
//! and Rust alike on this machine (STRINGS_RUST_PLAN.md SR6); the agreement tests hold them to it.

pub use tutti_numpy::np::{
    clip, cpow, cumsum, fkey, interp, interp_many, lfilter2, linspace, maximum, mean, minimum,
    py_max, py_min, py_round, round_int, std,
};

/// scipy's `sosfilt(sos, x)` from rest.
pub fn sosfilt(sos: &[[f64; 6]], x: &[f64]) -> Vec<f64> {
    let mut y = x.to_vec();
    crate::spec::output_stage(sos, &mut y);
    y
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

// The shared functions' tests are tutti-numpy's (np.rs).
