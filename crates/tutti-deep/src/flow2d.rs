//! 2D compressible Navier-Stokes through the double reed's slit: the port of
//! `tutti/woodwind/depth/flow2d.py` (its docstring has the scheme), line for line in the order
//! of its arithmetic, so the two agree to round-off (`tests/woodwind/test_reed_deep.py`).
//!
//! One structured block of `ni` x `nj` cells, two ghost layers. Vertices are affine in the gap
//! `h`: `x0 + h qx`, `y0 + h qy`; `h(t)` and the boundaries' drive come from a piecewise-linear
//! schedule. Single-threaded: studies run many cases side by side.

use serde::Deserialize;

pub const GAMMA: f64 = 1.4;
pub const R_GAS: f64 = 287.05;
pub const MU: f64 = 1.81e-5;
pub const PR: f64 = 0.71;
pub const P_ATM: f64 = 101325.0;
pub const T_ATM: f64 = 293.15;
const NG: usize = 2;

const CP: f64 = GAMMA * R_GAS / (GAMMA - 1.0);
const K_TH: f64 = MU * CP / PR;

pub const WALL: u8 = 0;
pub const SYM: u8 = 1;
pub const INLET: u8 = 2;
pub const OUTLET: u8 = 3;

/// The grid and its boundaries (`flow2d.Mesh`): vertex arrays (ni+1) x (nj+1) row-major.
#[derive(Deserialize)]
pub struct Mesh {
    pub ni: usize,
    pub nj: usize,
    pub x0: Vec<f64>,
    pub y0: Vec<f64>,
    pub qx: Vec<f64>,
    pub qy: Vec<f64>,
    pub south: Vec<u8>,
    pub north: Vec<u8>,
    pub west: Vec<u8>,
    pub east: Vec<u8>,
}

impl Mesh {
    pub fn check(&self) -> Result<(), String> {
        let nv = (self.ni + 1) * (self.nj + 1);
        if self.ni < 3 || self.nj < 3 {
            return Err("flow2d: the mesh needs at least 3 x 3 cells".into());
        }
        if [&self.x0, &self.y0, &self.qx, &self.qy]
            .iter()
            .any(|a| a.len() != nv)
            || self.south.len() != self.ni
            || self.north.len() != self.ni
            || self.west.len() != self.nj
            || self.east.len() != self.nj
        {
            return Err("flow2d: mesh arrays don't match ni, nj".into());
        }
        if [&self.south, &self.north, &self.west, &self.east]
            .iter()
            .any(|a| a.iter().any(|&t| t > OUTLET))
        {
            return Err("flow2d: unknown boundary type".into());
        }
        Ok(())
    }
}

/// Piecewise linear in time (`flow2d.Schedule`): the gap, the inlet's total pressure and
/// temperature, the outlet's static pressure (absolute).
#[derive(Deserialize)]
pub struct Schedule {
    pub t: Vec<f64>,
    pub h: Vec<f64>,
    pub p0: Vec<f64>,
    pub t0: Vec<f64>,
    pub p_out: Vec<f64>,
}

impl Schedule {
    pub fn check(&self) -> Result<(), String> {
        let n = self.t.len();
        if n < 2
            || [&self.h, &self.p0, &self.t0, &self.p_out]
                .iter()
                .any(|a| a.len() != n)
        {
            return Err("flow2d: schedule arrays don't match".into());
        }
        if self.t.windows(2).any(|w| w[1] <= w[0]) {
            return Err("flow2d: schedule times must increase".into());
        }
        Ok(())
    }
}

/// numpy's `interp` (clamped at the ends).
fn interp(x: f64, xp: &[f64], fp: &[f64]) -> f64 {
    let n = xp.len();
    if x <= xp[0] {
        return fp[0];
    }
    if x >= xp[n - 1] {
        return fp[n - 1];
    }
    // the last j with xp[j] <= x
    let mut lo = 0usize;
    let mut hi = n - 1;
    while hi - lo > 1 {
        let mid = (lo + hi) / 2;
        if xp[mid] <= x {
            lo = mid;
        } else {
            hi = mid;
        }
    }
    let slope = (fp[lo + 1] - fp[lo]) / (xp[lo + 1] - xp[lo]);
    slope * (x - xp[lo]) + fp[lo]
}

#[derive(Clone, Copy)]
struct Drive {
    p0: f64,
    t0: f64,
    p_out: f64,
}

fn sched_h(s: &Schedule, t: f64) -> f64 {
    interp(t, &s.t, &s.h)
}

fn sched_drive(s: &Schedule, t: f64) -> Drive {
    Drive {
        p0: interp(t, &s.t, &s.p0),
        t0: interp(t, &s.t, &s.t0),
        p_out: interp(t, &s.t, &s.p_out),
    }
}

/// What to run (`flow2d.run`'s arguments).
#[derive(Deserialize)]
pub struct RunConfig {
    pub t_end: f64,
    pub cfl: f64,
    pub dt_fixed: Option<f64>,
    pub max_steps: Option<u64>,
    pub probe_i: Vec<usize>,
    pub every: usize,
    /// the inlets' / outlets' relaxation rates (1/s; 0: hard boundaries)
    #[serde(default)]
    pub relax_in: f64,
    #[serde(default)]
    pub relax_out: f64,
}

pub struct RunOutput {
    pub t: Vec<f64>,
    pub h: Vec<f64>,
    /// records x probes, row-major (kg/s per m of depth through each probe's i-face line)
    pub mdot: Vec<f64>,
    pub p0: Vec<f64>,
    pub p_out: Vec<f64>,
    /// the final conserved state, 4 x ni x nj
    pub u: Vec<f64>,
    pub steps: u64,
    pub t_end: f64,
    pub error: Option<String>,
}

struct Geom {
    area: Vec<f64>, // ni*nj
    six: Vec<f64>,  // (ni+1)*nj
    siy: Vec<f64>,
    sjx: Vec<f64>, // ni*(nj+1)
    sjy: Vec<f64>,
    xcp: Vec<f64>, // padded
    ycp: Vec<f64>,
}

struct Dims {
    ni: usize,
    nj: usize,
    pj: usize, // padded row length nj + 4
}

impl Dims {
    #[inline]
    fn p(&self, i: usize, j: usize) -> usize {
        i * self.pj + j
    }
    #[inline]
    fn c(&self, i: usize, j: usize) -> usize {
        i * self.nj + j
    }
    #[inline]
    fn v(&self, i: usize, j: usize) -> usize {
        i * (self.nj + 1) + j
    }
    #[inline]
    fn fi(&self, f: usize, j: usize) -> usize {
        f * self.nj + j
    }
    #[inline]
    fn fj(&self, i: usize, f: usize) -> usize {
        i * (self.nj + 1) + f
    }
    fn padded_len(&self) -> usize {
        (self.ni + 2 * NG) * self.pj
    }
}

#[allow(clippy::too_many_arguments)]
fn mirror(px: f64, py: f64, fx0: f64, fy0: f64, fx1: f64, fy1: f64) -> (f64, f64) {
    let ex = fx1 - fx0;
    let ey = fy1 - fy0;
    let ll = ex * ex + ey * ey;
    let s = ((px - fx0) * ex + (py - fy0) * ey) / ll;
    let qx = fx0 + s * ex;
    let qy = fy0 + s * ey;
    (2.0 * qx - px, 2.0 * qy - py)
}

fn geometry(d: &Dims, xv: &[f64], yv: &[f64]) -> Geom {
    let (ni, nj) = (d.ni, d.nj);
    let mut area = vec![0.0; ni * nj];
    let mut xc = vec![0.0; ni * nj];
    let mut yc = vec![0.0; ni * nj];
    for i in 0..ni {
        for j in 0..nj {
            let (xa, ya) = (xv[d.v(i, j)], yv[d.v(i, j)]);
            let (xb, yb) = (xv[d.v(i + 1, j)], yv[d.v(i + 1, j)]);
            let (xc_, yc_) = (xv[d.v(i + 1, j + 1)], yv[d.v(i + 1, j + 1)]);
            let (xd, yd) = (xv[d.v(i, j + 1)], yv[d.v(i, j + 1)]);
            let k = d.c(i, j);
            area[k] = 0.5 * ((xc_ - xa) * (yd - yb) - (xd - xb) * (yc_ - ya));
            xc[k] = 0.25 * (xa + xb + xc_ + xd);
            yc[k] = 0.25 * (ya + yb + yc_ + yd);
        }
    }
    let mut six = vec![0.0; (ni + 1) * nj];
    let mut siy = vec![0.0; (ni + 1) * nj];
    for f in 0..=ni {
        for j in 0..nj {
            let dxi = xv[d.v(f, j + 1)] - xv[d.v(f, j)];
            let dyi = yv[d.v(f, j + 1)] - yv[d.v(f, j)];
            six[d.fi(f, j)] = dyi;
            siy[d.fi(f, j)] = -dxi;
        }
    }
    let mut sjx = vec![0.0; ni * (nj + 1)];
    let mut sjy = vec![0.0; ni * (nj + 1)];
    for i in 0..ni {
        for f in 0..=nj {
            let dxj = xv[d.v(i + 1, f)] - xv[d.v(i, f)];
            let dyj = yv[d.v(i + 1, f)] - yv[d.v(i, f)];
            sjx[d.fj(i, f)] = -dyj;
            sjy[d.fj(i, f)] = dxj;
        }
    }
    let mut xcp = vec![0.0; d.padded_len()];
    let mut ycp = vec![0.0; d.padded_len()];
    for i in 0..ni {
        for j in 0..nj {
            xcp[d.p(NG + i, NG + j)] = xc[d.c(i, j)];
            ycp[d.p(NG + i, NG + j)] = yc[d.c(i, j)];
        }
    }
    for k in 1..=2usize {
        for j in 0..nj {
            let c = d.c(k - 1, j);
            let (gx, gy) = mirror(
                xc[c],
                yc[c],
                xv[d.v(0, j)],
                yv[d.v(0, j)],
                xv[d.v(0, j + 1)],
                yv[d.v(0, j + 1)],
            );
            xcp[d.p(NG - k, NG + j)] = gx;
            ycp[d.p(NG - k, NG + j)] = gy;
            let c = d.c(ni - k, j);
            let (gx, gy) = mirror(
                xc[c],
                yc[c],
                xv[d.v(ni, j)],
                yv[d.v(ni, j)],
                xv[d.v(ni, j + 1)],
                yv[d.v(ni, j + 1)],
            );
            xcp[d.p(NG + ni - 1 + k, NG + j)] = gx;
            ycp[d.p(NG + ni - 1 + k, NG + j)] = gy;
        }
        for i in 0..ni {
            let c = d.c(i, k - 1);
            let (gx, gy) = mirror(
                xc[c],
                yc[c],
                xv[d.v(i, 0)],
                yv[d.v(i, 0)],
                xv[d.v(i + 1, 0)],
                yv[d.v(i + 1, 0)],
            );
            xcp[d.p(NG + i, NG - k)] = gx;
            ycp[d.p(NG + i, NG - k)] = gy;
            let c = d.c(i, nj - k);
            let (gx, gy) = mirror(
                xc[c],
                yc[c],
                xv[d.v(i, nj)],
                yv[d.v(i, nj)],
                xv[d.v(i + 1, nj)],
                yv[d.v(i + 1, nj)],
            );
            xcp[d.p(NG + i, NG + nj - 1 + k)] = gx;
            ycp[d.p(NG + i, NG + nj - 1 + k)] = gy;
        }
    }
    Geom {
        area,
        six,
        siy,
        sjx,
        sjy,
        xcp,
        ycp,
    }
}

#[allow(clippy::too_many_arguments)]
fn quad(ax: f64, ay: f64, bx: f64, by: f64, cx: f64, cy: f64, dx: f64, dy: f64) -> f64 {
    0.5 * ((cx - ax) * (dy - by) - (dx - bx) * (cy - ay))
}

/// Swept areas of the i-faces and the j-faces (`flow2d.swept`).
fn swept(d: &Dims, xo: &[f64], yo: &[f64], xn: &[f64], yn: &[f64]) -> (Vec<f64>, Vec<f64>) {
    let (ni, nj) = (d.ni, d.nj);
    let mut wi = vec![0.0; (ni + 1) * nj];
    for f in 0..=ni {
        for j in 0..nj {
            let (a, b) = (d.v(f, j), d.v(f, j + 1));
            wi[d.fi(f, j)] = quad(xo[a], yo[a], xn[a], yn[a], xn[b], yn[b], xo[b], yo[b]);
        }
    }
    let mut wj = vec![0.0; ni * (nj + 1)];
    for i in 0..ni {
        for f in 0..=nj {
            let (a, b) = (d.v(i, f), d.v(i + 1, f));
            wj[d.fj(i, f)] = quad(xo[a], yo[a], xo[b], yo[b], xn[b], yn[b], xn[a], yn[a]);
        }
    }
    (wi, wj)
}

#[inline]
fn prim(u0: f64, u1: f64, u2: f64, u3: f64) -> [f64; 4] {
    let rho = u0;
    let vx = u1 / rho;
    let vy = u2 / rho;
    let p = (GAMMA - 1.0) * (u3 - 0.5 * rho * (vx * vx + vy * vy));
    [rho, vx, vy, p]
}

/// Face velocities of each side (`flow2d._wall_velocities`).
struct WallV {
    west: Vec<(f64, f64)>,
    east: Vec<(f64, f64)>,
    south: Vec<(f64, f64)>,
    north: Vec<(f64, f64)>,
}

fn wall_velocities(d: &Dims, xo: &[f64], yo: &[f64], xn: &[f64], yn: &[f64], dt: f64) -> WallV {
    let (ni, nj) = (d.ni, d.nj);
    let vel = |a: usize| ((xn[a] - xo[a]) / dt, (yn[a] - yo[a]) / dt);
    let face = |a: usize, b: usize| {
        let (ax, ay) = vel(a);
        let (bx, by) = vel(b);
        (0.5 * (ax + bx), 0.5 * (ay + by))
    };
    WallV {
        west: (0..nj).map(|j| face(d.v(0, j), d.v(0, j + 1))).collect(),
        east: (0..nj).map(|j| face(d.v(ni, j), d.v(ni, j + 1))).collect(),
        south: (0..ni).map(|i| face(d.v(i, 0), d.v(i + 1, 0))).collect(),
        north: (0..ni).map(|i| face(d.v(i, nj), d.v(i + 1, nj))).collect(),
    }
}

/// The incoming waves of the relaxed boundaries per side (west, east, south, north); NaN where
/// a face's boundary is hard.
type Jin = [Vec<f64>; 4];

/// A boundary face's type and unit outward normal (`flow2d._side_normals`).
fn side_face(d: &Dims, m: &Mesh, g: &Geom, side: usize, f: usize) -> (u8, f64, f64) {
    let (ni, nj) = (d.ni, d.nj);
    let (ty, sx, sy, sgn) = match side {
        0 => (m.west[f], g.six[d.fi(0, f)], g.siy[d.fi(0, f)], -1.0),
        1 => (m.east[f], g.six[d.fi(ni, f)], g.siy[d.fi(ni, f)], 1.0),
        2 => (m.south[f], g.sjx[d.fj(f, 0)], g.sjy[d.fj(f, 0)], -1.0),
        _ => (m.north[f], g.sjx[d.fj(f, nj)], g.sjy[d.fj(f, nj)], 1.0),
    };
    let ln = (sx * sx + sy * sy).sqrt();
    (ty, sgn * sx / ln, sgn * sy / ln)
}

/// The primitives of the cell inside a boundary face (`flow2d._interior`).
fn interior(d: &Dims, u: &[Vec<f64>; 4], side: usize, f: usize) -> [f64; 4] {
    let c = match side {
        0 => d.c(0, f),
        1 => d.c(d.ni - 1, f),
        2 => d.c(f, 0),
        _ => d.c(f, d.nj - 1),
    };
    prim(u[0][c], u[1][c], u[2][c], u[3][c])
}

/// `flow2d._char_boundary`: (p_b, u_n,b, u_n inside).
fn char_boundary(w1: [f64; 4], nx: f64, ny: f64, jin: f64) -> (f64, f64, f64) {
    let [ri, ui, vi, pi] = w1;
    let zi = ri * (GAMMA * pi / ri).sqrt();
    let uni = ui * nx + vi * ny;
    let jout = pi + zi * uni;
    (0.5 * (jout + jin), (jout - jin) / (2.0 * zi), uni)
}

/// `flow2d._bc_error`.
fn bc_error(ty: u8, pb: f64, unb: f64, drive: Drive) -> f64 {
    let tb = drive.t0 - unb * unb / (2.0 * CP);
    let m2 = unb * unb / (GAMMA * R_GAS * tb);
    let p0b = pb * (1.0 + 0.5 * (GAMMA - 1.0) * m2).powf(GAMMA / (GAMMA - 1.0));
    match ty {
        INLET => p0b - drive.p0,
        OUTLET => pb - drive.p_out,
        _ => 0.0,
    }
}

fn side_len(d: &Dims, side: usize) -> usize {
    if side < 2 { d.nj } else { d.ni }
}

/// `flow2d.init_jin`.
fn init_jin(
    d: &Dims,
    m: &Mesh,
    g: &Geom,
    u: &[Vec<f64>; 4],
    drive: Drive,
    relax: (f64, f64),
    fresh: bool,
) -> Option<Jin> {
    if relax.0 <= 0.0 && relax.1 <= 0.0 {
        return None;
    }
    let mut out: Jin = [vec![], vec![], vec![], vec![]];
    for (side, o) in out.iter_mut().enumerate() {
        *o = (0..side_len(d, side))
            .map(|f| {
                let (ty, nx, ny) = side_face(d, m, g, side, f);
                let w1 = interior(d, u, side, f);
                let (_pb, _unb, uni) = char_boundary(w1, nx, ny, w1[3]);
                let zi = w1[0] * (GAMMA * w1[3] / w1[0]).sqrt();
                let mut j = w1[3] - zi * uni;
                if fresh && ty == INLET {
                    j = 2.0 * drive.p0 - w1[3];
                }
                let soft = (ty == INLET && relax.0 > 0.0) || (ty == OUTLET && relax.1 > 0.0);
                if soft { j } else { f64::NAN }
            })
            .collect();
    }
    Some(out)
}

/// `flow2d.relax_jin`, in place.
#[allow(clippy::too_many_arguments)]
fn relax_jin(
    d: &Dims,
    m: &Mesh,
    g: &Geom,
    u: &[Vec<f64>; 4],
    drive: Drive,
    dt: f64,
    relax: (f64, f64),
    jin: &mut Jin,
) {
    for (side, js) in jin.iter_mut().enumerate() {
        for (f, jj) in js.iter_mut().enumerate() {
            let (ty, nx, ny) = side_face(d, m, g, side, f);
            let w1 = interior(d, u, side, f);
            let jb = if jj.is_finite() { *jj } else { w1[3] };
            let (pb, unb, _uni) = char_boundary(w1, nx, ny, jb);
            let err = bc_error(ty, pb, unb, drive);
            let kk = if ty == INLET { relax.0 } else { relax.1 };
            *jj -= dt * kk * err;
        }
    }
}

/// Ghost layers (`flow2d.fill_ghosts`). `w`: the padded primitives [rho, u, v, p].
#[allow(clippy::too_many_arguments)]
fn fill_ghosts(
    d: &Dims,
    m: &Mesh,
    g: &Geom,
    w: &mut [Vec<f64>; 4],
    drive: Drive,
    wv: &WallV,
    jin: Option<&Jin>,
) {
    let (ni, nj) = (d.ni, d.nj);
    // side, face count, type, outward normal (sx, sy, sign), ghost index, interior index
    for side in 0..4 {
        let nf = if side < 2 { nj } else { ni };
        for f in 0..nf {
            let (ty, sx, sy, sgn, wvel) = match side {
                0 => (
                    m.west[f],
                    g.six[d.fi(0, f)],
                    g.siy[d.fi(0, f)],
                    -1.0,
                    wv.west[f],
                ),
                1 => (
                    m.east[f],
                    g.six[d.fi(ni, f)],
                    g.siy[d.fi(ni, f)],
                    1.0,
                    wv.east[f],
                ),
                2 => (
                    m.south[f],
                    g.sjx[d.fj(f, 0)],
                    g.sjy[d.fj(f, 0)],
                    -1.0,
                    wv.south[f],
                ),
                _ => (
                    m.north[f],
                    g.sjx[d.fj(f, nj)],
                    g.sjy[d.fj(f, nj)],
                    1.0,
                    wv.north[f],
                ),
            };
            let ln = (sx * sx + sy * sy).sqrt();
            let nx = sgn * sx / ln;
            let ny = sgn * sy / ln;
            let gidx = |k: usize| match side {
                0 => d.p(NG - k, NG + f),
                1 => d.p(NG + ni - 1 + k, NG + f),
                2 => d.p(NG + f, NG - k),
                _ => d.p(NG + f, NG + nj - 1 + k),
            };
            let iidx = |k: usize| match side {
                0 => d.p(NG + k - 1, NG + f),
                1 => d.p(NG + ni - k, NG + f),
                2 => d.p(NG + f, NG + k - 1),
                _ => d.p(NG + f, NG + nj - k),
            };
            let i1 = iidx(1);
            let (ri, ui, vi, pi) = (w[0][i1], w[1][i1], w[2][i1], w[3][i1]);
            let pb = pi.min(drive.p0 * (1.0 - 1e-12));
            let tb = drive.t0 * (pb / drive.p0).powf((GAMMA - 1.0) / GAMMA);
            let rb = pb / (R_GAS * tb);
            let vb = (2.0 * CP * (drive.t0 - tb)).max(0.0).sqrt();
            let jj = jin.map_or(f64::NAN, |j| j[side][f]);
            let soft = jj.is_finite();
            let soft_state = if soft {
                let (pc, unc, uni) = char_boundary([ri, ui, vi, pi], nx, ny, jj);
                let tc = drive.t0 - unc * unc / (2.0 * CP);
                if ty == INLET {
                    (pc / (R_GAS * tc), unc * nx, unc * ny, pc)
                } else {
                    (ri, ui + (unc - uni) * nx, vi + (unc - uni) * ny, pc)
                }
            } else {
                (0.0, 0.0, 0.0, 0.0)
            };
            for k in 1..=2usize {
                let ik = iidx(k);
                let (r, u, v, p) = (w[0][ik], w[1][ik], w[2][ik], w[3][ik]);
                let un = u * nx + v * ny;
                let (gr, gu, gv, gp) = match ty {
                    WALL => (r, 2.0 * wvel.0 - u, 2.0 * wvel.1 - v, p),
                    SYM => (r, u - 2.0 * un * nx, v - 2.0 * un * ny, p),
                    INLET => (rb, -vb * nx, -vb * ny, pb),
                    _ => (ri, ui, vi, drive.p_out),
                };
                let (gr, gu, gv, gp) = if soft { soft_state } else { (gr, gu, gv, gp) };
                let gk = gidx(k);
                w[0][gk] = gr;
                w[1][gk] = gu;
                w[2][gk] = gv;
                w[3][gk] = gp;
            }
        }
    }
}

#[inline]
fn vanleer(a: f64, b: f64) -> f64 {
    let ab = a * b;
    if ab > 0.0 { 2.0 * ab / (a + b) } else { 0.0 }
}

/// HLLC through a face of normal x length (sx, sy) moving at sg, x the face's length
/// (`flow2d.hllc`).
#[inline]
fn hllc(wl: [f64; 4], wr: [f64; 4], sx: f64, sy: f64, sg: f64) -> [f64; 4] {
    let ln = (sx * sx + sy * sy).sqrt();
    let nx = sx / ln;
    let ny = sy / ln;
    let [rl, ul, vl, pl] = wl;
    let [rr, ur, vr, pr] = wr;
    let unl = ul * nx + vl * ny;
    let unr = ur * nx + vr * ny;
    let cl = (GAMMA * pl / rl).sqrt();
    let cr = (GAMMA * pr / rr).sqrt();
    let el = pl / (GAMMA - 1.0) + 0.5 * rl * (ul * ul + vl * vl);
    let er = pr / (GAMMA - 1.0) + 0.5 * rr * (ur * ur + vr * vr);
    let s_l = (unl - cl).min(unr - cr);
    let s_r = (unl + cl).max(unr + cr);
    let ml = rl * (s_l - unl);
    let mr = rr * (s_r - unr);
    let s_s = (pr - pl + ml * unl - mr * unr) / (ml - mr);
    let flux = |r: f64, u: f64, v: f64, p: f64, e: f64, un: f64| {
        [
            r * un,
            r * u * un + p * nx,
            r * v * un + p * ny,
            (e + p) * un,
        ]
    };
    let cons = |r: f64, u: f64, v: f64, e: f64| [r, r * u, r * v, e];
    let star = |r: f64, u: f64, v: f64, p: f64, e: f64, un: f64, s_k: f64| {
        let f = r * (s_k - un) / (s_k - s_s);
        [
            f,
            f * (u + (s_s - un) * nx),
            f * (v + (s_s - un) * ny),
            f * (e / r + (s_s - un) * (s_s + p / (r * (s_k - un)))),
        ]
    };
    let out = if sg <= s_l {
        let fl = flux(rl, ul, vl, pl, el, unl);
        let c = cons(rl, ul, vl, el);
        [
            fl[0] - sg * c[0],
            fl[1] - sg * c[1],
            fl[2] - sg * c[2],
            fl[3] - sg * c[3],
        ]
    } else if sg <= s_s {
        let fl = flux(rl, ul, vl, pl, el, unl);
        let c = cons(rl, ul, vl, el);
        let s = star(rl, ul, vl, pl, el, unl, s_l);
        let mut o = [0.0; 4];
        for k in 0..4 {
            o[k] = fl[k] + s_l * (s[k] - c[k]) - sg * s[k];
        }
        o
    } else if sg <= s_r {
        let fr = flux(rr, ur, vr, pr, er, unr);
        let c = cons(rr, ur, vr, er);
        let s = star(rr, ur, vr, pr, er, unr, s_r);
        let mut o = [0.0; 4];
        for k in 0..4 {
            o[k] = fr[k] + s_r * (s[k] - c[k]) - sg * s[k];
        }
        o
    } else {
        let fr = flux(rr, ur, vr, pr, er, unr);
        let c = cons(rr, ur, vr, er);
        [
            fr[0] - sg * c[0],
            fr[1] - sg * c[1],
            fr[2] - sg * c[2],
            fr[3] - sg * c[3],
        ]
    };
    [out[0] * ln, out[1] * ln, out[2] * ln, out[3] * ln]
}

/// Green-Gauss gradients with the ghost ring (`flow2d._cell_grads`): padded (gx, gy).
fn cell_grads(d: &Dims, g: &Geom, phi: &[f64]) -> (Vec<f64>, Vec<f64>) {
    let (ni, nj) = (d.ni, d.nj);
    let mut gxp = vec![0.0; d.padded_len()];
    let mut gyp = vec![0.0; d.padded_len()];
    let fi = |f: usize, j: usize| 0.5 * (phi[d.p(NG - 1 + f, NG + j)] + phi[d.p(NG + f, NG + j)]);
    let fj = |i: usize, f: usize| 0.5 * (phi[d.p(NG + i, NG - 1 + f)] + phi[d.p(NG + i, NG + f)]);
    for i in 0..ni {
        for j in 0..nj {
            let (a, b) = (fi(i + 1, j), fi(i, j));
            let (c, e) = (fj(i, j + 1), fj(i, j));
            let ar = g.area[d.c(i, j)];
            let gx = (a * g.six[d.fi(i + 1, j)] - b * g.six[d.fi(i, j)]
                + c * g.sjx[d.fj(i, j + 1)]
                - e * g.sjx[d.fj(i, j)])
                / ar;
            let gy = (a * g.siy[d.fi(i + 1, j)] - b * g.siy[d.fi(i, j)]
                + c * g.sjy[d.fj(i, j + 1)]
                - e * g.sjy[d.fj(i, j)])
                / ar;
            gxp[d.p(NG + i, NG + j)] = gx;
            gyp[d.p(NG + i, NG + j)] = gy;
        }
    }
    for j in 0..nj {
        for (to, from) in [(NG - 1, NG), (NG + ni, NG + ni - 1)] {
            gxp[d.p(to, NG + j)] = gxp[d.p(from, NG + j)];
            gyp[d.p(to, NG + j)] = gyp[d.p(from, NG + j)];
        }
    }
    for i in 0..ni {
        for (to, from) in [(NG - 1, NG), (NG + nj, NG + nj - 1)] {
            gxp[d.p(NG + i, to)] = gxp[d.p(NG + i, from)];
            gyp[d.p(NG + i, to)] = gyp[d.p(NG + i, from)];
        }
    }
    (gxp, gyp)
}

struct Grads {
    u: (Vec<f64>, Vec<f64>),
    v: (Vec<f64>, Vec<f64>),
    t: (Vec<f64>, Vec<f64>),
}

/// The viscous flux through one face between padded cells l and r (`flow2d._viscous`).
#[inline]
#[allow(clippy::too_many_arguments)]
fn viscous(
    g: &Geom,
    gr: &Grads,
    uu: &[f64],
    vv: &[f64],
    tt: &[f64],
    l: usize,
    r: usize,
    sx: f64,
    sy: f64,
) -> [f64; 4] {
    let dx = g.xcp[r] - g.xcp[l];
    let dy = g.ycp[r] - g.ycp[l];
    let dd = (dx * dx + dy * dy).sqrt();
    let ex = dx / dd;
    let ey = dy / dd;
    let fg = |phi: &[f64], gp: &(Vec<f64>, Vec<f64>)| {
        let ax = 0.5 * (gp.0[l] + gp.0[r]);
        let ay = 0.5 * (gp.1[l] + gp.1[r]);
        let corr = (phi[r] - phi[l]) / dd - (ax * ex + ay * ey);
        (ax + corr * ex, ay + corr * ey)
    };
    let (ux, uy) = fg(uu, &gr.u);
    let (vx, vy) = fg(vv, &gr.v);
    let (tx, ty) = fg(tt, &gr.t);
    let uf = 0.5 * (uu[l] + uu[r]);
    let vf = 0.5 * (vv[l] + vv[r]);
    let div = ux + vy;
    let txx = MU * (2.0 * ux - (2.0 / 3.0) * div);
    let tyy = MU * (2.0 * vy - (2.0 / 3.0) * div);
    let txy = MU * (uy + vx);
    let fx = txx * sx + txy * sy;
    let fy = txy * sx + tyy * sy;
    let fe = uf * fx + vf * fy + K_TH * (tx * sx + ty * sy);
    [0.0, fx, fy, fe]
}

struct Work {
    w: [Vec<f64>; 4],
    fi: [Vec<f64>; 4],
    fj: [Vec<f64>; 4],
    res: [Vec<f64>; 4],
}

/// The residual (`flow2d.residual`): fills `wk.res` and the faces' fluxes `wk.fi`, `wk.fj`.
#[allow(clippy::too_many_arguments)]
fn residual(
    d: &Dims,
    m: &Mesh,
    g: &Geom,
    u: &[Vec<f64>; 4],
    drive: Drive,
    wv: &WallV,
    sgi: &[f64],
    sgj: &[f64],
    jin: Option<&Jin>,
    wk: &mut Work,
) {
    let (ni, nj) = (d.ni, d.nj);
    let n_p = d.padded_len();
    for k in 0..4 {
        wk.w[k].iter_mut().for_each(|x| *x = 0.0);
    }
    for i in 0..ni {
        for j in 0..nj {
            let c = d.c(i, j);
            let pr = prim(u[0][c], u[1][c], u[2][c], u[3][c]);
            let pp = d.p(NG + i, NG + j);
            for (wk_, &x) in wk.w.iter_mut().zip(pr.iter()) {
                wk_[pp] = x;
            }
        }
    }
    for idx in 0..n_p {
        if wk.w[0][idx] == 0.0 {
            wk.w[0][idx] = 1.0;
        }
        if wk.w[3][idx] == 0.0 {
            wk.w[3][idx] = P_ATM;
        }
    }
    fill_ghosts(d, m, g, &mut wk.w, drive, wv, jin);
    let w = &wk.w;
    let cell = |pp: usize| [w[0][pp], w[1][pp], w[2][pp], w[3][pp]];
    let slope =
        |a: usize, b: usize, c: usize, k: usize| vanleer(w[k][b] - w[k][a], w[k][c] - w[k][b]);
    let first_i = |f: usize, j: usize| {
        let t = if f == 0 {
            m.west[j]
        } else if f == ni {
            m.east[j]
        } else {
            255
        };
        t == WALL || t == SYM
    };
    let first_j = |i: usize, f: usize| {
        let t = if f == 0 {
            m.south[i]
        } else if f == nj {
            m.north[i]
        } else {
            255
        };
        t == WALL || t == SYM
    };
    // temperatures and gradients for the viscous fluxes
    let tt: Vec<f64> = (0..n_p).map(|q| w[3][q] / (R_GAS * w[0][q])).collect();
    let grads = Grads {
        u: cell_grads(d, g, &w[1]),
        v: cell_grads(d, g, &w[2]),
        t: cell_grads(d, g, &tt),
    };
    // i-faces
    for f in 0..=ni {
        for j in 0..nj {
            let a = d.p(NG + f - 2, NG + j);
            let l = d.p(NG + f - 1, NG + j);
            let r = d.p(NG + f, NG + j);
            let b = d.p(NG + f + 1, NG + j);
            let (mut wl, mut wr) = if first_i(f, j) {
                (cell(l), cell(r))
            } else {
                let mut wl = [0.0; 4];
                let mut wr = [0.0; 4];
                for k in 0..4 {
                    wl[k] = w[k][l] + 0.5 * slope(a, l, r, k);
                    wr[k] = w[k][r] - 0.5 * slope(l, r, b, k);
                }
                (wl, wr)
            };
            if wl[0] <= 0.0 || wl[3] <= 0.0 || wr[0] <= 0.0 || wr[3] <= 0.0 {
                wl = cell(l);
                wr = cell(r);
            }
            let q = d.fi(f, j);
            let h = hllc(wl, wr, g.six[q], g.siy[q], sgi[q]);
            let vf = viscous(g, &grads, &w[1], &w[2], &tt, l, r, g.six[q], g.siy[q]);
            for k in 0..4 {
                wk.fi[k][q] = h[k] - vf[k];
            }
        }
    }
    // j-faces
    for i in 0..ni {
        for f in 0..=nj {
            let a = d.p(NG + i, NG + f - 2);
            let l = d.p(NG + i, NG + f - 1);
            let r = d.p(NG + i, NG + f);
            let b = d.p(NG + i, NG + f + 1);
            let (mut wl, mut wr) = if first_j(i, f) {
                (cell(l), cell(r))
            } else {
                let mut wl = [0.0; 4];
                let mut wr = [0.0; 4];
                for k in 0..4 {
                    wl[k] = w[k][l] + 0.5 * slope(a, l, r, k);
                    wr[k] = w[k][r] - 0.5 * slope(l, r, b, k);
                }
                (wl, wr)
            };
            if wl[0] <= 0.0 || wl[3] <= 0.0 || wr[0] <= 0.0 || wr[3] <= 0.0 {
                wl = cell(l);
                wr = cell(r);
            }
            let q = d.fj(i, f);
            let h = hllc(wl, wr, g.sjx[q], g.sjy[q], sgj[q]);
            let vf = viscous(g, &grads, &w[1], &w[2], &tt, l, r, g.sjx[q], g.sjy[q]);
            for k in 0..4 {
                wk.fj[k][q] = h[k] - vf[k];
            }
        }
    }
    for i in 0..ni {
        for j in 0..nj {
            let c = d.c(i, j);
            for k in 0..4 {
                wk.res[k][c] = wk.fi[k][d.fi(i + 1, j)] - wk.fi[k][d.fi(i, j)]
                    + wk.fj[k][d.fj(i, j + 1)]
                    - wk.fj[k][d.fj(i, j)];
            }
        }
    }
}

fn stable_dt(d: &Dims, u: &[Vec<f64>; 4], g: &Geom, cfl: f64) -> f64 {
    let (ni, nj) = (d.ni, d.nj);
    let mut best = f64::INFINITY;
    let kv = (4.0f64 / 3.0).max(GAMMA / PR);
    for i in 0..ni {
        for j in 0..nj {
            let c = d.c(i, j);
            let [rho, vx, vy, p] = prim(u[0][c], u[1][c], u[2][c], u[3][c]);
            let cs = (GAMMA * p / rho).sqrt();
            let sxi = 0.5 * (g.six[d.fi(i + 1, j)] + g.six[d.fi(i, j)]);
            let syi = 0.5 * (g.siy[d.fi(i + 1, j)] + g.siy[d.fi(i, j)]);
            let sxj = 0.5 * (g.sjx[d.fj(i, j + 1)] + g.sjx[d.fj(i, j)]);
            let syj = 0.5 * (g.sjy[d.fj(i, j + 1)] + g.sjy[d.fj(i, j)]);
            let li = (vx * sxi + vy * syi).abs() + cs * (sxi * sxi + syi * syi).sqrt();
            let lj = (vx * sxj + vy * syj).abs() + cs * (sxj * sxj + syj * syj).sqrt();
            let nu = kv * MU / rho;
            let lv = 2.0 * nu * (sxi * sxi + syi * syi + sxj * sxj + syj * syj) / g.area[c];
            let x = g.area[c] / (li + lj + lv);
            if x < best {
                best = x;
            }
        }
    }
    cfl * best
}

fn vertices(m: &Mesh, h: f64) -> (Vec<f64>, Vec<f64>) {
    let x = m.x0.iter().zip(&m.qx).map(|(a, b)| a + h * b).collect();
    let y = m.y0.iter().zip(&m.qy).map(|(a, b)| a + h * b).collect();
    (x, y)
}

/// Runs to `cfg.t_end` from `u0` (4 x ni x nj conserved; empty: at rest at the outlet's
/// pressure and the inlet's temperature... as the reference: `uniform(mesh, p=p_out)` at T_ATM).
pub fn run(m: &Mesh, s: &Schedule, cfg: &RunConfig, u0: &[f64]) -> RunOutput {
    let d = Dims {
        ni: m.ni,
        nj: m.nj,
        pj: m.nj + 2 * NG,
    };
    let nc = d.ni * d.nj;
    let mut u: [Vec<f64>; 4] = [vec![0.0; nc], vec![0.0; nc], vec![0.0; nc], vec![0.0; nc]];
    if u0.len() == 4 * nc {
        for k in 0..4 {
            u[k].copy_from_slice(&u0[k * nc..(k + 1) * nc]);
        }
    } else {
        let p = sched_drive(s, 0.0).p_out;
        let rho = p / (R_GAS * T_ATM);
        u[0].iter_mut().for_each(|x| *x = rho);
        u[3].iter_mut()
            .for_each(|x| *x = p / (GAMMA - 1.0) + 0.5 * rho * (0.0 * 0.0 + 0.0 * 0.0));
    }
    let n_p = d.padded_len();
    let mk = |n: usize| [vec![0.0; n], vec![0.0; n], vec![0.0; n], vec![0.0; n]];
    let mut wk = Work {
        w: mk(n_p),
        fi: mk((d.ni + 1) * d.nj),
        fj: mk(d.ni * (d.nj + 1)),
        res: mk(nc),
    };
    let mut out = RunOutput {
        t: vec![],
        h: vec![],
        mdot: vec![],
        p0: vec![],
        p_out: vec![],
        u: vec![],
        steps: 0,
        t_end: 0.0,
        error: None,
    };
    let relax = (cfg.relax_in, cfg.relax_out);
    let mut jin = {
        let (xv, yv) = vertices(m, sched_h(s, 0.0));
        let g0 = geometry(&d, &xv, &yv);
        init_jin(
            &d,
            m,
            &g0,
            &u,
            sched_drive(s, 0.0),
            relax,
            u0.len() != 4 * nc,
        )
    };
    let every = cfg.every.max(1);
    let mut t = 0.0f64;
    let mut n: u64 = 0;
    let mut u1: [Vec<f64>; 4] = mk(nc);
    while t < cfg.t_end - 1e-15 && cfg.max_steps.is_none_or(|ms| n < ms) {
        let h_t = sched_h(s, t);
        let mut dt = match cfg.dt_fixed {
            Some(x) => x,
            None => {
                let (xv, yv) = vertices(m, h_t);
                let g = geometry(&d, &xv, &yv);
                stable_dt(&d, &u, &g, cfg.cfl)
            }
        };
        dt = dt.min(cfg.t_end - t);
        // the step (flow2d.step)
        let h_o = sched_h(s, t);
        let drive = sched_drive(s, t + 0.5 * dt);
        let h_n = sched_h(s, t + dt);
        let (xo, yo) = vertices(m, h_o);
        let (xn, yn) = vertices(m, h_n);
        let xm: Vec<f64> = xo.iter().zip(&xn).map(|(a, b)| 0.5 * (a + b)).collect();
        let ym: Vec<f64> = yo.iter().zip(&yn).map(|(a, b)| 0.5 * (a + b)).collect();
        let gm = geometry(&d, &xm, &ym);
        let (a_o, a_n) = if h_o != h_n {
            (geometry(&d, &xo, &yo).area, geometry(&d, &xn, &yn).area)
        } else {
            (gm.area.clone(), gm.area.clone())
        };
        let (wi, wj) = swept(&d, &xo, &yo, &xn, &yn);
        let sgi: Vec<f64> = (0..wi.len())
            .map(|q| wi[q] / dt / (gm.six[q] * gm.six[q] + gm.siy[q] * gm.siy[q]).sqrt())
            .collect();
        let sgj: Vec<f64> = (0..wj.len())
            .map(|q| wj[q] / dt / (gm.sjx[q] * gm.sjx[q] + gm.sjy[q] * gm.sjy[q]).sqrt())
            .collect();
        let wv = wall_velocities(&d, &xo, &yo, &xn, &yn, dt);
        if let Some(j) = jin.as_mut() {
            relax_jin(&d, m, &gm, &u, drive, dt, relax, j);
        }
        residual(
            &d,
            m,
            &gm,
            &u,
            drive,
            &wv,
            &sgi,
            &sgj,
            jin.as_ref(),
            &mut wk,
        );
        for k in 0..4 {
            for c in 0..nc {
                u1[k][c] = (a_o[c] * u[k][c] - dt * wk.res[k][c]) / a_n[c];
            }
        }
        residual(
            &d,
            m,
            &gm,
            &u1,
            drive,
            &wv,
            &sgi,
            &sgj,
            jin.as_ref(),
            &mut wk,
        );
        for k in 0..4 {
            for c in 0..nc {
                u[k][c] = 0.5 * (a_o[c] * u[k][c] + a_n[c] * u1[k][c] - dt * wk.res[k][c]) / a_n[c];
            }
        }
        n += 1;
        if n.is_multiple_of(every as u64) {
            out.t.push(t + dt);
            out.h.push(sched_h(s, t + dt));
            for &pi in &cfg.probe_i {
                let mut acc = 0.0;
                for j in 0..d.nj {
                    acc += 0.5 * wk.fi[0][d.fi(pi, j)];
                }
                out.mdot.push(2.0 * acc);
            }
            let dd = sched_drive(s, t + dt);
            out.p0.push(dd.p0);
            out.p_out.push(dd.p_out);
        }
        t += dt;
        if u.iter().any(|a| a.iter().any(|x| !x.is_finite())) {
            out.error = Some(format!(
                "flow2d: non-finite state at t = {t:.3e} s, step {n}"
            ));
            break;
        }
    }
    out.steps = n;
    out.t_end = t;
    out.u = u.concat();
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    fn channel(ni: usize, nj: usize, h: f64, len: f64) -> Mesh {
        let mut x0 = vec![0.0; (ni + 1) * (nj + 1)];
        let mut qy = vec![0.0; (ni + 1) * (nj + 1)];
        for i in 0..=ni {
            for j in 0..=nj {
                let k = i * (nj + 1) + j;
                x0[k] = len * i as f64 / ni as f64;
                qy[k] = -(1.0 - j as f64 / nj as f64) / 2.0;
            }
        }
        let _ = h;
        Mesh {
            ni,
            nj,
            y0: vec![0.0; x0.len()],
            qx: vec![0.0; x0.len()],
            x0,
            qy,
            south: vec![WALL; ni],
            north: vec![SYM; ni],
            west: vec![OUTLET; nj],
            east: vec![OUTLET; nj],
        }
    }

    /// At rest at one pressure with every boundary agreeing (open at both ends), nothing moves.
    #[test]
    fn rest_stays_at_rest() {
        let m = channel(8, 5, 50e-6, 0.5e-3);
        m.check().unwrap();
        let s = Schedule {
            t: vec![0.0, 1.0],
            h: vec![50e-6; 2],
            p0: vec![P_ATM; 2],
            t0: vec![T_ATM; 2],
            p_out: vec![P_ATM; 2],
        };
        let cfg = RunConfig {
            t_end: 1e-6,
            cfl: 0.5,
            dt_fixed: None,
            max_steps: Some(50),
            probe_i: vec![0, 8],
            every: 10,
            relax_in: 0.0,
            relax_out: 0.0,
        };
        let o = run(&m, &s, &cfg, &[]);
        assert!(o.error.is_none());
        let nc = 40;
        let rho0 = P_ATM / (R_GAS * T_ATM);
        for c in 0..nc {
            assert!((o.u[c] / rho0 - 1.0).abs() < 1e-12);
            assert!(o.u[nc + c].abs() < 1e-9);
        }
    }

    #[test]
    fn interp_matches_numpy_rules() {
        let xp = [0.0, 1.0, 3.0];
        let fp = [1.0, 3.0, -1.0];
        assert_eq!(interp(-1.0, &xp, &fp), 1.0);
        assert_eq!(interp(5.0, &xp, &fp), -1.0);
        assert_eq!(interp(0.5, &xp, &fp), 2.0);
        assert_eq!(interp(2.0, &xp, &fp), 1.0);
    }
}
