//! The components against the monolith they were split from (`legacy`), bit for bit, on synthetic
//! instruments that between them take every branch of the loop: the point bow and the ribbon
//! (rigid, compliant, its hair waves), the thermal laws and the heat's flight, the rosin, the hairs
//! landing one by one, torsion, the stick's modes, the bow's bounce and inertia, stopping fingers
//! with their pulp moving between strings, plucks (one and two polarizations, the snap), the
//! state-scaling study, probes.

use serde_json::{Value, json};

use crate::engine::Controls;
use crate::grid::{Grids, StringGrid, StringSpec, build};
use crate::legacy::Controls as LegacyControls;
use crate::num::Csr;
use crate::{engine, legacy};

const FS: f64 = 96_000.0;

fn csr(m: &Csr) -> Value {
    json!({"indptr": m.indptr, "indices": m.indices, "data": m.data})
}

fn grids(gs: &[&StringGrid]) -> Value {
    let g = Grids::stack(gs);
    let geo: Vec<Value> = g.geo.iter().map(|x| json!({"n": x.n, "h": x.h})).collect();
    json!({"off": g.off, "a1": csr(&g.a1), "a0": csr(&g.a0), "geo": geo, "b": g.b})
}

/// Four short strings, heavy to light (violin-like tensions, ~30-90 nodes each).
fn strings() -> Vec<StringGrid> {
    [
        (55.0f64, 3.0e-3f64, 2.0e-5),
        (60.0, 1.4e-3, 1.5e-5),
        (65.0, 0.7e-3, 1.0e-5),
        (70.0, 0.4e-3, 5.0e-6),
    ]
    .iter()
    .map(|&(t, rho, ei)| {
        let l = 0.12;
        let f0 = (t / rho).sqrt() / (2.0 * l);
        build(
            &StringSpec {
                length_m: l,
                tension_n: t,
                rho_l: rho,
                ei,
                t60: [f0, 3.0, 2000.0, 0.8],
            },
            FS,
            1.0,
        )
    })
    .collect()
}

/// Each string's twist: three times its transverse speed, a tenth of its mass per length.
fn torsion(gs: &[StringGrid]) -> Vec<StringGrid> {
    gs.iter()
        .map(|g| {
            let c = 3.0 * (g.tension_n / g.rho_l).sqrt();
            let m = 0.1 * g.rho_l;
            let f1 = c / (2.0 * g.length_m);
            build(
                &StringSpec {
                    length_m: g.length_m,
                    tension_n: m * c * c,
                    rho_l: m,
                    ei: 0.0,
                    t60: [f1, 0.05, 4.0 * f1, 0.0125],
                },
                FS,
                1.0,
            )
        })
        .collect()
}

#[derive(Clone, Copy)]
struct C(f64, f64);

impl C {
    fn mul(self, o: C) -> C {
        C(self.0 * o.0 - self.1 * o.1, self.0 * o.1 + self.1 * o.0)
    }
    fn div(self, o: C) -> C {
        let d = o.0 * o.0 + o.1 * o.1;
        C(
            (self.0 * o.0 + self.1 * o.1) / d,
            (self.1 * o.0 - self.0 * o.1) / d,
        )
    }
    fn exp(self) -> C {
        let r = self.0.exp();
        C(r * self.1.cos(), r * self.1.sin())
    }
}

/// Seven modes driven at the bridge's top (`body.direct_state_space`), diagonalized by hand:
/// each mode's pair of conjugate poles.
fn body() -> Value {
    let k = 1.0 / FS;
    let modes = [
        (280.0, 15.0, 0.08, 4e-3),
        (420.0, 20.0, 0.15, -2e-3),
        (540.0, 25.0, 0.12, 3e-3),
        (900.0, 30.0, 0.3, 1e-3),
        (1500.0, 30.0, 0.4, -8e-4),
        (2600.0, 40.0, 0.5, 5e-4),
        (4300.0, 40.0, 0.8, 3e-4),
    ];
    let mut v: [Vec<f64>; 8] = Default::default();
    let (mut dp, mut y0) = (0.0, 0.0);
    for &(f, q, mass, area) in &modes {
        let w: f64 = 2.0 * std::f64::consts::PI * f;
        let sig = w / (2.0 * q);
        let wd = w * (1.0 - 1.0 / (4.0 * q * q)).sqrt();
        let ev = [C(-sig, wd), C(-sig, -wd)];
        let a2 = C(1.0 / mass, 0.0).div(C(ev[1].0 - ev[0].0, ev[1].1 - ev[0].1));
        let amp = [C(-a2.0, -a2.1), a2];
        let g = 1.2 * area / (4.0 * std::f64::consts::PI);
        dp += g / mass;
        for (e, a) in ev.iter().zip(amp) {
            let lam = C(e.0 * k, e.1 * k).exp();
            let beta = C(lam.0 - 1.0, lam.1).div(*e).mul(a);
            let cp = C(g * (-w * w + (-w / q) * e.0), g * (-w / q) * e.1);
            y0 += beta.0;
            for (slot, x) in v
                .iter_mut()
                .zip([lam.0, lam.1, beta.0, beta.1, 1.0, 0.0, cp.0, cp.1])
            {
                slot.push(x);
            }
        }
    }
    json!({
        "lam_re": v[0], "lam_im": v[1], "beta_re": v[2], "beta_im": v[3],
        "cw_re": v[4], "cw_im": v[5], "cp_re": v[6], "cp_im": v[7], "dp": dp, "y0": y0,
    })
}

/// A synthetic heat kernel: 12 lags from 10 to 1e7 rad/s, unity at DC.
fn thermal(kind: &str) -> Value {
    let k = 1.0 / FS;
    let poles: Vec<f64> = (0..12)
        .map(|j| 10f64 * 1e6f64.powf(j as f64 / 11.0))
        .collect();
    let e: Vec<f64> = poles.iter().map(|p| (-p * k).exp()).collect();
    let w: Vec<f64> = poles
        .iter()
        .zip(&e)
        .map(|(p, e)| (p / 12.0) * (1.0 - e) / p)
        .collect();
    let law = if kind == "steady" {
        json!({"kind": "steady", "mu_d": 0.4, "d_mu": 0.4, "scale": 95.88})
    } else {
        json!({"kind": "softplus", "mu_d": 0.1, "d_mu": 1.1, "fall_k": 51.76, "knee": 0.1,
               "norm": 1.0000045398899218})
    };
    json!({"e": e, "w": w, "k_per": 219.7, "law": law})
}

fn ribbon(
    hair_k: Option<f64>,
    thermal: Option<Value>,
    slip_v: f64,
    waves: bool,
    flight: Option<f64>,
) -> Value {
    json!({
        "width": 0.01, "max_points": 4, "hair_k": hair_k, "thermal": thermal,
        "rosin_slip_v": slip_v, "rosin_slip_exp": 2.0, "rosin_slip_cap": 10.0,
        "hair_waves": if waves { json!({"z": 0.05, "delays": [37, 61], "loss_a": 0.3}) }
                      else { Value::Null },
        "flight_cool": flight,
    })
}

/// `scipy.signal.iirpeak`'s biquad.
fn peak(f: f64, q: f64) -> (Vec<f64>, Vec<f64>) {
    let w0 = 2.0 * std::f64::consts::PI * f / FS;
    let beta = (w0 / q / 2.0).tan();
    let gain = 1.0 / (1.0 + beta);
    (
        vec![1.0 - gain, 0.0, -(1.0 - gain)],
        vec![1.0, -2.0 * gain * w0.cos(), 2.0 * gain - 1.0],
    )
}

#[derive(Clone, Default)]
struct Case {
    n: usize,
    torsion: bool,
    vertical: Option<f64>,
    bow: Option<Value>,
    pluck: bool,
    snap: bool,
    stick: bool,
    bounce: bool,
    hand: bool,
    noise: bool,
    rosin: bool,
    contact: bool,
    scales: bool,
    /// the bow on no string
    silent_bow: bool,
}

struct Ctl {
    bow_v: Vec<f64>,
    bow_f: Vec<f64>,
    bow_x: Vec<f64>,
    finger_string: Vec<i64>,
    finger_x: Vec<f64>,
    finger_press: Vec<f64>,
    noise: Vec<f64>,
    rosin: Vec<f64>,
    contact: Vec<f64>,
    pluck_string: Vec<i64>,
    pluck_x: Vec<f64>,
    pluck_y: Vec<f64>,
    pluck_press: Vec<f64>,
    pluck_release: Vec<f64>,
}

const NF: usize = 2;
const NR: usize = 5;

fn controls(c: &Case) -> Ctl {
    let n = c.n;
    let nh = 4;
    let t = |i: usize| i as f64 / n as f64;
    let mut ctl = Ctl {
        bow_v: vec![0.0; n],
        bow_f: vec![0.0; n * nh],
        bow_x: vec![0.0; n],
        finger_string: vec![-1; n * NF],
        finger_x: vec![0.0; n * NF],
        finger_press: vec![0.0; n * NF],
        noise: Vec::new(),
        rosin: Vec::new(),
        contact: Vec::new(),
        pluck_string: Vec::new(),
        pluck_x: Vec::new(),
        pluck_y: Vec::new(),
        pluck_press: Vec::new(),
        pluck_release: Vec::new(),
    };
    for i in 0..n {
        // up-bow, a change through zero at the middle, down-bow
        let mid = n / 2;
        let v = 0.25 * (i as f64 / 300.0).min(1.0);
        ctl.bow_v[i] = if i + 100 < mid {
            v
        } else if i > mid + 100 {
            -v
        } else {
            v * (mid as f64 - i as f64) / 100.0
        };
        ctl.bow_x[i] = 0.012 + 0.002 * (i as f64 / 500.0).sin();
        if !c.silent_bow {
            let f = 0.6 * (i as f64 / 200.0).min(1.0);
            ctl.bow_f[i * nh + 1] = if (0.6..0.7).contains(&t(i)) { 0.0 } else { f };
            ctl.bow_f[i * nh + 2] = if t(i) < 0.3 { 0.0 } else { 0.4 * f };
        }
        // finger 0 stops string 1, pressing down, then moves; finger 1 touches string 2 lightly,
        // lifts, then clamps string 0
        if i >= 200 {
            ctl.finger_string[i * NF] = 1;
            ctl.finger_x[i * NF] = if t(i) < 0.5 { 0.03 } else { 0.035 };
            ctl.finger_press[i * NF] = ((i - 200) as f64 / 400.0).min(1.0);
        }
        let ph = t(i);
        let (s1, p1) = if ph < 0.25 {
            (2, 0.3)
        } else if ph < 0.4 {
            (-1, 0.0)
        } else {
            (0, 0.8)
        };
        ctl.finger_string[i * NF + 1] = s1;
        ctl.finger_x[i * NF + 1] = 0.05;
        ctl.finger_press[i * NF + 1] = p1;
    }
    if c.noise {
        ctl.noise = (0..n).map(|i| 0.02 * (i as f64 * 0.37).sin()).collect();
    }
    if c.rosin {
        ctl.rosin = (0..n * NR)
            .map(|j| 0.05 * ((j / NR) as f64 * 0.11 + (j % NR) as f64).sin())
            .collect();
    }
    if c.contact {
        ctl.contact = (0..n)
            .map(|i| (0.5 + 0.6 * (i as f64 / 700.0).sin()).clamp(0.0, 1.0))
            .collect();
    }
    if c.pluck {
        for i in 0..n {
            let on = (100..n / 2).contains(&i) || i >= n / 2 + 200;
            let since = if i >= n / 2 + 200 {
                i - n / 2 - 200
            } else {
                i.saturating_sub(100)
            };
            ctl.pluck_string.push(if on { 3 } else { -1 });
            ctl.pluck_x.push(0.04);
            ctl.pluck_y.push(1.5e-3 * (since as f64 / 400.0).min(1.0));
            ctl.pluck_press.push(if on { 1.0 } else { 0.0 });
            ctl.pluck_release.push(0.6);
        }
    }
    ctl
}

fn model(c: &Case) -> Value {
    let gs = strings();
    let hs: Vec<&StringGrid> = gs.iter().collect();
    let all: Vec<&StringGrid> = if c.vertical.is_some() {
        hs.iter().chain(hs.iter()).copied().collect()
    } else {
        hs.clone()
    };
    let ts = torsion(&gs);
    let finger = |pulp: f64| {
        json!({"k": 3e4, "r": 30.0, "width": 0.008, "clamp_from": 0.5, "pulp_r": pulp,
               "pulp_offset": 0.004, "pulp_width": 0.006})
    };
    let stick = c.stick.then(|| {
        let (b, a): (Vec<_>, Vec<_>) = [(59.0, 30.0), (157.0, 30.0), (169.0, 30.0)]
            .iter()
            .map(|&(f, q)| peak(f, q))
            .unzip();
        json!({"b": b, "a": a, "gain": 0.05})
    });
    let bounce = c.bounce.then(|| {
        json!({"mass": 0.03, "k": 2e3, "r": 0.5, "a": 1e-4, "width": 0.01,
               "tension": gs.iter().map(|g| g.tension_n).collect::<Vec<_>>(),
               "length": gs.iter().map(|g| g.length_m).collect::<Vec<_>>()})
    });
    let pluck = c.pluck.then(|| {
        let a: f64 = 0.4;
        json!({"k": 1.5e3, "r": 2.0, "width": 0.01, "slip_n": 77,
               "snap_n": if c.snap { 50 } else { 77 }, "cos_a": a.cos(), "sin_a": a.sin()})
    });
    json!({
        "k": 1.0 / FS,
        "nh": 4,
        "vertical": c.vertical,
        "strings": grids(&all),
        "torsion": if c.torsion { grids(&ts.iter().collect::<Vec<_>>()) } else { Value::Null },
        "t_h": all.iter().map(|g| g.tension_n / g.h).collect::<Vec<_>>(),
        "body": body(),
        "friction": {"mu_s": 0.8, "mu_d": 0.4, "v0": 0.2},
        "fingers": [finger(5.0), finger(0.0), finger(5.0), finger(2.0)],
        "bow_width": 0.0,
        "bow": c.bow,
        "pluck": pluck,
        "stick": stick,
        "bounce": bounce,
        "hand": if c.hand { json!({"mass": 0.06, "k": 300.0, "r": 8.5}) } else { Value::Null },
        "probes": [3, 40, 100],
        "scales": if c.scales { json!([[800, 1, 0.5], [800, 2, 1.1], [1500, 1, 0.0]]) }
                  else { json!([]) },
        "nf": NF,
        "nr": if c.rosin { NR } else { 0 },
        "npk": if c.pluck { 1 } else { 0 },
    })
}

macro_rules! controls_of {
    ($t:ident, $c:expr) => {
        $t {
            bow_v: &$c.bow_v,
            bow_f: &$c.bow_f,
            bow_x: &$c.bow_x,
            finger_string: &$c.finger_string,
            finger_x: &$c.finger_x,
            finger_press: &$c.finger_press,
            noise: &$c.noise,
            rosin: &$c.rosin,
            contact: &$c.contact,
            pluck_string: &$c.pluck_string,
            pluck_x: &$c.pluck_x,
            pluck_y: &$c.pluck_y,
            pluck_press: &$c.pluck_press,
            pluck_release: &$c.pluck_release,
        }
    };
}

fn same(name: &str, field: &str, a: &[f64], b: &[f64]) {
    assert_eq!(a.len(), b.len(), "{name}: {field}'s length");
    for (i, (x, y)) in a.iter().zip(b).enumerate() {
        assert_eq!(x.to_bits(), y.to_bits(), "{name}: {field}[{i}] {x} vs {y}");
    }
}

/// Runs both engines on the case; returns the new one's outputs after checking them bit for bit.
fn check(name: &str, c: &Case) -> engine::Outputs {
    let text = model(c).to_string();
    let lm: legacy::Model = serde_json::from_str(&text).expect("legacy model");
    let em: engine::Model = serde_json::from_str(&text).expect("model");
    lm.check().expect("legacy check");
    em.check().expect("check");
    let ctl = controls(c);
    let (lc, ec) = (
        controls_of!(LegacyControls, ctl),
        controls_of!(Controls, ctl),
    );
    let n = ec.check(&em).expect("controls");
    assert_eq!(lc.check(&lm).expect("legacy controls"), n);
    let (lo, eo) = (legacy::run(&lm, &lc, n), engine::run(&em, &ec, n));
    same(name, "radiated", &lo.radiated, &eo.radiated);
    same(name, "bridge", &lo.bridge, &eo.bridge);
    same(name, "slip", &lo.slip, &eo.slip);
    same(name, "bow", &lo.bow, &eo.bow);
    same(name, "probe", &lo.probe, &eo.probe);
    same(name, "temperature", &lo.temperature, &eo.temperature);
    same(name, "hair", &lo.hair, &eo.hair);
    same(name, "stick", &lo.stick, &eo.stick);
    same(name, "pluck", &lo.pluck, &eo.pluck);
    same(name, "normal", &lo.normal, &eo.normal);
    assert_eq!(lo.releases, eo.releases, "{name}: releases");
    // the case did something: sound, and the bow both sticking and slipping
    let peak = eo.radiated.iter().fold(0.0f64, |m, x| m.max(x.abs()));
    assert!(peak > 0.0 && peak.is_finite(), "{name}: no sound ({peak})");
    eo
}

fn sticks_and_slips(o: &engine::Outputs) -> bool {
    let slipping = o.slip.iter().filter(|v| v.abs() > 1e-6).count();
    let stuck = o
        .slip
        .iter()
        .zip(&o.bow)
        .filter(|(v, f)| **v == 0.0 && **f != 0.0)
        .count();
    slipping > 0 && stuck > 0
}

#[test]
fn the_point_bow_with_torsion_the_sticks_modes_noise_and_the_scaling_study() {
    let o = check(
        "point",
        &Case {
            n: 4000,
            torsion: true,
            stick: true,
            noise: true,
            scales: true,
            ..Case::default()
        },
    );
    assert!(sticks_and_slips(&o));
    assert!(o.stick.iter().any(|&m| m != 0.0));
}

#[test]
fn the_rigid_ribbon_with_the_hairs_landing_and_the_rosin() {
    let o = check(
        "rigid ribbon",
        &Case {
            n: 4000,
            bow: Some(ribbon(None, None, 0.0, false, Some(0.0))),
            rosin: true,
            contact: true,
            ..Case::default()
        },
    );
    assert!(sticks_and_slips(&o));
}

#[test]
fn the_thermal_ribbon_with_torsion_the_rosins_slip_law_and_the_heat_lost_in_flight() {
    let o = check(
        "thermal g04",
        &Case {
            n: 4000,
            torsion: true,
            bow: Some(ribbon(Some(1.25e5), Some(thermal("g04")), 1.0, false, None)),
            rosin: true,
            ..Case::default()
        },
    );
    assert!(o.temperature.iter().any(|&t| t > 0.0));
}

#[test]
fn the_steady_law_with_the_heat_decaying_in_flight() {
    check(
        "thermal steady",
        &Case {
            n: 4000,
            bow: Some(ribbon(
                Some(1.25e5),
                Some(thermal("steady")),
                0.0,
                false,
                Some(1.0),
            )),
            ..Case::default()
        },
    );
}

#[test]
fn the_hair_waves_with_the_bows_inertia_and_a_partial_flight_cooling() {
    let o = check(
        "hair waves",
        &Case {
            n: 4000,
            bow: Some(ribbon(None, Some(thermal("w03")), 0.0, true, Some(0.5))),
            hand: true,
            contact: true,
            ..Case::default()
        },
    );
    assert!(o.hair.iter().any(|&v| v != 0.0));
}

#[test]
fn the_bounce_on_the_second_polarization_with_the_ribbon_and_a_snapping_pluck() {
    let o = check(
        "bounce ribbon",
        &Case {
            n: 4000,
            vertical: Some(0.7),
            bow: Some(ribbon(Some(1.25e5), Some(thermal("g04")), 1.0, true, None)),
            bounce: true,
            pluck: true,
            snap: true,
            rosin: true,
            ..Case::default()
        },
    );
    assert!(o.normal.iter().any(|&v| v > 0.0));
    assert_eq!(o.releases.len(), 4, "two plucks let go");
}

#[test]
fn the_bounce_with_the_point_bow_plucks_and_the_scaling_study_on_the_twins() {
    check(
        "bounce point",
        &Case {
            n: 4000,
            vertical: Some(1.0),
            bounce: true,
            pluck: true,
            scales: true,
            hand: true,
            ..Case::default()
        },
    );
}

#[test]
fn plucks_with_the_bow_off_every_string() {
    let o = check(
        "pizzicato",
        &Case {
            n: 4000,
            bow: Some(ribbon(Some(1.25e5), Some(thermal("g04")), 0.0, true, None)),
            pluck: true,
            silent_bow: true,
            ..Case::default()
        },
    );
    assert!(o.bow.iter().all(|&f| f == 0.0));
    assert_eq!(o.releases.len(), 4);
}
