//! The text form's writer: one canonical layout (a bar per line, two-space indents, comments
//! where they were), so that `parse(format(doc)) == doc` and formatting is a fixed point.

use crate::ast::*;
use crate::pitch::Pitch;

pub fn format(doc: &Doc) -> String {
    let mut out = String::new();
    for t in &doc.items {
        match t {
            Top::Comment { text } => {
                out.push('%');
                out.push_str(text);
                out.push('\n');
            }
            Top::Blank => out.push('\n'),
            Top::Raw { text } => {
                out.push_str(text);
                out.push('\n');
            }
            Top::Header { entries } => {
                out.push_str("\\tutti {\n");
                for e in entries {
                    match e {
                        HeaderEntry::Comment { text } => out.push_str(&format!("  %{text}\n")),
                        HeaderEntry::Field { key, value } => {
                            out.push_str(&format!("  {key} = \"{value}\"\n"))
                        }
                        HeaderEntry::Part {
                            id,
                            instrument,
                            attrs,
                        } => {
                            out.push_str(&format!("  part {id} {instrument}"));
                            for a in attrs {
                                out.push(' ');
                                out.push_str(&a.ly());
                            }
                            out.push('\n');
                        }
                    }
                }
                out.push_str("}\n");
            }
            Top::Music { name, items } => {
                let mut b = Lines::new(format!("{name} = {{"));
                b.indent += 1;
                b.items(items);
                b.indent -= 1;
                b.close("}");
                out.push_str(&b.finish());
            }
            Top::Edits { part, lines } => {
                out.push_str(&format!("\\edits {part} {{\n"));
                for l in lines {
                    match l {
                        EditLine::Comment { text } => out.push_str(&format!("  %{text}\n")),
                        EditLine::Edit {
                            target,
                            pitch,
                            attrs,
                            comment,
                        } => {
                            let mut s = format!("  {}", target_ly(target));
                            if let Some(p) = pitch {
                                s.push(' ');
                                s.push_str(&p.ly());
                            }
                            for a in attrs {
                                s.push(' ');
                                s.push_str(&a.ly());
                            }
                            if let Some(c) = comment {
                                s.push_str("  %");
                                s.push_str(c);
                            }
                            out.push_str(&s);
                            out.push('\n');
                        }
                    }
                }
                out.push_str("}\n");
            }
        }
    }
    out
}

pub fn target_ly(t: &Target) -> String {
    match t {
        Target::All => "*".into(),
        Target::Bars { from, to } if from == to => format!("{from}"),
        Target::Bars { from, to } => format!("{from}-{to}"),
        Target::Note { bar, n } => format!("{bar}.{n}"),
        Target::Notes { from, to } => format!("{}.{}-{}.{}", from.0, from.1, to.0, to.1),
        Target::At { bar, beat } => format!("{bar}@{beat}"),
    }
}

struct Lines {
    out: String,
    line: Vec<String>,
    indent: usize,
    line_indent: usize,
    /// a bar check ended the line: break before the next item (unless a trailing comment)
    pending: bool,
}

impl Lines {
    fn new(first: String) -> Self {
        Lines {
            out: String::new(),
            line: vec![first],
            indent: 0,
            line_indent: 0,
            pending: false,
        }
    }

    fn flush(&mut self) {
        if !self.line.is_empty() {
            self.out.push_str(&"  ".repeat(self.line_indent));
            self.out.push_str(&self.line.join(" "));
            self.out.push('\n');
            self.line.clear();
        }
        self.pending = false;
    }

    fn push(&mut self, tok: String) {
        if self.pending {
            self.flush();
        }
        if self.line.is_empty() {
            self.line_indent = self.indent;
        }
        self.line.push(tok);
    }

    fn close(&mut self, tok: &str) {
        self.push(tok.to_string());
    }

    fn finish(mut self) -> String {
        self.flush();
        self.out
    }

    fn items(&mut self, items: &[Item]) {
        for it in items {
            self.item(it);
        }
    }

    fn block(&mut self, open: String, items: &[Item]) {
        self.push(open);
        self.indent += 1;
        self.items(items);
        self.indent -= 1;
        self.push("}".into());
    }

    fn item(&mut self, it: &Item) {
        match it {
            Item::Comment { text, trailing } => {
                if *trailing && !self.line.is_empty() {
                    self.line.push(format!("%{text}"));
                    self.flush();
                } else {
                    self.flush();
                    self.line_indent = self.indent;
                    self.line.push(format!("%{text}"));
                    self.flush();
                }
            }
            Item::Bar => {
                self.push("|".into());
                self.pending = true;
            }
            Item::Note(n) => {
                let s = event(&n.pitch.ly(), n.dur, &n.mult, &n.posts, &n.attrs);
                self.push(s);
            }
            Item::Chord(c) => {
                let inner: Vec<String> = c
                    .members
                    .iter()
                    .map(|m| {
                        let mut s = m.pitch.ly();
                        if m.harmonic {
                            s.push_str("\\harmonic");
                        }
                        s
                    })
                    .collect();
                let head = format!("<{}>", inner.join(" "));
                self.push(event(&head, c.dur, &c.mult, &c.posts, &c.attrs));
            }
            Item::Rest(r) => {
                let head = r.rest.ch().to_string();
                self.push(event(&head, r.dur, &r.mult, &r.posts, &r.attrs));
            }
            Item::Clef { name } => {
                let v = if name.chars().all(|c| c.is_ascii_alphanumeric() || c == '_') {
                    name.clone()
                } else {
                    format!("\"{name}\"")
                };
                self.push(format!("\\clef {v}"));
            }
            Item::Key { tonic, mode } => self.push(format!("\\key {} \\{mode}", tonic.ly())),
            Item::Time { num, den } => self.push(format!("\\time {num}/{den}")),
            Item::Partial { dur, mult } => {
                let m: String = mult
                    .iter()
                    .map(|(n, d)| {
                        if *d == 1 {
                            format!("*{n}")
                        } else {
                            format!("*{n}/{d}")
                        }
                    })
                    .collect();
                self.push(format!("\\partial {}{m}", dur.ly()))
            }
            Item::Tempo { text, unit, bpm } => {
                let mut s = "\\tempo".to_string();
                if let Some(t) = text {
                    s.push_str(&format!(" \"{t}\""));
                }
                if let (Some(u), Some(b)) = (unit, bpm) {
                    s.push_str(&format!(" {} = {b}", u.ly()));
                }
                self.push(s);
            }
            Item::Mark { label } => self.push(match label {
                Some(l) => format!("\\mark \"{l}\""),
                None => "\\mark \\default".into(),
            }),
            Item::Transposition { pitch } => self.push(format!("\\transposition {}", pitch.ly())),
            Item::BarLine { glyph } => self.push(format!("\\bar \"{glyph}\"")),
            Item::Command { name } => self.push(format!("\\{name}")),
            Item::Tuplet {
                num,
                den,
                times,
                items,
            } => {
                let w = if *times { "times" } else { "tuplet" };
                self.block(format!("\\{w} {num}/{den} {{"), items);
            }
            Item::Grace { grace, items } => {
                self.block(format!("\\{} {{", grace.name()), items);
            }
            Item::Unfold { times, items } => {
                self.block(format!("\\repeat unfold {times} {{"), items);
            }
            Item::Volta {
                times,
                items,
                alternatives,
            } => {
                self.block(format!("\\repeat volta {times} {{"), items);
                if !alternatives.is_empty() {
                    self.push("\\alternative {".into());
                    self.indent += 1;
                    for alt in alternatives {
                        self.block("{".into(), alt);
                    }
                    self.indent -= 1;
                    self.push("}".into());
                }
            }
            Item::Group { items } => self.block("{".into(), items),
            Item::Span { attrs, items } => {
                self.block(format!("@span{} {{", attrs_ly(attrs)), items);
            }
        }
    }
}

pub fn attrs_ly(attrs: &[Attr]) -> String {
    let inner: Vec<String> = attrs.iter().map(Attr::ly).collect();
    format!("{{ {} }}", inner.join(" "))
}

fn event(
    head: &str,
    dur: Option<Dur>,
    mult: &[(u32, u32)],
    posts: &[Post],
    attrs: &[Attr],
) -> String {
    let mut s = head.to_string();
    if let Some(d) = dur {
        s.push_str(&d.ly());
    }
    for (n, d) in mult {
        if *d == 1 {
            s.push_str(&format!("*{n}"));
        } else {
            s.push_str(&format!("*{n}/{d}"));
        }
    }
    for p in posts.iter().filter(|p| !p.detached) {
        s.push_str(&post_ly(&p.mark));
    }
    if !attrs.is_empty() {
        s.push('@');
        s.push_str(&attrs_ly(attrs));
    }
    for p in posts.iter().filter(|p| p.detached) {
        s.push(' ');
        s.push_str(&post_ly(&p.mark));
    }
    s
}

pub fn post_ly(m: &Mark) -> String {
    match m {
        Mark::Tie => "~".into(),
        Mark::SlurStart => "(".into(),
        Mark::SlurEnd => ")".into(),
        Mark::PhrasingStart => "\\(".into(),
        Mark::PhrasingEnd => "\\)".into(),
        Mark::BeamStart => "[".into(),
        Mark::BeamEnd => "]".into(),
        Mark::Short { dir, sign } => format!("{}{sign}", dir.ch()),
        Mark::Named { dir, name } => {
            format!(
                "{}\\{name}",
                dir.map(|d| d.ch().to_string()).unwrap_or_default()
            )
        }
        Mark::Dynamic { name } => format!("\\{name}"),
        Mark::Hairpin { sign } => format!("\\{sign}"),
        Mark::Text { dir, text } => format!(
            "{}\"{text}\"",
            dir.map(|d| d.ch().to_string()).unwrap_or_default()
        ),
        Mark::Fingering { dir, finger } => format!("{}{finger}", dir.ch()),
        Mark::Tremolo { n } => format!(":{n}"),
    }
}

/// A pitch as the edits write it.
pub fn pitch_ly(p: &Pitch) -> String {
    p.ly()
}

#[cfg(test)]
mod tests {
    use crate::parse::parse;

    fn fixed_point(src: &str) {
        let d = parse(src).unwrap_or_else(|e| panic!("{e}\n{src}"));
        let a = super::format(&d);
        let d2 = parse(&a).unwrap_or_else(|e| panic!("{e}\n{a}"));
        assert_eq!(d, d2, "\n{a}");
        assert_eq!(a, super::format(&d2));
        let j = serde_json::to_string(&d).unwrap();
        let d3: crate::ast::Doc = serde_json::from_str(&j).unwrap();
        assert_eq!(d, d3, "{j}");
    }

    #[test]
    fn round_trips() {
        fixed_point(
            "% a heading\n\n\\version \"2.18.2\"\n\\paper{\n#(define x 2)\n}\n\n\
             vnI = {  % trailing on the opener\n  \\clef treble \\key g \\minor \\time 3/8 \
             \\tempo \"Commodo\" 8 = 144\n  R4.*6 |\n  R4.^\"con sord.\" | bes'4\\p^\"molto espress.\"( c''8 |  % 13-14\n  \
             % a line of its own\n  d''8) d''4( | d''8. c''16 d''8 | c''8) bes'4->_\"più f\" | c''4( d''8 |\n  \
             bes'8( \\tuplet 5/4 { a'32 bes' a' bes' a' } g'8 ~ | g'4. ~ | g'8)\\p r8 r8 |\n  \
             <c''! e''>16-. d'16 -. <a d'\\harmonic>8 \\downbow \\glissando | r8 \\p f''?8 \\grace { e''16 fis'' } g''8:32 |\n\
             }\n",
        );
        fixed_point(
            "\\tutti {\n  format = \"tutti-score 1.0\"\n  title = \"Test phrase\"\n  part vn violin solo style=strings.default\n}\n\n\
             vn = {\n  @span{ string=A } { a'4\\mp( d''8 e'' fis''4) }\n    \
             a''4\\downbow@{ slide=L slide_s=0.12 note=\"a quoted value\" } |\n  \
             \\repeat volta 2 { c''4 d'' e'' f'' | } \\alternative { { g''1 | } { a''1 | } }\n  \
             \\repeat unfold 2 { r16 <g d'>16-.( <g d'>8.-. <g d'>16-.) | }\n}\n\n\
             \\edits vn {\n  % a comment\n  1.5 a'' vib=molto -accent  % why\n  1-2 d'' string=D\n  1@1/2 level=0.3\n  * tempo_bpm=72\n  2.1-3.2 phrase\n}\n",
        );
    }
}
