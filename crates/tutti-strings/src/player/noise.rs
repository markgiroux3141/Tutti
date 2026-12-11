//! The player's random parts, each from its own stream (`player.rng(seed, name)`): the arm's
//! tremor in the bow force, the rosin's grain per contact point (`rosin_noise`), the bow's wander
//! (`_wander`) and the vibrato (`_vibrato`, the drifting sine and the hand's irregular cycles).

use super::npy::{clip, cpow, cumsum, interp_many, mean, py_max, sosfilt, std};
use super::profile::PlayerProfile;
use crate::random::player_rng;

impl PlayerProfile {
    /// The bow force's relative fluctuation: `butter(2, 40 Hz)` on "violin bow"'s normals, rms
    /// `BOW_NOISE`.
    pub fn bow_noise(&self, n: usize, seed: u64) -> Vec<f64> {
        let x = player_rng(seed, "violin bow").standard_normals(n);
        let mut y = sosfilt(&self.filters.bow_noise, &x);
        let sq: Vec<f64> = y.iter().map(|v| v * v).collect();
        let scale = self.constants.bow_noise / py_max(mean(&sq).sqrt(), 1e-30);
        for v in y.iter_mut() {
            *v *= scale;
        }
        y
    }

    /// `rosin_noise(n, seed, level, band, name)`: (n, points) row-major.
    pub fn rosin(&self, n: usize, seed: u64, level: f64, sos: &[[f64; 6]], name: &str) -> Vec<f64> {
        let pts = self.constants.rosin_points;
        let mut out = vec![0.0; n * pts];
        for m in 0..pts {
            let x = player_rng(seed, &format!("{name} {m}")).standard_normals(n);
            let y = sosfilt(sos, &x);
            let s = py_max(std(&y), 1e-30);
            for (i, v) in y.iter().enumerate() {
                out[i * pts + m] = level * v / s;
            }
        }
        out
    }

    /// `_wander(n, seed, name, band)`: unit rms, band-limited at 200 Hz, interpolated to FS_SIM.
    pub fn wander(&self, n: usize, seed: u64, name: &str, sos: &[[f64; 6]]) -> Vec<f64> {
        let fs_lo = 200.0;
        let m = (n as f64 / self.fs * fs_lo) as usize + 4;
        let x = player_rng(seed, name).standard_normals(m + 2000);
        let mut y = sosfilt(sos, &x).split_off(2000);
        let s = py_max(std(&y), 1e-30);
        for v in y.iter_mut() {
            *v /= s;
        }
        let t: Vec<f64> = (0..n).map(|i| i as f64 / self.fs).collect();
        let grid: Vec<f64> = (0..m).map(|i| i as f64 / fs_lo).collect();
        interp_many(&t, &grid, &y)
    }

    /// `_vibrato(n, seed, rate_hz, cents, hand)`: the finger's relative position.
    pub fn vibrato(
        &self,
        n: usize,
        seed: u64,
        rate_hz: Option<&[f64]>,
        cents: Option<&[f64]>,
        hand: bool,
    ) -> Vec<f64> {
        let c = &self.constants;
        let two_pi = 2.0 * std::f64::consts::PI;
        let swing_at = |i: usize| cents.map_or(c.vibrato_cents, |a| a[i]);
        let rate_at = |i: usize| rate_hz.map_or(c.vibrato_hz, |a| a[i]);
        if hand {
            let mut g = player_rng(seed, "violin vibrato cycles");
            let rate: Vec<f64> = (0..n).map(rate_at).collect();
            let nominal: Vec<f64> = cumsum(&rate).iter().map(|v| v / self.fs).collect();
            let k_max = nominal[n - 1] as usize + 2;
            let period: Vec<f64> = g
                .standard_normals(k_max)
                .iter()
                .map(|e| clip(1.0 + c.vibrato_period_sd * e, 0.7, 1.3))
                .collect();
            let per: Vec<f64> = (0..n)
                .map(|i| rate[i] / period[nominal[i].floor() as usize])
                .collect();
            let cyc: Vec<f64> = cumsum(&per).iter().map(|v| v / self.fs).collect();
            let e = g.standard_normals(k_max);
            let rho = c.vibrato_swing_rho;
            let root = (1.0 - rho * rho).sqrt();
            let mut ar = vec![0.0; k_max];
            ar[0] = e[0];
            for i in 1..k_max {
                ar[i] = rho * ar[i - 1] + root * e[i];
            }
            let swing_k: Vec<f64> = ar
                .iter()
                .map(|a| clip(1.0 + c.vibrato_swing_sd * a, 0.4, 1.6))
                .collect();
            let ks: Vec<f64> = (0..k_max).map(|k| k as f64).collect();
            let at_k = interp_many(&cyc, &ks, &swing_k);
            return (0..n)
                .map(|i| {
                    let swing = swing_at(i) * at_k[i];
                    -(cpow(2.0, swing / 1200.0 * (two_pi * cyc[i]).sin()) - 1.0)
                })
                .collect();
        }
        let mut g = player_rng(seed, "violin vibrato");
        let mut drift = sosfilt(&self.filters.vibrato_drift, &g.standard_normals(n));
        let scale = 0.04 / py_max(std(&drift), 1e-30);
        for v in drift.iter_mut() {
            *v *= scale;
        }
        let r: Vec<f64> = (0..n).map(|i| rate_at(i) * (1.0 + drift[i])).collect();
        let phase: Vec<f64> = cumsum(&r).iter().map(|v| two_pi * v / self.fs).collect();
        (0..n)
            .map(|i| -(cpow(2.0, swing_at(i) / 1200.0 * phase[i].sin()) - 1.0))
            .collect()
    }
}
