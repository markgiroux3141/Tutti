//! The text form's reader (docs/orchestration/SCORE_FORMAT.md "The text form"): today's
//! LilyPond subset (`tutti.performance.score`) for the written layer, plus the header `\tutti`,
//! inline `@{ }`, `@span{ } { }` and `\edits part { }`. Errors carry the line and column.

use crate::ast::*;
use crate::pitch::Pitch;
use crate::rational::Q;
use std::fmt;

#[derive(Clone, Debug, PartialEq)]
pub struct ParseError {
    pub line: usize,
    pub col: usize,
    pub message: String,
}

impl fmt::Display for ParseError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}:{}: {}", self.line, self.col, self.message)
    }
}

impl std::error::Error for ParseError {}

type R<T> = Result<T, ParseError>;

/// Read a score file.
pub fn parse(text: &str) -> R<Doc> {
    let mut p = P::new(text);
    let items = p.top()?;
    let mut doc = Doc {
        format: FORMAT.to_string(),
        items,
    };
    if let Some(f) = doc.header_field("format") {
        check_format(f).map_err(|m| ParseError {
            line: 1,
            col: 1,
            message: m,
        })?;
        doc.format = f.to_string();
    }
    Ok(doc)
}

/// A file's format must be ours, at a major this reader knows and a minor not above its own.
pub fn check_format(f: &str) -> Result<(), String> {
    let v = f
        .strip_prefix("tutti-score ")
        .ok_or_else(|| format!("not a tutti-score file: format {f:?}"))?;
    let (maj, min) = v
        .split_once('.')
        .and_then(|(a, b)| Some((a.parse::<u32>().ok()?, b.parse::<u32>().ok()?)))
        .ok_or_else(|| format!("a format version is major.minor: {v:?}"))?;
    let ours = FORMAT.strip_prefix("tutti-score ").unwrap();
    let (omaj, omin) = ours.split_once('.').unwrap();
    let (omaj, omin): (u32, u32) = (omaj.parse().unwrap(), omin.parse().unwrap());
    if maj != omaj || min > omin {
        return Err(format!(
            "format {v} is newer than this reader's {ours} (or another major)"
        ));
    }
    Ok(())
}

struct P<'a> {
    s: &'a str,
    b: &'a [u8],
    i: usize,
    /// the line of the last token read (for trailing comments)
    last_line: usize,
}

fn is_word(c: u8) -> bool {
    c.is_ascii_alphanumeric() || c == b'_'
}

const STRUCTURAL: [&str; 15] = [
    "clef",
    "key",
    "time",
    "partial",
    "tempo",
    "mark",
    "transposition",
    "bar",
    "tuplet",
    "times",
    "grace",
    "acciaccatura",
    "appoggiatura",
    "repeat",
    "relative",
];

impl<'a> P<'a> {
    fn new(s: &'a str) -> Self {
        P {
            s,
            b: s.as_bytes(),
            i: 0,
            last_line: 0,
        }
    }

    fn line_col(&self, i: usize) -> (usize, usize) {
        let before = &self.s[..i.min(self.s.len())];
        let line = before.matches('\n').count() + 1;
        let col = before.rsplit('\n').next().map_or(0, |l| l.chars().count()) + 1;
        (line, col)
    }

    fn line(&self) -> usize {
        self.line_col(self.i).0
    }

    fn err<T>(&self, msg: impl Into<String>) -> R<T> {
        self.err_at(self.i, msg)
    }

    fn err_at<T>(&self, i: usize, msg: impl Into<String>) -> R<T> {
        let (line, col) = self.line_col(i);
        Err(ParseError {
            line,
            col,
            message: msg.into(),
        })
    }

    fn peek(&self) -> Option<u8> {
        self.b.get(self.i).copied()
    }

    fn peek_at(&self, k: usize) -> Option<u8> {
        self.b.get(self.i + k).copied()
    }

    fn rest(&self) -> &'a str {
        &self.s[self.i..]
    }

    /// Skip spaces; returns the newlines crossed.
    fn space(&mut self) -> usize {
        let mut n = 0;
        while let Some(c) = self.peek() {
            if c == b'\n' {
                n += 1;
            } else if !c.is_ascii_whitespace() {
                break;
            }
            self.i += 1;
        }
        n
    }

    fn mark_token(&mut self) {
        self.last_line = self.line();
    }

    /// A `%` comment's text (the `%` consumed), up to the line's end.
    fn comment(&mut self) -> String {
        self.i += 1;
        let start = self.i;
        while let Some(c) = self.peek() {
            if c == b'\n' {
                break;
            }
            self.i += 1;
        }
        self.s[start..self.i].trim_end_matches('\r').to_string()
    }

    fn word(&mut self) -> &'a str {
        let start = self.i;
        while self.peek().is_some_and(is_word) {
            self.i += 1;
        }
        &self.s[start..self.i]
    }

    /// A command's name after `\`: letters only (`\p_"text"` is `\p` then `_"text"`).
    fn command(&mut self) -> &'a str {
        let start = self.i;
        while self.peek().is_some_and(|c| c.is_ascii_alphabetic()) {
            self.i += 1;
        }
        &self.s[start..self.i]
    }

    fn string(&mut self) -> R<String> {
        if self.peek() != Some(b'"') {
            return self.err("a quoted string");
        }
        let start = self.i;
        self.i += 1;
        let from = self.i;
        while let Some(c) = self.peek() {
            if c == b'"' {
                let out = self.s[from..self.i].to_string();
                self.i += 1;
                return Ok(out);
            }
            if c == b'\n' {
                break;
            }
            self.i += 1;
        }
        self.err_at(start, "an unclosed string")
    }

    fn uint(&mut self) -> R<u32> {
        let start = self.i;
        while self.peek().is_some_and(|c| c.is_ascii_digit()) {
            self.i += 1;
        }
        if start == self.i {
            return self.err("a number");
        }
        self.s[start..self.i]
            .parse()
            .or_else(|_| self.err_at(start, "a number too large"))
    }

    fn fraction(&mut self) -> R<(u32, u32)> {
        let n = self.uint()?;
        if self.peek() != Some(b'/') {
            return self.err("a fraction n/d");
        }
        self.i += 1;
        Ok((n, self.uint()?))
    }

    fn expect(&mut self, c: u8, what: &str) -> R<()> {
        self.space();
        if self.peek() != Some(c) {
            return self.err(format!("{what} (expected '{}')", c as char));
        }
        self.i += 1;
        Ok(())
    }

    /// A duration (digits and dots) if one is here.
    fn dur(&mut self) -> R<Option<Dur>> {
        if !self.peek().is_some_and(|c| c.is_ascii_digit()) {
            return Ok(None);
        }
        let start = self.i;
        let base = self.uint()?;
        if !matches!(base, 1 | 2 | 4 | 8 | 16 | 32 | 64 | 128) {
            return self.err_at(
                start,
                format!("a note value is 1, 2, 4, ... 128, not {base}"),
            );
        }
        let mut dots = 0u8;
        while self.peek() == Some(b'.') {
            dots += 1;
            self.i += 1;
        }
        Ok(Some(Dur { base, dots }))
    }

    fn pitch(&mut self) -> R<Pitch> {
        match Pitch::read_ly(self.rest()) {
            Some((p, n)) => {
                self.i += n;
                Ok(p)
            }
            None => self.err("a pitch (c d e f g a b, is / es, ' ,)"),
        }
    }

    // ---- top level ----

    fn top(&mut self) -> R<Vec<Top>> {
        let mut out: Vec<Top> = vec![];
        loop {
            let nl = self.space();
            if nl >= 2 && !out.is_empty() && !matches!(out.last(), Some(Top::Blank)) {
                out.push(Top::Blank);
            }
            let Some(c) = self.peek() else { break };
            let start = self.i;
            if c == b'%' {
                let text = self.comment();
                out.push(Top::Comment { text });
            } else if c == b'\\' {
                self.i += 1;
                let w = self.command();
                match w {
                    "tutti" => {
                        self.expect(b'{', "the header's block")?;
                        out.push(Top::Header {
                            entries: self.header()?,
                        });
                    }
                    "edits" => {
                        self.space();
                        let part = self.word().to_string();
                        if part.is_empty() {
                            return self.err("\\edits needs a part's name");
                        }
                        self.expect(b'{', "the edits' block")?;
                        out.push(Top::Edits {
                            part,
                            lines: self.edits()?,
                        });
                    }
                    _ => {
                        self.raw_tail()?;
                        out.push(Top::Raw {
                            text: self.s[start..self.i].trim_end().to_string(),
                        });
                    }
                }
            } else if is_word(c) {
                let name = self.word().to_string();
                self.space();
                if self.peek() != Some(b'=') {
                    return self.err_at(start, format!("expected '{name} = {{ ... }}'"));
                }
                self.i += 1;
                self.expect(b'{', "a music block")?;
                self.mark_token();
                let items = self.music(true)?;
                out.push(Top::Music { name, items });
            } else {
                return self.err("unreadable at the top level");
            }
        }
        while matches!(out.last(), Some(Top::Blank)) {
            out.pop();
        }
        Ok(out)
    }

    /// The rest of a top-level construct we keep verbatim: up to the line's end, with any braces
    /// balanced.
    fn raw_tail(&mut self) -> R<()> {
        let start = self.i;
        let mut depth = 0i32;
        while let Some(c) = self.peek() {
            match c {
                b'{' => depth += 1,
                b'}' => {
                    depth -= 1;
                    if depth < 0 {
                        return self.err("an unmatched '}'");
                    }
                }
                b'"' => {
                    self.string()?;
                    continue;
                }
                b'%' if depth > 0 => {
                    self.comment();
                    continue;
                }
                b'\n' if depth == 0 => break,
                _ => {}
            }
            self.i += 1;
        }
        if depth != 0 {
            return self.err_at(start, "an unclosed '{'");
        }
        Ok(())
    }

    fn header(&mut self) -> R<Vec<HeaderEntry>> {
        let mut out = vec![];
        loop {
            self.space();
            let Some(c) = self.peek() else {
                return self.err("an unclosed \\tutti block");
            };
            if c == b'}' {
                self.i += 1;
                return Ok(out);
            }
            if c == b'%' {
                out.push(HeaderEntry::Comment {
                    text: self.comment(),
                });
                continue;
            }
            let start = self.i;
            let key = self.word().to_string();
            if key.is_empty() {
                return self.err("a header entry: key = value, or part ID INSTRUMENT ...");
            }
            if key == "part" {
                let (id, instrument, attrs) = self.part_line()?;
                out.push(HeaderEntry::Part {
                    id,
                    instrument,
                    attrs,
                });
                continue;
            }
            self.space_inline();
            if self.peek() != Some(b'=') {
                return self.err_at(start, format!("expected '{key} = value'"));
            }
            self.i += 1;
            self.space_inline();
            let value = if self.peek() == Some(b'"') {
                self.string()?
            } else {
                self.bare_value()
            };
            out.push(HeaderEntry::Field { key, value });
        }
    }

    fn space_inline(&mut self) {
        while self.peek().is_some_and(|c| c == b' ' || c == b'\t') {
            self.i += 1;
        }
    }

    fn bare_value(&mut self) -> String {
        let start = self.i;
        while self
            .peek()
            .is_some_and(|c| !c.is_ascii_whitespace() && c != b'}' && c != b'%')
        {
            self.i += 1;
        }
        self.s[start..self.i].to_string()
    }

    fn part_line(&mut self) -> R<(String, String, Vec<Attr>)> {
        self.space_inline();
        let id = self.word().to_string();
        self.space_inline();
        let instrument = self.dotted_word();
        if id.is_empty() || instrument.is_empty() {
            return self.err("part ID INSTRUMENT [attrs]");
        }
        let attrs = self.attrs_to_eol()?;
        Ok((id, instrument, attrs))
    }

    fn dotted_word(&mut self) -> String {
        let start = self.i;
        while self.peek().is_some_and(|c| is_word(c) || c == b'.') {
            self.i += 1;
        }
        self.s[start..self.i].to_string()
    }

    /// Attributes up to the line's end (or a comment, or '}').
    fn attrs_to_eol(&mut self) -> R<Vec<Attr>> {
        let mut out = vec![];
        loop {
            self.space_inline();
            match self.peek() {
                None | Some(b'\n') | Some(b'\r') | Some(b'%') | Some(b'}') => return Ok(out),
                _ => out.push(self.attr()?),
            }
        }
    }

    /// One `key=value`, `key` or `-key`.
    fn attr(&mut self) -> R<Attr> {
        let start = self.i;
        let mut key = String::new();
        if self.peek() == Some(b'-') {
            key.push('-');
            self.i += 1;
        }
        key.push_str(&self.dotted_word());
        // an experiment's key: `x-study`
        while self.peek() == Some(b'-') && !key.is_empty() && !key.starts_with('-') {
            let at = self.i;
            self.i += 1;
            let more = self.dotted_word();
            if more.is_empty() {
                self.i = at;
                break;
            }
            key.push('-');
            key.push_str(&more);
        }
        if key.is_empty() || key == "-" {
            return self.err_at(start, "an attribute: key=value, key or -key");
        }
        if self.peek() != Some(b'=') {
            return Ok(Attr { key, value: None });
        }
        self.i += 1;
        let value = if self.peek() == Some(b'"') {
            self.string()?
        } else {
            let v = self.bare_value();
            if v.is_empty() {
                return self.err(format!("a value for {key}"));
            }
            v
        };
        Ok(Attr {
            key,
            value: Some(value),
        })
    }

    /// `{ key=value ... }` (the brace consumed by the caller's `@{`).
    fn attr_block(&mut self) -> R<Vec<Attr>> {
        let mut out = vec![];
        loop {
            self.space();
            match self.peek() {
                None => return self.err("an unclosed @{"),
                Some(b'}') => {
                    self.i += 1;
                    return Ok(out);
                }
                Some(b'%') => {
                    return self.err("no comments inside @{ }");
                }
                _ => out.push(self.attr()?),
            }
        }
    }

    fn edits(&mut self) -> R<Vec<EditLine>> {
        let mut out = vec![];
        loop {
            self.space();
            let Some(c) = self.peek() else {
                return self.err("an unclosed \\edits block");
            };
            if c == b'}' {
                self.i += 1;
                return Ok(out);
            }
            if c == b'%' {
                out.push(EditLine::Comment {
                    text: self.comment(),
                });
                continue;
            }
            let target = self.target()?;
            self.space_inline();
            let mut pitch = None;
            if self.peek().is_some_and(|c| (b'a'..=b'g').contains(&c)) {
                // a pitch, unless it is an attribute (`dyn=p`, a key word)
                let save = self.i;
                let p = self.pitch()?;
                if self
                    .peek()
                    .is_none_or(|c| c.is_ascii_whitespace() || c == b'%')
                {
                    pitch = Some(p);
                } else {
                    self.i = save;
                }
            }
            let attrs = self.attrs_to_eol()?;
            let comment = if self.peek() == Some(b'%') {
                Some(self.comment())
            } else {
                None
            };
            if attrs.is_empty() {
                return self.err("an edit with nothing to set");
            }
            out.push(EditLine::Edit {
                target,
                pitch,
                attrs,
                comment,
            });
        }
    }

    fn int(&mut self) -> R<i64> {
        let neg = self.peek() == Some(b'-');
        if neg {
            self.i += 1;
        }
        let v = self.uint()? as i64;
        Ok(if neg { -v } else { v })
    }

    /// `*`, `12`, `12-14`, `12.3`, `12.3-14.1`, `12@1/2`
    fn target(&mut self) -> R<Target> {
        if self.peek() == Some(b'*') {
            self.i += 1;
            return Ok(Target::All);
        }
        let bar = self.int()?;
        match self.peek() {
            Some(b'@') => {
                self.i += 1;
                let start = self.i;
                let v = self.bare_value();
                let beat =
                    Q::parse(&v).map_or_else(|| self.err_at(start, "a beat: 1, 1/2 or 0.5"), Ok)?;
                Ok(Target::At { bar, beat })
            }
            Some(b'.') => {
                self.i += 1;
                let n = self.uint()?;
                if self.peek() == Some(b'-') {
                    self.i += 1;
                    let b2 = self.int()?;
                    if self.peek() != Some(b'.') {
                        return self.err("a note range is BAR.N-BAR.N");
                    }
                    self.i += 1;
                    let n2 = self.uint()?;
                    return Ok(Target::Notes {
                        from: (bar, n),
                        to: (b2, n2),
                    });
                }
                Ok(Target::Note { bar, n })
            }
            Some(b'-') => {
                self.i += 1;
                let to = self.int()?;
                Ok(Target::Bars { from: bar, to })
            }
            _ => Ok(Target::Bars { from: bar, to: bar }),
        }
    }

    // ---- music ----

    /// A sequence up to its closing brace (consumed).
    fn music(&mut self, braced: bool) -> R<Vec<Item>> {
        // the opening brace (consumed by the caller)
        let open = self.i.saturating_sub(usize::from(braced));
        let mut items: Vec<Item> = vec![];
        loop {
            self.space();
            let Some(c) = self.peek() else {
                if braced {
                    return self.err_at(open, "an unclosed '{'");
                }
                return Ok(items);
            };
            let at = self.i;
            match c {
                b'%' => {
                    let trailing = self.last_line == self.line();
                    let text = self.comment();
                    items.push(Item::Comment { text, trailing });
                    continue;
                }
                b'}' => {
                    self.i += 1;
                    self.mark_token();
                    return Ok(items);
                }
                b'{' => {
                    self.i += 1;
                    self.mark_token();
                    let inner = self.music(true)?;
                    items.push(Item::Group { items: inner });
                }
                b'|' => {
                    self.i += 1;
                    items.push(Item::Bar);
                }
                b'<' => {
                    if self.peek_at(1) == Some(b'<') {
                        return self.err("simultaneous music << >> is not in the subset");
                    }
                    let ch = self.chord()?;
                    items.push(Item::Chord(ch));
                }
                b'@' => {
                    if self.rest().starts_with("@span{") {
                        self.i += 6;
                        let attrs = self.attr_block()?;
                        self.expect(b'{', "@span's music")?;
                        let inner = self.music(true)?;
                        items.push(Item::Span {
                            attrs,
                            items: inner,
                        });
                    } else if self.rest().starts_with("@{") {
                        self.i += 2;
                        let attrs = self.attr_block()?;
                        match last_event(&mut items) {
                            Some(ev) => ev.attrs.extend(attrs),
                            None => return self.err_at(at, "@{ } with no note before it"),
                        }
                    } else {
                        return self.err("expected @{ or @span{");
                    }
                }
                b'a'..=b'g' => {
                    let n = self.note()?;
                    items.push(Item::Note(n));
                }
                b'r' | b'R' | b's' => {
                    let r = self.rest_event()?;
                    items.push(Item::Rest(r));
                }
                b'\\' => self.backslash(&mut items)?,
                b'-' | b'^' | b'_' | b'~' | b'(' | b')' | b'[' | b']' | b':' | b'"' => {
                    let mut posts = vec![];
                    self.post(&mut posts, true)?;
                    self.attach(&mut items, posts, at)?;
                }
                _ => return self.err("unreadable"),
            }
            self.mark_token();
        }
    }

    fn attach(&self, items: &mut [Item], posts: Vec<Post>, at: usize) -> R<()> {
        match last_event(items) {
            Some(ev) => {
                ev.posts.extend(posts);
                Ok(())
            }
            None => self.err_at(at, "a mark with no note before it"),
        }
    }

    fn note(&mut self) -> R<Note> {
        let pitch = self.pitch()?;
        let dur = self.dur()?;
        let mult = self.mults()?;
        let mut posts = vec![];
        let mut attrs = vec![];
        self.attached(&mut posts, &mut attrs)?;
        Ok(Note {
            pitch,
            dur,
            mult,
            posts,
            attrs,
        })
    }

    fn chord(&mut self) -> R<Chord> {
        let open = self.i;
        self.i += 1;
        let mut members = vec![];
        loop {
            self.space();
            match self.peek() {
                Some(b'>') => {
                    self.i += 1;
                    break;
                }
                Some(b'a'..=b'g') => {
                    let pitch = self.pitch()?;
                    let mut harmonic = false;
                    if self.rest().starts_with("\\harmonic") {
                        self.i += "\\harmonic".len();
                        harmonic = true;
                    }
                    members.push(ChordMember { pitch, harmonic });
                }
                None => return self.err_at(open, "an unclosed chord <"),
                _ => return self.err("a chord's pitch"),
            }
        }
        if members.is_empty() {
            return self.err_at(open, "an empty chord");
        }
        let dur = self.dur()?;
        let mult = self.mults()?;
        let mut posts = vec![];
        let mut attrs = vec![];
        self.attached(&mut posts, &mut attrs)?;
        Ok(Chord {
            members,
            dur,
            mult,
            posts,
            attrs,
        })
    }

    /// Duration multipliers: `*6`, `*2/3`.
    fn mults(&mut self) -> R<Vec<(u32, u32)>> {
        let mut mult = vec![];
        while self.peek() == Some(b'*') {
            self.i += 1;
            let n = self.uint()?;
            let d = if self.peek() == Some(b'/') {
                self.i += 1;
                self.uint()?
            } else {
                1
            };
            if n == 0 || d == 0 {
                return self.err("a multiplier of 0");
            }
            mult.push((n, d));
        }
        Ok(mult)
    }

    fn rest_event(&mut self) -> R<Rest> {
        let kind = match self.peek() {
            Some(b'r') => RestKind::Rest,
            Some(b'R') => RestKind::Measure,
            _ => RestKind::Skip,
        };
        let start = self.i;
        self.i += 1;
        if self.peek().is_some_and(|c| c.is_ascii_alphabetic()) {
            return self.err_at(start, "unreadable (a rest is r, R or s and a value)");
        }
        let dur = self.dur()?;
        let mult = self.mults()?;
        let mut posts = vec![];
        let mut attrs = vec![];
        self.attached(&mut posts, &mut attrs)?;
        Ok(Rest {
            rest: kind,
            dur,
            mult,
            posts,
            attrs,
        })
    }

    /// Marks joined to the event (no space before them), and an inline `@{ }`.
    fn attached(&mut self, posts: &mut Vec<Post>, attrs: &mut Vec<Attr>) -> R<()> {
        loop {
            match self.peek() {
                Some(b'@') if self.rest().starts_with("@{") => {
                    self.i += 2;
                    attrs.extend(self.attr_block()?);
                }
                Some(b'\\') => {
                    // a structural command right after a note isn't a mark
                    let save = self.i;
                    self.i += 1;
                    let w = self.command();
                    self.i = save;
                    if STRUCTURAL.contains(&w) {
                        return Ok(());
                    }
                    self.post(posts, false)?;
                }
                Some(b'-' | b'^' | b'_' | b'~' | b'(' | b')' | b'[' | b']' | b':') => {
                    self.post(posts, false)?;
                }
                _ => return Ok(()),
            }
        }
    }

    /// One mark.
    fn post(&mut self, posts: &mut Vec<Post>, detached: bool) -> R<()> {
        let start = self.i;
        let c = self.peek().unwrap();
        let mark = match c {
            b'~' => {
                self.i += 1;
                Mark::Tie
            }
            b'(' => {
                self.i += 1;
                Mark::SlurStart
            }
            b')' => {
                self.i += 1;
                Mark::SlurEnd
            }
            b'[' => {
                self.i += 1;
                Mark::BeamStart
            }
            b']' => {
                self.i += 1;
                Mark::BeamEnd
            }
            b':' => {
                self.i += 1;
                Mark::Tremolo { n: self.uint()? }
            }
            b'"' => Mark::Text {
                dir: None,
                text: self.string()?,
            },
            b'-' | b'^' | b'_' => {
                let dir = Dir::of(c as char).unwrap();
                self.i += 1;
                match self.peek() {
                    Some(b'"') => Mark::Text {
                        dir: Some(dir),
                        text: self.string()?,
                    },
                    Some(b'\\') => {
                        self.i += 1;
                        let w = self.command();
                        if w.is_empty() {
                            return self.err_at(start, "a mark's name after the direction");
                        }
                        Mark::Named {
                            dir: Some(dir),
                            name: w.to_string(),
                        }
                    }
                    Some(d @ b'0'..=b'5') => {
                        self.i += 1;
                        Mark::Fingering {
                            dir,
                            finger: d - b'0',
                        }
                    }
                    Some(s) if short_name(s as char).is_some() => {
                        self.i += 1;
                        Mark::Short {
                            dir,
                            sign: s as char,
                        }
                    }
                    _ => return self.err_at(start, "a mark after - ^ _"),
                }
            }
            b'\\' => {
                self.i += 1;
                match self.peek() {
                    Some(s @ (b'<' | b'>' | b'!')) => {
                        self.i += 1;
                        Mark::Hairpin { sign: s as char }
                    }
                    Some(b'(') => {
                        self.i += 1;
                        Mark::PhrasingStart
                    }
                    Some(b')') => {
                        self.i += 1;
                        Mark::PhrasingEnd
                    }
                    _ => {
                        let w = self.command();
                        if w.is_empty() {
                            return self.err_at(start, "a command's name after \\");
                        }
                        if DYNAMICS.contains(&w) {
                            Mark::Dynamic {
                                name: w.to_string(),
                            }
                        } else {
                            Mark::Named {
                                dir: None,
                                name: w.to_string(),
                            }
                        }
                    }
                }
            }
            _ => return self.err("a mark"),
        };
        posts.push(Post { mark, detached });
        Ok(())
    }

    fn backslash(&mut self, items: &mut Vec<Item>) -> R<()> {
        let at = self.i;
        if matches!(self.peek_at(1), Some(b'<' | b'>' | b'!' | b'(' | b')')) {
            let mut posts = vec![];
            self.post(&mut posts, true)?;
            return self.attach(items, posts, at);
        }
        self.i += 1;
        let w = self.command();
        match w {
            "clef" => {
                self.space();
                let name = if self.peek() == Some(b'"') {
                    self.string()?
                } else {
                    self.word().to_string()
                };
                if name.is_empty() {
                    return self.err("a clef's name");
                }
                items.push(Item::Clef { name });
            }
            "key" => {
                self.space();
                let tonic = self.pitch()?;
                self.space();
                if self.peek() != Some(b'\\') {
                    return self.err("a key's mode (\\major, \\minor, ...)");
                }
                self.i += 1;
                let mode = self.command().to_string();
                items.push(Item::Key { tonic, mode });
            }
            "time" => {
                self.space();
                let (num, den) = self.fraction()?;
                items.push(Item::Time { num, den });
            }
            "partial" => {
                self.space();
                let Some(dur) = self.dur()? else {
                    return self.err("\\partial's value");
                };
                let mult = self.mults()?;
                items.push(Item::Partial { dur, mult });
            }
            "tempo" => {
                self.space();
                let text = if self.peek() == Some(b'"') {
                    Some(self.string()?)
                } else {
                    None
                };
                let save = self.i;
                self.space();
                let (mut unit, mut bpm) = (None, None);
                if self.peek().is_some_and(|c| c.is_ascii_digit()) {
                    let u = self.dur()?;
                    self.space();
                    if self.peek() == Some(b'=') {
                        self.i += 1;
                        self.space();
                        unit = u;
                        bpm = Some(self.uint()?);
                    } else {
                        self.i = save;
                    }
                } else {
                    self.i = save;
                }
                if text.is_none() && bpm.is_none() {
                    return self.err_at(at, "\\tempo needs words or a metronome mark");
                }
                items.push(Item::Tempo { text, unit, bpm });
            }
            "mark" => {
                self.space();
                let label = if self.peek() == Some(b'"') {
                    Some(self.string()?)
                } else if self.rest().starts_with("\\default") {
                    self.i += "\\default".len();
                    None
                } else {
                    let v = self.word().to_string();
                    if v.is_empty() {
                        return self.err("\\mark's label");
                    }
                    Some(v)
                };
                items.push(Item::Mark { label });
            }
            "transposition" => {
                self.space();
                let pitch = self.pitch()?;
                items.push(Item::Transposition { pitch });
            }
            "bar" => {
                self.space();
                let glyph = self.string()?;
                items.push(Item::BarLine { glyph });
            }
            "tuplet" | "times" => {
                self.space();
                let (num, den) = self.fraction()?;
                self.expect(b'{', &format!("\\{w} needs braces"))?;
                let inner = self.music(true)?;
                items.push(Item::Tuplet {
                    num,
                    den,
                    times: w == "times",
                    items: inner,
                });
            }
            "grace" | "acciaccatura" | "appoggiatura" => {
                let grace = match w {
                    "grace" => GraceKind::Grace,
                    "acciaccatura" => GraceKind::Acciaccatura,
                    _ => GraceKind::Appoggiatura,
                };
                self.expect(b'{', &format!("\\{w} needs braces"))?;
                let inner = self.music(true)?;
                items.push(Item::Grace {
                    grace,
                    items: inner,
                });
            }
            "repeat" => {
                self.space();
                let kind = self.word();
                self.space();
                let times = self.uint()?;
                self.expect(b'{', "\\repeat's music")?;
                let inner = self.music(true)?;
                match kind {
                    "unfold" => items.push(Item::Unfold {
                        times,
                        items: inner,
                    }),
                    "volta" => {
                        let save = self.i;
                        self.space();
                        let mut alternatives = vec![];
                        if self.rest().starts_with("\\alternative") {
                            self.i += "\\alternative".len();
                            self.expect(b'{', "\\alternative's block")?;
                            loop {
                                self.space();
                                match self.peek() {
                                    Some(b'{') => {
                                        self.i += 1;
                                        alternatives.push(self.music(true)?);
                                    }
                                    Some(b'}') => {
                                        self.i += 1;
                                        break;
                                    }
                                    Some(b'%') => {
                                        self.comment();
                                    }
                                    _ => return self.err("an alternative { ... }"),
                                }
                            }
                        } else {
                            self.i = save;
                        }
                        items.push(Item::Volta {
                            times,
                            items: inner,
                            alternatives,
                        });
                    }
                    _ => return self.err_at(at, format!("\\repeat {kind} is not in the subset")),
                }
            }
            "relative" => {
                return self.err_at(at, "unsupported: \\relative (absolute pitches only)");
            }
            "" => return self.err_at(at, "a command's name after \\"),
            _ => {
                // a dynamic or a mark after a note; anything else is kept as a command
                let named = DYNAMICS.contains(&w) || NAMED.contains(&w);
                if named && last_event(items).is_some() {
                    self.i = at;
                    let mut posts = vec![];
                    self.post(&mut posts, true)?;
                    return self.attach(items, posts, at);
                }
                items.push(Item::Command {
                    name: w.to_string(),
                });
            }
        }
        Ok(())
    }
}

/// The last note, chord or rest of a sequence (looking inside its last containers).
pub(crate) struct EventRef<'a> {
    pub posts: &'a mut Vec<Post>,
    pub attrs: &'a mut Vec<Attr>,
}

pub(crate) fn last_event(items: &mut [Item]) -> Option<EventRef<'_>> {
    for it in items.iter_mut().rev() {
        match it {
            Item::Note(n) => {
                return Some(EventRef {
                    posts: &mut n.posts,
                    attrs: &mut n.attrs,
                });
            }
            Item::Chord(c) => {
                return Some(EventRef {
                    posts: &mut c.posts,
                    attrs: &mut c.attrs,
                });
            }
            Item::Rest(r) => {
                return Some(EventRef {
                    posts: &mut r.posts,
                    attrs: &mut r.attrs,
                });
            }
            Item::Tuplet { items, .. }
            | Item::Grace { items, .. }
            | Item::Unfold { items, .. }
            | Item::Group { items }
            | Item::Span { items, .. } => {
                if let Some(e) = last_event(items) {
                    return Some(e);
                }
            }
            Item::Volta {
                items,
                alternatives,
                ..
            } => {
                if let Some(alt) = alternatives.last_mut()
                    && let Some(e) = last_event(alt)
                {
                    return Some(e);
                }
                if let Some(e) = last_event(items) {
                    return Some(e);
                }
            }
            _ => {}
        }
    }
    None
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn errors_say_where() {
        let e = parse("vn = {\n  c'4 d'4 |\n  e'3 |\n}\n").unwrap_err();
        assert_eq!((e.line, e.col), (3, 5), "{e}"); // at the value
        assert!(e.message.contains("1, 2, 4"), "{e}");
        let e = parse("vn = { \\relative c' { c d e } }").unwrap_err();
        assert!(e.message.contains("relative"), "{e}");
        let e = parse("vn = { c'4 d'4").unwrap_err();
        assert_eq!((e.line, e.col), (1, 6), "{e}");
        let e = parse("vn = { ( c'4 }").unwrap_err();
        assert!(e.message.contains("no note before"), "{e}");
        let e = parse("\\tutti {\n  format = \"tutti-score 2.0\"\n}\n").unwrap_err();
        assert!(e.message.contains("newer"), "{e}");
    }

    #[test]
    fn a_bar_of_the_danse_arabe() {
        let d = parse(
            "vnI = {\n  \\clef treble \\key g \\minor \\time 3/8 \\tempo \"Commodo\" 8 = 144\n  \
             bes'4\\p^\"molto espress.\"( c''8 |  % 14\n}\n",
        )
        .unwrap();
        let items = d.part_items("vnI").unwrap();
        assert!(matches!(items[3], Item::Tempo { bpm: Some(144), .. }));
        let Item::Note(n) = &items[4] else {
            panic!("{:?}", items[4])
        };
        assert_eq!(n.pitch.midi(), 70);
        assert_eq!(n.posts.len(), 3);
        assert!(matches!(items[7], Item::Comment { trailing: true, .. }));
    }

    #[test]
    fn edits_and_the_extended_layer() {
        let d = parse(
            "vn = { @span{ string=A } { a'4( d''8 e'' fis''4) } a''4\\downbow@{ slide=L slide_s=0.12 } | }\n\
             \\edits vn {\n  1.5 a'' vib=molto  % why\n  1-2 d'' string=D\n  1@1/2 level=0.3\n  * tempo_bpm=72\n}\n",
        )
        .unwrap();
        let Top::Edits { lines, .. } = &d.items[1] else {
            panic!()
        };
        assert_eq!(lines.len(), 4);
        let EditLine::Edit {
            target,
            pitch,
            attrs,
            comment,
        } = &lines[0]
        else {
            panic!()
        };
        assert_eq!(*target, Target::Note { bar: 1, n: 5 });
        assert_eq!(pitch.unwrap().midi(), 81);
        assert_eq!(attrs[0].value.as_deref(), Some("molto"));
        assert_eq!(comment.as_deref(), Some(" why"));
        let EditLine::Edit { target, .. } = &lines[2] else {
            panic!()
        };
        assert_eq!(
            *target,
            Target::At {
                bar: 1,
                beat: Q::new(1, 2)
            }
        );
    }
}
