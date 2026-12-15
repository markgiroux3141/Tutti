//! Editing as operations on the model (docs/orchestration/COMPOSER_APP.md "What is missing" 4):
//! add, move, lengthen and delete notes, slur them, set marks, dynamics and extended fields.
//!
//! A part's music is read into a line of events at written positions (ties merged, rests the
//! gaps), the operation changes the line, and the part is written back bar by bar: rests fill
//! the gaps, a note over a bar line is split and tied, and what the part held beside its notes
//! (signatures, tempo marks, comments) stays at its position. Extended fields are written
//! inline (`@{ }`), so they travel with their note when notes around it move.
//!
//! The first version edits parts made of notes, chords and rests. A part with tuplets, grace
//! notes, repeats or `@span` blocks is refused here (edit its text); its fields can still be
//! set through `\edits` lines in the text.

use serde_json::Value;
use tutti_score::Q;
use tutti_score::ast::{
    Attr, Chord, ChordMember, Dir, Doc, Dur, EditLine, Item, Mark, Note, Post, Rest, RestKind,
    Target, Top,
};
use tutti_score::pitch::{Caution, Pitch};
use tutti_score::vocab;

/// A note, a chord, or a rest that carries marks, at its written position.
#[derive(Clone, Debug, PartialEq)]
pub struct Ev {
    /// written quarters from the start
    pub pos: Q,
    pub dur: Q,
    /// as written (low to high); empty: a rest with marks
    pub members: Vec<ChordMember>,
    /// its marks, without ties, beams and slurs (`slur` holds those)
    pub posts: Vec<Post>,
    pub attrs: Vec<Attr>,
    /// the slur it is under
    pub slur: Option<usize>,
}

impl Ev {
    fn end(&self) -> Q {
        self.pos + self.dur
    }

    fn is_note(&self) -> bool {
        !self.members.is_empty()
    }
}

/// A part's music as a line.
#[derive(Clone, Debug, PartialEq)]
pub struct Line {
    pub evs: Vec<Ev>,
    /// what the part holds beside its events, at its position (signatures, tempo, comments)
    pub stamps: Vec<(Q, Item)>,
    /// the written length as the part had it (its trailing rests kept)
    pub end: Q,
}

fn q0() -> Q {
    Q::int(0)
}

fn length(d: Dur, mult: &[(u32, u32)]) -> Q {
    mult.iter()
        .fold(d.quarters(), |q, (a, b)| q * Q::new(*a as i64, *b as i64))
}

fn same_pitches(a: &[ChordMember], b: &[ChordMember]) -> bool {
    a.len() == b.len()
        && a.iter()
            .zip(b)
            .all(|(x, y)| x.pitch.midi() == y.pitch.midi())
}

impl Line {
    /// Read a part's items; an error names what the line can't hold.
    pub fn read(items: &[Item]) -> Result<Line, String> {
        let mut line = Line {
            evs: vec![],
            stamps: vec![],
            end: q0(),
        };
        let mut pos = q0();
        let mut carry = Dur { base: 4, dots: 0 };
        // the event a tie leaves open, and the slur being written
        let mut tied: Option<usize> = None;
        let mut slur: Option<usize> = None;
        let mut slurs = 0;
        for it in items {
            let (members, dur, mult, posts, attrs) = match it {
                Item::Note(n) => (
                    vec![ChordMember {
                        pitch: n.pitch,
                        harmonic: false,
                    }],
                    n.dur,
                    &n.mult,
                    &n.posts,
                    &n.attrs,
                ),
                Item::Chord(c) => (c.members.clone(), c.dur, &c.mult, &c.posts, &c.attrs),
                Item::Rest(r) => (vec![], r.dur, &r.mult, &r.posts, &r.attrs),
                Item::Bar => continue,
                Item::Tuplet { .. } => return Err("a tuplet".into()),
                Item::Grace { .. } => return Err("grace notes".into()),
                Item::Unfold { .. } | Item::Volta { .. } => return Err("a repeat".into()),
                Item::Group { .. } => return Err("a { } group".into()),
                Item::Span { .. } => return Err("an @span block".into()),
                other => {
                    line.stamps.push((pos, other.clone()));
                    continue;
                }
            };
            let d = dur.unwrap_or(carry);
            carry = d;
            let len = length(d, mult);
            let has = |f: &dyn Fn(&Mark) -> bool| posts.iter().any(|p| f(&p.mark));
            let kept: Vec<Post> = posts
                .iter()
                .filter(|p| {
                    !matches!(
                        p.mark,
                        Mark::Tie
                            | Mark::BeamStart
                            | Mark::BeamEnd
                            | Mark::SlurStart
                            | Mark::SlurEnd
                    )
                })
                .cloned()
                .collect();
            if members.is_empty() {
                tied = None;
                if !kept.is_empty() || !attrs.is_empty() {
                    line.evs.push(Ev {
                        pos,
                        dur: len,
                        members,
                        posts: kept,
                        attrs: attrs.clone(),
                        slur: None,
                    });
                }
                pos += len;
                continue;
            }
            let starts = has(&|m| matches!(m, Mark::SlurStart));
            let ends = has(&|m| matches!(m, Mark::SlurEnd));
            match tied {
                Some(k) if same_pitches(&line.evs[k].members, &members) => {
                    let e = &mut line.evs[k];
                    e.dur += len;
                    e.posts.extend(kept);
                    for a in attrs {
                        if !e.attrs.contains(a) {
                            e.attrs.push(a.clone());
                        }
                    }
                    if starts && slur.is_none() {
                        slurs += 1;
                        slur = Some(slurs);
                        e.slur = slur;
                    }
                }
                _ => {
                    // a slur that ends and starts on one note goes on as one (the same bow)
                    if starts && slur.is_none() {
                        slurs += 1;
                        slur = Some(slurs);
                    }
                    let mine = slur;
                    line.evs.push(Ev {
                        pos,
                        dur: len,
                        members,
                        posts: kept,
                        attrs: attrs.clone(),
                        slur: mine,
                    });
                }
            }
            if ends && !starts {
                slur = None;
            }
            tied = has(&|m| matches!(m, Mark::Tie)).then(|| line.evs.len() - 1);
            pos += len;
        }
        line.end = pos;
        Ok(line)
    }

    /// The bar length (quarters) in force at `pos`, and the upbeat's length if the part has one.
    fn meter(&self) -> (Vec<(Q, Q)>, Option<Q>) {
        let mut out = vec![];
        let mut partial = None;
        for (p, it) in &self.stamps {
            match it {
                Item::Time { num, den } => out.push((*p, Q::new(4 * *num as i64, *den as i64))),
                Item::Partial { dur, mult } if p.is_zero() => partial = Some(length(*dur, mult)),
                _ => {}
            }
        }
        if out.first().is_none_or(|m| !m.0.is_zero()) {
            out.insert(0, (q0(), Q::int(4)));
        }
        (out, partial)
    }

    /// The bars' boundaries through `end`.
    fn bars(&self, end: Q) -> Vec<(Q, Q)> {
        let (meter, partial) = self.meter();
        let mut out = vec![];
        let mut start = q0();
        if let Some(p) = partial
            && p > q0()
        {
            out.push((start, p));
            start = p;
        }
        while start < end || out.is_empty() {
            let len = meter
                .iter()
                .rev()
                .find(|m| m.0 <= start)
                .map_or(Q::int(4), |m| m.1);
            out.push((start, start + len));
            start += len;
        }
        out
    }

    /// The slurs' marks from their membership: each slur from its first to its last note; slurs
    /// that came to overlap are joined.
    fn slur_marks(&self) -> Vec<(bool, bool)> {
        let notes: Vec<usize> = (0..self.evs.len())
            .filter(|&i| self.evs[i].is_note())
            .collect();
        let mut spans: Vec<(usize, usize)> = vec![];
        let mut ids: Vec<usize> = notes.iter().filter_map(|&i| self.evs[i].slur).collect();
        ids.sort();
        ids.dedup();
        for id in ids {
            let m: Vec<usize> = notes
                .iter()
                .copied()
                .filter(|&i| self.evs[i].slur == Some(id))
                .collect();
            if let (Some(&a), Some(&b)) = (m.first(), m.last())
                && b > a
            {
                spans.push((a, b));
            }
        }
        spans.sort();
        let mut joined: Vec<(usize, usize)> = vec![];
        for (a, b) in spans {
            match joined.last_mut() {
                Some(l) if a < l.1 => l.1 = l.1.max(b),
                _ => joined.push((a, b)),
            }
        }
        let mut marks = vec![(false, false); self.evs.len()];
        for (a, b) in joined {
            marks[a].0 = true;
            marks[b].1 = true;
        }
        marks
    }

    /// Write the line back as a part's items, a bar at a time.
    pub fn write(&self) -> Result<Vec<Item>, String> {
        let mut evs: Vec<&Ev> = self.evs.iter().collect();
        evs.sort_by_key(|e| e.pos);
        for w in evs.windows(2) {
            if w[1].pos < w[0].end() {
                return Err(format!(
                    "two events overlap at {} (one voice: a note ends before the next begins)",
                    w[1].pos
                ));
            }
        }
        let order: Vec<usize> = {
            let mut o: Vec<usize> = (0..self.evs.len()).collect();
            o.sort_by_key(|&i| self.evs[i].pos);
            o
        };
        let slurs = self.slur_marks();
        let last = evs.last().map_or(q0(), |e| e.end());
        let last_stamp = self.stamps.last().map_or(q0(), |s| s.0);
        let bars = self.bars(self.end.max(last).max(last_stamp));
        let mut out = vec![];
        let (mut si, mut ei) = (0, 0);
        // the event being written and whether its first piece is out
        let mut open: Option<(usize, bool)> = None;
        for (b0, b1) in bars {
            let mut pos = b0;
            loop {
                while si < self.stamps.len() && self.stamps[si].0 <= pos {
                    out.push(self.stamps[si].1.clone());
                    si += 1;
                }
                if pos >= b1 {
                    break;
                }
                let cut = self
                    .stamps
                    .get(si)
                    .map(|s| s.0)
                    .filter(|p| *p < b1)
                    .unwrap_or(b1);
                if open.is_none() && ei < order.len() && self.evs[order[ei]].pos == pos {
                    open = Some((order[ei], false));
                    ei += 1;
                }
                if let Some((k, begun)) = open {
                    let e = &self.evs[k];
                    let until = e.end().min(cut);
                    let ends_here = until == e.end();
                    let values = note_values(until - pos)?;
                    let n = values.len();
                    for (j, d) in values.into_iter().enumerate() {
                        let first = !begun && j == 0;
                        let final_piece = ends_here && j + 1 == n;
                        let mut posts = vec![];
                        if first {
                            posts.extend(e.posts.iter().cloned());
                            if slurs[k].0 {
                                posts.push(post(Mark::SlurStart));
                            }
                        }
                        if final_piece && slurs[k].1 {
                            posts.push(post(Mark::SlurEnd));
                        }
                        if !final_piece && e.is_note() {
                            posts.push(post(Mark::Tie));
                        }
                        let attrs = if first { e.attrs.clone() } else { vec![] };
                        out.push(event_item(e, d, posts, attrs));
                    }
                    open = (!ends_here).then_some((k, true));
                    pos = until;
                } else {
                    let next = order
                        .get(ei)
                        .map(|&k| self.evs[k].pos)
                        .filter(|p| *p < cut)
                        .unwrap_or(cut);
                    if pos == b0 && next == b1 {
                        out.push(measure_rest(b1 - b0));
                    } else {
                        for d in rest_values(pos - b0, next - pos)? {
                            out.push(Item::Rest(Rest {
                                rest: RestKind::Rest,
                                dur: Some(d),
                                mult: vec![],
                                posts: vec![],
                                attrs: vec![],
                            }));
                        }
                    }
                    pos = next;
                }
            }
            out.push(Item::Bar);
        }
        out.extend(self.stamps[si..].iter().map(|s| s.1.clone()));
        Ok(out)
    }

    fn find(&self, pos: Q) -> Result<usize, String> {
        self.evs
            .iter()
            .position(|e| e.pos == pos && e.is_note())
            .ok_or_else(|| format!("no note at {pos}"))
    }

    /// The key signature in force at `pos`: its place on the line of fifths (C major 0).
    fn fifths(&self, pos: Q) -> i32 {
        self.stamps
            .iter()
            .rev()
            .find_map(|(p, it)| match it {
                Item::Key { tonic, mode } if *p <= pos => Some(key_fifths(tonic, mode)),
                _ => None,
            })
            .unwrap_or(0)
    }
}

fn post(mark: Mark) -> Post {
    Post {
        mark,
        detached: false,
    }
}

fn event_item(e: &Ev, d: Dur, posts: Vec<Post>, attrs: Vec<Attr>) -> Item {
    match e.members.as_slice() {
        [] => Item::Rest(Rest {
            rest: RestKind::Rest,
            dur: Some(d),
            mult: vec![],
            posts,
            attrs,
        }),
        [one] if !one.harmonic => Item::Note(Note {
            pitch: one.pitch,
            dur: Some(d),
            mult: vec![],
            posts,
            attrs,
        }),
        many => Item::Chord(Chord {
            members: many.to_vec(),
            dur: Some(d),
            mult: vec![],
            posts,
            attrs,
        }),
    }
}

/// A whole bar's rest: `R1`, `R2.`, or `R4*5` for a bar no written value holds.
fn measure_rest(len: Q) -> Item {
    let exact = [1u32, 2, 4, 8, 16].iter().find_map(|&base| {
        (0..2u8).find_map(|dots| {
            let d = Dur { base, dots };
            (d.quarters() == len).then_some(d)
        })
    });
    let (dur, mult) = match exact {
        Some(d) => (d, vec![]),
        // in units of a 16th (a bar is a whole number of them in any meter the line reads)
        None => {
            let n = len * Q::int(4);
            (
                Dur { base: 16, dots: 0 },
                vec![(n.num() as u32, n.den() as u32)],
            )
        }
    };
    Item::Rest(Rest {
        rest: RestKind::Measure,
        dur: Some(dur),
        mult,
        posts: vec![],
        attrs: vec![],
    })
}

const BASES: [u32; 7] = [1, 2, 4, 8, 16, 32, 64];

/// A note's length as written values, the largest first (tied by the writer): plain and
/// single-dotted values down to a 64th.
fn note_values(mut len: Q) -> Result<Vec<Dur>, String> {
    let mut out = vec![];
    while len > q0() {
        let pick = BASES.iter().find_map(|&base| {
            [1u8, 0].into_iter().find_map(|dots| {
                let d = Dur { base, dots };
                (d.quarters() <= len && !(dots == 1 && base == 64)).then_some(d)
            })
        });
        let Some(d) = pick else {
            return Err(format!("a length of {len} quarters is finer than a 64th"));
        };
        len -= d.quarters();
        out.push(d);
    }
    Ok(out)
}

/// A rest from `offset` into its bar, as plain values that sit on the beats.
fn rest_values(mut offset: Q, mut len: Q) -> Result<Vec<Dur>, String> {
    let mut out = vec![];
    while len > q0() {
        let pick = BASES.iter().find(|&&base| {
            let v = Q::new(4, base as i64);
            v <= len && (offset / v).den() == 1
        });
        let Some(&base) = pick else {
            return Err(format!("a rest of {len} quarters is finer than a 64th"));
        };
        let v = Q::new(4, base as i64);
        offset += v;
        len -= v;
        out.push(Dur { base, dots: 0 });
    }
    Ok(out)
}

/// A key's place on the line of fifths (C major 0, G major 1, F major -1; a minor key its
/// relative major's).
fn key_fifths(tonic: &Pitch, mode: &str) -> i32 {
    let base = match tonic.step {
        'F' => -1,
        'C' => 0,
        'G' => 1,
        'D' => 2,
        'A' => 3,
        'E' => 4,
        _ => 5,
    };
    let major = base + 7 * tonic.alter as i32;
    match mode {
        "minor" | "aeolian" => major - 3,
        _ => major,
    }
}

/// Spell a sounding MIDI note in a key: the key's own notes as it writes them, the five others
/// from the twelve fifths around it (in C: C#, Eb, F#, Ab, Bb).
pub fn spell(midi: i32, fifths: i32) -> Pitch {
    let pc = midi.rem_euclid(12);
    let p = (fifths - 4..=fifths + 7)
        .find(|p| (7 * p).rem_euclid(12) == pc)
        .expect("twelve fifths hold every pitch class");
    let idx = p + 1;
    let step = ['F', 'C', 'G', 'D', 'A', 'E', 'B'][idx.rem_euclid(7) as usize];
    let alter = idx.div_euclid(7);
    let natural = match step {
        'C' => 0,
        'D' => 2,
        'E' => 4,
        'F' => 5,
        'G' => 7,
        'A' => 9,
        _ => 11,
    };
    Pitch {
        step,
        alter: alter as i8,
        octave: ((midi - natural - alter).div_euclid(12) - 1) as i8,
        caution: Caution::None,
    }
}

fn qv(v: &Value, what: &str) -> Result<Q, String> {
    match v {
        Value::String(s) => Q::parse(s).ok_or_else(|| format!("{what}: not a fraction: {s:?}")),
        Value::Number(n) => n
            .as_f64()
            .and_then(|f| Q::parse(&format!("{f}")))
            .ok_or_else(|| format!("{what}: not a number")),
        _ => Err(format!("{what}: a fraction of quarters (\"3/2\")")),
    }
}

fn positions(op: &Value) -> Result<Vec<Q>, String> {
    match op.get("at") {
        Some(Value::Array(a)) => a.iter().map(|v| qv(v, "at")).collect(),
        Some(v) => Ok(vec![qv(v, "at")?]),
        None => Err("the edit names no note (at)".into()),
    }
}

fn short_sign(name: &str) -> Option<char> {
    tutti_score::ast::SHORT
        .iter()
        .find(|(_, n)| *n == name)
        .map(|(c, _)| *c)
}

fn is_mark(m: &Mark, name: &str) -> bool {
    match m {
        Mark::Short { sign, .. } => short_sign(name) == Some(*sign),
        Mark::Named { name: n, .. } => n == name,
        _ => false,
    }
}

/// Apply one operation to a line. `fifths` spells new pitches; the operations are the module's
/// documentation in JSON:
///
/// - `{"op":"add","at":Q,"dur":Q,"midi":N}`: a note; at a note's onset it joins it as a chord;
///   its end is clipped at the next note
/// - `{"op":"delete","at":[Q..]}`; `{"op":"delete","at":Q,"midi":N}` takes one note of a chord
/// - `{"op":"move","at":[Q..],"dq":Q,"semitones":N}`
/// - `{"op":"resize","at":Q,"dur":Q}`
/// - `{"op":"slur","at":[Q..],"on":bool}`: the notes from the first to the last named
/// - `{"op":"mark","at":[Q..],"mark":"staccato","on":bool}`
/// - `{"op":"dyn","at":Q,"dyn":"mf"|null}`, `{"op":"hairpin","at":Q,"sign":"<"|">"|"!"|null}`
/// - `{"op":"set","at":[Q..],"key":K,"value":V|null}`: an extended field; null gives it back
/// - `{"op":"tempo","bpm":N}`, `{"op":"time","num":N,"den":N}`: the part's first marks
/// - `{"op":"bars","count":N}`: the part's length in bars, at least its notes'
pub fn apply(line: &mut Line, op: &Value) -> Result<(), String> {
    let name = op["op"].as_str().ok_or("an edit needs an op")?;
    match name {
        "add" => {
            let pos = qv(&op["at"], "at")?;
            let mut dur = qv(&op["dur"], "dur")?;
            let midi = op["midi"].as_i64().ok_or("add needs midi")? as i32;
            if pos < q0() || dur <= q0() {
                return Err("a note starts at 0 or later and has a length".into());
            }
            let pitch = spell(midi, line.fifths(pos));
            if let Some(e) = line.evs.iter_mut().find(|e| e.pos == pos && e.is_note()) {
                if e.members.iter().any(|m| m.pitch.midi() == midi) {
                    return Err("that note is already there".into());
                }
                e.members.push(ChordMember {
                    pitch,
                    harmonic: false,
                });
                e.members.sort_by_key(|m| m.pitch.midi());
                return Ok(());
            }
            if line
                .evs
                .iter()
                .any(|e| e.is_note() && e.pos < pos && pos < e.end())
            {
                return Err("a note is sounding there: shorten it first (one voice)".into());
            }
            if let Some(next) = line
                .evs
                .iter()
                .filter(|e| e.is_note() && e.pos > pos)
                .map(|e| e.pos)
                .min()
            {
                dur = dur.min(next - pos);
            }
            // a rest's marks under the new note go to it
            let mut posts = vec![];
            let mut attrs = vec![];
            line.evs.retain(|e| {
                let under = !e.is_note() && e.pos < pos + dur && pos < e.end();
                if under {
                    posts.extend(e.posts.iter().cloned());
                    attrs.extend(e.attrs.iter().cloned());
                }
                !under
            });
            // between two notes of one slur it is under it
            let before = line
                .evs
                .iter()
                .filter(|e| e.is_note() && e.pos < pos)
                .max_by_key(|e| e.pos);
            let after = line
                .evs
                .iter()
                .filter(|e| e.is_note() && e.pos > pos)
                .min_by_key(|e| e.pos);
            let slur = match (before, after) {
                (Some(b), Some(a)) if b.slur.is_some() && b.slur == a.slur => b.slur,
                _ => None,
            };
            line.evs.push(Ev {
                pos,
                dur,
                members: vec![ChordMember {
                    pitch,
                    harmonic: false,
                }],
                posts,
                attrs,
                slur,
            });
        }
        "delete" => {
            let at = positions(op)?;
            if let Some(midi) = op.get("midi").and_then(Value::as_i64) {
                let k = line.find(at[0])?;
                let e = &mut line.evs[k];
                if e.members.len() > 1 {
                    e.members.retain(|m| m.pitch.midi() as i64 != midi);
                    return Ok(());
                }
            }
            for p in at {
                let k = line.find(p)?;
                line.evs.remove(k);
            }
        }
        "move" => {
            let at = positions(op)?;
            let dq = match op.get("dq") {
                Some(v) if !v.is_null() => qv(v, "dq")?,
                _ => q0(),
            };
            let semis = op.get("semitones").and_then(Value::as_i64).unwrap_or(0) as i32;
            let mut moved = vec![];
            for p in &at {
                let k = line.find(*p)?;
                moved.push(line.evs.remove(k));
            }
            for e in &mut moved {
                e.pos += dq;
                if e.pos < q0() {
                    return Err("that is before the start".into());
                }
            }
            for e in &mut moved {
                let f = line.fifths(e.pos);
                for m in &mut e.members {
                    if semis != 0 {
                        m.pitch = spell(m.pitch.midi() + semis, f);
                    }
                }
            }
            for e in &moved {
                if line
                    .evs
                    .iter()
                    .any(|o| o.is_note() && o.pos < e.end() && e.pos < o.end())
                {
                    return Err("it would land on another note (one voice)".into());
                }
            }
            // rests' marks under a moved note are dropped with the rest
            for e in &moved {
                line.evs
                    .retain(|o| o.is_note() || !(o.pos < e.end() && e.pos < o.end()));
            }
            line.evs.extend(moved);
        }
        "resize" => {
            let pos = qv(&op["at"], "at")?;
            let mut dur = qv(&op["dur"], "dur")?;
            if dur <= q0() {
                return Err("a note has a length".into());
            }
            let k = line.find(pos)?;
            if let Some(next) = line
                .evs
                .iter()
                .filter(|e| e.is_note() && e.pos > pos)
                .map(|e| e.pos)
                .min()
            {
                dur = dur.min(next - pos);
            }
            line.evs[k].dur = dur;
            let end = pos + dur;
            line.evs
                .retain(|o| o.is_note() || !(o.pos < end && pos < o.end()));
        }
        "slur" => {
            let mut at = positions(op)?;
            at.sort();
            let (Some(&a), Some(&b)) = (at.first(), at.last()) else {
                return Err("a slur needs notes".into());
            };
            let on = op["on"].as_bool().unwrap_or(true);
            let id = line.evs.iter().filter_map(|e| e.slur).max().unwrap_or(0) + 1;
            let touched: Vec<usize> = line
                .evs
                .iter()
                .filter(|e| e.is_note() && a <= e.pos && e.pos <= b)
                .filter_map(|e| e.slur)
                .collect();
            let mut n = 0;
            for e in line.evs.iter_mut().filter(|e| e.is_note()) {
                let inside = a <= e.pos && e.pos <= b;
                if on && inside {
                    e.slur = Some(id);
                    n += 1;
                } else if !on && (inside || e.slur.is_some_and(|s| touched.contains(&s))) {
                    // taking a slur off takes the whole slur the notes are under
                    e.slur = None;
                }
            }
            if on && n < 2 {
                return Err("a slur joins two notes or more".into());
            }
        }
        "mark" => {
            let mark = op["mark"].as_str().ok_or("mark needs a mark")?;
            let on = op["on"].as_bool().unwrap_or(true);
            let new = match short_sign(mark) {
                Some(sign) => Mark::Short {
                    dir: Dir::Neutral,
                    sign,
                },
                None if tutti_score::ast::NAMED.contains(&mark) => Mark::Named {
                    dir: None,
                    name: mark.to_string(),
                },
                None => return Err(format!("{mark}: not a mark the format reads")),
            };
            for p in positions(op)? {
                let k = line.find(p)?;
                let e = &mut line.evs[k];
                e.posts.retain(|x| !is_mark(&x.mark, mark));
                if on {
                    e.posts.push(post(new.clone()));
                }
            }
        }
        "dyn" => {
            let k = line.find(qv(&op["at"], "at")?)?;
            let e = &mut line.evs[k];
            e.posts.retain(|x| !matches!(x.mark, Mark::Dynamic { .. }));
            if let Some(d) = op["dyn"].as_str() {
                if !tutti_score::ast::DYNAMICS.contains(&d) {
                    return Err(format!("{d}: not a dynamic the format reads"));
                }
                e.posts.insert(0, post(Mark::Dynamic { name: d.into() }));
            }
        }
        "hairpin" => {
            let k = line.find(qv(&op["at"], "at")?)?;
            let e = &mut line.evs[k];
            e.posts.retain(|x| !matches!(x.mark, Mark::Hairpin { .. }));
            if let Some(s) = op["sign"].as_str() {
                let sign = s.chars().next().filter(|c| "<>!".contains(*c));
                let sign = sign.ok_or("a hairpin is <, > or ! (its end)")?;
                e.posts.push(post(Mark::Hairpin { sign }));
            }
        }
        "set" => {
            let key = op["key"].as_str().ok_or("set needs a key")?;
            let value = match &op["value"] {
                Value::Null => None,
                Value::String(s) => Some(s.clone()),
                Value::Bool(b) => Some(b.to_string()),
                Value::Number(n) => Some(n.to_string()),
                _ => return Err("a field's value is a word or a number".into()),
            };
            if let Some(v) = &value {
                vocab::check(key, Some(v))?;
            }
            for p in positions(op)? {
                let k = line.find(p)?;
                let e = &mut line.evs[k];
                e.attrs.retain(|a| a.key != key);
                if let Some(v) = &value {
                    e.attrs.push(Attr {
                        key: key.to_string(),
                        value: Some(v.clone()),
                    });
                }
            }
        }
        "tempo" => {
            let bpm = op["bpm"].as_u64().ok_or("tempo needs bpm")? as u32;
            if !(20..=400).contains(&bpm) {
                return Err("a tempo between 20 and 400 quarters a minute".into());
            }
            let first = line
                .stamps
                .iter_mut()
                .find(|(p, it)| p.is_zero() && matches!(it, Item::Tempo { .. }));
            match first {
                Some((_, Item::Tempo { unit, bpm: b, .. })) => {
                    // the mark's own unit kept: the same pace in it
                    let u = unit.unwrap_or(Dur { base: 4, dots: 0 });
                    let per = Q::int(bpm as i64) / u.quarters();
                    if per.den() != 1 {
                        *unit = Some(Dur { base: 4, dots: 0 });
                        *b = Some(bpm);
                    } else {
                        *unit = Some(u);
                        *b = Some(per.num() as u32);
                    }
                }
                _ => line.stamps.insert(
                    0,
                    (
                        q0(),
                        Item::Tempo {
                            text: None,
                            unit: Some(Dur { base: 4, dots: 0 }),
                            bpm: Some(bpm),
                        },
                    ),
                ),
            }
        }
        "time" => {
            let num = op["num"].as_u64().ok_or("time needs num")? as u32;
            let den = op["den"].as_u64().ok_or("time needs den")? as u32;
            if num == 0 || num > 32 || ![1, 2, 4, 8, 16].contains(&den) {
                return Err("a time signature like 3/4 or 6/8".into());
            }
            let first = line
                .stamps
                .iter_mut()
                .find(|(p, it)| p.is_zero() && matches!(it, Item::Time { .. }));
            match first {
                Some((_, it)) => *it = Item::Time { num, den },
                None => line.stamps.insert(0, (q0(), Item::Time { num, den })),
            }
        }
        "bars" => {
            let count = op["count"].as_u64().ok_or("bars needs a count")? as usize;
            let last = line.evs.iter().map(Ev::end).max().unwrap_or(q0());
            let bars = line.bars(Q::int(100_000).min(last.max(Q::int(1))));
            let need = bars.len();
            // more bars of the last meter
            let (b0, b1) = *bars.last().expect("a bar");
            let len = b1 - b0;
            let n = count.max(need).min(2_000);
            line.end = b1 + len * Q::int((n - need) as i64);
        }
        other => return Err(format!("no edit {other:?}")),
    }
    Ok(())
}

/// The term a point operation sets (the level: the one line over the music so far).
pub fn point_key(op: &Value) -> Option<&str> {
    match op["op"].as_str() {
        Some("level") => Some("level"),
        _ => None,
    }
}

/// A point of a line at a position, not on a note: the part's `\edits` line `BAR@BEAT KEY=V`
/// (the level runs straight from point to point and holds from the last until the next
/// written dynamic).
///
/// `{"op":"level","bar":N,"beat":Q,"value":V|null,"from":{"bar":N,"beat":Q}}`: set the point
/// there (null: take it away); `from`: the point being moved, taken away where it was.
fn line_point(doc: &mut Doc, part: &str, op: &Value, key: &str) -> Result<(), String> {
    let place = |v: &Value| -> Result<Target, String> {
        let bar = v["bar"].as_i64().ok_or("a point needs its bar")?;
        let beat = qv(&v["beat"], "beat")?;
        if beat < q0() {
            return Err("a beat is 0 or more quarters into its bar".into());
        }
        Ok(Target::At { bar, beat })
    };
    let here = place(op)?;
    let from = match op.get("from").filter(|v| !v.is_null()) {
        Some(from) => Some(place(from)?),
        None => None,
    };
    let value = match &op["value"] {
        Value::Null => None,
        v => {
            let x = v
                .as_f64()
                .ok_or_else(|| format!("a point's {key} is a number"))?;
            let text = format!("{}", (x * 1000.0).round() / 1000.0);
            vocab::check(key, Some(&text))?;
            Some(text)
        }
    };
    line_set(doc, part, here, from, key, value);
    Ok(())
}

/// Set `key` on the part's `\edits` line for `here` (None: take it away), taking it away
/// at `from` first; lines left empty go, and the block with its last line.
fn line_set(
    doc: &mut Doc,
    part: &str,
    here: Target,
    from: Option<Target>,
    key: &str,
    value: Option<String>,
) {
    let is_level = |a: &Attr| a.key == key;
    let mut take = |at: &Target| {
        for t in doc.items.iter_mut() {
            let Top::Edits { part: p, lines } = t else {
                continue;
            };
            if p != part {
                continue;
            }
            for l in lines.iter_mut() {
                if let EditLine::Edit { target, attrs, .. } = l
                    && target == at
                {
                    attrs.retain(|a| !is_level(a));
                }
            }
            lines.retain(
                |l| !matches!(l, EditLine::Edit { attrs, comment: None, .. } if attrs.is_empty()),
            );
        }
        doc.items.retain(
            |t| !matches!(t, Top::Edits { part: p, lines } if p == part && lines.is_empty()),
        );
    };
    if let Some(from) = &from {
        take(from);
    }
    take(&here);
    let Some(text) = value else {
        return;
    };
    let line = EditLine::Edit {
        target: here.clone(),
        pitch: None,
        attrs: vec![Attr {
            key: key.into(),
            value: Some(text),
        }],
        comment: None,
    };
    let block = doc.items.iter_mut().rev().find_map(|t| match t {
        Top::Edits { part: p, lines } if p == part => Some(lines),
        _ => None,
    });
    let lines = match block {
        Some(l) => l,
        None => {
            doc.items.push(Top::Edits {
                part: part.to_string(),
                lines: vec![],
            });
            match doc.items.last_mut() {
                Some(Top::Edits { lines, .. }) => lines,
                _ => unreachable!("the block just pushed"),
            }
        }
    };
    // the points in the order of the music: before the first later position
    let pos = |t: &Target| match t {
        Target::At { bar, beat } => Some((*bar, *beat)),
        _ => None,
    };
    let mine = pos(&here);
    let k = lines
        .iter()
        .position(|l| match l {
            EditLine::Edit { target, .. } => pos(target).is_some_and(|p| Some(p) > mine),
            _ => false,
        })
        .unwrap_or(lines.len());
    lines.insert(k, line);
}

/// A note's field set through the part's `\edits` line for the note (`BAR.N KEY=V`, the
/// note's address; None: taken away): for a part the line of notes can't hold (tuplets,
/// grace notes, repeats), where [`edit`]'s "set" is refused.
pub fn field_line(
    doc: &Doc,
    part: &str,
    address: &str,
    key: &str,
    value: Option<f64>,
) -> Result<Doc, String> {
    let bad = || format!("{address:?}: a note's address is BAR.N");
    let (bar, n) = address.split_once('.').ok_or_else(bad)?;
    let here = Target::Note {
        bar: bar.parse().map_err(|_| bad())?,
        n: n.parse().map_err(|_| bad())?,
    };
    let value = match value {
        Some(x) => {
            let text = format!("{}", (x * 1000.0).round() / 1000.0);
            vocab::check(key, Some(&text))?;
            Some(text)
        }
        None => None,
    };
    let mut out = doc.clone();
    line_set(&mut out, part, here, None, key, value);
    Ok(out)
}

/// Apply an operation to a part of the score: the changed score, or why not.
pub fn edit(doc: &Doc, part: &str, op: &Value) -> Result<Doc, String> {
    if op["op"].as_str() == Some("text") {
        let text = op["text"].as_str().ok_or("text needs the score's text")?;
        return tutti_score::parse(text).map_err(|e| format!("line {e}"));
    }
    let mut out = doc.clone();
    if let Some(key) = point_key(op) {
        if !out
            .items
            .iter()
            .any(|t| matches!(t, Top::Music { name, .. } if name == part))
        {
            return Err(format!("no part {part:?}"));
        }
        line_point(&mut out, part, op, key)?;
        return Ok(out);
    }
    let items = out
        .items
        .iter_mut()
        .find_map(|t| match t {
            Top::Music { name, items } if name == part => Some(items),
            _ => None,
        })
        .ok_or_else(|| format!("no part {part:?}"))?;
    let mut line = Line::read(items).map_err(|what| {
        format!(
            "the part has {what}: the window edits parts of notes, chords and rests for now \
             (edit the text)"
        )
    })?;
    apply(&mut line, op)?;
    *items = line.write()?;
    Ok(out)
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;
    use tutti_score::{format, parse};

    const SCORE: &str = "\\tutti {\n  format = \"tutti-score 1.0\"\n  part vn violin solo\n}\n\n\
        vn = {\n  \\time 4/4 \\tempo 4 = 80\n  e'4\\mf( fis'4 g'4 a'4) |\n  b'2 r2 |\n}\n";

    fn music(doc: &Doc) -> String {
        let text = format(doc);
        let at = text.find("vn = {").unwrap();
        text[at..].to_string()
    }

    fn edited(ops: &[Value]) -> Doc {
        let mut doc = parse(SCORE).unwrap();
        for op in ops {
            doc = edit(&doc, "vn", op).unwrap_or_else(|e| panic!("{op}: {e}"));
        }
        // what the writer makes is a score the parser reads back the same
        assert_eq!(parse(&format(&doc)).unwrap(), doc);
        doc
    }

    #[test]
    fn reading_and_writing_changes_nothing_heard() {
        let doc = parse(SCORE).unwrap();
        let line = Line::read(doc.part_items("vn").unwrap()).unwrap();
        assert_eq!(line.evs.len(), 5);
        assert_eq!(line.end, Q::int(8));
        let again = Line::read(&line.write().unwrap()).unwrap();
        assert_eq!(again, line);
    }

    #[test]
    fn a_note_goes_into_a_rest_and_is_clipped_at_the_next() {
        let doc = edited(&[json!({"op": "add", "at": "6", "dur": "1", "midi": 69})]);
        assert!(music(&doc).contains("b'2 a'4 r4 |"), "{}", music(&doc));
        let doc = edited(&[
            json!({"op": "add", "at": "7", "dur": "1", "midi": 69}),
            json!({"op": "add", "at": "6", "dur": "4", "midi": 67}),
        ]);
        assert!(music(&doc).contains("b'2 g'4 a'4 |"), "{}", music(&doc));
    }

    #[test]
    fn a_note_over_the_bar_line_is_tied_and_reads_back_as_one() {
        let doc = edited(&[json!({"op": "add", "at": "7", "dur": "3", "midi": 62})]);
        let m = music(&doc);
        assert!(m.contains("b'2 r4 d'4~ |"), "{m}");
        assert!(m.contains("d'2 r2 |"), "{m}");
        let line = Line::read(doc.part_items("vn").unwrap()).unwrap();
        let e = line.evs.iter().find(|e| e.pos == Q::int(7)).unwrap();
        assert_eq!(e.dur, Q::int(3));
    }

    #[test]
    fn a_note_at_an_onset_makes_a_chord_and_leaves_one_by_one() {
        let doc = edited(&[json!({"op": "add", "at": "4", "dur": "1", "midi": 62})]);
        assert!(music(&doc).contains("<d' b'>2"), "{}", music(&doc));
        let doc = edited(&[
            json!({"op": "add", "at": "4", "dur": "1", "midi": 62}),
            json!({"op": "delete", "at": "4", "midi": 71}),
        ]);
        assert!(music(&doc).contains("d'2 r2 |"), "{}", music(&doc));
    }

    #[test]
    fn deleting_a_slur_s_end_keeps_the_slur_on_what_is_left() {
        let doc = edited(&[json!({"op": "delete", "at": ["3"]})]);
        assert!(
            music(&doc).contains("e'4\\mf( fis'4 g'4) r4 |"),
            "{}",
            music(&doc)
        );
        let doc = edited(&[json!({"op": "slur", "at": ["0"], "on": false})]);
        assert!(!music(&doc).contains('('), "{}", music(&doc));
    }

    #[test]
    fn moving_respells_in_the_key_and_refuses_a_collision() {
        let doc = edited(&[json!({"op": "move", "at": ["4"], "semitones": -1})]);
        assert!(music(&doc).contains("bes'2"), "{}", music(&doc));
        let doc = parse(SCORE).unwrap();
        let e = edit(&doc, "vn", &json!({"op": "move", "at": ["4"], "dq": "-1"}));
        assert!(e.unwrap_err().contains("another note"));
    }

    #[test]
    fn marks_dynamics_and_fields_go_on_the_note() {
        let doc = edited(&[
            json!({"op": "mark", "at": ["1", "2"], "mark": "staccato", "on": true}),
            json!({"op": "dyn", "at": "4", "dyn": "p"}),
            json!({"op": "set", "at": ["4"], "key": "string", "value": "A"}),
            json!({"op": "resize", "at": "4", "dur": "3"}),
        ]);
        let m = music(&doc);
        assert!(m.contains("fis'4-. g'4-. a'4) |"), "{m}");
        assert!(m.contains("b'2.\\p@{ string=A } r4 |"), "{m}");
        let doc = parse(SCORE).unwrap();
        assert!(
            edit(
                &doc,
                "vn",
                &json!({"op": "set", "at": ["4"], "key": "vib", "value": "lots"})
            )
            .is_err()
        );
    }

    #[test]
    fn level_points_are_edit_lines_in_the_music_s_order() {
        let doc = edited(&[
            json!({"op": "level", "bar": 2, "beat": "1", "value": 0.7}),
            json!({"op": "level", "bar": 1, "beat": "3/2", "value": 0.4004}),
        ]);
        let text = format(&doc);
        let (a, b) = (
            text.find("1@3/2 level=0.4").unwrap(),
            text.find("2@1 level=0.7").unwrap(),
        );
        assert!(a < b && text.contains("\\edits vn {"), "{text}");
        // the same place again: the point's new level, not a second point
        let doc = edited(&[
            json!({"op": "level", "bar": 2, "beat": "1", "value": 0.7}),
            json!({"op": "level", "bar": 2, "beat": "1", "value": 0.2}),
        ]);
        let text = format(&doc);
        assert!(
            text.contains("2@1 level=0.2") && !text.contains("0.7"),
            "{text}"
        );
        // moved, then taken away: the block goes with its last line
        let moved = edited(&[
            json!({"op": "level", "bar": 2, "beat": "1", "value": 0.7}),
            json!({"op": "level", "bar": 1, "beat": "2", "value": 0.6,
                   "from": {"bar": 2, "beat": "1"}}),
        ]);
        let text = format(&moved);
        assert!(
            text.contains("1@2 level=0.6") && !text.contains("2@1"),
            "{text}"
        );
        let gone = edit(
            &moved,
            "vn",
            &json!({"op": "level", "bar": 1, "beat": "2", "value": null}),
        )
        .unwrap();
        assert_eq!(gone, parse(SCORE).unwrap());
        let e = edit(
            &gone,
            "vn",
            &json!({"op": "level", "bar": 1, "beat": "0", "value": "loud"}),
        );
        assert!(e.is_err());
    }

    #[test]
    fn spelling_follows_the_key() {
        assert_eq!(spell(61, 0).ly(), "cis'");
        assert_eq!(spell(63, 0).ly(), "ees'");
        assert_eq!(spell(70, -2).ly(), "bes'");
        assert_eq!(spell(66, 2).ly(), "fis'");
        assert_eq!(spell(60, 0).ly(), "c'");
        assert_eq!(spell(59, 0).ly(), "b");
        for m in 30..100 {
            for k in -6..=6 {
                assert_eq!(spell(m, k).midi(), m);
            }
        }
    }

    #[test]
    fn tempo_and_bars() {
        let doc = edited(&[
            json!({"op": "tempo", "bpm": 96}),
            json!({"op": "bars", "count": 4}),
        ]);
        let m = music(&doc);
        assert!(m.contains("\\tempo 4 = 96"), "{m}");
        assert_eq!(m.matches("R1 |").count(), 2, "{m}");
    }
}
