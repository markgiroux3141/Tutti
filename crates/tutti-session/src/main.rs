//! `tutti`: the session from the command line (what the tests and the listening scripts use).
//!
//! ```text
//! tutti parts FILE
//! tutti view FILE [--part P] [--knobs JSON]            the window's view, JSON
//! tutti request FILE [--part P] [--knobs JSON] [--notes I..J] [--take]
//!                                                     the player's Request the lowering makes
//!                                                     (--take: with the level's curve and
//!                                                     what the instrument wears)
//! tutti render FILE -o TAKE.wav [--part P] [--knobs JSON] [--notes I..J] [--raw]
//!                    [--channels WXYZ.wav [--order 1]] [--ring-out]
//!                                                     score text to a 48 kHz take, no Python
//! tutti play REQUEST.json --instrument NAME -o TAKE.wav [--raw] [--channels WXYZ.wav
//!            [--order 1]] [--native SOUND.f64]
//!                                                     a given Request (the checks' route; a
//!                                                     wind's: its line, `request`'s output)
//! tutti rehearse FILE [--part P] [--knobs JSON] [--notes I..J] [--write | --save OUT.ly]
//!                    [--before TODAY.wav] [-o REHEARSED.wav] [--report R.json]
//!                                                     try each start from rest of the
//!                                                     notes a few ways and keep the
//!                                                     cleanest (`rehearse`)
//! ```
//!
//! `--knobs`: some of the take's settings as JSON (`{"seed": 2, "landing_degree": 1}`).
//! `--notes I..J`: only the part's notes I to J-1. `--raw`: as the engine radiates it at
//! 48 kHz, not brought to -20 LUFS. `--channels`: the take's sound toward every side as
//! channels W, X, Y, Z (Pa at 1 m, never brought to a loudness; toward the unit vector u in the
//! instrument's frame it is W + u . (X, Y, Z)), and V, T, R, S, U where the body has order-2
//! leans (nine: + Y2(u) . (V, T, R, S, U), docs/rooms/SECOND_ORDER_PLAN.md), for a room
//! (`tutti.rooms.scene`); `--order 1`: the four alone, today's (the order-2 leans dropped).
//! `--ring-out`: the take ends where its last note has rung down (60 dB under the loudest, at
//! most 12 s), not 1.2 s after it: for a room, which answers a ring cut short. A wind
//! (WINDS_RUST_PLAN.md WR4): `request` gives its player's line, `--channels` its two sources'
//! 18 channels (the holes' nine, the bell's nine; second order only), and `play --native`
//! writes the sound at the engine's rate before the resampler (little-endian f64, Pa: the
//! checks' bit-for-bit route, scripts/woodwind/clarinet_session_check.py). The harp
//! (docs/strings/HARP_RUST_PLAN.md HR4): `request` gives the harpist's notes and pedals,
//! `--channels` its nine (second order only). `--root`: the
//! repository (default: where this was built, or `$TUTTI_ROOT`). `rehearse` prints what each
//! start was and became; the score keeps the gestures only with `--write` (its file) or
//! `--save`; `--before` and `-o` are the whole part before and after, for the ear.

use serde_json::Value;
use std::process::ExitCode;
use std::sync::Arc;
use std::sync::atomic::AtomicBool;
use tutti_session::session::merge_knobs;
use tutti_session::{Library, Session, dsp, lower, rehearse, render, take};

fn flag(args: &[String], name: &str) -> Option<String> {
    args.iter()
        .position(|a| a == name)
        .and_then(|i| args.get(i + 1).cloned())
}

fn window(args: &[String]) -> Result<Option<(usize, usize)>, String> {
    let Some(w) = flag(args, "--notes") else {
        return Ok(None);
    };
    let bad = || format!("--notes {w}: I..J");
    let (a, b) = w.split_once("..").ok_or_else(bad)?;
    Ok(Some((
        a.parse().map_err(|_| bad())?,
        b.parse().map_err(|_| bad())?,
    )))
}

fn write_wav(path: &str, a: &take::Audio) -> Result<(), String> {
    std::fs::write(path, dsp::wav_f32(&a.samples, a.fs)).map_err(|e| format!("{path}: {e}"))
}

/// The take's channels as one 4- or 9-channel file (`--channels`).
fn write_channels(path: &str, rows: &[Vec<f32>], fs: u32) -> Result<(), String> {
    if rows.is_empty() {
        return Err("--channels: the instrument's body has no leans".into());
    }
    let rows: Vec<&[f32]> = rows.iter().map(Vec::as_slice).collect();
    std::fs::write(path, dsp::wav_f32_rows(&rows, fs)).map_err(|e| format!("{path}: {e}"))
}

/// `--order 1`: the four channels alone; 2 (the default): all the body's.
fn first_order(args: &[String]) -> Result<bool, String> {
    match flag(args, "--order").as_deref() {
        None | Some("2") => Ok(false),
        Some("1") => Ok(true),
        Some(o) => Err(format!("--order {o}: 1 or 2")),
    }
}

fn run(args: &[String]) -> Result<String, String> {
    let usage =
        "usage: tutti parts|view|request|render|rehearse FILE ... | tutti play REQUEST.json ...";
    let cmd = args.first().ok_or(usage)?.as_str();
    let file = args.get(1).ok_or(usage)?;
    let root = flag(args, "--root")
        .map(Into::into)
        .unwrap_or_else(Library::default_root);
    let lib = Arc::new(Library::new(root)?);
    let raw = args.iter().any(|a| a == "--raw");
    if cmd == "play" {
        let name = flag(args, "--instrument").ok_or("play needs --instrument")?;
        let out = flag(args, "-o").ok_or("play needs -o TAKE.wav")?;
        let text = std::fs::read_to_string(file).map_err(|e| format!("{file}: {e}"))?;
        let v: Value = serde_json::from_str(&text).map_err(|e| format!("{file}: {e}"))?;
        let inst = lib.instrument(&name)?;
        if inst.is_harp() {
            // the harpist's notes, bare or as `request --take` writes it
            let req = v.get("request").cloned().unwrap_or(v);
            let directions = flag(args, "--channels").is_some();
            if directions && flag(args, "--order").as_deref() == Some("1") {
                return Err("the harp's channels are second order (9)".into());
            }
            let (player, engine) = (inst.harp_player()?, inst.harp_engine()?);
            let a = tutti_session::harp::render(&engine, &player, &req, !raw, directions, 0.0)?;
            write_wav(&out, &a)?;
            if let Some(path) = flag(args, "--channels") {
                write_channels(&path, &a.channels, a.fs)?;
            }
            return Ok(format!(
                "{out}: {:.2} s",
                a.samples.len() as f64 / a.fs as f64
            ));
        }
        if inst.is_wind() {
            // the line, bare or as `request --take` writes it
            let req = v.get("request").cloned().unwrap_or(v);
            let directions = flag(args, "--channels").is_some();
            if directions && flag(args, "--order").as_deref() == Some("1") {
                return Err("a wind's channels are its two sources at second order".into());
            }
            let (player, spec) = (inst.wind_player()?, inst.wind_spec()?);
            if let Some(path) = flag(args, "--native") {
                let rows = tutti_session::wind::radiate(&player, &spec, &req, false)?;
                let bytes: Vec<u8> = rows[0].iter().flat_map(|v| v.to_le_bytes()).collect();
                std::fs::write(&path, bytes).map_err(|e| format!("{path}: {e}"))?;
            }
            let a = tutti_session::wind::render(&player, &spec, &req, !raw, directions)?;
            write_wav(&out, &a)?;
            if let Some(path) = flag(args, "--channels") {
                write_channels(&path, &a.channels, a.fs)?;
            }
            return Ok(format!(
                "{out}: {:.2} s",
                a.samples.len() as f64 / a.fs as f64
            ));
        }
        // a bare Request, or `request --take`'s: the request with its level curve and wear
        let (req, dynamic, wear) = if v.get("request").is_some() {
            let d: Option<lower::Dynamic> = serde_json::from_value(v["dynamic"].clone())
                .map_err(|e| format!("{file}: dynamic: {e}"))?;
            let w: lower::Wear = match v.get("wear") {
                Some(w) => {
                    serde_json::from_value(w.clone()).map_err(|e| format!("{file}: wear: {e}"))?
                }
                None => lower::Wear::default(),
            };
            (v["request"].clone(), d, w)
        } else {
            (v, None, lower::Wear::default())
        };
        let mut spec = (*inst.spec()?).clone();
        if first_order(args)? {
            spec.body.leans2.clear();
        }
        let a = take::render(
            &inst.profile,
            &spec,
            &req,
            dynamic.as_ref(),
            &wear,
            !raw,
            flag(args, "--channels").is_some(),
        )?;
        write_wav(&out, &a)?;
        if let Some(path) = flag(args, "--channels") {
            write_channels(&path, &a.channels, a.fs)?;
        }
        return Ok(format!(
            "{out}: {:.2} s",
            a.samples.len() as f64 / a.fs as f64
        ));
    }
    let mut s = Session::open(lib, file)?;
    if let Some(k) = flag(args, "--knobs") {
        let patch: Value = serde_json::from_str(&k).map_err(|e| format!("--knobs: {e}"))?;
        s.set_knobs(merge_knobs(&s.knobs, &patch)?);
    }
    let part = flag(args, "--part");
    let json = |v: &dyn erased::Json| v.json();
    match cmd {
        "parts" => json(&s.parts()),
        "view" => json(&s.view(part.as_deref())?),
        "request" | "render" => {
            let id = match part {
                Some(p) => p,
                None => s
                    .parts()
                    .first()
                    .map(|p| p.id.clone())
                    .ok_or("the score has no part with music")?,
            };
            let p = s.plan(&id)?;
            if cmd == "request" {
                let low = render::lowered(&p.planned, &p.instrument, window(args)?, &p.opts)?;
                return Ok(if args.iter().any(|a| a == "--take") {
                    low.content().to_string()
                } else {
                    low.request.to_string()
                });
            }
            let out = flag(args, "-o").ok_or("render needs -o TAKE.wav")?;
            let cache = render::TakeCache::new(None);
            let mut opts = p.opts.clone();
            opts.ring_out = args.iter().any(|a| a == "--ring-out");
            opts.first_order = first_order(args)?;
            let t = render::render(
                &p.planned,
                &p.instrument,
                window(args)?,
                &opts,
                &cache,
                &|_| {},
                &AtomicBool::new(false),
                flag(args, "--channels").is_some(),
            )?;
            std::fs::write(&out, dsp::wav_f32(&t.samples, t.fs))
                .map_err(|e| format!("{out}: {e}"))?;
            if let Some(path) = flag(args, "--channels") {
                write_channels(&path, &render::channels(&t, &cache)?, t.fs)?;
            }
            let mut msg = format!(
                "{out}: {:.2} s of {} in {} piece{}, {:.1} s to compute",
                t.seconds,
                p.instrument.name,
                t.pieces.len(),
                if t.pieces.len() == 1 { "" } else { "s" },
                t.cost_s
            );
            // where the take's first sample is in the score's own time (parts played apart
            // are laid together by it)
            if let Some(first) = p.planned.times_s.first() {
                msg.push_str(&format!(
                    "\n  the take starts {:.6} s into the score",
                    first.0 + t.origin_s
                ));
            }
            for x in &t.pieces {
                msg.push_str(&format!(
                    "\n  notes {}..{}: {:.2} s of music{}",
                    x.first,
                    x.last,
                    x.music_s,
                    match x.rung_through {
                        0 => String::new(),
                        1 => ", played through 1 rest the sound rings across".into(),
                        k => format!(", played through {k} rests the sound rings across"),
                    }
                ));
            }
            match t.ring_out_s {
                Some(r) if r.is_finite() => {
                    msg.push_str(&format!("\n  the last note rings {r:.2} s"));
                }
                Some(_) => msg.push_str(&format!(
                    "\n  the last note still rings after {:.0} s: faded there",
                    lower::RING_OUT_MAX_S
                )),
                None => {}
            }
            for u in &t.unheard {
                msg.push_str(&format!("\n  not played yet: {u}"));
            }
            for (i, at) in &t.skipped {
                msg.push_str(&format!(
                    "\n  NOT PLAYED: note {i} ({at}): the player has no place for it"
                ));
            }
            Ok(msg)
        }
        "rehearse" => {
            let id = match part {
                Some(p) => p,
                None => s
                    .parts()
                    .first()
                    .map(|p| p.id.clone())
                    .ok_or("the score has no part with music")?,
            };
            let cache = render::TakeCache::new(None);
            let (cancel, jobs) = (AtomicBool::new(false), render::jobs());
            let whole = |s: &Session, path: &str| -> Result<(), String> {
                let p = s.plan(&id)?;
                let t = render::render(
                    &p.planned,
                    &p.instrument,
                    None,
                    &p.opts,
                    &cache,
                    &|_| {},
                    &cancel,
                    false,
                )?;
                std::fs::write(path, dsp::wav_f32(&t.samples, t.fs))
                    .map_err(|e| format!("{path}: {e}"))
            };
            if let Some(path) = flag(args, "--before") {
                whole(&s, &path)?;
            }
            let p = s.plan(&id)?;
            let set = s.lib.rehearsal(&p.instrument.family)?;
            let (mut report, pins) = rehearse::rehearse(
                &p.planned,
                &p.instrument,
                &set,
                window(args)?,
                &p.opts,
                &cache,
                &|_| {},
                &cancel,
                jobs,
            )?;
            if !pins.is_empty() {
                s.pin(&id, &pins)?;
            }
            let p = s.plan(&id)?;
            rehearse::verify(
                &mut report,
                &p.planned,
                &p.instrument,
                &set,
                &p.opts,
                &cache,
                &|_| {},
                &cancel,
                jobs,
            )?;
            let mut msg = rehearse::table(&report);
            if let Some(path) = flag(args, "--report") {
                let text = serde_json::to_string_pretty(&report).map_err(|e| e.to_string())?;
                std::fs::write(&path, text).map_err(|e| format!("{path}: {e}"))?;
            }
            if let Some(path) = flag(args, "-o") {
                whole(&s, &path)?;
            }
            let save = flag(args, "--save");
            if save.is_some() || args.iter().any(|a| a == "--write") {
                let path = s.save(save.map(Into::into))?;
                msg.push_str(&format!("\n  written: {}", path.display()));
            } else if !pins.is_empty() {
                msg.push_str("\n  the score is as it was (--write keeps the gestures)");
            }
            Ok(msg)
        }
        _ => Err(usage.into()),
    }
}

/// Anything serde can write, as JSON text.
mod erased {
    pub trait Json {
        fn json(&self) -> Result<String, String>;
    }
    impl<T: serde::Serialize> Json for T {
        fn json(&self) -> Result<String, String> {
            serde_json::to_string(self).map_err(|e| e.to_string())
        }
    }
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    match run(&args) {
        Ok(out) => {
            println!("{out}");
            ExitCode::SUCCESS
        }
        Err(e) => {
            eprintln!("tutti: {e}");
            ExitCode::FAILURE
        }
    }
}
