//! A wind as data (docs/woodwind/WINDS_RUST_PLAN.md WR1): the frozen instrument
//! (`config/woodwind/<instrument>/instrument.json`, written by `python -m tutti.woodwind.spec
//! --freeze`) and its take: the time loop on the controls, then the sound abeam and, where asked,
//! toward every side as two room sources, the holes' and the bell's (docs/rooms/
//! SECOND_ORDER_PLAN.md SO2b).

use crate::radiate::{self, BellFilters, Radiation};
use crate::reeds::{self, SingleReed};
use serde::Deserialize;

/// The frozen instrument (`tutti.woodwind.spec.build`).
#[derive(Deserialize)]
pub struct WindSpec {
    pub name: String,
    pub family: String,
    /// the engine's rate, Hz
    pub fs: f64,
    /// the time loop's model (`reed_rust.single_model`)
    pub model: SingleReed,
    pub radiation: Radiation,
    /// the room's sources (`directions.room_channels`): absent, the take has no directions
    #[serde(default)]
    pub rooms: Option<Rooms>,
}

/// A wind in a room: two sources, each nine channels about its own centre on the bore
/// (`directions.holes_source`, `bell_source`).
#[derive(Deserialize)]
pub struct Rooms {
    /// the holes about their mean place (its points name the holes only)
    pub holes: Radiation,
    /// the bell at its mouth, through its own pattern
    pub bell: BellFilters,
}

impl WindSpec {
    pub fn from_json(text: &str) -> Result<WindSpec, String> {
        let s: WindSpec = serde_json::from_str(text).map_err(|e| format!("winds spec: {e}"))?;
        s.check()?;
        Ok(s)
    }

    pub fn check(&self) -> Result<(), String> {
        self.model.tube.check()?;
        if let Some(t) = &self.model.tract {
            t.check(self.model.tube.nk)?;
        }
        self.radiation.check(self.model.tube.nh)?;
        if (self.model.tube.dt - self.radiation.dt).abs() > 0.0 || self.fs <= 0.0 {
            return Err("winds spec: the model's and the radiation's sample times differ".into());
        }
        if let Some(r) = &self.rooms {
            r.holes.check(self.model.tube.nh)?;
            r.bell.check()?;
            if r.holes.dt != self.model.tube.dt || r.bell.dt != self.model.tube.dt {
                return Err("winds spec: the room sources' sample times differ".into());
            }
        }
        Ok(())
    }

    /// The holes the controls' areas are given for.
    pub fn holes(&self) -> usize {
        self.model.tube.nh
    }
}

/// A take's sound.
pub struct TakeOut {
    /// Pa 1 m abeam of the bore's middle (`clarinet.simulate`'s "radiated")
    pub radiated: Vec<f64>,
    /// the room's two sources, the holes' then the bell's (`Rooms`), each W, X, Y, Z, V, T, R,
    /// S, U, each n, one after the other (18 n; empty where not asked for): each source's sound
    /// toward the unit vector u in the instrument's frame (x along the bore toward the bell) in
    /// docs/rooms/SECOND_ORDER_PLAN.md's convention, Pa at 1 m from its own centre
    pub channels: Vec<f64>,
    pub mouthpiece: Vec<f64>,
    /// the reed's opening, m
    pub reed: Vec<f64>,
}

/// The frozen instrument played on its controls: the mouth's pressure (Pa), the tongue (0 free
/// .. 1 on the reed), each hole's open area (m^2, n x nh row-major), per sample at `fs`; `lip`
/// the lip's static pressure on the reed over the embouchure's (Pa, n; None: the embouchure's).
pub fn play(
    s: &WindSpec,
    mouth: &[f64],
    tongue: &[f64],
    area: &[f64],
    directions: bool,
    lip: Option<&[f64]>,
) -> Result<TakeOut, String> {
    let n = mouth.len();
    if tongue.len() != n || area.len() != n * s.holes() || lip.is_some_and(|l| l.len() != n) {
        return Err("winds: the controls don't match the take or the instrument's holes".into());
    }
    let o = reeds::run_single(&s.model, mouth, tongue, area, lip);
    let radiated = radiate::abeam(&s.radiation, &o.holes, &o.bell);
    let channels = if directions {
        let r = s
            .rooms
            .as_ref()
            .ok_or("winds: the frozen instrument has no room sources")?;
        // W X Y Z V T R S U (docs/rooms/SECOND_ORDER_PLAN.md "The convention"): each pattern
        // symmetric about the bore, so Y Z V T S nought
        let w = radiate::order0(&r.holes, &o.holes, &o.bell);
        let x = radiate::axial(&r.holes, &o.holes, &o.bell);
        let c2 = radiate::order2(&r.holes, &o.holes, &o.bell);
        let u = radiate::order2_u();
        let mut c = Vec::with_capacity(18 * n);
        c.extend_from_slice(&w);
        c.extend_from_slice(&x);
        c.extend(std::iter::repeat_n(0.0, 4 * n));
        c.extend(c2.iter().map(|v| radiate::ORDER2_R * v));
        c.extend(std::iter::repeat_n(0.0, n));
        c.extend(c2.iter().map(|v| u * v));
        c.extend(radiate::bell_channels(&r.bell, &o.bell));
        c
    } else {
        vec![]
    };
    Ok(TakeOut {
        radiated,
        channels,
        mouthpiece: o.mouthpiece,
        reed: o.reed,
    })
}
