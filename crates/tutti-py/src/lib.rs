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
use tutti_strings::bowed;
use tutti_woodwind::{flute, reeds, shell};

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
/// tract's mouth pressure, empty without a tract). Releases the GIL.
#[pyfunction]
fn single_reed_run<'py>(
    py: Python<'py>,
    model: &str,
    mouth: PyReadonlyArray1<'py, f64>,
    tongue: PyReadonlyArray1<'py, f64>,
    area: PyReadonlyArray1<'py, f64>,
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
    if tg.len() != mo.len() || ar.len() != mo.len() * r.tube.nh {
        return Err(invalid("single_reed_run: inputs don't match"));
    }
    let o = py.detach(|| reeds::run_single(&r, mo, tg, ar));
    reed_outputs(py, o)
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
/// flow, swing). Releases the GIL.
#[pyfunction]
fn brass_run<'py>(
    py: Python<'py>,
    model: &str,
    per_sample: PyReadonlyArray1<'py, f64>,
    port_mass: PyReadonlyArray1<'py, f64>,
    port_k: PyReadonlyArray1<'py, f64>,
    shut: PyReadonlyArray1<'py, u8>,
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
    let inp = brass::BrassInputs {
        pm: &ps[..n],
        tongue: &ps[n..2 * n],
        lip_hz: &ps[2 * n..],
        port_mass: pmass,
        port_k: pk,
        shut: sh,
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

/// The bowed strings' time loop (`bowed.rs`'s `run`; `tutti/strings/violin/engine_rust.py`
/// builds `model`, a `bowed::Model` as JSON, from `engine.simulate`'s arguments). The 2-D
/// controls row-major (n x strings, n x fingers, n x rosin columns, n x plucks); the optional
/// ones (noise, rosin, contact, the plucks') empty when off. Returns (radiated, bridge, slip,
/// bow, probe, temperature, hair, stick, pluck, releases), the 2-D ones row-major, the absent
/// ones empty. Releases the GIL.
#[pyfunction]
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
) -> PyResult<Bound<'py, PyAny>> {
    let m: bowed::Model =
        serde_json::from_str(model).map_err(|e| invalid(format!("bowed_run: {e}")))?;
    m.check().map_err(invalid)?;
    let ctl = bowed::Controls {
        bow_v: bow_v.as_slice().map_err(invalid)?,
        bow_f: bow_f.as_slice().map_err(invalid)?,
        bow_x: bow_x.as_slice().map_err(invalid)?,
        finger_string: finger_string.as_slice().map_err(invalid)?,
        finger_x: finger_x.as_slice().map_err(invalid)?,
        finger_press: finger_press.as_slice().map_err(invalid)?,
        noise: noise.as_slice().map_err(invalid)?,
        rosin: rosin.as_slice().map_err(invalid)?,
        contact: contact.as_slice().map_err(invalid)?,
        pluck_string: pluck_string.as_slice().map_err(invalid)?,
        pluck_x: pluck_x.as_slice().map_err(invalid)?,
        pluck_y: pluck_y.as_slice().map_err(invalid)?,
        pluck_press: pluck_press.as_slice().map_err(invalid)?,
        pluck_release: pluck_release.as_slice().map_err(invalid)?,
    };
    let n = ctl.check(&m).map_err(invalid)?;
    let o = py.detach(|| bowed::run(&m, &ctl, n));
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
    )
        .into_pyobject(py)?
        .into_any())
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
    m.add_function(wrap_pyfunction!(double_reed_run, m)?)?;
    m.add_function(wrap_pyfunction!(brass_run, m)?)?;
    m.add_function(wrap_pyfunction!(brass_tube, m)?)?;
    m.add_function(wrap_pyfunction!(deep_flow2d_run, m)?)?;
    m.add_function(wrap_pyfunction!(bowed_run, m)?)?;
    m.add_function(wrap_pyfunction!(shell_reed_run, m)?)?;
    m.add_function(wrap_pyfunction!(bassoon_shell_run, m)?)?;
    Ok(())
}
