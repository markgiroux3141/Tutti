//! The harpist's fingertip on one string: a contact simulation of the whole gesture
//! (`tutti/strings/harp/finger.py`; its docstring is the model's description). The string on
//! its own modes with rigid ends, both polarizations, stepped exactly at `FS_SIM`; the fingertip
//! a pulp, a skin layer and a skin node; the contact unilateral along the pad's normal and
//! Coulomb along it; the placing a loss on the patch's velocity, exact per level.

use std::collections::HashMap;
use std::f64::consts::PI;

use crate::expm::expm;
use crate::strings::Modes;

pub const FS_SIM: f64 = 96_000.0;
pub const PLACE_LEVELS: usize = 64;
pub const LAND_TOL_M: f64 = 5.0e-6;
pub const LAND_TOL_FRAC: f64 = 0.004;

/// The fingertip's mechanics (SI), `finger.Pad`.
#[derive(Clone, Debug, PartialEq, serde::Serialize, serde::Deserialize)]
#[serde(default)]
pub struct Pad {
    pub pulp_k_n_m: f64,
    pub pulp_c_a_n_s_m: f64,
    pub pulp_c_b_per_m: f64,
    pub skin_mass_kg: f64,
    pub skin_r_n_s_m: f64,
    pub skin_k_n_m: f64,
    pub shear_k_n_m: f64,
    pub mu: f64,
    pub contact_k_n_m: f64,
    pub place_z_frac: f64,
    pub width_m: f64,
    /// None: per string (`tip_radius`).
    pub tip_radius_m: Option<f64>,
}

impl Default for Pad {
    fn default() -> Pad {
        Pad {
            pulp_k_n_m: 1000.0,
            pulp_c_a_n_s_m: 650.0,
            pulp_c_b_per_m: 70.0,
            skin_mass_kg: 2.0e-4,
            skin_r_n_s_m: 1.0,
            skin_k_n_m: 5.0e3,
            shear_k_n_m: 1.0e3,
            mu: 0.97,
            contact_k_n_m: 0.0,
            place_z_frac: 0.05,
            width_m: 0.02,
            tip_radius_m: None,
        }
    }
}

impl Pad {
    /// The soft fingertip for the flick (`finger.SOFT_PAD`).
    pub fn soft() -> Pad {
        Pad {
            skin_mass_kg: 2.0e-5,
            contact_k_n_m: 1000.0,
            ..Pad::default()
        }
    }
}

/// The player's controls for one pluck (`finger.Gesture`).
#[derive(Clone, Debug, PartialEq, serde::Serialize, serde::Deserialize)]
#[serde(default)]
pub struct Gesture {
    pub grip_n: f64,
    pub slide_m: f64,
    pub turn_deg: f64,
    pub turn_s: f64,
    pub stick_s: f64,
    pub angle_deg: f64,
    pub position: Option<f64>,
    pub land_speed_m_s: f64,
    pub gap_m: f64,
    pub ramp_s: f64,
    /// The fingerprint's friction noise: off in the reference (not yet checked) and not ported.
    pub ridge_noise: f64,
    pub sense_s: f64,
    pub place_s: f64,
    pub flick: bool,
    pub flick_depth_m: f64,
    pub place_firm: f64,
    pub place_ramp_s: f64,
}

impl Default for Gesture {
    fn default() -> Gesture {
        Gesture {
            grip_n: 5.0,
            slide_m: 0.8e-3,
            turn_deg: 45.0,
            turn_s: 0.02,
            stick_s: 0.15,
            angle_deg: 25.0,
            position: None,
            land_speed_m_s: 0.004,
            gap_m: 0.04e-3,
            ramp_s: 0.02,
            ridge_noise: 0.0,
            sense_s: 0.01,
            place_s: 0.0,
            flick: false,
            flick_depth_m: 0.0,
            place_firm: 1.0,
            place_ramp_s: 0.1,
        }
    }
}

/// p / mf / f (`finger.DYNAMICS`).
pub fn dynamic(name: &str) -> Result<Gesture, String> {
    let (grip, slide) = match name {
        "p" => (3.0, 0.53e-3),
        "mf" => (4.5, 0.73e-3),
        "f" => (10.0, 1.47e-3),
        _ => return Err(format!("no harp dynamic {name:?}")),
    };
    Ok(Gesture {
        grip_n: grip,
        slide_m: slide,
        ..Gesture::default()
    })
}

/// The quick gesture's pull (`finger.QUICK`).
pub fn quick(g: &Gesture) -> Gesture {
    Gesture {
        stick_s: 0.03,
        ramp_s: 0.01,
        turn_s: 0.01,
        ..g.clone()
    }
}

/// The flick (`finger.FLICK`).
pub fn flicked(g: &Gesture, speed: f64) -> Gesture {
    Gesture {
        flick: true,
        gap_m: 3.0e-3,
        turn_s: 0.01,
        flick_depth_m: 1.0e-3,
        land_speed_m_s: speed,
        ..g.clone()
    }
}

const POSITION_POINTS: [(f64, f64); 6] = [
    (2.0, 0.33),
    (9.0, 0.47),
    (27.0, 0.47),
    (28.0, 0.25),
    (33.0, 0.25),
    (34.0, 0.43),
];
const TIP_TREBLE: (f64, f64) = (10.0, 1.0e-3);
const TIP_PRESS_FROM: f64 = 14.0;
const TIP_GRIP_POINTS: [(f64, f64); 3] = [(3.0, 3.0e-3), (4.5, 4.0e-3), (10.0, 5.0e-3)];
const TIP_LOW_FROM: f64 = 28.0;
const TIP_LOW_GRIP_POINTS: [(f64, f64); 3] = [(3.0, 1.0e-3), (4.5, 1.5e-3), (10.0, 2.0e-3)];

fn label_index(label: &str) -> f64 {
    if label == "00" {
        -1.0
    } else {
        label.parse::<f64>().expect("a harp string's label")
    }
}

fn interp(x: f64, pts: &[(f64, f64)]) -> f64 {
    let xs: Vec<f64> = pts.iter().map(|p| p.0).collect();
    let ys: Vec<f64> = pts.iter().map(|p| p.1).collect();
    tutti_numpy::np::interp(x, &xs, &ys)
}

/// Where the string is plucked, a fraction of its length from the board.
pub fn plucking_position(label: &str) -> f64 {
    interp(label_index(label), &POSITION_POINTS)
}

/// The fingertip end's radius on string `label` for a grip of `grip_n`.
pub fn tip_radius(label: &str, grip_n: f64) -> f64 {
    let i = label_index(label);
    if i >= TIP_LOW_FROM {
        return interp(grip_n, &TIP_LOW_GRIP_POINTS);
    }
    let low = interp(grip_n, &TIP_GRIP_POINTS);
    interp(i, &[(TIP_TREBLE.0, TIP_TREBLE.1), (TIP_PRESS_FROM, low)])
}

/// One pluck's contact window, from the gesture's start to the release.
#[derive(Clone, Debug)]
pub struct Window {
    pub q: [Vec<f64>; 2],
    pub v: [Vec<f64>; 2],
    /// (2, n) the end forces at the board over the window, at `fs_out`.
    pub end_force: [Vec<f64>; 2],
    pub fs_out: f64,
    pub n_steps: usize,
    pub landed_s: f64,
    pub turn_s: f64,
    pub slip_s: f64,
    /// The string's displacement at the contact at the release.
    pub displacement_m: f64,
    pub energy_j: f64,
}

impl Window {
    pub fn seconds(&self) -> f64 {
        self.n_steps as f64 / FS_SIM
    }
}

/// The placed finger's loss (N s/m) at the gesture's pressure, capped at the skin's.
pub fn place_loss(m: &Modes, g: &Gesture, pad: &Pad) -> f64 {
    let s = &m.string;
    let gentle = pad.place_z_frac * 2.0 * (s.tension_n() * s.mu).sqrt();
    (gentle * g.place_firm).min(gentle.max(pad.skin_r_n_s_m))
}

/// The firmest placing: the skin's whole loss (1 where the gentle loss is already more).
pub fn max_firm(m: &Modes, pad: &Pad) -> f64 {
    (pad.skin_r_n_s_m / place_loss(m, &Gesture::default(), pad)).max(1.0)
}

/// A level matrix's key: the string and the pad's numbers' bits.
type LevelKey = (String, u64, u64, u64, u64);

/// A value per polarization.
type Pair = [Vec<f64>; 2];

/// The placing's exact one-step matrices per level (`finger._level_matrix`), cached.
#[derive(Default)]
pub struct Levels {
    cache: HashMap<LevelKey, HashMap<usize, Vec<f64>>>,
}

impl Levels {
    fn matrix(&mut self, m: &Modes, sw: &[f64], r: f64, lv: usize) -> &Vec<f64> {
        let key = (
            m.string.label.clone(),
            m.f_hz
                .iter()
                .fold(0u64, |a, f| a.rotate_left(7) ^ f.to_bits()),
            sw.iter().fold(0u64, |a, f| a.rotate_left(7) ^ f.to_bits()),
            r.to_bits(),
            m.sigma
                .iter()
                .fold(0u64, |a, f| a.rotate_left(7) ^ f.to_bits()),
        );
        if self.cache.len() > 64 && !self.cache.contains_key(&key) {
            self.cache.clear();
        }
        let per = self.cache.entry(key).or_default();
        per.entry(lv).or_insert_with(|| {
            // exp(A / fs) of the state (q, v), solved on (w q, v): the same matrix in exact
            // arithmetic, but its norm ~ w h instead of ~ w^2 h (1.3 against 1.6e5 at 20 kHz), so
            // the scaling and squaring needs no 15 squarings that lose it (the reference's scipy
            // expm estimates the powers' norms instead: Al-Mohy & Higham 2009)
            let k = sw.len();
            let mass = m.modal_mass_kg();
            let w = m.omega();
            let n2 = 2 * k;
            let mut a = vec![0.0; n2 * n2];
            for i in 0..k {
                a[i * n2 + k + i] = w[i];
                a[(k + i) * n2 + i] = -w[i];
                a[(k + i) * n2 + k + i] = -2.0 * m.sigma[i];
                for j in 0..k {
                    a[(k + i) * n2 + k + j] -=
                        r * lv as f64 / PLACE_LEVELS as f64 * (sw[i] / mass) * sw[j];
                }
            }
            for x in &mut a {
                *x /= FS_SIM;
            }
            let mut e = expm(&a, n2);
            // back to (q, v): E = D^-1 E' D with D = diag(w, 1)
            for i in 0..n2 {
                for j in 0..n2 {
                    let di = if i < k { 1.0 / w[i] } else { 1.0 };
                    let dj = if j < k { w[j] } else { 1.0 };
                    e[i * n2 + j] *= di * dj;
                }
            }
            e
        })
    }
}

fn level_at(i: usize, ramp_s: f64) -> usize {
    let h = 1.0 / FS_SIM;
    let frac = if ramp_s > 0.0 {
        ((i as f64 + 0.5) * h / ramp_s).min(1.0)
    } else {
        1.0
    };
    tutti_numpy::np::round_int((0.5 - 0.5 * (PI * frac).cos()) * PLACE_LEVELS as f64) as usize
}

/// x' = M x for the state (2K, 2) stored as two columns.
fn step_state(mat: &[f64], x: &mut [Vec<f64>; 2], tmp: &mut [Vec<f64>; 2]) {
    let n2 = x[0].len();
    for c in 0..2 {
        for i in 0..n2 {
            let row = &mat[i * n2..(i + 1) * n2];
            let mut acc = 0.0;
            for (rv, xv) in row.iter().zip(&x[c]) {
                acc += rv * xv;
            }
            tmp[c][i] = acc;
        }
    }
    std::mem::swap(x, tmp);
}

/// How long the finger, placed at `g`'s pressure on the string in the state (q0, v0), takes to
/// bring its swing at the patch under `tol_m`; None if not within `max_s` (`finger.settle_time`).
#[allow(clippy::too_many_arguments)]
pub fn settle_time(
    m: &Modes,
    q0: &[Vec<f64>; 2],
    v0: &[Vec<f64>; 2],
    g: &Gesture,
    pad: &Pad,
    max_s: f64,
    tol_m: f64,
    levels: &mut Levels,
) -> Option<f64> {
    let s = &m.string;
    let pos = g.position.unwrap_or_else(|| plucking_position(&s.label));
    let sw = m.spread_weights(pos * s.length_m, pad.width_m);
    let k = sw.len();
    let r = place_loss(m, g, pad);
    let wd = m.omega_d();
    let mut x = [vec![0.0; 2 * k], vec![0.0; 2 * k]];
    for c in 0..2 {
        x[c][..k].copy_from_slice(&q0[c]);
        x[c][k..].copy_from_slice(&v0[c]);
    }
    let mut tmp = [vec![0.0; 2 * k], vec![0.0; 2 * k]];
    let h = 1.0 / FS_SIM;
    let check = (0.5e-3 * FS_SIM) as usize;
    let n = (max_s * FS_SIM) as usize;
    for i in 0..n {
        if i % check == 0 {
            let mut big = 0.0f64;
            for c in 0..2 {
                let (mut re, mut im) = (0.0, 0.0);
                for j in 0..k {
                    let q = x[c][j];
                    let v = x[c][k + j];
                    re += q * sw[j];
                    im += -(v + m.sigma[j] * q) / wd[j] * sw[j];
                }
                big = big.max((re * re + im * im).sqrt());
            }
            if big <= tol_m {
                return Some(i as f64 * h);
            }
        }
        let lv = level_at(i, g.place_ramp_s);
        let mat = levels.matrix(m, &sw, r, lv);
        step_state(mat, &mut x, &mut tmp);
    }
    None
}

/// The finger placed on the string for `n` steps from (q0, v0) (`finger._place`): the state after
/// it and the end forces (2, n / decim + 1) from the start, inclusive.
#[allow(clippy::too_many_arguments)]
fn place(
    m: &Modes,
    sw: &[f64],
    q0: &[Vec<f64>; 2],
    v0: &[Vec<f64>; 2],
    r: f64,
    ramp_s: f64,
    n: usize,
    decim: usize,
    levels: &mut Levels,
) -> (Pair, Pair, Pair) {
    let k = sw.len();
    let gain = m.bridge_force_gain();
    let dot = |a: &[f64], b: &[f64]| {
        tutti_numpy::np::np_sum(&a.iter().zip(b).map(|(x, y)| x * y).collect::<Vec<_>>())
    };
    let n_out = n / decim + 1;
    let mut ef = [vec![0.0; n_out], vec![0.0; n_out]];
    ef[0][0] = dot(&gain, &q0[0]);
    ef[1][0] = dot(&gain, &q0[1]);
    let mut x = [vec![0.0; 2 * k], vec![0.0; 2 * k]];
    for c in 0..2 {
        x[c][..k].copy_from_slice(&q0[c]);
        x[c][k..].copy_from_slice(&v0[c]);
    }
    let mut tmp = [vec![0.0; 2 * k], vec![0.0; 2 * k]];
    for i in 0..n {
        let lv = level_at(i, ramp_s);
        let mat = levels.matrix(m, sw, r, lv);
        step_state(mat, &mut x, &mut tmp);
        if (i + 1) % decim == 0 {
            for c in 0..2 {
                ef[c][(i + 1) / decim] = dot(&gain, &x[c][..k]);
            }
        }
    }
    let q = [x[0][..k].to_vec(), x[1][..k].to_vec()];
    let v = [x[0][k..].to_vec(), x[1][k..].to_vec()];
    (q, v, ef)
}

fn rot(v: [f64; 2], ang: f64) -> [f64; 2] {
    let (c, s) = (ang.cos(), ang.sin());
    [c * v[0] - s * v[1], s * v[0] + c * v[1]]
}

#[derive(Clone, Copy)]
struct Cx {
    re: f64,
    im: f64,
}

/// Simulate the gesture on the string's modes `m` (rigid ends) from its state (q0, v0; at rest
/// if None) to the release (`finger.play`).
#[allow(clippy::too_many_arguments)]
pub fn play(
    m: &Modes,
    g: &Gesture,
    pad: &Pad,
    q0: Option<&[Vec<f64>; 2]>,
    v0: Option<&[Vec<f64>; 2]>,
    fs_out: f64,
    max_s: f64,
    levels: &mut Levels,
) -> Result<Window, String> {
    if g.ridge_noise != 0.0 {
        return Err("the fingerprint's ridge noise is not ported (off in the reference)".into());
    }
    let s = &m.string;
    let h = 1.0 / FS_SIM;
    let kk = m.len();
    let pos = g.position.unwrap_or_else(|| plucking_position(&s.label));
    let r_tip = pad
        .tip_radius_m
        .unwrap_or_else(|| tip_radius(&s.label, g.grip_n));
    let sw = m.spread_weights(pos * s.length_m, pad.width_m);
    let mass = m.modal_mass_kg();
    let w = m.omega();
    let wd = m.omega_d();
    let sig = &m.sigma;
    // z' = z E + H F (the force held over the step)
    let mut e_step = vec![Cx { re: 0.0, im: 0.0 }; kk];
    let mut hz = vec![Cx { re: 0.0, im: 0.0 }; kk];
    for j in 0..kk {
        let mag = (-sig[j] * h).exp();
        let (ec, es) = ((wd[j] * h).cos() * mag, (wd[j] * h).sin() * mag);
        e_step[j] = Cx { re: ec, im: es };
        // kappa = 1 - j sigma / wd; (1 - E) s / (M w^2)
        let (kr, ki) = (1.0, -sig[j] / wd[j]);
        let (ar, ai) = (1.0 - ec, -es);
        let f = sw[j] / (mass * w[j] * w[j]);
        hz[j] = Cx {
            re: (kr * ar - ki * ai) * f,
            im: (kr * ai + ki * ar) * f,
        };
    }
    let comp: f64 = tutti_numpy::np::np_sum(&(0..kk).map(|j| sw[j] * hz[j].re).collect::<Vec<_>>());
    let gain = m.bridge_force_gain();
    let k_static = 1.0
        / tutti_numpy::np::np_sum(
            &(0..kk)
                .map(|j| sw[j] * sw[j] / (mass * w[j] * w[j]))
                .collect::<Vec<_>>(),
        );
    let zero = [vec![0.0; kk], vec![0.0; kk]];
    let mut q0 = q0.cloned().unwrap_or_else(|| zero.clone());
    let mut v0 = v0.cloned().unwrap_or_else(|| zero.clone());
    let decim = tutti_numpy::np::round_int(FS_SIM / fs_out) as usize;
    let mut n_place = 0usize;
    let mut ef_place: Option<[Vec<f64>; 2]> = None;
    let r_place = place_loss(m, g, pad);
    let moving = q0
        .iter()
        .chain(v0.iter())
        .any(|v| v.iter().any(|x| *x != 0.0));
    let placed = g.place_s > 0.0 && moving;
    if placed {
        n_place = tutti_numpy::np::round_int(g.place_s * fs_out) as usize * decim;
        let (q, v, ef) = place(
            m,
            &sw,
            &q0,
            &v0,
            r_place,
            g.place_ramp_s,
            n_place,
            decim,
            levels,
        );
        q0 = q;
        v0 = v;
        ef_place = Some(ef);
    } else if g.place_s > 0.0 {
        n_place = tutti_numpy::np::round_int(g.place_s * fs_out) as usize * decim;
        let n_out = n_place / decim + 1;
        ef_place = Some([vec![0.0; n_out], vec![0.0; n_out]]);
    }
    // the placed loss in the gesture: the patch's velocity response to a force held over a step
    let hv: Vec<f64> = (0..kk)
        .map(|j| -wd[j] * hz[j].im - sig[j] * hz[j].re)
        .collect();
    let comp_v: f64 = tutti_numpy::np::np_sum(&(0..kk).map(|j| sw[j] * hv[j]).collect::<Vec<_>>());
    let mut z: [Vec<Cx>; 2] = [
        (0..kk)
            .map(|j| Cx {
                re: q0[0][j],
                im: -(v0[0][j] + sig[j] * q0[0][j]) / wd[j],
            })
            .collect(),
        (0..kk)
            .map(|j| Cx {
                re: q0[1][j],
                im: -(v0[1][j] + sig[j] * q0[1][j]) / wd[j],
            })
            .collect(),
    ];
    let dot = |a: &[f64], b: &[f64]| {
        tutti_numpy::np::np_sum(&a.iter().zip(b).map(|(x, y)| x * y).collect::<Vec<_>>())
    };
    let pull = [
        g.angle_deg.to_radians().cos(),
        g.angle_deg.to_radians().sin(),
    ];
    let mut nrm = pull;
    let mut tan = rot(nrm, PI / 2.0);
    let x = [dot(&sw, &q0[0]), dot(&sw, &q0[1])];
    let base = if g.flick { [0.0, 0.0] } else { x };
    let mut bone = [base[0] - g.gap_m * nrm[0], base[1] - g.gap_m * nrm[1]];
    let mut y = bone;
    let mut node_vel = [0.0f64; 2]; // the skin node's velocity
    let (mut e_p, mut e_s, mut e_t) = (0.0f64, 0.0f64, 0.0f64);
    let travel = g.grip_n
        * (1.0 / k_static
            + 1.0 / pad.skin_k_n_m
            + 1.0 / (pad.pulp_k_n_m + pad.pulp_c_a_n_s_m / g.stick_s));
    let v_pull = if g.flick {
        g.land_speed_m_s
    } else {
        travel / (g.stick_s - 0.5 * g.ramp_s).max(1e-3)
    };
    let mut phase = 0u8;
    let (mut t_land, mut t_turn, mut t_slip) = (-1.0f64, -1.0f64, -1.0f64);
    let mut stuck_pt = (0.0f64, 0.0f64);
    let mut off_edge = 0.0f64;
    let mut slid = 0.0f64;
    let mut slide_dir = 1.0f64;
    let mut sliding = false;
    let n_max = (max_s * FS_SIM) as usize;
    let mut end_f = [vec![0.0; n_max / decim + 2], vec![0.0; n_max / decim + 2]];
    end_f[0][0] = dot(&gain, &q0[0]);
    end_f[1][0] = dot(&gain, &q0[1]);
    let mut felt = 0.0f64;
    let mut travelled = 0.0f64;
    let m_h2 = pad.skin_mass_kg / (h * h);
    let mut release_i: Option<usize> = None;
    for i in 0..n_max {
        let t = (i + 1) as f64 * h;
        let speed = match phase {
            0 => g.land_speed_m_s,
            1 | 2 => {
                let ramp = ((t - t_land) / g.ramp_s).min(1.0);
                g.land_speed_m_s + (v_pull - g.land_speed_m_s) * (0.5 - 0.5 * (PI * ramp).cos())
            }
            _ => 0.0,
        };
        bone = [bone[0] + speed * h * pull[0], bone[1] + speed * h * pull[1]];
        travelled += speed * h;
        if g.flick && phase < 2 && travelled >= g.gap_m + g.flick_depth_m {
            phase = 2;
            t_turn = t;
        }
        if phase == 2 {
            let d_ang = g.turn_deg.to_radians() / g.turn_s * h;
            nrm = rot(nrm, d_ang);
            tan = rot(tan, d_ang);
        }
        // the skin node's step response
        let c_p = pad.pulp_c_a_n_s_m * (pad.pulp_c_b_per_m * (-e_p).max(0.0)).exp();
        let d_s = pad.skin_k_n_m + pad.skin_r_n_s_m / h + pad.pulp_k_n_m + c_p / h;
        let cs = (pad.pulp_k_n_m + c_p / h) / d_s;
        let c0 = (pad.skin_r_n_s_m * e_s / h - c_p * e_p / h) / d_s;
        let a_n = -(pad.skin_k_n_m + pad.skin_r_n_s_m / h) * cs;
        let b_n = -(pad.skin_k_n_m + pad.skin_r_n_s_m / h) * c0 + pad.skin_r_n_s_m * e_s / h;
        let a_t = -(pad.shear_k_n_m + pad.skin_r_n_s_m / h);
        let b_t = pad.skin_r_n_s_m * e_t / h;
        let free = [
            y[0] + h * node_vel[0] - bone[0],
            y[1] + h * node_vel[1] - bone[1],
        ];
        let (cn, ct) = (1.0 / (m_h2 - a_n), 1.0 / (m_h2 - a_t));
        let y_n0 = cn * (b_n + m_h2 * (free[0] * nrm[0] + free[1] * nrm[1]));
        let y_t0 = ct * (b_t + m_h2 * (free[0] * tan[0] + free[1] * tan[1]));
        // the string's free step
        for p in 0..2 {
            for j in 0..kk {
                let (zr, zi) = (z[p][j].re, z[p][j].im);
                z[p][j] = Cx {
                    re: zr * e_step[j].re - zi * e_step[j].im,
                    im: zr * e_step[j].im + zi * e_step[j].re,
                };
            }
        }
        if placed && phase < 3 {
            let mut lv =
                0.5 - 0.5 * (PI * ((n_place as f64 * h + t) / g.place_ramp_s).min(1.0)).cos();
            if phase == 2 {
                lv *= 0.5 + 0.5 * (PI * ((t - t_turn) / g.turn_s).min(1.0)).cos();
            }
            let r = r_place * lv;
            if r > 0.0 {
                for p in 0..2 {
                    let vp = tutti_numpy::np::np_sum(
                        &(0..kk)
                            .map(|j| sw[j] * (-wd[j] * z[p][j].im - sig[j] * z[p][j].re))
                            .collect::<Vec<_>>(),
                    );
                    let f = -r * vp / (1.0 + r * comp_v);
                    for j in 0..kk {
                        z[p][j].re += hz[j].re * f;
                        z[p][j].im += hz[j].im * f;
                    }
                }
            }
        }
        let xf = [
            tutti_numpy::np::np_sum(&(0..kk).map(|j| sw[j] * z[0][j].re).collect::<Vec<_>>()),
            tutti_numpy::np::np_sum(&(0..kk).map(|j| sw[j] * z[1][j].re).collect::<Vec<_>>()),
        ];
        // the contact
        let (mut f_n, mut f_t) = (0.0f64, 0.0f64);
        if phase < 3 {
            let rel = [xf[0] - bone[0], xf[1] - bone[1]];
            let r_n = rel[0] * nrm[0] + rel[1] * nrm[1] - y_n0;
            let r_t = rel[0] * tan[0] + rel[1] * tan[1] - y_t0;
            let (mut nl_n, mut nl_t) = (1.0f64, 0.0f64);
            let mut gap = r_n;
            let mut on_end = false;
            if sliding && r_tip > 0.0 && slide_dir * (r_t - off_edge) > 0.0 {
                on_end = true;
                let (d_n, d_t) = (r_n + r_tip, r_t - off_edge);
                let dist = d_n.hypot(d_t);
                gap = dist - r_tip;
                nl_n = d_n / dist;
                nl_t = d_t / dist;
                if d_n < -0.5 * r_tip {
                    gap = 1.0;
                }
            }
            let (tl_n, tl_t) = (-nl_t, nl_n);
            if gap < 0.0 {
                if t_land < 0.0 {
                    t_land = t;
                    stuck_pt = (0.0, r_t);
                }
                if phase == 0 {
                    phase = 1;
                }
                let mut gn = comp + cn;
                let gt = comp + ct;
                if pad.contact_k_n_m > 0.0 {
                    gn += 1.0 / pad.contact_k_n_m;
                }
                let gnn = gn * nl_n * nl_n + gt * nl_t * nl_t;
                let gnt = gn * nl_n * tl_n + gt * nl_t * tl_t;
                let gtt = gn * tl_n * tl_n + gt * tl_t * tl_t;
                let d_sl = (stuck_pt.0 - r_n) * tl_n + (stuck_pt.1 - r_t) * tl_t;
                let det = gnn * gtt - gnt * gnt;
                let mut a = (-gap * gtt - gnt * d_sl) / det;
                let mut b = (gnn * d_sl + gnt * gap) / det;
                let mu = pad.mu;
                let slipping = b.abs() > mu * a;
                if slipping {
                    let sgn = 1f64.copysign(b);
                    let den = gnn + sgn * mu * gnt;
                    a = if den > 0.0 { -gap / den } else { 0.0 };
                    b = sgn * mu * a;
                }
                if a <= 0.0 {
                    a = 0.0;
                    b = 0.0;
                }
                f_n = a * nl_n + b * tl_n;
                f_t = a * nl_t + b * tl_t;
                if slipping && a > 0.0 {
                    let new_pt = (r_n + gn * f_n, r_t + gt * f_t);
                    if !sliding && phase == 2 {
                        slide_dir = 1f64.copysign(new_pt.1 - stuck_pt.1);
                    }
                    slid += ((new_pt.0 - stuck_pt.0) * tl_n + (new_pt.1 - stuck_pt.1) * tl_t).abs();
                    if !sliding && phase == 2 {
                        sliding = true;
                        t_slip = t;
                        off_edge = new_pt.1 + slide_dir * (g.slide_m - slid).max(0.0);
                    }
                    stuck_pt = new_pt;
                }
                felt += (f_n.hypot(f_t) - felt) * h / g.sense_s;
                if phase == 1 && felt >= g.grip_n {
                    phase = 2;
                    t_turn = t;
                }
                if sliding && r_tip <= 0.0 && slid >= g.slide_m {
                    phase = 3;
                    release_i = Some(i);
                    f_n = 0.0;
                    f_t = 0.0;
                } else if on_end && a <= 0.0 {
                    phase = 3;
                    release_i = Some(i);
                }
            } else if on_end {
                phase = 3;
                release_i = Some(i);
            }
        }
        let f_vec = [f_n * nrm[0] + f_t * tan[0], f_n * nrm[1] + f_t * tan[1]];
        for p in 0..2 {
            for j in 0..kk {
                z[p][j].re += hz[j].re * f_vec[p];
                z[p][j].im += hz[j].im * f_vec[p];
            }
        }
        let y_n = y_n0 - cn * f_n;
        let y_t = y_t0 - ct * f_t;
        let y_new = [
            bone[0] + y_n * nrm[0] + y_t * tan[0],
            bone[1] + y_n * nrm[1] + y_t * tan[1],
        ];
        node_vel = [(y_new[0] - y[0]) / h, (y_new[1] - y[1]) / h];
        y = y_new;
        let e_s_new = cs * y_n + c0;
        e_p = y_n - e_s_new;
        e_s = e_s_new;
        e_t = y_t;
        if (i + 1) % decim == 0 {
            for p in 0..2 {
                end_f[p][(i + 1) / decim] = tutti_numpy::np::np_sum(
                    &(0..kk).map(|j| gain[j] * z[p][j].re).collect::<Vec<_>>(),
                );
            }
        }
        if phase == 3 {
            break;
        }
    }
    let release_i = release_i
        .ok_or_else(|| format!("no release within {max_s} s (string {}, {g:?})", s.label))?;
    let n_steps = release_i + 1;
    let q = [
        z[0].iter().map(|c| c.re).collect::<Vec<f64>>(),
        z[1].iter().map(|c| c.re).collect::<Vec<f64>>(),
    ];
    let v = [
        (0..kk)
            .map(|j| -sig[j] * z[0][j].re - wd[j] * z[0][j].im)
            .collect::<Vec<f64>>(),
        (0..kk)
            .map(|j| -sig[j] * z[1][j].re - wd[j] * z[1][j].im)
            .collect::<Vec<f64>>(),
    ];
    let xa = dot(&sw, &q[0]);
    let xb = dot(&sw, &q[1]);
    let ke = 0.5
        * mass
        * tutti_numpy::np::np_sum(&v.iter().flatten().map(|x| x * x).collect::<Vec<_>>());
    let pe = 0.5
        * mass
        * tutti_numpy::np::np_sum(
            &(0..2)
                .flat_map(|p| (0..kk).map(move |j| (p, j)))
                .map(|(p, j)| w[j] * w[j] * q[p][j] * q[p][j])
                .collect::<Vec<_>>(),
        );
    let n_keep = n_steps / decim + 1;
    let mut out = [end_f[0][..n_keep].to_vec(), end_f[1][..n_keep].to_vec()];
    if let Some(efp) = ef_place {
        for p in 0..2 {
            let mut joined = efp[p][..efp[p].len() - 1].to_vec();
            joined.extend_from_slice(&out[p]);
            out[p] = joined;
        }
    }
    let t_off = n_place as f64 * h;
    Ok(Window {
        q,
        v,
        end_force: out,
        fs_out: FS_SIM / decim as f64,
        n_steps: n_place + n_steps,
        landed_s: t_land + t_off,
        turn_s: t_turn + t_off,
        slip_s: t_slip + t_off,
        displacement_m: xa.hypot(xb),
        energy_j: ke + pe,
    })
}
