//! One harp string: its properties, its modes and their losses (`tutti/strings/harp/strings.py`),
//! and the harp's tuning (`coupled.Tuning`: the cents' scatter and the pedals' discs).

use serde::Deserialize;
use std::f64::consts::PI;
use tutti_numpy::random::player_rng;

/// The modes kept (Woodhouse: partials end where eta reaches ~1e-3).
pub const F_MAX_HZ: f64 = 20_000.0;
/// `coupled.TUNING_SCATTER_CENTS`: each string's tuning's standard deviation (cents).
pub const TUNING_SCATTER_CENTS: f64 = 3.0;

#[derive(Deserialize, Clone, Debug)]
pub struct Air {
    pub density_kg_m3: f64,
    pub kinematic_viscosity_m2_s: f64,
}

#[derive(Deserialize, Clone, Debug)]
struct ConfigString {
    label: String,
    material: String,
    frequency_hz: f64,
    length_m: f64,
    diameter_m: f64,
    angle_deg: f64,
    position_m: f64,
    density_kg_m3: f64,
    youngs_modulus_pa: f64,
    eta_e: f64,
    mass_per_length_kg_m: f64,
    core_diameter_m: Option<f64>,
    eta_long: Option<f64>,
}

#[derive(Deserialize)]
struct Config {
    air: Air,
    strings: Vec<ConfigString>,
}

/// A string as the config freezes it (SI units).
#[derive(Clone, Debug)]
pub struct HarpString {
    pub label: String,
    pub index: usize,
    pub material: String,
    pub frequency_hz: f64,
    pub length_m: f64,
    pub diameter_m: f64,
    pub angle_deg: f64,
    pub position_m: f64,
    pub density_kg_m3: f64,
    pub youngs_modulus_pa: f64,
    pub eta_e: f64,
    pub mu: f64,
    pub core_diameter_m: Option<f64>,
    pub eta_long_config: Option<f64>,
}

impl HarpString {
    /// The longitudinal modes' loss factor: its own for the wound strings, eta_E otherwise.
    pub fn eta_long(&self) -> f64 {
        self.eta_long_config.unwrap_or(self.eta_e)
    }

    /// The core's diameter for a wound string, the whole section otherwise.
    pub fn stiff_diameter_m(&self) -> f64 {
        self.core_diameter_m.unwrap_or(self.diameter_m)
    }

    pub fn ei(&self) -> f64 {
        let d = self.stiff_diameter_m();
        self.youngs_modulus_pa * PI * d.powi(4) / 64.0
    }

    /// E A of the stiff section (the axial force's).
    pub fn ea(&self) -> f64 {
        let d = self.stiff_diameter_m();
        self.youngs_modulus_pa * PI * d * d / 4.0
    }

    /// The tension that makes the fundamental exactly `frequency_hz` with the stiffness.
    pub fn tension_n(&self) -> f64 {
        let c2 = (2.0 * self.length_m * self.frequency_hz).powi(2);
        self.mu * c2 - self.ei() * (PI / self.length_m).powi(2)
    }

    pub fn mode_hz(&self, n: f64) -> f64 {
        let k = n * PI / self.length_m;
        let (t, ei) = (self.tension_n(), self.ei());
        ((t * k * k + ei * k.powi(4)) / self.mu).sqrt() / (2.0 * PI)
    }

    fn loss_factor(&self, f: f64, n: f64, air: &Air) -> f64 {
        let m = (self.diameter_m / 4.0) * (2.0 * PI * f / air.kinematic_viscosity_m2_s).sqrt();
        let eta_air = (air.density_kg_m3 / self.density_kg_m3) * (2.0 * 2f64.sqrt() * m + 1.0)
            / (m * m)
            * (1e3 * self.diameter_m + 0.2);
        let k = n * PI / self.length_m;
        let ei = self.ei();
        let lam = ei * k * k / (self.tension_n() + ei * k * k);
        eta_air + lam * self.eta_e
    }

    /// The modes below `f_max_hz` with their decay rates.
    pub fn modes(&self, air: &Air, f_max_hz: f64) -> Modes {
        let c = (self.tension_n() / self.mu).sqrt();
        let top = (2.0 * self.length_m * f_max_hz / c) as usize + 2;
        let (mut n, mut f, mut sigma) = (Vec::new(), Vec::new(), Vec::new());
        for k in 1..top {
            let nk = k as f64;
            let fk = self.mode_hz(nk);
            if fk < f_max_hz {
                n.push(nk);
                f.push(fk);
                sigma.push(PI * fk * self.loss_factor(fk, nk, air));
            }
        }
        Modes {
            string: self.clone(),
            n,
            f_hz: f,
            sigma,
        }
    }
}

/// A string's modes: `n` (1-based), `f_hz` and the amplitude decay rate `sigma` (1/s).
#[derive(Clone, Debug)]
pub struct Modes {
    pub string: HarpString,
    pub n: Vec<f64>,
    pub f_hz: Vec<f64>,
    pub sigma: Vec<f64>,
}

impl Modes {
    pub fn len(&self) -> usize {
        self.n.len()
    }

    pub fn is_empty(&self) -> bool {
        self.n.is_empty()
    }

    pub fn omega(&self) -> Vec<f64> {
        self.f_hz.iter().map(|f| 2.0 * PI * f).collect()
    }

    pub fn omega_d(&self) -> Vec<f64> {
        self.f_hz
            .iter()
            .zip(&self.sigma)
            .map(|(f, s)| {
                let w = 2.0 * PI * f;
                (w * w - s * s).max(1e-12).sqrt()
            })
            .collect()
    }

    pub fn modal_mass_kg(&self) -> f64 {
        self.string.mu * self.string.length_m / 2.0
    }

    /// s_n = integral of J phi_n for a unit-integral raised cosine J of `width_m` at x.
    pub fn spread_weights(&self, x_m: f64, width_m: f64) -> Vec<f64> {
        let length = self.string.length_m;
        let half = 0.5 * width_m;
        let grid = tutti_numpy::np::linspace((x_m - half).max(0.0), (x_m + half).min(length), 201);
        let mut j: Vec<f64> = grid
            .iter()
            .map(|g| 0.5 + 0.5 * (PI * (g - x_m) / half).cos())
            .collect();
        let area = trapezoid(&j, &grid);
        for v in &mut j {
            *v /= area;
        }
        self.n
            .iter()
            .map(|n| {
                let y: Vec<f64> = grid
                    .iter()
                    .zip(&j)
                    .map(|(g, jj)| jj * (n * g * PI / length).sin())
                    .collect();
                trapezoid(&y, &grid)
            })
            .collect()
    }

    /// The force on the board's end per unit modal displacement: T k + EI k^3.
    pub fn bridge_force_gain(&self) -> Vec<f64> {
        let (t, ei) = (self.string.tension_n(), self.string.ei());
        self.n
            .iter()
            .map(|n| {
                let k = n * PI / self.string.length_m;
                t * k + ei * k.powi(3)
            })
            .collect()
    }
}

/// numpy's `trapezoid(y, x)`.
pub fn trapezoid(y: &[f64], x: &[f64]) -> f64 {
    let parts: Vec<f64> = (1..y.len())
        .map(|i| (x[i] - x[i - 1]) * (y[i] + y[i - 1]) / 2.0)
        .collect();
    tutti_numpy::np::np_sum(&parts)
}

/// The harp's strings as configured.
#[derive(Clone, Debug)]
pub struct Harp {
    pub air: Air,
    pub strings: Vec<HarpString>,
}

impl Harp {
    pub fn from_json(text: &str) -> Result<Harp, String> {
        let c: Config = serde_json::from_str(text).map_err(|e| format!("harp config: {e}"))?;
        let strings = c
            .strings
            .into_iter()
            .enumerate()
            .map(|(i, s)| HarpString {
                label: s.label,
                index: i,
                material: s.material,
                frequency_hz: s.frequency_hz,
                length_m: s.length_m,
                diameter_m: s.diameter_m,
                angle_deg: s.angle_deg,
                position_m: s.position_m,
                density_kg_m3: s.density_kg_m3,
                youngs_modulus_pa: s.youngs_modulus_pa,
                eta_e: s.eta_e,
                mu: s.mass_per_length_kg_m,
                core_diameter_m: s.core_diameter_m,
                eta_long_config: s.eta_long,
            })
            .collect();
        Ok(Harp {
            air: c.air,
            strings,
        })
    }

    pub fn index_of(&self, label: &str) -> Result<usize, String> {
        self.strings
            .iter()
            .position(|s| s.label == label)
            .ok_or_else(|| format!("no harp string {label:?}"))
    }

    /// `coupled.natural_midi`: the string's pitch with its natural disc.
    pub fn natural_midi(&self, i: usize) -> i64 {
        let f = self.strings[i].frequency_hz;
        (69.0 + 12.0 * (f / 440.0).log2()).round() as i64 + 1
    }

    /// `coupled.letter`'s index into C ... B.
    pub fn letter(&self, i: usize) -> usize {
        self.natural_midi(i).rem_euclid(12) as usize
    }
}

/// Offsets from the config's flat tuning (cents) and the discs engaged (0 flat, 1 natural, 2
/// sharp), per string (`coupled.Tuning`).
#[derive(Clone, Debug, PartialEq)]
pub struct Tuning {
    pub cents: Vec<f64>,
    pub discs: Vec<u8>,
}

/// `coupled.NOTE_NAMES`' letters that have a pedal, by pitch class.
pub const PEDAL_LETTERS: [&str; 7] = ["D", "C", "B", "E", "F", "G", "A"];
const NOTE_NAMES: [&str; 12] = [
    "C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B",
];

impl Tuning {
    /// One harp's tuning (`Tuning.scattered`): each string off by a normal draw from its own
    /// stream, `rng(seed, 'harp tuning <label>')`; all discs off.
    pub fn scattered(harp: &Harp, seed: u64, sigma_cents: f64) -> Tuning {
        let cents = harp
            .strings
            .iter()
            .map(|s| {
                sigma_cents
                    * player_rng(seed, &format!("harp tuning {}", s.label)).standard_normal()
            })
            .collect();
        Tuning {
            cents,
            discs: vec![0; harp.strings.len()],
        }
    }

    /// This tuning with the pedals set: each letter's notch (-1 flat, 0 natural, 1 sharp), by
    /// letter name; letters not named stay flat.
    pub fn with_pedals(&self, harp: &Harp, pedals: &[(&str, i8)]) -> Result<Tuning, String> {
        for (l, _) in pedals {
            if !PEDAL_LETTERS.contains(l) {
                return Err(format!("no pedal for {l:?}"));
            }
        }
        let discs = (0..harp.strings.len())
            .map(|i| {
                let name = NOTE_NAMES[harp.letter(i)];
                let notch = pedals
                    .iter()
                    .find(|(l, _)| *l == name)
                    .map(|(_, n)| *n)
                    .unwrap_or(-1);
                (notch + 1) as u8
            })
            .collect();
        Ok(Tuning {
            cents: self.cents.clone(),
            discs,
        })
    }

    /// This tuning with one pedal moved (`Tuning.with_pedal`): every string of `letter` gets
    /// `notch` + 1 discs (-1 flat, 0 natural, 1 sharp), the other strings' discs as they were.
    pub fn with_pedal(&self, harp: &Harp, letter: &str, notch: i8) -> Result<Tuning, String> {
        if !PEDAL_LETTERS.contains(&letter) {
            return Err(format!("no pedal for {letter:?}"));
        }
        if !(-1..=1).contains(&notch) {
            return Err(format!("a pedal has no notch {notch}"));
        }
        let mut discs = self.discs.clone();
        for (i, d) in discs.iter_mut().enumerate() {
            if NOTE_NAMES[harp.letter(i)] == letter {
                *d = (notch + 1) as u8;
            }
        }
        Ok(Tuning {
            cents: self.cents.clone(),
            discs,
        })
    }

    /// The letter's name of string `i` (`coupled.letter`).
    pub fn letter_name(harp: &Harp, i: usize) -> &'static str {
        NOTE_NAMES[harp.letter(i)]
    }

    /// The string under this tuning (`Tuning.string`).
    pub fn string(&self, harp: &Harp, i: usize) -> HarpString {
        let mut s = harp.strings[i].clone();
        let n = self.discs[i];
        if n > 0 {
            let r = 2f64.powf(f64::from(n) / 12.0);
            s.frequency_hz *= r;
            s.length_m /= r;
        }
        let c = self.cents[i];
        if c != 0.0 {
            s.frequency_hz *= 2f64.powf(c / 1200.0);
        }
        s
    }

    /// The string's sounding pitch (MIDI) under the discs, the scatter aside.
    pub fn midi(&self, harp: &Harp, i: usize) -> i64 {
        harp.natural_midi(i) - 1 + i64::from(self.discs[i])
    }
}
