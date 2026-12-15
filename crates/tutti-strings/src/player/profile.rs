//! The player as data (decision 6 of STRINGS_RUST_PLAN.md): `config/strings/<instrument>/player.json`,
//! written by `python -m tutti.strings.player_spec --freeze <instrument>` (or built live from the
//! modules for Python's route). One resolved file per instrument: `player.py`'s module constants with
//! the instrument's `PROFILE` overrides applied (the violinist's defaults where it sets none), the
//! instrument's functions the player calls reduced to their numbers (the finger table, the place's
//! rule, the bow's knee, the stop's lean), the instrument's strings as the player reads them
//! (`VIOLIN_PROFILE`: tensions, the per-string force, the stop's correction), the instrument
//! wrapper's after-steps (the force leaned by dynamic, the bass's extension), and the filters the
//! player's noises run through (scipy's `butter`, as second-order sections). Each value's source is
//! in the file's `sources` (Rust reads past it).

use serde::Deserialize;

/// `player.py`'s module constants the Rust player reads, as resolved for an instrument.
#[derive(Clone, Debug, Deserialize)]
#[serde(rename_all = "SCREAMING_SNAKE_CASE")]
pub struct Constants {
    pub open_midi: [i32; 4],
    pub string_names: String,
    pub n_fingers: usize,
    pub finger_close_s: f64,
    /// the slowest landing a take can ask for (`FINGER_CLOSE_MAX_S`)
    pub finger_close_max_s: f64,
    pub finger_open_s: f64,
    pub finger_bias_s: f64,
    pub finger_jitter_s: f64,
    pub lift_touch_press: f64,
    pub lift_touch_s: f64,
    pub finger_speed_spread: f64,
    pub finger_hold_s: f64,
    pub shift_s: f64,
    pub shift_press: f64,
    pub slide_s: f64,
    pub slide_lead: f64,
    pub slide_max_prev: f64,
    pub slide_press: f64,
    pub gliss_s0: f64,
    pub gliss_s_per_semitone: f64,
    pub bow_length_m: f64,
    pub cross_s: f64,
    pub cross_lead_s: f64,
    pub cross_fit: bool,
    pub cross_force: f64,
    pub cross_speed: f64,
    pub cross_ease_s: f64,
    pub attack_s: f64,
    pub attack: String,
    pub settle_s: f64,
    pub attack_accel: Vec<(f64, f64)>,
    pub attack_max_s: f64,
    pub change_accel: f64,
    pub bite: f64,
    pub start_string: Option<Vec<(f64, f64)>>,
    pub start_ease_s: f64,
    pub bite_ease_s: f64,
    pub legato_bite: f64,
    pub bow_plan: f64,
    pub change_s: f64,
    pub change_force: f64,
    pub stop_s: f64,
    pub lift_s: f64,
    pub release_s: Option<f64>,
    pub release_speed: f64,
    pub release_damp: Option<String>,
    pub release_damp_s: Option<f64>,
    pub release_damp_hold_s: f64,
    pub detache_share: Option<f64>,
    pub detache_max_s: f64,
    pub release_ring_s: f64,
    pub string_angle: f64,
    pub string_half_width: f64,
    pub damp_open: f64,
    pub pizz_x_m: f64,
    pub pizz_stick_s: f64,
    pub pizz_touch_s: f64,
    pub pizz_lift_s: f64,
    pub pizz_force: Vec<(f64, f64)>,
    pub pizz_damp_s: f64,
    pub pizz_damp_touch_s: f64,
    pub lh_pizz_finger: i32,
    pub lh_pizz_force: f64,
    pub pizz_gliss_press: f64,
    pub pizz_tremolo_rate: f64,
    pub lh_pull_off: bool,
    pub lh_pull_min_semitones: i32,
    pub battuto_x_m: f64,
    pub battuto_speed: Vec<(f64, f64)>,
    pub snap_pull: Vec<(f64, f64)>,
    pub snap_angle_rad: f64,
    pub snap_release_s: f64,
    pub just_cents: Vec<(i32, f64)>,
    pub chord_force: f64,
    pub chord_beta_on: String,
    pub chord_guided: bool,
    pub roll_s: f64,
    pub roll_cross_s: f64,
    pub trill_rate: f64,
    pub trill_end_s: f64,
    pub staccato_share: f64,
    pub staccato_stop_s: f64,
    pub martele_stop_s: f64,
    pub portato_attack: bool,
    pub portato_min_speed: f64,
    pub loure_last_slows: bool,
    pub rest_turn_attack: bool,
    pub bow_x_glide_s: f64,
    pub attack_string: Option<Vec<f64>>,
    /// per string (lowest, highest) of a note's attack_x, None unbounded (`ATTACK_X_RANGE`)
    pub attack_x_range: Option<Vec<(Option<f64>, Option<f64>)>>,
    pub dyn_hold: bool,
    pub string_force: Option<StringForce>,
    pub martele_bite: f64,
    pub martele_accel: f64,
    pub martele_share: f64,
    pub accent_bite: f64,
    pub harmonic_touch_r: f64,
    pub hgliss_finger: usize,
    pub hgliss_lead_s: f64,
    pub hgliss_touch_r: f64,
    pub hgliss_speak: f64,
    pub harmonic_max_n: i32,
    pub harmonic_tol_cents: f64,
    pub artificial_max_offset: i32,
    pub harmonic_force: f64,
    pub harmonic_speed: f64,
    pub harmonic_beta: f64,
    pub pont_x_m: f64,
    pub pont_force: f64,
    pub tasto_x_m: f64,
    pub flaut_force: f64,
    pub flaut_speed: f64,
    pub finger_full_r: f64,
    pub finger_clamp_from: f64,
    pub dynamics_points: Vec<[f64; 4]>,
    /// the steps under the map's first point: (velocity, speed x, force x, place x) of its
    /// bowing, from the softest up (`DYNAMICS_SOFT`)
    pub dynamics_soft: Option<Vec<[f64; 4]>>,
    /// the steps over the map's last point, factors of the bowing at `dynamics_loud_ref`
    pub dynamics_loud: Option<Vec<[f64; 4]>>,
    pub dynamics_loud_ref: f64,
    /// the ease of a soft step's lean at a start from rest (`SOFT_LEAN_EASE_S`)
    pub soft_lean_ease_s: f64,
    pub force_compensation: f64,
    pub beta_range: (f64, f64),
    pub beta_per_speed: f64,
    pub bow_min_x_m: f64,
    pub chord_keep: bool,
    pub chord_stretch: i32,
    pub bow_noise: f64,
    pub stick_noise: f64,
    pub hair_noise: f64,
    pub vibrato_hz: f64,
    pub vibrato_cents: f64,
    pub vibrato_start: f64,
    pub vibrato_onset_s: f64,
    pub vibrato_arrive: f64,
    pub vibrato_grow_s: f64,
    pub vibrato_hold_s: f64,
    pub vibrato_end: f64,
    pub vibrato_end_s: f64,
    pub vibrato_period_sd: f64,
    pub vibrato_swing_sd: f64,
    pub vibrato_swing_rho: f64,
    pub wander_speed: f64,
    pub wander_force: f64,
    pub wander_x_m: f64,
    pub intonation_cents: f64,
    pub rosin_noise: f64,
    pub rosin_points: usize,
    pub tratto_grain: f64,
    pub tetra: Vec<(i32, i32)>,
    // -- the separate strokes (SR7): the bowed tremolo, spiccato, ricochet, the bounce
    pub tremolo_rate: Vec<(f64, f64)>,
    pub tremolo_law: String,
    pub tremolo_speed: f64,
    pub tremolo_accel: f64,
    pub tremolo_accel_ref_vel: f64,
    pub tremolo_force: f64,
    pub tremolo_turn_dip: bool,
    pub tremolo_beta: f64,
    pub spicc_land_scale: f64,
    pub bow_j_kg_m2: f64,
    pub bow_mass_kg: f64,
    pub bow_balance_m: f64,
    pub hair_tension_n: f64,
    pub hair_length_m: f64,
    pub bounce_q: f64,
    pub spicc_hair_m: Option<f64>,
    pub spicc_above_rate_hz: f64,
    pub spicc_hair_range_m: (f64, f64),
    pub spicc_peak: f64,
    pub spicc_static_share: f64,
    pub spicc_speed: Vec<(f64, f64)>,
    pub spicc_lag_deg: f64,
    pub spicc_beta: f64,
    pub spicc_roll: f64,
    pub bounce_slope: f64,
    pub bounce_ripple_hz: f64,
    pub bounce_ripple_q: f64,
    pub ricochet_press: f64,
    pub ricochet_hair_m: f64,
    pub ricochet_peak_range_n: (f64, f64),
    pub ricochet_speed: f64,
    // -- the stick's and the hair's modes (study noises, off by default)
    pub stick_modes_hz: Vec<f64>,
    pub stick_q: f64,
    pub hair_e_pa: f64,
    pub hair_rho_kg_m3: f64,
    pub hair_place_m: f64,
    pub hair_mode_q: f64,
    pub hair_modes: usize,
}

/// `player.STRING_FORCE`: "z0" (each string's impedance over the A's) or a factor per string.
#[derive(Clone, Debug, Deserialize)]
#[serde(untagged)]
pub enum StringForce {
    Named(String),
    Scale(Vec<f64>),
}

/// The left hand's rules: the finger for each step above the hand's position (`finger_of`, a
/// table on offset - base for every hand), the open unison (`place`: a fifth on the violin, the
/// viola and the cello, a fourth on the bass), the bass's extension (its lowest note, or none).
#[derive(Clone, Debug, Deserialize)]
pub struct HandRule {
    pub finger_table: Vec<(i32, i32)>,
    pub unison_semitones: i32,
    pub extension_low_midi: Option<i32>,
}

/// The cellist's `_bow_length` (the speaking length's share of the knee, at most 1), or none
/// (the violinist's: the speaking length itself).
#[derive(Clone, Debug, Deserialize)]
pub struct BowLengthRule {
    pub knee_m: Option<f64>,
}

/// The cellist's `STOP_FORCE` (`cello._stop_force` and the viola's and bass's): the stop's share of
/// the bow's window, to a power, times the lean ramp on stopped notes (`gain`: the cello's
/// `STOP_FORCE_GAIN`, a flat lean, in place of the ramp).
#[derive(Clone, Debug, Deserialize)]
pub struct StopForce {
    pub length_m: f64,
    pub knee_m: f64,
    pub power: f64,
    pub lean_low: f64,
    pub lean_high: f64,
    pub lean_from: f64,
    pub lean_to: f64,
    pub gain: Option<f64>,
}

/// The instrument's strings as the player reads them.
#[derive(Clone, Debug, Deserialize)]
pub struct Strings {
    /// `perform`'s `lengths_m` (each string's, as the instrument passes them)
    pub lengths_m: [f64; 4],
    /// `tensions_n()`: the pluck's timing and (by default) the instrument's own
    pub tensions_n: [f64; 4],
    /// `force_scale()` (`STRING_FORCE` "z0" divides it by the A's)
    pub force_scale: [f64; 4],
    /// `stop_correction_m()` per string and offset, from `stop_correction_offset0`
    pub stop_correction: Vec<Vec<f64>>,
    pub stop_correction_offset0: i32,
    /// the plucking finger's pad (`PLUCK.k_n_m`)
    pub pad_k_n_m: f64,
}

/// `_force_by_dynamic`: each string's force times zr ** (p - 1), p interpolated on the log of the
/// A-referred force (`nodes`: the logs of pp, mf's floor, mf, f).
#[derive(Clone, Debug, Deserialize)]
pub struct ForceByDynamic {
    pub zr: [f64; 4],
    pub nodes: [f64; 4],
    pub powers: [f64; 4],
}

/// The bass's C extension (`bass.gate`): the gate and keys as finger columns.
#[derive(Clone, Debug, Deserialize)]
pub struct Gate {
    pub lead_s: f64,
    pub ramp_s: f64,
    pub damp_press: f64,
    /// the lowest note's offset on the E string (C1: -4)
    pub low: i32,
    /// (offset, x from the bridge) of the gate (0) and the keys (-1..-3)
    pub stops: Vec<(i32, f64)>,
    /// the damping touch's place behind the gate
    pub damp_x_m: f64,
}

/// The instrument wrapper's defaults and after-steps (`<instrument>.perform_plan`).
#[derive(Clone, Debug, Deserialize)]
pub struct Wrapper {
    /// the per-string force passed when the caller passes none (None: the player's own)
    pub force_scale: Option<[f64; 4]>,
    /// applied when the caller passed no force_scale
    pub force_by_dynamic: Option<ForceByDynamic>,
    pub gate: Option<Gate>,
}

/// The noises' filters, scipy's `butter` as second-order sections.
#[derive(Clone, Debug, Deserialize)]
pub struct Filters {
    /// the arm's tremor: `butter(2, 40 / (FS_SIM / 2))`
    pub bow_noise: Vec<[f64; 6]>,
    /// the wander, at 200 Hz: `butter(2, WANDER_BAND_HZ, "bandpass", fs=200)`
    pub wander: Vec<[f64; 6]>,
    /// the place's wander: `WANDER_X_BAND_HZ`
    pub wander_x: Vec<[f64; 6]>,
    /// the rosin's grain: `butter(2, ROSIN_BAND_HZ, "bandpass", fs=FS_SIM)`
    pub rosin: Vec<[f64; 6]>,
    /// col legno tratto's wood: `TRATTO_GRAIN_BAND_HZ`
    pub tratto_grain: Vec<[f64; 6]>,
    /// the vibrato's rate drift: `butter(1, 2 / (FS_SIM / 2))`
    pub vibrato_drift: Vec<[f64; 6]>,
}

/// An instrument's player.
#[derive(Clone, Debug, Deserialize)]
pub struct PlayerProfile {
    pub instrument: String,
    /// the engine's rate (`engine.FS_SIM`)
    pub fs: f64,
    pub constants: Constants,
    pub hand: HandRule,
    pub bow_length: BowLengthRule,
    pub stop_force: Option<StopForce>,
    pub strings: Strings,
    pub wrapper: Wrapper,
    pub filters: Filters,
}

impl PlayerProfile {
    /// `stop_correction_m()` at (string, offset).
    pub fn stop_correction(&self, string: usize, offset: i32) -> Result<f64, String> {
        let row = &self.strings.stop_correction[string];
        let i = offset - self.strings.stop_correction_offset0;
        usize::try_from(i)
            .ok()
            .and_then(|i| row.get(i).copied())
            .ok_or_else(|| format!("no stop correction for offset {offset} (freeze a wider table)"))
    }

    /// `TETRA[f]`: a finger's resting place above the hand's position.
    pub fn tetra(&self, finger: i32) -> i32 {
        self.constants
            .tetra
            .iter()
            .find(|(f, _)| *f == finger)
            .map(|(_, o)| *o)
            .expect("TETRA has fingers 1-4")
    }

    /// `JUST_CENTS[iv]`.
    pub fn just_cents(&self, iv: i32) -> f64 {
        self.constants
            .just_cents
            .iter()
            .find(|(k, _)| *k == iv)
            .map(|(_, c)| *c)
            .expect("JUST_CENTS has 0-11")
    }
}
