//! The matrix exponential by scaling and squaring with Pade approximants (Higham, SIAM J. Matrix
//! Anal. Appl. 26, 1179 (2005), Algorithm 2.3): the degrees 3, 5, 7, 9, 13 chosen by the 1-norm,
//! as scipy's `expm` starts (its later refinements change the result at round-off only).

use faer::Mat;
use faer::linalg::solvers::Solve;

const THETA: [(usize, f64); 4] = [
    (3, 1.495_585_217_958_292e-2),
    (5, 2.539_398_330_063_23e-1),
    (7, 9.504_178_996_162_932e-1),
    (9, 2.097_847_961_257_068),
];
const THETA13: f64 = 5.371_920_351_148_152;

fn coeffs(m: usize) -> &'static [f64] {
    match m {
        3 => &[120.0, 60.0, 12.0, 1.0],
        5 => &[30240.0, 15120.0, 3360.0, 420.0, 30.0, 1.0],
        7 => &[
            17_297_280.0,
            8_648_640.0,
            1_995_840.0,
            277_200.0,
            25_200.0,
            1_512.0,
            56.0,
            1.0,
        ],
        9 => &[
            17_643_225_600.0,
            8_821_612_800.0,
            2_075_673_600.0,
            302_702_400.0,
            30_270_240.0,
            2_162_160.0,
            110_880.0,
            3_960.0,
            90.0,
            1.0,
        ],
        _ => &[
            64_764_752_532_480_000.0,
            32_382_376_266_240_000.0,
            7_771_770_303_897_600.0,
            1_187_353_796_428_800.0,
            129_060_195_264_000.0,
            10_559_470_521_600.0,
            670_442_572_800.0,
            33_522_128_640.0,
            1_323_241_920.0,
            40_840_800.0,
            960_960.0,
            16_380.0,
            182.0,
            1.0,
        ],
    }
}

fn norm1(a: &Mat<f64>) -> f64 {
    (0..a.ncols())
        .map(|j| (0..a.nrows()).map(|i| a[(i, j)].abs()).sum::<f64>())
        .fold(0.0, f64::max)
}

fn add_scaled(acc: &mut Mat<f64>, a: &Mat<f64>, c: f64) {
    for j in 0..a.ncols() {
        for i in 0..a.nrows() {
            acc[(i, j)] += c * a[(i, j)];
        }
    }
}

/// exp(A) for a dense row-major (n, n) matrix; the result row-major.
pub fn expm(a_rows: &[f64], n: usize) -> Vec<f64> {
    let a = Mat::<f64>::from_fn(n, n, |i, j| a_rows[i * n + j]);
    let eye = Mat::<f64>::identity(n, n);
    let nrm = norm1(&a);
    let (m, s) = match THETA.iter().find(|(_, th)| nrm <= *th) {
        Some(&(m, _)) => (m, 0i32),
        None => {
            let s = if nrm > THETA13 {
                (nrm / THETA13).log2().ceil() as i32
            } else {
                0
            };
            (13, s.max(0))
        }
    };
    let a = if s > 0 {
        let f = 0.5f64.powi(s);
        Mat::<f64>::from_fn(n, n, |i, j| a[(i, j)] * f)
    } else {
        a
    };
    let b = coeffs(m);
    let a2 = &a * &a;
    let (u, v) = if m < 13 {
        // the even and odd powers up to A^m
        let mut pows = vec![eye.clone(), a2.clone()];
        while pows.len() <= m / 2 {
            let next = pows.last().expect("power") * &a2;
            pows.push(next);
        }
        let mut uu = Mat::<f64>::zeros(n, n);
        let mut vv = Mat::<f64>::zeros(n, n);
        for (k, p) in pows.iter().enumerate() {
            if 2 * k < m {
                add_scaled(&mut uu, p, b[2 * k + 1]);
            }
            add_scaled(&mut vv, p, b[2 * k]);
        }
        (&a * &uu, vv)
    } else {
        let a4 = &a2 * &a2;
        let a6 = &a4 * &a2;
        let mut w1 = Mat::<f64>::zeros(n, n);
        add_scaled(&mut w1, &a6, b[13]);
        add_scaled(&mut w1, &a4, b[11]);
        add_scaled(&mut w1, &a2, b[9]);
        let mut w2 = Mat::<f64>::zeros(n, n);
        add_scaled(&mut w2, &a6, b[7]);
        add_scaled(&mut w2, &a4, b[5]);
        add_scaled(&mut w2, &a2, b[3]);
        add_scaled(&mut w2, &eye, b[1]);
        let mut uu = &a6 * &w1;
        add_scaled(&mut uu, &w2, 1.0);
        let u = &a * &uu;
        let mut z1 = Mat::<f64>::zeros(n, n);
        add_scaled(&mut z1, &a6, b[12]);
        add_scaled(&mut z1, &a4, b[10]);
        add_scaled(&mut z1, &a2, b[8]);
        let mut vv = &a6 * &z1;
        add_scaled(&mut vv, &a6, b[6]);
        add_scaled(&mut vv, &a4, b[4]);
        add_scaled(&mut vv, &a2, b[2]);
        add_scaled(&mut vv, &eye, b[0]);
        (u, vv)
    };
    // (V - U) R = (V + U)
    let mut p = v.clone();
    add_scaled(&mut p, &u, 1.0);
    let mut q = v;
    add_scaled(&mut q, &u, -1.0);
    let mut r = q.partial_piv_lu().solve(&p);
    for _ in 0..s {
        r = &r * &r;
    }
    let mut out = vec![0.0; n * n];
    for i in 0..n {
        for j in 0..n {
            out[i * n + j] = r[(i, j)];
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rotation() {
        for t in [0.01, 0.5, 2.0, 40.0] {
            let e = expm(&[0.0, t, -t, 0.0], 2);
            let want = [t.cos(), t.sin(), -t.sin(), t.cos()];
            for (a, b) in e.iter().zip(want) {
                assert!((a - b).abs() < 1e-13 * (1.0 + t), "{t}: {e:?}");
            }
        }
    }
}
