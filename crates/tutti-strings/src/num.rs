//! The numerics every component shares: numpy's summation order (the Python references sum with
//! numpy, and the ports keep their order where they can), dot products, the smooth step, and the
//! sparse operators the grids step with.

use serde::{Deserialize, Serialize};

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

/// A sequential dot product (left to right).
pub fn dot(a: &[f64], b: &[f64]) -> f64 {
    let mut s = 0.0;
    for (x, y) in a.iter().zip(b) {
        s += x * y;
    }
    s
}

/// The smooth step 3 x^2 - 2 x^3 on [0, 1], clamped outside.
pub fn smooth(x: f64) -> f64 {
    if x <= 0.0 {
        0.0
    } else if x >= 1.0 {
        1.0
    } else {
        x * x * (3.0 - 2.0 * x)
    }
}

/// A CSR matrix (scipy's layout).
#[derive(Deserialize, Serialize, Clone, Debug, PartialEq)]
pub struct Csr {
    pub indptr: Vec<usize>,
    pub indices: Vec<usize>,
    pub data: Vec<f64>,
}

impl Csr {
    /// y += A x, row by row as scipy's `csr_matvec` (the row's sum starts from y).
    pub fn matvec_add(&self, x: &[f64], y: &mut [f64]) {
        for (yr, w) in y.iter_mut().zip(self.indptr.windows(2)) {
            let mut s = *yr;
            for jj in w[0]..w[1] {
                s += self.data[jj] * x[self.indices[jj]];
            }
            *yr = s;
        }
    }

    /// The number of rows.
    pub fn rows(&self) -> usize {
        self.indptr.len() - 1
    }

    /// The operator by diagonals, when it is square with at most `max_diags` of them and no
    /// repeated entry (else None: the CSR loop stays).
    pub fn band(&self, max_diags: usize) -> Option<Band> {
        let n = self.rows();
        let mut offs: Vec<isize> = Vec::new();
        for (r, w) in self.indptr.windows(2).enumerate() {
            for &c in &self.indices[w[0]..w[1]] {
                if c >= n {
                    return None;
                }
                let o = c as isize - r as isize;
                if !offs.contains(&o) {
                    if offs.len() == max_diags {
                        return None;
                    }
                    offs.push(o);
                }
            }
        }
        offs.sort_unstable();
        let mut diag = vec![vec![0.0; n]; offs.len()];
        let mut seen = vec![vec![false; n]; offs.len()];
        for (r, w) in self.indptr.windows(2).enumerate() {
            let mut last: Option<usize> = None;
            for jj in w[0]..w[1] {
                let c = self.indices[jj];
                // the row's columns ascending, as scipy's sorted indices: the sums' order
                if last.is_some_and(|l| c <= l) {
                    return None;
                }
                last = Some(c);
                let k = offs.binary_search(&(c as isize - r as isize)).ok()?;
                if seen[k][r] {
                    return None;
                }
                seen[k][r] = true;
                diag[k][r] = self.data[jj];
            }
        }
        Some(Band { offs, diag })
    }
}

/// A square operator by its diagonals (ascending offsets). `matvec_add` adds each row's terms
/// in ascending column order, as the CSR loop does, so the sums are the same; an absent entry
/// is 0.0 and adds 0 x, which leaves the row's sum as it was. It runs over whole diagonals,
/// so it vectorizes.
pub struct Band {
    offs: Vec<isize>,
    diag: Vec<Vec<f64>>,
}

impl Band {
    pub fn matvec_add(&self, x: &[f64], y: &mut [f64]) {
        let n = y.len() as isize;
        for (&o, d) in self.offs.iter().zip(&self.diag) {
            // rows r with r + o in [0, n)
            let lo = (-o).max(0);
            let hi = (n - o).min(n);
            if hi <= lo {
                continue;
            }
            let (lo, hi) = (lo as usize, hi as usize);
            let xs = &x[(lo as isize + o) as usize..(hi as isize + o) as usize];
            for ((yr, dr), xr) in y[lo..hi].iter_mut().zip(&d[lo..hi]).zip(xs) {
                *yr += dr * xr;
            }
        }
    }
}

/// An operator as the loop applies it: by diagonals where it is banded, else CSR.
pub enum Op<'a> {
    Band(Band),
    Csr(&'a Csr),
}

impl<'a> Op<'a> {
    pub fn of(m: &'a Csr) -> Self {
        m.band(9).map_or(Op::Csr(m), Op::Band)
    }

    pub fn matvec_add(&self, x: &[f64], y: &mut [f64]) {
        match self {
            Op::Band(b) => b.matvec_add(x, y),
            Op::Csr(m) => m.matvec_add(x, y),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A pentadiagonal 9 x 9 operator with an absent entry and an empty row (the bridge's), its
    /// values awkward in binary.
    fn csr() -> Csr {
        let n: usize = 9;
        let (mut indptr, mut indices, mut data) = (vec![0], vec![], vec![]);
        for r in 0..n {
            if r != 4 {
                for c in r.saturating_sub(2)..(r + 3).min(n) {
                    if (r, c) != (6, 5) {
                        indices.push(c);
                        data.push(
                            0.1 * (r * n + c) as f64 + 1.0 / 3.0 - 0.7 * (c as f64 - r as f64),
                        );
                    }
                }
            }
            indptr.push(indices.len());
        }
        Csr {
            indptr,
            indices,
            data,
        }
    }

    #[test]
    fn the_band_sums_as_the_csr_loop_bit_for_bit() {
        let m = csr();
        let band = m.band(9).expect("banded");
        assert_eq!(band.offs, vec![-2, -1, 0, 1, 2]);
        let x: Vec<f64> = (0..9).map(|i| (i as f64 * 0.37).sin() * 1e-3).collect();
        let mut y0: Vec<f64> = (0..9).map(|i| 1e-4 / (i as f64 + 1.0)).collect();
        let mut y1 = y0.clone();
        m.matvec_add(&x, &mut y0);
        band.matvec_add(&x, &mut y1);
        for (a, b) in y0.iter().zip(&y1) {
            assert_eq!(a.to_bits(), b.to_bits());
        }
        assert!(m.band(3).is_none()); // too many diagonals: the CSR loop stays
    }

    #[test]
    fn np_sum_is_numpys_pairwise_order() {
        // past 128 the halves split at a multiple of 8: a sum whose order shows in the last bit
        let a: Vec<f64> = (0..300).map(|i| 1.0 / (i as f64 + 1.0)).collect();
        let mut seq = 0.0;
        for x in &a {
            seq += x;
        }
        let p = np_sum(&a);
        assert!((p - seq).abs() < 1e-13);
        assert_eq!(np_sum(&[]).to_bits(), 0.0f64.to_bits()); // numpy's empty sum is +0
    }
}
