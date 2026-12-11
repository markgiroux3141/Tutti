//! The bow's friction laws: the rosin's curve with stick and hysteresis (`engine.friction_force`),
//! Coulomb's at a given mu (`thermal.coulomb`), and the thermal law mu(T) (`thermal.law_params`).

use serde::{Deserialize, Serialize};

/// mu(dv) = mu_d + (mu_s - mu_d) v0 / (v0 + |dv|) while slipping, up to mu_s sticking.
#[derive(Deserialize, Serialize, Clone, Copy, Debug)]
pub struct Friction {
    pub mu_s: f64,
    pub mu_d: f64,
    pub v0: f64,
}

/// One contact's friction solve: the force F on the string and the slip after it, where
/// dv = dv_free + c F (c > 0). Returns (F, dv, stuck).
///
/// Stay stuck while the static limit holds; while slipping keep to the branch nearest the last
/// sample's slip (McIntyre, Schumacher & Woodhouse 1983); leaving stick, the far root in the
/// direction the string is pulled.
pub fn friction_force(
    dv_free: f64,
    c: f64,
    fn_: f64,
    fr: &Friction,
    prev_dv: f64,
    stuck: bool,
) -> (f64, f64, bool) {
    if fn_ <= 0.0 {
        return (0.0, dv_free, false);
    }
    let f_stick = -dv_free / c;
    let can_stick = f_stick.abs() <= fr.mu_s * fn_;
    if stuck && can_stick {
        return (f_stick, 0.0, true);
    }
    // roots per side (+1 at 0, -1 at 1), in the reference's order
    let mut roots: [Vec<f64>; 2] = [Vec::new(), Vec::new()];
    let a = c * fn_;
    for (idx, side) in [1.0f64, -1.0].into_iter().enumerate() {
        let s = side * dv_free - a * fr.mu_d;
        let bq = fr.v0 - s;
        let cq = -s * fr.v0 + a * (fr.mu_s - fr.mu_d) * fr.v0;
        let disc = bq * bq - 4.0 * cq;
        if disc < 0.0 {
            continue;
        }
        let sq = disc.sqrt();
        for y in [(-bq + sq) / 2.0, (-bq - sq) / 2.0] {
            if y > 0.0 {
                roots[idx].push(y);
            }
        }
    }
    let at = |side: f64| if side > 0.0 { 0 } else { 1 };
    if !stuck {
        let side = if prev_dv > 0.0 { 1.0 } else { -1.0 };
        let rs = &roots[at(side)];
        if !rs.is_empty() {
            // the first of the nearest (Python's min keeps the first)
            let mut y = rs[0];
            for &r in &rs[1..] {
                if (r - side * prev_dv).abs() < (y - side * prev_dv).abs() {
                    y = r;
                }
            }
            let dv = side * y;
            return ((dv - dv_free) / c, dv, false);
        }
    }
    if can_stick {
        return (f_stick, 0.0, true);
    }
    let mut side = if dv_free > 0.0 { 1.0 } else { -1.0 };
    if roots[at(side)].is_empty() {
        side = -side;
    }
    if roots[at(side)].is_empty() {
        let f = -(fr.mu_s * fn_).copysign(dv_free);
        return (f, dv_free + c * f, false);
    }
    // Python's max keeps the first of equals
    let rs = &roots[at(side)];
    let mut y = rs[0];
    for &r in &rs[1..] {
        if r > y {
            y = r;
        }
    }
    let dv = side * y;
    ((dv - dv_free) / c, dv, false)
}

/// Coulomb's friction at mu (`thermal.coulomb`). Returns (F, dv, stuck).
pub fn coulomb(dv_free: f64, c: f64, fn_: f64, mu: f64) -> (f64, f64, bool) {
    let lim = mu * fn_;
    if dv_free.abs() <= c * lim {
        return (-dv_free / c, 0.0, true);
    }
    let f = -lim.copysign(dv_free);
    (f, dv_free + c * f, false)
}

/// The thermal law mu(T): `kind` "softplus" (W03's family: "w03", "w03_s08", "g04") or "steady".
#[derive(Deserialize, Serialize, Clone, Debug)]
pub struct Law {
    pub kind: String,
    pub mu_d: f64,
    pub d_mu: f64,
    #[serde(default)]
    pub fall_k: f64,
    #[serde(default)]
    pub knee: f64,
    #[serde(default)]
    pub norm: f64,
    #[serde(default)]
    pub scale: f64,
}

impl Law {
    pub fn mu(&self, t_k: f64) -> f64 {
        if self.kind == "steady" {
            let theta = t_k / self.scale;
            let b = theta - self.d_mu - self.mu_d;
            return 0.5 * (-b + (b * b + 4.0 * theta * self.mu_d).sqrt());
        }
        let x = (1.0 - t_k / self.fall_k) / self.knee;
        let sp = if x > 0.0 {
            x + (-x).exp().ln_1p()
        } else {
            x.exp().ln_1p()
        };
        self.mu_d + self.d_mu * self.knee * sp / self.norm
    }
}

/// The contact's heat (Woodhouse 2003): the kernel's per-step decay `e` and input weight `w` per
/// lag (`thermal.Kernel.step`), kelvin per (m/s of friction power per newton), and the law.
#[derive(Deserialize, Serialize, Clone, Debug)]
pub struct Thermal {
    pub e: Vec<f64>,
    pub w: Vec<f64>,
    pub k_per: f64,
    pub law: Law,
}
