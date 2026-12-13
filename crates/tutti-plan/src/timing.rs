//! The timing planner: `tutti/strings/violin/timing_rules.py`'s rules (VN5b) ported, with
//! reasons. Each note's length is the score's value at the printed tempo times exp(deviation),
//! the deviation (the natural log of the IOI's ratio to its nominal) a weighted sum of features
//! of the KTH rule system's kind (Friberg 1991; the final ritardando of Friberg & Sundberg 1999;
//! the phrase arch of Todd 1992; the module's docstring has each rule and its source), plus a
//! random part; the mean tempo kept. The weights are a player's, fitted to a recording
//! (`config/strings/violin/timing_rules.json`, each style's source there).
//!
//! The fitting half of `timing_rules.py` (`fit`, `residual_rms`) stays in Python: it reads
//! recordings, it plans nothing.
//!
//! The rules' arithmetic is Python's, operation for operation (numpy's pairwise sums, C's `pow`
//! and `log1p`), so the deviations are the same bit for bit. The random part goes through numpy's
//! generator (ported exactly) and an inverse FFT summed directly here (numpy's is pocketfft):
//! it agrees to rounding (STRINGS_RUST_PLAN.md decision 7).

use serde::de::{MapAccess, Visitor};
use serde::{Deserialize, Deserializer, Serialize};
use std::collections::BTreeMap;
use std::fmt;
use tutti_strings::player::npy::{cpow, cumsum, interp, mean, std};
use tutti_strings::random::Generator;

pub const PLANNER: &str = "timing";
pub const VERSION: &str = "1";

/// the features, in `timing_rules.FEATURES`' order
pub const FEATURES: [&str; 18] = [
    "contrast",
    "leap",
    "uphill",
    "charge",
    "phrase_end",
    "group_end",
    "rall",
    "final",
    "arch",
    "loud",
    "shift",
    "group_arch",
    "group_slope",
    "phrase_slope",
    "downbeat",
    "run_body",
    "run_slope",
    "run_end",
];
/// a run: this many equal short notes in one slur (`RUN_MIN`)
pub const RUN_MIN: usize = 3;
/// a slur of this many notes or more is a sub-phrase for the group features (`GROUP_MIN`)
pub const GROUP_MIN: usize = 3;
/// DDC 1's breakpoints (Friberg 1991 p. 60): DR msec -> delta DR msec at k = 1
pub const CONTRAST_MS: [(f64, f64); 4] =
    [(30.0, 0.0), (200.0, -16.5), (400.0, -10.5), (600.0, 0.0)];
/// Friberg & Sundberg 1999: q ~ 3 fits the mean ritardando and the runners (`FINAL_Q`)
pub const FINAL_Q: f64 = 3.0;
/// the final ritardando's reference final tempo (`FINAL_V_END`; provisional)
pub const FINAL_V_END: f64 = 0.5;
/// the ritardando starts at the first onset 1.3 s (pre-ritard) before the last (`FINAL_MIN_S`)
pub const FINAL_MIN_S: f64 = 1.3;
/// the random part's seed word after the take's seed (`timing`'s `[seed or 0, 20261202]`)
pub const NOISE_SEED_WORD: u64 = 20261202;

/// melodic charge by semitones above the root (Friberg 1991 p. 60: C G D A E B F# Db Ab Eb Bb F)
pub fn charge(semitones: i64) -> f64 {
    match semitones.rem_euclid(12) {
        0 => 0.0,
        7 => 1.0,
        2 => 2.0,
        9 => 3.0,
        4 => 4.0,
        11 => 5.0,
        6 => 6.0,
        1 => 6.5,
        8 => 5.5,
        3 => 4.5,
        10 => 3.5,
        _ => 2.5, // 5
    }
}

/// A note as `timing_rules.notes_of` reads it (`Note`): `beats` includes the rest after it
/// (`rest_beats`); `phrase` the index into the piece's phrases, -1 outside them; `x` the note's
/// middle's place in its phrase, 0-1; `tonic` the passage's, a pitch class.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Note {
    pub bar: i64,
    pub index: i64,
    pub beat: f64,
    pub beats: f64,
    pub midi: i64,
    pub stroke: i64,
    pub vel: f64,
    pub phrase: i64,
    pub x: f64,
    pub tonic: i64,
    #[serde(default)]
    pub shift_next: bool,
    #[serde(default)]
    pub rest_beats: f64,
}

/// A style's weights in the file's order (Python sums them in its dict's order).
#[derive(Clone, Debug, Default, Serialize)]
pub struct Weights(pub Vec<(String, f64)>);

impl<'de> Deserialize<'de> for Weights {
    fn deserialize<D: Deserializer<'de>>(d: D) -> Result<Self, D::Error> {
        struct V;
        impl<'de> Visitor<'de> for V {
            type Value = Weights;
            fn expecting(&self, f: &mut fmt::Formatter) -> fmt::Result {
                f.write_str("a map of feature -> weight")
            }
            fn visit_map<A: MapAccess<'de>>(self, mut m: A) -> Result<Weights, A::Error> {
                let mut out = vec![];
                while let Some((k, v)) = m.next_entry::<String, f64>()? {
                    out.push((k, v));
                }
                Ok(Weights(out))
            }
        }
        d.deserialize_map(V)
    }
}

impl Weights {
    pub fn get(&self, k: &str) -> Option<f64> {
        self.0.iter().find(|(n, _)| n == k).map(|(_, w)| *w)
    }
}

/// A player's weights and the amount they are played at (`TimingStyle`, `load_style`).
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Style {
    #[serde(default)]
    pub name: String,
    pub weights: Weights,
    #[serde(default = "one")]
    pub amount: f64,
    #[serde(default = "v_end")]
    pub final_v_end: f64,
    #[serde(default)]
    pub noise_rms: f64,
    #[serde(default)]
    pub noise_beta: f64,
    #[serde(default = "ioi")]
    pub noise_domain: String,
    #[serde(default)]
    pub source: String,
    #[serde(default)]
    pub noise_source: String,
}

fn one() -> f64 {
    1.0
}
fn v_end() -> f64 {
    FINAL_V_END
}
fn ioi() -> String {
    "ioi".into()
}

#[derive(Deserialize)]
struct RulesFile {
    styles: BTreeMap<String, Style>,
}

/// The styles of `timing_rules.json`.
#[derive(Clone, Debug, Default)]
pub struct Styles(pub BTreeMap<String, Style>);

impl Styles {
    pub fn parse(text: &str) -> Result<Styles, String> {
        let f: RulesFile = serde_json::from_str(text).map_err(|e| e.to_string())?;
        Ok(Styles(
            f.styles
                .into_iter()
                .map(|(k, mut s)| {
                    s.name = k.clone();
                    (k, s)
                })
                .collect(),
        ))
    }

    /// `load_style(name, amount)`: the amount given wins over the file's.
    pub fn get(&self, name: &str, amount: Option<f64>) -> Result<Style, String> {
        let mut st = self
            .0
            .get(name)
            .cloned()
            .ok_or_else(|| format!("no timing style {name:?}"))?;
        if let Some(a) = amount {
            st.amount = a;
        }
        Ok(st)
    }
}

/// The features, each a value per note (`features`'s dict), in `FEATURES`' order.
pub type Features = Vec<(&'static str, Vec<f64>)>;

fn feature<'a>(f: &'a Features, k: &str) -> &'a [f64] {
    &f.iter().find(|(n, _)| *n == k).expect("a known feature").1
}

fn contrast(dr_ms: f64) -> f64 {
    let xs: Vec<f64> = CONTRAST_MS.iter().map(|p| p.0).collect();
    let ys: Vec<f64> = CONTRAST_MS.iter().map(|p| p.1).collect();
    if dr_ms < xs[0] || dr_ms > xs[xs.len() - 1] {
        return 0.0;
    }
    interp(dr_ms, &xs, &ys)
}

/// Friberg & Sundberg 1999's ritardando on a run of notes (their IOIs in beats): each note's log
/// IOI ratio (`final_ritard`).
pub fn final_ritard(beats: &[f64], beat_s: f64, v_end: f64, q: f64) -> Vec<f64> {
    let n = beats.len();
    let mut on = vec![0.0];
    let cs = cumsum(beats);
    on.extend_from_slice(&cs[..n.saturating_sub(1)]);
    let last = on[n - 1];
    let mut out = vec![0.0; n];
    let starts: Vec<usize> = (0..n)
        .filter(|&i| (last - on[i]) * beat_s >= FINAL_MIN_S)
        .collect();
    if starts.is_empty() || n < 3 {
        return out;
    }
    let i0 = starts[starts.len() - 1];
    let span = last - on[i0];
    let kq = cpow(v_end, q) - 1.0;
    let t = |x: f64| q * (cpow(1.0 + kq * x, (q - 1.0) / q) - 1.0) / ((q - 1.0) * kq);
    for i in i0..n - 1 {
        let x1 = (on[i] - on[i0]) / span;
        let x2 = (on[i + 1] - on[i0]) / span;
        let ioi = (t(x2) - t(x1)) * span;
        out[i] = (ioi / beats[i]).ln();
    }
    let pen = n - 2;
    if pen >= i0 {
        out[pen] = (1.0 / v_end).ln();
    }
    out
}

/// `features(notes, tempo_bpm, rall, v_end)`: each feature's value per note, in log IOI ratio at
/// weight 1. `rall`: the bars with a rall. (empty: none).
pub fn features(notes: &[Note], tempo_bpm: f64, rall: &[i64], v_end: f64) -> Features {
    let n = notes.len();
    let beat_s = 60.0 / tempo_bpm;
    let dr_ms: Vec<f64> = notes.iter().map(|nt| nt.beats * beat_s * 1000.0).collect();
    let m: Vec<i64> = notes.iter().map(|nt| nt.midi).collect();
    let mut f: BTreeMap<&str, Vec<f64>> = FEATURES.iter().map(|k| (*k, vec![0.0; n])).collect();
    macro_rules! at {
        ($k:expr) => {
            f.get_mut($k).expect("a feature")
        };
    }
    for (i, nt) in notes.iter().enumerate() {
        at!("contrast")[i] = (contrast(dr_ms[i]) / dr_ms[i]).ln_1p();
        // leaps (GMI 1B): singular, preceded and followed by a repetition or a step
        if 0 < i && i + 1 < n {
            let dn = m[i + 1] - m[i];
            let before = (m[i] - m[i - 1]).abs() <= 2;
            let after = i + 2 >= n || (m[i + 2] - m[i + 1]).abs() <= 2;
            if dn.abs() >= 3 && before && after {
                let big = (dn.abs().min(9) as f64).sqrt();
                at!("leap")[i] += (4.2 * big / dr_ms[i]).ln_1p();
                let to = (if dn > 0 { -4.2 } else { -2.4 }) * big;
                at!("leap")[i + 1] += (to / dr_ms[i + 1]).ln_1p();
            }
        }
        // faster uphill (GMI 1C)
        let up_in = i > 0 && m[i - 1] < m[i];
        let up_out = i + 1 < n && m[i + 1] > m[i];
        let series = up_out && i + 2 < n && m[i + 2] > m[i + 1];
        if (up_in && up_out) || (!up_in && series) {
            at!("uphill")[i] = (-2.0 / dr_ms[i]).ln_1p();
        }
        at!("charge")[i] = (2.0 / 3.0 * charge(m[i] - nt.tonic) / 100.0).ln_1p();
        let nxt = notes.get(i + 1);
        match nxt {
            None => at!("phrase_end")[i] = (80.0 / dr_ms[i]).ln_1p(),
            Some(x) if nt.phrase != x.phrase => at!("phrase_end")[i] = (40.0 / dr_ms[i]).ln_1p(),
            _ => {}
        }
        if let Some(x) = nxt {
            let same: Vec<usize> = (0..n).filter(|&k| notes[k].stroke == nt.stroke).collect();
            if same.len() >= 2 && i == same[same.len() - 1] && x.stroke != nt.stroke {
                at!("group_end")[i] = 1.0;
            }
        }
        if rall.contains(&nt.bar) {
            at!("rall")[i] = (nt.beat + 0.5 * nt.beats) / 4.0;
        }
        at!("arch")[i] = if nt.phrase >= 0 {
            -(4.0 * nt.x * (1.0 - nt.x) - 2.0 / 3.0)
        } else {
            0.0
        };
        at!("shift")[i] = if nt.shift_next { 1.0 } else { 0.0 };
    }
    let vel: Vec<f64> = notes.iter().map(|nt| nt.vel).collect();
    let vm = if n > 0 { mean(&vel) } else { 0.0 };
    *at!("loud") = vel.iter().map(|v| -(v - vm)).collect();
    for (i, nt) in notes.iter().enumerate() {
        if nt.phrase >= 0 {
            at!("phrase_slope")[i] = nt.x - 0.5;
        }
        if nt.beat == 0.0 {
            at!("downbeat")[i] = 1.0;
        }
    }
    // runs: RUN_MIN or more consecutive notes of one value under a beat in one slur
    let mut i = 0;
    while i < n {
        let mut j = i;
        while j + 1 < n
            && notes[j + 1].stroke == notes[i].stroke
            && (notes[j + 1].beats - notes[i].beats).abs() < 1e-6
            && notes[i].beats < 1.0
        {
            j += 1;
        }
        if j - i + 1 >= RUN_MIN {
            let body: Vec<usize> = (i..j).collect();
            for (k, &q) in body.iter().enumerate() {
                at!("run_body")[q] = 1.0;
                at!("run_slope")[q] = (k as f64 + 0.5) / body.len() as f64 - 0.5;
            }
            at!("run_end")[j] = 1.0;
        }
        i = j + 1;
    }
    // sub-phrases: each slur of GROUP_MIN notes or more, its last note left to group_end
    let mut order: Vec<i64> = vec![];
    let mut strokes: BTreeMap<i64, Vec<usize>> = BTreeMap::new();
    for (i, nt) in notes.iter().enumerate() {
        if !strokes.contains_key(&nt.stroke) {
            order.push(nt.stroke);
        }
        strokes.entry(nt.stroke).or_default().push(i);
    }
    for s in &order {
        let idx = &strokes[s];
        if idx.len() < GROUP_MIN {
            continue;
        }
        let b: Vec<f64> = idx.iter().map(|&i| notes[i].beats).collect();
        let mut on = vec![0.0];
        on.extend_from_slice(&cumsum(&b)[..b.len() - 1]);
        let span = on[on.len() - 1];
        for (j, &i) in idx[..idx.len() - 1].iter().enumerate() {
            let x = (on[j] + 0.5 * b[j]) / span;
            at!("group_arch")[i] = -(4.0 * x * (1.0 - x) - 2.0 / 3.0);
            at!("group_slope")[i] = x - 0.5;
        }
    }
    // the final ritardando over the last phrase's notes
    if let Some(last) = notes.last() {
        let idx: Vec<usize> = (0..n).filter(|&i| notes[i].phrase == last.phrase).collect();
        let b: Vec<f64> = idx.iter().map(|&i| notes[i].beats).collect();
        let fin = final_ritard(&b, beat_s, v_end, FINAL_Q);
        for (k, &i) in idx.iter().enumerate() {
            at!("final")[i] = fin[k];
        }
    }
    FEATURES
        .iter()
        .map(|k| (*k, f.remove(k).expect("a feature")))
        .collect()
}

/// The weighted sum of the features (`predict`); where a note has both the score's rall. and the
/// final ritardando, the larger of the two.
pub fn predict(f: &Features, weights: &Weights) -> Vec<f64> {
    let n = f.first().map_or(0, |x| x.1.len());
    let mut out = vec![0.0; n];
    for (k, w) in &weights.0 {
        if k != "rall" && k != "final" {
            let fk = feature(f, k);
            for i in 0..n {
                out[i] += w * fk[i];
            }
        }
    }
    let scaled = |k: &str| -> Vec<f64> {
        match weights.get(k) {
            Some(w) => feature(f, k).iter().map(|v| w * v).collect(),
            None => vec![0.0; n],
        }
    };
    let r = scaled("rall");
    let fin = scaled("final");
    (0..n)
        .map(|i| {
            let both = r[i] != 0.0 && fin[i] != 0.0;
            let add = if both {
                if r[i].abs() >= fin[i].abs() {
                    r[i]
                } else {
                    fin[i]
                }
            } else {
                r[i] + fin[i]
            };
            out[i] + add
        })
        .collect()
}

/// numpy's `irfft(z, m)` (m even), summed directly.
fn irfft(re: &[f64], im: &[f64], m: usize) -> Vec<f64> {
    let half = m / 2;
    let w = 2.0 * std::f64::consts::PI / m as f64;
    (0..m)
        .map(|j| {
            let mut s = re[0];
            s += if j % 2 == 0 { re[half] } else { -re[half] };
            for k in 1..half {
                let a = w * ((k * j) % m) as f64;
                s += 2.0 * (re[k] * a.cos() - im[k] * a.sin());
            }
            s / m as f64
        })
        .collect()
}

/// A random part over `n` notes (`variation`): Gaussian, power ~ 1 / f^beta over the note index
/// (0 white, 1 Hennig et al. 2011's long-range correlated), scaled to `rms`.
pub fn variation(n: usize, rms: f64, beta: f64, rng: &mut Generator) -> Vec<f64> {
    if n == 0 || rms <= 0.0 {
        return vec![0.0; n];
    }
    let mut m = 1;
    while m < 2 * n {
        m *= 2;
    }
    let nf = m / 2 + 1;
    let mut amp = vec![0.0; nf];
    for (k, a) in amp.iter_mut().enumerate().skip(1) {
        *a = cpow(k as f64 / m as f64, -beta / 2.0);
    }
    let re_n = rng.standard_normals(nf);
    let im_n = rng.standard_normals(nf);
    let re: Vec<f64> = amp.iter().zip(&re_n).map(|(a, z)| a * z).collect();
    let im: Vec<f64> = amp.iter().zip(&im_n).map(|(a, z)| a * z).collect();
    let mut x = irfft(&re, &im, m);
    x.truncate(n);
    let xm = mean(&x);
    let x: Vec<f64> = x.iter().map(|v| v - xm).collect();
    let sd = std(&x).max(1e-12);
    x.iter().map(|v| rms * v / sd).collect()
}

/// A random part over `n` IOIs as the first difference of onset deviations with power ~
/// 1 / f^beta (`onset_variation`), scaled to `rms` in log IOI.
pub fn onset_variation(n: usize, rms: f64, beta: f64, rng: &mut Generator) -> Vec<f64> {
    if n == 0 || rms <= 0.0 {
        return vec![0.0; n];
    }
    let v = variation(n + 1, 1.0, beta, rng);
    let r: Vec<f64> = v.windows(2).map(|w| w[1] - w[0]).collect();
    let rm = mean(&r);
    let r: Vec<f64> = r.iter().map(|x| x - rm).collect();
    let sd = std(&r).max(1e-12);
    r.iter().map(|x| rms * x / sd).collect()
}

/// What went into a timing (`timing`'s `info`).
#[derive(Clone, Debug, Serialize)]
pub struct Timed {
    /// (onset, end) per note, seconds from the first onset
    pub times: Vec<(f64, f64)>,
    /// the nominal IOIs, seconds
    pub nominal: Vec<f64>,
    /// the rules' deviation per note (log IOI ratio, the amount applied)
    pub deviation: Vec<f64>,
    /// the random part per note (log IOI ratio)
    pub random: Vec<f64>,
    /// the factor that keeps the mean tempo
    pub keep: f64,
    pub features: Features,
}

/// `timing(piece, bars, style, keys, shifts, seed, noise)` on the notes `notes_of` read: each
/// note's IOI x exp(amount x the rules + the random part), the mean tempo kept. `noise`:
/// "style" (the style's random part in its domain), "white" (white log IOIs at the style's
/// rms), "none". The amount scales the rules, not the random part.
pub fn timing(
    notes: &[Note],
    tempo_bpm: f64,
    rall: &[i64],
    style: &Style,
    seed: u64,
    noise: &str,
) -> Result<Timed, String> {
    if !["style", "white", "none"].contains(&noise) {
        return Err(format!("noise {noise:?}: style, white or none"));
    }
    let n = notes.len();
    let f = features(notes, tempo_bpm, rall, style.final_v_end);
    let dev: Vec<f64> = predict(&f, &style.weights)
        .iter()
        .map(|v| style.amount * v)
        .collect();
    let mut rnd = vec![0.0; n];
    if noise != "none" && style.noise_rms > 0.0 {
        let mut rng = Generator::default_rng(&[seed, NOISE_SEED_WORD]);
        rnd = if noise == "style" && style.noise_domain == "onset" {
            onset_variation(n, style.noise_rms, style.noise_beta, &mut rng)
        } else {
            let beta = if noise == "style" {
                style.noise_beta
            } else {
                0.0
            };
            variation(n, style.noise_rms, beta, &mut rng)
        };
    }
    let nominal: Vec<f64> = notes.iter().map(|nt| nt.beats * 60.0 / tempo_bpm).collect();
    let ioi: Vec<f64> = (0..n)
        .map(|i| nominal[i] * (dev[i] + rnd[i]).exp())
        .collect();
    let keep = if n > 0 {
        tutti_strings::num::np_sum(&nominal) / tutti_strings::num::np_sum(&ioi)
    } else {
        1.0
    };
    let ioi: Vec<f64> = ioi.iter().map(|v| v * keep).collect();
    let cs = cumsum(&ioi);
    let times = (0..n)
        .map(|i| {
            let a = if i == 0 { 0.0 } else { cs[i - 1] };
            let nt = &notes[i];
            (a, a + ioi[i] * (1.0 - nt.rest_beats / nt.beats))
        })
        .collect();
    Ok(Timed {
        times,
        nominal,
        deviation: dev,
        random: rnd,
        keep,
        features: f,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn note(i: i64, midi: i64, beats: f64, stroke: i64) -> Note {
        Note {
            bar: 1 + i / 4,
            index: i % 4,
            beat: (i % 4) as f64,
            beats,
            midi,
            stroke,
            vel: 0.5,
            phrase: 0,
            x: (i as f64 + 0.5) / 8.0,
            tonic: 0,
            shift_next: false,
            rest_beats: 0.0,
        }
    }

    fn style(weights: &[(&str, f64)]) -> Style {
        Style {
            name: "t".into(),
            weights: Weights(weights.iter().map(|(k, w)| (k.to_string(), *w)).collect()),
            amount: 1.0,
            final_v_end: 0.4,
            noise_rms: 0.08,
            noise_beta: 1.3,
            noise_domain: "onset".into(),
            source: String::new(),
            noise_source: String::new(),
        }
    }

    #[test]
    fn the_mean_tempo_is_kept_and_a_run_s_end_is_longer() {
        // a slurred run of four eighths, then a half note
        let mut ns: Vec<Note> = (0..4).map(|i| note(i, 60 + i, 0.5, 1)).collect();
        ns.push(note(4, 67, 2.0, 2));
        let st = style(&[("run_end", 0.5)]);
        let t = timing(&ns, 120.0, &[], &st, 0, "none").unwrap();
        let total: f64 = t.nominal.iter().sum();
        let end = t.times[4].0 + (t.times[4].1 - t.times[4].0);
        assert!((end - total).abs() < 1e-12);
        let ioi = |i: usize| t.times[i + 1].0 - t.times[i].0;
        assert!(ioi(3) > ioi(2) * 1.6, "{} {}", ioi(3), ioi(2));
        assert!(t.random.iter().all(|r| *r == 0.0));
    }

    #[test]
    fn the_random_part_has_the_style_s_rms() {
        let ns: Vec<Note> = (0..64).map(|i| note(i, 60 + (i % 5), 0.5, i)).collect();
        let st = style(&[]);
        let t = timing(&ns, 100.0, &[], &st, 3, "style").unwrap();
        let rms = (t.random.iter().map(|r| r * r).sum::<f64>() / 64.0).sqrt();
        assert!((rms - 0.08).abs() < 1e-12, "{rms}");
        let u = timing(&ns, 100.0, &[], &st, 4, "style").unwrap();
        assert_ne!(t.random, u.random);
    }

    #[test]
    fn weights_keep_the_file_s_order() {
        let s: Style =
            serde_json::from_str(r#"{"weights": {"run_end": 0.5, "loud": 1.0, "arch": 0.2}}"#)
                .unwrap();
        let names: Vec<&str> = s.weights.0.iter().map(|(k, _)| k.as_str()).collect();
        assert_eq!(names, ["run_end", "loud", "arch"]);
    }
}
