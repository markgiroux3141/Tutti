//! The vocabulary (docs/orchestration/SCORE_FORMAT.md "The vocabulary"): every key an edit or
//! an extended field may use, its layer, its value, what it means and how it prints. Terms are
//! added, never renamed. Written marks (`staccato`, `accent`, ...) are terms too: a bare mark
//! name adds the mark, `-name` keeps it printed but suppresses its reading.

use crate::ast::{DYNAMICS, NAMED, SHORT};
use crate::rational::Q;
use serde::Serialize;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Layer {
    /// printed as notation (an edit of it changes the print)
    Written,
    /// how it is played; printed only through its print form
    Extended,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Kind {
    Flag,
    Words(&'static [&'static str]),
    /// a number in the unit (SI unless the key says otherwise)
    Number(&'static str),
    Pitch,
    Text,
}

#[derive(Clone, Copy, Debug, Serialize)]
pub struct Term {
    pub key: &'static str,
    pub family: &'static str,
    pub layer: Layer,
    pub kind: Kind,
    pub meaning: &'static str,
    /// how a conventional score shows it; None: not printable
    pub print: Option<&'static str>,
}

const fn t(
    key: &'static str,
    family: &'static str,
    layer: Layer,
    kind: Kind,
    meaning: &'static str,
    print: Option<&'static str>,
) -> Term {
    Term {
        key,
        family,
        layer,
        kind,
        meaning,
        print,
    }
}

use Kind::*;
use Layer::*;

const DYN_WORDS: [&str; 18] = [
    "ppppp", "pppp", "ppp", "pp", "p", "mp", "mf", "f", "ff", "fff", "ffff", "fp", "sfz", "sfp",
    "sf", "fz", "rfz", "niente",
];

/// The most a vibrato's shape asks of the player's own swing (design: the players' measured
/// molto is x 1.4 to 1.7 of their median, `vibrato_rules.MOLTO`).
pub const VIB_SHAPE_MAX: f64 = 2.0;

/// A term whose value is a shape through its note: what the player does inside the note, as
/// `SHARE:X` points.
#[derive(Clone, Copy, Debug, Serialize)]
pub struct ShapeTerm {
    pub key: &'static str,
    /// the least and the most a point's X may be
    pub lo: f64,
    pub hi: f64,
    /// the X that leaves the player's own (what a note without the term plays, but for
    /// `vib_shape`, whose 1 is the player's depth from the finger's landing on, without the
    /// hand's own way in)
    pub own: f64,
    /// what X is, for a refusal
    pub what: &'static str,
}

/// The shapes a note can carry (the player's inputs `vibrato_shapes`, `vibrato_rate_shapes`,
/// `bow_place_shapes`, `bow_press_shapes`, `tremolo_rate_shapes`). The ranges:
///
/// - `vib_shape`: to [`VIB_SHAPE_MAX`];
/// - `vib_rate_shape`: x 0.75 to 1.35 of the note's rate. The top is the violinists'
///   measured molto, x 1.32 of their own rate (docs/strings/VIOLIN_PLAN.md, 257 notes;
///   `vibrato_rules.MOLTO`); the bottom is design, as far under (the four players' own,
///   `VIBRATO_HZ`, are 5.2 to 6.1 Hz: 3.9 to 8.2 Hz in all);
/// - `bow_place_shape`, `bow_press_shape`: the player's own marks' ends (sul ponticello, sul
///   tasto; flautando and its mirror);
/// - `trem_rate_shape`: x 0.3 to 1.1 of the tremolo's rate: Moelants 2004 (ICMPC8, 56
///   string players' tremolos and trills) found 3.5 to 15 strokes a second in all, and the
///   players' own unmeasured tremolos are 11.7 to 13.6 (`TREMOLO_RATE`): an unmeasured
///   tremolo is already near as fast as a player goes, so a shape mostly slows it.
pub const SHAPES: &[ShapeTerm] = &[
    ShapeTerm {
        key: "vib_shape",
        lo: 0.0,
        hi: VIB_SHAPE_MAX,
        own: 1.0,
        what: "the depth, x the player's own",
    },
    ShapeTerm {
        key: "vib_rate_shape",
        lo: 0.75,
        hi: 1.35,
        own: 1.0,
        what: "the rate, x the note's own",
    },
    ShapeTerm {
        key: "bow_place_shape",
        lo: -1.0,
        hi: 1.0,
        own: 0.0,
        what: "the bow's place, -1 sul ponticello, 0 the note's own, 1 sul tasto",
    },
    ShapeTerm {
        key: "bow_press_shape",
        lo: -1.0,
        hi: 1.0,
        own: 0.0,
        what: "the bow's pressure, -1 flautando's light fast bow, 0 the note's own, 1 as far the other way",
    },
    ShapeTerm {
        key: "trem_rate_shape",
        lo: 0.3,
        hi: 1.1,
        own: 1.0,
        what: "the tremolo's rate, x the note's own",
    },
];

pub fn shape_term(key: &str) -> Option<&'static ShapeTerm> {
    SHAPES.iter().find(|s| s.key == key)
}

/// A vibrato's shape through its note (`vib_shape`): `SHARE:X` points, the share of the note
/// (0 its start, 1 its end, not falling from point to point) and the depth against the
/// player's own (0 none, 1 the player's, to [`VIB_SHAPE_MAX`]). Straight between the points,
/// held before the first and after the last; two points at one share are a step.
pub fn shape(v: &str) -> Result<Vec<(f64, f64)>, String> {
    shape_of(&SHAPES[0], v)
}

/// A shape term's value read: its `SHARE:X` points, each X inside the term's range.
pub fn shape_of(term: &ShapeTerm, v: &str) -> Result<Vec<(f64, f64)>, String> {
    let mut out: Vec<(f64, f64)> = vec![];
    for w in v.split_whitespace() {
        let bad = || format!("{w:?}: SHARE:X (0.3:1 is X 1 at 0.3 of the note)");
        let (a, b) = w.split_once(':').ok_or_else(bad)?;
        let (share, x) = (number(a).ok_or_else(bad)?, number(b).ok_or_else(bad)?);
        if !(0.0..=1.0).contains(&share) {
            return Err(format!("{w:?}: a share of the note, 0 to 1"));
        }
        if !(term.lo..=term.hi).contains(&x) {
            return Err(format!("{w:?}: {} to {} ({})", term.lo, term.hi, term.what));
        }
        if out.last().is_some_and(|l| share < l.0) {
            return Err(format!(
                "{w:?}: the points go from the note's start to its end"
            ));
        }
        out.push((share, x));
    }
    if out.is_empty() {
        return Err("a shape needs a point (SHARE:X)".into());
    }
    Ok(out)
}

pub const TERMS: &[Term] = &[
    // ---- every family ----
    t(
        "dyn",
        "any",
        Written,
        Words(&DYN_WORDS),
        "a printed dynamic (niente: from or to nothing)",
        Some("the dynamic; niente as a circled hairpin end"),
    ),
    t(
        "hairpin",
        "any",
        Written,
        Words(&["<", ">", "end"]),
        "a printed hairpin from here",
        Some("the hairpin"),
    ),
    t(
        "level",
        "any",
        Extended,
        Number("0-1"),
        "the player's level (the velocity the dynamics map to)",
        None,
    ),
    t(
        "on_s",
        "any",
        Extended,
        Number("s"),
        "the note's onset in the take, seconds (a recording's timing)",
        None,
    ),
    t(
        "end_s",
        "any",
        Extended,
        Number("s"),
        "the note's end in the take, seconds",
        None,
    ),
    t(
        "on_ms",
        "any",
        Extended,
        Number("ms"),
        "the onset moved early (-) or late (+)",
        None,
    ),
    t(
        "len",
        "any",
        Extended,
        Number("share"),
        "the sounding length as a share of the written value",
        None,
    ),
    t(
        "phrase",
        "any",
        Extended,
        Number("bar"),
        "a phrase from here to the end of this bar (the timing rules' arc, Piece.phrases)",
        None,
    ),
    t(
        "section",
        "any",
        Extended,
        Text,
        "a named stretch for the analysis from here, NAME:LAST_BAR (Piece.sections)",
        None,
    ),
    t(
        "first_bar",
        "any",
        Extended,
        Number("bar"),
        "the first full bar's printed number (an excerpt; on the header's part line)",
        Some("the bar number"),
    ),
    t(
        "tempo",
        "any",
        Extended,
        Words(&["hidden"]),
        "the tempo mark's metronome is not printed (a typesetter's, provisional)",
        Some("the tempo words without the metronome"),
    ),
    t(
        "tempo_bpm",
        "any",
        Extended,
        Number("quarters a minute"),
        "the tempo played",
        None,
    ),
    t(
        "rall",
        "any",
        Extended,
        Number("factor"),
        "the tempo factor at the bar's end (from 1 at its start)",
        None,
    ),
    t(
        "tonic",
        "any",
        Extended,
        Pitch,
        "the passage's tonic from this bar on (the timing rules' melodic charge; where none, the key signature's)",
        None,
    ),
    t(
        "rubato",
        "any",
        Extended,
        Number("share"),
        "the phrase arc's depth (Todd 1992)",
        None,
    ),
    t(
        "swell_vel",
        "any",
        Extended,
        Number("level"),
        "a swell on long notes",
        None,
    ),
    t(
        "swell_min_s",
        "any",
        Extended,
        Number("s"),
        "the shortest note that swells",
        None,
    ),
    t(
        "grace_s",
        "any",
        Extended,
        Number("s"),
        "a grace note's length, taken before the beat",
        None,
    ),
    // ---- the bowed strings ----
    t(
        "string",
        "strings",
        Extended,
        Text,
        "the string the note is played on (a pin)",
        Some("\"sul X\" over the first note of a run"),
    ),
    t(
        "finger",
        "strings",
        Extended,
        Words(&["0", "1", "2", "3", "4", "T"]),
        "the stopping finger (0 open, T the cello's thumb)",
        Some("a fingering digit"),
    ),
    t(
        "position",
        "strings",
        Extended,
        Number("position"),
        "the hand's position",
        None,
    ),
    t(
        "slide",
        "strings",
        Extended,
        Words(&["none", "plain", "port", "B", "L", "gliss", "auto"]),
        "how the hand reaches this note: no slide, a plain shift, an expressive slide (port), by the old finger (B) or the new (L), a glissando; auto: an expressive slide wherever the fingering shifts a leap on one string (Piece.slides 'on')",
        Some("a line from the note before (port, gliss)"),
    ),
    t(
        "slide_s",
        "strings",
        Extended,
        Number("s"),
        "the slide's time",
        None,
    ),
    t(
        "vib",
        "strings",
        Extended,
        Words(&["molto", "non", "ord"]),
        "the vibrato's character",
        Some("\"molto vib.\" / \"senza vib.\" / \"ord.\""),
    ),
    t(
        "vib_hz",
        "strings",
        Extended,
        Number("Hz"),
        "the vibrato's rate",
        None,
    ),
    t(
        "vib_cents",
        "strings",
        Extended,
        Number("cents"),
        "the vibrato's half swing",
        None,
    ),
    t(
        "vib_shape",
        "strings",
        Extended,
        Text,
        "the vibrato's depth through the note against the player's own: SHARE:X points (the share of the note 0 to 1, the depth 0 none, 1 the player's, to 2), straight between, held before the first and after the last (\"0.3:0 0.7:1\": still, then grown in)",
        None,
    ),
    t(
        "vib_rate_shape",
        "strings",
        Extended,
        Text,
        "the vibrato's rate through the note against the note's own: SHARE:X points as vib_shape's, X a factor 0.75 to 1.35 (\"0:0.8 1:1.2\": quickening)",
        None,
    ),
    t(
        "vib_rise_s",
        "strings",
        Extended,
        Number("s"),
        "the vibrato's onset",
        None,
    ),
    t(
        "attack_x",
        "strings",
        Extended,
        Number("factor"),
        "how fast the bow comes into the note: a factor on the player's acceleration (a start from rest or a bow change), 1 the player's own",
        None,
    ),
    t(
        "start_x",
        "strings",
        Extended,
        Number("factor"),
        "how much weight the bow has when it sets off from rest: the start's force over the note's, eased to the note's once the bow is at speed (a rehearsed passage writes it); with it attack_x is taken as given",
        None,
    ),
    t(
        "landing_x",
        "strings",
        Extended,
        Number("factor"),
        "how long the stopping fingers take to land for the note: a factor on the player's landing time, 1 the player's own",
        None,
    ),
    t(
        "stroke",
        "strings",
        Extended,
        Words(&[
            "legato", "detache", "staccato", "martele", "portato", "spiccato", "ricochet", "pizz",
            "lh_pizz", "snap", "battuto", "tratto",
        ]),
        "the bow stroke or the plucking",
        Some(
            "its sign or word (dot, \"mart.\", \"spicc.\", \"ric.\", \"pizz.\", +, the snap sign, \"col legno\")",
        ),
    ),
    t(
        "spicc_height_m",
        "strings",
        Extended,
        Number("m"),
        "the spiccato's drop height",
        None,
    ),
    t(
        "contact",
        "strings",
        Extended,
        Words(&["ord", "ponticello", "tasto", "flautando"]),
        "the bow's contact",
        Some("\"sul pont.\" / \"sul tasto\" / \"flautando\" / \"ord.\""),
    ),
    t(
        "contact_beta",
        "strings",
        Extended,
        Number("share of the string"),
        "the bow's distance from the bridge",
        None,
    ),
    t(
        "bow_place_shape",
        "strings",
        Extended,
        Text,
        "the bow's place through the note: SHARE:X points as vib_shape's, X from -1 (sul ponticello) through 0 (the note's own place) to 1 (sul tasto); held to the next note, which returns to its own (\"0:0 1:-1\": drawn to the bridge)",
        None,
    ),
    t(
        "bow_press_shape",
        "strings",
        Extended,
        Text,
        "the bow's pressure through the note: SHARE:X points as vib_shape's, X from -1 (flautando's light fast bow) through 0 (the note's own) to 1 (as far the other way: heavy and slow); held to the next note, which returns to its own",
        None,
    ),
    t(
        "bow",
        "strings",
        Extended,
        Words(&["down", "up"]),
        "the bow's direction (a pin)",
        Some("the down-bow / up-bow sign"),
    ),
    t(
        "divide",
        "strings",
        Extended,
        Flag,
        "a new bow stroke from this note inside its slur (a slur longer than the bow, divided)",
        None,
    ),
    t(
        "bow_at",
        "strings",
        Extended,
        Number("0 frog .. 1 tip"),
        "where on the hair the stroke is",
        None,
    ),
    t(
        "trem",
        "strings",
        Extended,
        Words(&["unmeasured", "measured"]),
        "a bowed tremolo, as fast as the player strokes or measured",
        Some("slashes"),
    ),
    t(
        "trem_per_beat",
        "strings",
        Extended,
        Number("strokes a quarter"),
        "a measured tremolo's rate",
        Some("slashes of that value"),
    ),
    t(
        "trem_hz",
        "strings",
        Extended,
        Number("Hz"),
        "an unmeasured tremolo's rate",
        None,
    ),
    t(
        "trem_rate_shape",
        "strings",
        Extended,
        Text,
        "a bowed tremolo's rate through the note against its own: SHARE:X points as vib_shape's, X a factor 0.3 to 1.1 (\"0:0.4 1:1.1\": quickening to the player's fastest)",
        None,
    ),
    t(
        "trill_aux",
        "strings",
        Extended,
        Pitch,
        "the trill's upper note",
        Some("the trill's accidental"),
    ),
    t(
        "trill_per_beat",
        "strings",
        Extended,
        Number("notes a quarter"),
        "a measured trill",
        None,
    ),
    t(
        "trill_start",
        "strings",
        Extended,
        Words(&["main", "upper"]),
        "the trill starts on its note or the upper",
        None,
    ),
    t(
        "trill_ending",
        "strings",
        Extended,
        Words(&["plain", "nachschlag", "turn"]),
        "how the trill ends",
        None,
    ),
    t(
        "ftrem",
        "strings",
        Extended,
        Pitch,
        "a fingered tremolo with this note",
        Some("two-note slashes"),
    ),
    t(
        "ftrem_per_beat",
        "strings",
        Extended,
        Number("notes a quarter"),
        "a measured fingered tremolo",
        None,
    ),
    t(
        "hgliss",
        "strings",
        Extended,
        Pitch,
        "a harmonic glissando to this note",
        Some("a line with diamond heads"),
    ),
    t(
        "harmonic",
        "strings",
        Extended,
        Words(&["natural", "artificial"]),
        "the note as a harmonic",
        Some("o / a diamond head"),
    ),
    t(
        "chord",
        "strings",
        Extended,
        Words(&["double_stop", "divisi", "rolled"]),
        "how a chord is played",
        Some("\"div.\" for divisi"),
    ),
    t(
        "roll_s",
        "strings",
        Extended,
        Number("s"),
        "a rolled chord's spread",
        None,
    ),
    t(
        "mute",
        "strings",
        Extended,
        Words(&["on", "off"]),
        "the mute",
        Some("\"con sord.\" / \"senza sord.\""),
    ),
    // ---- the woodwinds (docs/woodwind/WR4_HANDOFF.md; the clarinet player's marks the
    // written layer has no word for: `clarinet_player.MARKS`) ----
    t(
        "tongue",
        "woodwind",
        Extended,
        Words(&["tongued", "breath", "leg", "flz"]),
        "how the note is started and carried: tongued (the player's own), by the breath alone \
         (a soft entrance, the tongue off the reed), legato-tongued (joined to the note before, \
         the tongue dabbing the reed), flutter-tongued",
        Some("\"flz.\" (flutter); the others unprinted"),
    ),
    t(
        "release",
        "woodwind",
        Extended,
        Words(&["tongue", "taper"]),
        "how the note ends: stopped by the tongue (the player's own), or tapered by the breath \
         (a note before a silence fading out)",
        None,
    ),
];

/// The written marks (a bare name adds one, `-name` suppresses its reading).
pub fn is_mark(name: &str) -> bool {
    SHORT.iter().any(|(_, n)| *n == name) || NAMED.contains(&name)
}

pub fn term(key: &str) -> Option<&'static Term> {
    TERMS.iter().find(|t| t.key == key)
}

/// Check one attribute's key and value against the vocabulary. Returns the term (None for a
/// written mark added or suppressed).
pub fn check(key: &str, value: Option<&str>) -> Result<Option<&'static Term>, String> {
    if let Some(m) = key.strip_prefix('-') {
        if is_mark(m) || DYNAMICS.contains(&m) || term(m).is_some() {
            if value.is_some() {
                return Err(format!("-{m} takes no value"));
            }
            return Ok(None);
        }
        return Err(format!("-{m}: not a mark or term"));
    }
    if value.is_none() && is_mark(key) {
        return Ok(None);
    }
    if let Some(x) = key.strip_prefix("x-") {
        let _ = x;
        return Ok(None);
    }
    let t = term(key).ok_or_else(|| format!("{key}: not in the vocabulary"))?;
    match (t.kind, value) {
        (Flag, None) => {}
        (Flag, Some(v)) if v == "true" || v == "false" => {}
        (Flag, Some(v)) => return Err(format!("{key} is a flag, not {v:?}")),
        (_, None) => return Err(format!("{key} needs a value")),
        (Words(ws), Some(v)) => {
            if !ws.contains(&v) {
                return Err(format!("{key}={v}: one of {}", ws.join(", ")));
            }
        }
        (Number(_), Some(v)) => {
            if v.parse::<f64>().is_err() && Q::parse(v).is_none() {
                return Err(format!("{key}={v}: a number"));
            }
        }
        (Pitch, Some(v)) => {
            if crate::pitch::Pitch::parse_ly(v).is_none() {
                return Err(format!("{key}={v}: a pitch (bes', cis'')"));
            }
        }
        (Text, Some(v)) => {
            if let Some(st) = shape_term(key) {
                shape_of(st, v).map_err(|e| format!("{key}: {e}"))?;
            }
        }
    }
    Ok(Some(t))
}

/// A number value (decimal or fraction).
pub fn number(v: &str) -> Option<f64> {
    v.parse::<f64>().ok().or_else(|| Q::parse(v).map(Q::to_f64))
}

pub fn pitch(v: &str) -> Option<crate::pitch::Pitch> {
    crate::pitch::Pitch::parse_ly(v)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn terms_are_unique_and_checked() {
        let mut keys: Vec<&str> = TERMS.iter().map(|t| t.key).collect();
        keys.sort();
        let n = keys.len();
        keys.dedup();
        assert_eq!(n, keys.len(), "a key twice");
        assert!(check("vib", Some("molto")).is_ok());
        assert!(check("vib", Some("lots")).is_err());
        assert!(check("vib_hz", Some("5.8")).is_ok());
        assert!(check("vib_hz", None).is_err());
        assert!(check("trill_aux", Some("c''")).is_ok());
        assert!(check("-accent", None).is_ok());
        assert!(check("accent", None).is_ok());
        assert!(check("phrase", Some("12")).is_ok());
        assert!(check("level", Some("1/3")).is_ok());
        assert!(check("bogus", Some("1")).is_err());
        assert_eq!(shape("0.3:0 0.7:1").unwrap(), vec![(0.3, 0.0), (0.7, 1.0)]);
        assert!(check("vib_shape", Some("0:0")).is_ok());
        assert!(check("vib_shape", Some("1/2:1.5 1/2:0")).is_ok());
        for bad in ["", "0.5", "0.7:1 0.3:0", "0.5:2.5", "1.2:1", "a:b"] {
            assert!(check("vib_shape", Some(bad)).is_err(), "{bad:?}");
        }
        // each shape has its own range
        assert!(check("vib_rate_shape", Some("0:0.8 1:1.2")).is_ok());
        assert!(check("vib_rate_shape", Some("0:0")).is_err());
        assert!(check("bow_place_shape", Some("0:0 1:-1")).is_ok());
        assert!(check("bow_place_shape", Some("0:1.5")).is_err());
        assert!(check("bow_press_shape", Some("0.5:1")).is_ok());
        assert!(check("bow_press_shape", Some("0.5:-2")).is_err());
        assert!(check("trem_rate_shape", Some("0:0.4 1:1.1")).is_ok());
        assert!(check("trem_rate_shape", Some("0:0.6 1:1.6")).is_err());
        assert!(check("vib_rate_shape", Some("0:0.6")).is_err());
        assert!(check("trem_rate_shape", Some("0:3")).is_err());
        for st in SHAPES {
            assert!(
                matches!(term(st.key).map(|t| t.kind), Some(Text)),
                "{}",
                st.key
            );
            assert!((st.lo..=st.hi).contains(&st.own));
        }
        assert!(check("x-study", Some("1")).is_ok());
    }
}
