//! The stored model: the document as written (docs/orchestration/SCORE_FORMAT.md "The model").
//!
//! A score file is a list of top-level items: comments, the `\tutti { }` header, one music
//! variable per part (`vnI = { ... }`: the written layer, with the extended layer's inline `@{ }`
//! and `@span{ } { }`), and `\edits part { }` blocks (edits addressed by `bar.n pitch`). What the
//! file doesn't read (`\version`, `\paper`, `\score`) is kept verbatim. Measures, spans,
//! addresses and positions are computed views of this tree (`unfold`); defaults and plans are
//! never stored (`fill`).

use crate::pitch::Pitch;
use crate::rational::Q;
use serde::{Deserialize, Serialize};

/// The format's name and version (major.minor).
pub const FORMAT: &str = "tutti-score 1.0";

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Doc {
    pub format: String,
    pub items: Vec<Top>,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case", deny_unknown_fields)]
pub enum Top {
    /// a line comment: the text after `%`, verbatim
    Comment {
        text: String,
    },
    /// one or more blank lines in the source (kept as one, so the formatter keeps paragraphs)
    Blank,
    Header {
        entries: Vec<HeaderEntry>,
    },
    Music {
        name: String,
        items: Vec<Item>,
    },
    Edits {
        part: String,
        lines: Vec<EditLine>,
    },
    /// a top-level construct the format doesn't read, verbatim (`\version "2.18.2"`, `\paper {}`)
    Raw {
        text: String,
    },
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case", deny_unknown_fields)]
pub enum HeaderEntry {
    Comment {
        text: String,
    },
    /// `key = "value"` (or a bare value)
    Field {
        key: String,
        value: String,
    },
    /// `part vnI violin section style=strings.default`
    Part {
        id: String,
        instrument: String,
        attrs: Vec<Attr>,
    },
}

/// A written value: `4.` is a dotted quarter (base 4, one dot).
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Dur {
    pub base: u32,
    pub dots: u8,
}

impl Dur {
    /// Its length in quarter notes.
    pub fn quarters(&self) -> Q {
        let base = Q::new(4, self.base as i64);
        let (mut out, mut add) = (base, base);
        for _ in 0..self.dots {
            add = add / Q::int(2);
            out += add;
        }
        out
    }

    pub fn ly(&self) -> String {
        format!("{}{}", self.base, ".".repeat(self.dots as usize))
    }
}

/// An extended field or edit: `key=value`, a bare `key` (a flag), `-key` (a written mark's
/// reading suppressed). Values are kept as written; the vocabulary types them.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Attr {
    pub key: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub value: Option<String>,
}

impl Attr {
    pub fn ly(&self) -> String {
        match &self.value {
            None => self.key.clone(),
            Some(v) if needs_quotes(v) => format!("{}=\"{}\"", self.key, v),
            Some(v) => format!("{}={}", self.key, v),
        }
    }
}

pub(crate) fn needs_quotes(v: &str) -> bool {
    v.is_empty()
        || v.chars()
            .any(|c| c.is_whitespace() || matches!(c, '"' | '{' | '}' | '%' | '='))
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Dir {
    /// `-`
    Neutral,
    /// `^`
    Up,
    /// `_`
    Down,
}

impl Dir {
    pub fn ch(self) -> char {
        match self {
            Dir::Neutral => '-',
            Dir::Up => '^',
            Dir::Down => '_',
        }
    }

    pub fn of(c: char) -> Option<Dir> {
        match c {
            '-' => Some(Dir::Neutral),
            '^' => Some(Dir::Up),
            '_' => Some(Dir::Down),
            _ => None,
        }
    }
}

/// A mark after a note, chord or rest. `detached`: written after whitespace (`c'4 \p`), not
/// joined to it (`c'4\p`); LilyPond attaches both to the event before, as this model does. The
/// old Python reader put a detached mark after a rest on the note before the rest
/// (`unfold`'s compat mode).
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Post {
    pub mark: Mark,
    #[serde(default, skip_serializing_if = "is_false")]
    pub detached: bool,
}

fn is_false(b: &bool) -> bool {
    !b
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case", deny_unknown_fields)]
pub enum Mark {
    Tie,
    SlurStart,
    SlurEnd,
    PhrasingStart,
    PhrasingEnd,
    BeamStart,
    BeamEnd,
    /// a shorthand articulation: `-.` staccato, `->` accent, `--` tenuto, `-^` marcato,
    /// `-!` staccatissimo, `-_` portato, `-+` stopped
    Short {
        dir: Dir,
        sign: char,
    },
    /// `\fermata`, `\trill`, `\downbow`, ... (optionally with a direction: `^\fermata`)
    Named {
        #[serde(default, skip_serializing_if = "Option::is_none")]
        dir: Option<Dir>,
        name: String,
    },
    /// `\p`, `\sfz`, ...
    Dynamic {
        name: String,
    },
    /// `\<` "<", `\>` ">", `\!` "!"
    Hairpin {
        sign: char,
    },
    /// `^"con sord."`; a bare string has no direction
    Text {
        #[serde(default, skip_serializing_if = "Option::is_none")]
        dir: Option<Dir>,
        text: String,
    },
    /// `-1` .. `-5`
    Fingering {
        dir: Dir,
        finger: u8,
    },
    /// `:32`
    Tremolo {
        n: u32,
    },
}

/// The shorthand signs and their names, as `tutti.performance.score._SHORT` (plus `+`).
pub const SHORT: [(char, &str); 7] = [
    ('.', "staccato"),
    ('>', "accent"),
    ('-', "tenuto"),
    ('^', "marcato"),
    ('!', "staccatissimo"),
    ('_', "portato"),
    ('+', "stopped"),
];

pub fn short_name(sign: char) -> Option<&'static str> {
    SHORT.iter().find(|(c, _)| *c == sign).map(|(_, n)| *n)
}

/// The dynamics the reader knows (`_DYNAMICS`).
pub const DYNAMICS: [&str; 17] = [
    "ppppp", "pppp", "ppp", "pp", "p", "mp", "mf", "f", "ff", "fff", "ffff", "fp", "sfz", "sfp",
    "sf", "fz", "rfz",
];

/// The named marks the reader knows (`_MARKS`, plus `breathe`, `stopped`, `snappizzicato`,
/// `arpeggio`, `espressivo`). Any other `\word` after a note is kept and reported.
pub const NAMED: [&str; 24] = [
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
    "breathe",
    "stopped",
    "snappizzicato",
    "arpeggio",
    "espressivo",
];

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Note {
    pub pitch: Pitch,
    /// None: the value before it carries on
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub dur: Option<Dur>,
    /// `*2/3`: duration multipliers (an exact length no written value has)
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub mult: Vec<(u32, u32)>,
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub posts: Vec<Post>,
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub attrs: Vec<Attr>,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ChordMember {
    pub pitch: Pitch,
    /// `\harmonic`: the touched note of an artificial harmonic
    #[serde(default, skip_serializing_if = "is_false")]
    pub harmonic: bool,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Chord {
    /// as written (low to high usually)
    pub members: Vec<ChordMember>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub dur: Option<Dur>,
    /// `*2/3`: duration multipliers (an exact length no written value has)
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub mult: Vec<(u32, u32)>,
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub posts: Vec<Post>,
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub attrs: Vec<Attr>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum RestKind {
    /// `r`
    Rest,
    /// `R`, a full-measure rest
    Measure,
    /// `s`, a spacer
    Skip,
}

impl RestKind {
    pub fn ch(self) -> char {
        match self {
            RestKind::Rest => 'r',
            RestKind::Measure => 'R',
            RestKind::Skip => 's',
        }
    }
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Rest {
    pub rest: RestKind,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub dur: Option<Dur>,
    /// `*6`, `*3/2`: multipliers
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub mult: Vec<(u32, u32)>,
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub posts: Vec<Post>,
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub attrs: Vec<Attr>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum GraceKind {
    Grace,
    Acciaccatura,
    Appoggiatura,
}

impl GraceKind {
    pub fn name(self) -> &'static str {
        match self {
            GraceKind::Grace => "grace",
            GraceKind::Acciaccatura => "acciaccatura",
            GraceKind::Appoggiatura => "appoggiatura",
        }
    }
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case", deny_unknown_fields)]
pub enum Item {
    Note(Note),
    Chord(Chord),
    Rest(Rest),
    /// a bar check `|`
    Bar,
    /// `trailing`: after something on the same line
    Comment {
        text: String,
        #[serde(default, skip_serializing_if = "is_false")]
        trailing: bool,
    },
    Clef {
        name: String,
    },
    Key {
        tonic: Pitch,
        mode: String,
    },
    Time {
        num: u32,
        den: u32,
    },
    Partial {
        dur: Dur,
        /// `\partial 4*8/75`: multipliers
        #[serde(default, skip_serializing_if = "Vec::is_empty")]
        mult: Vec<(u32, u32)>,
    },
    /// `\tempo "Commodo" 8 = 144`
    Tempo {
        #[serde(default, skip_serializing_if = "Option::is_none")]
        text: Option<String>,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        unit: Option<Dur>,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        bpm: Option<u32>,
    },
    /// `\mark "A"`; None: `\mark \default`
    Mark {
        #[serde(default, skip_serializing_if = "Option::is_none")]
        label: Option<String>,
    },
    Transposition {
        pitch: Pitch,
    },
    /// `\bar "|."`
    BarLine {
        glyph: String,
    },
    /// `\tuplet 5/4 { }` (`times` false) or `\times 4/5 { }`
    Tuplet {
        num: u32,
        den: u32,
        #[serde(default, skip_serializing_if = "is_false")]
        times: bool,
        items: Vec<Item>,
    },
    Grace {
        grace: GraceKind,
        items: Vec<Item>,
    },
    /// `\repeat unfold N { }`: written out
    Unfold {
        times: u32,
        items: Vec<Item>,
    },
    /// `\repeat volta N { } \alternative { { } { } }`
    Volta {
        times: u32,
        items: Vec<Item>,
        #[serde(default, skip_serializing_if = "Vec::is_empty")]
        alternatives: Vec<Vec<Item>>,
    },
    Group {
        items: Vec<Item>,
    },
    /// `@span{ key=value } { ... }`: extended fields on every note inside
    Span {
        attrs: Vec<Attr>,
        items: Vec<Item>,
    },
    /// a `\command` the format doesn't read (kept verbatim, reported)
    Command {
        name: String,
    },
}

/// What an edit addresses.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case", deny_unknown_fields)]
pub enum Target {
    /// `*`: the whole part
    All,
    /// `12` or `12-14`: whole bars (printed numbers; 0 is an upbeat)
    Bars { from: i64, to: i64 },
    /// `12.3`: the 3rd note of bar 12
    Note { bar: i64, n: u32 },
    /// `12.3-14.1`
    Notes { from: (i64, u32), to: (i64, u32) },
    /// `12@1/2`: a position, a beat (quarters) into bar 12
    At { bar: i64, beat: Q },
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case", deny_unknown_fields)]
pub enum EditLine {
    Comment {
        text: String,
    },
    Edit {
        target: Target,
        /// a guard for a note target, a filter for a range
        #[serde(default, skip_serializing_if = "Option::is_none")]
        pitch: Option<Pitch>,
        attrs: Vec<Attr>,
        #[serde(default, skip_serializing_if = "Option::is_none")]
        comment: Option<String>,
    },
}

impl Doc {
    /// The music variables by name, in file order.
    pub fn music(&self) -> impl Iterator<Item = (&str, &Vec<Item>)> {
        self.items.iter().filter_map(|t| match t {
            Top::Music { name, items } => Some((name.as_str(), items)),
            _ => None,
        })
    }

    pub fn part_items(&self, name: &str) -> Option<&Vec<Item>> {
        self.music().find(|(n, _)| *n == name).map(|(_, i)| i)
    }

    /// The header's parts (id, instrument, attrs).
    pub fn header_parts(&self) -> Vec<(&str, &str, &[Attr])> {
        let mut out = vec![];
        for t in &self.items {
            if let Top::Header { entries } = t {
                for e in entries {
                    if let HeaderEntry::Part {
                        id,
                        instrument,
                        attrs,
                    } = e
                    {
                        out.push((id.as_str(), instrument.as_str(), attrs.as_slice()));
                    }
                }
            }
        }
        out
    }

    pub fn header_field(&self, key: &str) -> Option<&str> {
        for t in &self.items {
            if let Top::Header { entries } = t {
                for e in entries {
                    if let HeaderEntry::Field { key: k, value } = e
                        && k == key
                    {
                        return Some(value);
                    }
                }
            }
        }
        None
    }

    /// Append the `\edits` blocks of a sidecar file (it may hold only edits and comments).
    pub fn merge_sidecar(&mut self, side: Doc) -> Result<(), String> {
        for t in side.items {
            match t {
                Top::Edits { .. } => self.items.push(t),
                Top::Comment { .. } | Top::Blank => {}
                _ => return Err("a sidecar holds only \\edits blocks and comments".into()),
            }
        }
        Ok(())
    }
}
