//! The printable projection (docs/orchestration/SCORE_FORMAT.md "Printable"): the score as a
//! conventional score can show it. The written layer is kept as written; the extended fields and
//! edits that have a print form (`vocab::Term::print`) become notation (a bowing sign, a
//! fingering, "sul D", "con sord.", ...); the rest is dropped and listed, so nothing is lost
//! silently. The result is still this format's text (the LilyPond subset with no extended layer),
//! for the MusicXML / LilyPond writers to come. Printing a printed score changes nothing.

use crate::ast::*;
use crate::unfold::{Field, Played, place_in, unfold};
use crate::vocab;
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};

/// A field the conventional score can't show.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Dropped {
    pub part: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub address: Option<String>,
    pub key: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub value: Option<String>,
    pub reason: String,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Printed {
    pub doc: Doc,
    pub dropped: Vec<Dropped>,
}

const NOT_PRINTABLE: &str = "no print form";

fn text(t: &str) -> Mark {
    Mark::Text {
        dir: Some(Dir::Up),
        text: t.into(),
    }
}

/// A written mark by name, as the parser would read it.
fn mark_named(name: &str) -> Mark {
    match SHORT.iter().find(|(_, n)| *n == name) {
        Some((sign, _)) => Mark::Short {
            dir: Dir::Neutral,
            sign: *sign,
        },
        None => Mark::Named {
            dir: None,
            name: name.into(),
        },
    }
}

/// A passage's printed word for a field's value (printed at the first note of a run), and the
/// word that ends it.
fn passage_word(key: &str, v: &str) -> Option<String> {
    let w = match (key, v) {
        ("string", s) => return Some(format!("sul {s}")),
        ("vib", "molto") => "molto vib.",
        ("vib", "non") => "senza vib.",
        ("vib", "ord") => "ord.",
        ("contact", "ponticello") => "sul pont.",
        ("contact", "tasto") => "sul tasto",
        ("contact", "flautando") => "flautando",
        ("contact", "ord") => "ord.",
        ("mute", "on") => "con sord.",
        ("mute", "off") => "senza sord.",
        ("stroke", "pizz") => "pizz.",
        ("stroke", "martele") => "mart.",
        ("stroke", "spiccato") => "spicc.",
        ("stroke", "ricochet") => "ric.",
        ("stroke", "battuto") => "col legno",
        ("stroke", "tratto") => "col legno tratto",
        ("chord", "divisi") => "div.",
        _ => return None,
    };
    Some(w.into())
}

fn passage_end(key: &str, prev: &str) -> Option<&'static str> {
    match (key, prev) {
        ("vib", "molto" | "non") | ("contact", "ponticello" | "tasto" | "flautando") => {
            Some("ord.")
        }
        ("mute", "on") => Some("senza sord."),
        ("stroke", "pizz") => Some("arco"),
        ("stroke", "battuto" | "tratto") => Some("ord."),
        ("chord", "divisi") => Some("unis."),
        _ => None,
    }
}

const PASSAGES: [&str; 6] = ["string", "vib", "contact", "mute", "stroke", "chord"];

/// The last value each key has on a note (edits after inline, inline after spans).
fn last_fields(n: &Played) -> BTreeMap<&str, &Field> {
    let mut out = BTreeMap::new();
    for f in &n.fields {
        out.insert(f.attr.key.as_str(), f);
    }
    out
}

/// The written events' order: wid -> ordinal (the k-th note, chord or rest in the tree, a
/// `\repeat unfold`'s body counted once), as `unfold`'s flattening hands out wids.
fn ordinals(items: &[Item], top: bool, counting: bool, ords: &mut Vec<usize>, next: &mut usize) {
    for it in items {
        match it {
            Item::Note(_) | Item::Chord(_) | Item::Rest(_) => {
                if counting {
                    ords.push(*next);
                    *next += 1;
                }
            }
            Item::Tuplet { items, .. }
            | Item::Grace { items, .. }
            | Item::Group { items }
            | Item::Span { items, .. } => ordinals(items, false, counting, ords, next),
            Item::Unfold { times, items } => {
                let start = ords.len();
                ordinals(items, false, counting, ords, next);
                let body = ords[start..].to_vec();
                for _ in 1..*times {
                    ords.extend(&body);
                }
            }
            Item::Volta {
                items,
                alternatives,
                ..
            } => {
                let c = counting && top;
                ordinals(items, false, c, ords, next);
                for a in alternatives {
                    ordinals(a, false, c, ords, next);
                }
            }
            _ => {}
        }
    }
}

struct Walk<'a> {
    adds: &'a BTreeMap<usize, Vec<Mark>>,
    hide: &'a BTreeSet<usize>,
    ev: usize,
    tempo: usize,
    rest_attrs: Vec<Attr>,
}

impl Walk<'_> {
    fn add(&self, posts: &mut Vec<Post>) {
        if let Some(ms) = self.adds.get(&self.ev) {
            for m in ms {
                if !posts.iter().any(|p| &p.mark == m) {
                    posts.push(Post {
                        mark: m.clone(),
                        detached: false,
                    });
                }
            }
        }
    }

    fn walk(&mut self, items: Vec<Item>, top: bool, counting: bool) -> Vec<Item> {
        let mut out = Vec::with_capacity(items.len());
        for it in items {
            match it {
                Item::Note(mut n) => {
                    if counting {
                        self.add(&mut n.posts);
                        self.ev += 1;
                    }
                    n.attrs.clear();
                    out.push(Item::Note(n));
                }
                Item::Chord(mut c) => {
                    if counting {
                        self.add(&mut c.posts);
                        self.ev += 1;
                    }
                    c.attrs.clear();
                    out.push(Item::Chord(c));
                }
                Item::Rest(mut r) => {
                    if counting {
                        self.ev += 1;
                    }
                    self.rest_attrs.append(&mut r.attrs);
                    out.push(Item::Rest(r));
                }
                Item::Tempo { text, unit, bpm } => {
                    let hidden = counting && self.hide.contains(&self.tempo);
                    if counting {
                        self.tempo += 1;
                    }
                    match (hidden, text) {
                        (false, text) => out.push(Item::Tempo { text, unit, bpm }),
                        (true, Some(t)) => out.push(Item::Tempo {
                            text: Some(t),
                            unit: None,
                            bpm: None,
                        }),
                        (true, None) => {}
                    }
                }
                Item::Tuplet {
                    num,
                    den,
                    times,
                    items,
                } => out.push(Item::Tuplet {
                    num,
                    den,
                    times,
                    items: self.walk(items, false, counting),
                }),
                Item::Grace { grace, items } => out.push(Item::Grace {
                    grace,
                    items: self.walk(items, false, counting),
                }),
                Item::Group { items } => out.push(Item::Group {
                    items: self.walk(items, false, counting),
                }),
                Item::Unfold { times, items } => out.push(Item::Unfold {
                    times,
                    items: self.walk(items, false, counting),
                }),
                Item::Span { items, .. } => out.extend(self.walk(items, false, counting)),
                Item::Volta {
                    times,
                    items,
                    alternatives,
                } => {
                    let c = counting && top;
                    let items = self.walk(items, false, c);
                    let alternatives = alternatives
                        .into_iter()
                        .map(|a| self.walk(a, false, c))
                        .collect();
                    out.push(Item::Volta {
                        times,
                        items,
                        alternatives,
                    });
                }
                other => out.push(other),
            }
        }
        out
    }
}

/// Print every part: the extended layer as notation where it has a print form.
pub fn print(doc: &Doc) -> Result<Printed, String> {
    let mut dropped = vec![];
    let mut out_items = vec![];
    for top in &doc.items {
        match top {
            Top::Edits { .. } => {}
            Top::Header { entries } => {
                let fields: Vec<String> = entries
                    .iter()
                    .filter_map(|e| match e {
                        HeaderEntry::Field { key, value } if key != "format" => {
                            Some(format!("  {key} = \"{}\"", value.replace('"', "\\\"")))
                        }
                        _ => None,
                    })
                    .collect();
                if !fields.is_empty() {
                    out_items.push(Top::Raw {
                        text: format!("\\header {{\n{}\n}}", fields.join("\n")),
                    });
                }
            }
            Top::Music { name, items } => {
                let (items, d) = print_part(doc, name, items)?;
                dropped.extend(d);
                out_items.push(Top::Music {
                    name: name.clone(),
                    items,
                });
            }
            other => out_items.push(other.clone()),
        }
    }
    Ok(Printed {
        doc: Doc {
            format: doc.format.clone(),
            items: out_items,
        },
        dropped,
    })
}

fn print_part(doc: &Doc, part: &str, items: &[Item]) -> Result<(Vec<Item>, Vec<Dropped>), String> {
    let mv = unfold(doc, part, false, None)?;
    let mut dropped: Vec<Dropped> = vec![];
    let mut seen_drop = BTreeSet::new();
    let mut drop = |addr: Option<String>, f: &Field, reason: &str| {
        if seen_drop.insert((addr.clone(), f.attr.key.clone(), f.attr.value.clone())) {
            dropped.push(Dropped {
                part: part.into(),
                address: addr,
                key: f.attr.key.clone(),
                value: f.attr.value.clone(),
                reason: reason.into(),
            });
        }
    };
    let mut ords = vec![];
    ordinals(items, true, true, &mut ords, &mut 0);
    let mut copies: BTreeMap<usize, usize> = BTreeMap::new();
    for o in &ords {
        *copies.entry(*o).or_insert(0) += 1;
    }
    let ord_of = |n: &Played| ords.get(n.wids[0]).copied();

    // the marks to add, in the order asked: (ordinal, mark, the wids asking, address, field)
    let mut want: Vec<(usize, Mark, BTreeSet<usize>, String, Field)> = vec![];
    let mut index: BTreeMap<(usize, String), usize> = BTreeMap::new();
    let mut ask = |n: &Played, f: &Field, m: Mark, at: Option<&Played>| {
        let at = at.unwrap_or(n);
        let Some(o) = ord_of(at) else { return };
        let k = *index.entry((o, format!("{m:?}"))).or_insert_with(|| {
            let addr = format!("{}.{}", at.address.0, at.address.1);
            want.push((o, m, BTreeSet::new(), addr, f.clone()));
            want.len() - 1
        });
        want[k].2.insert(at.wids[0]);
    };
    let mut prev_word: BTreeMap<&str, Option<(String, String)>> = BTreeMap::new();
    let mut hide_bars: BTreeSet<i64> = BTreeSet::new();
    let hide_all = mv.whole_part.iter().any(|f| f.attr.key == "tempo");
    for f in &mv.whole_part {
        if f.attr.key != "tempo" {
            drop(Some("*".into()), f, "a whole part's field: not printed");
        }
    }
    for a in &mv.at_edits {
        for f in &a.fields {
            if f.attr.key == "tempo" {
                hide_bars.insert(a.bar);
            } else {
                drop(Some(format!("{}@{}", a.bar, a.beat)), f, NOT_PRINTABLE);
            }
        }
    }
    for (i, n) in mv.notes.iter().enumerate() {
        let addr = Some(format!("{}.{}", n.address.0, n.address.1));
        let last = last_fields(n);
        // the passages: a word at a run's first note, its end word after it
        for key in PASSAGES {
            let now = last.get(key).and_then(|f| {
                let v = f.attr.value.as_deref()?;
                passage_word(key, v).map(|w| (v.to_string(), w, *f))
            });
            let before = prev_word.get(key).cloned().flatten();
            match (&now, &before) {
                (Some((v, w, f)), b) if b.as_ref().is_none_or(|(pv, _)| pv != v) => {
                    ask(n, f, text(w), None)
                }
                (None, Some((pv, _))) => {
                    if let Some(end) = passage_end(key, pv)
                        && let Some(f) = n.fields.first().or(mv.notes[i - 1].fields.first())
                    {
                        ask(n, f, text(end), None);
                    }
                }
                _ => {}
            }
            prev_word.insert(key, now.map(|(v, w, _)| (v, w)));
        }
        for f in last.values() {
            let Attr { key, value } = &f.attr;
            let v = value.as_deref().unwrap_or("");
            if key.starts_with('-') {
                continue; // a reading suppressed: the mark stays printed
            }
            if value.is_none() && vocab::is_mark(key) {
                ask(n, f, mark_named(key), None);
                continue;
            }
            match key.as_str() {
                "bow" => ask(
                    n,
                    f,
                    Mark::Named {
                        dir: None,
                        name: if v == "up" { "upbow" } else { "downbow" }.into(),
                    },
                    None,
                ),
                "finger" => match v.parse::<u8>() {
                    Ok(d) => ask(
                        n,
                        f,
                        Mark::Fingering {
                            dir: Dir::Neutral,
                            finger: d,
                        },
                        None,
                    ),
                    Err(_) => ask(
                        n,
                        f,
                        Mark::Named {
                            dir: None,
                            name: "thumb".into(),
                        },
                        None,
                    ),
                },
                "dyn" if v == "niente" => ask(
                    n,
                    f,
                    Mark::Text {
                        dir: Some(Dir::Down),
                        text: "niente".into(),
                    },
                    None,
                ),
                "dyn" => ask(n, f, Mark::Dynamic { name: v.into() }, None),
                "hairpin" => ask(
                    n,
                    f,
                    Mark::Hairpin {
                        sign: match v {
                            "<" => '<',
                            ">" => '>',
                            _ => '!',
                        },
                    },
                    None,
                ),
                "stroke" => match v {
                    "staccato" => ask(n, f, mark_named("staccato"), None),
                    "portato" => ask(n, f, mark_named("portato"), None),
                    "lh_pizz" => ask(n, f, mark_named("stopped"), None),
                    "snap" => ask(n, f, mark_named("snappizzicato"), None),
                    _ if passage_word("stroke", v).is_some() => {}
                    _ => drop(addr.clone(), f, NOT_PRINTABLE),
                },
                "harmonic" if v == "natural" => ask(n, f, mark_named("flageolet"), None),
                "harmonic" => drop(
                    addr.clone(),
                    f,
                    "an artificial harmonic needs its touched note",
                ),
                "trem_per_beat" => {
                    let k = vocab::number(v).unwrap_or(0.0) * 4.0;
                    if k >= 8.0 && k.fract() == 0.0 && (k as u32).is_power_of_two() {
                        ask(n, f, Mark::Tremolo { n: k as u32 }, None);
                    } else {
                        drop(addr.clone(), f, "not a written note value");
                    }
                }
                "trem" if last.contains_key("trem_per_beat") => {}
                "slide" if matches!(v, "port" | "gliss") && i > 0 => {
                    ask(n, f, mark_named("glissando"), Some(&mv.notes[i - 1]))
                }
                "tempo" => {
                    hide_bars.insert(n.address.0);
                }
                k if PASSAGES.contains(&k) && passage_word(k, v).is_some() => {}
                _ => drop(addr.clone(), f, NOT_PRINTABLE),
            }
        }
    }
    let mut adds: BTreeMap<usize, Vec<Mark>> = BTreeMap::new();
    for (o, m, wids, addr, f) in want {
        if wids.len() < copies.get(&o).copied().unwrap_or(1) {
            drop(
                Some(addr),
                &f,
                "on one copy of a \\repeat unfold: the print has one body",
            );
            continue;
        }
        adds.entry(o).or_default().push(m);
    }
    let hide: BTreeSet<usize> = mv
        .tempi
        .iter()
        .enumerate()
        .filter(|(_, t)| {
            hide_all || hide_bars.contains(&(place_in(&mv.meter, t.0).0 + mv.bar_offset))
        })
        .map(|(k, _)| k)
        .collect();
    let mut w = Walk {
        adds: &adds,
        hide: &hide,
        ev: 0,
        tempo: 0,
        rest_attrs: vec![],
    };
    let items = w.walk(items.to_vec(), true, true);
    for a in w.rest_attrs {
        dropped.push(Dropped {
            part: part.into(),
            address: None,
            key: a.key,
            value: a.value,
            reason: "a field on a rest".into(),
        });
    }
    Ok((items, dropped))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::format::format;
    use crate::parse::parse;

    #[test]
    fn the_extended_layer_prints_or_is_listed() {
        let d = parse(
            "\\tutti {\n  title = \"A phrase\"\n  part vn violin solo\n}\n\
             vn = { \\time 2/4 \\tempo \"Allegro\" 4 = 120 \
             @span{ string=D vib=molto } { d'8 e'8 f'8 g'8 } | a'4@{ stroke=pizz } b'4@{ stroke=pizz } | c''2 | }\n\
             \\edits vn {\n  1.1 d' bow=down finger=0 x-study=3\n  1.2 e' stroke=legato\n  1 tempo=hidden\n  3.1 c'' dyn=p accent\n}\n",
        )
        .unwrap();
        let p = print(&d).unwrap();
        let text = format(&p.doc);
        assert!(text.contains("\\tempo \"Allegro\""), "{text}");
        assert!(!text.contains("= 120"), "{text}");
        assert!(
            text.contains("d'8^\"sul D\"^\"molto vib.\"\\downbow-0"),
            "{text}"
        );
        assert!(text.contains("a'4^\"ord.\"^\"pizz.\""), "{text}");
        assert!(!text.contains("b'4^\"pizz.\""), "{text}");
        assert!(text.contains("c''2^\"arco\"->\\p"), "{text}");
        assert!(
            text.contains("\\header {\n  title = \"A phrase\"\n}"),
            "{text}"
        );
        assert!(!text.contains('@'), "{text}");
        assert!(!text.contains("\\edits"), "{text}");
        let keys: Vec<&str> = p.dropped.iter().map(|x| x.key.as_str()).collect();
        assert_eq!(keys, ["x-study", "stroke"], "{:?}", p.dropped);
        // printing a printed score changes nothing
        let again = print(&parse(&text).unwrap()).unwrap();
        assert_eq!(format(&again.doc), text);
        assert!(again.dropped.is_empty());
    }
}
