//! The big room's traced field at the microphones: the port of the loop of
//! `tutti.rooms.shoebox._traced_tail` under "traced tail at the mics", which stays the
//! reference (its docstring and `tutti.rooms.field`'s have the physics).
//!
//! For one engine source and one group of microphones (a sphere the rays were counted at):
//! each plane wave is white noise, shaped in time by its own envelope per octave band (the
//! traced energy density on the rays' time bins, read on the samples at the wave's lead at
//! the sphere), the bands crossed over in frequency by their weights; each microphone sums
//! the waves through its entries (its pattern toward each wave) and the wave's phase at its
//! place, and the sum goes back to time.
//!
//! **The noise is the caller's** (numpy's draw, passed in), so the result is the
//! reference's up to the arithmetic: another FFT and another order of sums, round-off.
//!
//! The engine's own diffuse tail (`tutti.rooms.shoebox.responses`' "diffuse tail" and "tail at
//! the mics", the room without a traced field) is the same sum with one envelope per band for
//! every wave, given on the samples ([`Tail::envelope`]): the same kernel runs it.
//!
//! The reference works on whole arrays (every wave's 2^18 samples at once, nine times); here
//! a wave is finished before the next is begun, in buffers that stay in a core's cache, and
//! the waves are split over the cores. The split is in fixed blocks of [`BLOCK`] waves, summed
//! in their order, so the result is the same on any number of threads. Two bands share one
//! complex transform (one in the real part, one in the imaginary), and so do a microphone's
//! two entries on the way back.

use rustfft::num_complex::Complex64;
use rustfft::{Fft, FftPlanner};
use std::sync::Arc;
use std::sync::Mutex;
use std::sync::atomic::{AtomicUsize, Ordering};

/// Plane waves summed together before the blocks are (fixed: the sums' order, and so the
/// result's last bits, must not depend on the machine's cores).
pub const BLOCK: usize = 4;

/// A microphone's view of the plane waves.
pub struct MicView<'a> {
    /// Its front and rear entries toward each wave on its table's coarse grid (waves x grid).
    pub front: &'a [Complex64],
    pub rear: &'a [Complex64],
    /// The coarse grid onto the transform's bins: per bin the grid point under it and the
    /// share of the next.
    pub idx: &'a [u32],
    pub w: &'a [f64],
    /// Each wave's lead at the microphone against the room's centre, seconds.
    pub lead_s: &'a [f64],
}

/// One source's field at one group of microphones (the module's doc).
pub struct Tail<'a> {
    /// White noise per plane wave (waves x n_fft).
    pub white: &'a [f64],
    pub n_fft: usize,
    /// The traced energy density (waves x bands x nt) on time bins of `bin_s`.
    pub density: &'a [f64],
    pub bands: usize,
    pub nt: usize,
    pub bin_s: f64,
    /// Each wave's lead at the group's sphere against the room's centre, seconds.
    pub lead_s: &'a [f64],
    pub fs: f64,
    /// The transform's bin spacing, Hz.
    pub bin_hz: f64,
    /// An envelope's square per unit of density (4 pi c / fs).
    pub scale: f64,
    /// The bands' weights on the bins (bands x bins).
    pub band_weights: &'a [f64],
    /// Each wave's lead at the source's own offset from its field's place (empty: none).
    pub offsets_s: &'a [f64],
    pub mics: Vec<MicView<'a>>,
    /// The samples kept of each microphone's sum.
    pub n_out: usize,
    /// The engine's own diffuse tail: each band's envelope on the samples (bands x n_fft),
    /// the same for every wave. With it `density`, `nt`, `bin_s`, `lead_s` and `scale` are
    /// not read. Empty: the traced density.
    pub envelope: &'a [f64],
}

impl Tail<'_> {
    fn waves(&self) -> usize {
        self.white.len() / self.n_fft.max(1)
    }

    fn bins(&self) -> usize {
        self.n_fft / 2 + 1
    }

    pub fn check(&self) -> Result<(), String> {
        let (d, n, bins) = (self.waves(), self.n_fft, self.bins());
        if n < 4 || !n.is_power_of_two() {
            return Err("n_fft: a power of two".into());
        }
        if d == 0 || self.white.len() != d * n {
            return Err("white: waves x n_fft".into());
        }
        if self.bands == 0 {
            return Err("no bands".into());
        }
        if !self.envelope.is_empty() {
            if self.envelope.len() != self.bands * n {
                return Err("envelope: bands x n_fft".into());
            }
        } else if self.lead_s.len() != d
            || self.nt < 2
            || self.density.len() != d * self.bands * self.nt
        {
            return Err("density: waves x bands x nt (nt >= 2), a lead per wave".into());
        }
        if self.band_weights.len() != self.bands * bins {
            return Err("band_weights: bands x bins".into());
        }
        if !self.offsets_s.is_empty() && self.offsets_s.len() != d {
            return Err("offsets_s: one per wave".into());
        }
        if self.n_out > n {
            return Err("n_out: at most n_fft".into());
        }
        for m in &self.mics {
            if m.front.len() != m.rear.len() || m.front.len() % d != 0 || m.front.len() < 2 * d {
                return Err("a microphone's entries: waves x grid, both".into());
            }
            let grid = m.front.len() / d;
            if m.idx.len() != bins || m.w.len() != bins || m.lead_s.len() != d {
                return Err("a microphone's idx and w per bin, its lead per wave".into());
            }
            if m.idx.iter().any(|j| *j as usize + 1 >= grid) {
                return Err("a microphone's idx: under the grid's last point".into());
            }
        }
        Ok(())
    }

    /// The samples the envelopes reach (`field.at_samples`: the bins' span and the largest
    /// lead, and no further).
    fn last(&self) -> usize {
        let lead = self
            .lead_s
            .iter()
            .cloned()
            .fold(f64::NEG_INFINITY, f64::max);
        let end = ((self.nt as f64 * self.bin_s + lead) * self.fs).ceil() + 1.0;
        (end.max(0.0) as usize).min(self.n_fft)
    }

    /// A wave's noise under one band's envelope, sample by sample: the density read linearly
    /// between the bins' centres at the sample's time less the wave's lead (nothing before
    /// the first centre or after the last bin's end), its square root times the noise.
    fn shaped(&self, wave: usize, band: usize, xp: &[f64], mut put: impl FnMut(usize, f64)) {
        let (n, nt) = (self.n_fft, self.nt);
        let white = &self.white[wave * n..(wave + 1) * n];
        if !self.envelope.is_empty() {
            // the diffuse tail: the band's envelope as given, sample by sample
            let env = &self.envelope[band * n..(band + 1) * n];
            for (s, (x, e)) in white.iter().zip(env).enumerate() {
                if *e != 0.0 {
                    put(s, x * e);
                }
            }
            return;
        }
        let row = &self.density[(wave * self.bands + band) * nt..][..nt];
        let lead = self.lead_s[wave];
        let end = nt as f64 * self.bin_s;
        let last = self.last();
        let time = |s: usize| s as f64 / self.fs - lead;
        // the samples' times only grow: before the first centre nothing, then a time bin
        // after another (its slope found once), then the last bin's value to its end
        let mut s = 0;
        while s < last && time(s) < xp[0] {
            s += 1;
        }
        let mut j = 0;
        while s < last {
            let ti = time(s);
            if ti > end {
                break;
            }
            if ti >= xp[nt - 1] {
                put(s, white[s] * (self.scale * row[nt - 1]).sqrt());
                s += 1;
                continue;
            }
            while xp[j + 1] <= ti {
                j += 1;
            }
            let slope = (row[j + 1] - row[j]) / (xp[j + 1] - xp[j]);
            let (x0, x1, r0) = (xp[j], xp[j + 1], row[j]);
            while s < last {
                let ti = time(s);
                if ti >= x1 {
                    break;
                }
                put(s, white[s] * (self.scale * (slope * (ti - x0) + r0)).sqrt());
                s += 1;
            }
        }
    }

    /// A block of waves through every microphone: per microphone its front and its rear
    /// sum over the block's waves (microphones x 2 x bins).
    fn block(
        &self,
        first: usize,
        plan: &Arc<dyn Fft<f64>>,
        spans: &[(usize, usize)],
        own: &mut Buffers,
        mut part: Vec<Complex64>,
    ) -> Vec<Complex64> {
        let (n, bins, nb) = (self.n_fft, self.bins(), self.bands);
        let zero = Complex64::new(0.0, 0.0);
        let Buffers {
            xp,
            buf,
            scratch,
            acc,
        } = own;
        part.clear();
        part.resize(self.mics.len() * 2 * bins, zero);
        for i in first..(first + BLOCK).min(self.waves()) {
            acc.fill(zero);
            let mut b = 0;
            while b < nb {
                // two bands in one transform: x1 + j x2, parted by the spectrum's symmetry
                let two = b + 1 < nb;
                buf.fill(zero);
                self.shaped(i, b, xp, |s, v| buf[s].re = v);
                if two {
                    self.shaped(i, b + 1, xp, |s, v| buf[s].im = v);
                }
                plan.process_with_scratch(buf, scratch);
                let w1 = &self.band_weights[b * bins..(b + 1) * bins];
                let (lo, hi) = spans[b];
                for f in lo..hi {
                    let (z, zc) = (buf[f], buf[(n - f) & (n - 1)].conj());
                    acc[f] += (z + zc) * (0.5 * w1[f]);
                }
                if two {
                    let w2 = &self.band_weights[(b + 1) * bins..(b + 2) * bins];
                    let (lo, hi) = spans[b + 1];
                    for f in lo..hi {
                        let d = buf[f] - buf[(n - f) & (n - 1)].conj();
                        acc[f] += Complex64::new(d.im, -d.re) * (0.5 * w2[f]);
                    }
                }
                b += 2;
            }
            if !self.offsets_s.is_empty() && self.offsets_s[i] != 0.0 {
                let lead = self.offsets_s[i];
                for (f, a) in acc.iter_mut().enumerate() {
                    let th = 2.0 * std::f64::consts::PI * (f as f64 * self.bin_hz) * lead;
                    *a *= Complex64::new(th.cos(), th.sin());
                }
            }
            for (m, mic) in self.mics.iter().enumerate() {
                let grid = mic.front.len() / self.waves();
                let (fr, re) = (
                    &mic.front[i * grid..][..grid],
                    &mic.rear[i * grid..][..grid],
                );
                // the wave's phase at the microphone, bin after bin: powers of one step
                let th = 2.0 * std::f64::consts::PI * self.bin_hz * mic.lead_s[i];
                let step = Complex64::new(th.cos(), th.sin());
                let mut ph = Complex64::new(1.0, 0.0);
                let (pf, pr) = part[m * 2 * bins..(m + 1) * 2 * bins].split_at_mut(bins);
                for f in 0..bins {
                    if f > 0 {
                        ph *= step;
                    }
                    let (j, w) = (mic.idx[f] as usize, mic.w[f]);
                    pf[f] += (fr[j] * (1.0 - w) + fr[j + 1] * w) * ph * acc[f];
                    pr[f] += (re[j] * (1.0 - w) + re[j + 1] * w) * ph * acc[f];
                }
            }
        }
        part
    }
}

/// A worker's own buffers, made once (a fresh 4 MB buffer per block costs its pages again):
/// the time bins' centres, a transform's samples and scratch, a wave's spectrum.
struct Buffers {
    xp: Vec<f64>,
    buf: Vec<Complex64>,
    scratch: Vec<Complex64>,
    acc: Vec<Complex64>,
}

/// The microphones' sums in time: (microphones x 2 entries (front, rear) x `n_out`), flat.
/// `threads`: the cores the waves are split over (the result is the same for any).
pub fn tail(t: &Tail, threads: usize) -> Result<Vec<f64>, String> {
    t.check()?;
    let (n, bins, nb) = (t.n_fft, t.bins(), t.bands);
    let mut planner = FftPlanner::<f64>::new();
    let forward = planner.plan_fft_forward(n);
    // the bins each band's weights reach
    let spans: Vec<(usize, usize)> = (0..nb)
        .map(|b| {
            let w = &t.band_weights[b * bins..(b + 1) * bins];
            match w.iter().position(|x| *x != 0.0) {
                Some(lo) => (lo, w.iter().rposition(|x| *x != 0.0).unwrap() + 1),
                None => (0, 0),
            }
        })
        .collect();
    let n_blocks = t.waves().div_ceil(BLOCK);
    let next = AtomicUsize::new(0);
    let zero = Complex64::new(0.0, 0.0);
    // the blocks' sums merged in the blocks' order as they come in (a block waits only for
    // those before it, so few are held at a time)
    struct Merge {
        merged: usize,
        waiting: Vec<Option<Vec<Complex64>>>,
        sum: Vec<Complex64>,
        /// merged blocks' buffers, for the blocks to come
        spare: Vec<Vec<Complex64>>,
    }
    let merge = Mutex::new(Merge {
        merged: 0,
        waiting: vec![None; n_blocks],
        sum: vec![zero; t.mics.len() * 2 * bins],
        spare: vec![],
    });
    let work = || {
        let mut own = Buffers {
            xp: (0..t.nt).map(|j| (j as f64 + 0.5) * t.bin_s).collect(),
            buf: vec![zero; n],
            scratch: vec![zero; forward.get_inplace_scratch_len()],
            acc: vec![zero; bins],
        };
        loop {
            let k = next.fetch_add(1, Ordering::Relaxed);
            if k >= n_blocks {
                break;
            }
            let spare = merge
                .lock()
                .unwrap_or_else(|e| e.into_inner())
                .spare
                .pop()
                .unwrap_or_default();
            let part = t.block(k * BLOCK, &forward, &spans, &mut own, spare);
            let mut guard = merge.lock().unwrap_or_else(|e| e.into_inner());
            let m = &mut *guard;
            m.waiting[k] = Some(part);
            while m.merged < n_blocks {
                let Some(part) = m.waiting[m.merged].take() else {
                    break;
                };
                for (s, p) in m.sum.iter_mut().zip(&part) {
                    *s += *p;
                }
                m.spare.push(part);
                m.merged += 1;
            }
        }
    };
    let threads = threads.clamp(1, n_blocks);
    if threads == 1 {
        work();
    } else {
        std::thread::scope(|sc| {
            for _ in 0..threads {
                sc.spawn(work);
            }
        });
    }
    let merge = merge.into_inner().unwrap_or_else(|e| e.into_inner());
    if merge.merged != n_blocks {
        return Err("a block of plane waves was not computed".into());
    }
    let sum = merge.sum;
    // back to time: a real signal's spectrum mirrored, the front in the real part and the
    // rear in the imaginary one of a single inverse transform
    let inverse = planner.plan_fft_inverse(n);
    let mut scratch = vec![zero; inverse.get_inplace_scratch_len()];
    let mut buf = vec![zero; n];
    let mut out = vec![0.0; t.mics.len() * 2 * t.n_out];
    for m in 0..t.mics.len() {
        let (sf, sr) = sum[m * 2 * bins..(m + 1) * 2 * bins].split_at(bins);
        let both = |a: Complex64, b: Complex64| Complex64::new(a.re - b.im, a.im + b.re);
        buf[0] = Complex64::new(sf[0].re, sr[0].re);
        buf[n / 2] = Complex64::new(sf[n / 2].re, sr[n / 2].re);
        for f in 1..n / 2 {
            buf[f] = both(sf[f], sr[f]);
            buf[n - f] = both(sf[f].conj(), sr[f].conj());
        }
        inverse.process_with_scratch(&mut buf, &mut scratch);
        let (front, rear) = out[m * 2 * t.n_out..(m + 1) * 2 * t.n_out].split_at_mut(t.n_out);
        for s in 0..t.n_out {
            front[s] = buf[s].re / n as f64;
            rear[s] = buf[s].im / n as f64;
        }
    }
    Ok(out)
}

/// Python (feature "python"): `roomsim.field_tail`. Arrays come in flat and go out flat.
#[cfg(feature = "python")]
pub mod python {
    use super::{MicView, Tail};
    use numpy::{Complex64, IntoPyArray, PyReadonlyArray1};
    use pyo3::exceptions::PyValueError;
    use pyo3::prelude::*;

    /// `tail.rs`'s `tail` for one source at one group of microphones. white: waves x n_fft;
    /// density: waves x bands x nt; lead_s: waves; band_weights: bands x bins; offsets_s:
    /// waves or None; per microphone (lists of one length) front and rear: waves x grid
    /// (complex), idx (uint32) and w: bins, mic_lead_s: waves. Returns microphones x 2 x
    /// n_out, flat.
    #[pyfunction]
    #[pyo3(signature = (white, n_fft, density, bands, nt, bin_s, lead_s, fs, bin_hz, scale,
                        band_weights, offsets_s, front, rear, idx, w, mic_lead_s, n_out,
                        threads=None))]
    #[allow(clippy::too_many_arguments)]
    fn field_tail<'py>(
        py: Python<'py>,
        white: PyReadonlyArray1<f64>,
        n_fft: usize,
        density: PyReadonlyArray1<f64>,
        bands: usize,
        nt: usize,
        bin_s: f64,
        lead_s: PyReadonlyArray1<f64>,
        fs: f64,
        bin_hz: f64,
        scale: f64,
        band_weights: PyReadonlyArray1<f64>,
        offsets_s: Option<PyReadonlyArray1<f64>>,
        front: Vec<PyReadonlyArray1<Complex64>>,
        rear: Vec<PyReadonlyArray1<Complex64>>,
        idx: Vec<PyReadonlyArray1<u32>>,
        w: Vec<PyReadonlyArray1<f64>>,
        mic_lead_s: Vec<PyReadonlyArray1<f64>>,
        n_out: usize,
        threads: Option<usize>,
    ) -> PyResult<Bound<'py, PyAny>> {
        let shape = Shape {
            density: density.as_slice()?,
            nt,
            bin_s,
            lead_s: lead_s.as_slice()?,
            fs,
            scale,
            envelope: &[],
        };
        run(
            py,
            white,
            n_fft,
            bands,
            bin_hz,
            band_weights,
            offsets_s,
            front,
            rear,
            idx,
            w,
            mic_lead_s,
            n_out,
            threads,
            shape,
        )
    }

    /// `tail.rs`'s `tail` for the engine's own diffuse tail, one source at every microphone.
    /// envelope: bands x n_fft (each band's envelope on the samples, the same for every
    /// wave); the rest as [`field_tail`]'s.
    #[pyfunction]
    #[pyo3(signature = (white, n_fft, envelope, bands, bin_hz, band_weights, offsets_s, front,
                        rear, idx, w, mic_lead_s, n_out, threads=None))]
    #[allow(clippy::too_many_arguments)]
    fn diffuse_tail<'py>(
        py: Python<'py>,
        white: PyReadonlyArray1<f64>,
        n_fft: usize,
        envelope: PyReadonlyArray1<f64>,
        bands: usize,
        bin_hz: f64,
        band_weights: PyReadonlyArray1<f64>,
        offsets_s: Option<PyReadonlyArray1<f64>>,
        front: Vec<PyReadonlyArray1<Complex64>>,
        rear: Vec<PyReadonlyArray1<Complex64>>,
        idx: Vec<PyReadonlyArray1<u32>>,
        w: Vec<PyReadonlyArray1<f64>>,
        mic_lead_s: Vec<PyReadonlyArray1<f64>>,
        n_out: usize,
        threads: Option<usize>,
    ) -> PyResult<Bound<'py, PyAny>> {
        let envelope = envelope.as_slice()?;
        if envelope.is_empty() {
            return Err(PyValueError::new_err("envelope: bands x n_fft"));
        }
        let shape = Shape {
            density: &[],
            nt: 0,
            bin_s: 0.0,
            lead_s: &[],
            fs: 0.0,
            scale: 0.0,
            envelope,
        };
        run(
            py,
            white,
            n_fft,
            bands,
            bin_hz,
            band_weights,
            offsets_s,
            front,
            rear,
            idx,
            w,
            mic_lead_s,
            n_out,
            threads,
            shape,
        )
    }

    /// What shapes the noise in time: the traced density, or the diffuse tail's envelopes.
    struct Shape<'a> {
        density: &'a [f64],
        nt: usize,
        bin_s: f64,
        lead_s: &'a [f64],
        fs: f64,
        scale: f64,
        envelope: &'a [f64],
    }

    #[allow(clippy::too_many_arguments)]
    fn run<'py>(
        py: Python<'py>,
        white: PyReadonlyArray1<f64>,
        n_fft: usize,
        bands: usize,
        bin_hz: f64,
        band_weights: PyReadonlyArray1<f64>,
        offsets_s: Option<PyReadonlyArray1<f64>>,
        front: Vec<PyReadonlyArray1<Complex64>>,
        rear: Vec<PyReadonlyArray1<Complex64>>,
        idx: Vec<PyReadonlyArray1<u32>>,
        w: Vec<PyReadonlyArray1<f64>>,
        mic_lead_s: Vec<PyReadonlyArray1<f64>>,
        n_out: usize,
        threads: Option<usize>,
        shape: Shape,
    ) -> PyResult<Bound<'py, PyAny>> {
        let nm = front.len();
        if [rear.len(), idx.len(), w.len(), mic_lead_s.len()] != [nm; 4] {
            return Err(PyValueError::new_err("the microphones' lists: one length"));
        }
        let mut mics = Vec::with_capacity(nm);
        for m in 0..nm {
            mics.push(MicView {
                front: front[m].as_slice()?,
                rear: rear[m].as_slice()?,
                idx: idx[m].as_slice()?,
                w: w[m].as_slice()?,
                lead_s: mic_lead_s[m].as_slice()?,
            });
        }
        let t = Tail {
            white: white.as_slice()?,
            n_fft,
            density: shape.density,
            bands,
            nt: shape.nt,
            bin_s: shape.bin_s,
            lead_s: shape.lead_s,
            fs: shape.fs,
            bin_hz,
            scale: shape.scale,
            band_weights: band_weights.as_slice()?,
            offsets_s: match &offsets_s {
                Some(o) => o.as_slice()?,
                None => &[],
            },
            mics,
            n_out,
            envelope: shape.envelope,
        };
        let threads =
            threads.unwrap_or_else(|| std::thread::available_parallelism().map_or(4, |n| n.get()));
        let out = py
            .detach(|| super::tail(&t, threads.max(1)))
            .map_err(PyValueError::new_err)?;
        Ok(out.into_pyarray(py).into_any())
    }

    pub fn register(m: &Bound<'_, PyModule>) -> PyResult<()> {
        m.add_function(wrap_pyfunction!(field_tail, m)?)?;
        m.add_function(wrap_pyfunction!(diffuse_tail, m)?)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::rays::rnd;

    const TAU: f64 = std::f64::consts::TAU;

    struct Case {
        white: Vec<f64>,
        density: Vec<f64>,
        lead: Vec<f64>,
        bw: Vec<f64>,
        offsets: Vec<f64>,
        front: Vec<Complex64>,
        rear: Vec<Complex64>,
        idx: Vec<u32>,
        w: Vec<f64>,
        mic_lead: Vec<Vec<f64>>,
    }

    const N: usize = 128;
    const WAVES: usize = 19; // five blocks, the last short
    const BANDS: usize = 3; // a pair of bands and one alone
    const NT: usize = 9;
    const GRID: usize = 5;
    const FS: f64 = 1000.0;
    const BIN_S: f64 = 0.01;

    fn case(offsets: bool) -> Case {
        let bins = N / 2 + 1;
        let r = |a: u32, b: u32| rnd(11, a, b, 0);
        // the bands' weights: three overlapping humps that sum to 1
        let mut bw = vec![0.0; BANDS * bins];
        for f in 0..bins {
            let x = f as f64 / (bins - 1) as f64;
            let h = [
                (1.0 - 2.0 * x).max(0.0),
                1.0 - (2.0 * x - 1.0).abs(),
                (2.0 * x - 1.0).max(0.0),
            ];
            for b in 0..BANDS {
                bw[b * bins + f] = h[b];
            }
        }
        Case {
            white: (0..WAVES * N).map(|k| 2.0 * r(k as u32, 1) - 1.0).collect(),
            density: (0..WAVES * BANDS * NT)
                .map(|k| 0.2 + r(k as u32, 2))
                .collect(),
            lead: (0..WAVES).map(|i| 0.012 * (r(i as u32, 3) - 0.5)).collect(),
            bw,
            offsets: if offsets {
                (0..WAVES).map(|i| 0.004 * (r(i as u32, 4) - 0.5)).collect()
            } else {
                vec![]
            },
            front: (0..WAVES * GRID)
                .map(|k| Complex64::new(r(k as u32, 5), 0.3 * r(k as u32, 6)))
                .collect(),
            rear: (0..WAVES * GRID)
                .map(|k| Complex64::new(r(k as u32, 7) - 0.5, 0.2 * r(k as u32, 8)))
                .collect(),
            idx: (0..bins).map(|f| (f * (GRID - 1) / bins) as u32).collect(),
            w: (0..bins).map(|f| r(f as u32, 9)).collect(),
            mic_lead: (0..2)
                .map(|m| {
                    (0..WAVES)
                        .map(|i| 0.003 * (r(i as u32, 10 + m) - 0.5))
                        .collect()
                })
                .collect(),
        }
    }

    fn job(c: &Case) -> Tail<'_> {
        Tail {
            white: &c.white,
            n_fft: N,
            density: &c.density,
            bands: BANDS,
            nt: NT,
            bin_s: BIN_S,
            lead_s: &c.lead,
            fs: FS,
            bin_hz: FS / N as f64,
            scale: 0.7,
            band_weights: &c.bw,
            offsets_s: &c.offsets,
            mics: c
                .mic_lead
                .iter()
                .map(|lead| MicView {
                    front: &c.front,
                    rear: &c.rear,
                    idx: &c.idx,
                    w: &c.w,
                    lead_s: lead,
                })
                .collect(),
            n_out: 100,
            envelope: &[],
        }
    }

    /// Envelopes for the diffuse tail: a decay per band, nothing before a start and nothing
    /// past the samples kept.
    fn envelopes() -> Vec<f64> {
        (0..BANDS * N)
            .map(|k| {
                let (b, s) = (k / N, k % N);
                if (7..100).contains(&s) {
                    (0.5 + 0.2 * b as f64) * (-(s as f64) / (30.0 + 9.0 * b as f64)).exp()
                } else {
                    0.0
                }
            })
            .collect()
    }

    /// The reference's loop written out with plain sums: the envelope by `numpy.interp`'s
    /// rule, a direct Fourier sum per wave and band, the microphones' sums, a direct inverse.
    fn plain(c: &Case) -> Vec<f64> {
        plain_shaped(c, None)
    }

    /// `plain` with the diffuse tail's envelopes in the density's place.
    fn plain_shaped(c: &Case, envelope: Option<&[f64]>) -> Vec<f64> {
        let bins = N / 2 + 1;
        let cis = |th: f64| Complex64::new(th.cos(), th.sin());
        let xp: Vec<f64> = (0..NT).map(|j| (j as f64 + 0.5) * BIN_S).collect();
        let top = c.lead.iter().cloned().fold(f64::NEG_INFINITY, f64::max);
        let last = ((((NT as f64) * BIN_S + top) * FS).ceil() as usize + 1).min(N);
        let mut noise = vec![Complex64::new(0.0, 0.0); WAVES * bins];
        for i in 0..WAVES {
            for b in 0..BANDS {
                let row = &c.density[(i * BANDS + b) * NT..][..NT];
                let mut x = vec![0.0; N];
                if let Some(env) = envelope {
                    for (s, xs) in x.iter_mut().enumerate() {
                        *xs = c.white[i * N + s] * env[b * N + s];
                    }
                }
                let last = if envelope.is_some() { 0 } else { last };
                for (s, xs) in x.iter_mut().enumerate().take(last) {
                    let ti = s as f64 / FS - c.lead[i];
                    let v = if ti > NT as f64 * BIN_S || ti < xp[0] {
                        0.0
                    } else if ti >= xp[NT - 1] {
                        row[NT - 1]
                    } else {
                        let j = (0..NT - 1).rfind(|j| xp[*j] <= ti).unwrap();
                        row[j] + (row[j + 1] - row[j]) * (ti - xp[j]) / (xp[j + 1] - xp[j])
                    };
                    *xs = c.white[i * N + s] * (0.7 * v).sqrt();
                }
                for f in 0..bins {
                    let mut z = Complex64::new(0.0, 0.0);
                    for (s, xs) in x.iter().enumerate() {
                        z += cis(-TAU * (f * s) as f64 / N as f64) * *xs;
                    }
                    noise[i * bins + f] += z * c.bw[b * bins + f];
                }
            }
            if !c.offsets.is_empty() {
                for f in 0..bins {
                    noise[i * bins + f] *= cis(TAU * f as f64 * FS / N as f64 * c.offsets[i]);
                }
            }
        }
        let mut out = vec![];
        for lead in &c.mic_lead {
            for ent in [&c.front, &c.rear] {
                let mut spec = vec![Complex64::new(0.0, 0.0); bins];
                for i in 0..WAVES {
                    for f in 0..bins {
                        let (j, w) = (c.idx[f] as usize, c.w[f]);
                        let e = ent[i * GRID + j] * (1.0 - w) + ent[i * GRID + j + 1] * w;
                        let ph = cis(TAU * f as f64 * FS / N as f64 * lead[i]);
                        spec[f] += e * ph * noise[i * bins + f];
                    }
                }
                // numpy's irfft: the first and the last bins' real parts alone
                for s in 0..100 {
                    let mut v =
                        spec[0].re + spec[bins - 1].re * if s % 2 == 0 { 1.0 } else { -1.0 };
                    for (f, z) in spec.iter().enumerate().take(bins - 1).skip(1) {
                        v += 2.0 * (*z * cis(TAU * (f * s) as f64 / N as f64)).re;
                    }
                    out.push(v / N as f64);
                }
            }
        }
        out
    }

    fn close(a: &[f64], b: &[f64]) {
        assert_eq!(a.len(), b.len());
        let peak = b.iter().fold(0.0f64, |m, v| m.max(v.abs()));
        let apart = a
            .iter()
            .zip(b)
            .fold(0.0f64, |m, (x, y)| m.max((x - y).abs()));
        assert!(peak > 1e-3 && apart < 1e-11 * peak, "{apart} of {peak}");
    }

    #[test]
    fn the_tail_is_the_loop_written_out() {
        let c = case(false);
        close(&tail(&job(&c), 3).unwrap(), &plain(&c));
    }

    #[test]
    fn a_source_s_offset_turns_each_wave_s_phase() {
        let c = case(true);
        let with = tail(&job(&c), 2).unwrap();
        close(&with, &plain(&c));
        let without = tail(&job(&case(false)), 2).unwrap();
        assert!(with != without);
    }

    #[test]
    fn the_diffuse_tail_is_the_loop_with_its_envelopes() {
        let (c, env) = (case(true), envelopes());
        let mut t = job(&c);
        t.envelope = &env;
        let got = tail(&t, 3).unwrap();
        close(&got, &plain_shaped(&c, Some(&env)));
        assert!(got == tail(&t, 1).unwrap());
        // the density is not read: a job without it is the same
        let (none, no_lead): (Vec<f64>, Vec<f64>) = (vec![], vec![]);
        t.density = &none;
        t.lead_s = &no_lead;
        t.nt = 0;
        assert!(got == tail(&t, 2).unwrap());
        t.envelope = &env[..env.len() - 1];
        assert!(tail(&t, 1).is_err());
    }

    #[test]
    fn the_split_over_threads_changes_nothing() {
        let c = case(true);
        let one = tail(&job(&c), 1).unwrap();
        assert!(one == tail(&job(&c), 5).unwrap());
        assert!(one == tail(&job(&c), 64).unwrap());
    }

    #[test]
    fn the_sizes_must_fit() {
        let c = case(false);
        let mut t = job(&c);
        t.n_fft = 100;
        assert!(tail(&t, 1).is_err());
        let mut t = job(&c);
        t.bands = 2;
        assert!(tail(&t, 1).is_err());
        let mut t = job(&c);
        t.n_out = N + 1;
        assert!(tail(&t, 1).is_err());
    }
}
