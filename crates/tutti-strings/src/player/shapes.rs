//! What moves inside a note (`perform`'s shapes: `vibrato_shapes`, `vibrato_rate_shapes`,
//! `bow_place_shapes`, `bow_press_shapes`, `tremolo_rate_shapes`): `player.py`'s `_shapes_at`,
//! `_shape_samples` and `_shape_track`, to the bit.

use super::npy::{fkey, py_round, round_int};
use super::track::{Shape as Ramp, Track};
use std::collections::HashMap;
use std::f64::consts::PI;

/// One note's shape: (onset s, end s, [(the share of the note 0..1, x)]). Straight between the
/// points, held from the note's start to the first and from the last to its end.
pub type NoteShape = (f64, f64, Vec<(f64, f64)>);

/// `_shapes_at(shapes, name, lo, hi, above)`: the shapes of one kind by onset (`round(t0, 4)`),
/// as indices into `shapes`. Refused: a note that doesn't end after it starts, no point, a share
/// outside 0..1 or falling, an x outside `lo`..`hi` (`above`: not `lo` itself), two shapes at one
/// onset.
pub fn shapes_at(
    shapes: &[NoteShape],
    name: &str,
    lo: f64,
    hi: f64,
    above: bool,
) -> Result<HashMap<u64, usize>, String> {
    let mut out = HashMap::new();
    for (k, (t0, t1, pts)) in shapes.iter().enumerate() {
        if !(t0.is_finite() && t1.is_finite() && t1 > t0) {
            return Err(format!("{name}: a note from {t0} to {t1} s"));
        }
        if pts.is_empty() {
            return Err(format!("{name}: a shape needs a point"));
        }
        let mut last = 0.0;
        for &(u, x) in pts {
            if !(last <= u && u <= 1.0) {
                return Err(format!("{name}: the shares go from 0 to 1 and don't fall"));
            }
            if !(x.is_finite() && lo <= x && x <= hi) || (above && x == lo) {
                return Err(format!("{name}: {x} outside {lo} to {hi}"));
            }
            last = u;
        }
        if out.insert(fkey(py_round(*t0, 4)), k).is_some() {
            return Err(format!("{name}: two shapes at {t0} s"));
        }
    }
    Ok(out)
}

/// `_shape_samples(pts, t0, t1, lo, hi)`: the shape of the note from `t0` to `t1` at the samples
/// `lo` to `hi`; two points at one share are a step.
pub fn shape_samples(
    pts: &[(f64, f64)],
    t0: f64,
    t1: f64,
    lo: usize,
    hi: usize,
    fs: f64,
) -> Vec<f64> {
    let i0 = round_int(t0 * fs);
    let span = (round_int(t1 * fs) - i0).max(1) as f64;
    let last = pts[pts.len() - 1];
    (lo..hi)
        .map(|i| {
            let u = (i as i64 - i0) as f64 / span;
            if u >= last.0 {
                return last.1;
            }
            let mut v = pts[0].1;
            for w in pts.windows(2) {
                let ((ua, xa), (ub, xb)) = (w[0], w[1]);
                if ub > ua && u >= ua && u < ub {
                    v = xa + (xb - xa) * ((u - ua) / (ub - ua));
                }
            }
            v
        })
        .collect()
}

/// `_shape_track(n, shapes, note_ons, force)`: the bow's control that some notes shape (its
/// place, its pressure; 0: the note's own): each shaped note's shape over its span, held after
/// it to the next note. At a note's onset the control goes to that note's at once where the bow
/// is off the string, and over 0.05 s (a raised cosine) where it is on it (`force` > 0 just
/// before the onset).
pub fn shape_track(
    n: usize,
    shapes: &[NoteShape],
    at: &HashMap<u64, usize>,
    note_ons: &[f64],
    force: &[f64],
    fs: f64,
) -> Vec<f64> {
    let mut tr = Track::new(n, 0.0, fs);
    let join = round_int(0.05 * fs).max(1) as usize;
    for &t in note_ons {
        let i_on = round_int(t * fs).max(0).min(n as i64 - 1) as usize;
        let on_string = i_on > 0 && force[i_on - 1] > 0.0;
        let Some(&k) = at.get(&fkey(py_round(t, 4))) else {
            if on_string {
                tr.ramp(t, 0.05, 0.0, Ramp::Cos);
            } else {
                tr.set_from(t, 0.0);
            }
            continue;
        };
        let (t0, t1, pts) = &shapes[k];
        let i1 = round_int(t1 * fs).max(i_on as i64).min(n as i64) as usize;
        let mut v = shape_samples(pts, *t0, *t1, i_on, i1, fs);
        if on_string {
            let before = tr.a[i_on];
            let m = join.min(v.len());
            for (j, x) in v[..m].iter_mut().enumerate() {
                let w = 0.5 - 0.5 * (PI * ((j + 1) as f64 / join as f64)).cos();
                *x = before + (*x - before) * w;
            }
        }
        let held = v.last().copied().unwrap_or(pts[pts.len() - 1].1);
        tr.a[i_on..i1].copy_from_slice(&v);
        for x in tr.a[i1..].iter_mut() {
            *x = held;
        }
    }
    tr.a
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_shape_is_straight_between_its_points_and_held_past_them() {
        // a note of 100 samples from sample 10: still to 0.25, grown to 2 at 0.75, held
        let pts = [(0.25, 0.0), (0.75, 2.0)];
        let y = shape_samples(&pts, 0.10, 1.10, 10, 110, 100.0);
        assert_eq!(y.len(), 100);
        assert_eq!(y[0], 0.0);
        assert_eq!(y[25], 0.0);
        assert!((y[50] - 1.0).abs() < 1e-12);
        assert_eq!(y[75], 2.0);
        assert_eq!(y[99], 2.0);
        // two points at one share: a step
        let step = [(0.5, 1.0), (0.5, 0.0)];
        let y = shape_samples(&step, 0.0, 1.0, 0, 100, 100.0);
        assert_eq!((y[49], y[50]), (1.0, 0.0));
    }

    #[test]
    fn shapes_are_refused_where_they_say_nothing() {
        let ok = vec![(0.1, 0.5, vec![(0.0, 0.0), (1.0, 1.5)])];
        assert_eq!(
            shapes_at(&ok, "x", 0.0, f64::INFINITY, false)
                .unwrap()
                .len(),
            1
        );
        for bad in [
            vec![(0.5, 0.5, vec![(0.0, 1.0)])],
            vec![(0.1, 0.5, vec![])],
            vec![(0.1, 0.5, vec![(0.6, 1.0), (0.4, 1.0)])],
            vec![(0.1, 0.5, vec![(1.2, 1.0)])],
            vec![(0.1, 0.5, vec![(0.0, -0.1)])],
            vec![(0.1, 0.5, vec![(0.0, f64::NAN)])],
            vec![(0.1, 0.5, vec![(0.0, 1.0)]), (0.1, 0.6, vec![(0.0, 1.0)])],
        ] {
            assert!(shapes_at(&bad, "x", 0.0, f64::INFINITY, false).is_err());
        }
        let zero = vec![(0.1, 0.5, vec![(0.0, 0.0)])];
        assert!(shapes_at(&zero, "x", 0.0, f64::INFINITY, true).is_err());
    }

    #[test]
    fn a_bow_s_shape_joins_on_the_string_and_jumps_off_it() {
        let fs = 1000.0;
        let n = 3000;
        // the bow on the string from 1.0 s on (a note from rest at 1.0, a joined note at 2.0)
        let mut force = vec![0.0; n];
        for f in force[1000..].iter_mut() {
            *f = 1.0;
        }
        let shapes = vec![(1.0, 2.0, vec![(0.0, -1.0), (1.0, 0.5)])];
        let at = shapes_at(&shapes, "x", -1.0, 1.0, false).unwrap();
        let y = shape_track(n, &shapes, &at, &[1.0, 2.0], &force, fs);
        // from rest: at the shape's first value at once
        assert_eq!(y[999], 0.0);
        assert_eq!(y[1000], -1.0);
        assert!((y[1500] - -0.25).abs() < 1e-12);
        // the next note has no shape and the bow is on the string: back to 0 over 0.05 s
        assert!(y[2000] > 0.4 && y[2000] < 0.5);
        assert!(y[2025] > 0.2 && y[2025] < 0.3);
        assert_eq!(y[2050], 0.0);
        assert_eq!(y[2999], 0.0);
    }
}
