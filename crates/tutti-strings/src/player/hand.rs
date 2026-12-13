//! The left hand's places, before any motion: `player.Place`, `finger_of`, `place` (and the bass's
//! `bass.place`), `chord_places`, `choose`, `trill_finger`, `choose_trill`, `touch_press`,
//! `natural_harmonic`, `artificial_harmonic`.

use super::npy::{py_max, py_min};
use super::profile::PlayerProfile;
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

/// Where a note is played: its string, finger (0 open, 1-4), offset above the open string
/// (semitones) and the hand's position (semitones from the nut to the first finger, - 1).
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub struct Place {
    pub string: i32,
    pub finger: i32,
    pub offset: i32,
    pub position: i32,
}

impl Place {
    pub fn new(string: i32, finger: i32, offset: i32, position: i32) -> Self {
        Self {
            string,
            finger,
            offset,
            position,
        }
    }
}

/// A chord's ranking: (notes moved, stopped notes, |position - base|, position).
type Rank = (i32, i32, i32, i32);

/// The positions searched, nearest `base` first (`sorted(range(1, 25), key=(|b - base|, b))`).
fn positions_near(base: i32) -> Vec<i32> {
    let mut b: Vec<i32> = (1..25).collect();
    b.sort_by_key(|&b| ((b - base).abs(), b));
    b
}

impl PlayerProfile {
    fn open(&self, s: i32) -> i32 {
        self.constants.open_midi[s as usize]
    }

    /// `finger_of(offset, base)`: the instrument's finger table on offset - base.
    pub fn finger_of(&self, offset: i32, base: i32) -> Option<i32> {
        let d = offset - base;
        self.hand
            .finger_table
            .iter()
            .find(|(k, _)| *k == d)
            .map(|(_, f)| *f)
    }

    /// `place(midi, base, only)` (the bass's `place` with its extension where the profile has one).
    pub fn place(&self, midi: i32, base: i32, only: Option<i32>) -> Option<Place> {
        let open = &self.constants.open_midi;
        if let Some(low) = self.hand.extension_low_midi
            && matches!(only, None | Some(0))
            && low <= midi
            && midi < open[0]
        {
            return Some(Place::new(0, 0, midi - open[0], base));
        }
        let strings: Vec<i32> = match only {
            None => (0..4).collect(),
            Some(s) => vec![s],
        };
        let uni = self.hand.unison_semitones;
        for s in strings {
            let d = midi - self.open(s);
            if d == 0 && (base <= 2 || only.is_some()) {
                return Some(Place::new(s, 0, 0, base));
            }
            if d > 0
                && let Some(f) = self.finger_of(d, base)
                && !(d == uni && s < 3 && base <= 2)
            {
                return Some(Place::new(s, f, d, base));
            }
        }
        None
    }

    /// `chord_places(midis, base, keep)`.
    pub fn chord_places(
        &self,
        midis: &[i32],
        base: i32,
        keep: Option<&[Place]>,
    ) -> Option<Vec<Place>> {
        let c = &self.constants;
        let mut held: BTreeMap<i32, Place> = BTreeMap::new();
        for q in keep.unwrap_or(&[]) {
            held.insert(self.open(q.string) + q.offset, *q);
        }
        let mut midis = midis.to_vec();
        midis.sort();
        let k = midis.len() as i32;
        let mut best: Option<(Rank, Vec<Place>)> = None;
        for b in positions_near(base) {
            for s0 in 0..(5 - k) {
                let mut ps = Vec::with_capacity(midis.len());
                let mut complete = true;
                for (j, &m) in midis.iter().enumerate() {
                    let s = s0 + j as i32;
                    let d = m - self.open(s);
                    if d == 0 {
                        ps.push(Place::new(s, 0, 0, b));
                        continue;
                    }
                    let mut f = if d > 0 { self.finger_of(d, b) } else { None };
                    let q = if c.chord_keep { held.get(&m) } else { None };
                    if let Some(q) = q
                        && q.string == s
                        && q.finger != 0
                        && Some(q.finger) != f
                        && (d - (b + self.tetra(q.finger))).abs() <= c.chord_stretch
                    {
                        f = Some(q.finger);
                    }
                    match f {
                        None => {
                            complete = false;
                            break;
                        }
                        Some(f) => ps.push(Place::new(s, f, d, b)),
                    }
                }
                if !complete {
                    continue;
                }
                let mut ok = true;
                for p in &ps {
                    if p.finger == 0 {
                        continue;
                    }
                    let same: Vec<&Place> = ps.iter().filter(|q| q.finger == p.finger).collect();
                    if same.len() > 1 && same.iter().any(|q| q.offset != same[0].offset) {
                        ok = false;
                    }
                }
                let mut moved = 0;
                if c.chord_keep {
                    for (p, m) in ps.iter().zip(&midis) {
                        if let Some(q) = held.get(m)
                            && (q.string != p.string || q.finger != p.finger)
                        {
                            moved += 1;
                        }
                    }
                }
                let stopped = ps.iter().filter(|p| p.finger != 0).count() as i32;
                let rank = (moved, stopped, (b - base).abs(), b);
                if ok && best.as_ref().is_none_or(|(r, _)| rank < *r) {
                    best = Some((rank, ps));
                }
            }
        }
        best.map(|(_, ps)| ps)
    }

    /// `choose(midi, base, only)`.
    pub fn choose(&self, midi: i32, base: i32, only: Option<i32>) -> Option<Place> {
        if let Some(p) = self.place(midi, base, only) {
            return Some(p);
        }
        positions_near(base)
            .into_iter()
            .find_map(|b| self.place(midi, b, only))
    }

    /// `trill_finger(p, aux)`: the auxiliary's (finger, offset) above `p`.
    pub fn trill_finger(&self, p: &Place, aux: i32) -> Option<(i32, i32)> {
        let d = aux - self.open(p.string) - p.offset;
        if d <= 0 {
            return None;
        }
        let off = p.offset + d;
        match self.finger_of(off, p.position) {
            Some(fa) if fa > p.finger => Some((fa, off)),
            _ => None,
        }
    }

    /// `choose_trill(midi, aux, base, only)`.
    pub fn choose_trill(&self, midi: i32, aux: i32, base: i32, only: Option<i32>) -> Option<Place> {
        for b in positions_near(base) {
            let strings: Vec<i32> = match only {
                None => (0..4).collect(),
                Some(s) => vec![s],
            };
            for s in strings {
                if let Some(p) = self.place(midi, b, Some(s))
                    && self.trill_finger(&p, aux).is_some()
                {
                    return Some(p);
                }
            }
        }
        self.choose(midi, base, only)
    }

    /// `touch_press(r)`: the press at which the finger's damping is `r` (bisection, 60 steps).
    pub fn touch_press(&self, r_n_s_m: f64) -> f64 {
        let c = &self.constants;
        let y = py_min(py_max(r_n_s_m / c.finger_full_r, 0.0), 1.0);
        let (mut lo, mut hi) = (0.0f64, 1.0f64);
        for _ in 0..60 {
            let mid = 0.5 * (lo + hi);
            if mid * mid * (3.0 - 2.0 * mid) < y {
                lo = mid;
            } else {
                hi = mid;
            }
        }
        c.finger_clamp_from * 0.5 * (lo + hi)
    }

    /// `natural_harmonic(midi, only)`: (string, n) with the lowest n.
    pub fn natural_harmonic(&self, midi: i32, only: Option<i32>) -> Option<(i32, i32)> {
        let c = &self.constants;
        let strings: Vec<i32> = match only {
            None => (0..4).collect(),
            Some(s) => vec![s],
        };
        let mut best: Option<(i32, i32)> = None;
        for s in strings {
            for nn in 2..=c.harmonic_max_n {
                let cents = 100.0 * (self.open(s) as f64 + 12.0 * (nn as f64).log2() - midi as f64);
                if cents.abs() <= c.harmonic_tol_cents && best.is_none_or(|b| nn < b.1) {
                    best = Some((s, nn));
                }
            }
        }
        best
    }

    /// `artificial_harmonic(midi, only)`: the first finger's place two octaves under.
    pub fn artificial_harmonic(&self, midi: i32, only: Option<i32>) -> Option<Place> {
        let strings: Vec<i32> = match only {
            None => (0..4).collect(),
            Some(s) => vec![s],
        };
        let mut best: Option<Place> = None;
        for s in strings {
            let d = midi - 24 - self.open(s);
            if 1 <= d
                && d <= self.constants.artificial_max_offset
                && best.is_none_or(|b| d < b.offset)
            {
                best = Some(Place::new(s, 1, d, d));
            }
        }
        best
    }
}
