//! The big room's field's rays (docs/rooms/ROOM_PLAN.md "The big room's field"): the port of
//! the bounce loop of `tutti.rooms.field.trace` (its docstring has the physics), which stays
//! the reference.
//!
//! Rays leave a point in a shoebox; each wall takes its share per band and mirrors the ray or,
//! with the wall's odds, scatters it by Lambert's law. Two things are recorded:
//!
//! - **change**: per band and time bin, the change in the energy the rays carry at each wall
//!   (its running sum is the energy still travelling);
//! - **events**: per receiver (a sphere), each stretch of a ray inside it that the image
//!   sources do not carry: the ray, the time bin, the nearest of the plane waves it arrives
//!   as, the stretch's time (weighted by the hand-over's fade) and the ray's energy per band.
//!   Left out: a ray only mirrored so far of `exact_orders` bounces or fewer, or arriving
//!   before `ism_s` (faded in over the `fade_s` before it).
//!
//! **The random numbers are the caller's.** The reference draws from numpy's generator, bounce
//! by bounce: a uniform per ray alive (scattered or mirrored), then three normals per
//! scattered ray (its new direction), in the rays' order. So this tracer steps all rays one
//! bounce at a time and takes each bounce's draws from outside ([`Tracer::bounce`], then
//! [`Tracer::turn`]): with numpy's draws passed in, the rays are the reference's own, and the
//! arithmetic is written in the reference's order, so the records agree to the last bit or
//! near it. The rays of a bounce are split over the cores; every sum is taken in the rays'
//! order whatever the split, so the result does not depend on the number of threads.

// The comparisons are numpy's masks as written (`d2 < r2` false on a NaN, so `!(d2 < r2)`
// skips it) and its `clip` (`max` then `min`): kept in the reference's form.
#![allow(clippy::neg_cmp_op_on_partial_ord, clippy::manual_clamp)]

/// The room, the rays and the run's settings.
#[derive(Clone, Debug)]
pub struct Setup {
    /// The shoebox (x, y, z), m; walls in the order x0, x1, y0, y1, floor, ceiling.
    pub dims: [f64; 3],
    pub source: [f64; 3],
    /// The rays' first directions (unit vectors).
    pub dirs: Vec<[f64; 3]>,
    /// The receivers' centres and their radii squared.
    pub receivers: Vec<[f64; 3]>,
    pub radii2: Vec<f64>,
    pub bands: usize,
    /// Per wall and band (6 x bands): absorption, scattering.
    pub alpha: Vec<f64>,
    pub scat: Vec<f64>,
    /// Per wall: the odds a ray is scattered there (the reference's mean over the bands).
    pub q_wall: [f64; 6],
    /// The plane waves an arrival is counted as (unit vectors toward where each comes from).
    pub plane: Vec<[f64; 3]>,
    pub t_max_s: f64,
    /// Time bins of `bin_s`; a record past the last lands in bin `nt`.
    pub nt: usize,
    pub bin_s: f64,
    pub c: f64,
    pub exact_orders: i32,
    pub ism_s: f64,
    pub fade_s: f64,
}

impl Setup {
    pub fn check(&self) -> Result<(), String> {
        let nb = self.bands;
        if nb == 0 || self.alpha.len() != 6 * nb || self.scat.len() != 6 * nb {
            return Err("alpha and scat: 6 walls x bands".into());
        }
        if self.receivers.len() != self.radii2.len() {
            return Err("a radius per receiver".into());
        }
        if self.plane.is_empty() {
            return Err("no plane waves".into());
        }
        if self.dims.iter().any(|d| !(*d > 0.0)) || !(self.c > 0.0) || !(self.bin_s > 0.0) {
            return Err("dims, c and bin_s: > 0".into());
        }
        if self.dirs.len() > u32::MAX as usize {
            return Err("too many rays".into());
        }
        Ok(())
    }
}

/// A receiver's records, one entry per stretch: `energy` holds `bands` values per entry.
#[derive(Clone, Debug, Default)]
pub struct Events {
    pub ray: Vec<u32>,
    pub k: Vec<i64>,
    pub dir: Vec<u32>,
    pub stretch: Vec<f64>,
    pub energy: Vec<f64>,
}

impl Events {
    fn append(&mut self, o: &mut Events) {
        self.ray.append(&mut o.ray);
        self.k.append(&mut o.k);
        self.dir.append(&mut o.dir);
        self.stretch.append(&mut o.stretch);
        self.energy.append(&mut o.energy);
    }
}

#[derive(Clone, Copy, Debug)]
struct Ray {
    p: [f64; 3],
    d: [f64; 3],
    t: f64,
    id: u32,
    order: i32,
    /// only mirrored so far
    spec: bool,
    /// the wall this bounce reached: its axis, whether the far one
    ax: u8,
    far: bool,
    /// scattered at it (its direction comes with `turn`)
    go: bool,
    /// still travelling after it
    keep: bool,
}

/// What a bounce reads and never writes.
struct Walls<'a> {
    s: &'a Setup,
    /// per wall and band: 1 - alpha; a mirrored ray's and a scattered ray's share
    refl: &'a [f64],
    keep_w: &'a [f64],
    turn_w: &'a [f64],
}

impl Walls<'_> {
    /// A stretch of rays to their next walls: their records, and how many were scattered.
    fn step(
        &self,
        rays: &mut [Ray],
        a: &mut [f64],
        delta: &mut [&mut [f64]],
        k_wall: &mut [u32],
        u: &[f64],
    ) -> (Vec<Events>, usize, usize) {
        let s = self.s;
        let (nb, c, nt) = (s.bands, s.c, s.nt as f64);
        let fade_from = s.ism_s - s.fade_s;
        let mut events = vec![Events::default(); s.receivers.len()];
        let (mut n_go, mut n_gone) = (0, 0);
        for (i, r) in rays.iter_mut().enumerate() {
            let (pp, dd) = (r.p, r.d);
            let mut tw = [f64::INFINITY; 3];
            for j in 0..3 {
                if dd[j] > 0.0 {
                    tw[j] = (s.dims[j] - pp[j]) / dd[j];
                } else if dd[j] < 0.0 {
                    tw[j] = -pp[j] / dd[j];
                }
            }
            let mut ax = 0;
            if tw[1] < tw[ax] {
                ax = 1;
            }
            if tw[2] < tw[ax] {
                ax = 2;
            }
            let dist = tw[ax].max(0.0);
            let far = dd[ax] > 0.0;
            let wall = 2 * ax + usize::from(far);
            let e = &mut a[i * nb..(i + 1) * nb];
            // the segment's stretch inside each receiver's sphere
            for (ri, rc) in s.receivers.iter().enumerate() {
                let v = [rc[0] - pp[0], rc[1] - pp[1], rc[2] - pp[2]];
                // numpy's einsum sums a three-term product as (first + third) + second
                let proj = (v[0] * dd[0] + v[2] * dd[2]) + v[1] * dd[1];
                let d2 = ((v[0] * v[0] + v[2] * v[2]) + v[1] * v[1]) - proj * proj;
                let r2 = s.radii2[ri];
                if !(d2 < r2) {
                    continue;
                }
                let half = (r2 - d2).sqrt();
                let s0 = (proj - half).max(0.0).min(dist);
                let s1 = (proj + half).max(0.0).min(dist);
                if !(s1 > s0) {
                    continue;
                }
                let t_arr = r.t + 0.5 * (s0 + s1) / c;
                let wt = if !r.spec {
                    1.0
                } else if r.order <= s.exact_orders {
                    0.0
                } else if s.ism_s > 0.0 {
                    let fade = ((t_arr - fade_from) / s.fade_s).max(0.0).min(1.0);
                    fade * fade
                } else {
                    1.0
                };
                if !(wt > 0.0) {
                    continue;
                }
                let mut best = f64::NEG_INFINITY;
                let mut di = 0u32;
                for (j, pl) in s.plane.iter().enumerate() {
                    let x = -dd[0] * pl[0] + -dd[1] * pl[1] + -dd[2] * pl[2];
                    if x > best {
                        best = x;
                        di = j as u32;
                    }
                }
                let ev = &mut events[ri];
                ev.ray.push(r.id);
                ev.k.push((t_arr / s.bin_s).min(nt) as i64);
                ev.dir.push(di);
                ev.stretch.push(wt * (s1 - s0) / c);
                ev.energy.extend_from_slice(e);
            }
            // to the wall: it takes its share, mirrors the rest or scatters it
            let mut p = [
                pp[0] + dist * dd[0],
                pp[1] + dist * dd[1],
                pp[2] + dist * dd[2],
            ];
            p[ax] = if far { s.dims[ax] } else { 0.0 };
            let t = r.t + dist / c;
            let go = u[i] < s.q_wall[wall];
            let w = wall * nb;
            let share = if !r.spec {
                None
            } else if go {
                Some(&self.turn_w[w..w + nb])
            } else {
                Some(&self.keep_w[w..w + nb])
            };
            let mut top = f64::NEG_INFINITY;
            for b in 0..nb {
                let was = e[b];
                let mut now = was * self.refl[w + b];
                if let Some(sh) = share {
                    now *= sh[b];
                }
                e[b] = now;
                delta[b][i] = now - was;
                top = top.max(now);
            }
            k_wall[i] = (t / s.bin_s).min(nt) as u32;
            let mut d = dd;
            d[ax] = -d[ax];
            let keep = t < s.t_max_s && top > 1e-9;
            n_go += usize::from(go);
            n_gone += usize::from(!keep);
            *r = Ray {
                p,
                d,
                t,
                id: r.id,
                order: r.order + 1,
                spec: r.spec && !go,
                ax: ax as u8,
                far,
                go,
                keep,
            };
        }
        (events, n_go, n_gone)
    }
}

/// A direction off a wall by the cosine law from three normal draws: the inward normal plus
/// a unit vector (the reference's `_lambert`).
fn lambert(g: [f64; 3], ax: usize, far: bool) -> [f64; 3] {
    let norm = (g[0] * g[0] + g[1] * g[1] + g[2] * g[2]).sqrt();
    let mut normal = [0.0; 3];
    normal[ax] = if far { -1.0 } else { 1.0 };
    let mut v = [0.0; 3];
    for j in 0..3 {
        v[j] = g[j] / norm + normal[j];
    }
    let n = (v[0] * v[0] + v[1] * v[1] + v[2] * v[2]).sqrt();
    if n < 1e-9 {
        v = normal;
    }
    let m = n.max(1e-9);
    [v[0] / m, v[1] / m, v[2] / m]
}

/// The rays of a run, a bounce at a time (the module's doc).
pub struct Tracer {
    s: Setup,
    refl: Vec<f64>,
    keep_w: Vec<f64>,
    turn_w: Vec<f64>,
    /// the rays still travelling, in their first order, and their energies (rays x bands)
    rays: Vec<Ray>,
    a: Vec<f64>,
    /// the last bounce's change in each ray's energy, a band after another (bands x rays),
    /// and the time bin of its wall
    delta: Vec<f64>,
    k_wall: Vec<u32>,
    /// the last bounce's split: rays per thread, the scattered rays of each, the rays gone
    chunk: usize,
    go: Vec<usize>,
    gone: usize,
    change: Vec<f64>,
    events: Vec<Events>,
    turning: bool,
    /// the cores a bounce is split over (the result is the same for any)
    pub threads: usize,
}

/// Fewer rays than this to a thread are not worth its start.
const MIN_CHUNK: usize = 4096;

impl Tracer {
    pub fn new(s: Setup) -> Result<Tracer, String> {
        s.check()?;
        let nb = s.bands;
        let (mut refl, mut keep_w, mut turn_w) = (vec![], vec![], vec![]);
        for wall in 0..6 {
            let q = s.q_wall[wall];
            for b in 0..nb {
                let (al, sc) = (s.alpha[wall * nb + b], s.scat[wall * nb + b]);
                refl.push(1.0 - al);
                // a ray's bands split unevenly where the scattering depends on the band: the
                // mirrored branch keeps (1 - s) / (1 - q) of each, the scattered s / q
                keep_w.push(if q < 1.0 { (1.0 - sc) / (1.0 - q) } else { 0.0 });
                turn_w.push(if q > 0.0 { sc / q } else { 0.0 });
            }
        }
        let rays: Vec<Ray> = s
            .dirs
            .iter()
            .enumerate()
            .map(|(i, d)| Ray {
                p: s.source,
                d: *d,
                t: 0.0,
                id: i as u32,
                order: 0,
                spec: true,
                ax: 0,
                far: false,
                go: false,
                keep: true,
            })
            .collect();
        Ok(Tracer {
            a: vec![1.0; rays.len() * nb],
            delta: vec![],
            k_wall: vec![],
            chunk: 1,
            go: vec![],
            gone: 0,
            change: vec![0.0; nb * (s.nt + 1)],
            events: vec![Events::default(); s.receivers.len()],
            turning: false,
            threads: std::thread::available_parallelism().map_or(4, |n| n.get()),
            rays,
            refl,
            keep_w,
            turn_w,
            s,
        })
    }

    /// The rays still travelling.
    pub fn alive(&self) -> usize {
        self.rays.len()
    }

    pub fn bands(&self) -> usize {
        self.s.bands
    }

    pub fn nt(&self) -> usize {
        self.s.nt
    }

    /// Every ray alive to its next wall. `u`: a uniform draw in [0, 1) per ray alive, in the
    /// rays' order (under the wall's odds: scattered). Returns how many were scattered:
    /// [`Tracer::turn`] takes three normal draws for each.
    pub fn bounce(&mut self, u: &[f64]) -> Result<usize, String> {
        if self.turning {
            return Err("bounce: the last bounce's turn comes first".into());
        }
        let n = self.rays.len();
        if u.len() != n {
            return Err(format!("bounce: {} draws for {n} rays", u.len()));
        }
        let nb = self.s.bands;
        self.turning = true;
        self.go.clear();
        if n == 0 {
            return Ok(0);
        }
        let threads = self.threads.clamp(1, n.div_ceil(MIN_CHUNK));
        let chunk = n.div_ceil(threads);
        self.chunk = chunk;
        self.gone = 0;
        self.delta.resize(n * nb, 0.0);
        self.k_wall.resize(n, 0);
        let walls = Walls {
            s: &self.s,
            refl: &self.refl,
            keep_w: &self.keep_w,
            turn_w: &self.turn_w,
        };
        // each thread's stretch of every band's row
        let mut deltas: Vec<Vec<&mut [f64]>> = (0..n.div_ceil(chunk)).map(|_| vec![]).collect();
        for row in self.delta[..n * nb].chunks_mut(n) {
            for (mine, part) in deltas.iter_mut().zip(row.chunks_mut(chunk)) {
                mine.push(part);
            }
        }
        let parts = self
            .rays
            .chunks_mut(chunk)
            .zip(self.a.chunks_mut(chunk * nb))
            .zip(deltas)
            .zip(self.k_wall.chunks_mut(chunk))
            .zip(u.chunks(chunk));
        let done: Vec<(Vec<Events>, usize, usize)> = if threads == 1 {
            parts
                .map(|((((r, a), mut d), k), u)| walls.step(r, a, &mut d, k, u))
                .collect()
        } else {
            std::thread::scope(|sc| {
                let walls = &walls;
                let hs: Vec<_> = parts
                    .map(|((((r, a), mut d), k), u)| {
                        sc.spawn(move || walls.step(r, a, &mut d, k, u))
                    })
                    .collect();
                hs.into_iter().map(|h| h.join().unwrap()).collect()
            })
        };
        // the records in the rays' order, whatever the split
        for (mut evs, n_go, n_gone) in done {
            for (all, ev) in self.events.iter_mut().zip(evs.iter_mut()) {
                all.append(ev);
            }
            self.go.push(n_go);
            self.gone += n_gone;
        }
        // what the rays carry changes at the walls: each band's sum in the rays' order
        let k_wall = &self.k_wall[..n];
        let add = |(row, delta): (&mut [f64], &[f64])| {
            for (k, d) in k_wall.iter().zip(delta) {
                row[*k as usize] += d;
            }
        };
        let rows = self
            .change
            .chunks_mut(self.s.nt + 1)
            .zip(self.delta[..n * nb].chunks(n));
        if threads == 1 {
            rows.for_each(add);
        } else {
            std::thread::scope(|sc| {
                let add = &add;
                for row in rows {
                    sc.spawn(move || add(row));
                }
            });
        }
        Ok(self.go.iter().sum())
    }

    /// The last bounce's scattered rays turned: `g` holds three standard normal draws per
    /// scattered ray, in the rays' order. Rays whose time is up or whose energy is spent
    /// leave. Returns the rays still travelling.
    pub fn turn(&mut self, g: &[f64]) -> Result<usize, String> {
        if !self.turning {
            return Err("turn: no bounce to turn".into());
        }
        let n_go: usize = self.go.iter().sum();
        if g.len() != 3 * n_go {
            return Err(format!(
                "turn: {} draws for {n_go} scattered rays (3 each)",
                g.len()
            ));
        }
        self.turning = false;
        let turn = |rays: &mut [Ray], g: &[f64]| {
            let mut k = 0;
            for r in rays.iter_mut().filter(|r| r.go) {
                r.d = lambert([g[k], g[k + 1], g[k + 2]], r.ax as usize, r.far);
                k += 3;
            }
        };
        if self.go.len() <= 1 {
            turn(&mut self.rays, g);
        } else {
            std::thread::scope(|sc| {
                let turn = &turn;
                let mut rest = g;
                for (rays, n) in self.rays.chunks_mut(self.chunk).zip(&self.go) {
                    let (mine, later) = rest.split_at(3 * n);
                    rest = later;
                    if *n > 0 {
                        sc.spawn(move || turn(rays, mine));
                    }
                }
            });
        }
        if self.gone > 0 {
            let nb = self.s.bands;
            let mut w = 0;
            for i in 0..self.rays.len() {
                if !self.rays[i].keep {
                    continue;
                }
                if w != i {
                    self.rays[w] = self.rays[i];
                    self.a.copy_within(i * nb..(i + 1) * nb, w * nb);
                }
                w += 1;
            }
            self.rays.truncate(w);
            self.a.truncate(w * nb);
        }
        Ok(self.rays.len())
    }

    /// The change in the energy the rays carry, per band and time bin (bands x (nt + 1)).
    pub fn change(&self) -> &[f64] {
        &self.change
    }

    /// The receivers' records so far.
    pub fn events(&self) -> &[Events] {
        &self.events
    }

    /// The records counted: per receiver, source channel, plane wave, band and time bin, the
    /// sum of each record's energy times its stretch times the channel's weight for its ray
    /// (receivers x channels x waves x bands x nt, flat). `weights`: channels x rays x bands
    /// (empty: one channel, every weight 1). Each bin's sum is taken in the records' order:
    /// numpy's `bincount` on the reference's arrays, to the bit.
    pub fn binned(&self, weights: &[f64]) -> Result<Vec<f64>, String> {
        let (nb, nt, n_rays) = (self.s.bands, self.s.nt, self.s.dirs.len());
        let per = (n_rays * nb).max(1);
        if !weights.len().is_multiple_of(per) {
            return Err("weights: channels x rays x bands".into());
        }
        let nc = (weights.len() / per).max(1);
        let slab = self.s.plane.len() * nb * nt;
        let mut w = vec![0.0; self.events.len() * nc * slab];
        if slab == 0 {
            return Ok(w);
        }
        let fill = |i: usize, out: &mut [f64]| {
            let (ev, ci) = (&self.events[i / nc], i % nc);
            for (j, k) in ev.k.iter().enumerate() {
                if *k >= nt as i64 {
                    continue;
                }
                let (ray, di, st) = (ev.ray[j] as usize, ev.dir[j] as usize, ev.stretch[j]);
                let e = &ev.energy[j * nb..(j + 1) * nb];
                let at = di * nb * nt + *k as usize;
                for b in 0..nb {
                    let mut x = e[b] * st;
                    if !weights.is_empty() {
                        x *= weights[(ci * n_rays + ray) * nb + b];
                    }
                    out[at + b * nt] += x;
                }
            }
        };
        std::thread::scope(|sc| {
            let fill = &fill;
            for (i, out) in w.chunks_mut(slab).enumerate() {
                sc.spawn(move || fill(i, out));
            }
        });
        Ok(w)
    }
}

/// Python (feature "python"): the class `roomsim.FieldRays`, a [`Tracer`] stepped from
/// `tutti.rooms.field.trace` with numpy's draws. Arrays come in flat and go out flat.
#[cfg(feature = "python")]
pub mod python {
    use super::{Setup, Tracer};
    use numpy::{IntoPyArray, PyReadonlyArray1};
    use pyo3::exceptions::PyValueError;
    use pyo3::prelude::*;

    fn triples(v: &[f64], what: &str) -> PyResult<Vec<[f64; 3]>> {
        if !v.len().is_multiple_of(3) {
            return Err(PyValueError::new_err(format!("{what}: N x 3")));
        }
        Ok(v.chunks_exact(3).map(|c| [c[0], c[1], c[2]]).collect())
    }

    fn fixed<const N: usize>(v: &[f64], what: &str) -> PyResult<[f64; N]> {
        v.try_into()
            .map_err(|_| PyValueError::new_err(format!("{what}: {N} values")))
    }

    #[pyclass]
    pub struct FieldRays {
        tr: Tracer,
    }

    #[pymethods]
    impl FieldRays {
        /// dims: 3, source: 3, dirs: N x 3, receivers: R x 3, radii2: R, alpha and scat:
        /// 6 x bands, q_wall: 6, plane: D x 3 (`field.rs`'s `Setup`). `threads`: the cores a
        /// bounce is split over (None: all; the result is the same for any).
        #[new]
        #[pyo3(signature = (dims, source, dirs, receivers, radii2, bands, alpha, scat, q_wall,
                            plane, t_max_s, nt, bin_s, c, exact_orders, ism_s, fade_s,
                            threads=None))]
        #[allow(clippy::too_many_arguments)]
        fn new(
            dims: PyReadonlyArray1<f64>,
            source: PyReadonlyArray1<f64>,
            dirs: PyReadonlyArray1<f64>,
            receivers: PyReadonlyArray1<f64>,
            radii2: PyReadonlyArray1<f64>,
            bands: usize,
            alpha: PyReadonlyArray1<f64>,
            scat: PyReadonlyArray1<f64>,
            q_wall: PyReadonlyArray1<f64>,
            plane: PyReadonlyArray1<f64>,
            t_max_s: f64,
            nt: usize,
            bin_s: f64,
            c: f64,
            exact_orders: i32,
            ism_s: f64,
            fade_s: f64,
            threads: Option<usize>,
        ) -> PyResult<Self> {
            let setup = Setup {
                dims: fixed(dims.as_slice()?, "dims")?,
                source: fixed(source.as_slice()?, "source")?,
                dirs: triples(dirs.as_slice()?, "dirs")?,
                receivers: triples(receivers.as_slice()?, "receivers")?,
                radii2: radii2.as_slice()?.to_vec(),
                bands,
                alpha: alpha.as_slice()?.to_vec(),
                scat: scat.as_slice()?.to_vec(),
                q_wall: fixed(q_wall.as_slice()?, "q_wall")?,
                plane: triples(plane.as_slice()?, "plane")?,
                t_max_s,
                nt,
                bin_s,
                c,
                exact_orders,
                ism_s,
                fade_s,
            };
            let mut tr = Tracer::new(setup).map_err(PyValueError::new_err)?;
            if let Some(n) = threads {
                tr.threads = n.max(1);
            }
            Ok(FieldRays { tr })
        }

        /// The rays still travelling.
        fn alive(&self) -> usize {
            self.tr.alive()
        }

        /// `Tracer::bounce`: a uniform draw per ray alive; returns the scattered rays' count.
        fn bounce(&mut self, py: Python<'_>, u: PyReadonlyArray1<f64>) -> PyResult<usize> {
            let u = u.as_slice()?;
            let tr = &mut self.tr;
            py.detach(|| tr.bounce(u)).map_err(PyValueError::new_err)
        }

        /// `Tracer::turn`: three normal draws per scattered ray; returns the rays alive.
        fn turn(&mut self, py: Python<'_>, g: PyReadonlyArray1<f64>) -> PyResult<usize> {
            let g = g.as_slice()?;
            let tr = &mut self.tr;
            py.detach(|| tr.turn(g)).map_err(PyValueError::new_err)
        }

        /// The change in the energy the rays carry, bands x (nt + 1), flat.
        fn change<'py>(&self, py: Python<'py>) -> Bound<'py, PyAny> {
            self.tr.change().to_vec().into_pyarray(py).into_any()
        }

        /// `Tracer::binned`: the records counted, receivers x channels x waves x bands x nt,
        /// flat. `weights`: channels x rays x bands, flat (None: one channel of ones).
        #[pyo3(signature = (weights=None))]
        fn binned<'py>(
            &self,
            py: Python<'py>,
            weights: Option<PyReadonlyArray1<f64>>,
        ) -> PyResult<Bound<'py, PyAny>> {
            let weights: &[f64] = match &weights {
                Some(w) => w.as_slice()?,
                None => &[],
            };
            let tr = &self.tr;
            let w = py
                .detach(|| tr.binned(weights))
                .map_err(PyValueError::new_err)?;
            Ok(w.into_pyarray(py).into_any())
        }

        /// A receiver's records: (ray, time bin, plane wave, stretch, energy (entries x
        /// bands, flat)).
        fn events<'py>(&self, py: Python<'py>, receiver: usize) -> PyResult<Bound<'py, PyAny>> {
            let ev = self
                .tr
                .events()
                .get(receiver)
                .ok_or_else(|| PyValueError::new_err("no such receiver"))?;
            Ok((
                ev.ray.clone().into_pyarray(py),
                ev.k.clone().into_pyarray(py),
                ev.dir.clone().into_pyarray(py),
                ev.stretch.clone().into_pyarray(py),
                ev.energy.clone().into_pyarray(py),
            )
                .into_pyobject(py)?
                .into_any())
        }
    }

    pub fn register(m: &Bound<'_, PyModule>) -> PyResult<()> {
        m.add_class::<FieldRays>()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The crate's hashed draws (`rays::rnd`): the tests' random numbers.
    fn uniform(seed: u32, bounce: u32, k: u32) -> f64 {
        crate::rays::rnd(seed, k, bounce, 0)
    }

    /// A standard normal from two hashed draws (Box and Muller).
    fn normal(seed: u32, bounce: u32, k: u32) -> f64 {
        let u1 = crate::rays::rnd(seed, k, bounce, 1).max(1e-12);
        let u2 = crate::rays::rnd(seed, k, bounce, 2);
        (-2.0 * u1.ln()).sqrt() * (std::f64::consts::TAU * u2).cos()
    }

    fn sphere(n: usize) -> Vec<[f64; 3]> {
        (0..n)
            .map(|i| {
                let z = 1.0 - 2.0 * (i as f64 + 0.5) / n as f64;
                let phi = std::f64::consts::PI * (1.0 + 5f64.sqrt()) * (i as f64 + 0.5);
                let r = (1.0 - z * z).sqrt();
                [r * phi.cos(), r * phi.sin(), z]
            })
            .collect()
    }

    fn setup(rays: usize, scatter: f64, alpha: f64) -> Setup {
        let bands = 3;
        Setup {
            dims: [14.0, 9.0, 6.0],
            source: [4.0, 3.5, 1.2],
            dirs: sphere(rays),
            receivers: vec![[8.5, 5.0, 1.8], [3.0, 6.0, 2.5]],
            radii2: vec![1.0, 0.64],
            bands,
            alpha: (0..6 * bands)
                .map(|i| alpha * (1.0 + 0.2 * (i % bands) as f64))
                .collect(),
            scat: (0..6 * bands)
                .map(|i| scatter * (0.5 + 0.5 * (i % bands) as f64))
                .collect(),
            q_wall: [scatter; 6],
            plane: sphere(96),
            t_max_s: 0.5,
            nt: 101,
            bin_s: 0.005,
            c: 343.2,
            exact_orders: 0,
            ism_s: 0.0,
            fade_s: 0.02,
        }
    }

    fn run(s: Setup, threads: usize) -> Tracer {
        let mut tr = Tracer::new(s).unwrap();
        tr.threads = threads;
        let mut bounce = 0;
        while tr.alive() > 0 {
            let u: Vec<f64> = (0..tr.alive() as u32)
                .map(|k| uniform(7, bounce, k))
                .collect();
            let n_go = tr.bounce(&u).unwrap();
            let g: Vec<f64> = (0..3 * n_go as u32).map(|k| normal(7, bounce, k)).collect();
            tr.turn(&g).unwrap();
            bounce += 1;
            assert!(bounce < 10_000);
        }
        tr
    }

    #[test]
    fn the_split_over_threads_changes_nothing() {
        // the same draws: one thread and seven give the same records, to the bit
        let one = run(setup(30_000, 0.3, 0.15), 1);
        let seven = run(setup(30_000, 0.3, 0.15), 7);
        assert!(one.change() == seven.change());
        assert!(one.binned(&[]).unwrap() == seven.binned(&[]).unwrap());
        for (a, b) in one.events().iter().zip(seven.events()) {
            assert!(!a.ray.is_empty());
            assert!(a.ray == b.ray && a.k == b.k && a.dir == b.dir);
            assert!(a.stretch == b.stretch && a.energy == b.energy);
        }
    }

    #[test]
    fn the_walls_take_what_the_rays_lose() {
        // rigid walls: nothing changes; absorbing walls: the changes sum to what the rays
        // still alive at the end have lost (every ray started with 1 per band)
        let rigid = run(setup(5_000, 0.0, 0.0), 3);
        assert!(rigid.change().iter().all(|c| *c == 0.0));
        let s = setup(5_000, 0.2, 0.1);
        let (n, nb, nt1) = (s.dirs.len() as f64, s.bands, s.nt + 1);
        let tr = run(s, 3);
        for b in 0..nb {
            let lost: f64 = tr.change()[b * nt1..(b + 1) * nt1].iter().sum();
            assert!(lost < 0.0 && lost > -n, "{lost}");
        }
        // a higher band's walls take more
        let sum = |b: usize| tr.change()[b * nt1..(b + 1) * nt1].iter().sum::<f64>();
        assert!(sum(2) < sum(0));
    }

    #[test]
    fn mirrors_count_the_image_lattice_and_the_exact_orders_are_left_out() {
        // a box of mirrors, no loss: the rays' time inside a sphere over a window is the image
        // sources' energy there, sum of 1 / r^2 = 4 pi c w (w per unit of emitted energy)
        let mut s = setup(200_000, 0.0, 0.0);
        s.receivers = vec![[8.5, 5.0, 1.8]];
        s.radii2 = vec![1.0];
        let (c, bin, n) = (s.c, s.bin_s, s.dirs.len() as f64);
        let (src, rx, dims) = (s.source, s.receivers[0], s.dims);
        let tr = run(s.clone(), 4);
        let ev = &tr.events()[0];
        let (a, b) = (0.15, 0.35);
        let mut rays = 0.0;
        for (k, st) in ev.k.iter().zip(&ev.stretch) {
            let t = (*k as f64 + 0.5) * bin;
            if t >= a && t < b {
                rays += st;
            }
        }
        let volume = 4.0 / 3.0 * std::f64::consts::PI;
        let rays = 4.0 * std::f64::consts::PI * c * rays / (volume * n);
        let mut lattice = 0.0;
        let image = |n: i32, q: i32, x: f64, l: f64| (1 - 2 * q) as f64 * x + 2.0 * n as f64 * l;
        for nx in -8..=8 {
            for ny in -12..=12 {
                for nz in -18..=18 {
                    for q in 0..8 {
                        let p = [
                            image(nx, q & 1, src[0], dims[0]),
                            image(ny, (q >> 1) & 1, src[1], dims[1]),
                            image(nz, (q >> 2) & 1, src[2], dims[2]),
                        ];
                        let r2: f64 = (0..3).map(|j| (p[j] - rx[j]).powi(2)).sum();
                        let t = r2.sqrt() / c;
                        if t >= a && t < b {
                            lattice += 1.0 / r2;
                        }
                    }
                }
            }
        }
        let db = 10.0 * (rays / lattice).log10();
        assert!(db.abs() < 0.3, "{db} dB");
        // with the first two orders exact, a ray is counted from its third bounce on
        s.exact_orders = 2;
        let later = run(s, 4);
        let first = later.events()[0].k.iter().min().unwrap();
        assert!(later.events()[0].ray.len() < ev.ray.len());
        assert!(*first > *ev.k.iter().min().unwrap());
    }

    #[test]
    fn the_count_is_each_record_in_its_bin_under_its_channel_s_weight() {
        let s = setup(20_000, 0.3, 0.15);
        let (nb, nt, nd, n) = (s.bands, s.nt, s.plane.len(), s.dirs.len());
        let tr = run(s, 5);
        // two channels: every ray alike, and the rays weighted by their index and band
        let mut weights = vec![1.0; n * nb];
        weights.extend((0..n * nb).map(|i| 0.5 + (i % 7) as f64));
        let w = tr.binned(&weights).unwrap();
        assert_eq!(w.len(), 2 * 2 * nd * nb * nt);
        assert!(
            tr.binned(&[]).unwrap()
                == w[..nd * nb * nt]
                    .iter()
                    .chain(&w[2 * nd * nb * nt..3 * nd * nb * nt])
                    .cloned()
                    .collect::<Vec<_>>()
        );
        for (ri, ev) in tr.events().iter().enumerate() {
            let mut plain = vec![0.0; 2 * nd * nb * nt];
            for j in 0..ev.ray.len() {
                if ev.k[j] >= nt as i64 {
                    continue;
                }
                for ci in 0..2 {
                    for b in 0..nb {
                        let wt = weights[(ci * n + ev.ray[j] as usize) * nb + b];
                        let at = ((ci * nd + ev.dir[j] as usize) * nb + b) * nt + ev.k[j] as usize;
                        plain[at] += ev.energy[j * nb + b] * ev.stretch[j] * wt;
                    }
                }
            }
            assert!(plain == w[ri * 2 * nd * nb * nt..(ri + 1) * 2 * nd * nb * nt]);
            assert!(plain.iter().sum::<f64>() > 0.0);
        }
        assert!(tr.binned(&[1.0; 5]).is_err());
    }

    #[test]
    fn a_scattered_ray_leaves_into_the_room() {
        for (ax, far) in [(0, false), (0, true), (1, true), (2, false)] {
            for k in 0..200 {
                let g = [
                    normal(3, 0, 3 * k),
                    normal(3, 0, 3 * k + 1),
                    normal(3, 0, 3 * k + 2),
                ];
                let d = lambert(g, ax, far);
                let n = (d[0] * d[0] + d[1] * d[1] + d[2] * d[2]).sqrt();
                assert!((n - 1.0).abs() < 1e-12);
                assert!(if far { d[ax] <= 0.0 } else { d[ax] >= 0.0 });
            }
        }
    }

    #[test]
    fn the_draws_must_fit_the_rays() {
        let mut tr = Tracer::new(setup(100, 0.5, 0.1)).unwrap();
        assert!(tr.turn(&[]).is_err());
        assert!(tr.bounce(&[0.5; 99]).is_err());
        let n_go = tr.bounce(&[0.25; 100]).unwrap();
        assert_eq!(n_go, 100);
        assert!(tr.bounce(&[0.5; 100]).is_err());
        assert!(tr.turn(&[0.0; 3]).is_err());
        assert_eq!(tr.turn(&[0.3; 300]).unwrap(), 100);
    }
}
