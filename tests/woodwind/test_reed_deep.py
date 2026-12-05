"""The reed-deep spike's kernels (docs/woodwind/REED_MOUTH_DEEP_PLAN.md):
tutti/woodwind/depth/flow2d.py, the Python reference, against crates/tutti-deep's port, and the
reference's own conservation checks."""

from __future__ import annotations

import dataclasses

import numpy as np
import pytest

from tutti.woodwind.depth import flow2d as F


def _small_reed():
    return F.reed_mesh(F.ReedTip(), n_out=6, n_nose_lo=4, n_nose_hi=6, n_ch=20, nj=10)


def _closing(h0=300e-6, h1=40e-6, t1=4e-6, dp=8e3):
    o = np.ones(2)
    return F.Schedule(np.array([0.0, t1]), np.array([h0, h1]), (F.P_ATM + dp) * o, F.T_ATM * o,
                      np.array([F.P_ATM, F.P_ATM - 5e3]))  # fmt: skip


def test_mesh_valid_over_the_gaps():
    m = F.reed_mesh(F.ReedTip())
    assert F.check_mesh(m, [2e-6, 5e-6, 50e-6, 300e-6, 700e-6]) > 0


def test_uniform_flow_stays_uniform_on_a_closing_mesh():
    """The geometric conservation law: every boundary open, the gap closing 7x."""
    m = _small_reed()
    m = dataclasses.replace(m, south=np.full(m.ni, F.OUTLET), north=np.full(m.ni, F.OUTLET),
                            west=np.full(m.nj, F.OUTLET), east=np.full(m.nj, F.OUTLET))  # fmt: skip
    s = F.Schedule(np.array([0.0, 2e-6]), np.array([300e-6, 40e-6]), np.full(2, F.P_ATM),
                   np.full(2, F.T_ATM), np.full(2, F.P_ATM))  # fmt: skip
    u0 = F.uniform(m, vx=30.0, vy=-10.0)
    r = F.run(m, s, 2e-6, u=u0)
    w = F.to_prim(r["u"])
    assert np.abs(w[0] / F.to_prim(u0)[0] - 1).max() < 1e-12
    assert np.abs(w[1] - 30).max() < 1e-9


@pytest.mark.parametrize("relax", [(0.0, 0.0), (3e4, 1e5)])
def test_rust_agrees_with_python(relax):
    """A driven, closing reed tip (walls moving, inlet, outlet, symmetry, viscous), hard and
    relaxed (non-reflecting) boundaries: the Rust port against the reference after 60 steps,
    state and probes."""
    pytest.importorskip("tutti_engines")
    m = _small_reed()
    s = _closing()
    kw = dict(t_end=1.0, max_steps=60, probe_i=[0, m.info["i_throat"], m.ni], every=7, relax=relax)
    a = F.run(m, s, **kw)
    b = F.run_rust(m, s, **kw)
    assert a["steps"] == b["steps"] == 60
    assert np.allclose(a["t"], b["t"], rtol=1e-12, atol=0)
    scale = np.abs(a["u"]).max(axis=(1, 2), keepdims=True)
    assert np.abs(a["u"] - b["u"]).max() / scale.max() < 1e-11
    for k in range(4):
        assert np.abs(a["u"][k] - b["u"][k]).max() <= 1e-11 * scale[k].item()
    assert np.allclose(a["mdot"], b["mdot"], rtol=1e-9, atol=1e-12 * np.abs(a["mdot"]).max())
