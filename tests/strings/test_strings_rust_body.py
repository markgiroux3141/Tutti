"""The body built in Rust (crates/tutti-strings ``modal``, docs/strings/STRINGS_RUST_PLAN.md SR2)
against ``body.py`` on each instrument's body as built today: the violin's measured body and the
viola's (modes driven at the bridge's top), the cello's and the bass's (behind the rocking bridge),
the vertical answers, the cello's fitted clip mute and a rigid mute. The continuous system entry
by entry; the exact step by its responses (the eigenvectors' order and scaling are LAPACK's or
faer's, the step's responses aren't), the vertical answer's too; a cello phrase on the Rust-built
body against the Python-built."""

from __future__ import annotations

import inspect
import json

import numpy as np
import pytest

from tutti.core import engines
from tutti.strings.violin import body as bd
from tutti.strings.violin import engine as en


def _body_spec_of(make) -> tuple[dict, en.Body]:
    """The body ``make`` builds (its Python ``engine.Body``) and the same as a Rust ``BodySpec``,
    from the construction call it makes (``body.state_space`` or ``direct_state_space``)."""
    calls = []
    real = {"state_space": bd.state_space, "direct_state_space": bd.direct_state_space}

    def spy(kind):
        def f(*a, **kw):
            calls.append((kind, inspect.signature(real[kind]).bind(*a, **kw).arguments))
            return real[kind](*a, **kw)

        return f

    for kind in real:
        setattr(bd, kind, spy(kind))
    try:
        py = make()
    finally:
        for kind, f in real.items():
            setattr(bd, kind, f)
    assert len(calls) == 1
    kind, args = calls[0]
    vt = args.get("vertical")
    spec = {
        "modes": [
            {
                "name": m.name,
                "f_hz": float(m.f_hz),
                "q": float(m.q),
                "mass_kg": float(m.mass_kg),
                "area_m2": float(m.area_m2),
            }
            for m in args["modes"]
        ],  # fmt: skip
        "bridge": None,
        "vertical": None
        if vt is None
        else {
            "gains": [float(g) for g in vt.gains],
            "bounce_kg": float(vt.bounce_kg),
            "bounce_hz": float(vt.bounce_hz),
            "bounce_q": float(vt.bounce_q),
        },  # fmt: skip
        "mute": None,
        "distance_m": float(args.get("distance_m", 1.0)),
    }
    if kind == "state_space":
        s = args["spec"]
        spec["bridge"] = {"mass_kg": s.bridge_mass_kg, "f_hz": s.bridge_f_hz, "q": s.bridge_q}
    return spec, py


def _bodies():
    from tutti.strings.bass import bass
    from tutti.strings.viola import viola
    from tutti.strings.violin import cello, violin

    def viola_body(**kw):
        viola._BODY_CACHE.clear()  # its construction call is what's compared
        return viola.body(**kw)

    clip = {"mass_kg": cello.MUTE_KG, "f_hz": cello.MUTE_F_HZ, "q": cello.MUTE_Q}
    return {
        "violin": (violin.body, None),
        "violin vertical": (lambda: violin.body(vertical=True), None),
        "violin rigid mute": (violin.body, {"mass_kg": 1.3e-3, "f_hz": None, "q": 2.0}),
        "viola": (viola_body, None),
        "viola vertical": (lambda: viola_body(vertical=True), None),
        "cello": (cello.body, None),
        "cello vertical": (lambda: cello.body(vertical=True), None),
        "cello muted": (cello.body, clip),
        "cello vertical muted": (lambda: cello.body(vertical=True), clip),
        "bass": (bass.body, None),
    }


def _transfer(lam, beta, c, z) -> np.ndarray:
    """sum_j c_j beta_j / (z - lam_j): the step's response per held force."""
    return ((c * beta)[None, :] / (z[:, None] - lam[None, :])).sum(axis=1)


@pytest.mark.parametrize("name", list(_bodies()))
def test_the_rust_body_is_body_py(name: str) -> None:
    engines.check_build()
    import tutti_engines

    make, mute = _bodies()[name]
    spec, py = _body_spec_of(make)
    if mute is not None:
        spec["mute"] = mute
        py = bd.with_mute(py, mute["mass_kg"], mute["f_hz"], mute["q"])
    text = json.dumps(spec)
    a, dim, b, cw, cp, dp, bv, cv = tutti_engines.strings_body_state_space(text)
    assert dim == py.a.shape[0], name
    ours = {"a": a.reshape(dim, dim), "b": b, "cw": cw, "cp": cp, "dp": dp}
    theirs = {"a": py.a, "b": py.b, "cw": py.cw, "cp": py.cp, "dp": py.dp}
    if py.bv is not None:
        ours |= {"bv": bv, "cv": cv}
        theirs |= {"bv": py.bv, "cv": py.cv}
    else:
        assert bv.size == 0 and cv.size == 0
    for key, x in theirs.items():
        x, y = np.asarray(x, dtype=float), np.asarray(ours[key], dtype=float)
        if mute is None:  # the same arithmetic in the same order
            np.testing.assert_array_equal(y, x, err_msg=f"{name} {key}")
        else:  # the mute's products of A go through BLAS in the reference
            tol = 1e-13 * max(float(np.max(np.abs(x))), 1e-300)
            np.testing.assert_allclose(y, x, rtol=1e-12, atol=tol, err_msg=f"{name} {key}")
    k = 1.0 / en.FS_SIM
    lam_p, beta_p, cw_p, cp_p = en._discretize(py, k)
    lr, li, br, bi, wr, wi, pr, pi, dp_r, y0_r, vt = tutti_engines.strings_body_step(text, k)
    lam_r, beta_r = lr + 1j * li, br + 1j * bi
    assert lam_r.size == lam_p.size
    assert abs(dp_r - py.dp) <= 1e-14 * abs(py.dp), name  # a rigid mute divides it by BLAS's sum
    z = np.exp(2j * np.pi * np.geomspace(20.0, 20_000.0, 400) * k)
    for what, c_p, c_r in (("admittance", cw_p, wr + 1j * wi), ("radiativity", cp_p, pr + 1j * pi)):
        hp, hr = _transfer(lam_p, beta_p, c_p, z), _transfer(lam_r, beta_r, c_r, z)
        err = float(np.max(np.abs(hr - hp)) / np.max(np.abs(hp)))
        # each within ~1e-9 of the exact step (``test_the_rust_step_is_the_exact_step``; LAPACK's
        # radiativity is the looser)
        assert err < 1e-8, f"{name} {what}: {err:.2e}"
    y0_p = float(np.real(cw_p @ beta_p))
    assert abs(y0_r - y0_p) <= 1e-10 * abs(y0_p), name
    assert (vt is None) == (py.bv is None), name
    if vt is None:
        return
    # the vertical answer (``engine_rust._vertical``, the reference's): its three responses and the
    # bridge's four displacements per held force
    from tutti.strings.violin import engine_rust

    v = engine_rust._vertical(py, k, lam_p, beta_p, cw_p)
    bv_p, cwv_p = (
        np.array(v["beta_re"]) + 1j * np.array(v["beta_im"]),
        np.array(v["cw_re"]) + 1j * np.array(v["cw_im"]),
    )
    bvr, bvi, cvr, cvi, ys = vt
    bv_r, cwv_r, cw_r = bvr + 1j * bvi, cvr + 1j * cvi, wr + 1j * wi
    for what, (cp_, bp_), (cr_, br_) in (
        ("h per v", (cw_p, bv_p), (cw_r, bv_r)),
        ("v per h", (cwv_p, beta_p), (cwv_r, beta_r)),
        ("v per v", (cwv_p, bv_p), (cwv_r, bv_r)),
    ):
        hp, hr = _transfer(lam_p, bp_, cp_, z), _transfer(lam_r, br_, cr_, z)
        err = float(np.max(np.abs(hr - hp)) / np.max(np.abs(hp)))
        assert err < 1e-8, f"{name} {what}: {err:.2e}"
    # of the 2 x 2's scale: the cross terms are ~1e-4 of the diagonal (the cello's) and lose digits
    scale = max(abs(v["y_hh"]), abs(v["y_vv"]))
    for key, y in zip(("y_hh", "y_hv", "y_vh", "y_vv"), ys, strict=True):
        assert abs(y - v[key]) <= 1e-10 * scale, f"{name} {key}"


@pytest.mark.parametrize("name", ["violin vertical", "viola vertical"])
def test_the_rust_step_is_the_exact_step(name: str) -> None:
    """The diagonal step's responses against the exact zero-order-hold step's, cw (z I - Ad)^-1 Bd
    from one matrix exponential and linear solves (no eigenvectors: the measured bodies' are the
    worst conditioned, cond(V) ~1e6-1e7). Unbalanced, faer's were off by up to 5e-5."""
    from scipy import linalg

    engines.check_build()
    import tutti_engines

    make, _ = _bodies()[name]
    spec, py = _body_spec_of(make)
    k = 1.0 / en.FS_SIM
    n = py.a.shape[0]
    m = np.zeros((n + 1, n + 1))
    m[:n, :n] = py.a * k
    m[:n, n] = py.b * k
    e = linalg.expm(m)
    ad, b_d = e[:n, :n], e[:n, n]
    z = np.exp(2j * np.pi * np.geomspace(20.0, 20_000.0, 40) * k)
    x = np.array([np.linalg.solve(zi * np.eye(n) - ad, b_d) for zi in z])
    lr, li, br, bi, wr, wi, pr, pi, *_ = tutti_engines.strings_body_step(json.dumps(spec), k)
    lam, beta = lr + 1j * li, br + 1j * bi
    for what, c, c_r in (("admittance", py.cw, wr + 1j * wi), ("radiativity", py.cp, pr + 1j * pi)):
        exact = x @ c
        err = float(np.max(np.abs(_transfer(lam, beta, c_r, z) - exact)) / np.max(np.abs(exact)))
        assert err < 1e-10, f"{name} {what}: {err:.2e}"


def test_a_cello_phrase_on_the_rust_body_agrees() -> None:
    """The engine run on the step Rust built from the cello's modes, against the one Python built,
    to the reference test's tolerance (``test_bowed_rust.RTOL``)."""
    from tutti.strings.violin import cello as ce
    from tutti.woodwind.air import Event

    engines.check_build()
    import tutti_engines

    events = [Event(0.02, 50, True, 0.5), Event(0.15, 50, False), Event(0.15, 57, True, 0.7)]
    ctl = ce.perform([*events, Event(0.28, 57, False)], 0.3, seed=1)
    got = {}
    real = tutti_engines.bowed_run

    def grab(*a, **kw):
        got["args"], got["kw"] = a, kw
        return real(*a, **kw)

    spec, _ = _body_spec_of(ce.body)
    tutti_engines.bowed_run = grab
    try:
        ref = ce.simulate(ctl, engine="rust-direct")
    finally:
        tutti_engines.bowed_run = real
    model = json.loads(got["args"][0])
    names = ("lam_re", "lam_im", "beta_re", "beta_im", "cw_re", "cw_im", "cp_re", "cp_im")
    names = (*names, "dp", "y0")
    step = tutti_engines.strings_body_step(json.dumps(spec), model["k"])
    assert step[10] is None
    body = zip(names, step[:10], strict=True)
    model["body"] = {n: (v.tolist() if hasattr(v, "tolist") else v) for n, v in body}
    out = tutti_engines.bowed_run(json.dumps(model), *got["args"][1:], **got["kw"])
    for key, a, b in (("radiated", ref["radiated"], out[0]), ("bridge_n", ref["bridge_n"], out[1]),
                      ("bow_n", ref["bow_n"].ravel(), out[3])):  # fmt: skip
        peak = float(np.max(np.abs(a)))
        assert peak > 0.0
        assert float(np.max(np.abs(a - b))) <= 1e-6 * peak, key
