//! The plucking fingers (`engine.Pluck`, after Chadefaux, Le Carrou & Fabre 2012-13): the pad a
//! spring and a damper in parallel from the string to the fingertip's lateral position, solved
//! implicitly (the sticking phase); when its force reaches the grip's limit the string slips off
//! the skin, the contact fading over `slip_n` samples (the slipping phase), or leaving the pad's
//! edge after `snap_n` (the snap); then the finger stays off until it is lifted and touches again.
//! With the second polarization the pad pulls at an angle from the bowing plane: the `Pluck`'s,
//! or each finger's own per sample (`Controls.pluck_angle`: a snap pizzicato pulls the string up
//! off the board).

use serde::{Deserialize, Serialize};

use crate::grid::{Contact, Field};
use crate::num::smooth;

#[derive(Deserialize, Serialize, Clone, Debug)]
pub struct Pluck {
    pub k: f64,
    pub r: f64,
    pub width: f64,
    pub slip_n: usize,
    /// the samples into the slipping phase after which the string leaves the pad (the grip
    /// left then falls at once; `Pluck.snap`); `slip_n` when the fade runs out
    pub snap_n: usize,
    pub cos_a: f64,
    pub sin_a: f64,
}

/// A plucking finger's phase.
#[derive(Clone, Copy, PartialEq, Eq)]
enum Phase {
    /// off the string
    Off,
    /// the pad holds the string
    Stick,
    /// the string slipping off the skin
    Slip,
    /// let go, until the finger is lifted
    Gone,
}

#[derive(Clone)]
struct Finger {
    string: i64,
    contact: Contact,
    phase: Phase,
    slipped: usize,
    /// the fingertip's lateral position last sample
    y: f64,
}

/// A sample's plucking finger (its controls).
pub struct PluckRow {
    pub string: i64,
    pub x: f64,
    pub y: f64,
    pub press: f64,
    pub release: f64,
    /// the finger's own pull direction from the bowing plane (rad; None: the `Pluck`'s)
    pub angle: Option<f64>,
}

/// The plucking fingers as they run.
pub struct Plucks<'a> {
    pl: &'a Pluck,
    k: f64,
    nh: usize,
    vertical: bool,
    /// each polarization's block offset and its share of the pull
    pols: Vec<(usize, f64)>,
    fingers: Vec<Finger>,
}

impl<'a> Plucks<'a> {
    pub fn new(pl: &'a Pluck, k: f64, nh: usize, vertical: bool, npk: usize) -> Self {
        Plucks {
            pl,
            k,
            nh,
            vertical,
            pols: if vertical {
                vec![(0, pl.cos_a), (nh, pl.sin_a)]
            } else {
                vec![(0, 1.0)]
            },
            fingers: vec![
                Finger {
                    string: -1,
                    contact: Contact::default(),
                    phase: Phase::Off,
                    slipped: 0,
                    y: 0.0,
                };
                npk
            ],
        }
    }

    /// Finger `mp`'s sample: its force on the string (the polarizations' magnitude, signed by the
    /// bowing plane's), and whether it let go now.
    pub fn pluck(&mut self, mp: usize, row: &PluckRow, strings: &mut Field) -> (f64, bool) {
        let (pl, k) = (self.pl, self.k);
        let k2 = 2.0 * k;
        let fi = &mut self.fingers[mp];
        if row.string < 0 || row.press <= 0.0 {
            fi.phase = Phase::Off;
            fi.string = -1;
            fi.y = row.y;
            return (0.0, false);
        }
        if fi.phase == Phase::Gone {
            fi.y = row.y;
            return (0.0, false);
        }
        if fi.phase == Phase::Off {
            fi.phase = Phase::Stick;
        }
        let su = row.string as usize;
        let (g, hs, bs) = (strings.geo(su), strings.geo(su).h, strings.gain(su));
        if fi.string != row.string {
            fi.contact = Contact::default();
            fi.string = row.string;
        }
        fi.contact.place(g, row.x, pl.width, 0.002 * hs);
        let c_ = &fi.contact;
        let mut grip = smooth(row.press);
        if fi.phase == Phase::Slip {
            grip *= 1.0 - smooth(fi.slipped as f64 / pl.slip_n as f64);
        }
        let kk = pl.k * grip;
        let r = pl.r * grip;
        let y1 = row.y;
        let ym0 = 0.5 * (y1 + fi.y);
        let yv0 = (y1 - fi.y) / k;
        fi.y = y1;
        let gg = bs * c_.jj;
        let mut f2 = 0.0;
        let mut f_pk = 0.0;
        let own;
        let pols: &[(usize, f64)] = match row.angle {
            Some(a) if self.vertical => {
                own = [(0, a.cos()), (self.nh, a.sin())];
                &own
            }
            _ => &self.pols,
        };
        for &(off, share) in pols {
            let base = strings.base(su + off);
            let (ym, yv) = (share * ym0, share * yv0);
            let phi_free = c_.read(hs, &strings.zn, base);
            let phi_m = c_.read(hs, &strings.zp, base);
            let num = phi_free + gg * kk * (ym - phi_m / 2.0) + gg * r * (yv + phi_m / k2);
            let phi_n = num / (1.0 + gg * kk / 2.0 + gg * r / k2);
            let f_pol = if gg > 0.0 {
                (phi_n - phi_free) / gg
            } else {
                0.0
            };
            c_.add(&mut strings.zn, base, (phi_n - phi_free) / c_.jj);
            f2 += f_pol * f_pol;
            if off == 0 {
                f_pk = f_pol;
            }
        }
        if self.vertical {
            f_pk = f2.sqrt().copysign(if f_pk != 0.0 { f_pk } else { 1.0 });
        }
        let mut released = false;
        if fi.phase == Phase::Stick && f_pk.abs() >= row.release {
            fi.phase = Phase::Slip;
            fi.slipped = 0;
            released = true;
        } else if fi.phase == Phase::Slip {
            fi.slipped += 1;
            if fi.slipped >= pl.snap_n {
                fi.phase = Phase::Gone;
            }
        }
        (f_pk, released)
    }
}
