//! The bowing planner: `tutti/strings/violin/bowing.py` (VN5d) ported, with pins and reasons.
//!
//! Which way the bow moves on each stroke: the rule of the down-bow (a bar's first beat down, as
//! commonly taught; model knowledge) against alternation, where a hook (two strokes the same way)
//! is cheap in a rest. The CNSM soloist's motion capture backs it (Python's docstring has his
//! counts). And a slur longer than the bow is divided at the downbeat inside it that best halves
//! the bow it needs (`divide_slurs`).
//!
//! What this adds: a stroke's direction pinned by the score (a down-bow / up-bow sign, an edit) is
//! kept and the rest planned around it; a division pinned by an edit is made first; each
//! direction says why (the first stroke, alternation, a hook, a pin) and what the other direction
//! would cost over the plan. Without pins the arithmetic is Python's.

use serde::{Deserialize, Serialize};
use tutti_strings::player::profile::PlayerProfile;

pub const PLANNER: &str = "bowing";
pub const VERSION: &str = "1";
/// provisional (model knowledge): a downbeat up-bow costs more than one hook, less than two
pub const DOWNBEAT_UP: f64 = 1.0;
pub const HOOK: f64 = 0.6;
pub const HOOK_IN_REST: f64 = 0.1;
/// a downbeat inside a stroke taken up-bow, x DOWNBEAT_UP (the soloist's hook at Tchaikovsky
/// bar 25)
pub const INNER_DOWNBEAT: f64 = 1.0;
pub const REST_S: f64 = 0.05;
/// a slur needing more of the bow than this is divided (provisional, between the soloist's
/// undivided 0.90 and divided 1.33: `bowing.DIVIDE_NEED`)
pub const DIVIDE_NEED: f64 = 1.0;

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Stroke {
    pub t0: f64,
    pub t1: f64,
    /// it starts on a bar's first beat
    pub downbeat: bool,
    #[serde(default)]
    pub rest_before: bool,
    /// a bar's first beat falls inside it (a slur over the barline)
    #[serde(default)]
    pub inner_downbeat: bool,
}

fn up_cost(s: &Stroke) -> f64 {
    DOWNBEAT_UP
        * if s.downbeat {
            1.0
        } else if s.inner_downbeat {
            INNER_DOWNBEAT
        } else {
            0.0
        }
}

/// The directions, +1 down and -1 up, Python's dict order.
const DIRS: [i32; 2] = [1, -1];

fn ix(d: i32) -> usize {
    usize::from(d < 0)
}

fn hook_cost(s: &Stroke) -> f64 {
    if s.rest_before { HOOK_IN_REST } else { HOOK }
}

/// The cost of direction `d` on stroke `s`: its own, and a pin's refusal of the other.
fn own(s: &Stroke, d: i32, pin: Option<i32>) -> f64 {
    if pin.is_some_and(|p| p != d) {
        return f64::INFINITY;
    }
    if d < 0 { up_cost(s) } else { 0.0 }
}

/// Why a stroke goes its way.
#[derive(Clone, Debug, PartialEq, Serialize)]
pub struct Reason {
    /// "pinned", "first", "alternate", "hook"
    pub rule: String,
    pub why: String,
    /// what the plan paid at the stroke (the hook, the up-bow on a downbeat)
    pub cost: f64,
    /// the other direction's extra cost over the whole plan (infinite against a pin)
    pub other_extra: f64,
}

/// `plan(strokes)` with pins (one per stroke: +1, -1 or none) and reasons: the cheapest
/// directions (a two-state Viterbi).
pub fn plan_explained(strokes: &[Stroke], pins: &[Option<i32>]) -> Vec<(i32, Reason)> {
    if strokes.is_empty() {
        return vec![];
    }
    let pin = |i: usize| pins.get(i).copied().flatten();
    let mut cost = [0.0; 2];
    for d in DIRS {
        cost[ix(d)] = own(&strokes[0], d, pin(0));
    }
    let mut fwd = vec![cost];
    let mut back: Vec<[i32; 2]> = vec![];
    for (i, s) in strokes.iter().enumerate().skip(1) {
        let mut nc = [0.0; 2];
        let mut bk = [0; 2];
        for d in DIRS {
            let mut best: Option<(f64, i32)> = None;
            for q in DIRS {
                let c = cost[ix(q)] + if q != d { 0.0 } else { hook_cost(s) };
                if best.is_none_or(|b| c < b.0) {
                    best = Some((c, q));
                }
            }
            let (c, q) = best.expect("two directions");
            nc[ix(d)] = c + own(s, d, pin(i));
            bk[ix(d)] = q;
        }
        cost = nc;
        back.push(bk);
        fwd.push(cost);
    }
    // min(cost, key=cost.get): the first of the dict's order on a tie
    let mut d = if cost[1] < cost[0] { -1 } else { 1 };
    let total = cost[ix(d)];
    let mut out = vec![d];
    for bk in back.iter().rev() {
        d = bk[ix(d)];
        out.push(d);
    }
    out.reverse();
    // the backward pass: the cheapest rest from each direction
    let n = strokes.len();
    let mut bwd = vec![[0.0; 2]; n];
    for i in (0..n - 1).rev() {
        let s = &strokes[i + 1];
        for q in DIRS {
            bwd[i][ix(q)] = DIRS
                .iter()
                .map(|&d| {
                    (if q != d { 0.0 } else { hook_cost(s) })
                        + own(s, d, pin(i + 1))
                        + bwd[i + 1][ix(d)]
                })
                .fold(f64::INFINITY, f64::min);
        }
    }
    let name = |d: i32| if d > 0 { "down" } else { "up" };
    (0..n)
        .map(|i| {
            let d = out[i];
            let s = &strokes[i];
            let other = fwd[i][ix(-d)] + bwd[i][ix(-d)] - total;
            let mut cost = if d < 0 { up_cost(s) } else { 0.0 };
            let (rule, why) = if pin(i).is_some() {
                ("pinned", format!("{} as the score marks it", name(d)))
            } else if i == 0 {
                let w = if d > 0 && s.downbeat {
                    "down: the bar's first beat".to_string()
                } else {
                    format!("{}: the first stroke", name(d))
                };
                ("first", w)
            } else if d == out[i - 1] {
                cost += hook_cost(s);
                let place = if s.rest_before { "in a rest, " } else { "" };
                (
                    "hook",
                    format!(
                        "{} again ({place}a hook costs {}): alternating costs {} more",
                        name(d),
                        hook_cost(s),
                        fmt_cost(other)
                    ),
                )
            } else {
                let w = if d > 0 && s.downbeat {
                    format!("{}: alternates, on the bar's first beat", name(d))
                } else {
                    format!("{}: alternates", name(d))
                };
                ("alternate", w)
            };
            (
                d,
                Reason {
                    rule: rule.into(),
                    why,
                    cost,
                    other_extra: other,
                },
            )
        })
        .collect()
}

fn fmt_cost(c: f64) -> String {
    if c.is_finite() {
        format!("{:.2}", c)
    } else {
        "a pin".into()
    }
}

/// `plan(strokes)`: +1 (down) / -1 (up) per stroke.
pub fn plan(strokes: &[Stroke]) -> Vec<i32> {
    plan_explained(strokes, &[])
        .into_iter()
        .map(|x| x.0)
        .collect()
}

/// A note as the stroke planners read it (`score.Schedule.notes`' (t0, t1, bar, beat, stroke) and
/// the level at its onset).
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct SNote {
    pub t0: f64,
    pub t1: f64,
    pub bar: i64,
    /// quarters into the bar (0: its first beat)
    pub beat: f64,
    pub stroke: i64,
    /// the level at its onset (`player.dynamics`' velocity; none: 0.5, as `divide_slurs`)
    #[serde(default)]
    pub vel: Option<f64>,
    /// an edit divides the slur here (a pin)
    #[serde(default)]
    pub divide: bool,
}

fn on_beat(n: &SNote) -> bool {
    n.beat.abs() < 1e-6
}

/// What `divide_slurs` returns: each note's stroke, the cuts (bar, the note's index in its
/// bar), the strokes' spans in time order, and each cut's reason.
#[derive(Clone, Debug, PartialEq, Serialize)]
pub struct Divided {
    pub strokes: Vec<i64>,
    pub cuts: Vec<(i64, usize)>,
    pub spans: Vec<(f64, f64)>,
    /// (note index, why), in the order the cuts were made
    pub why: Vec<(usize, String)>,
}

/// `divide_slurs(sch, need_bows)`: each slur needing more than `need_bows` of the bow (the
/// bow's speed at each note's level x its length, over `BOW_LENGTH_M`) divided at the downbeat
/// inside it that best halves the need, again while a part needs more; a slur with no downbeat
/// inside is left whole. Pinned divisions (`SNote.divide`) are made first.
pub fn divide_slurs(prof: &PlayerProfile, notes: &[SNote], need_bows: f64) -> Divided {
    let need: Vec<f64> = notes
        .iter()
        .map(|n| {
            (n.t1 - n.t0) * prof.dynamics(n.vel.unwrap_or(0.5)).0 / prof.constants.bow_length_m
        })
        .collect();
    let mut stroke: Vec<i64> = notes.iter().map(|n| n.stroke).collect();
    let mut nxt = stroke.iter().copied().max().unwrap_or(0) + 1;
    let mut cuts: Vec<usize> = vec![];
    let mut why = vec![];
    // the groups in their first note's order (a dict's insertion order)
    let mut groups: Vec<(i64, Vec<usize>)> = vec![];
    for (i, s) in stroke.iter().enumerate() {
        match groups.iter_mut().find(|g| g.0 == *s) {
            Some(g) => g.1.push(i),
            None => groups.push((*s, vec![i])),
        }
    }
    let mut work: Vec<Vec<usize>> = vec![];
    for (_, idx) in groups {
        // the pins first: a new stroke from each pinned note after the slur's first
        let mut part = vec![];
        let mut num = None;
        for &i in &idx {
            if notes[i].divide && !part.is_empty() {
                work.push(std::mem::take(&mut part));
                cuts.push(i);
                why.push((i, "divided here, as the score marks it".to_string()));
                num = Some(nxt);
                nxt += 1;
            }
            if let Some(s) = num {
                stroke[i] = s;
            }
            part.push(i);
        }
        work.push(part);
    }
    while let Some(idx) = work.pop() {
        let total: f64 = idx.iter().map(|&i| need[i]).fold(0.0, |a, b| a + b);
        let inner: Vec<usize> = (1..idx.len())
            .filter(|&k| on_beat(&notes[idx[k]]))
            .collect();
        if total <= need_bows || inner.is_empty() {
            continue;
        }
        let half = |k: usize| {
            let s: f64 = idx[..k].iter().map(|&i| need[i]).fold(0.0, |a, b| a + b);
            (s - total / 2.0).abs()
        };
        let mut k = inner[0];
        for &c in &inner[1..] {
            if half(c) < half(k) {
                k = c;
            }
        }
        for &i in &idx[k..] {
            stroke[i] = nxt;
        }
        nxt += 1;
        cuts.push(idx[k]);
        why.push((
            idx[k],
            format!(
                "the slur needs {total:.2} of the bow at its levels (more than {need_bows}): \
                 divided at the downbeat that best halves it"
            ),
        ));
        work.push(idx[..k].to_vec());
        work.push(idx[k..].to_vec());
    }
    let mut spans: Vec<(i64, f64, f64)> = vec![];
    for (n, s) in notes.iter().zip(&stroke) {
        match spans.iter_mut().find(|x| x.0 == *s) {
            Some(x) => {
                x.1 = x.1.min(n.t0);
                x.2 = x.2.max(n.t1);
            }
            None => spans.push((*s, n.t0, n.t1)),
        }
    }
    let mut spans: Vec<(f64, f64)> = spans.into_iter().map(|x| (x.1, x.2)).collect();
    spans.sort_by(|a, b| a.0.total_cmp(&b.0).then(a.1.total_cmp(&b.1)));
    let mut sorted = cuts.clone();
    sorted.sort_unstable();
    let keys = sorted
        .iter()
        .map(|&i| {
            let k = (0..i).filter(|&j| notes[j].bar == notes[i].bar).count();
            (notes[i].bar, k)
        })
        .collect();
    Divided {
        strokes: stroke,
        cuts: keys,
        spans,
        why,
    }
}

/// `schedule_strokes(sch)`: the strokes (notes sharing a stroke number) in time order, and each
/// note's stroke index.
pub fn schedule_strokes(notes: &[SNote]) -> (Vec<Stroke>, Vec<usize>) {
    let mut order: Vec<i64> = vec![];
    let mut first: Vec<usize> = vec![];
    let mut span: Vec<(f64, f64)> = vec![];
    let mut inner: Vec<bool> = vec![];
    for (i, n) in notes.iter().enumerate() {
        let k = match order.iter().position(|s| *s == n.stroke) {
            Some(k) => {
                if on_beat(n) {
                    inner[k] = true;
                }
                k
            }
            None => {
                order.push(n.stroke);
                first.push(i);
                span.push((n.t0, n.t1));
                inner.push(false);
                order.len() - 1
            }
        };
        span[k].0 = span[k].0.min(n.t0);
        span[k].1 = span[k].1.max(n.t1);
    }
    let mut out = vec![];
    let mut prev_end: Option<f64> = None;
    for k in 0..order.len() {
        let (a, b) = span[k];
        out.push(Stroke {
            t0: a,
            t1: b,
            downbeat: on_beat(&notes[first[k]]),
            rest_before: prev_end.is_some_and(|e| a - e > REST_S),
            inner_downbeat: inner[k],
        });
        prev_end = Some(b);
    }
    let of_note = notes
        .iter()
        .map(|n| order.iter().position(|s| *s == n.stroke).expect("seen"))
        .collect();
    (out, of_note)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn st(t0: f64, downbeat: bool, rest_before: bool) -> Stroke {
        Stroke {
            t0,
            t1: t0 + 0.5,
            downbeat,
            rest_before,
            inner_downbeat: false,
        }
    }

    #[test]
    fn an_upbeat_hooks_into_the_downbeat_in_a_rest() {
        // up (upbeat), then two strokes, the second on a downbeat after a rest
        let s = [
            st(0.0, false, false),
            st(0.5, false, false),
            st(1.5, true, true),
        ];
        let p = plan_explained(&s, &[]);
        let dirs: Vec<i32> = p.iter().map(|x| x.0).collect();
        assert_eq!(dirs, vec![1, -1, 1]);
        assert_eq!(p[2].1.rule, "alternate");
        // a downbeat taken after an odd count: a hook, in the rest
        let s = [st(0.0, true, false), st(1.5, true, true)];
        let p = plan_explained(&s, &[]);
        assert_eq!(p.iter().map(|x| x.0).collect::<Vec<_>>(), vec![1, 1]);
        assert_eq!(p[1].1.rule, "hook");
        assert!((p[1].1.other_extra - (DOWNBEAT_UP - HOOK_IN_REST)).abs() < 1e-12);
    }

    #[test]
    fn a_pin_is_kept_and_the_rest_planned_around_it() {
        let s = [
            st(0.0, true, false),
            st(0.5, false, false),
            st(1.0, false, false),
        ];
        let p = plan_explained(&s, &[None, Some(1), None]);
        assert_eq!(p.iter().map(|x| x.0).collect::<Vec<_>>(), vec![1, 1, -1]);
        assert_eq!(p[1].1.rule, "pinned");
        assert!(p[1].1.other_extra.is_infinite());
        // unpinned, the plan alternates
        assert_eq!(plan(&s), vec![1, -1, 1]);
    }
}
