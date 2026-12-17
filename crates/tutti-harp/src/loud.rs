//! The loud window (`tutti/strings/harp/loud.py`): a plucked string's first moments on its own
//! modes, with the air's quadratic drag and the tension's modulation, until the drag fades.

use std::f64::consts::PI;

use faer::c64;

use crate::strings::Modes;

pub const RHO_AIR: f64 = 1.2;

#[derive(Clone, Debug, PartialEq, serde::Serialize, serde::Deserialize)]
#[serde(default)]
pub struct Loud {
    pub c_d: f64,
    pub tension_modulation: bool,
    pub f_max_hz: f64,
    pub k_max: usize,
    pub grid_per_mode: usize,
    pub end_share: f64,
    pub end_rise: f64,
    pub check_s: f64,
    pub max_s: f64,
}

impl Default for Loud {
    fn default() -> Loud {
        Loud {
            c_d: 1.5,
            tension_modulation: true,
            f_max_hz: 6000.0,
            k_max: 64,
            grid_per_mode: 4,
            end_share: 0.03,
            end_rise: 2e-4,
            check_s: 0.01,
            max_s: 2.0,
        }
    }
}

/// What the loud window leaves.
#[derive(Clone, Debug)]
pub struct Ring {
    pub q: [Vec<f64>; 2],
    pub v: [Vec<f64>; 2],
    pub end_force: [Vec<f64>; 2],
    /// Per polarization, (top, n) row-major per mode: k_n q_n(t) of the modes below fs / 4.
    pub slopes: [Vec<Vec<f64>>; 2],
    pub fs: f64,
    pub n_steps: usize,
    /// (n, P) per step: the drive's outputs over the window.
    pub driven: Option<Vec<Vec<f64>>>,
}

impl Ring {
    pub fn seconds(&self) -> f64 {
        self.n_steps as f64 / self.fs
    }
}

/// A dense complex (P, 2 K) map split for fast real products.
pub struct Drive {
    pub re: Vec<Vec<f64>>,
    pub im: Vec<Vec<f64>>,
    pub live: Vec<usize>,
    pub n_ports: usize,
}

impl Drive {
    pub fn new(rows: &[Vec<c64>]) -> Drive {
        let live = (0..rows.len())
            .filter(|&p| rows[p].iter().any(|v| v.norm_sqr() > 0.0))
            .collect::<Vec<_>>();
        Drive {
            re: live
                .iter()
                .map(|&p| rows[p].iter().map(|v| v.re).collect())
                .collect(),
            im: live
                .iter()
                .map(|&p| rows[p].iter().map(|v| v.im).collect())
                .collect(),
            live,
            n_ports: rows.len(),
        }
    }
}

#[allow(clippy::too_many_arguments)]
fn kick(
    qv: &[Vec<f64>; 2],
    vv: &[Vec<f64>; 2],
    loud: &Loud,
    k2: &[f64],
    stiff: &[f64],
    phi: &[Vec<f64>],
    n_grid: usize,
    k_drag: f64,
    dx: f64,
    mass: f64,
    ea: f64,
    acc: &mut [Vec<f64>; 2],
) -> (f64, f64) {
    let k_nl = k2.len();
    for p in 0..2 {
        acc[p].iter_mut().for_each(|a| *a = 0.0);
    }
    let (mut rise, mut pw) = (0.0, 0.0);
    if loud.tension_modulation {
        let mut s = 0.0;
        for p in 0..2 {
            for j in 0..k_nl {
                s += k2[j] * qv[p][j] * qv[p][j];
            }
        }
        rise = ea / 4.0 * s;
        for p in 0..2 {
            for j in 0..k_nl {
                acc[p][j] -= rise * stiff[j] * qv[p][j];
            }
        }
    }
    if loud.c_d > 0.0 {
        let mut vx = [vec![0.0; n_grid], vec![0.0; n_grid]];
        for p in 0..2 {
            for j in 0..k_nl {
                let vj = vv[p][j];
                if vj == 0.0 {
                    continue;
                }
                for (g, ph) in vx[p].iter_mut().zip(&phi[j]) {
                    *g += vj * ph;
                }
            }
        }
        let mut fx = [vec![0.0; n_grid], vec![0.0; n_grid]];
        let mut s3 = 0.0;
        for g in 0..n_grid {
            let speed = (vx[0][g] * vx[0][g] + vx[1][g] * vx[1][g]).sqrt();
            fx[0][g] = -k_drag * speed * vx[0][g];
            fx[1][g] = -k_drag * speed * vx[1][g];
            s3 += speed * speed * speed;
        }
        for p in 0..2 {
            for j in 0..k_nl {
                let mut a = 0.0;
                for (f, ph) in fx[p].iter().zip(&phi[j]) {
                    a += f * ph;
                }
                acc[p][j] += a * dx / mass;
            }
        }
        pw = k_drag * s3 * dx;
    }
    (rise, pw)
}

/// Run string `m` from its release state (q0, v0) with each mode at the complex frequency `lam`
/// ((2, K): the coupled items' own) and the loud window's forces, until the drag fades.
pub fn ring(
    m: &Modes,
    lam: &[Vec<c64>; 2],
    q0: &[Vec<f64>; 2],
    v0: &[Vec<f64>; 2],
    loud: &Loud,
    fs: f64,
    drive: Option<&Drive>,
) -> Ring {
    let s = &m.string;
    let big_k = m.len();
    let h = 1.0 / fs;
    let mass = m.modal_mass_kg();
    let gain = m.bridge_force_gain();
    let kn: Vec<f64> = m.n.iter().map(|n| n * PI / s.length_m).collect();
    let n_below = m.f_hz.iter().filter(|f| **f < loud.f_max_hz).count();
    let k_nl = loud.k_max.min(n_below.max(1)).min(big_k);
    let n_grid = 32usize.max(loud.grid_per_mode * k_nl);
    let xs: Vec<f64> = (0..n_grid)
        .map(|g| (g as f64 + 0.5) / n_grid as f64 * s.length_m)
        .collect();
    let phi: Vec<Vec<f64>> = (0..k_nl)
        .map(|j| xs.iter().map(|x| (kn[j] * x).sin()).collect())
        .collect();
    let dx = s.length_m / n_grid as f64;
    let k_drag = 0.5 * RHO_AIR * loud.c_d * s.diameter_m;
    let ea = s.ea();
    let t0 = s.tension_n();
    let k2: Vec<f64> = kn[..k_nl].iter().map(|k| k * k).collect();
    let stiff: Vec<f64> = k2.iter().map(|k| k / s.mu).collect();
    let sig: [Vec<f64>; 2] = [
        lam[0].iter().map(|l| -l.re).collect(),
        lam[1].iter().map(|l| -l.re).collect(),
    ];
    let wd: [Vec<f64>; 2] = [
        lam[0].iter().map(|l| l.im).collect(),
        lam[1].iter().map(|l| l.im).collect(),
    ];
    let w2: [Vec<f64>; 2] = [
        lam[0].iter().map(|l| l.norm_sqr()).collect(),
        lam[1].iter().map(|l| l.norm_sqr()).collect(),
    ];
    let e_step: [Vec<c64>; 2] = [
        lam[0].iter().map(|l| (l * h).exp()).collect(),
        lam[1].iter().map(|l| (l * h).exp()).collect(),
    ];
    let mut z: [Vec<c64>; 2] = [
        (0..big_k)
            .map(|j| c64::new(q0[0][j], -(v0[0][j] + sig[0][j] * q0[0][j]) / wd[0][j]))
            .collect(),
        (0..big_k)
            .map(|j| c64::new(q0[1][j], -(v0[1][j] + sig[1][j] * q0[1][j]) / wd[1][j]))
            .collect(),
    ];
    // the axial force's slopes: modes below fs / 4 above -80 dB of the largest slope
    let mut a0max = 0.0f64;
    for p in 0..2 {
        for j in 0..big_k {
            a0max = a0max.max(z[p][j].norm() * kn[j]);
        }
    }
    let mut tops = [0usize; 2];
    for p in 0..2 {
        for j in 0..big_k {
            if m.f_hz[j] < fs / 4.0 && z[p][j].norm() * kn[j] > 1e-4 * a0max.max(1e-30) {
                tops[p] = j + 1;
            }
        }
    }
    let n_max = (loud.max_s * fs) as usize;
    let mut end_f = [Vec::with_capacity(n_max), Vec::with_capacity(n_max)];
    let mut slopes: [Vec<Vec<f64>>; 2] = [vec![Vec::new(); tops[0]], vec![Vec::new(); tops[1]]];
    let n_check = 1usize.max(tutti_numpy::np::round_int(loud.check_s * fs) as usize);
    let mut driven: Option<Vec<Vec<f64>>> = drive.map(|_| Vec::new());
    let root_m = mass.sqrt();
    let m_wd = m.omega_d();
    let mut qn: [Vec<f64>; 2] = [
        z[0][..k_nl].iter().map(|c| c.re).collect(),
        z[1][..k_nl].iter().map(|c| c.re).collect(),
    ];
    let mut vn: [Vec<f64>; 2] = [
        (0..k_nl).map(|j| (lam[0][j] * z[0][j]).re).collect(),
        (0..k_nl).map(|j| (lam[1][j] * z[1][j]).re).collect(),
    ];
    let mut a = [
        [
            vec![0.0; k_nl],
            vec![0.0; k_nl],
            vec![0.0; k_nl],
            vec![0.0; k_nl],
        ],
        [
            vec![0.0; k_nl],
            vec![0.0; k_nl],
            vec![0.0; k_nl],
            vec![0.0; k_nl],
        ],
    ];
    for p in 0..2 {
        for j in 0..k_nl {
            let e = (-sig[p][j] * h).exp();
            let (cs, sn) = ((wd[p][j] * h).cos(), (wd[p][j] * h).sin());
            a[p][0][j] = e * (cs + sig[p][j] / wd[p][j] * sn);
            a[p][1][j] = e * sn / wd[p][j];
            a[p][2][j] = -e * w2[p][j] / wd[p][j] * sn;
            a[p][3][j] = e * (cs - sig[p][j] / wd[p][j] * sn);
        }
    }
    let mut acc = [vec![0.0; k_nl], vec![0.0; k_nl]];
    let (mut p_drag, mut p_lin, mut rise_sum) = (0.0f64, 0.0f64, 0.0f64);
    let (mut dt_rise, mut pw) = kick(
        &qn, &vn, loud, &k2, &stiff, &phi, n_grid, k_drag, dx, mass, ea, &mut acc,
    );
    let mut a_all = [
        vec![c64::new(0.0, 0.0); big_k],
        vec![c64::new(0.0, 0.0); big_k],
    ];
    let mut n = 0;
    for i in 0..n_max {
        rise_sum += dt_rise;
        p_drag += pw;
        let mut lin_p = 0.0;
        for p in 0..2 {
            for j in 0..k_nl {
                lin_p += sig[p][j] * mass * (vn[p][j] * vn[p][j] + w2[p][j] * qn[p][j] * qn[p][j]);
            }
        }
        let mut lin_q = 0.0;
        for p in 0..2 {
            for j in k_nl..big_k {
                let vv = (lam[p][j] * z[p][j]).re;
                let qq = z[p][j].re;
                lin_q += sig[p][j] * mass * (vv * vv + w2[p][j] * qq * qq);
            }
        }
        p_lin += lin_p;
        p_lin += lin_q;
        for p in 0..2 {
            let mut f = 0.0;
            for j in 0..k_nl {
                f += gain[j] * qn[p][j];
            }
            let mut fl = 0.0;
            for j in k_nl..big_k {
                fl += gain[j] * z[p][j].re;
            }
            end_f[p].push(f + fl);
            for (j, row) in slopes[p].iter_mut().enumerate() {
                let q = if j < k_nl { qn[p][j] } else { z[p][j].re };
                row.push(kn[j] * q);
            }
        }
        if let (Some(d), Some(out)) = (drive, driven.as_mut()) {
            for p in 0..2 {
                for j in 0..big_k {
                    let (q, v) = if j < k_nl {
                        (qn[p][j], vn[p][j])
                    } else {
                        (z[p][j].re, (lam[p][j] * z[p][j]).re)
                    };
                    a_all[p][j] = c64::new(root_m * q, -root_m * (v + m.sigma[j] * q) / m_wd[j]);
                }
            }
            let mut row = vec![0.0; d.n_ports];
            for (li, &port) in d.live.iter().enumerate() {
                let (dr, di) = (&d.re[li], &d.im[li]);
                let mut acc_r = 0.0;
                for p in 0..2 {
                    for j in 0..big_k {
                        let c = p * big_k + j;
                        acc_r += dr[c] * a_all[p][j].re - di[c] * a_all[p][j].im;
                    }
                }
                row[port] = acc_r;
            }
            out.push(row);
        }
        for p in 0..2 {
            for j in 0..k_nl {
                vn[p][j] += 0.5 * h * acc[p][j];
                let (q, v) = (qn[p][j], vn[p][j]);
                qn[p][j] = a[p][0][j] * q + a[p][1][j] * v;
                vn[p][j] = a[p][2][j] * q + a[p][3][j] * v;
            }
        }
        let got = kick(
            &qn, &vn, loud, &k2, &stiff, &phi, n_grid, k_drag, dx, mass, ea, &mut acc,
        );
        dt_rise = got.0;
        pw = got.1;
        for p in 0..2 {
            for j in 0..k_nl {
                vn[p][j] += 0.5 * h * acc[p][j];
            }
            for j in k_nl..big_k {
                z[p][j] *= e_step[p][j];
            }
        }
        n = i + 1;
        if (i + 1) % n_check == 0 {
            let share = p_drag / p_lin.max(1e-30);
            let rise = rise_sum / n_check as f64 / t0;
            p_drag = 0.0;
            p_lin = 0.0;
            rise_sum = 0.0;
            if share < loud.end_share && rise < loud.end_rise {
                break;
            }
        }
    }
    let mut q = [
        z[0].iter().map(|c| c.re).collect::<Vec<f64>>(),
        z[1].iter().map(|c| c.re).collect::<Vec<f64>>(),
    ];
    let mut v = [
        (0..big_k)
            .map(|j| (lam[0][j] * z[0][j]).re)
            .collect::<Vec<f64>>(),
        (0..big_k)
            .map(|j| (lam[1][j] * z[1][j]).re)
            .collect::<Vec<f64>>(),
    ];
    for p in 0..2 {
        q[p][..k_nl].copy_from_slice(&qn[p]);
        v[p][..k_nl].copy_from_slice(&vn[p]);
    }
    Ring {
        q,
        v,
        end_force: end_f,
        slopes,
        fs,
        n_steps: n,
        driven,
    }
}
