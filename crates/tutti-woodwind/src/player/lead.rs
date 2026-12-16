//! `clarinet_player.breath_lead`: how long a note started by the breath alone takes to reach half
//! its level from the breath's start. The frozen table (`player.json` `leads`: the chart's notes
//! at the score's dynamics) first; else the note played from silence on three seeds by the frozen
//! instrument and measured as the Python reference measures it (the median; a note that does not
//! speak on every seed gets the rise time itself), kept for the process.

use super::line::{Ctx, Note, controls};
use crate::spec;
use std::collections::HashMap;
use std::sync::Mutex;
use tutti_numpy::np::{cpow, maximum_filter1d, median, py_round, round_int, uniform_filter1d};

static PLAYED: Mutex<Option<HashMap<String, f64>>> = Mutex::new(None);

/// The seeds a lead is measured on (`breath_lead`'s default).
pub const SEEDS: [u64; 3] = [1, 2, 3];

/// The table's key: `breath_lead`'s cache name.
pub fn key(lead_tag: &str, midi: i64, vel: f64, rise_s: f64) -> String {
    format!("{lead_tag}|{rise_s:.3}|{midi}|{:.2}", py_round(vel, 2))
}

/// `air.hz`.
fn hz(midi: i64) -> f64 {
    440.0 * cpow(2.0, (midi as f64 - 69.0) / 12.0)
}

pub fn breath_lead(cx: &Ctx, midi: i64, vel: f64, rise_s: f64) -> Result<f64, String> {
    let p = cx.p;
    let k = key(&p.player.lead_tag, midi, vel, rise_s);
    if let Some(v) = p.player.leads.get(&k) {
        return Ok(*v);
    }
    if let Some(v) = PLAYED
        .lock()
        .expect("leads")
        .as_ref()
        .and_then(|m| m.get(&k))
    {
        return Ok(*v);
    }
    let v = played(cx, midi, vel, rise_s)?;
    PLAYED
        .lock()
        .expect("leads")
        .get_or_insert_with(HashMap::new)
        .insert(k, v);
    Ok(v)
}

/// The lead played and measured (`breath_lead`'s body).
pub fn played(cx: &Ctx, midi: i64, vel: f64, rise_s: f64) -> Result<f64, String> {
    let p = cx.p;
    let inst = cx.inst.ok_or_else(|| {
        format!("the breath start's lead for {midi} at {vel} is not frozen; give the instrument")
    })?;
    let fs = p.fs;
    let (a, hold) = (0.2, 1.4);
    let mut h = p.player.plain.clone();
    h.breath_rise_s = rise_s;
    h.even = 0.0; // the written dynamic's note, not evened (`UNEVEN`) ...
    h.soft_db = 0.0; // ... nor softened
    h.lip = 0.0; // ... nor lipped
    let mut got = vec![];
    for seed in SEEDS {
        let mut n = Note::new(midi, a, hold, false, vel);
        n.art = "breath".into();
        n.own = vec![("breath_lead_s".into(), 0.0), ("length".into(), 1.0)];
        let perf = controls(p, cx.inst, &[n], &h, seed, 0.6)?;
        let c = &perf.ctl;
        let out = spec::play(
            inst,
            &c.mouth,
            &c.tongue,
            &c.area_rows(),
            false,
            c.lip.as_deref(),
        )?;
        let x: Vec<f64> = out.radiated.iter().map(|v| v.abs()).collect();
        let w = round_int(2.0 * fs / hz(midi)).max((0.002 * fs) as i64) as usize;
        let env = uniform_filter1d(&maximum_filter1d(&x, w), w);
        let i0 = ((a * fs) as usize).min(env.len());
        let i1 = (((a + 1.1) * fs) as usize).min(env.len());
        let seg = &env[i0..i1.max(i0)];
        let top = median(&seg[2 * seg.len() / 3..]);
        if top > 0.0
            && let Some(i) = seg.iter().position(|&v| v >= 0.5 * top)
        {
            got.push(i as f64 / fs);
        }
    }
    Ok(if got.len() == SEEDS.len() {
        py_round(median(&got), 4)
    } else {
        rise_s
    })
}
