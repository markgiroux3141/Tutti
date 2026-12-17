//! The harp's bindings (`tutti-harp`, docs/strings/HARP_RUST_PLAN.md HR2): the coupled modes,
//! a finger's window, a whole take's port forces and its sound, for the agreement tests against
//! `tutti/strings/harp` (tests/strings/test_harp_rust.py).

use numpy::ndarray::Array2;
use numpy::{IntoPyArray, PyReadonlyArray2};
use pyo3::prelude::*;
use pyo3::types::PyDict;
use tutti_harp::coupled::{Body, Coupled};
use tutti_harp::finger::{self, Gesture, Levels, Pad};
use tutti_harp::perform::{PedalAt, Request};
use tutti_harp::player::{self, Habits, Note};
use tutti_harp::sound::{self, Transfer};
use tutti_harp::strings::{F_MAX_HZ, Harp, Tuning};

use crate::invalid;

fn rows2(rows: &[Vec<f64>], n: usize) -> PyResult<Array2<f64>> {
    let mut flat = Vec::with_capacity(rows.len() * n);
    for r in rows {
        if r.len() != n {
            return Err(invalid("ragged rows"));
        }
        flat.extend_from_slice(r);
    }
    Array2::from_shape_vec((rows.len(), n), flat).map_err(invalid)
}

fn pair_in(a: Option<PyReadonlyArray2<'_, f64>>) -> Option<[Vec<f64>; 2]> {
    a.map(|a| {
        let v = a.as_array();
        [v.row(0).to_vec(), v.row(1).to_vec()]
    })
}

/// The coupled modes of the harp at a tuning (`coupled.coupled`): their complex frequencies
/// (re, im), the items' own, the clusters and the counts.
#[pyfunction]
fn harp_coupled<'py>(
    py: Python<'py>,
    harp_json: &str,
    body_json: &str,
    cents: Vec<f64>,
    discs: Vec<u8>,
) -> PyResult<Bound<'py, PyDict>> {
    let harp = Harp::from_json(harp_json).map_err(invalid)?;
    let body = Body::from_json(body_json).map_err(invalid)?;
    let t = Tuning { cents, discs };
    let c = py.detach(|| Coupled::build(&harp, &body, &t, &[]));
    let out = PyDict::new(py);
    out.set_item(
        "lam_re",
        c.lam
            .iter()
            .map(|x| x.re)
            .collect::<Vec<_>>()
            .into_pyarray(py),
    )?;
    out.set_item(
        "lam_im",
        c.lam
            .iter()
            .map(|x| x.im)
            .collect::<Vec<_>>()
            .into_pyarray(py),
    )?;
    out.set_item(
        "s_re",
        c.s_items
            .iter()
            .map(|x| x.re)
            .collect::<Vec<_>>()
            .into_pyarray(py),
    )?;
    out.set_item(
        "s_im",
        c.s_items
            .iter()
            .map(|x| x.im)
            .collect::<Vec<_>>()
            .into_pyarray(py),
    )?;
    out.set_item("cluster", c.cluster.clone().into_pyarray(py))?;
    out.set_item("pairs_kept", c.info.pairs_kept)?;
    out.set_item("strong_pairs", c.info.strong_pairs)?;
    out.set_item("clusters", c.info.clusters)?;
    out.set_item("largest_cluster", c.info.largest_cluster)?;
    Ok(out)
}

/// A finger's gesture on one string alone (`finger.play`).
#[pyfunction]
#[pyo3(signature = (harp_json, cents, discs, string, gesture_json, pad_json, q0=None, v0=None, fs_out=48_000.0, max_s=1.5))]
#[allow(clippy::too_many_arguments)]
fn harp_play<'py>(
    py: Python<'py>,
    harp_json: &str,
    cents: Vec<f64>,
    discs: Vec<u8>,
    string: usize,
    gesture_json: &str,
    pad_json: &str,
    q0: Option<PyReadonlyArray2<'py, f64>>,
    v0: Option<PyReadonlyArray2<'py, f64>>,
    fs_out: f64,
    max_s: f64,
) -> PyResult<Bound<'py, PyDict>> {
    let harp = Harp::from_json(harp_json).map_err(invalid)?;
    let g: Gesture = serde_json::from_str(gesture_json).map_err(invalid)?;
    let pad: Pad = serde_json::from_str(pad_json).map_err(invalid)?;
    let t = Tuning { cents, discs };
    let m = t.string(&harp, string).modes(&harp.air, F_MAX_HZ);
    let (q0, v0) = (pair_in(q0), pair_in(v0));
    let w = py
        .detach(|| {
            let mut lv = Levels::default();
            finger::play(
                &m,
                &g,
                &pad,
                q0.as_ref(),
                v0.as_ref(),
                fs_out,
                max_s,
                &mut lv,
            )
        })
        .map_err(invalid)?;
    let k = m.len();
    let out = PyDict::new(py);
    out.set_item("q", rows2(&w.q, k)?.into_pyarray(py))?;
    out.set_item("v", rows2(&w.v, k)?.into_pyarray(py))?;
    let ne = w.end_force[0].len();
    out.set_item("end_force", rows2(&w.end_force, ne)?.into_pyarray(py))?;
    out.set_item("n_steps", w.n_steps)?;
    out.set_item("landed_s", w.landed_s)?;
    out.set_item("turn_s", w.turn_s)?;
    out.set_item("slip_s", w.slip_s)?;
    out.set_item("displacement_m", w.displacement_m)?;
    out.set_item("energy_j", w.energy_j)?;
    out.set_item("seconds", w.seconds())?;
    Ok(out)
}

/// A take's port forces (`coupled.perform` with `FingerAt`s): `request_json` a
/// `tutti_harp::perform::Request`.
#[pyfunction]
fn harp_perform<'py>(
    py: Python<'py>,
    harp_json: &str,
    body_json: &str,
    request_json: &str,
) -> PyResult<Bound<'py, PyDict>> {
    let harp = Harp::from_json(harp_json).map_err(invalid)?;
    let body = Body::from_json(body_json).map_err(invalid)?;
    let r: Request = serde_json::from_str(request_json).map_err(invalid)?;
    let p = py.detach(|| r.perform(&harp, &body)).map_err(invalid)?;
    let n = p.forces.first().map(|x| x.len()).unwrap_or(0);
    let out = PyDict::new(py);
    out.set_item("forces", rows2(&p.forces, n)?.into_pyarray(py))?;
    out.set_item("axial", rows2(&p.axial, n)?.into_pyarray(py))?;
    out.set_item("fs", p.fs)?;
    out.set_item("windows", p.windows)?;
    Ok(out)
}

/// The sound (Pa) at a frozen microphone from a take's port forces (`coupled.sound`).
#[pyfunction]
#[pyo3(signature = (body_json, head_json, raw, forces, axial=None, fs=48_000.0))]
fn harp_sound<'py>(
    py: Python<'py>,
    body_json: &str,
    head_json: &str,
    raw: &[u8],
    forces: PyReadonlyArray2<'py, f64>,
    axial: Option<PyReadonlyArray2<'py, f64>>,
    fs: f64,
) -> PyResult<Bound<'py, PyAny>> {
    let body = Body::from_json(body_json).map_err(invalid)?;
    let tr = Transfer::from_parts(head_json, raw).map_err(invalid)?;
    let f: Vec<Vec<f64>> = forces
        .as_array()
        .rows()
        .into_iter()
        .map(|r| r.to_vec())
        .collect();
    let a: Option<Vec<Vec<f64>>> = axial.map(|a| {
        a.as_array()
            .rows()
            .into_iter()
            .map(|r| r.to_vec())
            .collect()
    });
    let p = py.detach(|| sound::sound(&body, &tr, &f, a.as_deref(), fs));
    Ok(p.into_pyarray(py).into_any())
}

/// The harpist's plan for a line of notes (`player.plan`): `notes_json` a list of
/// `tutti_harp::player::Note`, `habits_json` a `Habits`, `pedals_json` a list of
/// `tutti_harp::perform::PedalAt` (the changes, at the notes' written times); the plan as JSON.
#[pyfunction]
#[pyo3(signature = (harp_json, notes_json, cents, discs, habits_json, seed=1, fs=48_000.0, pedals_json="[]"))]
#[allow(clippy::too_many_arguments)]
fn harp_plan(
    py: Python<'_>,
    harp_json: &str,
    notes_json: &str,
    cents: Vec<f64>,
    discs: Vec<u8>,
    habits_json: &str,
    seed: u64,
    fs: f64,
    pedals_json: &str,
) -> PyResult<String> {
    let harp = Harp::from_json(harp_json).map_err(invalid)?;
    let notes: Vec<Note> = serde_json::from_str(notes_json).map_err(invalid)?;
    let h: Habits = serde_json::from_str(habits_json).map_err(invalid)?;
    let pedals: Vec<PedalAt> = serde_json::from_str(pedals_json).map_err(invalid)?;
    let t = Tuning { cents, discs };
    let p = py
        .detach(|| player::plan(&harp, &notes, &t, &h, seed, fs, &pedals))
        .map_err(invalid)?;
    serde_json::to_string(&p).map_err(invalid)
}

pub fn register(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(harp_coupled, m)?)?;
    m.add_function(wrap_pyfunction!(harp_play, m)?)?;
    m.add_function(wrap_pyfunction!(harp_perform, m)?)?;
    m.add_function(wrap_pyfunction!(harp_sound, m)?)?;
    m.add_function(wrap_pyfunction!(harp_plan, m)?)?;
    Ok(())
}
