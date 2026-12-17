//! Playing the harp (`coupled.perform`): the fingers' events piecewise between events, each piece
//! a modal sum of the coupled modes; a finger takes its string out at its gesture's start, plays
//! it on its own modes (`finger::play`), lets it ring in the loud window (`loud::ring`) and puts
//! it back on its own modes (`coupled.own_modes`). The output is the ports' forces: each string's
//! two transverse end forces and its axial force.

use std::collections::HashMap;
use std::f64::consts::PI;

use faer::c64;

use crate::axial::{self, Plans, Rows};
use crate::coupled::{Body, Coupled, IN_PLANE, SIDEWAYS};
use crate::finger::{self, Gesture, Levels, Pad, Window};
use crate::loud::{self, Drive, Loud, Ring};
use crate::strings::{Harp, Modes, Tuning};

/// `coupled.AXIAL_SHARE`: the axial force is computed for strings with this share of the energy.
pub const AXIAL_SHARE: f64 = 1e-3;

/// A fingertip's whole gesture on a string from `t_s` (the approach) to its release.
#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct FingerAt {
    pub t_s: f64,
    pub string: usize,
    #[serde(default)]
    pub gesture: Gesture,
    #[serde(default)]
    pub pad: Pad,
}

/// From `t_s` on, pedal `letter` is at `notch` (-1 flat, 0 natural, 1 sharp): every string of
/// the letter has that many discs engaged (`coupled.PedalAt`).
#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct PedalAt {
    pub t_s: f64,
    pub letter: String,
    pub notch: i8,
}

/// (K_new, K_old) row-major: a string's modal displacements (or velocities) after its speaking
/// length changes from `old`'s to `new`'s at the neck end (`coupled.disc_map`): shortened, the
/// disc's pins hold the string at the new end, the old shape less the straight line from the
/// board to the displacement they took away; lengthened, the old shape at rest out to the new end.
pub fn disc_map(old: &Modes, new: &Modes) -> Vec<Vec<f64>> {
    let (l1, l2) = (old.string.length_m, new.string.length_m);
    let a = l1.min(l2);
    let al: Vec<f64> = old.n.iter().map(|n| n * PI / l1).collect();
    new.n
        .iter()
        .map(|m| {
            let be = m * PI / l2;
            let b = 2.0 * (-1f64).powf(m + 1.0) / (m * PI);
            al.iter()
                .map(|&alpha| {
                    let d = be - alpha;
                    let s = be + alpha;
                    let same = d.abs() < 1e-9 * s;
                    let first = if same { a } else { (d * a).sin() / d };
                    let mut p = (2.0 / l2) * (0.5 * (first - (s * a).sin() / s));
                    if l2 < l1 {
                        p -= b * (alpha * l2).sin();
                    }
                    p
                })
                .collect()
        })
        .collect()
}

/// The ports' forces over the take.
pub struct Performance {
    /// (94, n): the strings' transverse end forces.
    pub forces: Vec<Vec<f64>>,
    /// (47, n): the axial forces.
    pub axial: Vec<Vec<f64>>,
    pub fs: f64,
    /// Per finger: (its start, the string, its window's seconds, the loud window's seconds).
    pub windows: Vec<(f64, usize, f64, f64)>,
}

/// The first output sample at or after `t_s` (`coupled.sample_at`).
pub fn sample_at(t_s: f64, fs: f64) -> i64 {
    (t_s * fs - 1e-6).ceil() as i64
}

/// A value per polarization.
type Pair = [Vec<f64>; 2];

enum Ev {
    Finger(Box<FingerAt>),
    Release { t_s: f64, string: usize },
    Pedal(PedalAt),
}

impl Ev {
    fn t(&self) -> f64 {
        match self {
            Ev::Finger(f) => f.t_s,
            Ev::Release { t_s, .. } => *t_s,
            Ev::Pedal(p) => p.t_s,
        }
    }
}

enum Held {
    Window(Window),
    Ring(Ring),
}

/// String `si`'s modal state (q, v per polarization) in the item-space state `z`, which loses it.
fn take_string(c: &Coupled, z: &mut [c64], si: usize) -> ([Vec<f64>; 2], [Vec<f64>; 2]) {
    let m = &c.modes[si];
    let root_m = m.modal_mass_kg().sqrt();
    let wd = m.omega_d();
    let mut q = [Vec::new(), Vec::new()];
    let mut v = [Vec::new(), Vec::new()];
    for (k, pol) in [IN_PLANE, SIDEWAYS].into_iter().enumerate() {
        for (j, a) in c.items.of(si, pol).enumerate() {
            let amp = z[a] / root_m;
            q[k].push(amp.re);
            v[k].push(-wd[j] * amp.im - m.sigma[j] * amp.re);
            z[a] = c64::new(0.0, 0.0);
        }
    }
    (q, v)
}

/// The item-space state of string `si` alone in modal state (q, v), as its items' values.
fn put_string(m: &Modes, q: &[Vec<f64>; 2], v: &[Vec<f64>; 2]) -> Vec<c64> {
    let root_m = m.modal_mass_kg().sqrt();
    let wd = m.omega_d();
    let mut out = Vec::with_capacity(2 * m.len());
    for k in 0..2 {
        for j in 0..m.len() {
            out.push(root_m * c64::new(q[k][j], -(v[k][j] + m.sigma[j] * q[k][j]) / wd[j]));
        }
    }
    out
}

struct Own {
    rows: Vec<usize>,
    map: faer::Mat<c64>,
    drive: Option<Drive>,
}

fn own_of<'a>(
    cache: &'a mut HashMap<usize, Own>,
    c: &Coupled,
    si: usize,
    need_drive: bool,
) -> &'a Own {
    let o = cache.entry(si).or_insert_with(|| {
        let (rows, map) = c.own(si);
        Own {
            rows,
            map,
            drive: None,
        }
    });
    if need_drive && o.drive.is_none() {
        // every port's force but the string's own, linear in its item state (`coupled.others`)
        let nr = o.rows.len();
        let kk2 = o.map.ncols();
        let mut e = vec![vec![c64::new(0.0, 0.0); nr]; c.n_ports];
        for (ci, &k) in o.rows.iter().enumerate() {
            for &(p, v) in &c.end_force[k] {
                e[p][ci] += v;
            }
        }
        e[2 * si] = vec![c64::new(0.0, 0.0); nr];
        e[2 * si + 1] = vec![c64::new(0.0, 0.0); nr];
        let rows: Vec<Vec<c64>> = e
            .iter()
            .map(|er| {
                (0..kk2)
                    .map(|j| (0..nr).map(|i| er[i] * o.map[(i, j)]).sum())
                    .collect()
            })
            .collect();
        o.drive = Some(Drive::new(&rows));
    }
    o
}

/// The axial force over a finger's window (`coupled.window_axial`).
fn window_axial(m: &Modes, w: &Window, n: usize) -> Vec<f64> {
    if n == 0 {
        return Vec::new();
    }
    let s = &m.string;
    let mut acc = 0.0;
    for p in 0..2 {
        for j in 0..m.len() {
            if m.f_hz[j] < w.fs_out / 4.0 {
                let k = m.n[j] * PI / s.length_m;
                acc += (k * w.q[p][j]).powi(2);
            }
        }
    }
    let f_rel = (s.ea() - s.tension_n()) / 4.0 * acc;
    let mut mag: Vec<f64> = (0..n)
        .map(|i| {
            if i < w.end_force[0].len() {
                w.end_force[0][i].hypot(w.end_force[1][i])
            } else {
                0.0
            }
        })
        .collect();
    let Some(last) = mag.iter().rposition(|x| *x != 0.0) else {
        return vec![0.0; n];
    };
    let top = mag[last];
    for x in &mut mag[last + 1..] {
        *x = top;
    }
    mag.iter().map(|x| f_rel * (x / top).powi(2)).collect()
}

fn n_threads() -> usize {
    std::thread::available_parallelism()
        .map(|n| n.get())
        .unwrap_or(4)
        .min(16)
}

/// One piece's modal sum into the ports (`coupled._render`), threaded over time.
fn render_piece(
    c: &Coupled,
    amp: &[c64],
    t0: f64,
    i0: usize,
    i1: usize,
    fs: f64,
    forces: &mut [Vec<f64>],
) {
    let big = amp.iter().map(|a| a.norm()).fold(0.0, f64::max);
    if big == 0.0 || i1 <= i0 {
        return;
    }
    let act: Vec<usize> = (0..amp.len())
        .filter(|&k| amp[k].norm() > 1e-7 * big)
        .collect();
    let terms: Vec<(c64, Vec<(usize, c64)>)> = act
        .iter()
        .map(|&k| {
            (
                c.lam[k],
                c.end_force[k]
                    .iter()
                    .map(|&(p, v)| (p, v * amp[k]))
                    .collect(),
            )
        })
        .collect();
    let len = i1 - i0;
    let nt = n_threads().min(1.max(len / 2048));
    let chunk = len.div_ceil(nt);
    // per thread: every port's slice of its time range
    let mut parts: Vec<Vec<&mut [f64]>> = (0..nt).map(|_| Vec::new()).collect();
    for row in forces.iter_mut() {
        for (ti, sl) in row[i0..i1].chunks_mut(chunk).enumerate() {
            parts[ti].push(sl);
        }
    }
    let terms = &terms;
    std::thread::scope(|sc| {
        for (ti, mut part) in parts.into_iter().enumerate() {
            sc.spawn(move || {
                let a = i0 + ti * chunk;
                let n = part.first().map(|s| s.len()).unwrap_or(0);
                for (lam, coefs) in terms {
                    let mut e = c64::new(0.0, 0.0);
                    let step = (*lam / fs).exp();
                    for i in 0..n {
                        if i % 256 == 0 {
                            let tt = (a + i) as f64 / fs - t0;
                            e = (*lam * tt).exp();
                        } else {
                            e *= step;
                        }
                        for &(p, cf) in coefs {
                            part[p][i] += (cf * e).re;
                        }
                    }
                }
            });
        }
    });
}

/// The axial forces of the sounding strings over one piece (`coupled._axial`), threaded over
/// strings; `hist` carries each string's last slopes from piece to piece.
#[allow(clippy::too_many_arguments)]
fn axial_piece(
    c: &Coupled,
    amp: &[c64],
    t0: f64,
    i0: usize,
    i1: usize,
    fs_out: f64,
    ax: &mut [Vec<f64>],
    hist: &mut HashMap<usize, (Rows, usize)>,
    plans: &Plans,
) {
    let n = i1 - i0;
    if n == 0 {
        return;
    }
    let z = c.r_times(amp);
    let energy: Vec<f64> = z.iter().map(|v| v.norm_sqr()).collect();
    let total: f64 = energy.iter().sum();
    if total == 0.0 {
        hist.clear();
        return;
    }
    // the piece's own sample rate, as the reference reads it from its times
    let fs = if n > 1 {
        let t_a = i0 as f64 / fs_out - t0;
        let t_b = (i0 + 1) as f64 / fs_out - t0;
        1.0 / (t_b - t_a)
    } else {
        48_000.0
    };
    let tt: Vec<f64> = (i0..i1).map(|i| i as f64 / fs_out - t0).collect();
    let on: Vec<usize> = (0..c.modes.len())
        .filter(|&si| {
            let e: f64 = [IN_PLANE, SIDEWAYS]
                .iter()
                .flat_map(|&p| c.items.of(si, p))
                .map(|a| energy[a])
                .sum();
            e >= AXIAL_SHARE * total
        })
        .collect();
    let results: Vec<(usize, Vec<f64>, (Rows, usize))> = std::thread::scope(|sc| {
        let handles: Vec<_> = on
            .iter()
            .map(|&si| {
                let (z, tt, hist_i) = (&z, &tt, hist.get(&si));
                sc.spawn(move || {
                    let m = &c.modes[si];
                    let s = &m.string;
                    let low: Vec<usize> = (0..m.len()).filter(|&j| m.f_hz[j] < fs / 4.0).collect();
                    let mut rows: Rows = [Vec::new(), Vec::new()];
                    for (k, pol) in [IN_PLANE, SIDEWAYS].into_iter().enumerate() {
                        let ids: Vec<usize> = c.items.of(si, pol).collect();
                        let zz: Vec<c64> = low
                            .iter()
                            .map(|&j| z[ids[j]] / c.items.mass[ids[j]].sqrt())
                            .collect();
                        if zz.iter().all(|v| *v == c64::new(0.0, 0.0)) {
                            continue;
                        }
                        let kz: Vec<f64> = low
                            .iter()
                            .zip(&zz)
                            .map(|(&j, v)| (m.n[j] * PI / s.length_m * *v).norm())
                            .collect();
                        let mx = kz.iter().copied().fold(0.0, f64::max);
                        let Some(top) = kz.iter().rposition(|v| *v > 1e-4 * mx) else {
                            continue;
                        };
                        for (jj, &j) in low[..=top].iter().enumerate() {
                            let kk = m.n[j] * PI / s.length_m;
                            if kz[jj] > 1e-4 * mx {
                                let lam = c.s_items[ids[j]];
                                let step = (lam / fs).exp();
                                let mut row = Vec::with_capacity(n);
                                let mut e = c64::new(0.0, 0.0);
                                for (i, t) in tt.iter().enumerate() {
                                    if i % 256 == 0 {
                                        e = (lam * *t).exp();
                                    } else {
                                        e *= step;
                                    }
                                    row.push((zz[jj] * e).re * kk);
                                }
                                rows[k].push(row);
                            } else {
                                rows[k].push(vec![0.0; n]);
                            }
                        }
                    }
                    let pre = hist_i.map(|(r, np)| (r, *np));
                    let f = axial::axial_force(s, &rows, fs, n, pre, plans);
                    let (joined, n_all) = match pre {
                        Some((pr, np)) if np > 0 => (axial_join(pr, np, &rows, n), np + n),
                        _ => (rows, n),
                    };
                    let keep = axial::pre_roll_n(s, fs).min(n_all);
                    let h = axial::history(s, &joined, fs);
                    (si, f, (h, keep))
                })
            })
            .collect();
        handles
            .into_iter()
            .map(|h| h.join().expect("axial thread"))
            .collect()
    });
    let now: Vec<usize> = results.iter().map(|r| r.0).collect();
    for (si, f, h) in results {
        for (o, v) in ax[si][i0..i1].iter_mut().zip(&f) {
            *o += v;
        }
        hist.insert(si, h);
    }
    hist.retain(|k, _| now.contains(k));
}

fn axial_join(pre: &Rows, n_pre: usize, rows: &Rows, n: usize) -> Rows {
    let mut out: Rows = [Vec::new(), Vec::new()];
    for p in 0..2 {
        let top = pre[p].len().max(rows[p].len());
        for j in 0..top {
            let mut r = Vec::with_capacity(n_pre + n);
            match pre[p].get(j) {
                Some(x) => r.extend_from_slice(x),
                None => r.resize(n_pre, 0.0),
            }
            match rows[p].get(j) {
                Some(x) => r.extend_from_slice(x),
                None => r.resize(n_pre + n, 0.0),
            }
            out[p].push(r);
        }
    }
    out
}

/// Play `events` and `pedals` for `seconds` (`coupled.perform` with `FingerAt`s and `PedalAt`s):
/// the ports' forces.
#[allow(clippy::too_many_arguments)]
pub fn perform(
    harp: &Harp,
    body: &Body,
    tuning: &Tuning,
    events: &[FingerAt],
    pedals: &[PedalAt],
    seconds: f64,
    fs: f64,
    loud: Option<&Loud>,
    with_axial: bool,
) -> Result<Performance, String> {
    let n_out = tutti_numpy::np::round_int(seconds * fs).max(0) as usize;
    let mut tuning = tuning.clone();
    let mut c = Coupled::build(harp, body, &tuning, &[]);
    let n_items = c.items.len();
    let mut amp = vec![c64::new(0.0, 0.0); n_items];
    let mut back = vec![c64::new(0.0, 0.0); n_items];
    let mut t0 = 0.0f64;
    let mut forces = vec![vec![0.0; n_out]; c.n_ports];
    let mut ax = vec![vec![0.0; n_out]; harp.strings.len()];
    // in the reference's order: the fingers, then the pedals, sorted stably by time
    let mut queue: Vec<Ev> = events
        .iter()
        .map(|e| Ev::Finger(Box::new(e.clone())))
        .chain(pedals.iter().map(|p| Ev::Pedal(p.clone())))
        .collect();
    queue.sort_by(|a, b| a.t().partial_cmp(&b.t()).expect("finite times"));
    let mut held: HashMap<usize, Held> = HashMap::new();
    let mut held_order: Vec<usize> = Vec::new();
    let mut hist: HashMap<usize, (Rows, usize)> = HashMap::new();
    let mut owns: HashMap<usize, Own> = HashMap::new();
    let mut levels = Levels::default();
    let mut windows = Vec::new();
    let plans = Plans::default();
    let clip = |i: i64| i.clamp(0, n_out as i64) as usize;
    loop {
        let t1 = queue.first().map(|e| e.t().min(seconds)).unwrap_or(seconds);
        if t1 > t0 && amp.iter().any(|a| *a != c64::new(0.0, 0.0)) {
            let (i0, i1) = (clip(sample_at(t0, fs)), clip(sample_at(t1, fs)));
            render_piece(&c, &amp, t0, i0, i1, fs, &mut forces);
            if with_axial {
                axial_piece(&c, &amp, t0, i0, i1, fs, &mut ax, &mut hist, &plans);
            }
        }
        if t1 >= seconds {
            break;
        }
        let mut z = c.r_times(
            &amp.iter()
                .zip(&c.lam)
                .map(|(a, l)| a * (l * (t1 - t0)).exp())
                .collect::<Vec<_>>(),
        );
        while queue.first().is_some_and(|e| e.t() == t1) {
            match queue.remove(0) {
                Ev::Finger(e) => {
                    let si = e.string;
                    if held.contains_key(&si) {
                        return Err(format!("string {si} is already held at {} s", e.t_s));
                    }
                    let (q0, v0) = take_string(&c, &mut z, si);
                    hist.remove(&si);
                    let m = &c.modes[si];
                    let w = finger::play(
                        m,
                        &e.gesture,
                        &e.pad,
                        Some(&q0),
                        Some(&v0),
                        fs,
                        1.5,
                        &mut levels,
                    )?;
                    let mut t_rel = e.t_s + w.seconds();
                    let i_rel = sample_at(t_rel, fs);
                    let mut ring_s = 0.0;
                    let mut r: Option<Ring> = None;
                    if let Some(lo) = loud {
                        let name = Tuning::letter_name(harp, si);
                        let nxt = queue.iter().find_map(|q| match q {
                            Ev::Finger(f) if f.string == si => Some(f.t_s),
                            Ev::Pedal(p) if p.letter == name => Some(p.t_s),
                            _ => None,
                        });
                        let mut lo = lo.clone();
                        if let Some(nx) = nxt {
                            let n_cap = ((nx - i_rel as f64 / fs) * fs).floor() as i64 - 1;
                            if n_cap < 1 {
                                return Err(format!(
                                    "string {si}: the gesture or pedal at {nx} s comes before the one at {} s is released ({t_rel:.4} s)",
                                    e.t_s
                                ));
                            }
                            lo.max_s = lo.max_s.min(n_cap as f64 / fs);
                        }
                        let lam: [Vec<c64>; 2] = [
                            c.items.of(si, IN_PLANE).map(|a| c.s_items[a]).collect(),
                            c.items.of(si, SIDEWAYS).map(|a| c.s_items[a]).collect(),
                        ];
                        let dt = i_rel as f64 / fs - t_rel;
                        let mut qr = [Vec::new(), Vec::new()];
                        let mut vr = [Vec::new(), Vec::new()];
                        for p in 0..2 {
                            for j in 0..m.len() {
                                let l = lam[p][j];
                                let zr =
                                    c64::new(w.q[p][j], -(w.v[p][j] - l.re * w.q[p][j]) / l.im)
                                        * (l * dt).exp();
                                qr[p].push(zr.re);
                                vr[p].push((l * zr).re);
                            }
                        }
                        let own = own_of(&mut owns, &c, si, true);
                        let ring = loud::ring(m, &lam, &qr, &vr, &lo, fs, own.drive.as_ref());
                        t_rel = i_rel as f64 / fs;
                        ring_s = ring.seconds();
                        r = Some(ring);
                    }
                    // the finger's window into the ports, up to the release's first sample
                    let i0 = sample_at(e.t_s, w.fs_out);
                    let mut nw = (w.end_force[0].len() as i64).min(n_out as i64 - i0);
                    nw = nw.min(i_rel - i0);
                    if nw > 0 {
                        for k in 0..nw as usize {
                            let i = (i0 + k as i64) as usize;
                            forces[2 * si][i] += w.end_force[0][k];
                            forces[2 * si + 1][i] += w.end_force[1][k];
                        }
                    }
                    if with_axial && i_rel - i0 > 0 {
                        let f = window_axial(m, &w, (i_rel - i0) as usize);
                        for (k, v) in f.iter().enumerate() {
                            let i = i0 + k as i64;
                            if i >= 0 && (i as usize) < n_out {
                                ax[si][i as usize] += v;
                            }
                        }
                    }
                    if let Some(rg) = &r {
                        let j0 = sample_at(t_rel, rg.fs);
                        let nr = (rg.n_steps as i64).min(n_out as i64 - j0);
                        if nr > 0 {
                            for k in 0..nr as usize {
                                let i = (j0 + k as i64) as usize;
                                forces[2 * si][i] += rg.end_force[0][k];
                                forces[2 * si + 1][i] += rg.end_force[1][k];
                                if let Some(d) = &rg.driven {
                                    for (p, v) in d[k].iter().enumerate() {
                                        forces[p][i] += v;
                                    }
                                }
                            }
                            let has_rows = rg.slopes.iter().any(|s| !s.is_empty());
                            if with_axial && has_rows {
                                let f = axial::axial_force(
                                    &m.string, &rg.slopes, rg.fs, rg.n_steps, None, &plans,
                                );
                                for k in 0..nr as usize {
                                    ax[si][(j0 + k as i64) as usize] += f[k];
                                }
                            }
                        }
                    }
                    windows.push((e.t_s, si, w.seconds(), ring_s));
                    let t_back = t_rel + ring_s;
                    held.insert(
                        si,
                        match r {
                            Some(rg) => Held::Ring(rg),
                            None => Held::Window(w),
                        },
                    );
                    held_order.push(si);
                    let rel = Ev::Release {
                        t_s: t_back,
                        string: si,
                    };
                    let at = queue
                        .iter()
                        .position(|q| q.t() > t_back)
                        .unwrap_or(queue.len());
                    queue.insert(at, rel);
                }
                Ev::Pedal(pe) => {
                    let new_t = tuning.with_pedal(harp, &pe.letter, pe.notch)?;
                    if new_t != tuning {
                        let ns = harp.strings.len();
                        let labs: Vec<usize> = (0..ns)
                            .filter(|&i| Tuning::letter_name(harp, i) == pe.letter)
                            .collect();
                        let busy: Vec<usize> = labs
                            .iter()
                            .copied()
                            .filter(|i| held.contains_key(i))
                            .collect();
                        if !busy.is_empty() {
                            return Err(format!(
                                "pedal {} moved at {} s while a finger holds strings {busy:?}",
                                pe.letter, pe.t_s
                            ));
                        }
                        // the strings handed back at this instant
                        let rb = c.r_times(&back);
                        for (x, y) in z.iter_mut().zip(&rb) {
                            *x += y;
                        }
                        let mut states: Vec<(Pair, Pair)> =
                            (0..ns).map(|si| take_string(&c, &mut z, si)).collect();
                        let nc = Coupled::build(harp, body, &new_t, &[]);
                        for &si in &labs {
                            let pm = disc_map(&c.modes[si], &nc.modes[si]);
                            let (q, v) = &states[si];
                            let map = |x: &[Vec<f64>; 2]| -> [Vec<f64>; 2] {
                                [0, 1].map(|p| {
                                    pm.iter()
                                        .map(|row| row.iter().zip(&x[p]).map(|(a, b)| a * b).sum())
                                        .collect()
                                })
                            };
                            states[si] = (map(q), map(v));
                            hist.remove(&si);
                        }
                        tuning = new_t;
                        c = nc;
                        owns.clear();
                        back = vec![c64::new(0.0, 0.0); c.items.len()];
                        z = vec![c64::new(0.0, 0.0); c.items.len()];
                        for (si, (q, v)) in states.iter().enumerate() {
                            let zs = put_string(&c.modes[si], q, v);
                            let k = c.modes[si].len();
                            for (j, a) in c.items.of(si, IN_PLANE).enumerate() {
                                z[a] += zs[j];
                            }
                            for (j, a) in c.items.of(si, SIDEWAYS).enumerate() {
                                z[a] += zs[k + j];
                            }
                        }
                    }
                }
                Ev::Release { string: si, .. } => {
                    let h = held.remove(&si).expect("a held string");
                    held_order.retain(|x| *x != si);
                    let m = &c.modes[si];
                    let (q, v) = match &h {
                        Held::Window(w) => (&w.q, &w.v),
                        Held::Ring(r) => (&r.q, &r.v),
                    };
                    let zs = put_string(m, q, v);
                    let own = own_of(&mut owns, &c, si, false);
                    for (ri, &row) in own.rows.iter().enumerate() {
                        let mut acc = c64::new(0.0, 0.0);
                        for (j, zv) in zs.iter().enumerate() {
                            acc += own.map[(ri, j)] * zv;
                        }
                        back[row] += acc;
                    }
                    match h {
                        Held::Ring(r) => {
                            let n_r = r.n_steps;
                            hist.insert(
                                si,
                                (
                                    axial::history(&m.string, &r.slopes, fs),
                                    axial::pre_roll_n(&m.string, fs).min(n_r),
                                ),
                            );
                        }
                        Held::Window(_) => {
                            hist.remove(&si);
                        }
                    }
                }
            }
        }
        for &si in &held_order {
            take_string(&c, &mut z, si);
        }
        let mut a = c.l_times(&z);
        for _ in 0..2 {
            let rz = c.r_times(&a);
            let resid: Vec<c64> = z.iter().zip(&rz).map(|(x, y)| x - y).collect();
            let corr = c.l_times(&resid);
            for (x, d) in a.iter_mut().zip(&corr) {
                *x += d;
            }
        }
        for (x, b) in a.iter_mut().zip(back.iter_mut()) {
            *x += *b;
            *b = c64::new(0.0, 0.0);
        }
        amp = a;
        t0 = t1;
    }
    Ok(Performance {
        forces,
        axial: ax,
        fs,
        windows,
    })
}

/// A take as data (the bindings' and the session's): the tuning, the fingers' events, the length.
#[derive(Clone, Debug, serde::Deserialize)]
pub struct Request {
    /// Per string: the offset from the flat tuning (cents) and the discs engaged.
    pub cents: Vec<f64>,
    pub discs: Vec<u8>,
    pub events: Vec<FingerAt>,
    /// The pedal changes (none: the tuning's pedals throughout).
    #[serde(default)]
    pub pedals: Vec<PedalAt>,
    pub seconds: f64,
    #[serde(default = "default_fs")]
    pub fs: f64,
    /// The loud window (None: the linear harp, for the engine's checks).
    pub loud: Option<Loud>,
    #[serde(default = "yes")]
    pub axial: bool,
}

fn default_fs() -> f64 {
    48_000.0
}

fn yes() -> bool {
    true
}

impl Request {
    pub fn tuning(&self) -> Tuning {
        Tuning {
            cents: self.cents.clone(),
            discs: self.discs.clone(),
        }
    }

    pub fn perform(&self, harp: &Harp, body: &Body) -> Result<Performance, String> {
        perform(
            harp,
            body,
            &self.tuning(),
            &self.events,
            &self.pedals,
            self.seconds,
            self.fs,
            self.loud.as_ref(),
            self.axial,
        )
    }
}
