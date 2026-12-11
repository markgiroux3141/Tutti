//! What follows the event loop: `player.damp_open` (the open strings a note leaves, touched), and
//! the instrument wrapper's after-steps: `cello._force_by_dynamic` (the viola's and the bass's the
//! same on their own numbers) and `bass.gate` (the C extension's gate and keys).

use super::{Performance, py_slice};
use crate::player::npy::{clip, cpow, fkey, interp, linspace, maximum, py_round};
use crate::player::profile::{ForceByDynamic, Gate, PlayerProfile};
use std::collections::HashMap;

/// `_force_by_dynamic(ctl)`: each string's force times zr ** (p - 1), p interpolated on the log of
/// the A-referred force.
pub(crate) fn force_by_dynamic(fd: &ForceByDynamic, perf: &mut Performance) {
    let zr = fd.zr;
    for row in perf.bow_force_n.chunks_exact_mut(4) {
        let mut f_a = 0.0;
        for s in 0..4 {
            f_a += row[s] / zr[s];
        }
        let pw = interp(maximum(f_a, 1e-9).ln(), &fd.nodes, &fd.powers);
        for s in 0..4 {
            row[s] *= zr[s].powf(pw - 1.0);
        }
    }
}

/// `np.round(x, 9)`: times 1e9, to the nearest even integer, over 1e9.
fn np_round9(x: f64) -> f64 {
    (x * 1e9).round_ties_even() / 1e9
}

/// `bass.gate(ctl, plan)`: the gate (offset 0) and keys (-1..) as finger columns of their own, set
/// `lead_s` before each E-string note and held until the next asks for another; the string behind
/// the closed gate lightly damped.
pub(crate) fn gate(g: &Gate, fs: f64, perf: &mut Performance) {
    let n = perf.n;
    let mut notes: Vec<(f64, i32)> = perf
        .plan
        .notes
        .iter()
        .filter(|q| q.2.string == 0)
        .map(|q| (q.0, q.2.offset))
        .collect();
    for (t, places) in &perf.plan.chords {
        notes.extend(
            places
                .iter()
                .filter(|q| q.string == 0)
                .map(|q| (*t, q.offset)),
        );
    }
    notes.sort_by(|a, b| a.partial_cmp(b).expect("finite note times"));
    let mut state = vec![0i32; n];
    for &(t, o) in &notes {
        let a = (((t - g.lead_s) * fs) as i64).max(0);
        let v = if o < 0 { o.max(g.low) } else { 0 };
        let (lo, _) = py_slice(a, n as i64, n);
        for s in state[lo..].iter_mut() {
            *s = v;
        }
    }
    let ramp = ((g.ramp_s * fs) as i64).max(1) as usize;
    let w = 1.0 / ramp as f64;
    // the box filter's sum over the last `ramp` samples, rounded to 9 places: numpy sums the ones
    // times 1 / ramp in its own order, and any order rounds the same (k / ramp is far from a tie
    // at 9 places for the ramps the bass uses: checked by the agreement tests)
    let ramped = |on: &dyn Fn(usize) -> bool| -> Vec<f64> {
        let mut out = vec![0.0; n];
        let mut count = 0usize;
        for (i, o) in out.iter_mut().enumerate() {
            if on(i) {
                count += 1;
            }
            if i >= ramp && on(i - ramp) {
                count -= 1;
            }
            *o = clip(np_round9(count as f64 * w), 0.0, 1.0);
        }
        out
    };
    let mut cols: Vec<(Vec<f64>, f64)> = Vec::new();
    for &(o, x) in &g.stops {
        cols.push((ramped(&|i| state[i] == o), x));
    }
    let home = ramped(&|i| state[i] == 0);
    cols.push((home.iter().map(|h| g.damp_press * h).collect(), g.damp_x_m));
    for (press, x) in cols {
        perf.finger_string.push(
            press
                .iter()
                .map(|&p| if p > 0.0 { 0.0 } else { -1.0 })
                .collect(),
        );
        perf.finger_x_m.push(vec![x; n]);
        perf.finger_press.push(press);
    }
}

/// `damp_open(ctl, plan, end_s, press, lengths_m)`: `DAMP_OPEN`'s touch on each open string a
/// note leaves, held until the string is played again (a finger column of its own per string
/// left at once).
pub(crate) fn damp_open(
    p: &PlayerProfile,
    perf: &mut Performance,
    end_s: f64,
    press: f64,
    lengths_m: &[f64; 4],
) -> usize {
    let n = perf.n;
    let fs = p.fs;
    let open = p.constants.open_midi;
    let notes = &perf.plan.notes;
    let st: Vec<i32> = notes.iter().map(|q| q.2.string).collect();
    let mut chord_of: HashMap<u64, &Vec<crate::player::hand::Place>> = HashMap::new();
    for (t, places) in &perf.plan.chords {
        chord_of.insert(fkey(py_round(*t, 6)), places);
    }
    let chord = |t: f64| {
        chord_of
            .get(&fkey(py_round(t, 6)))
            .copied()
            .filter(|ps| !ps.is_empty())
    };
    let strings_of = |k: usize| -> Vec<i32> {
        match chord(notes[k].0) {
            Some(ps) => ps.iter().map(|q| q.string).collect(),
            None => vec![st[k]],
        }
    };
    let open_left = |k: usize| -> Vec<i32> {
        let mut opens: Vec<i32> = match chord(notes[k - 1].0) {
            Some(ps) => ps
                .iter()
                .filter(|q| q.finger == 0)
                .map(|q| q.string)
                .collect(),
            None => {
                if notes[k - 1].1 == open[st[k - 1] as usize] {
                    vec![st[k - 1]]
                } else {
                    vec![]
                }
            }
        };
        opens.sort_by_key(|&s| s != st[k - 1]);
        let now = strings_of(k);
        opens.into_iter().filter(|s| !now.contains(s)).collect()
    };
    let mut cols: Vec<(Vec<f64>, Vec<f64>, Vec<f64>)> = Vec::new();
    let new_col = || (vec![-1.0; n], vec![0.5 * lengths_m[0]; n], vec![0.0; n]);
    cols.push(new_col());
    let mut count = 0;
    let min_len = (0.06 * fs) as i64;
    let ramp = (0.03 * fs) as i64;
    for k in 1..notes.len() {
        for (j, left) in open_left(k).into_iter().enumerate() {
            let back = (k..notes.len())
                .find(|&q| strings_of(q).contains(&left))
                .map_or(end_s, |q| notes[q].0);
            let a = ((notes[k].0 + 0.03) * fs) as i64;
            let b = (((back - 0.03) * fs) as i64).min(n as i64);
            if b - a < min_len {
                continue;
            }
            let off = notes[k].1 - open[st[k] as usize];
            while cols.len() <= j {
                cols.push(new_col());
            }
            let (f_s, f_x, f_p) = &mut cols[j];
            let x = lengths_m[left as usize]
                * if off != 0 {
                    cpow(2.0, -(off as f64) / 12.0)
                } else {
                    0.8
                };
            let (lo, hi) = py_slice(a, b, n);
            for i in lo..hi {
                f_s[i] = left as f64;
                f_x[i] = x;
                f_p[i] = press;
            }
            let up = linspace(0.0, 1.0, ramp as usize);
            let (lo, hi) = py_slice(a, a + ramp, n);
            for (i, w) in (lo..hi).zip(&up) {
                f_p[i] = press * w;
            }
            let down = linspace(1.0, 0.0, ramp as usize);
            let (lo, hi) = py_slice(b - ramp, b, n);
            for (i, w) in (lo..hi).zip(&down) {
                f_p[i] = press * w;
            }
            count += 1;
        }
    }
    for (f_s, f_x, f_p) in cols {
        perf.finger_string.push(f_s);
        perf.finger_x_m.push(f_x);
        perf.finger_press.push(f_p);
    }
    count
}
