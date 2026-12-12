//! The fingerboard under the strings (`engine.Board`, snap pizzicato): a one-sided barrier on each
//! string's vertical polarization (the twins) from the board's end to the nut. The string's rest
//! line over it runs straight from the bridge to the nut on an open string; a stopped string lies on
//! the board at its stop (the finger pressed past half nearest the bridge), so the line to the
//! bridge rises from 0 there. A node whose free step lands under the board is pushed back by a
//! spring and damper per unit length, F = K (d+ + d-) / 2 + R (d+ - d-) / 2k on its overlap
//! d = -h - u, implicit, pushing only (after every other contact).

use serde::{Deserialize, Serialize};

use crate::finger::FingerRow;
use crate::grid::{Field, Geo};
use crate::num::np_sum;

#[derive(Deserialize, Serialize, Clone, Debug)]
pub struct Board {
    /// the board's end, from the bridge (m)
    pub end: f64,
    /// each string's height over the board on the open string, at its end and at the nut (m)
    pub end_height: Vec<f64>,
    pub nut_height: Vec<f64>,
    /// the contact's stiffness and damping per unit length (N/m^2, N s/m^2)
    pub k: f64,
    pub r: f64,
    /// each string's length (m)
    pub length: Vec<f64>,
}

impl Board {
    pub fn check(&self, nh: usize) -> Result<(), String> {
        if self.end_height.len() != nh || self.nut_height.len() != nh || self.length.len() != nh {
            return Err("bowed: the fingerboard's strings don't match nh".into());
        }
        Ok(())
    }

    /// `engine.board_heights` on grid `g`'s interior nodes (node i + 1 at (i + 1) h from the
    /// bridge): the nodes over the board (their interior indices) and the rest line's height there,
    /// string `s` stopped at `stop` (its length: open).
    pub fn heights(&self, s: usize, g: Geo, stop: f64, idx: &mut Vec<usize>, h: &mut Vec<f64>) {
        let (he, hn, len) = (self.end_height[s], self.nut_height[s], self.length[s]);
        // the bridge's height over the board's plane, from the open string's line through the
        // board's end and the nut
        let hb = (he - hn * self.end / len) / (1.0 - self.end / len);
        let open = stop >= len - 1e-9;
        idx.clear();
        h.clear();
        for i in 1..g.n {
            let x = i as f64 * g.h;
            if x < self.end {
                continue;
            }
            let y = if open {
                hb + (hn - hb) * x / len
            } else if x <= stop {
                hb * (1.0 - x / stop)
            } else {
                hn * (x - stop) / (len - stop).max(1e-9)
            };
            if y.is_finite() {
                idx.push(i - 1);
                h.push(y);
            }
        }
    }
}

/// The board as it runs: per string the rest line for its current stop.
pub struct BoardState<'a> {
    b: &'a Board,
    k: f64,
    nh: usize,
    /// the stop the line was last looked up for, and the key it was built for (the stop to 0.1
    /// mm, as the reference's `round(xf, 4)`: a stop moving less keeps the line)
    last: Vec<f64>,
    key: Vec<Option<String>>,
    /// each string's nodes over the board (state indices) and their heights
    idx: Vec<Vec<usize>>,
    h: Vec<Vec<f64>>,
    scratch: Vec<usize>,
    fb: Vec<f64>,
}

impl<'a> BoardState<'a> {
    pub fn new(b: &'a Board, k: f64, nh: usize) -> Self {
        BoardState {
            b,
            k,
            nh,
            last: vec![f64::NAN; nh],
            key: vec![None; nh],
            idx: vec![Vec::new(); nh],
            h: vec![Vec::new(); nh],
            scratch: Vec::new(),
            fb: Vec::new(),
        }
    }

    /// The board's pushes onto the next step; returns its force on the strings (None if it
    /// touched none).
    /// `pads`: the fingers are bodies (they push the string down themselves, so its rest line is
    /// the open string's), their footprints per string (interior node ranges) the pads' own board.
    pub fn press(
        &mut self,
        fingers: &FingerRow,
        strings: &mut Field,
        pads: Option<&[Vec<(usize, usize)>]>,
    ) -> Option<f64> {
        let (b, k2, nh) = (self.b, 2.0 * self.k, self.nh);
        let mut total = 0.0;
        let mut any = false;
        for s in 0..nh {
            let xf = fingers.clamp_stop(s, b.length[s]);
            if xf.to_bits() != self.last[s].to_bits() {
                self.last[s] = xf;
                let key = format!("{xf:.4}");
                if self.key[s].as_deref() != Some(key.as_str()) {
                    let base = strings.base(s + nh);
                    b.heights(s, strings.geo(s), xf, &mut self.scratch, &mut self.h[s]);
                    self.idx[s].clear();
                    self.idx[s].extend(self.scratch.iter().map(|i| base + i));
                    self.key[s] = Some(key);
                }
            }
            let (hs, bs) = (strings.geo(s).h, strings.gain(s));
            let ggb = bs / hs;
            let (kb, rb) = (b.k * hs, b.r * hs);
            let den = 1.0 + 0.5 * ggb * kb + ggb * rb / k2;
            self.fb.clear();
            let base_v = strings.base(s + nh);
            for (&node, &hp) in self.idx[s].iter().zip(&self.h[s]) {
                let uf = strings.zn[node];
                if let Some(fp) = pads
                    && fp[s]
                        .iter()
                        .any(|&(i0, i1)| (i0..i1).contains(&(node - base_v)))
                {
                    continue;
                }
                if uf < -hp {
                    let d_f = -hp - uf;
                    let d_m = -hp - strings.zp[node];
                    let mut f = (0.5 * kb * (d_f + d_m) + rb * (d_f - d_m) / k2) / den;
                    if f < 0.0 {
                        f = 0.0; // pushing only (numpy's maximum keeps a NaN)
                    }
                    strings.zn[node] += ggb * f;
                    self.fb.push(f);
                }
            }
            if !self.fb.is_empty() {
                total += np_sum(&self.fb);
                any = true;
            }
        }
        any.then_some(total)
    }
}
