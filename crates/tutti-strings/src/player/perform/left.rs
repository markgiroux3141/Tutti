//! The left hand in `perform`: `x_of`, `timing`, `lift`, `put`, `slide_start`, `left_hand`,
//! `chord_hand`, `harmonic_hand`, `new_note`, `_hand_vibrato`, `trill`.

use super::Performer;
use crate::player::dynamics::stop_m;
use crate::player::hand::Place;
use crate::player::npy::{cpow, fkey, linspace, maximum, py_max, py_min, py_round, round_int};
use crate::player::shapes::shape_samples;
use crate::player::track::Shape;

impl Performer<'_> {
    /// `x_of(p, playing)`: the stop's distance from the bridge (the tuned table's, else equal
    /// temperament less the stop's correction), with the note's placement error when playing.
    pub(crate) fn x_of(&mut self, p: &Place, playing: bool) -> f64 {
        let x = if let Some(&x) = self.stops.get(&(p.string, p.offset)) {
            x
        } else {
            let mut x = stop_m(self.lengths[p.string as usize], p.offset);
            if p.offset != 0 {
                match self.p.stop_correction(p.string as usize, p.offset) {
                    Ok(c) => x -= c,
                    Err(e) => {
                        self.err.get_or_insert(e);
                    }
                }
            }
            x
        };
        if playing {
            x * cpow(2.0, -self.note_cents / 1200.0)
        } else {
            x
        }
    }

    /// `timing(k, press)`: the finger's (delay, duration), two normals unless ideal.
    pub(crate) fn timing(&mut self, k: usize, press: bool) -> (f64, f64) {
        let c = &self.p.constants;
        if self.r.ideal {
            return (0.0, 3e-4);
        }
        let kb = if k >= c.n_fingers { self.flat_of } else { k };
        let delay = py_max(
            0.0,
            self.bias[kb] + c.finger_jitter_s * self.g.standard_normal(),
        );
        let base = if press {
            c.finger_close_s
        } else {
            c.finger_open_s
        };
        let spread = py_max(0.3, 1.0 + c.finger_speed_spread * self.g.standard_normal());
        let dur = base * spread;
        (
            delay,
            if press {
                py_min(dur * self.landing_x, c.finger_close_max_s)
            } else {
                dur
            },
        )
    }

    /// `lift(t, k, gentle)`: the finger off its string; returns when it is off.
    pub(crate) fn lift(&mut self, t: f64, k: usize, gentle: bool) -> f64 {
        let c = &self.p.constants;
        let (s, x, down) = self.finger_at[k];
        if !down {
            return t;
        }
        let (d, dur) = self.timing(k, false);
        self.finger_at[k] = (s, x, false);
        self.touching.remove(&k);
        if gentle && c.lift_touch_s > 0.0 && !self.r.ideal {
            self.f_press[k].ramp(t + d, dur, c.lift_touch_press, Shape::Cos);
            let t_off = t + d + dur + c.lift_touch_s;
            self.f_press[k].ramp(t_off, dur, 0.0, Shape::Cos);
            return t_off + dur;
        }
        self.f_press[k].ramp(t + d, dur, 0.0, Shape::Cos);
        t + d + dur
    }

    /// `put(t, k, s, x, shift, sounding, press, slide_s)`: finger k down on string s at x.
    #[allow(clippy::too_many_arguments)]
    pub(crate) fn put(
        &mut self,
        t: f64,
        k: usize,
        s: i32,
        x: f64,
        shift: bool,
        sounding: bool,
        press: f64,
        slide_s: Option<f64>,
    ) {
        let c = &self.p.constants;
        let ideal = self.r.ideal;
        let (s0, x0, down) = self.finger_at[k];
        if press < 1.0 {
            self.touching.insert(k);
        } else {
            self.touching.remove(&k);
        }
        let (mut d, mut dur) = self.timing(k, true);
        let mut t = t;
        if shift
            && down
            && s0 == s
            && let Some(sl) = slide_s
        {
            self.f_press[k].ramp(t, 0.15 * sl, self.slide_press, Shape::Cos);
            self.f_x[k].ramp(t, sl, x, Shape::Cos);
            self.f_press[k].ramp(t + 0.9 * sl, 0.1 * sl, 1.0, Shape::Press);
        } else if shift && down && s0 == s {
            let sd = if ideal { 0.3 * c.shift_s } else { c.shift_s };
            self.f_press[k].ramp(t, 0.25 * sd, c.shift_press, Shape::Cos);
            self.f_x[k].ramp(t + 0.15 * sd, 0.7 * sd, x, Shape::Cos);
            self.f_press[k].ramp(t + 0.85 * sd, 0.15 * sd, 1.0, Shape::Press);
        } else if down && s0 == s && (x0 - x).abs() < 1e-6 {
            return;
        } else if down && s0 == s && (x0 - x).abs() < 2e-3 && !self.touching.contains(&k) {
            self.f_x[k].ramp(t, 0.02, x, Shape::Cos);
            self.f_press[k].ramp(t, 0.01, press, Shape::Press);
            self.finger_at[k] = (s, x, true);
            return;
        } else {
            if down {
                let off = self.lift(t, k, s0 != s && !sounding);
                t = py_max(t + d + (if ideal { 3e-4 } else { c.finger_open_s }), off);
                (d, dur) = self.timing(k, true);
            }
            self.f_string[k].set_from(t + d, s as f64);
            self.f_x[k].set_from(t + d, x);
            self.f_press[k].ramp(t + d, dur, press, Shape::Press);
        }
        self.finger_at[k] = (s, x, true);
    }

    /// `put` with its defaults (sounding, a full press, no slide).
    pub(crate) fn put4(&mut self, t: f64, k: usize, s: i32, x: f64, shift: bool) {
        self.put(t, k, s, x, shift, true, 1.0, None);
    }

    /// `slide_start(t)`: when an expressive slide into the note at t starts, or None.
    pub(crate) fn slide_start(&self, t: f64) -> Option<f64> {
        let c = &self.p.constants;
        let key = fkey(py_round(t, 6));
        let last_on = self.last_on?;
        if !self.slide_at.contains(&key) || self.r.ideal {
            return None;
        }
        let d = self.slide_len.get(&key).copied().unwrap_or(c.slide_s);
        Some(t - py_min(c.slide_lead * d, c.slide_max_prev * (t - last_on)))
    }

    /// `left_hand(t, p, prev)`.
    pub(crate) fn left_hand(&mut self, t: f64, p: &Place, prev: Option<Place>) {
        let c = &self.p.constants;
        let nf = c.n_fingers;
        let ideal = self.r.ideal;
        if self.n_slots > nf {
            let gentle = self.finger_at[nf].0 != p.string;
            self.lift(t, nf, gentle);
        }
        let moved = prev.is_some_and(|q| q.position != p.position);
        let pv = prev.unwrap_or(*p);
        let guide = moved && pv.finger > 0 && pv.string == p.string && p.finger > 0;
        let mut t_land = t;
        if moved {
            t_land =
                t + (if ideal { 0.3 } else { 1.0 }) * c.shift_s * (if guide { 0.85 } else { 1.0 });
        }
        let sl = if guide { self.slide_start(t) } else { None };
        let key = fkey(py_round(t, 6));
        let sl_s = self.slide_len.get(&key).copied().unwrap_or(c.slide_s);
        if let Some(sl) = sl {
            t_land = sl + 0.85 * sl_s;
            let t6 = py_round(t, 6);
            match self.slid.iter_mut().find(|(k, _)| fkey(*k) == key) {
                Some(e) => e.1 = sl,
                None => self.slid.push((t6, sl)),
            }
        }
        if guide {
            let k = (pv.finger - 1) as usize;
            for j in 0..nf {
                if j != k {
                    self.lift(sl.unwrap_or(t), j, false);
                }
            }
            let off = if pv.finger == p.finger {
                p.offset
            } else {
                p.position + self.p.tetra(pv.finger)
            };
            let xg = self.x_of(
                &Place::new(p.string, pv.finger, off, p.position),
                pv.finger == p.finger,
            );
            match sl {
                Some(sl) => self.put(sl, k, p.string, xg, true, true, 1.0, Some(sl_s)),
                None => self.put4(t, k, p.string, xg, true),
            }
        }
        for k in 0..nf {
            let f = k as i32 + 1;
            if guide && f == pv.finger {
                if f > p.finger {
                    self.lift(t_land, k, false);
                }
                continue;
            }
            if p.finger > 0 && f <= p.finger {
                let off = if f == p.finger {
                    p.offset
                } else {
                    p.position + self.p.tetra(f)
                };
                let xk = self.x_of(&Place::new(p.string, f, off, p.position), f == p.finger);
                let (s0, _x0, down) = self.finger_at[k];
                if f < p.finger && down && s0 == p.string && !moved && !self.touching.contains(&k) {
                    continue;
                }
                let tk = if moved { t_land } else { t };
                self.put(tk, k, p.string, xk, false, f == p.finger, 1.0, None);
            } else {
                let gentle = self.finger_at[k].0 != p.string;
                self.lift(t, k, gentle);
            }
        }
    }

    /// `chord_hand(t, places, prev)`.
    pub(crate) fn chord_hand(&mut self, t: f64, places: &[Place], prev: Option<Place>) {
        let c = &self.p.constants;
        let nf = c.n_fingers;
        let moved = prev.is_some_and(|q| q.position != places[0].position);
        let sd = (if self.r.ideal { 0.3 } else { 1.0 }) * c.shift_s;
        let t_land = if moved { t + sd } else { t };
        let lo = places[0];
        let open = c.open_midi;
        let m_lo = open[lo.string as usize] + lo.offset;
        let prev_flat = self.flat_of;
        // insertion-ordered dicts as Vecs
        let mut used: Vec<(usize, Place)> = Vec::new();
        for p in places {
            if p.finger == 0 {
                continue;
            }
            let mut k = (p.finger - 1) as usize;
            if used.iter().any(|(u, _)| *u == k) {
                k = nf;
                self.flat_of = (p.finger - 1) as usize;
            }
            match used.iter_mut().find(|(u, _)| *u == k) {
                Some(e) => e.1 = *p,
                None => used.push((k, *p)),
            }
        }
        let mut guides: Vec<(usize, usize)> = Vec::new();
        if moved && c.chord_guided {
            for &(k, p) in &used {
                let (s0, _x0, down) = self.finger_at[k];
                if down && s0 == p.string && !self.touching.contains(&k) {
                    guides.push((k, k));
                    continue;
                }
                for j in 0..self.n_slots {
                    let (sj, _xj, dj) = self.finger_at[j];
                    if dj
                        && sj == p.string
                        && !used.iter().any(|(u, _)| *u == j)
                        && !self.touching.contains(&j)
                        && !guides.iter().any(|(_, g)| *g == j)
                    {
                        guides.push((k, j));
                        break;
                    }
                }
            }
        }
        let guiding: Vec<usize> = guides
            .iter()
            .filter(|(k, j)| j != k)
            .map(|(_, j)| *j)
            .collect();
        let strings: Vec<i32> = places.iter().map(|q| q.string).collect();
        let open_ref = places.iter().find(|q| q.finger == 0).copied();
        for k in 0..self.n_slots {
            let Some(&(_, p)) = used.iter().find(|(u, _)| *u == k) else {
                if !guiding.contains(&k) {
                    let gentle = !strings.contains(&self.finger_at[k].0);
                    self.lift(t, k, gentle);
                }
                continue;
            };
            let mut x;
            if lo.finger > 0
                && let Some(o) = open_ref
            {
                x = self.x_of(&p, false);
                let d = open[o.string as usize] - (open[p.string as usize] + p.offset);
                let iv = d.abs() % 12;
                let jc = self.p.just_cents(iv);
                x *= cpow(2.0, (if d > 0 { jc } else { -jc }) / 1200.0);
            } else {
                x = self.x_of(&p, lo.finger > 0);
                if p != lo {
                    let iv = (open[p.string as usize] + p.offset - m_lo).rem_euclid(12);
                    x *= cpow(2.0, -self.p.just_cents(iv) / 1200.0);
                }
            }
            let g = guides.iter().find(|(gk, _)| *gk == k).map(|(_, j)| *j);
            match g {
                Some(g) if g == k => {
                    let shift = (self.finger_at[k].1 - x).abs() >= 2e-3;
                    self.put4(t, k, p.string, x, shift);
                }
                Some(g) => {
                    let gf = if g == nf {
                        prev_flat as i32 + 1
                    } else {
                        g as i32 + 1
                    };
                    let xg = self.x_of(
                        &Place::new(p.string, gf, p.position + self.p.tetra(gf), p.position),
                        false,
                    );
                    self.put4(t, g, p.string, xg, true);
                    self.put4(t + 0.85 * sd, k, p.string, x, false);
                    self.lift(t_land, g, false);
                }
                None => self.put4(t_land, k, p.string, x, false),
            }
        }
    }

    /// `harmonic_hand(t, midi, kind)`: (the note's place, the vibrating segment) or None.
    pub(crate) fn harmonic_hand(&mut self, t: f64, midi: i32, kind: &str) -> Option<(Place, f64)> {
        let c = &self.p.constants;
        let nf = c.n_fingers;
        let only = self.r.only_string;
        let press = self.p.touch_press(c.harmonic_touch_r);
        let mut stop_x = None;
        let nat = if kind == "natural" {
            self.p.natural_harmonic(midi, only)
        } else {
            None
        };
        let art = if nat.is_none() {
            self.p.artificial_harmonic(midi, only)
        } else {
            None
        };
        let (p, x_touch, seg, touch_k);
        if let Some(a) = art {
            let sx = self.x_of(&a, true);
            stop_x = Some(sx);
            (p, x_touch, seg, touch_k) = (a, 0.75 * sx, 0.25 * sx, 3usize);
        } else {
            let (s, nn) = nat?;
            p = Place::new(s, 0, 0, self.base);
            let ln = self.lengths[s as usize];
            x_touch = ln * (nn - 1) as f64 / nn as f64 * cpow(2.0, -self.note_cents / 1200.0);
            seg = ln / nn as f64;
            touch_k = 0;
        }
        for k in 0..nf {
            if let Some(sx) = stop_x
                && k == 0
            {
                self.put4(t, 0, p.string, sx, false);
            } else if k == touch_k {
                self.put(t, k, p.string, x_touch, false, true, press, None);
            } else {
                let gentle = self.finger_at[k].0 != p.string;
                self.lift(t, k, gentle);
            }
        }
        Some((p, seg))
    }

    /// `new_note(t, p)`: the note's placement error and its vibrato's envelope.
    pub(crate) fn new_note(&mut self, t: f64, p: &Place) {
        let c = &self.p.constants;
        self.note_cents = if self.r.natural() {
            c.intonation_cents * self.g_int.standard_normal()
        } else {
            0.0
        };
        let key = fkey(py_round(t, 4));
        if p.finger != 0 && self.vib_shape_at.contains_key(&key) {
            let k = self.vib_shape_at[&key];
            self.shaped_vibrato(t, k, p);
        } else if p.finger != 0 && self.vib_end.contains_key(&key) {
            let end = self.vib_end[&key];
            self.hand_vibrato(t, end, p);
        } else if p.finger != 0 {
            self.vib_env.set_from(t, c.vibrato_start);
            self.vib_env.ramp(t, c.vibrato_onset_s, 1.0, Shape::Cos);
        } else {
            self.vib_env.set_from(t, 0.0);
        }
        self.last_place = Some(*p);
    }

    /// `_hand_arrival(t, p)`: (from when the hand is still, when it arrives) for the note at
    /// `t`: a shift's or an expressive slide's time, in which the finger doesn't roll.
    fn hand_arrival(&self, t: f64, p: &Place) -> (f64, f64) {
        let c = &self.p.constants;
        let prev = self.last_place;
        let moved = prev.is_some_and(|q| q.position != p.position);
        let guide = moved && prev.is_some_and(|q| q.finger > 0 && q.string == p.string);
        let (mut t_still, mut t_arrive) = (t, t);
        if moved {
            t_arrive = t
                + (if self.r.ideal { 0.3 } else { 1.0 })
                    * c.shift_s
                    * (if guide { 0.85 } else { 1.0 });
        }
        let sl = if guide && p.finger != 0 {
            self.slide_start(t)
        } else {
            None
        };
        if let Some(sl) = sl {
            let d = self
                .slide_len
                .get(&fkey(py_round(t, 6)))
                .copied()
                .unwrap_or(c.slide_s);
            (t_still, t_arrive) = (sl, sl + d);
        }
        (t_still, t_arrive)
    }

    /// `_shaped_vibrato(t, shape, p)`: the note's own shape of its vibrato's depth
    /// (`vibrato_shapes`) as the hand's envelope: over the note's span, held at its last value
    /// after; still while the hand shifts or slides.
    fn shaped_vibrato(&mut self, t: f64, k: usize, p: &Place) {
        let fs = self.fs;
        let r = self.r;
        let (t0, t1, pts) = &r.vibrato_shapes[k];
        let (t_still, t_arrive) = self.hand_arrival(t, p);
        let a = &mut self.vib_env.a;
        let size = a.len() as i64;
        let i0 = round_int(t * fs).max(0).min(size) as usize;
        let i1 = round_int(t1 * fs).max(i0 as i64).min(size) as usize;
        a[i0..i1].copy_from_slice(&shape_samples(pts, *t0, *t1, i0, i1, fs));
        let held = pts[pts.len() - 1].1;
        for v in a[i1..].iter_mut() {
            *v = held;
        }
        let j0 = round_int(t_still * fs).max(0).min(size) as usize;
        let ja = round_int(t_arrive * fs).max(0).min(size) as usize;
        if j0 < ja {
            for v in a[j0..ja].iter_mut() {
                *v = 0.0;
            }
        }
    }

    /// `_hand_vibrato(t, t_end, p)`: none while the hand shifts, grown in from its arrival,
    /// narrowed over the note's last `VIBRATO_END_S`.
    fn hand_vibrato(&mut self, t: f64, t_end: Option<f64>, p: &Place) {
        let c = &self.p.constants;
        let fs = self.fs;
        let (t_still, t_arrive) = self.hand_arrival(t, p);
        let a = &mut self.vib_env.a;
        let size = a.len() as i64;
        let i0 = round_int(t_still * fs).max(0).min(size) as usize;
        let ia = round_int(t_arrive * fs).max(0).min(size) as usize;
        if i0 < ia {
            for v in a[i0..ia].iter_mut() {
                *v = 0.0;
            }
        }
        for (j, v) in a[ia..].iter_mut().enumerate() {
            let tau = maximum(j as f64 / fs - c.vibrato_hold_s, 0.0);
            *v = 1.0 - (1.0 - c.vibrato_arrive) * (-tau / c.vibrato_grow_s).exp();
        }
        if let Some(te) = t_end
            && te - t_arrive > 2.0 * c.vibrato_end_s
        {
            let j0 = round_int((te - c.vibrato_end_s) * fs);
            let j1 = round_int(te * fs).min(size);
            if 0 <= j0 && j0 < j1 {
                let (j0, j1) = (j0 as usize, j1 as usize);
                let w = linspace(1.0, c.vibrato_end, j1 - j0);
                for (v, w) in a[j0..j1].iter_mut().zip(&w) {
                    *v *= w;
                }
                for v in a[j1..].iter_mut() {
                    *v *= c.vibrato_end;
                }
            }
        }
    }

    /// `trill(t0, t1, aux, rate, p, upper)`.
    pub(crate) fn trill(
        &mut self,
        t0: f64,
        t1: f64,
        aux: i32,
        rate: Option<f64>,
        p: &Place,
        upper: bool,
    ) {
        let c = &self.p.constants;
        let rate = rate.unwrap_or(c.trill_rate);
        let d = aux - c.open_midi[p.string as usize] - p.offset;
        if d <= 0 {
            return;
        }
        let (fa, off) = match self.p.trill_finger(p, aux) {
            Some(tf) => tf,
            None => {
                let fa = (p.finger + 1 + i32::from(d > 2)).min(c.n_fingers as i32);
                if fa <= p.finger {
                    return;
                }
                (fa, p.offset + d)
            }
        };
        let k = (fa - 1) as usize;
        let cents = if self.r.natural() {
            c.intonation_cents * self.g_int.standard_normal()
        } else {
            0.0
        };
        let x = self.x_of(&Place::new(p.string, fa, off, p.position), false)
            * cpow(2.0, -cents / 1200.0);
        self.vib_env.set_from(t0, 0.0);
        if self.finger_at[k].2 {
            self.lift(t0, k, false);
        }
        let dt = 1.0 / rate;
        let mut j: i32 = if upper { 0 } else { 1 };
        while t0 + (j + 1) as f64 * dt <= t1 - c.trill_end_s + 1e-9 {
            let tc = t0 + j as f64 * dt;
            let lead = py_min(c.finger_close_s, c.finger_close_max_s);
            self.put4(py_max(tc - lead, t0), k, p.string, x, false);
            self.lift(tc + dt - 0.5 * c.finger_open_s, k, false);
            j += 2;
        }
    }
}
