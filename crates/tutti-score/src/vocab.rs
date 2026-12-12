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
        (Text, Some(_)) => {}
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
        assert!(check("x-study", Some("1")).is_ok());
    }
}
