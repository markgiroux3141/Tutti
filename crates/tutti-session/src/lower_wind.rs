//! The lowering of a wind's part (docs/woodwind/WINDS_RUST_PLAN.md WR4,
//! docs/woodwind/WR4_HANDOFF.md): a planned part to the wind player's line, a list of
//! `tutti_woodwind::player::Note` (`clarinet_player.Note`: concert MIDI, onset and written length
//! in the take's seconds, slurred from the note before, velocity on the player's own scale, its
//! marks by name, the dynamic inside it as `shape`).
//!
//! What is read, and how:
//!
//! - the notes' seconds, the planners' (the timing is the only planner a wind shares);
//! - slurs to `slurred`; dots under a slur (or `portato`) to the tongued slur `leg`
//!   (`clarinet_player`: joined to the note before, the tongue dabbing the reed);
//! - the level at each onset as the velocity, on the style's scale (the clarinet's: pp 0, p
//!   0.12, mf 0.25, f 0.6, ff 0.85, `loudness.PLAYERS_KPA`); where the level moves inside a note
//!   (a hairpin, a level point) its points as the note's `shape`;
//! - the written marks to the player's: staccato `stacc`, staccatissimo `stmo`, tenuto `ten`,
//!   accent and marcato `acc`, a sforzando (sfz, sf, fz, rfz) `sfz`, a forte-piano (fp, sfp) `fp`
//!   played from the style's forte, a trill `tr` / `trN` (N semitones to the fill's trill note);
//! - the woodwinds' terms: `tongue` (breath, leg, flz), `release` (taper);
//! - the style's `unmarked`: a tongued note with no length mark and not joined to the next is
//!   played with it (the clarinet's style: K. 622's `nonleg`; the user, 2026-12-15);
//! - grace notes on the beat, as K. 622 plays them: each the note's `grace_s` (the style's) long
//!   from the main note's beat, slurred into it, the main note starting after them (the user,
//!   2026-12-15).
//!
//! What a take doesn't play is named under it (as the strings' lowering does), never silently
//! lost; a note the player has no fingering for is left out and named as not played.

use crate::lower::{LEAD_S, LEVEL_EDGE_Q, Lowered, Opts, TAIL_S, Wear, level_at};
use serde_json::{Value, json};
use std::collections::BTreeMap;
use tutti_plan::service::PlannedPart;
use tutti_score::fill::{INote, Provenance};
use tutti_woodwind::player::PlayerSpec;

/// The vocabulary terms a wind's render hears today.
pub const LOWERED: &[&str] = &[
    // the level: at each onset and, where it moves inside a note, through it
    "dyn",
    "hairpin",
    "level",
    // the notes' seconds, pinned or from the printed tempo
    "on_s",
    "end_s",
    "tempo_bpm",
    // grace notes on the beat, a trill's upper note
    "grace_s",
    "trill_aux",
    // the woodwinds' own
    "tongue",
    "release",
];

/// The written marks a wind's render hears today.
pub const LOWERED_MARKS: &[&str] = &[
    "slur",
    "staccato",
    "staccatissimo",
    "tenuto",
    "accent",
    "marcato",
    "portato",
    "trill",
    "trillflat",
    "trillsharp",
    "trillnatural",
    "grace",
    "acciaccatura",
    "appoggiatura",
];

/// The written marks the format reads that a wind's take doesn't play yet.
const UNPLAYED_MARKS: &[&str] = &[
    "fermata",
    "glissando",
    "prall",
    "mordent",
    "turn",
    "breathe",
    "arpeggio",
    "espressivo",
    "flageolet",
    "stopped",
];

/// The habits a take is played with (`player.json`'s `plain`: the performances').
pub const HABITS: &str = "plain";

/// A sforzando's dynamics, read as the player's `sfz`; a forte-piano's as its `fp`.
const SFZ: &[&str] = &["sfz", "sf", "fz", "rfz"];
const FP: &[&str] = &["fp", "sfp"];

/// The player's marks that set a note's length: an unmarked note has none of them.
const LENGTH_MARKS: &[&str] = &["stacc", "stmo", "ten", "leg", "nonleg", "taper"];

fn word<'a>(n: &'a INote, key: &str) -> Option<&'a str> {
    n.fields.get(key).and_then(|r| r.value.as_str())
}

fn grace(n: &INote) -> bool {
    ["grace", "acciaccatura", "appoggiatura"]
        .iter()
        .any(|g| n.marks.iter().any(|m| m == g))
}

fn has_dyn(n: &INote, words: &[&str]) -> bool {
    n.marks
        .iter()
        .filter_map(|m| m.strip_prefix("dyn:"))
        .any(|d| words.contains(&d))
}

/// Lower the notes `first..last` of a wind's planned part (None: all of it) to a take that starts
/// `LEAD_S` before the first of them and ends `TAIL_S` after the last: the request is the
/// player's line (`{"line", "habits", "seed", "tail_s"}`, `wind::Request`).
pub fn lower(
    p: &PlannedPart,
    window: Option<(usize, usize)>,
    o: &Opts,
    player: &PlayerSpec,
) -> Result<Lowered, String> {
    let all = &p.part.notes;
    let (first, last) = window.unwrap_or((0, all.len()));
    if first >= last || last > all.len() {
        return Err(format!(
            "nothing to play: notes {first}..{last} of {}",
            all.len()
        ));
    }
    let t_first = p.times_s[first].0;
    let at = |t: f64| t - t_first + LEAD_S;
    let mut unheard: BTreeMap<String, usize> = BTreeMap::new();
    let mut miss = |what: &str| *unheard.entry(what.to_string()).or_default() += 1;
    for (k, r) in &p.part.whole_part {
        if !LOWERED.contains(&k.as_str()) && !matches!(r.value, Value::Null) {
            miss(&format!("{k} (the whole part's)"));
        }
    }
    // the notes the player can finger, in the window
    let mut notes: Vec<(usize, f64, f64)> = vec![];
    let mut skipped = vec![];
    let mut line: Vec<Value> = vec![];
    // grace notes waiting for their note: (index, slurred from the note before)
    let mut graces: Vec<(usize, bool)> = vec![];
    let joined_to_next = |i: usize| -> bool {
        i + 1 < last && (all[i + 1].slurred || word(&all[i + 1], "tongue") == Some("leg"))
    };
    for i in first..last {
        let n = &all[i];
        let has = |m: &str| n.marks.iter().any(|x| x == m);
        // what the score asks that no take plays yet
        for (k, r) in &n.fields {
            let asked = match &r.from {
                Provenance::Written { .. } | Provenance::Edit { .. } => true,
                Provenance::Default { read, .. } => !read.is_empty(),
                Provenance::Planned { .. } => true,
            };
            if asked && !LOWERED.contains(&k.as_str()) {
                miss(k);
            }
        }
        for m in UNPLAYED_MARKS {
            if has(m) {
                miss(m);
            }
        }
        // a chord: its top note (a wind plays one)
        let midi = if n.chord.len() > 1 {
            miss("chord (a wind plays its top note)");
            *n.chord.iter().max().expect("a chord's notes")
        } else {
            n.midi
        };
        if player.fingering(midi as i64).is_none() {
            skipped.push(i);
            continue;
        }
        let (t0, t1) = (at(p.times_s[i].0), at(p.times_s[i].1));
        // a grace note waits for its note (the window's last one is a note of its own)
        if grace(n) && i + 1 < last {
            graces.push((i, n.slurred));
            continue;
        }
        let level = n
            .fields
            .get("level")
            .and_then(|r| r.value.as_f64())
            .ok_or_else(|| format!("{}: no level (the style fills one)", n.address))?;

        // the player's marks
        let mut art: Vec<String> = vec![];
        let mut slurred = n.slurred;
        let tongue = word(n, "tongue");
        let dotted = has("staccato") || has("portato");
        if has("portato") || (dotted && (n.slurred || joined_to_next(i))) {
            // dots under a slur: the tongued slur (the slur's first note is tongued as ever)
            if n.slurred {
                art.push("leg".into());
                slurred = false;
            }
        } else if has("staccato") {
            art.push("stacc".into());
        }
        if has("staccatissimo") {
            art.push("stmo".into());
        }
        if has("tenuto") {
            art.push("ten".into());
        }
        let mut vel = level;
        if has_dyn(n, SFZ) {
            art.push("sfz".into());
        } else if has_dyn(n, FP) {
            // its velocity is the forte (`clarinet_player`), falling to the player's piano
            art.push("fp".into());
            vel = o.levels.get("f").copied().unwrap_or(level);
        } else if has("accent") || has("marcato") {
            art.push("acc".into());
        }
        if let Some(aux) = n.fields.get("trill_aux").and_then(|r| r.value.as_i64()) {
            match aux - midi as i64 {
                2 => art.push("tr".into()),
                d if d >= 1 => art.push(format!("tr{d}")),
                d => miss(&format!(
                    "trill_aux ({d} semitones: the player trills upward)"
                )),
            }
        }
        match tongue {
            Some("breath") => art.push("breath".into()),
            Some("leg") => {
                if !art.iter().any(|a| a == "leg") {
                    art.push("leg".into());
                }
                slurred = false;
            }
            Some("flz") => art.push("flz".into()),
            _ => {}
        }
        if word(n, "release") == Some("taper") {
            art.push("taper".into());
        }
        // the style's rule for a tongued note with no length of its own
        let trilled = art.iter().any(|a| a.starts_with("tr"));
        if let Some(m) = &o.unmarked
            && !slurred
            && graces.is_empty()
            && !trilled
            && !joined_to_next(i)
            && !art.iter().any(|a| LENGTH_MARKS.contains(&a.as_str()))
        {
            art.push(m.clone());
        }

        // grace notes on the beat: each `grace_s` from the note's beat, slurred into it
        let mut on = t0;
        if !graces.is_empty() {
            let g_s = graces
                .iter()
                .map(|(k, _)| {
                    all[*k]
                        .fields
                        .get("grace_s")
                        .and_then(|r| r.value.as_f64())
                        .unwrap_or(0.07)
                })
                .collect::<Vec<_>>();
            // never more than half the note (design)
            let total: f64 = g_s.iter().sum();
            let scale = if total > 0.5 * (t1 - t0) {
                0.5 * (t1 - t0) / total
            } else {
                1.0
            };
            for ((k, slur_in), g) in graces.drain(..).zip(g_s) {
                let d = g * scale;
                line.push(json!({
                    "midi": all[k].midi, "onset_s": on, "dur_s": d, "slurred": slur_in,
                    "vel": level, "art": "", "shape": [], "own": [],
                }));
                notes.push((k, on, on + d));
                on += d;
            }
            slurred = true;
            art.retain(|a| a != "leg" && a != "breath");
        }

        // the level through the note: its points inside it, as shares of its written length
        let (q0, q1) = (n.onset.to_f64(), (n.onset + n.beats).to_f64());
        let q_end = q1 - LEVEL_EDGE_Q;
        let mut shape: Vec<(f64, f64)> = vec![];
        if q_end > q0 {
            let inside: Vec<(f64, f64)> = p
                .part
                .levels
                .iter()
                .filter(|pt| pt.at > q0 && pt.at < q_end)
                .map(|pt| ((pt.at - q0) / (q1 - q0), pt.value))
                .collect();
            let end = level_at(&p.part.levels, q_end).unwrap_or(level);
            if inside.iter().any(|(_, v)| (v - level).abs() > 1e-12) || (end - level).abs() > 1e-12
            {
                shape.push((0.0, level));
                shape.extend(inside);
                shape.push((1.0, end));
            }
        }
        if !shape.is_empty()
            && art
                .iter()
                .any(|a| ["acc", "sfz", "fp"].contains(&a.as_str()))
        {
            // the player's shape wins over its accents (`clarinet_player.shapes`)
            miss("an accent inside a hairpin (the hairpin is played)");
        }
        line.push(json!({
            "midi": midi, "onset_s": on, "dur_s": t1 - on, "slurred": slurred,
            "vel": vel, "art": art.join(" "), "shape": shape, "own": [],
        }));
        notes.push((i, on, t1));
    }
    // a grace note with nothing after it in the window: a short note of its own
    for (k, slur_in) in graces {
        let (t0, t1) = (at(p.times_s[k].0), at(p.times_s[k].1));
        let level = all[k]
            .fields
            .get("level")
            .and_then(|r| r.value.as_f64())
            .unwrap_or(0.25);
        let g = all[k]
            .fields
            .get("grace_s")
            .and_then(|r| r.value.as_f64())
            .unwrap_or(0.07)
            .max(t1 - t0);
        line.push(json!({
            "midi": all[k].midi, "onset_s": t0, "dur_s": g, "slurred": slur_in,
            "vel": level, "art": "", "shape": [], "own": [],
        }));
        notes.push((k, t0, t0 + g));
    }
    if line.is_empty() {
        return Err("nothing to play: no note here has a fingering".into());
    }
    // the player's own (`seconds_of`): the line's last end and its tail
    let seconds = notes.iter().map(|n| n.2).fold(f64::NEG_INFINITY, f64::max) + TAIL_S;
    let request = json!({
        "line": line,
        "habits": HABITS,
        "seed": o.seed,
        "tail_s": TAIL_S,
    });
    Ok(Lowered {
        request,
        dynamic: None,
        wear: Wear::default(),
        seconds,
        notes,
        unheard: unheard
            .into_iter()
            .map(|(k, n)| format!("{k} on {n} note{}", if n == 1 { "" } else { "s" }))
            .collect(),
        skipped,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::session::Session;
    use crate::{Library, render};
    use std::sync::Arc;
    use std::sync::atomic::AtomicBool;

    /// A clarinet part at 60 to the quarter: the take's seconds are the quarters + the lead.
    fn score(music: &str) -> String {
        format!(
            "\\tutti {{\n  format = \"tutti-score 1.0\"\n  part cl clarinet solo\n}}\n\n\
             cl = {{\n  \\time 4/4 \\tempo 4 = 60\n  {music}\n}}\n"
        )
    }

    fn session(music: &str) -> Session {
        let lib = Arc::new(Library::new(Library::default_root()).unwrap());
        Session::from_text(lib, &score(music)).unwrap()
    }

    fn lowered(music: &str) -> Lowered {
        let s = session(music);
        let p = s.plan("cl").unwrap();
        assert!(p.instrument.is_wind());
        render::lowered(&p.planned, &p.instrument, None, &p.opts).unwrap()
    }

    fn arts(low: &Lowered) -> Vec<String> {
        low.request["line"]
            .as_array()
            .unwrap()
            .iter()
            .map(|n| n["art"].as_str().unwrap().to_string())
            .collect()
    }

    fn f(low: &Lowered, k: usize, key: &str) -> f64 {
        low.request["line"][k][key].as_f64().unwrap()
    }

    #[test]
    fn the_written_marks_are_the_player_s() {
        let low = lowered("d'4\\mf e'4-. f'4-! g'4-- | a'4-> bes'4\\sfz c''4\\fp d''4 |");
        assert_eq!(
            arts(&low),
            [
                "nonleg",
                "stacc",
                "stmo",
                "ten",
                "acc nonleg",
                "sfz nonleg",
                "fp nonleg",
                "nonleg"
            ]
        );
        // the clarinet's own scale: mf 0.25; a forte-piano from the forte, the piano after it
        assert_eq!(f(&low, 0, "vel"), 0.25);
        assert_eq!(f(&low, 6, "vel"), 0.6);
        assert_eq!(f(&low, 7, "vel"), 0.12);
        assert_eq!((f(&low, 0, "onset_s"), f(&low, 0, "dur_s")), (LEAD_S, 1.0));
        assert_eq!(low.request["habits"], "plain");
        assert_eq!(low.request["tail_s"], TAIL_S);
        assert!(low.unheard.is_empty(), "{:?}", low.unheard);
        // what the player reads
        let r = crate::wind::Request::parse(&low.request).unwrap();
        assert_eq!(r.line.len(), 8);
        assert_eq!(r.line[4].art, "acc nonleg");
    }

    #[test]
    fn slurs_join_and_dots_under_a_slur_are_the_tongued_slur() {
        let low = lowered("g'4\\mf( b'4) c''4-.( d''4-. | e''4-.) r4 r2 |");
        assert_eq!(arts(&low), ["", "", "", "leg", "leg"]);
        let slurred: Vec<bool> = (0..5)
            .map(|k| low.request["line"][k]["slurred"].as_bool().unwrap())
            .collect();
        assert_eq!(slurred, [false, true, false, false, false]);
    }

    #[test]
    fn a_grace_note_is_on_the_beat_slurred_into_its_note() {
        let low = lowered("\\acciaccatura { f''8 } e''4\\mf d''4 r2 |");
        assert_eq!(low.request["line"][0]["midi"], 77);
        assert_eq!((f(&low, 0, "onset_s"), f(&low, 0, "dur_s")), (LEAD_S, 0.07));
        assert_eq!(f(&low, 1, "onset_s"), LEAD_S + 0.07);
        assert!((f(&low, 1, "dur_s") - 0.93).abs() < 1e-12);
        assert_eq!(low.request["line"][1]["slurred"], true);
        assert_eq!(arts(&low), ["", "", "nonleg"]);
        assert_eq!(low.notes[0].0, 0);
        assert_eq!(low.notes[1].0, 1);
    }

    #[test]
    fn the_woodwinds_terms_and_words_reach_the_player() {
        let low = lowered(
            "g'4\\p@{ tongue=breath } a'4@{ tongue=flz } b'4@{ release=taper } r4 | \
             c''4^\"flz.\" d''4 e''4^\"ord.\" f''4 |",
        );
        assert_eq!(
            arts(&low),
            [
                "breath nonleg",
                "flz nonleg",
                "taper",
                "flz nonleg",
                "flz nonleg",
                "nonleg",
                "nonleg"
            ]
        );
        assert!(low.unheard.is_empty(), "{:?}", low.unheard);
    }

    #[test]
    fn a_hairpin_inside_a_note_is_its_shape_and_trills_go_to_the_key_s_note() {
        let low = lowered("\\key c \\major c''1\\p\\< | e''1\\f | g'2\\trill b'2\\trill |");
        let shape = low.request["line"][0]["shape"].as_array().unwrap().clone();
        assert_eq!(shape.first().unwrap(), &json!([0.0, 0.12]));
        let end = shape.last().unwrap();
        assert_eq!(end[0], 1.0);
        assert!((end[1].as_f64().unwrap() - 0.6).abs() < 0.01, "{end}");
        assert!(
            low.request["line"][1]["shape"]
                .as_array()
                .unwrap()
                .is_empty()
        );
        // C major: G4's trill to A4, B4's to C5
        assert_eq!(arts(&low)[2..], ["tr", "tr1"]);
    }

    #[test]
    fn what_a_wind_cannot_play_is_named() {
        // C3 is under the clarinet's chart (D3): left out; a chord's top note; a fermata
        let low = lowered("c4\\mf <c' e'>4 g'2\\fermata |");
        assert_eq!(low.skipped, vec![0]);
        assert_eq!(low.request["line"][0]["midi"], 64);
        assert_eq!(low.notes.iter().map(|n| n.0).collect::<Vec<_>>(), [1, 2]);
        let u = low.unheard.join("; ");
        assert!(u.contains("chord") && u.contains("fermata"), "{u}");
    }

    #[test]
    fn a_wind_s_take_is_cut_at_its_rests_rings_out_inside_its_tail_and_has_18_channels() {
        let s = session("d'4\\mf e'4 r2 | f'4 g'4 r2 |");
        let p = s.plan("cl").unwrap();
        let cache = render::TakeCache::new(None);
        let go = |ring_out: bool, directions: bool| {
            let mut opts = p.opts.clone();
            opts.ring_out = ring_out;
            render::render_by(
                &p.planned,
                &p.instrument,
                None,
                &opts,
                &cache,
                &|_| {},
                &AtomicBool::new(false),
                directions,
                2,
            )
            .unwrap()
        };
        let plain = go(false, false);
        assert_eq!(plain.pieces.len(), 2);
        assert_eq!(plain.computed, 2);
        assert!(plain.skipped.is_empty() && plain.unheard.is_empty());
        let peak = plain.samples.iter().fold(0.0f32, |a, v| a.max(v.abs()));
        assert!(peak > 0.0 && plain.gain.is_some());
        // a ring-out holds nothing past the breath: the same pieces, nothing computed again,
        // the take kept to where its last note has rung down
        let rung = go(true, false);
        let keys = |t: &render::Take| t.pieces.iter().map(|x| x.key.clone()).collect::<Vec<_>>();
        assert_eq!(keys(&rung), keys(&plain));
        assert_eq!(rung.computed, 0);
        assert!(rung.ring_out_s.is_some_and(f64::is_finite));
        // a room asks for the two sources' channels: the pieces played once more for them
        let room = go(false, true);
        assert_eq!(room.computed, 2);
        assert_eq!(room.channel_rows, crate::wind::CHANNELS);
        assert!(room.samples == plain.samples);
        let rows = render::channels(&room, &cache).unwrap();
        assert_eq!(rows.len(), 18);
        assert!(rows.iter().all(|r| r.len() == room.samples.len()));
        // first order is the strings' alone
        let mut opts = p.opts.clone();
        opts.first_order = true;
        assert!(
            render::render(
                &p.planned,
                &p.instrument,
                None,
                &opts,
                &cache,
                &|_| {},
                &AtomicBool::new(false),
                true
            )
            .is_err()
        );
        // a wind's key is its own family's code and data
        let content = json!({"x": 1});
        let violin = s.lib.instrument("violin").unwrap();
        assert_ne!(
            render::key(&p.instrument, &content),
            render::key(&violin, &content)
        );
    }
}
