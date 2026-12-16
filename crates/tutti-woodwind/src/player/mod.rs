//! The clarinet's player in Rust (docs/woodwind/WINDS_RUST_PLAN.md WR3): a line of notes with
//! marks -> the engine's controls (the mouth's pressure, the tongue, each hole's open area), to
//! the bit `tutti.woodwind.clarinet_player.controls` (tests/woodwind/test_clarinet_player_rust.py).
//!
//! The player is its Python reference's three layers, each a module here, every size frozen in
//! `config/woodwind/clarinet/player.json` (`python -m tutti.woodwind.player_spec --freeze`):
//!
//! - [`air`]: `air.perform` (the keys' tracks with numpy's draws, the breath and the tongue, the
//!   breath's noise) and the keywork (`hole_heights`, `hole_area`);
//! - [`clarinet`]: `clarinet.perform` (the players' breath law, the tongued attack's overshoot,
//!   the breath's release, the soft landing);
//! - [`dynamics`]: `dynamics.curve` and `apply` (a note's dynamic inside it);
//! - [`line`]: `clarinet_player` (the marks, the practised crossing, `controls`);
//! - [`lead`]: `breath_lead` (a breath start's lead: the frozen table, else played on demand).
//!
//! Every step follows its reference's arithmetic in its order (numpy's and scipy's through
//! `tutti_numpy::np`); a change to the Python player needs this brought level.

pub mod air;
pub mod clarinet;
pub mod dynamics;
pub mod lead;
pub mod line;

use serde::Deserialize;
use std::collections::BTreeMap;

pub use line::{Habits, Note, Performance, controls};

/// The keywork (`air.Keywork` as `clarinet.KEYWORK` builds it).
#[derive(Deserialize, Clone, Debug)]
pub struct Keywork {
    pub controls: Vec<String>,
    /// per hole: "O" open until a linked control is pressed, "C" closed until one is
    pub standing: Vec<String>,
    pub links: Vec<Vec<usize>>,
    pub lift_m: Vec<f64>,
    pub requires: Vec<Vec<usize>>,
    pub blocked_by: Vec<Vec<usize>>,
    pub rng_name: String,
    pub breath_rng_name: String,
}

/// `air`'s sizes (inside `clarinet.air_reed`).
#[derive(Deserialize, Clone, Debug)]
pub struct AirSizes {
    pub finger_close_s: f64,
    pub finger_open_s: f64,
    pub finger_bias_s: f64,
    pub finger_jitter_s: f64,
    pub finger_speed_spread: f64,
    pub breath_gamma: [f64; 2],
    pub breath_on_s: f64,
    pub legato_breath_s: f64,
    pub tongue_delay_s: f64,
    pub tongue_move_s: f64,
    pub breath_hold_s: f64,
    pub breath_off_s: f64,
    pub breath_noise: f64,
    /// `REED_CLOSING_PA` (p_M) inside `clarinet.air_reed`
    pub p_m_pa: f64,
    pub noise_sos: Vec<[f64; 6]>,
}

/// One note's level curve (`loudness.clarinet_table`): the gammas it speaks at, its levels made
/// non-decreasing.
#[derive(Deserialize, Clone, Debug)]
pub struct LevelCurve {
    pub gamma: Vec<f64>,
    pub level_db: Vec<f64>,
}

/// `clarinet`'s sizes and the players' law.
#[derive(Deserialize, Clone, Debug)]
pub struct ClarinetSizes {
    pub attack_over: f64,
    pub attack_hold_s: f64,
    pub attack_fall_s: f64,
    pub breath_release_s: f64,
    pub seal_b: Vec<f64>,
    pub seal_a: Vec<f64>,
    pub seal_zi: Vec<f64>,
    /// (velocity, kPa)
    pub players_kpa: Vec<[f64; 2]>,
    pub pp_db: f64,
    pub mf_vel: f64,
    /// concert MIDI -> its level curve
    pub loudness: BTreeMap<String, LevelCurve>,
}

/// `clarinet_player`'s constants and habits.
#[derive(Deserialize, Clone, Debug)]
pub struct PlayerSizes {
    pub slur_overlap_s: f64,
    pub breath_fingers_ahead_s: f64,
    /// the register key's control
    pub register: usize,
    /// the right hand's rings (`clarinet.RH_DOWN`)
    pub right_hand: Vec<usize>,
    /// concert MIDI of written G5 (the upper vent's first note) and written B4 (the clarion's)
    pub upper_vent_midi: i64,
    pub clarion_midi: i64,
    pub fp_hold_s: f64,
    pub fp_fall_s: f64,
    pub curve_points_s: f64,
    pub apply_step: usize,
    pub plain: Habits,
    pub unpractised: Habits,
    pub lead_tag: String,
    pub leads: BTreeMap<String, f64>,
    /// the evening's table (`clarinet_player.evening`)
    #[serde(default)]
    pub evening: Evening,
    /// the soft end's table (`clarinet_player.settle_table`)
    #[serde(default)]
    pub settle: BTreeMap<String, SettleRow>,
    /// the practised lip (`clarinet_player.lip_table`)
    #[serde(default)]
    pub lip: LipTable,
}

/// The practised lip (`clarinet_player.lip_table`): the played velocities it was measured at
/// and, per concert MIDI (as text), the lip's static pressure on the reed over the embouchure's
/// (Pa) at each.
#[derive(Deserialize, Clone, Debug, Default)]
pub struct LipTable {
    pub vels: Vec<f64>,
    pub lip_pa: BTreeMap<String, Vec<f64>>,
    /// the soft end with the lip (`clarinet_player.lip_settle_table`)
    #[serde(default)]
    pub settle: BTreeMap<String, LipSettleRow>,
    /// the evening measured on the lipped player (`clarinet_player.lip_evening`; empty: the
    /// player's own)
    #[serde(default)]
    pub evening: Evening,
}

/// One note's soft end with the lip: its settled levels (dB re its pp in tune, ascending, from
/// its floor to 0), the breath's share of pp's and the lip (Pa) at each.
#[derive(Deserialize, Clone, Debug, Default)]
pub struct LipSettleRow {
    pub level_db: Vec<f64>,
    pub share: Vec<f64>,
    pub lip_pa: Vec<f64>,
}

/// One note's settles (`clarinet_player.settle_table`): its settled levels (dB re pp,
/// ascending, from its floor to 0 at pp) and the breath's share of pp's at each.
#[derive(Deserialize, Clone, Debug, Default)]
pub struct SettleRow {
    pub level_db: Vec<f64>,
    pub share: Vec<f64>,
}

/// The evening's table: the velocities it was measured at, and per concert MIDI (as text)
/// the velocity to add at each.
#[derive(Deserialize, Clone, Debug, Default)]
pub struct Evening {
    pub vels: Vec<f64>,
    pub add: BTreeMap<String, Vec<f64>>,
}

/// The frozen player (`tutti.woodwind.player_spec.build`).
#[derive(Deserialize, Clone, Debug)]
pub struct PlayerSpec {
    pub name: String,
    pub family: String,
    pub fs: f64,
    pub keywork: Keywork,
    /// concert MIDI -> the controls pressed
    pub chart: BTreeMap<String, Vec<usize>>,
    pub hole_b_m: Vec<f64>,
    pub air: AirSizes,
    pub clarinet: ClarinetSizes,
    pub player: PlayerSizes,
    #[serde(skip)]
    fingerings: BTreeMap<i64, Vec<f64>>,
    #[serde(skip)]
    curves: BTreeMap<i64, LevelCurve>,
}

impl PlayerSpec {
    pub fn from_json(text: &str) -> Result<PlayerSpec, String> {
        let mut s: PlayerSpec =
            serde_json::from_str(text).map_err(|e| format!("winds player spec: {e}"))?;
        let nc = s.keywork.controls.len();
        for (k, v) in &s.chart {
            let m: i64 = k.parse().map_err(|e| format!("chart key {k}: {e}"))?;
            let mut f = vec![0.0; nc];
            for &c in v {
                *f.get_mut(c).ok_or("chart: a control out of range")? = 1.0;
            }
            s.fingerings.insert(m, f);
        }
        for (k, v) in &s.clarinet.loudness {
            let m: i64 = k.parse().map_err(|e| format!("loudness key {k}: {e}"))?;
            s.curves.insert(m, v.clone());
        }
        s.check()?;
        Ok(s)
    }

    fn check(&self) -> Result<(), String> {
        let k = &self.keywork;
        let nh = self.hole_b_m.len();
        if k.standing.len() != nh
            || k.links.len() != nh
            || k.lift_m.len() != nh
            || k.requires.len() != nh
            || k.blocked_by.len() != nh
        {
            return Err("winds player spec: the keywork's holes and hole_b_m differ".into());
        }
        if self.clarinet.seal_b.len() != self.clarinet.seal_a.len()
            || self.clarinet.seal_zi.len() + 1 != self.clarinet.seal_b.len()
        {
            return Err("winds player spec: the seal filter's sizes".into());
        }
        Ok(())
    }

    /// `clarinet.fingering(concert_midi)`: 0 / 1 per control, or None for a note it can't play.
    pub fn fingering(&self, midi: i64) -> Option<&[f64]> {
        self.fingerings.get(&midi).map(|v| v.as_slice())
    }

    pub fn n_controls(&self) -> usize {
        self.keywork.controls.len()
    }

    pub fn holes(&self) -> usize {
        self.hole_b_m.len()
    }

    pub(crate) fn curve(&self, midi: i64) -> Option<&LevelCurve> {
        self.curves.get(&midi)
    }
}

/// The engine's controls at `fs`: the mouth's pressure (Pa), the tongue (0 free .. 1 on the
/// reed), each hole's open area (m^2) as columns, one a hole, and the lip's static pressure on
/// the reed over the embouchure's (Pa; None: the embouchure alone, `air.Controls.lip_pa`).
#[derive(Clone, Debug)]
pub struct Controls {
    pub mouth: Vec<f64>,
    pub tongue: Vec<f64>,
    pub area: Vec<Vec<f64>>,
    pub lip: Option<Vec<f64>>,
}

impl Controls {
    /// The holes' areas row-major, n x holes (as the engine takes them).
    pub fn area_rows(&self) -> Vec<f64> {
        let n = self.mouth.len();
        let nh = self.area.len();
        let mut out = vec![0.0; n * nh];
        for (k, col) in self.area.iter().enumerate() {
            for (i, v) in col.iter().enumerate() {
                out[i * nh + k] = *v;
            }
        }
        out
    }
}

/// A key event (`air.Event`).
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Event {
    pub t_s: f64,
    pub midi: i64,
    pub on: bool,
    pub vel: f64,
}

/// The playable events in `air.perform`'s order: sorted by (time, on), stably.
pub(crate) fn sorted_playable(p: &PlayerSpec, events: &[Event]) -> Vec<Event> {
    let mut ev: Vec<Event> = events
        .iter()
        .filter(|e| p.fingering(e.midi).is_some())
        .copied()
        .collect();
    ev.sort_by(|a, b| {
        a.t_s
            .partial_cmp(&b.t_s)
            .expect("event times are numbers")
            .then(a.on.cmp(&b.on))
    });
    ev
}

/// `list.remove`-free `held = [h for h in held if h != m]`.
pub(crate) fn without(held: &[i64], m: i64) -> Vec<i64> {
    held.iter().copied().filter(|&h| h != m).collect()
}
