//! The gestures planner (docs/strings/GESTURES_PLAN.md): each bow start's `attack_x`, a factor on
//! the player's own rule for how fast the bow comes into the note (the acceleration of a start
//! from rest or of a bow change), drawn per note around 1 with a spread measured on players
//! (`config/strings/violin/gestures.json`, each value's source there) times the style's degree.
//!
//! The rule stays the player's (it knows the note's string, dynamic and articulation at render, and
//! clamps the factor to each string's speaking limits); the planner owns the drift and the reasons.
//! Each note's draw is its own (`rng(seed, "gesture attack " + address)`), so an edit to one note
//! never reshuffles the rest.

use serde::Deserialize;
use std::collections::BTreeMap;
use tutti_strings::random::player_rng;

pub const PLANNER: &str = "gestures";
pub const VERSION: &str = "1";

/// A style's spreads (sd of the factor's natural log) and degree.
#[derive(Clone, Debug, Deserialize)]
pub struct Style {
    #[serde(default)]
    pub name: String,
    pub degree: f64,
    pub attack_rest_sd: f64,
    pub attack_change_sd: f64,
    pub z_clip: f64,
}

#[derive(Deserialize)]
struct File {
    default: String,
    styles: BTreeMap<String, Style>,
}

/// The styles of `gestures.json`.
#[derive(Clone, Debug)]
pub struct Styles {
    pub default: String,
    pub styles: BTreeMap<String, Style>,
}

impl Styles {
    pub fn parse(text: &str) -> Result<Styles, String> {
        let f: File = serde_json::from_str(text).map_err(|e| e.to_string())?;
        Ok(Styles {
            default: f.default,
            styles: f
                .styles
                .into_iter()
                .map(|(k, mut s)| {
                    s.name = k.clone();
                    (k, s)
                })
                .collect(),
        })
    }

    /// A style by name ("default": the file's), the degree given winning over the file's.
    pub fn get(&self, name: &str, degree: Option<f64>) -> Result<Style, String> {
        let key = if name == "default" {
            &self.default
        } else {
            name
        };
        let mut st = self
            .styles
            .get(key)
            .cloned()
            .ok_or_else(|| format!("no gestures style {name:?}"))?;
        if let Some(d) = degree {
            if d.is_nan() || d < 0.0 {
                return Err(format!("a gestures degree of {d}: 0 or more"));
            }
            st.degree = d;
        }
        Ok(st)
    }
}

/// How a bow stroke starts.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Start {
    /// the bow at rest on the string (the take's first note, after a rest or a stopped stroke)
    Rest,
    /// the bow turning while it moves
    Change,
}

impl Start {
    pub fn name(self) -> &'static str {
        match self {
            Start::Rest => "a start from rest",
            Start::Change => "a bow change",
        }
    }
}

/// A note's draw: a standard normal of its own (`rng(seed, "gesture attack " + address)`).
pub fn draw(seed: u64, address: &str) -> f64 {
    player_rng(seed, &format!("gesture attack {address}")).standard_normal()
}

/// The factor for a start: exp(degree x sd x z), z clipped to the style's limit; and the sd.
pub fn factor(st: &Style, start: Start, z: f64) -> (f64, f64, f64) {
    let sd = match start {
        Start::Rest => st.attack_rest_sd,
        Start::Change => st.attack_change_sd,
    };
    let zc = z.clamp(-st.z_clip, st.z_clip);
    ((st.degree * sd * zc).exp(), sd, zc)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn style(degree: f64) -> Style {
        Style {
            name: "t".into(),
            degree,
            attack_rest_sd: 0.3,
            attack_change_sd: 0.77,
            z_clip: 2.5,
        }
    }

    #[test]
    fn degree_zero_is_the_rule_and_each_note_draws_its_own() {
        let z = draw(1, "5.2");
        assert_eq!(factor(&style(0.0), Start::Change, z).0, 1.0);
        assert_eq!(draw(1, "5.2"), z);
        assert_ne!(draw(1, "5.3"), z);
        assert_ne!(draw(2, "5.2"), z);
    }

    #[test]
    fn the_spread_is_the_measured_one_and_clipped() {
        let zs: Vec<f64> = (0..4000).map(|i| draw(7, &format!("{i}.1"))).collect();
        let logs: Vec<f64> = zs
            .iter()
            .map(|&z| factor(&style(1.0), Start::Rest, z).0.ln())
            .collect();
        let sd = (logs.iter().map(|l| l * l).sum::<f64>() / logs.len() as f64).sqrt();
        assert!((sd - 0.3).abs() < 0.02, "{sd}");
        let big = factor(&style(1.0), Start::Change, 10.0).0;
        assert!((big.ln() - 0.77 * 2.5).abs() < 1e-12);
    }
}
