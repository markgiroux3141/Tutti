//! An instrument's capability manifest (docs/orchestration/SCORE_FORMAT.md "Capability
//! manifests"): the vocabulary terms it plays, their status and bounds. It bounds the extended
//! layer: a term outside it is an error, a term not built is kept and played by its fallback,
//! and both are reported.

use crate::ast::Doc;
use crate::unfold::{Field, Finding, unfold};
use crate::vocab;
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct OpenString {
    pub name: String,
    pub open_midi: i32,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct TermStatus {
    /// "built" | "partly" | "not_built"
    pub status: String,
    /// the values it plays (a subset of the term's)
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub values: Option<Vec<String>>,
    /// [low, high] for a number
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub range: Option<[f64; 2]>,
    /// what plays instead: a value, or {value: value}, or "ignored"
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub fallback: Option<serde_json::Value>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub source: Option<String>,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Manifest {
    pub instrument: String,
    pub family: String,
    /// the format's vocabulary it names ("tutti-score 1.0")
    pub vocabulary: String,
    pub strings: Vec<OpenString>,
    pub terms: BTreeMap<String, TermStatus>,
    #[serde(default)]
    pub sources: BTreeMap<String, String>,
}

impl Manifest {
    /// The manifest names only vocabulary terms of its family, with values the terms allow.
    pub fn validate(&self) -> Vec<String> {
        let mut out = vec![];
        if let Err(e) = crate::parse::check_format(&self.vocabulary) {
            out.push(e);
        }
        for (k, st) in &self.terms {
            let Some(t) = vocab::term(k) else {
                out.push(format!("{}: {k} is not a vocabulary term", self.instrument));
                continue;
            };
            if t.family != "any" && t.family != self.family {
                out.push(format!("{}: {k} belongs to {}", self.instrument, t.family));
            }
            if !matches!(st.status.as_str(), "built" | "partly" | "not_built") {
                out.push(format!("{}: {k}'s status {:?}", self.instrument, st.status));
            }
            if let (Some(vs), vocab::Kind::Words(ws)) = (&st.values, t.kind) {
                for v in vs {
                    if !ws.contains(&v.as_str()) {
                        out.push(format!(
                            "{}: {k}={v} is not one of the term's",
                            self.instrument
                        ));
                    }
                }
            }
        }
        out
    }

    pub fn string_names(&self) -> Vec<&str> {
        self.strings.iter().map(|s| s.name.as_str()).collect()
    }

    /// Check one field; `None` when it plays as written.
    pub fn check_field(&self, key: &str, value: Option<&str>) -> Option<(String, String)> {
        let term = match vocab::check(key, value) {
            Ok(Some(t)) => t,
            Ok(None) => return None,
            Err(e) => return Some(("error".into(), e)),
        };
        if term.family == "any" {
            return None;
        }
        if term.family != self.family {
            return Some((
                "error".into(),
                format!(
                    "{key} is a {} term; the {} doesn't play it",
                    term.family, self.instrument
                ),
            ));
        }
        let Some(st) = self.terms.get(key) else {
            return Some((
                "error".into(),
                format!("{key} is not in the {}'s manifest", self.instrument),
            ));
        };
        if key == "string"
            && let Some(v) = value
            && !self.string_names().contains(&v)
        {
            return Some((
                "error".into(),
                format!(
                    "string={v}: the {} has {}",
                    self.instrument,
                    self.string_names().join(" ")
                ),
            ));
        }
        let fallback = |v: &str| -> String {
            match &st.fallback {
                Some(serde_json::Value::Object(m)) => m
                    .get(v)
                    .and_then(|x| x.as_str())
                    .map_or("ignored".into(), |s| format!("plays as {s}")),
                Some(serde_json::Value::String(s)) if s == "ignored" => "ignored".into(),
                Some(serde_json::Value::String(s)) => format!("plays as {s}"),
                _ => "ignored".into(),
            }
        };
        if let (Some(vs), Some(v)) = (&st.values, value)
            && !vs.iter().any(|x| x == v)
        {
            return Some((
                "warning".into(),
                format!(
                    "{key}={v} is not built on the {}: {}",
                    self.instrument,
                    fallback(v)
                ),
            ));
        }
        if st.status == "not_built" {
            return Some((
                "warning".into(),
                format!(
                    "{key} is not built on the {}: kept, {}",
                    self.instrument,
                    fallback(value.unwrap_or(""))
                ),
            ));
        }
        if let (Some([lo, hi]), Some(x)) = (st.range, value.and_then(vocab::number))
            && (x < lo || x > hi)
        {
            return Some((
                "warning".into(),
                format!("{key}={x} is outside the {}'s {lo}..{hi}", self.instrument),
            ));
        }
        None
    }
}

/// The written marks a manifest bounds too (the mark, the term and value it reads as).
const MARK_TERMS: [(&str, &str, &str); 4] = [
    ("snappizzicato", "stroke", "snap"),
    ("stopped", "stroke", "lh_pizz"),
    ("flageolet", "harmonic", "natural"),
    ("harmonic", "harmonic", "artificial"),
];

/// Check every part with an instrument in the header against its manifest.
pub fn check(doc: &Doc, manifests: &BTreeMap<String, Manifest>) -> Vec<Finding> {
    let mut out = vec![];
    let parts = doc.header_parts();
    if parts.is_empty() {
        out.push(Finding::new(
            "info",
            "",
            None,
            "no \\tutti header: the parts' instruments are unknown, nothing checked".into(),
        ));
    }
    for (id, instrument, _) in parts {
        let Some(m) = manifests.get(instrument) else {
            out.push(Finding::new(
                "warning",
                id,
                None,
                format!("no manifest for {instrument}"),
            ));
            continue;
        };
        let mv = match unfold(doc, id, false, None) {
            Ok(mv) => mv,
            Err(e) => {
                out.push(Finding::new("error", id, None, e));
                continue;
            }
        };
        out.extend(mv.findings.iter().cloned());
        let mut seen = std::collections::BTreeSet::new();
        let mut one = |addr: String, f: &Field, out: &mut Vec<Finding>| {
            if let Some((level, msg)) = m.check_field(&f.attr.key, f.attr.value.as_deref())
                && seen.insert((addr.clone(), msg.clone()))
            {
                out.push(Finding::new(&level, id, Some(addr), msg));
            }
        };
        for f in &mv.whole_part {
            one("*".into(), f, &mut out);
        }
        for a in &mv.at_edits {
            for f in &a.fields {
                one(format!("{}@{}", a.bar, a.beat), f, &mut out);
            }
        }
        for n in &mv.notes {
            let addr = format!("{}.{}", n.address.0, n.address.1);
            for f in &n.fields {
                one(addr.clone(), f, &mut out);
            }
            for (mark, key, value) in MARK_TERMS {
                if n.marks.contains(mark)
                    && let Some((level, msg)) = m.check_field(key, Some(value))
                {
                    out.push(Finding::new(
                        &level,
                        id,
                        Some(addr.clone()),
                        format!("the written {mark}: {msg}"),
                    ));
                }
            }
        }
    }
    out
}
