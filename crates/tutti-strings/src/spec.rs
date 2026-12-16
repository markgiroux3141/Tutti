//! An instrument as data (docs/strings/STRINGS_RUST_PLAN.md SR4): [`InstrumentSpec`], frozen by
//! `tutti/strings/spec.py` into `config/strings/<instrument>/instrument.json` from the instrument's
//! Python module, and [`build`], which makes the engine's [`Model`] from it and a [`Take`]'s options
//! (as `<instrument>.simulate` does from its arguments): the strings' grids (and their vertical
//! twins, and the torsion's), the body's exact step with its mute and vertical answer, the bow
//! the take asks for with its thermal kernel at the take's bowing speed, the plucking finger, the
//! struck stick and the fingerboard where the articulation needs them. The four instruments differ
//! only in their specs.

use std::collections::BTreeMap;

use serde::Deserialize;

use crate::board::Board;
use crate::body::Body;
use crate::bow::{BowModel, HairWaves, Hand, Stick};
use crate::engine::{Controls, Model};
use crate::finger::FingerSpec;
use crate::friction::{Friction, Law, Thermal};
use crate::grid::{self, Grids, StringGrid, StringSpec};
use crate::modal::{BodySpec, Mute};
use crate::pad::{Pad, Stretch, Touch};
use crate::pluck::Pluck;
use crate::strike::{StrikeModel, Striker};

/// A string as `fd.build`'s arguments.
#[derive(Deserialize, Clone, Debug)]
pub struct StringEntry {
    #[serde(flatten)]
    pub spec: StringSpec,
    pub h_scale: f64,
}

/// A bow (`engine.BowModel`) without its thermal kernel, which the table gives by speed.
#[derive(Deserialize, Clone, Debug)]
pub struct BowKind {
    pub width: f64,
    pub max_points: usize,
    /// None: rigid hair
    pub hair_k: Option<f64>,
    pub thermal: bool,
    /// the thermal law (with the instrument's friction)
    pub law: Option<Law>,
    pub rosin_slip_v: f64,
    pub rosin_slip_exp: f64,
    pub rosin_slip_cap: f64,
    pub hair_waves: Option<HairWaves>,
    /// None: inf
    pub flight_cool: Option<f64>,
}

/// The instrument's bows: its own, and each kind a take may ask for (None: the point bow).
#[derive(Deserialize, Clone, Debug)]
pub struct Bows {
    pub default: String,
    pub kinds: BTreeMap<String, Option<BowKind>>,
}

/// The contact's thermal kernel by bow speed (`thermal.kernel`, frozen): its lags' poles, and per
/// speed (cm/s) their residues and the steady temperature per unit mu |dv| (K s / m).
#[derive(Deserialize, Clone, Debug)]
pub struct ThermalTable {
    pub poles: Vec<f64>,
    pub speeds_cm: Vec<u32>,
    pub residues: Vec<Vec<f64>>,
    pub k_per: Vec<f64>,
}

/// The plucking finger (`engine.Pluck`).
#[derive(Deserialize, Clone, Debug)]
pub struct PluckSpec {
    pub k: f64,
    pub r: f64,
    pub width: f64,
    pub slip_s: f64,
    pub angle: f64,
    pub snap: f64,
}

/// The fingerboard (`engine.Board`); the strings' lengths are the grids'.
#[derive(Deserialize, Clone, Debug)]
pub struct BoardSpec {
    pub end: f64,
    pub end_height: Vec<f64>,
    pub nut_height: Vec<f64>,
    pub k: f64,
    pub r: f64,
}

/// What an articulation needs of the engine: the body's own vertical answer, the second
/// polarization's coupling (None: one polarization), the fingerboard.
#[derive(Deserialize, Clone, Debug)]
pub struct Setup {
    pub body_vertical: bool,
    pub c: Option<f64>,
    pub board: bool,
}

/// The stopping finger as a body (`tutti/strings/violin/pad.py`, docs/strings/FINGER_PLAN.md):
/// the fingertip (with where the board's line ends on each string), how the player's press tracks
/// are read as its force, and the strings' stretch.
#[derive(Deserialize, Clone, Debug)]
pub struct PadSpec {
    pub tip: Pad,
    pub touch: Touch,
    /// per string (E A, the tension's largest rise on its grid); None: the strings keep their
    /// tension
    pub stretch: Option<Vec<(f64, f64)>>,
    /// the stretching strings' grids: `fd.build`'s `h_scale`, the room for the tension to rise
    pub room: f64,
}

/// The mute's clip; its mass is the take's.
#[derive(Deserialize, Clone, Debug)]
pub struct MuteSpec {
    pub mass_kg: f64,
    pub f_hz: Option<f64>,
    pub q: f64,
}

#[derive(Deserialize, Clone, Debug)]
pub struct InstrumentSpec {
    pub name: String,
    /// the engine's rate (FS_SIM)
    pub fs: f64,
    pub strings: Vec<StringEntry>,
    pub torsion: Option<Vec<StringEntry>>,
    pub torsion_on: bool,
    /// the body with its vertical answer (dropped when a take doesn't need it)
    pub body: BodySpec,
    pub mute: MuteSpec,
    pub friction: Friction,
    /// col legno tratto's (the ribbon, the whole take)
    pub tratto_friction: Friction,
    pub fingers: Vec<FingerSpec>,
    /// the stopping finger as a body (None: `fingers` on the press tracks, the clamp alone)
    #[serde(default)]
    pub pad: Option<PadSpec>,
    pub bow_width: f64,
    pub bow: Bows,
    /// the kernel's speed when a take's bow doesn't move
    pub speed_when_still: f64,
    pub thermal: Option<ThermalTable>,
    pub pluck: PluckSpec,
    pub stick: Option<Stick>,
    pub hand: Option<Hand>,
    pub strike: Option<Striker>,
    pub board: Option<BoardSpec>,
    /// the ordinary takes' second polarization (None: one)
    pub vertical_c: Option<f64>,
    /// the set-ups of a struck take (col legno battuto) and a snapped one (snap pizzicato)
    pub struck: Option<Setup>,
    pub snap: Option<Setup>,
    /// the radiated sound's output stage: second-order sections (b0 b1 b2 a0 a1 a2)
    pub output: Vec<[f64; 6]>,
}

/// A take's options (`<instrument>.simulate`'s arguments) and its sparse controls.
#[derive(Deserialize, Clone, Debug, Default)]
#[serde(default)]
pub struct Take {
    /// None: the instrument's
    pub torsion: Option<bool>,
    pub bow: Option<String>,
    /// the mute's mass (0: none)
    pub mute_kg: f64,
    pub tratto: bool,
    /// (sample, string, distance from the bridge m, speed m/s): struck sticks
    pub strikes: Vec<(usize, usize, f64, f64)>,
    /// (sample, string, factor): the state-scaling study
    pub scales: Vec<(usize, usize, f64)>,
    pub probes: Vec<usize>,
    /// the sound's channels beside it (the body's leans; docs/strings/
    /// VIOLIN_DIRECTIVITY_PLAN.md): W, X, Y, Z, and V, T, R, S, U where the body has order-2
    /// leans (docs/rooms/SECOND_ORDER_PLAN.md SO3); false, the sound toward u0 only, as before
    pub directions: bool,
    /// with `directions`, the four channels alone: the body's order-2 leans dropped, today's
    /// W, X, Y, Z to the bit
    pub first_order: bool,
}

impl InstrumentSpec {
    /// The pad as a take plays it. None (the clamp plays) with torsion (not built), and in a
    /// take whose struck or snapped notes put the vertical polarization on the body: the
    /// fingertip's landing would knock through it (4-180 N on the board by instrument: the
    /// landing needs the arm's inertia first, docs/strings/FINGER_PLAN.md "Status").
    pub fn pad_for(&self, t: &Take, ctl: &Controls) -> Option<&PadSpec> {
        if t.torsion.unwrap_or(self.torsion_on) {
            return None;
        }
        let struck = !t.strikes.is_empty();
        let snapped = ctl.pluck_angle.iter().any(|&a| a != 0.0);
        let own = [(struck, &self.struck), (snapped, &self.snap)]
            .into_iter()
            .any(|(on, st)| on && st.as_ref().is_some_and(|s| s.c.is_some()));
        if own { None } else { self.pad.as_ref() }
    }

    pub fn check(&self) -> Result<(), String> {
        let nh = self.strings.len();
        if nh == 0 || self.fingers.len() != nh {
            return Err(format!(
                "{}: the strings and their fingers differ",
                self.name
            ));
        }
        if let Some(t) = &self.torsion
            && t.len() != nh
        {
            return Err(format!("{}: the torsion's strings differ", self.name));
        }
        if let Some(t) = &self.thermal {
            let m = t.poles.len();
            if t.residues.len() != t.speeds_cm.len()
                || t.k_per.len() != t.speeds_cm.len()
                || t.residues.iter().any(|r| r.len() != m)
            {
                return Err(format!("{}: the kernel table's parts differ", self.name));
            }
        }
        if self.fs.is_nan() || self.fs <= 0.0 {
            return Err(format!("{}: a rate <= 0", self.name));
        }
        if let Some(p) = &self.pad {
            p.tip.check(nh)?;
            p.touch.check(nh)?;
            if p.stretch.as_ref().is_some_and(|st| st.len() != nh) {
                return Err(format!("{}: the stretch's strings differ", self.name));
            }
        }
        self.body.check()
    }
}

/// `<instrument>.bowing_speed`: the median |speed| while the bow moves (> 2 cm/s), numpy's median
/// (the two middle values' mean); `still` if it never does.
pub fn bowing_speed(bow_v: &[f64], still: f64) -> f64 {
    let mut v: Vec<f64> = bow_v
        .iter()
        .map(|x| x.abs())
        .filter(|&x| x > 0.02)
        .collect();
    if v.is_empty() {
        return still;
    }
    v.sort_by(f64::total_cmp);
    let m = v.len();
    if m % 2 == 1 {
        v[m / 2]
    } else {
        (v[m / 2 - 1] + v[m / 2]) / 2.0
    }
}

/// Python's `round(x, 2)`: the decimal nearest, ties to even (Rust's formatting rounds the exact
/// binary value the same way).
pub fn round2(x: f64) -> f64 {
    format!("{x:.2}").parse().expect("a formatted float parses")
}

/// The thermal kernel at the take's speed: `bow_model`'s `max(round(v, 2), 0.02)`, then the lags'
/// exact step (`thermal.Kernel.step`).
fn thermal(t: &ThermalTable, speed: f64, k: f64, law: &Law) -> Result<Thermal, String> {
    let v = round2(speed);
    let v = if 0.02 > v { 0.02 } else { v };
    let cm = (v * 100.0).round() as u32;
    let i = t.speeds_cm.iter().position(|&c| c == cm).ok_or_else(|| {
        format!(
            "the take's bowing speed {v} m/s is past the frozen kernel table (freeze a wider one)"
        )
    })?;
    let e: Vec<f64> = t.poles.iter().map(|p| (-p * k).exp()).collect();
    let w = t.residues[i]
        .iter()
        .zip(&e)
        .zip(&t.poles)
        .map(|((r, e), p)| r * (1.0 - e) / p)
        .collect();
    Ok(Thermal {
        e,
        w,
        k_per: t.k_per[i],
        law: law.clone(),
    })
}

/// The bodies' exact steps last built (SR5): the eig is 0.4-1.2 s on the cello's and the bass's
/// bodies, a note's loop about as long. Keyed on the body as a take builds it (its vertical
/// answer and mute included) and the step's length; the oldest goes first.
#[derive(Debug)]
pub struct StepCache {
    kept: usize,
    entries: Vec<(String, Body)>,
}

impl StepCache {
    pub const fn new(kept: usize) -> Self {
        Self {
            kept,
            entries: Vec::new(),
        }
    }

    /// The key of a body's step: the spec's `Debug` form (each float its shortest round trip, so
    /// different bodies differ; the key lives only as long as the process) and the step's bits.
    pub fn key(bs: &BodySpec, k: f64) -> String {
        format!("{bs:?}|{:016x}", k.to_bits())
    }

    /// The step kept under `key`, made the newest.
    pub fn get(&mut self, key: &str) -> Option<Body> {
        let i = self.entries.iter().position(|(k, _)| k == key)?;
        let e = self.entries.remove(i);
        let b = e.1.clone();
        self.entries.push(e);
        Some(b)
    }

    pub fn insert(&mut self, key: String, body: Body) {
        self.entries.retain(|(k, _)| *k != key);
        self.entries.push((key, body));
        while self.entries.len() > self.kept {
            self.entries.remove(0);
        }
    }

    pub fn len(&self) -> usize {
        self.entries.len()
    }

    pub fn is_empty(&self) -> bool {
        self.entries.is_empty()
    }
}

/// A step built elsewhere for the take's body `bs`: refused unless it has the body's states and,
/// exactly when the take drives it, the vertical answer.
pub fn prebuilt(body: Body, bs: &BodySpec) -> Result<Body, String> {
    body.check()?;
    let dim = bs.state_space().dim;
    if body.modes() != dim {
        return Err(format!(
            "the prebuilt body step has {} states, the take's body {dim}",
            body.modes()
        ));
    }
    if body.vertical.is_some() != bs.vertical.is_some() {
        return Err(format!(
            "the prebuilt body step {} the vertical answer the take's body {}",
            if body.vertical.is_some() {
                "has"
            } else {
                "lacks"
            },
            if bs.vertical.is_some() {
                "needs"
            } else {
                "doesn't drive"
            },
        ));
    }
    let want = match (bs.leans.is_empty(), bs.leans2.is_empty()) {
        (true, _) => 0,
        (false, true) => 4,
        (false, false) => 9,
    };
    if body.channels() != want {
        return Err(format!(
            "the prebuilt body step has {} channels, the take {want}",
            body.channels()
        ));
    }
    Ok(body)
}

/// The engine's model for a take of the instrument (`<instrument>.simulate`'s setup).
pub fn build(s: &InstrumentSpec, t: &Take, ctl: &Controls) -> Result<Model, String> {
    build_with(s, t, ctl, &mut |bs, k| bs.step(k))
}

/// [`build`] with the body's step from `step` (the take's body spec, the step's length): a cache,
/// or a step built elsewhere (Python's numpy step, for renders bit for bit with today's).
pub fn build_with(
    s: &InstrumentSpec,
    t: &Take,
    ctl: &Controls,
    step: &mut dyn FnMut(&BodySpec, f64) -> Result<Body, String>,
) -> Result<Model, String> {
    let n = ctl.bow_v.len();
    let nh = s.strings.len();
    let k = 1.0 / s.fs;
    let per = |len: usize| if n == 0 { 0 } else { len / n };
    let (nf, nr, npk) = (
        per(ctl.finger_string.len()),
        per(ctl.rosin.len()),
        per(ctl.pluck_string.len()),
    );
    // the articulation's set-up
    let struck = !t.strikes.is_empty();
    let snapped = ctl.pluck_angle.iter().any(|&a| a != 0.0);
    let active: Vec<&Setup> = [(struck, &s.struck), (snapped, &s.snap)]
        .into_iter()
        .filter_map(|(on, st)| if on { st.as_ref() } else { None })
        .collect();
    let (c, body_vertical, board) = if active.is_empty() {
        (s.vertical_c, false, false)
    } else {
        (
            active.iter().find_map(|a| a.c),
            active.iter().any(|a| a.body_vertical),
            active.iter().any(|a| a.board),
        )
    };
    // the pad works on the vertical polarization, private to it (c = 0)
    let pad = s.pad_for(t, ctl);
    let c = if pad.is_some() { Some(0.0) } else { c };
    // the strings (with room for the tension to rise where they stretch), their vertical twins,
    // the torsion
    let room = pad.and_then(|p| p.stretch.as_ref().map(|_| p.room));
    let built: Vec<StringGrid> = s
        .strings
        .iter()
        .map(|e| grid::build(&e.spec, s.fs, room.unwrap_or(e.h_scale)))
        .collect();
    let mut refs: Vec<&StringGrid> = built.iter().collect();
    if c.is_some() {
        refs.extend(built.iter());
    }
    let t_h = refs.iter().map(|g| g.tension_n / g.h).collect();
    let strings = Grids::stack(&refs);
    let torsion = if t.torsion.unwrap_or(s.torsion_on) {
        let ts = s
            .torsion
            .as_ref()
            .ok_or_else(|| format!("{}: no torsion", s.name))?;
        let tb: Vec<StringGrid> = ts
            .iter()
            .map(|e| grid::build(&e.spec, s.fs, e.h_scale))
            .collect();
        Some(Grids::stack(&tb.iter().collect::<Vec<_>>()))
    } else {
        None
    };
    // the body, its vertical answer where the articulation drives it, the take's mute, its
    // channels where the take asks for them
    let mut bs: BodySpec = s.body.clone();
    if !body_vertical {
        bs.vertical = None;
    }
    if !t.directions {
        bs.leans.clear();
        bs.leans2.clear();
    } else if t.first_order {
        bs.leans2.clear();
    }
    if t.directions && bs.leans.is_empty() {
        return Err(format!(
            "{}: the take asks for directions, the body has no leans",
            s.name
        ));
    }
    bs.mute = (t.mute_kg > 0.0).then_some(Mute {
        mass_kg: t.mute_kg,
        f_hz: s.mute.f_hz,
        q: s.mute.q,
    });
    bs.check()?;
    let body = step(&bs, k)?;
    // the bow
    let (friction, kind) = if t.tratto {
        (s.tratto_friction, "ribbon")
    } else {
        (s.friction, t.bow.as_deref().unwrap_or(&s.bow.default))
    };
    let bow = match s.bow.kinds.get(kind) {
        None => return Err(format!("{}: no bow {kind:?}", s.name)),
        Some(None) => None,
        Some(Some(b)) => {
            let thermal = if b.thermal {
                let table = s
                    .thermal
                    .as_ref()
                    .ok_or_else(|| format!("{}: no kernel table", s.name))?;
                let law = b
                    .law
                    .as_ref()
                    .ok_or_else(|| format!("{}: a thermal bow without its law", s.name))?;
                let v = bowing_speed(ctl.bow_v, s.speed_when_still);
                Some(thermal(table, v, k, law)?)
            } else {
                None
            };
            Some(BowModel {
                width: b.width,
                max_points: b.max_points,
                hair_k: b.hair_k,
                thermal,
                rosin_slip_v: b.rosin_slip_v,
                rosin_slip_exp: b.rosin_slip_exp,
                rosin_slip_cap: b.rosin_slip_cap,
                hair_waves: b.hair_waves.clone(),
                flight_cool: b.flight_cool,
            })
        }
    };
    let p = &s.pluck;
    let slip_n = ((p.slip_s * s.fs).round_ties_even() as usize).max(1);
    let pluck = (npk > 0).then(|| Pluck {
        k: p.k,
        r: p.r,
        width: p.width,
        slip_n,
        snap_n: ((p.snap * slip_n as f64).round_ties_even() as usize).max(1),
        cos_a: p.angle.cos(),
        sin_a: p.angle.sin(),
    });
    let strike = if struck {
        let striker = s
            .strike
            .clone()
            .ok_or_else(|| format!("{}: struck sticks need a strike", s.name))?;
        Some(StrikeModel {
            fs: s.fs,
            striker,
            events: t.strikes.clone(),
        })
    } else {
        None
    };
    let board = if board {
        let b = s
            .board
            .as_ref()
            .ok_or_else(|| format!("{}: no fingerboard", s.name))?;
        Some(Board {
            end: b.end,
            end_height: b.end_height.clone(),
            nut_height: b.nut_height.clone(),
            k: b.k,
            r: b.r,
            length: built.iter().map(|g| g.length_m).collect(),
        })
    } else {
        None
    };
    Ok(Model {
        k,
        nh,
        vertical: c,
        strings,
        torsion,
        t_h,
        body,
        friction,
        fingers: s.fingers.clone(),
        bow_width: s.bow_width,
        bow,
        pluck,
        stick: s.stick.clone(),
        bounce: None,
        hand: s.hand.clone(),
        strike,
        board,
        pad: pad.map(|p| p.tip.clone()),
        stretch: pad.and_then(|p| p.stretch.as_ref()).map(|st| Stretch {
            ea: st.iter().map(|e| e.0).collect(),
            cap: st.iter().map(|e| e.1).collect(),
            length: built.iter().map(|g| g.length_m).collect(),
        }),
        probes: t.probes.clone(),
        scales: t.scales.clone(),
        nf,
        nr,
        npk,
    })
}

/// The output stage on the radiated sound: scipy's `sosfilt` (transposed direct form II, its
/// order of operations), from rest.
pub fn output_stage(sos: &[[f64; 6]], x: &mut [f64]) {
    let mut zi = vec![[0.0f64; 2]; sos.len()];
    for v in x.iter_mut() {
        let mut cur = *v;
        for (s, z) in sos.iter().zip(zi.iter_mut()) {
            let new = s[0] * cur + z[0];
            z[0] = s[1] * cur - s[4] * new + z[1];
            z[1] = s[2] * cur - s[5] * new;
            cur = new;
        }
        *v = cur;
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn round2_is_pythons() {
        // Python: round(0.125, 2) 0.12, round(0.375, 2) 0.38, round(0.675, 2) 0.68 (0.675 is
        // 0.67500000000000004441 in binary), round(0.285, 2) 0.28 (0.28499999999999997558)
        for (x, want) in [(0.125, 0.12), (0.375, 0.38), (0.675, 0.68), (0.285, 0.28)] {
            assert_eq!(round2(x), want, "{x}");
        }
    }

    fn body(mute: Option<f64>, vertical: bool) -> BodySpec {
        use crate::modal::{Mode, Vertical};
        BodySpec {
            modes: vec![
                Mode {
                    name: "a".into(),
                    f_hz: 280.0,
                    q: 15.0,
                    mass_kg: 0.08,
                    area_m2: 4e-3,
                },
                Mode {
                    name: "b".into(),
                    f_hz: 540.0,
                    q: 25.0,
                    mass_kg: 0.12,
                    area_m2: 3e-3,
                },
            ],
            bridge: None,
            vertical: vertical.then(|| Vertical {
                gains: vec![0.5, 1.2],
                bounce_kg: 2e-3,
                bounce_hz: 4800.0,
                bounce_q: 20.0,
            }),
            mute: mute.map(|m| Mute {
                mass_kg: m,
                f_hz: Some(2800.0),
                q: 6.0,
            }),
            distance_m: 1.0,
            leans: Vec::new(),
            leans2: Vec::new(),
        }
    }

    #[test]
    fn the_step_cache_keys_the_whole_body_and_drops_the_oldest() {
        let k = 1.0 / 96_000.0;
        let plain = body(None, false);
        let keys = [
            StepCache::key(&plain, k),
            StepCache::key(&body(Some(2e-3), false), k),
            StepCache::key(&body(Some(2.000_000_000_000_001e-3), false), k),
            StepCache::key(&body(None, true), k),
            StepCache::key(&plain, 1.0 / 48_000.0),
        ];
        for (i, a) in keys.iter().enumerate() {
            for b in &keys[i + 1..] {
                assert_ne!(a, b);
            }
        }
        assert_eq!(keys[0], StepCache::key(&plain.clone(), k));
        let step = plain.step(k).expect("step");
        let mut c = StepCache::new(2);
        assert!(c.get(&keys[0]).is_none());
        c.insert(keys[0].clone(), step.clone());
        c.insert(keys[1].clone(), step.clone());
        let got = c.get(&keys[0]).expect("kept");
        assert_eq!(got.lam_re, step.lam_re);
        c.insert(keys[2].clone(), step.clone()); // drops keys[1], the oldest since the get
        assert_eq!(c.len(), 2);
        assert!(c.get(&keys[1]).is_none());
        assert!(c.get(&keys[0]).is_some() && c.get(&keys[2]).is_some());
    }

    #[test]
    fn a_prebuilt_step_must_be_the_takes_body() {
        let k = 1.0 / 96_000.0;
        let (plain, vert, muted) = (body(None, false), body(None, true), body(Some(2e-3), false));
        assert!(prebuilt(plain.step(k).unwrap(), &plain).is_ok());
        assert!(prebuilt(vert.step(k).unwrap(), &vert).is_ok());
        let e = prebuilt(plain.step(k).unwrap(), &muted).unwrap_err();
        assert!(e.contains("states"), "{e}");
        // the vertical answer adds two states: the same count, the answer missing
        let e = prebuilt(muted.step(k).unwrap(), &vert).unwrap_err();
        assert!(e.contains("vertical"), "{e}");
    }

    #[test]
    fn bowing_speed_is_numpys_median() {
        assert_eq!(bowing_speed(&[0.0, 0.01], 0.34), 0.34);
        assert_eq!(bowing_speed(&[-0.3, 0.1, 0.2, 0.01], 0.0), 0.2);
        assert_eq!(bowing_speed(&[-0.3, 0.1, 0.2, 0.4], 0.0), (0.2 + 0.3) / 2.0);
    }
}
