//! The sound at a microphone (`coupled.sound` / `body_drive` with `radiation.pressure_ports`):
//! the ports' forces drive the body's modes, each mode radiates by its frozen transfer T_m(f)
//! (the BEM box's, on a 10 Hz grid with the propagation to the box's middle taken out):
//!
//! ```text
//! p(f) = rho s^2 sum_m T_m(f) e^{-j k r_ref} (sum_p F_p(f) shape_p,m) / den_m(f)
//! ```
//!
//! Done here mode by mode in the time domain (each mode's drive sum_p shape_p,m F_p(t), then its
//! FFT), which is the reference's sum in another order: round-off apart.

use std::f64::consts::PI;

use faer::c64;

use crate::axial::{Plans, irfft, rfft2};
use crate::coupled::Body;

/// A microphone's frozen transfer (`spec.transfer`).
pub struct Transfer {
    pub name: String,
    pub df_hz: f64,
    pub n_grid: usize,
    pub n_modes: usize,
    pub r_ref_m: f64,
    /// (n_grid, n_modes), frequency-major.
    pub t: Vec<c64>,
}

#[derive(serde::Deserialize)]
struct Head {
    name: String,
    df_hz: f64,
    n_grid: usize,
    n_modes: usize,
    r_ref_m: f64,
}

impl Transfer {
    /// From `transfer_<name>.json` and its `.bin` (re / im interleaved, little-endian f64).
    pub fn from_parts(head_json: &str, raw: &[u8]) -> Result<Transfer, String> {
        let h: Head = serde_json::from_str(head_json).map_err(|e| e.to_string())?;
        let want = h.n_grid * h.n_modes * 16;
        if raw.len() != want {
            return Err(format!(
                "transfer {}: {} bytes, {want} expected",
                h.name,
                raw.len()
            ));
        }
        let t = raw
            .chunks_exact(16)
            .map(|b| {
                let re = f64::from_le_bytes(b[..8].try_into().expect("8 bytes"));
                let im = f64::from_le_bytes(b[8..].try_into().expect("8 bytes"));
                c64::new(re, im)
            })
            .collect();
        Ok(Transfer {
            name: h.name,
            df_hz: h.df_hz,
            n_grid: h.n_grid,
            n_modes: h.n_modes,
            r_ref_m: h.r_ref_m,
            t,
        })
    }

    /// T_m(f) for mode `m`, the delay restored (`Radiation.at`).
    pub fn at(&self, f_hz: f64, c_air: f64, m: usize) -> c64 {
        let pos = (f_hz / self.df_hz).clamp(0.0, self.n_grid as f64 - 1.000001);
        let i = pos as usize;
        let w = pos - i as f64;
        let k = 2.0 * PI * f_hz / c_air;
        let delay = c64::new(0.0, -k * self.r_ref_m).exp();
        let (a, b) = (
            self.t[i * self.n_modes + m],
            self.t[(i + 1) * self.n_modes + m],
        );
        ((1.0 - w) * a + w * b) * delay
    }
}

/// The pressure (Pa) at `tr`'s microphone from `forces` (P, n) at ports of `shapes` (P, modes).
pub fn body_drive(
    body: &Body,
    tr: &Transfer,
    shapes: &[&[f64]],
    forces: &[&[f64]],
    fs: f64,
) -> Vec<f64> {
    body_drive_leaned(body, tr, shapes, forces, fs, None)
        .into_iter()
        .next()
        .unwrap_or_default()
}

/// [`body_drive`], and with `leans` (a row of nine per body mode, `spec.leans`) the room's nine
/// channels after it: each mode's share of the microphone's sound times its lean (the sound
/// toward the microphone's direction, at its distance).
pub fn body_drive_leaned(
    body: &Body,
    tr: &Transfer,
    shapes: &[&[f64]],
    forces: &[&[f64]],
    fs: f64,
    leans: Option<&[[f64; 9]]>,
) -> Vec<Vec<f64>> {
    let rows = 1 + leans.map_or(0, |_| 9);
    let n = forces.first().map(|f| f.len()).unwrap_or(0);
    if n == 0 {
        return vec![Vec::new(); rows];
    }
    let n_modes = body.n_modes();
    assert_eq!(n_modes, tr.n_modes, "the transfer is another body's");
    let nfft = (n + (4.0 * fs) as usize).next_power_of_two();
    let half = nfft / 2 + 1;
    let live: Vec<usize> = (0..forces.len())
        .filter(|&p| forces[p].iter().any(|x| *x != 0.0))
        .collect();
    let plans = Plans::default();
    let n_th = std::thread::available_parallelism()
        .map(|x| x.get())
        .unwrap_or(4)
        .min(if rows > 1 { 6 } else { 16 });
    // modes in pairs (one complex FFT for two real drives), the pairs shared out among threads
    let pairs: Vec<(usize, Option<usize>)> = (0..n_modes)
        .step_by(2)
        .map(|m| (m, (m + 1 < n_modes).then_some(m + 1)))
        .collect();
    let next = std::sync::atomic::AtomicUsize::new(0);
    let parts: Vec<Vec<Vec<c64>>> = std::thread::scope(|sc| {
        let hs: Vec<_> = (0..n_th)
            .map(|_| {
                let (live, pairs, next, plans) = (&live, &pairs, &next, &plans);
                sc.spawn(move || {
                    let mut h = vec![vec![c64::new(0.0, 0.0); half]; rows];
                    let mut d = [vec![0.0; n], vec![0.0; n]];
                    loop {
                        let k = next.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
                        let Some(&(ma, mb)) = pairs.get(k) else { break };
                        for (slot, m) in [(0, Some(ma)), (1, mb)] {
                            d[slot].iter_mut().for_each(|x| *x = 0.0);
                            let Some(m) = m else { continue };
                            for &p in live {
                                let c = shapes[p][m];
                                if c != 0.0 {
                                    for (x, f) in d[slot].iter_mut().zip(forces[p]) {
                                        *x += c * f;
                                    }
                                }
                            }
                        }
                        let (fa, fb) = rfft2(&d[0], &d[1], nfft, plans);
                        for j in 0..half {
                            let f = j as f64 * fs / nfft as f64;
                            let s = c64::new(0.0, 2.0 * PI * f);
                            let s2r = s * s * body.rho_air;
                            let den = |m: usize| {
                                let wm = 2.0 * PI * body.f_hz[m];
                                c64::new(wm * wm, 0.0) + s * s + 2.0 * body.zeta[m] * wm * s
                            };
                            let pa = s2r * (tr.at(f, body.c_air, ma) * fa[j] / den(ma));
                            let pb =
                                mb.map(|mb| s2r * (tr.at(f, body.c_air, mb) * fb[j] / den(mb)));
                            h[0][j] += pa + pb.unwrap_or_default();
                            if let Some(l) = leans {
                                for c in 0..9 {
                                    let mut v = pa * l[ma][c];
                                    if let (Some(mb), Some(pb)) = (mb, pb) {
                                        v += pb * l[mb][c];
                                    }
                                    h[1 + c][j] += v;
                                }
                            }
                        }
                    }
                    h
                })
            })
            .collect();
        hs.into_iter()
            .map(|h| h.join().expect("sound thread"))
            .collect()
    });
    (0..rows)
        .map(|r| {
            let mut h = vec![c64::new(0.0, 0.0); half];
            for p in &parts {
                for (a, b) in h.iter_mut().zip(&p[r]) {
                    *a += b;
                }
            }
            irfft(&h, nfft, n, &plans)
        })
        .collect()
}

/// The sound of a take (Pa at `tr`'s microphone): the strings' end forces at their ports and,
/// with `axial`, their axial forces at theirs (`coupled.sound`).
pub fn sound(
    body: &Body,
    tr: &Transfer,
    forces: &[Vec<f64>],
    axial: Option<&[Vec<f64>]>,
    fs: f64,
) -> Vec<f64> {
    let mut shapes: Vec<&[f64]> = body.ports.iter().map(|r| r.as_slice()).collect();
    let mut frc: Vec<&[f64]> = forces.iter().map(|r| r.as_slice()).collect();
    if let Some(ax) = axial {
        shapes.extend(body.axial_ports.iter().map(|r| r.as_slice()));
        frc.extend(ax.iter().map(|r| r.as_slice()));
    }
    body_drive(body, tr, &shapes, &frc, fs)
}

/// [`sound`] with the room's nine channels after it (`leans`), all at `tr`'s distance.
pub fn sound_leaned(
    body: &Body,
    tr: &Transfer,
    forces: &[Vec<f64>],
    axial: Option<&[Vec<f64>]>,
    fs: f64,
    leans: Option<&[[f64; 9]]>,
) -> Vec<Vec<f64>> {
    let mut shapes: Vec<&[f64]> = body.ports.iter().map(|r| r.as_slice()).collect();
    let mut frc: Vec<&[f64]> = forces.iter().map(|r| r.as_slice()).collect();
    if let Some(ax) = axial {
        shapes.extend(body.axial_ports.iter().map(|r| r.as_slice()));
        frc.extend(ax.iter().map(|r| r.as_slice()));
    }
    body_drive_leaned(body, tr, &shapes, &frc, fs, leans)
}
