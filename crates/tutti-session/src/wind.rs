//! A wind's take (docs/woodwind/WINDS_RUST_PLAN.md WR4): the lowered line to sound, in Rust
//! alone. The frozen player (`player.json`) turns the line into the engine's controls (the
//! mouth's pressure, the tongue, the holes' areas), the frozen instrument (`instrument.json`)
//! plays them, and the radiated sound goes to 48 kHz and -20 LUFS as the strings' take does
//! (`dsp`).
//!
//! This is `tutti.woodwind.clarinet_player.controls` and then `clarinet.simulate` without
//! Python between them (`tutti.woodwind.player_spec.controls`, `tutti.woodwind.spec.simulate`),
//! to the bit before the resampler (`scripts/woodwind/clarinet_session_check.py`). Its cache key
//! is the winds' own (`TUTTI_WIND_HASH`: this file, `dsp.rs`, `tutti-woodwind`, `tutti-numpy`).
//!
//! A wind stops when its breath does: there is nothing to hold past the line's end. The take
//! ends `lower::TAIL_S` after its last note, the tube's ring long gone by then (a ring-out keeps
//! the take as it is, cut where it has rung down).

use crate::dsp;
use crate::take::Audio;
use serde::Deserialize;
use serde_json::Value;
use tutti_woodwind::player::{self, Habits, Note, PlayerSpec};
use tutti_woodwind::spec::{self, WindSpec};

/// The lowered take (`lower_wind::lower`'s request).
#[derive(Deserialize, Debug, Clone)]
pub struct Request {
    pub line: Vec<Note>,
    /// the player's habits by name: "plain" (the performances') or "unpractised"
    #[serde(default = "plain")]
    pub habits: String,
    pub seed: u64,
    /// the take's end past the line's last note, seconds (`clarinet_player.controls`' tail_s)
    pub tail_s: f64,
}

fn plain() -> String {
    "plain".into()
}

impl Request {
    pub fn parse(v: &Value) -> Result<Request, String> {
        serde_json::from_value(v.clone()).map_err(|e| format!("a wind's request: {e}"))
    }

    pub fn habits<'a>(&self, p: &'a PlayerSpec) -> Result<&'a Habits, String> {
        match self.habits.as_str() {
            "plain" => Ok(&p.player.plain),
            "unpractised" => Ok(&p.player.unpractised),
            h => Err(format!("habits {h:?}: plain or unpractised")),
        }
    }
}

/// The player on the request: the engine's controls.
pub fn performed(
    p: &PlayerSpec,
    s: &WindSpec,
    request: &Value,
) -> Result<player::Performance, String> {
    let r = Request::parse(request)?;
    player::controls(p, Some(s), &r.line, r.habits(p)?, r.seed, r.tail_s)
}

/// The engine's sound for the request at its own rate, Pa: the sound 1 m abeam (today's
/// listening take, `clarinet.simulate`'s "radiated"), then, where `directions` asks, the room's
/// two sources' channels (the holes' nine, the bell's nine: `spec::TakeOut::channels`).
pub fn radiate(
    p: &PlayerSpec,
    s: &WindSpec,
    request: &Value,
    directions: bool,
) -> Result<Vec<Vec<f64>>, String> {
    let perf = performed(p, s, request)?;
    let c = &perf.ctl;
    let o = spec::play(
        s,
        &c.mouth,
        &c.tongue,
        &c.area_rows(),
        directions,
        c.lip.as_deref(),
    )?;
    let n = o.radiated.len();
    let mut rows = vec![o.radiated];
    if n > 0 && !o.channels.is_empty() {
        rows.extend(o.channels.chunks(n).map(<[f64]>::to_vec));
    }
    for x in &rows {
        if let Some(i) = x.iter().position(|v| !v.is_finite()) {
            return Err(format!(
                "the engine's output is not finite from {:.3} s",
                i as f64 / s.fs
            ));
        }
    }
    Ok(rows)
}

/// Perform and render a request: the frozen player, the frozen instrument, 48 kHz.
/// `normalize`: bring it to -20 LUFS (off for pieces joined before the take's loudness is set).
/// `directions`: the room's 18 channels too ([`Audio::channels`]); the sound is the same to the
/// bit without them.
pub fn render(
    p: &PlayerSpec,
    s: &WindSpec,
    request: &Value,
    normalize: bool,
    directions: bool,
) -> Result<Audio, String> {
    let rows = radiate(p, s, request, directions)?;
    let out = |x: &Vec<f64>| dsp::resample(x, s.fs.round() as u32, dsp::FS_OUT);
    let y = out(&rows[0]);
    let channels = rows[1..]
        .iter()
        .map(|x| out(x).iter().map(|v| *v as f32).collect())
        .collect();
    let (y, gain) = match normalize.then(|| dsp::normalize(&y, dsp::FS_OUT, dsp::LUFS)) {
        Some(Some((y, g))) => (y, Some(g)),
        _ => (y, None),
    };
    Ok(Audio {
        samples: y.iter().map(|v| *v as f32).collect(),
        channels,
        fs: dsp::FS_OUT,
        gain,
        places: vec![],
    })
}

/// A wind's channels in a room: its two sources, each nine (docs/rooms/SECOND_ORDER_PLAN.md
/// SO2b).
pub const CHANNELS: usize = 18;

#[cfg(test)]
mod tests {
    use super::*;
    use crate::Library;
    use serde_json::json;

    #[test]
    fn a_wind_take_is_its_player_on_its_engine_with_the_room_s_channels_beside() {
        let lib = Library::new(Library::default_root()).unwrap();
        let inst = lib.instrument("clarinet").unwrap();
        assert!(inst.is_wind());
        let (p, s) = (inst.wind_player().unwrap(), inst.wind_spec().unwrap());
        let request = json!({
            "line": [
                {"midi": 62, "onset_s": 0.3, "dur_s": 0.4, "vel": 0.25, "art": "stacc"},
                {"midi": 65, "onset_s": 0.7, "dur_s": 0.6, "vel": 0.25, "slurred": true},
            ],
            "habits": "plain", "seed": 3, "tail_s": 0.3,
        });
        let bare = radiate(&p, &s, &request, false).unwrap();
        let with = radiate(&p, &s, &request, true).unwrap();
        assert_eq!(bare.len(), 1);
        assert_eq!(with.len(), 1 + CHANNELS);
        // the room's channels are rows beside the sound: the sound is the same to the bit
        assert!(bare[0] == with[0]);
        let peak = bare[0].iter().fold(0.0f64, |a, v| a.max(v.abs()));
        assert!(peak > 0.0);
        // the player's seconds: the line's end and its tail
        assert_eq!(bare[0].len(), (1.6 * s.fs).round() as usize);
        let a = render(&p, &s, &request, true, true).unwrap();
        assert_eq!(a.channels.len(), CHANNELS);
        assert!(a.channels.iter().all(|c| c.len() == a.samples.len()));
        let b = render(&p, &s, &request, true, false).unwrap();
        assert!(b.channels.is_empty() && b.samples == a.samples && b.gain.is_some());
        // the unpractised player is the other habits; a name it lacks is refused
        let mut r = request.clone();
        r["habits"] = json!("unpractised");
        assert!(radiate(&p, &s, &r, false).is_ok());
        r["habits"] = json!("tired");
        assert!(radiate(&p, &s, &r, false).is_err());
    }
}
