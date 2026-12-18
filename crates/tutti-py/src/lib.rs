//! `tutti_engines`: the engine crates' time loops for the Python references. Each function
//! takes a model built by its Python reference as JSON plus per-sample arrays, runs the loop
//! with the GIL released and returns numpy arrays. (Moved from VST Experiments' circuitsim:
//! its `python.rs` and `brass.rs`'s `py` module, unchanged but for the crate paths.)

use numpy::{IntoPyArray, PyReadonlyArray1};
use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3::types::PyDict;
use tutti_brass::brass;
use tutti_deep::flow2d;
use tutti_numpy::random;
use tutti_strings::body::Body as StepBody;
use tutti_strings::engine as bowed;
use tutti_strings::grid as string_grid;
use tutti_strings::modal;
use tutti_strings::pad;
use tutti_strings::spec as instrument;
use tutti_strings::take;

/// The bowed engine's controls from the binding's arrays of the same names.
macro_rules! controls {
    ($($f:ident),*) => {
        bowed::Controls {
            $($f: $f.as_slice().map_err(invalid)?,)*
            finger_force: &[],
            finger_v: &[],
        }
    };
}
use tutti_woodwind::{flute, player as winds_player, reeds, shell, spec as winds_spec};

mod harp;

/// The engine crates' source hash (build.rs), checked by `tutti/core/engines.py`.
const SOURCE_HASH: &str = env!("TUTTI_SOURCE_HASH");

fn invalid(e: impl std::fmt::Display) -> PyErr {
    PyValueError::new_err(e.to_string())
}

/// The flute's time loop (`flute.rs`'s `run`; `tutti/woodwind/jet.py`'s `simulate` builds
/// `model`, a `flute::FluteModel` as JSON, and the inputs). `per_sample` holds the
/// per-sample inputs stacked in the order pm, wj, hj, y0, rw, face, turb, nz, nzt, nf, jd (11 x
/// n, row-major); `drive` empty or n; `hole_row` the lift state per sample, `hole_table` the
/// states' l_out, g_rad, k_hole, r_gap stacked (4 x rows x nh). Returns (emb, holes, foot, win,
/// v, eta, uj, front), holes n x nh row-major. Releases the GIL.
#[pyfunction]
fn flute_run<'py>(
    py: Python<'py>,
    model: &str,
    per_sample: PyReadonlyArray1<'py, f64>,
    drive: PyReadonlyArray1<'py, f64>,
    hole_row: PyReadonlyArray1<'py, u32>,
    hole_table: PyReadonlyArray1<'py, f64>,
) -> PyResult<Bound<'py, PyAny>> {
    let m: flute::FluteModel =
        serde_json::from_str(model).map_err(|e| invalid(format!("flute_run: {e}")))?;
    m.check().map_err(invalid)?;
    let ps = per_sample.as_slice().map_err(invalid)?;
    let dr = drive.as_slice().map_err(invalid)?;
    let hr = hole_row.as_slice().map_err(invalid)?;
    let ht = hole_table.as_slice().map_err(invalid)?;
    let n = hr.len();
    if ps.len() != 11 * n || !(dr.is_empty() || dr.len() == n) || ht.len() % (4 * m.nh.max(1)) != 0
    {
        return Err(invalid("flute_run: inputs don't match"));
    }
    let rows = ht.len() / (4 * m.nh.max(1));
    if hr.iter().any(|&r| r as usize >= rows) {
        return Err(invalid("flute_run: a hole row past the table"));
    }
    let col = |k: usize| &ps[k * n..(k + 1) * n];
    let t = rows * m.nh;
    let inp = flute::FluteInputs {
        pm: col(0),
        wj: col(1),
        hj: col(2),
        y0: col(3),
        rw: col(4),
        face: col(5),
        turb: col(6),
        nz: col(7),
        nzt: col(8),
        nf: col(9),
        jd: col(10),
        drive: dr,
        hole_row: hr,
        l_out: &ht[..t],
        g_rad: &ht[t..2 * t],
        k_hole: &ht[2 * t..3 * t],
        r_gap: &ht[3 * t..4 * t],
    };
    let o = py.detach(|| flute::run(&m, &inp));
    Ok((
        o.emb.into_pyarray(py),
        o.holes.into_pyarray(py),
        o.foot.into_pyarray(py),
        o.win.into_pyarray(py),
        o.v.into_pyarray(py),
        o.eta.into_pyarray(py),
        o.uj.into_pyarray(py),
        o.front.into_pyarray(py),
    )
        .into_pyobject(py)?
        .into_any())
}

fn reed_outputs<'py>(py: Python<'py>, o: reeds::Outputs) -> PyResult<Bound<'py, PyAny>> {
    Ok((
        o.holes.into_pyarray(py),
        o.bell.into_pyarray(py),
        o.mouthpiece.into_pyarray(py),
        o.reed.into_pyarray(py),
        o.extra.into_pyarray(py),
    )
        .into_pyobject(py)?
        .into_any())
}

/// The single reed's time loop (`reeds.rs`'s `run_single`; `tutti/woodwind/reed_rust.py`
/// builds `model`, a `reeds::SingleReed` as JSON, from `air.simulate`'s grid). `area` is the
/// holes' open areas, n x nh row-major. Returns (holes n x nh, bell, mouthpiece, reed, mouth: the
/// tract's mouth pressure, empty without a tract). `lip`: the lip's static pressure on the reed
/// (Pa, n; `air.Controls.lip_pa`), None the embouchure alone. Releases the GIL.
#[pyfunction]
#[pyo3(signature = (model, mouth, tongue, area, lip=None))]
fn single_reed_run<'py>(
    py: Python<'py>,
    model: &str,
    mouth: PyReadonlyArray1<'py, f64>,
    tongue: PyReadonlyArray1<'py, f64>,
    area: PyReadonlyArray1<'py, f64>,
    lip: Option<PyReadonlyArray1<'py, f64>>,
) -> PyResult<Bound<'py, PyAny>> {
    let r: reeds::SingleReed =
        serde_json::from_str(model).map_err(|e| invalid(format!("single_reed_run: {e}")))?;
    r.tube.check().map_err(invalid)?;
    if let Some(t) = &r.tract {
        t.check(r.tube.nk).map_err(invalid)?;
    }
    let (mo, tg, ar) = (
        mouth.as_slice().map_err(invalid)?,
        tongue.as_slice().map_err(invalid)?,
        area.as_slice().map_err(invalid)?,
    );
    let lp = match &lip {
        Some(l) => Some(l.as_slice().map_err(invalid)?),
        None => None,
    };
    if tg.len() != mo.len()
        || ar.len() != mo.len() * r.tube.nh
        || lp.is_some_and(|l| l.len() != mo.len())
    {
        return Err(invalid("single_reed_run: inputs don't match"));
    }
    let o = py.detach(|| reeds::run_single(&r, mo, tg, ar, lp));
    reed_outputs(py, o)
}

/// A frozen wind's take (`tutti-woodwind`'s `spec::play`; `spec` the text of
/// `config/woodwind/<instrument>/instrument.json`, `tutti/woodwind/spec.py`'s `simulate`). `area`
/// is the holes' open areas, n x nh row-major. Returns (radiated: Pa 1 m abeam, channels: the two
/// room sources, the holes' then the bell's, each W X Y Z V T R S U, one after the other (18 n) or
/// empty, mouthpiece, reed). `lip`: the lip's static pressure on the reed (Pa, n), None the
/// embouchure alone. Releases the GIL.
#[pyfunction]
#[pyo3(signature = (spec, mouth, tongue, area, directions, lip=None))]
fn winds_run<'py>(
    py: Python<'py>,
    spec: &str,
    mouth: PyReadonlyArray1<'py, f64>,
    tongue: PyReadonlyArray1<'py, f64>,
    area: PyReadonlyArray1<'py, f64>,
    directions: bool,
    lip: Option<PyReadonlyArray1<'py, f64>>,
) -> PyResult<Bound<'py, PyAny>> {
    let s = winds_spec::WindSpec::from_json(spec).map_err(invalid)?;
    let (mo, tg, ar) = (
        mouth.as_slice().map_err(invalid)?,
        tongue.as_slice().map_err(invalid)?,
        area.as_slice().map_err(invalid)?,
    );
    let lp = match &lip {
        Some(l) => Some(l.as_slice().map_err(invalid)?),
        None => None,
    };
    let o = py
        .detach(|| winds_spec::play(&s, mo, tg, ar, directions, lp))
        .map_err(invalid)?;
    Ok((
        o.radiated.into_pyarray(py),
        o.channels.into_pyarray(py),
        o.mouthpiece.into_pyarray(py),
        o.reed.into_pyarray(py),
    )
        .into_pyobject(py)?
        .into_any())
}

/// A line of notes played by a frozen wind's player (`tutti-woodwind`'s `player::controls`, the
/// port of `clarinet_player.controls`; `tutti/woodwind/player_spec.py`'s `controls`). `player`:
/// the text of `config/woodwind/<instrument>/player.json`; `instrument`: its `instrument.json`
/// for a breath start's lead the player's table lacks (empty: such a lead is an error);
/// `request`: JSON {"line": [notes as `player_spec.note_dict`], "habits": the `Habits`' fields,
/// "seed", "tail_s"}. Returns (mouth Pa, tongue, the holes' areas n x nh row-major, seconds,
/// the lip Pa: empty with none). Releases the GIL.
#[pyfunction]
fn winds_controls<'py>(
    py: Python<'py>,
    player: &str,
    instrument: &str,
    request: &str,
) -> PyResult<Bound<'py, PyAny>> {
    #[derive(serde::Deserialize)]
    struct Request {
        line: Vec<winds_player::Note>,
        habits: winds_player::Habits,
        seed: u64,
        tail_s: f64,
    }
    let p = winds_player::PlayerSpec::from_json(player).map_err(invalid)?;
    let inst = if instrument.is_empty() {
        None
    } else {
        Some(winds_spec::WindSpec::from_json(instrument).map_err(invalid)?)
    };
    let r: Request =
        serde_json::from_str(request).map_err(|e| invalid(format!("winds_controls: {e}")))?;
    let perf = py
        .detach(|| winds_player::controls(&p, inst.as_ref(), &r.line, &r.habits, r.seed, r.tail_s))
        .map_err(invalid)?;
    let area = perf.ctl.area_rows();
    let lip = perf.ctl.lip.clone().unwrap_or_default();
    Ok((
        perf.ctl.mouth.into_pyarray(py),
        perf.ctl.tongue.into_pyarray(py),
        area.into_pyarray(py),
        perf.seconds,
        lip.into_pyarray(py),
    )
        .into_pyobject(py)?
        .into_any())
}

/// scipy.ndimage's `maximum_filter1d(x, size)` and `uniform_filter1d(x, size)` (mode
/// "reflect") as `tutti_numpy::np` ports them, for the agreement tests.
#[pyfunction]
fn numpy_filters<'py>(
    py: Python<'py>,
    x: PyReadonlyArray1<'py, f64>,
    size: usize,
) -> PyResult<Bound<'py, PyAny>> {
    let x = x.as_slice().map_err(invalid)?;
    let m = tutti_numpy::np::maximum_filter1d(x, size);
    let u = tutti_numpy::np::uniform_filter1d(x, size);
    Ok((m.into_pyarray(py), u.into_pyarray(py))
        .into_pyobject(py)?
        .into_any())
}

/// The double reed's time loop (`reeds.rs`'s `run_double`; built by
/// `tutti/woodwind/reed_rust.py` from `double_reed.simulate`'s grid). Per sample: the mouth
/// pressure, the tongue, the reed's w_r^2, rest area S0, damping and closure smoothing, and
/// optionally its area stiffness `k_s` (None: the model's); `area` n x nh. Returns (holes, bell,
/// mouthpiece, flow area, flow). Releases the GIL.
#[pyfunction]
#[pyo3(signature = (model, mouth, tongue, area, w2, s0, damping, smooth, k_s=None))]
#[allow(clippy::too_many_arguments)]
fn double_reed_run<'py>(
    py: Python<'py>,
    model: &str,
    mouth: PyReadonlyArray1<'py, f64>,
    tongue: PyReadonlyArray1<'py, f64>,
    area: PyReadonlyArray1<'py, f64>,
    w2: PyReadonlyArray1<'py, f64>,
    s0: PyReadonlyArray1<'py, f64>,
    damping: PyReadonlyArray1<'py, f64>,
    smooth: PyReadonlyArray1<'py, f64>,
    k_s: Option<PyReadonlyArray1<'py, f64>>,
) -> PyResult<Bound<'py, PyAny>> {
    let r: reeds::DoubleReed =
        serde_json::from_str(model).map_err(|e| invalid(format!("double_reed_run: {e}")))?;
    r.tube.check().map_err(invalid)?;
    let inp = reeds::DoubleInputs {
        mouth: mouth.as_slice().map_err(invalid)?,
        tongue: tongue.as_slice().map_err(invalid)?,
        area: area.as_slice().map_err(invalid)?,
        w2: w2.as_slice().map_err(invalid)?,
        s0: s0.as_slice().map_err(invalid)?,
        damping: damping.as_slice().map_err(invalid)?,
        smooth: smooth.as_slice().map_err(invalid)?,
        k_s: match &k_s {
            Some(k) => Some(k.as_slice().map_err(invalid)?),
            None => None,
        },
    };
    let n = inp.mouth.len();
    if [inp.tongue, inp.w2, inp.s0, inp.damping, inp.smooth]
        .iter()
        .any(|a| a.len() != n)
        || inp.k_s.is_some_and(|k| k.len() != n)
        || inp.area.len() != n * r.tube.nh
    {
        return Err(invalid("double_reed_run: inputs don't match"));
    }
    let o = py.detach(|| reeds::run_double(&r, &inp));
    reed_outputs(py, o)
}

/// The brass time loop (`brass.rs`'s `run`; `tutti/brass/lips.py` builds `model`, a
/// `brass::BrassModel` as JSON). `per_sample` holds pm, tongue, lip_hz stacked (3 x n);
/// `port_mass`, `port_k`, `shut` are n x ports, row-major. Returns (bell, mouthpiece, lips, h,
/// flow, swing). `embouchure`: the lips' width (m) and mass law (`Lip.mu_hz`) per sample,
/// stacked (2 x n), in place of the lip's own (`tutti/brass/horn_embouchure.py`); None: the
/// lip's own, bit for bit. `slide`: the slide's extension (m) per sample, with the model's
/// `slide` tables (`tutti/brass/trombone_slide.py`); None: no slide. Releases the GIL.
#[pyfunction]
#[pyo3(signature = (model, per_sample, port_mass, port_k, shut, embouchure=None, slide=None))]
#[allow(clippy::too_many_arguments)]
fn brass_run<'py>(
    py: Python<'py>,
    model: &str,
    per_sample: PyReadonlyArray1<'py, f64>,
    port_mass: PyReadonlyArray1<'py, f64>,
    port_k: PyReadonlyArray1<'py, f64>,
    shut: PyReadonlyArray1<'py, u8>,
    embouchure: Option<PyReadonlyArray1<'py, f64>>,
    slide: Option<PyReadonlyArray1<'py, f64>>,
) -> PyResult<Bound<'py, PyAny>> {
    let m: brass::BrassModel =
        serde_json::from_str(model).map_err(|e| invalid(format!("brass_run: {e}")))?;
    m.check().map_err(invalid)?;
    let ps = per_sample.as_slice().map_err(invalid)?;
    let pmass = port_mass.as_slice().map_err(invalid)?;
    let pk = port_k.as_slice().map_err(invalid)?;
    let sh = shut.as_slice().map_err(invalid)?;
    if ps.len() % 3 != 0 {
        return Err(invalid("brass_run: per_sample isn't 3 x n"));
    }
    let n = ps.len() / 3;
    let np = m.pc.len();
    if pmass.len() != n * np || pk.len() != n * np || sh.len() != n * np {
        return Err(invalid("brass_run: port arrays don't match"));
    }
    let emb = match &embouchure {
        Some(a) => Some(a.as_slice().map_err(invalid)?),
        None => None,
    };
    if emb.is_some_and(|e| e.len() != 2 * n) {
        return Err(invalid("brass_run: embouchure isn't 2 x n"));
    }
    let sl = match &slide {
        Some(a) => Some(a.as_slice().map_err(invalid)?),
        None => None,
    };
    if sl.is_some_and(|e| e.len() != n) {
        return Err(invalid("brass_run: the slide's track isn't n"));
    }
    if sl.is_some() != m.slide.is_some() {
        return Err(invalid(
            "brass_run: a slide track needs the model's slide, and the other way",
        ));
    }
    let inp = brass::BrassInputs {
        pm: &ps[..n],
        tongue: &ps[n..2 * n],
        lip_hz: &ps[2 * n..],
        port_mass: pmass,
        port_k: pk,
        shut: sh,
        embouchure: emb.map(|e| (&e[..n], &e[n..])),
        slide: sl,
    };
    let o = py.detach(|| brass::run(&m, &inp));
    Ok((
        o.bell.into_pyarray(py),
        o.mouthpiece.into_pyarray(py),
        o.lips.into_pyarray(py),
        o.h.into_pyarray(py),
        o.flow.into_pyarray(py),
        o.swing.into_pyarray(py),
    )
        .into_pyobject(py)?
        .into_any())
}

/// `steepen.tube` in Rust (`brass.rs`'s `tube_run`; `model` a `brass::TubeModel` as JSON).
/// Returns the probes' pressures, probes x steps flattened. Releases the GIL.
#[pyfunction]
fn brass_tube<'py>(
    py: Python<'py>,
    model: &str,
    drive: PyReadonlyArray1<'py, f64>,
) -> PyResult<Bound<'py, numpy::PyArray1<f64>>> {
    let m: brass::TubeModel =
        serde_json::from_str(model).map_err(|e| invalid(format!("brass_tube: {e}")))?;
    if m.kp.len() != m.n + 1 || m.probes.iter().any(|&j| j > m.n) {
        return Err(invalid("brass_tube: arrays don't match"));
    }
    if let Some(st) = &m.steep {
        st.check(m.n + 1, m.n).map_err(invalid)?;
    }
    let d = drive.as_slice().map_err(invalid)?.to_vec();
    let o = py.detach(|| brass::tube_run(&m, &d));
    Ok(o.into_pyarray(py))
}

/// The reed-deep spike's 2D flow (`tutti-deep`'s `flow2d::run`; `tutti/woodwind/depth/flow2d.py`
/// builds `mesh`, `schedule` and `config` as JSON). `u0`: the conserved state 4 x ni x nj, or
/// empty (at rest). Returns (t, h, mdot records x probes, p0, p_out, u, steps, t_end, error ''
/// or the message). Releases the GIL.
#[pyfunction]
fn deep_flow2d_run<'py>(
    py: Python<'py>,
    mesh: &str,
    schedule: &str,
    config: &str,
    u0: PyReadonlyArray1<'py, f64>,
) -> PyResult<Bound<'py, PyAny>> {
    let m: flow2d::Mesh =
        serde_json::from_str(mesh).map_err(|e| invalid(format!("deep_flow2d_run mesh: {e}")))?;
    m.check().map_err(invalid)?;
    let s: flow2d::Schedule = serde_json::from_str(schedule)
        .map_err(|e| invalid(format!("deep_flow2d_run schedule: {e}")))?;
    s.check().map_err(invalid)?;
    let c: flow2d::RunConfig = serde_json::from_str(config)
        .map_err(|e| invalid(format!("deep_flow2d_run config: {e}")))?;
    if c.probe_i.iter().any(|&i| i > m.ni) {
        return Err(invalid("deep_flow2d_run: a probe past the i-faces"));
    }
    let u = u0.as_slice().map_err(invalid)?.to_vec();
    if !(u.is_empty() || u.len() == 4 * m.ni * m.nj) {
        return Err(invalid("deep_flow2d_run: u0 isn't 4 x ni x nj"));
    }
    let o = py.detach(|| flow2d::run(&m, &s, &c, &u));
    Ok((
        o.t.into_pyarray(py),
        o.h.into_pyarray(py),
        o.mdot.into_pyarray(py),
        o.p0.into_pyarray(py),
        o.p_out.into_pyarray(py),
        o.u.into_pyarray(py),
        o.steps,
        o.t_end,
        o.error.unwrap_or_default(),
    )
        .into_pyobject(py)?
        .into_any())
}

/// The bowed strings' time loop (`tutti_strings::engine::run`; `tutti/strings/violin/engine_rust.py`
/// builds `model`, an `engine::Model` as JSON, from `engine.simulate`'s arguments). The 2-D
/// controls row-major (n x strings, n x fingers, n x rosin columns, n x plucks); the optional
/// ones (noise, rosin, contact, the plucks', their angles) empty when off; the struck sticks'
/// events are in the model. Returns (radiated, bridge, slip, bow, probe, temperature, hair,
/// stick, pluck, releases, normal, (strike, strike_bow, board, ...)), the 2-D ones row-major, the
/// absent ones empty; the last tuple also holds (tension, finger, channels): the stretch's rise
/// per string, the pads' forces (n x fingers x 3) and the sound's channels W X Y Z (4 x n; 9 x n
/// with the body's order-2 leans, V T R S U after them; a take
/// with `directions`). `finger_force`, `finger_v`: the pads' controls
/// (n x fingers; a model with a pad). Releases the GIL.
#[pyfunction]
#[pyo3(signature = (model, bow_v, bow_f, bow_x, finger_string, finger_x, finger_press, noise, rosin, contact,
    pluck_string, pluck_x, pluck_y, pluck_press, pluck_release, pluck_angle, finger_force=None, finger_v=None))]
#[allow(clippy::too_many_arguments)]
fn bowed_run<'py>(
    py: Python<'py>,
    model: &str,
    bow_v: PyReadonlyArray1<'py, f64>,
    bow_f: PyReadonlyArray1<'py, f64>,
    bow_x: PyReadonlyArray1<'py, f64>,
    finger_string: PyReadonlyArray1<'py, i64>,
    finger_x: PyReadonlyArray1<'py, f64>,
    finger_press: PyReadonlyArray1<'py, f64>,
    noise: PyReadonlyArray1<'py, f64>,
    rosin: PyReadonlyArray1<'py, f64>,
    contact: PyReadonlyArray1<'py, f64>,
    pluck_string: PyReadonlyArray1<'py, i64>,
    pluck_x: PyReadonlyArray1<'py, f64>,
    pluck_y: PyReadonlyArray1<'py, f64>,
    pluck_press: PyReadonlyArray1<'py, f64>,
    pluck_release: PyReadonlyArray1<'py, f64>,
    pluck_angle: PyReadonlyArray1<'py, f64>,
    finger_force: Option<PyReadonlyArray1<'py, f64>>,
    finger_v: Option<PyReadonlyArray1<'py, f64>>,
) -> PyResult<Bound<'py, PyAny>> {
    let m: bowed::Model =
        serde_json::from_str(model).map_err(|e| invalid(format!("bowed_run: {e}")))?;
    m.check().map_err(invalid)?;
    let mut ctl = controls!(
        bow_v,
        bow_f,
        bow_x,
        finger_string,
        finger_x,
        finger_press,
        noise,
        rosin,
        contact,
        pluck_string,
        pluck_x,
        pluck_y,
        pluck_press,
        pluck_release,
        pluck_angle
    );
    if let Some(f) = &finger_force {
        ctl.finger_force = f.as_slice().map_err(invalid)?;
    }
    if let Some(v) = &finger_v {
        ctl.finger_v = v.as_slice().map_err(invalid)?;
    }
    let n = ctl.check(&m).map_err(invalid)?;
    let o = py.detach(|| bowed::run(&m, &ctl, n));
    outputs(py, o)
}

/// The engine's outputs as `bowed_run` returns them.
fn outputs(py: Python<'_>, o: bowed::Outputs) -> PyResult<Bound<'_, PyAny>> {
    Ok((
        o.radiated.into_pyarray(py),
        o.bridge.into_pyarray(py),
        o.slip.into_pyarray(py),
        o.bow.into_pyarray(py),
        o.probe.into_pyarray(py),
        o.temperature.into_pyarray(py),
        o.hair.into_pyarray(py),
        o.stick.into_pyarray(py),
        o.pluck.into_pyarray(py),
        o.releases.into_pyarray(py),
        o.normal.into_pyarray(py),
        (
            o.strike.into_pyarray(py),
            o.strike_bow.into_pyarray(py),
            o.board.into_pyarray(py),
            o.tension.into_pyarray(py),
            o.finger.into_pyarray(py),
            o.channels.into_pyarray(py),
        ),
    )
        .into_pyobject(py)?
        .into_any())
}

fn prebuilt_body(body: Option<&str>, who: &str) -> PyResult<Option<StepBody>> {
    body.map(|js| serde_json::from_str(js).map_err(|e| invalid(format!("{who}: the body: {e}"))))
        .transpose()
}

/// The bodies' steps kept by this process's cache; `clear` empties it first (for measuring).
#[pyfunction]
#[pyo3(signature = (clear=false))]
fn strings_body_cache(clear: bool) -> usize {
    take::body_cache(clear)
}

/// The pads' controls an instrument reads from its fingers' press tracks (`pad::forces`, the
/// port of `tutti/strings/violin/pad.py`'s `forces`): `spec` an `InstrumentSpec` with a pad, the
/// fingers' strings, places and presses n x `nf` row-major. Returns (places, forces, landing
/// speeds), each n x `nf`.
#[pyfunction]
fn strings_pad_forces<'py>(
    py: Python<'py>,
    spec: &str,
    nf: usize,
    finger_string: PyReadonlyArray1<'py, i64>,
    finger_x: PyReadonlyArray1<'py, f64>,
    finger_press: PyReadonlyArray1<'py, f64>,
) -> PyResult<Bound<'py, PyAny>> {
    let s: instrument::InstrumentSpec = serde_json::from_str(spec)
        .map_err(|e| invalid(format!("strings_pad_forces: the spec: {e}")))?;
    s.check().map_err(invalid)?;
    let p = s
        .pad
        .as_ref()
        .ok_or_else(|| invalid("strings_pad_forces: the instrument has no pad"))?;
    let (fs_, fx, fp) = (
        finger_string.as_slice().map_err(invalid)?,
        finger_x.as_slice().map_err(invalid)?,
        finger_press.as_slice().map_err(invalid)?,
    );
    if fx.len() != fs_.len() || fp.len() != fs_.len() || (nf > 0 && fs_.len() % nf != 0) {
        return Err(invalid(
            "strings_pad_forces: the fingers' controls don't match",
        ));
    }
    if fs_.iter().any(|&q| q >= s.strings.len() as i64) {
        return Err(invalid("strings_pad_forces: a finger past the strings"));
    }
    let (x, f, v) = py.detach(|| pad::forces(&p.tip, &p.touch, s.fs, nf, fs_, fx, fp));
    Ok((x.into_pyarray(py), f.into_pyarray(py), v.into_pyarray(py))
        .into_pyobject(py)?
        .into_any())
}

/// A take of an instrument built from its frozen spec (`tutti_strings::spec`, SR4): `spec` an
/// `InstrumentSpec` as JSON (`config/strings/<instrument>/instrument.json`), `take` a `Take` as
/// JSON (torsion, bow, mute_kg, tratto, strikes, scales, probes), the controls as `bowed_run`'s.
/// Builds the model (`spec::build`), runs it, puts the radiated sound through the instrument's
/// output stage; returns `bowed_run`'s tuple. `body`: the body's step built elsewhere, as the
/// model's `body` JSON (Python's numpy step: the take bit for bit with `engine_rust`'s), checked
/// against the take's body; None: the process's cache of Rust's steps. `finger_force`,
/// `finger_v`: the pads' controls (an instrument with a pad); None: read here from the press
/// tracks (`pad::forces`, which also places the stops). Releases the GIL.
#[pyfunction]
#[pyo3(signature = (spec, take, bow_v, bow_f, bow_x, finger_string, finger_x, finger_press, noise, rosin, contact,
    pluck_string, pluck_x, pluck_y, pluck_press, pluck_release, pluck_angle, body=None,
    finger_force=None, finger_v=None))]
#[allow(clippy::too_many_arguments)]
fn strings_run<'py>(
    py: Python<'py>,
    spec: &str,
    take: &str,
    bow_v: PyReadonlyArray1<'py, f64>,
    bow_f: PyReadonlyArray1<'py, f64>,
    bow_x: PyReadonlyArray1<'py, f64>,
    finger_string: PyReadonlyArray1<'py, i64>,
    finger_x: PyReadonlyArray1<'py, f64>,
    finger_press: PyReadonlyArray1<'py, f64>,
    noise: PyReadonlyArray1<'py, f64>,
    rosin: PyReadonlyArray1<'py, f64>,
    contact: PyReadonlyArray1<'py, f64>,
    pluck_string: PyReadonlyArray1<'py, i64>,
    pluck_x: PyReadonlyArray1<'py, f64>,
    pluck_y: PyReadonlyArray1<'py, f64>,
    pluck_press: PyReadonlyArray1<'py, f64>,
    pluck_release: PyReadonlyArray1<'py, f64>,
    pluck_angle: PyReadonlyArray1<'py, f64>,
    body: Option<&str>,
    finger_force: Option<PyReadonlyArray1<'py, f64>>,
    finger_v: Option<PyReadonlyArray1<'py, f64>>,
) -> PyResult<Bound<'py, PyAny>> {
    let body = prebuilt_body(body, "strings_run")?;
    let s: instrument::InstrumentSpec =
        serde_json::from_str(spec).map_err(|e| invalid(format!("strings_run: the spec: {e}")))?;
    s.check().map_err(invalid)?;
    let t: instrument::Take =
        serde_json::from_str(take).map_err(|e| invalid(format!("strings_run: the take: {e}")))?;
    let mut ctl = controls!(
        bow_v,
        bow_f,
        bow_x,
        finger_string,
        finger_x,
        finger_press,
        noise,
        rosin,
        contact,
        pluck_string,
        pluck_x,
        pluck_y,
        pluck_press,
        pluck_release,
        pluck_angle
    );
    if let Some(f) = &finger_force {
        ctl.finger_force = f.as_slice().map_err(invalid)?;
    }
    if let Some(v) = &finger_v {
        ctl.finger_v = v.as_slice().map_err(invalid)?;
    }
    // the pads' controls where the caller gave none, read from the press tracks
    let made = if finger_force.is_some() {
        None
    } else {
        take::touch(&s, &t, &ctl)
    };
    if let Some((x, f, v)) = &made {
        ctl.finger_x = x;
        ctl.finger_force = f;
        ctl.finger_v = v;
    }
    let o = py
        .detach(|| take::run(&s, &t, &ctl, body))
        .map_err(invalid)?;
    outputs(py, o)
}

/// The engine's model `strings_run` builds for a take (`spec::build`), as JSON in the shape
/// `bowed_run` reads: for the tests to check against the model `engine_rust` builds in Python.
/// `body` as `strings_run`'s.
#[pyfunction]
#[pyo3(signature = (spec, take, bow_v, bow_f, bow_x, finger_string, finger_x, finger_press, noise, rosin, contact,
    pluck_string, pluck_x, pluck_y, pluck_press, pluck_release, pluck_angle, body=None,
    finger_force=None, finger_v=None))]
#[allow(clippy::too_many_arguments)]
fn strings_model<'py>(
    py: Python<'py>,
    spec: &str,
    take: &str,
    bow_v: PyReadonlyArray1<'py, f64>,
    bow_f: PyReadonlyArray1<'py, f64>,
    bow_x: PyReadonlyArray1<'py, f64>,
    finger_string: PyReadonlyArray1<'py, i64>,
    finger_x: PyReadonlyArray1<'py, f64>,
    finger_press: PyReadonlyArray1<'py, f64>,
    noise: PyReadonlyArray1<'py, f64>,
    rosin: PyReadonlyArray1<'py, f64>,
    contact: PyReadonlyArray1<'py, f64>,
    pluck_string: PyReadonlyArray1<'py, i64>,
    pluck_x: PyReadonlyArray1<'py, f64>,
    pluck_y: PyReadonlyArray1<'py, f64>,
    pluck_press: PyReadonlyArray1<'py, f64>,
    pluck_release: PyReadonlyArray1<'py, f64>,
    pluck_angle: PyReadonlyArray1<'py, f64>,
    body: Option<&str>,
    finger_force: Option<PyReadonlyArray1<'py, f64>>,
    finger_v: Option<PyReadonlyArray1<'py, f64>>,
) -> PyResult<String> {
    let body = prebuilt_body(body, "strings_model")?;
    let s: instrument::InstrumentSpec =
        serde_json::from_str(spec).map_err(|e| invalid(format!("strings_model: the spec: {e}")))?;
    s.check().map_err(invalid)?;
    let t: instrument::Take =
        serde_json::from_str(take).map_err(|e| invalid(format!("strings_model: the take: {e}")))?;
    let mut ctl = controls!(
        bow_v,
        bow_f,
        bow_x,
        finger_string,
        finger_x,
        finger_press,
        noise,
        rosin,
        contact,
        pluck_string,
        pluck_x,
        pluck_y,
        pluck_press,
        pluck_release,
        pluck_angle
    );
    if let Some(f) = &finger_force {
        ctl.finger_force = f.as_slice().map_err(invalid)?;
    }
    if let Some(v) = &finger_v {
        ctl.finger_v = v.as_slice().map_err(invalid)?;
    }
    // the pads' controls where the caller gave none, read from the press tracks
    let made = if finger_force.is_some() {
        None
    } else {
        take::touch(&s, &t, &ctl)
    };
    if let Some((x, f, v)) = &made {
        ctl.finger_x = x;
        ctl.finger_force = f;
        ctl.finger_v = v;
    }
    let m = py
        .detach(|| take::model(&s, &t, &ctl, body))
        .map_err(invalid)?;
    serde_json::to_string(&m).map_err(invalid)
}

/// A string's grid built in Rust (`tutti_strings::grid::build`, the port of `fd.build`): `spec` a
/// `StringSpec` as JSON (length_m, tension_n, rho_l, ei, t60 = [f1, T60, f2, T60]); returns the
/// grid as JSON (n, h, length_m, rho_l, a1 / a0 as CSR, b, tension_n), for the Python tests to
/// check against the reference.
#[pyfunction]
fn strings_grid(spec: &str, fs: f64, h_scale: f64) -> PyResult<String> {
    let s: string_grid::StringSpec =
        serde_json::from_str(spec).map_err(|e| invalid(format!("strings_grid: {e}")))?;
    if !(s.length_m > 0.0 && s.tension_n > 0.0 && s.rho_l > 0.0 && fs > 0.0 && h_scale >= 1.0) {
        return Err(invalid(
            "strings_grid: a length, tension, density or rate <= 0",
        ));
    }
    serde_json::to_string(&string_grid::build(&s, fs, h_scale)).map_err(invalid)
}

fn body_spec(spec: &str, who: &str) -> PyResult<modal::BodySpec> {
    let s: modal::BodySpec =
        serde_json::from_str(spec).map_err(|e| invalid(format!("{who}: {e}")))?;
    s.check().map_err(invalid)?;
    Ok(s)
}

/// A body's continuous system built in Rust (`tutti_strings::modal`, the port of `body.py`'s
/// `state_space` / `direct_state_space` / `with_mute`): `spec` a `BodySpec` as JSON. Returns (A
/// flat row-major, dim, b, cw, cp, dp, bv, cv), bv / cv empty without the vertical answer.
#[pyfunction]
fn strings_body_state_space<'py>(py: Python<'py>, spec: &str) -> PyResult<Bound<'py, PyAny>> {
    let ss = body_spec(spec, "strings_body_state_space")?.state_space();
    Ok((
        ss.a.into_pyarray(py),
        ss.dim,
        ss.b.into_pyarray(py),
        ss.cw.into_pyarray(py),
        ss.cp.into_pyarray(py),
        ss.dp,
        ss.bv.into_pyarray(py),
        ss.cv.into_pyarray(py),
    )
        .into_pyobject(py)?
        .into_any())
}

/// A body's exact step over `k` seconds built in Rust (`modal::BodySpec::step`, faer's
/// eigendecomposition; `engine._discretize`'s port). Returns (lam_re, lam_im, beta_re, beta_im,
/// cw_re, cw_im, cp_re, cp_im, dp, y0, vertical), the engine model's `body`; vertical None or
/// (beta_re, beta_im, cw_re, cw_im, (y_hh, y_hv, y_vh, y_vv)). Releases the GIL.
#[pyfunction]
fn strings_body_step<'py>(py: Python<'py>, spec: &str, k: f64) -> PyResult<Bound<'py, PyAny>> {
    let s = body_spec(spec, "strings_body_step")?;
    if k.is_nan() || k <= 0.0 {
        return Err(invalid("strings_body_step: the step <= 0"));
    }
    let b = py.detach(|| s.step(k)).map_err(invalid)?;
    Ok((
        b.lam_re.into_pyarray(py),
        b.lam_im.into_pyarray(py),
        b.beta_re.into_pyarray(py),
        b.beta_im.into_pyarray(py),
        b.cw_re.into_pyarray(py),
        b.cw_im.into_pyarray(py),
        b.cp_re.into_pyarray(py),
        b.cp_im.into_pyarray(py),
        b.dp,
        b.y0,
        b.vertical.map(|v| {
            (
                v.beta_re.into_pyarray(py),
                v.beta_im.into_pyarray(py),
                v.cw_re.into_pyarray(py),
                v.cw_im.into_pyarray(py),
                (v.y_hh, v.y_hv, v.y_vh, v.y_vv),
            )
        }),
    )
        .into_pyobject(py)?
        .into_any())
}

/// The generator `np.random.default_rng(ints)` ported to Rust (`tutti_numpy::random`), or the
/// player's `player.rng(ints[0], name)` when `name` is given. For the agreement tests.
fn rng_of(ints: &[u64], name: Option<&str>) -> PyResult<random::Generator> {
    match name {
        Some(n) => match ints {
            [seed] => Ok(random::player_rng(*seed, n)),
            _ => Err(invalid("strings_rng: a name takes one seed")),
        },
        None => Ok(random::Generator::default_rng(ints)),
    }
}

/// `SeedSequence(ints)`'s pool and PCG64's (state, inc) as four u64 words each (high, low)
/// after seeding, from the Rust port. For the agreement tests.
#[pyfunction]
fn strings_rng_seed(ints: Vec<u64>) -> (Vec<u32>, Vec<u64>, [u64; 4]) {
    let ss = random::SeedSequence::from_ints(&ints);
    let g = random::Pcg64::from_seed_sequence(&ss);
    let words = ss.generate_state_u64(4);
    let s = [
        (g.state >> 64) as u64,
        g.state as u64,
        (g.inc >> 64) as u64,
        g.inc as u64,
    ];
    (ss.pool.to_vec(), words, s)
}

/// `n` raw u64s of the generator (`bit_generator.random_raw(n)`). For the agreement tests.
#[pyfunction]
#[pyo3(signature = (ints, n, name=None))]
fn strings_rng_u64<'py>(
    py: Python<'py>,
    ints: Vec<u64>,
    n: usize,
    name: Option<&str>,
) -> PyResult<Bound<'py, numpy::PyArray1<u64>>> {
    let mut g = rng_of(&ints, name)?;
    Ok((0..n)
        .map(|_| g.bitgen.next_u64())
        .collect::<Vec<_>>()
        .into_pyarray(py))
}

/// Draws from one generator in order, concatenated: `ops` a list of (kind, n, low, high), kind
/// "double" (`random()`), "normal" (`standard_normal(n)`) or "uniform" (`uniform(low, high, n)`).
/// For the agreement tests.
#[pyfunction]
#[pyo3(signature = (ints, ops, name=None))]
fn strings_rng_draws<'py>(
    py: Python<'py>,
    ints: Vec<u64>,
    ops: Vec<(String, usize, f64, f64)>,
    name: Option<&str>,
) -> PyResult<Bound<'py, numpy::PyArray1<f64>>> {
    let mut g = rng_of(&ints, name)?;
    let mut out = Vec::new();
    for (kind, n, low, high) in ops {
        match kind.as_str() {
            "double" => out.extend((0..n).map(|_| g.bitgen.next_double())),
            "normal" => out.extend(g.standard_normals(n)),
            "uniform" => out.extend(g.uniforms(low, high, n).map_err(invalid)?),
            k => return Err(invalid(format!("strings_rng_draws: no kind {k:?}"))),
        }
    }
    Ok(out.into_pyarray(py))
}

/// The player (`<instrument>.perform_plan`, or `player.perform` with the request's `wrapper`
/// false) from the instrument's resolved player profile (`tutti.strings.player_spec`) and a take's
/// request, both JSON; `dynamic` a velocity per sample. Returns a dict: `n`; the controls as flat
/// row-major buffers (`bow_force_n` (n, 4); `finger_*`, `pluck_*` (n, k) with k in `fingers` /
/// `plucks`; `rosin` (n, `rosin_points`)), None where Python's is None; `strikes`; `plan` (JSON).
#[pyfunction]
#[pyo3(signature = (profile_json, request_json, dynamic=None))]
fn strings_perform<'py>(
    py: Python<'py>,
    profile_json: &str,
    request_json: &str,
    dynamic: Option<PyReadonlyArray1<'py, f64>>,
) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
    use tutti_strings::player::perform::{Request, perform};
    use tutti_strings::player::profile::PlayerProfile;
    use tutti_strings::take::rows;
    let p: PlayerProfile = serde_json::from_str(profile_json).map_err(invalid)?;
    let r: Request = serde_json::from_str(request_json).map_err(invalid)?;
    let d: Option<Vec<f64>> = dynamic
        .map(|a| a.as_slice().map(|s| s.to_vec()))
        .transpose()?;
    let o = py
        .detach(|| perform(&p, &r, d.as_deref()))
        .map_err(invalid)?;
    let n = o.n;
    let out = pyo3::types::PyDict::new(py);
    out.set_item("n", n)?;
    out.set_item("bow_v_m_s", o.bow_v_m_s.into_pyarray(py))?;
    out.set_item("bow_force_n", o.bow_force_n.into_pyarray(py))?;
    out.set_item("bow_x_m", o.bow_x_m.into_pyarray(py))?;
    out.set_item("fingers", o.finger_string.len())?;
    out.set_item("finger_string", rows(&o.finger_string, n).into_pyarray(py))?;
    out.set_item("finger_x_m", rows(&o.finger_x_m, n).into_pyarray(py))?;
    out.set_item("finger_press", rows(&o.finger_press, n).into_pyarray(py))?;
    out.set_item("noise", o.noise.into_pyarray(py))?;
    out.set_item("rosin_points", p.constants.rosin_points)?;
    match o.rosin {
        Some(r) => out.set_item("rosin", r.into_pyarray(py))?,
        None => out.set_item("rosin", py.None())?,
    }
    match &o.pluck {
        Some(k) => {
            out.set_item("plucks", k.string.len())?;
            out.set_item("pluck_string", rows(&k.string, n).into_pyarray(py))?;
            out.set_item("pluck_x_m", rows(&k.x_m, n).into_pyarray(py))?;
            out.set_item("pluck_y_m", rows(&k.y_m, n).into_pyarray(py))?;
            out.set_item("pluck_press", rows(&k.press, n).into_pyarray(py))?;
            out.set_item("pluck_release_n", rows(&k.release_n, n).into_pyarray(py))?;
            match &k.angle {
                Some(a) => out.set_item("pluck_angle", rows(a, n).into_pyarray(py))?,
                None => out.set_item("pluck_angle", py.None())?,
            }
        }
        None => out.set_item("plucks", py.None())?,
    }
    out.set_item("strikes", o.strikes)?;
    match o.bow_contact {
        Some(c) => out.set_item("bow_contact", c.into_pyarray(py))?,
        None => out.set_item("bow_contact", py.None())?,
    }
    out.set_item("state_scale", o.state_scale)?;
    out.set_item("plan", serde_json::to_string(&o.plan).map_err(invalid)?)?;
    Ok(out)
}

fn dict_item<'py>(d: &Bound<'py, PyDict>, key: &str) -> PyResult<Bound<'py, PyAny>> {
    d.get_item(key)?
        .ok_or_else(|| invalid(format!("shell reed: '{key}' is missing")))
}

fn dict_arr(d: &Bound<'_, PyDict>, key: &str) -> PyResult<Vec<f64>> {
    let item = dict_item(d, key)?;
    let a: PyReadonlyArray1<f64> = item
        .extract()
        .map_err(|_| invalid(format!("shell reed: '{key}' is not a float64 vector")))?;
    Ok(a.as_slice().map_err(invalid)?.to_vec())
}

fn dict_num(d: &Bound<'_, PyDict>, key: &str) -> PyResult<f64> {
    dict_item(d, key)?
        .extract::<f64>()
        .map_err(|_| invalid(format!("shell reed: '{key}' is not a number")))
}

fn dict_idx(d: &Bound<'_, PyDict>, key: &str) -> PyResult<Vec<usize>> {
    Ok(dict_arr(d, key)?.iter().map(|&v| v as usize).collect())
}

/// Lips stacked under `<name>_n` (each lip's points), `_b` (points x nr), `_c0`, `_kw` and, with
/// `on`, `_on` (else all ones).
fn dict_lips(d: &Bound<'_, PyDict>, name: &str, nr: usize, on: bool) -> PyResult<Vec<shell::Lip>> {
    let sizes = dict_idx(d, &format!("{name}_n"))?;
    let b = dict_arr(d, &format!("{name}_b"))?;
    let c0 = dict_arr(d, &format!("{name}_c0"))?;
    let kw = dict_arr(d, &format!("{name}_kw"))?;
    let ons = if on {
        dict_arr(d, &format!("{name}_on"))?
    } else {
        vec![1.0; c0.len()]
    };
    let total: usize = sizes.iter().sum();
    if b.len() != total * nr || c0.len() != total || kw.len() != total || ons.len() != total {
        return Err(invalid(format!(
            "shell reed: '{name}' lips don't match their sizes"
        )));
    }
    let mut lips = Vec::with_capacity(sizes.len());
    let mut at = 0;
    for g in sizes {
        lips.push(shell::Lip {
            b: b[at * nr..(at + g) * nr].to_vec(),
            c0: c0[at..at + g].to_vec(),
            kw: kw[at..at + g].to_vec(),
            on: ons[at..at + g].to_vec(),
        });
        at += g;
    }
    Ok(lips)
}

/// The reed from `tutti/woodwind/depth/shell_rust.py`'s arrays (its doc lists the keys).
fn shell_from(d: &Bound<'_, PyDict>) -> PyResult<shell::Shell> {
    let nr = dict_num(d, "nr")? as usize;
    let leak = dict_arr(d, "side_leak")?;
    let uni_lips = dict_lips(d, "uni", nr, true)?;
    let log_every = dict_num(d, "log_every")? as usize;
    let live = if d.get_item("live_every")?.is_some() {
        Some(shell::Live {
            every: dict_num(d, "live_every")? as usize,
            eps: dict_num(d, "live_eps")?,
            pad_len: dict_num(d, "live_pad_len")?,
            taper: dict_num(d, "live_taper")?,
            pad_c: dict_num(d, "live_pad_c")?,
            pad_m: dict_num(d, "live_pad_m")?,
            pad_a: dict_num(d, "live_pad_a")?,
            pad_x: dict_arr(d, "live_pad_x")?,
            pad_g: dict_arr(d, "live_pad_g")?,
            omega2: dict_arr(d, "live_omega2")?,
            c_d: dict_arr(d, "live_c_d")?,
            fp_r: dict_arr(d, "live_fp_r")?,
            tg_r: dict_arr(d, "live_tg_r")?,
            lam0_r: dict_arr(d, "live_lam0_r")?,
            press_t: dict_arr(d, "live_press_t")?,
            pad_t: dict_arr(d, "live_pad_t")?,
            i0: dict_num(d, "live_i0")? as usize,
        })
    } else {
        None
    };
    let model = shell::ShellModel {
        nr,
        nc: dict_num(d, "nc")? as usize,
        nt: dict_num(d, "nt")? as usize,
        sub: dict_num(d, "sub")? as usize,
        h: dict_num(d, "h")?,
        dyn_idx: dict_idx(d, "dyn_idx")?,
        gcat: dict_arr(d, "gcat")?,
        fp_k: dict_arr(d, "fp_k")?,
        tg_k: dict_arr(d, "tg_k")?,
        lam0_k: dict_arr(d, "lam0_k")?,
        out: dict_arr(d, "out")?,
        kp: dict_arr(d, "kp")?,
        rest_c: dict_arr(d, "rest_c")?,
        kappa: dict_arr(d, "kappa")?,
        c_contact: dict_arr(d, "c_contact")?,
        near: dict_num(d, "near")?,
        tip_rest: dict_arr(d, "tip_rest")?,
        tip_w: dict_arr(d, "tip_w")?,
        side_leak: (leak.len() == 2).then(|| (leak[0], leak[1])),
        margin: dict_lips(d, "margin", nr, false)?,
        uni: if uni_lips.is_empty() {
            None
        } else {
            Some(shell::Uni {
                kinv: dict_arr(d, "uni_kinv")?,
                lips: uni_lips,
            })
        },
        log: if log_every == 0 {
            None
        } else {
            let mut lip = dict_lips(d, "log", nr, true)?;
            if lip.len() != 1 {
                return Err(invalid("shell reed: the log needs one lip"));
            }
            Some(shell::Log {
                every: log_every,
                lip: lip.remove(0),
                pad_p2: dict_arr(d, "pad_p2")?,
                pad_wq: dict_arr(d, "pad_wq")?,
                c_d: dict_arr(d, "c_d")?,
            })
        },
        live,
    };
    let state = shell::ShellState {
        q: dict_arr(d, "q")?,
        v: dict_arr(d, "v")?,
        acc: dict_arr(d, "acc")?,
        active: dict_arr(d, "active")?.iter().map(|&a| a != 0.0).collect(),
        vol: dict_num(d, "vol")?,
        steps: dict_num(d, "steps")? as u64,
        n_step: dict_num(d, "n_step")? as u64,
        lip_lost: dict_num(d, "lip_lost")?,
        tip_gap: Vec::new(),
    };
    shell::Shell::new(model, &state).map_err(invalid)
}

/// The reed's state after a run and what the lip saw, as a dict of arrays and numbers.
fn shell_state<'py>(py: Python<'py>, sh: shell::Shell) -> PyResult<Bound<'py, PyDict>> {
    let st = sh.state();
    let d = PyDict::new(py);
    d.set_item("q", st.q.into_pyarray(py))?;
    d.set_item("v", st.v.into_pyarray(py))?;
    d.set_item("acc", st.acc.into_pyarray(py))?;
    d.set_item("active", st.active.into_pyarray(py))?;
    d.set_item("tip_gap", st.tip_gap.into_pyarray(py))?;
    d.set_item("vol", st.vol)?;
    d.set_item("steps", st.steps)?;
    d.set_item("n_step", st.n_step)?;
    d.set_item("lip_lost", st.lip_lost)?;
    d.set_item("contact_stats", sh.stats.to_vec())?;
    let (press, pad_a, refactors) = sh.live_out();
    d.set_item("live_press", press)?;
    d.set_item("live_pad_a", pad_a)?;
    d.set_item("live_refactors", refactors)?;
    let lg = sh.log;
    d.set_item("log_f_lip", lg.f_lip.into_pyarray(py))?;
    d.set_item("log_letgo", lg.letgo.into_pyarray(py))?;
    d.set_item("log_pad_v2", lg.pad_v2.into_pyarray(py))?;
    d.set_item("log_pad_w", lg.pad_w.into_pyarray(py))?;
    d.set_item("log_mode_p", lg.mode_p.into_pyarray(py))?;
    d.set_item("log_mode_t", lg.mode_t.into_pyarray(py))?;
    d.set_item("log_area", lg.area.into_pyarray(py))?;
    Ok(d)
}

/// The deep reed alone (`shell.rs`'s `run_reed`): the reed of `reed` (the arrays of
/// `tutti/woodwind/depth/shell_rust.py`) under the pressure difference `dp` per tube step.
/// Returns (area, pumped flow, state). Releases the GIL.
#[pyfunction]
fn shell_reed_run<'py>(
    py: Python<'py>,
    reed: &Bound<'py, PyDict>,
    dp: PyReadonlyArray1<'py, f64>,
    tongue: PyReadonlyArray1<'py, f64>,
) -> PyResult<Bound<'py, PyAny>> {
    let mut sh = shell_from(reed)?;
    let (dp, tg) = (
        dp.as_slice().map_err(invalid)?,
        tongue.as_slice().map_err(invalid)?,
    );
    if tg.len() != dp.len() {
        return Err(invalid("shell_reed_run: inputs don't match"));
    }
    let (area, swept) = py.detach(|| shell::run_reed(&mut sh, dp, tg));
    Ok((
        area.into_pyarray(py),
        swept.into_pyarray(py),
        shell_state(py, sh)?,
    )
        .into_pyobject(py)?
        .into_any())
}

/// The bassoon with the deep reed (`shell.rs`'s `run`): `model` a `shell::Bassoon` as JSON
/// and `reed` the reed's arrays, both built by `tutti/woodwind/depth/shell_rust.py`; `area` the
/// holes' open areas, nh (held) or n x nh row-major. Returns (holes n x nh, bell, mouthpiece,
/// flow area, flow, probe (empty without one), state). Releases the GIL.
#[pyfunction]
fn bassoon_shell_run<'py>(
    py: Python<'py>,
    model: &str,
    reed: &Bound<'py, PyDict>,
    mouth: PyReadonlyArray1<'py, f64>,
    tongue: PyReadonlyArray1<'py, f64>,
    area: PyReadonlyArray1<'py, f64>,
) -> PyResult<Bound<'py, PyAny>> {
    let b: shell::Bassoon =
        serde_json::from_str(model).map_err(|e| invalid(format!("bassoon_shell_run: {e}")))?;
    b.check().map_err(invalid)?;
    let mut sh = shell_from(reed)?;
    let (mo, tg, ar) = (
        mouth.as_slice().map_err(invalid)?,
        tongue.as_slice().map_err(invalid)?,
        area.as_slice().map_err(invalid)?,
    );
    let nh = b.tube.nh;
    if tg.len() != mo.len() || !(ar.len() == nh || ar.len() == mo.len() * nh) {
        return Err(invalid("bassoon_shell_run: inputs don't match"));
    }
    let o = py.detach(|| shell::run(&b, &mut sh, mo, tg, ar));
    Ok((
        o.holes.into_pyarray(py),
        o.bell.into_pyarray(py),
        o.mouthpiece.into_pyarray(py),
        o.reed.into_pyarray(py),
        o.flow.into_pyarray(py),
        o.probe.into_pyarray(py),
        shell_state(py, sh)?,
    )
        .into_pyobject(py)?
        .into_any())
}

#[pymodule]
fn tutti_engines(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add("__version__", env!("CARGO_PKG_VERSION"))?;
    m.add("SOURCE_HASH", SOURCE_HASH)?;
    m.add_function(wrap_pyfunction!(flute_run, m)?)?;
    m.add_function(wrap_pyfunction!(single_reed_run, m)?)?;
    m.add_function(wrap_pyfunction!(winds_run, m)?)?;
    m.add_function(wrap_pyfunction!(winds_controls, m)?)?;
    m.add_function(wrap_pyfunction!(numpy_filters, m)?)?;
    m.add_function(wrap_pyfunction!(double_reed_run, m)?)?;
    m.add_function(wrap_pyfunction!(brass_run, m)?)?;
    m.add_function(wrap_pyfunction!(brass_tube, m)?)?;
    m.add_function(wrap_pyfunction!(deep_flow2d_run, m)?)?;
    m.add_function(wrap_pyfunction!(bowed_run, m)?)?;
    m.add_function(wrap_pyfunction!(strings_run, m)?)?;
    m.add_function(wrap_pyfunction!(strings_model, m)?)?;
    m.add_function(wrap_pyfunction!(strings_pad_forces, m)?)?;
    m.add_function(wrap_pyfunction!(strings_body_cache, m)?)?;
    m.add_function(wrap_pyfunction!(strings_grid, m)?)?;
    m.add_function(wrap_pyfunction!(strings_body_state_space, m)?)?;
    m.add_function(wrap_pyfunction!(strings_body_step, m)?)?;
    m.add_function(wrap_pyfunction!(strings_rng_seed, m)?)?;
    m.add_function(wrap_pyfunction!(strings_rng_u64, m)?)?;
    m.add_function(wrap_pyfunction!(strings_rng_draws, m)?)?;
    m.add_function(wrap_pyfunction!(strings_perform, m)?)?;
    m.add_function(wrap_pyfunction!(shell_reed_run, m)?)?;
    m.add_function(wrap_pyfunction!(bassoon_shell_run, m)?)?;
    harp::register(m)?;
    Ok(())
}
