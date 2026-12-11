//! A written pitch as spelled: step, alteration, octave (scientific: C4 is middle C), and the
//! cautionary accidental. Read and written in LilyPond's Dutch names with absolute octaves
//! (`bes'` is B-flat 4, `cis''` C-sharp 5, `c` C3), as `tutti.performance.score` reads them.

use serde::{Deserialize, Serialize};

const STEPS: [u8; 7] = [0, 2, 4, 5, 7, 9, 11]; // c d e f g a b
const NAMES: [char; 7] = ['c', 'd', 'e', 'f', 'g', 'a', 'b'];

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Pitch {
    /// "C" .. "B"
    pub step: char,
    /// semitones: -2 double flat .. +2 double sharp
    pub alter: i8,
    /// scientific octave (middle C is C4)
    pub octave: i8,
    /// a printed reminder: "" none, "!" forced, "?" cautionary
    #[serde(default, skip_serializing_if = "Caution::is_none")]
    pub caution: Caution,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Caution {
    #[default]
    None,
    Forced,
    Cautionary,
}

impl Caution {
    pub fn is_none(&self) -> bool {
        *self == Caution::None
    }
}

impl Pitch {
    fn index(&self) -> usize {
        NAMES
            .iter()
            .position(|c| c.to_ascii_uppercase() == self.step)
            .expect("a step C..B")
    }

    pub fn midi(&self) -> i32 {
        12 * (self.octave as i32 + 1) + STEPS[self.index()] as i32 + self.alter as i32
    }

    /// Read a LilyPond pitch at the start of `s`; returns it and the bytes used. `s` must start
    /// with a letter a-g.
    pub fn read_ly(s: &str) -> Option<(Pitch, usize)> {
        let b = s.as_bytes();
        let letter = *b.first()? as char;
        NAMES.iter().position(|&c| c == letter)?;
        let mut i = 1;
        let mut alter: i8 = 0;
        let mut first = true;
        loop {
            let rest = &s[i..];
            if rest.starts_with("is") {
                alter += 1;
                i += 2;
            } else if rest.starts_with("es") {
                alter -= 1;
                i += 2;
            } else if first && (letter == 'e' || letter == 'a') && rest.starts_with('s') {
                alter -= 1; // es, as
                i += 1;
            } else {
                break;
            }
            first = false;
        }
        let mut octave: i8 = 3;
        while i < b.len() && (b[i] == b'\'' || b[i] == b',') {
            octave += if b[i] == b'\'' { 1 } else { -1 };
            i += 1;
        }
        let mut caution = Caution::None;
        if i < b.len() && (b[i] == b'!' || b[i] == b'?') {
            caution = if b[i] == b'!' {
                Caution::Forced
            } else {
                Caution::Cautionary
            };
            i += 1;
        }
        Some((
            Pitch {
                step: letter.to_ascii_uppercase(),
                alter,
                octave,
                caution,
            },
            i,
        ))
    }

    /// The whole of `s` as one pitch.
    pub fn parse_ly(s: &str) -> Option<Pitch> {
        let (p, n) = Pitch::read_ly(s)?;
        (n == s.len()).then_some(p)
    }

    /// LilyPond's spelling: `ees`, `aes`, `bes`, `cis`, octave marks, the reminder.
    pub fn ly(&self) -> String {
        let mut out = String::new();
        let l = NAMES[self.index()];
        out.push(l);
        for _ in 0..self.alter.max(0) {
            out.push_str("is");
        }
        for _ in 0..(-self.alter).max(0) {
            out.push_str("es");
        }
        let d = self.octave as i32 - 3;
        for _ in 0..d.max(0) {
            out.push('\'');
        }
        for _ in 0..(-d).max(0) {
            out.push(',');
        }
        match self.caution {
            Caution::Forced => out.push('!'),
            Caution::Cautionary => out.push('?'),
            Caution::None => {}
        }
        out
    }

    /// The scientific name, `Bb4`, `F#5` (the violin flags' spelling).
    pub fn name(&self) -> String {
        let acc = match self.alter {
            -2 => "bb",
            -1 => "b",
            1 => "#",
            2 => "##",
            _ => "",
        };
        format!("{}{}{}", self.step, acc, self.octave)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn dutch_names_as_the_python_reader() {
        for (s, m) in [
            ("c'", 60),
            ("bes'", 70),
            ("cis''", 73),
            ("ees''", 75),
            ("es''", 75),
            ("as", 56),
            ("aes", 56),
            ("eses'", 62),
            ("g,", 43),
            ("fis'''", 90),
            ("f''?", 77),
            ("c''!", 72),
        ] {
            let p = Pitch::parse_ly(s).unwrap_or_else(|| panic!("{s}"));
            assert_eq!(p.midi(), m, "{s}");
        }
        assert_eq!(Pitch::parse_ly("es''").unwrap().ly(), "ees''");
        assert_eq!(Pitch::parse_ly("f''?").unwrap().ly(), "f''?");
        assert_eq!(Pitch::parse_ly("bes'").unwrap().name(), "Bb4");
        assert!(Pitch::parse_ly("h'").is_none());
    }
}
