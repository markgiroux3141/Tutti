//! What a take needs after the engine: the engine's rate to 48 kHz, the loudness at which
//! listening files are written (-20 LUFS: "loudness lies"), and a WAV. Each follows the Python
//! path's own arithmetic (`scipy.signal.resample_poly`, `pyloudnorm`), so a Rust take can be
//! held against a Python one sample by sample.

/// The listening files' rate (`tutti.core.common.FS`).
pub const FS_OUT: u32 = 48_000;
/// The listening files' loudness.
pub const LUFS: f64 = -20.0;

fn gcd(a: u64, b: u64) -> u64 {
    if b == 0 { a } else { gcd(b, a % b) }
}

/// The modified Bessel function I0 (its power series; the Kaiser window's).
fn i0(x: f64) -> f64 {
    let q = x * x / 4.0;
    let (mut term, mut sum) = (1.0, 1.0);
    for k in 1..200 {
        term *= q / (k as f64 * k as f64);
        sum += term;
        if term < sum * 1e-17 {
            break;
        }
    }
    sum
}

fn sinc(x: f64) -> f64 {
    if x == 0.0 {
        1.0
    } else {
        let y = std::f64::consts::PI * x;
        y.sin() / y
    }
}

/// `scipy.signal.firwin(numtaps, cutoff, window=("kaiser", beta))`: a low-pass, unit gain at 0.
fn firwin_kaiser(numtaps: usize, cutoff: f64, beta: f64) -> Vec<f64> {
    let alpha = 0.5 * (numtaps as f64 - 1.0);
    let mut h: Vec<f64> = (0..numtaps)
        .map(|i| {
            let m = i as f64 - alpha;
            let r = m / alpha;
            let w = i0(beta * (1.0 - r * r).max(0.0).sqrt()) / i0(beta);
            cutoff * sinc(cutoff * m) * w
        })
        .collect();
    let s: f64 = h.iter().sum();
    for v in &mut h {
        *v /= s;
    }
    h
}

/// `scipy.signal.resample_poly(x, fs_out, fs_in)` (its default Kaiser filter, zero padding).
pub fn resample(x: &[f64], fs_in: u32, fs_out: u32) -> Vec<f64> {
    let g = gcd(fs_in as u64, fs_out as u64).max(1);
    let (up, down) = ((fs_out as u64 / g) as usize, (fs_in as u64 / g) as usize);
    if up == down {
        return x.to_vec();
    }
    let max_rate = up.max(down);
    let half = 10 * max_rate;
    let mut h = firwin_kaiser(2 * half + 1, 1.0 / max_rate as f64, 5.0);
    for v in &mut h {
        *v *= up as f64;
    }
    let n_out = (x.len() * up).div_ceil(down);
    // y[m] = sum_i h[i] u[m * down + half - i], u the input with up - 1 zeros between samples
    let mut y = vec![0.0; n_out];
    for (m, out) in y.iter_mut().enumerate() {
        let centre = (m * down + half) as isize;
        let mut acc = 0.0;
        // the taps that fall on an input sample: centre - i = j * up
        let i0 = centre.rem_euclid(up as isize);
        let mut i = i0;
        while i <= 2 * half as isize {
            let j = (centre - i) / up as isize;
            if j >= 0 && (j as usize) < x.len() {
                acc += h[i as usize] * x[j as usize];
            }
            i += up as isize;
        }
        *out = acc;
    }
    y
}

/// One biquad, direct form II transposed (`scipy.signal.lfilter`'s).
fn biquad(b: [f64; 3], a: [f64; 3], x: &[f64]) -> Vec<f64> {
    let (mut z1, mut z2) = (0.0, 0.0);
    x.iter()
        .map(|&v| {
            let y = b[0] * v + z1;
            z1 = b[1] * v - a[1] * y + z2;
            z2 = b[2] * v - a[2] * y;
            y
        })
        .collect()
}

/// The integrated loudness of a mono signal, LUFS (ITU-R BS.1770-4 as `pyloudnorm.Meter`
/// measures it: its K-weighting's shelf and high-pass, 400 ms blocks, 75 % overlap, the
/// absolute and relative gates). -inf for silence or a signal shorter than a block.
pub fn loudness(x: &[f64], fs: u32) -> f64 {
    let rate = fs as f64;
    let pi = std::f64::consts::PI;
    // the high shelf: +4 dB, Q 1/sqrt 2, 1500 Hz
    let a_ = 10f64.powf(4.0 / 40.0);
    let w0 = 2.0 * pi * 1500.0 / rate;
    let alpha = w0.sin() / (2.0 * (1.0 / 2f64.sqrt()));
    let c = w0.cos();
    let sq = 2.0 * a_.sqrt() * alpha;
    let a0 = (a_ + 1.0) - (a_ - 1.0) * c + sq;
    let shelf_b = [
        a_ * ((a_ + 1.0) + (a_ - 1.0) * c + sq) / a0,
        -2.0 * a_ * ((a_ - 1.0) + (a_ + 1.0) * c) / a0,
        a_ * ((a_ + 1.0) + (a_ - 1.0) * c - sq) / a0,
    ];
    let shelf_a = [
        1.0,
        2.0 * ((a_ - 1.0) - (a_ + 1.0) * c) / a0,
        ((a_ + 1.0) - (a_ - 1.0) * c - sq) / a0,
    ];
    // the high-pass: Q 0.5, 38 Hz
    let w0 = 2.0 * pi * 38.0 / rate;
    let alpha = w0.sin() / (2.0 * 0.5);
    let c = w0.cos();
    let a0 = 1.0 + alpha;
    let hp_b = [(1.0 + c) / 2.0 / a0, -(1.0 + c) / a0, (1.0 + c) / 2.0 / a0];
    let hp_a = [1.0, -2.0 * c / a0, (1.0 - alpha) / a0];
    let y = biquad(hp_b, hp_a, &biquad(shelf_b, shelf_a, x));

    let t_g = 0.4;
    let step = 0.25;
    let t = y.len() as f64 / rate;
    let blocks = ((t - t_g) / (t_g * step)).round() + 1.0;
    if blocks < 1.0 {
        return f64::NEG_INFINITY;
    }
    let z: Vec<f64> = (0..blocks as usize)
        .map(|j| {
            let l = (t_g * (j as f64 * step) * rate) as usize;
            let u = ((t_g * (j as f64 * step + 1.0) * rate) as usize).min(y.len());
            let s: f64 = y[l.min(u)..u].iter().map(|v| v * v).sum();
            s / (t_g * rate)
        })
        .collect();
    let lk = |z: f64| -0.691 + 10.0 * z.log10();
    let mean = |keep: &dyn Fn(f64) -> bool| {
        let v: Vec<f64> = z.iter().copied().filter(|&zj| keep(lk(zj))).collect();
        if v.is_empty() {
            f64::NAN
        } else {
            v.iter().sum::<f64>() / v.len() as f64
        }
    };
    let gamma_a = -70.0;
    let gamma_r = lk(mean(&|l| l >= gamma_a)) - 10.0;
    let out = lk(mean(&|l| l > gamma_r && l > gamma_a));
    if out.is_nan() { f64::NEG_INFINITY } else { out }
}

/// The signal at `target` LUFS (`pyloudnorm.normalize.loudness`); None for silence.
pub fn normalize(x: &[f64], fs: u32, target: f64) -> Option<(Vec<f64>, f64)> {
    let l = loudness(x, fs);
    if !l.is_finite() {
        return None;
    }
    let gain = 10f64.powf((target - l) / 20.0);
    Some((x.iter().map(|v| v * gain).collect(), gain))
}

/// A mono 32-bit float WAV.
pub fn wav_f32(x: &[f32], fs: u32) -> Vec<u8> {
    wav_f32_rows(&[x], fs)
}

/// [`wav_f32`] of several channels (each a row, all one length), interleaved.
pub fn wav_f32_rows(rows: &[&[f32]], fs: u32) -> Vec<u8> {
    let ch = rows.len();
    let n = rows.first().map_or(0, |r| r.len());
    let data = (n * ch * 4) as u32;
    let mut out = Vec::with_capacity(58 + n * ch * 4);
    out.extend_from_slice(b"RIFF");
    out.extend_from_slice(&(50 + data).to_le_bytes());
    out.extend_from_slice(b"WAVEfmt ");
    out.extend_from_slice(&18u32.to_le_bytes());
    out.extend_from_slice(&3u16.to_le_bytes()); // IEEE float
    out.extend_from_slice(&(ch as u16).to_le_bytes());
    out.extend_from_slice(&fs.to_le_bytes());
    out.extend_from_slice(&(fs * 4 * ch as u32).to_le_bytes());
    out.extend_from_slice(&(4 * ch as u16).to_le_bytes());
    out.extend_from_slice(&32u16.to_le_bytes());
    out.extend_from_slice(&0u16.to_le_bytes()); // no extension
    out.extend_from_slice(b"fact");
    out.extend_from_slice(&4u32.to_le_bytes());
    out.extend_from_slice(&(n as u32).to_le_bytes());
    out.extend_from_slice(b"data");
    out.extend_from_slice(&data.to_le_bytes());
    for i in 0..n {
        for r in rows {
            out.extend_from_slice(&r[i].to_le_bytes());
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn resample_keeps_a_low_tone_and_its_length() {
        let n = 9_601;
        let x: Vec<f64> = (0..n)
            .map(|i| (2.0 * std::f64::consts::PI * 440.0 * i as f64 / 96_000.0).sin())
            .collect();
        let y = resample(&x, 96_000, 48_000);
        assert_eq!(y.len(), 4_801);
        // away from the ends the tone is the same tone
        for (m, v) in y.iter().enumerate().take(4_700).skip(100) {
            let want = (2.0 * std::f64::consts::PI * 440.0 * m as f64 / 48_000.0).sin();
            assert!((v - want).abs() < 1e-4, "{m}: {v} vs {want}");
        }
    }

    #[test]
    fn a_full_scale_1k_sine_is_about_minus_3_lufs() {
        let x: Vec<f64> = (0..48_000 * 3)
            .map(|i| (2.0 * std::f64::consts::PI * 997.0 * i as f64 / 48_000.0).sin())
            .collect();
        let l = loudness(&x, 48_000);
        assert!((l + 3.01).abs() < 0.1, "{l}");
        let (y, _) = normalize(&x, 48_000, -20.0).unwrap();
        assert!((loudness(&y, 48_000) + 20.0).abs() < 1e-9);
    }

    #[test]
    fn the_wav_header_is_58_bytes() {
        let w = wav_f32(&[0.0, 0.5], 48_000);
        assert_eq!(w.len(), 58 + 8);
        assert_eq!(&w[0..4], b"RIFF");
        assert_eq!(
            u32::from_le_bytes(w[4..8].try_into().unwrap()) as usize,
            w.len() - 8
        );
    }
}
