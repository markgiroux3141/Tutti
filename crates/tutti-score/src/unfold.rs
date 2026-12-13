//! The played view of a part: notes with their onsets, bars and marks, as
//! `tutti.performance.score`'s `Movement.unfold` gives them, plus what the format adds: each
//! note's address (`bar.n` on the written bar numbers), its edits (inline, spans, `\edits`) and
//! the findings.
//!
//! `compat` reproduces the old reader exactly, quirks included, for the importer's proof:
//! - a mark written after a rest with a space (`r8 \p`), and any slur or tie mark after a rest,
//!   went to the note before the rest (LilyPond, and the native mode, put it on the rest, so a
//!   dynamic carries to the next note);
//! - one time signature (the last) for the whole part, and one transposition (the last);
//! - attached named marks matched as substrings (`\trillflat` is also `trill`, `\staccatissimo`
//!   also `staccato`); `\breathe` only when detached.

use crate::ast::*;
use crate::pitch::Pitch;
use crate::rational::Q;
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};

/// The names the old reader took as marks (`_MARKS`).
const PY_MARKS: [&str; 19] = [
    "prall",
    "trill",
    "fermata",
    "staccato",
    "accent",
    "tenuto",
    "mordent",
    "turn",
    "marcato",
    "staccatissimo",
    "portato",
    "downbow",
    "upbow",
    "glissando",
    "open",
    "flageolet",
    "trillflat",
    "trillsharp",
    "trillnatural",
];

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case")]
pub enum Origin {
    /// `@{ }` on the note
    Inline,
    /// an `@span{ }` around it
    Span,
    /// an `\edits` line (its index in the part's edit lines, counted over every block)
    Edit { line: usize },
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Field {
    pub attr: Attr,
    pub origin: Origin,
}

/// A note as played.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Played {
    /// sounding (the top note of a chord)
    pub midi: i32,
    pub onset: Q,
    pub beats: Q,
    /// the played bar (repeats unfolded; the old reader's numbering)
    pub bar: i64,
    pub beat: Q,
    pub slurred: bool,
    pub marks: BTreeSet<String>,
    pub index: usize,
    pub block: usize,
    pub rep: usize,
    pub rest_before: Q,
    /// sounding, top first
    pub chord: Vec<i32>,
    /// the written top note
    pub written: i32,
    /// the written note: its address (written bar numbers) and spelled pitch
    pub address: (i64, u32),
    /// the written position (quarters; repeats not unfolded)
    pub wpos: Q,
    pub pitch: Pitch,
    /// written chord members (top first) with the touched mark
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub members: Vec<(Pitch, bool)>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub grace: Option<GraceKind>,
    /// the written value as printed when it differs from `beats` (tuplets, graces)
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub written_beats: Option<Q>,
    /// the written events merged into it (a tie's continuations)
    pub wids: Vec<usize>,
    /// the continuations' addresses
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub tied: Vec<(i64, u32)>,
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub fields: Vec<Field>,
}

/// An edit at a position (`12@1/2`), not on a note.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct AtEdit {
    /// quarters from the start, written timeline
    pub at: Q,
    pub bar: i64,
    pub beat: Q,
    pub fields: Vec<Field>,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Finding {
    /// "error" | "warning" | "info"
    pub level: String,
    pub part: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub address: Option<String>,
    pub message: String,
}

impl Finding {
    pub fn new(level: &str, part: &str, address: Option<String>, message: String) -> Self {
        Finding {
            level: level.into(),
            part: part.into(),
            address,
            message,
        }
    }
}

/// A part, unfolded.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Movement {
    pub name: String,
    /// the last time signature (the old reader's); `meter` has them all
    pub time_sig: (u32, u32),
    pub partial: Q,
    pub transposition: i32,
    pub clef: String,
    /// the first tempo mark: (unit in quarters, bpm, words)
    pub tempo: Option<(Option<Q>, Option<u32>, String)>,
    pub bar_errors: Vec<String>,
    pub notes: Vec<Played>,
    /// (written start in quarters, bar length in quarters, the first bar number from there),
    /// numbered from 1 (an upbeat 0)
    pub meter: Vec<(Q, Q, i64)>,
    /// printed bar numbers are the meter's plus this (the header's `first_bar=` less 1)
    #[serde(default)]
    pub bar_offset: i64,
    /// the key signatures: (written position, tonic, mode)
    pub keys: Vec<(Q, Pitch, String)>,
    /// tempo marks: (written position, unit, bpm, words)
    pub tempi: Vec<(Q, Option<Q>, Option<u32>, String)>,
    pub at_edits: Vec<AtEdit>,
    pub whole_part: Vec<Field>,
    pub findings: Vec<Finding>,
}

#[derive(Clone, Debug)]
struct Ev {
    wid: usize,
    check: bool,
    midi: Option<i32>,
    beats: Q,
    written: Option<Q>,
    tie: bool,
    slur_start: bool,
    slur_end: bool,
    marks: BTreeSet<String>,
    chord: Vec<i32>,
    members: Vec<(Pitch, bool)>,
    pitch: Option<Pitch>,
    grace: Option<GraceKind>,
    fields: Vec<Field>,
    /// the written position (for addresses), filled after flattening
    wpos: Q,
}

impl Ev {
    fn check() -> Ev {
        Ev {
            wid: usize::MAX,
            check: true,
            midi: None,
            beats: Q::ZERO,
            written: None,
            tie: false,
            slur_start: false,
            slur_end: false,
            marks: BTreeSet::new(),
            chord: vec![],
            members: vec![],
            pitch: None,
            grace: None,
            fields: vec![],
            wpos: Q::ZERO,
        }
    }
}

struct Block {
    events: Vec<Ev>,
    times: u32,
    alternatives: Vec<Vec<Ev>>,
}

struct Flat<'a> {
    compat: bool,
    name: &'a str,
    prev: Q,
    time_sig: (u32, u32),
    partial: Q,
    transposition: i32,
    clef: String,
    tempo: Option<(Option<Q>, Option<u32>, String)>,
    pending: BTreeSet<String>,
    next_wid: usize,
    /// written-order markers: (index of the next event in written order, what changed)
    timeline: Vec<Change>,
    findings: Vec<Finding>,
    /// where the current brace group starts in its output (the old reader's `mark_last` looks
    /// only inside the group)
    base: usize,
}

#[derive(Clone, Debug)]
enum Change {
    Time(usize, u32, u32),
    Partial(usize),
    Key(usize, Pitch, String),
    Tempo(usize, Option<Q>, Option<u32>, String),
    Transpose(usize, i32),
}

fn named_marks(name: &str, dir: Option<Dir>, detached: bool, compat: bool) -> Vec<String> {
    if compat {
        if detached && dir.is_none() {
            return if PY_MARKS.contains(&name) || name == "breathe" {
                vec![name.to_string()]
            } else {
                vec![]
            };
        }
        return PY_MARKS
            .iter()
            .filter(|k| name.starts_with(*k))
            .map(|k| k.to_string())
            .collect();
    }
    vec![name.to_string()]
}

/// The marks of a post list, and the slur / tie flags; `on_rest` posts that the old reader
/// moved are returned separately.
fn posts_of(
    posts: &[Post],
    on_rest: bool,
    compat: bool,
) -> (BTreeSet<String>, [bool; 3], Vec<Post>) {
    let mut marks = BTreeSet::new();
    let mut flags = [false; 3]; // tie, slur start, slur end
    let mut moved = vec![];
    for p in posts {
        let structural = matches!(p.mark, Mark::Tie | Mark::SlurStart | Mark::SlurEnd);
        if compat && on_rest && (p.detached || structural) {
            moved.push(p.clone());
            continue;
        }
        match &p.mark {
            Mark::Tie => flags[0] = true,
            Mark::SlurStart => flags[1] = true,
            Mark::SlurEnd => flags[2] = true,
            Mark::PhrasingStart | Mark::PhrasingEnd | Mark::BeamStart | Mark::BeamEnd => {}
            Mark::Short { sign, .. } => {
                if let Some(n) = short_name(*sign)
                    && !(compat && *sign == '+')
                {
                    marks.insert(n.to_string());
                }
            }
            Mark::Named { dir, name } => {
                marks.extend(named_marks(name, *dir, p.detached, compat));
            }
            Mark::Dynamic { name } => {
                marks.insert(format!("dyn:{name}"));
            }
            Mark::Hairpin { sign } => {
                marks.insert(
                    match sign {
                        '<' => "hairpin:<",
                        '>' => "hairpin:>",
                        _ => "hairpin:end",
                    }
                    .to_string(),
                );
            }
            Mark::Text { text, .. } => {
                marks.insert(format!("text:{text}"));
            }
            Mark::Fingering { finger, .. } => {
                if !compat {
                    marks.insert(format!("finger:{finger}"));
                }
            }
            Mark::Tremolo { n } => {
                marks.insert(format!("trem:{n}"));
            }
        }
    }
    (marks, flags, moved)
}

impl<'a> Flat<'a> {
    fn wid(&mut self) -> usize {
        self.next_wid += 1;
        self.next_wid - 1
    }

    /// Run `inner` as a brace group starting at `base` in its output.
    fn group(&mut self, base: usize, inner: impl FnOnce(&mut Self)) {
        let saved = std::mem::replace(&mut self.base, base);
        inner(self);
        self.base = saved;
    }

    fn take_pending(&mut self, e: &mut Ev) {
        if !self.pending.is_empty() {
            e.marks.extend(std::mem::take(&mut self.pending));
        }
    }

    /// The old reader's `mark_last`: onto the last note of the sequence so far.
    fn move_to_last(&self, seq: &mut [Ev], moved: &[Post]) {
        let Some(last) = seq.iter_mut().rev().find(|e| e.midi.is_some()) else {
            return;
        };
        for p in moved {
            match &p.mark {
                Mark::Tie => last.tie = true,
                Mark::SlurStart => last.slur_start = true,
                Mark::SlurEnd => last.slur_end = true,
                Mark::Named { dir, name } => {
                    last.marks
                        .extend(named_marks(name, *dir, p.detached, self.compat));
                }
                _ => {
                    let (m, _, _) = posts_of(std::slice::from_ref(p), false, self.compat);
                    last.marks.extend(m);
                }
            }
        }
    }

    fn seq(
        &mut self,
        items: &[Item],
        scale: Q,
        grace: Option<GraceKind>,
        span: &[Attr],
        out: &mut Vec<Ev>,
        blocks: Option<&mut Vec<Block>>,
    ) {
        let mut blocks = blocks;
        for it in items {
            match it {
                Item::Note(n) => {
                    let d0 = n.dur.map_or(self.prev, |d| d.quarters());
                    self.prev = d0;
                    let d = scaled(d0, &n.mult);
                    let (marks, f, _) = posts_of(&n.posts, false, self.compat);
                    let mut e = Ev {
                        wid: self.wid(),
                        midi: Some(n.pitch.midi()),
                        beats: d,
                        tie: f[0],
                        slur_start: f[1],
                        slur_end: f[2],
                        marks,
                        pitch: Some(n.pitch),
                        ..Ev::check()
                    };
                    e.check = false;
                    self.finish_event(&mut e, &n.attrs, span, scale, grace);
                    out.push(e);
                }
                Item::Chord(c) => {
                    let d0 = c.dur.map_or(self.prev, |d| d.quarters());
                    self.prev = d0;
                    let d = scaled(d0, &c.mult);
                    let (mut marks, f, _) = posts_of(&c.posts, false, self.compat);
                    let mut members: Vec<(Pitch, bool)> =
                        c.members.iter().map(|m| (m.pitch, m.harmonic)).collect();
                    members.sort_by_key(|(p, _)| std::cmp::Reverse(p.midi()));
                    let touched: Vec<i32> = members
                        .iter()
                        .filter(|(_, h)| *h)
                        .map(|(p, _)| p.midi())
                        .collect();
                    if !touched.is_empty() {
                        marks.insert("harmonic".into());
                        for t in &touched {
                            marks.insert(format!("touch:{t}"));
                        }
                    }
                    let chord: Vec<i32> = members.iter().map(|(p, _)| p.midi()).collect();
                    let mut e = Ev {
                        wid: self.wid(),
                        midi: Some(chord[0]),
                        beats: d,
                        tie: f[0],
                        slur_start: f[1],
                        slur_end: f[2],
                        marks,
                        chord,
                        pitch: Some(members[0].0),
                        members,
                        ..Ev::check()
                    };
                    e.check = false;
                    self.finish_event(&mut e, &c.attrs, span, scale, grace);
                    out.push(e);
                }
                Item::Rest(r) => {
                    let d0 = r.dur.map_or(self.prev, |d| d.quarters());
                    self.prev = d0;
                    let d = scaled(d0, &r.mult);
                    let (marks, f, moved) = posts_of(&r.posts, true, self.compat);
                    if self.compat {
                        let base = self.base.min(out.len());
                        self.move_to_last(&mut out[base..], &moved);
                    }
                    let mut e = Ev {
                        wid: self.wid(),
                        beats: d,
                        marks,
                        slur_start: f[1],
                        slur_end: f[2],
                        ..Ev::check()
                    };
                    e.check = false;
                    self.finish_event(&mut e, &r.attrs, &[], scale, grace);
                    out.push(e);
                }
                Item::Bar => out.push(Ev::check()),
                Item::Comment { .. } | Item::Command { .. } | Item::BarLine { .. } => {}
                Item::Mark { label } => {
                    let l = label.clone().unwrap_or_else(|| "next".into());
                    self.pending.insert(format!("rehearsal:{l}"));
                }
                Item::Clef { name } => {
                    if self.clef.is_empty() {
                        self.clef = name.clone();
                    }
                }
                Item::Key { tonic, mode } => {
                    let k = self.next_wid;
                    self.timeline.push(Change::Key(k, *tonic, mode.clone()));
                }
                Item::Time { num, den } => {
                    self.time_sig = (*num, *den);
                    let k = self.next_wid;
                    self.timeline.push(Change::Time(k, *num, *den));
                }
                Item::Partial { dur, mult } => {
                    self.partial = scaled(dur.quarters(), mult);
                    let k = self.next_wid;
                    self.timeline.push(Change::Partial(k));
                }
                Item::Transposition { pitch } => {
                    self.transposition = pitch.midi() - 60;
                    let k = self.next_wid;
                    self.timeline.push(Change::Transpose(k, self.transposition));
                }
                Item::Tempo { text, unit, bpm } => {
                    let u = unit.map(|u| u.quarters());
                    let words = text.clone().unwrap_or_default();
                    if self.tempo.is_none() {
                        self.tempo = Some((u, *bpm, words.clone()));
                    }
                    let label = match (u, bpm) {
                        (Some(u), Some(b)) => format!("{u}={b}"),
                        _ => String::new(),
                    };
                    let mut m = format!("tempo:{label}");
                    if !words.is_empty() {
                        m.push(':');
                        m.push_str(&words);
                    }
                    self.pending.insert(m);
                    let k = self.next_wid;
                    self.timeline.push(Change::Tempo(k, u, *bpm, words));
                }
                Item::Tuplet {
                    num,
                    den,
                    times,
                    items,
                } => {
                    let ratio = if *times {
                        Q::new(*num as i64, *den as i64)
                    } else {
                        Q::new(*den as i64, *num as i64)
                    };
                    self.group(out.len(), |f| {
                        f.seq(items, scale * ratio, grace, span, out, None)
                    });
                }
                Item::Grace { grace: g, items } => {
                    self.group(out.len(), |f| {
                        f.seq(items, scale, Some(*g), span, out, None)
                    });
                }
                Item::Group { items } => {
                    self.group(out.len(), |f| f.seq(items, scale, grace, span, out, None))
                }
                Item::Span { attrs, items } => {
                    let mut s = span.to_vec();
                    s.extend(attrs.iter().cloned());
                    self.seq(items, scale, grace, &s, out, None);
                }
                Item::Unfold { times, items } => {
                    let mut body = vec![];
                    self.group(0, |f| f.seq(items, scale, grace, span, &mut body, None));
                    for k in 0..*times {
                        for e in &body {
                            let mut c = e.clone();
                            if k > 0 && !c.check {
                                c.wid = self.wid();
                            }
                            out.push(c);
                        }
                    }
                }
                Item::Volta {
                    times,
                    items,
                    alternatives,
                } => {
                    let Some(bl) = blocks.as_deref_mut() else {
                        self.findings.push(Finding::new(
                            "error",
                            self.name,
                            None,
                            "a \\repeat volta inside a group: only at the part's top level".into(),
                        ));
                        continue;
                    };
                    if !out.is_empty() {
                        bl.push(Block {
                            events: std::mem::take(out),
                            times: 1,
                            alternatives: vec![],
                        });
                    }
                    let mut body = vec![];
                    self.group(0, |f| f.seq(items, scale, grace, span, &mut body, None));
                    let mut alts = vec![];
                    for a in alternatives {
                        let mut ev = vec![];
                        self.group(0, |f| f.seq(a, scale, grace, span, &mut ev, None));
                        alts.push(ev);
                    }
                    bl.push(Block {
                        events: body,
                        times: *times,
                        alternatives: alts,
                    });
                }
            }
        }
    }

    fn finish_event(
        &mut self,
        e: &mut Ev,
        attrs: &[Attr],
        span: &[Attr],
        scale: Q,
        grace: Option<GraceKind>,
    ) {
        if scale != Q::ONE {
            e.written = Some(e.beats);
            e.beats = e.beats * scale;
        }
        if let Some(g) = grace {
            e.written = Some(e.written.unwrap_or(e.beats));
            e.beats = Q::ZERO;
            e.marks.insert(g.name().into());
            e.grace = Some(g);
        }
        self.take_pending(e);
        for a in span {
            if e.midi.is_some() {
                e.fields.push(Field {
                    attr: a.clone(),
                    origin: Origin::Span,
                });
            }
        }
        for a in attrs {
            e.fields.push(Field {
                attr: a.clone(),
                origin: Origin::Inline,
            });
        }
    }
}

/// A value times its multipliers.
fn scaled(d: Q, mult: &[(u32, u32)]) -> Q {
    mult.iter()
        .fold(d, |d, (a, b)| d * Q::new(*a as i64, *b as i64))
}

/// Bar lengths over the written timeline: (start, bar length, first bar number).
fn meter_of(segments: &[(Q, Q)], partial: Q) -> Vec<(Q, Q, i64)> {
    let mut out: Vec<(Q, Q, i64)> = vec![];
    for &(start, len) in segments {
        let bar = match out.last() {
            None => {
                if start.is_zero() && !partial.is_zero() {
                    // the upbeat is bar 0; bar 1 starts after it
                    out.push((Q::ZERO, len, 0));
                    out.push((partial, len, 1));
                    continue;
                }
                1
            }
            Some(&(s0, l0, b0)) => b0 + ((start - s0) / l0).floor(),
        };
        if let Some(last) = out.last_mut()
            && last.0 == start
        {
            *last = (start, len, last.2);
            continue;
        }
        out.push((start, len, bar));
    }
    if out.is_empty() {
        out.push((Q::ZERO, Q::int(4), 1));
    }
    out
}

/// (bar, beat) of a written position.
pub fn place_in(meter: &[(Q, Q, i64)], t: Q) -> (i64, Q) {
    let mut seg = meter[0];
    for &m in meter {
        if m.0 <= t {
            seg = m;
        }
    }
    let (s, l, b) = seg;
    if b == 0 {
        // the upbeat: it ends where bar 1 starts
        let end = meter.get(1).map_or(l, |m| m.0);
        return (0, l - end + (t - s));
    }
    let k = ((t - s) / l).floor();
    (b + k, t - s - l * Q::int(k))
}

/// Unfold one part. `repeats[k]`: whether the k-th repeat is taken (default all).
pub fn unfold(
    doc: &Doc,
    part: &str,
    compat: bool,
    repeats: Option<&[bool]>,
) -> Result<Movement, String> {
    let items = doc
        .part_items(part)
        .ok_or_else(|| format!("no part {part:?}"))?;
    let mut f = Flat {
        compat,
        name: part,
        prev: Q::ONE,
        time_sig: (4, 4),
        partial: Q::ZERO,
        transposition: 0,
        clef: String::new(),
        tempo: None,
        pending: BTreeSet::new(),
        next_wid: 0,
        timeline: vec![],
        findings: vec![],
        base: 0,
    };
    let mut blocks: Vec<Block> = vec![];
    let mut rest: Vec<Ev> = vec![];
    f.seq(items, Q::ONE, None, &[], &mut rest, Some(&mut blocks));
    if !rest.is_empty() {
        blocks.push(Block {
            events: rest,
            times: 1,
            alternatives: vec![],
        });
    }
    let bar_beats = Q::new(4 * f.time_sig.0 as i64, f.time_sig.1 as i64);
    let partial = f.partial;

    // the written timeline (bodies once, each alternative once), its meter, the addresses
    let mut written: Vec<&mut Ev> = vec![];
    for b in blocks.iter_mut() {
        written.extend(b.events.iter_mut());
        for a in b.alternatives.iter_mut() {
            written.extend(a.iter_mut());
        }
    }
    let mut t = Q::ZERO;
    let mut segments: Vec<(Q, Q)> = vec![];
    let mut keys = vec![];
    let mut tempi = vec![];
    let mut transpose_at: Vec<(usize, i32)> = vec![];
    let mut ci = 0;
    let changes = f.timeline.clone();
    for e in written.iter_mut() {
        while ci < changes.len() {
            let at = match &changes[ci] {
                Change::Time(k, ..)
                | Change::Partial(k)
                | Change::Key(k, ..)
                | Change::Tempo(k, ..)
                | Change::Transpose(k, ..) => *k,
            };
            if e.check || at > e.wid {
                break;
            }
            match &changes[ci] {
                Change::Time(_, n, d) => {
                    segments.push((t, Q::new(4 * *n as i64, *d as i64)));
                }
                Change::Partial(..) => {}
                Change::Key(_, p, m) => keys.push((t, *p, m.clone())),
                Change::Tempo(_, u, b, w) => tempi.push((t, *u, *b, w.clone())),
                Change::Transpose(k, v) => transpose_at.push((*k, *v)),
            }
            ci += 1;
        }
        e.wpos = t;
        t += e.beats;
    }
    // changes after the last event (a trailing \time) still count
    for c in &changes[ci..] {
        if let Change::Time(_, n, d) = c {
            segments.push((t, Q::new(4 * *n as i64, *d as i64)));
        }
    }
    if segments.is_empty() || !segments[0].0.is_zero() {
        segments.insert(0, (Q::ZERO, Q::int(4)));
    }
    let meter = if compat {
        meter_of(&[(Q::ZERO, bar_beats)], partial)
    } else {
        meter_of(&segments, partial)
    };
    let mut findings = std::mem::take(&mut f.findings);
    // an excerpt's first printed bar number
    let mut bar_offset = 0;
    if !compat
        && let Some(v) = doc
            .header_parts()
            .into_iter()
            .find(|p| p.0 == part)
            .and_then(|p| p.2.iter().find(|a| a.key == "first_bar"))
            .and_then(|a| a.value.clone())
    {
        match v.parse::<i64>() {
            Ok(b) => bar_offset = b - 1,
            Err(_) => findings.push(Finding::new(
                "error",
                part,
                None,
                format!("first_bar={v}: a bar number"),
            )),
        }
    }
    if !compat {
        for &(s, _) in segments.iter().skip(1) {
            let (_, beat) = place_in(&meter, s);
            if !beat.is_zero() {
                findings.push(Finding::new(
                    "warning",
                    part,
                    None,
                    format!("a time signature {beat} quarters into a bar"),
                ));
            }
        }
    }
    // addresses: n counts the written notes and chords of a bar, graces included
    let mut address: BTreeMap<usize, (i64, u32)> = BTreeMap::new();
    let mut count: BTreeMap<i64, u32> = BTreeMap::new();
    for e in written.iter() {
        if e.check || e.midi.is_none() {
            continue;
        }
        let (bar, _) = place_in(&meter, e.wpos);
        let bar = bar + bar_offset;
        let n = count.entry(bar).or_insert(0);
        *n += 1;
        address.insert(e.wid, (bar, *n));
    }
    drop(written);

    // the old reader's bar checks (first time through)
    let place_py = |t: Q| -> (i64, Q) {
        if t < partial {
            return (0, bar_beats - partial + t);
        }
        let u = t - partial;
        let k = (u / bar_beats).floor();
        (k + 1, u - bar_beats * Q::int(k))
    };
    let plays = plays(&blocks, repeats)?;
    let mut bar_errors = vec![];
    {
        let mut t = Q::ZERO;
        let mut n = 0;
        for (_, rep, events) in &plays {
            if *rep != 0 {
                continue;
            }
            for e in events {
                if e.check {
                    n += 1;
                    let (bar, beat) = if compat {
                        place_py(t)
                    } else {
                        place_in(&meter, t)
                    };
                    if !beat.is_zero() && t != partial {
                        bar_errors.push(format!(
                            "{part}: bar check {n} (after bar {bar}): {beat} quarters into the bar, not on a barline"
                        ));
                    }
                }
                t += e.beats;
            }
        }
    }

    // the played notes
    let trans_final = f.transposition;
    let trans_of = |wid: usize| -> i32 {
        if compat {
            return trans_final;
        }
        let mut v = 0;
        for &(k, tv) in &transpose_at {
            if k <= wid {
                v = tv;
            }
        }
        v
    };
    let mut notes: Vec<Played> = vec![];
    let mut t = Q::ZERO;
    let mut pending: Option<usize> = None;
    let mut in_slur = false;
    let mut start_next = false;
    let mut rest_q = Q::ZERO;
    let mut carry: BTreeSet<String> = BTreeSet::new();
    for (b, rep, events) in &plays {
        for e in events {
            if e.check {
                continue;
            }
            let Some(m) = e.midi else {
                t += e.beats;
                rest_q += e.beats;
                pending = None;
                carry.extend(e.marks.iter().cloned());
                if !compat && e.slur_start {
                    start_next = true;
                }
                if !compat && e.slur_end {
                    in_slur = false;
                }
                continue;
            };
            let merge = pending.is_some_and(|k| notes[k].written == m);
            if merge {
                let k = pending.unwrap();
                notes[k].beats += e.beats;
                notes[k].marks.extend(e.marks.iter().cloned());
                notes[k].wids.push(e.wid);
                if let Some(a) = address.get(&e.wid) {
                    notes[k].tied.push(*a);
                }
                notes[k].fields.extend(e.fields.iter().cloned());
            } else {
                let (bar, beat) = place_py(t);
                let tr = trans_of(e.wid);
                let mut marks = e.marks.clone();
                marks.extend(std::mem::take(&mut carry));
                notes.push(Played {
                    midi: m + tr,
                    onset: t,
                    beats: e.beats,
                    bar,
                    beat,
                    slurred: in_slur && !notes.is_empty(),
                    marks,
                    index: notes.len(),
                    block: *b,
                    rep: *rep,
                    rest_before: rest_q,
                    chord: e.chord.iter().map(|p| p + tr).collect(),
                    written: m,
                    address: address.get(&e.wid).copied().unwrap_or((0, 0)),
                    wpos: e.wpos,
                    pitch: e.pitch.unwrap(),
                    members: e.members.clone(),
                    grace: e.grace,
                    written_beats: e.written,
                    wids: vec![e.wid],
                    tied: vec![],
                    fields: e.fields.clone(),
                });
                pending = Some(notes.len() - 1);
                rest_q = Q::ZERO;
            }
            if start_next {
                in_slur = true;
                start_next = false;
            }
            if e.slur_start {
                in_slur = true;
            }
            if e.slur_end {
                in_slur = false;
            }
            t += e.beats;
            if !e.tie {
                pending = None;
            }
        }
    }

    let mut mv = Movement {
        name: part.to_string(),
        time_sig: f.time_sig,
        partial,
        transposition: trans_final,
        clef: f.clef,
        tempo: f.tempo,
        bar_errors,
        notes,
        meter,
        bar_offset,
        keys,
        tempi,
        at_edits: vec![],
        whole_part: vec![],
        findings,
    };
    if !compat {
        apply_edits(doc, &mut mv);
    }
    Ok(mv)
}

type Plays<'a> = Vec<(usize, usize, Vec<&'a Ev>)>;

fn plays<'a>(blocks: &'a [Block], repeats: Option<&[bool]>) -> Result<Plays<'a>, String> {
    let mut out = vec![];
    let mut r = 0;
    for (b, blk) in blocks.iter().enumerate() {
        if blk.times == 1 {
            out.push((b, 0, blk.events.iter().collect()));
            continue;
        }
        let take = match repeats {
            None => true,
            Some(rs) => *rs
                .get(r)
                .ok_or_else(|| format!("repeat {r} not given in repeats"))?,
        };
        r += 1;
        let n = if take { blk.times } else { 1 };
        for k in 0..n {
            let mut ev: Vec<&Ev> = blk.events.iter().collect();
            if !blk.alternatives.is_empty() {
                let last = blk.alternatives.len() - 1;
                let i = if take { (k as usize).min(last) } else { last };
                ev.extend(blk.alternatives[i].iter());
            }
            out.push((b, k as usize, ev));
        }
    }
    Ok(out)
}

fn same_pitch(a: &Pitch, b: &Pitch) -> bool {
    a.step == b.step && a.alter == b.alter && a.octave == b.octave
}

/// The `\edits` blocks of this part onto its notes, positions and the whole part.
fn apply_edits(doc: &Doc, mv: &mut Movement) {
    let part = mv.name.clone();
    let mut line = 0usize;
    for t in &doc.items {
        let Top::Edits { part: p, lines } = t else {
            continue;
        };
        if *p != part {
            continue;
        }
        for l in lines {
            let EditLine::Edit {
                target,
                pitch,
                attrs,
                ..
            } = l
            else {
                continue;
            };
            let here = line;
            line += 1;
            let fields: Vec<Field> = attrs
                .iter()
                .map(|a| Field {
                    attr: a.clone(),
                    origin: Origin::Edit { line: here },
                })
                .collect();
            let addr = crate::format::target_ly(target);
            match target {
                Target::All => mv.whole_part.extend(fields),
                Target::At { bar, beat } => {
                    let inner = bar - mv.bar_offset;
                    let bar = &inner;
                    let first_bar_at = mv.meter.get(1).map(|m| m.0);
                    let at = mv
                        .meter
                        .iter()
                        .rev()
                        .find(|m| m.2 <= *bar)
                        .map(|&(s, l, b)| {
                            if b == 0 {
                                // the upbeat's beats count as its whole bar's (`place_in`):
                                // it starts `l - end` into it
                                let end = first_bar_at.unwrap_or(l);
                                s + *beat - (l - end)
                            } else {
                                s + l * Q::int(bar - b) + *beat
                            }
                        });
                    match at {
                        Some(at) => mv.at_edits.push(AtEdit {
                            at,
                            bar: *bar + mv.bar_offset,
                            beat: *beat,
                            fields,
                        }),
                        None => mv.findings.push(Finding::new(
                            "error",
                            &part,
                            Some(addr),
                            "no such bar".into(),
                        )),
                    }
                }
                _ => {
                    let in_target = |a: (i64, u32)| match target {
                        Target::Bars { from, to } => *from <= a.0 && a.0 <= *to,
                        Target::Note { bar, n } => a == (*bar, *n),
                        Target::Notes { from, to } => *from <= a && a <= *to,
                        _ => false,
                    };
                    let single = matches!(target, Target::Note { .. });
                    let mut hit = 0;
                    let mut guard_failed = None;
                    for note in mv.notes.iter_mut() {
                        if !in_target(note.address) && !note.tied.iter().any(|&a| in_target(a)) {
                            continue;
                        }
                        if let Some(p) = pitch
                            && !same_pitch(p, &note.pitch)
                        {
                            if single {
                                guard_failed = Some(note.pitch);
                            }
                            continue;
                        }
                        hit += 1;
                        note.fields.extend(fields.iter().cloned());
                    }
                    if let Some(found) = guard_failed {
                        mv.findings.push(Finding::new(
                            "error",
                            &part,
                            Some(addr),
                            format!(
                                "the edit expects {} but the note there is {}: not applied",
                                pitch.unwrap().ly(),
                                found.ly()
                            ),
                        ));
                    } else if hit == 0 {
                        mv.findings.push(Finding::new(
                            if single { "error" } else { "warning" },
                            &part,
                            Some(addr),
                            "the edit matches no note".into(),
                        ));
                    }
                }
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::parse::parse;

    fn mv(src: &str) -> Movement {
        let d = parse(&format!("t = {{ {src} }}")).unwrap();
        unfold(&d, "t", true, None).unwrap()
    }

    #[test]
    fn as_the_python_reader_on_its_own_tests() {
        // tests/performance/test_score_orchestral.py, case by case
        let cl = mv("\\time 3/8 \\transposition bes d''4. |");
        assert_eq!((cl.notes[0].midi, cl.notes[0].written), (72, 74));
        let m =
            mv("\\time 3/8 g'8( \\tuplet 5/4 { f'32 g' f' g' f' } e'8) | \\grace { d'16 } c'4. |");
        let midis: Vec<i32> = m.notes[..7].iter().map(|n| n.midi).collect();
        assert_eq!(midis, [67, 65, 67, 65, 67, 65, 64]);
        assert!(m.notes[1..6].iter().all(|n| n.beats == Q::new(1, 10)));
        assert_eq!(m.notes[6].onset, Q::ONE);
        assert_eq!(m.notes[7].beats, Q::ZERO);
        assert_eq!(m.notes[8].onset, Q::new(3, 2));
        assert!(m.bar_errors.is_empty());
        let m = mv(
            "\\time 3/8 \\repeat unfold 2 { r16 <g d'>16-.( <g d'>8.-. <g d'>16-.) | } <g, d>4. ~ | <g, d>4. |",
        );
        assert_eq!(m.notes.len(), 7);
        assert_eq!(m.notes[0].chord, [62, 55]);
        assert_eq!(m.notes[6].beats, Q::int(3));
        let m = mv("\\time 3/8 r8 c''8\\pp\\< d''8\\! | e''8)_\"dim.\" f''4->\\mf |");
        assert!(m.notes[0].marks.contains("dyn:pp") && m.notes[0].marks.contains("hairpin:<"));
        assert!(m.notes[2].marks.contains("text:dim."));
        let m = mv(
            "\\time 2/4 <b' b''>8 \\downbow <a' a''>8 \\downbow \\glissando e''8 \\open a''8 \\trill \\trillflat | <b' e''\\harmonic>4 d''4 \\upbow |",
        );
        assert!(m.notes[3].marks.contains("trill") && m.notes[3].marks.contains("trillflat"));
        assert_eq!(m.notes[4].chord, [76, 71]);
        assert!(m.notes[4].marks.contains("touch:76"));
        let m = mv("\\time 3/8 c'4. | d'4 | e'4. |");
        // the second bar a quarter short; the old reader doesn't resync, so the third reports too
        assert_eq!(m.bar_errors.len(), 2);
    }

    #[test]
    fn a_mark_after_a_rest_compat_and_native() {
        let d = parse("t = { \\time 2/4 a'4 r8 \\p b'8 | }").unwrap();
        let old = unfold(&d, "t", true, None).unwrap();
        assert!(old.notes[0].marks.contains("dyn:p"));
        let new = unfold(&d, "t", false, None).unwrap();
        assert!(!new.notes[0].marks.contains("dyn:p"));
        assert!(new.notes[1].marks.contains("dyn:p"));
    }

    #[test]
    fn addresses_guards_and_edits() {
        let d = parse(
            "t = { \\time 3/8 \\partial 8 d'8 | g'4( a'8) | bes'8. a'16 g'8 ~ | g'4. | }\n\
             \\edits t {\n  1.1 g' string=D\n  1.2 b' vib=molto\n  1-2 g' finger=1\n  2.3 g' bow=down\n  3.1 phrase\n  2@1/2 level=0.4\n  * tempo_bpm=60\n}\n",
        )
        .unwrap();
        let m = unfold(&d, "t", false, None).unwrap();
        assert_eq!(m.notes[0].address, (0, 1));
        assert_eq!(m.notes[1].address, (1, 1));
        let g = &m.notes[1];
        assert!(g.fields.iter().any(|f| f.attr.key == "string"));
        // a guard that fails, reported and not applied
        assert!(
            m.findings
                .iter()
                .any(|f| f.address.as_deref() == Some("1.2"))
        );
        assert!(!m.notes[2].fields.iter().any(|f| f.attr.key == "vib"));
        // a range with a filter: the two G4s of bars 2-3 (the tied one is one note)
        let with_finger: Vec<_> = m
            .notes
            .iter()
            .filter(|n| n.fields.iter().any(|f| f.attr.key == "finger"))
            .map(|n| n.address)
            .collect();
        assert_eq!(with_finger, [(1, 1), (2, 3)]);
        // an edit on a tie's continuation reaches its note
        assert!(
            m.notes
                .last()
                .unwrap()
                .fields
                .iter()
                .any(|f| f.attr.key == "phrase")
        );
        assert_eq!(m.at_edits[0].at, Q::new(1, 2) + Q::new(3, 2) + Q::new(1, 2));
        assert_eq!(m.whole_part.len(), 1);
    }
}
