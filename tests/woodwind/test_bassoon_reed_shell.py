"""The blade's shell (tutti/woodwind/depth/reed_shell.py) against plate theory, invariants."""

import math

import numpy as np
import pytest

from tutti.woodwind.depth.reed_shell import Blade, Shell

A_M, B_M, T_M, E_PA, NU, RHO = 0.03, 0.015, 0.5e-3, 5e9, 0.3, 1000.0


def _plate(**kw) -> Blade:
    return Blade(
        length_m=A_M,
        tip_w_m=B_M,
        wire_w_m=B_M,
        a_tip_m=0.0,
        e_long_pa=E_PA,
        e_ratio=1.0,
        rho=RHO,
        nu_lt=NU,
        g_ratio=1 / (2 * (1 + NU)),
        thick_const_m=T_M,
        **kw,
    )


@pytest.fixture(scope="module")
def plate() -> Shell:
    return Shell(_plate(), nx=41, ny=21, flat=True, fixed_edges=("wire_ss", "rails", "tip"))


def test_plate_modes_are_leissas(plate):
    """A simply supported isotropic plate:
    f_mn = pi / 2 ((m / a)^2 + (n / b)^2) sqrt(D / (rho t))."""
    d = E_PA * T_M**3 / (12 * (1 - NU**2))
    ana = sorted(
        math.pi / 2 * ((m / A_M) ** 2 + (n / B_M) ** 2) * math.sqrt(d / (RHO * T_M))
        for m, n in ((1, 1), (2, 1), (3, 1), (1, 2))
    )
    fr, _ = plate.modes(4)
    assert np.allclose(fr, ana, rtol=0.02)


def test_plate_deflection_is_timoshenkos(plate):
    """Uniform pressure, b / a = 2: w_centre = 0.01013 q b^4 / D (Timoshenko & Woinowsky-Krieger
    Table 8, a the short side)."""
    d = E_PA * T_M**3 / (12 * (1 - NU**2))
    disp = plate.static(plate.pressure_load())
    ic = np.argmin(np.hypot(plate.pts[:, 0] - A_M / 2, plate.pts[:, 1]))
    assert disp[ic] == pytest.approx(-0.01013 * B_M**4 / d, rel=0.02)


def test_curved_shell_rigid_rotations_cost_nothing():
    """On a shallow shell w = th x, u = -th z0 (and w = th y, v = -th z0) are rigid rotations: no
    strain. A uniform rise and thickness, so the six-node membrane holds z0 exactly."""

    class Arch(Blade):
        def rise(self, x):
            return np.full(np.shape(x), 1e-3)

    bl = Arch(
        length_m=A_M,
        tip_w_m=B_M,
        wire_w_m=B_M,
        a_tip_m=1e-3,
        e_long_pa=E_PA,
        e_ratio=0.3,
        rho=RHO,
        thick_const_m=T_M,
    )
    sh = Shell(bl, nx=13, ny=9, fixed_edges=())
    mids = 0.5 * (sh.pts[sh.edges[:, 0]] + sh.pts[sh.edges[:, 1]])
    allp = np.vstack([sh.pts, mids])
    z0 = bl.z_mid(allp[:, 0], allp[:, 1])
    n1, nv = sh.n1, sh.nv
    bend = Shell(bl, nx=13, ny=9, fixed_edges=())  # the scale: a bending field's energy
    wq = np.zeros(sh.ndof)
    wq[:nv] = (sh.pts[:, 0] / A_M) ** 2 * 1e-4
    scale = wq @ (bend.K @ wq)
    for k in (0, 1):
        d = np.zeros(sh.ndof)
        d[:nv] = 1e-3 * sh.pts[:, k]
        normal = np.array([1.0, 0.0]) if k == 0 else np.array([0.0, 1.0])
        # the mid-edge slopes of w = th x (or y): n . grad w on each edge's normal
        tv = sh.pts[sh.edges[:, 1]] - sh.pts[sh.edges[:, 0]]
        nrm = np.column_stack([tv[:, 1], -tv[:, 0]]) / np.linalg.norm(tv, axis=1)[:, None]
        d[nv:n1] = 1e-3 * nrm @ normal
        d[(k + 1) * n1 : (k + 2) * n1] = -1e-3 * z0
        assert d @ (sh.K @ d) < 1e-9 * scale
